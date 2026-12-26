# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the on-the-fly chooser: the rows decide, receipts move the choice, a wrong rung is barred.
Run: python3 test_choose.py"""
import csv
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import choose as C

FAILS = []


def check(name, ok, detail=""):
    print("%s %s %s" % ("ok  " if ok else "FAIL", name, detail))
    if not ok:
        FAILS.append(name)


def spec(cols):                      # the "interpreter": is the value over 10
    return [v > 10 for v in cols["v"]]


def wrong(cols):                     # a fast rung with an off-by-one
    return [v >= 10 for v in cols["v"]]


def make(tmp, runners, rungs=None, rules=None):
    """A Chooser over copies of the rows, so a test can change a row."""
    d = os.path.join(tmp, "rows%d" % len(os.listdir(tmp)))
    os.makedirs(d)
    for f in ("rungs.csv", "rules.csv"):
        shutil.copy(os.path.join(HERE, f), d)
    for f, edit in (("rungs.csv", rungs), ("rules.csv", rules)):
        if edit:
            r = list(csv.DictReader(open(os.path.join(d, f))))
            r = edit(r)
            with open(os.path.join(d, f), "w", newline="") as fh:
                w = csv.DictWriter(fh, list(r[0]), lineterminator="\n")
                w.writeheader()
                w.writerows(r)
    old = C.HERE
    C.HERE = d
    try:
        ch = C.Chooser(runners, lambda r: True, os.path.join(d, "m.csv"))
    finally:
        C.HERE = old
    ch._needs = {k: True for k in ("python", "cmd:clang py:numpy", "py:duckdb py:pandas py:numpy")}
    return ch


def cols(n):
    return {"v": [i % 23 for i in range(n)]}


def main():
    tmp = tempfile.mkdtemp()
    fast = {"interpret": spec, "c": spec, "duckdb": spec}

    # c1: small batches stay on the interpreter (no build worth paying); big ones go to C after a shadow run
    # (from the seeds: the toy spec here is far faster than the real interpreter, so its timings would win)
    ch = make(tmp, fast)
    r_small = ch.choose("p", 10)[0]["rung"]
    _, r_big, why = ch.run("p", cols(500000), spec)
    check("c1 small runs on the interpreter, big on c", r_small == "interpret" and r_big == "c", "%s %s" % (r_small, r_big))
    check("c2 a new rung earns trust first", any("earned trust" in w for w in why))

    # c3: a rung that disagrees is barred, the answer is still the spec's, and the bar is a receipt that sticks
    ch = make(tmp, {"interpret": spec, "c": wrong, "duckdb": spec},
              rungs=lambda r: [x for x in r if x["rung"] != "duckdb"])
    out, r, why = ch.run("p", cols(500000), spec)
    check("c3 a wrong rung is barred and the spec answers", r == "interpret" and out == spec(cols(500000)), r)
    _, why2, _ = ch.choose("p", 500000)
    check("c4 the bar sticks on this machine", any("barred" in w for w in why2))

    # c5: change a seed row and the choice changes (the rows decide, not the code)
    ch = make(tmp, fast, rungs=lambda r: [dict(x, **({"build ms": "0"} if x["rung"] == "c" else {})) for x in r])
    pick, _, _ = ch.choose("p", 10)
    check("c5 a cheaper seed row moves the choice", pick["rung"] == "c", pick["rung"])

    # c6: drop the 'agrees here' rule row and no shadow run happens (the rule is only its row)
    ch = make(tmp, fast, rules=lambda r: [x for x in r if x["rule"] != "agrees here"])
    _, _, why = ch.run("p", cols(500000), spec)
    check("c6 removing a rule row removes the rule", not any("trust" in w for w in why))

    # c7: measurements beat seeds: a receipt saying c is slow here moves big batches off c
    ch = make(tmp, fast, rungs=lambda r: [x for x in r if x["rung"] != "duckdb"])
    ch.keep(subject="p", option="c", size=100000, ms="900000", answers="not_checked")
    ch.keep(subject="p", option="c", size=2000, ms="1", answers="witnessed_equal")
    pick, why, _ = ch.choose("p", 100000)
    check("c7 a slow receipt moves the choice", pick["rung"] == "interpret", "; ".join(why))

    # c8: receipts never cross machines
    ch.machine = "elsewhere/x/0"
    pick, _, _ = ch.choose("p", 100000)
    check("c8 another machine starts from the seeds", pick["rung"] == "c", pick["rung"])

    # c9: every receipt has the shared shape
    hdr = next(csv.reader(open(ch.path)))
    check("c9 receipts use the shared shape", hdr == C.FIELDS, ",".join(hdr))

    shutil.rmtree(tmp)
    print("%d failed" % len(FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
