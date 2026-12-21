# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The primitives as Derpish's own foundation (Will, 2026-12-18 19:32Z: "let Derpish be naturally compatible with
the basic primitives so it contains the foundations needed to finish the process while not forcing every
language's specific way of handling those in").

Every per-row word now has a row in rows/lowering.csv written only in primitives (rows/primitives.csv), and each
language says how it does a primitive in one row of backends.csv. The programs in workbench/ use the words that
were lowered today (times, divided by, later of, earlier of, is before, day before, is empty, month/quarter/year/
week of, always). Each runs on C, Rust, WebAssembly, ARM NEON, ARM SVE2 and DuckDB and is checked row by row
against the interpreter. A target may hold a row the interpreter answers only at a lane edge (a product too big
for 32 bits, a fraction); it may never give a different answer. Writes workbench/results.csv."""
import csv
import datetime as dt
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
import to_6502  # noqa: E402

dl = lower.dl
SCOPE = "metal/workbench"


def language():
    """The core language plus the workbench programs (rows in workbench/), which stay out of the core rows."""
    T = dl.Language()
    for r in csv.DictReader(open(os.path.join(HERE, "workbench", "programs.csv"), encoding="utf-8")):
        T.programs[(r["program"], r["scope"])] = r
    for r in csv.DictReader(open(os.path.join(HERE, "workbench", "steps.csv"), encoding="utf-8")):
        T.steps.setdefault((r["program"], r["scope"]), []).append(r)
    return T


def programs():
    return [r["program"] for r in csv.DictReader(open(os.path.join(HERE, "workbench", "programs.csv"), encoding="utf-8")) if r["takes"] == "bill"]


def bills(n, seed=5, missing=0.05):
    """Invented bills with the edges on purpose: zero and negative members, products past 32 bits, days before
    1970 and far ahead, blank and spaces-only notes."""
    rnd = random.Random(seed)
    day = lambda: dt.date(1900, 1, 1) + dt.timedelta(days=rnd.randint(0, 200 * 365))
    out = []
    for _ in range(n):
        big = rnd.random() < 0.1
        r = {"visits": rnd.randint(0, 40) * (100000 if big else 1), "cents a visit": rnd.randint(-500, 90000),
             "members": rnd.choice([0, 1, 2, 3, 4, 5, 8, -2]), "due": day(), "paid": day(),
             "note": rnd.choice(["", "  ", "late fee", "paid in person", "x"])}
        for k in list(r):
            if rnd.random() < missing:
                r[k] = None
        out.append(r)
    return out


def own_rule(T, program, r):
    """For 'both' and 'any of': the answer their own rule gives (PR 524: a known no, or a known yes, decides even
    when the other side is held), from the interpreter's answers for each side on its own. None when the program
    is not one of these."""
    if program not in ("on time with a note", "on time or noted"):
        return None
    on_time = bits.interpreter(T, "paid on time", SCOPE, "bill", r)
    has_note = bool((r["note"] or "").strip())
    if program == "on time with a note":
        return False if (on_time is False or not has_note) else (True if on_time is True else "held")
    return True if (on_time is True or has_note) else (False if on_time is False else "held")


def score(T, prog, program, rows, yes, known, val):
    """agree, held, held at a lane edge, wrong, and 'decided': rows where the interpreter raised on a missing value
    (so held the whole program) but 'both' or 'any of' was decided by a known side, exactly as their own rule says."""
    kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
    agree = held = edge = wrong = decided = 0
    for i, r in enumerate(rows):
        want = bits.interpreter(T, program, SCOPE, "bill", r)
        got = prog.decode(kind, metal.bit(yes, i), metal.bit(known, i), int(val[i]))
        held += want == "held"
        if got == want:
            agree += 1
        elif got == "held":
            edge += 1
        elif want == "held" and got == own_rule(T, program, r):
            decided += 1
        else:
            wrong += 1
    return agree, held, edge, wrong, decided


def main(n=4000, targets=modern.TARGETS, write=True):
    T = language()
    rows = bills(n)
    out = []
    d = tempfile.mkdtemp()
    try:
        for program in programs():
            prog = lower.Program(T, program, SCOPE, "bill")
            lib, bd = metal.build(metal.to_c.CWriter(prog, "derpish").source(), metal.slug(program))
            yes, known, val, _ = metal.run_c(lib.derpish, prog, rows)
            shutil.rmtree(bd, ignore_errors=True)
            a, h, e, w, dd = score(T, prog, program, rows, yes, known, val)
            out.append({"program": program, "target": "c", "rows": n, "agree": a, "held": h, "held at a lane edge": e,
                        "decided by its own rule": dd, "wrong": w})
            for t in targets:
                r = modern.run_target(t, T, program, SCOPE, "bill", rows, d)
                a, h, e, w, dd = score(T, r["prog"], program, rows, *r["planes"])
                out.append({"program": program, "target": t, "rows": n, "agree": a, "held": h, "held at a lane edge": e,
                            "decided by its own rule": dd, "wrong": w})
            try:
                to_6502.run(prog, rows[:8])
                six = "runs"
            except (NotImplementedError, ValueError) as ex:
                six = "not on this rung: %s" % ex
            out.append({"program": program, "target": "6502", "rows": "", "agree": "", "held": "", "held at a lane edge": "", "decided by its own rule": "", "wrong": six})
    finally:
        shutil.rmtree(d, ignore_errors=True)
    if write:
        with open(os.path.join(HERE, "workbench", "results.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(out)
    return out


if __name__ == "__main__":
    for r in main():
        print(r)
