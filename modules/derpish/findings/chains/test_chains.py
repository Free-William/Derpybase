# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the chain check (standard R9): the repo's chains pass, and planted chains with a dead arm, a missing
part, an unknown name or too many tests are caught, from logic, from guarantee rows and from the implied rules.
The kernel gate's possible combinations match why-hard/tries/lut/implied.csv (read only).
Run: python3 test_chains.py   (exit 1 on any failure, or if no checks ran)"""
import contextlib
import csv
import io
import itertools
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chains as C  # noqa: E402

RUN = [0, 0]


def ok(cond, what):
    RUN[0] += 1
    if not cond:
        RUN[1] += 1
        print("FAIL", what)


def planted(steps, guarantees=(), known=(), stops=()):
    """Survey one invented steps file; return (results, problems)."""
    d = tempfile.mkdtemp()
    sp, gp = os.path.join(d, "steps.csv"), os.path.join(d, "guarantees.csv")
    with open(sp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(C.HEAD)
        for i, (name, word, args) in enumerate(steps, 1):
            w.writerow(["t", "test", i, name, word, args])
    with open(gp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["program", "scope", "if", "then", "why"])
        for a, b in guarantees:
            w.writerow(["t", "test", a, b, "planted"])
    with open(os.path.join(d, "programs.csv"), "w", encoding="utf-8") as f:
        f.write("program,scope,takes,gives\nt,test,row,answer\n")
    res = C.survey(files=[sp], guarantees_path=gp)
    f = C.rel(sp)
    kn = [{"file": f, "program": "t", "scope": "test", "arm": a, "why": "planted"} for a in known]
    st = [{"file": f, "program": "t", "scope": "test", "chain": c, "tests": "", "why": "planted"} for c in stops]
    return res, C.problems(res, kn, st)


INPUTS = [("a", "is", 'row|"a"'), ("b", "is", 'row|"b"'), ("p", "field", 'row|"p"'), ("q", "field", 'row|"q"')]


def main():
    # 1. the repo itself
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = C.main(["chains.py"])
    ok(code == 0, "the repo's chains pass the check: %s" % out.getvalue().strip())
    rows = list(csv.DictReader(open(os.path.join(HERE, "chains.csv"), encoding="utf-8")))
    ok(len(rows) >= 80, "chains.csv lists every chain (%d)" % len(rows))
    ok(all(r["complete"] == "yes" for r in rows), "every chain in the repo is complete")
    ok(any(r["program"] == "gate" and r["scope"] == "kernel/gate" for r in rows), "the kernel gate chain is checked")

    # 2. a planted dead arm: the inner chain re-tests what the outer already settled
    res, bad = planted([("p", "field", 'row|"p"'), ("inner", "either", 'p|"y"|"z"'), ("answer", "either", 'p|"x"|inner')])
    ok(res and res[0]["dead"] == ["inner.then"], "re-tested condition: inner.then is dead (%s)" % res[0]["dead"])
    ok(any("dead arm inner.then" in b for b in bad), "the check fails on the planted dead arm")
    _, bad = planted([("p", "field", 'row|"p"'), ("inner", "either", 'p|"y"|"z"'), ("answer", "either", 'p|"x"|inner')],
                     known=["inner.then"])
    ok(bad == [], "a dead arm listed in known.csv with a why passes (%s)" % bad)

    # 3. through not and both
    res, _ = planted([("p", "field", 'row|"p"'), ("q", "field", 'row|"q"'), ("np", "not", "p"), ("pq", "both", "p|q"),
                      ("inner", "either", 'np|"y"|"z"'), ("answer", "either", 'pq|inner|"x"')])
    ok(res[0]["dead"] == ["inner.then"], "not and both are opened up: after both(p, q), not p is settled (%s)" % res[0]["dead"])
    res, _ = planted([("p", "field", 'row|"p"'), ("q", "field", 'row|"q"'),
                      ("inner", "either", 'q|"y"|"z"'), ("answer", "either", 'p|inner|"x"')])
    ok(res[0]["dead"] == [] and res[0]["status"] == "ok", "independent tests leave every arm alive")

    # 4. dead only given a guarantee row
    steps = [("p", "field", 'row|"p"'), ("q", "field", 'row|"q"'), ("inner", "either", 'q|"y"|"z"'),
             ("answer", "either", 'p|"x"|inner')]
    res, _ = planted(steps)
    ok(res[0]["dead"] == [], "without a guarantee, q after not p is alive")
    res, bad = planted(steps, guarantees=[("q", "p")])
    ok(res[0]["dead"] == ["inner.then"], "with 'if q then p', q after not p is dead (%s)" % res[0]["dead"])
    res, _ = planted(steps[:3] + [("answer", "either", 'p|inner|"x"')], guarantees=[("q", "not p")])
    ok(res[0]["dead"] == ["inner.then"], "with 'if q then not p', q after p is dead (%s)" % res[0]["dead"])

    # 5. implied rules: one value, threshold
    res, _ = planted(INPUTS[:2] + [("inner", "either", 'b|"both"|"a only"'), ("answer", "either", 'a|inner|"c"')])
    ok(res[0]["dead"] == ["inner.then"], "'row is a' and 'row is b' are never both yes (%s)" % res[0]["dead"])
    res, _ = planted([("big", "at least", "row|5"), ("some", "at least", "row|2"), ("inner", "either", 'some|"y"|"n"'),
                      ("answer", "either", 'big|inner|"small"')])
    ok(res[0]["dead"] == ["inner.else"], "at least 5 settles at least 2 (%s)" % res[0]["dead"])
    res, _ = planted([("big", "at least", "row|5"), ("some", "at least", "row|2"), ("inner", "either", 'big|"y"|"n"'),
                      ("answer", "either", 'some|inner|"none"')])
    ok(res[0]["dead"] == [], "at least 2 does not settle at least 5")

    # 6. held when is a chain step too
    res, _ = planted([("p", "field", 'row|"p"'), ("inner", "held when", 'p|"v"|"note"'), ("answer", "either", 'p|inner|"x"')])
    ok(res[0]["dead"] == ["inner.else"], "held when under a yes test always holds (%s)" % res[0]["dead"])

    # 7. completeness: missing parts and unknown names
    _, bad = planted([("p", "field", 'row|"p"'), ("answer", "either", 'p|"x"')])
    ok(any("takes 3 parts" in b for b in bad), "an either with two parts is not complete")
    _, bad = planted([("answer", "either", 'nowhere|"x"|"y"')])
    ok(any("'nowhere'" in b for b in bad), "a test naming nothing known is not complete")
    _, bad = planted([("p", "field", 'row|"p"'), ("answer", "held when", 'p|"v"|nots')])
    ok(any("'nots'" in b for b in bad), "a held when whose note names nothing known (a typo) is not complete (%s)" % bad)
    _, bad = planted([("p", "field", 'row|"p"'), ("note", "field", 'row|"n"'), ("answer", "held when", 'p|"v"|note')])
    ok(bad == [], "a held when whose note is a step is complete (%s)" % bad)

    # 7b. mutants: take each logic word out of rules()['logic'] and a planted chain that needs it must change
    needs = {
        "not": [("p", "field", 'row|"p"'), ("np", "not", "p"), ("inner", "either", 'np|"y"|"z"'),
                ("answer", "either", 'p|inner|"x"')],
        "both": [("p", "field", 'row|"p"'), ("q", "field", 'row|"q"'), ("pq", "both", "p|q"),
                 ("inner", "either", 'p|"y"|"z"'), ("answer", "either", 'pq|inner|"x"')],
        "any of": [("p", "field", 'row|"p"'), ("q", "field", 'row|"q"'), ("pq", "any of", "p|q"),
                   ("inner", "either", 'p|"y"|"z"'), ("answer", "either", 'pq|"x"|inner')],
        "either": [("p", "field", 'row|"p"'), ("q", "field", 'row|"q"'), ("e", "either", 'p|q|""'),
                   ("inner", "either", 'p|"y"|"z"'), ("answer", "either", 'e|inner|"x"')],
    }
    dead = {"not": ["inner.then"], "both": ["inner.else"], "any of": ["inner.then"], "either": ["inner.else"]}
    real = C.rules
    ok(set(needs) == real()["logic"], "every logic word in rules.csv has a mutant here (%s)" % sorted(real()["logic"]))
    for word, steps in needs.items():
        res = [r for r in planted(steps)[0] if r["chain"] == "answer"]
        ok(res and res[0]["dead"] == dead[word], "%s is opened up: %s is dead (%s)" % (word, dead[word], res and res[0]["dead"]))
        C.rules = lambda w=word: dict(real(), logic=real()["logic"] - {w})
        try:
            res = [r for r in planted(steps)[0] if r["chain"] == "answer"]
        finally:
            C.rules = real
        ok(res and res[0]["dead"] == [], "mutant without %r is caught: the dead arm comes alive (%s)" % (word, res and res[0]["dead"]))

    # 8. the cap: over it, the chain needs a stops row; a stale stops or known row fails
    n = C.rules()["cap"] + 1
    big = [("t%d" % i, "field", 'row|"t%d"' % i) for i in range(n)]
    big += [("c%d" % i, "either", 't%d|"x%d"|%s' % (i, i, "c%d" % (i + 1) if i + 1 < n else '"end"')) for i in range(n)]
    res, bad = planted(big)
    ok(res[0]["status"] == "stop" and any("over the cap" in b for b in bad), "a chain over the cap fails without a stops row")
    _, bad = planted(big, stops=["c0"])
    ok(bad == [], "with a stops row it passes (%s)" % bad)
    _, bad = planted(steps, stops=["answer"], known=["answer.then"])
    ok(any("stops.csv row" in b for b in bad) and any("known.csv row" in b for b in bad), "stale rows fail")

    # 9. a dead arm planted in a copy of a real steps file: door's 'folder for' re-tests photo instead of paper
    src = os.path.join(C.ROOT, "modules", "derpish", "rows", "steps.csv")
    text = open(src, encoding="utf-8").read()
    line = 'folder for,door,4,not a photo,either,"paper|""Paperwork""|""stay"""'
    ok(line in text, "door's folder for chain is where the test expects it")
    d = tempfile.mkdtemp()
    cp = os.path.join(d, "steps.csv")
    open(cp, "w", encoding="utf-8").write(text.replace(line, line.replace('"paper|', '"photo|')))
    res = [r for r in C.survey(files=[cp]) if r["program"] == "folder for"]
    ok(res and res[0]["dead"] == ["not a photo.then"], "the planted re-test is a dead arm (%s)" % (res and res[0]["dead"]))
    ok(any("dead arm not a photo.then" in b for b in C.problems(res, [], [])), "and the check fails on it")

    # 10. the kernel gate: the same possible combinations as why-hard/tries/lut (read only)
    lut = os.path.join(C.ROOT, "modules", "timelines", "why-hard", "tries", "lut")
    imp = list(csv.DictReader(open(os.path.join(lut, "implied.csv"), encoding="utf-8")))
    names = ["bad", "reversed", "link", "no term", "approved", "typed", "fits", "disagree", "empty", "blank meant", "listed"]
    rules = [(names.index(r["if"]), names.index(r["then"].replace("not ", "")), r["then"].startswith("not ")) for r in imp]
    possible = sum(1 for b in itertools.product((0, 1), repeat=11)
                   if not any(b[x] and b[y] == (1 if neg else 0) for x, y, neg in rules))
    gate = next(r for r in rows if r["program"] == "gate")
    # tests the lut try doesn't list yet (kernel v0.3.7 added 'overlaps') have no guarantee rows, so each doubles it
    possible *= 2 ** max(0, int(gate["tests"]) - len(names))
    ok(int(gate["tries"]) == possible, "the gate's possible combinations match lut/implied.csv (%s vs %d)" % (gate["tries"], possible))

    print("%d checks, %d failed" % tuple(RUN))
    return 1 if RUN[1] or not RUN[0] else 0


if __name__ == "__main__":
    sys.exit(main())
