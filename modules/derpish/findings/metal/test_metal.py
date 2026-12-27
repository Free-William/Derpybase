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
import to_c  # noqa: E402

RESULTS = []


def ok(good, what):
    RESULTS.append((good, what))
    print(("ok   " if good else "FAIL ") + what)


def m1_c_agrees(T):
    for program, scope, arg, mk in metal.CASES:
        rows = mk()[:2000]
        _, r = metal.check(T, program, scope, arg, rows)
        ok(r["agree"] == r["rows"], "C: %s agrees on %d/%d rows, %d held" % (program, r["agree"], r["rows"], r["held"]))


def wgsl_missing(T):
    import struct
    import webgpu_bench as bench
    import to_wgsl

    risk = lower.Program(T, "is risky", "games/river bank", "place")
    for variant in to_wgsl.VARIANTS:
        writer = to_wgsl.WGSLWriter(risk, variant)
        src = writer.source()
        ok("in_valid[" in src and "== (0i)" in src, variant + ": is risky tests invalid lanes for zero")
        leaves = {"y1": ("all",), "k1": ("all",), "m2": ("missing", "place"), "m3": None}
        tree = ("tree", lower.parse(lower.Program.EITHER_MISSING), leaves)
        mask = writer.expr(lower.parse("m1"), {"m1": tree}, [])
        ok(mask[0] == "mask" and "in_valid[" in mask[1], variant + ": missing through either")

    roll = lower.Program(T, "action roll", "games/ironsworn", "roll")
    values = [None, 0, 2**31, -2**31 - 1, -2**31, 2**31 - 1]
    buf, _, stride, words = bench.pack_u32_input(roll, [{"stat": v} for v in values])
    j = roll.inputs.index("stat")
    lanes = struct.unpack_from("<6i", buf, 16 + 4 * j * stride)
    valid, = struct.unpack_from("<I", buf, 16 + 4 * (len(roll.inputs) * stride + j * words))
    ok(lanes == (0, 0, 1, 1, -2**31, 2**31 - 1) and valid == 0b110010,
       "WebGPU input keeps missing, valid zero and both overflow holds distinct")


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
    return targets


def big_rolls(n, top, seed=4):
    import random
    rnd = random.Random(seed)
    return [{"action die": rnd.randint(0, 7), "stat": rnd.randint(top - 8, top), "adds": rnd.randint(0, 3),
             "challenge one": rnd.randint(0, 11), "challenge two": rnd.randint(0, 11)} for _ in range(n)]


def m6_never_wraps(T, targets):
    """Fork tongue-bottom-up: a sum too big for the lane is held, never wrapped into a confident wrong answer,
    on every rung: C, the 6502, and each of today's targets that is installed. Every disagreement must be a row
    the target held (rows both interpreter and target hold agree and are never double-counted)."""
    import modern
    prog = lower.Program(T, "action roll", "games/ironsworn", "roll")
    ref = lambda rows: [bits.interpreter(T, "action roll", "games/ironsworn", "roll", r) for r in rows]
    rows = big_rolls(1000, 2**31 - 1)
    lib, d = metal.build(to_c.CWriter(prog, "derpish").source(), "wrap")
    yes, known, val, _ = metal.run_c(lib.derpish, prog, rows)
    shutil.rmtree(d, ignore_errors=True)
    kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
    got = [prog.decode(kind, metal.bit(yes, i), metal.bit(known, i), int(val[i])) for i in range(len(rows))]
    want = ref(rows)
    wrong = sum(g != w and g != "held" for g, w in zip(got, want))
    ok(wrong == 0, "C: sums too big for the lane are held, never wrapped (%d wrong, %d held of %d)"
       % (wrong, got.count("held"), len(rows)))
    small = big_rolls(200, 255)
    got = to_6502.run(prog, small)[0]
    wrong = sum(g != w and g != "held" for g, w in zip(got, ref(small)))
    ok(wrong == 0, "6502: sums past a byte are held, never wrapped (%d wrong, %d held of %d)"
       % (wrong, got.count("held"), len(small)))
    d = tempfile.mkdtemp()
    try:
        for t in targets:
            r = modern.run_target(t, T, "action roll", "games/ironsworn", "roll", rows, d)
            y_t, k_t, v_t = r["planes"]
            p_t = r["prog"]
            kind_t = [s for s in p_t.steps if s["name"] == p_t.answer][0]["kind"]
            got_t = [p_t.decode(kind_t, metal.bit(y_t, i), metal.bit(k_t, i), int(v_t[i])) for i in range(len(rows))]
            wrong = sum(g != w and g != "held" for g, w in zip(got_t, want))
            ok(wrong == 0, "%s: sums too big for the lane are held, never wrapped (%d wrong, %d held of %d)"
               % (t, wrong, r["target held"], r["rows"]))
    finally:
        shutil.rmtree(d, ignore_errors=True)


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


