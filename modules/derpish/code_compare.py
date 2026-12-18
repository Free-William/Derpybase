#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Team DERPY (Antigravity / Gemini on DERPY), 2026-12-18.
"""B34 · Show the code Derpish makes: side-by-side Interpreter vs Python vs SQL comparison.

Reads data-driven cases from rows/compare_cases.csv across core + all 7 context packs + core-word probes,
compiles each program via compile.py (without changing compiler behavior), runs Interpreter, generated Python,
and generated SQL (SQLite :memory:), extracts line-by-line Derpish <-> Python <-> SQL alignments + live step
traces, records every mismatch and bulk Stage-A check as rows, and builds an offline interactive HTML view.

  python modules/derpish/code_compare.py --build      generate views/code_compare*.csv + views/code_compare.html
  python modules/derpish/code_compare.py --check      verify generated views match fresh run
  python modules/derpish/code_compare.py --self-test  run deliberate-break mutation checks on the harness
"""
import argparse
import copy
import csv
import datetime as dt
import glob
import html as html_lib
import json
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import compile as dc  # noqa: E402
import derpish as dl  # noqa: E402

CASES_CSV = os.path.join(HERE, "rows", "compare_cases.csv")
VIEWS_DIR = os.path.join(HERE, "views")
INPUTS_DIR = os.path.join(REPO, "data", "stage-a", "inputs")


def all_pack_names():
    return sorted(
        d for d in os.listdir(dl.PACKS)
        if os.path.isdir(os.path.join(dl.PACKS, d)) and not d.startswith("_")
    )


def build_probe_language(base_T):
    """Return an isolated copy of Language with 5 minimal probe programs for unused core words."""
    T2 = copy.deepcopy(base_T)

    def add_prog(name, scope, takes, gives, steps, about=""):
        T2.programs[(name, scope)] = {
            "program": name,
            "scope": scope,
            "takes": takes,
            "gives": gives,
            "about": about or ("core-word probe for %s" % name),
            "says": "%s {1}" % name,
            "source": "b34-probe",
        }
        T2.steps[(name, scope)] = [
            {
                "program": name,
                "scope": scope,
                "step": str(i + 1),
                "name": nm,
                "word": w,
                "args": a,
            }
            for i, (nm, w, a) in enumerate(steps)
        ]

    add_prog("probe rate", "calendar", "row", "answer", [
        ("num", "field", 'row|"num"'),
        ("den", "field", 'row|"den"'),
        ("answer", "divided by", "num|den"),
    ], "Probes divided by (normal & divide-by-zero Held vs NULL)")
    add_prog("probe opt a", "calendar", "x", "answer", [("answer", "plus", "x|1")])
    add_prog("probe opt b", "calendar", "x", "answer", [("answer", "times", "x|2")])
    add_prog("probe judge", "calendar", "v", "answer", [("answer", "at least", "v|5")])
    add_prog("probe try each", "calendar", "opts|x", "answer", [
        ("answer", "try each", "opts|x|probe judge"),
    ], "Probes try each (Python template drops judge and never executes options)")
    add_prog("probe unsure", "calendar", "kind", "answer", [
        ("answer", "unsure as", 'kind|"no end day"'),
    ], "Probes unsure as (valid kind Held identity + invalid kind validation)")
    add_prog("probe your way", "calendar", "item", "answer", [
        ("answer", "your way", '"make it clear"|item'),
    ], "Probes your way (Held class identity)")
    add_prog("probe group total", "calendar", "groups", "answer", [
        ("counts", "each pile", "groups|count"),
        ("vals", "values of", "counts"),
        ("answer", "add up", "vals"),
    ], "Probes each pile + values of + add up")
    return T2


