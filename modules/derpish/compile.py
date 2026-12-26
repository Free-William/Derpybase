#!/usr/bin/env python3
# Team DERPY (Claude, thread "Design Derpish, the plain-English language"), 2026-12-16.
"""Derpish to Python and SQL (EXPERIMENT).

Will (2026-12-16): make it a mission for Derpish to translate directly into Python and SQL, and later other
languages. At that level the result needn't be as readable, but it keeps the Derpish phrasing wherever it can.

The translation is rows too: rows/targets.csv holds one template per core word per language, with numbered slots
{1}, {2}... (the same shape as the code-as-layer thread's shapes.csv, so a code shape a Derpish program can fill
gets a Derpish word). Nothing here knows what a word means; it fills templates from a program's step rows.

Python keeps Derpish's meaning exactly: every step becomes a small function worked out the first time it is
needed (so an 'either' works out only the branch it takes), a program handed to another is written inside it (so
it sees its caller's names, as in Derpish), and each step carries its Derpish sentence as a comment.

SQL covers row-level programs (one answer per input row), single-table scalar-returning list programs (one summary
row), and single-table ordered scalar-list programs (one ordered row per item) using words with SQL templates; anything
else says why it has no SQL yet.

SQLite parity boundary (B35):
  - Exact field names: SQLite binds declared columns case-insensitively (`Person` matches `person`), so check exact
    source headers / `PRAGMA table_xinfo` via `sql_fields()` / `check_sql_table()` before running generated SQL.
  - Raw staging & copies: stage unvalidated inputs in untyped columns (`CREATE TABLE t(col, ...)`) or `STRICT ANY`
    (`CREATE TABLE t(col ANY, ...) STRICT`). Typed columns (`TEXT`, `NUMERIC`, `INTEGER`, or non-`STRICT` `ANY`)
    coerce values on insert (`0 -> "0"`, `"01" -> 1`) before Derpish runs. When rebuilding or copying a `STRICT ANY`
    table, preserve `STRICT` (`PRAGMA table_list.strict`) and compare `typeof(col)` and exact `COLLATE BINARY` values
    against the source before counting; casting coerced values back to `TEXT` cannot recover them.
    Checked views require allow_raw_view=True and an unchanged projection from one raw base table.
  - Source order contract: table-level operations that depend on input order (`in order of` ties, `first of`,
    `last of`, `without repeats`, first-hold selection) and row-level queries use `src.rowid` by default. That
    matches input order only on plain rowid tables loaded sequentially without explicit `rowid` overrides. An unread
    column named `rowid` (any case, e.g. `RoWiD`) shadows SQLite's implicit `rowid`, views and `WITHOUT ROWID` tables
    have no implicit `rowid`, and an `INTEGER PRIMARY KEY` aliases `rowid` to arbitrary key values. Pass a verified
    monotonic integer `order_col=...` to `to_sql()` / `check_sql_table()` / `run_sql_table()` (emitting explicit
    `ORDER BY` on both direct and layered row queries, and ordering table-level operations including `add up` by
    `src."<order_col>"`), or let preflight reject ambiguous staging. Preflight resolves unqualified table names in
    SQLite lookup order (`temp`, `main`, attached schemas by attachment order) and uses `PRAGMA index_list`
    (`origin == 'pk'`) rather than DDL regexes. On connections whose attached or temporary schemas change while
    statement caching is enabled (`cached_statements > 0`), use `checked_sql()` or `run_sql_table()` (or pass
    `schema=...` to `to_sql()`) so preflight and execution stay together and the source `FROM` binds the resolved
    schema and table as separately quoted identifiers (`"schema"."table"`).
  - Per-row missing keys: sources where key absence differs from explicit `NULL` must check key presence before
    projecting into a fixed nullable SQL column.
  - Comparisons, ordering, and set ops pin `COLLATE BINARY` on both sides so `NOCASE`/`RTRIM` columns never merge
    distinct text, and normalize text sort/order keys to exact Unicode code-point order (fast-pathed on UTF-8,
    NUL-safe UTF-16 decoding on UTF-16le/UTF-16be) so SQLite exports match Python across all database encodings.
  - Explicit result ordering: `checked_sql()` and `run_sql_table()` always emit explicit `ORDER BY` (by `order_col`,
    verified `src.rowid`, list ordinal, or group key order), and `load_sql()` orders by primary key (in Unicode
    code-point order) or an unshadowed implicit `rowid` alias (`rowid`, `_rowid_`, `oid`) rather than relying on
    SQLite scan or covering-index order.
  - Compare hold status (`answer IS NULL` / `hold_reason IS NOT NULL`) separately from diagnostic text formatting,
    since SQLite `quote()` formats blobs (`X'41'`) and floats (`1.0e+20`) differently from Python `repr()`.

  python compile.py python PROGRAM --scope S          the program as a Python module
  python compile.py sql PROGRAM --scope S --table T [--schema SCH] [--order-col COL]   one SELECT over a table
"""

import argparse
import builtins
import csv
import datetime as dt
import hashlib
import inspect
import keyword
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import derpish as dl  # noqa: E402


class NoSQL(Exception):
    """Why a program has no SQL yet."""


class SQLTableError(ValueError):
    """A SQLite table or view violates the Derpish SQL parity boundary."""


def templates(T, lang):
    with open(os.path.join(T.rows, "targets.csv"), newline="", encoding="utf-8") as f:
        return {r["word"]: r["template"] for r in csv.DictReader(f) if r["lang"] == lang}


def fill(template, parts):
    return re.sub(r"\{(\d)\}", lambda m: parts[int(m.group(1)) - 1], template)


def ident(name):
    """A Python name for a Derpish name, one to one. A plain name (lowercase words and digits, single spaces) reads as
    itself with underscores; any other name gets a short hash after a double underscore, which no plain name has, so
    two different names never become the same function (C55: 'a-b' and 'a b' were one, and the answer depended on
    which came last)."""
    s = re.sub(r"[^0-9a-zA-Z]+", "_", name.strip()).strip("_").lower() or "x"
    if name != s.replace("_", " ") or s[0].isdigit():
        s = "%s__h%s" % ("n_" + s if s[0].isdigit() else s, hashlib.sha1(name.encode("utf-8")).hexdigest()[:8])
    return s + "_" if keyword.iskeyword(s) else s


def number(a):
    """A number as Python and SQL read it: '01' is 1 (C55: Python refuses a leading zero)."""
    return str(int(a))


def literal(row, key="", scope=""):
    if row is None:
        raise ValueError("%r is set lower down than %s; write it at a scope that sets it" % (key, scope or "everywhere"))
    v = dl.ctx_value(row)
    if isinstance(v, dt.date):
        return "dt.date(%d, %d, %d)" % (v.year, v.month, v.day)
    return repr(v)


# ---------------------------------------------------------------------------------------------------- Python
HELPERS = [dl.unsure_as, dl._sort, dl._TypedGroups, dl._pile_map, dl._groups, dl._checked_date, dl.read_date, dl.read_cents, dl.days_from, dl._day, dl.month_of, dl.week_of, dl.quarter_of, dl.year_of, dl.day_of_month, dl.share_out, dl.divided_by, dl._HeldType, dl.Held, dl.held_last, dl.group_keys, dl.day_before, dl.days_after, dl._ends, dl.smallest_of, dl.largest_of, dl.first_n_of, dl.last_n_of, dl._round_units, dl._round_ratio, dl._scaled_decimal, dl.rounded_to, dl.next_after, dl.every_nth, dl.as_it_was_at, dl.up_to_n_tries, dl._held3, dl.then_, dl.came_in_time, dl.rounded_dir, dl.pair_up, dl.multiple, dl.who_can, dl.local_time, dl.every_day_at, dl.day_each_month, dl.is_allowed, dl.median_of, dl.match_by, dl.match_all_by, dl.compare, dl.split_at, dl.set_aside, dl.first_where,
           dl._both, dl._any_of, dl._held2, dl.field_spelling, dl._field, dl.whole_field, dl.is_empty, dl.add_up, dl._CountedType, dl.Counted, dl.counted_total, dl.total_of, dl.add_up_each, dl.divide_each, dl.same_value, dl.ending_of, dl.one_of_values, dl._count, dl.numbered_from, dl.from_place]


def _groups_by(xs, key):
    return _groups(xs, key)


# Emit imports and reserve their bindings from the same rows.
_PY_IMPORTS = (("collections.abc", "collections.abc"), ("calendar", "calendar"), ("csv", "csv"), ("datetime", "dt"), ("decimal", "decimal"),
               ("fractions", "fractions"), ("functools", "functools"), ("os", "os"), ("re", "re"))


def _uses_global(symbol):
    return (hasattr(builtins, symbol) or symbol in ("groups_by", "collections", "unsure_kinds") or any(symbol == alias for _, alias in _PY_IMPORTS)
            or any(symbol == h.__name__ for h in HELPERS))


def _outer_name(name):
    symbol = ident(name)
    return "_program_" + symbol if _uses_global(symbol) else symbol


def _input_name(name):
    # Parameters also enclose nested programs and step decorators. No ident
    # ends in two underscores, even for a literal name like "max__".
    symbol = ident(name)
    return symbol + "__" if _uses_global(symbol) else symbol


def _docstring(text):
    # Keep ordinary exports readable and escape row text Python would reinterpret.
    if not text.isprintable() or '"' in text or "\\" in text:
        return repr(text)
    return '"""%s"""' % text


def to_python(T, program, scope):
    """A Python module that works out `program` at `scope` exactly as Derpish does."""
    tpl = templates(T, "python")
    title = "%s at %s: written from Derpish rows by modules/derpish/compile.py. Change the rows, not this file."
    out = [_docstring(title % (program, scope)), "",
           *["import " + mod + (" as " + alias if mod != alias else "") for mod, alias in _PY_IMPORTS], "",
           "D = dt.date", "ROUND_MODE = %r" % dl.ROUND_MODE, "", ""]
    # Standalone exports carry the allowed kinds without needing the source CSV at runtime.
    out += ["def unsure_kinds():", "    return %r" % dl.unsure_kinds(), "", ""]
    for h in HELPERS:
        out += [inspect.getsource(h).rstrip(), "", ""]
    # Step functions start with one underscore. Keep logic helpers outside that namespace.
    out += ["__both = _both", "__any_of = _any_of", "___held2 = _held2", "___held3 = _held3", "", ""]
    out += [inspect.getsource(_groups_by).replace("_groups_by", "groups_by").rstrip(), "", ""]
    out += _py_def(T, tpl, program, scope, 0, [])
    if any(line.lstrip().startswith("def ___apply(") for line in out):
        out += _option_dispatch(T, tpl, scope)
    out += ["", "", "answer = %s" % _outer_name(program), ""]
    return "\n".join(out)


def _option_dispatch(T, tpl, scope):
    """Emit visible unary choices once. Even an option containing another choice
    can reuse the dispatcher. Never turn runtime strings into Python source."""
    lines = ["", "", "def ___dispatch(___name, ___value, ___caller):"]
    for name in sorted(set(T.words) | {n for n, _ in T.programs}):
        program = T.program(name, scope)
        if not program and name not in T.words:
            continue
        if len(T.slots(name, scope)[0]) != 1:
            continue
        lines.append("    if ___name == %r:" % name)
        if program:
            try:
                body = _py_def(T, tpl, name, scope, 2, [{"dynamic": True}])
            except (ValueError, KeyError) as exc:
                # Unavailable context in one option must not disable other choices.
                lines.append("        raise %s(%r)" % ("KeyError" if isinstance(exc, KeyError) else "ValueError", exc.args[0]))
            else:
                lines.extend(body)
                lines.append("        return %s(___value)" % _inner_name(name))
        elif name in tpl:
            lines.append("        return " + fill(tpl[name], ["___value"]))
        else:
            lines.append("        raise KeyError(___name)")
    return lines + ["    raise KeyError(___name)"]


def _option_caller(frames):
    # Capture thunks, so unselected choices never force a pending step.
    refs = {}
    for f in frames:
        if f.get("dynamic"):
            continue
        refs.update({n: "_" + ident(n) for n in f["steps"]})
        refs.update({n: "lambda: " + _input_name(n) for n in f["takes"]})
    items = ["**___caller"] if frames[0].get("dynamic") else []
    items.extend("%r: %s" % (n, refs[n]) for n in sorted(refs))
    return "{" + ", ".join(items) + "}"


def _inner_name(name):
    # Env resolves program calls separately from values. Inputs have no leading
    # underscore and cached steps have one, so give nested programs two.
    return "__" + ident(name)


def _py_def(T, tpl, name, scope, depth, frames):
    p = T.program(name, scope)
    key = (p["program"], p["scope"])
    takes = p["takes"].split("|")
    steps = T.steps.get(key, [])
    pad = "    " * depth
    frame = {"takes": set(takes), "steps": {s["name"] for s in steps}}
    frames = frames + [frame]
    symbol = _inner_name(name) if depth else _outer_name(name)
    params = ", ".join(_input_name(t) for t in takes)
    doc = _docstring("%s (%s, set at %s)" % (p["about"], p["says"], p["scope"]))
    lines = []
    if not depth:
        # Keep the exported keyword arguments. Only the implementation needs
        # safe locals, and it must live outside the wrapper's lexical scope.
        public = ", ".join(ident(t) for t in takes)
        if public != params:
            lines += ["def %s(%s):" % (symbol, public), "    " + doc, "    return _impl(%s)" % public, "", ""]
            symbol = "_impl"
    lines += ["%sdef %s(%s):" % (pad, symbol, params),
              pad + "    " + doc]
    # programs this one hands on or calls, written inside it so they see its names (Derpish's rule)
    inner = []
    for s in steps:
        slots, _ = T.slots(s["word"], scope)
        args = s["args"].split("|") if s["args"] else []
        if T.word(s["word"], scope)[0] == "program":
            inner.append(s["word"])
        inner += [a for a, sl in zip(args, slots) if sl == "program" and T.program(a, scope)]
    for n in dict.fromkeys(inner):
        if any(n == f.get("name") for f in frames):
            raise ValueError("%s calls itself; Derpish programs don't" % n)
        lines += _py_def(T, tpl, n, scope, depth + 1, frames[:-1] + [dict(frame, name=name)])
    if any("___apply(" in tpl.get(s["word"], "") and not T.program(s["word"], scope) for s in steps):
        lines += [pad + "    def ___apply(___key, ___item):",
                  pad + "        return ___dispatch(___key, ___item, %s)" % _option_caller(frames)]
    sentences = dl.render_steps(T, name, scope)
    for s, said in zip(steps, sentences):
        expr = _py_expr(T, tpl, s, scope, frames)
        # Keep rendered text on one valid Python comment line.
        comment = said.split(". ", 1)[1].replace("\0", r"\x00").replace("\r", r"\r").replace("\n", r"\n")
        lines += ["%s    # %s" % (pad, comment),
                  "%s    @functools.cache" % pad,
                  "%s    def _%s():" % (pad, ident(s["name"])),
                  "%s        return %s" % (pad, expr)]
    gives = p["gives"].split("|")
    ref = lambda g: _py_ref(g, frames)
    if len(gives) == 1:
        lines.append("%s    return %s" % (pad, ref(gives[0])))
    else:
        lines.append("%s    return {%s}" % (pad, ", ".join("%r: %s" % (g, ref(g)) for g in gives)))
    return lines


class NeedsCaller(KeyError):
    """A program that reads a name only its caller has (Derpish sub-programs see their caller's names)."""


def _py_ref(name, frames):
    for f in reversed(frames):
        if f.get("dynamic"):
            return "___caller[%r]()" % name
        if name in f["takes"]:
            return _input_name(name)
        if name in f["steps"]:
            return "_%s()" % ident(name)
    raise NeedsCaller(name)


def _py_expr(T, tpl, s, scope, frames):
    slots, _ = T.slots(s["word"], scope)
    args = s["args"].split("|") if s["args"] else []
    parts = []
    for a, sl in zip(args, slots):
        k = dl.arg_kind(a)
        if k == "ctx":
            row = T.ctx(a[1:], scope)
            parts.append("(%s)" % literal(row, a[1:], scope))
        elif k == "text":
            parts.append(repr(a[1:-1]))
        elif k == "number":
            parts.append(number(a))
        elif sl == "program":
            if T.program(a, scope):
                parts.append(_inner_name(a))
            else:   # a core word handed on by name, such as 'month of' to group
                parts.append("(lambda x: %s)" % fill(tpl[a], ["x"]))
        else:
            parts.append(_py_ref(a, frames))
    if T.word(s["word"], scope)[0] == "program":
        return "%s(%s)" % (_inner_name(s["word"]), ", ".join(parts))
    return fill(tpl[s["word"]], parts)


def load_python(T, program, scope):
    """Compile and load the generated module; returns its function for `program`."""
    ns = {}
    # compile rejects NUL in filenames. Keep traceback labels on one line.
    label = program if program.isprintable() else repr(program)
    exec(compile(to_python(T, program, scope), "<derpish %s>" % label, "exec"), ns)
    # Loaded functions exchange holds with the interpreter and each other.
    # Their helpers resolve Held at call time. Standalone exports keep their own class.
    ns["Held"] = dl.Held
    ns["Counted"] = dl.Counted
    ns["_TypedGroups"] = dl._TypedGroups
    return ns["answer"]


# ---------------------------------------------------------------------------------------------------- SQL
_SQL_HELD2_WORDS = {
    "plus", "minus", "times", "divided by",
    "at least", "more than", "less than", "is before",
    "smaller of", "larger of", "earlier of", "later of",
    "days between",
}
_SQL_HELD1_DATE_WORDS = {"week of", "year of", "quarter of"}


def _sql_quote_safe(expr):
    """SQLite quote() that surfaces embedded NUL bytes instead of silently truncating at NUL."""
    return (
        "(CASE WHEN typeof(%s) = 'text' AND instr(%s, char(0)) > 0 "
        "THEN quote(substr(%s, 1, instr(%s, char(0)) - 1) || '\\x00...') ELSE quote(%s) END)"
    ) % (expr, expr, expr, expr, expr)


def _sql_gregorian_last_day(y_expr, m_expr):
    """Exact Gregorian month length (28/29/30/31) for years 1..9999 in pure SQLite arithmetic."""
    return (
        "(CASE WHEN (%s) IN (4, 6, 9, 11) THEN 30 "
        "WHEN (%s) = 2 THEN CASE WHEN ((%s) %% 4 = 0 AND ((%s) %% 100 <> 0 OR (%s) %% 400 = 0)) THEN 29 ELSE 28 END "
        "ELSE 31 END)"
    ) % (m_expr, m_expr, y_expr, y_expr, y_expr)


def _sql_month_parse(mv):
    """Return (valid_m, y_int, m_int, last_day) SQL expressions matching Python day_of_month() month parsing."""
    tm = "trim(%s, ' ' || char(9) || char(10) || char(13))" % mv
    dp = "instr(%s, '-')" % tm
    ys = "substr(%s, 1, %s - 1)" % (tm, dp)
    ms = "substr(%s, %s + 1)" % (tm, dp)
    y_int = "CAST(%s AS INTEGER)" % ys
    m_int = "CAST(%s AS INTEGER)" % ms
    valid_m = (
        "(typeof(%s) = 'text' AND instr(%s, char(0)) = 0 "
        "AND %s > 1 AND instr(%s, '-') = 0 "
        "AND length(%s) BETWEEN 1 AND 4 AND %s NOT GLOB '*[^0-9]*' "
        "AND length(%s) BETWEEN 1 AND 2 AND %s NOT GLOB '*[^0-9]*' "
        "AND %s BETWEEN 1 AND 9999 AND %s BETWEEN 1 AND 12)"
    ) % (mv, mv, dp, ms, ys, ys, ms, ms, y_int, m_int)
    last_day = _sql_gregorian_last_day(y_int, m_int)
    return valid_m, y_int, m_int, last_day


def _sql_valid_iso_day(dv):
    """SQL predicate verifying dv is an exact Gregorian YYYY-MM-DD calendar date (years 0001..9999)."""
    y_int = "CAST(SUBSTR(%s, 1, 4) AS INTEGER)" % dv
    m_int = "CAST(SUBSTR(%s, 6, 2) AS INTEGER)" % dv
    d_int = "CAST(SUBSTR(%s, 9, 2) AS INTEGER)" % dv
    last_day = _sql_gregorian_last_day(y_int, m_int)
    return (
        "(typeof(%s) = 'text' AND instr(%s, char(0)) = 0 "
        "AND %s GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' "
        "AND %s BETWEEN 1 AND 9999 AND %s BETWEEN 1 AND 12 "
        "AND %s BETWEEN 1 AND %s)"
    ) % (dv, dv, dv, y_int, m_int, d_int, last_day)


def _sql_coalesce(xs):
    xs = [x for x in xs if x]
    if not xs:
        return None
    return xs[0] if len(xs) == 1 else "COALESCE(%s)" % ", ".join(xs)


def _sql_any_pred(ps):
    ps = [x for x in ps if x]
    if not ps:
        return None
    cur = list(ps)
    while len(cur) > 1:
        nxt = []
        for i in range(0, len(cur), 2):
            if i + 1 < len(cur):
                nxt.append("(%s OR %s)" % (cur[i], cur[i + 1]))
            else:
                nxt.append(cur[i])
        cur = nxt
    return cur[0]


def _sql_concat(parts, sep):
    if not parts:
        return "''"
    cur = list(parts)
    while len(cur) > 1:
        nxt = []
        for i in range(0, len(cur), 2):
            if i + 1 < len(cur):
                nxt.append("(%s || %s || %s)" % (cur[i], sep, cur[i + 1]))
            else:
                nxt.append(cur[i])
        cur = nxt
    return cur[0]


def _sql_table_ref(table, schema=None):
    """Quote a table name, optionally qualified with a separately quoted schema identifier."""
    if schema is None:
        return _q(table)
    if not isinstance(schema, str) or not schema:
        raise ValueError("schema must be a non-empty schema name")
    return "%s.%s" % (_q(schema), _q(table))


_PATCH_HOLD_COL = "derpish hold_reason"
_PATCH_OBJ_COL = "derpish patch"


def _record_patch_collisions(patch_keys, has_hold_col, source_cols, table):
    """Return collision problems between patched fields, the diagnostic column, and declared source columns."""
    problems = []
    source_list = list(source_cols)
    source_set = set(source_list)
    source_fold = {}
    for col in source_list:
        source_fold.setdefault(_sqlite_fold(col), []).append(col)
    if has_hold_col:
        hold_fold = _sqlite_fold(_PATCH_HOLD_COL)
        for col in source_fold.get(hold_fold, []):
            problems.append(
                "column %r on %s collides with the record_patch diagnostic column %r"
                % (col, table, _PATCH_HOLD_COL)
            )
        for k in patch_keys:
            if _sqlite_fold(k) == hold_fold:
                problems.append(
                    "patched field %r collides with the record_patch diagnostic column %r"
                    % (k, _PATCH_HOLD_COL)
                )
    seen_patch = {}
    for k in patch_keys:
        kf = _sqlite_fold(k)
        if kf in seen_patch and seen_patch[kf] != k:
            problems.append(
                "patched fields %r and %r collide case-insensitively in SQLite"
                % (seen_patch[kf], k)
            )
        else:
            seen_patch[kf] = k
        if k not in source_set:
            for col in source_fold.get(kf, []):
                problems.append(
                    "patched field %r collides case-insensitively with declared column %r on %s"
                    % (k, col, table)
                )
    return problems


_SQL_ORDER_CMP_OPS = {
    "is before": "<",
    "less than": "<",
    "more than": ">",
    "at least": ">=",
}
_SQL_ORDER_PICK_OPS = {
    "smaller of": "<=",
    "earlier of": "<=",
    "larger of": ">=",
    "later of": ">=",
}
_SQL_SIMPLE_REF_RE = re.compile(
    r"""^(?:(?:[A-Za-z_][A-Za-z0-9_]*\.)?(?:"(?:[^"]|"")*"|[A-Za-z_][A-Za-z0-9_]*)|-?\d+(?:\.\d+)?|'(?:[^']|'')*')$"""
)


def _sql_unicode_key(expr):
    """Return a SQLite expression that orders values in exact Unicode code-point order across UTF-8, UTF-16le, and
    UTF-16be while preserving SQLite storage-class ordering (`NULL < numeric < text < blob`) and embedded NUL bytes.

    On UTF-8 databases (`hex('A') = '41'`), `COLLATE BINARY` already matches Unicode code-point order so simple
    references short-circuit with zero recursion. On UTF-16le/UTF-16be, `hex()` preserves NUL bytes and each BMP code
    unit encodes as `'0' || u_be` while each supplementary surrogate pair encodes as `'1' || high_be || low_be`
    (pure ASCII hex, strictly monotonic in Unicode scalar value). Compound expressions use a single-reference CTE to
    prevent exponential SQL growth.
    """
    u1 = "(CASE WHEN le THEN substr(h, p + 2, 2) || substr(h, p, 2) ELSE substr(h, p, 4) END)"
    u2 = "(CASE WHEN le THEN substr(h, p + 6, 2) || substr(h, p + 4, 2) ELSE substr(h, p + 4, 4) END)"
    is_sur = "(%s BETWEEN 'D800' AND 'DBFF' AND p + 7 <= n AND %s BETWEEN 'DC00' AND 'DFFF')" % (u1, u2)
    if _SQL_SIMPLE_REF_RE.match(expr):
        return (
            "(CASE WHEN typeof(%s) <> 'text' OR hex('A') = '41' THEN (+(%s)) COLLATE BINARY "
            "ELSE (WITH RECURSIVE _derpish_uk(h, p, n, le, k) AS ("
            "SELECT hex(%s), 1, length(hex(%s)), (hex('A') = '4100'), '' "
            "UNION ALL "
            "SELECT h, CASE WHEN %s THEN p + 8 ELSE p + 4 END, n, le, "
            "k || CASE WHEN %s THEN '1' || %s || %s ELSE '0' || %s END "
            "FROM _derpish_uk WHERE p <= n"
            ") SELECT k FROM _derpish_uk WHERE p > n) END) COLLATE BINARY"
            % (expr, expr, expr, expr, is_sur, is_sur, u1, u2, u1)
        )
    return (
        "(WITH RECURSIVE _derpish_uk(x, h, p, n, le, k) AS ("
        "SELECT (%s), NULL, 0, -1, 0, NULL "
        "UNION ALL "
        "SELECT x, CASE WHEN p = 0 THEN hex(x) ELSE h END, "
        "CASE WHEN p = 0 THEN 1 WHEN %s THEN p + 8 ELSE p + 4 END, "
        "CASE WHEN p = 0 THEN length(hex(x)) ELSE n END, "
        "CASE WHEN p = 0 THEN (hex('A') = '4100') ELSE le END, "
        "CASE WHEN p = 0 THEN '' ELSE k || CASE WHEN %s THEN '1' || %s || %s ELSE '0' || %s END END "
        "FROM _derpish_uk WHERE (p = 0 AND typeof(x) = 'text' AND hex('A') <> '41') OR (p > 0 AND p <= n)"
        ") SELECT CASE WHEN typeof(x) <> 'text' OR hex('A') = '41' THEN (+x) COLLATE BINARY ELSE k COLLATE BINARY END "
        "FROM _derpish_uk WHERE (p = 0 AND (typeof(x) <> 'text' OR hex('A') = '41')) OR (p > 0 AND p > n)) COLLATE BINARY"
        % (expr, is_sur, is_sur, u1, u2, u1)
    )


def _compile_sql_with_fields(T, program, scope, table, order_col=None, schema=None, *, table_cols=None, explicit_order=False,
                             check_patch_collisions=True):
    try:
        sql, fields, kind, patch_info = _compile_row_sql(
            T, program, scope, table, order_col=order_col, schema=schema,
            table_cols=table_cols, explicit_order=explicit_order,
            check_patch_collisions=check_patch_collisions,
        )
        return sql, fields, kind, patch_info
    except NoSQL as row_err:
        try:
            sql, fields, kind = _TableSQL(
                T, scope, table, order_col=order_col, schema=schema, table_cols=table_cols,
            ).compile_with_fields(program)
            return sql, fields, kind, None
        except NoSQL as tbl_err:
            if _uses_list_word(T, program, scope):
                if (
                    "the word '" in str(row_err)
                    and "the word '" not in str(tbl_err)
                    and not any("the word %r" % w in str(row_err) for w in _TABLE_LIST_WORDS)
                ):
                    raise row_err
                raise tbl_err
            raise row_err


def load_sql(conn, T, program, scope, table):
    """Bind a row recipe to declared names and order the scan explicitly by its primary key (in Unicode code-point
    order) or an unshadowed implicit `rowid` alias (`rowid`, `_rowid_`, or `oid`)."""
    resolved_schema, _resolved_name, obj_type, is_wr, _is_strict = _sql_table_meta(conn, table)
    if resolved_schema is None:
        _mm_sc, mm_name = _sql_table_case_mismatch(conn, table)
        if mm_name is not None:
            return dl.Held("table %r is spelled %r in the source" % (table, mm_name), "cannot judge")
    columns = conn.execute("PRAGMA table_xinfo(%s)" % _q(table)).fetchall()
    pk_cols = [r for r in sorted(columns, key=lambda r: r[5]) if r[5]]
    keys = [r[1] for r in pk_cols]
    table_cols = tuple(r[1] for r in columns if len(r) < 7 or r[6] != 1) if columns else None
    names = [r[1] for r in columns]
    folded = {_sqlite_fold(n) for n in names}
    rowid_alias = next((a for a in ("rowid", "_rowid_", "oid") if a not in folded), None)
    confirmed_rowid_pk, _ = _rowid_alias_pk_status(
        conn, resolved_schema, _resolved_name or table, obj_type, is_wr, pk_cols
    )
    order_hold = None
    pk_tie_rowid = None
    if not keys and obj_type == "table" and not is_wr:
        if rowid_alias is None:
            order_hold = dl.Held(
                "table %r shadows every implicit rowid alias and has no primary key" % (table,),
                "cannot judge",
            )
            explicit_order = False
        else:
            explicit_order = True
    elif not keys and obj_type == "view":
        order_hold = dl.Held(
            "view %r has no primary key or implicit rowid for stable source order" % (table,),
            "cannot judge",
        )
        explicit_order = False
    elif keys and obj_type == "table" and not is_wr and not confirmed_rowid_pk and any(r[3] == 0 for r in pk_cols):
        # Ordinary SQLite tables allow NULL in non-NOT-NULL primary keys (and INTEGER PRIMARY KEY DESC, which
        # creates a `pk`-origin index rather than aliasing rowid); break NULL ties with an unshadowed implicit
        # rowid alias so covering indexes cannot flip order. True INTEGER PRIMARY KEY rowid aliases are non-null.
        if rowid_alias is None:
            order_hold = dl.Held(
                "table %r has a nullable primary key and shadows every implicit rowid alias" % (table,),
                "cannot judge",
            )
        else:
            pk_tie_rowid = rowid_alias
        explicit_order = False
    else:
        explicit_order = False
    sql, fields, _kind, patch_info = _compile_row_sql(
        T, program, scope, table,
        keys=keys, table_cols=table_cols, explicit_order=explicit_order, rowid_alias=rowid_alias or "rowid",
        pk_tie_rowid=pk_tie_rowid, check_patch_collisions=False,
    )
    for name in fields:
        mismatch = dl.field_spelling(names, name)
        if mismatch is not None:
            return mismatch
    if patch_info is not None and columns:
        col_problems = _record_patch_collisions(patch_info[0], patch_info[1], names, table)
        if col_problems:
            return dl.Held("; ".join(col_problems), "cannot judge")
    if order_hold is not None:
        return order_hold
    return sql


def to_sql(T, program, scope, table, *, order_col=None, schema=None, cols=None, source_cols=None):
    """One SELECT that works out `program` for `table` (one row per input row for row-level programs, one summary
    row for scalar table-level list programs, or one ordered row per item for scalar-list programs), or NoSQL saying
    why not.

    Pass `order_col` to use an explicit verified source-order column (`src."<order_col>"`) instead of `src.rowid`
    (emitting explicit `ORDER BY` on both direct and layered row-level queries while keeping default SQL unchanged
    when `order_col` is omitted). Pass `schema` to qualify the source table as separately quoted `"schema"."table"`.
    Pass `cols` (or alias `source_cols`, exact declared column names of `table`) to enable compile-time schema
    inspection (`keys of`), whole-row JSON serialization, and deduplicated named projections for `record_patch`
    programs (done automatically by `checked_sql` / `run_sql_table` / `load_sql`); without `cols`, schema-free
    `record_patch` SQL emits only the single JSON `"derpish patch"` column (no wildcard) ordered by `src.rowid`
    (or `order_col`).
    """
    if cols is not None and source_cols is not None:
        raise ValueError("pass cols or source_cols, not both")
    eff = cols if cols is not None else source_cols
    table_cols = tuple(eff) if eff is not None else None
    return _compile_sql_with_fields(
        T, program, scope, table, order_col=order_col, schema=schema, table_cols=table_cols,
    )[0]


def sql_kind(T, program, scope):
    """Return 'row' if `to_sql` produces one output row per input row, 'table' if it aggregates the whole table into
    one scalar answer row, 'list' if it returns an ordered list of scalar rows, or None if `to_sql` does not support
    the program yet."""
    try:
        return _compile_sql_with_fields(T, program, scope, "rows")[2]
    except NoSQL:
        return None


def sql_fields(T, program, scope, *, cols=None):
    """Return the exact ordered source column names read by `to_sql(T, program, scope, ...)`, or raise NoSQL."""
    table_cols = tuple(cols) if cols is not None else None
    return _compile_sql_with_fields(T, program, scope, "rows", table_cols=table_cols)[1]


_SQLITE_ASCII_FOLD = str.maketrans(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "abcdefghijklmnopqrstuvwxyz",
)


def _sqlite_fold(name):
    """SQLite default NOCASE identifier fold (ASCII A-Z -> a-z)."""
    return name.translate(_SQLITE_ASCII_FOLD)


def _sqlite_schema_order(con):
    """Return attached schema names in SQLite's unqualified table lookup order: temp, main, then attached by seq."""
    rows = con.execute("PRAGMA database_list").fetchall()
    ordered = sorted(
        rows,
        key=lambda r: (
            0 if _sqlite_fold(r[1]) == "temp" else 1 if _sqlite_fold(r[1]) == "main" else 2,
            r[0],
        ),
    )
    return [r[1] for r in ordered]


