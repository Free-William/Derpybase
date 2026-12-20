# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Which long plans train the translator: kept.csv, one row per plan.

Gemini's cross-batch audit (LP-F1, 2026-12-20): the two Codex batches share 53 operation sequences and Codex is two
thirds of the set. A plan's shape is its step lines with every *name* blanked; at most 3 plans keep each shape, taken
Gemini first, then Codex on DERPY, then Codex on BEAST, so the smaller voice is not crowded out. The held-out cut is by
shape too (sha256 % 5 == 0), so no shape straddles train and test.

    python keep.py          # writes kept.csv
"""
import csv
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
BATCHES = ("gemini", "codex", "codex-beast")
CAP = 3


def shape(steps):
    return " / ".join(re.sub(r"\*[^*]*\*", "X", re.sub(r"^\s*\d+\.\s*", "", s)) for s in steps)


def rows():
    by = {}
    for b in BATCHES:
        for line in open(os.path.join(HERE, b, "steps.jsonl"), encoding="utf-8"):
            r = json.loads(line)
            by.setdefault(shape(r["steps"]), []).append((b, r["pattern"], len(r["steps"])))
    out = []
    for sh, plans in by.items():
        h = hashlib.sha256(sh.encode()).hexdigest()
        split = "test" if int(h, 16) % 5 == 0 else "train"
        for i, (b, p, n) in enumerate(plans):
            out.append({"batch": b, "pattern": p, "steps": n, "shape": h[:12], "split": split,
                        "kept": "yes" if i < CAP else "no", "why": "" if i < CAP else "shape already has %d plans" % CAP})
    return sorted(out, key=lambda r: (BATCHES.index(r["batch"]), r["pattern"]))


if __name__ == "__main__":
    rs = rows()
    with open(os.path.join(HERE, "kept.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rs[0]))
        w.writeheader()
        w.writerows(rs)
    print(sum(r["kept"] == "yes" for r in rs), "kept of", len(rs), "|", len({r["shape"] for r in rs}), "shapes |",
          sum(r["kept"] == "yes" and r["split"] == "test" for r in rs), "held out")
