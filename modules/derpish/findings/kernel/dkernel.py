# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""A Derpish Kernel, first fork (Will, 2026-12-18 21:08Z: "see if there's a benefit to writing a sort of Derpish
Kernel that can itself be perhaps denser than it would as Python code and/or gain big speed benefits").

The reference kernel (kernel/derpybase_mini.py) decides every data row's fate in a Python loop: refuse the unit,
hold the row with a code, or admit it to the store step. Here that decision is rows:

  gate.csv       the decision table (11 rows, first match wins), each outcome with its rule and why
  facts.csv      the facts the gate reads per row, and how each is made (parse, join, group, lookup)
  steps.csv      the gate as a Derpish program: 11 fields, 17 conditions, then the chain of either that
                 chain_rows() writes from gate.csv (so the table is the source, the chain is its lowering)

The facts are made set-wise (one SQL statement per batch, parsing once per distinct text), and the gate runs on
any rung the metal ladder offers: the Derpish interpreter (the spec), C, Rust, WebAssembly, ARM and DuckDB.
admit_rows() is the whole admission with the store step kept as the kernel's own _write for keys that already
have a current row, and written in bulk for the rest. diff() checks it against derpybase_mini.admit row by row."""
import ast
import csv
import datetime as dt
import hashlib
import os
from string import Template
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "metal"))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "kernel"))
import derpybase_mini as K  # noqa: E402
import lower  # noqa: E402

dl = lower.dl
SCOPE, PROGRAM = "kernel/gate", "gate"
LANE_LO, LANE_HI = -2**31, 2**31 - 1     # an open start / open end, in day numbers (facts.csv: from, to)


def rows(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def chain_rows(start):
    """gate.csv (ordered, first match wins) as Derpish steps: one either per row, written from the bottom up, so the
    first row is the outermost test (and the last step, since a step may only name steps before it). Returns step
    rows numbered from `start`."""
    g = sorted(rows("gate.csv"), key=lambda r: float(r["order"]))
    out, below = [], None
    for r in reversed(g):
        val = '"%s"' % r["when"]   # the answer names the gate row, so two rows may share an outcome code
        if below is None:   # the last row is the default ('always')
            below = val
            continue
        name = "after %s" % r["when"] if r is not g[0] else "outcome"
        out.append([name, "either", "%s|%s|%s" % (r["when"], val, below)])
        below = name
    return [{"program": PROGRAM, "scope": SCOPE, "step": str(start + i), "name": n, "word": w, "args": a,
             "from": "gate.csv"} for i, (n, w, a) in enumerate(out)]


def language():
    T = dl.Language()
    for r in rows("programs.csv"):
        T.programs[(r["program"], r["scope"])] = r
    hand = [r for r in rows("steps.csv") if r["from"] == "hand"]
    T.steps[(PROGRAM, SCOPE)] = hand + chain_rows(len(hand) + 1)
    return T


# ---------------------------------------------------------------- facts: the load rung (parse, join, group)

def _day(s):
    """A day number for a canonical YYYY-MM-DD calendar date, else None (the kernel's DATE_RE + calendar check)."""
    if s is None or not K.DATE_RE.fullmatch(s) or not K._type_ok("date", s):
        return None
    return (dt.date(int(s[:4]), int(s[5:7]), int(s[8:10])) - lower.EPOCH).days


TERM_SQL = """
WITH t AS (
  SELECT entity AS a, attr, value, approval,
         row_number() OVER (PARTITION BY entity, attr ORDER BY approval = 'approved' DESC, IFNULL(valid_from, '') DESC,
                            stmt_id DESC) AS rk
  FROM current WHERE entity GLOB 'term:*' AND attr IN (%s))
SELECT a, MAX(CASE WHEN attr = 'meaning' THEN value END), MAX(CASE WHEN attr = 'type' THEN value END),
       MAX(CASE WHEN attr = 'allowed' THEN value END), MAX(CASE WHEN attr = 'blank_meaning' THEN value END),
       CASE WHEN SUM(approval <> 'approved') = 0 THEN 'approved' WHEN SUM(approval = 'rejected') > 0 THEN 'rejected'
            ELSE 'proposed' END
FROM t WHERE rk = 1 GROUP BY a""" % ",".join("'%s'" % a for a in K.SEED_TERM_ATTRS)


def terms(conn):
    """{attr: (state, type, allowed set or None, blank ok)}: the dictionary, once per attribute (the kernel's _term,
    set-wise)."""
    out = {}
    for a, meaning, typ, allowed, blank, appr in conn.execute(TERM_SQL):
        a = a[5:]   # strip 'term:' in Python: SQLite's substr stops at a NUL, so two keys could merge (K2, Codex)
        state = "missing" if not meaning or not typ else appr
        out[a] = (state, typ, None if not allowed else {x.strip() for x in allowed.split("|")}, bool(blank))
    return out


def facts(conn, data):
    """The facts facts.csv names, as columns (one list per fact, one entry per data row; data: intake tuples as the
    kernel reads them). Parsing runs once per distinct text; the dictionary once per attribute; versions is a group
    count. Columns, not row dicts: every rung below reads lanes."""
    links = {r["attr"] for r in rows("link-parts.csv")}
    T = terms(conn)
    _rid, _srow, ent, attr, value, _src, _org, vf, vt = (list(c) for c in zip(*data)) if data else ([],) * 9
    groups = {}
    for k, v in zip(zip(ent, attr, vf), zip(value, vt)):
        groups.setdefault(k, set()).add(v)
    days = {d: _day(d) for d in set(vf) | set(vt) if d is not None}
    bad = [int((f is not None and days[f] is None) or (t is not None and days[t] is None)) for f, t in zip(vf, vt)]
    term = {a: T.get(a, ("missing", None, None, False)) for a in set(attr)}
    fits = {(term[a][1], v): int(v is None or v.strip() == "" or (term[a][1] in K.TYPES and K._type_ok(term[a][1], v)))
            for a, v in set(zip(attr, value))}
    dom = {(a, v): int(v is None or v.strip() == "" or term[a][1] != "code" or term[a][2] is None or v in term[a][2])
           for a, v in set(zip(attr, value))}
    return {"bad bound": bad,
            "from": [LANE_LO if f is None or b else days[f] for f, b in zip(vf, bad)],
            "to": [LANE_HI if t is None or b else days[t] for t, b in zip(vt, bad)],
            "link part": [int(a in links and e.startswith("edge:")) for e, a in zip(ent, attr)],
            "term": [term[a][0] for a in attr],
            "known type": [int(term[a][1] in K.TYPES) for a in attr],
            "fits type": [fits[(term[a][1], v)] for a, v in zip(attr, value)],
            "versions": [len(groups[k]) for k in zip(ent, attr, vf)],
            "value": value,
            "blank ok": [int(term[a][3]) for a in attr],
            "in domain": [dom[k] for k in zip(attr, value)]}


def as_rows(cols):
    names = list(cols)
    return [dict(zip(names, r)) for r in zip(*cols.values())]


def lanes(prog, cols):
    """The fact columns as the metal ladder's lanes: an int32 value array and a packed validity plane per input
    (texts become Words codes, distinct values only), in prog.inputs order. Same layout as metal.arrays.
    Read-only against prog.words (C66): unknown non-constant strings never leak into cached _BUILT programs."""
    import numpy as np
    n = len(next(iter(cols.values()))) if cols else 0
    nw = (n + 63) // 64
    keep = []
    known_code = prog.words.code
    sentinel = max(prog.words.high, 2) + 1
    var_eq = _has_var_text_eq(prog)
    for c in prog.inputs:
        col = cols[c]
        ok = np.fromiter((v is not None for v in col), bool, n)
        if any(isinstance(v, str) for v in col):
            if var_eq:
                local = dict(known_code)
                hi, lo = prog.words.high, prog.words.low
                for v in set(col):
                    if v is not None and v not in local:
                        if v.strip():
                            hi += 1
                            local[v] = hi
                        else:
                            lo -= 1
                            local[v] = lo
                code = local
            else:
                code = {v: known_code[v] if v in known_code else (1 if not v.strip() else sentinel)
                        for v in set(col) if v is not None}
            vals = np.fromiter((code.get(v, 0) for v in col), np.int32, n)
        else:
            vals = np.fromiter((0 if v is None else v for v in col), np.int64, n)
            ok &= (vals >= -2**31) & (vals <= 2**31 - 1)
            # missing is stored as 0; a number too big for the lane as 1, so it is held, never missing (PR 538, D07)
            vals = np.where(ok, vals, np.where(vals == 0, 0, 1)).astype(np.int32)
        v = np.zeros(nw * 64, np.int32)
        v[:n] = vals
        b = np.zeros(nw * 64, np.uint8)
        b[:n] = ok
        valid = np.packbits(b.reshape(nw, 64)[:, ::-1], axis=1).view(">u8").astype(np.uint64).ravel() if nw else np.zeros(0, np.uint64)
        keep += [v, valid]
    return keep, n, nw


def interpret(T, fact_rows):
    return [dl.run(T, PROGRAM, SCOPE, {"row": f}) for f in fact_rows]


def program(T):
    return lower.Program(T, PROGRAM, SCOPE, "row")


# ---------------------------------------------------------------- pure-Python row-driven rung (zero external deps)

def _has_var_text_eq(prog):
    """True when any step compares two non-constant lanes or returns an input lane as text."""
    for st in prog.steps:
        if st["word"] == "is":
            L = st["leaves"]
            if L["x1"][0] != "const" and L["x2"][0] != "const":
                return True
    last = [s for s in prog.steps if s["name"] == prog.answer][0]
    return last["kind"] == "col" and prog.static_unit(prog.answer, prog.kinds) is None


def _prog_id(T):
    """Content fingerprint of the active gate program so changing gate.csv or steps.csv invalidates stale receipts."""
    steps = T.steps[(PROGRAM, SCOPE)]
    raw = "\n".join("%s|%s|%s|%s" % (s["step"], s["name"], s["word"], s["args"]) for s in steps)
    return "%s:%s" % (PROGRAM, hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8])


