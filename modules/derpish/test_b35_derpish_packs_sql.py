"""Regression suite for the B35 Derpish existing-word packs and SQL parity fixes.

Covers all six packs (library-circulation, service-hours, ledger, bi pooled mean +
sparse retention, rain-tank, ticketing) and all SQL fixes (COLLATE BINARY, STRICT /
WITHOUT ROWID preflight, explicit order_col without rowid, schema-qualified checked
execution, exact int64 arithmetic guards, overflow-safe order-preserving SQL add up,
and held when / unsure as SQL) using strictly frozen core words.
"""

import csv
import datetime as dt
import fractions
import itertools
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp
import derpish as dl


def _exec_standalone(T, program, scope):
    src = cp.to_python(T, program, scope)
    ns = {}
    exec(src, ns)
    return ns["answer"]


def _norm(v):
    if type(v).__name__ == "Held" and hasattr(v, "note") and hasattr(v, "kind"):
        return ("Held", v.kind, v.note)
    if isinstance(v, list):
        return [_norm(x) for x in v]
    if isinstance(v, dict):
        return {_norm(k): _norm(val) for k, val in v.items()}
    return v


def _run_py3(T, program, scope, arg_name, value):
    interp = dl.run(T, program, scope, {arg_name: value})
    loaded = cp.load_python(T, program, scope)(value)
    standalone = _exec_standalone(T, program, scope)(value)
    assert _norm(interp) == _norm(loaded) == _norm(standalone), (
        f"3-way mismatch on {program} ({scope}) for {value!r}: "
        f"interp={interp!r}, loaded={loaded!r}, standalone={standalone!r}"
    )
    return interp


def _run_sql_rows(T, program, scope, cols, rows, *, ddl=None, order_col=None, schema=None, require_raw=True):
    con = sqlite3.connect(":memory:")
    table = "t_rows"
    if ddl is not None:
        con.execute(ddl)
    else:
        con.execute("CREATE TABLE %s(%s)" % (table, ", ".join('"%s"' % c for c in cols)))
    if rows:
        placeholders = ", ".join("?" for _ in cols)
        con.executemany(
            "INSERT INTO %s VALUES (%s)" % (table, placeholders),
            [[r.get(c) for c in cols] for r in rows],
        )
    got = cp.run_sql_table(
        con, table, T, program, scope,
        require_raw=require_raw, order_col=order_col, schema=schema,
    )
    con.close()
    return got


def test_core_word_freeze_and_pack_checks():
    words_path = os.path.join(HERE, "rows", "words.csv")
    with open(words_path, newline="", encoding="utf-8") as f:
        words = [r["word"] for r in csv.DictReader(f)]
    for parked in ("day field", "text field", "line up", "running total"):
        assert parked not in words, f"post-freeze word {parked!r} must not be in rows/words.csv"
    assert len(words) == 132, f"expected 132 frozen core words, found {len(words)}"

    for pk in ("bi", "ledger", "library-circulation", "rain-tank", "service-hours", "ticketing"):
        L = dl.Language(packs=[pk])
        bad = [(c, msg) for c, g, msg in dl.check(L) if not g]
        assert not bad, f"pack {pk} failed check: {bad}"
    print("ok   core word freeze (132 words) and T1-T10 checks across all 6 packs")


