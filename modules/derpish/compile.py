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
  - Comparisons and set ops pin `COLLATE BINARY` on both sides so `NOCASE`/`RTRIM` columns never merge distinct text.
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
HELPERS = [dl.read_date, dl.read_cents, dl.days_from, dl._day, dl.month_of, dl.week_of, dl.quarter_of, dl.year_of, dl.day_of_month, dl.share_out, dl.divided_by, dl.Held, dl.held_last, dl.group_keys, dl.day_before, dl.days_after, dl._ends, dl.smallest_of, dl.largest_of, dl.first_n_of, dl.last_n_of, dl.rounded_to, dl.next_after, dl.every_nth, dl.as_it_was_at, dl.up_to_n_tries, dl._held3, dl.then_, dl.came_in_time, dl.rounded_dir, dl.pair_up, dl.multiple, dl.who_can, dl.local_time, dl.every_day_at, dl.day_each_month, dl.is_allowed, dl.median_of, dl.match_by, dl.match_all_by, dl.compare, dl.split_at, dl.set_aside, dl.first_where,
           dl._both, dl._any_of, dl._held2, dl.field_spelling, dl._field, dl.whole_field, dl.is_empty, dl.add_up, dl.Counted, dl.counted_total, dl.total_of, dl.add_up_each, dl.divide_each, dl.same_value, dl.ending_of, dl.one_of_values, dl._count, dl.numbered_from, dl.from_place]


def _groups_by(xs, key):
    out = {}
    for x in xs:
        out.setdefault(key(x), []).append(x)
    return {k: out[k] for k in group_keys(out)}


# Emit imports and reserve their bindings from the same rows.
_PY_IMPORTS = (("calendar", "calendar"), ("csv", "csv"), ("datetime", "dt"), ("decimal", "decimal"),
               ("fractions", "fractions"), ("functools", "functools"), ("os", "os"), ("re", "re"))


def _uses_global(symbol):
    return (hasattr(builtins, symbol) or symbol == "groups_by" or any(symbol == alias for _, alias in _PY_IMPORTS)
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
           "D = dt.date", "", ""]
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
    return ns["answer"]


# ---------------------------------------------------------------------------------------------------- SQL
_SQL_HELD2_WORDS = {
    "plus", "minus", "times", "divided by",
    "at least", "more than", "less than", "is before",
    "smaller of", "larger of", "earlier of", "later of",
    "days between",
}
_SQL_HELD1_DATE_WORDS = {"month of", "week of", "quarter of", "year of"}


def _sql_coalesce(xs):
    xs = [x for x in xs if x]
    if not xs:
        return None
    return xs[0] if len(xs) == 1 else "COALESCE(%s)" % ", ".join(xs)


def _sql_any_pred(ps):
    ps = [x for x in ps if x]
    if not ps:
        return None
    return ps[0] if len(ps) == 1 else "(%s)" % " OR ".join(ps)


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


def _compile_sql_with_fields(T, program, scope, table, order_col=None, schema=None, source_cols=None):
    try:
        sql, fields, kind, patch_info = _compile_row_sql(
            T, program, scope, table, order_col=order_col, schema=schema, source_cols=source_cols,
        )
        return sql, fields, kind, patch_info
    except NoSQL as row_err:
        try:
            sql, fields, kind = _TableSQL(T, scope, table, order_col=order_col, schema=schema).compile_with_fields(program)
            return sql, fields, kind, None
        except NoSQL as tbl_err:
            if "the word '" in str(row_err) and "the word '" not in str(tbl_err):
                raise row_err
            if _uses_list_word(T, program, scope):
                raise tbl_err
            raise row_err


def load_sql(conn, T, program, scope, table):
    """Bind a row recipe to declared names and order the scan by its primary key."""
    resolved_schema, _resolved_name, _obj_type, _is_wr, _is_strict = _sql_table_meta(conn, table)
    if resolved_schema is None:
        _mm_sc, mm_name = _sql_table_case_mismatch(conn, table)
        if mm_name is not None:
            return dl.Held("table %r is spelled %r in the source" % (table, mm_name), "cannot judge")
    columns = conn.execute("PRAGMA table_xinfo(%s)" % _q(table)).fetchall()
    keys = [r[1] for r in sorted(columns, key=lambda r: r[5]) if r[5]]
    names = [r[1] for r in columns]
    visible_cols = [r[1] for r in columns if len(r) < 7 or r[6] != 1]
    _, fields, _kind, patch_info = _compile_row_sql(T, program, scope, table, keys=keys)
    for name in fields:
        mismatch = dl.field_spelling(names, name)
        if mismatch is not None:
            return mismatch
    if patch_info is not None and columns:
        col_problems = _record_patch_collisions(patch_info[0], patch_info[1], names, table)
        if col_problems:
            return dl.Held("; ".join(col_problems), "cannot judge")
    sql, _fields, _kind, _patch_info = _compile_row_sql(
        T, program, scope, table, keys=keys, source_cols=(visible_cols if columns else None),
    )
    return sql


def to_sql(T, program, scope, table, *, order_col=None, schema=None, source_cols=None):
    """One SELECT that works out `program` for `table` (one row per input row for row-level programs, one summary
    row for scalar table-level list programs, or one ordered row per item for scalar-list programs), or NoSQL saying
    why not.

    Pass `order_col` to use an explicit verified source-order column (`src."<order_col>"`) instead of `src.rowid`
    (emitting explicit `ORDER BY` on both direct and layered row-level queries while keeping default SQL unchanged
    when `order_col` is omitted). Pass `schema` to qualify the source table as separately quoted `"schema"."table"`.
    For `record_patch` programs, pass `source_cols` (done automatically by `checked_sql` / `run_sql_table` / `load_sql`)
    to project each column once with patched values replacing originals by name; without `source_cols`, schema-free SQL
    emits only the single JSON `"derpish patch"` column (no wildcard) so selecting it by name never collides with
    unknown source columns. Both direct and layered `record_patch` queries always emit explicit `ORDER BY`
    (`src."<order_col>"` when given, `src.rowid` by default) so row order stays aligned with the source even under
    `PRAGMA reverse_unordered_selects=ON`.
    """
    return _compile_sql_with_fields(
        T, program, scope, table, order_col=order_col, schema=schema, source_cols=source_cols,
    )[0]


def sql_kind(T, program, scope):
    """Return 'row' if `to_sql` produces one output row per input row, 'table' if it aggregates the whole table into
    one scalar answer row, 'list' if it returns an ordered list of scalar rows, or None if `to_sql` does not support
    the program yet."""
    try:
        return _compile_sql_with_fields(T, program, scope, "rows")[2]
    except NoSQL:
        return None


def sql_fields(T, program, scope):
    """Return the exact ordered source column names read by `to_sql(T, program, scope, ...)`, or raise NoSQL."""
    return _compile_sql_with_fields(T, program, scope, "rows")[1]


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