def decode_input(obj):
    if isinstance(obj, dict):
        if list(obj.keys()) == ["$date"]:
            return dt.date.fromisoformat(obj["$date"])
        return {k: decode_input(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [decode_input(v) for v in obj]
    return obj


def is_held_like(v):
    return type(v).__name__ == "Held" and hasattr(v, "note") and hasattr(v, "kind")


def fmt_val(v):
    if isinstance(v, dt.date):
        return v.isoformat()
    if is_held_like(v):
        return repr(v)
    if isinstance(v, dict):
        return json.dumps({str(k): _json_safe(val) for k, val in v.items()}, sort_keys=True)
    if isinstance(v, list):
        return json.dumps([_json_safe(x) for x in v])
    return repr(v)


def _json_safe(v):
    if isinstance(v, dt.date):
        return v.isoformat()
    if is_held_like(v):
        return repr(v)
    if isinstance(v, dict):
        return {str(k): _json_safe(val) for k, val in v.items()}
    if isinstance(v, list):
        return [_json_safe(x) for x in v]
    return v


def compare_python_val(interp_ok, interp_val, py_ok, py_val):
    if not interp_ok and not py_ok:
        if type(interp_val).__name__ == type(py_val).__name__:
            return "strict_match", "", "Both raised %s" % type(interp_val).__name__
        return "semantic_mismatch", "PY_ERR_TYPE_DIFF", "Interpreter raised %s, Python raised %s" % (
            type(interp_val).__name__, type(py_val).__name__
        )
    if interp_ok != py_ok:
        if not interp_ok:
            return (
                "semantic_mismatch",
                "PY_SKIPPED_VALIDATION",
                "Interpreter refused (%s: %s) while compiled Python returned %s"
                % (type(interp_val).__name__, interp_val, fmt_val(py_val)),
            )
        return (
            "semantic_mismatch",
            "PY_UNEXPECTED_ERROR",
            "Interpreter returned %s while compiled Python raised %s: %s"
            % (fmt_val(interp_val), type(py_val).__name__, py_val),
        )
    if py_val == interp_val and type(py_val) is type(interp_val):
        return "strict_match", "", "Exact value and type match"
    # Check Held class identity bug (compile.py inlines a distinct class Held)
    if is_held_like(interp_val) and is_held_like(py_val):
        if interp_val.note == py_val.note and interp_val.kind == py_val.kind:
            return (
                "held_class_mismatch",
                "PY_HELD_CLASS_IDENTITY",
                "py_val == interp_val is False & isinstance(py_val, derpish.Held) is False: "
                "compile.py inlines a separate class Held into the generated module",
            )
    if isinstance(interp_val, dict) and isinstance(py_val, dict) and set(interp_val) == set(py_val):
        held_only = all(
            (py_val[k] == interp_val[k])
            or (is_held_like(interp_val[k]) and is_held_like(py_val[k])
                and interp_val[k].note == py_val[k].note and interp_val[k].kind == py_val[k].kind)
            for k in interp_val
        )
        if held_only:
            return (
                "held_class_mismatch",
                "PY_HELD_CLASS_IDENTITY",
                "Dict contains Held values from compile.py's inlined class Held (== derpish.Held is False)",
            )
    return (
        "semantic_mismatch",
        "PY_VALUE_MISMATCH",
        "Interpreter gave %s while compiled Python gave %s" % (fmt_val(interp_val), fmt_val(py_val)),
    )


def exec_sql_case(sql, takes_name, inp_val):
    db = sqlite3.connect(":memory:")
    try:
        if isinstance(inp_val, dict):
            cols = list(inp_val.keys())
            if not cols:
                db.execute('CREATE TABLE "t" ("_dummy")')
                db.execute('INSERT INTO "t" VALUES (NULL)')
            else:
                db.execute('CREATE TABLE "t" (' + ", ".join('"%s"' % c.replace('"', '""') for c in cols) + ")")
                vals = [v.isoformat() if isinstance(v, dt.date) else v for v in (inp_val[c] for c in cols)]
                db.execute('INSERT INTO "t" VALUES (' + ",".join("?" * len(cols)) + ")", vals)
        else:
            db.execute('CREATE TABLE "t" ("%s")' % takes_name.replace('"', '""'))
            v = inp_val.isoformat() if isinstance(inp_val, dt.date) else inp_val
            db.execute('INSERT INTO "t" VALUES (?)', (v,))
        rows = db.execute(sql).fetchall()
        return True, rows[0][0] if rows else None
    except Exception as e:
        return False, e
    finally:
        db.close()


def compare_sql_val(interp_ok, interp_val, sql_ok, sql_val, program, scope, inp_val):
    if not sql_ok:
        return "error", "SQL_EXEC_ERROR", "SQLite execution raised %s: %s" % (type(sql_val).__name__, sql_val)
    if not interp_ok:
        # Interpreter raised ValueError/AttributeError, SQLite returned a value silently
        if sql_val is None:
            return (
                "semantic_mismatch",
                "SQL_SILENT_NULL_ON_ERROR",
                "Interpreter refused (%s: %s) while SQLite silently returned NULL"
                % (type(interp_val).__name__, interp_val),
            )
        return (
            "semantic_mismatch",
            "SQL_IMPOSSIBLE_DATE_ROLLOVER" if isinstance(sql_val, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", sql_val) else "SQL_SILENT_VALUE_ON_ERROR",
            "Interpreter refused (%s: %s) while SQLite silently returned %r"
            % (type(interp_val).__name__, interp_val, sql_val),
        )
    if is_held_like(interp_val):
        if sql_val is None:
            return (
                "semantic_mismatch",
                "SQL_HELD_LOST_AS_NULL",
                "Interpreter returned %r (preserving reason), while SQLite returned bare NULL" % (interp_val,),
            )
        return (
            "semantic_mismatch",
            "SQL_VALUE_MISMATCH",
            "Interpreter returned %r while SQLite returned %r" % (interp_val, sql_val),
        )
    if isinstance(interp_val, bool):
        if sql_val is None:
            return (
                "semantic_mismatch",
                "SQL_THREE_VALUED_NULL",
                "Interpreter returned %r while SQLite three-valued logic returned NULL" % (interp_val,),
            )
        if sql_val in (0, 1) and bool(sql_val) == interp_val:
            return (
                "type_coerced_match",
                "",
                "Matches after SQLite integer boolean coercion (%r <-> %r)" % (sql_val, interp_val),
            )
        # Check if whitespace TRIM bug
        has_ctrl_ws = isinstance(inp_val, dict) and any(
            isinstance(v, str) and v != "" and v.strip() == "" and any(ch in v for ch in ("\t", "\n", "\r"))
            for v in inp_val.values()
        )
        code = "SQL_TRIM_NON_SPACE_WHITESPACE" if has_ctrl_ws else "SQL_BOOL_MISMATCH"
        return (
            "semantic_mismatch",
            code,
            "Interpreter returned %r while SQLite returned %r (bool=%r)" % (interp_val, sql_val, bool(sql_val)),
        )
    if isinstance(interp_val, dt.date):
        if sql_val == interp_val.isoformat():
            return (
                "type_coerced_match",
                "",
                "Matches after SQLite ISO date string coercion (%r <-> dt.date)" % (sql_val,),
            )
        if sql_val is None:
            # Diagnose cause: US date vs padded ISO vs tab death_date
            raw_vals = list(inp_val.values()) if isinstance(inp_val, dict) else [inp_val]
            if any(isinstance(v, str) and re.fullmatch(r"\d{1,2}/\d{1,2}/\d{2,4}", v.strip()) for v in raw_vals):
                code = "SQL_US_DATE_IGNORED"
                msg = "read date SQL emits DATE(col) ignoring @date form; US date returns silent NULL (want %s)" % interp_val.isoformat()
            elif any(isinstance(v, str) and v != v.strip() and v.strip() != "" for v in raw_vals):
                code = "SQL_PADDED_ISO_DATE_NULL"
                msg = "SQLite DATE() does not trim leading/trailing whitespace; returns silent NULL (want %s)" % interp_val.isoformat()
            elif any(isinstance(v, str) and v != "" and v.strip() == "" and any(ch in v for ch in ("\t", "\n", "\r")) for v in raw_vals):
                code = "SQL_TRIM_NON_SPACE_WHITESPACE"
                msg = "SQLite TRIM() misses tab/newline so death_date enters MIN(..., DATE('\\t')) -> NULL (want %s)" % interp_val.isoformat()
            else:
                code = "SQL_DATE_NULL"
                msg = "SQLite returned NULL instead of %s" % interp_val.isoformat()
            return "semantic_mismatch", code, msg
        return (
            "semantic_mismatch",
            "SQL_DATE_MISMATCH",
            "Interpreter returned %s while SQLite returned %r" % (interp_val.isoformat(), sql_val),
        )
    if sql_val == interp_val and type(sql_val) is type(interp_val):
        return "strict_match", "", "Exact value and type match"
    if sql_val == interp_val:
        return "type_coerced_match", "", "Equal value with type coercion (%s vs %s)" % (
            type(sql_val).__name__, type(interp_val).__name__
        )
    return (
        "semantic_mismatch",
        "SQL_VALUE_MISMATCH",
        "Interpreter returned %r while SQLite returned %r" % (interp_val, sql_val),
    )


def extract_python_step_blocks(py_source, prog_name, step_names):
    """Extract the top-level program function's step code blocks cleanly from compiled Python source."""
    fn_ident = dc.ident(prog_name)
    lines = py_source.splitlines()
    # Find top-level def <fn_ident>(...):
    start = None
    for i, line in enumerate(lines):
        if line.startswith("def %s(" % fn_ident):
            start = i
            break
    if start is None:
        return {}
    # Walk at indent 4 inside this def (skipping nested def ... at indent 4 that aren't _step)
    blocks = {}
    i = start + 1
    while i < len(lines):
        line = lines[i]
        if line and not line.startswith(" "):
            break
        if line.startswith("    # ") and i + 3 < len(lines) and lines[i + 1] == "    @functools.cache":
            m = re.match(r"    def _([a-zA-Z0-9_]+)\(\):", lines[i + 2])
            if m:
                sname = m.group(1)
                ret_line = lines[i + 3]
                blocks[sname] = "%s\n%s\n%s" % (lines[i + 1].strip(), lines[i + 2].strip(), ret_line.strip())
                i += 4
                continue
        i += 1
    return blocks


def extract_python_body(py_source, prog_name):
    """Extract only the generated def <prog>(...) ... answer = <prog> section (omitting boilerplate helpers)."""
    fn_ident = dc.ident(prog_name)
    lines = py_source.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("def %s(" % fn_ident):
            return "\n".join(lines[i:]).strip()
    return py_source.strip()


def classify_mismatch_meta(code, target):
    catalog = {
        "SQL_US_DATE_IGNORED": (
            "high",
            "date-format",
            "compile.py emits DATE({1}) from rows/targets.csv without checking @date form (us / iso or us), silently returning NULL on US dates",
            "Check @date form in _sql_value: either raise NoSQL for non-ISO date forms or emit SQLite US-date parsing CASE expression",
        ),
        "SQL_IMPOSSIBLE_DATE_ROLLOVER": (
            "high",
            "invalid-date-handling",
            "SQLite DATE('2024-02-30') silently normalizes impossible calendar dates to '2024-03-01', violating DERPYBase's refuse-impossible-times invariant",
            "Validate round-trip (DATE(x) = TRIM(x)) or guard invalid calendar days in SQL target; never silently roll over",
        ),
        "SQL_PADDED_ISO_DATE_NULL": (
            "medium",
            "whitespace-handling",
            "Interpreter/Python read_date() calls .strip(), whereas SQLite DATE(' 2024-05-01 ') does not strip whitespace and returns NULL",
            "Emit DATE(TRIM({1})) in rows/targets.csv SQL template for read date",
        ),
        "SQL_TRIM_NON_SPACE_WHITESPACE": (
            "medium",
            "whitespace-handling",
            "SQLite TRIM(x) without second argument strips only ASCII space (0x20), missing \\t/\\n/\\r that Python .strip() treats as empty",
            "Use TRIM(COALESCE({1}, ''), ' ' || CHAR(9) || CHAR(10) || CHAR(13)) in rows/targets.csv SQL template for is empty",
        ),
        "SQL_THREE_VALUED_NULL": (
            "medium",
            "null-logic",
            "SQLite evaluates NOT(NULL = lit) and NULL = lit to NULL instead of Python True/False",
            "Use IS / IS NOT (SQLite null-safe equality) or explicit COALESCE guards for boolean comparisons",
        ),
        "SQL_SILENT_NULL_ON_ERROR": (
            "medium",
            "error-handling",
            "Interpreter & Python raise ValueError/AttributeError on malformed input; SQLite silently produces NULL",
            "Document SQL NULL-as-error boundary explicitly or add CHECK/CASE validation predicates",
        ),
        "SQL_SILENT_VALUE_ON_ERROR": (
            "medium",
            "null-routing",
            "Interpreter & Python raise TypeError when ending_of receives NULL/None; SQLite falls through CASE WHEN INSTR(NULL, '.') = 0 to ELSE -> NULL -> 'stay'",
            "Guard NULL explicitly in ending of SQL template or define NULL handling uniformly in derpish.OPS['ending_of']",
        ),
        "SQL_HELD_LOST_AS_NULL": (
            "medium",
            "held-semantics",
            "divided by in SQL maps divide-by-zero to bare NULL, discarding the Held('divided by zero') reason and conflating it with missing data",
            "Emit a paired status/reason column (or documented sentinel contract) when compiling Held-producing words to SQL",
        ),
        "PY_HELD_CLASS_IDENTITY": (
            "high",
            "held-class-identity",
            "compile.py copies class Held source into each generated module, creating a distinct class object so py_val == derpish.Held(...) and isinstance(py_val, derpish.Held) both return False",
            "Import Held from derpish (or compare by structural duck-type / shared base) instead of re-defining an incompatible class Held per generated module",
        ),
        "PY_VALUE_MISMATCH": (
            "high",
            "template-semantics",
            "rows/targets.csv Python template for try each drops {3} (judge) and returns raw input {2} with how it went=None without calling any option",
            "Emit helper call executing each option and judge (preserving Held) in rows/targets.csv for try each",
        ),
        "PY_SKIPPED_VALIDATION": (
            "medium",
            "validation-bypass",
            "rows/targets.csv Python template for unsure as compiles directly to Held({2}, {1}) without validating kind against rows/unsure.csv",
            "Inline unsure_as helper (and valid kinds set) into compile.py HELPERS so compiled Python refuses unknown unsure kinds like the interpreter",
        ),
    }
    return catalog.get(
        code,
        ("medium", target + "-divergence", "Compiled %s diverged from interpreter" % target, "Inspect template and compiler logic"),
    )


def run_bulk_stage_a(T):
    """Run full-file real Stage-A verification (not just single sample rows) to quantify real-world impact."""
    bulk_rows = []
    if not os.path.isdir(INPUTS_DIR):
        return bulk_rows
    ec_elig = list(csv.DictReader(open(os.path.join(INPUTS_DIR, "ec_eligibility.csv"), newline="", encoding="utf-8")))
    bb_elig = list(csv.DictReader(open(os.path.join(INPUTS_DIR, "bb_eligibility.csv"), newline="", encoding="utf-8")))
    hw_elig = list(csv.DictReader(open(os.path.join(INPUTS_DIR, "hw_eligibility.csv"), newline="", encoding="utf-8")))
    rets = list(csv.DictReader(open(os.path.join(HERE, "rows", "returns.csv"), newline="", encoding="utf-8")))
    bb_lines_2024 = [
        r for f in sorted(glob.glob(os.path.join(INPUTS_DIR, "bb_claims_lines_2024*.csv")))
        for r in csv.DictReader(open(f, newline="", encoding="utf-8"))
    ]
    bb_lines_2025 = [
        r for f in sorted(glob.glob(os.path.join(INPUTS_DIR, "bb_claims_lines_2025*.csv")))
        for r in csv.DictReader(open(f, newline="", encoding="utf-8"))
    ]
    ec_lines = [
        r for f in sorted(glob.glob(os.path.join(INPUTS_DIR, "ec_claims_lines_*.csv")))
        for r in csv.DictReader(open(f, newline="", encoding="utf-8"))
    ]

    datasets = [
        ("ec_eligibility.csv", "first covered day", "healthcare/east calder/eligibility", "it", ec_elig),
        ("ec_eligibility.csv", "last covered day", "healthcare/east calder/eligibility", "it", ec_elig),
        ("ec_eligibility.csv", "counts as cover", "healthcare/east calder/eligibility", "it", ec_elig),
        ("bb_eligibility.csv", "first covered day", "healthcare/bluebonnet/eligibility", "it", bb_elig),
        ("bb_eligibility.csv", "last covered day", "healthcare/bluebonnet/eligibility", "it", bb_elig),
        ("hw_eligibility.csv", "first covered day", "healthcare/heronwood/eligibility", "it", hw_elig),
        ("hw_eligibility.csv", "last covered day", "healthcare/heronwood/eligibility", "it", hw_elig),
        ("returns.csv", "came back", "healthcare/returns", "visit", rets),
        ("returns.csv", "came by ambulance", "healthcare/returns/intake", "visit", rets),
        ("returns.csv", "came by ambulance", "healthcare/returns/any leg", "visit", rets),
        ("bb_claims_lines_2024*.csv", "stay money by month", "healthcare/bluebonnet/claim lines", "line", bb_lines_2024),
        ("bb_claims_lines_2025*.csv", "stay money by month", "healthcare/bluebonnet/claim lines/from 2025", "line", bb_lines_2025),
        ("ec_claims_lines_*.csv", "stay money by month", "healthcare/east calder/claim lines", "line", ec_lines),
    ]

    for fname, prog, scope, take, rs in datasets:
        fn = dc.load_python(T, prog, scope)
        try:
            sql = dc.to_sql(T, prog, scope, "t")
            has_sql = True
        except dc.NoSQL:
            sql = ""
            has_sql = False

        sql_vals = None
        if has_sql and rs:
            db = sqlite3.connect(":memory:")
            cols = list(rs[0].keys())
            db.execute('CREATE TABLE "t" (' + ", ".join('"%s"' % c for c in cols) + ")")
            db.executemany('INSERT INTO "t" VALUES (' + ",".join("?" * len(cols)) + ")", [[r[c] for c in cols] for r in rs])
            sql_vals = [row[0] for row in db.execute(sql).fetchall()]
            db.close()

        ran = 0
        py_strict = 0
        py_held_id = 0
        sql_ok_n = 0
        sql_fail_n = 0
        sample_diff = ""
        for idx, r in enumerate(rs):
            try:
                iv = dl.run(T, prog, scope, {take: r})
            except ValueError:
                continue
            ran += 1
            pv = fn(r)
            if pv == iv:
                py_strict += 1
            elif is_held_like(iv) and is_held_like(pv) and iv.note == pv.note and iv.kind == pv.kind:
                py_held_id += 1
                if not sample_diff:
                    sample_diff = "row %d: Python Held class != derpish.Held (%r)" % (idx + 1, iv)
            if sql_vals is not None:
                sv = sql_vals[idx]
                if isinstance(iv, dt.date):
                    ok_s = sv == iv.isoformat()
                elif isinstance(iv, bool):
                    ok_s = sv in (0, 1) and bool(sv) == iv
                else:
                    ok_s = sv == iv
                if ok_s:
                    sql_ok_n += 1
                else:
                    sql_fail_n += 1
                    if not sample_diff:
                        sample_diff = "row %d: interp=%s vs sql=%r" % (idx + 1, fmt_val(iv), sv)

        bulk_rows.append({
            "dataset": fname,
            "program": prog,
            "scope": scope,
            "rows_tested": ran,
            "py_strict_match": py_strict,
            "py_held_class_mismatch": py_held_id,
            "sql_supported": "yes" if has_sql else "not_yet",
            "sql_match": sql_ok_n if has_sql else "",
            "sql_mismatch": sql_fail_n if has_sql else "",
            "sample_finding": sample_diff or "100% agreement",
        })
    return bulk_rows


def run_comparison(T_override=None, py_tpl_override=None, sql_tpl_override=None):
    """Run the complete B34 comparison across all cases in rows/compare_cases.csv."""
    packs = all_pack_names()
    T_base = T_override if T_override is not None else dl.Language(packs=packs)
    T_probe = build_probe_language(T_base)
    hi_words = dl.tiers(T_base)

    # Optional template monkey-patch for mutation self-tests
    orig_templates = dc.templates
    if py_tpl_override is not None or sql_tpl_override is not None:
        def _patched_templates(T_arg, lang):
            res = orig_templates(T_arg, lang)
            if lang == "python" and py_tpl_override:
                res.update(py_tpl_override)
            if lang == "sql" and sql_tpl_override:
                res.update(sql_tpl_override)
            return res
        dc.templates = _patched_templates

    try:
        with open(CASES_CSV, newline="", encoding="utf-8") as f:
            raw_cases = list(csv.DictReader(f))

        grouped = {}
        order = []
        for r in raw_cases:
            cid = r["case_id"]
            if cid not in grouped:
                grouped[cid] = []
                order.append(cid)
            grouped[cid].append(r)

        prog_rows = []
        line_rows = []
        case_rows = []
        mismatch_rows = []
        prog_blobs = {}
        mismatch_seq = 0

        for cid in order:
            subcases = grouped[cid]
            first = subcases[0]
            pack = first["pack"]
            scope = first["scope"]
            program = first["program"]
            T = T_probe if pack == "core-probe" else T_base
            p = T.program(program, scope)
            takes = p["takes"].split("|")
            steps = T.steps.get((p["program"], p["scope"]), [])
            uses_high = any(s["word"] in hi_words for s in steps)
            tier = "high" if uses_high else "derpish"

            # Compile Python (twice for determinism)
            py_src = ""
            py_body = ""
            py_fn = None
            py_compile = "yes"
            py_det = True
            try:
                py_src = dc.to_python(T, program, scope)
                py_src2 = dc.to_python(T, program, scope)
                py_det = (py_src == py_src2)
                py_body = extract_python_body(py_src, program)
                py_fn = dc.load_python(T, program, scope)
            except Exception as e:
                py_compile = "error: %s" % e

            # Compile SQL (twice for determinism)
            sql_src = ""
            sql_compile = "yes"
            sql_why_not = ""
            sql_det = True
            try:
                sql_src = dc.to_sql(T, program, scope, "t")
                sql_src2 = dc.to_sql(T, program, scope, "t")
                sql_det = (sql_src == sql_src2)
            except dc.NoSQL as e:
                sql_compile = "not_yet"
                sql_why_not = str(e)
            except Exception as e:
                sql_compile = "error"
                sql_why_not = str(e)

            # Execute every subcase
            py_strict_n = 0
            py_value_n = 0
            sql_strict_n = 0
            sql_coerced_n = 0
            mismatch_codes = []
            first_trace = {}
            sample_inp = ""
            sample_interp = ""
            sample_py = ""
            sample_sql = ""

            for idx, sc in enumerate(subcases):
                inp_raw = json.loads(sc["input_json"])
                inp = decode_input(inp_raw)
                trace = []
                try:
                    iv = dl.run(T, program, scope, inp, trace=trace)
                    i_ok = True
                except Exception as e:
                    iv = e
                    i_ok = False
                if idx == 0:
                    sample_inp = sc["input_json"]
                    sample_interp = fmt_val(iv) if i_ok else "ERR:%s: %s" % (type(iv).__name__, iv)
                    for tp, ts, tv in trace:
                        if tp == program:
                            first_trace[ts] = fmt_val(tv)

                # Run Python
                if py_fn is not None:
                    try:
                        pv = py_fn(*[inp[t] for t in takes])
                        p_ok = True
                    except Exception as e:
                        pv = e
                        p_ok = False
                    py_status, py_code, py_expl = compare_python_val(i_ok, iv, p_ok, pv)
                    py_disp = fmt_val(pv) if p_ok else "ERR:%s: %s" % (type(pv).__name__, pv)
                else:
                    py_status, py_code, py_expl = "error", "PY_COMPILE_ERROR", py_compile
                    py_disp = py_compile

                if py_status == "strict_match":
                    py_strict_n += 1
                    py_value_n += 1
                elif py_status == "held_class_mismatch":
                    py_value_n += 1

                # Run SQL
                if sql_compile == "yes":
                    inp_single = inp[takes[0]]
                    s_ok, sv = exec_sql_case(sql_src, takes[0], inp_single)
                    sql_status, sql_code, sql_expl = compare_sql_val(i_ok, iv, s_ok, sv, program, scope, inp_single)
                    sql_disp = repr(sv) if s_ok else "ERR:%s: %s" % (type(sv).__name__, sv)
                else:
                    sql_status, sql_code, sql_expl = "not_yet", "", sql_why_not
                    sql_disp = "(no SQL yet)"

                if sql_status == "strict_match":
                    sql_strict_n += 1
                    sql_coerced_n += 1
                elif sql_status == "type_coerced_match":
                    sql_coerced_n += 1

                if idx == 0:
                    sample_py = py_disp
                    sample_sql = sql_disp

                # Record mismatches
                for tgt, st, code, expl, t_disp, snippet in [
                    ("python", py_status, py_code, py_expl, py_disp, py_body),
                    ("sql", sql_status, sql_code, sql_expl, sql_disp, sql_src),
                ]:
                    if code:
                        mismatch_codes.append(code)
                        mismatch_seq += 1
                        sev, cat, root, fix = classify_mismatch_meta(code, tgt)
                        rendered = dl.render_steps(T, program, scope) if steps else ["(0 steps: identity)"]
                        mismatch_rows.append({
                            "mismatch_id": "M%02d" % mismatch_seq,
                            "case_id": cid,
                            "subcase_id": sc["subcase_id"],
                            "target": tgt,
                            "severity": sev,
                            "category": cat,
                            "mismatch_code": code,
                            "pack": pack,
                            "scope": scope,
                            "program": program,
                            "kind": sc["kind"],
                            "derpish_summary": " | ".join(rendered),
                            "generated_snippet": snippet.splitlines()[0] if tgt == "sql" else (
                                [ln.strip() for ln in snippet.splitlines() if "return " in ln][-1]
                                if snippet else ""
                            ),
                            "input_json": sc["input_json"],
                            "interp_result": fmt_val(iv) if i_ok else "ERR:%s: %s" % (type(iv).__name__, iv),
                            "target_result": t_disp,
                            "root_cause": expl + " — " + root,
                            "suggested_fix": fix,
                        })

                case_rows.append({
                    "case_id": cid,
                    "subcase_id": sc["subcase_id"],
                    "pack": pack,
                    "scope": scope,
                    "program": program,
                    "kind": sc["kind"],
                    "input_json": sc["input_json"],
                    "interp_result": fmt_val(iv) if i_ok else "ERR:%s: %s" % (type(iv).__name__, iv),
                    "py_result": py_disp,
                    "sql_result": sql_disp,
                    "py_match": py_status,
                    "sql_match": sql_status,
                    "mismatch_codes": ";".join(c for c in (py_code, sql_code) if c),
                    "explanation": "; ".join(x for x in (py_expl if py_code else "", sql_expl if sql_code else "") if x) or sc["note"],
                })

            # Line-by-line alignment rows
            py_blocks = extract_python_step_blocks(py_src, program, [s["name"] for s in steps]) if py_src else {}
            sql_tpl = dc.templates(T, "sql")
            rendered_lines = dl.render_steps(T, program, scope) if steps else []
            prog_line_list = []

            if not steps:
                sql_c = dc._q(takes[0]) if sql_compile == "yes" else ""
                row_l = {
                    "case_id": cid,
                    "pack": pack,
                    "scope": scope,
                    "program": program,
                    "step_num": 0,
                    "step_name": p["gives"],
                    "word": "(identity)",
                    "tier": "derpish",
                    "derpish_line": "0. *%s* is passed straight through as *%s*." % (takes[0], p["gives"]),
                    "step_trace": sample_interp,
                    "python_code": "return %s" % dc.ident(takes[0]),
                    "sql_clause": sql_c,
                    "sql_inline_count": sql_src.count(sql_c) if (sql_compile == "yes" and sql_c) else 0,
                    "alignment_note": "0-step identity",
                }
                line_rows.append(row_l)
                prog_line_list.append(row_l)
            else:
                for step_row, sentence in zip(steps, rendered_lines):
                    sname = step_row["name"]
                    sident = dc.ident(sname)
                    py_blk = py_blocks.get(sident, "")
                    sql_c = ""
                    inl_cnt = 0
                    align_note = ""
                    if sql_compile == "yes":
                        try:
                            sql_c = dc._sql_value(T, sql_tpl, program, scope, sname, takes[0])
                            inl_cnt = sql_src.count(sql_c) if sql_c else 0
                            if inl_cnt > 1:
                                align_note = "inlined %dx in SQL (diamond fan-out)" % inl_cnt
                            elif inl_cnt == 1:
                                align_note = "1:1 in SQL"
                            else:
                                align_note = "folded/aliased in SQL"
                        except dc.NoSQL as e:
                            align_note = "no SQL: %s" % e
                    else:
                        align_note = "program has no SQL yet"
                    row_l = {
                        "case_id": cid,
                        "pack": pack,
                        "scope": scope,
                        "program": program,
                        "step_num": int(step_row["step"]),
                        "step_name": sname,
                        "word": step_row["word"],
                        "tier": "high" if step_row["word"] in hi_words else "derpish",
                        "derpish_line": sentence,
                        "step_trace": first_trace.get(sname, "(lazy / not evaluated)"),
                        "python_code": py_blk,
                        "sql_clause": sql_c,
                        "sql_inline_count": inl_cnt,
                        "alignment_note": align_note,
                    }
                    line_rows.append(row_l)
                    prog_line_list.append(row_l)

            # Program overall status
            n_cases = len(subcases)
            uniq_codes = sorted(set(mismatch_codes))
            if uniq_codes:
                overall = "mismatch"
            elif sql_compile != "yes":
                overall = "py_only_no_sql"
            elif sql_strict_n == n_cases:
                overall = "full_match"
            else:
                overall = "match_coerced_sql"

            prog_entry = {
                "case_id": cid,
                "pack": pack,
                "scope": scope,
                "program": program,
                "tier": tier,
                "steps_count": len(steps),
                "py_compile": py_compile,
                "sql_compile": sql_compile,
                "sql_why_not": sql_why_not,
                "cases_run": n_cases,
                "py_strict_match": py_strict_n,
                "py_value_match": py_value_n,
                "sql_strict_match": sql_strict_n if sql_compile == "yes" else 0,
                "sql_value_match": sql_coerced_n if sql_compile == "yes" else 0,
                "overall_status": overall,
                "mismatch_kinds": ";".join(uniq_codes),
                "determinism_ok": "yes" if (py_det and sql_det) else "no",
                "sample_input": sample_inp,
                "interp_result": sample_interp,
                "py_result": sample_py,
                "sql_result": sample_sql,
            }
            prog_rows.append(prog_entry)
            prog_blobs[cid] = {
                "meta": prog_entry,
                "about": p.get("about", ""),
                "takes": p["takes"],
                "gives": p["gives"],
                "python_body": py_body,
                "sql_full": sql_src,
                "lines": prog_line_list,
                "cases": [c for c in case_rows if c["case_id"] == cid],
            }

        # Word template coverage across all 50 core words
        py_tpl_all = dc.templates(T_base, "python")
        sql_tpl_all = dc.templates(T_base, "sql")
        word_rows = []
        for w in sorted(T_base.words):
            word_rows.append({
                "word": w,
                "tier": "high" if w in hi_words else "derpish",
                "python_template": py_tpl_all.get(w, ""),
                "sql_template": sql_tpl_all.get(w, ""),
                "has_sql": "yes" if w in sql_tpl_all else "no",
            })

        # Full coverage across all 95 shipped programs (core + 7 packs)
        cov_all = dc.coverage(T_base)
        cov_summary = {
            "total_shipped_programs": len(cov_all),
            "py_standalone": sum(1 for r in cov_all if r[2] == "yes"),
            "py_inside_caller": sum(1 for r in cov_all if r[2].startswith("inside")),
            "sql_supported": sum(1 for r in cov_all if r[3] == "yes"),
            "sql_not_yet": sum(1 for r in cov_all if r[3] != "yes"),
            "views_targets_csv_rows": len(dl._csv("targets.csv", VIEWS_DIR)),
            "core_words_total": len(T_base.words),
            "core_words_python": len(py_tpl_all),
            "core_words_sql": len(sql_tpl_all),
        }

        bulk_rows = run_bulk_stage_a(T_base)
        return {
            "programs": prog_rows,
            "lines": line_rows,
            "cases": case_rows,
            "mismatches": mismatch_rows,
            "bulk": bulk_rows,
            "words": word_rows,
            "blobs": prog_blobs,
            "summary": cov_summary,
        }
    finally:
        dc.templates = orig_templates


def write_csv(path, rows):
    if not rows:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def render_html(data):
    """Build self-contained offline HTML view (Side-by-Side Ledger + Clause X-Ray Flow Lines + Mismatch Triage)."""
    payload = {
        "programs": data["programs"],
        "mismatches": data["mismatches"],
        "bulk": data["bulk"],
        "words": data["words"],
        "blobs": data["blobs"],
        "summary": data["summary"],
    }
    json_blob = json.dumps(payload, ensure_ascii=True).replace("</", "<\\/")

    total_p = len(data["programs"])
    total_c = len(data["cases"])
    total_m = len(data["mismatches"])
    n_full = sum(1 for r in data["programs"] if r["overall_status"] == "full_match")
    n_coerced = sum(1 for r in data["programs"] if r["overall_status"] == "match_coerced_sql")
    n_mismatch = sum(1 for r in data["programs"] if r["overall_status"] == "mismatch")
    n_nosql = sum(1 for r in data["programs"] if r["overall_status"] == "py_only_no_sql")
    n_fanout = sum(1 for r in data["lines"] if int(r["sql_inline_count"]) > 1)

    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Derpish Code Compare (B34) — Derpish ↔ Python ↔ SQL</title>
<style>
  :root {
    --bg: #f6f7f9;
    --surface: #ffffff;
    --surface-2: #eef1f6;
    --ink: #111827;
    --muted: #4b5563;
    --border: #cbd5e1;
    --accent: #1d4ed8;
    --accent-bg: #dbeafe;
    --ok: #14532d;
    --ok-bg: #dcfce7;
    --warn: #7c2d12;
    --warn-bg: #ffedd5;
    --bad: #7f1d1d;
    --bad-bg: #fee2e2;
    --info: #312e81;
    --info-bg: #e0e7ff;
    --focus: #2563eb;
    --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    --sans: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: var(--sans); color: var(--ink); background: var(--bg);
    line-height: 1.45; font-size: 15px;
  }
  a:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible, [tabindex]:focus-visible {
    outline: 3px solid var(--focus); outline-offset: 2px;
  }
  .skip {
    position: absolute; left: -9999px; top: 0; background: var(--ink); color: #fff;
    padding: 8px 14px; z-index: 999;
  }
  .skip:focus { left: 8px; top: 8px; }
  header {
    background: var(--surface); border-bottom: 1px solid var(--border);
    padding: 14px 20px; display: flex; flex-wrap: wrap; gap: 12px;
    align-items: center; justify-content: space-between;
  }
  header h1 { margin: 0; font-size: 1.25rem; letter-spacing: -0.01em; }
  header p { margin: 2px 0 0; color: var(--muted); font-size: 0.9rem; }
  .header-actions { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .btn {
    min-height: 36px; min-width: 36px; padding: 6px 12px; border-radius: 8px;
    border: 1px solid var(--border); background: var(--surface); color: var(--ink);
    font: inherit; font-weight: 600; font-size: 0.88rem; cursor: pointer;
    display: inline-flex; align-items: center; gap: 6px;
  }
  .btn:hover { background: var(--surface-2); }
  .btn[aria-pressed="true"] {
    background: var(--accent); color: #ffffff; border-color: var(--accent);
  }
  .kpis {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 10px; padding: 14px 20px; max-width: 1480px; margin: 0 auto;
  }
  .kpi {
    background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
    padding: 10px 14px;
  }
  .kpi .lbl { font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); font-weight: 700; }
  .kpi .val { font-size: 1.45rem; font-weight: 800; margin-top: 2px; }
  .kpi .sub { font-size: 0.8rem; color: var(--muted); }
  .toolbar {
    max-width: 1480px; margin: 0 auto; padding: 0 20px 12px;
    display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between;
  }
  .tabs, .filters { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .search-wrap { display: flex; align-items: center; gap: 6px; }
  .search-wrap label { font-size: 0.85rem; font-weight: 600; color: var(--muted); }
  .search-wrap input, .search-wrap select {
    min-height: 36px; padding: 6px 10px; border: 1px solid var(--border);
    border-radius: 8px; background: var(--surface); color: var(--ink); font: inherit; font-size: 0.9rem;
  }
  main { max-width: 1480px; margin: 0 auto; padding: 0 20px 32px; }
  .layout { display: grid; grid-template-columns: 330px minmax(0, 1fr); gap: 16px; align-items: start; }
  @media (max-width: 960px) {
    .layout { grid-template-columns: 1fr; }
  }
  .panel {
    background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
    overflow: hidden;
  }
  .panel-head {
    padding: 10px 14px; background: var(--surface-2); border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
  }
  .panel-head h2 { margin: 0; font-size: 0.98rem; }
  .prog-list {
    list-style: none; margin: 0; padding: 6px; max-height: 72vh; overflow-y: auto;
    display: flex; flex-direction: column; gap: 4px;
  }
  .prog-btn {
    width: 100%; text-align: left; padding: 8px 10px; min-height: 44px;
    border-radius: 8px; border: 1px solid transparent; background: transparent;
    color: var(--ink); font: inherit; cursor: pointer;
    display: flex; flex-direction: column; gap: 3px;
  }
  .prog-btn:hover { background: var(--surface-2); }
  .prog-btn[aria-current="true"] {
    background: var(--accent-bg); border-color: var(--accent);
  }
  .prog-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; }
  .prog-name { font-weight: 700; font-size: 0.92rem; }
  .prog-scope { font-size: 0.78rem; color: var(--muted); word-break: break-word; }
  .badge {
    display: inline-flex; align-items: center; padding: 2px 7px; border-radius: 999px;
    font-size: 0.72rem; font-weight: 700; white-space: nowrap;
  }
  .b-ok { background: var(--ok-bg); color: var(--ok); }
  .b-coerced { background: var(--info-bg); color: var(--info); }
  .b-bad { background: var(--bad-bg); color: var(--bad); }
  .b-warn { background: var(--warn-bg); color: var(--warn); }
  .detail-body { padding: 14px; display: flex; flex-direction: column; gap: 14px; }
  .meta-bar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; font-size: 0.86rem; color: var(--muted); }
  .code-grid {
    display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; position: relative;
  }
  @media (max-width: 1120px) {
    .code-grid { grid-template-columns: 1fr; }
  }
  .col-card {
    border: 1px solid var(--border); border-radius: 10px; background: #fbfcfe;
    display: flex; flex-direction: column; min-width: 0;
  }
  .col-card h3 {
    margin: 0; padding: 8px 10px; font-size: 0.85rem; background: var(--surface-2);
    border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center;
  }
  .col-inner { padding: 8px; display: flex; flex-direction: column; gap: 6px; overflow-x: auto; }
  .step-item {
    border: 1px solid var(--border); border-radius: 8px; padding: 7px 9px; background: var(--surface);
    cursor: pointer; text-align: left; width: 100%; font: inherit; color: var(--ink);
    min-height: 36px; transition: border-color 0.12s, background 0.12s;
  }
  .step-item:hover, .step-item.active {
    border-color: var(--accent); background: var(--accent-bg);
  }
  .step-meta { font-size: 0.74rem; color: var(--muted); display: flex; justify-content: space-between; gap: 6px; margin-bottom: 2px; }
  .trace-pill {
    font-family: var(--mono); font-size: 0.74rem; background: var(--ok-bg); color: var(--ok);
    padding: 1px 6px; border-radius: 4px; max-width: 100%; overflow: hidden; text-overflow: ellipsis;
  }
  pre {
    margin: 0; font-family: var(--mono); font-size: 0.8rem; white-space: pre-wrap;
    word-break: break-word; line-height: 1.4;
  }
  .sql-hl { background: #fef08a; color: #111827; padding: 1px 2px; border-radius: 3px; font-weight: 700; }
  .xray-stage { position: relative; }
  svg.flow-svg {
    position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 4;
  }
  table { width: 100%; border-collapse: collapse; font-size: 0.84rem; }
  th, td {
    padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top;
  }
  th { background: var(--surface-2); font-weight: 700; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.03em; }
  .tbl-wrap { overflow-x: auto; }
  .mono { font-family: var(--mono); font-size: 0.8rem; word-break: break-word; }
  .hidden { display: none !important; }
  .sr-only {
    position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
    overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0;
  }
  @media (prefers-reduced-motion: reduce) {
    * { transition: none !important; animation: none !important; }
  }
</style>
</head>
<body>
<a class="skip" href="#main-content">Skip to comparison view</a>
<header>
  <div>
    <h1>Derpish Code Compare · B34</h1>
    <p>Side-by-side Interpreter ↔ Generated Python ↔ Generated SQL across core + all 7 context packs + core-word probes</p>
  </div>
  <div class="header-actions">
    <button type="button" id="sound-btn" class="btn" aria-pressed="false" title="Toggle subtle UI click audio">Sound: Off</button>
    <span class="badge b-info" style="background:var(--info-bg);color:var(--info);">Compiler untouched · Row-driven</span>
  </div>
</header>

<section class="kpis" aria-label="Comparison summary">
  <div class="kpi"><div class="lbl">Programs Compared</div><div class="val">""" + str(total_p) + """</div><div class="sub">""" + str(total_c) + """ subcases across 8 packs + probes</div></div>
  <div class="kpi"><div class="lbl">Clean Parity</div><div class="val">""" + str(n_full + n_coerced) + """</div><div class="sub">""" + str(n_full) + """ strict · """ + str(n_coerced) + """ SQL type-coerced</div></div>
  <div class="kpi"><div class="lbl">Mismatches Logged</div><div class="val" style="color:var(--bad);">""" + str(total_m) + """</div><div class="sub">across """ + str(n_mismatch) + """ programs (stock + boundary)</div></div>
  <div class="kpi"><div class="lbl">No SQL Yet</div><div class="val" style="color:var(--warn);">""" + str(n_nosql) + """</div><div class="sub">Python compiles; SQL awaits templates</div></div>
  <div class="kpi"><div class="lbl">SQL Fan-Out Steps</div><div class="val">""" + str(n_fanout) + """</div><div class="sub">Derpish lines inlined 2x+ in SQL</div></div>
</section>

<nav class="toolbar" aria-label="View modes and filters">
  <div class="tabs" role="group" aria-label="View mode">
    <button type="button" class="btn mode-btn" data-mode="ledger" aria-pressed="true">1 · Side-by-Side Ledger</button>
    <button type="button" class="btn mode-btn" data-mode="xray" aria-pressed="false">2 · Clause X-Ray (Fork)</button>
    <button type="button" class="btn mode-btn" data-mode="mismatches" aria-pressed="false">3 · Every Mismatch (""" + str(total_m) + """)</button>
    <button type="button" class="btn mode-btn" data-mode="coverage" aria-pressed="false">4 · Coverage &amp; Real Stage-A</button>
  </div>
  <div class="search-wrap">
    <label for="pack-filter">Pack</label>
    <select id="pack-filter"><option value="all">All packs</option></select>
    <label for="status-filter">Status</label>
    <select id="status-filter">
      <option value="all">All statuses</option>
      <option value="mismatch">Mismatch</option>
      <option value="full_match">Full Match</option>
      <option value="match_coerced_sql">Match (SQL coerced)</option>
      <option value="py_only_no_sql">Python only (No SQL yet)</option>
    </select>
    <label for="search-input">Search</label>
    <input id="search-input" type="search" placeholder="Program, scope, word..." />
  </div>
</nav>

<div id="live-status" class="sr-only" aria-live="polite"></div>

<main id="main-content">
  <section id="view-main" class="layout" aria-label="Program comparison workspace">
    <aside class="panel" aria-label="Program list">
      <div class="panel-head">
        <h2>Programs (<span id="shown-count">0</span>)</h2>
        <span style="font-size:0.76rem;color:var(--muted);">↑/↓ navigate</span>
      </div>
      <ul id="prog-list" class="prog-list"></ul>
    </aside>

    <article class="panel" aria-label="Selected program detail">
      <div class="panel-head">
        <h2 id="detail-title">Select a program</h2>
        <div id="detail-badges"></div>
      </div>
      <div class="detail-body">
        <div id="detail-meta" class="meta-bar"></div>
        <div id="xray-hint" class="hidden" style="background:var(--accent-bg);color:var(--info);padding:8px 12px;border-radius:8px;font-size:0.86rem;">
          <strong>Clause X-Ray Mode:</strong> Click any Derpish line below to trace visible flow lines to its generated Python block and every inlined SQL occurrence, plus see the live interpreter trace value for that step.
        </div>
        <div class="xray-stage" id="xray-stage">
          <svg class="flow-svg" id="flow-svg" aria-hidden="true"></svg>
          <div class="code-grid">
            <div class="col-card">
              <h3><span>Derpish Lines + Live Trace</span><span id="step-count-lbl"></span></h3>
              <div class="col-inner" id="col-derpish"></div>
            </div>
            <div class="col-card">
              <h3><span>Generated Python</span><span id="py-badge"></span></h3>
              <div class="col-inner" id="col-python"></div>
            </div>
            <div class="col-card">
              <h3><span>Generated SQL (SQLite)</span><span id="sql-badge"></span></h3>
              <div class="col-inner" id="col-sql"></div>
            </div>
          </div>
        </div>
        <div>
          <h3 style="margin:0 0 8px;font-size:0.94rem;">Execution Results (Interpreter vs Python vs SQL)</h3>
          <div class="tbl-wrap">
            <table>
              <thead>
                <tr>
                  <th>Subcase</th>
                  <th>Kind</th>
                  <th>Input</th>
                  <th>Interpreter</th>
                  <th>Python</th>
                  <th>SQL</th>
                  <th>Verdict &amp; Notes</th>
                </tr>
              </thead>
              <tbody id="cases-tbody"></tbody>
            </table>
          </div>
        </div>
      </div>
    </article>
  </section>

  <section id="view-mismatches" class="panel hidden" aria-label="Mismatch ledger">
    <div class="panel-head">
      <h2>Every Mismatch Logged (""" + str(total_m) + """ reproducible cases)</h2>
      <span style="font-size:0.82rem;color:var(--muted);">Zero compiler edits — actionable witnesses for the Derpish thread</span>
    </div>
    <div class="tbl-wrap">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Severity</th>
            <th>Target</th>
            <th>Program &amp; Scope</th>
            <th>Code</th>
            <th>Input</th>
            <th>Interpreter vs Target</th>
            <th>Root Cause &amp; Suggested Fix</th>
          </tr>
        </thead>
        <tbody id="mismatches-tbody"></tbody>
      </table>
    </div>
  </section>

  <section id="view-coverage" class="hidden" aria-label="Coverage and bulk Stage-A verification" style="display:flex;flex-direction:column;gap:16px;">
    <div class="panel">
      <div class="panel-head">
        <h2>Real Stage-A Bulk File Verification (Full Files, Not Just Samples)</h2>
        <span style="font-size:0.82rem;color:var(--muted);">ec_eligibility (49), bb_eligibility (73), hw_eligibility (51), returns (42), bb_claims_lines</span>
      </div>
      <div class="tbl-wrap">
        <table>
          <thead>
            <tr>
              <th>Dataset</th>
              <th>Program</th>
              <th>Scope</th>
              <th>Rows Tested</th>
              <th>Python Strict</th>
              <th>Py Held ID Diff</th>
              <th>SQL Match</th>
              <th>SQL Mismatch</th>
              <th>Finding</th>
            </tr>
          </thead>
          <tbody id="bulk-tbody"></tbody>
        </table>
      </div>
    </div>
    <div class="panel">
      <div class="panel-head">
        <h2>All 50 Core Words — Python &amp; SQL Template Coverage</h2>
        <span id="cov-summary-lbl" style="font-size:0.82rem;color:var(--muted);"></span>
      </div>
      <div class="tbl-wrap">
        <table>
          <thead>
            <tr>
              <th>Word</th>
              <th>Tier</th>
              <th>Python Template</th>
              <th>SQL Template</th>
            </tr>
          </thead>
          <tbody id="words-tbody"></tbody>
        </table>
      </div>
    </div>
  </section>
</main>

<script id="b34-data" type="application/json">""" + json_blob + """</script>
<script>
(function() {
  const DATA = JSON.parse(document.getElementById("b34-data").textContent);
  let state = {
    mode: "ledger",
    pack: "all",
    status: "all",
    query: "",
    selectedId: DATA.programs.length ? DATA.programs[0].case_id : null,
    selectedStep: null,
    sound: false
  };
  try {
    state.sound = localStorage.getItem("b34.sound") === "1";
  } catch (e) {}

  let audioCtx = null;
  function beep(freq, dur) {
    if (!state.sound) return;
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!audioCtx) audioCtx = new AC();
      const o = audioCtx.createOscillator();
      const g = audioCtx.createGain();
      o.type = "triangle";
      o.frequency.value = freq;
      g.gain.value = 0.04;
      o.connect(g); g.connect(audioCtx.destination);
      o.start();
      o.stop(audioCtx.currentTime + dur);
    } catch (e) {}
  }

  const esc = s => String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  function announce(msg) {
    document.getElementById("live-status").textContent = msg;
  }

  function statusBadge(st) {
    if (st === "full_match") return '<span class="badge b-ok">MATCH</span>';
    if (st === "match_coerced_sql") return '<span class="badge b-coerced">MATCH (COERCED)</span>';
    if (st === "mismatch") return '<span class="badge b-bad">MISMATCH</span>';
    return '<span class="badge b-warn">NO SQL YET</span>';
  }

  function cellBadge(st) {
    if (st === "strict_match") return '<span class="badge b-ok">strict</span>';
    if (st === "type_coerced_match") return '<span class="badge b-coerced">coerced</span>';
    if (st === "held_class_mismatch") return '<span class="badge b-bad">Held !=</span>';
    if (st === "semantic_mismatch") return '<span class="badge b-bad">MISMATCH</span>';
    if (st === "not_yet") return '<span class="badge b-warn">no SQL</span>';
    return '<span class="badge b-bad">' + esc(st) + '</span>';
  }

  // Populate pack selector
  const packs = Array.from(new Set(DATA.programs.map(p => p.pack))).sort();
  const packSel = document.getElementById("pack-filter");
  packs.forEach(pk => {
    const opt = document.createElement("option");
    opt.value = pk; opt.textContent = pk;
    packSel.appendChild(opt);
  });

  function filteredPrograms() {
    const q = state.query.trim().toLowerCase();
    return DATA.programs.filter(p => {
      if (state.pack !== "all" && p.pack !== state.pack) return false;
      if (state.status !== "all" && p.overall_status !== state.status) return false;
      if (q) {
        const hay = (p.case_id + " " + p.pack + " " + p.scope + " " + p.program + " " + p.mismatch_kinds).toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  function renderList() {
    const list = filteredPrograms();
    document.getElementById("shown-count").textContent = String(list.length);
    if (list.length && !list.some(p => p.case_id === state.selectedId)) {
      state.selectedId = list[0].case_id;
      state.selectedStep = null;
    }
    const ul = document.getElementById("prog-list");
    ul.innerHTML = list.map(p => (
      '<li><button type="button" class="prog-btn" data-id="' + esc(p.case_id) + '"' +
      (p.case_id === state.selectedId ? ' aria-current="true"' : '') + '>' +
      '<div class="prog-top"><span class="prog-name">' + esc(p.case_id + " · " + p.program) + '</span>' +
      statusBadge(p.overall_status) + '</div>' +
      '<div class="prog-scope">' + esc(p.pack) + ' · ' + esc(p.scope) + '</div>' +
      '</button></li>'
    )).join("");
    ul.querySelectorAll(".prog-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        state.selectedId = btn.dataset.id;
        state.selectedStep = null;
        const m = DATA.blobs[state.selectedId].meta;
        beep(m.overall_status === "mismatch" ? 260 : 520, 0.05);
        renderList();
        renderDetail();
        announce("Selected " + m.program + " at " + m.scope);
      });
    });
  }

  function highlightSql(fullSql, clause) {
    if (!clause) return esc(fullSql);
    const parts = fullSql.split(clause);
    if (parts.length <= 1) return esc(fullSql);
    return parts.map(esc).join('<mark class="sql-hl">' + esc(clause) + '</mark>');
  }

  function drawFlowLines() {
    const svg = document.getElementById("flow-svg");
    svg.innerHTML = "";
    if (state.mode !== "xray" || state.selectedStep === null) return;
    const stage = document.getElementById("xray-stage");
    const sr = stage.getBoundingClientRect();
    const srcEl = document.querySelector('#col-derpish .step-item[data-step="' + state.selectedStep + '"]');
    const pyEl = document.querySelector('#col-python .step-item[data-step="' + state.selectedStep + '"]');
    const sqlEls = document.querySelectorAll('#col-sql .sql-hl');
    if (!srcEl) return;

    function connect(a, b, color) {
      const ra = a.getBoundingClientRect();
      const rb = b.getBoundingClientRect();
      if (!ra.width || !rb.width) return;
      const x1 = ra.right - sr.left;
      const y1 = ra.top + ra.height / 2 - sr.top;
      const x2 = rb.left - sr.left;
      const y2 = rb.top + rb.height / 2 - sr.top;
      if (x2 < x1 - 10) return; // stacked mobile layout
      const dx = Math.max(24, (x2 - x1) * 0.45);
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("d", `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`);
      path.setAttribute("fill", "none");
      path.setAttribute("stroke", color);
      path.setAttribute("stroke-width", "2.5");
      path.setAttribute("stroke-linecap", "round");
      path.setAttribute("opacity", "0.85");
      svg.appendChild(path);
    }

    if (pyEl) connect(srcEl, pyEl, "#1d4ed8");
    if (pyEl && sqlEls.length) {
      sqlEls.forEach(el => connect(pyEl, el, "#b45309"));
    }
  }

  function renderDetail() {
    const blob = state.selectedId ? DATA.blobs[state.selectedId] : null;
    if (!blob) return;
    const m = blob.meta;
    document.getElementById("detail-title").textContent = m.case_id + " · " + m.program;
    document.getElementById("detail-badges").innerHTML =
      statusBadge(m.overall_status) + ' <span class="badge" style="background:var(--surface-2);color:var(--ink);">' + esc(m.tier) + '</span>';
    document.getElementById("detail-meta").innerHTML =
      '<span><strong>Pack:</strong> ' + esc(m.pack) + '</span>' +
      '<span><strong>Scope:</strong> <code class="mono">' + esc(m.scope) + '</code></span>' +
      '<span><strong>Takes:</strong> <code class="mono">' + esc(blob.takes) + '</code></span>' +
      '<span><strong>Gives:</strong> <code class="mono">' + esc(blob.gives) + '</code></span>' +
      '<span><strong>Determinism:</strong> ' + esc(m.determinism_ok) + '</span>' +
      (blob.about ? '<span>— ' + esc(blob.about) + '</span>' : '');

    document.getElementById("step-count-lbl").textContent = blob.lines.length + " line(s)";
    document.getElementById("py-badge").innerHTML = '<span class="badge b-ok">' + esc(m.py_compile) + '</span>';
    document.getElementById("sql-badge").innerHTML = m.sql_compile === "yes"
      ? '<span class="badge b-ok">SELECT</span>'
      : '<span class="badge b-warn">no SQL yet</span>';

    if (state.mode === "xray" && state.selectedStep === null && blob.lines.length) {
      state.selectedStep = 0;
    }

    // Col 1: Derpish lines
    const colD = document.getElementById("col-derpish");
    colD.innerHTML = blob.lines.map((ln, idx) => (
      '<button type="button" class="step-item' + (state.selectedStep === idx ? ' active' : '') + '" data-step="' + idx + '">' +
      '<div class="step-meta"><span>Step ' + esc(ln.step_num) + ' · <strong>' + esc(ln.word) + '</strong></span>' +
      (ln.sql_inline_count > 1 ? '<span class="badge b-warn">' + ln.sql_inline_count + 'x SQL</span>' : '<span>' + esc(ln.alignment_note) + '</span>') +
      '</div>' +
      '<div>' + esc(ln.derpish_line) + '</div>' +
      '<div style="margin-top:4px;"><span class="trace-pill">trace: ' + esc(ln.step_trace) + '</span></div>' +
      '</button>'
    )).join("");
    colD.querySelectorAll(".step-item").forEach(btn => {
      btn.addEventListener("click", () => {
        state.selectedStep = Number(btn.dataset.step);
        beep(640, 0.04);
        renderDetail();
      });
    });

    // Col 2: Generated Python (per-step blocks + full signature)
    const colP = document.getElementById("col-python");
    if (blob.lines.some(ln => ln.python_code)) {
      colP.innerHTML = blob.lines.map((ln, idx) => (
        '<div class="step-item' + (state.selectedStep === idx ? ' active' : '') + '" data-step="' + idx + '" tabindex="0">' +
        '<div class="step-meta"><span>_' + esc(ln.step_name) + '</span><span>' + esc(ln.word) + '</span></div>' +
        '<pre>' + esc(ln.python_code || "(inlined)") + '</pre></div>'
      )).join("") +
      '<details style="margin-top:4px;"><summary style="cursor:pointer;font-size:0.82rem;font-weight:600;padding:4px 0;">Full Python module body</summary><pre style="padding:6px;background:var(--surface);border:1px solid var(--border);border-radius:6px;">' + esc(blob.python_body) + '</pre></details>';
    } else {
      colP.innerHTML = '<pre>' + esc(blob.python_body) + '</pre>';
    }

    // Col 3: Generated SQL
    const colS = document.getElementById("col-sql");
    if (m.sql_compile === "yes") {
      const selLn = state.selectedStep !== null ? blob.lines[state.selectedStep] : null;
      const clause = selLn ? selLn.sql_clause : "";
      colS.innerHTML =
        '<pre style="padding:8px;background:var(--surface);border:1px solid var(--border);border-radius:8px;">' +
        highlightSql(blob.sql_full, clause) + '</pre>' +
        (selLn && clause ? '<div style="font-size:0.8rem;color:var(--muted);">Highlighted clause for step <strong>' + esc(selLn.step_name) + '</strong> (' + selLn.sql_inline_count + ' occurrence(s)): <code class="mono">' + esc(clause) + '</code></div>' : '');
    } else {
      colS.innerHTML = '<div style="padding:10px;background:var(--warn-bg);color:var(--warn);border-radius:8px;font-size:0.86rem;"><strong>No SQL yet:</strong> ' + esc(m.sql_why_not) + '</div>';
    }

    // Cases table
    const tbody = document.getElementById("cases-tbody");
    tbody.innerHTML = blob.cases.map(c => (
      '<tr>' +
      '<td class="mono">' + esc(c.subcase_id) + '</td>' +
      '<td>' + esc(c.kind) + '</td>' +
      '<td class="mono">' + esc(c.input_json) + '</td>' +
      '<td class="mono">' + esc(c.interp_result) + '</td>' +
      '<td class="mono">' + cellBadge(c.py_match) + '<br>' + esc(c.py_result) + '</td>' +
      '<td class="mono">' + cellBadge(c.sql_match) + '<br>' + esc(c.sql_result) + '</td>' +
      '<td>' + (c.mismatch_codes ? '<strong>' + esc(c.mismatch_codes) + '</strong>: ' : '') + esc(c.explanation) + '</td>' +
      '</tr>'
    )).join("");

    requestAnimationFrame(drawFlowLines);
  }

  function renderMismatches() {
    const tb = document.getElementById("mismatches-tbody");
    tb.innerHTML = DATA.mismatches.map(m => (
      '<tr>' +
      '<td class="mono"><strong>' + esc(m.mismatch_id) + '</strong></td>' +
      '<td><span class="badge ' + (m.severity === "high" ? "b-bad" : "b-warn") + '">' + esc(m.severity.toUpperCase()) + '</span></td>' +
      '<td><strong>' + esc(m.target.toUpperCase()) + '</strong></td>' +
      '<td><strong>' + esc(m.program) + '</strong><br><span class="mono" style="color:var(--muted);">' + esc(m.scope) + ' (' + esc(m.pack) + ')</span></td>' +
      '<td class="mono">' + esc(m.mismatch_code) + '</td>' +
      '<td class="mono">' + esc(m.input_json) + '</td>' +
      '<td class="mono"><strong>Interp:</strong> ' + esc(m.interp_result) + '<br><strong>' + esc(m.target) + ':</strong> ' + esc(m.target_result) + '</td>' +
      '<td>' + esc(m.root_cause) + '<br><em style="color:var(--ok);">Fix: ' + esc(m.suggested_fix) + '</em></td>' +
      '</tr>'
    )).join("");
  }

  function renderCoverage() {
    const s = DATA.summary;
    document.getElementById("cov-summary-lbl").textContent =
      `Shipped programs: ${s.total_shipped_programs} (Py ${s.py_standalone}+${s.py_inside_caller} caller; SQL ${s.sql_supported}/${s.total_shipped_programs}; views/targets.csv has ${s.views_targets_csv_rows} stale rows) · Core words: ${s.core_words_python}/${s.core_words_total} Py, ${s.core_words_sql}/${s.core_words_total} SQL`;
    document.getElementById("bulk-tbody").innerHTML = DATA.bulk.map(b => (
      '<tr>' +
      '<td class="mono">' + esc(b.dataset) + '</td>' +
      '<td><strong>' + esc(b.program) + '</strong></td>' +
      '<td class="mono">' + esc(b.scope) + '</td>' +
      '<td>' + esc(b.rows_tested) + '</td>' +
      '<td>' + esc(b.py_strict_match) + '</td>' +
      '<td>' + (Number(b.py_held_class_mismatch) > 0 ? '<span class="badge b-bad">' + esc(b.py_held_class_mismatch) + '</span>' : '0') + '</td>' +
      '<td>' + (b.sql_supported === "yes" ? esc(b.sql_match) : '<span class="badge b-warn">no SQL</span>') + '</td>' +
      '<td>' + (Number(b.sql_mismatch) > 0 ? '<span class="badge b-bad">' + esc(b.sql_mismatch) + '</span>' : (b.sql_supported === "yes" ? '0' : '—')) + '</td>' +
      '<td>' + esc(b.sample_finding) + '</td>' +
      '</tr>'
    )).join("");
    document.getElementById("words-tbody").innerHTML = DATA.words.map(w => (
      '<tr>' +
      '<td><strong>' + esc(w.word) + '</strong></td>' +
      '<td>' + esc(w.tier) + '</td>' +
      '<td class="mono">' + esc(w.python_template) + '</td>' +
      '<td class="mono">' + (w.has_sql === "yes" ? esc(w.sql_template) : '<span class="badge b-warn">not yet</span>') + '</td>' +
      '</tr>'
    )).join("");
  }

  function setMode(mode) {
    state.mode = mode;
    document.querySelectorAll(".mode-btn").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.mode === mode)));
    const isMain = (mode === "ledger" || mode === "xray");
    document.getElementById("view-main").classList.toggle("hidden", !isMain);
    document.getElementById("xray-hint").classList.toggle("hidden", mode !== "xray");
    document.getElementById("view-mismatches").classList.toggle("hidden", mode !== "mismatches");
    document.getElementById("view-coverage").classList.toggle("hidden", mode !== "coverage");
    if (mode === "xray" && state.selectedStep === null) state.selectedStep = 0;
    if (isMain) renderDetail();
    beep(440, 0.04);
    announce("Switched to " + mode + " view");
  }

  document.querySelectorAll(".mode-btn").forEach(b => b.addEventListener("click", () => setMode(b.dataset.mode)));
  packSel.addEventListener("change", () => { state.pack = packSel.value; renderList(); renderDetail(); });
  document.getElementById("status-filter").addEventListener("change", e => { state.status = e.target.value; renderList(); renderDetail(); });
  document.getElementById("search-input").addEventListener("input", e => { state.query = e.target.value; renderList(); renderDetail(); });

  const soundBtn = document.getElementById("sound-btn");
  function syncSoundBtn() {
    soundBtn.setAttribute("aria-pressed", String(state.sound));
    soundBtn.textContent = state.sound ? "Sound: On" : "Sound: Off";
  }
  syncSoundBtn();
  soundBtn.addEventListener("click", () => {
    state.sound = !state.sound;
    try { localStorage.setItem("b34.sound", state.sound ? "1" : "0"); } catch (e) {}
    syncSoundBtn();
    beep(580, 0.05);
  });

  document.addEventListener("keydown", e => {
    const tag = (e.target && e.target.tagName) || "";
    if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") return;
    if (e.key === "/") { e.preventDefault(); document.getElementById("search-input").focus(); }
    else if (e.key === "1") setMode("ledger");
    else if (e.key === "2") setMode("xray");
    else if (e.key === "3") setMode("mismatches");
    else if (e.key === "4") setMode("coverage");
    else if ((e.key === "ArrowDown" || e.key === "ArrowUp") && (state.mode === "ledger" || state.mode === "xray")) {
      const list = filteredPrograms();
      const idx = list.findIndex(p => p.case_id === state.selectedId);
      if (idx >= 0) {
        const next = e.key === "ArrowDown" ? Math.min(list.length - 1, idx + 1) : Math.max(0, idx - 1);
        if (next !== idx) {
          e.preventDefault();
          state.selectedId = list[next].case_id;
          state.selectedStep = null;
          renderList();
          renderDetail();
        }
      }
    }
  });
  window.addEventListener("resize", drawFlowLines);

  renderList();
  renderDetail();
  renderMismatches();
  renderCoverage();
})();
</script>
</body>
</html>
"""


def build_all():
    data = run_comparison()
    write_csv(os.path.join(VIEWS_DIR, "code_compare_programs.csv"), data["programs"])
    write_csv(os.path.join(VIEWS_DIR, "code_compare_lines.csv"), data["lines"])
    write_csv(os.path.join(VIEWS_DIR, "code_compare_cases.csv"), data["cases"])
    write_csv(os.path.join(VIEWS_DIR, "code_compare_mismatches.csv"), data["mismatches"])
    write_csv(os.path.join(VIEWS_DIR, "code_compare_bulk.csv"), data["bulk"])
    html_out = render_html(data)
    with open(os.path.join(VIEWS_DIR, "code_compare.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html_out)
    return data


def check_all():
    data = run_comparison()
    expected = {
        "code_compare_programs.csv": data["programs"],
        "code_compare_lines.csv": data["lines"],
        "code_compare_cases.csv": data["cases"],
        "code_compare_mismatches.csv": data["mismatches"],
        "code_compare_bulk.csv": data["bulk"],
    }
    errors = []
    for fname, rows in expected.items():
        path = os.path.join(VIEWS_DIR, fname)
        if not os.path.exists(path):
            errors.append("missing %s" % fname)
            continue
        with open(path, newline="", encoding="utf-8") as f:
            got = list(csv.DictReader(f))
        want = [{k: str(v) for k, v in r.items()} for r in rows]
        if got != want:
            errors.append("%s drifted from fresh build (%d vs %d rows)" % (fname, len(got), len(want)))
    html_path = os.path.join(VIEWS_DIR, "code_compare.html")
    if not os.path.exists(html_path):
        errors.append("missing code_compare.html")
    else:
        got_html = open(html_path, encoding="utf-8").read()
        if got_html != render_html(data):
            errors.append("code_compare.html drifted from fresh build")
    return errors


def self_test():
    """Deliberate-break mutation tests proving the harness catches real Python and SQL regressions."""
    base = run_comparison()
    base_m = len(base["mismatches"])
    results = []

    # Mutant 1: corrupt Python 'at least' (> instead of >=)
    m1 = run_comparison(py_tpl_override={"at least": "({1} > {2})"})
    results.append(("M1: Python at_least (> vs >=)", len(m1["mismatches"]) > base_m, len(m1["mismatches"]) - base_m))

    # Mutant 2: corrupt SQL 'is' (<> instead of =)
    m2 = run_comparison(sql_tpl_override={"is": "({1} <> {2})"})
    results.append(("M2: SQL is (<> vs =)", len(m2["mismatches"]) > base_m, len(m2["mismatches"]) - base_m))

    # Mutant 3: corrupt Python 'day before' (+1 day instead of -1)
    m3 = run_comparison(py_tpl_override={"day before": "({1} + dt.timedelta(days=1))"})
    results.append(("M3: Python day_before (+1d vs -1d)", len(m3["mismatches"]) > base_m, len(m3["mismatches"]) - base_m))

    # Mutant 4: corrupt SQL 'day before' (+1 day instead of -1)
    m4 = run_comparison(sql_tpl_override={"day before": "DATE({1}, '+1 day')"})
    results.append(("M4: SQL day_before (+1d vs -1d)", len(m4["mismatches"]) > base_m, len(m4["mismatches"]) - base_m))

    # Mutant 5: corrupt SQL 'month of' (wrong substr length)
    m5 = run_comparison(sql_tpl_override={"month of": "SUBSTR({1}, 1, 4)"})
    results.append(("M5: SQL month_of (len 4 vs 7)", len(m5["mismatches"]) > base_m, len(m5["mismatches"]) - base_m))

    # Mutant 6: corrupt Python 'plus' (- instead of +)
    m6 = run_comparison(py_tpl_override={"plus": "({1} - {2})"})
    results.append(("M6: Python plus (- vs +)", len(m6["mismatches"]) > base_m, len(m6["mismatches"]) - base_m))

    return results


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", action="store_true", help="Generate comparison CSVs and HTML view")
    ap.add_argument("--check", action="store_true", help="Verify generated CSVs and HTML match fresh build")
    ap.add_argument("--self-test", action="store_true", help="Run deliberate-break mutation tests")
    args = ap.parse_args(argv)
    if not (args.build or args.check or args.self_test):
        args.build = True
    if args.build:
        data = build_all()
        print(
            "Built B34 comparison: %d programs, %d line rows, %d subcases, %d mismatches, %d bulk checks"
            % (len(data["programs"]), len(data["lines"]), len(data["cases"]), len(data["mismatches"]), len(data["bulk"]))
        )
    if args.check:
        errs = check_all()
        if errs:
            for e in errs:
                print("FAIL:", e)
            return 1
        print("OK: all generated CSVs and HTML match fresh build")
    if args.self_test:
        res = self_test()
        bad = 0
        for name, ok, delta in res:
            print("%s %s (+%d new mismatches)" % ("OK  " if ok else "FAIL", name, delta))
            if not ok:
                bad += 1
        if bad:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
