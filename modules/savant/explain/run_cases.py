# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Run the faithfulness check on a hand-written case set (rows file + cases file). EXPERIMENT.

  python explain/run_cases.py explain/blind_rows.csv explain/blind_cases.csv
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from faithful import check  # noqa: E402


def run(rows_csv, cases_csv, out=sys.stdout):
    with open(rows_csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    right, total = 0, 0
    with open(cases_csv, newline="", encoding="utf-8") as f:
        for c in csv.DictReader(f):
            ok, bad = check(c["text"], [r for r in rows if r["subject"] == c["subject"]])
            got = "pass" if ok else "fail"
            total += 1
            right += got == c["expect"]
            out.write("%s %s %s %s | %s\n" % (c["case"], "OK  " if got == c["expect"] else "MISS", got,
                                             "; ".join("%s %s" % b for b in bad), c["what"]))
    out.write("%d/%d\n" % (right, total))
    return right, total


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
