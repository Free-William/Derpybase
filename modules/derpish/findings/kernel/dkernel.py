# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""A Derpish Kernel, first fork (Will, 2026-12-18 21:08Z: "see if there's a benefit to writing a sort of Derpish
Kernel that can itself be perhaps denser than it would as Python code and/or gain big speed benefits").

The reference kernel (kernel/derpybase_mini.py) decides every data row's fate in a Python loop: refuse the unit,
hold the row with a code, or admit it to the store step. Here that decision is rows:

  gate.csv       the decision table (11 rows, first match wins), each outcome with its rule and why
  facts.csv      the facts the gate reads per row, and how each is made (parse, join, group, lookup)
  steps.csv      the gate as a Derpish program: 12 fields, 24 conditions, then the chain of either that
                 chain_rows() writes from gate.csv (so the table is the source, the chain is its lowering)

The facts are made set-wise (one SQL statement per batch, parsing once per distinct text), and the gate runs on
any rung the metal ladder offers: the Derpish interpreter (the spec), C, Rust, WebAssembly, ARM and DuckDB.
admit_rows() is the whole admission with the store step kept as the kernel's own _write for keys that already
have a current row, and written in bulk for the rest. diff() checks it against derpybase_mini.admit row by row."""
import csv
import datetime as dt
import os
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


def term_facts(conn, attr, day):
    """(state, type, allowed set or None, blank ok) for one attribute on one day: the kernel's own _term, so the
    dictionary has one rule, kept as rows (kernel/rows/term-attrs.csv). A term is approved once its meaning and type
    are; a proposed domain or blank meaning counts for nothing; only term rows in force on `day` count (cold read
    2026-12-25, breaks 1 and 8). Called once per distinct (attribute, day), not per row."""
    t = K._term(conn, attr, on=day)
    if t is None or not t["meaning"] or not t["type"]:
        return ("missing", t and t["type"], None, False)
    allowed = t["allowed"]
    return (t["approval"], t["type"], None if not allowed else {x.strip() for x in allowed.split("|")},
            bool(t["blank_meaning"]))


def facts(conn, data, learned_at=None):
    """The facts facts.csv names, as columns (one list per fact, one entry per data row; data: intake tuples as the
    kernel reads them). Parsing runs once per distinct text; the dictionary once per (attribute, day); versions is a
    group count, overlaps the kernel's interval sweep. Columns, not row dicts: every rung below reads lanes.
    learned_at: the unit's recorded time, independent of the valid interval."""
    links = {r["attr"] for r in rows("link-parts.csv")}
    _rid, _srow, ent, attr, value, _src, _org, vf, vt = (list(c) for c in zip(*data)) if data else ([],) * 9
    day = [f or K.FIRST_DAY for f in vf]
    tk = list(zip(attr, day))
    T = {k: term_facts(conn, *k) for k in set(tk)}
    over = {k[:3] for k in K._overlaps(data)}   # the kernel keys overlaps by retry sequence too; outside a retry it is 0
    groups = {}
    for k, v in zip(zip(ent, attr, vf), zip(value, vt)):
        groups.setdefault(k, set()).add(v)
    days = {d: _day(d) for d in set(vf) | set(vt) if d is not None}
    bad = [int((f is not None and days[f] is None) or (t is not None and days[t] is None)) for f, t in zip(vf, vt)]
    fits = {(T[k][1], v): int(v is None or v.strip() == "" or (T[k][1] in K.TYPES and K._type_ok(T[k][1], v)))
            for k, v in set(zip(tk, value))}
    dom = {(k, v): int(v is None or v.strip() == "" or T[k][1] != "code" or T[k][2] is None or v in T[k][2])
           for k, v in set(zip(tk, value))}
    return {"bad bound": bad,
            "from": [LANE_LO if f is None or b else days[f] for f, b in zip(vf, bad)],
            "to": [LANE_HI if t is None or b else days[t] for t, b in zip(vt, bad)],
            "link part": [int(a in links and e.startswith("edge:")) for e, a in zip(ent, attr)],
            "term": [T[k][0] for k in tk],
            "known type": [int(T[k][1] in K.TYPES) for k in tk],
            "fits type": [fits[(T[k][1], v)] for k, v in zip(tk, value)],
            "versions": [len(groups[k]) for k in zip(ent, attr, vf)],
            "overlaps": [int(k in over) for k in zip(ent, attr, vf)],
            "value": value,
            "blank ok": [int(T[k][3]) for k in tk],
            "in domain": [dom[k] for k in zip(tk, value)]}