def test_library_circulation():
    T = dl.Language(packs=["library-circulation"])
    sc = "business/library circulation"
    # Default @cutoff is 2024-03-01 in packs/library-circulation/context.csv
    rows = [
        {"loan": "L_open", "kind": "out", "day": "2024-02-20", "due": "2024-03-10"},
        {"loan": "L_late", "kind": "out", "day": "2024-02-20", "due": "2024-02-28"},
        {"loan": "L_closed", "kind": "out", "day": "2024-02-20", "due": "2024-02-28"},
        {"loan": "L_closed", "kind": "back", "day": "2024-02-25", "due": ""},
        {"loan": "L_future", "kind": "out", "day": "2024-03-20", "due": "2024-03-30"},
        {"loan": "L_same", "kind": "out", "day": " 2024-03-01 ", "due": "2024-03-01"},
        {"loan": "L_due_early", "kind": "out", "day": "2024-02-25", "due": "2024-02-24"},
        {"loan": "L_ret_early", "kind": "out", "day": "2024-02-25", "due": "2024-03-10"},
        {"loan": "L_ret_early", "kind": "back", "day": "2024-02-22", "due": ""},
        {"loan": "L_orphan", "kind": "back", "day": "2024-02-22", "due": ""},
        {"loan": "L_dup_out", "kind": "out", "day": "2024-02-20", "due": "2024-03-10"},
        {"loan": "L_dup_out", "kind": "out", "day": "2024-02-21", "due": "2024-03-10"},
        {"loan": "L_dup_due", "kind": "out", "day": "2024-02-20", "due": "2024-03-10"},
        {"loan": "L_dup_due", "kind": "out", "day": "2024-02-20", "due": "2024-03-12"},
        {"loan": "L_blank_day", "kind": "out", "day": "", "due": "2024-03-10"},
        {"loan": "L_miss_day", "kind": "out", "due": "2024-03-10"},
        {"loan": "L_nontext_day", "kind": "out", "day": 0, "due": "2024-03-10"},
        {"loan": "L_blank_due", "kind": "out", "day": "2024-02-20", "due": None},
        {"loan": "L_miss_due", "kind": "out", "day": "2024-02-20"},
        {"loan": "L_nontext_due", "kind": "out", "day": "2024-02-20", "due": 1},
    ]
    got = _run_py3(T, "circulation report", sc, "rows", rows)
    assert got["L_open"] == "open"
    assert got["L_late"] == "late"
    assert got["L_closed"] == "closed"
    assert got["L_future"] == "future"
    assert got["L_same"] == "open"
    assert got["L_due_early"] == dl.Held("due before checkout", "cannot judge")
    assert got["L_ret_early"] == dl.Held("return before checkout", "cannot judge")
    assert got["L_orphan"] == dl.Held("return without checkout", "missing")
    assert got["L_dup_out"] == dl.Held("conflicting checkout dates", "disagree")
    assert got["L_dup_due"] == dl.Held("conflicting due dates", "disagree")
    assert got["L_blank_day"] == dl.Held("day is blank", "missing")
    assert got["L_miss_day"] == dl.Held("day is blank", "missing")
    assert isinstance(got["L_nontext_day"], dl.Held) and "not text" in got["L_nontext_day"].note
    assert got["L_blank_due"] == dl.Held("due is blank", "missing")
    assert got["L_miss_due"] == dl.Held("due is blank", "missing")
    assert isinstance(got["L_nontext_due"], dl.Held) and "not text" in got["L_nontext_due"].note

    # SQLite parity on scan day / scan due (including invalid ISO calendar date held in SQL)
    sql_rows = _run_sql_rows(
        T, "scan day", sc, ["day"],
        [{"day": "2024-03-01"}, {"day": " 2024-02-29 "}, {"day": "2024-02-30"}, {"day": ""}],
    )
    assert sql_rows[0][0] == "2024-03-01" and sql_rows[0][1] is None
    assert sql_rows[1][0] == "2024-02-29" and sql_rows[1][1] is None
    assert sql_rows[2][0] is None and "2024-02-30" in sql_rows[2][1]
    assert sql_rows[3][0] is None and sql_rows[3][1] is not None
    print("ok   library-circulation pack (isolated holds, due-before-checkout, SQL scan day)")


