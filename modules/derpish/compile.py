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
  - Program approval gate (R8): every SQLite compile/run entry point (`to_sql`, `load_sql`, `checked_sql`,
    `run_sql_table`, `run_sql_rows`, `stage_sql_rows`, `sql_fields`, `sql_kind`, `check_sql_table`,
    `sql_table_problems`, and CLI `compile.py sql`) enforces `rows/program-gate.csv` at compile time on the program
    and every program it reaches transitively (default `data="unstated"`, refusing `proposed` and `rejected`
    programs unless explicitly run on `data="sandbox"` or `data="proposed"`).
  - Compare hold status (`answer IS NULL` / `hold_reason IS NOT NULL`) separately from diagnostic text formatting,
    since SQLite `quote()` formats blobs (`X'41'`) and floats (`1.0e+20`) differently from Python `repr()`.

  python compile.py python PROGRAM --scope S          the program as a Python module
  python compile.py sql PROGRAM --scope S --table T [--schema SCH] [--order-col COL] [--pack P] [--data D]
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
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import derpish as dl  # noqa: E402


class NoSQL(Exception):
    """Why a program has no SQL yet."""


class ProgramGateError(NoSQL):
    """A program (or one it reaches) waits at the R8 approval gate for the requested data state."""

    def __init__(self, waits):
        self.waits = waits
        super().__init__(waits.note)


class SQLTableError(ValueError):
    """A SQLite table or view violates the Derpish SQL parity boundary."""


def _check_sql_program_gate(T, program, scope, data="unstated", seen=None):
    """Refuse to emit compiled SQLite if `program` or any reachable dependency fails `T.gate(p, data)`."""
    seen = set() if seen is None else seen
    p = T.program(program, scope)
    if p is None:
        return
    key = (p["program"], p["scope"])
    if key in seen:
        return
    seen.add(key)
    waits = T.gate(p, data)
    if waits is not None:
        raise ProgramGateError(waits)
    for s in T.steps.get(key, []):
        word = s["word"]
        if T.program(word, scope) is not None:
            _check_sql_program_gate(T, word, scope, data, seen)
        args = s["args"].split("|") if s["args"] else []
        if word in T.words or T.program(word, scope) is not None:
            slots, _ = T.slots(word, scope)
            for arg, slot in zip(args, slots):
                if slot == "program" and T.program(arg, scope) is not None:
                    _check_sql_program_gate(T, arg, scope, data, seen)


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
HELPERS = [dl._with_hold_note, dl.collection_hold, dl.every_where, dl._list_holds, dl.put_together, dl.list_count, dl.not_in, dl.out_of, dl.unsure_as, dl._sort, dl._TypedGroups, dl._pile_map, dl._groups, dl._checked_date, dl.read_date, dl._checked_cents, dl.read_cents, dl.days_from, dl._day, dl.month_of, dl.week_of, dl.quarter_of, dl.year_of, dl._no_day, dl.day_of_month, dl.share_out, dl._non_number_hold, dl.divided_by, dl._HeldType, dl.Held, dl.held_last, dl.group_keys, dl.day_before, dl.days_after, dl._ends, dl.smallest_of, dl.largest_of, dl.first_n_of, dl.last_n_of, dl._round_units, dl._round_ratio, dl._scaled_decimal, dl.rounded_to, dl.next_after, dl.every_nth, dl.as_it_was_at, dl.up_to_n_tries, dl._held3, dl.then_, dl.came_in_time, dl.rounded_dir, dl.pair_up, dl.multiple, dl.who_can, dl.local_time, dl.every_day_at, dl.day_each_month, dl.is_allowed, dl.median_of, dl.match_by, dl.match_all_by, dl.compare, dl.split_at, dl.set_aside, dl.first_where, dl._both, dl._any_of, dl._held2, dl.field_spelling, dl._field, dl.id_gate, dl.whole_field, dl.is_empty, dl.add_up, dl._CountedType, dl.Counted, dl.counted_total, dl.total_of, dl.add_up_each, dl.divide_each, dl.same_value, dl.ending_of, dl.one_of_values, dl._count, dl.numbered_from, dl.from_place]


def _groups_by(xs, key):
    return _groups(xs, key)


# Emit imports and reserve their bindings from the same rows.
_PY_IMPORTS = (("collections.abc", "collections.abc"), ("calendar", "calendar"), ("csv", "csv"), ("datetime", "dt"), ("decimal", "decimal"),
               ("fractions", "fractions"), ("functools", "functools"), ("os", "os"), ("re", "re"), ("unicodedata", "unicodedata"))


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
    # Cover direct calls, handed-on words and dynamic choices with the same slot rule.
    for word, row in T.words.items():
        slots = row["takes"].split("|")
        refs = ["{%d}" % i for i, slot in enumerate(slots, 1) if slot in ("list", "groups")]
        if refs and word in tpl:
            tpl[word] = "(___hold if (___hold := collection_hold(%s)) is not None else %s)" % (
                ", ".join(refs), tpl[word])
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
    code = fill(tpl[s["word"]], parts)
    if s["word"] == "field" and len(args) == 2 and dl.arg_kind(args[1]) in ("text", "ctx"):
        col = args[1][1:-1] if dl.arg_kind(args[1]) == "text" else str(dl.ctx_value(_ctx(T, args[1][1:], scope)))
        mode = _id_field_mode(T, scope, col)
        if mode is not None:
            return "id_gate(%s, %r)" % (code, mode)
    return code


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
_SQL_HELD1_DATE_WORDS = {"week of", "year of"}
# Whole-number-only SQL for multiple(); rows/targets.csv holds the templates and reasons.
_SQL_ROUND_STEP_WORDS = {"rounded up to nearest", "rounded down to nearest"}
_SQL_INF = "1.7976931348623157e308"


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


_SQL_ARITH_WORDS = {"plus", "minus", "times", "divided by"}


def _sql_coalesce(xs):
    uniq = list(dict.fromkeys(x for x in xs if x))
    if not uniq:
        return None
    return uniq[0] if len(uniq) == 1 else "COALESCE(%s)" % ", ".join(uniq)


def _lazy_limit(outer_held, outer_limit, inner_limit):
    """Select an arithmetic range-limit signal lazily when an outer hold wraps an inner value."""
    if outer_limit is None and inner_limit is None:
        return None
    if outer_held is None:
        return _sql_coalesce([outer_limit, inner_limit])
    return "(CASE WHEN %s THEN %s ELSE %s END)" % (outer_held, outer_limit or "NULL", inner_limit or "NULL")


def _sql_strict_limit(hpreds, notes, limits, own_l=None, *, parts=None, null_is_hold=False):
    """Propagate runtime SQLite arithmetic range-limit holds across strict words without turning ordinary holds into limits."""
    cands = [x for x in limits if x] + ([own_l] if own_l else [])
    if not cands:
        return None
    raw = _sql_coalesce(cands)
    if not any(limits):
        return raw
    distinct = {
        (hp, r, l, p if null_is_hold and hp is None else None)
        for hp, r, l, p in zip(hpreds, notes, limits, parts or [None] * len(hpreds))
        if hp is not None or l is not None or (null_is_hold and p is not None)
    }
    if len(distinct) <= 1:
        return raw
    ord_hs = []
    for i, (hp, l) in enumerate(zip(hpreds, limits)):
        if hp is not None:
            ord_hs.append(hp if l is None else "(%s AND (%s) IS NULL)" % (hp, l))
        elif null_is_hold and parts is not None:
            ord_hs.append("(%s IS NULL)" % parts[i])
    if not ord_hs:
        return raw
    return "(CASE WHEN NOT (%s) THEN %s END)" % (_sql_any_pred(ord_hs), raw)


def _sql_any_pred(ps):
    ps = list(dict.fromkeys(x for x in ps if x))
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


def _compile_sql_with_fields(T, program, scope, table, order_col=None, schema=None, *, table_cols=None, explicit_order=False, data="unstated"):
    _check_sql_program_gate(T, program, scope, data)
    try:
        sql, fields = _compile_row_sql(
            T, program, scope, table, order_col=order_col, schema=schema, table_cols=table_cols, explicit_order=explicit_order, data=data,
        )
        return sql, fields, "row"
    except ProgramGateError:
        raise
    except NoSQL as row_err:
        try:
            sql, fields, kind = _TableSQL(
                T, scope, table, order_col=order_col, schema=schema, table_cols=table_cols, data=data,
            ).compile_with_fields(program)
            return sql, fields, kind
        except ProgramGateError:
            raise
        except NoSQL as tbl_err:
            if _uses_list_word(T, program, scope):
                raise tbl_err
            raise row_err


def load_sql(conn, T, program, scope, table, *, data="unstated"):
    """Bind a row recipe to declared names and order the scan explicitly by its primary key (in Unicode code-point
    order) or an unshadowed implicit `rowid` alias (`rowid`, `_rowid_`, or `oid`)."""
    _check_sql_program_gate(T, program, scope, data)
    resolved_schema, _resolved_name, obj_type, is_wr, _is_strict = _sql_table_meta(conn, table)
    if resolved_schema is None:
        _mm_sc, mm_name = _sql_table_case_mismatch(conn, table)
        if mm_name is not None:
            return dl.Held("table %r is spelled %r in the source" % (table, mm_name), "cannot judge")
    columns = conn.execute("PRAGMA table_xinfo(%s)" % _q(table)).fetchall()
    pk_cols = [r for r in sorted(columns, key=lambda r: r[5]) if r[5]]
    keys = [r[1] for r in pk_cols]
    table_cols = tuple(r[1] for r in columns if r[6] != 1) if columns else None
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
    sql, fields = _compile_row_sql(
        T, program, scope, table,
        keys=keys, table_cols=table_cols, explicit_order=explicit_order, rowid_alias=rowid_alias or "rowid",
        pk_tie_rowid=pk_tie_rowid, data=data,
    )
    for name in fields:
        mismatch = dl.field_spelling(names, name)
        if mismatch is not None:
            return mismatch
    if order_hold is not None:
        return order_hold
    return sql


def to_sql(T, program, scope, table, *, order_col=None, schema=None, cols=None, data="unstated"):
    """One SELECT that works out `program` for `table` (one row per input row for row-level programs, one summary
    row for scalar table-level list programs, or one ordered row per item for scalar-list programs), or NoSQL saying
    why not.

    Pass `order_col` to use an explicit verified source-order column (`src."<order_col>"`) instead of `src.rowid`
    (emitting explicit `ORDER BY` on both direct and layered row-level queries while keeping default SQL unchanged
    when `order_col` is omitted). Pass `schema` to qualify the source table as separately quoted `"schema"."table"`.
    Pass `cols` (exact declared column names of `table`) to enable compile-time schema inspection (`keys of`) and
    whole-row JSON serialization (`new row` / `with` embedding the input row). Pass `data` (`unstated`, `sandbox`,
    `proposed`, or `approved`) for the R8 program approval gate (`rows/program-gate.csv`).
    """
    table_cols = tuple(cols) if cols is not None else None
    return _compile_sql_with_fields(
        T, program, scope, table, order_col=order_col, schema=schema, table_cols=table_cols, data=data,
    )[0]


def sql_kind(T, program, scope, *, data="unstated"):
    """Return 'row' if `to_sql` produces one output row per input row, 'table' if it aggregates the whole table into
    one scalar answer row, 'list' if it returns an ordered list of scalar rows, or None if `to_sql` does not support
    the program yet (including when gated by `rows/program-gate.csv`)."""
    try:
        return _compile_sql_with_fields(T, program, scope, "rows", data=data)[2]
    except NoSQL:
        return None


def sql_fields(T, program, scope, *, cols=None, data="unstated"):
    """Return the exact ordered source column names read by `to_sql(T, program, scope, ...)`, or raise NoSQL."""
    table_cols = tuple(cols) if cols is not None else None
    return _compile_sql_with_fields(T, program, scope, "rows", table_cols=table_cols, data=data)[1]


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


def _sql_table_check(con, table, T, program, scope, *, require_raw=True, allow_raw_view=False, order_col=None, verify_order=True, schema=None, data="unstated"):
    """Run SQLite preflight checks and return `(problems, resolved_schema, resolved_name, fields, table_cols)`."""
    _check_sql_program_gate(T, program, scope, data)
    if schema is not None and (not isinstance(schema, str) or not schema):
        _sql, fields, _kind = _compile_sql_with_fields(T, program, scope, table, order_col=order_col, data=data)
        return ["schema must be a non-empty schema name"], None, None, fields, None
    resolved_schema, resolved_name, obj_type, is_without_rowid, is_strict = _sql_table_meta(con, table, schema=schema)
    if resolved_schema is not None:
        xinfo = con.execute("PRAGMA %s.table_xinfo(%s)" % (_q(resolved_schema), _q(resolved_name))).fetchall()
        q_target = _sql_table_ref(resolved_name, resolved_schema)
        table_cols = tuple(row[1] for row in xinfo if row[6] != 1) if xinfo else None
        _sql, fields, _kind = _compile_sql_with_fields(
            T, program, scope, resolved_name or table,
            order_col=order_col, schema=resolved_schema, table_cols=table_cols, data=data,
        )
    else:
        _sql, fields, _kind = _compile_sql_with_fields(T, program, scope, table, order_col=order_col, data=data)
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


