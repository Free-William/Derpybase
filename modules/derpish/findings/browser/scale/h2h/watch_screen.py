# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Click to settled picture, measured the same way for every tool, from outside the tool.

It watches one part of the screen (the chart area) at up to 60 frames a second, and a second process notes every left
press and release on the same clock. For each click it gives the first change, "picture there" (the last change of at
least DRAWN of the area) and "all still" (the last change at all, such as a fading scroll bar). A gap of QUIET seconds
ends a click's story, so a tooltip much later can't stretch it. No picture is kept: only times and how many pixels
moved. The mouse pointer isn't in the frames. The raw changes go to OUT.json, so `rescore` can apply a new rule.
Usage (Windows): python watch_screen.py OUT.csv LEFT TOP RIGHT BOTTOM SECONDS [label|label|...]   (screen pixels)
       python watch_screen.py rescore OUT.csv [label|label|...]"""
import csv
import ctypes
import json
import multiprocessing as mp
import sys
import time

QUIET, DRAWN = 5.0, 0.0035


def presses(q, stop):
    """left button edges, polled every millisecond; perf_counter is one clock for all processes on Windows"""
    u = ctypes.windll.user32
    ctypes.windll.winmm.timeBeginPeriod(1)
    u.GetAsyncKeyState(1)
    down = False
    while not stop.is_set():
        s = u.GetAsyncKeyState(1)
        now = time.perf_counter()
        d, hit = bool(s & 0x8000), bool(s & 1)
        if (d and not down) or (hit and not d and not down):
            p = (ctypes.c_long * 2)()
            u.GetCursorPos(ctypes.byref(p))
            q.put(("down", now, p[0], p[1]))
            if not d:
                q.put(("up", now, p[0], p[1]))
        elif down and not d:
            q.put(("up", now, 0, 0))
        down = d
        time.sleep(0.001)


def settle(t, end, changes, size):
    """(first change, picture there, everything still), or None three times"""
    c = [(a, n) for a, n in changes if t < a < end]
    for i in range(1, len(c)):
        if c[i][0] - c[i - 1][0] > QUIET:
            c = c[:i]
            break
    if not c:
        return None, None, None
    big = [a for a, n in c if n >= DRAWN * size]
    return c[0][0], (big or [c[-1][0]])[-1], c[-1][0]


def write(out, d, labels):
    clicks, changes, size = d["clicks"], d["changes"], d["size"]
    with open(out, "w", newline="", encoding="utf-8") as h:
        w = csv.writer(h, lineterminator="\n")
        w.writerow(["click", "label", "first_change_ms", "picture_there_ms", "all_still_ms", "picture_after_release_ms"])
        for i, (t, x, y, up) in enumerate(clicks):
            a, b, c = settle(t, clicks[i + 1][0] if i + 1 < len(clicks) else 1e18, changes, size)
            w.writerow([i + 1, labels[i % len(labels)] if labels else ""] + (["", "", "", ""] if a is None else [round(1000 * v) for v in (a - t, b - t, c - t, b - up)]))

def main(out, box, seconds, labels, step=4, floor=12):
    import dxcam
    import numpy as np
    q, stop = mp.Queue(), mp.Event()
    p = mp.Process(target=presses, args=(q, stop), daemon=True)
    p.start()
    cam = dxcam.create(output_color="GRAY")
    last, changes, frames, size = None, [], 0, 1
    t0 = time.perf_counter()
    print("watching", flush=True)
    while time.perf_counter() - t0 < seconds:
        f = cam.grab(region=box)
        if f is None:            # nothing on the whole screen changed since the last frame
            time.sleep(0.002)
            continue
        now = time.perf_counter()
        frames += 1
        g = f[::step, ::step].astype(np.int16).squeeze()
        if last is not None:
            n = int((abs(g - last) > floor).sum())
            if n > 3:
                changes.append((now, n))
        last, size = g, g.size
    stop.set()
    clicks = []
    while not q.empty():
        e = q.get()
        if e[0] == "down":
            clicks.append([e[1], e[2], e[3], e[1]])
        elif clicks:
            clicks[-1][3] = e[1]
    d = {"t0": t0, "size": size, "clicks": clicks, "changes": changes}
    json.dump(d, open(out[:-4] + ".json", "w"))
    write(out, d, labels)
    print("clicks", len(clicks), "changes", len(changes), "frames", frames)


if __name__ == "__main__" and sys.argv[1] == "rescore":
    write(sys.argv[2], json.load(open(sys.argv[2][:-4] + ".json")), sys.argv[3].split("|") if len(sys.argv) > 3 else [])
elif __name__ == "__main__":
    main(sys.argv[1], tuple(int(v) for v in sys.argv[2:6]), float(sys.argv[6]), sys.argv[7].split("|") if len(sys.argv) > 7 else [])