def _sql_table_check(con, table, T, program, scope, *, require_raw=True, order_col=None, verify_order=True, schema=None):
    """Run SQLite preflight checks and return `(problems, resolved_schema, resolved_name, fields, visible_cols)`."""
    _sql, fields, _kind, patch_info = _compile_sql_with_fields(T, program, scope, table, order_col=order_col)
    if schema is not None and (not isinstance(schema, str) or not schema):
        return ["schema must be a non-empty schema name"], None, None, fields, None
    resolved_schema, resolved_name, obj_type, is_without_rowid, is_strict = _sql_table_meta(con, table, schema=schema)
    if resolved_schema is not None:
        xinfo = con.execute("PRAGMA %s.table_xinfo(%s)" % (_q(resolved_schema), _q(resolved_name))).fetchall()
        q_target = _sql_table_ref(resolved_name, resolved_schema)
    else:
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

    if require_raw and obj_type == "table":
        for col in fields:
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
    return problems, resolved_schema, resolved_name, fields, visible_cols


def sql_table_problems(con, table, T, program, scope, *, require_raw=True, order_col=None, verify_order=True, schema=None):
    """Check `table` on SQLite connection `con` against the Derpish SQL parity boundary for `(program, scope)`.

    Resolves unqualified `table` in SQLite's exact schema lookup order (`temp`, `main`, attached schemas in
    attachment order), or restricts lookup to `schema` when given, and qualifies catalog/PRAGMA checks
    consistently against that schema.

    Verifies:
      1. `table` exists as a table or view.
      2. Every column in `sql_fields(T, program, scope)` is declared with an exact case-sensitive name (catching
         SQLite's case-insensitive binding, e.g. `Person` silently binding `person`).
      3. When `require_raw=True` and `table` is a real table (not a view), every referenced column uses raw staging:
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
        require_raw=require_raw, order_col=order_col, verify_order=verify_order, schema=schema,
    )[0]


def check_sql_table(con, table, T, program, scope, *, require_raw=True, order_col=None, verify_order=True, schema=None):
    """Validate `table` via `sql_table_problems`, raising `SQLTableError` if any boundary check fails."""
    problems, _resolved_schema, _resolved_name, fields, _visible_cols = _sql_table_check(
        con, table, T, program, scope,
        require_raw=require_raw, order_col=order_col, verify_order=verify_order, schema=schema,
    )
    if problems:
        raise SQLTableError("; ".join(problems))
    return fields


def checked_sql(con, table, T, program, scope, *, require_raw=True, order_col=None, verify_order=True, schema=None):
    """Validate `table` on `con` and return SQL whose source FROM binds the resolved schema and table as separately
    quoted identifiers (`"schema"."table"`), preventing stale statement-cache hits when schemas change on `con`.
    For `record_patch` programs, projects every column once with patched values replacing original columns by name.
    """
    problems, resolved_schema, resolved_name, _fields, visible_cols = _sql_table_check(
        con, table, T, program, scope,
        require_raw=require_raw, order_col=order_col, verify_order=verify_order, schema=schema,
    )
    if problems:
        raise SQLTableError("; ".join(problems))
    return to_sql(
        T, program, scope, resolved_name or table,
        order_col=order_col, schema=resolved_schema, source_cols=visible_cols,
    )


def run_sql_table(con, table, T, program, scope, *, require_raw=True, order_col=None, verify_order=True, schema=None):
    """Validate `table` on `con`, bind the resolved `"schema"."table"` in the source FROM, and execute the query.

    Keeps preflight and execution together so connections with `cached_statements > 0` always read the exact table
    that passed preflight even as schemas are attached, detached, created, dropped, or rolled back.
    """
    sql = checked_sql(
        con, table, T, program, scope,
        require_raw=require_raw, order_col=order_col, verify_order=verify_order, schema=schema,
    )
    return con.execute(sql).fetchall()


def _to_row_sql(T, program, scope, table, order_col=None, schema=None):
    return _compile_row_sql(T, program, scope, table, order_col=order_col, schema=schema)[0]


def _json_field_expr(val, hp, r):
    if hp is None and r is None:
        return val
    pred = hp if hp is not None else ("(%s IS NOT NULL)" % r)
    why = ("COALESCE(%s, 'held')" % r) if r is not None else "'held'"
    return "(CASE WHEN %s THEN json_object('held', %s) ELSE %s END)" % (pred, why, val)


def _record_json_expr(entries):
    args = []
    for k, (val, hp, r, _e) in entries:
        args.append(_sql_lit(k))
        args.append(_json_field_expr(val, hp, r))
    return "json_object(%s)" % ", ".join(args)


def _patch_hold_json_expr(entries):
    parts = []
    for k, (_val, hp, r, _e) in entries:
        if hp is None and r is None:
            continue
        pred = hp if hp is not None else ("(%s IS NOT NULL)" % r)
        why = ("COALESCE(%s, 'held')" % r) if r is not None else "'held'"
        parts.append("(CASE WHEN %s THEN json_object(%s, %s) ELSE '{}' END)" % (pred, _sql_lit(k), why))
    if not parts:
        return None
    patched = parts[0]
    for p in parts[1:]:
        patched = "json_patch(%s, %s)" % (patched, p)
    return "NULLIF(%s, '{}')" % patched


def _compile_row_sql(T, program, scope, table, order_col=None, schema=None, *, keys=None, source_cols=None):
    """One SELECT that works out `program` for every row of `table`, plus exact source field names, SQL kind, and
    optional record_patch metadata `(patch_keys, has_hold_col)`, or NoSQL."""
    p = T.program(program, scope)
    takes = p["takes"].split("|")
    if len(takes) != 1 or "|" in p["gives"]:
        raise NoSQL("%s takes %d things and gives %s; SQL here reads one row and gives one value" % (program, len(takes), p["gives"]))
    tpl = templates(T, "sql")
    reasons = templates(T, "sql reason")
    layers = _Layers()
    table_ctx = (table, schema)
    expr, _held, reason, _eager = _sql_value(T, tpl, reasons, program, scope, p["gives"], takes[0], layers, table_ctx)
    if expr is _ROW_KEYS_SENTINEL:
        raise NoSQL("the word 'keys of' has no standalone SQL yet (%s)" % program)
    if isinstance(expr, _RowDateGroups):
        raise NoSQL("returning uncounted date groups directly has no SQL yet (%s)" % program)
    fields = list(layers.inputs.keys())
    tref = _sql_table_ref(table, schema)
    source = tref + " AS src"
    # USING requires declared columns, unlike src.oid and its synonyms. Keep the
    # check in an empty subquery so ORDER BY rowid sees only the source table.
    alias_names = {_sqlite_fold(name) for name in layers.inputs}
    if order_col is not None:
        alias_names.add(_sqlite_fold(order_col))
    aliases = sorted(alias_names & {"oid", "rowid", "_rowid_"})
    if aliases:
        check = ", ".join("NULL AS " + name for name in aliases)
        source += " WHERE NOT EXISTS (SELECT 1 FROM %s JOIN (SELECT %s) USING (%s) WHERE 0)" % (
            tref, check, ", ".join(aliases))
    if not layers and layers.inputs and keys is None:
        # A direct field read has no intermediate SELECT to bind an input alias.
        expr, _held, reason, _eager = _sql_value(T, tpl, reasons, program, scope, p["gives"], takes[0], None, table_ctx)

    kind = "row"
    if isinstance(expr, _RowRecord):
        if expr.base_is_input:
            kind = "record_patch"
            patch_exprs = []
            for k, (v_sql, v_h, v_r, _v_e) in expr.entries:
                if v_h is not None:
                    v_out = "(CASE WHEN %s THEN NULL ELSE %s END)" % (v_h, v_sql)
                elif v_r is not None:
                    v_out = "(CASE WHEN %s IS NULL THEN %s END)" % (v_r, v_sql)
                else:
                    v_out = v_sql
                patch_exprs.append((k, v_out))
            patch_keys = [k for k, _ in patch_exprs]
            hold_json = _patch_hold_json_expr(expr.entries)
            patch_info = (patch_keys, hold_json is not None)
            if source_cols is not None:
                col_problems = _record_patch_collisions(patch_keys, hold_json is not None, source_cols, table)
                if col_problems:
                    raise SQLTableError("; ".join(col_problems))
                patch_map = dict(patch_exprs)
                source_list = list(source_cols)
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
                patch_obj = "%s AS %s" % (_record_json_expr(expr.entries), _q(_PATCH_OBJ_COL))

                def _select_list(_base_alias):
                    return patch_obj

            if not layers and keys is None:
                order_by = " ORDER BY src.%s" % (_q(order_col) if order_col is not None else "rowid")
                return "SELECT %s FROM %s%s" % (_select_list("src"), source, order_by), fields, kind, patch_info
            # Materialized CTEs (joined back to the original table only when projecting untouched source columns).
            prefix = "derpish l" if not table.lower().startswith("derpish l") else "_derpish l"
            def layer(i):
                return _q(prefix + str(i))
            if order_col is not None:
                ord_expr = "src.%s" % _q(order_col)
                join_cond = "orig.%s = src.rowid" % _q(order_col)
                extra_keys = []
            elif keys:
                ord_expr = "ROW_NUMBER() OVER (ORDER BY %s)" % ", ".join("src." + _q(k) for k in keys)
                extra_keys = ["src.%s AS %s" % (_q(k), _q("derpish k%d" % idx)) for idx, k in enumerate(keys)]
                join_cond = " AND ".join("orig.%s IS src.%s" % (_q(k), _q("derpish k%d" % idx)) for idx, k in enumerate(keys))
            else:
                ord_expr = "src.rowid"
                join_cond = "orig.rowid = src.rowid"
                extra_keys = []
            inputs = ["%s AS rowid" % ord_expr] + (extra_keys if source_cols is not None else []) + [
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
            if source_cols is None:
                return (
                    "WITH %s SELECT %s FROM %s AS src ORDER BY src.rowid"
                    % (", ".join(ctes), _select_list("src"), layer(len(layers))),
                    fields,
                    kind,
                    patch_info,
                )
            return (
                "WITH %s SELECT %s FROM %s AS orig JOIN %s AS src ON %s ORDER BY src.rowid"
                % (", ".join(ctes), _select_list("orig"), tref, layer(len(layers)), join_cond),
                fields,
                kind,
                patch_info,
            )
        kind = "record"
        expr = _record_json_expr(expr.entries)
        reason = None
    elif isinstance(expr, _RowDateRange):
        kind = "row_list"
        (av, ah, ar, _ae), (bv, bh, br, _be) = expr.start, expr.end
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
    elif isinstance(expr, _RowMonthMap):
        kind = "record"
        (av, ah, ar, _ae), (bv, bh, br, _be) = expr.date_range.start, expr.date_range.end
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
    elif isinstance(expr, _RowFirstLastMonth):
        kind = "record"
        (av, ah, ar, _ae), (bv, bh, br, _be) = expr.date_range.start, expr.date_range.end
        mv, mh, mr, me = expr.amount
        bad_range = _sql_any_pred([ah, bh, "(%s IS NULL)" % av, "(%s IS NULL)" % bv])
        bad_amt = "(%s IS NOT NULL)" % me if me is not None else None
        bad = _sql_any_pred([bad_range, bad_amt])
        reason = _sql_coalesce([
            ar, br,
            "(CASE WHEN %s IS NULL OR %s IS NULL THEN 'nothing on one side of days from' END)" % (av, bv),
            me,
        ])
        key_expr = "SUBSTR(%s, 1, 7)" % (av if expr.which == "first" else bv)
        val_json = _json_field_expr(mv, mh, mr)
        expr = (
            "(CASE WHEN NOT (%s) THEN "
            "(CASE WHEN (+(%s) COLLATE BINARY) > (+(%s) COLLATE BINARY) THEN '{}' "
            "ELSE json_object(%s, %s) END) END)"
            % (bad, av, bv, key_expr, val_json)
        )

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
        order_by = (" ORDER BY src.%s" % _q(order_col)) if order_col is not None else ""
        return "SELECT %s FROM %s%s" % (columns, source, order_by), fields, kind, None
    # MATERIALIZED keeps SQLite from folding the layers back into one expression, which would work each step out
    # again wherever it is read (the same exponential cost, moved from the text to the run).
    # SQLite silently renames duplicate output columns. Project only the inputs we read,
    # under private aliases, so even a source field called "derpish v0" cannot shadow a step.
    # A scan ordinal is local to this query, even on a view or WITHOUT ROWID table.
    order = "ORDER BY " + ", ".join("src." + _q(k) for k in keys) if keys else ""
    ord_expr = ("src.%s" % _q(order_col)) if order_col is not None else "ROW_NUMBER() OVER (%s)" % order
    inputs = ["%s AS rowid" % ord_expr] + [
        "src.%s AS %s" % (_q(name), _q(alias)) for name, alias in layers.inputs.items()]
    prefix = "derpish l" if not table.lower().startswith("derpish l") else "_derpish l"
    def layer(i):
        return _q(prefix + str(i))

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
    order_by = " ORDER BY src.rowid" if order_col is not None or keys is not None else ""
    return 'WITH %s SELECT %s FROM %s AS src%s' % (", ".join(ctes), columns, layer(len(layers)), order_by), fields, kind, None


_STEP = "derpish %s%d"


class _Layers(list):
    """The steps worked out so far, each once: a step read twice is the same column (memo by program and name)."""
    def __init__(self):
        super().__init__()
        self.memo = {}
        self.inputs = {}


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


_ROW_KEYS_SENTINEL = object()


class _RowRecord:
    """Compile-time row/record value in row-level SQL (`new row`, `with`, or multi-gives sub-program)."""
    def __init__(self, base_is_input=False, entries=None):
        self.base_is_input = base_is_input
        self.entries = list(entries or [])

    def with_field(self, key, value_tuple):
        out = []
        replaced = False
        for k, v in self.entries:
            if k == key:
                out.append((k, value_tuple))
                replaced = True
            else:
                out.append((k, v))
        if not replaced:
            out.append((key, value_tuple))
        return _RowRecord(self.base_is_input, out)

    def get(self, key):
        for k, v in self.entries:
            if k == key:
                return v
        return None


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


def _sql_value(T, tpl, reasons, program, scope, name, source_column, layers=None, table_ctx=None, bindings=None):
    # Scalar calls rename their parameter locally but still read the outer SELECT column.
    if bindings is not None and name in bindings:
        return bindings[name]
    p = T.program(program, scope)
    steps = {s["name"]: s for s in T.steps.get((p["program"], p["scope"]), [])}
    if name == p["takes"]:
        return _column(source_column, layers), None, None, None
    s = steps.get(name)
    if s is None:
        raise NoSQL("%s needs %r from the program that calls it" % (program, name))
    key = (program, scope, name, source_column) if bindings is None else None
    if layers is not None and key is not None and key in layers.memo:
        return layers.memo[key]
    got = _sql_step(T, tpl, reasons, program, scope, p, s, source_column, layers, table_ctx, bindings)
    if layers is not None and key is not None:
        layers.memo[key] = got
    return got


def _sql_col_expr(kind, col, c):
    # quote() drops everything after a text NUL, making distinct rejects look identical.
    shown = (f"(CASE WHEN typeof({c}) = 'text' AND instr({c}, char(0)) > 0 "
             f"THEN 'text hex ' || hex({c}) ELSE quote({c}) END)")
    # B35 input gate: only a stored whole number passes; SQL sees what the table stored (an INTEGER column has
    # already turned '01' into 1), so keep typed inputs in an untyped or STRICT ANY table.
    within = "typeof(%s) = 'integer'" % c
    # whole_field requires abs(v) < 2**63. SQLite abs(INT64_MIN) overflows.
    within = f"({within} AND {c} > -9223372036854775808)"
    reason = ("(CASE WHEN %s IS NULL THEN %s WHEN NOT %s THEN %s || %s || ' is not a whole number' END)"
              % (c, _sql_lit("%s is blank" % col), within, _sql_lit(col + " "), shown))
    return "(CASE WHEN %s THEN %s END)" % (within, c), None, reason, None, True


def _sql_truthy(expr):
    # Match Python bool(v) in SQLite while referencing expr once: unary + strips column affinity so
    # text/blob never coerce to 0, BINARY keeps whitespace/NUL text distinct from '', and NULL/0/0.0/''/b'' are false.
    return "COALESCE((+(%s)) COLLATE BINARY NOT IN (0, 0.0, '', X''), 0)" % expr


def _sql_apply_scalar(word, tpl, reasons, parts, hpreds, notes, eagers):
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
        val = fill(tpl[word], parts)
        valid_m = ("(typeof(%s) = 'text' AND instr(%s, char(0)) = 0 AND %s GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]' "
                   "AND CAST(SUBSTR(%s, 1, 4) AS INTEGER) BETWEEN 1 AND 9999 "
                   "AND CAST(SUBSTR(%s, 6, 2) AS INTEGER) BETWEEN 1 AND 12)") % (mv, mv, mv, mv, mv)
        valid_n = ("((typeof(%s) = 'integer' OR (typeof(%s) = 'real' AND %s > -9e999 AND %s < 9e999)) "
                   "AND CAST(%s AS INTEGER) >= 1)") % (nv, nv, nv, nv, nv)
        bad = _sql_any_pred(hpreds + ["NOT (%s AND %s)" % (valid_m, valid_n)])
        h_col = "(CASE WHEN %s THEN 1 END)" % bad
        r_col = _sql_coalesce(notes)
        e_col = _sql_coalesce(eagers)
        val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (bad, val)
        return val, h_col, r_col, e_col, False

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

    if word == "always":
        val = fill(tpl[word], parts)
        e_col = _sql_coalesce(eagers)
        if e_col:
            val = "(CASE WHEN %s IS NULL THEN %s END)" % (e_col, val)
            return val, None, e_col, e_col, True
        return val, None, None, None, False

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
        if word in ("read date", "read cents", "ending of"):
            if word == "ending of":
                val = "(CASE WHEN %s IS NULL THEN %s END)" % (r_expr, val)
            causes_e.append(r_expr)
    r_col = _sql_coalesce(causes_r)
    e_col = _sql_coalesce(causes_e)
    hp = _sql_any_pred(hpreds)
    if hp:
        val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
    return val, None, r_col, e_col, (word in reasons or hp is not None)


def _sql_eval_row_arg(T, tpl, reasons, program, scope, a, source_column, layers, table_ctx, bindings):
    k = dl.arg_kind(a)
    if k == "ctx":
        return _sql_lit(dl.ctx_value(_ctx(T, a[1:], scope))), None, None, None
    if k == "text":
        return _sql_lit(a[1:-1]), None, None, None
    if k == "number":
        return number(a), None, None, None
    return _sql_value(T, tpl, reasons, program, scope, a, source_column, layers, table_ctx, bindings)


def _sql_step(T, tpl, reasons, program, scope, p, s, source_column, layers, table_ctx=None, bindings=None):
    slots, _ = T.slots(s["word"], scope)
    args = s["args"].split("|") if s["args"] else []
    word = s["word"]
    if T.word(word, scope)[0] == "program":
        q = T.program(word, scope)
        qtakes = q["takes"].split("|")
        qgives = q["gives"].split("|")
        if len(args) != len(qtakes):
            raise NoSQL("%s hands %s %d arguments instead of %d" % (program, word, len(args), len(qtakes)))
        if args == [p["takes"]] and bindings is None:
            sub_bindings = None
        else:
            sub_bindings = {
                tk: _sql_eval_row_arg(T, tpl, reasons, program, scope, a, source_column, layers, table_ctx, bindings)
                for tk, a in zip(qtakes, args)
            }
        if len(qgives) == 1:
            return _sql_value(T, tpl, reasons, word, scope, qgives[0], source_column, layers, table_ctx, sub_bindings)
        entries = [
            (g, _sql_value(T, tpl, reasons, word, scope, g, source_column, layers, table_ctx, sub_bindings))
            for g in qgives
        ]
        return _RowRecord(False, entries), None, None, None
    if word == "keys of" and table_ctx is not None and args == [p["takes"]]:
        return _ROW_KEYS_SENTINEL, None, None, None
    if word == "new row":
        key_str = _sql_const_text(T, scope, args[0]) if len(args) == 2 else None
        if key_str is None:
            raise NoSQL("new row requires a constant field name in SQL (step %r of %s)" % (s["name"], program))
        val_t = _sql_eval_row_arg(T, tpl, reasons, program, scope, args[1], source_column, layers, table_ctx, bindings)
        if not isinstance(val_t[0], str):
            raise NoSQL("new row value must be a scalar in SQL (step %r of %s)" % (s["name"], program))
        return _RowRecord(False, [(key_str, val_t)]), None, None, None
    if word == "with":
        key_str = _sql_const_text(T, scope, args[1]) if len(args) == 3 else None
        if key_str is None:
            raise NoSQL("with requires a constant field name in SQL (step %r of %s)" % (s["name"], program))
        if args[0] == p["takes"] and bindings is None:
            rec = _RowRecord(True, [])
        else:
            base_t = _sql_value(T, tpl, reasons, program, scope, args[0], source_column, layers, table_ctx, bindings)
            if not isinstance(base_t[0], _RowRecord):
                raise NoSQL("with expects a row in SQL (step %r of %s)" % (s["name"], program))
            rec = base_t[0]
        val_t = _sql_eval_row_arg(T, tpl, reasons, program, scope, args[2], source_column, layers, table_ctx, bindings)
        if not isinstance(val_t[0], str):
            raise NoSQL("with value must be a scalar in SQL (step %r of %s)" % (s["name"], program))
        return rec.with_field(key_str, val_t), None, None, None
    if word == "days from":
        a_t = _sql_eval_row_arg(T, tpl, reasons, program, scope, args[0], source_column, layers, table_ctx, bindings)
        b_t = _sql_eval_row_arg(T, tpl, reasons, program, scope, args[1], source_column, layers, table_ctx, bindings)
        if not (isinstance(a_t[0], str) and isinstance(b_t[0], str)):
            raise NoSQL("days from expects two scalar dates in SQL (step %r of %s)" % (s["name"], program))
        return _RowDateRange(a_t, b_t), None, None, None
    if word == "count" and len(args) == 1:
        seq_t = _sql_eval_row_arg(T, tpl, reasons, program, scope, args[0], source_column, layers, table_ctx, bindings)
        if isinstance(seq_t[0], _RowDateRange):
            (av, ah, ar, ae), (bv, bh, br, be) = seq_t[0].start, seq_t[0].end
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
        seq_t = _sql_eval_row_arg(T, tpl, reasons, program, scope, args[0], source_column, layers, table_ctx, bindings)
        if isinstance(seq_t[0], _RowDateRange) and args[1] == "month of":
            return _RowDateGroups(seq_t[0]), None, None, None
        raise NoSQL("the word 'group' has no row-level SQL yet (step %r of %s)" % (s["name"], program))
    if word == "count each" and len(args) == 1:
        grp_t = _sql_eval_row_arg(T, tpl, reasons, program, scope, args[0], source_column, layers, table_ctx, bindings)
        if isinstance(grp_t[0], _RowDateGroups):
            return _RowMonthMap(grp_t[0].date_range), None, None, None
        raise NoSQL("the word 'count each' has no row-level SQL yet (step %r of %s)" % (s["name"], program))
    if word in ("first group", "last group") and len(args) == 2:
        mm_t = _sql_eval_row_arg(T, tpl, reasons, program, scope, args[0], source_column, layers, table_ctx, bindings)
        amt_t = _sql_eval_row_arg(T, tpl, reasons, program, scope, args[1], source_column, layers, table_ctx, bindings)
        if isinstance(mm_t[0], _RowMonthMap) and isinstance(amt_t[0], str):
            return _RowFirstLastMonth(mm_t[0].date_range, amt_t, "first" if word == "first group" else "last"), None, None, None
        raise NoSQL("the word %r has no row-level SQL yet (step %r of %s)" % (word, s["name"], program))
    if word not in tpl:
        raise NoSQL("the word %r has no SQL yet (step %r of %s)" % (word, s["name"], program))
    if tpl[word] in ("@column", "@whole column"):
        col = _sql_const_text(T, scope, args[1]) if len(args) == 2 else None
        if col is None:
            raise NoSQL("%s takes a non-constant field name" % program)
        if args[0] == p["takes"] and bindings is None:
            if tpl[word] == "@column":
                return _column(col, layers), None, None, None
            c = _column(col, layers)
            val, h_col, r_col, e_col, nmh = _sql_col_expr(tpl[word], col, c)
            return _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh)
        target_t = _sql_value(T, tpl, reasons, program, scope, args[0], source_column, layers, table_ctx, bindings)
        if isinstance(target_t[0], _RowRecord) and tpl[word] == "@column":
            found = target_t[0].get(col)
            if found is not None:
                return found
            if target_t[0].base_is_input:
                return _column(col, layers), None, None, None
            mismatch = dl.field_spelling([k for k, _ in target_t[0].entries], col)
            if mismatch is not None:
                return _layer(layers, "NULL", held_col="1", reason=_sql_lit(mismatch.note), eager=None, null_means_held=False)
            return "NULL", None, None, None
        raise NoSQL("%s takes a field of something other than its row" % program)
    if tpl[word].startswith("@"):
        raise NoSQL("the word %r has no SQL yet (step %r of %s)" % (word, s["name"], program))

    if word == "unsure as" and args and dl.arg_kind(args[0]) == "text":
        kind_val = args[0][1:-1]
        if kind_val not in dl.unsure_kinds():
            raise ValueError("%r is not a kind of unsure (rows/unsure.csv: %s)" % (kind_val, ", ".join(dl.unsure_kinds())))
    parts, hpreds, notes, eagers = [], [], [], []
    for a, sl in zip(args, slots):
        hp, note, egr = None, None, None
        k = dl.arg_kind(a)
        if sl == "program":
            raise NoSQL("%s hands a program to %r; SQL here has no lists" % (program, word))
        if k == "ctx":
            parts.append(_sql_lit(dl.ctx_value(_ctx(T, a[1:], scope))))
        elif k == "text":
            parts.append(_sql_lit(a[1:-1]))
        elif k == "number":
            parts.append(number(a))
        else:
            value, hp, note, egr = _sql_value(T, tpl, reasons, program, scope, a, source_column, layers, table_ctx, bindings)
            if not isinstance(value, str) and value is not _ROW_KEYS_SENTINEL:
                raise NoSQL("%s hands a structured value to scalar word %r in SQL" % (program, word))
            parts.append(value)
        hpreds.append(hp)
        notes.append(note)
        eagers.append(egr)

    if word == "is one of" and len(parts) == 2 and parts[1] is _ROW_KEYS_SENTINEL and table_ctx is not None:
        if parts[0] is _ROW_KEYS_SENTINEL:
            raise NoSQL("the word 'keys of' has no SQL yet (step %r of %s)" % (s["name"], program))
        val = _sql_has_column(table_ctx[0], table_ctx[1], parts[0])
        hp = hpreds[0]
        if hp:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
            h_col = "(CASE WHEN %s THEN 1 END)" % hp
        else:
            h_col = None
        return _layer(layers, val, held_col=h_col, reason=notes[0], eager=eagers[0], null_means_held=False)
    if any(part is _ROW_KEYS_SENTINEL for part in parts):
        raise NoSQL("the word 'keys of' has no SQL yet (step %r of %s)" % (s["name"], program))

    val, h_col, r_col, e_col, nmh = _sql_apply_scalar(word, tpl, reasons, parts, hpreds, notes, eagers)
    return _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh)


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
    def __init__(self, val, held=None, reason=None, eager=None):
        self.val, self.held, self.reason, self.eager = val, held, reason, eager


class _TRel:
    def __init__(self, kind, cte, alias=None, where=None, held=None, reason=None, eager=None):
        self.kind, self.cte, self.alias, self.where = kind, cte, alias, where
        self.held, self.reason, self.eager = held, reason, eager


class _TRowRef:
    def __init__(self, alias):
        self.alias = alias


class _TRowKeys:
    def __init__(self, row_ref):
        self.row_ref = row_ref


class _TGroups:
    def __init__(self, groups_cte, rows_cte, row_kind, held=None, reason=None, eager=None):
        self.groups_cte = groups_cte
        self.rows_cte = rows_cte
        self.row_kind = row_kind
        self.held, self.reason, self.eager = held, reason, eager


class _TRowRecord:
    def __init__(self, entries=None):
        self.entries = list(entries or [])

    def with_field(self, key, scalar):
        out = []
        replaced = False
        for k, v in self.entries:
            if k == key:
                out.append((k, scalar))
                replaced = True
            else:
                out.append((k, v))
        if not replaced:
            out.append((key, scalar))
        return _TRowRecord(out)


class _TGroupResult:
    def __init__(self, s_cte, scalar, held=None, reason=None, eager=None, counted_cols=None):
        self.s_cte = s_cte
        self.scalar = scalar
        self.held, self.reason, self.eager = held, reason, eager
        self.counted_cols = counted_cols


_GID_COLS = ('"derpish gid"', '"derpish gk_v"', '"derpish gk_h"', '"derpish gk_r"', '"derpish gk_e"')


class _TableSQL:
    """Compile a table-level (list-taking, scalar/list/group-returning) Derpish program into one SQLite SELECT."""

    def __init__(self, T, scope, table, order_col=None, schema=None):
        self.T = T
        self.scope = scope
        self.table = table
        self.order_col = order_col
        self.schema = schema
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
                prog_name, self.tpl, self.reasons, [item.val], [item.held], [item.reason], [item.eager])
            return self._bind_scalar(val, h_col, r_col, e_col, nmh)
        raise NoSQL("the word %r has no SQL yet" % prog_name)

    def _item_for_rel(self, rel, alias):
        if rel.kind == "row":
            return _TRowRef(alias)
        return _TScalar(alias + ".v", "(%s.h IS NOT NULL)" % alias, alias + ".r", alias + ".e")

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

    def _eval_step(self, s, frames):
        word = s["word"]
        program = frames[-1]["program"]
        slots, _ = self.T.slots(word, self.scope)
        args = s["args"].split("|") if s["args"] else []

        # User-defined program call
        if self.T.word(word, self.scope)[0] == "program":
            q = self.T.program(word, self.scope)
            qtakes = q["takes"].split("|")
            if "|" in q["gives"] or len(qtakes) != len(args):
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
            got = self._eval_ref(q["gives"], sub_frames)
            if call_key is not None:
                self.memo[call_key] = got
            return got

        # Field readers on row references
        if word in self.tpl and self.tpl[word] in ("@column", "@whole column"):
            target = self._eval_ref(args[0], frames)
            if not isinstance(target, _TRowRef):
                raise NoSQL("%s takes a field of something other than a table row" % program)
            if dl.arg_kind(args[1]) not in ("text", "ctx"):
                raise NoSQL("%s takes a non-constant field name" % program)
            col = args[1][1:-1] if dl.arg_kind(args[1]) == "text" else str(dl.ctx_value(_ctx(self.T, args[1][1:], self.scope)))
            c = self.col_ref(target, col)
            if self.tpl[word] == "@column":
                return _TScalar(c, None, None, None)
            val, h_col, r_col, e_col, nmh = _sql_col_expr(self.tpl[word], col, c)
            return self._bind_scalar(val, h_col, r_col, e_col, nmh)

        # Row-key and group-key inspection
        if word == "keys of":
            target = self._eval_ref(args[0], frames)
            if isinstance(target, _TRowRef):
                return _TRowKeys(target)
            if isinstance(target, _TGroups):
                if self.gid:
                    raise NoSQL("keys of inside each pile has no SQL yet (%s)" % program)
                body = (
                    'SELECT "derpish gid" AS ord, "derpish gk_v" AS v, "derpish gk_h" AS h, '
                    '"derpish gk_r" AS r, "derpish gk_e" AS e FROM %s' % _q(target.groups_cte)
                )
                return _TRel("scalar", self._add_cte(body), held=target.held, reason=target.reason, eager=target.eager)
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
            gk_bucket = "(CASE WHEN typeof(\"derpish gk_v\") IN ('integer', 'real') THEN 'num' ELSE typeof(\"derpish gk_v\") END)"
            groups_body = (
                'SELECT ROW_NUMBER() OVER ('
                'ORDER BY ("derpish gk_h" IS NOT NULL) ASC, '
                'CASE WHEN "derpish gk_h" IS NULL THEN (+"derpish gk_v") COLLATE BINARY END ASC, '
                '_first_ord ASC'
                ') AS "derpish gid", '
                '"derpish gk_v", "derpish gk_h", "derpish gk_r", "derpish gk_e", _gk_t '
                'FROM ('
                'SELECT MIN("derpish ord") AS _first_ord, '
                '"derpish gk_v", "derpish gk_h", "derpish gk_r", "derpish gk_e", %s AS _gk_t '
                'FROM %s '
                'GROUP BY %s, (+"derpish gk_v") COLLATE BINARY, '
                '("derpish gk_h" IS NOT NULL), (+"derpish gk_r") COLLATE BINARY'
                ')' % (gk_bucket, _q(keyed_cte), gk_bucket)
            )
            groups_cte = self._add_cte(groups_body)
            k_bucket = "(CASE WHEN typeof(k.\"derpish gk_v\") IN ('integer', 'real') THEN 'num' ELSE typeof(k.\"derpish gk_v\") END)"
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
            return _TGroups(groups_cte, tagged_cte, rel.kind, held=rel.held, reason=rel.reason, eager=rel.eager)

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
                pile_rel = _TRel(grp.row_kind, grp.rows_cte)
                out = self._apply_prog_to_item(pile_prog, pile_rel, frames)
            finally:
                self.gid = False
            if not isinstance(out, _TScalar):
                self.s_cte = prev_s
                raise NoSQL("each pile(%s) must produce a scalar per group in SQL" % pile_prog)
            return _TGroupResult(self.s_cte, out, held=grp.held, reason=grp.reason, eager=grp.eager)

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
            return self._wrap_rel_hold(rel, q, None, None, None, False)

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
            cur_cte, cur_where = self._emit_row_layers(rel, alias, layers) if layers else (rel.cte, rel.where)
            cur_rel = _TRel(rel.kind, cur_cte, alias=rel.alias, where=cur_where, held=rel.held, reason=rel.reason, eager=rel.eager)
            ok_cond = self._truthy(pred)
            if word == "count where":
                cond = self._rel_cond(cur_rel, alias, ok_cond)
                sj = self._s_join(alias, cond) if self.depth > 0 else ""
                q = "(SELECT COUNT(*) FROM %s AS %s%s WHERE %s)" % (_q(cur_cte), alias, sj, cond)
            elif word == "any where":
                cond = self._rel_cond(cur_rel, alias, ok_cond)
                sj = self._s_join(alias, cond) if self.depth > 0 else ""
                q = "(EXISTS (SELECT 1 FROM %s AS %s%s WHERE %s))" % (_q(cur_cte), alias, sj, cond)
            else:
                bad = "(NOT (%s))" % ok_cond
                cond = self._rel_cond(cur_rel, alias, bad)
                sj = self._s_join(alias, cond) if self.depth > 0 else ""
                q = "(NOT EXISTS (SELECT 1 FROM %s AS %s%s WHERE %s))" % (_q(cur_cte), alias, sj, cond)
            return self._wrap_rel_hold(rel, q, None, None, None, False)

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
            finally:
                self.depth -= 1
                self.row_layers = None
            if isinstance(out, _TRowRecord):
                out = _TScalar(_record_json_expr([
                    (k, (sc.val, sc.held, sc.reason, sc.eager)) for k, sc in out.entries
                ]))
            if not isinstance(out, _TScalar):
                raise NoSQL("each(%s) must produce a scalar per item in SQL" % prog_name)
            cur_cte, cur_where = self._emit_row_layers(rel, alias, layers)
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
            return _TRel("scalar", self._add_cte(body), held=rel.held, reason=rel.reason, eager=rel.eager)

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
                cond = ("(%s) AND (%s)" % (rel.where, self._truthy(pred))) if rel.where else self._truthy(pred)
                return _TRel(rel.kind, rel.cte, alias=alias, where=cond, held=rel.held, reason=rel.reason, eager=rel.eager)
            cur_cte, cur_where = self._emit_row_layers(rel, alias, layers)
            cond = ("(%s) AND (%s)" % (cur_where, self._truthy(pred))) if cur_where else self._truthy(pred)
            sj = self._s_join(alias, cond)
            gid_sel = ('%s."derpish gid", ' % alias) if self.gid else ""
            if rel.kind == "scalar":
                body = "SELECT %s%s.ord, %s.v, %s.h, %s.r, %s.e FROM %s AS %s%s WHERE %s" % (
                    gid_sel, alias, alias, alias, alias, alias, _q(cur_cte), alias, sj, cond)
                return _TRel("scalar", self._add_cte(body), held=rel.held, reason=rel.reason, eager=rel.eager)
            def row_keep_body(a=alias, c=cur_cte, w=cond, j=sj, g=self.gid):
                cols = (['%s."derpish gid"' % a] if g else []) + ['%s."derpish ord"' % a] + [
                    "%s.%s" % (a, _q(ca)) for ca in self.inputs.values()]
                return "SELECT %s FROM %s AS %s%s WHERE %s" % (", ".join(cols), _q(c), a, j, w)
            return _TRel("row", self._add_cte(row_keep_body), held=rel.held, reason=rel.reason, eager=rel.eager)

        if word == "without repeats":
            if self.depth > 0:
                raise NoSQL("without repeats inside a correlated row loop has no SQL yet (%s)" % program)
            rel = self._eval_arg(args[0], "list", frames)
            if not isinstance(rel, _TRel) or rel.kind != "scalar":
                raise NoSQL("without repeats requires a scalar list in SQL (%s)" % program)
            alias = rel.alias or self.next_alias()
            gid_sel = '"derpish gid", ' if self.gid else ""
            gid_part = 'PARTITION BY "derpish gid" ' if self.gid else ""
            body = (
                "SELECT %sROW_NUMBER() OVER ("
                "%sORDER BY (h IS NOT NULL) ASC, CASE WHEN h IS NULL THEN (+v) COLLATE BINARY END ASC, first_ord ASC"
                ") AS ord, v, h, r, e FROM ("
                "SELECT %sMIN(ord) AS first_ord, v, h, r, e FROM %s "
                "GROUP BY %stypeof(v), (+v) COLLATE BINARY, (h IS NOT NULL), (+r) COLLATE BINARY, (+e) COLLATE BINARY"
                ")" % (gid_sel, gid_part, gid_sel, self._from_rel(rel, alias), gid_sel)
            )
            return _TRel("scalar", self._add_cte(body), held=rel.held, reason=rel.reason, eager=rel.eager)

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
            kh_expr = ("(CASE WHEN %s THEN 1 END)" % key_sc.held) if key_sc.held else "NULL"
            sj = self._s_join(alias, key_sc.val, kh_expr, cur_where)
            from_sql = ("%s AS %s%s WHERE %s" % (_q(cur_cte), alias, sj, cur_where)) if cur_where else ("%s AS %s%s" % (_q(cur_cte), alias, sj))
            gid_part = 'PARTITION BY "derpish gid" ' if self.gid else ""
            if rel.kind == "scalar":
                gid_out = '"derpish gid", ' if self.gid else ""
                gid_in = ('%s."derpish gid", ' % alias) if self.gid else ""
                body = (
                    "SELECT %sROW_NUMBER() OVER ("
                    "%sORDER BY (kh IS NOT NULL) ASC, CASE WHEN kh IS NULL THEN (+kv) COLLATE BINARY END ASC, ord ASC"
                    ") AS ord, v, h, r, e FROM ("
                    "SELECT %s%s.ord, %s.v, %s.h, %s.r, %s.e, %s AS kv, %s AS kh FROM %s)"
                    % (gid_out, gid_part, gid_in, alias, alias, alias, alias, alias, key_sc.val, kh_expr, from_sql)
                )
                return _TRel("scalar", self._add_cte(body), held=rel.held, reason=rel.reason, eager=rel.eager)
            # Row relation: defer column projection until self.inputs is finalized.
            def row_order_body(a=alias, kv=key_sc.val, kh=kh_expr, fsql=from_sql, g=self.gid):
                gid_out = '"derpish gid", ' if g else ""
                gid_in = ('%s."derpish gid", ' % a) if g else ""
                gid_p = 'PARTITION BY "derpish gid" ' if g else ""
                cols = [_q(col_alias) for col_alias in self.inputs.values()]
                proj_outer = (", " + ", ".join(cols)) if cols else ""
                proj_inner = (", " + ", ".join("%s.%s" % (a, c) for c in cols)) if cols else ""
                return (
                    'SELECT %sROW_NUMBER() OVER ('
                    '%sORDER BY (kh IS NOT NULL) ASC, CASE WHEN kh IS NULL THEN (+kv) COLLATE BINARY END ASC, "derpish ord" ASC'
                    ') AS "derpish ord"%s FROM ('
                    'SELECT %s%s."derpish ord"%s, %s AS kv, %s AS kh FROM %s)'
                    % (gid_out, gid_p, proj_outer, gid_in, a, proj_inner, kv, kh, fsql)
                )
            return _TRel("row", self._add_cte(row_order_body), held=rel.held, reason=rel.reason, eager=rel.eager)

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
            return _TRel("scalar", self._add_cte(body), held=hp, reason=r_col, eager=e_col)

        if word == "count different":
            rel = self._eval_arg(args[0], "list", frames)
            if not isinstance(rel, _TRel) or rel.kind != "scalar":
                raise NoSQL("count different requires a scalar list in SQL (%s)" % program)
            alias = rel.alias or self.next_alias()
            q = "(SELECT COUNT(*) FROM (SELECT 1 FROM %s GROUP BY typeof(v), (+v) COLLATE BINARY, (h IS NOT NULL), (+r) COLLATE BINARY))" % (
                self._from_rel_scoped(rel, alias))
            return self._wrap_rel_hold(rel, q, None, None, None, False)

        if word in ("first of", "last of"):
            rel = self._eval_arg(args[0], "list", frames)
            if not isinstance(rel, _TRel) or rel.kind != "scalar":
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
            return self._wrap_rel_hold(rel, val, h_col, r_col, e_col, False)

        if word in ("smallest of", "largest of"):
            rel = self._eval_arg(args[0], "list", frames)
            if not isinstance(rel, _TRel) or rel.kind != "scalar":
                raise NoSQL("%s requires a scalar list in SQL (%s)" % (word, program))
            alias = rel.alias or self.next_alias()
            from_sql = self._from_rel_scoped(rel, alias)
            what = "smallest" if word == "smallest of" else "largest"
            agg = "MIN" if word == "smallest of" else "MAX"
            empty_msg = _sql_lit("nothing to take the %s of" % what)
            miss_msg = _sql_lit("a missing one, so the %s is not known" % what)
            exists_q = "EXISTS (SELECT 1 FROM %s)" % from_sql
            bad_where = "(%s.h IS NOT NULL OR %s.v IS NULL)" % (alias, alias)
            bad_cond = self._rel_cond(rel, alias, bad_where)
            has_bad = "EXISTS (SELECT 1 FROM %s AS %s WHERE %s)" % (_q(rel.cte), alias, bad_cond)
            bad_r = ("(SELECT CASE WHEN %s.h IS NOT NULL THEN %s.r ELSE %s END FROM %s AS %s "
                     "WHERE %s ORDER BY %s.ord ASC LIMIT 1)" % (alias, alias, miss_msg, _q(rel.cte), alias, bad_cond, alias))
            bad_e = ("(SELECT %s.e FROM %s AS %s WHERE %s ORDER BY %s.ord ASC LIMIT 1)"
                     % (alias, _q(rel.cte), alias, bad_cond, alias))
            val = "(CASE WHEN %s AND NOT %s THEN (SELECT %s((+%s.v) COLLATE BINARY) FROM %s) END)" % (
                exists_q, has_bad, agg, alias, from_sql)
            h_col = "(CASE WHEN NOT %s OR %s THEN 1 END)" % (exists_q, has_bad)
            r_col = "(CASE WHEN NOT %s THEN %s WHEN %s THEN %s END)" % (exists_q, empty_msg, has_bad, bad_r)
            e_col = "(CASE WHEN %s THEN %s END)" % (has_bad, bad_e)
            return self._wrap_rel_hold(rel, val, h_col, r_col, e_col, False)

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
            bad_r = ("(SELECT %s FROM %s AS %s WHERE %s ORDER BY %s.ord ASC LIMIT 1)"
                     % (bad_reason, _q(rel.cte), alias, bad_cond, alias))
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

        # Row construction inside table programs (e.g. `each(channels, main route)`)
        if word == "new row":
            key_str = _sql_const_text(self.T, self.scope, args[0]) if len(args) == 2 else None
            if key_str is None:
                raise NoSQL("new row requires a constant field name in SQL (step %r of %s)" % (s["name"], program))
            val_sc = self._eval_arg(args[1], "thing", frames)
            if not isinstance(val_sc, _TScalar):
                raise NoSQL("new row value must be a scalar in SQL (step %r of %s)" % (s["name"], program))
            return _TRowRecord([(key_str, val_sc)])

        if word == "with":
            key_str = _sql_const_text(self.T, self.scope, args[1]) if len(args) == 3 else None
            if key_str is None:
                raise NoSQL("with requires a constant field name in SQL (step %r of %s)" % (s["name"], program))
            base = self._eval_arg(args[0], "thing", frames)
            if not isinstance(base, _TRowRecord):
                raise NoSQL("with inside table SQL expects a constructed row (step %r of %s)" % (s["name"], program))
            val_sc = self._eval_arg(args[2], "thing", frames)
            if not isinstance(val_sc, _TScalar):
                raise NoSQL("with value must be a scalar in SQL (step %r of %s)" % (s["name"], program))
            return base.with_field(key_str, val_sc)

        # Evaluate arguments for scalar words (plus list-valued `either`, `held when`, `plus` and reflexive `is`)
        if word not in self.tpl:
            raise NoSQL("the word %r has no SQL yet (step %r of %s)" % (word, s["name"], program))
        if self.tpl[word].startswith("@"):
            raise NoSQL("the word %r has no SQL yet in this shape (step %r of %s)" % (word, s["name"], program))
        if word == "unsure as" and args and dl.arg_kind(args[0]) == "text":
            kind_val = args[0][1:-1]
            if kind_val not in dl.unsure_kinds():
                raise ValueError("%r is not a kind of unsure (rows/unsure.csv: %s)" % (kind_val, ", ".join(dl.unsure_kinds())))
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
            val = _sql_has_column(self.table, self.schema, needle.val)
            if needle.held:
                val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (needle.held, val)
                h_col = "(CASE WHEN %s THEN 1 END)" % needle.held
            else:
                h_col = None
            return self._bind_scalar(val, h_col, needle.reason, needle.eager, False)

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
            return _TRel(v_rel.kind, v_rel.cte, alias=v_rel.alias, where=v_rel.where,
                         held=hold_sc.held, reason=hold_sc.reason, eager=hold_sc.eager)

        if word == "either" and isinstance(evaled[1], _TRel) and isinstance(evaled[2], _TRel):
            cond, t_rel, e_rel = evaled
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
                return _TRel(t_rel.kind, t_rel.cte, alias=t_rel.alias, where=t_rel.where,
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
            return _TRel("scalar", self._add_cte(body), held=hold_sc.held, reason=hold_sc.reason, eager=hold_sc.eager)

        if word == "is" and isinstance(evaled[0], _TRel) and isinstance(evaled[1], _TRel):
            a_rel, b_rel = evaled
            if a_rel.cte == b_rel.cte and a_rel.where == b_rel.where and a_rel.alias == b_rel.alias:
                hp = _sql_any_pred([a_rel.held, b_rel.held])
                r_col = _sql_coalesce([a_rel.reason, b_rel.reason])
                e_col = _sql_coalesce([a_rel.eager, b_rel.eager])
                if hp:
                    return self._bind_scalar("(CASE WHEN %s THEN NULL ELSE 1 END)" % hp, None, r_col, e_col, True)
                return self._bind_scalar("1", None, None, None, False)
            raise NoSQL("comparing two distinct lists with 'is' has no SQL yet (%s)" % program)

        if not all(isinstance(x, _TScalar) for x in evaled):
            raise NoSQL("%s hands a list/row to scalar word %r in SQL" % (program, word))
        parts = [x.val for x in evaled]
        hpreds = [x.held for x in evaled]
        notes = [x.reason for x in evaled]
        eagers = [x.eager for x in evaled]
        val, h_col, r_col, e_col, nmh = _sql_apply_scalar(word, self.tpl, self.reasons, parts, hpreds, notes, eagers)
        return self._bind_scalar(val, h_col, r_col, e_col, nmh)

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
            return (
                'WITH %s SELECT '
                '(CASE WHEN s."derpish gk_h" IS NOT NULL THEN NULL ELSE s."derpish gk_v" END) AS group_key, '
                's."derpish gk_r" AS group_key_hold_reason, '
                '%s AS answer, %s AS hold_reason '
                'FROM %s AS s ORDER BY s."derpish gid" ASC'
                % (", ".join(all_ctes), ans, ans_r, _q(res.s_cte)),
                "groups",
            )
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