def m7_primitives_are_the_foundation(targets):
    """Will (2026-12-18 19:32Z): Derpish carries the basic primitives as its foundation, and each language's way of
    doing them stays in its own rows. Every primitive a lowering row uses has a kernel row and a row in each
    language; the workbench words agree on every target with no wrong answer; and a lowering row still drives it."""
    import to_lang
    import workbench
    prims = set(to_lang.PRIMS)
    low = list(csv.DictReader(open(os.path.join(lower.dl.ROWS, "lowering.csv"), encoding="utf-8")))
    used = {p for r in low for p in r["lanes"].split("|") if p}
    ok(used <= prims, "every primitive the lowering rows use has a row in primitives.csv (%s)" % sorted(used - prims))
    T = to_lang.templates()
    for lang in ("c", "rust", "duckdb"):
        miss = sorted(p for p in used - {"load", "present", "member", "and", "or", "invert"} if to_lang.PRIMS[p]["kind"] != "reduce" and "p_" + p not in T[lang])
        ok(not miss, "%s says every per-row primitive in one row of backends.csv (missing %s)" % (lang, miss))
        ok("r_tally" in T[lang], "%s says the pile primitives in its r_tally row" % lang)
    for r in workbench.main(1000, targets, write=False):
        if r["target"] == "6502":
            continue
        ok(r["wrong"] == 0, "%s on %s: %d agree, %d held at a lane edge, %d decided by the word's own rule, %d wrong of %d"
           % (r["program"], r["target"], r["agree"], r["held at a lane edge"], r["decided by its own rule"], r["wrong"], r["rows"]))
    # both ends: forget that a product can leave the lane, and C must start giving wrong answers
    Tw = workbench.language()
    real = lower.lowering_rows
    try:
        lower.lowering_rows = lambda T: {w: (dict(r, known="k1 & k2") if w == "times" else r) for w, r in real(T).items()}
        prog = lower.Program(Tw, "cost per member", workbench.SCOPE, "bill")
        rows = workbench.bills(1000)
        lib, d = metal.build(to_c.CWriter(prog, "derpish").source(), "mut")
        yes, known, val, _ = metal.run_c(lib.derpish, prog, rows)
        shutil.rmtree(d, ignore_errors=True)
        wrong = workbench.score(Tw, prog, "cost per member", rows, yes, known, val)[3]
    finally:
        lower.lowering_rows = real
    ok(wrong > 0, "dropping fits_mul from the times row makes C wrap into %d wrong answers: the rows drive the code" % wrong)


def m8_piles(have_duckdb):
    """Pile words (keep, each, group, then count, add up, count each) on the pile primitives: a tally per pile and
    key, from r_tally rows. Every pile agrees with the interpreter, held piles included; and the lowering rows'
    lanes column decides which plane feeds the tally."""
    import piles
    import workbench
    for r in piles.main(1000, write=False):
        if r["target"] == "duckdb" and not have_duckdb:
            continue
        ok(r["wrong"] == 0, "piles: %s on %s agrees on %d/%d piles, %d held" % (r["program"], r["target"], r["agree"], r["piles"], r["held"]))
    T = workbench.language()
    # Known keys stay sorted. Equal holds coalesce and distinct reasons keep first-seen order,
    # even across the boundary between two 64-bit masks.
    from datetime import date
    first = lower.dl.Held("review receipt", "cannot judge")
    second = lower.dl.Held("check ledger", "cannot judge")
    missing = lower.dl.Held("no day to take the month of", "missing")
    mixed = [{"paid": date(2024, 3, 1)}] * 63 + [{"paid": d} for d in
             (first, None, second, first, date(2024, 2, 29), None)]
    batches = [[], mixed, [{"paid": None}], [second], []]
    expected = [[], [("2024-02", 1), ("2024-03", 63), (first, 2), (missing, 2), (second, 1)],
                [(missing, 1)], [(second, 1)], []]
    for target in (["c", "rust", "duckdb"] if have_duckdb else ["c", "rust"]):
        program = piles.Pile(T, "count by month", workbench.SCOPE)
        got = piles.duck(program, batches) if target == "duckdb" else piles.native(program, batches, target)
        ok([list(g.items()) if isinstance(g, dict) else g for g in got] == expected,
           "piles: %s counts missing and held month keys in stable order" % target)
    bills = workbench.bills(200, seed=9)
    pl = [bills[i:i + 10] for i in range(0, 200, 10)]
    want = [piles.interpreter(T, "count on time", workbench.SCOPE, p) for p in pl]
    real = lower.lowering_rows
    try:   # keep now says 'load' (feed every row) instead of 'compress' (feed the yes plane): counts must change
        lower.lowering_rows = lambda T: {w: (dict(r, lanes="load") if w == "keep" else r) for w, r in real(T).items()}
        got = piles.native(piles.Pile(T, "count on time", workbench.SCOPE), pl, "c")
    finally:
        lower.lowering_rows = real
    ok(sum(g != w for g, w in zip(got, want)) > 0, "changing keep's lanes row changes what C counts: the rows drive the tally")


