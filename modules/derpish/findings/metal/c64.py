# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Runs the 6502 rung (to_6502.py) on the same programs as metal.py, checks every row against the Derpish
interpreter, and writes c64.csv plus asm/<program>.6502.asm. Timings are clock cycles, so they are exact and stay
in the rows: a C64 runs 985,248 cycles a second (PAL) or 1,022,727 (NTSC)."""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import bits  # noqa: E402
import lower  # noqa: E402
import metal  # noqa: E402
import to_6502  # noqa: E402

ROWS = 4000   # 500 groups of 8: the action roll's input then fills 22,500 of the C64's 64 KB


def main():
    T = lower.dl.Language(packs=bits.PACKS)
    res = []
    for program, scope, arg, mk in metal.CASES:
        rows = mk()[:ROWS]
        prog = lower.Program(T, program, scope, arg)
        got, info = to_6502.run(prog, rows)
        ref = [bits.interpreter(T, program, scope, arg, r) for r in rows]
        agree = sum(g == r for g, r in zip(got, ref))
        held = sum(r == "held" for r in ref)
        open(os.path.join(HERE, "asm", metal.slug(program) + ".6502.asm"), "w").write(
            "; Generated from DERPYBase Derpish rows by findings/metal/to_6502.py. Change the rows, not this.\n" + info["asm"] + "\n")
        cpr = info["cycles"] / ROWS
        res.append({"program": program, "rows": ROWS, "agree": agree, "held": held,
                    "code bytes": info["code bytes"], "instructions run": info["instructions"],
                    "cycles": info["cycles"], "cycles per row": round(cpr, 1),
                    "rows per second (PAL C64)": round(to_6502.PAL_HZ / cpr)})
    return res


if __name__ == "__main__":
    res = main()
    for r in res:
        print(r)
    with open(os.path.join(HERE, "c64.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(res[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(res)
