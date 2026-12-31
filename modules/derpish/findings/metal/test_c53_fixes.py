# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Regressions for the C53 + C66 metal-rungs audit (evidence/audits/2026-12-24-c53-metal-rungs-audit-antigravity-derpy.md).

The interpreter is the reference: a lowered program gives the interpreter's answer or refuses with
NotImplementedError. It never gives a different answer and never crashes with another exception.
Run with python3 test_c53_fixes.py; exits nonzero on any failure. Native checks (C, Rust) run only when a
compiler is on the path, and say so when skipped."""
import csv
import datetime as dt
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DERPISH = os.path.dirname(os.path.dirname(HERE))
for _p in (DERPISH, os.path.dirname(HERE), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import derpish as dl  # noqa: E402
import lower  # noqa: E402
from testkit import all_packs, expected_lowering  # noqa: E402
from test_b35_lower_trunc import eval_lowered_metal, sample_rows_for_program  # noqa: E402

RESULTS = []
SCOPE = "test/c53 audit"


def ok(good, what):
    RESULTS.append((bool(good), what))
    print(("ok   " if good else "FAIL ") + what)


def install(T, name, steps, gives, takes="row"):
    """A small program from (name, word, args) triples."""
    key = (name, SCOPE)
    T.programs[key] = {"program": name, "scope": SCOPE, "takes": takes, "gives": gives}
    T.steps[key] = [{"program": name, "scope": SCOPE, "step": str(i), "name": n, "word": w, "args": a}
                    for i, (n, w, a) in enumerate(steps, 1)]
    return name


def interp(T, name, scope, arg, row):
    """The interpreter's answer as the metal decoder writes it: a hold (or an error the run holds) is 'held'."""
    try:
        # All callers supply synthetic probes, including the shipped-program sweep.
        v = dl.run(T, name, scope, {arg: row}, data="sandbox")
    except (TypeError, KeyError, AttributeError, ValueError, OverflowError):
        return "held"
    return "held" if isinstance(v, dl.Held) or v is None else v


def same(a, b):
    return a == b and type(a) is type(b)


def metal_or_refuse(T, name, rows, scope=SCOPE, arg="row"):
    """('refused', why) | ('crash', why) | ('answers', [..]) for the shared lowering, evaluated exactly."""
    try:
        lp = lower.Program(T, name, scope, arg)
        return "answers", eval_lowered_metal(lp, rows)
    except NotImplementedError as e:
        return "refused", str(e)
    except Exception as e:  # noqa: BLE001 - the point is that nothing else escapes
        return "crash", "%s: %s" % (type(e).__name__, e)


def agrees_or_refuses(T, name, rows, what, scope=SCOPE, arg="row", must_refuse=False):
    want = [interp(T, name, scope, arg, r) for r in rows]
    how, got = metal_or_refuse(T, name, rows, scope, arg)
    if how == "refused":
        ok(True, "%s: refused (%s)" % (what, got))
    elif how == "crash":
        ok(False, "%s: crashed %s" % (what, got))
    else:
        good = not must_refuse and len(got) == len(want) and all(same(g, w) for g, w in zip(got, want))
        ok(good, "%s: metal %r, interpreter %r" % (what, got, want))


def language():
    T = dl.Language()
    T.context[SCOPE, "cutoff"] = {"kind": "day", "value": "2024-02-29"}
    return T


# ---- LOW-2: a day or a week is a date in the interpreter, never equal to a written text --------------------------
def low2():
    T = language()
    days = [{"d": dt.date(2024, 1, 15)}, {"d": dt.date(2024, 1, 17)}, {"d": None}]
    agrees_or_refuses(T, install(T, "low2 week", [("d", "field", 'row|"d"'), ("w", "week of", "d"),
                                                  ("s", "is", 'w|"2024-01-15"')], "s"), days,
                      "LOW-2 is(week of(d), \"2024-01-15\")")
    agrees_or_refuses(T, install(T, "low2 ctx", [("s", "is", '@cutoff|"2024-02-29"')], "s"), [{}],
                      "LOW-2 is(@cutoff, \"2024-02-29\")")
    agrees_or_refuses(T, install(T, "low2 day before", [("d", "day before", "@cutoff"),
                                                        ("s", "is", 'd|"2024-02-28"')], "s"), [{}],
                      "LOW-2 is(day before(@cutoff), \"2024-02-28\")")
    agrees_or_refuses(T, install(T, "low2 field", [("d", "field", 'row|"d"'), ("s", "is", '"2024-02-29"|d')], "s"),
                      [{"d": dt.date(2024, 2, 29)}], "LOW-2 is(\"2024-02-29\", day field)")
    # Months, quarters and years are texts in the interpreter, so a written month still lowers and matches.
    name = install(T, "low2 month", [("d", "field", 'row|"d"'), ("m", "month of", "d"),
                                     ("s", "is", 'm|"2024-02"')], "s")
    rows = [{"d": dt.date(2024, 2, 29)}, {"d": dt.date(2024, 3, 1)}]
    how, got = metal_or_refuse(T, name, rows)
    ok(how == "answers" and got == [True, False], "LOW-2 a written month still lowers: %s %r" % (how, got))


# ---- LOW-3: yes/no is not a whole number ------------------------------------------------------------------------
def low3():
    T = language()
    rows = [{"a": True}, {"a": False}, {"a": 1}, {"a": 0}]
    agrees_or_refuses(T, install(T, "low3 field", [("a", "field", 'row|"a"'), ("s", "is", "a|1")], "s"), rows,
                      "LOW-3 is(field a, 1) with yes/no rows")
    agrees_or_refuses(T, install(T, "low3 direct", [("s", "is", "it|0")], "s", "it"), [False, True, 0],
                      "LOW-3 is(it, 0) with yes/no", arg="it")
    agrees_or_refuses(T, install(T, "low3 plus", [("a", "field", 'row|"a"'), ("s", "plus", "a|1")], "s"),
                      [{"a": True}], "LOW-3 plus(yes, 1)")
    # The shipped program the audit named.
    P = dl.Language(packs=all_packs())
    for (pn, sc), p in sorted(P.programs.items()):
        if pn == "on the beat" and sc.startswith("music/electronic"):
            arg = p["takes"].split("|")[0]
            agrees_or_refuses(P, pn, [False, True, 0, 4], "LOW-3 music/electronic::on the beat(False)", sc, arg)