def sql_table_problems(con, table, T, program, scope, *, require_raw=True, allow_raw_view=False, order_col=None, verify_order=True, schema=None, data="unstated"):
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
    """
    return _sql_table_check(
        con, table, T, program, scope,
        require_raw=require_raw, allow_raw_view=allow_raw_view, order_col=order_col, verify_order=verify_order, schema=schema, data=data,
    )[0]


def check_sql_table(con, table, T, program, scope, *, require_raw=True, allow_raw_view=False, order_col=None, verify_order=True, schema=None, data="unstated"):
    """Validate `table` via `sql_table_problems`, raising `SQLTableError` if any boundary check fails."""
    problems, _resolved_schema, _resolved_name, fields, _table_cols = _sql_table_check(
        con, table, T, program, scope,
        require_raw=require_raw, allow_raw_view=allow_raw_view, order_col=order_col, verify_order=verify_order, schema=schema, data=data,
    )
    if problems:
        raise SQLTableError("; ".join(problems))
    return fields


def checked_sql(con, table, T, program, scope, *, require_raw=True, allow_raw_view=False, order_col=None, verify_order=True, schema=None, data="unstated"):
    """Validate `table` on `con` and return SQL whose source FROM binds the resolved schema and table as separately
    quoted identifiers (`"schema"."table"`), preventing stale statement-cache hits when schemas change on `con`,
    with explicit `ORDER BY` at every result exit.
    """
    problems, resolved_schema, resolved_name, _fields, table_cols = _sql_table_check(
        con, table, T, program, scope,
        require_raw=require_raw, allow_raw_view=allow_raw_view, order_col=order_col, verify_order=verify_order, schema=schema, data=data,
    )
    if problems:
        raise SQLTableError("; ".join(problems))
    return _compile_sql_with_fields(
        T, program, scope, resolved_name or table,
        order_col=order_col, schema=resolved_schema, table_cols=table_cols, explicit_order=True, data=data,
    )[0]


def stage_sql_rows(T, program, scope, rows, *, data="unstated"):
    """Return SQL tuples or a Held in the original slot of each boolean input.

    Use before SQLite binding. Only independent row programs can safely
    leave a row out of the query. Keep run_sql_rows strict for whole batches.
    """
    _, fields = _compile_row_sql(T, program, scope, "staged", data=data)
    slots = []
    answers = iter(_run_bound_rows(T, program, scope, rows, fields, slots, data=data))
    return [next(answers) if result is None else result for result in slots]


def run_sql_rows(T, program, scope, rows, *, data="unstated"):
    """Run from Python records before SQLite adapters can erase type information.

    Only bind fields used by this program. Reject the batch on lossy bindings,
    including bool (would become 0/1), Held and NaN (would become NULL).
    """
    return _run_bound_rows(T, program, scope, rows, sql_fields(T, program, scope, data=data), data=data)


def _run_bound_rows(T, program, scope, rows, fields, slots=None, *, data="unstated"):
    """Validate at source positions. Only row staging supplies result slots."""
    import sqlite3
    from contextlib import closing

    if not fields:
        raise NoSQL("%s needs no source fields, use run_sql_table" % program)

    def bindings():
        for index, row in enumerate(rows, 1):
            values, flags = [], []
            for field in fields:
                label = "row %d field %r" % (index, field)
                if field not in row:
                    raise SQLTableError(label + " is missing")
                value = row[field]
                if slots is not None and type(value) is bool:
                    flags.append(dl.Held(label + " is a boolean", "cannot judge"))
                    continue
                if isinstance(value, dl.Held):
                    raise SQLTableError("%s held: %s" % (label, value.note))
                if (type(value) not in (type(None), int, float, str, bytes)
                        or value != value
                        or type(value) is int and not -2**63 <= value < 2**63):
                    raise SQLTableError("%s cannot bind %r without loss" % (label, value))
                values.append(value)
            if slots is not None:
                slots.append(dl.Held.join(flags) if flags else None)
            if not flags:
                yield values

    with closing(sqlite3.connect(":memory:")) as con:
        con.execute("CREATE TABLE staged (%s)" % ", ".join(map(_q, fields)))
        con.executemany("INSERT INTO staged VALUES (%s)" % ",".join("?" for _ in fields), bindings())
        return run_sql_table(con, "staged", T, program, scope, schema="main", data=data)


def json_staging_view_sql(source_table, view_name, columns, *, payload_col="payload", strict_rfc8259=None):
    """Build a strict RFC-8259 type-tagging JSON array staging view for SQLite (B35 warm-window).

    The source table MUST be untyped (`CREATE TABLE source(payload)`) so SQLite never coerces BLOB,
    INTEGER, or REAL payloads to TEXT. Every row is structurally gated (`typeof = 'text'`, no raw NUL
    bytes, strict RFC-8259 `json_valid(payload, 1) = 1` on SQLite 3.45+ rejecting JSON5,
    `json_type = 'array'`, and exact `json_array_length = len(columns)`). Bad rows emit an explicit
    `bad-row:*` tag into column 0 instead of crashing or being dropped, and each element preserves
    its source type (exact int64 `integer`, `overflow-integer:*`, finite `real`, `non-finite:*`,
    `NULL`, `bool:*`, printable `text:*`, `nested:*`).
    """
    import sqlite3

    cols = list(columns)
    if not cols:
        raise ValueError("json_staging_view_sql requires at least one column")
    if strict_rfc8259 is None:
        strict_rfc8259 = sqlite3.sqlite_version_info >= (3, 45, 0)
    p = _q(payload_col)
    valid_json = ("json_valid(%s, 1)" % p) if strict_rfc8259 else ("json_valid(%s)" % p)
    # SQLite JSON stops at a literal NUL and accepts a valid prefix before it.
    valid_json = "(instr(%s, char(0)) = 0 AND %s)" % (p, valid_json)
    n = len(cols)
    gate = (
        "typeof(%s) = 'text' AND %s = 1 AND json_type(%s) = 'array' AND json_array_length(%s) = %d"
        % (p, valid_json, p, p, n)
    )
    selects = ["rowid AS rowid"]
    for idx, col in enumerate(cols):
        path = "'$[%d]'" % idx
        jt = "json_type(%s, %s)" % (p, path)
        jx = "json_extract(%s, %s)" % (p, path)
        raw_token = "(%s -> %s)" % (p, path)
        # SQLite can decode an unpaired surrogate into invalid UTF-8 or truncate
        # an escaped NUL (\u0000) in json_extract on older builds (e.g. 3.40.1).
        # Keep the original quoted JSON token for diagnostics in both cases.
        text_value = r"(CASE WHEN instr(lower(%s), '\ud') OR instr(%s, '\u0000') THEN %s ELSE %s END)" % (
            raw_token, raw_token, raw_token, jx,
        )
        elem = (
            "(CASE "
            "WHEN %s = 'integer' AND typeof(%s) = 'integer' THEN %s "
            "WHEN %s = 'integer' THEN 'overflow-integer:' || CAST(%s AS TEXT) "
            "WHEN %s = 'real' AND typeof(%s) IN ('real', 'integer') AND (%s > -9e999 AND %s < 9e999) THEN %s "
            "WHEN %s = 'real' THEN 'non-finite:' || CAST(%s AS TEXT) "
            "WHEN %s = 'null' THEN NULL "
            "WHEN %s IN ('true', 'false') THEN 'bool:' || %s "
            "WHEN %s = 'text' THEN 'text:' || %s "
            "ELSE 'nested:' || COALESCE(%s, 'missing') "
            "END)" % (jt, jx, jx, jt, jx, jt, jx, jx, jx, jx, jt, jx, jt, jt, jt, jt, text_value, jt)
        )
        if idx == 0:
            bad_row = (
                "(CASE "
                "WHEN %s IS NULL THEN 'bad-row:null-payload' "
                "WHEN typeof(%s) <> 'text' THEN 'bad-row:' || typeof(%s) || '-payload' "
                "WHEN %s <> 1 THEN 'bad-row:malformed-rfc8259-json' "
                "WHEN json_type(%s) <> 'array' THEN 'bad-row:json-' || json_type(%s) "
                "ELSE 'bad-row:array-length-' || json_array_length(%s) "
                "END)" % (p, p, p, valid_json, p, p, p)
            )
            expr = "CASE WHEN %s THEN %s ELSE %s END AS %s" % (gate, elem, bad_row, _q(col))
        else:
            expr = "CASE WHEN %s THEN %s ELSE NULL END AS %s" % (gate, elem, _q(col))
        selects.append(expr)
    return "CREATE VIEW %s AS SELECT %s FROM %s" % (_q(view_name), ", ".join(selects), _q(source_table))


def run_sql_json_rows(T, program, scope, columns, payloads, *, data="unstated"):
    """Stage raw JSON array payloads through the strict RFC-8259 type-tagging view and execute `program`.

    Rejects JSON5, BLOB, malformed JSON, wrong-length arrays, non-arrays, non-finite JSON numbers,
    booleans, strings, and nested structures as Held diagnostics without crashing or losing rows.
    """
    import sqlite3
    from contextlib import closing

    with closing(sqlite3.connect(":memory:")) as con:
        con.execute("CREATE TABLE source(payload)")
        con.execute(json_staging_view_sql("source", "readings", columns))
        items = list(payloads)
        if items:
            con.executemany("INSERT INTO source VALUES (?)", [(item,) for item in items])
        return run_sql_table(
            con, "readings", T, program, scope,
            order_col="rowid", require_raw=False, schema="main", data=data,
        )


def run_sql_table(con, table, T, program, scope, *, require_raw=True, allow_raw_view=False, order_col=None, verify_order=True, schema=None, data="unstated"):
    """Validate `table` on `con`, bind the resolved `"schema"."table"` in the source FROM, and execute the query.

    Keeps preflight and execution together so connections with `cached_statements > 0` always read the exact table
    that passed preflight even as schemas are attached, detached, created, dropped, or rolled back.
    """
    sql = checked_sql(
        con, table, T, program, scope,
        require_raw=require_raw, allow_raw_view=allow_raw_view, order_col=order_col, verify_order=verify_order, schema=schema, data=data,
    )
    return con.execute(sql).fetchall()


_SQL_REASON_PRODUCERS = {
    "whole number field", "held when", "unsure as",
    "read date", "day before", "day of month", "month of",
    "ending of", "is empty",
}


def _row_has_reason_channel(T, program, scope, seen=None):
    """Return True when a row-level SQL program already carries a hold_reason output column."""
    seen = set() if seen is None else seen
    p = T.program(program, scope)
    if not p:
        return False
    key = (p["program"], p["scope"])
    if key in seen:
        return False
    seen.add(key)
    for s in T.steps.get(key, []):
        w = s["word"]
        if w in _SQL_REASON_PRODUCERS:
            return True
        if w == "field":
            args = s["args"].split("|")
            if len(args) >= 2:
                col = _sql_const_text(T, scope, args[1])
                if col is not None and (_id_field_mode(T, scope, col) is not None or _sql_numeric_field(T, program, scope, col)):
                    return True
        if T.program(w, scope) and _row_has_reason_channel(T, w, scope, seen):
            return True
    return False


def _to_row_sql(T, program, scope, table, order_col=None, schema=None, *, data="unstated"):
    return _compile_row_sql(T, program, scope, table, order_col=order_col, schema=schema, data=data)[0]


def _compile_row_sql(T, program, scope, table, order_col=None, schema=None, *, keys=None, table_cols=None, explicit_order=False,
                     rowid_alias="rowid", pk_tie_rowid=None, data="unstated"):
    """One SELECT that works out `program` for every row of `table`, plus exact source field names, or NoSQL."""
    _check_sql_program_gate(T, program, scope, data)
    p = T.program(program, scope)
    takes = p["takes"].split("|")
    if len(takes) != 1 or "|" in p["gives"]:
        raise NoSQL("%s takes %d things and gives %s; SQL here reads one row and gives one value" % (program, len(takes), p["gives"]))
    tpl = templates(T, "sql")
    reasons = templates(T, "sql reason")
    limit_tpl = templates(T, "sql limit")
    if not _row_has_reason_channel(T, program, scope):
        reasons = {k: v for k, v in reasons.items() if k not in _SQL_HELD2_WORDS or k in _SQL_ARITH_WORDS}
    layers = _Layers()
    table_ctx = (table, schema, table_cols)
    root_row = _SqlRow("source", scalar_col=takes[0])
    got = _sql_value(T, tpl, reasons, program, scope, p["gives"], {takes[0]: root_row}, layers, table_ctx, (program,), limit_tpl)
    if isinstance(got, _SqlRowKeys):
        raise NoSQL("the word 'keys of' has no standalone SQL yet (%s)" % program)
    if isinstance(got, _SqlRow):
        got = _serialize_row_json(got, tpl, reasons, layers, table_ctx, program, allow_missing_cols_hold=False)
    elif isinstance(got, _SqlJsonMixed):
        got = _resolve_mixed_top_level(got, tpl, reasons, layers, table_ctx, program)
    expr, _held, reason, _eager, _limit = got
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
        got = _sql_value(T, tpl, reasons, program, scope, p["gives"], {takes[0]: root_row}, None, table_ctx, (program,), limit_tpl)
        expr, _held, reason, _eager, _limit = _row_as_scalar(got, None, program, p["gives"])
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
        return "SELECT %s FROM %s%s" % (columns, source, order_by), fields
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
    for i, (value, held_col, why, eager, limit) in enumerate(layers):
        extra = ""
        if held_col is not None:
            extra += ", %s AS %s" % (held_col, _q(_STEP % ("h", i)))
        if why is not None:
            extra += ", %s AS %s" % (why, _q(_STEP % ("r", i)))
        if eager is not None:
            extra += ", %s AS %s" % (eager, _q(_STEP % ("e", i)))
        if limit is not None:
            extra += ", %s AS %s" % (limit, _q(_STEP % ("l", i)))
        ctes.append('%s AS MATERIALIZED (SELECT src.*, %s AS %s%s FROM %s AS src)'
                    % (layer(i + 1), value, _q(_STEP % ("v", i)), extra, layer(i)))
    order_by = " ORDER BY src.rowid ASC" if (order_col is not None or keys is not None or explicit_order) else ""
    return 'WITH %s SELECT %s FROM %s AS src%s' % (", ".join(ctes), columns, layer(len(layers)), order_by), fields


_STEP = "derpish %s%d"


class _Layers(list):
    """The steps worked out so far, each once: a step read twice is the same column (memo by program and name)."""
    def __init__(self):
        super().__init__()
        self.memo = {}
        self.inputs = {}
        self.bool_flags = {}


def _layer(layers, value, held_col=None, reason=None, eager=None, null_means_held=False, limit=None):
    """Put a worked-out step in its own layer and hand back (value, held_pred, reason, eager, limit).

    Steps that never produce a plain blank (all SQL arithmetic, comparison and date-part words) reuse
    `(v IS NULL)` as their held predicate, emitting zero extra CTE columns so pure chains stay compact (BP1).
    When `limit == reason` (pure arithmetic overflow chains), `limit` reuses the `r` column without emitting `l`.
    Only words that can yield both a plain blank and a hold (`day of month`, `either`) emit a separate `h` column.
    """
    if layers is None or (value.startswith("src.") and held_col is None and reason is None and eager is None and limit is None):
        return value, None, None, None, None
    i = len(layers)
    same_rl = (limit is not None and reason is not None and limit == reason)
    limit_col = None if same_rl else limit
    layers.append((value, held_col, reason, eager, limit_col))
    v_ref = "src." + _q(_STEP % ("v", i))
    if held_col is not None:
        h_pred = "(src.%s IS NOT NULL)" % _q(_STEP % ("h", i))
    elif null_means_held:
        h_pred = "(%s IS NULL)" % v_ref
    else:
        h_pred = None
    r_ref = ("src." + _q(_STEP % ("r", i))) if reason is not None else None
    e_ref = ("src." + _q(_STEP % ("e", i))) if eager is not None else None
    l_ref = r_ref if same_rl else (("src." + _q(_STEP % ("l", i))) if limit_col is not None else None)
    return v_ref, h_pred, r_ref, e_ref, l_ref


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
    if isinstance(sc, tuple) and len(sc) == 5:
        v, hp, r, e, l = sc
        if isinstance(v, _StaticBool) and hp is None and r is None and e is None and l is None:
            return v == "1"
    return None


class _SqlRow:
    """Compile-time representation of a row (dict) value during SQL compilation."""
    _next_id = 0

    def __init__(self, kind, *, scalar_col=None, fields=None, base=None, overrides=None,
                 cond=None, if_true=None, if_false=None, held=None, reason=None, eager=None, limit=None):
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
        self.limit = limit

    def with_hold(self, held, reason, eager, limit=None):
        return _SqlRow(
            self.kind, scalar_col=self.scalar_col, fields=self.fields, base=self.base,
            overrides=self.overrides, cond=self.cond, if_true=self.if_true, if_false=self.if_false,
            held=_sql_any_pred([held, self.held]),
            reason=_sql_coalesce([reason, self.reason]),
            eager=_sql_coalesce([eager, self.eager]),
            limit=_lazy_limit(held, limit, self.limit),
        )


class _SqlRowKeys:
    """Compile-time representation of `keys of(row)` during SQL compilation."""
    def __init__(self, row):
        self.row = row


class _SqlJsonMixed:
    """Runtime `either` (optionally wrapped in `held when`) mixing a row arm and a scalar arm."""
    _next_id = 0

    def __init__(self, cond, if_true, if_false, *, held=None, reason=None, eager=None, limit=None):
        _SqlJsonMixed._next_id += 1
        self.uid = _SqlJsonMixed._next_id
        self.cond = cond
        self.if_true = if_true
        self.if_false = if_false
        self.held = held
        self.reason = reason
        self.eager = eager
        self.limit = limit

    def with_hold(self, held, reason, eager, limit=None):
        return _SqlJsonMixed(
            self.cond, self.if_true, self.if_false,
            held=_sql_any_pred([held, self.held]),
            reason=_sql_coalesce([reason, self.reason]),
            eager=_sql_coalesce([eager, self.eager]),
            limit=_lazy_limit(held, limit, self.limit),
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


def _sql_json_bad_real(v):
    # Catch non-finite REALs (+inf/-inf -> v - v IS NULL) and any REAL that SQLite JSON1
    # would silently round on serialization (e.g. 1.0000000000000002 -> 1.0).
    return (
        "(CASE WHEN typeof(%s) = 'real' THEN "
        "(CASE WHEN (%s - %s) IS NULL THEN 1 "
        "WHEN CAST(json_quote(%s) AS REAL) <> %s THEN 1 "
        "WHEN json_valid(json_quote(%s)) = 0 THEN 1 "
        "ELSE 0 END) ELSE 0 END)" % (v, v, v, v, v, v)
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
    if bool_flag is None:
        return v
    if bool_flag == "1":
        return "json(CASE WHEN %s IS NULL THEN 'null' WHEN %s THEN 'true' ELSE 'false' END)" % (v, v)
    return ("json(CASE WHEN %s THEN (CASE WHEN %s IS NULL THEN 'null' WHEN %s THEN 'true' ELSE 'false' END) "
            "ELSE json_quote(%s) END)" % (bool_flag, v, v, v))


def _sql_json_text_expr(v, bool_flag):
    if bool_flag is None:
        return "json_quote(%s)" % v
    if bool_flag == "1":
        return "(CASE WHEN %s IS NULL THEN 'null' WHEN %s THEN 'true' ELSE 'false' END)" % (v, v)
    return ("(CASE WHEN %s THEN (CASE WHEN %s IS NULL THEN 'null' WHEN %s THEN 'true' ELSE 'false' END) "
            "ELSE json_quote(%s) END)" % (bool_flag, v, v, v))


def _sql_chunk_any_pred(checks, materialize_fn):
    """Build a bounded-depth OR predicate over `checks`, materializing chunks when wide."""
    checks = [c for c in checks if c]
    if not checks:
        return None
    if len(checks) <= _JSON_CHUNK_SIZE:
        return _sql_any_pred(checks)
    refs = []
    for idx in range(0, len(checks), _JSON_CHUNK_SIZE):
        pred = _sql_any_pred(checks[idx:idx + _JSON_CHUNK_SIZE])
        refs.append(materialize_fn("(CASE WHEN %s THEN 1 ELSE 0 END)" % pred))
    return _sql_any_pred(refs)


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
            return _column(val.scalar_col, layers), None, None, None, None
        raise NoSQL("%s hands a row to scalar word %r in SQL" % (program, word))
    if isinstance(val, _SqlJsonMixed):
        raise NoSQL("%s hands a mixed row/scalar value to scalar word %r in SQL" % (program, word))
    if isinstance(val, _SqlRowKeys):
        raise NoSQL("the word 'keys of' has no SQL yet (%s)" % program)
    return val


def _wrap_row_hold(val, r_held, r_reason, r_eager, layers, r_limit=None):
    if r_held is None and r_reason is None and r_eager is None and r_limit is None:
        return val
    if isinstance(val, (_SqlRow, _SqlJsonMixed)):
        return val.with_hold(r_held, r_reason, r_eager, r_limit)
    v, hp, r, e, l = val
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
    l2 = _lazy_limit(r_held, r_limit, l)
    out = _layer(layers, v2, held_col=h_col, reason=r2, eager=e2, null_means_held=False, limit=l2)
    if bf and layers is not None:
        layers.bool_flags[out[0]] = bf
    return out


def _row_get_field(row, col, tpl, reasons, layers, table_ctx, program):
    if row.kind in ("new", "overlay"):
        row = _projection_row(row, col)
    if row.kind == "source":
        got = (_column(col, layers), None, None, None, None)
        return _wrap_row_hold(got, row.held, row.reason, row.eager, layers, row.limit)
    if row.kind == "new":
        if col in row.fields:
            return _wrap_row_hold(row.fields[col], row.held, row.reason, row.eager, layers, row.limit)
        mismatch = dl.field_spelling(row.fields, col)
        if mismatch is not None:
            got = _layer(layers, "NULL", held_col="1", reason=_sql_lit(mismatch.note), null_means_held=False)
            return _wrap_row_hold(got, row.held, row.reason, row.eager, layers, row.limit)
        raise NoSQL("field %r is not in constructed row (%s)" % (col, program))
    if row.kind == "overlay":
        got = row.overrides[col] if col in row.overrides else _row_get_field(
            row.base, col, tpl, reasons, layers, table_ctx, program,
        )
        return _wrap_row_hold(got, row.held, row.reason, row.eager, layers, row.limit)
    if row.kind == "either":
        tv = _row_get_field(row.if_true, col, tpl, reasons, layers, table_ctx, program)
        fv = _row_get_field(row.if_false, col, tpl, reasons, layers, table_ctx, program)
        cv, ch, cr, ce, cl = row.cond
        same = (tv is fv) or (
            not isinstance(tv, (_SqlRow, _SqlJsonMixed)) and not isinstance(fv, (_SqlRow, _SqlJsonMixed))
            and tv == fv and _row_bool_flag(layers, tv[0]) == _row_bool_flag(layers, fv[0])
        )
        if same and ch is None and cr is None and ce is None and cl is None:
            return _wrap_row_hold(tv, row.held, row.reason, row.eager, layers, row.limit)
        if isinstance(tv, _SqlRow) and isinstance(fv, _SqlRow):
            got = _SqlRow("either", cond=row.cond, if_true=tv, if_false=fv)
            return _wrap_row_hold(got, row.held, row.reason, row.eager, layers, row.limit)
        if isinstance(tv, (_SqlRow, _SqlJsonMixed)) or isinstance(fv, (_SqlRow, _SqlJsonMixed)):
            got = _SqlJsonMixed(row.cond, tv, fv)
            return _wrap_row_hold(got, row.held, row.reason, row.eager, layers, row.limit)
        val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
            "either", tpl, reasons, [cv, tv[0], fv[0]], [ch, tv[1], fv[1]],
            [cr, tv[2], fv[2]], [ce, tv[3], fv[3]], [cl, tv[4], fv[4]],
        )
        got = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh, limit=l_col)
        bf = _sql_bool_either(cv, _row_bool_flag(layers, tv[0]), _row_bool_flag(layers, fv[0]))
        if bf and layers is not None:
            layers.bool_flags[got[0]] = bf
        return _wrap_row_hold(got, row.held, row.reason, row.eager, layers, row.limit)
    raise NoSQL("unsupported row shape %r in SQL (%s)" % (row.kind, program))


def _row_has_key(row, needle_const, needle_sc, tpl, reasons, layers, table_ctx, program):
    nv, nh, nr, ne, nl = needle_sc
    no_hold = (row.held is None and nh is None and nr is None and ne is None and nl is None and row.limit is None)
    if row.kind == "source":
        table, schema, table_cols = table_ctx
        if table_cols is not None:
            if needle_const is not None and no_hold:
                return _StaticBool("1" if needle_const in table_cols else "0"), None, None, None, None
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
                      eager=_sql_coalesce([row.eager, ne]), null_means_held=False,
                      limit=_sql_strict_limit([row.held, nh], [row.reason, nr], [row.limit, nl]))
    if row.kind == "new":
        if needle_const is not None and no_hold:
            return _StaticBool("1" if needle_const in row.fields else "0"), None, None, None, None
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
                      eager=_sql_coalesce([row.eager, ne]), null_means_held=False,
                      limit=_sql_strict_limit([row.held, nh], [row.reason, nr], [row.limit, nl]))
    if row.kind == "overlay":
        if needle_const is not None:
            if needle_const in row.overrides:
                if no_hold:
                    return _StaticBool("1"), None, None, None, None
                hp = _sql_any_pred([row.held, nh])
                val = "(CASE WHEN %s THEN NULL ELSE 1 END)" % hp if hp else "1"
                h_col = "(CASE WHEN %s THEN 1 END)" % hp if hp else None
                return _layer(layers, val, held_col=h_col, reason=_sql_coalesce([row.reason, nr]),
                              eager=_sql_coalesce([row.eager, ne]), null_means_held=False,
                              limit=_sql_strict_limit([row.held, nh], [row.reason, nr], [row.limit, nl]))
            got = _row_has_key(row.base, needle_const, needle_sc, tpl, reasons, layers, table_ctx, program)
            return _wrap_row_hold(got, row.held, row.reason, row.eager, layers, row.limit)
        base_sc = _row_has_key(row.base, None, needle_sc, tpl, reasons, layers, table_ctx, program)
        ov_val = "0" if not row.overrides else "COALESCE((+(%s)) COLLATE BINARY IN (%s), 0)" % (
            nv, ", ".join(_sql_lit(c) for c in row.overrides),
        )
        ov_sc = (ov_val, nh, nr, ne, nl)
        val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
            "any of", tpl, reasons, [ov_sc[0], base_sc[0]], [ov_sc[1], base_sc[1]],
            [ov_sc[2], base_sc[2]], [ov_sc[3], base_sc[3]], [ov_sc[4], base_sc[4]],
        )
        got = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh, limit=l_col)
        return _wrap_row_hold(got, row.held, row.reason, row.eager, layers, row.limit)
    if row.kind == "either":
        ts = _row_has_key(row.if_true, needle_const, needle_sc, tpl, reasons, layers, table_ctx, program)
        fs = _row_has_key(row.if_false, needle_const, needle_sc, tpl, reasons, layers, table_ctx, program)
        cv, ch, cr, ce, cl = row.cond
        if ts == fs and ch is None and cr is None and ce is None and cl is None:
            return _wrap_row_hold(ts, row.held, row.reason, row.eager, layers, row.limit)
        val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
            "either", tpl, reasons, [cv, ts[0], fs[0]], [ch, ts[1], fs[1]],
            [cr, ts[2], fs[2]], [ce, ts[3], fs[3]], [cl, ts[4], fs[4]],
        )
        got = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh, limit=l_col)
        return _wrap_row_hold(got, row.held, row.reason, row.eager, layers, row.limit)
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
            held=row.held, reason=row.reason, eager=row.eager, limit=row.limit,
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
    cv, ch, cr, ce, cl = mixed.cond
    val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
        "either", tpl, reasons, [cv, ts[0], fs[0]], [ch, ts[1], fs[1]],
        [cr, ts[2], fs[2]], [ce, ts[3], fs[3]], [cl, ts[4], fs[4]],
    )
    got = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh, limit=l_col)
    return _wrap_row_hold(got, mixed.held, mixed.reason, mixed.eager, layers, mixed.limit)


def _serialize_scalar_json_text(sc, layers, program, field_name):
    """Serialize a scalar arm of a mixed `either` into valid JSON text (with BLOB & REAL fidelity guards)."""
    v, hp, r, e, l = sc
    if hp is not None or r is not None or e is not None or l is not None:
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
    if mixed.held is not None or mixed.reason is not None or mixed.eager is not None or mixed.limit is not None:
        raise NoSQL("SQL JSON row output cannot carry a potentially held field %r (%s)" % (field_name, program))
    cv, ch, cr, ce, cl = mixed.cond
    if ch is not None or cr is not None or ce is not None or cl is not None:
        raise NoSQL("SQL JSON row output cannot carry a potentially held field %r (%s)" % (field_name, program))
    def to_json_text(arm):
        if isinstance(arm, _SqlRow):
            return _serialize_row_json(arm, tpl, reasons, layers, table_ctx, program, allow_missing_cols_hold=allow_missing_cols_hold)
        if isinstance(arm, _SqlJsonMixed):
            return _serialize_mixed_json(arm, tpl, reasons, layers, table_ctx, program, field_name, allow_missing_cols_hold=allow_missing_cols_hold)
        return _serialize_scalar_json_text(arm, layers, program, field_name)
    ts = to_json_text(mixed.if_true)
    fs = to_json_text(mixed.if_false)
    val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
        "either", tpl, reasons, [cv, ts[0], fs[0]], [None, ts[1], fs[1]],
        [None, ts[2], fs[2]], [None, ts[3], fs[3]], [None, ts[4], fs[4]],
    )
    return _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh, limit=l_col)


def _serialize_row_json(row, tpl, reasons, layers, table_ctx, program, *, allow_missing_cols_hold=False):
    """Serialize a `_SqlRow` to a SQLite JSON object expression (with blob/REAL guards and CTE-safe nesting)."""
    if row.kind == "either":
        ts = _serialize_row_json(row.if_true, tpl, reasons, layers, table_ctx, program,
                                 allow_missing_cols_hold=allow_missing_cols_hold)
        fs = _serialize_row_json(row.if_false, tpl, reasons, layers, table_ctx, program,
                                 allow_missing_cols_hold=allow_missing_cols_hold)
        cv, ch, cr, ce, cl = row.cond
        val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
            "either", tpl, reasons, [cv, ts[0], fs[0]], [ch, ts[1], fs[1]],
            [cr, ts[2], fs[2]], [ce, ts[3], fs[3]], [cl, ts[4], fs[4]],
        )
        got = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh, limit=l_col)
        return _wrap_row_hold(got, row.held, row.reason, row.eager, layers, row.limit)
    if row.kind == "overlay" and row.base.kind == "either":
        pushed = _row_push_overrides(row.base, row.overrides)
        if row.held is not None or row.reason is not None or row.eager is not None or row.limit is not None:
            pushed = pushed.with_hold(row.held, row.reason, row.eager, row.limit)
        return _serialize_row_json(pushed, tpl, reasons, layers, table_ctx, program,
                                   allow_missing_cols_hold=allow_missing_cols_hold)
    _table, _schema, table_cols = table_ctx
    flat = _row_flatten_fields(row, table_cols, program)
    if flat is None:
        if allow_missing_cols_hold:
            return _layer(layers, "NULL", held_col="1", reason=_sql_lit(_MISSING_COLS_HOLD), null_means_held=False)
        raise NoSQL("%s (%s)" % (_MISSING_COLS_HOLD, program))

    json_pairs = []
    blob_checks = []
    real_checks = []
    nested_hs, nested_rs, nested_es, nested_ls = [], [], [], []
    for k, item in flat.items():
        if isinstance(item, tuple) and len(item) == 2 and item[0] is _SOURCE_COL_MARKER:
            item = (_column(item[1], layers), None, None, None, None)
        if isinstance(item, _SqlRow):
            nv, nh, nr, ne, nl = _serialize_row_json(
                item, tpl, reasons, layers, table_ctx, program, allow_missing_cols_hold=allow_missing_cols_hold,
            )
            if nh is not None:
                nested_hs.append(nh)
            if nr is not None:
                nested_rs.append(nr)
            if ne is not None:
                nested_es.append(ne)
            if nl is not None:
                nested_ls.append(nl)
            json_pairs.append((_sql_lit(k), "json(%s)" % nv))
        elif isinstance(item, _SqlJsonMixed):
            nv, nh, nr, ne, nl = _serialize_mixed_json(
                item, tpl, reasons, layers, table_ctx, program, k, allow_missing_cols_hold=allow_missing_cols_hold,
            )
            if nh is not None:
                nested_hs.append(nh)
            if nr is not None:
                nested_rs.append(nr)
            if ne is not None:
                nested_es.append(ne)
            if nl is not None:
                nested_ls.append(nl)
            json_pairs.append((_sql_lit(k), "json(%s)" % nv))
        else:
            v, hp, r, e, l = item
            if hp is not None or r is not None or e is not None or l is not None:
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
                if l is not None:
                    nested_ls.append(l)
            if not _sql_is_plain_literal(v):
                blob_checks.append("typeof(%s) = 'blob'" % v)
                real_checks.append(_sql_json_bad_real(v))
            bf = _row_bool_flag(layers, v)
            json_pairs.append((_sql_lit(k), _sql_json_value_expr(v, bf)))

    def mat_flag(expr):
        ref, _, _, _, _ = _layer(layers, expr, null_means_held=False)
        return ref

    blob_pred = _sql_chunk_any_pred(blob_checks, mat_flag)
    real_pred = _sql_chunk_any_pred(real_checks, mat_flag)
    blob_reason = ("(CASE WHEN %s THEN %s END)" % (blob_pred, _sql_lit(_BLOB_JSON_HOLD))) if blob_pred else None
    real_reason = ("(CASE WHEN %s THEN %s END)" % (real_pred, _sql_lit(_REAL_JSON_HOLD))) if real_pred else None
    all_h_raw = _sql_any_pred([row.held] + nested_hs + [blob_pred, real_pred])
    all_r_raw = _sql_coalesce([row.reason] + nested_rs + [blob_reason, real_reason])
    all_e_raw = _sql_coalesce([row.eager] + nested_es)
    all_l_raw = _lazy_limit(row.held, row.limit, _sql_coalesce(nested_ls))

    # Materialize combined guard once so wide chunked objects never repeat the predicate tree.
    if all_h_raw:
        _, all_h, all_r, all_e, all_l = _layer(
            layers, "NULL", held_col="(CASE WHEN %s THEN 1 END)" % all_h_raw,
            reason=all_r_raw, eager=all_e_raw, null_means_held=False, limit=all_l_raw,
        )
    else:
        all_h, all_r, all_e, all_l = None, all_r_raw, all_e_raw, all_l_raw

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
            c_ref, _, _, _, _ = _layer(layers, c_expr, null_means_held=False)
            chunk_refs.append(c_ref)
        slices = _sql_concat(["SUBSTR(%s, 2, LENGTH(%s) - 2)" % (c, c) for c in chunk_refs], "','")
        json_expr = "json('{' || %s || '}')" % slices

    if all_h:
        val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (all_h, json_expr)
        h_col = "(CASE WHEN %s THEN 1 END)" % all_h
    else:
        val = json_expr
        h_col = None
    return _layer(layers, val, held_col=h_col, reason=all_r, eager=all_e, null_means_held=False, limit=all_l)


def _bind_memo_key(bindings):
    return tuple(
        (k, ("row", v.uid) if isinstance(v, _SqlRow)
            else ("mix", v.uid) if isinstance(v, _SqlJsonMixed)
            else ("keys", v.row.uid) if isinstance(v, _SqlRowKeys)
            else ("sc", v, isinstance(v[0], _StaticBool)))
        for k, v in sorted(bindings.items())
    )


def _sql_value(T, tpl, reasons, program, scope, name, bindings, layers=None, table_ctx=None, call_stack=(), limit_tpl=None):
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
    got = _sql_step(T, tpl, reasons, program, scope, p, s, bindings, layers, table_ctx, call_stack, limit_tpl)
    if layers is not None:
        layers.memo[key] = got
    return got


def _group_reasons(expr, source, alias, condition, join=""):
    # Order the distinct inputs before aggregation for SQLite before 3.44.
    return ("(SELECT group_concat(issue, '; ') FROM "
            "(SELECT DISTINCT (%s) COLLATE BINARY AS issue FROM %s AS %s%s "
            "WHERE %s ORDER BY issue))" % (expr, source, alias, join, condition))


def _sql_eval_arg(T, tpl, reasons, program, scope, p, a, sl, bindings, layers, table_ctx, call_stack, limit_tpl=None):
    k = dl.arg_kind(a)
    if sl == "program":
        raise NoSQL("%s hands a program to %r; SQL here has no lists" % (program, p["program"]))
    if k == "ctx":
        return _sql_lit(dl.ctx_value(_ctx(T, a[1:], scope))), None, None, None, None
    if k == "text":
        return _sql_lit(a[1:-1]), None, None, None, None
    if k == "number":
        return number(a), None, None, None, None
    return _sql_value(T, tpl, reasons, program, scope, a, bindings, layers, table_ctx, call_stack, limit_tpl)


def _sql_const_text(T, scope, a):
    k = dl.arg_kind(a)
    if k == "text":
        return a[1:-1]
    if k == "ctx":
        val = dl.ctx_value(_ctx(T, a[1:], scope))
        return val if isinstance(val, str) else None
    return None


def _sql_checked_field_from_scalar(kind, col, sc, layers):
    v, hp, r, e, l = sc
    val, hc, wf_r, ec, nmh = _sql_col_expr(kind, col, v, boolean=_row_bool_flag(layers, v))
    if hp is None and r is None and e is None and l is None:
        return _layer(layers, val, held_col=hc, reason=wf_r, eager=ec, null_means_held=nmh)
    val2 = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val) if hp else val
    r2 = ("(CASE WHEN %s THEN %s ELSE %s END)" % (hp, r or "NULL", wf_r)) if hp else _sql_coalesce([r, wf_r])
    if nmh:
        return _layer(layers, val2, held_col=None, reason=r2, eager=e, null_means_held=True, limit=l)
    hc2 = ("(CASE WHEN %s THEN 1 ELSE %s END)" % (hp, hc)) if (hp and hc) else (hp or hc)
    return _layer(layers, val2, held_col=hc2, reason=r2, eager=e, null_means_held=False, limit=l)


def _id_field_mode(T, scope, col):
    row = T.ctx(col + " id", scope)
    return str(dl.ctx_value(row)) if row is not None else None


_SQL_ID_WS = "".join(chr(i) for i in range(0x110000) if chr(i).isspace())
_SQL_ID_BAD_NO_NUL = "".join(
    chr(i) for i in range(1, 0x110000) if unicodedata.category(chr(i)) in ("Cf", "Cc")
)


def _sql_numeric_field(T, program, scope, col):
    # Pack declarations apply only to the defining scope. Keep ordinary text comparisons intact.
    if not T.packs:
        return False
    defined = T.program(program, scope)["scope"]
    return any(info["scope"] == defined and col in info.get("sql numeric fields", "").split("|")
               for info in T.packs.values() if "sql numeric fields" in info)


def _sql_col_expr(kind, col, c, boolean=None):
    # quote() drops everything after a text NUL, making distinct rejects look identical.
    shown = (f"(CASE WHEN typeof({c}) = 'text' AND instr({c}, char(0)) > 0 "
             f"THEN 'text hex ' || hex({c}) ELSE quote({c}) END)")
    if isinstance(kind, tuple) and kind[0] == "@id column":
        mode = kind[1]
        if mode not in ("as written", "trim"):
            held_cond = f"(typeof({c})='text')"
            val = f"(CASE WHEN {held_cond} THEN NULL ELSE {c} END)"
            hc = f"(CASE WHEN {held_cond} THEN 1 END)"
            reason = f"(CASE WHEN {held_cond} THEN {_sql_lit('unknown id rule %r' % (mode,))} END)"
            return val, hc, reason, None, False
        ws_lit = _sql_lit(_SQL_ID_WS)
        glob_lit = _sql_lit("*[" + _SQL_ID_BAD_NO_NUL + "]*")
        reason_lit = _sql_lit("invisible or padded characters in id")
        if _SQL_SIMPLE_REF_RE.match(c):
            t_expr = f"trim({c}, {ws_lit})" if mode == "trim" else c
            held_cond = (
                f"(typeof({c})='text' AND (instr({c}, char(0)) > 0 "
                f"OR ({t_expr} COLLATE BINARY) <> trim({t_expr}, {ws_lit}) "
                f"OR {t_expr} GLOB {glob_lit}))"
            )
            val = f"(CASE WHEN {held_cond} THEN NULL WHEN typeof({c})='text' THEN {t_expr} ELSE {c} END)"
            hc = f"(CASE WHEN {held_cond} THEN 1 END)"
            reason = f"(CASE WHEN {held_cond} THEN {reason_lit} END)"
        else:
            t_expr = f"trim(_c, {ws_lit})" if mode == "trim" else "_c"
            held_cond = (
                f"(typeof(_c)='text' AND (instr(_c, char(0)) > 0 "
                f"OR ({t_expr} COLLATE BINARY) <> trim({t_expr}, {ws_lit}) "
                f"OR {t_expr} GLOB {glob_lit}))"
            )
            val = (f"(WITH _derpish_id(_c) AS (SELECT ({c})) "
                   f"SELECT CASE WHEN {held_cond} THEN NULL WHEN typeof(_c)='text' THEN {t_expr} ELSE _c END FROM _derpish_id)")
            hc = f"(WITH _derpish_id(_c) AS (SELECT ({c})) SELECT CASE WHEN {held_cond} THEN 1 END FROM _derpish_id)"
            reason = (f"(WITH _derpish_id(_c) AS (SELECT ({c})) "
                      f"SELECT CASE WHEN {held_cond} THEN {reason_lit} END FROM _derpish_id)")
        return val, hc, reason, None, False
    if kind == "@numeric column":
        # SQLite ranks text and blobs above numbers and stores +/-inf as real.
        # Hold non-finite reals as 'not a number' and non-numeric storage classes with their value.
        non_finite = f"(typeof({c}) = 'real' AND NOT ({c} > -9e999 AND {c} < 9e999))"
        valid = f"(typeof({c}) = 'integer' OR (typeof({c}) = 'real' AND {c} > -9e999 AND {c} < 9e999))"
        reason = (f"CASE WHEN {c} IS NULL THEN {_sql_lit(col + ' is blank')} "
                  f"WHEN {non_finite} THEN 'not a number' "
                  f"WHEN NOT {valid} THEN {_sql_lit(col + ' ')} || {shown} || ' is not a number' END")
        return f"(CASE WHEN {valid} THEN {c} END)", None, reason, None, True
    # B35 input gate: only a stored whole number passes; SQL sees what the table stored (an INTEGER column has
    # already turned '01' into 1), so keep typed inputs in an untyped or STRICT ANY table.
    if boolean == "1":
        b_shown = "(CASE WHEN %s THEN 'True' ELSE 'False' END)" % c
        reason = ("(CASE WHEN %s IS NULL THEN %s ELSE %s || %s || ' is not a whole number' END)"
                  % (c, _sql_lit("%s is blank" % col), _sql_lit(col + " "), b_shown))
        return "NULL", None, reason, None, True
    if boolean is _MIXED_BOOLEAN:
        raise NoSQL("whole number field needs per-item types for mixed boolean lists")
    within = "typeof(%s) = 'integer'" % c
    # whole_field requires abs(v) < 2**63. SQLite abs(INT64_MIN) overflows.
    within = f"({within} AND {c} > -9223372036854775808)"
    if boolean is not None:
        within = "(NOT (%s) AND %s)" % (boolean, within)
        shown = ("(CASE WHEN (%s) AND typeof(%s) = 'integer' THEN (CASE WHEN %s THEN 'True' ELSE 'False' END) "
                 "WHEN typeof(%s) = 'text' AND instr(%s, char(0)) > 0 THEN 'text hex ' || hex(%s) "
                 "ELSE quote(%s) END)" % (boolean, c, c, c, c, c, c))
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


def _sql_round_step(word, tpl, reasons, parts, hpreds, notes, eagers, flags):
    """multiple() in SQL. SQLite stores yes/no as 0/1, so the template alone would round a boolean that Python holds
    (_round_ratio refuses bool); the flags say which sides are booleans."""
    if len(parts) != 2:
        raise NoSQL("%s takes a value and a step" % word)
    flags = list(flags or [None, None])
    if _MIXED_BOOLEAN in flags:
        raise NoSQL("%s needs per-item types for mixed boolean lists" % word)
    x, n = parts
    xb, nb = [None if f is None else "COALESCE((%s), 0)" % f for f in flags]
    val = fill(tpl[word], parts)
    own = fill(reasons[word], parts + [val])
    if xb or nb:
        x_inf = "(typeof(%s) = 'real' AND abs(%s) > %s)" % (x, x, _SQL_INF)
        n_inf = "(typeof(%s) = 'real' AND abs(%s) > %s)" % (n, n, _SQL_INF)
        arms = []
        if nb:
            arms.append("WHEN %s THEN (CASE WHEN %s THEN 'rounding needs a finite value and step' "
                        "WHEN %s = 0 THEN 'no step of False to round to' "
                        "ELSE 'rounding outside numeric range' END)" % (nb, x_inf, n))
        if xb:
            # Python checks the step before it reads the value.
            arms.append("WHEN %s THEN (CASE WHEN %s THEN 'rounding needs a finite value and step' "
                        "WHEN typeof(%s) NOT IN ('integer', 'real') THEN 'rounding needs a numeric step' "
                        "WHEN %s <= 0 THEN 'no step of ' || %s || ' to round to' "
                        "ELSE 'rounding outside numeric range' END)" % (xb, n_inf, n, n, n))
        bool_reason = "(CASE WHEN %s IS NULL OR %s IS NULL THEN NULL %s END)" % (x, n, " ".join(arms))
        val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (" OR ".join(b for b in (xb, nb) if b), val)
        own = _sql_coalesce([bool_reason, own])
    r_col = _sql_coalesce([note for note in notes if note] + [own])
    e_col = _sql_coalesce([egr for egr in eagers if egr])
    hp = _sql_any_pred(hpreds)
    if hp:
        val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
    return val, None, r_col, e_col, True


def _bool_col_expr(flag, val, held=None):
    """Per-row 0/1 boolean tag for materialized lists/groups: 1 iff non-held integer yes/no flag."""
    if flag is None:
        return "0"
    if flag is _MIXED_BOOLEAN:
        raise NoSQL("boolean tag requires per-item types for mixed boolean lists")
    conds = ["typeof(%s) = 'integer'" % val]
    if held is not None:
        conds.append("NOT (%s)" % held)
    if flag != "1":
        conds.append("(%s)" % flag)
    return "(CASE WHEN %s THEN 1 ELSE 0 END)" % " AND ".join(conds)


def _sql_apply_scalar(word, tpl, reasons, parts, hpreds, notes, eagers, boolean=None, flags=None, choices_raw=None):
    """Keep the five-field scalar interface for callers that do not carry limits."""
    val, held, reason, eager, _, nullable = _sql_apply_scalar_with_limit(
        word, tpl, reasons, parts, hpreds, notes, eagers,
        boolean=boolean, flags=flags, choices_raw=choices_raw)
    return val, held, reason, eager, nullable


def _sql_apply_scalar_with_limit(word, tpl, reasons, parts, hpreds, notes, eagers, limits=None, boolean=None, limit_tpl=None, flags=None, choices_raw=None):
    # Exact blank-vs-held semantics (B34 / CK1): plain missing fields remain falsy/comparable values as in Python,
    # while held steps stay NULL through consumers (`either`, `not`, `is`, `is one of`, `both`, `any of`).
    # `limits` carries an independent runtime arithmetic range-limit signal (NULL unless an arithmetic limit failed),
    # selected lazily alongside values so ordinary hold display text can never impersonate an arithmetic failure (C55 S1).
    if flags is None:
        flags = [boolean] if boolean is not None else []
    limits = limits if limits is not None else [None] * len(parts)
    if word == "either":
        cv, tv, ev = parts
        ch, th, eh = hpreds
        cr, tr, er = notes
        ce, te, ee = eagers
        cl, tl, el = limits
        ct = _sql_truthy(cv)
        # Mirror lazy evaluation: only the chosen branch's value, held state, reason, eager error, and range limit apply.
        if ch:
            val = "(CASE WHEN %s THEN NULL WHEN %s THEN %s ELSE %s END)" % (ch, ct, tv, ev)
            h_col = "(CASE WHEN %s THEN 1 WHEN %s THEN %s ELSE %s END)" % (
                ch, ct, ("(CASE WHEN %s THEN 1 END)" % th) if th else "NULL",
                ("(CASE WHEN %s THEN 1 END)" % eh) if eh else "NULL")
            r_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                ch, cr or "NULL", ct, tr or "NULL", er or "NULL")) if (cr or tr or er) else None
            e_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                ch, ce or "NULL", ct, te or "NULL", ee or "NULL")) if (ce or te or ee) else None
            l_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                ch, cl or "NULL", ct, tl or "NULL", el or "NULL")) if (cl or tl or el) else None
        else:
            val = fill(tpl[word], parts)
            h_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (
                ct, ("(CASE WHEN %s THEN 1 END)" % th) if th else "NULL",
                ("(CASE WHEN %s THEN 1 END)" % eh) if eh else "NULL")) if (th or eh) else None
            r_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, tr or "NULL", er or "NULL")) if (tr or er) else None
            e_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, te or "NULL", ee or "NULL")) if (te or ee) else None
            l_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, tl or "NULL", el or "NULL")) if (tl or el) else None
        return val, h_col, r_col, e_col, l_col, False

    if word == "held when":
        cv, vv, nv = parts
        ch, vh, nh = hpreds
        cr, vr, nr = notes
        ce, ve, ne = eagers
        cl, vl, nl = limits
        ct = _sql_truthy(cv)
        note_r = ("(CASE WHEN %s THEN %s ELSE %s END)" % (nh, nr or "NULL", nv)) if nh else nv
        v_h = ("(CASE WHEN %s THEN 1 END)" % vh) if vh else "NULL"
        if ch:
            val = "(CASE WHEN %s THEN NULL WHEN %s THEN NULL ELSE %s END)" % (ch, ct, vv)
            h_col = "(CASE WHEN %s THEN 1 WHEN %s THEN 1 ELSE %s END)" % (ch, ct, v_h)
            r_col = "(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (ch, cr or "NULL", ct, note_r, vr or "NULL")
            e_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                ch, ce or "NULL", ct, ne or "NULL", ve or "NULL")) if (ce or ne or ve) else None
            l_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                ch, cl or "NULL", ct, nl or "NULL", vl or "NULL")) if (cl or nl or vl) else None
        else:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (ct, vv)
            h_col = "(CASE WHEN %s THEN 1 ELSE %s END)" % (ct, v_h)
            r_col = "(CASE WHEN %s THEN %s ELSE %s END)" % (ct, note_r, vr or "NULL")
            e_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, ne or "NULL", ve or "NULL")) if (ne or ve) else None
            l_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, nl or "NULL", vl or "NULL")) if (nl or vl) else None
        return val, h_col, r_col, e_col, l_col, False

    if word == "unsure as":
        _kv, nv = parts
        kr, nr = notes
        ke, ne = eagers
        kl, nl = limits
        r_col = _sql_coalesce([kr, nr, nv])
        e_col = _sql_coalesce([ke, ne])
        l_col = _sql_strict_limit(hpreds, notes, [kl, nl])
        return "NULL", "1", r_col, e_col, l_col, False

    if word == "not":
        v, hp, r, e, l = parts[0], hpreds[0], notes[0], eagers[0], limits[0]
        vt = _sql_truthy(v)
        val = "(CASE WHEN %s THEN NULL WHEN %s THEN 0 ELSE 1 END)" % (hp, vt) if hp else fill(tpl[word], parts)
        return val, None, r, e, l, (hp is not None)

    if word == "is":
        hp = _sql_any_pred(hpreds)
        r = _sql_coalesce(notes)
        e = _sql_coalesce(eagers)
        l = _sql_strict_limit(hpreds, notes, limits)
        val = fill(tpl[word], parts)
        ba = flags[0] if len(flags) > 0 else None
        bb = flags[1] if len(flags) > 1 else None
        if ba is _MIXED_BOOLEAN or bb is _MIXED_BOOLEAN:
            raise NoSQL("is needs per-item types for mixed boolean lists")
        coll = None
        if ba != bb:
            a, b = parts
            eq = "((+(%s)) COLLATE BINARY IS (+(%s)) COLLATE BINARY)" % (a, b)
            if (ba == "1" and bb is None) or (bb == "1" and ba is None):
                coll = "(typeof(%s) = 'integer' AND typeof(%s) = 'integer' AND %s)" % (a, b, eq)
            else:
                terms = []
                if ba is not None and bb != "1":
                    cond_a = ("(%s)" % ba) if ba != "1" else None
                    cond_b = ("NOT (%s)" % bb) if bb is not None else None
                    side = " AND ".join(x for x in (cond_a, cond_b) if x)
                    terms.append("(%s)" % side if side else "1")
                if bb is not None and ba != "1":
                    cond_b = ("(%s)" % bb) if bb != "1" else None
                    cond_a = ("NOT (%s)" % ba) if ba is not None else None
                    side = " AND ".join(x for x in (cond_b, cond_a) if x)
                    terms.append("(%s)" % side if side else "1")
                if terms:
                    xor = terms[0] if len(terms) == 1 else "(%s OR %s)" % (terms[0], terms[1])
                    coll = "(%s AND typeof(%s) = 'integer' AND typeof(%s) = 'integer' AND %s)" % (xor, a, b, eq)
            if coll:
                if hp:
                    coll = "(NOT (%s) AND %s)" % (hp, coll)
                own_r = "(CASE WHEN %s THEN 'value compares a yes/no flag with a whole number' END)" % coll
                r = _sql_coalesce([r, own_r])
        bad = _sql_any_pred([hp, coll])
        if bad:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (bad, val)
        return val, None, r, e, l, (bad is not None)

    if word == "is one of":
        hp, r, e, l = hpreds[0], notes[0], eagers[0], limits[0]
        val = fill(tpl[word], parts)
        ba = flags[0] if flags else None
        if ba is _MIXED_BOOLEAN:
            raise NoSQL("is one of needs per-item types for mixed boolean lists")
        coll = None
        if isinstance(choices_raw, list):
            a = parts[0]
            terms = []
            if ba is not None:
                bool_hits = [
                    c for c in (0, 1)
                    if any(type(x) is int and x == c for x in choices_raw)
                    and not any((type(x) is bool and x == bool(c)) or (type(x) is float and x == c) for x in choices_raw)
                ]
                if bool_hits:
                    in_hits = "(typeof(%s) = 'integer' AND (+(%s)) COLLATE BINARY IN (%s))" % (
                        a, a, ", ".join(str(c) for c in bool_hits))
                    terms.append(in_hits if ba == "1" else "((%s) AND %s)" % (ba, in_hits))
            if ba != "1":
                int_hits = [
                    c for c in (0, 1)
                    if any(type(x) is bool and int(x) == c for x in choices_raw)
                    and not any((type(x) is int or type(x) is float) and x == c for x in choices_raw)
                ]
                if int_hits:
                    in_hits = "(typeof(%s) = 'integer' AND (+(%s)) COLLATE BINARY IN (%s))" % (
                        a, a, ", ".join(str(c) for c in int_hits))
                    terms.append(in_hits if ba is None else "(NOT (%s) AND %s)" % (ba, in_hits))
            if terms:
                coll = terms[0] if len(terms) == 1 else "(%s OR %s)" % (terms[0], terms[1])
                if hp:
                    coll = "(NOT (%s) AND %s)" % (hp, coll)
                own_r = "(CASE WHEN %s THEN 'value compares a yes/no flag with a whole number' END)" % coll
                r = _sql_coalesce([r, own_r])
        bad = _sql_any_pred([hp, coll])
        if bad:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (bad, val)
        return val, None, r, e, l, (bad is not None)

    if word == "both":
        av, bv = parts
        ah, bh = hpreds
        ar, br = notes
        ae, be = eagers
        al, bl = limits
        at = _sql_truthy(av)
        bt = _sql_truthy(bv)
        any_e = _sql_coalesce([ae, be])
        af = ("(NOT %s AND (CASE WHEN %s THEN 0 ELSE 1 END))" % (ah, at)) if ah else ("(CASE WHEN %s THEN 0 ELSE 1 END)" % at)
        bf = ("(NOT %s AND (CASE WHEN %s THEN 0 ELSE 1 END))" % (bh, bt)) if bh else ("(CASE WHEN %s THEN 0 ELSE 1 END)" % bt)
        any_h = _sql_any_pred([ah, bh])
        any_r = _sql_coalesce([ar, br])
        any_l = _sql_strict_limit([ah, bh], [ar, br], [al, bl])
        if ar and br and ar != br:
            # Bind each input once, even in a chain of validation steps.
            any_r = _group_reasons("issues.note", f"(SELECT {ar} AS note UNION ALL SELECT {br})",
                                   "issues", "issues.note IS NOT NULL")
        if any_e:
            val = "(CASE WHEN %s IS NOT NULL THEN NULL WHEN %s OR %s THEN 0 WHEN %s THEN NULL ELSE 1 END)" % (
                any_e, af, bf, any_h or "0")
            r_col = "(CASE WHEN %s IS NOT NULL THEN %s WHEN %s OR %s THEN NULL ELSE %s END)" % (
                any_e, any_e, af, bf, any_r or "NULL")
            l_col = ("(CASE WHEN %s IS NOT NULL THEN NULL WHEN %s OR %s THEN NULL ELSE %s END)" % (
                any_e, af, bf, any_l)) if any_l else None
            return val, None, r_col, any_e, l_col, True
        if any_h:
            val = "(CASE WHEN %s OR %s THEN 0 WHEN %s THEN NULL ELSE 1 END)" % (af, bf, any_h)
            r_col = ("(CASE WHEN %s OR %s THEN NULL ELSE %s END)" % (af, bf, any_r)) if any_r else None
            l_col = ("(CASE WHEN %s OR %s THEN NULL ELSE %s END)" % (af, bf, any_l)) if any_l else None
            return val, None, r_col, None, l_col, True
        val = "(CASE WHEN %s OR %s THEN 0 ELSE 1 END)" % (af, bf)
        return val, None, None, None, None, False

    if word == "any of":
        av, bv = parts
        ah, bh = hpreds
        ar, br = notes
        ae, be = eagers
        al, bl = limits
        at_v = _sql_truthy(av)
        bt_v = _sql_truthy(bv)
        any_e = _sql_coalesce([ae, be])
        at = ("(NOT %s AND (CASE WHEN %s THEN 1 ELSE 0 END))" % (ah, at_v)) if ah else ("(CASE WHEN %s THEN 1 ELSE 0 END)" % at_v)
        bt = ("(NOT %s AND (CASE WHEN %s THEN 1 ELSE 0 END))" % (bh, bt_v)) if bh else ("(CASE WHEN %s THEN 1 ELSE 0 END)" % bt_v)
        any_h = _sql_any_pred([ah, bh])
        any_r = _sql_coalesce([ar, br])
        any_l = _sql_strict_limit([ah, bh], [ar, br], [al, bl])
        if any_e:
            val = "(CASE WHEN %s IS NOT NULL THEN NULL WHEN %s OR %s THEN 1 WHEN %s THEN NULL ELSE 0 END)" % (
                any_e, at, bt, any_h or "0")
            r_col = "(CASE WHEN %s IS NOT NULL THEN %s WHEN %s OR %s THEN NULL ELSE %s END)" % (
                any_e, any_e, at, bt, any_r or "NULL")
            l_col = ("(CASE WHEN %s IS NOT NULL THEN NULL WHEN %s OR %s THEN NULL ELSE %s END)" % (
                any_e, at, bt, any_l)) if any_l else None
            return val, None, r_col, any_e, l_col, True
        if any_h:
            val = "(CASE WHEN %s OR %s THEN 1 WHEN %s THEN NULL ELSE 0 END)" % (at, bt, any_h)
            r_col = ("(CASE WHEN %s OR %s THEN NULL ELSE %s END)" % (at, bt, any_r)) if any_r else None
            l_col = ("(CASE WHEN %s OR %s THEN NULL ELSE %s END)" % (at, bt, any_l)) if any_l else None
            return val, None, r_col, None, l_col, True
        val = "(CASE WHEN %s OR %s THEN 1 ELSE 0 END)" % (at, bt)
        return val, None, None, None, None, False

    if word == "day of month":
        mv, nv = parts
        valid_m, y_int, m_int, last_day = _sql_month_parse(mv)
        tn = "trim(%s, ' ' || char(9) || char(10) || char(13))" % nv
        tn_digits = "(CASE WHEN substr(%s, 1, 1) IN ('+', '-') THEN substr(%s, 2) ELSE %s END)" % (tn, tn, tn)
        is_num_text = "(typeof(%s) = 'text' AND instr(%s, char(0)) = 0 AND length(%s) > 0 AND %s NOT GLOB '*[^0-9]*')" % (
            nv, nv, tn_digits, tn_digits
        )
        # C93 K05: a real day must be whole (15.0 is day 15; 15.7 holds, as in Python). round() leaves reals past 2^52 as is.
        n_fraction = "(typeof(%s) = 'real' AND %s > -9e999 AND %s < 9e999 AND %s <> round(%s))" % (nv, nv, nv, nv, nv)
        n_parseable = "(typeof(%s) = 'integer' OR (typeof(%s) = 'real' AND %s > -9e999 AND %s < 9e999 AND NOT %s) OR %s)" % (
            nv, nv, nv, nv, n_fraction, is_num_text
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
            "WHEN %s AND %s THEN 'a day number with a fraction is no day of ' || %s "
            # C93: a real month or day is left out of the note, as in Python's _no_day (the engines spell reals differently).
            "WHEN typeof(%s) = 'real' AND typeof(%s) = 'real' THEN 'no day of that month' "
            "WHEN typeof(%s) = 'real' THEN 'no day ' || %s || ' of that month' "
            "WHEN typeof(%s) = 'real' AND NOT %s THEN 'no day of ' || %s "
            "WHEN typeof(%s) = 'real' AND NOT %s THEN 'a day number that is not finite is no day of ' || %s "
            "WHEN NOT (%s AND %s) THEN 'no day ' || %s || ' of ' || %s "
            "WHEN NOT (%s) AND %s = (-9223372036854775807 - 1) THEN 'a negative day number out of range is not a day' "
            "WHEN NOT (%s) THEN 'day ' || %s || ' of a month is not a day' END)"
        ) % (mv, nv, valid_m, n_fraction, _sql_quote_safe(mv),
             mv, nv,
             mv, _sql_quote_safe(nv),
             nv, valid_m, _sql_quote_safe(mv),
             nv, n_parseable, _sql_quote_safe(mv),
             valid_m, n_parseable, _sql_quote_safe(nv), _sql_quote_safe(mv),
             valid_n, n_int,
             valid_n, n_int)
        r_col = _sql_coalesce(notes + [own_reason])
        e_col = _sql_coalesce(eagers)
        l_col = _sql_strict_limit(hpreds, notes, limits)
        val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (bad, val)
        return val, h_col, r_col, e_col, l_col, False

    if word == "month of":
        dv, hp, r, e, l = parts[0], hpreds[0], notes[0], eagers[0], limits[0]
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
        return val, None, r_col, e, l, True

    if word == "is empty":
        # Held values travel (matching rows/lowering.csv C53), plain NULL is empty, and non-text values hold.
        v, hp, r, e, l = parts[0], hpreds[0], notes[0], eagers[0], limits[0]
        val = fill(tpl[word], parts)
        if hp:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
        bad_type = "(%s IS NOT NULL AND typeof(%s) <> 'text')" % (v, v)
        if hp:
            bad_type = "(NOT %s AND %s)" % (hp, bad_type)
        if boolean == "1":
            shown = "(CASE WHEN %s THEN 'True' ELSE 'False' END)" % v
        elif boolean is not None and boolean is not _MIXED_BOOLEAN:
            shown = "(CASE WHEN (%s) AND typeof(%s) = 'integer' THEN (CASE WHEN %s THEN 'True' ELSE 'False' END) ELSE quote(%s) END)" % (
                boolean, v, v, v)
        else:
            shown = "quote(%s)" % v
        type_reason = "(CASE WHEN %s THEN %s || ' is not text' END)" % (bad_type, shown)
        r_col = _sql_coalesce([r, type_reason])
        return val, None, r_col, e, l, True

    if word in ("is whole number", "always"):
        # Ordinary holds fail the type test, but eager errors and runtime SQLite arithmetic range limits must survive it.
        # Keep range limits separate from eager errors so short-circuit booleans (`both(False, ...)`) and unselected
        # list items (`first of` / `last of`) stay lazy.
        val = fill(tpl[word], parts)
        if word == "is whole number" and boolean:
            if boolean is _MIXED_BOOLEAN:
                raise NoSQL("is whole number needs per-item types for mixed boolean lists")
            val = "0" if boolean == "1" else "(NOT %s AND %s)" % (boolean, val)
        e_col = _sql_coalesce(eagers)
        limit_r = limits[0] if (word == "is whole number" and limits and limits[0]) else None
        fail = _sql_coalesce([e_col, limit_r])
        if fail:
            val = "(CASE WHEN %s IS NULL THEN %s END)" % (fail, val)
            return val, None, fail, e_col, limit_r, True
        return val, None, None, None, None, False

    if word in _SQL_ORDER_CMP_OPS:
        op = _SQL_ORDER_CMP_OPS[word]
        a, b = parts
        val = "((%s) %s (%s))" % (_sql_unicode_key(a), op, _sql_unicode_key(b))
        num_guards = []
        num_reasons = []
        if word in ("at least", "more than", "less than"):
            seen_parts = set()
            for idx, part in enumerate(parts):
                fl = flags[idx] if idx < len(flags) else None
                if fl is _MIXED_BOOLEAN:
                    raise NoSQL("%s needs per-item types for mixed boolean lists" % word)
                key = (part, fl)
                if key in seen_parts:
                    continue
                seen_parts.add(key)
                if fl is not None:
                    b_cond = "(%s IS NOT NULL AND typeof(%s) = 'integer')" % (part, part) if fl == "1" else "((%s) AND typeof(%s) = 'integer')" % (fl, part)
                    num_guards.append(b_cond)
                    num_reasons.append("WHEN %s THEN (CASE WHEN %s THEN 'not a number: True' ELSE 'not a number: False' END)" % (b_cond, part))
                if not _sql_is_plain_literal(part):
                    nf_cond = "(typeof(%s)='real' AND abs(%s)=9e999)" % (part, part)
                    num_guards.append(nf_cond)
                    num_reasons.append("WHEN %s THEN 'not a number'" % nf_cond)
        hp = _sql_any_pred(hpreds)
        if num_guards:
            bad_num = " OR ".join(num_guards)
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (bad_num, val)
            own_r = "(CASE %s END)" % " ".join(num_reasons)
            if hp:
                own_r = "(CASE WHEN NOT (%s) THEN %s END)" % (hp, own_r)
            r_col = _sql_coalesce(notes + [own_r])
        else:
            r_col = _sql_coalesce(notes)
        e_col = _sql_coalesce(eagers)
        l_col = _sql_strict_limit(hpreds, notes, limits, parts=parts, null_is_hold=True)
        return val, None, r_col, e_col, l_col, True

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
        l_col = _sql_strict_limit(hpreds, notes, limits, parts=parts, null_is_hold=True)
        return val, None, r_col, e_col, l_col, True

    if word in _SQL_ARITH_WORDS:
        raw_val = fill(tpl[word], parts)
        val = raw_val
        bool_guards = []
        num_guards = []
        num_reasons = []
        seen_parts = set()
        for idx, part in enumerate(parts):
            fl = flags[idx] if idx < len(flags) else None
            if fl is _MIXED_BOOLEAN:
                raise NoSQL("%s needs per-item types for mixed boolean lists" % word)
            key = (part, fl)
            if key in seen_parts:
                continue
            seen_parts.add(key)
            if fl is not None:
                b_cond = "(%s IS NOT NULL AND typeof(%s) = 'integer')" % (part, part) if fl == "1" else "((%s) AND typeof(%s) = 'integer')" % (fl, part)
                bool_guards.append(b_cond)
                num_guards.append(b_cond)
                num_reasons.append("WHEN %s THEN (CASE WHEN %s THEN 'not a number: True' ELSE 'not a number: False' END)" % (b_cond, part))
            if not _sql_is_plain_literal(part):
                nf_cond = "(typeof(%s)='real' AND abs(%s)=9e999)" % (part, part)
                num_guards.append(nf_cond)
                num_reasons.append("WHEN %s THEN 'not a number'" % nf_cond)
        bad_num = " OR ".join(num_guards) if num_guards else None
        own_r = fill(reasons[word], parts + [raw_val]) if word in reasons else None
        own_l = fill(limit_tpl[word], parts + [raw_val]) if (limit_tpl and word in limit_tpl) else own_r
        if len(parts) == 2 and parts[0] == parts[1]:
            dup_int = "typeof(%s) = 'integer' AND typeof(%s) = 'integer'" % (parts[0], parts[0])
            one_int = "typeof(%s) = 'integer'" % parts[0]
            raw_val = raw_val.replace(dup_int, one_int)
            if own_r is not None:
                own_r = own_r.replace(dup_int, one_int)
            if own_l is not None:
                own_l = own_l.replace(dup_int, one_int)
        if bad_num:
            if raw_val.startswith("(CASE WHEN "):
                val = "(CASE WHEN %s THEN NULL %s" % (bad_num, raw_val[6:])
            else:
                val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (bad_num, raw_val)
            if own_r is not None and own_r.startswith("(CASE WHEN "):
                own_r = "(CASE %s %s" % (" ".join(num_reasons), own_r[6:])
            else:
                num_r = "(CASE %s END)" % " ".join(num_reasons)
                own_r = _sql_coalesce([num_r, own_r]) if own_r else num_r
            if bool_guards and own_l is not None:
                own_l = "(CASE WHEN NOT (%s) THEN %s END)" % (" OR ".join(bool_guards), own_l)
        same_own = (own_l == own_r)
        hp = _sql_any_pred(hpreds)
        if hp:
            val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
            if own_r is not None:
                own_r = "(CASE WHEN NOT (%s) THEN %s END)" % (hp, own_r)
            if own_l is not None:
                own_l = own_r if same_own else "(CASE WHEN NOT (%s) THEN %s END)" % (hp, own_l)
        r_col = _sql_coalesce(notes + ([own_r] if own_r else []))
        l_col = _sql_strict_limit(hpreds, notes, limits, own_l, parts=parts, null_is_hold=True)
        e_col = _sql_coalesce(eagers)
        return val, None, r_col, e_col, l_col, True

    if word in _SQL_ROUND_STEP_WORDS and word in reasons:
        val, held, reason, eager, nullable = _sql_round_step(
            word, tpl, reasons, parts, hpreds, notes, eagers, flags)
        own_l = fill(limit_tpl[word], parts + [val]) if limit_tpl and word in limit_tpl else None
        hp = _sql_any_pred(hpreds)
        if hp and own_l:
            own_l = "(CASE WHEN NOT (%s) THEN %s END)" % (hp, own_l)
        limit = _sql_strict_limit(hpreds, notes, limits, own_l, parts=parts, null_is_hold=True)
        # A sibling that would independently hold in multiple() makes a
        # target limit irrelevant. A limited operand itself may be NULL.
        guards = ["COALESCE((%s), 0)" % f for f in (flags or []) if f is not None]
        if any(limits):
            for i, (part, upstream) in enumerate(zip(parts, limits)):
                bad = "(typeof({0}) NOT IN ('integer','real') OR {0} NOT BETWEEN -{1} AND {1})".format(part, _SQL_INF)
                if i == 1:
                    bad = "(%s OR %s <= 0)" % (bad, part)
                guards.append("((%s) IS NULL AND %s)" % (upstream, bad) if upstream else bad)
        if guards and limit:
            limit = "(CASE WHEN NOT (%s) THEN %s END)" % (" OR ".join(guards), limit)
        return val, held, reason, eager, limit, nullable

    if word in _SQL_HELD2_WORDS or word in _SQL_HELD1_DATE_WORDS:
        val = fill(tpl[word], parts)
        causes_r = [note for note in notes if note]
        if word in reasons:
            r_expr = fill(reasons[word], parts + [val])
            hp = _sql_any_pred(hpreds)
            if hp:
                r_expr = "(CASE WHEN NOT (%s) THEN %s END)" % (hp, r_expr)
            causes_r.append(r_expr)
        r_col = _sql_coalesce(causes_r)
        e_col = _sql_coalesce(eagers)
        l_col = _sql_strict_limit(hpreds, notes, limits)
        # Zero extra h column: all these words yield SQL NULL iff held (or overflow / div-by-zero).
        return val, None, r_col, e_col, l_col, True

    # Default (`read date`, `day before`, `ending of`, etc.)
    val = fill(tpl[word], parts)
    causes_r = [note for note in notes if note]
    causes_e = [egr for egr in eagers if egr]
    if word in reasons:
        # The last slot is the computed value. Reuse its calendar check.
        r_expr = fill(reasons[word], parts + [val])
        causes_r.append(r_expr)
        if word == "ending of":
            val = "(CASE WHEN %s IS NULL THEN %s END)" % (r_expr, val)
            causes_e.append(r_expr)
        elif word == "read date" and parts[1] != "'iso'":
            # ISO parsing returns a normal hold. A decisive boolean can resolve it.
            causes_e.append("(CASE WHEN %s IS NOT 'iso' THEN %s END)" % (parts[1], r_expr))
    r_col = _sql_coalesce(causes_r)
    e_col = _sql_coalesce(causes_e)
    l_col = _sql_strict_limit(hpreds, notes, limits)
    hp = _sql_any_pred(hpreds)
    if hp:
        val = "(CASE WHEN %s THEN NULL ELSE %s END)" % (hp, val)
    return val, None, r_col, e_col, l_col, (word in reasons or hp is not None)


def _row_argument_error(item):
    """Collect eager errors from evaluated fields in either SQL compiler."""
    if isinstance(item, _TRowRef):
        return None
    if isinstance(item, _TScalar):
        return item.eager
    if not isinstance(item, (_SqlRow, _SqlJsonMixed, _TRowVal, _TJsonMixed)):
        return item[3]
    if item.cond is not None:
        if isinstance(item.cond, _TScalar):
            value, held, error = item.cond.val, item.cond.held, item.cond.eager
        else:
            value, held, _, error, _ = item.cond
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


def _sql_step(T, tpl, reasons, program, scope, p, s, bindings, layers, table_ctx=None, call_stack=(), limit_tpl=None):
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
            _sql_eval_arg(T, tpl, reasons, program, scope, p, a, "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
            for a in args
        ]
        if "|" in q["gives"]:
            return _SqlRow("new", fields={
                g: _sql_value(T, tpl, reasons, word, scope, g, dict(zip(qtakes, call_vals)),
                              layers, table_ctx, call_stack + (word,), limit_tpl)
                for g in q["gives"].split("|")})
        return _sql_value(
            T, tpl, reasons, word, scope, q["gives"], dict(zip(qtakes, call_vals)), layers, table_ctx,
            call_stack + (word,), limit_tpl,
        )
    if word == "always" and len(args) == 1 and isinstance(bindings.get(args[0]), _SqlRow):
        row = bindings[args[0]]
        error = _row_argument_error(row)
        if error is None:
            return _StaticBool("1"), None, None, None, None
        out = _layer(layers, "(CASE WHEN %s IS NULL THEN 1 END)" % error,
                     reason=error, eager=error, null_means_held=True)
        if layers is not None:
            layers.bool_flags[out[0]] = "1"
        return out
    if word == "keys of" and table_ctx is not None and len(args) == 1:
        target = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        if isinstance(target, _SqlRow):
            return _SqlRowKeys(target)
        raise NoSQL("the word 'keys of' has no SQL yet (step %r of %s)" % (s["name"], program))
    if word == "new row" and len(args) == 2:
        col = _sql_const_text(T, scope, args[0])
        if col is None:
            raise NoSQL("new row requires a constant field name in SQL (step %r of %s)" % (s["name"], program))
        val = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[1], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        if isinstance(val, _SqlRowKeys):
            raise NoSQL("the word 'keys of' has no SQL yet (step %r of %s)" % (s["name"], program))
        return _SqlRow("new", fields={col: val})
    if word == "with" and len(args) == 3:
        base = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        if not isinstance(base, _SqlRow):
            raise NoSQL("with expects a row in SQL (step %r of %s)" % (s["name"], program))
        if base.held is not None:
            raise NoSQL("with cannot modify a potentially held row in SQL (step %r of %s)" % (s["name"], program))
        col = _sql_const_text(T, scope, args[1])
        if col is None:
            raise NoSQL("with requires a constant field name in SQL (step %r of %s)" % (s["name"], program))
        val = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[2], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        if isinstance(val, _SqlRowKeys):
            raise NoSQL("the word 'keys of' has no SQL yet (step %r of %s)" % (s["name"], program))
        return _updated_row(base, col, val)
    if word not in tpl:
        raise NoSQL("the word %r has no SQL yet (step %r of %s)" % (word, s["name"], program))
    if tpl[word] in ("@column", "@whole column"):
        if dl.arg_kind(args[1]) not in ("text", "ctx"):
            raise NoSQL("%s takes a field with a non-constant name" % program)
        target = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        if not isinstance(target, _SqlRow):
            raise NoSQL("%s takes a field of something other than a row" % program)
        col = args[1][1:-1] if dl.arg_kind(args[1]) == "text" else str(dl.ctx_value(_ctx(T, args[1][1:], scope)))
        got = _row_get_field(target, col, tpl, reasons, layers, table_ctx, program)
        kind = tpl[word]
        if kind == "@column":
            id_mode = _id_field_mode(T, scope, col)
            if id_mode is not None:
                kind = ("@id column", id_mode)
            elif _sql_numeric_field(T, program, scope, col):
                kind = "@numeric column"
            else:
                return got
        got_sc = _row_as_scalar(got, layers, program, word)
        return _sql_checked_field_from_scalar(kind, col, got_sc, layers)

    if word == "either" and len(args) == 3:
        cond_raw = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        cond_sc = _row_as_scalar(cond_raw, layers, program, word)
        st = _static_bool_of(cond_sc)
        if st is True:
            return _sql_eval_arg(T, tpl, reasons, program, scope, p, args[1], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        if st is False:
            return _sql_eval_arg(T, tpl, reasons, program, scope, p, args[2], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        t_val = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[1], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        f_val = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[2], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        if isinstance(t_val, _SqlRowKeys) or isinstance(f_val, _SqlRowKeys):
            raise NoSQL("the word 'keys of' has no SQL yet (step %r of %s)" % (s["name"], program))
        if isinstance(t_val, _SqlRow) and isinstance(f_val, _SqlRow):
            return _SqlRow("either", cond=cond_sc, if_true=t_val, if_false=f_val)
        if isinstance(t_val, (_SqlRow, _SqlJsonMixed)) or isinstance(f_val, (_SqlRow, _SqlJsonMixed)):
            return _SqlJsonMixed(cond_sc, t_val, f_val)
        val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
            "either", tpl, reasons, [cond_sc[0], t_val[0], f_val[0]],
            [cond_sc[1], t_val[1], f_val[1]], [cond_sc[2], t_val[2], f_val[2]],
            [cond_sc[3], t_val[3], f_val[3]], [cond_sc[4], t_val[4], f_val[4]],
        )
        out = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh, limit=l_col)
        bf = _sql_bool_either(cond_sc[0], _row_bool_flag(layers, t_val[0]), _row_bool_flag(layers, f_val[0]))
        if bf and layers is not None:
            layers.bool_flags[out[0]] = bf
        return out

    if word == "held when" and len(args) == 3:
        cond_raw = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[0], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        cond_sc = _row_as_scalar(cond_raw, layers, program, word)
        st = _static_bool_of(cond_sc)
        if st is False:
            return _sql_eval_arg(T, tpl, reasons, program, scope, p, args[1], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        if st is True:
            note_raw = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[2], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
            nv, nh, nr, ne, nl = _row_as_scalar(note_raw, layers, program, word)
            r_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (nh, nr or "NULL", nv)) if nh else nv
            return _layer(layers, "NULL", held_col="1", reason=r_col, eager=ne, null_means_held=False, limit=nl)
        v_val = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[1], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        n_raw = _sql_eval_arg(T, tpl, reasons, program, scope, p, args[2], "thing", bindings, layers, table_ctx, call_stack, limit_tpl)
        if isinstance(v_val, _SqlRowKeys) or isinstance(n_raw, _SqlRowKeys):
            raise NoSQL("the word 'keys of' has no SQL yet (step %r of %s)" % (s["name"], program))
        n_sc = _row_as_scalar(n_raw, layers, program, word)
        if isinstance(v_val, (_SqlRow, _SqlJsonMixed)):
            cv, ch, cr, ce, cl = cond_sc
            nv, nh, nr, ne, nl = n_sc
            ct = _sql_truthy(cv)
            note_r = ("(CASE WHEN %s THEN %s ELSE %s END)" % (nh, nr or "NULL", nv)) if nh else nv
            if ch:
                h_col = "(CASE WHEN %s THEN 1 WHEN %s THEN 1 END)" % (ch, ct)
                r_col = "(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (ch, cr or "NULL", ct, note_r)
                e_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (ch, ce or "NULL", ct, ne or "NULL")) if (ce or ne) else None
                l_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (ch, cl or "NULL", ct, nl or "NULL")) if (cl or nl) else None
            else:
                h_col = "(CASE WHEN %s THEN 1 END)" % ct
                r_col = "(CASE WHEN %s THEN %s END)" % (ct, note_r)
                e_col = ("(CASE WHEN %s THEN %s END)" % (ct, ne or "NULL")) if ne else None
                l_col = ("(CASE WHEN %s THEN %s END)" % (ct, nl or "NULL")) if nl else None
            _, hp_ref, r_ref, e_ref, l_ref = _layer(layers, "NULL", held_col=h_col, reason=r_col, eager=e_col, null_means_held=False, limit=l_col)
            return v_val.with_hold(hp_ref, r_ref, e_ref, l_ref)
        val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
            "held when", tpl, reasons, [cond_sc[0], v_val[0], n_sc[0]],
            [cond_sc[1], v_val[1], n_sc[1]], [cond_sc[2], v_val[2], n_sc[2]],
            [cond_sc[3], v_val[3], n_sc[3]], [cond_sc[4], v_val[4], n_sc[4]],
        )
        out = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh, limit=l_col)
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
        evaled.append(_sql_eval_arg(T, tpl, reasons, program, scope, p, a, sl, bindings, layers, table_ctx, call_stack, limit_tpl))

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
            return _StaticBool("0" if st else "1"), None, None, None, None
    elif word == "both":
        sa, sb = _static_bool_of(scs[0]), _static_bool_of(scs[1])
        if sa is not None and sb is not None:
            return _StaticBool("1" if (sa and sb) else "0"), None, None, None, None
        if sa is False and scs[1][3] is None:
            return _StaticBool("0"), None, None, None, None
        if sb is False and scs[0][3] is None:
            return _StaticBool("0"), None, None, None, None
    elif word == "any of":
        sa, sb = _static_bool_of(scs[0]), _static_bool_of(scs[1])
        if sa is not None and sb is not None:
            return _StaticBool("1" if (sa or sb) else "0"), None, None, None, None
        if sa is True and scs[1][3] is None:
            return _StaticBool("1"), None, None, None, None
        if sb is True and scs[0][3] is None:
            return _StaticBool("1"), None, None, None, None

    parts = [x[0] for x in scs]
    hpreds = [x[1] for x in scs]
    notes = [x[2] for x in scs]
    eagers = [x[3] for x in scs]
    limits = [x[4] for x in scs]
    flags = [_row_bool_flag(layers, x[0]) for x in scs]
    choices_raw = (
        dl.ctx_value(_ctx(T, args[1][1:], scope))
        if (word == "is one of" and len(args) == 2 and dl.arg_kind(args[1]) == "ctx")
        else None
    )
    val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
        word, tpl, reasons, parts, hpreds, notes, eagers, limits,
        flags[0] if flags else None, limit_tpl, flags=flags, choices_raw=choices_raw,
    )
    out = _layer(layers, val, held_col=h_col, reason=r_col, eager=e_col, null_means_held=nmh, limit=l_col)
    bf = _sql_boolean(T, word, parts, flags)
    if bf and layers is not None:
        layers.bool_flags[out[0]] = bf
    return out


_TABLE_LIST_WORDS = {
    "count", "count where", "count different", "any where", "every where",
    "each", "keep", "without repeats", "in order of",
    "first of", "last of", "smallest of", "largest of", "not in", "add up",
    "group", "each pile",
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
    def __init__(self, val, held=None, reason=None, eager=None, boolean=None, limit=None):
        self.val, self.held, self.reason, self.eager, self.limit = val, held, reason, eager, limit
        self.boolean = "1" if isinstance(val, _StaticBool) else boolean


class _TJsonMixed:
    """Runtime `either` (optionally wrapped in `held when`) mixing a row arm and a scalar arm in `_TableSQL`."""
    def __init__(self, cond, if_true, if_false, *, held=None, reason=None, eager=None, limit=None):
        self.cond = cond
        self.if_true = if_true
        self.if_false = if_false
        self.held = held
        self.reason = reason
        self.eager = eager
        self.limit = limit

    def with_hold(self, held, reason, eager, limit=None):
        return _TJsonMixed(
            self.cond, self.if_true, self.if_false,
            held=_sql_any_pred([held, self.held]),
            reason=_sql_coalesce([reason, self.reason]),
            eager=_sql_coalesce([eager, self.eager]),
            limit=_lazy_limit(held, limit, self.limit),
        )


class _TSelectedRow:
    """Single selected row from `first of`/`last of` on a row relation (0 or 1 rows in `cte`)."""
    def __init__(self, cte, held=None, reason=None, eager=None, limit=None):
        self.cte, self.held, self.reason, self.eager, self.limit = cte, held, reason, eager, limit




class _TRel:
    def __init__(self, kind, cte, alias=None, where=None, held=None, reason=None, eager=None, boolean=None,
                 limit=None, item_has_limit=False):
        self.boolean = boolean
        self.kind, self.cte, self.alias, self.where = kind, cte, alias, where
        self.held, self.reason, self.eager, self.limit = held, reason, eager, limit
        self.item_has_limit = item_has_limit


class _TRowRef:
    def __init__(self, alias):
        self.alias = alias


class _TRowVal:
    """Compile-time representation of a constructed/conditional row inside `_TableSQL`."""
    def __init__(self, kind, *, row_ref=None, fields=None, base=None, overrides=None,
                 cond=None, if_true=None, if_false=None, held=None, reason=None, eager=None, limit=None):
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
        self.limit = limit

    def with_hold(self, held, reason, eager, limit=None):
        return _TRowVal(
            self.kind, row_ref=self.row_ref, fields=self.fields, base=self.base,
            overrides=self.overrides, cond=self.cond, if_true=self.if_true, if_false=self.if_false,
            held=_sql_any_pred([held, self.held]),
            reason=_sql_coalesce([reason, self.reason]),
            eager=_sql_coalesce([eager, self.eager]),
            limit=_lazy_limit(held, limit, self.limit),
        )


def _as_trow(x):
    if isinstance(x, _TRowVal):
        return x
    if isinstance(x, _TRowRef):
        return _TRowVal("source", row_ref=x)
    return None


def _tstatic_bool(sc):
    if isinstance(sc, _TScalar) and isinstance(sc.val, _StaticBool) and sc.held is None and sc.reason is None and sc.eager is None and sc.limit is None:
        return sc.val == "1"
    return None


class _TRowKeys:
    def __init__(self, row_ref):
        self.row_ref = row_ref


class _TGroups:
    def __init__(self, groups_cte, rows_cte, row_kind, held=None, reason=None, eager=None,
                 key_boolean=None, item_boolean=None, limit=None, key_has_limit=False, item_has_limit=False):
        self.key_boolean, self.item_boolean = key_boolean, item_boolean
        self.groups_cte = groups_cte
        self.rows_cte = rows_cte
        self.row_kind = row_kind
        self.held, self.reason, self.eager, self.limit = held, reason, eager, limit
        self.key_has_limit, self.item_has_limit = key_has_limit, item_has_limit


class _TGroupResult:
    def __init__(self, s_cte, scalar, source_cte, held=None, reason=None, eager=None, limit=None):
        self.s_cte = s_cte
        self.source_cte = source_cte
        self.scalar = scalar
        self.held, self.reason, self.eager, self.limit = held, reason, eager, limit


_GID_COLS = ('"derpish gid"', '"derpish kv"', '"derpish kh"', '"derpish kr"', '"derpish ke"', '"derpish kb"', '"derpish kl"')


class _TableSQL:
    """Compile a table-level (list-taking, scalar/list/group-returning) Derpish program into one SQLite SELECT."""

    def __init__(self, T, scope, table, order_col=None, schema=None, table_cols=None, data="unstated"):
        self.T = T
        self.scope = scope
        self.table = table
        self.order_col = order_col
        self.schema = schema
        self.table_cols = tuple(table_cols) if table_cols is not None else None
        self.data = data
        self.tpl = templates(T, "sql")
        self.reasons = templates(T, "sql reason")
        self.limit_tpl = templates(T, "sql limit")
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

    def _bind_scalar(self, val, held_col, reason, eager, null_means_held, limit=None,
                     join_cte=None, join_alias=None):
        same_rl = (limit is not None and reason is not None and limit == reason)
        limit_col = None if same_rl else limit
        if self.depth == 1 and self.row_layers is not None:
            # Layer depth-1 per-row steps into sequential CTE columns (just like row-level _layer).
            layers, alias = self.row_layers
            i = len(layers)
            layers.append((val, held_col, reason, eager, null_means_held, limit_col))
            v_ref = "%s.%s" % (alias, _q("derpish lv%d" % i))
            if held_col is not None:
                hp = "(%s.%s IS NOT NULL)" % (alias, _q("derpish lh%d" % i))
            elif null_means_held:
                hp = "(%s IS NULL)" % v_ref
            else:
                hp = None
            r_ref = ("%s.%s" % (alias, _q("derpish lr%d" % i))) if reason is not None else None
            e_ref = ("%s.%s" % (alias, _q("derpish le%d" % i))) if eager is not None else None
            l_ref = r_ref if same_rl else (("%s.%s" % (alias, _q("derpish ll%d" % i))) if limit_col is not None else None)
            return _TScalar(v_ref, hp, r_ref, e_ref, limit=l_ref)
        if self.depth > 0:
            if held_col is not None:
                hp = "(%s IS NOT NULL)" % held_col
            elif null_means_held:
                hp = "(%s IS NULL)" % val
            else:
                hp = None
            return _TScalar(val, hp, reason, eager, limit=limit)
        # Depth 0: append one step to the 1-row scalar-state CTE chain so every prior scalar step is a plain column
        # on `s` (zero nested scalar subqueries between scalar steps).
        idx = self.s_seq
        self.s_seq += 1
        vc, hc, rc, ec, lc = _q("sv%d" % idx), _q("sh%d" % idx), _q("sr%d" % idx), _q("se%d" % idx), _q("sl%d" % idx)
        has_h = held_col is not None or null_means_held
        if join_cte:
            if self.s_cte:
                prev_from = "FROM %s AS s CROSS JOIN %s AS %s" % (_q(self.s_cte), _q(join_cte), join_alias)
            else:
                prev_from = "FROM %s AS %s" % (_q(join_cte), join_alias)
        else:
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
        if limit_col is not None:
            inner += ", %s AS _l" % limit_col
            outer_cols.append("_l AS %s" % lc)
        if not hasattr(self, "_s_has_h"):
            self._s_has_h, self._s_has_r, self._s_has_e, self._s_has_l = set(), set(), set(), set()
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
                if j in self._s_has_l:
                    prev_cols.append(_q("sl%d" % j))
            if prev_cols:
                prev_keep = ", ".join(prev_cols) + ", "
        if has_h:
            self._s_has_h.add(idx)
        if reason is not None:
            self._s_has_r.add(idx)
        if eager is not None:
            self._s_has_e.add(idx)
        if limit_col is not None:
            self._s_has_l.add(idx)
        body = "SELECT %s%s FROM (%s %s)" % (prev_keep, ", ".join(outer_cols), inner, prev_from)
        self.s_cte = self._add_cte(body)
        r_ref = ("s." + rc) if reason is not None else None
        l_ref = r_ref if same_rl else (("s." + lc) if limit_col is not None else None)
        return _TScalar(
            "s." + vc,
            ("(s.%s IS NOT NULL)" % hc) if has_h else None,
            r_ref,
            ("s." + ec) if eager is not None else None,
            limit=l_ref,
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
        for i, (val, held_col, reason, eager, nmh, limit_col) in enumerate(layers):
            extra = ""
            if held_col is not None:
                extra += ", %s AS %s" % (held_col, _q("derpish lh%d" % i))
            if reason is not None:
                extra += ", %s AS %s" % (reason, _q("derpish lr%d" % i))
            if eager is not None:
                extra += ", %s AS %s" % (eager, _q("derpish le%d" % i))
            if limit_col is not None:
                extra += ", %s AS %s" % (limit_col, _q("derpish ll%d" % i))
            w = (" WHERE " + where) if where else ""
            sj = self._s_join(alias, val, held_col, reason, eager, limit_col, where)
            body = "SELECT %s.*, %s AS %s%s FROM %s AS %s%s%s" % (
                alias, val, _q("derpish lv%d" % i), extra, _q(cur), alias, sj, w)
            cur = self._add_cte(body)
            where = None
        return cur, where

    def _push_frame(self, prog_name, bindings, frames):
        p = self.T.program(prog_name, self.scope)
        if p is None:
            raise NoSQL("unknown program %r at %s" % (prog_name, self.scope))
        waits = self.T.gate(p, self.data)
        if waits is not None:
            raise ProgramGateError(waits)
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
            val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
                prog_name, self.tpl, self.reasons, [item.val], [item.held], [item.reason], [item.eager],
                [item.limit], item.boolean, self.limit_tpl)
            result = self._bind_scalar(val, h_col, r_col, e_col, nmh, limit=l_col)
            result.boolean = _sql_boolean(self.T, prog_name, [item.val], [item.boolean])
            return result
        raise NoSQL("the word %r has no SQL yet" % prog_name)

    def _item_for_rel(self, rel, alias):
        if rel.kind == "row":
            return _TRowRef(alias)
        item_bool = ("(%s.b = 1)" % alias) if rel.boolean is _MIXED_BOOLEAN else rel.boolean
        return _TScalar(alias + ".v", "(%s.h IS NOT NULL)" % alias, alias + ".r", alias + ".e",
                        item_bool, limit=(alias + ".l" if rel.item_has_limit else None))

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
                     state.eager, rel.boolean, limit=state.limit, item_has_limit=rel.item_has_limit)

    def _hold_list_items(self, rel):
        """Promote held scalar items before count or set difference can erase them."""
        if rel.kind != "scalar":
            return rel
        alias = rel.alias or self.next_alias()
        cond = self._rel_cond(rel, alias, alias + ".h IS NOT NULL")
        reason = _group_reasons("COALESCE(%s.r, 'held list item')" % alias,
                                _q(rel.cte), alias, cond)
        if self.depth == 0 and not self.gid and not rel.item_has_limit and not (rel.where and "s." in rel.where):
            r_cte = self._add_cte("SELECT %s AS _r" % reason)
            ra = self.next_alias()
            state = self._wrap_rel_hold(
                rel, "NULL", "(CASE WHEN %s._r IS NOT NULL THEN 1 END)" % ra,
                "%s._r" % ra, None, False, join_cte=r_cte, join_alias=ra,
            )
            return _TRel(rel.kind, rel.cte, rel.alias, rel.where, state.held, state.reason,
                         state.eager, rel.boolean, limit=state.limit, item_has_limit=rel.item_has_limit)
        held = "EXISTS (SELECT 1 FROM %s AS %s WHERE %s)" % (_q(rel.cte), alias, cond)
        if rel.item_has_limit:
            ord_cond = self._rel_cond(rel, alias, "(%s.h IS NOT NULL AND %s.l IS NULL)" % (alias, alias))
            has_ord = "EXISTS (SELECT 1 FROM %s AS %s WHERE %s)" % (_q(rel.cte), alias, ord_cond)
            lim_cond = self._rel_cond(rel, alias, "(%s.h IS NOT NULL AND %s.l IS NOT NULL)" % (alias, alias))
            first_lim = "(SELECT %s.l FROM %s AS %s WHERE %s ORDER BY %s.ord ASC LIMIT 1)" % (
                alias, _q(rel.cte), alias, lim_cond, alias)
            limit = "(CASE WHEN %s AND NOT %s THEN %s END)" % (held, has_ord, first_lim)
        else:
            limit = None
        state = self._wrap_rel_hold(rel, "NULL", "(CASE WHEN %s THEN 1 END)" % held,
                                    reason, None, False, limit=limit)
        return _TRel(rel.kind, rel.cte, rel.alias, rel.where, state.held, state.reason,
                     state.eager, rel.boolean, limit=state.limit, item_has_limit=rel.item_has_limit)

    def _with_item_limits(self, rel, alias, cte, where, limit):
        """Capture the first arithmetic range-limit failure on a predicate/key without promoting it to eager."""
        if limit is None:
            return rel
        source = _TRel(rel.kind, cte, where=where)
        cond = self._rel_cond(source, alias, "(%s) IS NOT NULL" % limit)
        sj = self._s_join(alias, cond) if self.depth > 0 else ""
        ordinal = '"derpish ord"' if rel.kind == "row" else "ord"
        first = ("(SELECT %s FROM %s AS %s%s WHERE %s ORDER BY %s.%s LIMIT 1)"
                 % (limit, _q(cte), alias, sj, cond, alias, ordinal))
        lim = self._bind_scalar(first, None, None, None, False).val
        state = self._wrap_rel_hold(rel, "NULL", lim, lim, None, False, limit=lim)
        return _TRel(rel.kind, rel.cte, rel.alias, rel.where, state.held, state.reason,
                     state.eager, rel.boolean, limit=state.limit, item_has_limit=rel.item_has_limit)

    def _wrap_rel_hold(self, rel, val, h_col, r_col, e_col, nmh, limit=None,
                       join_cte=None, join_alias=None):
        if not rel.held:
            return self._bind_scalar(val, h_col, r_col, e_col, nmh, limit=limit,
                                     join_cte=join_cte, join_alias=join_alias)
        v2 = "(CASE WHEN %s THEN NULL ELSE %s END)" % (rel.held, val)
        inner_h = ("(CASE WHEN %s IS NOT NULL THEN 1 END)" % h_col) if h_col is not None else (
            "(CASE WHEN %s IS NULL THEN 1 END)" % val if nmh else "NULL")
        h2 = "(CASE WHEN %s THEN 1 ELSE %s END)" % (rel.held, inner_h)
        r2 = "(CASE WHEN %s THEN %s ELSE %s END)" % (rel.held, rel.reason or "NULL", r_col or "NULL") if (rel.reason or r_col) else None
        e2 = "(CASE WHEN %s THEN %s ELSE %s END)" % (rel.held, rel.eager or "NULL", e_col or "NULL") if (rel.eager or e_col) else None
        l2 = _lazy_limit(rel.held, rel.limit, limit)
        return self._bind_scalar(v2, h2, r2, e2, False, limit=l2,
                                 join_cte=join_cte, join_alias=join_alias)

    def _wrap_trow_hold(self, val, r_held, r_reason, r_eager, r_limit=None):
        if r_held is None and r_reason is None and r_eager is None and r_limit is None:
            return val
        if isinstance(val, (_TRowVal, _TJsonMixed)):
            return val.with_hold(r_held, r_reason, r_eager, r_limit)
        if isinstance(val, _TRowRef):
            return _TRowVal("source", row_ref=val, held=r_held, reason=r_reason, eager=r_eager, limit=r_limit)
        v2 = "(CASE WHEN %s THEN NULL ELSE %s END)" % (r_held, val.val) if r_held else val.val
        if r_held and val.held:
            h_col = "(CASE WHEN %s OR %s THEN 1 END)" % (r_held, val.held)
        elif r_held:
            h_col = "(CASE WHEN %s THEN 1 END)" % r_held
        elif val.held:
            h_col = "(CASE WHEN %s THEN 1 END)" % val.held
        else:
            h_col = None
        got = self._bind_scalar(v2, h_col, _sql_coalesce([r_reason, val.reason]),
                                _sql_coalesce([r_eager, val.eager]), False,
                                limit=_lazy_limit(r_held, r_limit, val.limit))
        got.boolean = val.boolean
        return got

    def _trow_get_field(self, row, col, program):
        if row.kind in ("new", "overlay"):
            row = _projection_row(row, col)
        if row.kind == "source":
            got = _TScalar(self.col_ref(row.row_ref, col), None, None, None)
            return self._wrap_trow_hold(got, row.held, row.reason, row.eager, row.limit)
        if row.kind == "new":
            if col in row.fields:
                return self._wrap_trow_hold(row.fields[col], row.held, row.reason, row.eager, row.limit)
            mismatch = dl.field_spelling(row.fields, col)
            if mismatch is not None:
                got = self._bind_scalar("NULL", "1", _sql_lit(mismatch.note), None, False)
                return self._wrap_trow_hold(got, row.held, row.reason, row.eager, row.limit)
            raise NoSQL("field %r is not in constructed row (%s)" % (col, program))
        if row.kind == "overlay":
            got = row.overrides[col] if col in row.overrides else self._trow_get_field(row.base, col, program)
            return self._wrap_trow_hold(got, row.held, row.reason, row.eager, row.limit)
        if row.kind == "either":
            tv = self._trow_get_field(row.if_true, col, program)
            fv = self._trow_get_field(row.if_false, col, program)
            c = row.cond
            same = (tv is fv) or (
                isinstance(tv, _TScalar) and isinstance(fv, _TScalar)
                and (tv.val, tv.held, tv.reason, tv.eager, tv.boolean, tv.limit) == (fv.val, fv.held, fv.reason, fv.eager, fv.boolean, fv.limit)
            )
            if same and c.held is None and c.reason is None and c.eager is None and c.limit is None:
                return self._wrap_trow_hold(tv, row.held, row.reason, row.eager, row.limit)
            tr, fr = _as_trow(tv), _as_trow(fv)
            if tr is not None and fr is not None:
                return self._wrap_trow_hold(_TRowVal("either", cond=c, if_true=tr, if_false=fr), row.held, row.reason, row.eager, row.limit)
            if tr is not None or fr is not None or isinstance(tv, _TJsonMixed) or isinstance(fv, _TJsonMixed):
                return self._wrap_trow_hold(_TJsonMixed(c, tr if tr is not None else tv, fr if fr is not None else fv),
                                            row.held, row.reason, row.eager, row.limit)
            val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
                "either", self.tpl, self.reasons,
                [c.val, tv.val, fv.val], [c.held, tv.held, fv.held],
                [c.reason, tv.reason, fv.reason], [c.eager, tv.eager, fv.eager],
                [c.limit, tv.limit, fv.limit],
            )
            got = self._bind_scalar(val, h_col, r_col, e_col, nmh, limit=l_col)
            got.boolean = _sql_bool_either(c.val, tv.boolean, fv.boolean)
            return self._wrap_trow_hold(got, row.held, row.reason, row.eager, row.limit)
        raise NoSQL("unsupported row shape %r in SQL (%s)" % (row.kind, program))

    def _trow_has_key(self, row, needle_const, needle_sc, program):
        no_hold = (row.held is None and needle_sc.held is None and needle_sc.reason is None
                   and needle_sc.eager is None and needle_sc.limit is None and row.limit is None)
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
                                     _sql_coalesce([row.eager, needle_sc.eager]), False,
                                     limit=_sql_strict_limit([row.held, needle_sc.held], [row.reason, needle_sc.reason], [row.limit, needle_sc.limit]))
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
                                     _sql_coalesce([row.eager, needle_sc.eager]), False,
                                     limit=_sql_strict_limit([row.held, needle_sc.held], [row.reason, needle_sc.reason], [row.limit, needle_sc.limit]))
        if row.kind == "overlay":
            if needle_const is not None:
                if needle_const in row.overrides:
                    if no_hold:
                        return _TScalar(_StaticBool("1"))
                    hp = _sql_any_pred([row.held, needle_sc.held])
                    val = "(CASE WHEN %s THEN NULL ELSE 1 END)" % hp if hp else "1"
                    h_col = "(CASE WHEN %s THEN 1 END)" % hp if hp else None
                    return self._bind_scalar(val, h_col, _sql_coalesce([row.reason, needle_sc.reason]),
                                             _sql_coalesce([row.eager, needle_sc.eager]), False,
                                             limit=_sql_strict_limit([row.held, needle_sc.held], [row.reason, needle_sc.reason], [row.limit, needle_sc.limit]))
                got = self._trow_has_key(row.base, needle_const, needle_sc, program)
                return self._wrap_trow_hold(got, row.held, row.reason, row.eager, row.limit)
            base_sc = self._trow_has_key(row.base, None, needle_sc, program)
            ov_val = "0" if not row.overrides else "COALESCE((+(%s)) COLLATE BINARY IN (%s), 0)" % (
                needle_sc.val, ", ".join(_sql_lit(c) for c in row.overrides),
            )
            val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
                "any of", self.tpl, self.reasons, [ov_val, base_sc.val], [needle_sc.held, base_sc.held],
                [needle_sc.reason, base_sc.reason], [needle_sc.eager, base_sc.eager],
                [needle_sc.limit, base_sc.limit],
            )
            got = self._bind_scalar(val, h_col, r_col, e_col, nmh, limit=l_col)
            return self._wrap_trow_hold(got, row.held, row.reason, row.eager, row.limit)
        if row.kind == "either":
            ts = self._trow_has_key(row.if_true, needle_const, needle_sc, program)
            fs = self._trow_has_key(row.if_false, needle_const, needle_sc, program)
            c = row.cond
            if (ts.val, ts.held, ts.reason, ts.eager, ts.limit) == (fs.val, fs.held, fs.reason, fs.eager, fs.limit) and c.held is None and c.reason is None and c.eager is None and c.limit is None:
                return self._wrap_trow_hold(ts, row.held, row.reason, row.eager, row.limit)
            val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
                "either", self.tpl, self.reasons,
                [c.val, ts.val, fs.val], [c.held, ts.held, fs.held],
                [c.reason, ts.reason, fs.reason], [c.eager, ts.eager, fs.eager],
                [c.limit, ts.limit, fs.limit],
            )
            got = self._bind_scalar(val, h_col, r_col, e_col, nmh, limit=l_col)
            return self._wrap_trow_hold(got, row.held, row.reason, row.eager, row.limit)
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
                held=row.held, reason=row.reason, eager=row.eager, limit=row.limit,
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
        val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
            "either", self.tpl, self.reasons,
            [c.val, ts.val, fs.val], [c.held, ts.held, fs.held],
            [c.reason, ts.reason, fs.reason], [c.eager, ts.eager, fs.eager],
            [c.limit, ts.limit, fs.limit],
        )
        got = self._bind_scalar(val, h_col, r_col, e_col, nmh, limit=l_col)
        return self._wrap_trow_hold(got, mixed.held, mixed.reason, mixed.eager, mixed.limit)

    def _tscalar_serialize_json_text(self, sc, program, field_name):
        if sc.held is not None or sc.reason is not None or sc.eager is not None or sc.limit is not None:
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
        if mixed.held is not None or mixed.reason is not None or mixed.eager is not None or mixed.limit is not None:
            raise NoSQL("SQL JSON row output cannot carry a potentially held field %r (%s)" % (field_name, program))
        c = mixed.cond
        if c.held is not None or c.reason is not None or c.eager is not None or c.limit is not None:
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
        val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
            "either", self.tpl, self.reasons,
            [c.val, ts.val, fs.val], [None, ts.held, fs.held],
            [None, ts.reason, fs.reason], [None, ts.eager, fs.eager],
            [None, ts.limit, fs.limit],
        )
        return self._bind_scalar(val, h_col, r_col, e_col, nmh, limit=l_col)

    def _trow_serialize_json(self, row, program, *, allow_missing_cols_hold=False):
        if row.kind == "either":
            ts = self._trow_serialize_json(row.if_true, program, allow_missing_cols_hold=allow_missing_cols_hold)
            fs = self._trow_serialize_json(row.if_false, program, allow_missing_cols_hold=allow_missing_cols_hold)
            c = row.cond
            val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
                "either", self.tpl, self.reasons,
                [c.val, ts.val, fs.val], [c.held, ts.held, fs.held],
                [c.reason, ts.reason, fs.reason], [c.eager, ts.eager, fs.eager],
                [c.limit, ts.limit, fs.limit],
            )
            got = self._bind_scalar(val, h_col, r_col, e_col, nmh, limit=l_col)
            return self._wrap_trow_hold(got, row.held, row.reason, row.eager, row.limit)
        if row.kind == "overlay" and row.base.kind == "either":
            pushed = self._trow_push_overrides(row.base, row.overrides)
            if row.held is not None or row.reason is not None or row.eager is not None or row.limit is not None:
                pushed = pushed.with_hold(row.held, row.reason, row.eager, row.limit)
            return self._trow_serialize_json(pushed, program, allow_missing_cols_hold=allow_missing_cols_hold)
        flat = self._trow_flatten(row)
        if flat is None:
            if allow_missing_cols_hold:
                return self._bind_scalar("NULL", "1", _sql_lit(_MISSING_COLS_HOLD), None, False)
            raise NoSQL("%s (%s)" % (_MISSING_COLS_HOLD, program))

        json_pairs = []
        blob_checks = []
        real_checks = []
        nested_hs, nested_rs, nested_es, nested_ls = [], [], [], []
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
                if nsc.limit is not None:
                    nested_ls.append(nsc.limit)
                json_pairs.append((_sql_lit(k), "json(%s)" % nsc.val))
            elif isinstance(item, _TJsonMixed):
                nsc = self._tmixed_serialize_json(item, program, k, allow_missing_cols_hold=allow_missing_cols_hold)
                if nsc.held is not None:
                    nested_hs.append(nsc.held)
                if nsc.reason is not None:
                    nested_rs.append(nsc.reason)
                if nsc.eager is not None:
                    nested_es.append(nsc.eager)
                if nsc.limit is not None:
                    nested_ls.append(nsc.limit)
                json_pairs.append((_sql_lit(k), "json(%s)" % nsc.val))
            elif isinstance(item, _TScalar):
                if item.held is not None or item.reason is not None or item.eager is not None or item.limit is not None:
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
                    if item.limit is not None:
                        nested_ls.append(item.limit)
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
        all_l_raw = _lazy_limit(row.held, row.limit, _sql_coalesce(nested_ls))

        if all_h_raw:
            guard = self._bind_scalar(
                "NULL", "(CASE WHEN %s THEN 1 END)" % all_h_raw, all_r_raw, all_e_raw, False, limit=all_l_raw,
            )
            all_h, all_r, all_e, all_l = guard.held, guard.reason, guard.eager, guard.limit
        else:
            all_h, all_r, all_e, all_l = None, all_r_raw, all_e_raw, all_l_raw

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
        return self._bind_scalar(val, h_col, all_r, all_e, False, limit=all_l)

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
                    ("rel", v.kind, v.cte, v.where, v.held, v.reason, v.boolean, v.eager, v.limit, v.item_has_limit) if isinstance(v, _TRel)
                    else ("sc", v.val, v.held, v.reason, v.boolean, v.eager, v.limit) if isinstance(v, _TScalar)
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
                    got = self._bind_scalar(v_expr, h_col, target.reason, target.eager, False, limit=target.limit)
                else:
                    got = self._bind_scalar(sel_q, None, None, None, False)
            else:
                got = self._trow_get_field(trow, col, program)
            kind = self.tpl[word]
            if kind == "@column":
                id_mode = _id_field_mode(self.T, self.scope, col)
                if id_mode is not None:
                    kind = ("@id column", id_mode)
                elif _sql_numeric_field(self.T, program, self.scope, col):
                    kind = "@numeric column"
                else:
                    return got
            if not isinstance(got, _TScalar):
                raise NoSQL("%s %s expects a scalar value" % (program, word))
            val, hc, wf_r, ec, nmh = _sql_col_expr(kind, col, got.val, boolean=got.boolean)
            if got.held is None and got.reason is None and got.eager is None and got.limit is None:
                return self._bind_scalar(val, hc, wf_r, ec, nmh)
            val2 = "(CASE WHEN %s THEN NULL ELSE %s END)" % (got.held, val) if got.held else val
            r2 = ("(CASE WHEN %s THEN %s ELSE %s END)" % (got.held, got.reason or "NULL", wf_r)) if got.held else _sql_coalesce([got.reason, wf_r])
            if nmh:
                return self._bind_scalar(val2, None, r2, got.eager, True, limit=got.limit)
            hc2 = ("(CASE WHEN %s THEN 1 ELSE %s END)" % (got.held, hc)) if (got.held and hc) else (got.held or hc)
            return self._bind_scalar(val2, hc2, r2, got.eager, False, limit=got.limit)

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
                    'SELECT "derpish gid" AS ord, "derpish kv" AS v, "derpish kh" AS h, '
                    '"derpish kr" AS r, "derpish ke" AS e, "derpish kb" AS b, "derpish kl" AS l FROM %s' % _q(target.groups_cte)
                )
                return _TRel("scalar", self._add_cte(body), held=target.held, reason=target.reason,
                             eager=target.eager, boolean=target.key_boolean,
                             limit=target.limit, item_has_limit=target.key_has_limit)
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
            rel = self._with_item_limits(rel, alias, cur_cte, cur_where, key_sc.limit)
            kh_expr = ("(CASE WHEN %s THEN 1 END)" % key_sc.held) if key_sc.held else "NULL"
            kr_expr = key_sc.reason if key_sc.reason is not None else "NULL"
            ke_expr = key_sc.eager if key_sc.eager is not None else "NULL"
            kl_expr = key_sc.limit if key_sc.limit is not None else "NULL"
            kv_expr = ("(CASE WHEN %s THEN NULL ELSE %s END)" % (key_sc.held, key_sc.val)) if key_sc.held else key_sc.val
            kb_expr = _bool_col_expr(key_sc.boolean, key_sc.val, key_sc.held)
            sj = self._s_join(alias, kv_expr, kh_expr, kr_expr, ke_expr, kb_expr, kl_expr, cur_where)
            from_sql = ("%s AS %s%s WHERE %s" % (_q(cur_cte), alias, sj, cur_where)) if cur_where else ("%s AS %s%s" % (_q(cur_cte), alias, sj))
            if rel.kind == "scalar":
                keyed_body = (
                    'SELECT %s.ord AS "derpish ord", %s.v, %s.h, %s.r, %s.e, %s.b, %s.l, '
                    '%s AS "derpish kv", %s AS "derpish kh", %s AS "derpish kr", %s AS "derpish ke", '
                    '%s AS "derpish kb", %s AS "derpish kl" '
                    'FROM %s' % (alias, alias, alias, alias, alias, alias, alias, kv_expr, kh_expr, kr_expr, ke_expr, kb_expr, kl_expr, from_sql)
                )
            else:
                def keyed_body(a=alias, kv=kv_expr, kh=kh_expr, kr=kr_expr, ke=ke_expr, kb=kb_expr, kl=kl_expr, fsql=from_sql):
                    cols = ["%s.%s" % (a, _q(ca)) for ca in self.inputs.values()]
                    proj = (", " + ", ".join(cols)) if cols else ""
                    return (
                        'SELECT %s."derpish ord"%s, %s AS "derpish kv", %s AS "derpish kh", '
                        '%s AS "derpish kr", %s AS "derpish ke", %s AS "derpish kb", %s AS "derpish kl" FROM %s'
                        % (a, proj, kv, kh, kr, ke, kb, kl, fsql)
                    )
            keyed_cte = self._add_cte(keyed_body)
            gk_bucket = 'typeof("derpish kv")'
            gk_ord_expr = _sql_unicode_key('"derpish kv"')
            groups_body = (
                'SELECT ROW_NUMBER() OVER ('
                'ORDER BY ("derpish kh" IS NOT NULL) ASC, '
                '_gk_ord COLLATE BINARY ASC, '
                '_first_ord ASC'
                ') AS "derpish gid", '
                '"derpish kv", "derpish kh", "derpish kr", "derpish ke", "derpish kb", "derpish kl", _gk_t '
                'FROM ('
                'SELECT _first_ord, "derpish kv", "derpish kh", "derpish kr", "derpish ke", "derpish kb", "derpish kl", _gk_t, '
                'CASE WHEN "derpish kh" IS NULL THEN %s END AS _gk_ord '
                'FROM ('
                'SELECT MIN("derpish ord") AS _first_ord, '
                '"derpish kv", "derpish kh", "derpish kr", "derpish ke", "derpish kb", "derpish kl", %s AS _gk_t '
                'FROM %s '
                'GROUP BY %s, "derpish kb", (+"derpish kv") COLLATE BINARY, '
                '("derpish kh" IS NOT NULL), (+"derpish kr") COLLATE BINARY'
                '))' % (gk_ord_expr, gk_bucket, _q(keyed_cte), gk_bucket)
            )
            groups_cte = self._add_cte(groups_body)
            k_bucket = 'typeof(k."derpish kv")'
            join_on = (
                '(k."derpish kh" IS NOT NULL AND g."derpish kh" IS NOT NULL '
                'AND (+k."derpish kr") COLLATE BINARY IS (+g."derpish kr") COLLATE BINARY) '
                'OR (k."derpish kh" IS NULL AND g."derpish kh" IS NULL '
                'AND %s = g._gk_t AND k."derpish kb" = g."derpish kb" '
                'AND (+k."derpish kv") COLLATE BINARY IS (+g."derpish kv") COLLATE BINARY)'
                % k_bucket
            )
            if rel.kind == "scalar":
                tagged_body = (
                    'SELECT g."derpish gid", k."derpish ord" AS ord, k.v, k.h, k.r, k.e, k.b, k.l '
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
                            key_boolean=_list_boolean(key_sc.boolean), item_boolean=rel.boolean,
                            limit=rel.limit, key_has_limit=bool(key_sc.limit), item_has_limit=rel.item_has_limit)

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
                    if j in self._s_has_l:
                        prev_cols.append("p.%s" % _q("sl%d" % j))
                g_cols = ", ".join("g.%s" % c for c in _GID_COLS)
                p_cols = (", " + ", ".join(prev_cols)) if prev_cols else ""
                seed_cte = self._add_cte(
                    "SELECT %s%s FROM %s AS g CROSS JOIN %s AS p" % (g_cols, p_cols, _q(grp.groups_cte), _q(self.s_cte))
                )
            prev_s = self.s_cte
            self.s_cte = seed_cte
            self.gid = True
            try:
                pile_rel = _TRel(grp.row_kind, grp.rows_cte, boolean=grp.item_boolean, item_has_limit=grp.item_has_limit)
                out = self._apply_prog_to_item(pile_prog, pile_rel, frames)
            finally:
                self.gid = False
            if not isinstance(out, _TScalar):
                self.s_cte = prev_s
                raise NoSQL("each pile(%s) must produce a scalar per group in SQL" % pile_prog)
            return _TGroupResult(self.s_cte, out, prev_s, held=grp.held, reason=grp.reason, eager=grp.eager, limit=grp.limit)

        # Table / list operations
        if word == "count":
            rel = self._eval_arg(args[0], "list", frames)
            if not isinstance(rel, _TRel):
                raise NoSQL("count expects a table/list in %s" % program)
            alias = rel.alias or self.next_alias()
            rel = self._hold_list_items(rel)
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
            if layers:
                cur_cte, cur_where = self._emit_row_layers(rel, alias, layers)
                cur_rel = _TRel(rel.kind, cur_cte, alias=alias, where=cur_where,
                                held=rel.held, reason=rel.reason, eager=rel.eager,
                                limit=rel.limit, item_has_limit=rel.item_has_limit)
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
            # settled. Every where also preserves ordinary holds. The first eager error
            # in list order invalidates the entire answer.
            eager = pred.eager
            scalar_items = word == "every where" and cur_rel.kind == "scalar"
            if scalar_items and eager:
                eager = "CASE WHEN %s.h IS NULL THEN %s END" % (alias, eager)
            cur_rel = self._with_item_errors(cur_rel, alias, cur_rel.cte, cur_rel.where, eager)
            limit = pred.limit
            if scalar_items and (limit or cur_rel.item_has_limit):
                item_limit = "%s.l" % alias if cur_rel.item_has_limit else "NULL"
                limit = "CASE WHEN %s.h IS NOT NULL THEN %s ELSE %s END" % (alias, item_limit, limit or "NULL")
            cur_rel = self._with_item_limits(cur_rel, alias, cur_rel.cte, cur_rel.where, limit)
            if word == "every where" and cur_rel.held:
                note = "COALESCE(%s, 'held, no reason given')" % (cur_rel.reason or "NULL")
                cur_rel = _TRel(cur_rel.kind, cur_rel.cte, cur_rel.alias, cur_rel.where,
                                cur_rel.held, note, cur_rel.eager, cur_rel.boolean,
                                limit=cur_rel.limit, item_has_limit=cur_rel.item_has_limit)
            if word == "every where" and (scalar_items or pred.held):
                # Match every_where: a held item replaces the predicate on that
                # item. Collect both sources together for global ordering and dedup.
                issue = pred.held or "0"
                note = "COALESCE(%s, 'held, no reason given')" % (pred.reason or "NULL")
                if scalar_items:
                    issue = "(%s.h IS NOT NULL OR (%s))" % (alias, issue)
                    note = ("CASE WHEN %s.h IS NOT NULL THEN COALESCE(%s.r, 'held, no reason given') "
                            "ELSE %s END" % (alias, alias, note))
                cond = self._rel_cond(cur_rel, alias, issue)
                sj = self._s_join(alias, cond, note) if self.depth > 0 else ""
                source = _q(cur_rel.cte)
                notes = _group_reasons(note, source, alias, cond, sj)
                if self.depth == 0 and not self.gid and "s." not in cond and "s." not in note:
                    r_cte = self._add_cte("SELECT %s AS _r" % notes)
                    ra = self.next_alias()
                    state = self._wrap_rel_hold(
                        cur_rel, "NULL", "(CASE WHEN %s._r IS NOT NULL THEN 1 END)" % ra,
                        "%s._r" % ra, None, False, join_cte=r_cte, join_alias=ra,
                    )
                else:
                    held = "EXISTS (SELECT 1 FROM %s AS %s%s WHERE %s)" % (source, alias, sj, cond)
                    state = self._wrap_rel_hold(cur_rel, "NULL", "CASE WHEN %s THEN 1 END" % held,
                                                notes, None, False)
                cur_rel = _TRel(cur_rel.kind, cur_rel.cte, held=state.held,
                                reason=state.reason, eager=state.eager, limit=state.limit)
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
            b_expr = _bool_col_expr(out.boolean, out.val, out.held)
            l_expr = out.limit if out.limit is not None else "NULL"
            sj = self._s_join(alias, out.val, out.held, r_expr, e_expr, b_expr, l_expr, cur_where)
            from_sql = ("%s AS %s%s WHERE %s" % (_q(cur_cte), alias, sj, cur_where)) if cur_where else ("%s AS %s%s" % (_q(cur_cte), alias, sj))
            if out.held is None:
                body = "SELECT %s%s AS ord, %s AS v, NULL AS h, %s AS r, %s AS e, %s AS b, %s AS l FROM %s" % (
                    gid_sel, ord_col, out.val, r_expr, e_expr, b_expr, l_expr, from_sql)
            else:
                body = "SELECT %s%s AS ord, (CASE WHEN %s THEN NULL ELSE %s END) AS v, (CASE WHEN %s THEN 1 END) AS h, %s AS r, %s AS e, %s AS b, %s AS l FROM %s" % (
                    gid_sel, ord_col, out.held, out.val, out.held, r_expr, e_expr, b_expr, l_expr, from_sql)
            boolean = _list_boolean(out.boolean)
            return _TRel("scalar", self._add_cte(body), held=rel.held, reason=rel.reason,
                         eager=rel.eager, boolean=boolean, limit=rel.limit,
                         item_has_limit=bool(out.limit))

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
                rel = self._with_item_limits(rel, alias, rel.cte, rel.where, pred.limit)
                cond = ("(%s) AND (%s)" % (rel.where, self._truthy(pred))) if rel.where else self._truthy(pred)
                return _TRel(rel.kind, rel.cte, alias=alias, where=cond, held=rel.held, reason=rel.reason,
                             eager=rel.eager, boolean=rel.boolean, limit=rel.limit, item_has_limit=rel.item_has_limit)
            cur_cte, cur_where = self._emit_row_layers(rel, alias, layers)
            rel = self._with_item_errors(rel, alias, cur_cte, cur_where, pred.eager)
            rel = self._with_item_limits(rel, alias, cur_cte, cur_where, pred.limit)
            cond = ("(%s) AND (%s)" % (cur_where, self._truthy(pred))) if cur_where else self._truthy(pred)
            sj = self._s_join(alias, cond)
            gid_sel = ('%s."derpish gid", ' % alias) if self.gid else ""
            if rel.kind == "scalar":
                body = "SELECT %s%s.ord, %s.v, %s.h, %s.r, %s.e, %s.b, %s.l FROM %s AS %s%s WHERE %s" % (
                    gid_sel, alias, alias, alias, alias, alias, alias, alias, _q(cur_cte), alias, sj, cond)
                return _TRel("scalar", self._add_cte(body), held=rel.held, reason=rel.reason,
                             eager=rel.eager, boolean=rel.boolean, limit=rel.limit, item_has_limit=rel.item_has_limit)
            def row_keep_body(a=alias, c=cur_cte, w=cond, j=sj, g=self.gid):
                cols = (['%s."derpish gid"' % a] if g else []) + ['%s."derpish ord"' % a] + [
                    "%s.%s" % (a, _q(ca)) for ca in self.inputs.values()]
                return "SELECT %s FROM %s AS %s%s WHERE %s" % (", ".join(cols), _q(c), a, j, w)
            return _TRel("row", self._add_cte(row_keep_body), held=rel.held, reason=rel.reason,
                         eager=rel.eager, boolean=rel.boolean, limit=rel.limit)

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
                ") AS ord, v, h, r, e, b, l FROM ("
                "SELECT %sfirst_ord, v, h, r, e, b, l, CASE WHEN h IS NULL THEN %s END AS _v_ord FROM ("
                "SELECT %sMIN(ord) AS first_ord, v, h, r, e, b, l FROM %s "
                "GROUP BY %stypeof(v), b, (+v) COLLATE BINARY, (h IS NOT NULL), (+r) COLLATE BINARY, (+e) COLLATE BINARY, (+l) COLLATE BINARY"
                "))" % (gid_sel, gid_part, gid_sel, v_ord_expr, gid_sel, self._from_rel(rel, alias), gid_sel)
            )
            return _TRel("scalar", self._add_cte(body), held=rel.held, reason=rel.reason, eager=rel.eager,
                         boolean=rel.boolean, limit=rel.limit, item_has_limit=rel.item_has_limit)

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
            rel = self._with_item_limits(rel, alias, cur_cte, cur_where, key_sc.limit)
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
                    ") AS ord, v, h, r, e, b, l FROM ("
                    "SELECT %sord, v, h, r, e, b, l, kh, CASE WHEN kh IS NULL THEN %s END AS _kv_ord FROM ("
                    "SELECT %s%s.ord, %s.v, %s.h, %s.r, %s.e, %s.b, %s.l, %s AS kv, %s AS kh FROM %s))"
                    % (gid_out, gid_part, gid_out, kv_ord_expr, gid_in, alias, alias, alias, alias, alias, alias, alias, key_sc.val, kh_expr, from_sql)
                )
                return _TRel("scalar", self._add_cte(body), held=rel.held, reason=rel.reason, eager=rel.eager,
                             boolean=rel.boolean, limit=rel.limit, item_has_limit=rel.item_has_limit)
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
            return _TRel("row", self._add_cte(row_order_body), held=rel.held, reason=rel.reason,
                         eager=rel.eager, boolean=rel.boolean, limit=rel.limit)

        if word == "not in":
            if self.depth > 0:
                raise NoSQL("not in inside a correlated row loop has no SQL yet (%s)" % program)
            a_rel = self._eval_arg(args[0], "list", frames)
            b_rel = self._eval_arg(args[1], "list", frames)
            if not (isinstance(a_rel, _TRel) and isinstance(b_rel, _TRel) and a_rel.kind == "scalar" and b_rel.kind == "scalar"):
                raise NoSQL("not in requires two scalar lists in SQL (%s)" % program)
            a_rel = self._hold_list_items(a_rel)
            b_rel = self._hold_list_items(b_rel)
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
            body = "SELECT %s%s.ord, %s.v, %s.h, %s.r, %s.e, %s.b, %s.l FROM %s AS %s WHERE %s" % (
                gid_sel, aa, aa, aa, aa, aa, aa, aa, _q(a_rel.cte), aa, cond)
            hp = _sql_any_pred([a_rel.held, b_rel.held])
            notes = "(SELECT %s AS note UNION ALL SELECT %s)" % (a_rel.reason, b_rel.reason)
            r_col = _group_reasons("issues.note", notes, "issues", "issues.note IS NOT NULL")
            e_col = _sql_coalesce([a_rel.eager, b_rel.eager])
            l_col = _sql_strict_limit([a_rel.held, b_rel.held], [a_rel.reason, b_rel.reason], [a_rel.limit, b_rel.limit])
            return _TRel("scalar", self._add_cte(body), held=hp, reason=r_col, eager=e_col,
                         boolean=a_rel.boolean, limit=l_col, item_has_limit=a_rel.item_has_limit)

        if word == "count different":
            rel = self._eval_arg(args[0], "list", frames)
            if not isinstance(rel, _TRel) or rel.kind != "scalar":
                raise NoSQL("count different requires a scalar list in SQL (%s)" % program)
            alias = rel.alias or self.next_alias()
            q = "(SELECT COUNT(*) FROM (SELECT 1 FROM %s GROUP BY typeof(v), b, (+v) COLLATE BINARY, (h IS NOT NULL), (+r) COLLATE BINARY))" % (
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
                    l_col = "(CASE WHEN %s THEN %s END)" % (rel.held, rel.limit) if rel.limit else None
                else:
                    h_col = "(CASE WHEN %s THEN 1 END)" % not_exists
                    r_col = "(CASE WHEN %s THEN %s END)" % (not_exists, empty_msg)
                    e_col = None
                    l_col = None
                hold_sc = self._bind_scalar("NULL", h_col, r_col, e_col, False, limit=l_col)
                return _TSelectedRow(row_cte, held=hold_sc.held, reason=hold_sc.reason, eager=hold_sc.eager, limit=hold_sc.limit)
            if rel.kind != "scalar":
                raise NoSQL("%s requires a scalar list in SQL (%s)" % (word, program))
            alias = rel.alias or self.next_alias()
            from_sql = self._from_rel_scoped(rel, alias)
            direction = "ASC" if word == "first of" else "DESC"
            empty_msg = _sql_lit("nothing to take the %s of" % ("first" if word == "first of" else "last"))
            if self.depth == 0 and not self.gid and not (rel.where and "s." in rel.where):
                pick_cols = ["1 AS _ok", "%s.v AS _v" % alias, "%s.h AS _h" % alias,
                             "%s.r AS _r" % alias, "%s.e AS _e" % alias]
                out_cols = ["(_p._ok IS NOT NULL) AS _has", "_p._v AS _v", "_p._h AS _h",
                            "_p._r AS _r", "_p._e AS _e"]
                if rel.item_has_limit:
                    pick_cols.append("%s.l AS _l" % alias)
                    out_cols.append("_p._l AS _l")
                if rel.boolean is _MIXED_BOOLEAN:
                    pick_cols.append("%s.b AS _b" % alias)
                    out_cols.append("_p._b AS _b")
                pick_cte = self._add_cte(
                    "SELECT %s FROM (SELECT 1 AS _seed) AS _d "
                    "LEFT JOIN (SELECT %s FROM %s ORDER BY %s.ord %s LIMIT 1) AS _p ON 1 = 1"
                    % (", ".join(out_cols), ", ".join(pick_cols), from_sql, alias, direction)
                )
                pa = self.next_alias()
                exists_q = "(%s._has = 1)" % pa
                val = "(CASE WHEN %s THEN %s._v END)" % (exists_q, pa)
                h_col = "(CASE WHEN NOT %s THEN 1 ELSE %s._h END)" % (exists_q, pa)
                r_col = "(CASE WHEN NOT %s THEN %s ELSE %s._r END)" % (exists_q, empty_msg, pa)
                e_col = "(CASE WHEN %s THEN %s._e END)" % (exists_q, pa)
                l_col = ("(CASE WHEN %s THEN %s._l END)" % (exists_q, pa)) if rel.item_has_limit else None
                result = self._wrap_rel_hold(rel, val, h_col, r_col, e_col, False, limit=l_col,
                                             join_cte=pick_cte, join_alias=pa)
                if rel.boolean is _MIXED_BOOLEAN:
                    b_expr = "(CASE WHEN %s THEN COALESCE(%s._b, 0) ELSE 0 END)" % (exists_q, pa)
                    if rel.held:
                        b_expr = "(CASE WHEN %s THEN 0 ELSE %s END)" % (rel.held, b_expr)
                    b_sc = self._bind_scalar(b_expr, None, None, None, False,
                                             join_cte=pick_cte, join_alias=pa)
                    result.boolean = "(%s = 1)" % b_sc.val
                else:
                    result.boolean = rel.boolean
                return result
            exists_q = "EXISTS (SELECT 1 FROM %s)" % from_sql
            pick = lambda col: "(SELECT %s.%s FROM %s ORDER BY %s.ord %s LIMIT 1)" % (alias, col, from_sql, alias, direction)
            val = "(CASE WHEN %s THEN %s END)" % (exists_q, pick("v"))
            h_col = "(CASE WHEN NOT %s THEN 1 ELSE %s END)" % (exists_q, pick("h"))
            r_col = "(CASE WHEN NOT %s THEN %s ELSE %s END)" % (exists_q, empty_msg, pick("r"))
            e_col = "(CASE WHEN %s THEN %s END)" % (exists_q, pick("e"))
            l_col = ("(CASE WHEN %s THEN %s END)" % (exists_q, pick("l"))) if rel.item_has_limit else None
            result = self._wrap_rel_hold(rel, val, h_col, r_col, e_col, False, limit=l_col)
            if rel.boolean is _MIXED_BOOLEAN:
                b_expr = "(CASE WHEN %s THEN COALESCE(%s, 0) ELSE 0 END)" % (exists_q, pick("b"))
                if rel.held:
                    b_expr = "(CASE WHEN %s THEN 0 ELSE %s END)" % (rel.held, b_expr)
                b_sc = self._bind_scalar(b_expr, None, None, None, False)
                result.boolean = "(%s = 1)" % b_sc.val
            else:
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
            bad_where = "(%s.h IS NOT NULL OR %s.v IS NULL)" % (alias, alias)
            bad_cond = self._rel_cond(rel, alias, bad_where)
            reason = "CASE WHEN %s.h IS NOT NULL THEN %s.r ELSE %s END" % (alias, alias, miss_msg)
            bad_r = _group_reasons(reason, _q(rel.cte), alias, bad_cond)
            bad_e = ("(SELECT %s.e FROM %s AS %s WHERE %s ORDER BY %s.ord ASC LIMIT 1)"
                     % (alias, _q(rel.cte), alias, bad_cond, alias))
            stats_cte = stats_alias = None
            if self.depth == 0 and not self.gid and not (rel.where and "s." in rel.where):
                stat_cols = [
                    "(COUNT(*) > 0) AS _has",
                    "COALESCE(MAX(CASE WHEN %s THEN 1 ELSE 0 END), 0) AS _has_bad" % bad_where,
                ]
                if rel.item_has_limit:
                    stat_cols.append(
                        "COALESCE(MAX(CASE WHEN (%s AND %s.l IS NULL) THEN 1 ELSE 0 END), 0) AS _has_ord_bad"
                        % (bad_where, alias)
                    )
                stats_cte = self._add_cte("SELECT %s FROM %s" % (", ".join(stat_cols), from_sql))
                stats_alias = self.next_alias()
                exists_q = "(%s._has = 1)" % stats_alias
                has_bad = "(%s._has_bad = 1)" % stats_alias
                has_ord_bad = ("(%s._has_ord_bad = 1)" % stats_alias) if rel.item_has_limit else None
            else:
                exists_q = "EXISTS (SELECT 1 FROM %s)" % from_sql
                has_bad = "EXISTS (SELECT 1 FROM %s AS %s WHERE %s)" % (_q(rel.cte), alias, bad_cond)
                if rel.item_has_limit:
                    ord_bad_cond = self._rel_cond(rel, alias, "(%s AND %s.l IS NULL)" % (bad_where, alias))
                    has_ord_bad = "EXISTS (SELECT 1 FROM %s AS %s WHERE %s)" % (_q(rel.cte), alias, ord_bad_cond)
                else:
                    has_ord_bad = None
            if rel.item_has_limit:
                lim_bad_cond = self._rel_cond(rel, alias, "(%s AND %s.l IS NOT NULL)" % (bad_where, alias))
                bad_l = ("(SELECT %s.l FROM %s AS %s WHERE %s ORDER BY %s.ord ASC LIMIT 1)"
                         % (alias, _q(rel.cte), alias, lim_bad_cond, alias))
                l_col = "(CASE WHEN %s AND NOT %s THEN %s END)" % (has_bad, has_ord_bad, bad_l)
            else:
                l_col = None
            val = "(CASE WHEN %s AND NOT %s THEN (SELECT %s.v FROM %s ORDER BY %s %s, %s.ord ASC LIMIT 1) END)" % (
                exists_q, has_bad, alias, from_sql, _sql_unicode_key(alias + ".v"), direction, alias)
            h_col = "(CASE WHEN NOT %s OR %s THEN 1 END)" % (exists_q, has_bad)
            r_col = "(CASE WHEN NOT %s THEN %s WHEN %s THEN %s END)" % (exists_q, empty_msg, has_bad, bad_r)
            e_col = "(CASE WHEN %s THEN %s END)" % (has_bad, bad_e)
            result = self._wrap_rel_hold(rel, val, h_col, r_col, e_col, False, limit=l_col,
                                         join_cte=stats_cte, join_alias=stats_alias)
            if rel.boolean is _MIXED_BOOLEAN:
                pick_b = "(SELECT %s.b FROM %s ORDER BY %s %s, %s.ord ASC LIMIT 1)" % (
                    alias, from_sql, _sql_unicode_key(alias + ".v"), direction, alias)
                b_expr = "(CASE WHEN %s AND NOT %s THEN COALESCE(%s, 0) ELSE 0 END)" % (exists_q, has_bad, pick_b)
                if rel.held:
                    b_expr = "(CASE WHEN %s THEN 0 ELSE %s END)" % (rel.held, b_expr)
                b_sc = self._bind_scalar(b_expr, None, None, None, False,
                                         join_cte=stats_cte, join_alias=stats_alias)
                result.boolean = "(%s = 1)" % b_sc.val
            else:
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
            bad_r = _group_reasons(bad_reason, _q(rel.cte), alias, bad_cond)
            bad_e = ("(SELECT %s.e FROM %s AS %s WHERE %s ORDER BY %s.ord ASC LIMIT 1)"
                     % (alias, _q(rel.cte), alias, bad_cond, alias))
            if rel.item_has_limit:
                lim_bad_cond = self._rel_cond(rel, alias, "(%s AND %s.l IS NOT NULL)" % (is_bad, alias))
                bad_l = ("(SELECT %s.l FROM %s AS %s WHERE %s ORDER BY %s.ord ASC LIMIT 1)"
                         % (alias, _q(rel.cte), alias, lim_bad_cond, alias))
            else:
                bad_l = None
            fits_i64 = (
                "((q > -9223372036 AND q < 9223372036) "
                "OR (q = 9223372036 AND r <= 854775807) "
                "OR (q = -9223372036 AND r >= -854775808))"
            )
            if self.depth == 0 and not self.gid and not (rel.where and "s." in rel.where):
                raw_ord_bad = (
                    ", (CASE WHEN (%s AND %s.l IS NULL) THEN 1 ELSE 0 END) AS is_ord_bad" % (is_bad, alias)
                ) if rel.item_has_limit else ""
                agg_ord_bad = ", COALESCE(MAX(is_ord_bad), 0) AS has_ord_bad" if rel.item_has_limit else ""
                carry_ord_bad = ", has_ord_bad" if rel.item_has_limit else ""
                res_ord_bad = ", a.has_ord_bad" if rel.item_has_limit else ""
                raw_cte = self._add_cte(
                    "SELECT %s.ord AS ord, ROW_NUMBER() OVER (ORDER BY %s.ord ASC) AS rn, "
                    "(CASE WHEN %s THEN %s / 1000000000 ELSE 0 END) AS hi, "
                    "(CASE WHEN %s THEN %s - (%s / 1000000000) * 1000000000 ELSE 0 END) AS lo, "
                    "(CASE WHEN %s THEN 1 ELSE 0 END) AS is_real, "
                    "(CASE WHEN %s THEN CAST(%s AS REAL) WHEN %s THEN %s ELSE 0.0 END) AS rv, "
                    "(CASE WHEN %s THEN 1 ELSE 0 END) AS is_bad%s "
                    "FROM %s"
                    % (alias, alias, is_int, c, is_int, c, c, is_fin_real, is_int, c, is_fin_real, c,
                       is_bad, raw_ord_bad, from_sql)
                )
                win_cte = self._add_cte(
                    "SELECT *, MIN(CASE WHEN is_real = 1 THEN rn END) OVER () AS first_real_rn "
                    "FROM %s" % _q(raw_cte)
                )
                # Preserve exact integer subtotal before the first finite real item in the same scan.
                agg_cte = self._add_cte(
                    "SELECT "
                    "COALESCE(SUM(hi), 0) AS s_hi, "
                    "COALESCE(SUM(lo), 0) AS s_lo, "
                    "COALESCE(SUM(CASE WHEN first_real_rn IS NOT NULL AND rn < first_real_rn THEN hi ELSE 0 END), 0) AS p_hi, "
                    "COALESCE(SUM(CASE WHEN first_real_rn IS NOT NULL AND rn < first_real_rn THEN lo ELSE 0 END), 0) AS p_lo, "
                    "COALESCE(MAX(is_real), 0) AS has_real, "
                    "COALESCE(MAX(is_bad), 0) AS has_bad%s "
                    "FROM %s" % (agg_ord_bad, _q(win_cte))
                )
                adj_cte = self._add_cte(
                    "SELECT has_real, has_bad%s, "
                    "(CASE WHEN q0 > 0 AND r0 < 0 THEN q0 - 1 WHEN q0 < 0 AND r0 > 0 THEN q0 + 1 ELSE q0 END) AS q, "
                    "(CASE WHEN q0 > 0 AND r0 < 0 THEN r0 + 1000000000 WHEN q0 < 0 AND r0 > 0 THEN r0 - 1000000000 ELSE r0 END) AS r, "
                    "(CASE WHEN pq0 > 0 AND pr0 < 0 THEN pq0 - 1 WHEN pq0 < 0 AND pr0 > 0 THEN pq0 + 1 ELSE pq0 END) AS pq, "
                    "(CASE WHEN pq0 > 0 AND pr0 < 0 THEN pr0 + 1000000000 WHEN pq0 < 0 AND pr0 > 0 THEN pr0 - 1000000000 ELSE pr0 END) AS pr "
                    "FROM (SELECT has_real, has_bad%s, "
                    "(s_hi + (s_lo / 1000000000)) AS q0, "
                    "(s_lo - (s_lo / 1000000000) * 1000000000) AS r0, "
                    "(p_hi + (p_lo / 1000000000)) AS pq0, "
                    "(p_lo - (p_lo / 1000000000) * 1000000000) AS pr0 "
                    "FROM %s)" % (carry_ord_bad, carry_ord_bad, _q(agg_cte))
                )
                rsum_cte = self._add_cte(
                    "SELECT COALESCE(SUM(_rv), 0.0) AS r_sum FROM ("
                    "SELECT 0 AS _rn, (CAST(pq AS REAL) * 1000000000.0 + CAST(pr AS REAL)) AS _rv FROM %s "
                    "UNION ALL "
                    "SELECT rn AS _rn, rv AS _rv FROM %s "
                    "WHERE first_real_rn IS NOT NULL AND rn >= first_real_rn "
                    "ORDER BY _rn ASC)"
                    % (_q(adj_cte), _q(win_cte))
                )
                res_cte = self._add_cte(
                    "SELECT a.has_real, a.q, a.r, a.has_bad%s, r.r_sum, "
                    "(CASE WHEN a.has_real = 0 THEN %s ELSE (r.r_sum > -9e999 AND r.r_sum < 9e999) END) AS fits "
                    "FROM %s AS a CROSS JOIN %s AS r" % (res_ord_bad, fits_i64, _q(adj_cte), _q(rsum_cte))
                )
                ra = self.next_alias()
                has_bad = "(%s.has_bad = 1)" % ra
                has_ord_bad = ("(%s.has_ord_bad = 1)" % ra) if rel.item_has_limit else None
                ovf = "(NOT %s.fits)" % ra
                ovf_r = (
                    "(CASE WHEN %s.has_real = 0 THEN 'add up outside 64-bit integer range' "
                    "ELSE 'add up outside finite range' END)" % ra
                )
                val = (
                    "(CASE WHEN NOT %s THEN (CASE "
                    "WHEN NOT %s.fits THEN NULL "
                    "WHEN %s.has_real = 1 THEN %s.r_sum "
                    "ELSE (%s.q * 1000000000 + %s.r) END) END)"
                    % (has_bad, ra, ra, ra, ra, ra)
                )
                h_col = "(CASE WHEN %s OR %s THEN 1 END)" % (has_bad, ovf)
                r_col = "(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (has_bad, bad_r, ovf, ovf_r)
                e_col = "(CASE WHEN %s THEN %s END)" % (has_bad, bad_e)
                if rel.item_has_limit:
                    l_col = "(CASE WHEN %s THEN (CASE WHEN NOT %s THEN %s END) WHEN %s THEN %s END)" % (
                        has_bad, has_ord_bad, bad_l, ovf, ovf_r)
                else:
                    l_col = "(CASE WHEN NOT %s AND %s THEN %s END)" % (has_bad, ovf, ovf_r)
                return self._wrap_rel_hold(rel, val, h_col, r_col, e_col, False, limit=l_col,
                                           join_cte=res_cte, join_alias=ra)
            has_bad = "EXISTS (SELECT 1 FROM %s AS %s WHERE %s)" % (_q(rel.cte), alias, bad_cond)
            if rel.item_has_limit:
                ord_bad_cond = self._rel_cond(rel, alias, "(%s AND %s.l IS NULL)" % (is_bad, alias))
                has_ord_bad = "EXISTS (SELECT 1 FROM %s AS %s WHERE %s)" % (_q(rel.cte), alias, ord_bad_cond)
            else:
                has_ord_bad = None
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
            if rel.item_has_limit:
                l_col = "(CASE WHEN %s THEN (CASE WHEN NOT %s THEN %s END) WHEN %s THEN %s END)" % (
                    has_bad, has_ord_bad, bad_l, ovf, ovf_r)
            else:
                l_col = "(CASE WHEN NOT %s AND %s THEN %s END)" % (has_bad, ovf, ovf_r)
            return self._wrap_rel_hold(rel, val, h_col, r_col, e_col, False, limit=l_col)

        # Evaluate arguments for scalar words (plus list-valued `either`, `held when` and reflexive `is`)
        if word not in self.tpl:
            raise NoSQL("the word %r has no SQL yet (step %r of %s)" % (word, s["name"], program))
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
                return self._bind_scalar("NULL", "1", r_col, note.eager, False, limit=note.limit)
            evaled = [cond, self._eval_arg(args[1], slots[1], frames), self._eval_arg(args[2], slots[2], frames)]
        else:
            evaled = [self._eval_arg(a, sl, frames) for a, sl in zip(args, slots)]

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
                l_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s END)" % (cond.held, cond.limit or "NULL", ct, note.limit or "NULL")) if (cond.limit or note.limit) else None
            else:
                h_col = "(CASE WHEN %s THEN 1 END)" % ct
                r_col = "(CASE WHEN %s THEN %s END)" % (ct, note_r)
                e_col = ("(CASE WHEN %s THEN %s END)" % (ct, note.eager or "NULL")) if note.eager else None
                l_col = ("(CASE WHEN %s THEN %s END)" % (ct, note.limit or "NULL")) if note.limit else None
            hold_sc = self._bind_scalar("NULL", h_col, r_col, e_col, False, limit=l_col)
            return v_row.with_hold(hold_sc.held, hold_sc.reason, hold_sc.eager, hold_sc.limit)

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
            cl, vl, nl = cond.limit, v_rel.limit, note.limit
            ct = self._truthy(cond)
            note_r = ("(CASE WHEN %s THEN %s ELSE %s END)" % (nh, nr or "NULL", note.val)) if nh else note.val
            v_h = ("(CASE WHEN %s THEN 1 END)" % vh) if vh else "NULL"
            if ch:
                h_col = "(CASE WHEN %s THEN 1 WHEN %s THEN 1 ELSE %s END)" % (ch, ct, v_h)
                r_col = "(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (ch, cr or "NULL", ct, note_r, vr or "NULL")
                e_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                    ch, ce or "NULL", ct, ne or "NULL", ve or "NULL")) if (ce or ne or ve) else None
                l_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                    ch, cl or "NULL", ct, nl or "NULL", vl or "NULL")) if (cl or nl or vl) else None
            else:
                h_col = "(CASE WHEN %s THEN 1 ELSE %s END)" % (ct, v_h)
                r_col = "(CASE WHEN %s THEN %s ELSE %s END)" % (ct, note_r, vr or "NULL")
                e_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, ne or "NULL", ve or "NULL")) if (ne or ve) else None
                l_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, nl or "NULL", vl or "NULL")) if (nl or vl) else None
            hold_sc = self._bind_scalar("NULL", h_col, r_col, e_col, False, limit=l_col)
            return _TRel(v_rel.kind, v_rel.cte, alias=v_rel.alias, where=v_rel.where, boolean=v_rel.boolean,
                         held=hold_sc.held, reason=hold_sc.reason, eager=hold_sc.eager,
                         limit=hold_sc.limit, item_has_limit=v_rel.item_has_limit)

        if word == "either" and isinstance(evaled[1], _TRel) and isinstance(evaled[2], _TRel):
            cond, t_rel, e_rel = evaled
            boolean = t_rel.boolean if t_rel.boolean == e_rel.boolean else _MIXED_BOOLEAN
            if not isinstance(cond, _TScalar) or t_rel.kind != e_rel.kind:
                raise NoSQL("either branches have incompatible SQL kinds in %s" % program)
            ch, th, eh = cond.held, t_rel.held, e_rel.held
            cr, tr, er = cond.reason, t_rel.reason, e_rel.reason
            ce, te, ee = cond.eager, t_rel.eager, e_rel.eager
            cl, tl, el = cond.limit, t_rel.limit, e_rel.limit
            ct = self._truthy(cond)
            if ch:
                h_col = "(CASE WHEN %s THEN 1 WHEN %s THEN %s ELSE %s END)" % (
                    ch, ct, ("(CASE WHEN %s THEN 1 END)" % th) if th else "NULL",
                    ("(CASE WHEN %s THEN 1 END)" % eh) if eh else "NULL")
                r_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                    ch, cr or "NULL", ct, tr or "NULL", er or "NULL")) if (cr or tr or er) else None
                e_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                    ch, ce or "NULL", ct, te or "NULL", ee or "NULL")) if (ce or te or ee) else None
                l_col = ("(CASE WHEN %s THEN %s WHEN %s THEN %s ELSE %s END)" % (
                    ch, cl or "NULL", ct, tl or "NULL", el or "NULL")) if (cl or tl or el) else None
            else:
                h_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (
                    ct, ("(CASE WHEN %s THEN 1 END)" % th) if th else "NULL",
                    ("(CASE WHEN %s THEN 1 END)" % eh) if eh else "NULL")) if (th or eh) else None
                r_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, tr or "NULL", er or "NULL")) if (tr or er) else None
                e_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, te or "NULL", ee or "NULL")) if (te or ee) else None
                l_col = ("(CASE WHEN %s THEN %s ELSE %s END)" % (ct, tl or "NULL", el or "NULL")) if (tl or el) else None
            hold_sc = self._bind_scalar("NULL", h_col, r_col, e_col, False, limit=l_col) if (h_col or r_col or e_col or l_col) else _TScalar("NULL")
            both_lim = t_rel.item_has_limit or e_rel.item_has_limit
            if t_rel.cte == e_rel.cte and t_rel.where == e_rel.where and t_rel.alias == e_rel.alias:
                return _TRel(t_rel.kind, t_rel.cte, alias=t_rel.alias, where=t_rel.where, boolean=boolean,
                             held=hold_sc.held, reason=hold_sc.reason, eager=hold_sc.eager,
                             limit=hold_sc.limit, item_has_limit=both_lim)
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
            body = ("SELECT %s%s.ord, %s.v, %s.h, %s.r, %s.e, %s.b, %s.l FROM %s AS %s%s WHERE %s "
                    "UNION ALL "
                    "SELECT %s%s.ord, %s.v, %s.h, %s.r, %s.e, %s.b, %s.l FROM %s AS %s%s WHERE %s"
                    % (t_gid, ta, ta, ta, ta, ta, ta, ta, _q(t_rel.cte), ta, t_join, t_cond,
                       e_gid, ea, ea, ea, ea, ea, ea, ea, _q(e_rel.cte), ea, e_join, e_cond))
            return _TRel("scalar", self._add_cte(body), boolean=boolean, held=hold_sc.held,
                         reason=hold_sc.reason, eager=hold_sc.eager, limit=hold_sc.limit, item_has_limit=both_lim)

        if word == "is" and isinstance(evaled[0], _TRel) and isinstance(evaled[1], _TRel):
            a_rel, b_rel = evaled
            if a_rel.cte == b_rel.cte and a_rel.where == b_rel.where and a_rel.alias == b_rel.alias:
                hp = _sql_any_pred([a_rel.held, b_rel.held])
                r_col = _sql_coalesce([a_rel.reason, b_rel.reason])
                e_col = _sql_coalesce([a_rel.eager, b_rel.eager])
                l_col = _sql_strict_limit([a_rel.held, b_rel.held], [a_rel.reason, b_rel.reason], [a_rel.limit, b_rel.limit])
                if hp:
                    got = self._bind_scalar("(CASE WHEN %s THEN NULL ELSE 1 END)" % hp, None, r_col, e_col, True, limit=l_col)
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
        limits = [x.limit for x in evaled]
        flags = [x.boolean for x in evaled]
        choices_raw = (
            dl.ctx_value(_ctx(self.T, args[1][1:], self.scope))
            if (word == "is one of" and len(args) == 2 and dl.arg_kind(args[1]) == "ctx")
            else None
        )
        val, h_col, r_col, e_col, l_col, nmh = _sql_apply_scalar_with_limit(
            word, self.tpl, self.reasons, parts, hpreds, notes, eagers, limits,
            flags[0] if flags else None, self.limit_tpl, flags=flags, choices_raw=choices_raw,
        )
        out = self._bind_scalar(val, h_col, r_col, e_col, nmh, limit=l_col)
        out.boolean = _sql_boolean(self.T, word, parts, flags)
        return out

    def compile_with_fields(self, program):
        sql, kind = self._compile_with_kind(program)
        return sql, list(self.inputs.keys()), kind

    def compile(self, program):
        return self._compile_with_kind(program)[0]

    def _compile_with_kind(self, program):
        _check_sql_program_gate(self.T, program, self.scope, self.data)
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
            ans = "(CASE WHEN %s THEN NULL ELSE %s END)" % (sc.held, sc.val) if sc.held else sc.val
            ans_r = sc.reason if sc.reason is not None else "NULL"
            groups = (
                'SELECT s."derpish gid" AS gid, '
                '(CASE WHEN s."derpish kh" IS NOT NULL THEN NULL ELSE s."derpish kv" END) AS group_key, '
                's."derpish kr" AS group_key_hold_reason, '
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


def _to_table_sql(T, program, scope, table, order_col=None, schema=None, *, data="unstated"):
    return _TableSQL(T, scope, table, order_col=order_col, schema=schema, data=data).compile(program)


def coverage(T, *, data="unstated"):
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
                to_sql(T, n, s, "rows", data=data)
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
    ap.add_argument("--pack", action="append", default=[])
    ap.add_argument("--data", default="unstated")
    a = ap.parse_args(argv)
    T = dl.Language(packs=a.pack)
    if a.lang == "python":
        print(to_python(T, a.program, a.scope))
    elif a.lang == "sql":
        try:
            print(to_sql(T, a.program, a.scope, a.table, order_col=a.order_col, schema=a.schema, data=a.data))
        except NoSQL as e:
            print("no SQL yet: %s" % e)
            return 1
    else:
        for r in coverage(T, data=a.data):
            print(" | ".join(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