def test_service_hours():
    T = dl.Language(packs=["service-hours"])
    sc = "business/service hours"
    assert _run_py3(T, "service status", sc, "rows", []) == dl.Held("no inspection history", "missing")
    assert _run_py3(T, "service status", sc, "rows", [{"hour": -1, "pass": 1}]) == dl.Held("negative meter hour", "cannot judge")
    assert _run_py3(T, "service status", sc, "rows", [{"hour": 100, "pass": 1}, {"hour": -5, "pass": 1}]) == dl.Held("negative meter hour", "cannot judge")
    assert _run_py3(T, "service status", sc, "rows", [{"hour": 250, "pass": 1}]) == dl.Held("inspection hour exceeds current meter", "cannot judge")
    assert _run_py3(T, "service status", sc, "rows", [{"hour": 150, "pass": 1}, {"hour": 150, "pass": 0}]) == dl.Held("conflicting verdicts at latest meter hour", "disagree")
    assert _run_py3(T, "service status", sc, "rows", [{"hour": 150, "pass": 2}]) == dl.Held("verdict must be 0 or 1", "cannot judge")
    # Superseded bad verdict at earlier hour is ignored once latest hour is valid
    assert _run_py3(T, "service status", sc, "rows", [{"hour": 50, "pass": 9}, {"hour": 190, "pass": 1}]) == "current"
    assert _run_py3(T, "service status", sc, "rows", [{"hour": 150, "pass": 1}]) == "due"
    assert _run_py3(T, "service status", sc, "rows", [{"hour": 149, "pass": 1}]) == "overdue"
    assert _run_py3(T, "service status", sc, "rows", [{"hour": 190, "pass": 0}]) == "failed"
    print("ok   service-hours pack (negative meter guard, precedence, all statuses)")


def test_bi_pooled_mean_and_sparse_retention():
    T = dl.Language(packs=["bi"])
    sc = "business/reporting"

    # Exact pooled mean vs binary float cutoff at 2^53
    big = 2 ** 53
    pm = _run_py3(T, "site pooled means", sc, "rows", [
        {"site": "A", "mean": big, "n": 1},
        {"site": "A", "mean": big - 1, "n": 1},
        {"site": "B", "mean": 10, "n": -1},
        {"site": "C", "mean": 10, "n": 0},
    ])
    assert pm["A"] == fractions.Fraction(2 * big - 1, 2)
    assert pm["A"] < big
    assert pm["B"] == dl.Held("negative sample size")
    assert isinstance(pm["C"], dl.Held)

    # A held total must preserve the field reason and leave other sites intact.
    program = "site pooled means"
    loaded = cp.load_python(T, program, sc)
    standalone = _exec_standalone(T, program, sc)
    blank = dl.Held("mean is blank", "missing")
    for sample, expected in [
        ({"mean": None, "n": 1}, blank),
        ({"mean": None, "n": 0}, blank),
        ({"n": 1}, blank),
        ({"mean": "3", "n": 2}, dl.Held("mean '3' is not a whole number", "cannot judge")),
        ({"mean": True, "n": 1}, dl.Held("mean True is not a whole number", "cannot judge")),
        ({"mean": 2, "n": None}, dl.Held("n is blank", "missing")),
        ({"mean": 2}, dl.Held("n is blank", "missing")),
        ({"mean": 2, "n": -1}, dl.Held("negative sample size")),
        ({"mean": 2, "n": 0}, 5),
        ({"mean": 2, "n": 2}, 3),
    ]:
        rows = [{"site": "A", "mean": 5, "n": 1}, {"site": "A", **sample},
                {"site": "B", "mean": 7, "n": 1}]
        for ordered in (rows, rows[::-1]):
            got = dl.run(T, program, sc, {"rows": ordered})
            want = _norm({"A": expected, "B": 7})
            assert _norm(got) == _norm(loaded(ordered)) == _norm(standalone(ordered)) == want, ordered

    # Sparse retention: exact text preservation, null/blank exclusion, missing key & non-text holds
    valid_visits = [
        {"period": "before", "person": "0"},
        {"period": "before", "person": "01"},
        {"period": "before", "person": " A "},
        {"period": "before", "person": None},
        {"period": "before", "person": "   "},
        {"period": "now", "person": "0"},
        {"period": "now", "person": "a"},
        {"period": "older"},  # missing person in non-selected period is ignored
        {"period": None, "person": 999},  # non-text person in non-selected period is ignored
    ]
    assert _run_py3(T, "checked people in both", sc, "lines", valid_visits) == 1
    assert _run_py3(T, "checked people only before", sc, "lines", valid_visits) == 2
    assert _run_py3(T, "checked people only now", sc, "lines", valid_visits) == 1
    assert _run_py3(T, "checked retention by subtraction", sc, "lines", valid_visits) == 1

    # Missing period key holds
    miss_p = _run_py3(T, "checked people in both", sc, "lines", [{"person": "a"}])
    assert miss_p == dl.Held("period is missing")

    # Missing person key in selected period holds
    miss_id = _run_py3(T, "checked people in both", sc, "lines", [{"period": "before"}])
    assert miss_id == dl.Held("person is missing")

    # Numeric 0, 1, bool hold consistently (never silently dropped as blank, never AttributeError)
    for bad_val in (0, 1, True, False):
        h_person = _run_py3(T, "checked people in both", sc, "lines", [{"period": "before", "person": bad_val}])
        assert isinstance(h_person, dl.Held) and "is not text" in h_person.note, (bad_val, h_person)
        h_period = _run_py3(T, "checked people in both", sc, "lines", [{"period": bad_val, "person": "a"}])
        assert isinstance(h_period, dl.Held) and "is not text" in h_period.note, (bad_val, h_period)

    # SQLite 4-way parity on per-row retention helpers
    sample_rows = [
        {"period": "before", "person": "0"},
        {"period": "now", "person": "   "},
        {"period": None, "person": None},
        {"period": 0, "person": 1},
    ]
    for prog in ("tagged period", "tagged person", "before line", "now line"):
        sql_out = _run_sql_rows(T, prog, sc, ["period", "person"], sample_rows)
        for row, srow in zip(sample_rows, sql_out):
            sval = srow[0]
            sreason = srow[1] if len(srow) > 1 else None
            py_val = _run_py3(T, prog, sc, "line", row)
            if isinstance(py_val, dl.Held):
                assert sval is None, (prog, row, py_val, sval, sreason)
            elif isinstance(py_val, bool):
                assert bool(sval) == py_val, (prog, row, py_val, sval)
            else:
                assert sval == py_val, (prog, row, py_val, sval)
    print("ok   bi pack (exact pooled means at 2^53, sparse retention holds, SQL helpers)")