def _civil_ym(z):
    z = z + 719468
    era = (z if z >= 0 else z - 146096) // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    m = mp + 3 if mp < 10 else mp - 9
    return (yoe + era * 400 + (1 if m <= 2 else 0)) * 12 + m - 1


def _py_templates():
    return {r["primitive"]: r["template"] for r in rows("py_templates.csv")}


def _py_expr(node, L, prog, var_map, tmpl):
    if isinstance(node, ast.Name):
        name = node.id
        if name == "all":
            return "True"
        x = L.get(name)
        if name[0] == "x":
            if x[0] == "const":
                return repr(x[1])
            if x[0] == "input":
                return "x_%d" % prog.inputs.index(x[1])
            if x[0] == "lane":
                return "%s_v" % var_map[x[1]]
            if x[0] == "list":
                return repr(tuple(x[1]))
            raise ValueError(x)
        if x is None:
            return "False"
        if x[0] == "tree":
            return _py_expr(x[1], x[2], prog, var_map, tmpl)
        return {"all": lambda: "True",
                "valid": lambda: "k_%d" % prog.inputs.index(x[1]),
                "missing": lambda: "m_%d" % prog.inputs.index(x[1]),
                "known": lambda: "%s_k" % var_map[x[1]],
                "yes": lambda: "%s_y" % var_map[x[1]],
                "const": lambda: "True" if x[1] else "False"}[x[0]]()
    if isinstance(node, ast.Constant):
        return repr(node.value)
    if isinstance(node, ast.UnaryOp):
        return "(not %s)" % _py_expr(node.operand, L, prog, var_map, tmpl)
    if isinstance(node, ast.BinOp):
        op = "and" if isinstance(node.op, ast.BitAnd) else "or"
        return "(%s %s %s)" % (_py_expr(node.left, L, prog, var_map, tmpl), op, _py_expr(node.right, L, prog, var_map, tmpl))
    if isinstance(node, ast.Call):
        f = node.func.id
        if f not in tmpl:
            raise NotImplementedError("no py_templates.csv row for primitive %r" % f)
        a = [_py_expr(x, L, prog, var_map, tmpl) for x in node.args]
        return Template(tmpl[f]).substitute({k: v for k, v in zip("abc", a)})
    raise ValueError(node)


