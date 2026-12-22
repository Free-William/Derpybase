# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
import csv, random, sys, glob
seed = int(sys.argv[1]); mode = sys.argv[2]  # shuffle | reverse
random.seed(seed)
for path in [sys.argv[3]] + glob.glob(sys.argv[4] + "/*/steps.csv"):
    rows = list(csv.DictReader(open(path, newline="")))
    if not rows or "step" not in rows[0]: continue
    groups = {}
    for r in rows: groups.setdefault((r["program"], r["scope"]), []).append(r)
    for g in groups.values():
        nums = sorted(int(r["step"]) for r in g)
        if mode == "reverse": nums = nums[::-1]
        else: random.shuffle(nums)
        for r, n in zip(g, nums): r["step"] = str(n)
    w = csv.DictWriter(open(path, "w", newline=""), fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("shuffled", path, len(groups))