def test_rain_tank_and_exact_int64_sql():
    T = dl.Language(packs=["rain-tank"])
    sc = "business/rain tank"
    M = 2 ** 63 - 1

    # Single-interval event-order worked example (rain before use)
    ex = {"capacity": 5, "opening": 5, "rain": 3, "demand": 4}
    assert [_run_py3(T, p, sc, "line", ex) for p in ("water over full", "water still short", "water left after use")] == [3, 0, 1]

    # Single-interval boundary where opening + rain > 2^63 - 1 (free-space-first stays exact in SQLite!)
    boundary = [
        {"capacity": M, "opening": M, "rain": M, "demand": 0},
        {"capacity": M, "opening": M - 1, "rain": M, "demand": M},
        {"capacity": M, "opening": 1, "rain": M, "demand": 2},
        {"capacity": M, "opening": M - 10, "rain": 20, "demand": M},
    ]
    for prog in ("water over full", "water still short", "water left after use"):
        sql_out = _run_sql_rows(T, prog, sc, ["capacity", "opening", "rain", "demand"], boundary)
        for row, srow in zip(boundary, sql_out):
            sval = srow[0]
            py_val = _run_py3(T, prog, sc, "line", row)
            assert sval == py_val, (prog, row, py_val, sval)

    # 3-day non-pooling example: [0,1],[2,0],[0,1] on capacity=2, opening=0 -> [0, 1, 1]
    three = {"capacity": 2, "opening": 0, "rain1": 0, "demand1": 1, "rain2": 2, "demand2": 0, "rain3": 0, "demand3": 1}
    assert [_run_py3(T, p, sc, "line", three) for p in ("three day overflow", "water short over three days", "water left after three days")] == [0, 1, 1]

    # 3-day oversized cumulative overflow holds NULL in SQLite while closing stock stays exact
    big3 = {"capacity": M, "opening": M, "rain1": M, "demand1": 0, "rain2": M, "demand2": 0, "rain3": M, "demand3": 5}
    cols3 = ["capacity", "opening", "rain1", "demand1", "rain2", "demand2", "rain3", "demand3"]
    assert _run_py3(T, "three day overflow", sc, "line", big3) == 3 * M
    assert _run_sql_rows(T, "three day overflow", sc, cols3, [big3])[0][0] is None
    assert _run_sql_rows(T, "water left after three days", sc, cols3, [big3])[0][0] == M - 5
    print("ok   rain-tank pack (single-interval & 3-day free-space-first + exact int64 SQL guards)")


