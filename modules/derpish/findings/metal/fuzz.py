# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Harden the translations (Will, 2026-12-18 21:10Z: "make sure we've got the Derpish-translate-to-other-languages
... approach nice and hardened").

Random, well-typed Derpish programs are built from the words that have lowering rows. Each one runs on random
rows chosen to hit the edges: missing values, the ends of the 32-bit lane, zero and negative divisors, days
around 1970 and leap days, and blank, spaces-only and non-English text. Every program runs on every back end,
and each row is checked against the interpreter. A back end may hold a row the interpreter answers only when
the interpreter's own trace shows a lane edge (a step value outside 32 bits, or a fraction). Every other
difference is a failure, saved as rows in fuzz/failures.csv (seed, program steps, row, interpreter answer,
back-end answer) so it can be replayed. Deterministic per seed."""
import csv
import datetime as dt
import fractions
import os
import random
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import bits  # noqa: E402
import lower  # noqa: E402
import metal  # noqa: E402
import modern  # noqa: E402
import workbench  # noqa: E402

dl = lower.dl
SCOPE = "metal/fuzz"
LO, HI = -2**31, 2**31 - 1

# word -> (argument types, answer type). Types: n number, d day, t text, y yes/no, m month-like text (terminal)
SIGS = {
    "plus": (("n", "n"), "n"), "minus": (("n", "n"), "n"), "times": (("n", "n"), "n"),
    "smaller of": (("n", "n"), "n"), "larger of": (("n", "n"), "n"),
    "divided by": (("n", "n"), "n"), "out of": (("n", "n"), "n"),
    "at least": (("n", "n"), "y"), "is": (("n", "n"), "y"),
    "is before": (("d", "d"), "y"), "later of": (("d", "d"), "d"), "earlier of": (("d", "d"), "d"),
    "day before": (("d",), "d"),
    "month of": (("d",), "m"), "quarter of": (("d",), "m"), "year of": (("d",), "m"), "week of": (("d",), "m"),
    "is empty": (("t",), "y"), "not": (("y",), "y"),
    "both": (("y", "y"), "y"), "any of": (("y", "y"), "y"),
    "either": (("y", "n", "n"), "n"),
}
COLS = {"a": "n", "b": "n", "c": "n", "d": "d", "e": "d", "t": "t"}
EDGE_N = [0, 1, -1, 2, -2, 7, HI, LO, HI - 1, LO + 1, 2**16, -2**16, 46341, -46341]
EDGE_D = [dt.date(1970, 1, 1), dt.date(1969, 12, 31), dt.date(2000, 2, 29), dt.date(1900, 3, 1), dt.date(2100, 2, 28),
          dt.date(1999, 12, 31), dt.date(2024, 12, 30), dt.date(1904, 2, 29)]
TEXTS = ["", " ", "\t\n", "\u3000", "\u200b", "café", "日本語", "🐸", "שלום", "x", "X", "a,b", '"q"', "x "]


def words():
    """Only words that have a lowering row: the fuzz follows the rows, so a new row joins the fuzz by itself."""
    T = dl.Language()
    have = set(lower.lowering_rows(T))
    return {w: s for w, s in SIGS.items() if w in have}


def program(rnd, sigs, n_steps):
    """A random, well-typed program as step rows. Constants include the lane's edges."""
    steps = [{"name": "f_" + c, "word": "field", "args": 'row|"%s"' % c} for c in COLS]
    have = {"f_" + c: t for c, t in COLS.items()}
    for i in range(n_steps):
        options = [(w, s) for w, s in sigs.items() if all(any(t == a for t in have.values()) or a == "n" for a in s[0])]
        w, (args, out) = rnd.choice(sorted(options))
        picked = []
        for a in args:
            names = [k for k, t in have.items() if t == a]
            if a == "n" and (not names or rnd.random() < 0.25):
                picked.append(str(rnd.choice(EDGE_N + [rnd.randint(-50, 50)])))
            else:
                picked.append(rnd.choice(names))
        name = "s%d" % i
        steps.append({"name": name, "word": w, "args": "|".join(picked)})
        if out != "m":   # month-like answers are text: they end a chain
            have[name] = out
        last = name
    return steps, last


def rows(rnd, n):
    out = []
    for _ in range(n):
        r = {}
        for c, t in COLS.items():
            if rnd.random() < 0.1:
                r[c] = None
            elif t == "n":
                r[c] = rnd.choice(EDGE_N) if rnd.random() < 0.4 else rnd.randint(-1000, 1000)
            elif t == "d":
                r[c] = rnd.choice(EDGE_D) if rnd.random() < 0.4 else dt.date(1900, 1, 1) + dt.timedelta(days=rnd.randint(0, 73000))
            else:
                r[c] = rnd.choice(TEXTS)
        out.append(r)
    return out