def _parse_table_options(ddl):
    """Extract (is_without_rowid, is_strict) from the trailing table-options clause of a CREATE TABLE DDL."""
    if not ddl:
        return False, False
    i, n, last_close = 0, len(ddl), -1
    while i < n:
        ch = ddl[i]
        if ch in ("'", '"', "`"):
            i += 1
            while i < n:
                if ddl[i] == ch:
                    if i + 1 < n and ddl[i + 1] == ch:
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            continue
        if ch == "[":
            end = ddl.find("]", i + 1)
            i = n if end == -1 else end + 1
            continue
        if ch == "-" and i + 1 < n and ddl[i + 1] == "-":
            nl = ddl.find("\n", i + 2)
            i = n if nl == -1 else nl + 1
            continue
        if ch == "/" and i + 1 < n and ddl[i + 1] == "*":
            end = ddl.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        if ch == ")":
            last_close = i
        i += 1
    if last_close < 0:
        return False, False
    tail = ddl[last_close + 1:]
    tail = re.sub(r"/\*.*?\*/", " ", tail, flags=re.S)
    tail = re.sub(r"--[^\n]*", " ", tail)
    is_wr = bool(re.search(r"\bWITHOUT\s+ROWID\b", tail, re.I))
    is_strict = bool(re.search(r"\bSTRICT\b", tail, re.I))
    return is_wr, is_strict


def _sql_table_meta(con, table, *, schema=None, _use_table_list=True):
    """Return (schema, resolved_name, obj_type, is_without_rowid, is_strict) for `table` on `con`.

    Resolves unqualified names in SQLite's exact lookup order (`temp`, `main`, then attached schemas in
    `PRAGMA database_list` attachment order), or restricts lookup to `schema` when given. Handles empty
    `PRAGMA table_list` on SQLite < 3.37 explicitly (unknown PRAGMAs return zero rows without raising) by
    falling back to each schema's `sqlite_master`.
    """
    schemas = _sqlite_schema_order(con)
    if schema is not None:
        if not isinstance(schema, str) or not schema:
            return None, None, None, False, False
        want_schema = _sqlite_fold(schema)
        schemas = [sc for sc in schemas if _sqlite_fold(sc) == want_schema]
        if not schemas:
            return None, None, None, False, False
    table_fold = _sqlite_fold(table)
    table_list_rows = None
    if _use_table_list:
        try:
            rows = con.execute("PRAGMA table_list").fetchall()
            if rows:
                table_list_rows = rows
        except Exception:  # noqa: BLE001 (SQLite < 3.37 fallback)
            table_list_rows = None

    if table_list_rows is not None:
        by_schema = {}
        for sc, nm, kind, _ncol, wr, strict in table_list_rows:
            by_schema.setdefault(_sqlite_fold(sc), []).append((sc, nm, kind, bool(wr), bool(strict)))
        for sc_name in schemas:
            entries = by_schema.get(_sqlite_fold(sc_name), [])
            for entry in entries:
                if entry[1] == table:
                    return entry
            if any(_sqlite_fold(entry[1]) == table_fold for entry in entries):
                # SQLite binds unqualified names via ASCII NOCASE to the first shadowing schema; stop here so the case mismatch is held.
                return None, None, None, False, False
        return None, None, None, False, False

    for sc_name in schemas:
        rows = con.execute(
            "SELECT type, name, sql FROM %s.sqlite_master WHERE type IN ('table', 'view')" % _q(sc_name)
        ).fetchall()
        for kind, resolved_name, ddl in rows:
            if resolved_name == table:
                ddl = ddl or ""
                is_wr, is_strict = _parse_table_options(ddl) if kind == "table" else (False, False)
                return sc_name, resolved_name, kind, is_wr, is_strict
        if any(_sqlite_fold(resolved_name) == table_fold for _k, resolved_name, _d in rows):
            return None, None, None, False, False
    return None, None, None, False, False


def _sql_table_case_mismatch(con, table, *, schema=None, _use_table_list=True):
    """Return (schema, declared_name) if `table` matches a table/view only after SQLite ASCII case folding."""
    if not isinstance(table, str) or not table:
        return None, None
    schemas = _sqlite_schema_order(con)
    if schema is not None:
        if not isinstance(schema, str) or not schema:
            return None, None
        want_schema = _sqlite_fold(schema)
        schemas = [sc for sc in schemas if _sqlite_fold(sc) == want_schema]
        if not schemas:
            return None, None
    table_fold = _sqlite_fold(table)
    table_list_rows = None
    if _use_table_list:
        try:
            rows = con.execute("PRAGMA table_list").fetchall()
            if rows:
                table_list_rows = rows
        except Exception:  # noqa: BLE001
            table_list_rows = None
    if table_list_rows is not None:
        for sc_name in schemas:
            sc_fold = _sqlite_fold(sc_name)
            for sc, nm, _kind, _ncol, _wr, _strict in table_list_rows:
                if _sqlite_fold(sc) == sc_fold and nm != table and _sqlite_fold(nm) == table_fold:
                    return sc, nm
        return None, None
    for sc_name in schemas:
        rows = con.execute(
            "SELECT name FROM %s.sqlite_master WHERE type IN ('table', 'view')" % _q(sc_name)
        ).fetchall()
        for (nm,) in rows:
            if nm != table and _sqlite_fold(nm) == table_fold:
                return sc_name, nm
    return None, None


def _rowid_alias_pk_status(con, schema, table, obj_type, is_without_rowid, pk_cols):
    """Return (confirmed_alias, may_be_alias) for a single-column INTEGER PRIMARY KEY on a rowid table.

    In SQLite, a single-column `INTEGER PRIMARY KEY` on a rowid table aliases `rowid` iff SQLite does not
    build a separate `origin == 'pk'` index (e.g. `INTEGER PRIMARY KEY DESC` builds a `'pk'` index and does
    not alias `rowid`). When `PRAGMA index_list` metadata is inconclusive, returns `(False, True)` so callers
    neither skip ordinal verification nor miss a possible rowid alias.
    """
    if obj_type != "table" or is_without_rowid or len(pk_cols) != 1:
        return False, False
    ctype = _sqlite_fold((pk_cols[0][2] or "").strip())
    if ctype != "integer":
        return False, False
    if not schema:
        return False, True
    try:
        idx_rows = con.execute("PRAGMA %s.index_list(%s)" % (_q(schema), _q(table))).fetchall()
    except Exception:  # noqa: BLE001
        return False, True
    for row in idx_rows:
        if len(row) < 4:
            return False, True
        if row[3] == "pk":
            return False, False
    return True, True


def _raw_view_problem(con, schema, view, fields, view_columns):
    """Prove a direct projection. A cast back to TEXT cannot restore a lost leading zero."""
    sql = con.execute("SELECT sql FROM %s.sqlite_master WHERE type='view' AND name=?" % _q(schema),
                      (view,)).fetchone()[0]
    # Accept only unchanged names from one table. TEMP views can rebind across schemas.
    ident = r'(?:"(?:[^"]|"")+"|[a-zA-Z_][a-zA-Z_0-9]*)'
    projection = rf'(?:\*|{ident}(?:\s*,\s*{ident})*)'
    match = re.fullmatch(rf'CREATE\s+VIEW\s+{ident}\s+AS\s+SELECT\s+({projection})\s+FROM\s+({ident})\s*',
                         sql, re.I | re.ASCII)
    if not match or schema == "temp":
        return ("view %r cannot prove raw keys survive casts or expressions unchanged. "
                "Use a direct projection of a raw table in the same persistent schema" % view)
    def unquote(token):
        return token[1:-1].replace('""', '"') if token.startswith('"') else token

    selected, source = match.groups()
    source = unquote(source)
    if selected != "*":
        # SQLite can silently rename repeated columns and TRUE/FALSE. A raw
        # source column with the resulting name need not be the one read.
        tokens = re.findall(ident, selected, re.ASCII)
        names = [unquote(token) for token in tokens]
        expressions = {"null", "true", "false", "current_date", "current_time", "current_timestamp"}
        if (any(_sqlite_fold(token) in expressions for token in tokens)
                or len({_sqlite_fold(name) for name in names}) != len(names)
                or names != list(view_columns)):
            return "view %r needs unique raw columns with unchanged names and no expressions" % view
    _, _, kind, _, strict = _sql_table_meta(con, source, schema=schema)
    if kind != "table":
        return "view %r needs a direct raw base table, found %r" % (view, source)
    columns = {r[1]: r for r in con.execute("PRAGMA %s.table_xinfo(%s)" % (_q(schema), _q(source)))}
    for field in fields:
        col = columns.get(field)
        if col is None or col[6] or _sqlite_fold((col[2] or "").strip()) != ("any" if strict else ""):
            return ("view %r cannot verify raw column %r on %r. Affinity or a generated value "
                    "can change keys such as 007 to 7" % (view, field, source))
    return None


def _sql_table_check(con, table, T, program, scope, *, require_raw=True, allow_raw_view=False, order_col=None, verify_order=True, schema=None):
    """Run SQLite preflight checks and return `(problems, resolved_schema, resolved_name, fields, table_cols)`."""
    if schema is not None and (not isinstance(schema, str) or not schema):
        _sql, fields, _kind, _patch_info = _compile_sql_with_fields(T, program, scope, table, order_col=order_col)
        return ["schema must be a non-empty schema name"], None, None, fields, None
    resolved_schema, resolved_name, obj_type, is_without_rowid, is_strict = _sql_table_meta(con, table, schema=schema)
    if resolved_schema is not None:
        xinfo = con.execute("PRAGMA %s.table_xinfo(%s)" % (_q(resolved_schema), _q(resolved_name))).fetchall()
        q_target = _sql_table_ref(resolved_name, resolved_schema)
        table_cols = tuple(row[1] for row in xinfo if len(row) < 7 or row[6] != 1) if xinfo else None
        _sql, fields, _kind, patch_info = _compile_sql_with_fields(
            T, program, scope, resolved_name or table,
            order_col=order_col, schema=resolved_schema, table_cols=table_cols,
            check_patch_collisions=False,
        )
    else:
        _sql, fields, _kind, patch_info = _compile_sql_with_fields(T, program, scope, table, order_col=order_col)
        _mm_sc, mm_name = _sql_table_case_mismatch(con, table, schema=schema)
        if mm_name is not None:
            return [
                "table or view %r missing (declared as %r; SQLite binds names case-insensitively)"
                % (table, mm_name)
            ], None, None, fields, None
        if schema is not None:
            return ["table or view %r not found in schema %r" % (table, schema)], None, None, fields, None
        return ["table or view %r not found" % table], None, None, fields, None
    if not xinfo:
        msg = "table or view %r not found in schema %r" % (table, schema) if schema is not None else "table or view %r not found" % table
        return [msg], resolved_schema, resolved_name, fields, None
    declared = {row[1]: (row[2] or "").strip() for row in xinfo}
    visible_cols = [row[1] for row in xinfo if len(row) < 7 or row[6] != 1]
    pk_cols = [row for row in xinfo if row[5]]
    fold_map = {}
    for col_name in declared:
        fold_map.setdefault(_sqlite_fold(col_name), []).append(col_name)

    problems = []
    for col in fields:
        if col not in declared:
            matches = fold_map.get(_sqlite_fold(col), [])
            if matches:
                problems.append(
                    "column %r missing from %s (declared as %r; SQLite binds names case-insensitively)"
                    % (col, table, matches[0])
                )
            else:
                problems.append("column %r missing from %s" % (col, table))
    if patch_info is not None:
        problems.extend(_record_patch_collisions(patch_info[0], patch_info[1], list(declared.keys()), table))

    confirmed_alias_pk, may_be_alias_pk = _rowid_alias_pk_status(
        con, resolved_schema, resolved_name or table, obj_type, is_without_rowid, pk_cols,
    )

    if require_raw and obj_type == "view":
        problem = (_raw_view_problem(con, resolved_schema, resolved_name, fields, declared) if allow_raw_view else
                   "view %r can hide casts or affinity changes to raw keys. Pass allow_raw_view=True "
                   "for a direct projection of raw columns" % table)
        if problem:
            return problems + [problem], resolved_schema, resolved_name, fields, table_cols

    if require_raw and obj_type == "table":
        generated = {row[1] for row in xinfo if row[6] in (2, 3)}
        for col in fields:
            if col in generated:
                problems.append("generated column %r on table %s cannot verify raw input" % (col, table))
                continue
            if col not in declared:
                continue
            ctype = declared[col]
            if is_strict:
                if _sqlite_fold(ctype) != "any":
                    problems.append(
                        "column %r on STRICT table %s has type %r (use ANY for raw staging before Derpish)"
                        % (col, table, ctype)
                    )
            elif ctype:
                problems.append(
                    "column %r on table %s has declared type %r (stage raw values in an untyped column or STRICT ANY table)"
                    % (col, table, ctype)
                )

    if order_col is None:
        rowid_cols = fold_map.get("rowid", [])
        if rowid_cols:
            problems.append(
                "%s declares column %r which shadows SQLite's implicit rowid (pass a verified order_col=... or remove/rename it)"
                % (table, rowid_cols[0])
            )
        if is_without_rowid:
            problems.append(
                "WITHOUT ROWID table %s has no implicit rowid (pass a verified order_col=...)" % table
            )
        elif obj_type == "view":
            problems.append(
                "view %s has no implicit rowid (expose a verified ordinal column and pass order_col=...)" % table
            )
        elif may_be_alias_pk and _sqlite_fold(pk_cols[0][1]) != "rowid":
            pk_name = pk_cols[0][1]
            problems.append(
                "column %r on %s is an INTEGER PRIMARY KEY aliasing SQLite's rowid (pass order_col=%r if it is a verified source ordinal, or stage without an aliased primary key)"
                % (pk_name, table, pk_name)
            )
    else:
        if not isinstance(order_col, str) or not order_col:
            problems.append("order_col must be a non-empty column name")
        elif order_col not in declared:
            matches = fold_map.get(_sqlite_fold(order_col), [])
            if matches:
                problems.append(
                    "order_col %r missing from %s (declared as %r; SQLite binds names case-insensitively)"
                    % (order_col, table, matches[0])
                )
            else:
                problems.append("order_col %r missing from %s" % (order_col, table))
        else:
            otype = declared[order_col].upper()
            if obj_type == "table" and "INT" not in otype and any(
                tok in otype for tok in ("CHAR", "CLOB", "TEXT", "BLOB", "REAL", "FLOA", "DOUB")
            ):
                problems.append(
                    "order_col %r on %s has declared type %r (use an integer ordinal column)"
                    % (order_col, table, declared[order_col])
                )
            elif verify_order and not (confirmed_alias_pk and pk_cols[0][1] == order_col):
                q_ord = _q(order_col)
                bad_val = con.execute(
                    "SELECT 1 FROM %s WHERE %s IS NULL OR typeof(%s) <> 'integer' LIMIT 1"
                    % (q_target, q_ord, q_ord)
                ).fetchone()
                if bad_val is not None:
                    problems.append(
                        "order_col %r on %s contains NULL or non-integer values" % (order_col, table)
                    )
                dup_val = con.execute(
                    "SELECT 1 FROM %s GROUP BY (+%s) COLLATE BINARY HAVING COUNT(*) > 1 LIMIT 1"
                    % (q_target, q_ord)
                ).fetchone()
                if dup_val is not None:
                    problems.append(
                        "order_col %r on %s contains duplicate ordinal values" % (order_col, table)
                    )
    return problems, resolved_schema, resolved_name, fields, table_cols


def sql_table_problems(con, table, T, program, scope, *, require_raw=True, allow_raw_view=False, order_col=None, verify_order=True, schema=None):
    """Check `table` on SQLite connection `con` against the Derpish SQL parity boundary for `(program, scope)`.

    Resolves unqualified `table` in SQLite's exact schema lookup order (`temp`, `main`, attached schemas in
    attachment order), or restricts lookup to `schema` when given, and qualifies catalog/PRAGMA checks
    consistently against that schema.

    Verifies:
      1. `table` exists as a table or view.
      2. Every column in `sql_fields(T, program, scope)` is declared with an exact case-sensitive name (catching
         SQLite's case-insensitive binding, e.g. `Person` silently binding `person`).
      3. With `require_raw=True`, views require `allow_raw_view=True` and a direct SELECT * or unchanged
         column list from one raw table in the same persistent schema. Every referenced column must be non-generated and use raw staging:
         either an untyped column (`""`) on a non-STRICT table or `ANY` on a `STRICT` table (catching `TEXT`,
         `NUMERIC`, `INTEGER`, `REAL`, and non-STRICT `ANY` which has `NUMERIC` affinity).
      4. Source-order contract across the ENTIRE declared schema (including columns the recipe never reads):
         - When `order_col` is None: rejects any declared column named `rowid` (case-insensitively), `WITHOUT ROWID`
           tables, views (no implicit rowid), and single-column `INTEGER PRIMARY KEY` tables that alias `rowid` to
           caller-supplied key values (pass `order_col="<col>"` to confirm a verified source ordinal).
         - When `order_col` is given: requires an exact case-sensitive declared column whose type does not coerce
           integers (`TEXT`/`BLOB`/`REAL`) and, when `verify_order=True`, verifies all stored values are unique
           non-NULL integers (O(1) only when SQLite's catalog confirms a rowid-aliasing `INTEGER PRIMARY KEY`).
      5. For `record_patch` programs: rejects diagnostic column collisions (`"derpish hold_reason"`, case-insensitively)
         when holds can occur and case-only collisions between patched fields and declared columns.
    """
    return _sql_table_check(
        con, table, T, program, scope,
        require_raw=require_raw, allow_raw_view=allow_raw_view, order_col=order_col, verify_order=verify_order, schema=schema,
    )[0]


def check_sql_table(con, table, T, program, scope, *, require_raw=True, allow_raw_view=False, order_col=None, verify_order=True, schema=None):
    """Validate `table` via `sql_table_problems`, raising `SQLTableError` if any boundary check fails."""
    problems, _resolved_schema, _resolved_name, fields, _table_cols = _sql_table_check(
        con, table, T, program, scope,
        require_raw=require_raw, allow_raw_view=allow_raw_view, order_col=order_col, verify_order=verify_order, schema=schema,
    )
    if problems:
        raise SQLTableError("; ".join(problems))
    return fields


def checked_sql(con, table, T, program, scope, *, require_raw=True, allow_raw_view=False, order_col=None, verify_order=True, schema=None):
    """Validate `table` on `con` and return SQL whose source FROM binds the resolved schema and table as separately
    quoted identifiers (`"schema"."table"`), preventing stale statement-cache hits when schemas change on `con`,
    with explicit `ORDER BY` at every result exit. For `record_patch` programs, projects every column once with
    patched values replacing original columns by name.
    """
    problems, resolved_schema, resolved_name, _fields, table_cols = _sql_table_check(
        con, table, T, program, scope,
        require_raw=require_raw, allow_raw_view=allow_raw_view, order_col=order_col, verify_order=verify_order, schema=schema,
    )
    if problems:
        raise SQLTableError("; ".join(problems))
    return _compile_sql_with_fields(
        T, program, scope, resolved_name or table,
        order_col=order_col, schema=resolved_schema, table_cols=table_cols, explicit_order=True,
    )[0]


def run_sql_rows(T, program, scope, rows):
    """Run from Python records before SQLite adapters can erase type information.

    Only bind fields used by this program. Reject the batch on lossy bindings,
    including bool (would become 0/1), Held and NaN (would become NULL).
    """
    import sqlite3
    from contextlib import closing

    fields = sql_fields(T, program, scope)
    if not fields:
        raise NoSQL("%s needs no source fields, use run_sql_table" % program)

    def bindings():
        for index, row in enumerate(rows, 1):
            values = []
            for field in fields:
                label = "row %d field %r" % (index, field)
                if field not in row:
                    raise SQLTableError(label + " is missing")
                value = row[field]
                if isinstance(value, dl.Held):
                    raise SQLTableError("%s held: %s" % (label, value.note))
                if (type(value) not in (type(None), int, float, str, bytes)
                        or value != value
                        or type(value) is int and not -2**63 <= value < 2**63):
                    raise SQLTableError("%s cannot bind %r without loss" % (label, value))
                values.append(value)
            yield values

    with closing(sqlite3.connect(":memory:")) as con:
        con.execute("CREATE TABLE staged (%s)" % ", ".join(map(_q, fields)))
        con.executemany("INSERT INTO staged VALUES (%s)" % ",".join("?" for _ in fields), bindings())
        return run_sql_table(con, "staged", T, program, scope, schema="main")


def run_sql_table(con, table, T, program, scope, *, require_raw=True, allow_raw_view=False, order_col=None, verify_order=True, schema=None):
    """Validate `table` on `con`, bind the resolved `"schema"."table"` in the source FROM, and execute the query.

    Keeps preflight and execution together so connections with `cached_statements > 0` always read the exact table
    that passed preflight even as schemas are attached, detached, created, dropped, or rolled back.
    """
    sql = checked_sql(
        con, table, T, program, scope,
        require_raw=require_raw, allow_raw_view=allow_raw_view, order_col=order_col, verify_order=verify_order, schema=schema,
    )
    return con.execute(sql).fetchall()


def _to_row_sql(T, program, scope, table, order_col=None, schema=None):
    return _compile_row_sql(T, program, scope, table, order_col=order_col, schema=schema)[0]


def _is_scalar_sql_val(v):
    return isinstance(v, tuple) and len(v) == 4


def _json_field_expr(val, hp, r, e=None, layers=None):
    bf = _row_bool_flag(layers, val)
    val_expr = _sql_json_value_expr(val, bf)
    has_hold = hp is not None or r is not None or e is not None
    pred = hp if hp is not None else ("(%s IS NOT NULL)" % _sql_coalesce([r, e])) if has_hold else None
    why = ("COALESCE(%s, 'held')" % _sql_coalesce([r, e])) if (r is not None or e is not None) else "'held'"
    clauses = []
    if pred is not None:
        clauses.append("WHEN %s THEN json_object('held', %s)" % (pred, why))
    if not _sql_is_plain_literal(val):
        clauses.append("WHEN typeof(%s) = 'blob' THEN json_object('held', %s)" % (val, _sql_lit(_BLOB_JSON_HOLD)))
        clauses.append("WHEN %s THEN json_object('held', %s)" % (_sql_json_bad_real(val), _sql_lit(_REAL_JSON_HOLD)))
    if not clauses:
        return val_expr
    return "(CASE %s ELSE %s END)" % (" ".join(clauses), val_expr)


def _record_json_expr(entries, layers=None):
    args = []
    for k, (val, hp, r, e) in entries:
        args.append(_sql_lit(k))
        args.append(_json_field_expr(val, hp, r, e, layers))
    return "json_object(%s)" % ", ".join(args)


def _patch_hold_json_expr(entries):
    parts = []
    for k, (_val, hp, r, e) in entries:
        if hp is None and r is None and e is None:
            continue
        pred = hp if hp is not None else ("(%s IS NOT NULL)" % _sql_coalesce([r, e]))
        why = ("COALESCE(%s, 'held')" % _sql_coalesce([r, e])) if (r is not None or e is not None) else "'held'"
        parts.append("(CASE WHEN %s THEN json_object(%s, %s) ELSE '{}' END)" % (pred, _sql_lit(k), why))
    if not parts:
        return None
    patched = parts[0]
    for p in parts[1:]:
        patched = "json_patch(%s, %s)" % (patched, p)
    return "NULLIF(%s, '{}')" % patched


def _is_flat_source_patch(row):
    """True when `row` is a flat `with` patch directly over the input source row (W06 `record_patch`)."""
    return (
        isinstance(row, _SqlRow)
        and row.kind == "overlay"
        and isinstance(row.base, _SqlRow)
        and row.base.kind == "source"
        and row.held is None
        and row.reason is None
        and row.eager is None
        and row.base.held is None
        and row.base.reason is None
        and row.base.eager is None
        and all(_is_scalar_sql_val(v) for v in row.overrides.values())
    )


def _is_flat_new_row(row):
    """True when `row` is a flat constructed row (`new row` / `with` on `new row`) with only scalar fields."""
    if not isinstance(row, _SqlRow) or row.held is not None or row.reason is not None or row.eager is not None:
        return False
    if row.kind == "new":
        return all(_is_scalar_sql_val(v) for v in row.fields.values())
    if row.kind == "overlay" and _is_flat_new_row(row.base):
        return all(_is_scalar_sql_val(v) for v in row.overrides.values())
    return False


def _compile_row_sql(T, program, scope, table, order_col=None, schema=None, *, keys=None, table_cols=None, explicit_order=False,
                     rowid_alias="rowid", pk_tie_rowid=None, check_patch_collisions=True):
    """One SELECT that works out `program` for every row of `table`, plus exact source field names, SQL kind, and
    optional record_patch metadata `(patch_keys, has_hold_col)`, or NoSQL."""
    p = T.program(program, scope)
    takes = p["takes"].split("|")
    if len(takes) != 1 or "|" in p["gives"]:
        raise NoSQL("%s takes %d things and gives %s; SQL here reads one row and gives one value" % (program, len(takes), p["gives"]))
    tpl = templates(T, "sql")
    reasons = templates(T, "sql reason")
    layers = _Layers()
    table_ctx = (table, schema, table_cols)
    root_row = _SqlRow("source", scalar_col=takes[0])
    got = _sql_value(T, tpl, reasons, program, scope, p["gives"], {takes[0]: root_row}, layers, table_ctx, (program,))
    if isinstance(got, _SqlRowKeys):
        raise NoSQL("the word 'keys of' has no standalone SQL yet (%s)" % program)
    if isinstance(got, _RowDateGroups):
        raise NoSQL("returning uncounted date groups directly has no SQL yet (%s)" % program)
    tref = _sql_table_ref(table, schema)
    if not layers and layers.inputs and keys is None and _is_flat_source_patch(got):
        # A 0-layer record_patch has no intermediate SELECT to bind an input alias.
        got = _sql_value(T, tpl, reasons, program, scope, p["gives"], {takes[0]: root_row}, None, table_ctx, (program,))

    def _source_from(in_names):
        src = tref + " AS src"
        # USING requires declared columns, unlike src.oid and its synonyms. Keep the
        # check in an empty subquery so ORDER BY rowid sees only the source table.
        alias_names = {_sqlite_fold(name) for name in in_names}
        if order_col is not None:
            alias_names.add(_sqlite_fold(order_col))
        aliases = sorted(alias_names & {"oid", "rowid", "_rowid_"})
        if aliases:
            check = ", ".join("NULL AS " + name for name in aliases)
            src += " WHERE NOT EXISTS (SELECT 1 FROM %s JOIN (SELECT %s) USING (%s) WHERE 0)" % (
                tref, check, ", ".join(aliases))
        return src

    kind = "row"
    if _is_flat_source_patch(got):
        fields = list(layers.inputs.keys())
        source = _source_from(layers.inputs)
        kind = "record_patch"
        entries = list(got.overrides.items())
        patch_exprs = []
        for k, (v_sql, v_h, v_r, v_e) in entries:
            if v_h is not None:
                v_out = "(CASE WHEN %s THEN NULL ELSE %s END)" % (v_h, v_sql)
            elif v_r is not None or v_e is not None:
                v_out = "(CASE WHEN %s IS NULL THEN %s END)" % (_sql_coalesce([v_r, v_e]), v_sql)
            else:
                v_out = v_sql
            patch_exprs.append((k, v_out))
        patch_keys = [k for k, _ in patch_exprs]
        hold_json = _patch_hold_json_expr(entries)
        patch_info = (patch_keys, hold_json is not None)
        if table_cols is not None:
            if check_patch_collisions:
                col_problems = _record_patch_collisions(patch_keys, hold_json is not None, table_cols, table)
                if col_problems:
                    raise SQLTableError("; ".join(col_problems))
            patch_map = dict(patch_exprs)
            source_list = list(table_cols)
            source_set = set(source_list)

            def _select_list(base_alias):
                cols = []
                for col in source_list:
                    if col in patch_map:
                        cols.append("%s AS %s" % (patch_map[col], _q(col)))
                    else:
                        cols.append("%s.%s AS %s" % (base_alias, _q(col), _q(col)))
                for k, v_out in patch_exprs:
                    if k not in source_set:
                        cols.append("%s AS %s" % (v_out, _q(k)))
                if hold_json is not None:
                    cols.append("%s AS %s" % (hold_json, _q(_PATCH_HOLD_COL)))
                return ", ".join(cols)
        else:
            patch_obj = "%s AS %s" % (_record_json_expr(entries, layers if layers else None), _q(_PATCH_OBJ_COL))

            def _select_list(_base_alias):
                return patch_obj

        if not layers and keys is None:
            order_by = " ORDER BY src.%s ASC" % (_q(order_col) if order_col is not None else rowid_alias)
            return "SELECT %s FROM %s%s" % (_select_list("src"), source, order_by), fields, kind, patch_info
        prefix = "derpish l" if not table.lower().startswith("derpish l") else "_derpish l"
        def layer(i):
            return _q(prefix + str(i))
        if keys:
            pk_proj = [
                "%s AS %s" % (_sql_unicode_key("src." + _q(k)), _q("_derpish pk%d" % idx))
                for idx, k in enumerate(keys)
            ]
            raw_pk_proj = (
                ["src.%s AS %s" % (_q(k), _q("derpish k%d" % idx)) for idx, k in enumerate(keys)]
                if table_cols is not None else []
            )
            in_proj = ["src.%s AS %s" % (_q(name), _q(alias)) for name, alias in layers.inputs.items()]
            pk_ord = ", ".join("%s COLLATE BINARY ASC" % _q("_derpish pk%d" % idx) for idx in range(len(keys)))
            if pk_tie_rowid is not None:
                pk_proj.append("src.%s AS %s" % (pk_tie_rowid, _q("_derpish pk_rowid")))
                pk_ord += ", %s ASC" % _q("_derpish pk_rowid")
            keep_cols = [
                _q("derpish k%d" % idx) for idx in range(len(keys))
            ] if table_cols is not None else []
            if pk_tie_rowid is not None and table_cols is not None:
                keep_cols.append(_q("_derpish pk_rowid"))
            keep_cols.extend(_q(alias) for alias in layers.inputs.values())
            in_keep = ", ".join(keep_cols)
            outer_cols = "ROW_NUMBER() OVER (ORDER BY %s) AS rowid%s" % (pk_ord, (", " + in_keep) if in_keep else "")
            ctes = ['%s AS MATERIALIZED (SELECT %s FROM (SELECT %s FROM %s))' % (
                layer(0), outer_cols, ", ".join(pk_proj + raw_pk_proj + in_proj), source,
            )]
            join_parts = ["orig.%s IS src.%s" % (_q(k), _q("derpish k%d" % idx)) for idx, k in enumerate(keys)]
            if pk_tie_rowid is not None:
                join_parts.append("orig.%s = src.%s" % (pk_tie_rowid, _q("_derpish pk_rowid")))
            join_cond = " AND ".join(join_parts)
        else:
            if order_col is not None:
                ord_expr = "src.%s" % _q(order_col)
                join_cond = "orig.%s = src.rowid" % _q(order_col)
            else:
                ord_expr = "src.%s" % rowid_alias
                join_cond = "orig.%s = src.rowid" % rowid_alias
            inputs = ["%s AS rowid" % ord_expr] + [
                "src.%s AS %s" % (_q(name), _q(alias)) for name, alias in layers.inputs.items()]
            ctes = ['%s AS MATERIALIZED (SELECT %s FROM %s)' % (layer(0), ", ".join(inputs), source)]
        for i, (value, held_col, why, eager) in enumerate(layers):
            extra = ""
            if held_col is not None:
                extra += ", %s AS %s" % (held_col, _q(_STEP % ("h", i)))
            if why is not None:
                extra += ", %s AS %s" % (why, _q(_STEP % ("r", i)))
            if eager is not None:
                extra += ", %s AS %s" % (eager, _q(_STEP % ("e", i)))
            ctes.append('%s AS MATERIALIZED (SELECT src.*, %s AS %s%s FROM %s AS src)'
                        % (layer(i + 1), value, _q(_STEP % ("v", i)), extra, layer(i)))
        if table_cols is None:
            return (
                "WITH %s SELECT %s FROM %s AS src ORDER BY src.rowid ASC"
                % (", ".join(ctes), _select_list("src"), layer(len(layers))),
                fields,
                kind,
                patch_info,
            )
        return (
            "WITH %s SELECT %s FROM %s AS orig JOIN %s AS src ON %s ORDER BY src.rowid ASC"
            % (", ".join(ctes), _select_list("orig"), tref, layer(len(layers)), join_cond),
            fields,
            kind,
            patch_info,
        )

    if isinstance(got, _RowDateRange):
        kind = "row_list"
        (av, ah, ar, _ae), (bv, bh, br, _be) = got.start, got.end
        bad = _sql_any_pred([ah, bh, "(%s IS NULL)" % av, "(%s IS NULL)" % bv])
        reason = _sql_coalesce([
            ar, br,
            "(CASE WHEN %s IS NULL OR %s IS NULL THEN 'nothing on one side of days from' END)" % (av, bv),
        ])
        expr = (
            "(CASE WHEN NOT (%s) THEN "
            "(WITH RECURSIVE _d(d) AS ("
            "SELECT (%s) WHERE (+(%s) COLLATE BINARY) <= (+(%s) COLLATE BINARY) "
            "UNION ALL "
            "SELECT REPLACE(DATE(d, '+1 day'), '0300-02-29', '0300-03-01') FROM _d WHERE d < (%s)"
            ") SELECT COALESCE(json_group_array(d), '[]') FROM _d) END)"
            % (bad, av, av, bv, bv)
        )
    elif isinstance(got, _RowMonthMap):
        kind = "record"
        (av, ah, ar, _ae), (bv, bh, br, _be) = got.date_range.start, got.date_range.end
        bad = _sql_any_pred([ah, bh, "(%s IS NULL)" % av, "(%s IS NULL)" % bv])
        reason = _sql_coalesce([
            ar, br,
            "(CASE WHEN %s IS NULL OR %s IS NULL THEN 'nothing on one side of days from' END)" % (av, bv),
        ])
        expr = (
            "(CASE WHEN NOT (%s) THEN "
            "(WITH RECURSIVE _d(d) AS ("
            "SELECT (%s) WHERE (+(%s) COLLATE BINARY) <= (+(%s) COLLATE BINARY) "
            "UNION ALL "
            "SELECT REPLACE(DATE(d, '+1 day'), '0300-02-29', '0300-03-01') FROM _d WHERE d < (%s)"
            ") SELECT COALESCE(json_group_object(m, cnt), '{}') FROM ("
            "SELECT SUBSTR(d, 1, 7) AS m, COUNT(*) AS cnt FROM _d GROUP BY SUBSTR(d, 1, 7) ORDER BY m ASC"
            ")) END)"
            % (bad, av, av, bv, bv)
        )
    elif isinstance(got, _RowFirstLastMonth):
        kind = "record"
        (av, ah, ar, _ae), (bv, bh, br, _be) = got.date_range.start, got.date_range.end
        mv, mh, mr, me = got.amount
        bad_range = _sql_any_pred([ah, bh, "(%s IS NULL)" % av, "(%s IS NULL)" % bv])
        bad_amt = "(%s IS NOT NULL)" % me if me is not None else None
        bad = _sql_any_pred([bad_range, bad_amt])
        reason = _sql_coalesce([
            ar, br,
            "(CASE WHEN %s IS NULL OR %s IS NULL THEN 'nothing on one side of days from' END)" % (av, bv),
            me,
        ])
        key_expr = "SUBSTR(%s, 1, 7)" % (av if got.which == "first" else bv)
        val_json = _json_field_expr(mv, mh, mr, me, layers)
        expr = (
            "(CASE WHEN NOT (%s) THEN "
            "(CASE WHEN (+(%s) COLLATE BINARY) > (+(%s) COLLATE BINARY) THEN '{}' "
            "ELSE json_object(%s, %s) END) END)"
            % (bad, av, bv, key_expr, val_json)
        )
    elif isinstance(got, _SqlRow) and not (got.kind == "source" and got.scalar_col is not None and got.held is None):
        flat_new = _is_flat_new_row(got)
        if flat_new:
            kind = "record"
        ser = _serialize_row_json(
            got, tpl, reasons, layers, table_ctx, program,
            allow_missing_cols_hold=False, allow_held_fields=flat_new,
        )
        expr, _held, reason, _eager = ser
    elif isinstance(got, _SqlJsonMixed):
        ser = _resolve_mixed_top_level(got, tpl, reasons, layers, table_ctx, program)
        expr, _held, reason, _eager = ser
    else:
        if not layers and layers.inputs and keys is None:
            # A direct field read has no intermediate SELECT to bind an input alias.
            got = _sql_value(T, tpl, reasons, program, scope, p["gives"], {takes[0]: root_row}, None, table_ctx, (program,))
            expr, _held, reason, _eager = _row_as_scalar(got, None, program, p["gives"])
        else:
            expr, _held, reason, _eager = _row_as_scalar(got, layers if layers else None, program, p["gives"])
    fields = list(layers.inputs.keys())
    source = _source_from(layers.inputs)
    # A consumer such as NOT can turn a rejected date into a real answer.
    if reason:
        expr = "(CASE WHEN %s IS NULL THEN %s END)" % (reason, expr)
    columns = expr + " AS answer"
    if reason:
        columns += ", " + reason + " AS hold_reason"
    # Each worked-out step is a column of its own layer, read by name from the layers above it, so a template that
    # repeats its inputs (the overflow guards) repeats a column name, not the whole expression under it. Inlining
    # grew the SQL about 6x per doubling of a program (B35 BP1: 871 bytes to 2.5 MB at k=16).
    if not layers and keys is None:
        if order_col is not None:
            order_by = " ORDER BY src.%s ASC" % _q(order_col)
        elif explicit_order:
            order_by = " ORDER BY src.%s ASC" % rowid_alias
        else:
            order_by = ""
        return "SELECT %s FROM %s%s" % (columns, source, order_by), fields, kind, None
    # MATERIALIZED keeps SQLite from folding the layers back into one expression, which would work each step out
    # again wherever it is read (the same exponential cost, moved from the text to the run).
    # SQLite silently renames duplicate output columns. Project only the inputs we read,
    # under private aliases, so even a source field called "derpish v0" cannot shadow a step.
    # A scan ordinal is local to this query, even on a view or WITHOUT ROWID table.
    prefix = "derpish l" if not table.lower().startswith("derpish l") else "_derpish l"
    def layer(i):
        return _q(prefix + str(i))

    if keys:
        pk_proj = [
            "%s AS %s" % (_sql_unicode_key("src." + _q(k)), _q("_derpish pk%d" % idx))
            for idx, k in enumerate(keys)
        ]
        in_proj = ["src.%s AS %s" % (_q(name), _q(alias)) for name, alias in layers.inputs.items()]
        pk_ord = ", ".join("%s COLLATE BINARY ASC" % _q("_derpish pk%d" % idx) for idx in range(len(keys)))
        if pk_tie_rowid is not None:
            pk_proj.append("src.%s AS %s" % (pk_tie_rowid, _q("_derpish pk_rowid")))
            pk_ord += ", %s ASC" % _q("_derpish pk_rowid")
        in_keep = ", ".join(_q(alias) for alias in layers.inputs.values())
        outer_cols = "ROW_NUMBER() OVER (ORDER BY %s) AS rowid%s" % (pk_ord, (", " + in_keep) if in_keep else "")
        ctes = ['%s AS MATERIALIZED (SELECT %s FROM (SELECT %s FROM %s))' % (
            layer(0), outer_cols, ", ".join(pk_proj + in_proj), source,
        )]
    else:
        if order_col is not None:
            ord_expr = "src.%s" % _q(order_col)
        elif explicit_order:
            ord_expr = "src.%s" % rowid_alias
        else:
            ord_expr = "ROW_NUMBER() OVER ()"
        inputs = ["%s AS rowid" % ord_expr] + [
            "src.%s AS %s" % (_q(name), _q(alias)) for name, alias in layers.inputs.items()]
        ctes = ['%s AS MATERIALIZED (SELECT %s FROM %s)' % (layer(0), ", ".join(inputs), source)]
    for i, (value, held_col, why, eager) in enumerate(layers):
        extra = ""
        if held_col is not None:
            extra += ", %s AS %s" % (held_col, _q(_STEP % ("h", i)))
        if why is not None:
            extra += ", %s AS %s" % (why, _q(_STEP % ("r", i)))
        if eager is not None:
            extra += ", %s AS %s" % (eager, _q(_STEP % ("e", i)))
        ctes.append('%s AS MATERIALIZED (SELECT src.*, %s AS %s%s FROM %s AS src)'
                    % (layer(i + 1), value, _q(_STEP % ("v", i)), extra, layer(i)))
    order_by = " ORDER BY src.rowid ASC" if (order_col is not None or keys is not None or explicit_order) else ""
    return 'WITH %s SELECT %s FROM %s AS src%s' % (", ".join(ctes), columns, layer(len(layers)), order_by), fields, kind, None