_PY_BUILT = {}


def build_py(T):
    """Compile the gate's lowered rows (steps.csv + gate.csv + py_templates.csv) to a zero-dependency Python runner."""
    pid = _prog_id(T)
    if pid in _PY_BUILT:
        return _PY_BUILT[pid]
    prog = program(T)
    tmpl = _py_templates()
    var_map = {s["name"]: "s%d" % i for i, s in enumerate(prog.steps)}
    var_eq = _has_var_text_eq(prog)
    sentinel = max(prog.words.high, 2) + 1
    lines = ["def run_py(cols, text_map, known_words, n):"]
    for j, col in enumerate(prog.inputs):
        lines.append("    raw_%d = cols[%r]" % (j, col))
    lines.append("    out = [None] * n")
    lines.append("    _tm = text_map")
    if var_eq:
        lines.append("    _local = dict(known_words); _hi = %d; _lo = %d" % (prog.words.high, prog.words.low))
        lines.append("    _ltext = dict(text_map)")
    else:
        lines.append("    _km = known_words.get")
    lines.append("    for i in range(n):")
    for j in range(len(prog.inputs)):
        lines.append("        v = raw_%d[i]" % j)
        lines.append("        if v is None:")
        lines.append("            x_%d, k_%d, m_%d = 0, False, True" % (j, j, j))
        lines.append("        elif type(v) is str:")
        if var_eq:
            lines.append("            c = _local.get(v)")
            lines.append("            if c is None:")
            lines.append("                if v.strip(): _hi += 1; c = _hi")
            lines.append("                else: _lo -= 1; c = _lo")
            lines.append("                _local[v] = c; _ltext[c] = v")
            lines.append("            x_%d, k_%d, m_%d = c, True, False" % (j, j, j))
        else:
            lines.append("            c = _km(v)")
            lines.append("            x_%d = c if c is not None else (1 if not v.strip() else %d)" % (j, sentinel))
            lines.append("            k_%d, m_%d = True, False" % (j, j))
        lines.append("        elif type(v) is int:")
        lines.append("            if -2147483648 <= v <= 2147483647:")
        lines.append("                x_%d, k_%d, m_%d = v, True, False" % (j, j, j))
        lines.append("            else:")
        lines.append("                x_%d, k_%d, m_%d = 1, False, False" % (j, j, j))
        lines.append("        elif isinstance(v, _date):")
        lines.append("            x_%d, k_%d, m_%d = (v - _EPOCH).days, True, False" % (j, j, j))
        lines.append("        else:")
        lines.append("            x_%d, k_%d, m_%d = 0, False, False" % (j, j, j))
    for i, st in enumerate(prog.steps):
        v = "s%d" % i
        if st["word"] == "field":
            j = prog.inputs.index(st["col"])
            lines.append("        %s_k = k_%d; %s_v = x_%d" % (v, j, v, j))
            continue
        L = st["leaves"]
        lines.append("        %s_k = %s" % (v, _py_expr(st["known"], L, prog, var_map, tmpl)))
        if st["kind"] == "bits":
            lines.append("        %s_y = %s" % (v, _py_expr(st["yes"], L, prog, var_map, tmpl)))
        else:
            lines.append("        %s_v = %s" % (v, _py_expr(st["value"], L, prog, var_map, tmpl)))
    av = var_map[prog.answer]
    last = [s for s in prog.steps if s["name"] == prog.answer][0]
    tdict = "_ltext" if var_eq else "_tm"
    if last["kind"] == "bits":
        lines.append("        out[i] = bool(%s_y) if %s_k else 'held'" % (av, av))
    else:
        unit = prog.static_unit(prog.answer, prog.kinds)
        if unit == "text":
            lines.append("        out[i] = %s[%s_v] if %s_k else 'held'" % (tdict, av, av))
        else:
            lines.append("        out[i] = _read_back(%r, %s_v) if %s_k else 'held'" % (unit or "number", av, av))
    lines.append("    return out")
    ns = {"_civil_ym": _civil_ym, "_date": dt.date, "_EPOCH": lower.EPOCH, "_read_back": lower.read_back}
    exec(compile("\n".join(lines), "<derpish-py-%s>" % pid, "exec"), ns)
    _PY_BUILT[pid] = (ns["run_py"], prog)
    return _PY_BUILT[pid]


