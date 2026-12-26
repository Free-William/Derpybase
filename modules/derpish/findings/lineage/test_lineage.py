# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for lineage per value (standard R2): every answer lists the rows that made it, and that list is exactly
what a brute-force check says contributed (leave each input row out and see whether the answer changes).

  1. Grouping programs from rows/programs.csv (count by month, count by slice, amount by month, amount per row by
     month) on many small random tables: lineage answers equal plain answers, and each answer's rows equal the
     leave-one-out rows.
  2. The kernel gate (findings/kernel): each row's answer names its own row and the gate row that fired, read from
     the either arms taken; every gate row before it is listed as not taken, in gate.csv's order.
  3. Mutants in rules.csv (a rule removed, a rule weakened or widened) are caught.
  4. The known gap (stops.csv): a row with amount 0 is in the lineage but not in leave-one-out, and nothing else.
  5. R1 by lookup: each answer's origins and learned_at are exactly those of its rows.

Run: python3 test_lineage.py [tables]   (exit 1 on any failure, or if no checks ran)"""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "kernel"))
import lineage as L  # noqa: E402

dl = L.dl
CHECKS = [0, 0]
SCOPE = "tables"
PROGRAMS = ["count by month", "count by slice", "amount by month", "amount per row by month"]


def check(ok, what):
    CHECKS[0] += 1
    if not ok:
        CHECKS[1] += 1
        print("  FAIL", what)


def table(rnd, n, zero=False):
    out = []
    used = set()
    for i in range(1, n + 1):
        year = 2025 if rnd.random() < 0.2 else 2026   # about a fifth fall outside the range and drop out
        cents = rnd.randint(1, 10**7)
        while cents in used:   # distinct amounts, so leaving a row out always moves a sum or a rate
            cents = rnd.randint(1, 10**7)
        used.add(cents)
        if zero and i == 1:
            cents = 0
        out.append(L.Row(i, {"day": "%d-%02d-%02d" % (year, rnd.randint(1, 4), rnd.randint(1, 28)),
                             "amount": "%d.%02d" % divmod(cents, 100), "kind": rnd.choice("ABC")},
                         origin=rnd.choice(["intake:a.csv", "intake:b.csv", "person:will"]),
                         learned_at="2026-12-%02d" % rnd.randint(1, 25)))
    return out


def brute(T, prog, rows):
    """{answer key: row ids whose removal changes that answer (or makes it vanish)}, from plain runs only."""
    full = dl.run(T, prog, SCOPE, {"rows": rows})
    made = {k: set() for k in full}
    for r in rows:
        less = dl.run(T, prog, SCOPE, {"rows": [x for x in rows if x is not r]})
        for k, v in full.items():
            if k not in less or less[k] != v:
                made[k].add(str(r.rid))
    return full, made


def lineage_rows(lin):
    return {k: set(L.rows_of(t)) for k, t in lin.items()}


def grouping(T, tables):
    rnd = random.Random(20261225)
    seen = 0
    for t in range(tables):
        rows = table(rnd, rnd.randint(1, 9))
        by_id = {str(r.rid): r for r in rows}
        for prog in PROGRAMS:
            full, made = brute(T, prog, rows)
            out, lin = L.run(T, prog, SCOPE, {"rows": rows})
            check(out == full, "%s table %d: lineage run gives the plain answer" % (prog, t))
            got = lineage_rows(lin)
            check(got == made, "%s table %d: rows %r, brute force %r" % (prog, t, got, made))
            for k in out:   # R1 by lookup
                want = sorted({(by_id[i].origin, by_id[i].learned_at) for i in made.get(k, ())})
                check(L.origins(lin[k], by_id) == want, "%s table %d %s: origins" % (prog, t, k))
            seen += len(out)
    return seen


def gate(T, n):
    import dkernel as D
    g = sorted(D.rows("gate.csv"), key=lambda r: float(r["order"]))
    order = [r["when"] for r in g]
    tests = {s["name"]: s["args"].split("|")[0] for s in T.steps[(D.PROGRAM, D.SCOPE)] if s["word"] == "either"}
    rnd = random.Random(7)
    fired_seen = set()
    for i in range(1, n + 1):
        f = {"bad bound": int(rnd.random() < 0.1), "from": rnd.randint(0, 9), "to": rnd.randint(0, 9),
             "link part": int(rnd.random() < 0.2), "term": rnd.choice(["missing", "approved", "approved", "proposed"]),
             "known type": int(rnd.random() < 0.9), "fits type": int(rnd.random() < 0.8),
             "versions": rnd.choice([1, 1, 1, 2]), "overlaps": int(rnd.random() < 0.1), "value": rnd.choice(["x", "OPEN", "", None]),
             "blank ok": rnd.randint(0, 1), "in domain": int(rnd.random() < 0.85)}
        row = L.Row("k%d" % i, f)
        plain = dl.run(T, D.PROGRAM, D.SCOPE, {"row": row})
        out, lin = L.run(T, D.PROGRAM, D.SCOPE, {"row": row})
        check(out == plain, "gate row %d: lineage run gives the plain answer" % i)
        check(L.rows_of(lin) == ["k%d" % i], "gate row %d: made by its own row only, got %r" % (i, L.rows_of(lin)))
        arms = {tests[r.split("/", 1)[1].rsplit("=", 1)[0]]: r.rsplit("=", 1)[1] for r in L.rules_of(lin)}
        yes = [w for w, a in arms.items() if a == "yes"]
        fired = yes[0] if yes else order[-1]
        check(len(yes) <= 1 and fired == out, "gate row %d: the arm taken names gate row %r, answer %r" % (i, fired, out))
        before = order[:order.index(fired)]
        check(sorted(w for w, a in arms.items() if a == "no") == sorted(before),
              "gate row %d: every gate row before %r is listed as not taken" % (i, fired))
        fired_seen.add(fired)
    check(len(fired_seen) >= 8, "gate: the random rows reach many gate rows (%d)" % len(fired_seen))
    return len(fired_seen)


def mutants(T):
    rnd = random.Random(99)
    tables = [table(rnd, rnd.randint(3, 8)) for _ in range(12)]
    base = L.rules()
    cases = [("count_each removed", "count by month", {k: v for k, v in base.items() if k != "count_each"}),
             ("count_each says none", "count by month", dict(base, count_each="none")),
             ("keep says union", "count by month", dict(base, keep="union")),
             ("group says union", "count by slice", dict(base, group="union")),
             ("add_up_each says none", "amount by month", dict(base, add_up_each="none")),
             ("divide_each says none", "amount per row by month", dict(base, divide_each="none")),
             ("either says union", "count by month", dict(base, either="union"))]
    caught = 0
    for what, prog, rr in cases:
        hit = False
        for rows in tables:
            _full, made = brute(T, prog, rows)
            try:
                _out, lin = L.run(T, prog, SCOPE, {"rows": rows}, rr)
            except L.LineageRuleMissing:
                hit = True
                break
            if lineage_rows(lin) != made:
                hit = True
                break
        check(hit, "mutant caught: %s" % what)
        caught += hit
    # either says none: the data rows still match (a kept row keeps its own row), but the rule is lost, so the
    # gate can no longer say which gate row fired
    import dkernel as D
    TK = D.language()
    row = L.Row("m", {"bad bound": 0, "from": 1, "to": 2, "link part": 0, "term": "missing", "known type": 1,
                      "fits type": 1, "versions": 1, "overlaps": 0, "value": "x", "blank ok": 0, "in domain": 1})
    out, lin = L.run(TK, D.PROGRAM, D.SCOPE, {"row": row}, dict(base, either="none"))
    hit = out == "no term" and not L.rules_of(lin)
    check(hit, "mutant caught: either says none (the gate loses which row fired)")
    return caught + hit, len(cases) + 1


def zero_gap(T):
    rnd = random.Random(5)
    for t in range(20):
        rows = table(rnd, 6, zero=True)
        rows[0]["day"] = "2026-02-10"   # in range, so it is used
        _full, made = brute(T, "amount by month", rows)
        _out, lin = L.run(T, "amount by month", SCOPE, {"rows": rows})
        got = lineage_rows(lin)
        diff = {k: got[k] ^ made.get(k, set()) for k in got if got[k] != made.get(k, set())}
        check(diff == {"2026-02": {"1"}} if len([r for r in rows if r["day"].startswith("2026-02")]) > 1 else diff == {},
              "zero gap table %d: the only difference is the zero row in its month (%r)" % (t, diff))


def run_all(n):
    T = dl.Language()
    answers = grouping(T, n)
    print("grouping: %d tables x %d programs, %d answers checked against leave-one-out" % (n, len(PROGRAMS), answers))
    import dkernel as D
    reached = gate(D.language(), 400)
    print("kernel gate: 400 rows, %d gate rows reached, the fired gate row read from the arms taken" % reached)
    caught, total = mutants(T)
    print("mutants: %d of %d caught" % (caught, total))
    zero_gap(T)
    import test_lineage_all_ops as TAO
    suite = unittest.defaultTestLoader.loadTestsFromModule(TAO)
    res = unittest.TestResult()
    suite.run(res)
    for _t, err in res.errors + res.failures:
        print(err)
    check(res.wasSuccessful() and res.testsRun > 0, "all-ops suite (%d tests, %d failures, %d errors)" % (
        res.testsRun, len(res.failures), len(res.errors)))
    print("%d checks, %d failed" % tuple(CHECKS))
    return CHECKS


class LineageTest(unittest.TestCase):
    """The same checks under unittest (the finish gate runs tests this way), on 20 tables."""

    def test_all(self):
        run, failed = run_all(20)
        self.assertGreater(run, 0)
        self.assertEqual(failed, 0)


def main():
    run, failed = run_all(int(sys.argv[1]) if len(sys.argv) > 1 else 60)
    sys.exit(1 if failed or not run else 0)


if __name__ == "__main__":
    main()