_STEP = "derpish %s%d"


class _Layers(list):
    """The steps worked out so far, each once: a step read twice is the same column (memo by program and name)."""
    def __init__(self):
        super().__init__()
        self.memo = {}
        self.inputs = {}
        self.bool_flags = {}


def _layer(layers, value, held_col=None, reason=None, eager=None, null_means_held=False):
    """Put a worked-out step in its own layer and hand back (value, held_pred, reason, eager).

    Steps that never produce a plain blank (all SQL arithmetic, comparison and date-part words) reuse
    `(v IS NULL)` as their held predicate, emitting zero extra CTE columns so pure chains stay compact (BP1).
    Only words that can yield both a plain blank and a hold (`day of month`, `either`) emit a separate `h` column.
    """
    if layers is None or (value.startswith("src.") and held_col is None and reason is None and eager is None):
        return value, None, None, None
    i = len(layers)
    layers.append((value, held_col, reason, eager))
    v_ref = "src." + _q(_STEP % ("v", i))
    if held_col is not None:
        h_pred = "(src.%s IS NOT NULL)" % _q(_STEP % ("h", i))
    elif null_means_held:
        h_pred = "(%s IS NULL)" % v_ref
    else:
        h_pred = None
    r_ref = ("src." + _q(_STEP % ("r", i))) if reason is not None else None
    e_ref = ("src." + _q(_STEP % ("e", i))) if eager is not None else None
    return v_ref, h_pred, r_ref, e_ref


def _ctx(T, key, scope):
    row = T.ctx(key, scope)
    if row is None:
        raise NoSQL("%r is set lower down than %s" % (key, scope or "everywhere"))
    return row


def _q(name):
    return '"%s"' % name.replace('"', '""')


def _column(name, layers):
    if layers is not None:
        name = layers.inputs.setdefault(name, _STEP % ("i", len(layers.inputs)))
    # SQLite can treat an unresolved double-quoted name as a string literal.
    return "src." + _q(name)


def _sql_lit(v):
    if isinstance(v, list):
        return "(%s)" % ", ".join(_sql_lit(x) for x in v)
    if isinstance(v, (int, float)):
        return str(v)
    # SQLite accepts NUL in a value but not in the SQL source.
    quoted = "'%s'" % str(v).replace("'", "''")
    if "\0" in quoted:
        return "(" + quoted.replace("\0", "' || char(0) || '") + ")"
    return quoted


class _StaticBool(str):
    """A compile-time-known SQL boolean ('0' or '1') resolved from schema/constructed-row keys."""


def _static_bool_of(sc):
    if isinstance(sc, tuple) and len(sc) == 4:
        v, hp, r, e = sc
        if isinstance(v, _StaticBool) and hp is None and r is None and e is None:
            return v == "1"
    return None


class _SqlRow:
    """Compile-time representation of a row (dict) value during SQL compilation."""
    _next_id = 0

    def __init__(self, kind, *, scalar_col=None, fields=None, base=None, overrides=None,
                 cond=None, if_true=None, if_false=None, held=None, reason=None, eager=None):
        _SqlRow._next_id += 1
        self.uid = _SqlRow._next_id
        self.kind = kind
        self.scalar_col = scalar_col
        self.fields = fields
        self.base = base
        self.overrides = overrides
        self.cond = cond
        self.if_true = if_true
        self.if_false = if_false
        self.held = held
        self.reason = reason
        self.eager = eager

    def with_hold(self, held, reason, eager):
        return _SqlRow(
            self.kind, scalar_col=self.scalar_col, fields=self.fields, base=self.base,
            overrides=self.overrides, cond=self.cond, if_true=self.if_true, if_false=self.if_false,
            held=_sql_any_pred([held, self.held]),
            reason=_sql_coalesce([reason, self.reason]),
            eager=_sql_coalesce([eager, self.eager]),
        )


class _SqlRowKeys:
    """Compile-time representation of `keys of(row)` during SQL compilation."""
    def __init__(self, row):
        self.row = row


class _SqlJsonMixed:
    """Runtime `either` (optionally wrapped in `held when`) mixing a row arm and a scalar arm."""
    _next_id = 0

    def __init__(self, cond, if_true, if_false, *, held=None, reason=None, eager=None):
        _SqlJsonMixed._next_id += 1
        self.uid = _SqlJsonMixed._next_id
        self.cond = cond
        self.if_true = if_true
        self.if_false = if_false
        self.held = held
        self.reason = reason
        self.eager = eager

    def with_hold(self, held, reason, eager):
        return _SqlJsonMixed(
            self.cond, self.if_true, self.if_false,
            held=_sql_any_pred([held, self.held]),
            reason=_sql_coalesce([reason, self.reason]),
            eager=_sql_coalesce([eager, self.eager]),
        )


_MISSING_COLS_HOLD = "source table columns required to serialize whole row in SQL (use checked_sql or pass cols=...)"
_BLOB_JSON_HOLD = "SQL JSON cannot represent blob value"
_REAL_JSON_HOLD = "SQL JSON cannot represent non-finite or inexact real value"
_JSON_CHUNK_SIZE = 40


def _sql_is_plain_literal(expr):
    if not isinstance(expr, str) or not expr:
        return False
    if re.fullmatch(r"-?\d+", expr):
        return True
    if expr[0] == "'" and expr[-1] == "'" and "'" not in expr[1:-1].replace("''", ""):
        return True
    return False


_SQL_EXACT_JSON_REAL_PROBE = (
    "json_quote(1.0 + 1.0 / CAST(4503599627370496 AS REAL)) = '1.0000000000000002' "
    "AND json_quote(CAST(1593066852403347 AS REAL) / CAST(281474976710656 AS REAL)) = '5.6597103977770296'"
)


def _sql_is_neg_zero(v):
    """Detect IEEE-754 negative zero (-0.0) in SQLite.

    SQLite's json_quote(-0.0) and CAST(-0.0 AS TEXT) emit '0.0' across all versions
    (3.40.1 through 3.54.1+), while atan2(-0.0, -1.0) = -pi < 0 and atan2(+0.0, -1.0) = +pi > 0.
    """
    return "(typeof(%s) = 'real' AND %s = 0.0 AND atan2(%s, -1.0) < 0.0)" % (v, v, v)


def _sql_json_bad_real(v):
    # Catch non-finite REALs (+inf/-inf -> v - v IS NULL) and any REAL that SQLite JSON1
    # would silently round on serialization (e.g. 1.0000000000000002 -> 1.0, or on SQLite < 3.53
    # 5.6597103977770296 -> 5.65971039777703 where SQLite's own sqlite3AtoF can mis-round back by 1 ULP).
    # Signed zero (-0.0) is emitted explicitly via json('-0.0') / '-0.0' in _sql_json_value_expr and
    # _sql_json_text_expr (since SQLite's json_quote(-0.0) emits '0.0' on all versions); hold -0.0
    # only if json('-0.0') itself fails to preserve the sign.
    # On SQLite >= 3.53 (exact 17-digit round-trip json_quote verified by _SQL_EXACT_JSON_REAL_PROBE),
    # all other finite REALs serialize bit-exact. On older SQLite (< 3.53, e.g. 3.40.1 / 3.50.4), NEVER
    # trust CAST(text AS REAL) (sqlite3AtoF): verify via Clinger's exact IEEE-754 fast-path (M <= 2^53,
    # |k| <= 22) using a single hardware multiply/divide of exact integer-cast REALs (10^|k| = 10^(8q) * 10^r),
    # holding anything outside that exact domain.
    clinger = (
        "(SELECT CASE "
        "WHEN (%s < 0.0 AND substr(_jrs.value, 1, 1) <> '-') "
        "OR (%s > 0.0 AND substr(_jrs.value, 1, 1) = '-') THEN 1 "
        "WHEN _jrd.value = '' THEN (abs(%s) <> 0.0 OR substr(_jrs.value, 1, 1) = '-') "
        "WHEN _jrd.value GLOB '*[^0-9]*' THEN 1 "
        "WHEN length(_jrd.value) > 16 "
        "OR (length(_jrd.value) = 16 AND CAST(_jrd.value AS INTEGER) > 9007199254740992) THEN 1 "
        "WHEN _jrk.value < -22 OR _jrk.value > 22 THEN 1 "
        "WHEN _jrk.value >= 0 THEN CAST(CAST(_jrd.value AS INTEGER) AS REAL) * (CAST(_jrp1.value AS REAL) * CAST(_jrp2.value AS REAL)) <> abs(%s) "
        "ELSE CAST(CAST(_jrd.value AS INTEGER) AS REAL) / (CAST(_jrp1.value AS REAL) * CAST(_jrp2.value AS REAL)) <> abs(%s) "
        "END "
        "FROM json_each(json_array(json_quote(%s))) AS _jrs, "
        "json_each(json_array(ltrim(_jrs.value, '-'))) AS _jru, "
        "json_each(json_array(instr(lower(_jru.value), 'e'))) AS _jre, "
        "json_each(json_array(CASE WHEN _jre.value > 0 THEN substr(_jru.value, 1, _jre.value - 1) ELSE _jru.value END)) AS _jrm, "
        "json_each(json_array(ltrim(replace(_jrm.value, '.', ''), '0'))) AS _jrr, "
        "json_each(json_array(rtrim(_jrr.value, '0'))) AS _jrd, "
        "json_each(json_array("
        "(CASE WHEN _jre.value > 0 THEN CAST(substr(_jru.value, _jre.value + 1) AS INTEGER) ELSE 0 END) "
        "- (CASE WHEN instr(_jrm.value, '.') > 0 THEN length(_jrm.value) - instr(_jrm.value, '.') ELSE 0 END) "
        "+ length(_jrr.value) - length(_jrd.value))) AS _jrk, "
        "json_each(json_array(CASE abs(_jrk.value) / 8 WHEN 0 THEN 1 WHEN 1 THEN 100000000 ELSE 10000000000000000 END)) AS _jrp1, "
        "json_each(json_array(CASE abs(_jrk.value) %% 8 WHEN 0 THEN 1 WHEN 1 THEN 10 WHEN 2 THEN 100 WHEN 3 THEN 1000 WHEN 4 THEN 10000 WHEN 5 THEN 100000 WHEN 6 THEN 1000000 ELSE 10000000 END)) AS _jrp2)"
    ) % (v, v, v, v, v, v)
    return (
        "(CASE WHEN typeof(%s) <> 'real' THEN 0 "
        "WHEN (%s - %s) IS NULL THEN 1 "
        "WHEN (%s = 0.0 AND atan2(%s, -1.0) < 0.0) THEN (json('-0.0') <> '-0.0') "
        "WHEN json_valid(json_quote(%s)) = 0 THEN 1 "
        "WHEN %s THEN CAST(json_quote(%s) AS REAL) <> %s "
        "ELSE %s END)" % (v, v, v, v, v, v, _SQL_EXACT_JSON_REAL_PROBE, v, v, clinger)
    )


def _row_bool_flag(layers, expr):
    if isinstance(expr, _StaticBool):
        return "1"
    if layers is not None:
        return layers.bool_flags.get(expr)
    return None


def _sql_bool_either(cond_val, t_flag, f_flag):
    if t_flag == f_flag:
        return t_flag
    return "(CASE WHEN %s THEN %s ELSE %s END)" % (_sql_truthy(cond_val), t_flag or "0", f_flag or "0")


def _sql_json_value_expr(v, bool_flag):
    if bool_flag == "1":
        return "json(CASE WHEN %s IS NULL THEN 'null' WHEN %s THEN 'true' ELSE 'false' END)" % (v, v)
    if _sql_is_plain_literal(v):
        if bool_flag is None:
            return v
        return ("json(CASE WHEN %s THEN (CASE WHEN %s IS NULL THEN 'null' WHEN %s THEN 'true' ELSE 'false' END) "
                "ELSE json_quote(%s) END)" % (bool_flag, v, v, v))
    if bool_flag is None:
        return "(CASE WHEN %s THEN json('-0.0') ELSE %s END)" % (_sql_is_neg_zero(v), v)
    return ("json(CASE WHEN %s THEN (CASE WHEN %s IS NULL THEN 'null' WHEN %s THEN 'true' ELSE 'false' END) "
            "WHEN %s THEN '-0.0' ELSE json_quote(%s) END)" % (bool_flag, v, v, _sql_is_neg_zero(v), v))


def _sql_json_text_expr(v, bool_flag):
    if bool_flag == "1":
        return "(CASE WHEN %s IS NULL THEN 'null' WHEN %s THEN 'true' ELSE 'false' END)" % (v, v)
    if _sql_is_plain_literal(v):
        if bool_flag is None:
            return "json_quote(%s)" % v
        return ("(CASE WHEN %s THEN (CASE WHEN %s IS NULL THEN 'null' WHEN %s THEN 'true' ELSE 'false' END) "
                "ELSE json_quote(%s) END)" % (bool_flag, v, v, v))
    if bool_flag is None:
        return "(CASE WHEN %s THEN '-0.0' ELSE json_quote(%s) END)" % (_sql_is_neg_zero(v), v)
    return ("(CASE WHEN %s THEN (CASE WHEN %s IS NULL THEN 'null' WHEN %s THEN 'true' ELSE 'false' END) "
            "WHEN %s THEN '-0.0' ELSE json_quote(%s) END)" % (bool_flag, v, v, _sql_is_neg_zero(v), v))


def _sql_flat_or(preds):
    preds = [p for p in preds if p]
    if not preds:
        return None
    if len(preds) == 1:
        return preds[0]
    return "(" + " OR ".join(preds) + ")"


def _sql_chunk_any_pred(checks, materialize_fn):
    """Build a bounded-depth OR predicate over `checks`, materializing chunks when wide."""
    checks = [c for c in checks if c]
    if not checks:
        return None
    if len(checks) <= _JSON_CHUNK_SIZE:
        return _sql_flat_or(checks)
    refs = []
    for idx in range(0, len(checks), _JSON_CHUNK_SIZE):
        pred = _sql_flat_or(checks[idx:idx + _JSON_CHUNK_SIZE])
        refs.append(materialize_fn("(CASE WHEN %s THEN 1 ELSE 0 END)" % pred))
    return _sql_flat_or(refs)


class _RowDateRange:
    """Compile-time date range produced by `days from(from, to)` in row-level SQL."""
    def __init__(self, start_tuple, end_tuple):
        self.start = start_tuple
        self.end = end_tuple


class _RowDateGroups:
    """Compile-time month-grouped date range produced by `group(days_from(...), month of)`."""
    def __init__(self, date_range):
        self.date_range = date_range


class _RowMonthMap:
    """Compile-time month->count map produced by `count each(group(days_from(...), month of))`."""
    def __init__(self, date_range):
        self.date_range = date_range


class _RowFirstLastMonth:
    """Compile-time single-month map produced by `first group`/`last group` over a row-level month map."""
    def __init__(self, date_range, amount_tuple, which):
        self.date_range = date_range
        self.amount = amount_tuple
        self.which = which


def _sql_const_text(T, scope, arg):
    k = dl.arg_kind(arg)
    if k == "text":
        return arg[1:-1]
    if k == "ctx":
        return str(dl.ctx_value(_ctx(T, arg[1:], scope)))
    return None


def _sql_has_column(table, schema, needle_sql):
    """Exact case-sensitive (BINARY) column presence check against SQLite's table/view schema."""
    xinfo = (
        "pragma_table_xinfo(%s, %s)" % (_sql_lit(table), _sql_lit(schema))
        if schema is not None
        else "pragma_table_xinfo(%s)" % _sql_lit(table)
    )
    return "(EXISTS (SELECT 1 FROM %s WHERE hidden <> 1 AND (+name) COLLATE BINARY = (+(%s)) COLLATE BINARY))" % (
        xinfo, needle_sql
    )


def _row_as_scalar(val, layers, program, word):
    if isinstance(val, _SqlRow):
        if val.kind == "source" and val.scalar_col is not None and val.held is None:
            return _column(val.scalar_col, layers), None, None, None
        raise NoSQL("%s hands a row to scalar word %r in SQL" % (program, word))
    if isinstance(val, _SqlJsonMixed):
        raise NoSQL("%s hands a mixed row/scalar value to scalar word %r in SQL" % (program, word))
    if isinstance(val, _SqlRowKeys):
        raise NoSQL("the word 'keys of' has no SQL yet (%s)" % program)
    if isinstance(val, (_RowDateRange, _RowDateGroups, _RowMonthMap, _RowFirstLastMonth)):
        raise NoSQL("%s hands a structured date value to scalar word %r in SQL" % (program, word))
    return val


def _wrap_row_hold(val, r_held, r_reason, r_eager, layers):
    if r_held is None and r_reason is None and r_eager is None:
        return val
    if isinstance(val, (_SqlRow, _SqlJsonMixed)):
        return val.with_hold(r_held, r_reason, r_eager)
    if isinstance(val, _RowDateRange):
        s_v, s_h, s_r, s_e = _wrap_row_hold(val.start, r_held, r_reason, r_eager, layers)
        return _RowDateRange((s_v, s_h, s_r, s_e), val.end)
    if isinstance(val, _RowDateGroups):
        return _RowDateGroups(_wrap_row_hold(val.date_range, r_held, r_reason, r_eager, layers))
    if isinstance(val, _RowMonthMap):
        return _RowMonthMap(_wrap_row_hold(val.date_range, r_held, r_reason, r_eager, layers))
    if isinstance(val, _RowFirstLastMonth):
        return _RowFirstLastMonth(
            _wrap_row_hold(val.date_range, r_held, r_reason, r_eager, layers), val.amount, val.which
        )
    v, hp, r, e = val
    bf = _row_bool_flag(layers, v)
    v2 = "(CASE WHEN %s THEN NULL ELSE %s END)" % (r_held, v) if r_held else v
    if r_held and hp:
        h_col = "(CASE WHEN %s OR %s THEN 1 END)" % (r_held, hp)
    elif r_held:
        h_col = "(CASE WHEN %s THEN 1 END)" % r_held
    elif hp:
        h_col = "(CASE WHEN %s THEN 1 END)" % hp
    else:
        h_col = None
    r2 = _sql_coalesce([r_reason, r])
    e2 = _sql_coalesce([r_eager, e])
    out = _layer(layers, v2, held_col=h_col, reason=r2, eager=e2, null_means_held=False)
    if bf and layers is not None:
        layers.bool_flags[out[0]] = bf
    return out


def _row_get_field(row, col, tpl, reasons, layers, table_ctx, program):
    if row.kind in ("new", "overlay"):
        row = _projection_row(row, col)
    if row.kind == "source":
        got = (_column(col, layers), None, None, None)
        return _wrap_row_hold(got, row.held, row.reason, row.eager, layers)
    if row.kind == "new":
        if col in row.fields:
            return _wrap_row_hold(row.fields[col], row.held, row.reason, row.eager, layers)
        mismatch = dl.field_spelling(row.fields, col)
        if mismatch is not None:
            got = _layer(layers, "NULL", held_col="1", reason=_sql_lit(mismatch.note), null_means_held=False)
            return _wrap_row_hold(got, row.held, row.reason, row.eager, layers)
        raise NoSQL("field %r is not in constructed row (%s)" % (col, program))
    if row.kind == "overlay":
        got = row.overrides[col] if col in row.overrides else _row_get_field(
            row.base, col, tpl, reasons, layers, table_ctx, program,
        )
        return _wrap_row_hold(got, row.held, row.reason, row.eager, layers)
    if row.kind == "either":
        tv = _row_get_field(row.if_true, col, tpl, reasons, layers, table_ctx, program)
        fv = _row_get_field(row.if_false, col, tpl, reasons, layers, table_ctx, program)
        cv, ch, cr, ce = row.cond
        same = (tv is fv) or (
            not isinstance(tv, (_SqlRow, _SqlJsonMixed)) and not isinstance(fv, (_SqlRow, _SqlJsonMixed)) and tv == fv
        )
        if same and ch is None and cr is None and ce is None:
            return _wrap_row_hold(tv, row.held, row.reason, row.eager, layers)
        if isinstance(tv, _SqlRow) and isinstance(fv, _SqlRow):
            got = _SqlRow("either", cond=row.cond, if_true=tv, if_false=fv)
            return _wrap_row_hold(got, row.held, row.reason, row.eager, layers)
        if isinstance(tv, (_SqlRow, _SqlJsonMixed)) or isinstance(fv, (_SqlRow, _SqlJsonMixed)):
            got = _SqlJsonMixed(row.cond, tv, fv)
            return _wrap_row_hold(got, row.held, row.reason, row.eager, layers)
        val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
            "either", tpl, reasons, [cv, tv[0], fv[0]], [ch, tv[1], fv[1]], [cr, tv[2], fv[2]], [ce, tv[3], fv[3]],
        )
        got = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh)
        bf = _sql_bool_either(cv, _row_bool_flag(layers, tv[0]), _row_bool_flag(layers, fv[0]))
        if bf and layers is not None:
            layers.bool_flags[got[0]] = bf
        return _wrap_row_hold(got, row.held, row.reason, row.eager, layers)
    raise NoSQL("unsupported row shape %r in SQL (%s)" % (row.kind, program))


def _row_has_key(row, needle_const, needle_sc, tpl, reasons, layers, table_ctx, program):
    nv, nh, nr, ne = needle_sc
    no_hold = (row.held is None and nh is None and nr is None and ne is None)
    if row.kind == "source":
        table, schema, table_cols = table_ctx
        if table_cols is not None:
            if needle_const is not None and no_hold:
                return _StaticBool("1" if needle_const in table_cols else "0"), None, None, None
            val = "0" if not table_cols else "COALESCE((+(%s)) COLLATE BINARY IN (%s), 0)" % (
                nv, ", ".join(_sql_lit(c) for c in table_cols),
            )
        else:
            val = _sql_has_column(table, schema, nv)
        hp = _sql_any_pred([row.held, nh])
        if hp:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
            h_col = "(CASE WHEN %s THEN 1 END)" % hp
        else:
            h_col = None
        return _layer(layers, val, held_col=h_col, reason=_sql_coalesce([row.reason, nr]),
                      eager=_sql_coalesce([row.eager, ne]), null_means_held=False)
    if row.kind == "new":
        if needle_const is not None and no_hold:
            return _StaticBool("1" if needle_const in row.fields else "0"), None, None, None
        val = "0" if not row.fields else "COALESCE((+(%s)) COLLATE BINARY IN (%s), 0)" % (
            nv, ", ".join(_sql_lit(c) for c in row.fields),
        )
        hp = _sql_any_pred([row.held, nh])
        if hp:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
            h_col = "(CASE WHEN %s THEN 1 END)" % hp
        else:
            h_col = None
        return _layer(layers, val, held_col=h_col, reason=_sql_coalesce([row.reason, nr]),
                      eager=_sql_coalesce([row.eager, ne]), null_means_held=False)
    if row.kind == "overlay":
        if needle_const is not None:
            if needle_const in row.overrides:
                if no_hold:
                    return _StaticBool("1"), None, None, None
                hp = _sql_any_pred([row.held, nh])
                val = "(CASE WHEN %s THEN NULL ELSE 1 END)" % hp if hp else "1"
                h_col = "(CASE WHEN %s THEN 1 END)" % hp if hp else None
                return _layer(layers, val, held_col=h_col, reason=_sql_coalesce([row.reason, nr]),
                              eager=_sql_coalesce([row.eager, ne]), null_means_held=False)
            got = _row_has_key(row.base, needle_const, needle_sc, tpl, reasons, layers, table_ctx, program)
            return _wrap_row_hold(got, row.held, row.reason, row.eager, layers)
        base_sc = _row_has_key(row.base, None, needle_sc, tpl, reasons, layers, table_ctx, program)
        ov_val = "0" if not row.overrides else "COALESCE((+(%s)) COLLATE BINARY IN (%s), 0)" % (
            nv, ", ".join(_sql_lit(c) for c in row.overrides),
        )
        ov_sc = (ov_val, nh, nr, ne)
        val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
            "any of", tpl, reasons, [ov_sc[0], base_sc[0]], [ov_sc[1], base_sc[1]],
            [ov_sc[2], base_sc[2]], [ov_sc[3], base_sc[3]],
        )
        got = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh)
        return _wrap_row_hold(got, row.held, row.reason, row.eager, layers)
    if row.kind == "either":
        ts = _row_has_key(row.if_true, needle_const, needle_sc, tpl, reasons, layers, table_ctx, program)
        fs = _row_has_key(row.if_false, needle_const, needle_sc, tpl, reasons, layers, table_ctx, program)
        cv, ch, cr, ce = row.cond
        if ts == fs and ch is None and cr is None and ce is None:
            return _wrap_row_hold(ts, row.held, row.reason, row.eager, layers)
        val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
            "either", tpl, reasons, [cv, ts[0], fs[0]], [ch, ts[1], fs[1]], [cr, ts[2], fs[2]], [ce, ts[3], fs[3]],
        )
        got = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh)
        return _wrap_row_hold(got, row.held, row.reason, row.eager, layers)
    raise NoSQL("unsupported row shape %r in SQL (%s)" % (row.kind, program))


_SOURCE_COL_MARKER = object()


def _row_flatten_fields(row, table_cols, program):
    """Flatten a non-'either' row into an ordered dict of field_name -> value, or None if source cols are unknown."""
    if row.kind == "source":
        if table_cols is None:
            return None
        return {c: (_SOURCE_COL_MARKER, c) for c in table_cols}
    if row.kind == "new":
        return dict(row.fields)
    if row.kind == "overlay":
        base_map = _row_flatten_fields(row.base, table_cols, program)
        if base_map is None:
            return None
        base_map.update(row.overrides)
        return base_map
    return None


def _row_push_overrides(row, overrides):
    if row.kind == "either":
        return _SqlRow(
            "either", cond=row.cond,
            if_true=_row_push_overrides(row.if_true, overrides),
            if_false=_row_push_overrides(row.if_false, overrides),
            held=row.held, reason=row.reason, eager=row.eager,
        )
    return _SqlRow("overlay", base=row, overrides=dict(overrides))


def _resolve_mixed_top_level(mixed, tpl, reasons, layers, table_ctx, program):
    """Resolve a top-level mixed row/scalar `either` to a SQL scalar/JSON column."""
    def to_top(arm):
        if isinstance(arm, _SqlRow):
            return _serialize_row_json(arm, tpl, reasons, layers, table_ctx, program, allow_missing_cols_hold=True)
        if isinstance(arm, _SqlJsonMixed):
            return _resolve_mixed_top_level(arm, tpl, reasons, layers, table_ctx, program)
        return arm
    ts = to_top(mixed.if_true)
    fs = to_top(mixed.if_false)
    cv, ch, cr, ce = mixed.cond
    val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
        "either", tpl, reasons, [cv, ts[0], fs[0]], [ch, ts[1], fs[1]], [cr, ts[2], fs[2]], [ce, ts[3], fs[3]],
    )
    got = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh)
    return _wrap_row_hold(got, mixed.held, mixed.reason, mixed.eager, layers)