# ---- LOW-5: a field reads a row, a direct argument is the value itself ------------------------------------------
def low5():
    T = language()
    agrees_or_refuses(T, install(T, "low5 direct", [("s", "is", "it|6")], "s", "it"),
                      [{"die": 6}, {"it": 6}, 6], "LOW-5 is(it, 6) given rows", arg="it")
    agrees_or_refuses(T, install(T, "low5 field", [("a", "field", 'row|"a"'), ("s", "plus", "a|1")], "s"),
                      [5, {"a": 5}], "LOW-5 plus(field a, 1) given a bare number")
    agrees_or_refuses(T, install(T, "low5 both", [("a", "field", 'row|"row"'), ("s", "is", "a|row")], "s"),
                      [{"row": 1}], "LOW-5 a field named like the argument, and the argument itself")
    P = dl.Language(packs=all_packs())
    for (pn, sc), p in sorted(P.programs.items()):
        if pn == "is a six":
            arg = p["takes"].split("|")[0]
            agrees_or_refuses(P, pn, [{"die": 6}, 6, 5], "LOW-5 %s::is a six({'die': 6})" % sc, sc, arg)


# ---- LOW-7: a datetime is not a day lane ------------------------------------------------------------------------
def low7():
    T = language()
    agrees_or_refuses(T, install(T, "low7", [("a", "field", 'row|"a"'), ("s", "month of", "a")], "s"),
                      [{"a": dt.datetime(2024, 1, 1, 12, 0)}], "LOW-7 month of(datetime)")


# ---- LOW-8: always ignores its argument, and needs exactly one -----------------------------------------------
def low8():
    T = language()
    name = install(T, "low8", [("s", "always", "it")], "s", "it")
    rows = [[1, 2], 3.5, None, {"x": 1}]
    how, got = metal_or_refuse(T, name, rows, arg="it")
    want = [interp(T, name, SCOPE, "it", r) for r in rows]
    ok(how == "answers" and got == want, "LOW-8 always(it) on any value: %s %r vs %r" % (how, got, want))
    agrees_or_refuses(T, install(T, "low8 none", [("s", "always", "")], "s", "it"), [1],
                      "LOW-8 always() with no argument", arg="it", must_refuse=True)


# ---- LOW-6 + sweep: every shipped program lowers or refuses; lowered ones match on sample rows -------------------
def probes(rows):
    """Wrong-shape and wrong-kind batches built from a program's sample rows. Absent keys are left to PR 769."""
    out = [rows]
    if rows and isinstance(rows[0], dict):
        cols = sorted({c for r in rows for c in r})
        out.append([{c: True for c in cols}, {c: False for c in cols}])
        out.append([{c: dt.datetime(2024, 2, 29, 9) for c in cols}])
        out.append([7, "x"])
    else:
        out.append([True, False])
        out.append([{"x": 1}, [1]])
    return out


def sweep():
    T = dl.Language(packs=all_packs())
    counts = {"lowered": 0, "refused": 0, "crashed": 0}
    bad = []
    lowered = set()
    for (pn, sc), p in sorted(T.programs.items()):
        takes = p["takes"].split("|") if p["takes"] else []
        arg = takes[0] if takes else "row"
        try:
            lp = lower.Program(T, pn, sc, arg, data="sandbox")
        except NotImplementedError:
            counts["refused"] += 1
            continue
        except Exception as e:  # noqa: BLE001
            counts["crashed"] += 1
            bad.append("%s::%s lowering crashed %s: %s" % (sc, pn, type(e).__name__, e))
            continue
        counts["lowered"] += 1
        lowered.add((pn, sc))
        for rows in probes(sample_rows_for_program(T, pn, sc, arg)):
            want = [interp(T, pn, sc, arg, r) for r in rows]
            try:
                got = eval_lowered_metal(lp, rows)
            except NotImplementedError:
                continue
            except Exception as e:  # noqa: BLE001
                bad.append("%s::%s encode crashed %s: %s on %r" % (sc, pn, type(e).__name__, e, rows[:2]))
                continue
            wrong = [(r, g, w) for r, g, w in zip(rows, got, want) if not same(g, w)]
            if wrong:
                bad.append("%s::%s metal %r vs interpreter %r on %r" % (sc, pn, wrong[0][1], wrong[0][2], wrong[0][0]))
    if lowered != expected_lowering():
        bad.append("lowered pack coverage changed: %r" % sorted(lowered ^ expected_lowering()))
    for b in bad[:20]:
        print("     " + b)
    ok(not bad, "LOW-6 sweep over %d shipped programs: %s; %d problems"
       % (len(T.programs), ", ".join("%d %s" % (v, k) for k, v in counts.items()), len(bad)))
    return counts


# ---- BACK-1 / BACK-2: no overflow in the primitives, even on a held row's lane value ----------------------------
EXTREMES = [-719162, 2932896, -2**31, -2**31 + 1, -2**31 + 719467, -719468, -719469, -1, 0, 1, 19782, 2146764180, 2**31 - 719469,
            2**31 - 719468, 2**31 - 2, 2**31 - 1]


