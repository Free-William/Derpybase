"""The audience read boundary, by construction (prototype, branch claude/audience-scope).

The output gate (_gated, _redact, _ref_shown ...) filters what an audience-facing function *returns*. Everything above it
(plan, _keyset, stitch, _compile, network ...) reads the whole store and is trusted not to let what it read shape the
answer; kernel/rows/audience-sources.csv lists those raw readers in its raw_in column, and each one is a place a hostile
reviewer can look for a leak.

This module moves the boundary to the connection. While an audience-facing call runs, the base tables
(kernel/rows/scope-tables.csv) are shadowed by TEMP views that hold only the rows the gate passes for that audience, with
references already shown as the audience sees them, and every view of the main schema is re-created in TEMP over them,
so current, authoritative, dictionary, relationships and the sem_* views read the scoped rows too. A reader that isn't the
gate cannot see what the audience can't read: there is nothing there to leak.

The gate itself (kernel/rows/scope-readers.csv) still reads the whole store: it is what decides. Each of its functions is
wrapped so the shadows are lowered while it runs (one flag row, no DDL), and raised again when it returns.

Writes during a scoped call fail loudly (a TEMP view can't be written), which is how the prototype finds reads that
write. Built surfaces (stored sm_*/sr_*/star tables) are not scoped yet; scope_report() names them.

Modes (DERPY_SCOPE): unset = off; "on" = scope plus the output gate (belt and braces); "only" = scope with the output
gate's rewriting turned off, to measure what the scope closes by itself; "gateoff" = the output gate's rewriting off and
no scope, the control arm that shows which tests catch a leak.
"""
import contextlib
import csv
import functools
import os
import threading
from pathlib import Path

ROWS = Path(__file__).with_name("rows")
_STATE = threading.local()


