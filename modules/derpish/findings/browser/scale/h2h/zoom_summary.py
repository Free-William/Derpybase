# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The zoom by clicking, all three tools side by side, from the raw runs: python zoom_summary.py > runs/zoom-summary.csv

Each row: tool, step, the first (cold) time, then median, lowest and highest of the later rounds, in ms. `seen` is
watch_screen.py's picture-there time; `page` is Studio's own timer. Two trims, where the pointer moving on to the next
target drew a tooltip or menu inside a step's window: Tableau steps end 3.9 s after the click, Power BI's way back to
Z0 5.8 s after it."""
import csv, glob, json, os, statistics as st, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import watch_screen as W  # noqa: E402

STEPS = ["Z1", "Z2", "Z3", "Z2 back", "Z1 back", "Z0 back"]


def seen(path, labels=None):
    d = json.load(open(path))
    names = labels or [r["label"] for r in csv.DictReader(open(path[:-5] + ".csv"))]
    out, C = [], d["clicks"]
    for i, k in enumerate(C):
        n = names[i % len(names)]
        end = min([C[i + 1][0] if i + 1 < len(C) else 1e18] + k[4:5] + ([k[0] + 3.9] if "tableau" in path else [k[0] + 5.8] if "powerbi" in path and n == "Z0 back" else []))
        b = W.settle(k[0], end, d["changes"], d["size"])[1]
        if n in STEPS:
            out.append((n, round(1000 * (b - k[0]))))
    return out


def rows():
    D, S = os.path.join(H, "runs", "desktop-beast", ""), os.path.join(H, "runs", "studio-beast", "")
    yield "Tableau", "seen", seen(D + "tableau-zoom-rounds.json")
    yield "Power BI", "seen", sum((seen(D + "powerbi-zoom-%s.json" % n, ["Z2", "menu", "a click that missed the menu"] if n == "first2" else None) for n in ("first1", "first2", "first3", "round2", "rounds")), [])
    for take in ("A", "B"):
        for calm, says in (("-calm", "less motion"), ("", "with zoom animation")):
            name = "Studio take %s, %s" % (take, says)
            F = [S + "studio-200-%s%s-%d" % (take, calm, i) for i in range(1, 6)]
            yield name, "seen", sum((seen(f + ".json") for f in F), [])
            for kind, G in (("page, same clicks", [f + "-page.json" for f in F]), ("page, zoom_bench.js", [S + "bench-studio-200-%s%s-%d.json" % (take, calm, i) for i in range(1, 6)])):
                yield name, kind, [p for f in G for p in zip(STEPS, [l["total_ms"] for l in json.load(open(f))["log"][1:]])]


if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(["tool", "timer", "step", "first_ms", "later_median_ms", "later_low_ms", "later_high_ms", "later_runs"])
    for tool, timer, got in rows():
        for s in STEPS:
            v = [b for a, b in got if a == s]
            w.writerow([tool, timer, s, round(v[0]), round(st.median(v[1:])), round(min(v[1:])), round(max(v[1:])), len(v) - 1])