# ---------------------------------------------------------------- the gate on a rung

def decide(T, cols, rung="interpret", built=None):
    """Each row's outcome code, on one rung: 'interpret' (the Derpish interpreter, the spec), 'py' (pure-Python
    compiled from rows, zero external tools), 'c' (clang, the metal ladder's C back end), 'duckdb' (one SQL
    statement), or 'auto' (on-the-fly chooser). Every rung reads the same fact columns."""
    n = len(next(iter(cols.values()))) if cols else 0
    if n == 0:
        return []
    if rung == "interpret":
        return interpret(T, as_rows(cols))
    if rung == "py":
        fn, prog = built if built and len(built) == 2 else build_py(T)
        return fn(cols, prog.words.text, prog.words.code, n)
    if rung == "auto":
        return choose(T, cols)[0]
    import ctypes
    import numpy as np
    fn, prog, _d = built or (build_c(T) if rung == "c" else (None, program(T), None))
    kind = [s for s in prog.steps if s["name"] == prog.answer][0]["kind"]
    keep, n, nw = lanes(prog, cols)
    if rung == "c":
        yes, known, val = np.zeros(nw, np.uint64), np.zeros(nw, np.uint64), np.zeros(nw * 64, np.int32)
        fn(*[a.ctypes.data_as(ctypes.c_void_p) for a in keep], ctypes.c_long(n),
           *[a.ctypes.data_as(ctypes.c_void_p) for a in (yes, known, val)])
        ks = np.unpackbits(known.astype(">u8").view(np.uint8)).reshape(nw, 64)[:, ::-1].ravel()[:n]
        text = prog.words.text
        return [text[v] if k else "held" for v, k in zip(val[:n].tolist(), ks.tolist())]
    if rung == "duckdb":
        import duckdb
        import to_sql
        con = duckdb.connect()
        con.register("t0", prog.frame(as_rows(cols)))   # cN values and mN 'plainly missing' planes (PR 538, D07)
        con.execute("CREATE TABLE t AS SELECT row_number() OVER () - 1 AS rid, * FROM t0")
        res = con.execute(to_sql.duckdb_sql(prog, keep="rid") + " ORDER BY rid").fetchall()
        return [prog.decode(kind, bool(y), bool(k), int(v or 0)) for _rid, k, y, v in res]
    raise ValueError(rung)


