# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Click to settled picture, measured the same way for every tool, from outside the tool.

It watches one part of the screen (the chart area) at up to 60 frames a second, and a second process notes every left
press and release on the same clock. For each click it gives the first change, "picture there" (the last change of at
least DRAWN of the area) and "all still" (the last change at all, such as a fading scroll bar). A gap of QUIET seconds
ends a click's story, so a tooltip much later can't stretch it. No picture is kept: only times and how many pixels
moved. The mouse pointer isn't in the frames. The raw changes go to OUT.json, so `rescore` can apply a new rule.
Usage (Windows): python watch_screen.py OUT.csv LEFT TOP RIGHT BOTTOM SECONDS [label|label|...]   (screen pixels)
       python watch_screen.py rescore OUT.csv [label|label|...]
       python watch_screen.py clicks OUT.csv CLICKS.json   (clicks a browser driver sent: [[label, down, up, end]...] in
       epoch ms, where `end` is when the pointer next moved; for clicks that never pass through the Windows mouse)"""
import csv
import ctypes
import json
import multiprocessing as mp
import sys
import time

QUIET, DRAWN = 5.0, 0.0035


def presses(q, stop):
    """left button edges from a low-level mouse hook; perf_counter is one clock for all processes on Windows.
    (Polling the button state came first: Tableau's own polling ate 11 of 25 clicks when a click opened a new sheet.)"""
    import ctypes.wintypes as w
    u = ctypes.windll.user32
    CB = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, w.WPARAM, w.LPARAM)
    u.CallNextHookEx.argtypes = (w.HHOOK, ctypes.c_int, w.WPARAM, w.LPARAM)
    u.CallNextHookEx.restype = ctypes.c_ssize_t
    u.SetWindowsHookExW.argtypes = (ctypes.c_int, CB, w.HINSTANCE, w.DWORD)
    u.SetWindowsHookExW.restype = w.HHOOK

    def seen(code, what, info):
        if code == 0 and what in (0x201, 0x202, 0x204):
            now, at = time.perf_counter(), ctypes.cast(info, ctypes.POINTER(w.POINT)).contents
            q.put(({0x201: "down", 0x202: "up", 0x204: "menu"}[what], now, at.x, at.y))
        return u.CallNextHookEx(None, code, what, info)

    cb = CB(seen)
    hook = u.SetWindowsHookExW(14, cb, None, 0)
    q.put(("hook", bool(hook), 0, 0))
    msg = w.MSG()
    while not stop.is_set():
        while u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            pass
        u.MsgWaitForMultipleObjects(0, None, False, 20, 0x4FF)
    u.UnhookWindowsHookEx(hook)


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
        for i, (t, x, y, up, *end) in enumerate(clicks):
            a, b, c = settle(t, end[0] if end else clicks[i + 1][0] if i + 1 < len(clicks) else 1e18, changes, size)
            w.writerow([i + 1, labels[i % len(labels)] if labels else ""] + (["", "", "", ""] if a is None else [round(1000 * v) for v in (a - t, b - t, c - t, b - up)]))


def epoch():
    """what to add to perf_counter to get seconds since 1970, from Windows' precise clock"""
    v = ctypes.c_ulonglong()
    ctypes.windll.kernel32.GetSystemTimePreciseAsFileTime(ctypes.byref(v))
    return v.value / 1e7 - 11644473600 - time.perf_counter()


def main(out, box, seconds, labels, step=4, floor=12):
    import dxcam
    import numpy as np
    q, stop = mp.Queue(), mp.Event()
    p = mp.Process(target=presses, args=(q, stop), daemon=True)
    p.start()
    if not q.get(timeout=20)[1]:
        sys.exit("the mouse hook was refused")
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
        elif clicks and e[0] == "up":
            clicks[-1][3] = e[1]
        elif clicks and len(clicks[-1]) == 4:      # a right click opens a menu: the last click's story ends here
            clicks[-1].append(e[1])
    d = {"t0": t0, "epoch": epoch(), "size": size, "clicks": clicks, "changes": changes}
    json.dump(d, open(out[:-4] + ".json", "w"))
    write(out, d, labels)
    print("clicks", len(clicks), "changes", len(changes), "frames", frames)


if __name__ == "__main__" and sys.argv[1] == "rescore":
    write(sys.argv[2], json.load(open(sys.argv[2][:-4] + ".json")), sys.argv[3].split("|") if len(sys.argv) > 3 else [])
elif __name__ == "__main__" and sys.argv[1] == "clicks":
    D, K = json.load(open(sys.argv[2][:-4] + ".json")), json.load(open(sys.argv[3]))
    D["clicks"] = [[k[1] / 1000 - D["epoch"], 0, 0, k[2] / 1000 - D["epoch"], k[3] / 1000 - D["epoch"]] for k in K]
    json.dump(D, open(sys.argv[2][:-4] + ".json", "w"))
    write(sys.argv[2], D, [k[0] for k in K])
elif __name__ == "__main__":
    main(sys.argv[1], tuple(int(v) for v in sys.argv[2:6]), float(sys.argv[6]), sys.argv[7].split("|") if len(sys.argv) > 7 else [])