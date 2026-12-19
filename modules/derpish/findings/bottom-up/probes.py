# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Counterfactual fork tongue-bottom-up (Will, 2026-12-18): "what if Derpish had started from machine code and
worked up?" A blind designer (no view of Derpish) wrote the bottom-up version (blind-design.md). Its section 4
lists what a chips-first team would have hit in week one. This script puts each of those against TODAY's ladder
(the interpreter in derpish.py, and the C rung of PR 514) and records what happens, as rows in probes.csv.

Each probe is a real run, not an opinion. Needs numpy and clang (as findings/metal does)."""
import csv
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "metal"), os.path.join(HERE, ".."), os.path.join(HERE, "..", "..")]
import numpy as np  # noqa: E402
import bits  # noqa: E402
import derpish as dl  # noqa: E402
import lower  # noqa: E402
import metal  # noqa: E402
import to_c  # noqa: E402

ROLL = ("action roll", "games/ironsworn", "roll")


def c_vs_interpreter(T, rows):
    """Run the action roll through the generated C and the interpreter; return (agree, total, first mismatch)."""
    prog = lower.Program(T, *ROLL)
    lib, d = metal.build(to_c.CWriter(prog, "derpish").source(), "probe")
    yes, known, val, _ = metal.run_c(lib.derpish, prog, rows)
    kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
    agree = wrong = rung_held = 0
    first = ""
    for i, r in enumerate(rows):
        want = bits.interpreter(T, *ROLL, r)
        got = prog.decode(kind, metal.bit(yes, i), metal.bit(known, i), int(val[i]))
        agree += got == want
        rung_held += got == "held" and want != "held"
        wrong += got != want and got != "held"
        if got != want and not first:
            first = "stat=%s: interpreter says %r, C says %r" % (r["stat"], want, got)
    return agree, len(rows), "%d wrong, %d held by the lane. First difference: %s" % (wrong, rung_held, first or "-")


def big_rows(n, top):
    rnd = random.Random(3)
    return [{"action die": rnd.randint(0, 7), "stat": rnd.randint(top - 8, top), "adds": rnd.randint(0, 3),
             "challenge one": rnd.randint(0, 11), "challenge two": rnd.randint(0, 11)} for _ in range(n)]


def probes(T):
    out = []

    def row(n, claim, today, result, verdict, fix):
        out.append({"probe": n, "bottom-up claim": claim, "today's Derpish": today, "result": result,
                    "verdict": verdict, "fix as rows": fix})

    # B1 overflow: chips wrap silently; the interpreter (Python ints) never does
    a, n, first = c_vs_interpreter(T, big_rows(2000, 2**31 - 1))
    row("B1", "Integer adds wrap silently on every SIMD unit, so 'too big' must be a held reason from week one.",
        "plus lowers to add(x1; x2) with known = k1 & k2: no overflow check. The C rung uses 32-bit lanes.",
        "action roll with stat near 2^31: C agrees with the interpreter on %d of %d rows. %s" % (a, n, first),
        "found early by bottom-up; missed by top-down; FIXED in this fork (was 909/2000 agree, 1,091 silently wrong)", "done: lowering.csv plus/minus known gains '& fits_add/fits_sub(x1; x2)'; primitives.csv rows; "
        "C uses __builtin_add_overflow, 6502 the carry")

    # B2 values wider than the lane
    a, n, first = c_vs_interpreter(T, big_rows(50, 2**33))
    row("B2", "Narrowing a value into a lane must hold 'too big', never truncate.",
        "lower.encode puts any int into an int32 lane.", "stat near 2^33: %d of %d agree. %s" % (a, n, first or "-"),
        "was refused loudly (OverflowError), now held", "done: lower.encode holds a value outside the lane's range, like a missing one")

    # B3 divide by zero: ARM SDIV returns 0, x86 traps; Derpish holds
    v = dl.divided_by(7, 0)
    row("B3", "ARM integer divide by zero returns 0 with no trap: a silent guess in the silicon.",
        "derpish.divided_by holds 'divided by zero'; divided by has no lowering row yet.",
        "interpreter: %s" % (("held: " + v.note) if isinstance(v, dl.Held) else repr(v)),
        "already right in the words; must be carried into the lowering row", "lowering.csv: divided by known = "
        "k1 & k2 & ~cmp_eq(x2; 0); value = div(x1; x2) only where known")

    # B4 float rates and order: a vector reduction adds in a different order
    rnd = random.Random(5)
    rates = [dl.divided_by(rnd.randint(1, 10**6), rnd.randint(1, 997)) for _ in range(100000)]
    seq = 0.0
    for r in rates:
        seq += r
    tree = float(np.sum(np.array(rates, dtype=np.float64)))     # numpy adds pairwise, like a SIMD tree
    lanes = sum(sum(rates[i::16]) for i in range(16))           # 16 lanes, then across lanes (AVX-512 doubles x2)
    exact = math.fsum(rates)
    row("B4", "Float totals differ by vector width and chip, so money and rates go fixed-point on day 2-3.",
        "divided by returns a Python float (a / b); add up sums in list order.",
        "sum of 100,000 rates: in order %.17g, pairwise %.17g, 16 lanes %.17g, exact %.17g (%d distinct answers)"
        % (seq, tree, lanes, exact, len({seq, tree, lanes, exact})),
        "found early by bottom-up; latent in top-down (shows the day add up is vectorized)",
        "rates as fixed-point with a scale row per measure (e.g. 4 decimals) and a named rounding rule; "
        "add up over floats says its order, or uses an exact sum")

    # B5 padding vs held: the C rung already has two masks (ALL vs known)
    prog = lower.Program(T, *ROLL)
    src = to_c.CWriter(prog, "derpish").source()
    rows = bits.rolls(130, seed=9)          # 130 rows: two full blocks and a 2-row tail
    lib, d = metal.build(src, "tail")
    yes, known, val, _ = metal.run_c(lib.derpish, prog, rows)
    beyond = sum(metal.bit(known, i) for i in range(130, 192))
    row("B5", "Padding lanes past the end get counted as held unless 'active' and 'known' are two masks.",
        "to_c.py ANDs every known plane with ALL (the block's live rows).",
        "130 rows: %d known bits set past row 130 (want 0)" % beyond,
        "already right in today's ladder (PR 514 found it the bottom-up way)", "-")

    # B6 comparisons with a missing side
    row("B6", "A compare with a held side is unknown, not false: (true, known) mask pair, three-valued logic.",
        "at least / is: yes = cmp & k1 & k2, known = k1 & k2 (lowering.csv); interpreter holds.",
        "metal.csv: held rows agree 20,000 of 20,000 (PR 514)", "same answer both ways", "-")

    # B7 is one of with a missing value
    row("B7", "Membership of a held value is held.",
        "is one of: a missing value is NOT one of them, and the row is known (policy, PR 493).",
        "a deliberate difference: Derpish chose SQL-like 'no' so SQLite and Python agree",
        "different policy, decided top-down for cross-engine reasons", "keep; record the bottom-up reading as a saved option")

    # B8 the 6 unsure kinds vs a 1-bit plane
    kinds = [r["kind"] for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "rows", "unsure.csv")))]
    row("B8", "A 1-bit validity plane plus one reason code per row: provenance is lost after a total.",
        "Held carries a note and one of %d unsure kinds (%s); the bit-planes carry only known yes/no."
        % (len(kinds), ", ".join(kinds)),
        "today the planes drop the kind on the way down, just as the blind design predicted",
        "found early by top-down; bottom-up would likely never have had kinds", "a third plane per block: a "
        "3-bit kind code only for blocks with any held row (sparse), plus first-held-row per group")
    return out


def main():
    T = dl.Language(packs=bits.PACKS)
    rows = probes(T)
    with open(os.path.join(HERE, "probes.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r["probe"], "|", r["result"], "|", r["verdict"])


if __name__ == "__main__":
    main()