_BUILT = {}   # C builds in this process, by the sha-256 of their source: a program is compiled once


def _c_cache(T):
    """Where the compiled gate for this program on this machine lives between processes: ~/.cache/derpish/built
    (DERPISH_BUILT to move it). The key is the C source plus the machine, since -march=native ties it to the CPU."""
    import hashlib
    import metal
    sys.path.insert(0, os.path.join(HERE, "..", "choose"))
    import choose as C
    prog = program(T)
    src = metal.to_c.CWriter(prog, "derpish").source()
    key = hashlib.sha256((src + C.machine()).encode()).hexdigest()[:16]
    d = os.environ.get("DERPISH_BUILT") or os.path.expanduser("~/.cache/derpish/built")
    return prog, src, key, os.path.join(d, "gate-%s.so" % key)


def build_c(T):
    """The gate compiled by the metal ladder's C back end (clang -O3 -march=native). Returns (function, program, dir).
    Built once per program and machine: later processes load the kept library instead of compiling again."""
    import ctypes
    import shutil
    import metal
    prog, src, key, so = _c_cache(T)
    if key not in _BUILT:
        if not os.path.exists(so):
            lib, d = metal.build(src, "gate")
            os.makedirs(os.path.dirname(so), exist_ok=True)
            shutil.copy(os.path.join(d, "gate.so"), so + ".tmp")
            os.replace(so + ".tmp", so)
        _BUILT[key] = (ctypes.CDLL(so).derpish, prog, os.path.dirname(so))
    return _BUILT[key]