def civil_ym(z):
    """Python mirror of backends.csv civil_ym: days since 1970-01-01 -> year * 12 + month - 1. Exact for every real
    day; a lane past 2^30 days (only ever a held row's stand-in) is clamped first, as the templates do."""
    z = max(-2**30, min(2**30, z)) + 719468
    era = (z if z >= 0 else z - 146096) // 146097   # the C form truncates; z - 146096 makes it floor for z < 0
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    m = mp + 3 if mp < 10 else mp - 9
    return (yoe + era * 400 + (m <= 2)) * 12 + m - 1


def i32(x):
    x &= 0xFFFFFFFF
    return x - 2**32 if x & 0x80000000 else x


def day_week(a):
    """The C template's unsigned form, read back as an i32."""
    return i32(a - (i32(a + 3) % 7 + 7) % 7 if i32(a + 3) >= 0 else a - (-(-i32(a + 3) % 7) + 7) % 7)


def piece(lang, name):
    import to_lang
    return to_lang.templates()[lang][name]


def c_head():
    """The helpers at the top of every generated C kernel (civil_ym among them)."""
    return piece("c", "head")


def back2_c():
    cc = shutil.which("clang") or shutil.which("gcc")
    if not cc:
        print("skip BACK-2 C: no C compiler")
        return
    from string import Template
    week = Template(piece("c", "p_day_week")).substitute(a="v[i]")
    src = c_head() + "\n#include <stdio.h>\nint main(void) {\n    static const i32 v[] = {%s};\n" % ", ".join(
        "(i32)%dLL" % x for x in EXTREMES) + \
        "    for (unsigned i = 0; i < sizeof v / sizeof v[0]; i++) printf(\"%%d %%d\\n\", civil_ym(v[i]), %s);\n" % week + \
        "    return 0;\n}\n"
    d = tempfile.mkdtemp()
    try:
        c, exe = os.path.join(d, "t.c"), os.path.join(d, "t")
        open(c, "w").write(src)
        r = subprocess.run([cc, "-O1", "-fsanitize=undefined", "-fsanitize-trap=undefined", "-o", exe, c],
                           capture_output=True, text=True)
        if r.returncode:
            ok(False, "BACK-2 C helpers build with UBSan: %s" % r.stderr[-400:])
            return
        r = subprocess.run([exe], capture_output=True, text=True)
        got = [tuple(map(int, ln.split())) for ln in r.stdout.split("\n") if ln.strip()]
        want_ym = [civil_ym(x) for x in EXTREMES]
        ok(r.returncode == 0 and not r.stderr and [g[0] for g in got] == want_ym,
           "BACK-2 C civil_ym exact and free of undefined behaviour on %d extreme lane values (%s)"
           % (len(EXTREMES), (r.stderr or "clean")[:200].strip()))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def back2_rust():
    rustc = shutil.which("rustc")
    if not rustc:
        print("skip BACK-2 Rust: no rustc")
        return
    from string import Template
    head = piece("rust", "head")
    week = Template(piece("rust", "p_day_week")).substitute(a="x")
    src = "#![allow(dead_code, unused)]\n" + head + "\nfn main() {\n    let v: [i32; %d] = [%s];\n" % (
        len(EXTREMES), ", ".join("%di32" % x if x != -2**31 else "i32::MIN" for x in EXTREMES)) + \
        "    for &x in v.iter() { println!(\"{} {}\", civil_ym(x), %s); }\n}\n" % week
    d = tempfile.mkdtemp()
    try:
        rs, exe = os.path.join(d, "t.rs"), os.path.join(d, "t")
        open(rs, "w").write(src)
        r = subprocess.run([rustc, "-C", "overflow-checks=on", "-C", "debug-assertions=on", "-o", exe, rs],
                           capture_output=True, text=True)
        if r.returncode:
            ok(False, "BACK-2 Rust helpers build: %s" % r.stderr[-600:])
            return
        r = subprocess.run([exe], capture_output=True, text=True)
        got = [tuple(map(int, ln.split())) for ln in r.stdout.split("\n") if ln.strip()]
        ok(r.returncode == 0 and [g[0] for g in got] == [civil_ym(x) for x in EXTREMES],
           "BACK-2 Rust civil_ym and day_week run with overflow checks on extreme lane values (%s)"
           % (r.stderr.strip()[:200] or "no panic"))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def back1_duckdb():
    try:
        import duckdb
    except ImportError:
        print("skip BACK-1 DuckDB: no duckdb package")
        return
    from string import Template
    con = duckdb.connect()
    fits = Template(piece("duckdb", "p_fits_div")).substitute(a="a", b="b")
    week = Template(piece("duckdb", "p_day_week")).substitute(a="a")
    pairs = [(-2**31, -1), (-2**31, 1), (2**31 - 1, -1), (6, 3), (7, 2), (5, 0)]
    try:
        got = con.execute("SELECT %s FROM (SELECT CAST(a AS INTEGER) a, CAST(b AS INTEGER) b FROM "
                          "(VALUES %s) t(a, b))" % (fits, ", ".join("(%d, %d)" % p for p in pairs))).fetchall()
        want = [b != 0 and a % b == 0 and -2**31 <= a // b <= 2**31 - 1 for a, b in pairs]
        ok([g[0] for g in got] == want, "BACK-1 DuckDB fits_div on INT32_MIN %% -1 and friends: %r" % [g[0] for g in got])
    except Exception as e:  # noqa: BLE001
        ok(False, "BACK-1 DuckDB fits_div on INT32_MIN %% -1: %s" % e)
    try:
        con.execute("SELECT %s FROM (SELECT CAST(a AS INTEGER) a FROM (VALUES (%d), (%d)) t(a))"
                    % (week, 2**31 - 1, -2**31)).fetchall()
        ok(True, "BACK-1 DuckDB day_week on INT32 extremes does not overflow")
    except Exception as e:  # noqa: BLE001
        ok(False, "BACK-1 DuckDB day_week on INT32 extremes: %s" % e)



# ---- BACK-6: an empty one-of list lowers to a zero mask, once, for every back end ------------------------------
def native_c(lp, rows):
    """Answers from the generated C kernel, or None when no compiler/numpy."""
    cc = shutil.which("clang") or shutil.which("gcc")
    try:
        import metal
        import to_c
    except ImportError:
        return None
    if not cc:
        return None
    lib, d = metal.build(to_c.CWriter(lp, "derpish").source(), "c53", cc=cc, flags=("-O1",))
    try:
        yes, known, val, _ = metal.run_c(lib.derpish, lp, rows)
        kind = next(s["kind"] for s in lp.steps if s["name"] == lp.answer)
        return [lp.decode(kind, metal.bit(yes, i), metal.bit(known, i), int(val[i])) for i in range(len(rows))]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def native_duckdb(lp, rows):
    try:
        import duckdb
        import pandas  # noqa: F401 - lower.Program.frame() builds a DataFrame for DuckDB
        import to_sql
    except ImportError:
        return None
    t = lp.frame(rows)  # noqa: F841 - DuckDB reads the frame by its name
    out = duckdb.connect().execute(to_sql.duckdb_sql(lp)).fetchall()
    kind = next(s["kind"] for s in lp.steps if s["name"] == lp.answer)
    return [lp.decode(kind, y, k, v) for k, y, v in out]


def rust_builds(src):
    rustc = shutil.which("rustc")
    if not rustc:
        return None
    d = tempfile.mkdtemp()
    try:
        rs = os.path.join(d, "k.rs")
        open(rs, "w").write("#![allow(dead_code, unused)]\n" + src)
        r = subprocess.run([rustc, "--crate-type", "cdylib", "-O", "-o", os.path.join(d, "k.so"), rs],
                           capture_output=True, text=True)
        return r.returncode == 0 or r.stderr[-400:]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def back6():
    T = language()
    # No context kind makes an empty list today ("" reads as [""]), so the empty case is latent: it is made here
    # by a context kind only this test reads, to prove the one rewrite in lower.py covers every back end.
    T.context[SCOPE, "nothing"] = {"kind": "c53 empty", "value": ""}
    T.context[SCOPE, "smallest"] = {"kind": "numbers", "value": "-2147483648|7"}
    real = dl.ctx_value
    dl.ctx_value = lambda row: [] if row["kind"] == "c53 empty" else real(row)
    try:
        back6_cases(T)
    finally:
        dl.ctx_value = real


def back6_cases(T):
    import to_lang
    import to_wgsl
    for label, ctx in (("empty", "@nothing"), ("INT32_MIN", "@smallest")):
        name = install(T, "back6 " + label, [("a", "field", 'row|"a"'), ("s", "is one of", "a|" + ctx)], "s")
        rows = [{"a": 7}, {"a": -2**31}, {"a": None}, {"a": 3}] * 2
        want = [interp(T, name, SCOPE, "row", r) for r in rows]
        how, got = metal_or_refuse(T, name, rows)
        if how != "answers":
            ok(False, "BACK-6 %s list: lowering %s %s" % (label, how, got))
            continue
        ok(got == want, "BACK-6 %s list: lowered tree %r vs interpreter %r" % (label, got, want))
        lp = lower.Program(T, name, SCOPE, "row")
        c = native_c(lp, rows)
        if c is None:
            print("skip BACK-6 C: no compiler or numpy")
        else:
            ok(c == want, "BACK-6 %s list: C %r" % (label, c))
        r = rust_builds(to_lang.Writer(lp, "derpish", "rust").source())
        if r is None:
            print("skip BACK-6 Rust: no rustc")
        else:
            ok(r is True, "BACK-6 %s list: generated Rust builds (%s)" % (label, r))
        dk = native_duckdb(lp, rows)
        if dk is None:
            print("skip BACK-6 DuckDB: no duckdb")
        else:
            ok(dk == want, "BACK-6 %s list: DuckDB %r" % (label, dk))
        for variant in to_wgsl.VARIANTS:
            try:
                src = to_wgsl.WGSLWriter(lp, variant).source()
                ok(", )" not in src and "(, " not in src and "select(0u, 1u, )" not in src,
                   "BACK-6 %s list: %s has no empty call" % (label, variant))
            except NotImplementedError as e:
                ok(True, "BACK-6 %s list: %s refused (%s)" % (label, variant, e))
        try:
            import to_6502
        except ImportError:
            print("skip BACK-6 6502: no py65")
            continue
        try:
            got6, _ = to_6502.run(lp, rows)
            ok(all(same(g, w) or g == "held" for g, w in zip(got6, want)),
               "BACK-6 %s list: 6502 %r" % (label, got6))
        except NotImplementedError as e:
            ok(True, "BACK-6 %s list: 6502 refused (%s)" % (label, e))
        except Exception as e:  # noqa: BLE001
            ok(False, "BACK-6 %s list: 6502 crashed %s: %s" % (label, type(e).__name__, e))


# ---- BACK-5: the 6502 holds or refuses at the 8-bit edge, never crashes ---------------------------------------
def back5():
    try:
        import to_6502
    except ImportError:
        print("skip BACK-5: no py65")
        return
    T = language()
    cases = [
        ("bytes", [("a", "field", 'row|"a"'), ("s", "at least", "a|10")], [{"a": v} for v in (-1, 256, 9, 10, 255, 0, None, 3)]),
        ("blanks", [("a", "field", 'row|"a"'), ("s", "is empty", "a")], [{"a": v} for v in ("", " ", "\t", "\n", "x", None, "y", "")]),
        ("big constant", [("a", "field", 'row|"a"'), ("s", "at least", "a|300")], [{"a": v} for v in (1, 2, 3, 4, 5, 6, 7, 8)]),
    ]
    for label, steps, rows in cases:
        name = install(T, "back5 " + label, steps, "s")
        want = [interp(T, name, SCOPE, "row", r) for r in rows]
        try:
            got, _ = to_6502.run(lower.Program(T, name, SCOPE, "row"), rows)
            ok(all(same(g, w) or g == "held" for g, w in zip(got, want)),
               "BACK-5 6502 %s: %r vs interpreter %r (held only at the edge)" % (label, got, want))
        except NotImplementedError as e:
            ok(True, "BACK-5 6502 %s: refused (%s)" % (label, e))
        except Exception as e:  # noqa: BLE001
            ok(False, "BACK-5 6502 %s: crashed %s: %s" % (label, type(e).__name__, e))



# ---- PILE-1 / PILE-2: piles refuse what they don't lower, and mask explicit holds for every feed -------------------
def pile1():
    import piles
    T = dl.Language(packs=all_packs())
    counts = {"lowered": 0, "refused": 0, "crashed": 0}
    bad = []
    for (pn, sc) in sorted(T.programs):
        try:
            piles.Pile(T, pn, sc, data="sandbox")
            counts["lowered"] += 1
        except NotImplementedError:
            counts["refused"] += 1
        except Exception as e:  # noqa: BLE001
            counts["crashed"] += 1
            bad.append("%s::%s %s: %s" % (sc, pn, type(e).__name__, e))
    for b in bad[:5]:
        print("     " + b)
    ok(not bad, "PILE-1 piles.Pile over %d shipped programs: %s"
       % (len(T.programs), ", ".join("%d %s" % (v, k) for k, v in counts.items())))


def pile2():
    import piles
    import workbench
    T = workbench.language()
    rows = workbench.bills(40, seed=3)
    rows[1] = dict(rows[1], members=dl.Held("member count disputed"))
    rows[12] = dict(rows[12], visits=dl.Held("visits disputed"), due=dl.Held("due disputed"))
    rows[25] = dl.Held("the whole bill is held")
    groups = [rows[i:i + 10] for i in range(0, 40, 10)]
    targets = [t for t in ("c", "rust", "duckdb") if (t == "c" and (shutil.which("clang") or shutil.which("gcc")))
               or (t == "rust" and shutil.which("rustc")) or t == "duckdb"]
    for program in piles.PROGRAMS:
        want = [piles.interpreter(T, program, workbench.SCOPE, g) for g in groups]
        for target in targets:
            try:
                pp = piles.Pile(T, program, workbench.SCOPE)
                got = piles.duck(pp, groups) if target == "duckdb" else piles.native(pp, groups, target)
                good = got == want
                ok(good, "PILE-2 %s on %s with explicit holds agrees with the interpreter%s"
                   % (program, target, "" if good else ": %r vs %r" % (got, want)))
            except ImportError as e:
                print("skip PILE-2 %s on %s: %s" % (program, target, e))
            except NotImplementedError as e:
                # The keys feed already masks and replays holds; keep and each must too (the audit's PILE-2).
                ok(False, "PILE-2 %s on %s refused a batch with explicit holds (%s)" % (program, target, e))
            except Exception as e:  # noqa: BLE001
                ok(False, "PILE-2 %s on %s crashed %s: %s" % (program, target, type(e).__name__, e))



# ---- BACK-7: the blank-hash rule says what the code does; no panic across the C boundary; reentrant C sort -------
def back7():
    import contract
    rows = list(csv.DictReader(open(os.path.join(HERE, "contracts.csv"), encoding="utf-8")))
    blank = next(r for r in rows if r["area"] == "hash" and r["item"] == "blank")
    ok(contract.hash_text("") != contract.hash_text(" ") and "hashes as the empty text" not in blank["rule"],
       "BACK-7 contracts.csv blank rule matches hash_text: '' and ' ' differ, as in 'is' (%s)" % blank["rule"])
    rust_hash = contract.PIECES[("rust", "f_hash")]
    ok(".unwrap()" not in rust_hash, "BACK-7 Rust f_hash never unwraps inside extern \"C\"")
    ok("static const int *gi" not in contract.C_SORT and "static const" not in contract.C_SORT.split("void derpish_sort_int")[0]
       .replace("static int", ""), "BACK-7 C sort keeps no global state between calls")
    if not (shutil.which("clang") and shutil.which("rustc")):
        print("skip BACK-7 native contract run: needs clang and rustc")
        return
    d = tempfile.mkdtemp()
    try:
        _, _, sort_c = contract.native("c", d)
        _, ht, _ = contract.native("rust", d)
        vals = ["b", None, "a", "", "a", "c\x00d", "c"]
        ok(sort_c(vals, True) == contract.order(vals), "BACK-7 C text sort still matches the contract order")
        import ctypes
        lib = ctypes.CDLL(os.path.join(d, "h_rs.so"))
        lib.derpish_hash_text.restype = ctypes.c_uint32
        lib.derpish_hash_text.argtypes = [ctypes.c_char_p, ctypes.c_long]
        code = ("import ctypes,sys; l=ctypes.CDLL(sys.argv[1]); l.derpish_hash_text.restype=ctypes.c_uint32;"
                "l.derpish_hash_text(b'\\xff\\xfe', 2); print('alive')")
        r = subprocess.run([sys.executable, "-c", code, os.path.join(d, "h_rs.so")], capture_output=True, text=True)
        ok(r.returncode == 0 and "alive" in r.stdout and ht("café") == contract.hash_text("café"),
           "BACK-7 Rust hash survives bytes that are not UTF-8 and still matches on text (%s)" % (r.stderr.strip()[-120:] or "ok"))
    finally:
        shutil.rmtree(d, ignore_errors=True)



# ---- KERN-3: a rung is live only when everything its runner imports is there -------------------------------------
def kern3():
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "choose"))
    import choose
    rungs = {r["rung"]: r for r in csv.DictReader(open(os.path.join(os.path.dirname(HERE), "choose", "rungs.csv"),
                                                       encoding="utf-8"))}
    need = {k: set(rungs[k]["needs"].split()) for k in ("c", "duckdb")}
    ok({"cmd:clang", "py:numpy"} <= need["c"], "KERN-3 the c rung needs clang and numpy (dkernel.lanes): %s" % rungs["c"]["needs"])
    ok({"py:duckdb", "py:pandas", "py:numpy"} <= need["duckdb"],
       "KERN-3 the duckdb rung needs duckdb, pandas (lower.Program.frame) and numpy (dkernel.lanes): %s" % rungs["duckdb"]["needs"])
    ok(choose.needs_met("python cmd:sh") and not choose.needs_met("cmd:sh py:c53_no_such_package"),
       "KERN-3 needs_met requires every need in the list")