def test_ledger_and_overflow_safe_sql_add_up():
    T = dl.Language(packs=["ledger"])
    sc = "business/ledger"
    M = 2 ** 63 - 1

    # All 24 permutations of shuffled postings
    base = [
        {"seq": -4, "amount": 30},
        {"seq": 2, "amount": -20},
        {"seq": 11, "amount": 30},
        {"seq": 19, "amount": -50},
    ]
    for perm in itertools.permutations(base):
        rows = list(perm)
        assert _run_py3(T, "running balances", sc, "postings", rows) == [30, 10, 40, -10]
        assert _run_py3(T, "ever overdrawn", sc, "postings", rows) is True
        assert _run_py3(T, "closing balance", sc, "postings", rows) == -10
        assert _run_py3(T, "ordered total", sc, "postings", rows) == -10

    # Empty, zero-safe, recovered 3-posting & 4-posting overdrafts
    assert _run_py3(T, "running balances", sc, "postings", []) == []
    assert _run_py3(T, "ever overdrawn", sc, "postings", []) is False
    assert _run_py3(T, "closing balance", sc, "postings", []) == 0
    assert _run_py3(T, "ever overdrawn", sc, "postings", [{"seq": 1, "amount": 1}, {"seq": 2, "amount": -1}]) is False
    for hist in (
        [{"seq": 1, "amount": 1}, {"seq": 2, "amount": -2}, {"seq": 3, "amount": 1}],
        [{"seq": 1, "amount": 1}, {"seq": 2, "amount": -2}, {"seq": 3, "amount": 1}, {"seq": 4, "amount": 0}],
        [{"seq": 1, "amount": 1}, {"seq": 2, "amount": 0}, {"seq": 3, "amount": -2}, {"seq": 4, "amount": 1}],
    ):
        assert _run_py3(T, "ever overdrawn", sc, "postings", hist) is True
        assert _run_py3(T, "closing balance", sc, "postings", hist) == 0

    # Duplicate sequence held, unknown amount holds from bad step onward
    dup = [{"seq": 2, "amount": 30}, {"seq": 2, "amount": -20}]
    assert _run_py3(T, "running balances", sc, "postings", dup) == dl.Held("duplicate sequence number")
    assert _run_py3(T, "ever overdrawn", sc, "postings", dup) == dl.Held("duplicate sequence number")
    assert _run_py3(T, "closing balance", sc, "postings", dup) == dl.Held("duplicate sequence number")

    bad_amt = [{"seq": 1, "amount": 10}, {"seq": 2, "amount": None}, {"seq": 3, "amount": 5}]
    rb = _run_py3(T, "running balances", sc, "postings", bad_amt)
    assert rb[0] == 10 and isinstance(rb[1], dl.Held) and isinstance(rb[2], dl.Held)
    assert isinstance(_run_py3(T, "ever overdrawn", sc, "postings", bad_amt), dl.Held)
    assert isinstance(_run_py3(T, "closing balance", sc, "postings", bad_amt), dl.Held)

    # SQLite 4-way parity on ordered total and closing balance, including overflow-safe SQL add up!
    assert cp.sql_kind(T, "ordered total", sc) == "table"
    assert cp.sql_kind(T, "closing balance", sc) == "table"
    assert _run_sql_rows(T, "closing balance", sc, ["seq", "amount"], []) == [(0, None)]
    assert _run_sql_rows(T, "closing balance", sc, ["seq", "amount"], base) == [(-10, None)]
    dup_sql = _run_sql_rows(T, "closing balance", sc, ["seq", "amount"], dup)
    assert dup_sql[0][0] is None and dup_sql[0][1] == "duplicate sequence number"

    # Intermediate overflow that cancels back into signed 64-bit range NEVER raises OperationalError!
    canceling = [
        {"seq": 1, "amount": M},
        {"seq": 2, "amount": M},
        {"seq": 3, "amount": -M},
    ]
    for perm in itertools.permutations(canceling):
        got_sql = _run_sql_rows(T, "closing balance", sc, ["seq", "amount"], list(perm))
        assert got_sql == [(M, None)], (perm, got_sql)

    # Genuine final 64-bit integer overflow holds cleanly with reason instead of raising OperationalError!
    overflow_rows = [{"seq": 1, "amount": M}, {"seq": 2, "amount": 1}]
    ovf_sql = _run_sql_rows(T, "closing balance", sc, ["seq", "amount"], overflow_rows)
    assert ovf_sql[0][0] is None and ovf_sql[0][1] == "add up outside 64-bit integer range", ovf_sql

    # Mixed integer + finite real prefix preserves exact integer subtotal before first real item
    raw_T = dl.Language()
    key = ("raw ordered sum", "tables")
    raw_T.programs[key] = dict(program="raw ordered sum", scope="tables", takes="rows", gives="answer",
                               says="raw ordered sum of {1}", about="sum raw x ordered by seq", source="B35")
    raw_T.programs[("raw seq", "tables")] = dict(program="raw seq", scope="tables", takes="row", gives="answer",
                                                 says="raw seq of {1}", about="seq", source="B35")
    raw_T.programs[("raw x", "tables")] = dict(program="raw x", scope="tables", takes="row", gives="answer",
                                               says="raw x of {1}", about="x", source="B35")
    raw_T.steps[("raw seq", "tables")] = [dict(program="raw seq", scope="tables", step="1", name="answer", word="field", args='row|"seq"')]
    raw_T.steps[("raw x", "tables")] = [dict(program="raw x", scope="tables", step="1", name="answer", word="field", args='row|"x"')]
    raw_T.steps[key] = [
        dict(program="raw ordered sum", scope="tables", step="1", name="ordered", word="in order of", args="rows|raw seq"),
        dict(program="raw ordered sum", scope="tables", step="2", name="xs", word="each", args="ordered|raw x"),
        dict(program="raw ordered sum", scope="tables", step="3", name="answer", word="add up", args="xs"),
    ]
    for k in range(53, 63):
        mix_rows = [{"seq": 1, "x": (1 << k) + 1}, {"seq": 2, "x": -(1 << k)}, {"seq": 3, "x": -0.5}]
        got_mix = _run_sql_rows(raw_T, "raw ordered sum", "tables", ["seq", "x"], mix_rows)
        assert got_mix == [(0.5, None)], (k, got_mix)
    print("ok   ledger pack (24 perms, recovered overdrafts, overflow-safe & order-preserving SQL add up)")


