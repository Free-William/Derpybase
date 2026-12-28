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

    # Force a new runner even at zero rows, independently of seed timings.
    def candidate(fn):
        ch = make(tmp, {"interpret": spec, "c": fn})
        ch.rungs = [dict(g, **{"build ms": "0", "call ms": "0"}) if g["rung"] == "c" else g
                    for g in ch.rungs if g["rung"] in ("interpret", "c")]
        return ch

    for n in (0, 1, C.SAMPLE - 1):
        ch = candidate(spec)
        out, rung, why = ch.run("tiny", cols(n), spec)
        reason = "too few rows to earn trust (%d of %d)" % (n, C.SAMPLE)
        check("tiny %d held without credit" % n,
              rung == "interpret" and out == spec(cols(n)) and
              any("Held" in w and reason in w for w in why) and
              not any(r["option"] == "c" for r in ch.receipts("tiny")))

    ch = candidate(spec)
    ch.keep(subject="p", option="c", size=1, ms="1", answers="witnessed_equal")
    _, rung, why = ch.run("p", cols(C.SAMPLE), spec)
    check("a legacy tiny receipt cannot vouch for a runner",
          rung == "c" and any("earned trust" in w for w in why))

    def broken(batch):
        raise RuntimeError("probe failed")

    for name, fn, reason in [
        ("short", lambda b: spec(b)[:-1], "length"),
        ("long", lambda b: spec(b) + [True], "length"),
        ("loose equality", lambda b: list(map(int, spec(b))), "disagreed"),
        ("exception", broken, "probe failed"),
    ]:
        for phase in ("shadow", "full") if name != "loose equality" else ("shadow",):
            ch = candidate(fn)
            if phase == "full":
                ch.keep(subject="p", option="c", size=C.SAMPLE, ms="1", answers="witnessed_equal")
            batch = cols(C.SAMPLE + 1)
            try:
                out, rung, why = ch.run("p", batch, spec)
            except RuntimeError as exc:
                check(name + " " + phase, False, str(exc))
                continue
            check(name + " " + phase, rung == "interpret" and out == spec(batch)
                  and any(reason in w and "Held" in w for w in why)
                  and not any(r["option"] == "c" and r["answers"] ==
                              ("witnessed_equal" if phase == "shadow" else "not_checked")
                              for r in ch.receipts("p")))

            barred = name != "exception"
            check(name + " " + phase + " bar policy",
                  any(row["answers"] == "witnessed_different" for row in ch.receipts("p")) == barred
                  and any("barred" in w for w in ch.choose("p", C.SAMPLE)[1]) == barred)

    batch = cols(C.SAMPLE)
    for name, expected, result in [
        ("string", ["A"] * C.SAMPLE, "A" * C.SAMPLE),
        ("dict", list(map(str, range(C.SAMPLE))), {str(i): "wrong" for i in range(C.SAMPLE)}),
        ("set", list(range(C.SAMPLE)), set(range(C.SAMPLE))),
        ("tuple", spec(batch), tuple(spec(batch))),
        ("nested list", [[True]] * C.SAMPLE, [[1]] * C.SAMPLE),
        ("nested tuple", [(True,)] * C.SAMPLE, [(1,)] * C.SAMPLE),
        ("nested value", [{"ok": True}] * C.SAMPLE, [{"ok": 1}] * C.SAMPLE),
        ("nested key", [{True: "ok"}] * C.SAMPLE, [{1: "ok"}] * C.SAMPLE),
        ("nested number", [[1]] * C.SAMPLE, [[1.0]] * C.SAMPLE),
    ]:
        ch = candidate(lambda b: result)
        out, rung, why = ch.run("p", batch, lambda b: expected)
        check(name + " mismatch bars", rung == "interpret" and out is expected
              and any("barred" in w for w in ch.choose("p", C.SAMPLE)[1])
              and not any(row["answers"] == "witnessed_equal" for row in ch.receipts("p")))

    ch = candidate(lambda b: tuple(spec(b)))
    ch.keep(subject="p", option="c", size=C.SAMPLE, ms="1", answers="witnessed_equal")
    out, rung, why = ch.run("p", batch, spec)
    check("trusted runner still owes a list", rung == "interpret" and out == spec(batch)
          and any("barred" in w for w in why))

    def zipped(b):
        return list(zip(*b.values()))

    for name, data, oracle, reason in [
        ("ragged", dict(batch, short=[1]), zipped, "column lengths"),
        ("short interpreter", batch, lambda b: spec(b)[:5], "interpreter returned 5"),
    ]:
        calls = []
        ch = candidate(lambda b: calls.append(b) or oracle(b))
        out, rung, why = ch.run("p", data, oracle)
        check(name + " holds without blame", not calls and out == oracle(data) and rung == "interpret"
              and any(reason in w for w in why) and not any(row["option"] == "c" for row in ch.receipts("p")))

    ch = candidate(spec)
    for answer in ("witnessed_equal", "not_checked"):
        ch.keep(subject="p", option="c", size="", ms="1", answers=answer)
    try:
        _, rung, why = ch.run("p", batch, spec)
        check("blank sizes cannot grant trust", rung == "c" and any("earned trust" in w for w in why))
    except ValueError as exc:
        check("blank sizes cannot grant trust", False, str(exc))

    shutil.rmtree(tmp)
    print("%d failed" % len(FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