# ---- KERN-4: dkernel.admit numbers store rows and writes outcomes in the kernel's own order ----------------------
def kern4():
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "kernel"))
    import random
    import dkernel as D
    import test_dkernel as TD
    K = D.K

    def raw(conn):
        return {"store": conn.execute("SELECT * FROM store ORDER BY stmt_id").fetchall(),
                "holds": conn.execute("SELECT * FROM holds ORDER BY hold_id").fetchall(),
                "outcomes": conn.execute("SELECT * FROM outcomes ORDER BY rowid").fetchall()}

    def row(srow, ent, attr, value, source="crm"):
        return dict(source_row=srow, entity=ent, attr=attr, value=value, source=source, origin="observed")

    batches = [
        [row("r1", "e_zzz", "name", "old z"), row("r2", "e_mmm", "name", "old m")],
        # existing key (slow path) sorted before and after fresh keys, with holds in between
        [row("r3", "e_aaa", "name", "v1"), row("r4", "e_zzz", "name", "v2"), row("r5", "e_bbb", "status", "PAUSED"),
         row("r6", "e_ccc", "name", "v3"), row("r7", "e_mmm", "name", "v4"), row("r8", "e_ddd", "name", "")],
    ]
    rnd = random.Random(53)
    for i in range(12):   # and the messy batches test_dkernel uses
        batches.append(TD.batch(rnd, 100 + i, "messy" if i % 3 == 0 else "clean"))
    a, b = K.connect(), K.connect()
    for c in (a, b):
        K.stage(c, "dict", TD.dictionary())
        K.admit(c, "dict", "2026-01-01T00:00Z")
    T = D.language()
    first_bad = None
    for i, rows in enumerate(batches):
        at = "2026-02-%02dT00:00Z" % (i + 1)
        for c in (a, b):
            K.stage(c, "k4-%d" % i, rows)
        for c, fn in ((a, lambda c: K.admit(c, "k4-%d" % i, at)), (b, lambda c: D.admit(c, "k4-%d" % i, at, "interpret", T))):
            try:
                with __import__("contextlib").redirect_stdout(__import__("io").StringIO()):
                    fn(c)
            except K.Refusal:
                pass
        ra, rb = raw(a), raw(b)
        if ra != rb and first_bad is None:
            t = next(k for k in ra if ra[k] != rb[k])
            first_bad = (i, t, [x for x in ra[t] if x not in rb[t]][:1] or ra[t][:2], [x for x in rb[t] if x not in ra[t]][:1] or rb[t][:2])
    ok(first_bad is None, "KERN-4 dkernel.admit matches the kernel's store, holds and outcomes row for row, ids and order"
       " included, over %d batches%s" % (len(batches), "" if first_bad is None else ": batch %d %s kernel %r dkernel %r" % first_bad))