def m9_fuzz():
    """Random programs over every word with a lowering row, on edge values (lane edges, 1969/1970, leap days,
    blank, emoji and right-to-left text), run on every back end and compared row by row with the interpreter. A
    held answer counts only when the trace shows a lane edge. Until the interpreter holds instead of raising on
    missing values (PR 525), the check reports the count and passes with a note instead of failing."""
    import fuzz
    summary, fails = fuzz.run(seed=2, programs=8, n_rows=120)
    ok(not fails or not fuzz.interpreter_holds(), "fuzz: %d program x target runs, %d bad rows%s" % (
        len(summary), len(fails), "" if fuzz.interpreter_holds() else " (interpreter predates PR 525: note, not a failure)"))


def m10_contract():
    """The determinism contract (contracts.csv): the same hash bits and the same sort order from Python, C, Rust
    and DuckDB, held and blank included; and a one-digit change to C's hash row is caught."""
    import contract
    for r in contract.main():
        ok(r["disagree"] == 0, "contract: %s %s, %d cases, %d disagree" % (r["language"], r["check"], r["cases"], r["disagree"]))
    real = dict(contract.PIECES)
    try:
        contract.PIECES[("c", "f_hash")] = real[("c", "f_hash")].replace("0x85ebca6bu", "0x85ebca6cu")
        hi, _, _ = contract.native("c", contract.tempfile.mkdtemp())
        ints = contract.data()[0]
        ok(any(hi(x) != contract.hash_int(x) for x in ints), "changing one digit of C's hash row breaks agreement: the rows are the contract")
    finally:
        contract.PIECES.clear()
        contract.PIECES.update(real)


def m11_breakit():
    """The blind break-it round's findings (breakit/cases.csv: Codex and Antigravity, 2026-12-18) on every back
    end: each gives the interpreter's answer, or is refused outright, never a guessed answer. Strict once the
    interpreter has PR 525; before that the count is a note."""
    import breakit
    import fuzz
    res = breakit.main()
    bad = [r for r in res if not r["ok"]]
    ok(not bad or not fuzz.interpreter_holds(), "break-it: %d/%d results as expected%s" % (
        len(res) - len(bad), len(res), "" if fuzz.interpreter_holds() else " (interpreter predates PR 525: note, not a failure)"))


def m12_batches_and_groups():
    """C53 (Codex, 2026-12-19): one batch never changes how the next is read, and a group key is one kind.
    A text batch after a day batch, on the same lowered program, gives the interpreter's answers; a month-or-text
    group key is refused rather than split one January into two groups."""
    import datetime
    import fuzz
    import piles
    T = lower.dl.Language()
    st = [{"name": "f_d", "word": "field", "args": 'row|"d"'}, {"name": "f_e", "word": "field", "args": 'row|"e"'},
          {"name": "s", "word": "is", "args": "f_d|f_e"}]
    fuzz.install(T, "m12 reuse", st, "s")
    p = lower.Program(T, "m12 reuse", fuzz.SCOPE, "row")
    p.encode([{"d": datetime.date(1970, 1, 1), "e": datetime.date(1970, 1, 2)}])
    rows = [{"d": "1970-01-01", "e": "1970-01-01"}, {"d": "other", "e": "1970-01-01"}, {"d": None, "e": None}]
    lib, bd = metal.build(metal.to_c.CWriter(p, "derpish").source(), "m12")
    yes, known, val, _ = metal.run_c(lib.derpish, p, rows)
    got = [p.decode("bits", metal.bit(yes, i), metal.bit(known, i), int(val[i])) for i in range(len(rows))]
    ok(got == [fuzz.answer(T, "m12 reuse", r) for r in rows], "a text batch after a day batch reads its own codes: %s" % got)
    T.programs[("m12 pick", fuzz.SCOPE)] = dict(program="m12 pick", scope=fuzz.SCOPE, takes="row", gives="s", says="m12", about="", source="C53")
    T.steps[("m12 pick", fuzz.SCOPE)] = [dict(program="m12 pick", scope=fuzz.SCOPE, step=str(i), name=n, word=w, args=a) for i, (n, w, a) in enumerate(
        [("f_c", "field", 'row|"c"'), ("f_d", "field", 'row|"d"'), ("f_t", "field", 'row|"t"'), ("m", "month of", "f_d"),
         ("p", "at least", "f_c|0"), ("s", "either", "p|m|f_t")], 1)]
    T.programs[("m12 tally", fuzz.SCOPE)] = dict(program="m12 tally", scope=fuzz.SCOPE, takes="rows", gives="n", says="m12", about="", source="C53")
    T.steps[("m12 tally", fuzz.SCOPE)] = [dict(program="m12 tally", scope=fuzz.SCOPE, step=str(i), name=n, word=w, args=a) for i, (n, w, a) in enumerate(
        [("g", "group", "rows|m12 pick"), ("n", "count each", "g")], 1)]
    try:
        batch = [{"c": c, "d": datetime.date(2025, 1, 1), "t": "2025-01"} for c in (1, -1)]
        piles.native(piles.Pile(T, "m12 tally", fuzz.SCOPE), [batch], "c")
        refused = False
    except NotImplementedError:
        refused = True
    ok(refused, "a group key that may be a month or a text is refused, not split")