def _serialize_scalar_json_text(sc, layers, program, field_name):
    """Serialize a scalar arm of a mixed `either` into valid JSON text (with BLOB & REAL fidelity guards)."""
    if not _is_scalar_sql_val(sc):
        raise NoSQL("SQL JSON row output cannot serialize %s field %r (%s)" % (type(sc).__name__, field_name, program))
    v, hp, r, e = sc
    if hp is not None or r is not None or e is not None:
        raise NoSQL("SQL JSON row output cannot carry a potentially held field %r (%s)" % (field_name, program))
    bf = _row_bool_flag(layers, v)
    b_check = None if _sql_is_plain_literal(v) else ("typeof(%s) = 'blob'" % v)
    r_check = None if _sql_is_plain_literal(v) else _sql_json_bad_real(v)
    bad = _sql_any_pred([b_check, r_check])
    if bad:
        reason = "(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (
            b_check, _sql_lit(_BLOB_JSON_HOLD), r_check, _sql_lit(_REAL_JSON_HOLD),
        )
        jtext = "(CASE WHEN %s THEN NULL ELSE %s END)" % (bad, _sql_json_text_expr(v, bf))
        return _layer(layers, jtext, held_col="(CASE WHEN %s THEN 1 END)" % bad, reason=reason, null_means_held=False)
    return _layer(layers, _sql_json_text_expr(v, bf), null_means_held=False)


def _serialize_mixed_json(mixed, tpl, reasons, layers, table_ctx, program, field_name, *, allow_missing_cols_hold=False):
    """Serialize a `_SqlJsonMixed` into valid JSON text for embedding via `json(...)` inside an outer row."""
    if mixed.held is not None or mixed.reason is not None or mixed.eager is not None:
        raise NoSQL("SQL JSON row output cannot carry a potentially held field %r (%s)" % (field_name, program))
    cv, ch, cr, ce = mixed.cond
    if ch is not None or cr is not None or ce is not None:
        raise NoSQL("SQL JSON row output cannot carry a potentially held field %r (%s)" % (field_name, program))
    def to_json_text(arm):
        if isinstance(arm, _SqlRow):
            return _serialize_row_json(arm, tpl, reasons, layers, table_ctx, program, allow_missing_cols_hold=allow_missing_cols_hold)
        if isinstance(arm, _SqlJsonMixed):
            return _serialize_mixed_json(arm, tpl, reasons, layers, table_ctx, program, field_name, allow_missing_cols_hold=allow_missing_cols_hold)
        return _serialize_scalar_json_text(arm, layers, program, field_name)
    ts = to_json_text(mixed.if_true)
    fs = to_json_text(mixed.if_false)
    val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
        "either", tpl, reasons, [cv, ts[0], fs[0]], [None, ts[1], fs[1]], [None, ts[2], fs[2]], [None, ts[3], fs[3]],
    )
    return _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh)


def _serialize_row_json(row, tpl, reasons, layers, table_ctx, program, *, allow_missing_cols_hold=False,
                        allow_held_fields=False):
    """Serialize a `_SqlRow` to a SQLite JSON object expression (with blob/REAL guards and CTE-safe nesting)."""
    if row.kind == "either":
        ts = _serialize_row_json(row.if_true, tpl, reasons, layers, table_ctx, program,
                                 allow_missing_cols_hold=allow_missing_cols_hold)
        fs = _serialize_row_json(row.if_false, tpl, reasons, layers, table_ctx, program,
                                 allow_missing_cols_hold=allow_missing_cols_hold)
        cv, ch, cr, ce = row.cond
        val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
            "either", tpl, reasons, [cv, ts[0], fs[0]], [ch, ts[1], fs[1]], [cr, ts[2], fs[2]], [ce, ts[3], fs[3]],
        )
        got = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh)
        return _wrap_row_hold(got, row.held, row.reason, row.eager, layers)
    if row.kind == "overlay" and row.base.kind == "either":
        pushed = _row_push_overrides(row.base, row.overrides)
        if row.held is not None or row.reason is not None or row.eager is not None:
            pushed = pushed.with_hold(row.held, row.reason, row.eager)
        return _serialize_row_json(pushed, tpl, reasons, layers, table_ctx, program,
                                   allow_missing_cols_hold=allow_missing_cols_hold)
    if row.kind == "overlay":
        for k, v in row.overrides.items():
            if not isinstance(v, (_SqlRow, _SqlJsonMixed)) and not _is_scalar_sql_val(v):
                raise NoSQL("SQL row output cannot serialize %s field %r (%s)" % (type(v).__name__, k, program))
    _table, _schema, table_cols = table_ctx
    flat = _row_flatten_fields(row, table_cols, program)
    if flat is None:
        if allow_missing_cols_hold:
            return _layer(layers, "NULL", held_col="1", reason=_sql_lit(_MISSING_COLS_HOLD), null_means_held=False)
        raise NoSQL("%s (%s)" % (_MISSING_COLS_HOLD, program))

    json_pairs = []
    blob_checks = []
    real_checks = []
    nested_hs, nested_rs, nested_es = [], [], []
    for k, item in flat.items():
        if isinstance(item, tuple) and len(item) == 2 and item[0] is _SOURCE_COL_MARKER:
            item = (_column(item[1], layers), None, None, None)
        if isinstance(item, _SqlRow):
            nv, nh, nr, ne = _serialize_row_json(
                item, tpl, reasons, layers, table_ctx, program, allow_missing_cols_hold=allow_missing_cols_hold,
            )
            if nh is not None:
                nested_hs.append(nh)
            if nr is not None:
                nested_rs.append(nr)
            if ne is not None:
                nested_es.append(ne)
            json_pairs.append((_sql_lit(k), "json(%s)" % nv))
        elif isinstance(item, _SqlJsonMixed):
            nv, nh, nr, ne = _serialize_mixed_json(
                item, tpl, reasons, layers, table_ctx, program, k, allow_missing_cols_hold=allow_missing_cols_hold,
            )
            if nh is not None:
                nested_hs.append(nh)
            if nr is not None:
                nested_rs.append(nr)
            if ne is not None:
                nested_es.append(ne)
            json_pairs.append((_sql_lit(k), "json(%s)" % nv))
        elif not _is_scalar_sql_val(item):
            raise NoSQL("SQL row output cannot serialize %s field %r (%s)" % (type(item).__name__, k, program))
        else:
            v, hp, r, e = item
            bf = _row_bool_flag(layers, v)
            val_expr = _sql_json_value_expr(v, bf)
            if hp is not None or r is not None or e is not None:
                if allow_held_fields and row.held is None:
                    # W06 flat constructed record: encode held/blob/inexact-real fields explicitly as {"held": reason},
                    # never silent null, keeping a single JSON answer column.
                    pred = hp if hp is not None else ("(%s IS NOT NULL)" % _sql_coalesce([r, e]))
                    why = ("COALESCE(%s, 'held')" % _sql_coalesce([r, e])) if (r is not None or e is not None) else "'held'"
                    if not _sql_is_plain_literal(v):
                        b_chk = "typeof(%s) = 'blob'" % v
                        r_chk = _sql_json_bad_real(v)
                        val_expr = (
                            "(CASE WHEN %s THEN json_object('held', %s) "
                            "WHEN %s THEN json_object('held', %s) "
                            "WHEN %s THEN json_object('held', %s) "
                            "ELSE %s END)"
                            % (pred, why, b_chk, _sql_lit(_BLOB_JSON_HOLD), r_chk, _sql_lit(_REAL_JSON_HOLD), val_expr)
                        )
                    else:
                        val_expr = "(CASE WHEN %s THEN json_object('held', %s) ELSE %s END)" % (pred, why, val_expr)
                    json_pairs.append((_sql_lit(k), val_expr))
                    continue
                if row.held is None:
                    raise NoSQL("SQL JSON row output cannot carry a potentially held field %r (%s)" % (k, program))
                if hp is not None:
                    nested_hs.append(hp)
                    nested_rs.append(r or _sql_lit("SQL JSON row output cannot carry held field %r" % k))
                else:
                    issue = _sql_coalesce([r, e])
                    nested_hs.append("(%s IS NOT NULL)" % issue)
                    nested_rs.append(issue)
                if e is not None:
                    nested_es.append(e)
            if not _sql_is_plain_literal(v):
                blob_checks.append("typeof(%s) = 'blob'" % v)
                real_checks.append(_sql_json_bad_real(v))
            json_pairs.append((_sql_lit(k), val_expr))

    def mat_flag(expr):
        ref, _, _, _ = _layer(layers, expr, null_means_held=False)
        return ref

    blob_pred = _sql_chunk_any_pred(blob_checks, mat_flag)
    real_pred = _sql_chunk_any_pred(real_checks, mat_flag)
    blob_reason = ("(CASE WHEN %s THEN %s END)" % (blob_pred, _sql_lit(_BLOB_JSON_HOLD))) if blob_pred else None
    real_reason = ("(CASE WHEN %s THEN %s END)" % (real_pred, _sql_lit(_REAL_JSON_HOLD))) if real_pred else None
    all_h_raw = _sql_any_pred([row.held] + nested_hs + [blob_pred, real_pred])
    all_r_raw = _sql_coalesce([row.reason] + nested_rs + [blob_reason, real_reason])
    all_e_raw = _sql_coalesce([row.eager] + nested_es)

    # Materialize combined guard once so wide chunked objects never repeat the predicate tree.
    if all_h_raw:
        _, all_h, all_r, all_e = _layer(
            layers, "NULL", held_col="(CASE WHEN %s THEN 1 END)" % all_h_raw,
            reason=all_r_raw, eager=all_e_raw, null_means_held=False,
        )
    else:
        all_h, all_r, all_e = None, all_r_raw, all_e_raw

    if not json_pairs:
        json_expr = "json_object()"
    elif len(json_pairs) <= _JSON_CHUNK_SIZE:
        json_expr = "json_object(%s)" % ", ".join("%s, %s" % pair for pair in json_pairs)
    else:
        chunk_refs = []
        for idx in range(0, len(json_pairs), _JSON_CHUNK_SIZE):
            chunk = json_pairs[idx:idx + _JSON_CHUNK_SIZE]
            c_expr = "json_object(%s)" % ", ".join("%s, %s" % pair for pair in chunk)
            if all_h:
                c_expr = "(CASE WHEN %s THEN NULL ELSE %s END)" % (all_h, c_expr)
            c_ref, _, _, _ = _layer(layers, c_expr, null_means_held=False)
            chunk_refs.append(c_ref)
        slices = _sql_concat(["SUBSTR(%s, 2, LENGTH(%s) - 2)" % (c, c) for c in chunk_refs], "','")
        json_expr = "json('{' || %s || '}')" % slices

    if all_h:
        val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (all_h, json_expr)
        h_col = "(CASE WHEN %s THEN 1 END)" % all_h
    else:
        val = json_expr
        h_col = None
    return _layer(layers, val, held_col=h_col, reason=all_r, eager=all_e, null_means_held=False)


def _bind_memo_key(bindings):
    return tuple(
        (k, ("row", v.uid) if isinstance(v, _SqlRow)
            else ("mix", v.uid) if isinstance(v, _SqlJsonMixed)
            else ("keys", v.row.uid) if isinstance(v, _SqlRowKeys)
            else ("obj", id(v)) if isinstance(v, (_RowDateRange, _RowDateGroups, _RowMonthMap, _RowFirstLastMonth))
            else ("sc", v))
        for k, v in sorted(bindings.items())
    )


def _sql_value(T, tpl, reasons, program, scope, name, bindings, layers=None, table_ctx=None, call_stack=()):
    p = T.program(program, scope)
    steps = {s["name"]: s for s in T.steps.get((p["program"], p["scope"]), [])}
    if name in bindings:
        return bindings[name]
    s = steps.get(name)
    if s is None:
        raise NoSQL("%s needs %r from the program that calls it" % (program, name))
    key = (program, scope, name, _bind_memo_key(bindings))
    if layers is not None and key in layers.memo:
        return layers.memo[key]
    got = _sql_step(T, tpl, reasons, program, scope, p, s, bindings, layers, table_ctx, call_stack)
    if layers is not None:
        layers.memo[key] = got
    return got


def _group_reasons(expr, source, alias, condition):
    # Order the distinct inputs before aggregation for SQLite before 3.44.
    return ("(SELECT group_concat(issue, '; ') FROM "
            "(SELECT DISTINCT (%s) COLLATE BINARY AS issue FROM %s AS %s "
            "WHERE %s ORDER BY issue))" % (expr, source, alias, condition))


def _sql_eval_arg(T, tpl, reasons, program, scope, p, a, sl, bindings, layers, table_ctx, call_stack):
    k = dl.arg_kind(a)
    if sl == "program":
        raise NoSQL("%s hands a program to %r; SQL here has no lists" % (program, p["program"]))
    if k == "ctx":
        return _sql_lit(dl.ctx_value(_ctx(T, a[1:], scope))), None, None, None
    if k == "text":
        return _sql_lit(a[1:-1]), None, None, None
    if k == "number":
        return number(a), None, None, None
    return _sql_value(T, tpl, reasons, program, scope, a, bindings, layers, table_ctx, call_stack)


def _sql_const_text(T, scope, a):
    k = dl.arg_kind(a)
    if k == "text":
        return a[1:-1]
    if k == "ctx":
        val = dl.ctx_value(_ctx(T, a[1:], scope))
        return val if isinstance(val, str) else None
    return None


def _sql_checked_field_from_scalar(kind, col, sc, layers):
    v, hp, r, e = sc
    val, _hc, wf_r, _ec, _nmh = _sql_col_expr(kind, col, v)
    if hp is None and r is None and e is None:
        return _layer(layers, val, held_col=None, reason=wf_r, eager=None, null_means_held=True)
    val2 = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val) if hp else val
    r2 = ("(CASE WHEN %s THEN %s ELSE %s END)" % (hp, r or "NULL", wf_r)) if hp else _sql_coalesce([r, wf_r])
    return _layer(layers, val2, held_col=None, reason=r2, eager=e, null_means_held=True)


def _sql_numeric_field(T, program, scope, col):
    # Pack declarations apply only to the defining scope. Keep ordinary text comparisons intact.
    if not T.packs:
        return False
    defined = T.program(program, scope)["scope"]
    return any(info["scope"] == defined and col in info.get("sql numeric fields", "").split("|")
               for info in T.packs.values() if "sql numeric fields" in info)


def _sql_col_expr(kind, col, c):
    # quote() drops everything after a text NUL, making distinct rejects look identical.
    shown = (f"(CASE WHEN typeof({c}) = 'text' AND instr({c}, char(0)) > 0 "
             f"THEN 'text hex ' || hex({c}) ELSE quote({c}) END)")
    if kind == "@numeric column":
        # SQLite ranks text and blobs above numbers. Never use that order for measurements.
        valid = f"typeof({c}) IN ('integer','real')"
        reason = (f"CASE WHEN {c} IS NULL THEN {_sql_lit(col + ' is blank')} "
                  f"WHEN NOT {valid} THEN {_sql_lit(col + ' ')} || {shown} || ' is not a number' END")
        return f"(CASE WHEN {valid} THEN {c} END)", None, reason, None, True
    # B35 input gate: only a stored whole number passes; SQL sees what the table stored (an INTEGER column has
    # already turned '01' into 1), so keep typed inputs in an untyped or STRICT ANY table.
    within = "typeof(%s) = 'integer'" % c
    # whole_field requires abs(v) < 2**63. SQLite abs(INT64_MIN) overflows.
    within = f"({within} AND {c} > -9223372036854775808)"
    reason = ("(CASE WHEN %s IS NULL THEN %s WHEN NOT %s THEN %s || %s || ' is not a whole number' END)"
              % (c, _sql_lit("%s is blank" % col), within, _sql_lit(col + " "), shown))
    return "(CASE WHEN %s THEN %s END)" % (within, c), None, reason, None, True


_MIXED_BOOLEAN = object()  # per-row condition no longer available after materializing a list


def _list_boolean(flag):
    return flag if flag in (None, "1") else _MIXED_BOOLEAN


def _sql_boolean(T, word, parts, flags):
    """SQL predicate for a Derpish yes/no result. SQLite stores it as 0/1."""
    if T.words[word]["gives"] == "yes or no":
        return "1"
    if word == "held when":
        return flags[1]
    if word in ("smaller of", "earlier of", "larger of", "later of"):
        left, right = flags
        if left == right:
            return left
        if _MIXED_BOOLEAN in flags:
            return _MIXED_BOOLEAN
        # Python min/max keep the first operand on ties, including True vs 1.
        op = "<=" if word in ("smaller of", "earlier of") else ">="
        return "(CASE WHEN +(%s) COLLATE BINARY %s +(%s) COLLATE BINARY THEN %s ELSE %s END)" % (
            parts[0], op, parts[1], left or "0", right or "0")
    if word == "either":
        left, right = flags[1:]
        if left == right:
            return left
        if _MIXED_BOOLEAN in flags[1:]:
            return _MIXED_BOOLEAN
        return "(CASE WHEN %s THEN %s ELSE %s END)" % (_sql_truthy(parts[0]), left or "0", right or "0")
    return None


def _sql_truthy(expr):
    # Match Python bool(v) in SQLite while referencing expr once: unary + strips column affinity so
    # text/blob never coerce to 0, BINARY keeps whitespace/NUL text distinct from '', and NULL/0/0.0/''/b'' are false.
    return "COALESCE((+(%s)) COLLATE BINARY NOT IN (0, 0.0, '', X''), 0)" % expr


def _sql_apply_scalar(word, tpl, reasons, parts, hpreds, notes, eagers, boolean=None):
    # Exact blank-vs-held semantics (B34 / CK1): plain missing fields remain falsy/comparable values as in Python,
    # while held steps stay NULL through consumers (`either`, `not`, `is`, `is one of`, `both`, `any of`).
    if word == "either":
        cv, tv, ev = parts
        ch, th, eh = hpreds
        cr, tr, er = notes
        ce, te, ee = eagers
        ct = _sql_truthy(cv)
        # Mirror lazy evaluation: only the chosen branch's value, held state, reason, and eager error apply.
        if ch:
            val = "(CASE WHEN %s THEN NULL WHEN %s THEN %s ELSE %s END)" % (ch, ct, tv, ev)
            h_col = "(CASE WHEN %s THEN 1 WHEN %s THEN %s ELSE %s END)" % (
                ch, ct, ("(CASE WHEN %s THEN 1 END)" % th) if th else "NULL",
                ("(CASE WHEN %s THEN 1 END)" % eh) if eh else "NULL")
            r_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                ch, cr or "NULL", ct, tr or "NULL", er or "NULL")) if (cr or tr or er) else None
            e_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                ch, ce or "NULL", ct, te or "NULL", ee or "NULL")) if (ce or te or ee) else None
        else:
            val = fill(tpl[word], parts)
            h_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (
                ct, ("(CASE WHEN %s THEN 1 END)" % th) if th else "NULL",
                ("(CASE WHEN %s THEN 1 END)" % eh) if eh else "NULL")) if (th or eh) else None
            r_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, tr or "NULL", er or "NULL")) if (tr or er) else None
            e_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, te or "NULL", ee or "NULL")) if (te or ee) else None
        return val, h_col, r_col, e_col, False

    if word == "held when":
        cv, vv, nv = parts
        ch, vh, nh = hpreds
        cr, vr, nr = notes
        ce, ve, ne = eagers
        ct = _sql_truthy(cv)
        note_r = ("(CASE WHEN %s THEN %s ELSE %s END)" % (nh, nr or "NULL", nv)) if nh else nv
        v_h = ("(CASE WHEN %s THEN 1 END)" % vh) if vh else "NULL"
        if ch:
            val = "(CASE WHEN %s THEN NULL WHEN %s THEN NULL ELSE %s END)" % (ch, ct, vv)
            h_col = "(CASE WHEN %s THEN 1 WHEN %s THEN 1 ELSE %s END)" % (ch, ct, v_h)
            r_col = "(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (ch, cr or "NULL", ct, note_r, vr or "NULL")
            e_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                ch, ce or "NULL", ct, ne or "NULL", ve or "NULL")) if (ce or ne or ve) else None
        else:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (ct, vv)
            h_col = "(CASE WHEN %s THEN 1 ELSE %s END)" % (ct, v_h)
            r_col = "(CASE WHEN %s THEN %s ELSE %s END)" % (ct, note_r, vr or "NULL")
            e_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, ne or "NULL", ve or "NULL")) if (ne or ve) else None
        return val, h_col, r_col, e_col, False

    if word == "unsure as":
        _kv, nv = parts
        kr, nr = notes
        ke, ne = eagers
        r_col = _sql_coalesce([kr, nr, nv])
        e_col = _sql_coalesce([ke, ne])
        return "NULL", "1", r_col, e_col, False

    if word == "not":
        v, hp, r, e = parts[0], hpreds[0], notes[0], eagers[0]
        vt = _sql_truthy(v)
        val = "(CASE WHEN %s THEN NULL WHEN %s THEN 0 ELSE 1 END)" % (hp, vt) if hp else fill(tpl[word], parts)
        return val, None, r, e, (hp is not None)

    if word == "is":
        hp = _sql_any_pred(hpreds)
        r = _sql_coalesce(notes)
        e = _sql_coalesce(eagers)
        val = fill(tpl[word], parts)
        if hp:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
        return val, None, r, e, (hp is not None)

    if word == "is one of":
        hp, r, e = hpreds[0], notes[0], eagers[0]
        val = fill(tpl[word], parts)
        if hp:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
        return val, None, r, e, (hp is not None)

    if word == "both":
        av, bv = parts
        ah, bh = hpreds
        ar, br = notes
        ae, be = eagers
        at = _sql_truthy(av)
        bt = _sql_truthy(bv)
        any_e = _sql_coalesce([ae, be])
        af = ("(NOT %s AND (CASE WHEN %s THEN 0 ELSE 1 END))" % (ah, at)) if ah else ("(CASE WHEN %s THEN 0 ELSE 1 END)" % at)
        bf = ("(NOT %s AND (CASE WHEN %s THEN 0 ELSE 1 END))" % (bh, bt)) if bh else ("(CASE WHEN %s THEN 0 ELSE 1 END)" % bt)
        any_h = _sql_any_pred([ah, bh])
        any_r = _sql_coalesce([ar, br])
        if ar and br and ar != br:
            # Bind each input once, even in a chain of validation steps.
            any_r = _group_reasons("issues.note", f"(SELECT {ar} AS note UNION ALL SELECT {br})",
                                   "issues", "issues.note IS NOT NULL")
        if any_e:
            val = "(CASE WHEN %s IS NOT NULL THEN NULL WHEN %s OR %s THEN 0 WHEN %s THEN NULL ELSE 1 END)" % (
                any_e, af, bf, any_h or "0")
            r_col = "(CASE WHEN %s IS NOT NULL THEN %s WHEN %s OR %s THEN NULL ELSE %s END)" % (
                any_e, any_e, af, bf, any_r or "NULL")
            return val, None, r_col, any_e, True
        if any_h:
            val = "(CASE WHEN %s OR %s THEN 0 WHEN %s THEN NULL ELSE 1 END)" % (af, bf, any_h)
            r_col = ("(CASE WHEN %s OR %s THEN NULL ELSE %s END)" % (af, bf, any_r)) if any_r else None
            return val, None, r_col, None, True
        val = "(CASE WHEN %s OR %s THEN 0 ELSE 1 END)" % (af, bf)
        return val, None, None, None, False

    if word == "any of":
        av, bv = parts
        ah, bh = hpreds
        ar, br = notes
        ae, be = eagers
        at_v = _sql_truthy(av)
        bt_v = _sql_truthy(bv)
        any_e = _sql_coalesce([ae, be])
        at = ("(NOT %s AND (CASE WHEN %s THEN 1 ELSE 0 END))" % (ah, at_v)) if ah else ("(CASE WHEN %s THEN 1 ELSE 0 END)" % at_v)
        bt = ("(NOT %s AND (CASE WHEN %s THEN 1 ELSE 0 END))" % (bh, bt_v)) if bh else ("(CASE WHEN %s THEN 1 ELSE 0 END)" % bt_v)
        any_h = _sql_any_pred([ah, bh])
        any_r = _sql_coalesce([ar, br])
        if any_e:
            val = "(CASE WHEN %s IS NOT NULL THEN NULL WHEN %s OR %s THEN 1 WHEN %s THEN NULL ELSE 0 END)" % (
                any_e, at, bt, any_h or "0")
            r_col = "(CASE WHEN %s IS NOT NULL THEN %s WHEN %s OR %s THEN NULL ELSE %s END)" % (
                any_e, any_e, at, bt, any_r or "NULL")
            return val, None, r_col, any_e, True
        if any_h:
            val = "(CASE WHEN %s OR %s THEN 1 WHEN %s THEN NULL ELSE 0 END)" % (at, bt, any_h)
            r_col = ("(CASE WHEN %s OR %s THEN NULL ELSE %s END)" % (at, bt, any_r)) if any_r else None
            return val, None, r_col, None, True
        val = "(CASE WHEN %s OR %s THEN 1 ELSE 0 END)" % (at, bt)
        return val, None, None, None, False

    if word == "day of month":
        mv, nv = parts
        valid_m, y_int, m_int, last_day = _sql_month_parse(mv)
        tn = "trim(%s, ' ' || char(9) || char(10) || char(13))" % nv
        tn_digits = "(CASE WHEN substr(%s, 1, 1) IN ('+', '-') THEN substr(%s, 2) ELSE %s END)" % (tn, tn, tn)
        is_num_text = "(typeof(%s) = 'text' AND instr(%s, char(0)) = 0 AND length(%s) > 0 AND %s NOT GLOB '*[^0-9]*')" % (
            nv, nv, tn_digits, tn_digits
        )
        n_parseable = "(typeof(%s) = 'integer' OR (typeof(%s) = 'real' AND %s > -9e999 AND %s < 9e999) OR %s)" % (
            nv, nv, nv, nv, is_num_text
        )
        n_int = "(CASE WHEN typeof(%s) = 'text' THEN CAST(%s AS INTEGER) ELSE CAST(%s AS INTEGER) END)" % (nv, tn, nv)
        valid_n = "(%s AND %s >= 1)" % (n_parseable, n_int)
        val = (
            "(CASE WHEN %s AND %s AND %s <= %s "
            "THEN printf('%%04d-%%02d-%%02d', %s, %s, %s) END)"
        ) % (valid_m, valid_n, n_int, last_day, y_int, m_int, n_int)
        bad = _sql_any_pred(hpreds + ["NOT (%s AND %s)" % (valid_m, valid_n)])
        h_col = "(CASE WHEN %s THEN 1 END)" % bad
        own_reason = (
            "(CASE WHEN %s IS NULL THEN 'no month supplied' "
            "WHEN %s IS NULL THEN 'no day number supplied' "
            "WHEN NOT (%s AND %s) THEN 'no day ' || %s || ' of ' || %s "
            "WHEN NOT (%s) THEN 'day ' || %s || ' of a month is not a day' END)"
        ) % (mv, nv, valid_m, n_parseable, _sql_quote_safe(nv), _sql_quote_safe(mv), valid_n, n_int)
        r_col = _sql_coalesce(notes + [own_reason])
        e_col = _sql_coalesce(eagers)
        val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (bad, val)
        return val, h_col, r_col, e_col, False

    if word == "month of":
        dv, hp, r, e = parts[0], hpreds[0], notes[0], eagers[0]
        valid_d = _sql_valid_iso_day(dv)
        val = "(CASE WHEN %s THEN SUBSTR(%s, 1, 7) END)" % (valid_d, dv)
        if hp:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
        own_reason = (
            "(CASE WHEN %s IS NULL THEN 'no day to take the month of' "
            "WHEN NOT (%s) THEN %s || ' is not a day' END)"
        ) % (dv, valid_d, _sql_quote_safe(dv))
        if hp:
            own_reason = "(CASE WHEN NOT (%s) THEN %s END)" % (hp, own_reason)
        r_col = _sql_coalesce([r, own_reason])
        return val, None, r_col, e, True

    if word == "is empty":
        # Held values travel (matching rows/lowering.csv C53), plain NULL is empty, and non-text values hold.
        v, hp, r, e = parts[0], hpreds[0], notes[0], eagers[0]
        val = fill(tpl[word], parts)
        if hp:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
        bad_type = "(%s IS NOT NULL AND typeof(%s) <> 'text')" % (v, v)
        if hp:
            bad_type = "(NOT %s AND %s)" % (hp, bad_type)
        type_reason = "(CASE WHEN %s THEN quote(%s) || ' is not text' END)" % (bad_type, v)
        r_col = _sql_coalesce([r, type_reason])
        return val, None, r_col, e, True

    if word in ("is whole number", "always"):
        # Ordinary holds fail the type test, but eager errors must survive it.
        val = fill(tpl[word], parts)
        if word == "is whole number" and boolean:
            if boolean is _MIXED_BOOLEAN:
                raise NoSQL("is whole number needs per-item types for mixed boolean lists")
            val = "0" if boolean == "1" else "(NOT %s AND %s)" % (boolean, val)
        e_col = _sql_coalesce(eagers)
        if e_col:
            val = "(CASE WHEN %s IS NULL THEN %s END)" % (e_col, val)
            return val, None, e_col, e_col, True
        return val, None, None, None, False

    if word in _SQL_ORDER_CMP_OPS:
        op = _SQL_ORDER_CMP_OPS[word]
        a, b = parts
        val = "((%s) %s (%s))" % (_sql_unicode_key(a), op, _sql_unicode_key(b))
        r_col = _sql_coalesce(notes)
        e_col = _sql_coalesce(eagers)
        return val, None, r_col, e_col, True

    if word in _SQL_ORDER_PICK_OPS:
        op = _SQL_ORDER_PICK_OPS[word]
        a, b = parts
        if _SQL_SIMPLE_REF_RE.match(a) and _SQL_SIMPLE_REF_RE.match(b):
            val = "(CASE WHEN (%s) IS NULL OR (%s) IS NULL THEN NULL WHEN (%s) %s (%s) THEN (%s) ELSE (%s) END)" % (
                a, b, _sql_unicode_key(a), op, _sql_unicode_key(b), a, b,
            )
        else:
            val = (
                "(WITH _derpish_pk(_a, _b) AS (SELECT (%s), (%s)) "
                "SELECT CASE WHEN _a IS NULL OR _b IS NULL THEN NULL "
                "WHEN (%s) %s (%s) THEN _a ELSE _b END FROM _derpish_pk)"
                % (a, b, _sql_unicode_key("_a"), op, _sql_unicode_key("_b"))
            )
        r_col = _sql_coalesce(notes)
        e_col = _sql_coalesce(eagers)
        return val, None, r_col, e_col, True

    if word in _SQL_HELD2_WORDS or word in _SQL_HELD1_DATE_WORDS:
        val = fill(tpl[word], parts)
        r_col = _sql_coalesce(notes)
        e_col = _sql_coalesce(eagers)
        # Zero extra h column: all these words yield SQL NULL iff held (or overflow / div-by-zero).
        return val, None, r_col, e_col, True

    # Default (`read date`, `day before`, `ending of`, etc.)
    val = fill(tpl[word], parts)
    causes_r = [note for note in notes if note]
    causes_e = [egr for egr in eagers if egr]
    if word in reasons:
        # The last slot is the computed value. Reuse its calendar check.
        r_expr = fill(reasons[word], parts + [val])
        causes_r.append(r_expr)
        if word in ("ending of", "read cents"):
            if word == "ending of":
                val = "(CASE WHEN %s IS NULL THEN %s END)" % (r_expr, val)
            causes_e.append(r_expr)
        elif word == "read date" and parts[1] != "'iso'":
            # ISO parsing returns a normal hold. A decisive boolean can resolve it.
            causes_e.append("(CASE WHEN %s IS NOT 'iso' THEN %s END)" % (parts[1], r_expr))
    r_col = _sql_coalesce(causes_r)
    e_col = _sql_coalesce(causes_e)
    hp = _sql_any_pred(hpreds)
    if hp:
        val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
    return val, None, r_col, e_col, (word in reasons or hp is not None)


def _row_argument_error(item):
    """Collect eager errors from evaluated fields in either SQL compiler."""
    if isinstance(item, _TRowRef):
        return None
    if isinstance(item, _TScalar):
        return item.eager
    if isinstance(item, _RowDateRange):
        return _sql_coalesce([item.start[3], item.end[3]])
    if isinstance(item, (_RowDateGroups, _RowMonthMap)):
        return _row_argument_error(item.date_range)
    if isinstance(item, _RowFirstLastMonth):
        return _sql_coalesce([_row_argument_error(item.date_range), item.amount[3]])
    if not isinstance(item, (_SqlRow, _SqlJsonMixed, _TRowVal, _TJsonMixed)):
        return item[3]
    if item.cond is not None:
        if isinstance(item.cond, _TScalar):
            value, held, error = item.cond.val, item.cond.held, item.cond.eager
        else:
            value, held, _, error = item.cond
        yes = _row_argument_error(item.if_true)
        no = _row_argument_error(item.if_false)
        if yes or no:
            branch = "(CASE WHEN %s THEN %s ELSE %s END)" % (
                _sql_truthy(value), yes or "NULL", no or "NULL")
            if held:
                branch = "(CASE WHEN NOT %s THEN %s END)" % (held, branch)
            error = _sql_coalesce([error, branch])
    else:
        errors = [_row_argument_error(item.base)] if item.base is not None else []
        errors.extend(_row_argument_error(v) for v in (item.fields or item.overrides or {}).values())
        error = _sql_coalesce(errors)
    if error and item.held:
        error = "(CASE WHEN NOT %s THEN %s END)" % (item.held, error)
    return _sql_coalesce([item.eager, error])


def _updated_row(base, col, val):
    """A replacement cannot undo evaluation of the previous value."""
    make = type(base)
    if base.kind not in ("new", "overlay"):
        return make("overlay", base=base, overrides={col: val})
    fields = dict(base.fields if base.kind == "new" else base.overrides)
    eager = base.eager
    if col in fields:
        eager = _sql_coalesce([eager, _row_argument_error(fields[col])])
    fields[col] = val
    if base.kind == "new":
        return make("new", fields=fields, reason=eager, eager=eager)
    return make("overlay", base=base.base, overrides=fields, reason=eager, eager=eager)


def _projection_row(row, col):
    """Keep failures from unread siblings, leaving ordinary holds local."""
    fields = row.fields if row.kind == "new" else row.overrides
    errors = [_row_argument_error(v) for k, v in fields.items() if k != col]
    if row.kind == "overlay" and col in fields:
        errors.insert(0, _row_argument_error(row.base))
    error = _sql_coalesce(errors)
    return row.with_hold(None, error, error) if error else row


