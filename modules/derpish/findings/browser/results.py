# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Medians from the bench runs in runs/*.json -> results.csv (one row per run, kind of step and part)."""
import csv
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = ["wall_ms", "kernel_ms", "planes_ms", "tallies_ms", "tiles_ms", "state_ms", "draw_ms"]


def med(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else ""


def main():
    out = []
    for path in sorted(glob.glob(os.path.join(HERE, "runs", "*.json"))):
        for b in json.load(open(path)):
            L = b.get("load", {})
            base = {"run": os.path.basename(path)[:-5], "take": b.get("take"), "rows": L.get("rows"),
                    "tally": L.get("tally", "planes"), "data": L.get("data", "gz"), "gpu": b.get("gpu", "")}
            out.append(dict(base, step="load", n=1, wall_ms=round(b["marks"].get("first paint", 0), 1),
                            kernel_ms=L.get("run_all_ms"), note="fetch %s ms, into lanes %s ms, WebAssembly memory %s MB"
                            % (L.get("fetch_ms"), L.get("copy_ms"), (b.get("memory") or {}).get("wasm_mb"))))
            kinds = {}
            for s in b.get("steps", []):
                kinds.setdefault(s["kind"], []).append(s)
            for k, v in kinds.items():
                out.append(dict(base, step=k, n=len(v), note="", **{p: med([x.get(p) or 0 for x in v]) for p in PARTS}))
    cols = ["run", "take", "rows", "tally", "data", "step", "n"] + PARTS + ["gpu", "note"]
    with open(os.path.join(HERE, "results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main()