def test_sql_collate_strict_order_col_and_ticketing():
    # Verify shipped ticketing pack programs (waiting rank / waiting line / seats free)
    TP = dl.Language(packs=["ticketing"])
    assert _run_py3(TP, "waiting line", "business/ticketing", "list", [{"rank": 3}, {"rank": 1}, {"rank": 2}]) == [
        {"rank": 1}, {"rank": 2}, {"rank": 3}
    ]
    assert _run_sql_rows(TP, "waiting rank", "business/ticketing", ["rank"], [{"rank": 2}, {"rank": 1}]) == [(2,), (1,)]

    # Table-level first/last ticket SQL over WITHOUT ROWID, STRICT ANY, COLLATE, and schema switches
    T = dl.Language()
    sc = "tables"
    T.programs[("ticket id", sc)] = dict(program="ticket id", scope=sc, takes="row", gives="answer",
                                         says="the ticket id of {1}", about="ticket", source="B35")
    T.steps[("ticket id", sc)] = [dict(program="ticket id", scope=sc, step="1", name="answer", word="field", args='row|"ticket"')]
    T.programs[("ticket created", sc)] = dict(program="ticket created", scope=sc, takes="row", gives="answer",
                                              says="the created day of {1}", about="created", source="B35")
    T.steps[("ticket created", sc)] = [dict(program="ticket created", scope=sc, step="1", name="answer", word="field", args='row|"created"')]
    for pname, pick in (("first ticket", "first of"), ("last ticket", "last of")):
        T.programs[(pname, sc)] = dict(program=pname, scope=sc, takes="rows", gives="answer",
                                       says="%s of {1}" % pname, about=pname, source="B35")
        T.steps[(pname, sc)] = [
            dict(program=pname, scope=sc, step="1", name="ordered", word="in order of", args="rows|ticket created"),
            dict(program=pname, scope=sc, step="2", name="ids", word="each", args="ordered|ticket id"),
            dict(program=pname, scope=sc, step="3", name="answer", word=pick, args="ids"),
        ]

    # 1. WITHOUT ROWID table rejected without order_col, accepted with explicit order_col (zero rowid dependency!)
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE tickets(ord INTEGER PRIMARY KEY, ticket ANY, created ANY) WITHOUT ROWID")
    con.executemany("INSERT INTO tickets VALUES (?, ?, ?)", [
        (30, "T-30", "2024-03-03"),
        (10, "T-10", "2024-03-01"),
        (20, "T-20", "2024-03-02"),
    ])
    probs_no_ord = cp.sql_table_problems(con, "tickets", T, "first ticket", sc)
    assert any("rowid" in p.lower() for p in probs_no_ord), probs_no_ord

    sql_first = cp.checked_sql(con, "tickets", T, "first ticket", sc, order_col="ord", require_raw=False)
    assert "rowid" not in sql_first.lower(), sql_first
    assert cp.run_sql_table(con, "tickets", T, "first ticket", sc, order_col="ord", require_raw=False) == [("T-10", None)]
    assert cp.run_sql_table(con, "tickets", T, "last ticket", sc, order_col="ord", require_raw=False) == [("T-30", None)]

    # 2. STRICT ANY accepted with require_raw=True; typed TEXT rejected with require_raw=True
    con.execute("CREATE TABLE strict_any(ord ANY, ticket ANY, created ANY) STRICT")
    con.executemany("INSERT INTO strict_any VALUES (?, ?, ?)", [(1, "T-1", "2024-03-01"), (2, "T-2", "2024-03-02")])
    assert cp.sql_table_problems(con, "strict_any", T, "first ticket", sc, order_col="ord") == []
    assert cp.run_sql_table(con, "strict_any", T, "first ticket", sc, order_col="ord") == [("T-1", None)]

    con.execute("CREATE TABLE typed_txt(ticket TEXT, created TEXT)")
    probs_typed = cp.sql_table_problems(con, "typed_txt", T, "first ticket", sc)
    assert probs_typed, "typed columns must be flagged by require_raw=True"

    # 3. COLLATE BINARY pinned even when column has COLLATE NOCASE / RTRIM
    bi = dl.Language(packs=["bi"])
    con.execute("CREATE TABLE bi_nc(period COLLATE NOCASE, person COLLATE RTRIM)")
    con.executemany("INSERT INTO bi_nc VALUES (?, ?)", [("BEFORE", "x"), ("before", "y"), ("before ", "z")])
    got_before = cp.run_sql_table(con, "bi_nc", bi, "before line", "business/reporting", require_raw=False)
    assert [r[0] for r in got_before] == [0, 1, 0], got_before

    # 4. Schema-qualified binding defeats statement cache across TEMP vs main switch
    con2 = sqlite3.connect(":memory:", cached_statements=128)
    con2.execute("CREATE TABLE t_sw(ticket, created)")
    con2.executemany("INSERT INTO t_sw VALUES (?, ?)", [("MAIN-1", "2024-03-01")])
    assert cp.run_sql_table(con2, "t_sw", T, "first ticket", sc) == [("MAIN-1", None)]
    con2.execute("CREATE TEMP TABLE t_sw(ticket, created)")
    con2.executemany("INSERT INTO temp.t_sw VALUES (?, ?)", [("TEMP-1", "2024-03-01")])
    assert cp.run_sql_table(con2, "t_sw", T, "first ticket", sc) == [("TEMP-1", None)]
    assert cp.run_sql_table(con2, "t_sw", T, "first ticket", sc, schema="main") == [("MAIN-1", None)]
    con2.close()
    con.close()
    print("ok   SQLite parity fixes (WITHOUT ROWID + order_col, STRICT ANY, COLLATE BINARY, schema binding)")


if __name__ == "__main__":
    test_core_word_freeze_and_pack_checks()
    test_library_circulation()
    test_service_hours()
    test_bi_pooled_mean_and_sparse_retention()
    test_rain_tank_and_exact_int64_sql()
    test_ledger_and_overflow_safe_sql_add_up()
    test_sql_collate_strict_order_col_and_ticketing()
    print("ALL PASSED")