# ---------------------------------------------------------------- fact guarantees: declared in facts.csv (std-R10)

_CONSTS = {"LANE_LO": LANE_LO, "LANE_HI": LANE_HI}


def _parse_atom(text):
    t = text.strip()
    if t in _CONSTS:
        return _CONSTS[t]
    if t.lstrip("-").isdigit():
        return int(t)
    return t


def _is_int(v):
    return type(v) is int


def _is_blank(v):
    return v is None or (isinstance(v, str) and v.strip() == "")


def _parse_cond(text, known_facts):
    text = text.strip()
    for suffix, want_blank in ((" is blank", True), (" is nonblank", False)):
        if text.endswith(suffix):
            col = text[:-len(suffix)].strip()
            if col not in known_facts:
                raise ValueError("unknown fact %r in condition %r" % (col, text))
            return ("blank", col, want_blank)
    for op in ("!=", "="):
        if op in text:
            col, val = text.split(op, 1)
            col = col.strip()
            if col not in known_facts:
                raise ValueError("unknown fact %r in condition %r" % (col, text))
            return (op, col, _parse_atom(val))
    raise ValueError("unsupported guarantee condition: %r" % (text,))


def parse_guarantees(fact_rows=None):
    """Parse the `guarantees` column of every row in facts.csv. Fails closed if any fact lacks a guarantee or uses
    unknown syntax or references an undeclared fact column."""
    fact_rows = rows("facts.csv") if fact_rows is None else fact_rows
    if not fact_rows:
        raise ValueError("facts.csv has no rows")
    known = [r["fact"].strip() for r in fact_rows]
    if len(set(known)) != len(known) or any(not k for k in known):
        raise ValueError("facts.csv has blank or duplicate fact names")
    known_set = set(known)
    parsed = {}
    for r in fact_rows:
        fact = r["fact"].strip()
        raw = (r.get("guarantees") or "").strip()
        if not raw:
            raise ValueError("fact %r declares no guarantees in facts.csv" % (fact,))
        clauses = []
        for part in (c.strip() for c in raw.split(";")):
            if not part:
                raise ValueError("empty guarantee clause on fact %r" % (fact,))
            if part == "int":
                clauses.append(("int", part))
            elif part == "text_or_none":
                clauses.append(("text_or_none", part))
            elif part.startswith("in "):
                vals = [_parse_atom(x) for x in part[3:].split("|") if x.strip() != ""]
                if not vals:
                    raise ValueError("empty 'in' list on fact %r" % (fact,))
                clauses.append(("in", part, tuple(vals)))
            elif part.startswith("min "):
                clauses.append(("min", part, _parse_atom(part[4:])))
            elif part.startswith("range ") and ".." in part[6:]:
                lo, hi = part[6:].split("..", 1)
                clauses.append(("range", part, _parse_atom(lo), _parse_atom(hi)))
            elif part.startswith("when ") and " then " in part:
                cond_s, then_s = part[5:].split(" then ", 1)
                conds = [_parse_cond(c, known_set) for c in cond_s.split(" and ")]
                then_s = then_s.strip()
                if not then_s.startswith("="):
                    raise ValueError("unsupported guarantee target %r on fact %r" % (then_s, fact))
                clauses.append(("when", part, tuple(conds), _parse_atom(then_s[1:])))
            else:
                raise ValueError("unsupported guarantee clause %r on fact %r" % (part, fact))
        parsed[fact] = clauses
    return parsed


def _cond_holds(cond, cols, i):
    kind, col, val = cond
    cur = cols[col][i]
    if kind == "blank":
        return _is_blank(cur) is val
    if kind == "=":
        return type(cur) is type(val) and cur == val
    return not (type(cur) is type(val) and cur == val)