_CHOOSERS = {}


def chooser(T, receipts=None, rules_file="rules.csv"):
    """The rung chooser for the gate (findings/choose: rungs.csv + rules.csv), one per program version and receipts."""
    pid = _prog_id(T)
    key = (pid, receipts, rules_file)
    if key not in _CHOOSERS:
        sys.path.insert(0, os.path.join(HERE, "..", "choose"))
        import choose as C
        lower_ok = {}

        def can_lower(rung):
            if rung == "interpret":
                return True
            if rung not in lower_ok:
                try:
                    program(T)
                    lower_ok[rung] = True
                except NotImplementedError as e:
                    lower_ok[rung] = str(e)
            return lower_ok[rung]

        _CHOOSERS[key] = C.Chooser({"interpret": lambda cols: interpret(T, as_rows(cols)),
                                    "py": lambda cols: decide(T, cols, "py", build_py(T)),
                                    "c": lambda cols: decide(T, cols, "c", build_c(T)),
                                    "duckdb": lambda cols: decide(T, cols, "duckdb")},
                                   can_lower, receipts, rules_file=rules_file)
        if pid in _PY_BUILT:
            _CHOOSERS[key].built.add("py")
        try:
            if os.path.exists(_c_cache(T)[3]):
                _CHOOSERS[key].built.add("c")   # kept from an earlier process: no build to pay
        except ImportError:
            pass   # machine without metal/numpy: py rung still runs cleanly
    return _CHOOSERS[key]


def choose(T, cols, receipts=None, rules_file="rules.csv"):
    """The gate on the rung the chooser picks for this many rows on this machine: (answers, rung, reasons)."""
    return chooser(T, receipts, rules_file=rules_file).run(_prog_id(T), cols, lambda c: interpret(T, as_rows(c)))


# ---------------------------------------------------------------- admission: the kernel's unit, gate from rows

def _say(g, r, f, extra):
    _rid, srow, ent, attr, value, source, origin, vf, vt = r
    bad = [d for d in (vf, vt) if d is not None and _day(d) is None]
    return g["says"].format(srow=srow, entity=ent, attr=attr, value=value, value_r=repr(value), source=source,
                            vf=vf, vt=vt, bad_r=repr(bad[0]) if bad else "", state=extra.get("state"),
                            type=extra.get("type"))


