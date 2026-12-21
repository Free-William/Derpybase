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

SQL covers programs that read one row and give one value from it, using only words that have an SQL template;
anything else says why it has no SQL yet.

  python compile.py python PROGRAM --scope S          the program as a Python module
  python compile.py sql PROGRAM --scope S --table T   the program as one SELECT over a table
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
HELPERS = [dl.read_date, dl.read_cents, dl.days_from, dl._day, dl.month_of, dl.week_of, dl.quarter_of, dl.year_of, dl.day_of_month, dl.share_out, dl.divided_by, dl.Held, dl.held_last, dl.day_before, dl.days_after, dl._ends, dl.smallest_of, dl.largest_of, dl.first_n_of, dl.last_n_of, dl.rounded_to, dl.next_after, dl.every_nth, dl.as_it_was_at, dl.up_to_n_tries, dl._held3, dl.then_, dl.came_in_time, dl.rounded_dir, dl.pair_up, dl.multiple, dl.who_can, dl.local_time, dl.every_day_at, dl.day_each_month, dl.is_allowed, dl.median_of, dl.match_by, dl.match_all_by, dl.compare, dl.split_at, dl.set_aside, dl.first_where,
           dl._both, dl._any_of, dl._held2, dl.whole_field]


def _groups_by(xs, key):
    out = {}
    for x in xs:
        out.setdefault(key(x), []).append(x)
    return {k: out[k] for k in held_last(out)}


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
    return ns["answer"]


# ---------------------------------------------------------------------------------------------------- SQL
class _Computed(str):
    """A SQL step reference. Its NULL can mean a rejected computation, unlike a raw input."""


def to_sql(T, program, scope, table):
    """One SELECT that works out `program` for every row of `table`, or NoSQL saying why not."""
    p = T.program(program, scope)
    takes = p["takes"].split("|")
    if len(takes) != 1 or "|" in p["gives"]:
        raise NoSQL("%s takes %d things and gives %s; SQL here reads one row and gives one value" % (program, len(takes), p["gives"]))
    layers = _Layers()
    expr, reason = _sql_value(T, templates(T, "sql"), templates(T, "sql reason"),
                              program, scope, p["gives"], takes[0], layers)
    source = _q(table) + " AS src"
    # USING requires declared columns, unlike src.oid and its synonyms. Keep the
    # check in an empty subquery so ORDER BY rowid sees only the source table.
    aliases = sorted({name.lower() for name in layers.inputs} & {"oid", "rowid", "_rowid_"})
    if aliases:
        check = ", ".join("NULL AS " + name for name in aliases)
        source += " WHERE NOT EXISTS (SELECT 1 FROM %s JOIN (SELECT %s) USING (%s) WHERE 0)" % (
            _q(table), check, ", ".join(aliases))
    if not layers and layers.inputs:
        # A direct field read has no intermediate SELECT to bind an input alias.
        expr, reason = _sql_value(T, templates(T, "sql"), templates(T, "sql reason"),
                                  program, scope, p["gives"], takes[0])
    # A consumer such as NOT can turn a rejected date into a real answer.
    if reason:
        expr = "(CASE WHEN %s IS NULL THEN %s END)" % (reason, expr)
    columns = expr + " AS answer"
    if reason:
        columns += ", " + reason + " AS hold_reason"
    # Each worked-out step is a column of its own layer, read by name from the layers above it, so a template that
    # repeats its inputs (the overflow guards) repeats a column name, not the whole expression under it. Inlining
    # grew the SQL about 6x per doubling of a program (B35 BP1: 871 bytes to 2.5 MB at k=16).
    if not layers:
        return "SELECT %s FROM %s" % (columns, source)
    # MATERIALIZED keeps SQLite from folding the layers back into one expression, which would work each step out
    # again wherever it is read (the same exponential cost, moved from the text to the run).
    # SQLite silently renames duplicate output columns. Project only the inputs we read,
    # under private aliases, so even a source field called "derpish v0" cannot shadow a step.
    inputs = ["src.rowid AS rowid"] + [
        "src.%s AS %s" % (_q(name), _q(alias)) for name, alias in layers.inputs.items()]
    prefix = "derpish l" if not table.lower().startswith("derpish l") else "_derpish l"
    def layer(i):
        return _q(prefix + str(i))

    ctes = ['%s AS MATERIALIZED (SELECT %s FROM %s)' % (layer(0), ", ".join(inputs), source)]
    for i, (value, why) in enumerate(layers):
        extra = ", %s AS %s" % (why, _q(_STEP % ("r", i))) if why else ""
        ctes.append('%s AS MATERIALIZED (SELECT src.*, %s AS %s%s FROM %s AS src)'
                    % (layer(i + 1), value, _q(_STEP % ("v", i)), extra, layer(i)))
    return 'WITH %s SELECT %s FROM %s AS src' % (", ".join(ctes), columns, layer(len(layers)))


_STEP = "derpish %s%d"


class _Layers(list):
    """The steps worked out so far, each once: a step read twice is the same column (memo by program and name)."""
    def __init__(self):
        super().__init__()
        self.memo = {}
        self.inputs = {}


