# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Reads results.csv (native) and runs/wasm-*.json (in a tab) and writes summary.csv: for each profile, engine, memory
limit, threads and strategy, the biggest scale where every question it answers stays under 100 ms, under 300 ms and
under 1 s warm (the "snappy budget"), plus the slowest question at each scale."""
import csv
import glob
import json
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
BUDGETS = (100, 300, 1000)


def rows():
    for r in csv.DictReader(open(os.path.join(HERE, "results.csv"))):
        if r["warm_ms"] and r["question"][:1] == "Q":
            yield dict(profile=r["profile"], engine="duckdb native", memory_limit=r["memory_limit"], threads=r["threads"],
                       scale=int(r["scale"]), member_months=int(r["member_months"]), how=r["how"], question=r["question"][:2],
                       warm_ms=float(r["warm_ms"]))
    for f in sorted(glob.glob(os.path.join(HERE, "runs", "wasm-*.json"))):
        prof = os.path.basename(f)[5:-5]
        for b in json.load(open(f)):
            for s in b.get("steps", []):
                if s.get("warm_ms") is not None:
                    yield dict(profile=prof, engine="duckdb-wasm tab", memory_limit="tab", threads=str(b.get("env", {}).get("queryThreads", 1)), scale=b["scale"],
                               member_months=None, how=s["how"], question=s["question"][:2], warm_ms=s["warm_ms"])


def main():
    worst = defaultdict(lambda: (0.0, ""))
    for r in rows():
        k = (r["profile"], r["engine"], r["memory_limit"], r["threads"], r["how"], r["scale"])
        if r["warm_ms"] > worst[k][0]:
            worst[k] = (r["warm_ms"], r["question"])
    out = []
    for k, (ms, q) in sorted(worst.items()):
        out.append(dict(zip(("profile", "engine", "memory_limit", "threads", "how", "scale"), k), slowest_ms=round(ms, 1), slowest=q))
    budget = defaultdict(dict)
    for o in out:
        g = tuple(o[c] for c in ("profile", "engine", "memory_limit", "threads", "how"))
        for b in BUDGETS:
            if o["slowest_ms"] < b:
                budget[g][b] = max(budget[g].get(b, 0), o["scale"])
    with open(os.path.join(HERE, "summary.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["profile", "engine", "memory_limit", "threads", "how", "biggest_scale_under_100ms", "biggest_scale_under_300ms",
                    "biggest_scale_under_1s"])
        for g in sorted(budget):
            w.writerow(list(g) + [budget[g].get(b, "") for b in BUDGETS])
    with open(os.path.join(HERE, "slowest.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main()