# ---- M1: absent and case-mismatched dict keys hold in encode(), never masquerade as plain None ------------------
def m1_absent_keys():
    T = language()
    T.context[SCOPE, "m1_pool"] = {"kind": "list", "value": "a|b"}
    p_empty = install(T, "m1 empty", [("x", "field", 'row|"x"'), ("s", "is empty", "x")], "s")
    p_eq = install(T, "m1 eq", [("x", "field", 'row|"x"'), ("y", "field", 'row|"y"'), ("s", "is", "x|y")], "s")
    p_in = install(T, "m1 in", [("x", "field", 'row|"x"'), ("s", "is one of", "x|@m1_pool")], "s")
    p_whole = install(T, "m1 whole", [("x", "whole number field", 'row|"x"'), ("s", "plus", "x|1")], "s")
    p_either = install(T, "m1 either", [
        ("x", "field", 'row|"x"'), ("y", "field", 'row|"y"'), ("c", "field", 'row|"c"'),
        ("p", "at least", "c|1"), ("e", "either", 'p|x|"z"'), ("s", "is", "e|y"),
    ], "s")
    cases = [
        ("is empty", p_empty, [{}, {"X": ""}, {"X": "hi"}, {"x": None}, {"x": ""}, {"x": "hi"}]),
        ("is(x, y)", p_eq, [{}, {"X": 1, "Y": 1}, {"x": None}, {"x": None, "y": None}, {"x": 1, "y": 1}, {"x": 1, "y": 2}]),
        ("is one of", p_in, [{}, {"X": "a"}, {"x": None}, {"x": "a"}, {"x": "c"}]),
        ("whole number field", p_whole, [{}, {"X": 5}, {"x": None}, {"x": 5}]),
        ("either + is", p_either, [
            {"y": None, "c": 5}, {"X": None, "y": None, "c": 5},
            {"x": None, "y": None, "c": 5}, {"x": "z", "y": "z", "c": 0},
        ]),
    ]
    for label, name, rows in cases:
        want = [interp(T, name, SCOPE, "row", r) for r in rows]
        how, got = metal_or_refuse(T, name, rows)
        ok(how == "answers" and len(got) == len(want) and all(same(g, w) for g, w in zip(got, want)),
           "M1 %s: metal %r vs interpreter %r" % (label, got, want))
        lp = lower.Program(T, name, SCOPE, "row")
        c_got = native_c(lp, rows)
        if c_got is not None:
            ok(len(c_got) == len(want) and all(same(g, w) for g, w in zip(c_got, want)),
               "M1 %s C: %r vs %r" % (label, c_got, want))
        dk_got = native_duckdb(lp, rows)
        if dk_got is not None:
            ok(len(dk_got) == len(want) and all(same(g, w) for g, w in zip(dk_got, want)),
               "M1 %s DuckDB: %r vs %r" % (label, dk_got, want))
    lp_e = lower.Program(T, p_empty, SCOPE, "row")
    vals, valid = lp_e.encode([{}, {"X": "a"}, {"x": None}, {"x": "a"}])["x"]
    ok(valid == [False, False, False, True] and vals[:3] == [1, 1, 0],
       "M1 encode marks absent/case-mismatch as (val=1, ok=False) and explicit None as (val=0, ok=False): %r %r"
       % (vals, valid))


