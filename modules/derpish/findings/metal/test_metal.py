# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the metal rungs (Will, 2026-12-18: take Derpish down to the CPU). Each rung must agree with the
Derpish interpreter row by row, held answers included, and must follow the rows: change a lowering row and the
machine code and its answers change with it."""
import csv
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import bits  # noqa: E402
import lower  # noqa: E402
import metal  # noqa: E402
import to_6502  # noqa: E402

RESULTS = []


def ok(good, what):
    RESULTS.append((good, what))
    print(("ok   " if good else "FAIL ") + what)


def m1_c_agrees(T):
    for program, scope, arg, mk in metal.CASES:
        rows = mk()[:2000]
        _, r = metal.check(T, program, scope, arg, rows)
        ok(r["agree"] == r["rows"], "C: %s agrees on %d/%d rows, %d held" % (program, r["agree"], r["rows"], r["held"]))


def m2_6502_agrees(T):
    for program, scope, arg, mk in metal.CASES:
        rows = mk()[:400]
        prog = lower.Program(T, program, scope, arg)
        got, info = to_6502.run(prog, rows)
        ref = [bits.interpreter(T, program, scope, arg, r) for r in rows]
        good = sum(g == w for g, w in zip(got, ref))
        ok(good == len(rows), "6502: %s agrees on %d/%d rows in %d cycles" % (program, good, len(rows), info["cycles"]))


def m3_rows_drive_the_metal():
    """Copy the rows, make 'at least' forget that its first side can be missing, and both rungs must change."""
    T0 = lower.dl.Language(packs=bits.PACKS)
    before = metal.to_c.CWriter(lower.Program(T0, "is a fair roll", "games/ironsworn/workshop", "roll"), "derpish").source()
    d = tempfile.mkdtemp()
    try:
        src = lower.dl.ROWS
        dst = os.path.join(d, "rows")
        shutil.copytree(src, dst)
        p = os.path.join(dst, "lowering.csv")
        rows = list(csv.DictReader(open(p, encoding="utf-8")))
        for r in rows:
            if r["word"] == "at least":
                r["yes"], r["known"] = "cmp_ge(x1; x2) & k2", "k2"
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        T = lower.dl.Language(packs=bits.PACKS)
        T.rows = dst
        prog = lower.Program(T, "is a fair roll", "games/ironsworn/workshop", "roll")
        src_c = metal.to_c.CWriter(prog, "derpish").source()
        ok(src_c != before, "a changed lowering row changes the generated C")
        rows_in = bits.rolls(400)
        got, _ = to_6502.run(prog, rows_in)
        ref = [bits.interpreter(T, "is a fair roll", "games/ironsworn/workshop", "roll", r) for r in rows_in]
        ok(sum(g == w for g, w in zip(got, ref)) < len(rows_in), "a changed lowering row changes the 6502's answers")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def m5_todays_targets(T):
    """Rust, WebAssembly, ARM64 (NEON and SVE2, under qemu) and DuckDB: each must agree row by row. A target whose
    tools are missing here is reported as skipped, never as passed."""
    import modern
    have = {"rust": shutil.which("rustc"), "wasm": shutil.which("node") and shutil.which("wasm-ld"),
            "arm64-neon": shutil.which("qemu-aarch64") and shutil.which("aarch64-linux-gnu-gcc"),
            "arm64-sve2": shutil.which("qemu-aarch64") and shutil.which("aarch64-linux-gnu-gcc")}
    try:
        import duckdb  # noqa: F401
        import pandas  # noqa: F401
        have["duckdb"] = True
    except ImportError:
        have["duckdb"] = False
    targets = [t for t in modern.TARGETS if have.get(t)]
    for t in modern.TARGETS:
        if t not in targets:
            print("skip %s: its tools are not installed here" % t)
    for r in modern.main(1000, targets):
        ok(r["agree"] == r["rows"], "%s on %s agrees on %d/%d rows, %d held" % (r["program"], r["target"], r["agree"], r["rows"], r["held"]))


def m4_glossary():
    g = list(csv.DictReader(open(os.path.join(HERE, "instructions.csv"), encoding="utf-8")))
    ok(all(r["plain meaning"] and r["why"] for r in g), "every instruction row says what it does and why (%d rows)" % len(g))
    used = set()
    for fn in os.listdir(os.path.join(HERE, "asm")):
        if fn.endswith(".6502.asm"):
            for ln in open(os.path.join(HERE, "asm", fn)):
                if ln.strip() and not ln.startswith(";") and not ln.strip().endswith(":"):
                    used.add(ln.split()[0])
    have = {r["instruction"] for r in g if r["family"] == "6502"}
    core = {"LDA", "CMP", "ROL", "AND", "ORA", "EOR", "ADC"}
    ok(core & used <= have, "the 6502 instructions the rungs lean on are glossed (%s)" % sorted((core & used) - have))


if __name__ == "__main__":
    T = lower.dl.Language(packs=bits.PACKS)
    m1_c_agrees(T)
    m2_6502_agrees(T)
    m3_rows_drive_the_metal()
    m4_glossary()
    m5_todays_targets(T)
    bad = sum(1 for g, _ in RESULTS if not g)
    print("%d/%d metal checks pass" % (len(RESULTS) - bad, len(RESULTS)))
    sys.exit(1 if bad else 0)