def install(T, name, steps, gives):
    T.programs[(name, SCOPE)] = {"program": name, "scope": SCOPE, "takes": "row", "gives": gives, "says": name,
                                 "about": "fuzz", "source": "fuzz.py"}
    T.steps[(name, SCOPE)] = [dict(s, program=name, scope=SCOPE, step=str(i + 1)) for i, s in enumerate(steps)]


def edge(T, name, r):
    """True when the interpreter's own trace shows a value a 32-bit lane can't hold, or a hold of its own that a
    later word swallowed ('is one of' and 'is empty' read a held value as no or empty): a back end may hold it.
    The chips have one known plane, so they can't tell a lane edge from a real hold and keep both held (C53)."""
    trace = []
    try:
        dl.run(T, name, SCOPE, {"row": r}, trace=trace)
    except Exception:
        pass
    for _, _, v in trace:
        if isinstance(v, bool):
            continue
        if isinstance(v, dl.Held):
            return True
        if isinstance(v, int) and not LO <= v <= HI:
            return True
        if isinstance(v, (float, fractions.Fraction)) and v != int(v):
            return True
        if isinstance(v, (float, fractions.Fraction)) and not LO <= int(v) <= HI:
            return True
    return False


def answer(T, name, r):
    try:
        v = dl.run(T, name, SCOPE, {"row": r})
    except (TypeError, KeyError, AttributeError, ValueError, OverflowError):
        return "held"
    return "held" if isinstance(v, dl.Held) or v is None else v   # a missing answer (None) is held


def interpreter_holds():
    """True once the interpreter holds instead of raising or guessing on missing and fractional values (PR 525):
    out of(35.0, -1) is -35 there; older interpreters raise on the float."""
    try:
        return dl.OPS["out_of"](None, 35.0, -1) == -35
    except Exception:
        return False


def compare(T, name, data, targets, d):
    """Run one installed program on every target and compare row by row with the interpreter: yields (target,
    bad, held at a lane edge, [(row, interpreter, back end)...]) per target."""
    want = [answer(T, name, r) for r in data]
    prog = lower.Program(T, name, SCOPE, "row")
    for t in targets:
        if t == "c":
            lib, bd = metal.build(metal.to_c.CWriter(prog, "derpish").source(), "fz")
            yes, known, val, _ = metal.run_c(lib.derpish, prog, data)
            shutil.rmtree(bd, ignore_errors=True)
            pr = prog
        else:
            r = modern.run_target(t, T, name, SCOPE, "row", data, d, write=False)
            (yes, known, val), pr = r["planes"], r["prog"]
        kind = [s for s in pr.steps if s["name"] == pr.answer][0]["kind"]
        bad, edges, rows_bad = 0, 0, []
        for i, row in enumerate(data):
            try:
                got = pr.decode(kind, metal.bit(yes, i), metal.bit(known, i), int(val[i]))
            except (OverflowError, ValueError, KeyError) as e:
                got = "decode failed: %s" % e
            if got == want[i]:
                continue
            if got == "held" and edge(T, name, row):
                edges += 1
                continue
            bad += 1
            rows_bad.append((row, want[i], got))
        yield t, bad, edges, rows_bad


def run(seed=1, programs=40, n_rows=300, targets=("c",) + tuple(modern.TARGETS), steps=6):
    rnd = random.Random(seed)
    T = dl.Language()
    sigs = words()
    fails, summary = [], []
    d = tempfile.mkdtemp()
    try:
        for p in range(programs):
            st, last = program(rnd, sigs, rnd.randint(1, steps))
            name = "fuzz %d.%d" % (seed, p)
            install(T, name, st, last)
            data = rows(rnd, n_rows)
            for t, bad, edges, rows_bad in compare(T, name, data, targets, d):
                for row, w, g in rows_bad:
                    fails.append({"seed": seed, "program": name, "target": t,
                                  "steps": " ; ".join("%s=%s(%s)" % (s["name"], s["word"], s["args"]) for s in st[len(COLS):]),
                                  "row": repr(row), "interpreter": repr(w), "back end": repr(g)})
                summary.append({"seed": seed, "program": name, "target": t, "rows": n_rows, "bad": bad, "held at a lane edge": edges})
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return summary, fails


if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    summary, fails = run(seed, programs=int(sys.argv[2]) if len(sys.argv) > 2 else 40)
    print("%d program x target runs, %d bad rows" % (len(summary), len(fails)))
    with open(os.path.join(HERE, "fuzz", "failures.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["seed", "program", "target", "steps", "row", "interpreter", "back end"], lineterminator="\n")
        w.writeheader()
        w.writerows(fails)