def _sql_step(T, tpl, reasons, program, scope, p, s, bindings, layers, table_ctx=None, call_stack=()):
    slots, _ = T.slots(s["word"], scope)
    args = s["args"].split("|") if s["args"] else []
    word = s["word"]
    if T.word(word, scope)[0] == "program":
        q = T.program(word, scope)
        qtakes = q["takes"].split("|")
        if len(qtakes) != len(args):
            raise NoSQL("%s calls %s with shape not supported in SQL" % (program, word))
        if word in call_stack:
            raise NoSQL("%s calls itself; Derpish programs don't" % word)
        call_vals = [
            _sql_eval_arg(T, tpl, reasons, program, scope, p, a, "thing", bindings, layers, table_ctx, call_stack)
            for a in args
        ]
        if "|" in q["gives"]:
            return _SqlRow("new", fields={
                g: _sql_value(T, tpl, reasons, word, scope, g, dict(zip(qtakes, call_vals)),
                              layers, table_ctx, call_stack + (word,))
                for g in q["gives"].split("|")})
        return _sql_value(
            T, tpl, reasons, word, scope, q["gives"], dict(zip(qtakes, call_vals)), layers, table_ctx,
            call_stack + (word,),
        )
    if word == "always" and len(args) == 1 and isinstance(bindings.get(args[0]), _SqlRow):
        row = bindings[args[0]]
        error = _row_argument_error(row)
        if error is None:
            return _StaticBool("1"), None, None, None
        out = _layer(layers, "(CASE WHEN %s IS NULL THEN 1 END)" % error,
                     reason=error, eager=error, null_means_held=True)
        if layers is not None:
            layers.bool_flags[out[0]] = "1"
        return out
    if word == "keys of" and table_ctx is not None and len(args) == 1:
        target = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack)
        if isinstance(target, _SqlRow):
            return _SqlRowKeys(target)
        raise NoSQL("the word 'keys of' has no SQL yet (step %r of %s)" % (s["name"], program))
    if word == "new row" and len(args) == 2:
        col = _sql_const_text(T, scope, args[0])
        if col is None:
            raise NoSQL("new row requires a constant field name in SQL (step %r of %s)" % (s["name"], program))
        val = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[1], "thing", bindings, layers, table_ctx, call_stack)
        if isinstance(val, _SqlRowKeys):
            raise NoSQL("the word 'keys of' has no SQL yet (step %r of %s)" % (s["name"], program))
        return _SqlRow("new", fields={col: val})
    if word == "with" and len(args) == 3:
        base = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack)
        if not isinstance(base, _SqlRow):
            raise NoSQL("with expects a row in SQL (step %r of %s)" % (s["name"], program))
        if base.held is not None:
            raise NoSQL("with cannot modify a potentially held row in SQL (step %r of %s)" % (s["name"], program))
        col = _sql_const_text(T, scope, args[1])
        if col is None:
            raise NoSQL("with requires a constant field name in SQL (step %r of %s)" % (s["name"], program))
        val = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[2], "thing", bindings, layers, table_ctx, call_stack)
        if isinstance(val, _SqlRowKeys):
            raise NoSQL("the word 'keys of' has no SQL yet (step %r of %s)" % (s["name"], program))
        return _updated_row(base, col, val)
    if word == "days from" and len(args) == 2:
        a_t = _row_as_scalar(_sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack), layers, program, word)
        b_t = _row_as_scalar(_sql_eval_arg(T, tpl, reasons, program, scope, p, args[1], "thing", bindings, layers, table_ctx, call_stack), layers, program, word)
        return _RowDateRange(a_t, b_t)
    if word == "count" and len(args) == 1:
        seq_t = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack)
        if isinstance(seq_t, _RowDateRange):
            (av, ah, ar, ae), (bv, bh, br, be) = seq_t.start, seq_t.end
            bad = _sql_any_pred([ah, bh, "(%s IS NULL)" % av, "(%s IS NULL)" % bv])
            r_col = _sql_coalesce([
                ar, br,
                "(CASE WHEN %s IS NULL OR %s IS NULL THEN 'nothing on one side of days from' END)" % (av, bv),
            ])
            e_col = _sql_coalesce([ae, be])
            val = (
                "(CASE WHEN %s THEN NULL "
                "WHEN (+(%s) COLLATE BINARY) > (+(%s) COLLATE BINARY) THEN 0 "
                "ELSE CAST(julianday(%s) - julianday(%s) AS INTEGER) + 1 END)"
                % (bad, av, bv, bv, av)
            )
            return _layer(layers, val, held_col=None, reason=r_col, eager=e_col, null_means_held=True)
        raise NoSQL("the word 'count' has no SQL yet (step %r of %s)" % (s["name"], program))
    if word == "group" and len(args) == 2:
        seq_t = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack)
        if isinstance(seq_t, _RowDateRange) and args[1] == "month of":
            return _RowDateGroups(seq_t)
        raise NoSQL("the word 'group' has no row-level SQL yet (step %r of %s)" % (s["name"], program))
    if word == "count each" and len(args) == 1:
        grp_t = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack)
        if isinstance(grp_t, _RowDateGroups):
            return _RowMonthMap(grp_t.date_range)
        raise NoSQL("the word 'count each' has no row-level SQL yet (step %r of %s)" % (s["name"], program))
    if word in ("first group", "last group") and len(args) == 2:
        mm_t = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack)
        amt_t = _row_as_scalar(_sql_eval_arg(T, tpl, reasons, program, scope, p, args[1], "thing", bindings, layers, table_ctx, call_stack), layers, program, word)
        if isinstance(mm_t, _RowMonthMap):
            return _RowFirstLastMonth(mm_t.date_range, amt_t, "first" if word == "first group" else "last")
        raise NoSQL("the word %r has no row-level SQL yet (step %r of %s)" % (word, s["name"], program))
    if word not in tpl:
        raise NoSQL("the word %r has no SQL yet (step %r of %s)" % (word, s["name"], program))
    if tpl[word] in ("@column", "@whole column"):
        if dl.arg_kind(args[1]) not in ("text", "ctx"):
            raise NoSQL("%s takes a field with a non-constant name" % program)
        target = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack)
        if not isinstance(target, _SqlRow):
            raise NoSQL("%s takes a field of something other than a row" % program)
        col = args[1][1:-1] if dl.arg_kind(args[1]) == "text" else str(dl.ctx_value(_ctx(T, args[1][1:], scope)))
        got = _row_get_field(target, col, tpl, reasons, layers, table_ctx, program)
        kind = tpl[word]
        if kind == "@column":
            if not _sql_numeric_field(T, program, scope, col):
                return got
            kind = "@numeric column"
        got_sc = _row_as_scalar(got, layers, program, word)
        return _sql_checked_field_from_scalar(kind, col, got_sc, layers)
    if tpl[word].startswith("@"):
        raise NoSQL("the word %r has no SQL yet (step %r of %s)" % (word, s["name"], program))

    if word == "either" and len(args) == 3:
        cond_raw = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack)
        cond_sc = _row_as_scalar(cond_raw, layers, program, word)
        st = _static_bool_of(cond_sc)
        if st is True:
            return _sql_eval_arg(T, tpl, reasons, program, scope, p, args[1], "thing", bindings, layers, table_ctx, call_stack)
        if st is False:
            return _sql_eval_arg(T, tpl, reasons, program, scope, p, args[2], "thing", bindings, layers, table_ctx, call_stack)
        t_val = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[1], "thing", bindings, layers, table_ctx, call_stack)
        f_val = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[2], "thing", bindings, layers, table_ctx, call_stack)
        if isinstance(t_val, _SqlRowKeys) or isinstance(f_val, _SqlRowKeys):
            raise NoSQL("the word 'keys of' has no SQL yet (step %r of %s)" % (s["name"], program))
        if isinstance(t_val, _SqlRow) and isinstance(f_val, _SqlRow):
            return _SqlRow("either", cond=cond_sc, if_true=t_val, if_false=f_val)
        if isinstance(t_val, (_SqlRow, _SqlJsonMixed)) or isinstance(f_val, (_SqlRow, _SqlJsonMixed)):
            return _SqlJsonMixed(cond_sc, t_val, f_val)
        val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
            "either", tpl, reasons, [cond_sc[0], t_val[0], f_val[0]],
            [cond_sc[1], t_val[1], f_val[1]], [cond_sc[2], t_val[2], f_val[2]], [cond_sc[3], t_val[3], f_val[3]],
        )
        out = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh)
        bf = _sql_bool_either(cond_sc[0], _row_bool_flag(layers, t_val[0]), _row_bool_flag(layers, f_val[0]))
        if bf and layers is not None:
            layers.bool_flags[out[0]] = bf
        return out

    if word == "held when" and len(args) == 3:
        cond_raw = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack)
        cond_sc = _row_as_scalar(cond_raw, layers, program, word)
        st = _static_bool_of(cond_sc)
        if st is False:
            return _sql_eval_arg(T, tpl, reasons, program, scope, p, args[1], "thing", bindings, layers, table_ctx, call_stack)
        if st is True:
            note_raw = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[2], "thing", bindings, layers, table_ctx, call_stack)
            nv, nh, nr, ne = _row_as_scalar(note_raw, layers, program, word)
            r_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (nh, nr or "NULL", nv)) if nh else nv
            return _layer(layers, "NULL", held_col="1", reason=r_col, eager=ne, null_means_held=False)
        v_val = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[1], "thing", bindings, layers, table_ctx, call_stack)
        n_raw = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[2], "thing", bindings, layers, table_ctx, call_stack)
        if isinstance(v_val, _SqlRowKeys) or isinstance(n_raw, _SqlRowKeys):
            raise NoSQL("the word 'keys of' has no SQL yet (step %r of %s)" % (s["name"], program))
        n_sc = _row_as_scalar(n_raw, layers, program, word)
        if isinstance(v_val, (_SqlRow, _SqlJsonMixed)):
            cv, ch, cr, ce = cond_sc
            nv, nh, nr, ne = n_sc
            ct = _sql_truthy(cv)
            note_r = ("(CASE WHEN %s THEN %s ELSE %s END)" % (nh, nr or "NULL", nv)) if nh else nv
            if ch:
                h_col = "(CASE WHEN %s THEN 1 WHEN %s THEN 1 END)" % (ch, ct)
                r_col = "(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (ch, cr or "NULL", ct, note_r)
                e_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (ch, ce or "NULL", ct, ne or "NULL")) if (ce or ne) else None
            else:
                h_col = "(CASE WHEN %s THEN 1 END)" % ct
                r_col = "(CASE WHEN %s THEN %s END)" % (ct, note_r)
                e_col = ("(CASE WHEN %s THEN %s END)" % (ct, ne or "NULL")) if ne else None
            _, hp_ref, r_ref, e_ref = _layer(layers, "NULL", held_col=h_col, reason=r_col, eager=e_col, null_means_held=False)
            return v_val.with_hold(hp_ref, r_ref, e_ref)
        val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
            "held when", tpl, reasons, [cond_sc[0], v_val[0], n_sc[0]],
            [cond_sc[1], v_val[1], n_sc[1]], [cond_sc[2], v_val[2], n_sc[2]], [cond_sc[3], v_val[3], n_sc[3]],
        )
        out = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh)
        bf = _row_bool_flag(layers, v_val[0])
        if bf and layers is not None:
            layers.bool_flags[out[0]] = bf
        return out

    if word == "unsure as" and args and dl.arg_kind(args[0]) == "text":
        kind_val = args[0][1:-1]
        if kind_val not in dl.unsure_kinds():
            raise ValueError("%r is not a kind of unsure (rows/unsure.csv: %s)" % (kind_val, ", ".join(dl.unsure_kinds())))

    evaled = []
    for a, sl in zip(args, slots):
        if sl == "program":
            raise NoSQL("%s hands a program to %r; SQL here has no lists" % (program, word))
        evaled.append(_sql_eval_arg(T, tpl, reasons, program, scope, p, a, sl, bindings, layers, table_ctx, call_stack))

    if word == "is one of" and len(evaled) == 2 and isinstance(evaled[1], _SqlRowKeys) and table_ctx is not None:
        needle_sc = _row_as_scalar(evaled[0], layers, program, word)
        needle_const = _sql_const_text(T, scope, args[0])
        out = _row_has_key(evaled[1].row, needle_const, needle_sc, tpl, reasons, layers, table_ctx, program)
        if layers is not None and not isinstance(out[0], _StaticBool):
            layers.bool_flags[out[0]] = "1"
        return out

    scs = [_row_as_scalar(ev, layers, program, word) for ev in evaled]
    if word == "not":
        st = _static_bool_of(scs[0])
        if st is not None:
            return _StaticBool("0" if st else "1"), None, None, None
    elif word == "both":
        sa, sb = _static_bool_of(scs[0]), _static_bool_of(scs[1])
        if sa is not None and sb is not None:
            return _StaticBool("1" if (sa and sb) else "0"), None, None, None
        if sa is False and scs[1][3] is None:
            return _StaticBool("0"), None, None, None
        if sb is False and scs[0][3] is None:
            return _StaticBool("0"), None, None, None
    elif word == "any of":
        sa, sb = _static_bool_of(scs[0]), _static_bool_of(scs[1])
        if sa is not None and sb is not None:
            return _StaticBool("1" if (sa or sb) else "0"), None, None, None
        if sa is True and scs[1][3] is None:
            return _StaticBool("1"), None, None, None
        if sb is True and scs[0][3] is None:
            return _StaticBool("1"), None, None, None

    parts = [x[0] for x in scs]
    hpreds = [x[1] for x in scs]
    notes = [x[2] for x in scs]
    eagers = [x[3] for x in scs]
    flags = [_row_bool_flag(layers, x[0]) for x in scs]
    val, h_col, r_col, e_col, nmh = _sql_apply_scalar(word, tpl, reasons, parts, hpreds, notes, eagers, flags[0] if flags else None)
    out = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh)
    bf = _sql_boolean(T, word, parts, flags)
    if bf and layers is not None:
        layers.bool_flags[out[0]] = bf
    return out


_TABLE_LIST_WORDS = {
    "count", "count where", "count different", "any where", "every where",
    "each", "keep", "without repeats", "in order of",
    "first of", "last of", "smallest of", "largest of", "not in", "add up",
    "group", "each pile", "count each", "add up each", "divide each",
    "first group", "last group", "total of",
}


def _uses_list_word(T, program, scope, seen=None):
    seen = set() if seen is None else seen
    p = T.program(program, scope)
    if p is None:
        return False
    key = (p["program"], p["scope"])
    if key in seen:
        return False
    seen.add(key)
    for st in T.steps.get(key, []):
        w = st["word"]
        if w in _TABLE_LIST_WORDS:
            return True
        if T.word(w, scope)[0] == "program" and _uses_list_word(T, w, scope, seen):
            return True
    return False


class _TScalar:
    def __init__(self, val, held=None, reason=None, eager=None, boolean=None):
        self.val, self.held, self.reason, self.eager = val, held, reason, eager
        self.boolean = "1" if isinstance(val, _StaticBool) else boolean


class _TJsonMixed:
    """Runtime `either` (optionally wrapped in `held when`) mixing a row arm and a scalar arm in `_TableSQL`."""
    def __init__(self, cond, if_true, if_false, *, held=None, reason=None, eager=None):
        self.cond = cond
        self.if_true = if_true
        self.if_false = if_false
        self.held = held
        self.reason = reason
        self.eager = eager

    def with_hold(self, held, reason, eager):
        return _TJsonMixed(
            self.cond, self.if_true, self.if_false,
            held=_sql_any_pred([held, self.held]),
            reason=_sql_coalesce([reason, self.reason]),
            eager=_sql_coalesce([eager, self.eager]),
        )


class _TSelectedRow:
    """Single selected row from `first of`/`last of` on a row relation (0 or 1 rows in `cte`)."""
    def __init__(self, cte, held=None, reason=None, eager=None):
        self.cte, self.held, self.reason, self.eager = cte, held, reason, eager




class _TRel:
    def __init__(self, kind, cte, alias=None, where=None, held=None, reason=None, eager=None, boolean=None):
        self.boolean = boolean
        self.kind, self.cte, self.alias, self.where = kind, cte, alias, where
        self.held, self.reason, self.eager = held, reason, eager


class _TRowRef:
    def __init__(self, alias):
        self.alias = alias


class _TRowVal:
    """Compile-time representation of a constructed/conditional row inside `_TableSQL`."""
    def __init__(self, kind, *, row_ref=None, fields=None, base=None, overrides=None,
                 cond=None, if_true=None, if_false=None, held=None, reason=None, eager=None):
        self.kind = kind
        self.row_ref = row_ref
        self.fields = fields
        self.base = base
        self.overrides = overrides
        self.cond = cond
        self.if_true = if_true
        self.if_false = if_false
        self.held = held
        self.reason = reason
        self.eager = eager

    def with_hold(self, held, reason, eager):
        return _TRowVal(
            self.kind, row_ref=self.row_ref, fields=self.fields, base=self.base,
            overrides=self.overrides, cond=self.cond, if_true=self.if_true, if_false=self.if_false,
            held=_sql_any_pred([held, self.held]),
            reason=_sql_coalesce([reason, self.reason]),
            eager=_sql_coalesce([eager, self.eager]),
        )


def _as_trow(x):
    if isinstance(x, _TRowVal):
        return x
    if isinstance(x, _TRowRef):
        return _TRowVal("source", row_ref=x)
    return None


def _tstatic_bool(sc):
    if isinstance(sc, _TScalar) and isinstance(sc.val, _StaticBool) and sc.held is None and sc.reason is None and sc.eager is None:
        return sc.val == "1"
    return None


class _TRowKeys:
    def __init__(self, row_ref):
        self.row_ref = row_ref


class _TGroups:
    def __init__(self, groups_cte, rows_cte, row_kind, held=None, reason=None, eager=None,
                 key_boolean=None, item_boolean=None):
        self.key_boolean, self.item_boolean = key_boolean, item_boolean
        self.groups_cte = groups_cte
        self.rows_cte = rows_cte
        self.row_kind = row_kind
        self.held, self.reason, self.eager = held, reason, eager


class _TGroupResult:
    def __init__(self, s_cte, scalar, source_cte=None, held=None, reason=None, eager=None, counted_cols=None):
        self.s_cte = s_cte
        self.source_cte = source_cte
        self.scalar = scalar
        self.held, self.reason, self.eager = held, reason, eager
        self.counted_cols = counted_cols


_GID_COLS = ('"derpish gid"', '"derpish gk_v"', '"derpish gk_h"', '"derpish gk_r"', '"derpish gk_e"')