def _csv(name):
    with ROWS.joinpath(name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def scope_tables():
    return _csv("scope-tables.csv")


def scope_readers():
    return [r["function"] for r in _csv("scope-readers.csv")]


def _lowered():
    return getattr(_STATE, "low", 0) > 0


def _set_flag(conn, on):
    conn.execute("UPDATE temp._scope_flag SET on_ = ?", (1 if on else 0,))


@contextlib.contextmanager
def lowered(conn):
    """The gate reads the whole store: the shadows let main.* through while it runs."""
    if not getattr(_STATE, "active", None) or _STATE.active.get(id(conn)) is None:
        yield
        return
    _STATE.low = getattr(_STATE, "low", 0) + 1
    if _STATE.low == 1:
        _set_flag(conn, False)
    try:
        yield
    finally:
        _STATE.low -= 1
        if _STATE.low == 0:
            _set_flag(conn, True)


def _main_objects(conn):
    return conn.execute("SELECT type, name, sql FROM main.sqlite_master WHERE type IN ('table','view') AND sql IS NOT NULL"
                        " AND name NOT LIKE 'sqlite_%' ORDER BY rowid").fetchall()


def _columns(conn, table):
    return [r[1] for r in conn.execute('PRAGMA main.table_info("%s")' % table).fetchall()]


@contextlib.contextmanager
def scope(conn, audience):
    """Shadow the base tables with what `audience` may read, for the length of one audience-facing call."""
    import semantic_layer as sl
    active = getattr(_STATE, "active", None)
    if active is None:
        active = _STATE.active = {}
    if active.get(id(conn)) is not None:   # nested call: the outer scope is the narrower or the same (the output pass
        yield                              # narrows sample plans itself)
        return
    objs = _main_objects(conn)
    names = {n for _, n, _ in objs}
    tables = [r for r in scope_tables() if r["table"] in names]
    made = []
    try:
        conn.execute("CREATE TEMP TABLE IF NOT EXISTS _scope_flag (on_ INTEGER)")
        conn.execute("DELETE FROM temp._scope_flag")
        conn.execute("INSERT INTO temp._scope_flag VALUES (0)")
        conn.execute("CREATE TEMP TABLE IF NOT EXISTS _scope_sig (audience TEXT PRIMARY KEY, sig TEXT)")
        sig = _signature(conn, tables)
        held = conn.execute("SELECT sig FROM temp._scope_sig WHERE audience = ?", (audience,)).fetchone()
        if not held or held[0] != sig:   # the store moved (or first call): gate it again for this audience
            _fill(conn, sl, tables, audience)
            conn.execute("INSERT OR REPLACE INTO temp._scope_sig VALUES (?, ?)", (audience, sig))
        for r in tables:
            t = r["table"]
            conn.execute('CREATE TEMP VIEW "%s" AS SELECT * FROM temp."%s" WHERE (SELECT on_ FROM temp._scope_flag) = 1'
                         ' UNION ALL SELECT * FROM main."%s" WHERE (SELECT on_ FROM temp._scope_flag) = 0'
                         % (t, _copy(t, audience), t))
            made.append(("view", t))
        for typ, n, sql in objs:   # every main view, re-made in TEMP so it reads the shadows
            if typ == "view":
                conn.execute(sql.replace("CREATE VIEW", "CREATE TEMP VIEW", 1))
                made.append(("view", n))
        _set_flag(conn, True)
        active[id(conn)] = audience
        yield
    finally:
        active.pop(id(conn), None)
        for typ, n in reversed(made):
            conn.execute('DROP %s IF EXISTS temp."%s"' % ("VIEW" if typ == "view" else "TABLE", n))
        _set_flag_safe(conn)


def _set_flag_safe(conn):
    try:
        conn.execute("UPDATE temp._scope_flag SET on_ = 0")
    except Exception:   # noqa: BLE001 - no flag table: nothing was made
        pass


def _copy(table, audience):
    return "_scoped_%s_%s" % (audience, table)


def _signature(conn, tables):
    """What the gate's readings depend on, cheaply: each scoped table's size and last row id, and the store's approval and
    supersession counts (an approval or a supersession changes a row in place). Equal signature, same store: reuse."""
    parts = []
    for r in tables:
        parts.append(conn.execute('SELECT count(*), max(rowid) FROM main."%s"' % r["table"]).fetchone())
    parts.append(conn.execute("SELECT sum(approval = 'approved'), sum(superseded_at IS NOT NULL), max(learned_at),"
                              " max(superseded_at) FROM main.store").fetchone())
    return repr(parts)


def _fill(conn, sl, tables, audience):
    """The gated copy of each scoped table for `audience`, read from main (the flag is down while this runs)."""
    with lowered(conn):
        data_kinds = sl._kinds_declared(conn) - set(sl.MODEL_ENTITY_KINDS) - set(sl.GATE_ATTRS) - _ref_kinds(sl)
    for r in tables:
        t, cols = r["table"], _columns(conn, r["table"])
        spec = sl.AUDIENCE_SOURCES[r["source"]]
        gate = sl.SOURCE_GATES[spec["gate"]]
        keep, by_key = [], {}
        for row in sl._rows(conn, 'SELECT * FROM main."%s"' % t):
            key = _data_key(sl, row, data_kinds)
            if key is not None and key in by_key:   # a data row: its kind and attribute decide (the gate's own reading,
                out = row if by_key[key] else None  # taken once per pair below and reused while the store holds still)
            else:
                with lowered(conn):
                    out = gate(conn, spec, row, dict(row), audience)
                if key is not None:
                    by_key[key] = out is not None and out == row
                    if out is not None and out != row:   # the gate rewrote it: never reuse this pair's reading
                        by_key.pop(key)
            if out is not None:
                keep.append(tuple(out.get(c) for c in cols))
        conn.execute('DROP TABLE IF EXISTS temp."%s"' % _copy(t, audience))
        conn.execute('CREATE TEMP TABLE "%s" AS SELECT * FROM main."%s" WHERE 0' % (_copy(t, audience), t))
        if keep:
            conn.executemany('INSERT INTO temp."%s" VALUES (%s)' % (_copy(t, audience), ",".join("?" * len(cols))), keep)


def _ref_kinds(sl):
    return {kd for kd, _a in sl.AUDIENCE_REFS}


def _data_key(sl, row, data_kinds):
    """(kind, attribute) for an approved row on a plain data entity, whose gate reading depends on nothing else: its
    kind's and attribute's readability (_listable -> _kind_readable, _attr_readable -> _readable). None for every other
    row (model entities, pending rows, odd spellings), which the gate reads one by one."""
    ent, attr = row.get("entity"), row.get("attr")
    if not ent or not attr or row.get("approval", "approved") != "approved":
        return None
    ref = sl._ref_parse(ent)
    if ref is None or ref[0] not in data_kinds or ent != "%s:%s" % ref:
        return None
    return ref[0], attr


def scope_report(conn):
    """What the scope does not cover yet: main tables that are neither scoped nor gate bookkeeping."""
    scoped = {r["table"] for r in scope_tables()}
    return sorted(n for typ, n, _ in _main_objects(conn) if typ == "table" and n not in scoped)


def _lowering(fn):
    @functools.wraps(fn)
    def run(conn, *args, **kwargs):
        with lowered(conn):
            return fn(conn, *args, **kwargs)
    # a gate that calls its own __wrapped__ (the memoised ones) means the function under its cycle guard, not this layer
    run.__wrapped__ = getattr(fn, "__wrapped__", fn)
    return run


def install(mode=None):
    """Wire the scope into semantic_layer: every audience-facing call at depth 0 runs inside scope(); every gate function
    reads main. mode 'only' also turns the output gate's rewriting off (the measurement arm)."""
    import semantic_layer as sl
    mode = mode or os.environ.get("DERPY_SCOPE")
    if not mode or mode == "off":
        return
    gate_off = mode in ("only", "gateoff")
    for name in scope_readers():
        if gate_off and name in ("_gated", "_redact"):
            continue
        setattr(sl, name, _lowering(getattr(sl, name)))
    for key, fn in list(sl.SOURCE_GATES.items()):
        if fn is not None:
            sl.SOURCE_GATES[key] = getattr(sl, fn.__name__)
    if gate_off:
        raw_gated = sl._gated

        def passthrough(conn, source, audience, sql=None, args=(), **bind):
            spec = sl.AUDIENCE_SOURCES[source]
            if spec["gate"] == "plan":
                return raw_gated(conn, source, audience, sql, args, **bind)
            if spec["gate"] == "closed":
                return []
            if spec["kind"] == "helper":
                return sl._SOURCE_READERS[source](conn, **bind)
            return sl._rows(conn, sql, args)
        sl._gated = passthrough
        sl._redact = lambda conn, obj, function, audience: obj
    if mode != "gateoff":   # gateoff: the output gate off and no scope, the arm that shows which tests are leak tests
        sl._SCOPE_HOOK = scope