def check_guarantees(cols, fact_rows=None):
    """Check every fact column in `cols` against the guarantees declared in facts.csv.
    Returns a list of (fact, clause, row_index, detail) violations (empty when all hold)."""
    parsed = parse_guarantees(fact_rows)
    violations = []
    missing = sorted(set(parsed) - set(cols))
    extra = sorted(set(cols) - set(parsed))
    if missing:
        violations.append(("<table>", "schema", -1, "missing fact columns: %s" % ", ".join(missing)))
    if extra:
        violations.append(("<table>", "schema", -1, "undeclared fact columns: %s" % ", ".join(extra)))
    if violations:
        return violations
    lengths = {k: len(v) for k, v in cols.items()}
    if len(set(lengths.values())) > 1:
        return [("<table>", "length", -1, "mismatched column lengths: %r" % (lengths,))]
    n = next(iter(lengths.values()), 0)
    for fact, clauses in parsed.items():
        col = cols[fact]
        for cl in clauses:
            kind, raw = cl[0], cl[1]
            for i in range(n):
                v = col[i]
                if kind == "int":
                    if not _is_int(v):
                        violations.append((fact, raw, i, "got %r (%s)" % (v, type(v).__name__)))
                elif kind == "text_or_none":
                    if v is not None and not isinstance(v, str):
                        violations.append((fact, raw, i, "got %r (%s)" % (v, type(v).__name__)))
                elif kind == "in":
                    if not any(type(v) is type(a) and v == a for a in cl[2]):
                        violations.append((fact, raw, i, "got %r not in %r" % (v, cl[2])))
                elif kind == "min":
                    if not _is_int(v) or v < cl[2]:
                        violations.append((fact, raw, i, "got %r < %r" % (v, cl[2])))
                elif kind == "range":
                    if not _is_int(v) or not (cl[2] <= v <= cl[3]):
                        violations.append((fact, raw, i, "got %r outside %r..%r" % (v, cl[2], cl[3])))
                elif kind == "when":
                    if all(_cond_holds(c, cols, i) for c in cl[2]):
                        want = cl[3]
                        if not (type(v) is type(want) and v == want):
                            violations.append((fact, raw, i, "expected %r, got %r" % (want, v)))
    return violations


def as_rows(cols):
    names = list(cols)
    return [dict(zip(names, r)) for r in zip(*cols.values())]


def lanes(prog, cols):
    """The fact columns as the metal ladder's lanes: an int32 value array and a packed validity plane per input
    (texts become Words codes, distinct values only), in prog.inputs order. Same layout as metal.arrays."""
    import numpy as np
    n = len(next(iter(cols.values())))
    nw = (n + 63) // 64
    args, keep = [], []
    for c in prog.inputs:
        col = cols[c]
        ok = np.fromiter((v is not None for v in col), bool, n)
        if any(isinstance(v, str) for v in col):
            code = {v: prog.words(v) for v in set(col) if v is not None}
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
        valid = np.packbits(b.reshape(nw, 64)[:, ::-1], axis=1).view(">u8").astype(np.uint64).ravel()
        keep += [v, valid]
    return keep, n, nw


def interpret(T, fact_rows):
    # The rows at the gate are staged, not yet approved; the gate program is itself approved (programs.csv), so
    # rows/program-gate.csv lets it run on them (R8: programs wait at a gate too).
    return [dl.run(T, PROGRAM, SCOPE, {"row": f}, data="proposed") for f in fact_rows]


def program(T):
    return lower.Program(T, PROGRAM, SCOPE, "row")


# ---------------------------------------------------------------- the gate on a rung

def decide(T, cols, rung="interpret", built=None):
    """Each row's outcome code, on one rung: 'interpret' (the Derpish interpreter, the spec), 'c' (clang, the metal
    ladder's C back end), 'duckdb' (one SQL statement). Every rung reads the same fact columns. built: a compiled
    C gate from build_c(), so a caller that admits many batches compiles once."""
    if rung == "interpret":
        return interpret(T, as_rows(cols))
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


def chooser(T, receipts=None):
    """The rung chooser for the gate (findings/choose: rungs.csv + rules.csv), one per language and receipts file."""
    key = (id(T), receipts)
    if key not in _CHOOSERS:
        sys.path.insert(0, os.path.join(HERE, "..", "choose"))
        import choose as C

        def can_lower(rung):
            if rung == "interpret":
                return True
            try:
                program(T)
                return True
            except NotImplementedError as e:
                return str(e)
        _CHOOSERS[key] = C.Chooser({"interpret": lambda cols: interpret(T, as_rows(cols)),
                                    "c": lambda cols: decide(T, cols, "c", build_c(T)),
                                    "duckdb": lambda cols: decide(T, cols, "duckdb")}, can_lower, receipts)
        if os.path.exists(_c_cache(T)[3]):
            _CHOOSERS[key].built.add("c")   # kept from an earlier process: no build to pay
    return _CHOOSERS[key]


def choose(T, cols, receipts=None):
    """The gate on the rung the chooser picks for this many rows on this machine: (answers, rung, reasons)."""
    return chooser(T, receipts).run(PROGRAM, cols, lambda c: interpret(T, as_rows(c)))


