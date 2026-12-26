# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Cross-engine regression suite for SQL lowering of `days after` (BOUNTY b35-days-after-sql).

Verifies pure-integer proleptic Gregorian day shifting in SQLite across row-level SQL,
table/list/group `_TableSQL`, strict whole-days-only input guards, `_held2` precedence,
eager error propagation, boolean-tag rejection, linear chained SQL size, and exact
4-engine parity against Python (interpreter, `load_python`, standalone `to_python`).
"""

import datetime as dt
import os
import sqlite3
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp
import derpish as dl
from testkit import norm_held as _norm


SCOPE = "testing/days after sql"


def _exec_standalone(T, program, scope):
    src = cp.to_python(T, program, scope)
    ns = {}
    exec(src, ns)
    return ns["answer"]


def _run_py3(T, program, scope, arg_name, value):
    interp = dl.run(T, program, scope, {arg_name: value})
    loaded = cp.load_python(T, program, scope)(value)
    standalone = _exec_standalone(T, program, scope)(value)
    assert _norm(interp) == _norm(loaded) == _norm(standalone), (
        f"3-way Python mismatch on {program}: interp={interp!r}, loaded={loaded!r}, standalone={standalone!r}"
    )
    return interp


def _py_to_sql_expect(val):
    if isinstance(val, dl.Held):
        return ("held", val.note)
    if isinstance(val, dt.date):
        return ("ok", val.isoformat())
    if isinstance(val, bool):
        return ("ok", int(val))
    return ("ok", val)


def _sql_row_expect(row):
    if len(row) == 1:
        return ("ok", row[0])
    ans, reason = row
    if ans is None and reason is not None:
        return ("held", reason)
    return ("ok", ans)


def _make_lang():
    T = dl.Language()
    T.scopes[SCOPE] = {"scope": SCOPE, "says": "Test scope for days after SQL lowering", "uses": ""}

    def add(name, takes, gives, steps):
        T.programs[(name, SCOPE)] = {
            "program": name,
            "scope": SCOPE,
            "takes": takes,
            "gives": gives,
            "about": name,
            "says": name,
            "state": "approved",
            "approved_by": "test",
        }
        T.steps[(name, SCOPE)] = [
            {"program": name, "scope": SCOPE, "n": str(i), "name": nm, "word": w, "args": a}
            for i, (nm, w, a) in enumerate(steps, 1)
        ]

    # Basic row-level: read ISO date + days after(day, whole/raw offset)
    add("shift parsed", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("n", "field", 'row|"n"'),
        ("out", "days after", "d|n"),
    ])
    # Direct raw field into days after (no read date) — exercises SQL date validation guard
    add("shift raw", "row", "out", [
        ("d", "field", 'row|"d"'),
        ("n", "field", 'row|"n"'),
        ("out", "days after", "d|n"),
    ])
    # Constant negative/positive/zero offsets
    add("shift lit neg1", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("out", "days after", "d|-1"),
    ])
    add("shift lit zero", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("out", "days after", "d|0"),
    ])
    add("shift lit 30", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("out", "days after", "d|30"),
    ])
    # Boolean offset: always bool
    add("shift bool const", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("flag", "is", "1|1"),
        ("out", "days after", "d|flag"),
    ])
    # Dynamic boolean/integer mix via either
    add("shift bool either", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("use_bool", "field", 'row|"use_bool"'),
        ("flag", "is", "1|1"),
        ("n", "field", 'row|"n"'),
        ("off", "either", "use_bool|flag|n"),
        ("out", "days after", "d|off"),
    ])
    # Dynamic boolean/integer mix via smaller of (True vs 5 -> True is smaller, 0 vs False -> tie keeps first)
    add("shift bool smaller", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("flag", "is", "1|1"),
        ("n", "field", 'row|"n"'),
        ("off", "smaller of", "flag|n"),
        ("out", "days after", "d|off"),
    ])
    # Left plain None (day of month past end) vs right Held (precedence test)
    add("shift dom held", "row", "out", [
        ("m", "field", 'row|"m"'),
        ("k", "field", 'row|"k"'),
        ("d", "day of month", "m|k"),
        ("bad", "field", 'row|"bad"'),
        ("n", "held when", 'bad|5|"bad offset"'),
        ("out", "days after", "d|n"),
    ])
    # Left Held vs right Held / None
    add("shift two holds", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("n", "whole number field", 'row|"n"'),
        ("out", "days after", "d|n"),
    ])
    # Eager error (non-ISO read date) inside days after, wrapped in both(false, ...) and always(...)
    add("shift eager both", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"us"'),
        ("s", "days after", "d|1"),
        ("no", "is", "1|2"),
        ("out", "both", "no|s"),
    ])
    add("shift eager always", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"us"'),
        ("s", "days after", "d|1"),
        ("out", "always", "s"),
    ])
    # Ordinary hold from days after short-circuited by both/any of/either
    add("shift short both", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("n", "field", 'row|"n"'),
        ("s", "days after", "d|n"),
        ("f", "field", 'row|"f"'),
        ("out", "both", "f|s"),
    ])
    add("shift short any", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("n", "field", 'row|"n"'),
        ("s", "days after", "d|n"),
        ("f", "field", 'row|"f"'),
        ("out", "any of", "f|s"),
    ])
    add("shift lazy either", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("pick_bad", "field", 'row|"pick_bad"'),
        ("bad", "days after", "d|9999999"),
        ("good", "days after", "d|1"),
        ("out", "either", "pick_bad|bad|good"),
    ])
    # Composition with day before, month of, days between, is before, is whole number
    add("shift roundtrip", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("n", "field", 'row|"n"'),
        ("d1", "days after", "d|n"),
        ("d2", "day before", "d1"),
        ("out", "days between", "d|d2"),
    ])
    add("shift month", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("n", "field", 'row|"n"'),
        ("d1", "days after", "d|n"),
        ("out", "month of", "d1"),
    ])
    add("shift is whole", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("d1", "days after", "d|1"),
        ("out", "is whole number", "d1"),
    ])
    # Row construction containing a days after field:
    # - bare new row returns a row with a potentially held field -> SQL JSON refuses with NoSQL
    # - reading the field back via field(new row) projects cleanly with exact date or hold
    add("shift json row", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("n", "field", 'row|"n"'),
        ("due", "days after", "d|n"),
        ("out", "new row", '"due"|due'),
    ])
    add("shift row project", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("n", "field", 'row|"n"'),
        ("due", "days after", "d|n"),
        ("built", "new row", '"due"|due'),
        ("out", "field", 'built|"due"'),
    ])
    # Upstream plus overflow (no own sql reason) fed into days after must still emit non-NULL hold_reason
    add("shift plus overflow", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("x", "field", 'row|"x"'),
        ("n", "plus", "x|1"),
        ("out", "days after", "d|n"),
    ])
    # Sub-program helper called twice with different offsets
    add("add days helper", "day|offset", "out", [
        ("out", "days after", "day|offset"),
    ])
    add("shift helper twice", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("d1", "add days helper", "d|7"),
        ("out", "add days helper", "d1|30"),
    ])
    # Chains of 5 and 15 consecutive days after steps (BP1 linear-growth check)
    for k in (5, 15):
        chain_steps = [("raw", "field", 'row|"d"'), ("s0", "read date", 'raw|"iso"')]
        for i in range(1, k + 1):
            chain_steps.append((f"s{i}", "days after", f"s{i - 1}|1"))
        add(f"shift chain {k}", "row", f"s{k}", chain_steps)

    # Table-level (_TableSQL) programs: list, scalar table, groups
    add("due list", "rows", "out", [
        ("out", "each", "rows|shift parsed"),
    ])
    add("is due before cutoff", "row", "out", [
        ("raw", "field", 'row|"d"'),
        ("d", "read date", 'raw|"iso"'),
        ("n", "field", 'row|"n"'),
        ("due", "days after", "d|n"),
        ("cut", "read date", '"2024-03-01"|"iso"'),
        ("out", "is before", "due|cut"),
    ])
    add("count due before", "rows", "out", [
        ("kept", "keep", "rows|is due before cutoff"),
        ("out", "count", "kept"),
    ])
    add("earliest due", "rows", "out", [
        ("dues", "each", "rows|shift parsed"),
        ("out", "smallest of", "dues"),
    ])
    add("latest due", "rows", "out", [
        ("dues", "each", "rows|shift parsed"),
        ("out", "largest of", "dues"),
    ])
    add("team of", "row", "out", [
        ("out", "field", 'row|"team"'),
    ])
    add("latest due by team", "rows", "out", [
        ("by_team", "group", "rows|team of"),
        ("out", "each pile", "by_team|latest due"),
    ])
    # Mixed boolean list -> first of -> days after must refuse cleanly with NoSQL
    add("pick bool or int", "row", "out", [
        ("use_bool", "field", 'row|"use_bool"'),
        ("flag", "is", "1|1"),
        ("n", "field", 'row|"n"'),
        ("out", "either", "use_bool|flag|n"),
    ])
    add("first mixed offset", "rows", "out", [
        ("offs", "each", "rows|pick bool or int"),
        ("off", "first of", "offs"),
        ("d", "read date", '"2024-01-01"|"iso"'),
        ("out", "days after", "d|off"),
    ])
    return T


def _run_sql(T, prog, cols, rows, *, ddl=None, order_col=None, require_raw=True):
    con = sqlite3.connect(":memory:")
    try:
        if ddl is not None:
            con.execute(ddl)
        else:
            con.execute("CREATE TABLE t(%s)" % ", ".join('"%s"' % c for c in cols))
        if rows:
            ph = ", ".join("?" for _ in cols)
            con.executemany(
                "INSERT INTO t VALUES (%s)" % ph,
                [[r.get(c) for c in cols] for r in rows],
            )
        return cp.run_sql_table(con, "t", T, prog, SCOPE, require_raw=require_raw, order_col=order_col)
    finally:
        con.close()


class DaysAfterSQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = _make_lang()
        # Check whether Python's days_after already enforces PR 1242's whole-days-only guard.
        cls.py_holds_float = isinstance(dl.days_after(dt.date(2024, 1, 1), 1.5), dl.Held)

    def test_sql_kind_and_template_exist(self):
        self.assertEqual(cp.sql_kind(self.T, "shift parsed", SCOPE), "row")
        self.assertEqual(cp.sql_kind(self.T, "shift raw", SCOPE), "row")
        self.assertEqual(cp.sql_kind(self.T, "due list", SCOPE), "list")
        self.assertEqual(cp.sql_kind(self.T, "count due before", SCOPE), "table")
        self.assertEqual(cp.sql_kind(self.T, "earliest due", SCOPE), "table")
        self.assertEqual(cp.sql_kind(self.T, "latest due by team", SCOPE), "groups")

    def test_calendar_boundaries_and_overflow_4engine(self):
        cases = [
            # Ordinary & leap transitions
            ("2024-01-30", 2),
            ("2024-02-28", 1),
            ("2024-02-29", 1),
            ("2024-03-01", -1),
            ("2024-03-01", -2),
            ("2023-02-28", 1),
            ("2023-03-01", -1),
            # Year 300 century non-leap (SQLite 3.40.1 DATE() bug guard!)
            ("0300-02-28", 1),
            ("0300-03-01", -1),
            ("0300-02-27", 2),
            ("0300-03-02", -2),
            # Other century leap & non-leap rules (100, 200, 400, 1582, 1600, 1900, 2000, 2100, 2400)
            ("0100-02-28", 1),
            ("0200-02-28", 1),
            ("0400-02-28", 1),
            ("0400-02-29", 1),
            ("1582-10-04", 1),
            ("1582-10-15", -1),
            ("1600-02-28", 1),
            ("1900-02-28", 1),
            ("1900-03-01", -1),
            ("2000-02-28", 1),
            ("2000-03-01", -1),
            ("2100-02-28", 1),
            ("2400-02-28", 1),
            # Full-span endpoints & exact +/-1 boundaries
            ("0001-01-01", 0),
            ("0001-01-01", 1),
            ("0001-01-01", -1),
            ("0001-01-02", -1),
            ("0001-01-02", -2),
            ("0001-01-01", 3652058),
            ("0001-01-01", 3652059),
            ("9999-12-31", 0),
            ("9999-12-31", -1),
            ("9999-12-31", 1),
            ("9999-12-30", 1),
            ("9999-12-30", 2),
            ("9999-12-31", -3652058),
            ("9999-12-31", -3652059),
            # 64-bit integer extremes (must hold without int64 overflow)
            ("2024-01-01", 9223372036854775807),
            ("2024-01-01", -9223372036854775808),
            ("0001-01-01", -9223372036854775808),
            ("9999-12-31", 9223372036854775807),
            # Missing inputs
            (None, 5),
            ("2024-01-01", None),
            (None, None),
            ("2024-02-30", 1),
            (" 2024-02-29 ", 1),
        ]
        rows = [{"d": d, "n": n} for d, n in cases]
        sql_res = _run_sql(self.T, "shift parsed", ["d", "n"], rows)
        self.assertEqual(len(sql_res), len(rows))
        for row, got_sql in zip(rows, sql_res):
            got_py = _run_py3(self.T, "shift parsed", SCOPE, "row", row)
            self.assertEqual(_sql_row_expect(got_sql), _py_to_sql_expect(got_py), f"row={row!r}")

    def test_full_400_year_cycle_boundaries_and_span_in_sqlite(self):
        # Proleptic Gregorian calendar is strictly periodic modulo 400 years (146,097 days).
        # 1) Every single month start and month end across all 400 years (2000..2399) shifted by -1, 0, +1.
        # 2) Continuous 10,000-day consecutive span (1996-01-01..2023-05-18) covering leap/century-leap/non-leap transitions.
        con = sqlite3.connect(":memory:")
        try:
            b_cases = []
            for y in range(2000, 2400):
                for m in range(1, 13):
                    d_first = dt.date(y, m, 1)
                    d_last = (dt.date(y + 1, 1, 1) if m == 12 else dt.date(y, m + 1, 1)) - dt.timedelta(days=1)
                    for base in (d_first, d_last):
                        for off in (-1, 0, 1):
                            b_cases.append((len(b_cases), base.isoformat(), off, (base + dt.timedelta(days=off)).isoformat()))
            con.execute("CREATE TABLE tb(ord INTEGER PRIMARY KEY, d, n, want)")
            con.executemany("INSERT INTO tb VALUES (?, ?, ?, ?)", b_cases)
            sql_b = cp.to_sql(self.T, "shift parsed", SCOPE, "tb", order_col="ord")
            got_b = con.execute(sql_b).fetchall()
            self.assertEqual(len(got_b), len(b_cases))
            for (_, d_s, off, want), (ans, reason) in zip(b_cases, got_b):
                self.assertIsNone(reason, f"{d_s} + {off}")
                self.assertEqual(ans, want, f"{d_s} + {off}")

            con.execute(
                "CREATE TABLE ts AS "
                "WITH RECURSIVE seq(n) AS (SELECT 0 UNION ALL SELECT n + 1 FROM seq WHERE n < 10000) "
                "SELECT '1996-01-01' AS d, n FROM seq"
            )
            sql_s = cp.to_sql(self.T, "shift parsed", SCOPE, "ts", order_col="n")
            cur_d = dt.date(1996, 1, 1)
            one = dt.timedelta(days=1)
            count = 0
            for ans, reason in con.execute(sql_s):
                self.assertIsNone(reason)
                self.assertEqual(ans, cur_d.isoformat())
                cur_d += one
                count += 1
            self.assertEqual(count, 10001)
        finally:
            con.close()

    def test_strict_whole_days_rejects_floats_text_blobs_and_bools(self):
        # Non-integer offsets: floats (including whole-valued 1.0, -0.0, inf), strings, blobs
        bad_offsets = [1.5, -1.5, 1.0, 0.0, -0.0, float("inf"), float("-inf"), "1", "0", "", " 1 ", b"1"]
        rows = [{"d": "2024-01-01", "n": n} for n in bad_offsets]
        sql_res = _run_sql(self.T, "shift parsed", ["d", "n"], rows)
        for row, (ans, reason) in zip(rows, sql_res):
            self.assertIsNone(ans, f"SQL must hold non-integer offset {row['n']!r}")
            self.assertEqual(reason, "days after needs a whole number of days", f"row={row!r}")
            if self.py_holds_float:
                got_py = _run_py3(self.T, "shift parsed", SCOPE, "row", row)
                self.assertEqual(_sql_row_expect((ans, reason)), _py_to_sql_expect(got_py), f"row={row!r}")

        # Constant boolean expression offset (`1 is 1`)
        sql_bc = _run_sql(self.T, "shift bool const", ["d"], [{"d": "2024-01-01"}, {"d": "bad"}])
        self.assertEqual(sql_bc[0], (None, "days after needs a whole number of days"))
        self.assertIsNone(sql_bc[1][0])
        self.assertIn("bad", sql_bc[1][1])
        if self.py_holds_float:
            for r, g in zip([{"d": "2024-01-01"}, {"d": "bad"}], sql_bc):
                self.assertEqual(_sql_row_expect(g), _py_to_sql_expect(_run_py3(self.T, "shift bool const", SCOPE, "row", r)))

        # Dynamic boolean vs integer via either
        e_rows = [
            {"d": "2024-01-01", "use_bool": 1, "n": 5},
            {"d": "2024-01-01", "use_bool": 0, "n": 5},
            {"d": "2024-01-01", "use_bool": 0, "n": 1.5},
        ]
        sql_be = _run_sql(self.T, "shift bool either", ["d", "use_bool", "n"], e_rows)
        self.assertEqual(sql_be[0], (None, "days after needs a whole number of days"))
        self.assertEqual(sql_be[1], ("2024-01-06", None))
        self.assertEqual(sql_be[2], (None, "days after needs a whole number of days"))
        if self.py_holds_float:
            for r, g in zip(e_rows, sql_be):
                self.assertEqual(_sql_row_expect(g), _py_to_sql_expect(_run_py3(self.T, "shift bool either", SCOPE, "row", r)))

        # Dynamic boolean vs integer via smaller of (True <= 5 picks True -> hold; True vs 0 picks 0 -> valid!)
        s_rows = [
            {"d": "2024-01-01", "n": 5},
            {"d": "2024-01-01", "n": 1},
            {"d": "2024-01-01", "n": 0},
        ]
        sql_bs = _run_sql(self.T, "shift bool smaller", ["d", "n"], s_rows)
        self.assertEqual(sql_bs[0], (None, "days after needs a whole number of days"))
        self.assertEqual(sql_bs[1], (None, "days after needs a whole number of days"))
        self.assertEqual(sql_bs[2], ("2024-01-01", None))
        if self.py_holds_float:
            for r, g in zip(s_rows, sql_bs):
                self.assertEqual(_sql_row_expect(g), _py_to_sql_expect(_run_py3(self.T, "shift bool smaller", SCOPE, "row", r)))

        # Mixed boolean list in _TableSQL refuses cleanly with NoSQL rather than silently coercing bool
        with self.assertRaises(cp.NoSQL):
            cp.to_sql(self.T, "first mixed offset", SCOPE, "t")

    def test_raw_invalid_dates_hold_without_coercion(self):
        bad_days = [
            "", "2024-02-30", "1900-02-29", "0300-02-29", "0000-01-01",
            "2024-1-1", " 2024-01-01 ", "2024-01-01\x00", "2024-01-01\x00x",
            "not-a-date", 20240101, 1.5, b"2024-01-01",
        ]
        rows = [{"d": d, "n": 1} for d in bad_days] + [{"d": "2024-02-28", "n": 1}]
        sql_res = _run_sql(self.T, "shift raw", ["d", "n"], rows)
        for row, (ans, reason) in zip(rows[:-1], sql_res[:-1]):
            self.assertIsNone(ans, f"raw bad day must hold: {row['d']!r}")
            self.assertIsNotNone(reason)
            self.assertIn("is not a day", reason)
        self.assertEqual(sql_res[-1], ("2024-02-29", None))

    def test_held2_precedence_and_eager_errors(self):
        # day_of_month('2024-02', 30) is plain None (not Held); even with right Held, left None wins!
        dom_rows = [
            {"m": "2024-02", "k": 30, "bad": 1},   # left plain None, right Held -> 'nothing on one side of days after'
            {"m": "2024-13", "k": 1, "bad": 1},    # left Held, right Held -> left Held reason wins
            {"m": "2024-02", "k": 29, "bad": 1},   # left valid date, right Held -> 'bad offset'
            {"m": "2024-02", "k": 29, "bad": 0},   # both valid -> 2024-03-05
        ]
        sql_dom = _run_sql(self.T, "shift dom held", ["m", "k", "bad"], dom_rows)
        for row, got_sql in zip(dom_rows, sql_dom):
            got_py = _run_py3(self.T, "shift dom held", SCOPE, "row", row)
            self.assertEqual(_sql_row_expect(got_sql), _py_to_sql_expect(got_py), f"row={row!r}")

        # Two holds: read_date (left) vs whole_number_field (right)
        th_rows = [
            {"d": "bad", "n": "bad"},
            {"d": "2024-01-01", "n": "bad"},
            {"d": "2024-01-01", "n": None},
            {"d": "2024-01-01", "n": 10},
        ]
        sql_th = _run_sql(self.T, "shift two holds", ["d", "n"], th_rows)
        for row, got_sql in zip(th_rows, sql_th):
            got_py = _run_py3(self.T, "shift two holds", SCOPE, "row", row)
            self.assertEqual(_sql_row_expect(got_sql), _py_to_sql_expect(got_py), f"row={row!r}")

        # Eager non-ISO date error survives both(False, ...) and always(...)
        eb = _run_sql(self.T, "shift eager both", ["d"], [{"d": "01/02/2024"}])
        self.assertEqual(eb, [(None, "SQL cannot read date form us")])
        ea = _run_sql(self.T, "shift eager always", ["d"], [{"d": "01/02/2024"}])
        self.assertEqual(ea, [(None, "SQL cannot read date form us")])

    def test_short_circuit_lazy_compositions_and_json(self):
        # both(False, overflow_days_after) -> False (0); both(True, overflow_days_after) -> Held
        b_rows = [
            {"d": "9999-12-31", "n": 1, "f": 0},
            {"d": "9999-12-31", "n": 1, "f": 1},
            {"d": "2024-01-01", "n": 1, "f": 1},
        ]
        for prog in ("shift short both", "shift short any"):
            sql_res = _run_sql(self.T, prog, ["d", "n", "f"], b_rows)
            for row, got_sql in zip(b_rows, sql_res):
                got_py = _run_py3(self.T, prog, SCOPE, "row", row)
                self.assertEqual(_sql_row_expect(got_sql), _py_to_sql_expect(got_py), f"{prog} row={row!r}")

        # Lazy either: untaken overflow branch must not poison taken branch
        l_rows = [
            {"d": "2024-01-01", "pick_bad": 0},
            {"d": "2024-01-01", "pick_bad": 1},
        ]
        sql_l = _run_sql(self.T, "shift lazy either", ["d", "pick_bad"], l_rows)
        for row, got_sql in zip(l_rows, sql_l):
            got_py = _run_py3(self.T, "shift lazy either", SCOPE, "row", row)
            self.assertEqual(_sql_row_expect(got_sql), _py_to_sql_expect(got_py), f"row={row!r}")

        # Round-trip composition (days after -> day before -> days between) and month of and is whole number
        rt_rows = [{"d": "2024-02-28", "n": 5}, {"d": "0300-02-28", "n": 2}, {"d": "0001-01-01", "n": 0}]
        for prog in ("shift roundtrip", "shift month"):
            sql_res = _run_sql(self.T, prog, ["d", "n"], rt_rows)
            for row, got_sql in zip(rt_rows, sql_res):
                got_py = _run_py3(self.T, prog, SCOPE, "row", row)
                self.assertEqual(_sql_row_expect(got_sql), _py_to_sql_expect(got_py), f"{prog} row={row!r}")

        iw = _run_sql(self.T, "shift is whole", ["d"], [{"d": "2024-01-01"}, {"d": "9999-12-31"}])
        self.assertEqual(iw, [(0,), (0,)])

        # Row construction: bare JSON refuses a potentially held field; projecting the field back matches 4 engines
        with self.assertRaises(cp.NoSQL):
            cp.to_sql(self.T, "shift json row", SCOPE, "t")
        j_rows = [{"d": "2024-02-28", "n": 2}, {"d": "9999-12-31", "n": 1}]
        sql_rp = _run_sql(self.T, "shift row project", ["d", "n"], j_rows)
        for row, got_sql in zip(j_rows, sql_rp):
            got_py = _run_py3(self.T, "shift row project", SCOPE, "row", row)
            self.assertEqual(_sql_row_expect(got_sql), _py_to_sql_expect(got_py), f"row={row!r}")

        # Upstream plus overflow (no own sql reason) still yields a non-NULL hold_reason through days after
        po_rows = [{"d": "2024-01-01", "x": 9223372036854775807}, {"d": "2024-01-01", "x": 5}]
        sql_po = _run_sql(self.T, "shift plus overflow", ["d", "x"], po_rows)
        self.assertIsNone(sql_po[0][0])
        self.assertIsNotNone(sql_po[0][1])
        self.assertEqual(sql_po[1], ("2024-01-07", None))

        # Helper sub-program called twice with distinct offsets
        h_rows = [{"d": "2024-02-20"}, {"d": "9999-12-01"}]
        sql_h = _run_sql(self.T, "shift helper twice", ["d"], h_rows)
        for row, got_sql in zip(h_rows, sql_h):
            got_py = _run_py3(self.T, "shift helper twice", SCOPE, "row", row)
            self.assertEqual(_sql_row_expect(got_sql), _py_to_sql_expect(got_py), f"row={row!r}")

        # Constant literals (-1, 0, 30)
        for prog in ("shift lit neg1", "shift lit zero", "shift lit 30"):
            c_rows = [{"d": "0300-03-01"}, {"d": "0001-01-01"}, {"d": "9999-12-31"}]
            sql_c = _run_sql(self.T, prog, ["d"], c_rows)
            for row, got_sql in zip(c_rows, sql_c):
                got_py = _run_py3(self.T, prog, SCOPE, "row", row)
                self.assertEqual(_sql_row_expect(got_sql), _py_to_sql_expect(got_py), f"{prog} row={row!r}")

    def test_chained_sql_size_is_linear_bp1(self):
        sql5 = cp.to_sql(self.T, "shift chain 5", SCOPE, "t")
        sql15 = cp.to_sql(self.T, "shift chain 15", SCOPE, "t")
        # 3x steps must grow linearly (<= 3.5x size), proving zero exponential blowup.
        self.assertLess(len(sql15), int(len(sql5) * 3.5), f"non-linear growth: 5->{len(sql5)}, 15->{len(sql15)}")
        res = _run_sql(self.T, "shift chain 15", ["d"], [{"d": "2024-02-20"}, {"d": "9999-12-20"}])
        self.assertEqual(res[0], ("2024-03-06", None))
        self.assertEqual(res[1], (None, "no day 1 days after 9999-12-31"))

    def test_table_list_and_group_sql_4engine(self):
        rows = [
            {"team": "A", "d": "2024-02-20", "n": 5},   # 2024-02-25 (< cutoff)
            {"team": "A", "d": "2024-02-28", "n": 2},   # 2024-03-01 (not < cutoff)
            {"team": "B", "d": "2024-02-25", "n": 3},   # 2024-02-28 (< cutoff)
            {"team": "B", "d": "0300-02-28", "n": 1},   # 0300-03-01 (< cutoff)
        ]
        # due list (list)
        py_list = _run_py3(self.T, "due list", SCOPE, "rows", rows)
        sql_list = _run_sql(self.T, "due list", ["team", "d", "n"], rows)
        self.assertEqual([_sql_row_expect(r) for r in sql_list], [_py_to_sql_expect(x) for x in py_list])

        # count due before (table, also with a held row which keep drops as false)
        rows_with_hold = rows + [{"team": "C", "d": "9999-12-31", "n": 1}]
        py_cnt = _run_py3(self.T, "count due before", SCOPE, "rows", rows_with_hold)
        sql_cnt = _run_sql(self.T, "count due before", ["team", "d", "n"], rows_with_hold)
        self.assertEqual(sql_cnt[0][0], py_cnt)

        # earliest due / latest due (table, valid and with held row)
        for prog in ("earliest due", "latest due"):
            py_v = _run_py3(self.T, prog, SCOPE, "rows", rows)
            sql_v = _run_sql(self.T, prog, ["team", "d", "n"], rows)
            self.assertEqual(_sql_row_expect(sql_v[0]), _py_to_sql_expect(py_v))

            py_h = _run_py3(self.T, prog, SCOPE, "rows", rows_with_hold)
            sql_h = _run_sql(self.T, prog, ["team", "d", "n"], rows_with_hold)
            self.assertEqual(_sql_row_expect(sql_h[0]), _py_to_sql_expect(py_h))

        # latest due by team (groups, including one held group leaving other groups intact)
        py_g = _run_py3(self.T, "latest due by team", SCOPE, "rows", rows_with_hold)
        sql_g = _run_sql(self.T, "latest due by team", ["team", "d", "n"], rows_with_hold)
        got_g = {k: ("held", r) if (v is None and r is not None) else ("ok", v) for k, _kh, v, r in sql_g}
        want_g = {k: _py_to_sql_expect(v) for k, v in py_g.items()}
        self.assertEqual(got_g, want_g)

    def test_strict_any_collation_and_load_sql(self):
        # STRICT ANY table with explicit order_col and COLLATE NOCASE/RTRIM columns
        ddl = "CREATE TABLE t(ord INTEGER PRIMARY KEY, d ANY, n ANY) STRICT"
        rows = [
            {"ord": 1, "d": "0300-02-28", "n": 1},
            {"ord": 2, "d": "2024-02-29", "n": 365},
            {"ord": 3, "d": "2024-02-29", "n": 1.5},
        ]
        res = _run_sql(self.T, "shift parsed", ["ord", "d", "n"], rows, ddl=ddl, order_col="ord")
        self.assertEqual(res, [
            ("0300-03-01", None),
            ("2025-02-28", None),
            (None, "days after needs a whole number of days"),
        ])

        # COLLATE NOCASE / RTRIM columns must stay exact
        for coll in ("NOCASE", "RTRIM"):
            ddl_c = f"CREATE TABLE t(d COLLATE {coll}, n)"
            got_c = _run_sql(
                self.T, "shift raw", ["d", "n"],
                [{"d": "2024-02-28", "n": 1}, {"d": "2024-02-28 ", "n": 1}],
                ddl=ddl_c,
            )
            self.assertEqual(got_c[0], ("2024-02-29", None))
            self.assertIsNone(got_c[1][0])
            self.assertIn("is not a day", got_c[1][1])

        # run_sql_rows direct Python-record staging
        got_rr = cp.run_sql_rows(
            self.T, "shift parsed", SCOPE,
            [{"d": "0300-02-28", "n": 1}, {"d": "2024-01-01", "n": 1.5}],
        )
        self.assertEqual(got_rr, [
            ("0300-03-01", None),
            (None, "days after needs a whole number of days"),
        ])

        # load_sql with primary key ordering
        con = sqlite3.connect(":memory:")
        try:
            con.execute("CREATE TABLE t(id TEXT PRIMARY KEY, d, n)")
            con.executemany(
                "INSERT INTO t VALUES (?, ?, ?)",
                [("b", "2024-02-28", 1), ("a", "0300-02-28", 1)],
            )
            q = cp.load_sql(con, self.T, "shift parsed", SCOPE, "t")
            self.assertEqual(con.execute(q).fetchall(), [("0300-03-01", None), ("2024-02-29", None)])
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