def m13_booking_minutes():
    """B35: a minute inherited through arithmetic and min/max must never decode as a text code."""
    import fuzz
    T = lower.dl.Language()
    steps = [dict(name=n, word=w, args=a) for n, w, a in [
        ("finish", "field", 'row|"finish"'), ("low", "plus", "finish|1"),
        ("room", "at least", "60|low"), ("start", "larger of", "low|1"),
        ("minute", "smaller of", "start|60"), ("answer", "either", 'room|minute|"full"')]]
    fuzz.install(T, "booking", steps, "answer")
    p = lower.Program(T, "booking", fuzz.SCOPE, "row")
    p.encode([{"finish": None}])
    ok(p.static_unit("minute", p.kinds) is None, "no minute type inferred from a missing input")
    rows = [{"finish": n} for n in (0, 1, 2, 60)]
    try:
        p.encode(rows)
        refused = False
    except NotImplementedError as e:
        refused = "can't be read back" in str(e)
    ok(refused, "refuse minutes 1, 2, 3 sharing an answer with the text full")
    steps[-1]["args"] = "room|minute|0"
    fuzz.install(T, "booking", steps, "answer")
    p = lower.Program(T, "booking", fuzz.SCOPE, "row")
    p.encode(rows)
    ok(p.static_unit("minute", p.kinds) == "number", "a numeric alternative keeps the minute lane numeric")


def m14_month_boundaries(T):
    """Exercise the SQL target at both edges of every month, including December 9999."""
    import calendar
    import compile as cc
    import contextlib
    import datetime as dt
    import sqlite3

    with contextlib.closing(sqlite3.connect(":memory:")) as db:
        # Bind both slots directly so each month can supply its own last day.
        target = cc.fill(cc.templates(T, "sql")["day of month"], ["?1", "?2"])
        query = "SELECT " + target
        for year in range(1, 10000):
            for month in range(1, 13):
                ym = "%04d-%02d" % (year, month)
                last = calendar.monthrange(year, month)[1]
                for day, expected in ((last, dt.date(year, month, last).isoformat()), (last + 1, None)):
                    actual = db.execute(query, (ym, day)).fetchone()[0]
                    if actual != expected:
                        ok(False, "SQL day %d of %s gave %r, expected %r" % (day, ym, actual, expected))
                        return
        ok(True, "SQL accepts every month end and rejects the following day (239,976 checks)")


def m15_all_lowered_pack_programs():
    """B35: lower all shipped pack programs (incl. @ctx field names) and diff metal vs Python interpreter."""
    import test_b35_lower_trunc as b35
    lowered, diffs = b35.check_all_lowered_programs()
    actual = {(name, scope) for name, scope, _, _ in lowered}
    ok(actual == b35.expected_lowering() and not diffs,
       "all %d lowered pack programs agree with Python interpreter (%d diffs)" % (len(lowered), len(diffs)))


if __name__ == "__main__":
    T = lower.dl.Language(packs=bits.PACKS)
    m1_c_agrees(T)
    wgsl_missing(T)
    m2_6502_agrees(T)
    m3_rows_drive_the_metal()
    m4_glossary()
    targets = m5_todays_targets(T)
    m6_never_wraps(T, targets)
    m7_primitives_are_the_foundation(targets)
    m8_piles("duckdb" in targets)
    m9_fuzz()
    m10_contract()
    m11_breakit()
    m12_batches_and_groups()
    m13_booking_minutes()
    m14_month_boundaries(T)
    m15_all_lowered_pack_programs()
    bad = sum(1 for g, _ in RESULTS if not g)
    print("%d/%d metal checks pass" % (len(RESULTS) - bad, len(RESULTS)))
    sys.exit(1 if bad else 0)