def admit(conn, batch_id, learned_at, rung="interpret", T=None, built=None,
          policy=None, run_id=None, finalize=None, engine_holds=()):
    """derpybase_mini.admit for a batch of data rows, with the gate decided by the Derpish rows on `rung`. A batch
    with dictionary rows, or a non-default policy/finalize/engine_holds, goes to the kernel itself (this fork lowers
    the data gate only). Same unit, same receipts, same refusals, holds, outcomes and store rows as the kernel."""
    if policy is not None and policy != K.DEFAULT_POLICY or finalize is not None or engine_holds:
        return K.admit(conn, batch_id, learned_at, policy=policy, run_id=run_id, finalize=finalize, engine_holds=engine_holds)
    policy = K.DEFAULT_POLICY
    T = T or language()
    run_id = run_id or ("run:" + batch_id)
    gate = {g["when"]: g for g in rows("gate.csv")}
    # One write lock from the first read to the commit (K2, Codex: intake read before the lock let a row staged in
    # between escape the conflict count). Inside a caller's transaction the caller holds it; K.admit nests the same way.
    with K._writer(conn):
        data = conn.execute("SELECT row_id, source_row, entity, attr, value, source, origin, valid_from, valid_to FROM intake"
                            " WHERE batch_id = ? ORDER BY row_id", (batch_id,)).fetchall()
        if not data or any(r[2].startswith("term:") and r[3] in K.SEED_TERM_ATTRS for r in data) or \
                conn.execute("SELECT 1 FROM admitted_batches WHERE batch_id = ?", (batch_id,)).fetchone() or \
                K._time_problem(conn, learned_at):
            return K.admit(conn, batch_id, learned_at, policy=policy, run_id=run_id)   # paths this fork doesn't lower
        ihash = K._input_hash(data, policy)
        data = sorted(data, key=K._authority(policy))
        F = facts(conn, data)
        out = decide(T, F, rung, built)
        tinfo = terms(conn)
        steps = [("read intake", "intake[%s]" % batch_id, "", "batch is not empty", "pass", "%d rows" % len(data)),
                 ("admit dictionary rows", "intake term:*", "store term:*", "seed attributes; supported types; one meaning per key (C8)",
                  "pass", "")]
        refusals, seen_bad = [], set()
        for r, o in zip(data, out):
            if o == "held" or o not in gate:
                raise RuntimeError("the gate held or lost row %s: %r" % (r[1], o))
            if gate[o]["kind"] != "refuse":
                continue
            if gate[o]["outcome"] == "REFUSE-INTERVAL":
                if r[1] in seen_bad:
                    continue
                seen_bad.add(r[1])
            st = tinfo.get(r[3], ("missing", None, None, False))
            refusals.append(_say(gate[o], r, None, {"state": st[0], "type": st[1]}))
        if refusals:
            steps.append(("gate data rows", "intake data", "store, holds", "complete approved term; type; domain; conflicts held",
                          "fail", "; ".join(refusals)))
            steps.append(("refuse admission unit", "", "", "nothing from the unit remains", "pass",
                          "rolled back: %s" % str(K.Refusal(refusals))[:200]))
            K._receipts(conn, run_id, steps)
            raise K.Refusal(refusals)
        conn.execute("SAVEPOINT unit")
        try:
            admitted = held = 0
            hold_rows, fresh, slow = [], [], []
            n_admit = {}
            for r, o in zip(data, out):
                if gate[o]["kind"] == "admit":
                    n_admit[(r[2], r[3], r[7] or "")] = n_admit.get((r[2], r[3], r[7] or ""), 0) + 1
            cur = {(e, a, vf) for e, a, vf in conn.execute("SELECT entity, attr, IFNULL(valid_from, '') FROM current")}
            # the store form is the gate row's own: 'as given' or 'nothing' (a declared blank), per gate.csv
            stores = {r[0]: gate[o]["stores"] for r, o in zip(data, out)}
            norm = lambda r: None if stores[r[0]] == "nothing" else r[4]
            for r, o in zip(data, out):
                if gate[o]["kind"] == "hold":
                    hold_rows.append((r, o))
                elif gate[o]["kind"] == "admit":
                    key = (r[2], r[3], r[7] or "")
                    (slow if key in cur or n_admit[key] > 1 else fresh).append(r)
            base = conn.execute("SELECT IFNULL(MAX(hold_id), 0) FROM holds").fetchone()[0]
            conn.executemany("INSERT INTO holds (hold_id, batch_id, source_row, entity, attr, value, source, origin, valid_from,"
                             " valid_to, code, reason, held_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                             [(base + i + 1, batch_id, r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], gate[o]["outcome"],
                               _say(gate[o], r, None, {}), learned_at) for i, (r, o) in enumerate(hold_rows)])
            conn.executemany("INSERT INTO outcomes VALUES (?,?,?,?,?,?,?,?,?)",
                             [(batch_id, r[1], r[2], r[3], "held", base + i + 1, r[4], r[5], r[6]) for i, (r, o) in enumerate(hold_rows)])
            held = len(hold_rows)
            auto = policy["auto_approve"]
            # fresh keys in bulk, inside SQLite: a list of row ids, then one INSERT ... SELECT per table
            base = conn.execute("SELECT IFNULL(MAX(stmt_id), 0) FROM store").fetchone()[0]
            conn.execute("CREATE TEMP TABLE IF NOT EXISTS dk_fresh (row_id INTEGER PRIMARY KEY, k INTEGER, raw INTEGER)")
            conn.execute("DELETE FROM dk_fresh")
            conn.executemany("INSERT INTO dk_fresh VALUES (?,?,?)", [(r[0], i + 1, norm(r) is not None) for i, r in enumerate(fresh)])
            v = "CASE WHEN f.raw THEN i.value END"   # Python's own blank test (str.strip), so SQL never decides it
            conn.execute("INSERT INTO store (stmt_id, entity, attr, value, source, origin, approval, approved_by, valid_from,"
                         " valid_to, learned_at, came_from, admitted_in) SELECT ? + f.k, i.entity, i.attr, %s, i.source, i.origin,"
                         " CASE WHEN i.origin IN (%s) THEN 'approved' ELSE 'proposed' END,"
                         " CASE WHEN i.origin IN (%s) THEN ? END, i.valid_from, i.valid_to, ?, ?, ?"
                         " FROM dk_fresh f JOIN intake i USING (row_id) ORDER BY f.k"
                         % (v, ",".join("?" * len(auto)), ",".join("?" * len(auto))),
                         (base, *auto, *auto, policy["name"], learned_at, run_id, batch_id))
            conn.execute("INSERT INTO outcomes SELECT ?, i.source_row, i.entity, i.attr, 'admitted', ? + f.k, %s, i.source,"
                         " i.origin FROM dk_fresh f JOIN intake i USING (row_id) ORDER BY f.k" % v, (batch_id, base))
            admitted = len(fresh)
            for r in slow:   # keys with a current row, or several rows in this unit: the kernel's own store step (C6)
                admitted += K._write(conn, batch_id, r[1], r[2], r[3], norm(r), r[5], r[6], policy, r[7], r[8], learned_at, run_id)
            steps.append(("gate data rows", "intake data", "store, holds", "complete approved term; type; domain; conflicts held",
                          "pass", ""))
            conn.execute("INSERT INTO admitted_batches VALUES (?,?,?,?,?)", (batch_id, run_id, learned_at, ihash, policy["name"]))
            K._receipts(conn, run_id, steps + [("commit admission unit", "", "store", "all or nothing", "pass",
                                                 "%d admitted, %d held" % (admitted, held))])
            conn.execute("RELEASE unit")
        except Exception as e:
            conn.execute("ROLLBACK TO unit")
            conn.execute("RELEASE unit")
            steps.append(("refuse admission unit", "", "", "nothing from the unit remains", "pass",
                          "rolled back: %s" % str(e)[:200]))
            K._receipts(conn, run_id, steps)   # the refusal receipt survives rollback, matching derpybase_mini._admit
            raise
    return {"run_id": run_id, "admitted": admitted, "held": held, "fast": len(fresh), "kernel store step": len(slow)}