class _TableSQL:
    """Compile a table-level (list-taking, scalar/list/group-returning) Derpish program into one SQLite SELECT."""

    def __init__(self, T, scope, table, order_col=None, schema=None, table_cols=None):
        self.T = T
        self.scope = scope
        self.table = table
        self.order_col = order_col
        self.schema = schema
        self.table_cols = tuple(table_cols) if table_cols is not None else None
        self.tpl = templates(T, "sql")
        self.reasons = templates(T, "sql reason")
        self.prefix = "derpish t" if not table.lower().startswith("derpish t") else "_derpish t"
        self.base_cte = self.prefix + "0"
        self.inputs = {}
        self.ctes = []
        self.depth = 0
        self.gid = False
        self.alias_seq = 0
        self.frame_seq = 0
        self.memo = {}
        # Cumulative 1-row (or 1-row-per-group inside `each pile`) scalar state CTE chain.
        self.s_cte = None
        self.s_seq = 0
        # Optional row-layer stack for depth==1 `each`/`keep`/`in order of`/`group` bodies.
        self.row_layers = None

    def next_cte(self):
        return self.prefix + str(len(self.ctes) + 1)

    def next_alias(self):
        self.alias_seq += 1
        return "r%d" % self.alias_seq

    def col_ref(self, row_ref, col_name):
        alias = self.inputs.setdefault(col_name, _STEP % ("i", len(self.inputs)))
        return "%s.%s" % (row_ref.alias, _q(alias))

    def _truthy(self, sc):
        # Match Python bool(v) including non-empty text (under BINARY) and non-empty blobs.
        t = "(%s = 1)" % _sql_truthy(sc.val)
        return ("(NOT %s AND %s)" % (sc.held, t)) if sc.held else t

    def _add_cte(self, body):
        name = self.next_cte()
        self.ctes.append((name, body))
        return name

    def _bind_scalar(self, val, held_col, reason, eager, null_means_held):
        if self.depth == 1 and self.row_layers is not None:
            # Layer depth-1 per-row steps into sequential CTE columns (just like row-level _layer).
            layers, alias = self.row_layers
            i = len(layers)
            layers.append((val, held_col, reason, eager, null_means_held))
            v_ref = "%s.%s" % (alias, _q("derpish lv%d" % i))
            if held_col is not None:
                hp = "(%s.%s IS NOT NULL)" % (alias, _q("derpish lh%d" % i))
            elif null_means_held:
                hp = "(%s IS NULL)" % v_ref
            else:
                hp = None
            r_ref = ("%s.%s" % (alias, _q("derpish lr%d" % i))) if reason is not None else None
            e_ref = ("%s.%s" % (alias, _q("derpish le%d" % i))) if eager is not None else None
            return _TScalar(v_ref, hp, r_ref, e_ref)
        if self.depth > 0:
            if held_col is not None:
                hp = "(%s IS NOT NULL)" % held_col
            elif null_means_held:
                hp = "(%s IS NULL)" % val
            else:
                hp = None
            return _TScalar(val, hp, reason, eager)
        # Depth 0: append one step to the 1-row scalar-state CTE chain so every prior scalar step is a plain column
        # on `s` (zero nested scalar subqueries between scalar steps).
        idx = self.s_seq
        self.s_seq += 1
        vc, hc, rc, ec = _q("sv%d" % idx), _q("sh%d" % idx), _q("sr%d" % idx), _q("se%d" % idx)
        has_h = held_col is not None or null_means_held
        prev_from = ("FROM %s AS s" % _q(self.s_cte)) if self.s_cte else ""
        prev_star = "s.*, " if self.s_cte else ""
        if held_col is not None:
            inner = "SELECT %s%s AS _v, %s AS _h" % (prev_star, val, held_col)
            outer_cols = ["(CASE WHEN _h IS NOT NULL THEN NULL ELSE _v END) AS %s" % vc, "_h AS %s" % hc]
        elif null_means_held:
            inner = "SELECT %s%s AS _v" % (prev_star, val)
            outer_cols = ["_v AS %s" % vc, "(CASE WHEN _v IS NULL THEN 1 END) AS %s" % hc]
        else:
            inner = "SELECT %s%s AS _v" % (prev_star, val)
            outer_cols = ["_v AS %s" % vc]
        if reason is not None:
            inner += ", %s AS _r" % reason
            outer_cols.append("_r AS %s" % rc)
        if eager is not None:
            inner += ", %s AS _e" % eager
            outer_cols.append("_e AS %s" % ec)
        prev_keep = ""
        if self.s_cte:
            prev_cols = list(_GID_COLS) if self.gid else []
            for j in range(idx):
                prev_cols.append(_q("sv%d" % j))
                if j in self._s_has_h:
                    prev_cols.append(_q("sh%d" % j))
                if j in self._s_has_r:
                    prev_cols.append(_q("sr%d" % j))
                if j in self._s_has_e:
                    prev_cols.append(_q("se%d" % j))
            if prev_cols:
                prev_keep = ", ".join(prev_cols) + ", "
        if not hasattr(self, "_s_has_h"):
            self._s_has_h, self._s_has_r, self._s_has_e = set(), set(), set()
        if has_h:
            self._s_has_h.add(idx)
        if reason is not None:
            self._s_has_r.add(idx)
        if eager is not None:
            self._s_has_e.add(idx)
        body = "SELECT %s%s FROM (%s %s)" % (prev_keep, ", ".join(outer_cols), inner, prev_from)
        self.s_cte = self._add_cte(body)
        return _TScalar(
            "s." + vc,
            ("(s.%s IS NOT NULL)" % hc) if has_h else None,
            ("s." + rc) if reason is not None else None,
            ("s." + ec) if eager is not None else None,
        )

    def _s_join(self, alias, *exprs):
        if self.s_cte and any(e and "s." in e for e in exprs):
            if self.gid:
                return ' JOIN %s AS s ON %s."derpish gid" = s."derpish gid"' % (_q(self.s_cte), alias)
            return " CROSS JOIN %s AS s" % _q(self.s_cte)
        return ""

    def _emit_row_layers(self, rel, alias, layers):
        """Materialize depth-1 row layers onto a copy of `rel` and return the final CTE name."""
        cur = rel.cte
        where = rel.where
        for i, (val, held_col, reason, eager, nmh) in enumerate(layers):
            extra = ""
            if held_col is not None:
                extra += ", %s AS %s" % (held_col, _q("derpish lh%d" % i))
            if reason is not None:
                extra += ", %s AS %s" % (reason, _q("derpish lr%d" % i))
            if eager is not None:
                extra += ", %s AS %s" % (eager, _q("derpish le%d" % i))
            w = (" WHERE " + where) if where else ""
            sj = self._s_join(alias, val, held_col, reason, eager, where)
            body = "SELECT %s.*, %s AS %s%s FROM %s AS %s%s%s" % (
                alias, val, _q("derpish lv%d" % i), extra, _q(cur), alias, sj, w)
            cur = self._add_cte(body)
            where = None
        return cur, where

    def _push_frame(self, prog_name, bindings, frames):
        p = self.T.program(prog_name, self.scope)
        if p is None:
            raise NoSQL("unknown program %r at %s" % (prog_name, self.scope))
        if any(f["program"] == prog_name for f in frames):
            raise NoSQL("%s calls itself; Derpish programs don't" % prog_name)
        self.frame_seq += 1
        steps = {s["name"]: s for s in self.T.steps.get((p["program"], p["scope"]), [])}
        return frames + [{
            "id": self.frame_seq,
            "program": prog_name,
            "p": p,
            "steps": steps,
            "bindings": dict(bindings),
        }]

    def _eval_ref(self, name, frames):
        for idx in range(len(frames) - 1, -1, -1):
            f = frames[idx]
            if name in f["bindings"]:
                return f["bindings"][name]
            if name in f["steps"]:
                mkey = (f["id"], name)
                if mkey in self.memo:
                    return self.memo[mkey]
                got = self._eval_step(f["steps"][name], frames[:idx + 1])
                if isinstance(got, _TScalar):
                    kind, row = self.T.word(f["steps"][name]["word"], self.scope)
                    if kind == "core" and row["gives"] == "yes or no":
                        got.boolean = "1"
                self.memo[mkey] = got
                return got
        raise NoSQL("%s needs %r from the program that calls it" % (frames[-1]["program"], name))

    def _eval_arg(self, a, sl, frames):
        k = dl.arg_kind(a)
        if sl == "program":
            return a
        if k == "ctx":
            return _TScalar(_sql_lit(dl.ctx_value(_ctx(self.T, a[1:], self.scope))))
        if k == "text":
            return _TScalar(_sql_lit(a[1:-1]))
        if k == "number":
            return _TScalar(number(a))
        return self._eval_ref(a, frames)

    def _apply_prog_to_item(self, prog_name, item, frames):
        q = self.T.program(prog_name, self.scope)
        if q is not None:
            qtakes = q["takes"].split("|")
            if len(qtakes) != 1 or "|" in q["gives"]:
                raise NoSQL("%s takes %d things; SQL table ops need a single-item program" % (prog_name, len(qtakes)))
            sub_frames = self._push_frame(prog_name, {qtakes[0]: item}, frames)
            return self._eval_ref(q["gives"], sub_frames)
        if prog_name in self.tpl:
            if not isinstance(item, _TScalar):
                raise NoSQL("core word %r cannot take a whole row directly in SQL" % prog_name)
            val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
                prog_name, self.tpl, self.reasons, [item.val], [item.held], [item.reason], [item.eager], item.boolean)
            result = self._bind_scalar(val, h_col, r_col, e_col, nmh)
            result.boolean = _sql_boolean(self.T, prog_name, [item.val], [item.boolean])
            return result
        raise NoSQL("the word %r has no SQL yet" % prog_name)

    def _item_for_rel(self, rel, alias):
        if rel.kind == "row":
            return _TRowRef(alias)
        return _TScalar(alias + ".v", "(%s.h IS NOT NULL)" % alias, alias + ".r", alias + ".e", rel.boolean)

    def _from_rel(self, rel, alias):
        base = "%s AS %s" % (_q(rel.cte), alias)
        return (base + " WHERE " + rel.where) if rel.where else base

    def _rel_cond(self, rel, alias, extra=None):
        parts = []
        if rel.where:
            parts.append("(%s)" % rel.where)
        if self.gid:
            parts.append('(%s."derpish gid" = s."derpish gid")' % alias)
        if extra:
            parts.append("(%s)" % extra)
        return " AND ".join(parts)

    def _from_rel_scoped(self, rel, alias, extra=None):
        base = "%s AS %s" % (_q(rel.cte), alias)
        cond = self._rel_cond(rel, alias, extra)
        return (base + " WHERE " + cond) if cond else base

    def _with_item_errors(self, rel, alias, cte, where, eager):
        """Capture the first eager failure before a list operation can discard or reorder it."""
        if eager is None:
            return rel
        source = _TRel(rel.kind, cte, where=where)
        cond = self._rel_cond(source, alias, "(%s) IS NOT NULL" % eager)
        sj = self._s_join(alias, cond) if self.depth > 0 else ""
        ordinal = '"derpish ord"' if rel.kind == "row" else "ord"
        first = ("(SELECT %s FROM %s AS %s%s WHERE %s ORDER BY %s.%s LIMIT 1)"
                 % (eager, _q(cte), alias, sj, cond, alias, ordinal))
        error = self._bind_scalar(first, None, None, None, False).val
        state = self._wrap_rel_hold(rel, "NULL", error, error, error, False)
        return _TRel(rel.kind, rel.cte, rel.alias, rel.where, state.held, state.reason,
                     state.eager, rel.boolean)

    def _wrap_rel_hold(self, rel, val, h_col, r_col, e_col, nmh):
        if not rel.held:
            return self._bind_scalar(val, h_col, r_col, e_col, nmh)
        v2 = "(CASE WHEN %s THEN NULL ELSE %s END)" % (rel.held, val)
        inner_h = ("(CASE WHEN %s IS NOT NULL THEN 1 END)" % h_col) if h_col is not None else (
            "(CASE WHEN %s IS NULL THEN 1 END)" % val if nmh else "NULL")
        h2 = "(CASE WHEN %s THEN 1 ELSE %s END)" % (rel.held, inner_h)
        r2 = "(CASE WHEN %s THEN %s ELSE %s END)" % (rel.held, rel.reason or "NULL", r_col or "NULL") if (rel.reason or r_col) else None
        e2 = "(CASE WHEN %s THEN %s ELSE %s END)" % (rel.held, rel.eager or "NULL", e_col or "NULL") if (rel.eager or e_col) else None
        return self._bind_scalar(v2, h2, r2, e2, False)

    def _wrap_trow_hold(self, val, r_held, r_reason, r_eager):
        if r_held is None and r_reason is None and r_eager is None:
            return val
        if isinstance(val, (_TRowVal, _TJsonMixed)):
            return val.with_hold(r_held, r_reason, r_eager)
        if isinstance(val, _TRowRef):
            return _TRowVal("source", row_ref=val, held=r_held, reason=r_reason, eager=r_eager)
        v2 = "(CASE WHEN %s THEN NULL ELSE %s END)" % (r_held, val.val) if r_held else val.val
        if r_held and val.held:
            h_col = "(CASE WHEN %s OR %s THEN 1 END)" % (r_held, val.held)
        elif r_held:
            h_col = "(CASE WHEN %s THEN 1 END)" % r_held
        elif val.held:
            h_col = "(CASE WHEN %s THEN 1 END)" % val.held
        else:
            h_col = None
        got = self._bind_scalar(v2, h_col, _sql_coalesce([r_reason, val.reason]), _sql_coalesce([r_eager, val.eager]), False)
        got.boolean = val.boolean
        return got

    def _trow_get_field(self, row, col, program):
        if row.kind in ("new", "overlay"):
            row = _projection_row(row, col)
        if row.kind == "source":
            got = _TScalar(self.col_ref(row.row_ref, col), None, None, None)
            return self._wrap_trow_hold(got, row.held, row.reason, row.eager)
        if row.kind == "new":
            if col in row.fields:
                return self._wrap_trow_hold(row.fields[col], row.held, row.reason, row.eager)
            mismatch = dl.field_spelling(row.fields, col)
            if mismatch is not None:
                got = self._bind_scalar("NULL", "1", _sql_lit(mismatch.note), None, False)
                return self._wrap_trow_hold(got, row.held, row.reason, row.eager)
            raise NoSQL("field %r is not in constructed row (%s)" % (col, program))
        if row.kind == "overlay":
            got = row.overrides[col] if col in row.overrides else self._trow_get_field(row.base, col, program)
            return self._wrap_trow_hold(got, row.held, row.reason, row.eager)
        if row.kind == "either":
            tv = self._trow_get_field(row.if_true, col, program)
            fv = self._trow_get_field(row.if_false, col, program)
            c = row.cond
            same = (tv is fv) or (
                isinstance(tv, _TScalar) and isinstance(fv, _TScalar)
                and (tv.val, tv.held, tv.reason, tv.eager) == (fv.val, fv.held, fv.reason, fv.eager)
            )
            if same and c.held is None and c.reason is None and c.eager is None:
                return self._wrap_trow_hold(tv, row.held, row.reason, row.eager)
            tr, fr = _as_trow(tv), _as_trow(fv)
            if tr is not None and fr is not None:
                return self._wrap_trow_hold(_TRowVal("either", cond=c, if_true=tr, if_false=fr), row.held, row.reason, row.eager)
            if tr is not None or fr is not None or isinstance(tv, _TJsonMixed) or isinstance(fv, _TJsonMixed):
                return self._wrap_trow_hold(_TJsonMixed(c, tr if tr is not None else tv, fr if fr is not None else fv),
                                            row.held, row.reason, row.eager)
            val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
                "either", self.tpl, self.reasons,
                [c.val, tv.val, fv.val], [c.held, tv.held, fv.held],
                [c.reason, tv.reason, fv.reason], [c.eager, tv.eager, fv.eager],
            )
            got = self._bind_scalar(val, h_col, r_col, e_col, nmh)
            got.boolean = _sql_bool_either(c.val, tv.boolean, fv.boolean)
            return self._wrap_trow_hold(got, row.held, row.reason, row.eager)
        raise NoSQL("unsupported row shape %r in SQL (%s)" % (row.kind, program))

    def _trow_has_key(self, row, needle_const, needle_sc, program):
        no_hold = (row.held is None and needle_sc.held is None and needle_sc.reason is None and needle_sc.eager is None)
        if row.kind == "source":
            if self.table_cols is not None:
                if needle_const is not None and no_hold:
                    return _TScalar(_StaticBool("1" if needle_const in self.table_cols else "0"))
                val = "0" if not self.table_cols else "COALESCE((+(%s)) COLLATE BINARY IN (%s), 0)" % (
                    needle_sc.val, ", ".join(_sql_lit(c) for c in self.table_cols),
                )
            else:
                val = _sql_has_column(self.table, self.schema, needle_sc.val)
            hp = _sql_any_pred([row.held, needle_sc.held])
            if hp:
                val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
                h_col = "(CASE WHEN %s THEN 1 END)" % hp
            else:
                h_col = None
            return self._bind_scalar(val, h_col, _sql_coalesce([row.reason, needle_sc.reason]),
                                     _sql_coalesce([row.eager, needle_sc.eager]), False)
        if row.kind == "new":
            if needle_const is not None and no_hold:
                return _TScalar(_StaticBool("1" if needle_const in row.fields else "0"))
            val = "0" if not row.fields else "COALESCE((+(%s)) COLLATE BINARY IN (%s), 0)" % (
                needle_sc.val, ", ".join(_sql_lit(c) for c in row.fields),
            )
            hp = _sql_any_pred([row.held, needle_sc.held])
            if hp:
                val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
                h_col = "(CASE WHEN %s THEN 1 END)" % hp
            else:
                h_col = None
            return self._bind_scalar(val, h_col, _sql_coalesce([row.reason, needle_sc.reason]),
                                     _sql_coalesce([row.eager, needle_sc.eager]), False)
        if row.kind == "overlay":
            if needle_const is not None:
                if needle_const in row.overrides:
                    if no_hold:
                        return _TScalar(_StaticBool("1"))
                    hp = _sql_any_pred([row.held, needle_sc.held])
                    val = "(CASE WHEN %s THEN NULL ELSE 1 END)" % hp if hp else "1"
                    h_col = "(CASE WHEN %s THEN 1 END)" % hp if hp else None
                    return self._bind_scalar(val, h_col, _sql_coalesce([row.reason, needle_sc.reason]),
                                             _sql_coalesce([row.eager, needle_sc.eager]), False)
                got = self._trow_has_key(row.base, needle_const, needle_sc, program)
                return self._wrap_trow_hold(got, row.held, row.reason, row.eager)
            base_sc = self._trow_has_key(row.base, None, needle_sc, program)
            ov_val = "0" if not row.overrides else "COALESCE((+(%s)) COLLATE BINARY IN (%s), 0)" % (
                needle_sc.val, ", ".join(_sql_lit(c) for c in row.overrides),
            )
            val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
                "any of", self.tpl, self.reasons, [ov_val, base_sc.val], [needle_sc.held, base_sc.held],
                [needle_sc.reason, base_sc.reason], [needle_sc.eager, base_sc.eager],
            )
            got = self._bind_scalar(val, h_col, r_col, e_col, nmh)
            return self._wrap_trow_hold(got, row.held, row.reason, row.eager)
        if row.kind == "either":
            ts = self._trow_has_key(row.if_true, needle_const, needle_sc, program)
            fs = self._trow_has_key(row.if_false, needle_const, needle_sc, program)
            c = row.cond
            if (ts.val, ts.held, ts.reason, ts.eager) == (fs.val, fs.held, fs.reason, fs.eager) and c.held is None and c.reason is None and c.eager is None:
                return self._wrap_trow_hold(ts, row.held, row.reason, row.eager)
            val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
                "either", self.tpl, self.reasons,
                [c.val, ts.val, fs.val], [c.held, ts.held, fs.held],
                [c.reason, ts.reason, fs.reason], [c.eager, ts.eager, fs.eager],
            )
            got = self._bind_scalar(val, h_col, r_col, e_col, nmh)
            return self._wrap_trow_hold(got, row.held, row.reason, row.eager)
        raise NoSQL("unsupported row shape %r in SQL (%s)" % (row.kind, program))

    def _trow_flatten(self, row):
        if row.kind == "source":
            if self.table_cols is None:
                return None
            return {c: (_SOURCE_COL_MARKER, row.row_ref, c) for c in self.table_cols}
        if row.kind == "new":
            return dict(row.fields)
        if row.kind == "overlay":
            base_map = self._trow_flatten(row.base)
            if base_map is None:
                return None
            base_map.update(row.overrides)
            return base_map
        return None

    def _trow_push_overrides(self, row, overrides):
        if row.kind == "either":
            return _TRowVal(
                "either", cond=row.cond,
                if_true=self._trow_push_overrides(row.if_true, overrides),
                if_false=self._trow_push_overrides(row.if_false, overrides),
                held=row.held, reason=row.reason, eager=row.eager,
            )
        return _TRowVal("overlay", base=row, overrides=dict(overrides))

    def _resolve_tmixed_top_level(self, mixed, program):
        def to_top(arm):
            sub_row = _as_trow(arm)
            if sub_row is not None:
                return self._trow_serialize_json(sub_row, program, allow_missing_cols_hold=True)
            if isinstance(arm, _TJsonMixed):
                return self._resolve_tmixed_top_level(arm, program)
            if isinstance(arm, _TScalar):
                return arm
            raise NoSQL("either branches have incompatible SQL kinds in %s" % program)
        ts = to_top(mixed.if_true)
        fs = to_top(mixed.if_false)
        c = mixed.cond
        val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
            "either", self.tpl, self.reasons,
            [c.val, ts.val, fs.val], [c.held, ts.held, fs.held],
            [c.reason, ts.reason, fs.reason], [c.eager, ts.eager, fs.eager],
        )
        got = self._bind_scalar(val, h_col, r_col, e_col, nmh)
        return self._wrap_trow_hold(got, mixed.held, mixed.reason, mixed.eager)

    def _tscalar_serialize_json_text(self, sc, program, field_name):
        if sc.held is not None or sc.reason is not None or sc.eager is not None:
            raise NoSQL("SQL JSON row output cannot carry a potentially held field %r (%s)" % (field_name, program))
        v = sc.val
        b_check = None if _sql_is_plain_literal(v) else ("typeof(%s) = 'blob'" % v)
        r_check = None if _sql_is_plain_literal(v) else _sql_json_bad_real(v)
        bad = _sql_any_pred([b_check, r_check])
        if bad:
            reason = "(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (
                b_check, _sql_lit(_BLOB_JSON_HOLD), r_check, _sql_lit(_REAL_JSON_HOLD),
            )
            jtext = "(CASE WHEN %s THEN NULL ELSE %s END)" % (bad, _sql_json_text_expr(v, sc.boolean))
            return self._bind_scalar(jtext, "(CASE WHEN %s THEN 1 END)" % bad, reason, None, False)
        return self._bind_scalar(_sql_json_text_expr(v, sc.boolean), None, None, None, False)

    def _tmixed_serialize_json(self, mixed, program, field_name, *, allow_missing_cols_hold=False):
        if mixed.held is not None or mixed.reason is not None or mixed.eager is not None:
            raise NoSQL("SQL JSON row output cannot carry a potentially held field %r (%s)" % (field_name, program))
        c = mixed.cond
        if c.held is not None or c.reason is not None or c.eager is not None:
            raise NoSQL("SQL JSON row output cannot carry a potentially held field %r (%s)" % (field_name, program))
        def to_json_text(arm):
            sub_row = _as_trow(arm)
            if sub_row is not None:
                return self._trow_serialize_json(sub_row, program, allow_missing_cols_hold=allow_missing_cols_hold)
            if isinstance(arm, _TJsonMixed):
                return self._tmixed_serialize_json(arm, program, field_name, allow_missing_cols_hold=allow_missing_cols_hold)
            if isinstance(arm, _TScalar):
                return self._tscalar_serialize_json_text(arm, program, field_name)
            raise NoSQL("SQL JSON row output cannot serialize field %r (%s)" % (field_name, program))
        ts = to_json_text(mixed.if_true)
        fs = to_json_text(mixed.if_false)
        val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
            "either", self.tpl, self.reasons,
            [c.val, ts.val, fs.val], [None, ts.held, fs.held],
            [None, ts.reason, fs.reason], [None, ts.eager, fs.eager],
        )
        return self._bind_scalar(val, h_col, r_col, e_col, nmh)

    def _trow_serialize_json(self, row, program, *, allow_missing_cols_hold=False):
        if row.kind == "either":
            ts = self._trow_serialize_json(row.if_true, program, allow_missing_cols_hold=allow_missing_cols_hold)
            fs = self._trow_serialize_json(row.if_false, program, allow_missing_cols_hold=allow_missing_cols_hold)
            c = row.cond
            val, h_col, r_col, e_col, nmh = _sql_apply_scalar(
                "either", self.tpl, self.reasons,
                [c.val, ts.val, fs.val], [c.held, ts.held, fs.held],
                [c.reason, ts.reason, fs.reason], [c.eager, ts.eager, fs.eager],
            )
            got = self._bind_scalar(val, h_col, r_col, e_col, nmh)
            return self._wrap_trow_hold(got, row.held, row.reason, row.eager)
        if row.kind == "overlay" and row.base.kind == "either":
            pushed = self._trow_push_overrides(row.base, row.overrides)
            if row.held is not None or row.reason is not None or row.eager is not None:
                pushed = pushed.with_hold(row.held, row.reason, row.eager)
            return self._trow_serialize_json(pushed, program, allow_missing_cols_hold=allow_missing_cols_hold)
        flat = self._trow_flatten(row)
        if flat is None:
            if allow_missing_cols_hold:
                return self._bind_scalar("NULL", "1", _sql_lit(_MISSING_COLS_HOLD), None, False)
            raise NoSQL("%s (%s)" % (_MISSING_COLS_HOLD, program))

        json_pairs = []
        blob_checks = []
        real_checks = []
        nested_hs, nested_rs, nested_es = [], [], []
        for k, item in flat.items():
            if isinstance(item, tuple) and len(item) == 3 and item[0] is _SOURCE_COL_MARKER:
                item = _TScalar(self.col_ref(item[1], item[2]))
            sub_row = _as_trow(item)
            if sub_row is not None:
                nsc = self._trow_serialize_json(sub_row, program, allow_missing_cols_hold=allow_missing_cols_hold)
                if nsc.held is not None:
                    nested_hs.append(nsc.held)
                if nsc.reason is not None:
                    nested_rs.append(nsc.reason)
                if nsc.eager is not None:
                    nested_es.append(nsc.eager)
                json_pairs.append((_sql_lit(k), "json(%s)" % nsc.val))
            elif isinstance(item, _TJsonMixed):
                nsc = self._tmixed_serialize_json(item, program, k, allow_missing_cols_hold=allow_missing_cols_hold)
                if nsc.held is not None:
                    nested_hs.append(nsc.held)
                if nsc.reason is not None:
                    nested_rs.append(nsc.reason)
                if nsc.eager is not None:
                    nested_es.append(nsc.eager)
                json_pairs.append((_sql_lit(k), "json(%s)" % nsc.val))
            elif isinstance(item, _TScalar):
                if item.held is not None or item.reason is not None or item.eager is not None:
                    if row.held is None:
                        raise NoSQL("SQL JSON row output cannot carry a potentially held field %r (%s)" % (k, program))
                    if item.held is not None:
                        nested_hs.append(item.held)
                        nested_rs.append(item.reason or _sql_lit("SQL JSON row output cannot carry held field %r" % k))
                    else:
                        issue = _sql_coalesce([item.reason, item.eager])
                        nested_hs.append("(%s IS NOT NULL)" % issue)
                        nested_rs.append(issue)
                    if item.eager is not None:
                        nested_es.append(item.eager)
                if not _sql_is_plain_literal(item.val):
                    blob_checks.append("typeof(%s) = 'blob'" % item.val)
                    real_checks.append(_sql_json_bad_real(item.val))
                json_pairs.append((_sql_lit(k), _sql_json_value_expr(item.val, item.boolean)))
            else:
                raise NoSQL("SQL JSON row output cannot serialize field %r (%s)" % (k, program))

        def mat_flag(expr):
            return self._bind_scalar(expr, None, None, None, False).val

        blob_pred = _sql_chunk_any_pred(blob_checks, mat_flag)
        real_pred = _sql_chunk_any_pred(real_checks, mat_flag)
        blob_reason = ("(CASE WHEN %s THEN %s END)" % (blob_pred, _sql_lit(_BLOB_JSON_HOLD))) if blob_pred else None
        real_reason = ("(CASE WHEN %s THEN %s END)" % (real_pred, _sql_lit(_REAL_JSON_HOLD))) if real_pred else None
        all_h_raw = _sql_any_pred([row.held] + nested_hs + [blob_pred, real_pred])
        all_r_raw = _sql_coalesce([row.reason] + nested_rs + [blob_reason, real_reason])
        all_e_raw = _sql_coalesce([row.eager] + nested_es)

        if all_h_raw:
            guard = self._bind_scalar(
                "NULL", "(CASE WHEN %s THEN 1 END)" % all_h_raw, all_r_raw, all_e_raw, False,
            )
            all_h, all_r, all_e = guard.held, guard.reason, guard.eager
        else:
            all_h, all_r, all_e = None, all_r_raw, all_e_raw

        if not json_pairs:
            json_expr = "json_object()"
        elif len(json_pairs) <= _JSON_CHUNK_SIZE:
            json_expr = "json_object(%s)" % ", ".join("%s, %s" % pair for pair in json_pairs)
        else:
            chunk_refs = []
            for idx in range(0, len(json_pairs), _JSON_CHUNK_SIZE):
                chunk = json_pairs[idx:idx + _JSON_CHUNK_SIZE]
                c_expr = "json_object(%s)" % ", ".join("%s, %s" % pair for pair in chunk)
                if all_h:
                    c_expr = "(CASE WHEN %s THEN NULL ELSE %s END)" % (all_h, c_expr)
                c_sc = self._bind_scalar(c_expr, None, None, None, False)
                chunk_refs.append(c_sc.val)
            slices = _sql_concat(["SUBSTR(%s, 2, LENGTH(%s) - 2)" % (c, c) for c in chunk_refs], "','")
            json_expr = "json('{' || %s || '}')" % slices

        if all_h:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (all_h, json_expr)
            h_col = "(CASE WHEN %s THEN 1 END)" % all_h
        else:
            val = json_expr
            h_col = None
        return self._bind_scalar(val, h_col, all_r, all_e, False)

    def _eval_step(self, s, frames):
        word = s["word"]
        program = frames[-1]["program"]
        slots, _ = self.T.slots(word, self.scope)
        args = s["args"].split("|") if s["args"] else []

        # User-defined program call
        if self.T.word(word, self.scope)[0] == "program":
            q = self.T.program(word, self.scope)
            qtakes = q["takes"].split("|")
            if len(qtakes) != len(args):
                raise NoSQL("%s calls %s with shape not supported in SQL" % (program, word))
            vals = [self._eval_arg(a, "thing", frames) for a in args]
            # Reuse top-level calls to the same program on the same relation/scalar arguments.
            call_key = None
            if self.depth == 0:
                sig = tuple(
                    ("rel", v.kind, v.cte, v.where, v.held, v.reason) if isinstance(v, _TRel)
                    else ("sc", v.val, v.held, v.reason) if isinstance(v, _TScalar)
                    else None
                    for v in vals
                )
                if all(x is not None for x in sig):
                    call_key = ("call", word, self.scope, sig)
                    if call_key in self.memo:
                        return self.memo[call_key]
            sub_frames = self._push_frame(word, dict(zip(qtakes, vals)), frames)
            if "|" in q["gives"]:
                return _TRowVal("new", fields={g: self._eval_ref(g, sub_frames) for g in q["gives"].split("|")})
            got = self._eval_ref(q["gives"], sub_frames)
            if call_key is not None:
                self.memo[call_key] = got
            return got

        # Field readers on row references and constructed rows
        if word in self.tpl and self.tpl[word] in ("@column", "@whole column"):
            target = self._eval_ref(args[0], frames)
            trow = _as_trow(target)
            if trow is None and not isinstance(target, _TSelectedRow):
                raise NoSQL("%s takes a field of something other than a table row" % program)
            if dl.arg_kind(args[1]) not in ("text", "ctx"):
                raise NoSQL("%s takes a non-constant field name" % program)
            col = args[1][1:-1] if dl.arg_kind(args[1]) == "text" else str(dl.ctx_value(_ctx(self.T, args[1][1:], self.scope)))
            if isinstance(target, _TSelectedRow):
                col_alias = self.inputs.setdefault(col, _STEP % ("i", len(self.inputs)))
                sel_q = "(SELECT %s FROM %s)" % (_q(col_alias), _q(target.cte))
                if target.held:
                    v_expr = "(CASE WHEN %s THEN NULL ELSE %s END)" % (target.held, sel_q)
                    h_col = "(CASE WHEN %s THEN 1 END)" % target.held
                    got = self._bind_scalar(v_expr, h_col, target.reason, target.eager, False)
                else:
                    got = self._bind_scalar(sel_q, None, None, None, False)
            else:
                got = self._trow_get_field(trow, col, program)
            kind = self.tpl[word]
            if kind == "@column":
                if not _sql_numeric_field(self.T, program, self.scope, col):
                    return got
                kind = "@numeric column"
            if not isinstance(got, _TScalar):
                raise NoSQL("%s %s expects a scalar value" % (program, word))
            val, _hc, wf_r, _ec, _nmh = _sql_col_expr(kind, col, got.val)
            if got.held is None and got.reason is None and got.eager is None:
                return self._bind_scalar(val, None, wf_r, None, True)
            val2 = "(CASE WHEN %s THEN NULL ELSE %s END)" % (got.held, val) if got.held else val
            r2 = ("(CASE WHEN %s THEN %s ELSE %s END)" % (got.held, got.reason or "NULL", wf_r)) if got.held else _sql_coalesce([got.reason, wf_r])
            return self._bind_scalar(val2, None, r2, got.eager, True)

        # Row construction (`new row`, `with`)
        if word == "new row" and len(args) == 2:
            col = _sql_const_text(self.T, self.scope, args[0])
            if col is None:
                raise NoSQL("new row requires a constant field name in SQL (step %r of %s)" % (s["name"], program))
            val = self._eval_arg(args[1], "thing", frames)
            if isinstance(val, (_TRel, _TGroups, _TGroupResult, _TRowKeys)):
                raise NoSQL("new row field value not supported in SQL (step %r of %s)" % (s["name"], program))
            return _TRowVal("new", fields={col: val})

        if word == "with" and len(args) == 3:
            base = _as_trow(self._eval_arg(args[0], "thing", frames))
            if base is None:
                raise NoSQL("with expects a row in SQL (step %r of %s)" % (s["name"], program))
            if base.held is not None:
                raise NoSQL("with cannot modify a potentially held row in SQL (step %r of %s)" % (s["name"], program))
            col = _sql_const_text(self.T, self.scope, args[1])
            if col is None:
                raise NoSQL("with requires a constant field name in SQL (step %r of %s)" % (s["name"], program))
            val = self._eval_arg(args[2], "thing", frames)
            if isinstance(val, (_TRel, _TGroups, _TGroupResult, _TRowKeys)):
                raise NoSQL("with field value not supported in SQL (step %r of %s)" % (s["name"], program))
            return _updated_row(base, col, val)

        # Row-key and group-key inspection
        if word == "keys of":
            target = self._eval_ref(args[0], frames)
            trow = _as_trow(target)
            if trow is not None:
                return _TRowKeys(trow)
            if isinstance(target, _TGroups):
                if self.gid:
                    raise NoSQL("keys of inside each pile has no SQL yet (%s)" % program)
                body = (
                    'SELECT "derpish gid" AS ord, "derpish gk_v" AS v, "derpish gk_h" AS h, '
                    '"derpish gk_r" AS r, "derpish gk_e" AS e FROM %s' % _q(target.groups_cte)
                )
                return _TRel("scalar", self._add_cte(body), held=target.held, reason=target.reason,
                             eager=target.eager, boolean=target.key_boolean)
            raise NoSQL("keys of expects a row or grouped table in SQL (%s)" % program)

        # Grouping with explicit COLLATE BINARY (never inherits column NOCASE / RTRIM)
        if word == "group":
            if self.depth > 0 or self.gid:
                raise NoSQL("nested group has no SQL yet (%s)" % program)
            rel = self._eval_arg(args[0], "list", frames)
            key_prog = args[1]
            if not isinstance(rel, _TRel):
                raise NoSQL("group expects a table/list in %s" % program)
            alias = rel.alias or self.next_alias()
            layers = []
            self.row_layers = (layers, alias)
            self.depth += 1
            try:
                key_sc = self._apply_prog_to_item(key_prog, self._item_for_rel(rel, alias), frames)
            finally:
                self.depth -= 1
                self.row_layers = None
            if not isinstance(key_sc, _TScalar):
                raise NoSQL("group key %s must return a scalar" % key_prog)
            cur_cte, cur_where = self._emit_row_layers(rel, alias, layers)
            rel = self._with_item_errors(rel, alias, cur_cte, cur_where, key_sc.eager)
            kh_expr = ("(CASE WHEN %s THEN 1 END)" % key_sc.held) if key_sc.held else "NULL"
            kr_expr = key_sc.reason if key_sc.reason is not None else "NULL"
            ke_expr = key_sc.eager if key_sc.eager is not None else "NULL"
            kv_expr = ("(CASE WHEN %s THEN NULL ELSE %s END)" % (key_sc.held, key_sc.val)) if key_sc.held else key_sc.val
            sj = self._s_join(alias, kv_expr, kh_expr, kr_expr, ke_expr, cur_where)
            from_sql = ("%s AS %s%s WHERE %s" % (_q(cur_cte), alias, sj, cur_where)) if cur_where else ("%s AS %s%s" % (_q(cur_cte), alias, sj))
            if rel.kind == "scalar":
                keyed_body = (
                    'SELECT %s.ord AS "derpish ord", %s.v, %s.h, %s.r, %s.e, '
                    '%s AS "derpish gk_v", %s AS "derpish gk_h", %s AS "derpish gk_r", %s AS "derpish gk_e" '
                    'FROM %s' % (alias, alias, alias, alias, alias, kv_expr, kh_expr, kr_expr, ke_expr, from_sql)
                )
            else:
                def keyed_body(a=alias, kv=kv_expr, kh=kh_expr, kr=kr_expr, ke=ke_expr, fsql=from_sql):
                    cols = ["%s.%s" % (a, _q(ca)) for ca in self.inputs.values()]
                    proj = (", " + ", ".join(cols)) if cols else ""
                    return (
                        'SELECT %s."derpish ord"%s, %s AS "derpish gk_v", %s AS "derpish gk_h", '
                        '%s AS "derpish gk_r", %s AS "derpish gk_e" FROM %s'
                        % (a, proj, kv, kh, kr, ke, fsql)
                    )
            keyed_cte = self._add_cte(keyed_body)
            gk_bucket = 'typeof("derpish gk_v")'
            gk_ord_expr = _sql_unicode_key('"derpish gk_v"')
            groups_body = (
                'SELECT ROW_NUMBER() OVER ('
                'ORDER BY ("derpish gk_h" IS NOT NULL) ASC, '
                '_gk_ord COLLATE BINARY ASC, '
                '_first_ord ASC'
                ') AS "derpish gid", '
                '"derpish gk_v", "derpish gk_h", "derpish gk_r", "derpish gk_e", _gk_t '
                'FROM ('
                'SELECT _first_ord, "derpish gk_v", "derpish gk_h", "derpish gk_r", "derpish gk_e", _gk_t, '
                'CASE WHEN "derpish gk_h" IS NULL THEN %s END AS _gk_ord '
                'FROM ('
                'SELECT MIN("derpish ord") AS _first_ord, '
                '"derpish gk_v", "derpish gk_h", "derpish gk_r", "derpish gk_e", %s AS _gk_t '
                'FROM %s '
                'GROUP BY %s, (+"derpish gk_v") COLLATE BINARY, '
                '("derpish gk_h" IS NOT NULL), (+"derpish gk_r") COLLATE BINARY'
                '))' % (gk_ord_expr, gk_bucket, _q(keyed_cte), gk_bucket)
            )
            groups_cte = self._add_cte(groups_body)
            k_bucket = 'typeof(k."derpish gk_v")'
            join_on = (
                '(k."derpish gk_h" IS NOT NULL AND g."derpish gk_h" IS NOT NULL '
                'AND (+k."derpish gk_r") COLLATE BINARY IS (+g."derpish gk_r") COLLATE BINARY) '
                'OR (k."derpish gk_h" IS NULL AND g."derpish gk_h" IS NULL '
                'AND %s = g._gk_t '
                'AND (+k."derpish gk_v") COLLATE BINARY IS (+g."derpish gk_v") COLLATE BINARY)'
                % k_bucket
            )
            if rel.kind == "scalar":
                tagged_body = (
                    'SELECT g."derpish gid", k."derpish ord" AS ord, k.v, k.h, k.r, k.e '
                    'FROM %s AS k JOIN %s AS g ON %s' % (_q(keyed_cte), _q(groups_cte), join_on)
                )
            else:
                def tagged_body(kc=keyed_cte, gc=groups_cte, on=join_on):
                    cols = ["k.%s" % _q(ca) for ca in self.inputs.values()]
                    proj = (", " + ", ".join(cols)) if cols else ""
                    return 'SELECT g."derpish gid", k."derpish ord"%s FROM %s AS k JOIN %s AS g ON %s' % (
                        proj, _q(kc), _q(gc), on
                    )
            tagged_cte = self._add_cte(tagged_body)
            return _TGroups(groups_cte, tagged_cte, rel.kind, held=rel.held, reason=rel.reason, eager=rel.eager,
                            key_boolean=_list_boolean(key_sc.boolean), item_boolean=rel.boolean)

        if word == "each pile":
            if self.depth > 0 or self.gid:
                raise NoSQL("nested each pile has no SQL yet (%s)" % program)
            grp = self._eval_arg(args[0], "groups", frames)
            pile_prog = args[1]
            if not isinstance(grp, _TGroups):
                raise NoSQL("each pile expects grouped rows in SQL (%s)" % program)
            if self.s_cte is None:
                seed_cte = grp.groups_cte
            else:
                # Preserve any top-level scalars evaluated before `each pile`.
                prev_cols = []
                for j in range(self.s_seq):
                    prev_cols.append("p.%s" % _q("sv%d" % j))
                    if j in self._s_has_h:
                        prev_cols.append("p.%s" % _q("sh%d" % j))
                    if j in self._s_has_r:
                        prev_cols.append("p.%s" % _q("sr%d" % j))
                    if j in self._s_has_e:
                        prev_cols.append("p.%s" % _q("se%d" % j))
                g_cols = ", ".join("g.%s" % c for c in _GID_COLS)
                p_cols = (", " + ", ".join(prev_cols)) if prev_cols else ""
                seed_cte = self._add_cte(
                    "SELECT %s%s FROM %s AS g CROSS JOIN %s AS p" % (g_cols, p_cols, _q(grp.groups_cte), _q(self.s_cte))
                )
            prev_s = self.s_cte
            self.s_cte = seed_cte
            self.gid = True
            try:
                pile_rel = _TRel(grp.row_kind, grp.rows_cte, boolean=grp.item_boolean)
                out = self._apply_prog_to_item(pile_prog, pile_rel, frames)
            finally:
                self.gid = False
            if not isinstance(out, _TScalar):
                self.s_cte = prev_s
                raise NoSQL("each pile(%s) must produce a scalar per group in SQL" % pile_prog)
            return _TGroupResult(self.s_cte, out, prev_s, held=grp.held, reason=grp.reason, eager=grp.eager)

        if word == "count each":
            if self.depth > 0 or self.gid:
                raise NoSQL("nested count each has no SQL yet (%s)" % program)
            grp = self._eval_arg(args[0], "groups", frames)
            if not isinstance(grp, _TGroups):
                raise NoSQL("count each expects grouped rows in SQL (%s)" % program)
            body = (
                'SELECT g."derpish gid", g."derpish gk_v", g."derpish gk_h", g."derpish gk_r", g."derpish gk_e", '
                '(SELECT COUNT(*) FROM %s AS r WHERE r."derpish gid" = g."derpish gid") AS "derpish gv", '
                'NULL AS "derpish gh", NULL AS "derpish gr", NULL AS "derpish ge", '
                '0 AS "derpish g_held_n", 0 AS "derpish g_empty" '
                'FROM %s AS g'
                % (_q(grp.rows_cte), _q(grp.groups_cte))
            )
            res_cte = self._add_cte(body)
            return _TGroupResult(
                res_cte,
                _TScalar('s."derpish gv"', None, None, None),
                held=grp.held, reason=grp.reason, eager=grp.eager,
                counted_cols=("derpish g_held_n", "derpish g_empty"),
            )

        if word == "add up each":
            if self.depth > 0 or self.gid:
                raise NoSQL("nested add up each has no SQL yet (%s)" % program)
            grp = self._eval_arg(args[0], "groups", frames)
            item_prog = args[1]
            if not isinstance(grp, _TGroups):
                raise NoSQL("add up each expects grouped rows in SQL (%s)" % program)
            rel = _TRel(grp.row_kind, grp.rows_cte)
            alias = self.next_alias()
            layers = []
            self.row_layers = (layers, alias)
            self.depth += 1
            try:
                out = self._apply_prog_to_item(item_prog, self._item_for_rel(rel, alias), frames)
            finally:
                self.depth -= 1
                self.row_layers = None
            if not isinstance(out, _TScalar):
                raise NoSQL("add up each(%s) must produce a scalar per item in SQL" % item_prog)
            cur_cte, cur_where = self._emit_row_layers(rel, alias, layers)
            sj = self._s_join(alias, out.val, out.held, out.reason, out.eager, cur_where)
            from_sql = ("%s AS %s%s WHERE %s" % (_q(cur_cte), alias, sj, cur_where)) if cur_where else ("%s AS %s%s" % (_q(cur_cte), alias, sj))
            r_expr = out.reason if out.reason is not None else "NULL"
            e_expr = out.eager if out.eager is not None else "NULL"
            if out.held is None:
                vals_body = 'SELECT %s."derpish gid", %s AS _v, NULL AS _h, %s AS _r, %s AS _e FROM %s' % (
                    alias, out.val, r_expr, e_expr, from_sql)
            else:
                vals_body = (
                    'SELECT %s."derpish gid", '
                    '(CASE WHEN %s THEN NULL ELSE %s END) AS _v, '
                    '(CASE WHEN %s THEN 1 END) AS _h, %s AS _r, %s AS _e FROM %s'
                    % (alias, out.held, out.val, out.held, r_expr, e_expr, from_sql)
                )
            vals_cte = self._add_cte(vals_body)
            is_int = "(m._h IS NULL AND typeof(m._v) = 'integer')"
            is_fin_real = "(m._h IS NULL AND typeof(m._v) = 'real' AND m._v > -9e999 AND m._v < 9e999)"
            is_missing = '(m."derpish gid" IS NOT NULL AND (m._h IS NOT NULL OR m._v IS NULL))'
            is_present = '(m."derpish gid" IS NOT NULL AND m._h IS NULL AND m._v IS NOT NULL)'
            is_bad_type = "(%s AND NOT (%s OR %s))" % (is_present, is_int, is_fin_real)
            agg_cte = self._add_cte(
                'SELECT g."derpish gid", g."derpish gk_v", g."derpish gk_h", g."derpish gk_r", g."derpish gk_e", '
                "COALESCE(SUM(CASE WHEN %s THEN 1 ELSE 0 END), 0) AS missing_n, "
                "COALESCE(SUM(CASE WHEN %s THEN 1 ELSE 0 END), 0) AS present_n, "
                "COALESCE(SUM(CASE WHEN %s THEN 1 ELSE 0 END), 0) AS bad_type_n, "
                "COALESCE(SUM(CASE WHEN %s THEN m._v / 1000000000 ELSE 0 END), 0) AS s_hi, "
                "COALESCE(SUM(CASE WHEN %s THEN m._v - (m._v / 1000000000) * 1000000000 ELSE 0 END), 0) AS s_lo, "
                "COALESCE(MAX(CASE WHEN %s THEN 1 ELSE 0 END), 0) AS has_real, "
                "COALESCE(SUM(CASE WHEN %s THEN CAST(m._v AS REAL) WHEN %s THEN m._v ELSE 0.0 END), 0.0) AS r_sum "
                'FROM %s AS g LEFT JOIN %s AS m ON m."derpish gid" = g."derpish gid" '
                'GROUP BY g."derpish gid", g."derpish gk_v", g."derpish gk_h", g."derpish gk_r", g."derpish gk_e"'
                % (is_missing, is_present, is_bad_type, is_int, is_int, is_fin_real, is_int, is_fin_real,
                   _q(grp.groups_cte), _q(vals_cte))
            )
            norm_cte = self._add_cte(
                'SELECT "derpish gid", "derpish gk_v", "derpish gk_h", "derpish gk_r", "derpish gk_e", '
                "missing_n, present_n, bad_type_n, has_real, r_sum, "
                "(s_hi + (s_lo / 1000000000)) AS q0, "
                "(s_lo - (s_lo / 1000000000) * 1000000000) AS r0 "
                "FROM %s" % _q(agg_cte)
            )
            adj_cte = self._add_cte(
                'SELECT "derpish gid", "derpish gk_v", "derpish gk_h", "derpish gk_r", "derpish gk_e", '
                "missing_n, present_n, bad_type_n, has_real, r_sum, "
                "(CASE WHEN q0 > 0 AND r0 < 0 THEN q0 - 1 WHEN q0 < 0 AND r0 > 0 THEN q0 + 1 ELSE q0 END) AS q, "
                "(CASE WHEN q0 > 0 AND r0 < 0 THEN r0 + 1000000000 WHEN q0 < 0 AND r0 > 0 THEN r0 - 1000000000 ELSE r0 END) AS r "
                "FROM %s" % _q(norm_cte)
            )
            fits_i64 = (
                "((q > -9223372036 AND q < 9223372036) "
                "OR (q = 9223372036 AND r <= 854775807) "
                "OR (q = -9223372036 AND r >= -854775808))"
            )
            fits = "(CASE WHEN has_real = 0 THEN %s ELSE (r_sum > -9e999 AND r_sum < 9e999) END)" % fits_i64
            res_cte = self._add_cte(
                'SELECT "derpish gid", "derpish gk_v", "derpish gk_h", "derpish gk_r", "derpish gk_e", '
                "(CASE WHEN bad_type_n > 0 OR NOT %s THEN NULL "
                "WHEN has_real = 1 THEN r_sum ELSE (q * 1000000000 + r) END) AS \"derpish gv\", "
                "(CASE WHEN bad_type_n > 0 OR NOT %s THEN 1 END) AS \"derpish gh\", "
                "(CASE WHEN bad_type_n > 0 THEN 'non-numeric value in add up each' "
                "WHEN NOT %s THEN (CASE WHEN has_real = 0 THEN 'add up outside 64-bit integer range' ELSE 'add up outside finite range' END) "
                "END) AS \"derpish gr\", "
                'NULL AS "derpish ge", '
                'missing_n AS "derpish g_held_n", '
                '(CASE WHEN present_n = 0 THEN 1 ELSE 0 END) AS "derpish g_empty" '
                "FROM %s" % (fits, fits, fits, _q(adj_cte))
            )
            return _TGroupResult(
                res_cte,
                _TScalar('s."derpish gv"', '(s."derpish gh" IS NOT NULL)', 's."derpish gr"', 's."derpish ge"'),
                held=grp.held, reason=grp.reason, eager=grp.eager,
                counted_cols=("derpish g_held_n", "derpish g_empty"),
            )

        if word == "divide each":
            if self.depth > 0 or self.gid:
                raise NoSQL("nested divide each has no SQL yet (%s)" % program)
            a_grp = self._eval_arg(args[0], "groups", frames)
            b_grp = self._eval_arg(args[1], "groups", frames)
            if not (isinstance(a_grp, _TGroupResult) and isinstance(b_grp, _TGroupResult)):
                raise NoSQL("divide each expects two grouped summaries in SQL (%s)" % program)
            a_val = a_grp.scalar.val.replace("s.", "a.")
            a_h = a_grp.scalar.held.replace("s.", "a.") if a_grp.scalar.held else "0"
            a_r = a_grp.scalar.reason.replace("s.", "a.") if a_grp.scalar.reason else "NULL"
            a_hn = ('a."%s"' % a_grp.counted_cols[0]) if a_grp.counted_cols else "0"
            b_val = b_grp.scalar.val.replace("s.", "b.")
            b_h = b_grp.scalar.held.replace("s.", "b.") if b_grp.scalar.held else "0"
            b_r = b_grp.scalar.reason.replace("s.", "b.") if b_grp.scalar.reason else "NULL"
            b_hn = ('b."%s"' % b_grp.counted_cols[0]) if b_grp.counted_cols else "0"
            a_bkt = "(CASE WHEN typeof(a.\"derpish gk_v\") IN ('integer', 'real') THEN 'num' ELSE typeof(a.\"derpish gk_v\") END)"
            b_bkt = "(CASE WHEN typeof(b.\"derpish gk_v\") IN ('integer', 'real') THEN 'num' ELSE typeof(b.\"derpish gk_v\") END)"
            join_on = (
                '(a."derpish gk_h" IS NOT NULL AND b."derpish gk_h" IS NOT NULL '
                'AND (+a."derpish gk_r") COLLATE BINARY IS (+b."derpish gk_r") COLLATE BINARY) '
                'OR (a."derpish gk_h" IS NULL AND b."derpish gk_h" IS NULL '
                'AND %s = %s AND (+a."derpish gk_v") COLLATE BINARY IS (+b."derpish gk_v") COLLATE BINARY)'
                % (a_bkt, b_bkt)
            )
            prec_bad = (
                "((typeof(%s) = 'integer' AND (%s > 9007199254740992 OR %s < -9007199254740992)) "
                "OR (typeof(%s) = 'integer' AND (%s > 9007199254740992 OR %s < -9007199254740992)))"
                % (a_val, a_val, a_val, b_val, b_val, b_val)
            )
            div_expr = "(CAST(%s AS REAL) / %s)" % (a_val, b_val)
            miss_b = '(b."derpish gid" IS NULL)'
            mismatch_hn = "((%s > 0 OR %s > 0) AND %s <> %s)" % (a_hn, b_hn, a_hn, b_hn)
            is_zero = "(%s = 0)" % b_val
            any_null = "(%s IS NULL OR %s IS NULL)" % (a_val, b_val)
            bad_div = "(%s OR %s OR %s OR %s OR %s OR %s OR %s)" % (
                miss_b, a_h, b_h, mismatch_hn, any_null, is_zero, prec_bad)
            reason_expr = (
                "(CASE "
                "WHEN %s THEN 'no ' || COALESCE(quote(a.\"derpish gk_v\"), 'key') || ' to divide by' "
                "WHEN %s THEN COALESCE(%s, 'held') "
                "WHEN %s THEN COALESCE(%s, 'held') "
                "WHEN %s THEN 'different missing counts in divide each' "
                "WHEN %s THEN 'nothing on one side of divided by' "
                "WHEN %s THEN 'divided by zero' "
                "WHEN %s THEN 'divided by integer outside 2^53 range' "
                "END)"
                % (miss_b, a_h, a_r, b_h, b_r, mismatch_hn, any_null, is_zero, prec_bad)
            )
            counted_hn = (
                "(CASE WHEN NOT (%s OR %s) AND %s > 0 AND %s = %s THEN %s ELSE 0 END)"
                % (miss_b, mismatch_hn, a_hn, a_hn, b_hn, a_hn)
            )
            res_cte = self._add_cte(
                'SELECT a."derpish gid", a."derpish gk_v", a."derpish gk_h", a."derpish gk_r", a."derpish gk_e", '
                '(CASE WHEN %s THEN NULL ELSE %s END) AS "derpish gv", '
                '(CASE WHEN %s THEN 1 END) AS "derpish gh", '
                '%s AS "derpish gr", NULL AS "derpish ge", '
                '%s AS "derpish g_held_n", 0 AS "derpish g_empty" '
                'FROM %s AS a LEFT JOIN %s AS b ON %s'
                % (bad_div, div_expr, bad_div, reason_expr, counted_hn, _q(a_grp.s_cte), _q(b_grp.s_cte), join_on)
            )
            return _TGroupResult(
                res_cte,
                _TScalar('s."derpish gv"', '(s."derpish gh" IS NOT NULL)', 's."derpish gr"', 's."derpish ge"'),
                held=_sql_any_pred([a_grp.held, b_grp.held]),
                reason=_sql_coalesce([a_grp.reason, b_grp.reason]),
                eager=_sql_coalesce([a_grp.eager, b_grp.eager]),
                counted_cols=("derpish g_held_n", "derpish g_empty"),
            )

        if word in ("first group", "last group"):
            if self.depth > 0 or self.gid:
                raise NoSQL("nested %s has no SQL yet (%s)" % (word, program))
            grp = self._eval_arg(args[0], "groups", frames)
            val_sc = self._eval_arg(args[1], "thing", frames)
            if not isinstance(val_sc, _TScalar):
                raise NoSQL("%s expects a scalar value in SQL (%s)" % (word, program))
            if isinstance(grp, _TGroups):
                src_cte = grp.groups_cte
            elif isinstance(grp, _TGroupResult):
                src_cte = grp.s_cte
            else:
                raise NoSQL("%s expects grouped rows in SQL (%s)" % (word, program))
            direction = "ASC" if word == "first group" else "DESC"
            sj = self._s_join("g", val_sc.val, val_sc.held, val_sc.reason, val_sc.eager)
            v_expr = ("(CASE WHEN %s THEN NULL ELSE %s END)" % (val_sc.held, val_sc.val)) if val_sc.held else val_sc.val
            h_expr = ("(CASE WHEN %s THEN 1 END)" % val_sc.held) if val_sc.held else "NULL"
            r_expr = val_sc.reason if val_sc.reason is not None else "NULL"
            e_expr = val_sc.eager if val_sc.eager is not None else "NULL"
            res_cte = self._add_cte(
                'SELECT g."derpish gid", g."derpish gk_v", g."derpish gk_h", g."derpish gk_r", g."derpish gk_e", '
                '%s AS "derpish gv", %s AS "derpish gh", %s AS "derpish gr", %s AS "derpish ge", '
                '0 AS "derpish g_held_n", 0 AS "derpish g_empty" '
                'FROM (SELECT "derpish gid", "derpish gk_v", "derpish gk_h", "derpish gk_r", "derpish gk_e" '
                'FROM %s ORDER BY "derpish gid" %s LIMIT 1) AS g%s'
                % (v_expr, h_expr, r_expr, e_expr, _q(src_cte), direction, sj)
            )
            return _TGroupResult(
                res_cte,
                _TScalar('s."derpish gv"', '(s."derpish gh" IS NOT NULL)', 's."derpish gr"', 's."derpish ge"'),
                held=grp.held, reason=grp.reason, eager=grp.eager,
                counted_cols=("derpish g_held_n", "derpish g_empty"),
            )

        if word == "total of":
            if self.depth > 0 or self.gid:
                raise NoSQL("nested total of has no SQL yet (%s)" % program)
            grp = self._eval_arg(args[0], "groups", frames)
            if not isinstance(grp, _TGroupResult):
                raise NoSQL("total of expects a grouped summary in SQL (%s)" % program)
            gv = grp.scalar.val.replace("s.", "g.")
            gh = grp.scalar.held.replace("s.", "g.") if grp.scalar.held else "0"
            g_hn = ('g."%s"' % grp.counted_cols[0]) if grp.counted_cols else "0"
            g_emp = ('g."%s"' % grp.counted_cols[1]) if grp.counted_cols else "0"
            is_active = "(%s = 0 AND NOT (%s) AND %s IS NOT NULL)" % (g_emp, gh, gv)
            is_int = "(%s AND typeof(%s) = 'integer')" % (is_active, gv)
            is_fin_real = "(%s AND typeof(%s) = 'real' AND %s > -9e999 AND %s < 9e999)" % (is_active, gv, gv, gv)
            extra_miss = "(CASE WHEN %s = 0 AND ((%s) OR %s IS NULL) THEN 1 ELSE 0 END)" % (g_emp, gh, gv)
            agg_cte = self._add_cte(
                "SELECT "
                "COALESCE(SUM(%s + %s), 0) AS total_held_n, "
                "COALESCE(SUM(CASE WHEN %s THEN %s / 1000000000 ELSE 0 END), 0) AS s_hi, "
                "COALESCE(SUM(CASE WHEN %s THEN %s - (%s / 1000000000) * 1000000000 ELSE 0 END), 0) AS s_lo, "
                "COALESCE(MAX(CASE WHEN %s THEN 1 ELSE 0 END), 0) AS has_real, "
                "COALESCE(SUM(CASE WHEN %s THEN CAST(%s AS REAL) WHEN %s THEN %s ELSE 0.0 END), 0.0) AS r_sum "
                "FROM %s AS g"
                % (g_hn, extra_miss, is_int, gv, is_int, gv, gv, is_fin_real, is_int, gv, is_fin_real, gv, _q(grp.s_cte))
            )
            norm_cte = self._add_cte(
                "SELECT total_held_n, has_real, r_sum, "
                "(s_hi + (s_lo / 1000000000)) AS q0, "
                "(s_lo - (s_lo / 1000000000) * 1000000000) AS r0 FROM %s" % _q(agg_cte)
            )
            adj_cte = self._add_cte(
                "SELECT total_held_n, has_real, r_sum, "
                "(CASE WHEN q0 > 0 AND r0 < 0 THEN q0 - 1 WHEN q0 < 0 AND r0 > 0 THEN q0 + 1 ELSE q0 END) AS q, "
                "(CASE WHEN q0 > 0 AND r0 < 0 THEN r0 + 1000000000 WHEN q0 < 0 AND r0 > 0 THEN r0 - 1000000000 ELSE r0 END) AS r "
                "FROM %s" % _q(norm_cte)
            )
            fits_i64 = (
                "((q > -9223372036 AND q < 9223372036) "
                "OR (q = 9223372036 AND r <= 854775807) "
                "OR (q = -9223372036 AND r >= -854775808))"
            )
            fits = "(CASE WHEN has_real = 0 THEN %s ELSE (r_sum > -9e999 AND r_sum < 9e999) END)" % fits_i64
            num_val = "(CASE WHEN has_real = 1 THEN r_sum ELSE (q * 1000000000 + r) END)"
            val = (
                "(SELECT CASE WHEN NOT %s THEN NULL "
                "WHEN total_held_n > 0 THEN json_object('value', %s, 'held', total_held_n) "
                "ELSE %s END FROM %s)" % (fits, num_val, num_val, _q(adj_cte))
            )
            h_col = "(SELECT CASE WHEN NOT %s THEN 1 END FROM %s)" % (fits, _q(adj_cte))
            r_col = "(SELECT CASE WHEN NOT %s THEN 'total of outside numeric range' END FROM %s)" % (fits, _q(adj_cte))
            return self._bind_scalar(val, h_col, r_col, None, False)

        # Table / list operations
        if word == "count":
            rel = self._eval_arg(args[0], "list", frames)
            if not isinstance(rel, _TRel):
                raise NoSQL("count expects a table/list in %s" % program)
            alias = rel.alias or self.next_alias()
            q = "(SELECT COUNT(*) FROM %s)" % self._from_rel_scoped(rel, alias)
            got = self._wrap_rel_hold(rel, q, None, None, None, False)
            if word in ("any where", "every where"):
                got.boolean = "1"
            return got

        if word in ("count where", "any where", "every where"):
            rel = self._eval_arg(args[0], "list", frames)
            prog_name = args[1]
            if not isinstance(rel, _TRel):
                raise NoSQL("%s expects a table/list in %s" % (word, program))
            alias = rel.alias or self.next_alias()
            layers = [] if self.depth == 0 else None
            prev_rl = self.row_layers
            self.row_layers = (layers, alias) if layers is not None else None
            self.depth += 1
            try:
                pred = self._apply_prog_to_item(prog_name, self._item_for_rel(rel, alias), frames)
            finally:
                self.depth -= 1
                self.row_layers = prev_rl
            if not isinstance(pred, _TScalar):
                raise NoSQL("%s predicate %s must return a scalar" % (word, prog_name))
            if layers:
                cur_cte, cur_where = self._emit_row_layers(rel, alias, layers)
                cur_rel = _TRel(rel.kind, cur_cte, alias=alias, where=cur_where,
                                held=rel.held, reason=rel.reason, eager=rel.eager)
            else:
                cur_rel = rel
            ok_cond = self._truthy(pred)
            if word == "count where":
                cond = self._rel_cond(cur_rel, alias, ok_cond)
                sj = self._s_join(alias, cond) if self.depth > 0 else ""
                q = "(SELECT COUNT(*) FROM %s AS %s%s WHERE %s)" % (_q(cur_rel.cte), alias, sj, cond)
            elif word == "any where":
                cond = self._rel_cond(cur_rel, alias, ok_cond)
                sj = self._s_join(alias, cond) if self.depth > 0 else ""
                q = "(EXISTS (SELECT 1 FROM %s AS %s%s WHERE %s))" % (_q(cur_rel.cte), alias, sj, cond)
            else:
                bad = "(NOT (%s))" % ok_cond
                cond = self._rel_cond(cur_rel, alias, bad)
                sj = self._s_join(alias, cond) if self.depth > 0 else ""
                q = "(NOT EXISTS (SELECT 1 FROM %s AS %s%s WHERE %s))" % (_q(cur_rel.cte), alias, sj, cond)
            # All three predicates visit every item, even after EXISTS is
            # settled. Ordinary holds count as false. The first eager error
            # in list order invalidates the entire answer.
            cur_rel = self._with_item_errors(cur_rel, alias, cur_rel.cte, cur_rel.where, pred.eager)
            got = self._wrap_rel_hold(cur_rel, q, None, None, None, False)
            if word in ("any where", "every where"):
                got.boolean = "1"
            return got

        if word == "each":
            if self.depth > 0:
                raise NoSQL("nested each inside a correlated row loop has no SQL yet (%s)" % program)
            rel = self._eval_arg(args[0], "list", frames)
            prog_name = args[1]
            if not isinstance(rel, _TRel):
                raise NoSQL("each expects a table/list in %s" % program)
            alias = rel.alias or self.next_alias()
            layers = []
            self.row_layers = (layers, alias)
            self.depth += 1
            try:
                out = self._apply_prog_to_item(prog_name, self._item_for_rel(rel, alias), frames)
                out_row = _as_trow(out)
                if out_row is not None:
                    out = self._trow_serialize_json(out_row, program, allow_missing_cols_hold=False)
                elif isinstance(out, _TJsonMixed):
                    out = self._resolve_tmixed_top_level(out, program)
            finally:
                self.depth -= 1
                self.row_layers = None
            if not isinstance(out, _TScalar):
                raise NoSQL("each(%s) must produce a scalar per item in SQL" % prog_name)
            cur_cte, cur_where = self._emit_row_layers(rel, alias, layers)
            rel = self._with_item_errors(rel, alias, cur_cte, cur_where, out.eager)
            gid_sel = ('%s."derpish gid", ' % alias) if self.gid else ""
            ord_col = '%s."derpish ord"' % alias if rel.kind == "row" else "%s.ord" % alias
            r_expr = out.reason if out.reason is not None else "NULL"
            e_expr = out.eager if out.eager is not None else "NULL"
            sj = self._s_join(alias, out.val, out.held, r_expr, e_expr, cur_where)
            from_sql = ("%s AS %s%s WHERE %s" % (_q(cur_cte), alias, sj, cur_where)) if cur_where else ("%s AS %s%s" % (_q(cur_cte), alias, sj))
            if out.held is None:
                body = "SELECT %s%s AS ord, %s AS v, NULL AS h, %s AS r, %s AS e FROM %s" % (
                    gid_sel, ord_col, out.val, r_expr, e_expr, from_sql)
            else:
                body = "SELECT %s%s AS ord, (CASE WHEN %s THEN NULL ELSE %s END) AS v, (CASE WHEN %s THEN 1 END) AS h, %s AS r, %s AS e FROM %s" % (
                    gid_sel, ord_col, out.held, out.val, out.held, r_expr, e_expr, from_sql)
            boolean = _list_boolean(out.boolean)
            return _TRel("scalar", self._add_cte(body), held=rel.held, reason=rel.reason,
                         eager=rel.eager, boolean=boolean)

        if word == "keep":
            rel = self._eval_arg(args[0], "list", frames)
            prog_name = args[1]
            if not isinstance(rel, _TRel):
                raise NoSQL("keep expects a table/list in %s" % program)
            alias = rel.alias or self.next_alias()
            layers = [] if self.depth == 0 else None
            prev_rl = self.row_layers
            self.row_layers = (layers, alias) if layers is not None else None
            self.depth += 1
            try:
                pred = self._apply_prog_to_item(prog_name, self._item_for_rel(rel, alias), frames)
            finally:
                self.depth -= 1
                self.row_layers = prev_rl
            if not isinstance(pred, _TScalar):
                raise NoSQL("keep predicate %s must return a scalar" % prog_name)
            if self.depth > 0:
                rel = self._with_item_errors(rel, alias, rel.cte, rel.where, pred.eager)
                cond = ("(%s) AND (%s)" % (rel.where, self._truthy(pred))) if rel.where else self._truthy(pred)
                return _TRel(rel.kind, rel.cte, alias=alias, where=cond, held=rel.held, reason=rel.reason, eager=rel.eager, boolean=rel.boolean)
            cur_cte, cur_where = self._emit_row_layers(rel, alias, layers)
            rel = self._with_item_errors(rel, alias, cur_cte, cur_where, pred.eager)
            cond = ("(%s) AND (%s)" % (cur_where, self._truthy(pred))) if cur_where else self._truthy(pred)
            sj = self._s_join(alias, cond)
            gid_sel = ('%s."derpish gid", ' % alias) if self.gid else ""
            if rel.kind == "scalar":
                body = "SELECT %s%s.ord, %s.v, %s.h, %s.r, %s.e FROM %s AS %s%s WHERE %s" % (
                    gid_sel, alias, alias, alias, alias, alias, _q(cur_cte), alias, sj, cond)
                return _TRel("scalar", self._add_cte(body), held=rel.held, reason=rel.reason, eager=rel.eager, boolean=rel.boolean)
            def row_keep_body(a=alias, c=cur_cte, w=cond, j=sj, g=self.gid):
                cols = (['%s."derpish gid"' % a] if g else []) + ['%s."derpish ord"' % a] + [
                    "%s.%s" % (a, _q(ca)) for ca in self.inputs.values()]
                return "SELECT %s FROM %s AS %s%s WHERE %s" % (", ".join(cols), _q(c), a, j, w)
            return _TRel("row", self._add_cte(row_keep_body), held=rel.held, reason=rel.reason, eager=rel.eager, boolean=rel.boolean)

        if word == "without repeats":
            if self.depth > 0:
                raise NoSQL("without repeats inside a correlated row loop has no SQL yet (%s)" % program)
            rel = self._eval_arg(args[0], "list", frames)
            if not isinstance(rel, _TRel) or rel.kind != "scalar":
                raise NoSQL("without repeats requires a scalar list in SQL (%s)" % program)
            alias = rel.alias or self.next_alias()
            gid_sel = '"derpish gid", ' if self.gid else ""
            gid_part = 'PARTITION BY "derpish gid" ' if self.gid else ""
            v_ord_expr = _sql_unicode_key("v")
            body = (
                "SELECT %sROW_NUMBER() OVER ("
                "%sORDER BY (h IS NOT NULL) ASC, _v_ord COLLATE BINARY ASC, first_ord ASC"
                ") AS ord, v, h, r, e FROM ("
                "SELECT %sfirst_ord, v, h, r, e, CASE WHEN h IS NULL THEN %s END AS _v_ord FROM ("
                "SELECT %sMIN(ord) AS first_ord, v, h, r, e FROM %s "
                "GROUP BY %stypeof(v), (+v) COLLATE BINARY, (h IS NOT NULL), (+r) COLLATE BINARY, (+e) COLLATE BINARY"
                "))" % (gid_sel, gid_part, gid_sel, v_ord_expr, gid_sel, self._from_rel(rel, alias), gid_sel)
            )
            return _TRel("scalar", self._add_cte(body), held=rel.held, reason=rel.reason, eager=rel.eager, boolean=rel.boolean)

        if word == "in order of":
            if self.depth > 0:
                raise NoSQL("in order of inside a correlated row loop has no SQL yet (%s)" % program)
            rel = self._eval_arg(args[0], "list", frames)
            prog_name = args[1]
            if not isinstance(rel, _TRel):
                raise NoSQL("in order of expects a table/list in %s" % program)
            alias = rel.alias or self.next_alias()
            layers = []
            self.row_layers = (layers, alias)
            self.depth += 1
            try:
                key_sc = self._apply_prog_to_item(prog_name, self._item_for_rel(rel, alias), frames)
            finally:
                self.depth -= 1
                self.row_layers = None
            if not isinstance(key_sc, _TScalar):
                raise NoSQL("in order of key %s must return a scalar" % prog_name)
            cur_cte, cur_where = self._emit_row_layers(rel, alias, layers)
            rel = self._with_item_errors(rel, alias, cur_cte, cur_where, key_sc.eager)
            kh_expr = ("(CASE WHEN %s THEN 1 END)" % key_sc.held) if key_sc.held else "NULL"
            sj = self._s_join(alias, key_sc.val, kh_expr, cur_where)
            from_sql = ("%s AS %s%s WHERE %s" % (_q(cur_cte), alias, sj, cur_where)) if cur_where else ("%s AS %s%s" % (_q(cur_cte), alias, sj))
            gid_part = 'PARTITION BY "derpish gid" ' if self.gid else ""
            kv_ord_expr = _sql_unicode_key("kv")
            if rel.kind == "scalar":
                gid_out = '"derpish gid", ' if self.gid else ""
                gid_in = ('%s."derpish gid", ' % alias) if self.gid else ""
                body = (
                    "SELECT %sROW_NUMBER() OVER ("
                    "%sORDER BY (kh IS NOT NULL) ASC, _kv_ord COLLATE BINARY ASC, ord ASC"
                    ") AS ord, v, h, r, e FROM ("
                    "SELECT %sord, v, h, r, e, kh, CASE WHEN kh IS NULL THEN %s END AS _kv_ord FROM ("
                    "SELECT %s%s.ord, %s.v, %s.h, %s.r, %s.e, %s AS kv, %s AS kh FROM %s))"
                    % (gid_out, gid_part, gid_out, kv_ord_expr, gid_in, alias, alias, alias, alias, alias, key_sc.val, kh_expr, from_sql)
                )
                return _TRel("scalar", self._add_cte(body), held=rel.held, reason=rel.reason, eager=rel.eager, boolean=rel.boolean)
            # Row relation: defer column projection until self.inputs is finalized.
            def row_order_body(a=alias, kv=key_sc.val, kh=kh_expr, fsql=from_sql, g=self.gid, kvo=kv_ord_expr):
                gid_out = '"derpish gid", ' if g else ""
                gid_in = ('%s."derpish gid", ' % a) if g else ""
                gid_p = 'PARTITION BY "derpish gid" ' if g else ""
                cols = [_q(col_alias) for col_alias in self.inputs.values()]
                proj_outer = (", " + ", ".join(cols)) if cols else ""
                proj_inner = (", " + ", ".join("%s.%s" % (a, c) for c in cols)) if cols else ""
                return (
                    'SELECT %sROW_NUMBER() OVER ('
                    '%sORDER BY (kh IS NOT NULL) ASC, _kv_ord COLLATE BINARY ASC, "derpish ord" ASC'
                    ') AS "derpish ord"%s FROM ('
                    'SELECT %s"derpish ord"%s, kh, CASE WHEN kh IS NULL THEN %s END AS _kv_ord FROM ('
                    'SELECT %s%s."derpish ord"%s, %s AS kv, %s AS kh FROM %s))'
                    % (gid_out, gid_p, proj_outer, gid_out, proj_outer, kvo, gid_in, a, proj_inner, kv, kh, fsql)
                )
            return _TRel("row", self._add_cte(row_order_body), held=rel.held, reason=rel.reason, eager=rel.eager, boolean=rel.boolean)

        if word == "not in":
            if self.depth > 0:
                raise NoSQL("not in inside a correlated row loop has no SQL yet (%s)" % program)
            a_rel = self._eval_arg(args[0], "list", frames)
            b_rel = self._eval_arg(args[1], "list", frames)
            if not (isinstance(a_rel, _TRel) and isinstance(b_rel, _TRel) and a_rel.kind == "scalar" and b_rel.kind == "scalar"):
                raise NoSQL("not in requires two scalar lists in SQL (%s)" % program)
            aa, ba = a_rel.alias or self.next_alias(), b_rel.alias or self.next_alias()
            gid_match = ('%s."derpish gid" = %s."derpish gid" AND (' % (aa, ba)) if self.gid else "("
            anti = (
                "NOT EXISTS (SELECT 1 FROM %s WHERE %s"
                "(%s.h IS NOT NULL AND %s.h IS NOT NULL AND (+%s.r) COLLATE BINARY IS (+%s.r) COLLATE BINARY) OR "
                "(%s.h IS NULL AND %s.h IS NULL AND typeof(%s.v) = typeof(%s.v) "
                "AND (+%s.v) COLLATE BINARY IS (+%s.v) COLLATE BINARY)))"
                % (self._from_rel(b_rel, ba), gid_match, aa, ba, aa, ba, aa, ba, aa, ba, aa, ba)
            )
            cond = ("(%s) AND %s" % (a_rel.where, anti)) if a_rel.where else anti
            gid_sel = ('%s."derpish gid", ' % aa) if self.gid else ""
            body = "SELECT %s%s.ord, %s.v, %s.h, %s.r, %s.e FROM %s AS %s WHERE %s" % (
                gid_sel, aa, aa, aa, aa, aa, _q(a_rel.cte), aa, cond)
            hp = _sql_any_pred([a_rel.held, b_rel.held])
            r_col = _sql_coalesce([a_rel.reason, b_rel.reason])
            e_col = _sql_coalesce([a_rel.eager, b_rel.eager])
            return _TRel("scalar", self._add_cte(body), held=hp, reason=r_col, eager=e_col, boolean=a_rel.boolean)

        if word == "count different":
            rel = self._eval_arg(args[0], "list", frames)
            if not isinstance(rel, _TRel) or rel.kind != "scalar":
                raise NoSQL("count different requires a scalar list in SQL (%s)" % program)
            alias = rel.alias or self.next_alias()
            q = "(SELECT COUNT(*) FROM (SELECT 1 FROM %s GROUP BY typeof(v), (+v) COLLATE BINARY, (h IS NOT NULL), (+r) COLLATE BINARY))" % (
                self._from_rel_scoped(rel, alias))
            got = self._wrap_rel_hold(rel, q, None, None, None, False)
            if word in ("any where", "every where"):
                got.boolean = "1"
            return got

        if word in ("first of", "last of"):
            rel = self._eval_arg(args[0], "list", frames)
            if not isinstance(rel, _TRel):
                raise NoSQL("%s requires a list in SQL (%s)" % (word, program))
            if rel.kind == "row":
                if self.depth > 0 or self.gid:
                    raise NoSQL("%s on rows inside a loop or group has no SQL yet (%s)" % (word, program))
                alias = rel.alias or self.next_alias()
                direction = "ASC" if word == "first of" else "DESC"
                empty_msg = _sql_lit("nothing to take the %s of" % ("first" if word == "first of" else "last"))
                from_sql = self._from_rel(rel, alias)
                def pick_row_body(a=alias, fsql=from_sql, d=direction):
                    cols = ['%s."derpish ord"' % a] + ["%s.%s" % (a, _q(ca)) for ca in self.inputs.values()]
                    return 'SELECT %s FROM %s ORDER BY %s."derpish ord" %s LIMIT 1' % (", ".join(cols), fsql, a, d)
                row_cte = self._add_cte(pick_row_body)
                not_exists = "(NOT EXISTS (SELECT 1 FROM %s))" % _q(row_cte)
                if rel.held:
                    h_col = "(CASE WHEN %s OR %s THEN 1 END)" % (rel.held, not_exists)
                    r_col = "(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (rel.held, rel.reason or "NULL", not_exists, empty_msg)
                    e_col = rel.eager
                else:
                    h_col = "(CASE WHEN %s THEN 1 END)" % not_exists
                    r_col = "(CASE WHEN %s THEN %s END)" % (not_exists, empty_msg)
                    e_col = None
                hold_sc = self._bind_scalar("NULL", h_col, r_col, e_col, False)
                return _TSelectedRow(row_cte, held=hold_sc.held, reason=hold_sc.reason, eager=hold_sc.eager)
            if rel.kind != "scalar":
                raise NoSQL("%s requires a scalar list in SQL (%s)" % (word, program))
            alias = rel.alias or self.next_alias()
            from_sql = self._from_rel_scoped(rel, alias)
            direction = "ASC" if word == "first of" else "DESC"
            empty_msg = _sql_lit("nothing to take the %s of" % ("first" if word == "first of" else "last"))
            exists_q = "EXISTS (SELECT 1 FROM %s)" % from_sql
            pick = lambda col: "(SELECT %s.%s FROM %s ORDER BY %s.ord %s LIMIT 1)" % (alias, col, from_sql, alias, direction)
            val = "(CASE WHEN %s THEN %s END)" % (exists_q, pick("v"))
            h_col = "(CASE WHEN NOT %s THEN 1 ELSE %s END)" % (exists_q, pick("h"))
            r_col = "(CASE WHEN NOT %s THEN %s ELSE %s END)" % (exists_q, empty_msg, pick("r"))
            e_col = "(CASE WHEN %s THEN %s END)" % (exists_q, pick("e"))
            result = self._wrap_rel_hold(rel, val, h_col, r_col, e_col, False)
            result.boolean = rel.boolean
            return result

        if word in ("smallest of", "largest of"):
            rel = self._eval_arg(args[0], "list", frames)
            if not isinstance(rel, _TRel) or rel.kind != "scalar":
                raise NoSQL("%s requires a scalar list in SQL (%s)" % (word, program))
            alias = rel.alias or self.next_alias()
            from_sql = self._from_rel_scoped(rel, alias)
            what = "smallest" if word == "smallest of" else "largest"
            direction = "ASC" if word == "smallest of" else "DESC"
            empty_msg = _sql_lit("nothing to take the %s of" % what)
            miss_msg = _sql_lit("a missing one, so the %s is not known" % what)
            exists_q = "EXISTS (SELECT 1 FROM %s)" % from_sql
            bad_where = "(%s.h IS NOT NULL OR %s.v IS NULL)" % (alias, alias)
            bad_cond = self._rel_cond(rel, alias, bad_where)
            has_bad = "EXISTS (SELECT 1 FROM %s AS %s WHERE %s)" % (_q(rel.cte), alias, bad_cond)
            reason = "CASE WHEN %s.h IS NOT NULL THEN %s.r ELSE %s END" % (alias, alias, miss_msg)
            bad_r = _group_reasons(reason, _q(rel.cte), alias, bad_cond)
            bad_e = ("(SELECT %s.e FROM %s AS %s WHERE %s ORDER BY %s.ord ASC LIMIT 1)"
                     % (alias, _q(rel.cte), alias, bad_cond, alias))
            val = "(CASE WHEN %s AND NOT %s THEN (SELECT %s.v FROM %s ORDER BY %s %s, %s.ord ASC LIMIT 1) END)" % (
                exists_q, has_bad, alias, from_sql, _sql_unicode_key(alias + ".v"), direction, alias)
            h_col = "(CASE WHEN NOT %s OR %s THEN 1 END)" % (exists_q, has_bad)
            r_col = "(CASE WHEN NOT %s THEN %s WHEN %s THEN %s END)" % (exists_q, empty_msg, has_bad, bad_r)
            e_col = "(CASE WHEN %s THEN %s END)" % (has_bad, bad_e)
            result = self._wrap_rel_hold(rel, val, h_col, r_col, e_col, False)
            result.boolean = rel.boolean
            return result

        if word == "add up":
            rel = self._eval_arg(args[0], "list", frames)
            if not isinstance(rel, _TRel) or rel.kind != "scalar":
                raise NoSQL("add up requires a scalar list in SQL (%s)" % program)
            alias = rel.alias or self.next_alias()
            from_sql = self._from_rel_scoped(rel, alias)
            c = "%s.v" % alias
            shown = (
                "(CASE WHEN typeof(%s) = 'text' AND instr(%s, char(0)) > 0 "
                "THEN 'text hex ' || hex(%s) ELSE quote(%s) END)" % (c, c, c, c)
            )
            is_int = "(%s.h IS NULL AND typeof(%s) = 'integer')" % (alias, c)
            is_fin_real = "(%s.h IS NULL AND typeof(%s) = 'real' AND %s > -9e999 AND %s < 9e999)" % (alias, c, c, c)
            is_bad = "(NOT (%s OR %s))" % (is_int, is_fin_real)
            bad_reason = (
                "(CASE "
                "WHEN %s.h IS NOT NULL THEN %s.r "
                "WHEN %s IS NULL THEN 'a missing value in add up' "
                "WHEN typeof(%s) = 'real' THEN %s || ' is not a finite number' "
                "ELSE %s || ' is not a number' "
                "END)" % (alias, alias, c, c, shown, shown)
            )
            bad_cond = self._rel_cond(rel, alias, is_bad)
            has_bad = "EXISTS (SELECT 1 FROM %s AS %s WHERE %s)" % (_q(rel.cte), alias, bad_cond)
            bad_r = _group_reasons(bad_reason, _q(rel.cte), alias, bad_cond)
            bad_e = ("(SELECT %s.e FROM %s AS %s WHERE %s ORDER BY %s.ord ASC LIMIT 1)"
                     % (alias, _q(rel.cte), alias, bad_cond, alias))
            fits_i64 = (
                "((q > -9223372036 AND q < 9223372036) "
                "OR (q = 9223372036 AND r <= 854775807) "
                "OR (q = -9223372036 AND r >= -854775808))"
            )
            if self.depth == 0 and not self.gid:
                raw_cte = self._add_cte(
                    "SELECT %s.ord AS ord, ROW_NUMBER() OVER (ORDER BY %s.ord ASC) AS rn, "
                    "(CASE WHEN %s THEN %s / 1000000000 ELSE 0 END) AS hi, "
                    "(CASE WHEN %s THEN %s - (%s / 1000000000) * 1000000000 ELSE 0 END) AS lo, "
                    "(CASE WHEN %s THEN 1 ELSE 0 END) AS is_real, "
                    "(CASE WHEN %s THEN CAST(%s AS REAL) WHEN %s THEN %s ELSE 0.0 END) AS rv "
                    "FROM %s"
                    % (alias, alias, is_int, c, is_int, c, c, is_fin_real, is_int, c, is_fin_real, c, from_sql)
                )
                agg_cte = self._add_cte(
                    "SELECT "
                    "COALESCE(SUM(hi), 0) AS s_hi, "
                    "COALESCE(SUM(lo), 0) AS s_lo, "
                    "COALESCE(MAX(is_real), 0) AS has_real, "
                    "MIN(CASE WHEN is_real = 1 THEN rn END) AS first_real_rn "
                    "FROM %s" % _q(raw_cte)
                )
                norm_cte = self._add_cte(
                    "SELECT has_real, first_real_rn, "
                    "(s_hi + (s_lo / 1000000000)) AS q0, "
                    "(s_lo - (s_lo / 1000000000) * 1000000000) AS r0 "
                    "FROM %s" % _q(agg_cte)
                )
                adj_cte = self._add_cte(
                    "SELECT has_real, first_real_rn, "
                    "(CASE WHEN q0 > 0 AND r0 < 0 THEN q0 - 1 WHEN q0 < 0 AND r0 > 0 THEN q0 + 1 ELSE q0 END) AS q, "
                    "(CASE WHEN q0 > 0 AND r0 < 0 THEN r0 + 1000000000 WHEN q0 < 0 AND r0 > 0 THEN r0 - 1000000000 ELSE r0 END) AS r "
                    "FROM %s" % _q(norm_cte)
                )
                # For mixed integer + real inputs, preserve the exact integer subtotal before the first finite real item
                # and then sum remaining items in ord ASC order.
                pre_cte = self._add_cte(
                    "SELECT "
                    "COALESCE(SUM(CASE WHEN a.first_real_rn IS NOT NULL AND t.rn < a.first_real_rn THEN t.hi ELSE 0 END), 0) AS p_hi, "
                    "COALESCE(SUM(CASE WHEN a.first_real_rn IS NOT NULL AND t.rn < a.first_real_rn THEN t.lo ELSE 0 END), 0) AS p_lo "
                    "FROM %s AS t CROSS JOIN %s AS a" % (_q(raw_cte), _q(adj_cte))
                )
                pnorm_cte = self._add_cte(
                    "SELECT (p_hi + (p_lo / 1000000000)) AS pq0, "
                    "(p_lo - (p_lo / 1000000000) * 1000000000) AS pr0 FROM %s" % _q(pre_cte)
                )
                padj_cte = self._add_cte(
                    "SELECT "
                    "(CASE WHEN pq0 > 0 AND pr0 < 0 THEN pq0 - 1 WHEN pq0 < 0 AND pr0 > 0 THEN pq0 + 1 ELSE pq0 END) AS pq, "
                    "(CASE WHEN pq0 > 0 AND pr0 < 0 THEN pr0 + 1000000000 WHEN pq0 < 0 AND pr0 > 0 THEN pr0 - 1000000000 ELSE pr0 END) AS pr "
                    "FROM %s" % _q(pnorm_cte)
                )
                rsum_cte = self._add_cte(
                    "SELECT COALESCE(SUM(_rv), 0.0) AS r_sum FROM ("
                    "SELECT 0 AS _rn, (CAST(pq AS REAL) * 1000000000.0 + CAST(pr AS REAL)) AS _rv FROM %s "
                    "UNION ALL "
                    "SELECT t.rn AS _rn, t.rv AS _rv FROM %s AS t CROSS JOIN %s AS a "
                    "WHERE a.first_real_rn IS NOT NULL AND t.rn >= a.first_real_rn "
                    "ORDER BY _rn ASC)"
                    % (_q(padj_cte), _q(raw_cte), _q(adj_cte))
                )
                res_cte = self._add_cte(
                    "SELECT a.has_real, a.q, a.r, r.r_sum, "
                    "(CASE WHEN a.has_real = 0 THEN %s ELSE (r.r_sum > -9e999 AND r.r_sum < 9e999) END) AS fits "
                    "FROM %s AS a CROSS JOIN %s AS r" % (fits_i64, _q(adj_cte), _q(rsum_cte))
                )
                ovf = "(SELECT NOT fits FROM %s)" % _q(res_cte)
                ovf_r = (
                    "(SELECT CASE WHEN has_real = 0 THEN 'add up outside 64-bit integer range' "
                    "ELSE 'add up outside finite range' END FROM %s)" % _q(res_cte)
                )
                val = (
                    "(CASE WHEN NOT %s THEN (SELECT CASE "
                    "WHEN NOT fits THEN NULL "
                    "WHEN has_real = 1 THEN r_sum "
                    "ELSE (q * 1000000000 + r) END FROM %s) END)"
                    % (has_bad, _q(res_cte))
                )
                h_col = "(CASE WHEN %s OR %s THEN 1 END)" % (has_bad, ovf)
                r_col = "(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (has_bad, bad_r, ovf, ovf_r)
                e_col = "(CASE WHEN %s THEN %s END)" % (has_bad, bad_e)
                return self._wrap_rel_hold(rel, val, h_col, r_col, e_col, False)
            # Correlated row-loop fallback: exact base-10^9 limbs for integers and ordered sum for reals.
            s_hi_q = "COALESCE((SELECT SUM(CASE WHEN %s THEN %s / 1000000000 ELSE 0 END) FROM %s), 0)" % (is_int, c, from_sql)
            s_lo_q = "COALESCE((SELECT SUM(CASE WHEN %s THEN %s - (%s / 1000000000) * 1000000000 ELSE 0 END) FROM %s), 0)" % (is_int, c, c, from_sql)
            has_real_q = "COALESCE((SELECT MAX(CASE WHEN %s THEN 1 ELSE 0 END) FROM %s), 0)" % (is_fin_real, from_sql)
            r_sum_q = "COALESCE((SELECT SUM(CASE WHEN %s THEN CAST(%s AS REAL) WHEN %s THEN %s ELSE 0.0 END) FROM %s), 0.0)" % (
                is_int, c, is_fin_real, c, from_sql)
            norm_sub = (
                "(SELECT has_real, r_sum, "
                "(CASE WHEN q0 > 0 AND r0 < 0 THEN q0 - 1 WHEN q0 < 0 AND r0 > 0 THEN q0 + 1 ELSE q0 END) AS q, "
                "(CASE WHEN q0 > 0 AND r0 < 0 THEN r0 + 1000000000 WHEN q0 < 0 AND r0 > 0 THEN r0 - 1000000000 ELSE r0 END) AS r "
                "FROM (SELECT %s AS has_real, %s AS r_sum, "
                "(s_hi + (s_lo / 1000000000)) AS q0, "
                "(s_lo - (s_lo / 1000000000) * 1000000000) AS r0 "
                "FROM (SELECT %s AS s_hi, %s AS s_lo)))"
                % (has_real_q, r_sum_q, s_hi_q, s_lo_q)
            )
            ovf = "(SELECT CASE WHEN has_real = 0 THEN NOT %s ELSE NOT (r_sum > -9e999 AND r_sum < 9e999) END FROM %s)" % (fits_i64, norm_sub)
            ovf_r = "(SELECT CASE WHEN has_real = 0 THEN 'add up outside 64-bit integer range' ELSE 'add up outside finite range' END FROM %s)" % norm_sub
            val = (
                "(CASE WHEN NOT %s THEN (SELECT CASE "
                "WHEN has_real = 0 THEN (CASE WHEN %s THEN (q * 1000000000 + r) END) "
                "ELSE (CASE WHEN r_sum > -9e999 AND r_sum < 9e999 THEN r_sum END) END FROM %s) END)"
                % (has_bad, fits_i64, norm_sub)
            )
            h_col = "(CASE WHEN %s OR %s THEN 1 END)" % (has_bad, ovf)
            r_col = "(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (has_bad, bad_r, ovf, ovf_r)
            e_col = "(CASE WHEN %s THEN %s END)" % (has_bad, bad_e)
            return self._wrap_rel_hold(rel, val, h_col, r_col, e_col, False)

        # Evaluate arguments for scalar words (plus list-valued `either`, `held when`, `plus` and reflexive `is`)
        if word not in self.tpl:
            raise NoSQL("the word %r has no SQL yet (step %r of %s)" % (word, s["name"], program))
        if self.tpl[word].startswith("@"):
            raise NoSQL("the word %r has no SQL yet in this shape (step %r of %s)" % (word, s["name"], program))
        if word == "unsure as" and args and dl.arg_kind(args[0]) == "text":
            kind_val = args[0][1:-1]
            if kind_val not in dl.unsure_kinds():
                raise ValueError("%r is not a kind of unsure (rows/unsure.csv: %s)" % (kind_val, ", ".join(dl.unsure_kinds())))
        # A repeated each-pile branch still has to evaluate its condition.
        # Keep the pre-group scalar row for a report-wide hold, even on
        # empty input. The group seed carries the same columns into each pile.
        if (word == "either" and args[1] == args[2] and
                frames[-1]["steps"].get(args[1], {}).get("word") == "each pile"):
            condition = self._eval_arg(args[0], slots[0], frames)
            if not (isinstance(condition, _TScalar) and self.s_cte and condition.held and condition.reason):
                raise NoSQL("unsupported grouped guard in %s" % program)
            branch = self._eval_arg(args[1], slots[1], frames)
            if not isinstance(branch, _TGroupResult) or branch.held or not branch.source_cte:
                raise NoSQL("unsupported grouped branch in %s" % program)
            return _TGroupResult(branch.s_cte, branch.scalar, branch.source_cte,
                                 held="(%s) IS TRUE" % condition.held, reason=condition.reason)
        if word == "either" and len(args) == 3:
            cond = self._eval_arg(args[0], slots[0], frames)
            st = _tstatic_bool(cond)
            if st is True:
                return self._eval_arg(args[1], slots[1], frames)
            if st is False:
                return self._eval_arg(args[2], slots[2], frames)
            evaled = [cond, self._eval_arg(args[1], slots[1], frames), self._eval_arg(args[2], slots[2], frames)]
        elif word == "held when" and len(args) == 3:
            cond = self._eval_arg(args[0], slots[0], frames)
            st = _tstatic_bool(cond)
            if st is False:
                return self._eval_arg(args[1], slots[1], frames)
            if st is True:
                note = self._eval_arg(args[2], slots[2], frames)
                if not isinstance(note, _TScalar):
                    raise NoSQL("held when expects scalar note in %s" % program)
                r_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (note.held, note.reason or "NULL", note.val)) if note.held else note.val
                return self._bind_scalar("NULL", "1", r_col, note.eager, False)
            evaled = [cond, self._eval_arg(args[1], slots[1], frames), self._eval_arg(args[2], slots[2], frames)]
        else:
            evaled = [self._eval_arg(a, sl, frames) for a, sl in zip(args, slots)]

        if word == "plus" and len(evaled) == 2 and isinstance(evaled[0], _TRel) and isinstance(evaled[1], _TRel):
            a_rel, b_rel = evaled
            if self.depth > 0 or a_rel.kind != "scalar" or b_rel.kind != "scalar":
                raise NoSQL("concatenating lists with 'plus' requires top-level scalar/record lists in SQL (%s)" % program)
            aa, ba = a_rel.alias or self.next_alias(), b_rel.alias or self.next_alias()
            gid_sel = '"derpish gid", ' if self.gid else ""
            gid_part = 'PARTITION BY "derpish gid" ' if self.gid else ""
            a_gid = ('%s."derpish gid", ' % aa) if self.gid else ""
            b_gid = ('%s."derpish gid", ' % ba) if self.gid else ""
            body = (
                "SELECT %sROW_NUMBER() OVER (%sORDER BY _side ASC, _ord ASC) AS ord, v, h, r, e FROM ("
                "SELECT %s0 AS _side, %s.ord AS _ord, %s.v, %s.h, %s.r, %s.e FROM %s "
                "UNION ALL "
                "SELECT %s1 AS _side, %s.ord AS _ord, %s.v, %s.h, %s.r, %s.e FROM %s)"
                % (gid_sel, gid_part,
                   a_gid, aa, aa, aa, aa, aa, self._from_rel(a_rel, aa),
                   b_gid, ba, ba, ba, ba, ba, self._from_rel(b_rel, ba))
            )
            return _TRel(
                "scalar", self._add_cte(body),
                held=_sql_any_pred([a_rel.held, b_rel.held]),
                reason=_sql_coalesce([a_rel.reason, b_rel.reason]),
                eager=_sql_coalesce([a_rel.eager, b_rel.eager]),
            )

        if word == "is one of" and len(evaled) == 2 and isinstance(evaled[1], _TRowKeys):
            needle = evaled[0]
            if not isinstance(needle, _TScalar):
                raise NoSQL("is one of expects a scalar field name in SQL (%s)" % program)
            needle_const = _sql_const_text(self.T, self.scope, args[0])
            got = self._trow_has_key(evaled[1].row_ref, needle_const, needle, program)
            got.boolean = "1"
            return got

        if word == "held when" and (_as_trow(evaled[1]) is not None or isinstance(evaled[1], _TJsonMixed)):
            cond, v_row, note = evaled[0], (_as_trow(evaled[1]) if _as_trow(evaled[1]) is not None else evaled[1]), evaled[2]
            if not (isinstance(cond, _TScalar) and isinstance(note, _TScalar)):
                raise NoSQL("held when expects scalar condition and note in %s" % program)
            ct = self._truthy(cond)
            note_r = ("(CASE WHEN %s THEN %s ELSE %s END)" % (note.held, note.reason or "NULL", note.val)) if note.held else note.val
            if cond.held:
                h_col = "(CASE WHEN %s THEN 1 WHEN %s THEN 1 END)" % (cond.held, ct)
                r_col = "(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (cond.held, cond.reason or "NULL", ct, note_r)
                e_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (cond.held, cond.eager or "NULL", ct, note.eager or "NULL")) if (cond.eager or note.eager) else None
            else:
                h_col = "(CASE WHEN %s THEN 1 END)" % ct
                r_col = "(CASE WHEN %s THEN %s END)" % (ct, note_r)
                e_col = ("(CASE WHEN %s THEN %s END)" % (ct, note.eager or "NULL")) if note.eager else None
            hold_sc = self._bind_scalar("NULL", h_col, r_col, e_col, False)
            return v_row.with_hold(hold_sc.held, hold_sc.reason, hold_sc.eager)

        if word == "either" and (_as_trow(evaled[1]) is not None or _as_trow(evaled[2]) is not None
                                 or isinstance(evaled[1], _TJsonMixed) or isinstance(evaled[2], _TJsonMixed)):
            cond = evaled[0]
            if not isinstance(cond, _TScalar):
                raise NoSQL("either expects scalar condition in %s" % program)
            tr, fr = _as_trow(evaled[1]), _as_trow(evaled[2])
            if tr is not None and fr is not None:
                return _TRowVal("either", cond=cond, if_true=tr, if_false=fr)
            t_arm = tr if tr is not None else evaled[1]
            f_arm = fr if fr is not None else evaled[2]
            if not (isinstance(t_arm, (_TRowVal, _TJsonMixed, _TScalar)) and isinstance(f_arm, (_TRowVal, _TJsonMixed, _TScalar))):
                raise NoSQL("either branches have incompatible SQL kinds in %s" % program)
            return _TJsonMixed(cond, t_arm, f_arm)

        if word == "held when" and isinstance(evaled[1], _TRel):
            cond, v_rel, note = evaled
            if not (isinstance(cond, _TScalar) and isinstance(note, _TScalar)):
                raise NoSQL("held when expects scalar condition and note in %s" % program)
            ch, vh, nh = cond.held, v_rel.held, note.held
            cr, vr, nr = cond.reason, v_rel.reason, note.reason
            ce, ve, ne = cond.eager, v_rel.eager, note.eager
            ct = self._truthy(cond)
            note_r = ("(CASE WHEN %s THEN %s ELSE %s END)" % (nh, nr or "NULL", note.val)) if nh else note.val
            v_h = ("(CASE WHEN %s THEN 1 END)" % vh) if vh else "NULL"
            if ch:
                h_col = "(CASE WHEN %s THEN 1 WHEN %s THEN 1 ELSE %s END)" % (ch, ct, v_h)
                r_col = "(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (ch, cr or "NULL", ct, note_r, vr or "NULL")
                e_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                    ch, ce or "NULL", ct, ne or "NULL", ve or "NULL")) if (ce or ne or ve) else None
            else:
                h_col = "(CASE WHEN %s THEN 1 ELSE %s END)" % (ct, v_h)
                r_col = "(CASE WHEN %s THEN %s ELSE %s END)" % (ct, note_r, vr or "NULL")
                e_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, ne or "NULL", ve or "NULL")) if (ne or ve) else None
            hold_sc = self._bind_scalar("NULL", h_col, r_col, e_col, False)
            return _TRel(v_rel.kind, v_rel.cte, alias=v_rel.alias, where=v_rel.where, boolean=v_rel.boolean,
                         held=hold_sc.held, reason=hold_sc.reason, eager=hold_sc.eager)

        if word == "either" and isinstance(evaled[1], _TRel) and isinstance(evaled[2], _TRel):
            cond, t_rel, e_rel = evaled
            boolean = t_rel.boolean if t_rel.boolean == e_rel.boolean else _MIXED_BOOLEAN
            if not isinstance(cond, _TScalar) or t_rel.kind != e_rel.kind:
                raise NoSQL("either branches have incompatible SQL kinds in %s" % program)
            ch, th, eh = cond.held, t_rel.held, e_rel.held
            cr, tr, er = cond.reason, t_rel.reason, e_rel.reason
            ce, te, ee = cond.eager, t_rel.eager, e_rel.eager
            ct = self._truthy(cond)
            if ch:
                h_col = "(CASE WHEN %s THEN 1 WHEN %s THEN %s ELSE %s END)" % (
                    ch, ct, ("(CASE WHEN %s THEN 1 END)" % th) if th else "NULL",
                    ("(CASE WHEN %s THEN 1 END)" % eh) if eh else "NULL")
                r_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                    ch, cr or "NULL", ct, tr or "NULL", er or "NULL")) if (cr or tr or er) else None
                e_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                    ch, ce or "NULL", ct, te or "NULL", ee or "NULL")) if (ce or te or ee) else None
            else:
                h_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (
                    ct, ("(CASE WHEN %s THEN 1 END)" % th) if th else "NULL",
                    ("(CASE WHEN %s THEN 1 END)" % eh) if eh else "NULL")) if (th or eh) else None
                r_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, tr or "NULL", er or "NULL")) if (tr or er) else None
                e_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, te or "NULL", ee or "NULL")) if (te or ee) else None
            hold_sc = self._bind_scalar("NULL", h_col, r_col, e_col, False) if (h_col or r_col or e_col) else _TScalar("NULL")
            if t_rel.cte == e_rel.cte and t_rel.where == e_rel.where and t_rel.alias == e_rel.alias:
                return _TRel(t_rel.kind, t_rel.cte, alias=t_rel.alias, where=t_rel.where, boolean=boolean,
                             held=hold_sc.held, reason=hold_sc.reason, eager=hold_sc.eager)
            if self.depth > 0 or t_rel.kind != "scalar":
                raise NoSQL("choosing between two distinct lists in either has no SQL yet (%s)" % program)
            ta, ea = t_rel.alias or self.next_alias(), e_rel.alias or self.next_alias()
            not_ch = ("NOT %s AND " % ch) if ch else ""
            t_join = self._s_join(ta, "s.")
            e_join = self._s_join(ea, "s.")
            t_cond = ("(%s) AND (%s%s)" % (t_rel.where, not_ch, ct)) if t_rel.where else "(%s%s)" % (not_ch, ct)
            e_cond = ("(%s) AND (%sNOT (%s))" % (e_rel.where, not_ch, ct)) if e_rel.where else "(%sNOT (%s))" % (not_ch, ct)
            t_gid = ('%s."derpish gid", ' % ta) if self.gid else ""
            e_gid = ('%s."derpish gid", ' % ea) if self.gid else ""
            body = ("SELECT %s%s.ord, %s.v, %s.h, %s.r, %s.e FROM %s AS %s%s WHERE %s "
                    "UNION ALL "
                    "SELECT %s%s.ord, %s.v, %s.h, %s.r, %s.e FROM %s AS %s%s WHERE %s"
                    % (t_gid, ta, ta, ta, ta, ta, _q(t_rel.cte), ta, t_join, t_cond,
                       e_gid, ea, ea, ea, ea, ea, _q(e_rel.cte), ea, e_join, e_cond))
            return _TRel("scalar", self._add_cte(body), boolean=boolean, held=hold_sc.held, reason=hold_sc.reason, eager=hold_sc.eager)

        if word == "is" and isinstance(evaled[0], _TRel) and isinstance(evaled[1], _TRel):
            a_rel, b_rel = evaled
            if a_rel.cte == b_rel.cte and a_rel.where == b_rel.where and a_rel.alias == b_rel.alias:
                hp = _sql_any_pred([a_rel.held, b_rel.held])
                r_col = _sql_coalesce([a_rel.reason, b_rel.reason])
                e_col = _sql_coalesce([a_rel.eager, b_rel.eager])
                if hp:
                    got = self._bind_scalar("(CASE WHEN %s THEN NULL ELSE 1 END)" % hp, None, r_col, e_col, True)
                else:
                    got = self._bind_scalar("1", None, None, None, False)
                got.boolean = "1"
                return got
            raise NoSQL("comparing two distinct lists with 'is' has no SQL yet (%s)" % program)

        if word == "always" and len(evaled) == 1 and isinstance(evaled[0], (_TRowRef, _TRel)):
            if isinstance(evaled[0], _TRel) and evaled[0].eager:
                return self._bind_scalar(
                    "(CASE WHEN %s IS NULL THEN 1 END)" % evaled[0].eager,
                    None, evaled[0].eager, evaled[0].eager, True,
                )
            return self._bind_scalar("1", None, None, None, False)

        if not all(isinstance(x, _TScalar) for x in evaled):
            raise NoSQL("%s hands a list/row to scalar word %r in SQL" % (program, word))
        if word == "not":
            st = _tstatic_bool(evaled[0])
            if st is not None:
                return _TScalar(_StaticBool("0" if st else "1"))
        elif word == "both":
            sa, sb = _tstatic_bool(evaled[0]), _tstatic_bool(evaled[1])
            if sa is not None and sb is not None:
                return _TScalar(_StaticBool("1" if (sa and sb) else "0"))
            if sa is False and evaled[1].eager is None:
                return _TScalar(_StaticBool("0"))
            if sb is False and evaled[0].eager is None:
                return _TScalar(_StaticBool("0"))
        elif word == "any of":
            sa, sb = _tstatic_bool(evaled[0]), _tstatic_bool(evaled[1])
            if sa is not None and sb is not None:
                return _TScalar(_StaticBool("1" if (sa or sb) else "0"))
            if sa is True and evaled[1].eager is None:
                return _TScalar(_StaticBool("1"))
            if sb is True and evaled[0].eager is None:
                return _TScalar(_StaticBool("1"))
        parts = [x.val for x in evaled]
        hpreds = [x.held for x in evaled]
        notes = [x.reason for x in evaled]
        eagers = [x.eager for x in evaled]
        flags = [x.boolean for x in evaled]
        val, h_col, r_col, e_col, nmh = _sql_apply_scalar(word, self.tpl, self.reasons, parts, hpreds, notes, eagers, flags[0] if flags else None)
        out = self._bind_scalar(val, h_col, r_col, e_col, nmh)
        out.boolean = _sql_boolean(self.T, word, parts, flags)
        return out

    def compile_with_fields(self, program):
        sql, kind = self._compile_with_kind(program)
        return sql, list(self.inputs.keys()), kind

    def compile(self, program):
        return self._compile_with_kind(program)[0]

    def _compile_with_kind(self, program):
        p = self.T.program(program, self.scope)
        takes = p["takes"].split("|")
        if len(takes) != 1 or "|" in p["gives"]:
            raise NoSQL("%s takes %d things and gives %s; SQL here takes one table and gives one value or scalar list" % (program, len(takes), p["gives"]))
        base_rel = _TRel("row", self.base_cte)
        frames = self._push_frame(program, {takes[0]: base_rel}, [])
        res = self._eval_ref(p["gives"], frames)
        if isinstance(res, _TRowVal):
            res = self._trow_serialize_json(res, program)
        if not (isinstance(res, (_TScalar, _TGroupResult)) or (isinstance(res, _TRel) and res.kind == "scalar")):
            raise NoSQL("%s returns rows rather than a single value, scalar list, or grouped summary; SQL here returns scalars" % program)
        tref = _sql_table_ref(self.table, self.schema)
        source = tref + " AS src"
        alias_names = {_sqlite_fold(name) for name in self.inputs}
        if self.order_col is not None:
            alias_names.add(_sqlite_fold(self.order_col))
        aliases = sorted(alias_names & {"oid", "rowid", "_rowid_"})
        if aliases:
            check = ", ".join("NULL AS " + name for name in aliases)
            source += " WHERE NOT EXISTS (SELECT 1 FROM %s JOIN (SELECT %s) USING (%s) WHERE 0)" % (
                tref, check, ", ".join(aliases))
        ord_expr = ("src.%s" % _q(self.order_col)) if self.order_col is not None else "src.rowid"
        cols = ['%s AS "derpish ord"' % ord_expr] + [
            "src.%s AS %s" % (_q(name), _q(alias)) for name, alias in self.inputs.items()]
        all_ctes = ['%s AS MATERIALIZED (SELECT %s FROM %s)' % (_q(self.base_cte), ", ".join(cols), source)]
        for name, body in self.ctes:
            sql_body = body() if callable(body) else body
            all_ctes.append("%s AS MATERIALIZED (%s)" % (_q(name), sql_body))
        if isinstance(res, _TGroupResult):
            sc = res.scalar
            if res.counted_cols is not None:
                hn_col = 's."%s"' % res.counted_cols[0]
                inner_v = _json_field_expr(sc.val, sc.held, sc.reason)
                plain_v = ("(CASE WHEN %s THEN NULL ELSE %s END)" % (sc.held, sc.val)) if sc.held else sc.val
                ans = "(CASE WHEN %s > 0 THEN json_object('value', %s, 'held', %s) ELSE %s END)" % (
                    hn_col, inner_v, hn_col, plain_v)
                ans_r = ("(CASE WHEN %s > 0 THEN NULL ELSE %s END)" % (hn_col, sc.reason)) if sc.reason is not None else "NULL"
            else:
                ans = "(CASE WHEN %s THEN NULL ELSE %s END)" % (sc.held, sc.val) if sc.held else sc.val
                ans_r = sc.reason if sc.reason is not None else "NULL"
            groups = (
                'SELECT s."derpish gid" AS gid, '
                '(CASE WHEN s."derpish gk_h" IS NOT NULL THEN NULL ELSE s."derpish gk_v" END) AS group_key, '
                's."derpish gk_r" AS group_key_hold_reason, '
                '%s AS answer, %s AS hold_reason FROM %s AS s'
                % (ans, ans_r, _q(res.s_cte)))
            if res.held:
                # The pre-group scalar row survives even when no piles remain.
                source = " FROM %s AS s" % _q(res.source_cte) if res.source_cte else ""
                groups += (" WHERE NOT (%s) UNION ALL SELECT NULL, NULL, NULL, NULL, %s%s WHERE %s"
                           % (res.held, res.reason or res.eager or "NULL", source, res.held))
            return ("WITH %s SELECT group_key, group_key_hold_reason, answer, hold_reason "
                    "FROM (%s) ORDER BY gid" % (", ".join(all_ctes), groups), "groups")
        if isinstance(res, _TRel):
            alias = res.alias or self.next_alias()
            if res.held is None:
                from_sql = self._from_rel(res, alias)
                return (
                    "WITH %s SELECT (CASE WHEN %s.h IS NOT NULL THEN NULL ELSE %s.v END) AS answer, "
                    "%s.r AS hold_reason FROM %s ORDER BY %s.ord ASC"
                    % (", ".join(all_ctes), alias, alias, alias, from_sql, alias),
                    "list",
                )
            from_s = (" FROM %s AS s" % _q(self.s_cte)) if self.s_cte else ""
            s_join = (" CROSS JOIN %s AS s" % _q(self.s_cte)) if self.s_cte else ""
            not_h = "NOT (%s)" % res.held
            row_where = ("(%s) AND (%s)" % (not_h, res.where)) if res.where else not_h
            return (
                "WITH %s SELECT answer, hold_reason FROM ("
                "SELECT 0 AS _grp, 0 AS _ord, NULL AS answer, %s AS hold_reason%s WHERE %s "
                "UNION ALL "
                "SELECT 1 AS _grp, %s.ord AS _ord, "
                "(CASE WHEN %s.h IS NOT NULL THEN NULL ELSE %s.v END) AS answer, "
                "%s.r AS hold_reason FROM %s AS %s%s WHERE %s"
                ") ORDER BY _grp ASC, _ord ASC"
                % (", ".join(all_ctes), res.reason or "NULL", from_s, res.held,
                   alias, alias, alias, alias, _q(res.cte), alias, s_join, row_where),
                "list",
            )
        ans = "(CASE WHEN %s THEN NULL ELSE %s END)" % (res.held, res.val) if res.held else res.val
        columns = ans + " AS answer"
        if res.reason is not None:
            columns += ", " + res.reason + " AS hold_reason"
        from_s = (" FROM %s AS s" % _q(self.s_cte)) if self.s_cte else ""
        return "WITH %s SELECT %s%s" % (", ".join(all_ctes), columns, from_s), "table"