def _layer(layers, value, reason):
    """Put a worked-out step in its own layer and hand back the names that read it."""
    if layers is None or value.startswith("src.") and reason is None:
        return value, reason
    i = len(layers)
    layers.append((value, reason))
    return _Computed("src." + _q(_STEP % ("v", i))), ("src." + _q(_STEP % ("r", i)) if reason else None)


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


def _sql_value(T, tpl, reasons, program, scope, name, source_column, layers=None):
    # Scalar calls rename their parameter locally but still read the outer SELECT column.
    p = T.program(program, scope)
    steps = {s["name"]: s for s in T.steps.get((p["program"], p["scope"]), [])}
    if name == p["takes"]:
        return _column(source_column, layers), None
    s = steps.get(name)
    if s is None:
        raise NoSQL("%s needs %r from the program that calls it" % (program, name))
    key = (program, scope, name, source_column)
    if layers is not None and key in layers.memo:
        return layers.memo[key]
    got = _sql_step(T, tpl, reasons, program, scope, p, s, source_column, layers)
    if layers is not None:
        layers.memo[key] = got
    return got


def _sql_step(T, tpl, reasons, program, scope, p, s, source_column, layers):
    slots, _ = T.slots(s["word"], scope)
    args = s["args"].split("|") if s["args"] else []
    if T.word(s["word"], scope)[0] == "program":
        q = T.program(s["word"], scope)
        if args != [p["takes"]]:
            raise NoSQL("%s hands %s something other than its row" % (program, s["word"]))
        return _sql_value(T, tpl, reasons, s["word"], scope, q["gives"], source_column, layers)
    if s["word"] not in tpl:
        raise NoSQL("the word %r has no SQL yet (step %r of %s)" % (s["word"], s["name"], program))
    if tpl[s["word"]] in ("@column", "@whole column"):
        if args[0] != p["takes"] or dl.arg_kind(args[1]) not in ("text", "ctx"):
            raise NoSQL("%s takes a field of something other than its row" % program)
        col = args[1][1:-1] if dl.arg_kind(args[1]) == "text" else str(dl.ctx_value(_ctx(T, args[1][1:], scope)))
        if tpl[s["word"]] == "@column":
            return _column(col, layers), None
        # B35 input gate: only a stored whole number passes; SQL sees what the table stored (an INTEGER column has
        # already turned '01' into 1), so keep typed inputs in an untyped or STRICT ANY table.
        c = _column(col, layers)
        within = "typeof(%s) = 'integer'" % c
        # whole_field requires abs(v) < 2**63. SQLite abs(INT64_MIN) overflows.
        within = f"({within} AND {c} > -9223372036854775808)"
        # quote() drops everything after a text NUL, making distinct rejects look identical.
        shown = (f"(CASE WHEN typeof({c}) = 'text' AND instr({c}, char(0)) > 0 "
                 f"THEN 'text hex ' || hex({c}) ELSE quote({c}) END)")
        reason = ("(CASE WHEN %s IS NULL THEN %s WHEN NOT %s THEN %s || %s || ' is not a whole number' END)"
                  % (c, _sql_lit("%s is blank" % col), within, _sql_lit(col + " "), shown))
        return _layer(layers, "(CASE WHEN %s THEN %s END)" % (within, c), reason)
    parts, notes = [], []
    for a, sl in zip(args, slots):
        note = None
        k = dl.arg_kind(a)
        if sl == "program":
            raise NoSQL("%s hands a program to %r; SQL here has no lists" % (program, s["word"]))
        if k == "ctx":
            parts.append(_sql_lit(dl.ctx_value(_ctx(T, a[1:], scope))))
        elif k == "text":
            parts.append(_sql_lit(a[1:-1]))
        elif k == "number":
            parts.append(number(a))
        else:
            value, note = _sql_value(T, tpl, reasons, program, scope, a, source_column, layers)
            parts.append(value)
        notes.append(note)
    word = s["word"]
    value = fill(tpl[word], parts)
    if word == "is":
        # IS compares plain missing fields. Keep a computed NULL (e.g. overflow)
        # undecided even when both sides failed and neither has a reason column.
        guards = [part + " IS NOT NULL" for part in parts if isinstance(part, _Computed)]
        if guards:
            value = "(CASE WHEN %s THEN %s END)" % (" AND ".join(guards), value)
    # Mirror lazy evaluation. A rejected date in an unused branch never ran.
    if word == "either" and any(notes[1:]):
        notes = [notes[0], fill(tpl[word], [parts[0], notes[1] or "NULL", notes[2] or "NULL"])]
    causes = [note for note in notes if note]
    if word in reasons:
        # The last slot is the computed value. Reuse its calendar check.
        causes.append(fill(reasons[word], parts + [value]))
    if not causes:
        return _layer(layers, value, None)
    reason = causes[0] if len(causes) == 1 else "COALESCE(%s)" % ", ".join(causes)
    return _layer(layers, value, reason)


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
    a = ap.parse_args(argv)
    T = dl.Language()
    if a.lang == "python":
        print(to_python(T, a.program, a.scope))
    elif a.lang == "sql":
        try:
            print(to_sql(T, a.program, a.scope, a.table))
        except NoSQL as e:
            print("no SQL yet: %s" % e)
            return 1
    else:
        for r in coverage(T):
            print(" | ".join(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