# ---- M2: piles.Pile validates maker x reducer compatibility, inner kind, gives, and numeric sum unit -----------
def m2_pile_compat():
    import piles
    T = language()
    install(T, "m2_flag", [("x", "field", 'row|"x"'), ("ok", "at least", "x|1")], "ok")
    install(T, "m2_num", [("x", "field", 'row|"x"'), ("n", "plus", "x|1")], "n")
    install(T, "m2_raw", [("x", "field", 'row|"x"')], "x")
    install(T, "m2_month", [("d", "field", 'row|"d"'), ("m", "month of", "d")], "m")
    install(T, "m2_day", [("d", "field", 'row|"d"'), ("p", "day before", "d")], "p")
    install(T, "m2_text", [("x", "field", 'row|"x"'), ("t", "either", 'x|"a"|"b"')], "t")

    illegal = [
        ("each + count", [("m", "each", "rows|m2_num"), ("r", "count", "m")], "r"),
        ("group + count", [("m", "group", "rows|m2_month"), ("r", "count", "m")], "r"),
        ("keep + add up", [("m", "keep", "rows|m2_flag"), ("r", "add up", "m")], "r"),
        ("group + add up", [("m", "group", "rows|m2_month"), ("r", "add up", "m")], "r"),
        ("keep + count each", [("m", "keep", "rows|m2_flag"), ("r", "count each", "m")], "r"),
        ("each + count each", [("m", "each", "rows|m2_num"), ("r", "count each", "m")], "r"),
        ("keep(col) + count", [("m", "keep", "rows|m2_num"), ("r", "count", "m")], "r"),
        ("each(bits) + add up", [("m", "each", "rows|m2_flag"), ("r", "add up", "m")], "r"),
        ("group(bits) + count each", [("m", "group", "rows|m2_flag"), ("r", "count each", "m")], "r"),
        ("each(month) + add up", [("m", "each", "rows|m2_month"), ("r", "add up", "m")], "r"),
        ("each(day) + add up", [("m", "each", "rows|m2_day"), ("r", "add up", "m")], "r"),
        ("gives maker not reducer", [("m", "keep", "rows|m2_flag"), ("r", "count", "m")], "m"),
    ]
    for label, steps, gives in illegal:
        pn = install(T, "m2 bad " + label, steps, gives, takes="rows")
        try:
            piles.Pile(T, pn, SCOPE)
            ok(False, "M2 %s should refuse with NotImplementedError" % label)
        except NotImplementedError as e:
            ok(True, "M2 %s refused (%s)" % (label, e))
        except Exception as e:  # noqa: BLE001
            ok(False, "M2 %s crashed with %s: %s" % (label, type(e).__name__, e))

    # Dynamic non-numeric field summed via each + add up must refuse once encode() sees text or days.
    p_dyn = install(T, "m2 dyn sum", [("m", "each", "rows|m2_raw"), ("r", "add up", "m")], "r", takes="rows")
    pp_dyn = piles.Pile(T, p_dyn, SCOPE)
    pp_dyn.inner.encode([{"x": 1}, {"x": 2}])
    pp_dyn.check_sum_unit()
    ok(True, "M2 each(raw field) + add up accepts numeric batch")
    for kind_label, bad_rows in (("text", [{"x": "a"}, {"x": "b"}]), ("day", [{"x": dt.date(2024, 1, 1)}])):
        pp_dyn.inner.encode(bad_rows)
        try:
            pp_dyn.check_sum_unit()
            ok(False, "M2 each(raw field) + add up should refuse %s batch" % kind_label)
        except NotImplementedError as e:
            ok(True, "M2 each(raw field) + add up refused %s batch (%s)" % (kind_label, e))

    # All three valid workbench pile programs still construct cleanly.
    TW = dl.Language()
    wb = os.path.join(HERE, "workbench")
    for r in csv.DictReader(open(os.path.join(wb, "programs.csv"), encoding="utf-8")):
        TW.programs[(r["program"], r["scope"])] = r
    for r in csv.DictReader(open(os.path.join(wb, "steps.csv"), encoding="utf-8")):
        TW.steps.setdefault((r["program"], r["scope"]), []).append(r)
    for pn in piles.PROGRAMS:
        pp = piles.Pile(TW, pn, "metal/workbench")
        ok(pp.program == pn, "M2 valid workbench pile program %r still lowers" % pn)

    # Row-driven tally mutation (m8_piles): mutating keep's lanes to 'load' must still construct Pile with feed='values'.
    real_low = lower.lowering_rows
    try:
        lower.lowering_rows = lambda T_: {w: (dict(r, lanes="load") if w == "keep" else r) for w, r in real_low(T_).items()}
        pp_mut = piles.Pile(TW, "count on time", "metal/workbench")
        ok(pp_mut.feed == "values" and pp_mut.reduce == "count",
           "M2 mutating keep's lanes row to 'load' still drives feed='values' (m8_piles)")
    finally:
        lower.lowering_rows = real_low