def _to_table_sql(T, program, scope, table, order_col=None, schema=None):
    return _TableSQL(T, scope, table, order_col=order_col, schema=schema).compile(program)


def coverage(T):
    """[(program, scope, python, sql, why)], one line per program row: the place it is written down, or the first
    scope below it where it runs, that compiles best (Python and SQL, then Python alone). A program whose context
    is set lower down (say *start field* per plan) is compiled where it is used, as the interpreter does."""
    out = []
    for (n, d) in sorted(T.programs):
        tries = []
        for s in [d] + sorted(x for x in T.scopes if x != d and (d == "" or d in T.chain(x))):   # every scope that sees it
            if T.program(n, s) is not T.programs[(n, d)]:
                continue
            try:
                to_python(T, n, s)
                py = "yes"
            except NeedsCaller as e:
                users = sorted({k[0] for k, rows in T.steps.items() for r in rows if n in r["args"].split("|")})
                py = "inside a caller: reads %s from %s" % (e.args[0], " / ".join(users) or "?")
            except Exception as e:   # noqa: BLE001 (reported, not hidden)
                py = "no: %s" % e
            try:
                to_sql(T, n, s, "rows")
                sql, why = "yes", ""
            except NoSQL as e:
                sql, why = "not yet", str(e)
            tries.append(((py == "yes" or py.startswith("inside")) * 2 + (sql == "yes"), (n, s, py, sql, why)))
        out.append(max(tries, key=lambda t: t[0])[1] if tries else (n, d, "no: never runs", "not yet", ""))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lang", choices=["python", "sql", "coverage"])
    ap.add_argument("program", nargs="?")
    ap.add_argument("--scope", default="")
    ap.add_argument("--table", default="rows")
    ap.add_argument("--schema", default=None)
    ap.add_argument("--order-col", default=None)
    a = ap.parse_args(argv)
    T = dl.Language()
    if a.lang == "python":
        print(to_python(T, a.program, a.scope))
    elif a.lang == "sql":
        try:
            print(to_sql(T, a.program, a.scope, a.table, order_col=a.order_col, schema=a.schema))
        except NoSQL as e:
            print("no SQL yet: %s" % e)
            return 1
    else:
        for r in coverage(T):
            print(" | ".join(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
