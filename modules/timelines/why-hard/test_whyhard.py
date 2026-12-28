# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for why-hard: the rows pass W1-W12, each check catches a planted break, and the gate lookup try still
agrees with the Derpish interpreter. Run: python3 test_whyhard.py"""
import os
import sys
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tries", "lut"))
import whyhard as W  # noqa: E402

RAN, FAILED = [0], [0]


def check(ok, what):
    RAN[0] += 1
    if not ok:
        FAILED[0] += 1
    print(("  ok   " if ok else "  FAIL ") + what)


def broken(name, change):
    real = W.rows

    def fake(n):
        r = [dict(x) for x in real(n)]
        return change(r) if n == name else r
    return mock.patch.object(W, "rows", fake)


def test_clean():
    check(W.check() == [], "rows pass W1-W12")
    out, total = W.roots_view()
    check(sum(r["host lines"] for r in out) == total, "every measured host line lands in exactly one root")


def test_breaks():
    cases = [
        ("roots", lambda r: [x for x in r if x["root"] != "world"], "W1", "a host reason with no root"),
        ("steps", lambda r: r + [dict(r[0], id="w.99")], "W2", "a step outside the tree"),
        ("paths", lambda r: [dict(x, late="yes", from_steps="w.1") if x["id"] == "P2" else x for x in r], "W3",
         "a late path with one step"),
        ("paths", lambda r: [dict(x, evidence="tries/nowhere.csv") if x["verdict"] == "tried" else x for x in r], "W4",
         "a tried path with no evidence"),
        ("roots", lambda r: [dict(x, first_try="P99") if x["root"] == "device" else x for x in r], "W5",
         "a root whose first try is not a path"),
        ("steps", lambda r: [dict(x, hardware_change="") if x["id"] == "w.3" else x for x in r], "W6",
         "a step with no hardware side"),
        ("gaps", lambda r: [x for x in r if x["kind"] != "dom"], "W7", "a host reason with no gap row"),
        ("curation_steps", lambda r: r + [dict(r[0], id="c.99")], "W8", "a curation step outside its tree"),
        ("lens", lambda r: r + [dict(r[0], item="P99", kind="path")], "W9", "a lens row naming no path"),
        ("responsible", lambda r: [dict(x, first_step="") if x["id"] == "R5" else x for x in r], "W10",
         "a responsible-Derpish gap with no first step"),
        ("responsible", lambda r: [dict(x, ours_today="yes", evidence="") if x["id"] == "R3" else x for x in r], "W11",
         "a standard marked met with no evidence"),
        ("documents", lambda r: [dict(x, standards="D99") if x["kind"] == "code" else x for x in r], "W12",
         "a document kind naming no known standard"),
        ("documents", lambda r: [x for x in r if "D6" not in x["standards"]], "W12",
         "a documents standard no document kind names"),
    ]
    for name, change, code, what in cases:
        with broken(name, change):
            got = W.check()
        check(any(f.startswith(code) for f in got), "%s catches %s" % (code, what))


def test_lut():
    import lut as L
    check(L.main(20, write=False) == 0, "gate lookup: folds back to gate.csv's rows and agrees with the interpreter")
    import csv
    table = list(csv.DictReader(open(os.path.join(HERE, "tries", "lut", "table.csv"), encoding="utf-8")))
    gate = W.rd(os.path.join(L.KDIR, "gate.csv"))
    seq = [int(t["gate row"]) for t in table]
    runs = [g for i, g in enumerate(seq) if i == 0 or seq[i - 1] != g]
    check(runs == [int(float(g["order"])) for g in gate],
          "the folded table covers every gate row once, in gate order (a row meaning either of two facts takes two rules)")


if __name__ == "__main__":
    test_clean()
    test_breaks()
    test_lut()
    print("%d checks, %d failed" % (RAN[0], FAILED[0]))
    sys.exit(1 if FAILED[0] or not RAN[0] else 0)