# ---- M3: bits.Planes propagates EITHER_MISSING and matches same_value/one_of_values on bool vs int -------------
def m3_bits_planes():
    import bits
    T = language()
    T.context[SCOPE, "m3_nums"] = {"kind": "numbers", "value": "0|1|2"}
    T.context[SCOPE, "m3_hi"] = {"kind": "numbers", "value": "2|3"}

    p_either = install(T, "m3 either", [
        ("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'), ("c", "field", 'row|"c"'),
        ("p", "at least", "c|1"), ("e", "either", 'p|a|"x"'), ("s", "is", "e|b"),
    ], "s")
    rows_e = [
        {"a": None, "b": None, "c": 5},
        {"a": None, "b": "x", "c": 5},
        {"b": None, "c": 5},
        {"A": None, "b": None, "c": 5},
        {"a": "x", "b": "x", "c": 0},
        {"a": "y", "b": None, "c": 0},
    ]
    r_e = bits.check_planes(T, p_either, SCOPE, "row", rows_e)
    ok(r_e["agree"] == len(rows_e) and r_e["held both"] == len(rows_e),
       "M3 bits.Planes either->is missing propagation: %r" % (r_e,))

    p_nested = install(T, "m3 nested either", [
        ("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'),
        ("c", "field", 'row|"c"'), ("d", "field", 'row|"d"'),
        ("p1", "at least", "c|1"), ("p2", "at least", "d|1"),
        ("e1", "either", 'p1|a|"x"'), ("e2", "either", "p2|e1|b"),
        ("s", "is one of", "e2|@m3_nums"),
    ], "s")
    rows_n = [
        {"a": None, "b": 1, "c": 5, "d": 5},
        {"a": 1, "b": None, "c": 5, "d": 0},
        {"b": 1, "c": 5, "d": 5},
        {"a": 1, "b": 9, "c": 5, "d": 5},
    ]
    r_n = bits.check_planes(T, p_nested, SCOPE, "row", rows_n)
    ok(r_n["agree"] == len(rows_n) and r_n["held both"] == len(rows_n),
       "M3 bits.Planes nested either->is one of: %r" % (r_n,))

    p_in = install(T, "m3 in", [("a", "field", 'row|"a"'), ("s", "is one of", "a|@m3_nums")], "s")
    p_hi = install(T, "m3 hi", [("a", "field", 'row|"a"'), ("s", "is one of", "a|@m3_hi")], "s")
    p_eq1 = install(T, "m3 eq1", [("a", "field", 'row|"a"'), ("s", "is", "a|1")], "s")
    p_eq0 = install(T, "m3 eq0", [("a", "field", 'row|"a"'), ("s", "is", "a|0")], "s")
    p_bits_eq = install(T, "m3 bits eq", [("a", "field", 'row|"a"'), ("p", "at least", "a|1"), ("s", "is", "p|1")], "s")
    rows_b = [{"a": True}, {"a": False}, {"a": 1}, {"a": 0}, {"a": 3}, {"a": None}, {}]
    for label, pn, rows in (
        ("is one of [0,1,2]", p_in, rows_b),
        ("is one of [2,3]", p_hi, rows_b),
        ("is(a, 1)", p_eq1, rows_b),
        ("is(a, 0)", p_eq0, rows_b),
        ("is(at least(a,1), 1)", p_bits_eq, [{"a": 5}, {"a": 0}, {"a": None}]),
    ):
        r = bits.check_planes(T, pn, SCOPE, "row", rows)
        ok(r["agree"] == len(rows) and r["held both"] == len(rows), "M3 bits.Planes %s: %r" % (label, r))


# ---- D1: DuckDB f_hash handles empty string '' without empty-list list_reduce (DuckDB 1.4.3 compat) ------------
def d1_duckdb_hash_empty():
    import contract
    duck_hash = contract.PIECES[("duckdb", "f_hash")]
    ok("WHEN s = ''" in duck_hash and "WHEN s IS NULL THEN NULL" in duck_hash,
       "D1 backends.csv duckdb f_hash explicitly guards NULL and empty string '' before list_reduce")
    try:
        import duckdb  # noqa: F401
    except ImportError:
        print("skip D1 live DuckDB hash check: no duckdb package")
        return
    hi, ht, so, raw = contract.duck()
    ints, texts, sort_ints, sort_texts = contract.data()
    want_t = [contract.hash_text(s) for s in texts]
    got_t = ht(texts)
    bad = sum(a != b for a, b in zip(got_t, want_t))
    ok(bad == 0, "D1 DuckDB derpish_hash_text matches Python on all %d contract texts (bad=%d)" % (len(texts), bad))
    edge = [None, "", " ", "\x00", "a\x00b", "café", "🐸"]
    got_e = raw(edge, "derpish_hash_text", "VARCHAR")
    want_e = [None if s is None else contract.hash_text(s) for s in edge]
    ok(got_e == want_e, "D1 DuckDB derpish_hash_text edge values (NULL, '', space, NUL, UTF-8): %r vs %r" % (got_e, want_e))


TESTS = [low2, low3, low5, low7, low8, sweep, back1_duckdb, back2_c, back2_rust, back5, back6, pile1, pile2, back7, kern3, kern4,
         m1_absent_keys, m2_pile_compat, m3_bits_planes, d1_duckdb_hash_empty]


def main():
    for t in TESTS:
        try:
            t()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            ok(False, "%s raised %s: %s" % (t.__name__, type(e).__name__, e))
    failed = [w for g, w in RESULTS if not g]
    print("%d checks, %d failed" % (len(RESULTS), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