# ---------------------------------------------------------------- admission: the kernel's unit, gate from rows

def _say(g, r, f, extra):
    _rid, srow, ent, attr, value, source, origin, vf, vt = r
    bad = [d for d in (vf, vt) if d is not None and _day(d) is None]
    return g["says"].format(srow=srow, entity=ent, attr=attr, value=value, value_r=repr(value), source=source,
                            vf=vf, vt=vt, bad_r=repr(bad[0]) if bad else "", state=extra.get("state"),
                            type=extra.get("type"), day=extra.get("day"))


def admit(conn, batch_id, learned_at, rung="interpret", T=None, built=None):
    """derpybase_mini.admit for a batch of data rows, with the gate decided by the Derpish rows on `rung`. A batch
    with dictionary rows, or a non-default policy, goes to the kernel itself (this fork lowers the data gate only).
    Same unit, same receipts, same refusals, holds, outcomes and store rows as the kernel (diff() checks)."""
    policy = K.DEFAULT_POLICY
    T = T or language()
    run_id = "run:" + batch_id
    gate = {g["when"]: g for g in rows("gate.csv")}
    # One write lock from the first read to the commit (K2, Codex: intake read before the lock let a row staged in
    # between escape the conflict count). Inside a caller's transaction the caller holds it; K.admit nests the same way.
    with K._writer(conn):
        data = conn.execute("SELECT row_id, source_row, entity, attr, value, source, origin, valid_from, valid_to FROM intake"
                            " WHERE batch_id = ? ORDER BY row_id", (batch_id,)).fetchall()
        if not data or any(r[2].startswith("term:") and r[3] in K.SEED_TERM_ATTRS for r in data) or \
                conn.execute("SELECT 1 FROM admitted_batches WHERE batch_id = ?", (batch_id,)).fetchone() or \
                K._time_problem(conn, learned_at) or getattr(conn, "approval", "origin") != "origin" or \
                any(K._name_problem("entity ID", r[2]) or K._name_problem("attribute name", r[3])
                    or (r[2][:5] in ("term:", "edge:") and K._name_problem("name", r[2][5:]))
                    or r[6] not in K.ORIGINS for r in data):
            return K.admit(conn, batch_id, learned_at)   # the paths this fork doesn't lower: the kernel answers
        # A single gate lane sees one day. Let the kernel check every change of
        # meaning, type and domain across the span when a relevant term is dated.
        if conn.execute("SELECT 1 FROM intake i JOIN current t ON t.entity = 'term:' || i.attr "
                        "WHERE i.batch_id = ? AND (t.valid_from IS NOT NULL OR t.valid_to IS NOT NULL) "
                        "LIMIT 1", (batch_id,)).fetchone():
            return K.admit(conn, batch_id, learned_at)
        ihash = K._input_hash(data, policy)
        data = sorted(data, key=K._authority(policy))
        F = facts(conn, data, learned_at)
        out = decide(T, F, rung, built)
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
            day = r[7] or K.FIRST_DAY
            st = term_facts(conn, r[3], day)
            refusals.append(_say(gate[o], r, None, {"state": st[0], "type": st[1], "day": day}))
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
                    n_admit[(r[2], r[3])] = n_admit.get((r[2], r[3]), 0) + 1
            cur = {(e, a, vf) for e, a, vf in conn.execute("SELECT entity, attr, IFNULL(valid_from, '') FROM current")}
            cur_ea = {(e, a) for e, a, _vf in cur}
            # the store form is the gate row's own: 'as given' or 'nothing' (a declared blank), per gate.csv
            stores = {r[0]: gate[o]["stores"] for r, o in zip(data, out)}
            norm = lambda r: None if stores[r[0]] == "nothing" else r[4]
            # The kernel writes each row in data order, so holds, fresh keys and the kernel store step are done in
            # runs of one kind, in that order: hold ids, stmt ids and outcome order match the kernel's exactly (C66
            # audit KERN-4: all holds, then all fresh rows, then the slow ones swapped ids on mixed batches). Fresh
            # keys still go in bulk, one INSERT ... SELECT per run.
            segments = []
            for r, o in zip(data, out):
                kind = gate[o]["kind"]
                if kind == "hold":
                    hold_rows.append((r, o))
                    item = ("hold", (r, o))
                elif kind == "admit":
                    key = (r[2], r[3], r[7] or "")
                    # a key with any stored value of its attribute, or multiple admitted rows for the attribute in this
                    # batch, goes through the kernel's own step so overlapping periods trim identically (BUG-02; C91)
                    kind = "slow" if key[:2] in cur_ea or n_admit[key[:2]] > 1 else "fresh"
                    (slow if kind == "slow" else fresh).append(r)
                    item = (kind, r)
                else:
                    continue
                if segments and segments[-1][0] == item[0]:
                    segments[-1][1].append(item[1])
                else:
                    segments.append((item[0], [item[1]]))
            auto = policy["auto_approve"]
            conn.execute("CREATE TEMP TABLE IF NOT EXISTS dk_fresh (row_id INTEGER PRIMARY KEY, k INTEGER, raw INTEGER)")
            v = "CASE WHEN f.raw THEN i.value END"   # Python's own blank test (str.strip), so SQL never decides it
            for kind, items in segments:
                if kind == "hold":
                    base = conn.execute("SELECT IFNULL(MAX(hold_id), 0) FROM holds").fetchone()[0]
                    # the hold's place in write order, as the kernel's _hold records it (v0.3.8: never minutes)
                    after = conn.execute("SELECT IFNULL(MAX(stmt_id), 0) FROM store WHERE admitted_in <> ?",
                                         (batch_id,)).fetchone()[0]
                    conn.executemany("INSERT INTO holds (hold_id, batch_id, source_row, entity, attr, value, source, origin,"
                                     " valid_from, valid_to, code, reason, held_at, after_stmt)"
                                     " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                     [(base + i + 1, batch_id, r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8],
                                       gate[o]["outcome"], _say(gate[o], r, None, {}), learned_at, after)
                                      for i, (r, o) in enumerate(items)])
                    conn.executemany("INSERT INTO outcomes VALUES (?,?,?,?,?,?,?,?,?)",
                                     [(batch_id, r[1], r[2], r[3], "held", base + i + 1, r[4], r[5], r[6])
                                      for i, (r, o) in enumerate(items)])
                    held += len(items)
                elif kind == "fresh":
                    base = conn.execute("SELECT IFNULL(MAX(stmt_id), 0) FROM store").fetchone()[0]
                    conn.execute("DELETE FROM dk_fresh")
                    conn.executemany("INSERT INTO dk_fresh VALUES (?,?,?)",
                                     [(r[0], i + 1, norm(r) is not None) for i, r in enumerate(items)])
                    conn.execute("INSERT INTO store (stmt_id, entity, attr, value, source, origin, approval, approved_by, valid_from,"
                                 " valid_to, learned_at, came_from, admitted_in) SELECT ? + f.k, i.entity, i.attr, %s, i.source, i.origin,"
                                 " CASE WHEN i.origin IN (%s) THEN 'approved' ELSE 'proposed' END,"
                                 " CASE WHEN i.origin IN (%s) THEN ? END, i.valid_from, i.valid_to, ?, ?, ?"
                                 " FROM dk_fresh f JOIN intake i USING (row_id) ORDER BY f.k"
                                 % (v, ",".join("?" * len(auto)), ",".join("?" * len(auto))),
                                 (base, *auto, *auto, policy["name"], learned_at, run_id, batch_id))
                    conn.execute("INSERT INTO outcomes SELECT ?, i.source_row, i.entity, i.attr, 'admitted', ? + f.k, %s, i.source,"
                                 " i.origin FROM dk_fresh f JOIN intake i USING (row_id) ORDER BY f.k" % v, (batch_id, base))
                    admitted += len(items)
                else:
                    for r in items:   # keys with a current row, or several rows in this unit: the kernel's own store step (C6)
                        admitted += K._write(conn, batch_id, r[1], r[2], r[3], norm(r), r[5], r[6], policy, r[7], r[8],
                                             learned_at, run_id)
            steps.append(("gate data rows", "intake data", "store, holds", "complete approved term; type; domain; conflicts held",
                          "pass", ""))
            conn.execute("INSERT INTO admitted_batches VALUES (?,?,?,?,?)", (batch_id, run_id, learned_at, ihash, policy["name"]))
            K._receipts(conn, run_id, steps + [("commit admission unit", "", "store", "all or nothing", "pass",
                                                 "%d admitted, %d held" % (admitted, held))])
            conn.execute("RELEASE unit")
        except Exception:
            conn.execute("ROLLBACK TO unit")
            conn.execute("RELEASE unit")
            raise
    return {"run_id": run_id, "admitted": admitted, "held": held, "fast": len(fresh), "kernel store step": len(slow)}
