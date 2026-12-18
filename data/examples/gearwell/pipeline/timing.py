#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Summarize timed runs: python timing.py runs/  ->  runs/summary.csv, one row per box and stage
(total seconds over all drops, median and slowest drop, share of the run), plus the box's hardware,
how many monthly drops the run covered, whether it admitted into the store, and any container limits."""
import csv
import os
import re
import statistics
import sys
from collections import defaultdict

STAGES = ["land", "stage", "gate", "conform", "admit", "analytic", "risk", "layer", "witness"]


def main(root):
    out = []
    for box in sorted(os.listdir(root)):
        p = os.path.join(root, box)
        if not os.path.exists(os.path.join(p, "timing.csv")):
            continue
        hw = {r["key"]: r["value"] for r in csv.DictReader(open(os.path.join(p, "hardware.csv"), encoding="utf-8"))}
        by = defaultdict(list)
        for r in csv.DictReader(open(os.path.join(p, "timing.csv"), encoding="utf-8")):
            by[r["stage"]].append((float(r["seconds"]), r["drop_month"]))
        total = sum(s for v in by.values() for s, _ in v)
        # what the run covered and what it was allowed to use, so partial or limited runs are never read as full ones
        scope = {"drops": len({m for v in by.values() for _, m in v if re.fullmatch(r"\d{4}-\d{2}", m)}),
                 "admit": "store" if by.get("admit") else "plain",
                 "environment": hw.get("environment", ""), "cpu_quota": hw.get("cpu_quota", ""),
                 "memory_limit_gib": hw.get("memory_limit_gib", "")}
        for st in STAGES:
            v = by.get(st)
            if not v:
                continue
            secs = [s for s, _ in v]
            slow = max(v)
            out.append({"box": box, "cpu": hw.get("cpu", ""), "cpus": hw.get("cpus", ""), "memory_gb": hw.get("memory_gb", ""),
                        "os": hw.get("os", ""), **scope, "stage": st, "total_s": round(sum(secs), 1),
                        "median_drop_s": round(statistics.median(secs), 2), "slowest_drop_s": round(slow[0], 2),
                        "slowest_drop": slow[1], "share": round(sum(secs) / total, 3) if total else 0})
        out.append({"box": box, "cpu": hw.get("cpu", ""), "cpus": hw.get("cpus", ""), "memory_gb": hw.get("memory_gb", ""),
                    "os": hw.get("os", ""), **scope, "stage": "all", "total_s": round(total, 1), "median_drop_s": "",
                    "slowest_drop_s": "", "slowest_drop": "", "share": 1})
    with open(os.path.join(root, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    for r in out:
        print("%-8s %-9s %8s s  median %6s  slowest %6s %s" % (r["box"], r["stage"], r["total_s"], r["median_drop_s"],
                                                             r["slowest_drop_s"], r["slowest_drop"]))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs"))
