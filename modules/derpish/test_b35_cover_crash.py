#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Regressions for B35 cover crash (counts as cover phantom column) and day-of-month / month SQLite-Python parity."""
import datetime as dt
import os
from functools import lru_cache
import sqlite3
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp
import derpish as dl


def _exec_standalone(T, program, scope):
    ns = {}
    exec(cp.to_python(T, program, scope), ns)
    return ns["answer"]


def _norm_py(v):
    if type(v).__name__ == "Held" and hasattr(v, "note") and hasattr(v, "kind"):
        return ("held", v.note)
    if isinstance(v, dt.date):
        return ("val", v.isoformat())
    if isinstance(v, bool):
        return ("val", 1 if v else 0)
    return ("val", v)


def _norm_sql_row(row):
    if len(row) == 2:
        val, reason = row
        if reason is not None:
            return ("held", reason)
        return ("val", val)
    return ("val", row[0])


@lru_cache(maxsize=8)
def _python_paths(T, program, scope):
    # The fixture program stays fixed across the input grid.
    return cp.load_python(T, program, scope), _exec_standalone(T, program, scope)


def _run_py3(T, program, scope, arg_name, value):
    interp = dl.run(T, program, scope, {arg_name: value})
    load, standalone_fn = _python_paths(T, program, scope)
    loaded, standalone = load(value), standalone_fn(value)
    n1, n2, n3 = _norm_py(interp), _norm_py(loaded), _norm_py(standalone)
    assert n1[0] == n2[0] == n3[0] and (n1[0] == "held" or n1 == n2 == n3), (
        f"Python 3-way mismatch on {program} ({scope}) for {value!r}: {n1!r}, {n2!r}, {n3!r}"
    )
    return n1


def _run_sql(T, program, scope, cols, rows, table="t_rows"):
    con = sqlite3.connect(":memory:")
    try:
        con.execute("CREATE TABLE %s(%s)" % (table, ", ".join('"%s"' % c for c in cols)))
        con.executemany(
            "INSERT INTO %s VALUES (%s)" % (table, ", ".join("?" for _ in cols)),
            [[r.get(c) for c in cols] for r in rows],
        )
        sql = cp.checked_sql(con, table, T, program, scope, require_raw=False)
        out = con.execute(sql).fetchall()
        return sql, out
    finally:
        con.close()


class TestB35CoverCrashAndMonths(unittest.TestCase):
    def test_counts_as_cover_real_roster_no_phantom_it_column(self):
        """counts as cover (always(it)) compiles and runs on real Gearwell roster tables without src."it"."""
        T = dl.Language(packs=["healthcare"])
        scope = "healthcare/gearwell/roster"
        roster_cols = ["maintenance_type", "eligibility_start", "eligibility_end", "death_date"]
        roster_rows = [
            {"maintenance_type": "021", "eligibility_start": "2024-01-01", "eligibility_end": "2024-12-31", "death_date": ""},
            {"maintenance_type": "001", "eligibility_start": "2025-02-01", "eligibility_end": "9999-12-31", "death_date": None},
            {"maintenance_type": "", "eligibility_start": None, "eligibility_end": None, "death_date": ""},
        ]

        sql, sql_rows = _run_sql(T, "counts as cover", scope, roster_cols, roster_rows, table="roster")
        self.assertNotIn('src."it"', sql)
        self.assertEqual([r[0] for r in sql_rows], [1, 1, 1])

        # Also verify load_sql on the same real roster table
        con = sqlite3.connect(":memory:")
        try:
            con.execute("CREATE TABLE roster(maintenance_type TEXT, eligibility_start TEXT, eligibility_end TEXT, death_date TEXT)")
            con.executemany(
                "INSERT INTO roster VALUES (?, ?, ?, ?)",
                [[r[c] for c in roster_cols] for r in roster_rows],
            )
            loaded_sql = cp.load_sql(con, T, "counts as cover", scope, "roster")
            self.assertIsInstance(loaded_sql, str, loaded_sql)
            self.assertNotIn('src."it"', loaded_sql)
            self.assertEqual([r[0] for r in con.execute(loaded_sql).fetchall()], [1, 1, 1])
        finally:
            con.close()

        # Verify 3-way Python parity
        for row in roster_rows:
            self.assertEqual(_run_py3(T, "counts as cover", scope, "it", row), ("val", 1))

    def test_counts_as_cover_inside_table_sql_and_eager_always(self):
        """always(row) compiles inside _TableSQL (each/count where) and always resolves ordinary ISO holds."""
        T = dl.Language(packs=["healthcare"])
        sc = "healthcare/gearwell/roster"
        T.programs[("count cover rows", sc)] = dict(
            program="count cover rows", scope=sc, takes="rows", gives="answer",
            says="count cover rows of {1}", about="count cover", source="B35",
        )
        T.steps[("count cover rows", sc)] = [
            dict(program="count cover rows", scope=sc, step="1", name="answer", word="count where", args="rows|counts as cover"),
        ]
        T.programs[("each cover flag", sc)] = dict(
            program="each cover flag", scope=sc, takes="rows", gives="answer",
            says="each cover flag of {1}", about="each cover", source="B35",
        )
        T.steps[("each cover flag", sc)] = [
            dict(program="each cover flag", scope=sc, step="1", name="answer", word="each", args="rows|counts as cover"),
        ]
        T.programs[("always after bad date", sc)] = dict(
            program="always after bad date", scope=sc, takes="row", gives="answer",
            says="always after bad date of {1}", about="eager hold", source="B35",
        )
        T.steps[("always after bad date", sc)] = [
            dict(program="always after bad date", scope=sc, step="1", name="raw", word="field", args='row|"d"'),
            dict(program="always after bad date", scope=sc, step="2", name="parsed", word="read date", args='raw|"iso"'),
            dict(program="always after bad date", scope=sc, step="3", name="answer", word="always", args="parsed"),
        ]

        rows = [
            {"eligibility_start": "2024-01-01"},
            {"eligibility_start": "2025-03-15"},
            {"eligibility_start": None},
        ]
        con = sqlite3.connect(":memory:")
        try:
            con.execute("CREATE TABLE roster(eligibility_start TEXT)")
            con.executemany("INSERT INTO roster VALUES (?)", [(r["eligibility_start"],) for r in rows])
            got_cnt = cp.run_sql_table(con, "roster", T, "count cover rows", sc, require_raw=False)
            self.assertEqual(got_cnt[0][0], 3)
            self.assertEqual(_run_py3(T, "count cover rows", sc, "rows", rows), ("val", 3))

            got_each = cp.run_sql_table(con, "roster", T, "each cover flag", sc, require_raw=False)
            self.assertEqual([r[0] for r in got_each], [1, 1, 1])
            self.assertEqual(dl.run(T, "each cover flag", sc, {"rows": rows}), [True, True, True])
        finally:
            con.close()

        # Invalid ISO input is an ordinary hold, resolved by always.
        _sql, eager_out = _run_sql(T, "always after bad date", sc, ["d"], [{"d": "2024-01-01"}, {"d": "not-a-date"}])
        self.assertEqual(_norm_sql_row(eager_out[0]), ("val", 1))
        self.assertEqual(_norm_sql_row(eager_out[1]), ("val", 1))

    def test_day_of_month_exhaustive_month_ends_and_leap_years_4engine(self):
        """day of month matches across all 4 engines for 28/29/30/31 month-ends, leap/non-leap centuries, 0001..9999."""
        T = dl.Language()
        sc = "calendar"
        T.programs[("dom pair", sc)] = dict(
            program="dom pair", scope=sc, takes="row", gives="answer",
            says="dom pair of {1}", about="dom test", source="B35",
        )
        T.steps[("dom pair", sc)] = [
            dict(program="dom pair", scope=sc, step="1", name="m", word="field", args='row|"m"'),
            dict(program="dom pair", scope=sc, step="2", name="n", word="field", args='row|"n"'),
            dict(program="dom pair", scope=sc, step="3", name="answer", word="day of month", args="m|n"),
        ]

        rows = []
        # Full 28/29/30/31 + leap-year + century-year + year-range boundary matrix
        for year in (1, 1900, 2000, 2024, 2025, 2100, 2400, 9999):
            for month in range(1, 13):
                for fmt_m in ("%04d-%02d" % (year, month), "%d-%d" % (year, month), " %04d-%02d " % (year, month)):
                    for day in (1, 28, 29, 30, 31, 32):
                        if fmt_m != "%04d-%02d" % (year, month) and month not in (2, 4, 12):
                            continue
                        rows.append({"m": fmt_m, "n": day})

        # Whitespace, floats, and adversarial/invalid inputs
        rows.extend([
            {"m": "\t2024-2\r\n", "n": 29},
            {"m": " 2025-2 ", "n": 29},
            {"m": " 2026-03 ", "n": 15.9},
            {"m": "2026-04", "n": 30.9},
            {"m": "2026-04", "n": 31.0},
            {"m": "2026-03", "n": 1e308},
            {"m": "2026-00", "n": 1},
            {"m": "2026-13", "n": 1},
            {"m": "0000-01", "n": 1},
            {"m": "10000-01", "n": 1},
            {"m": "2026-01-15", "n": 1},
            {"m": "", "n": 1},
            {"m": None, "n": 1},
            {"m": 202601, "n": 1},
            {"m": b"2026-01", "n": 1},
            {"m": "2026-01\x00", "n": 1},
            {"m": "+2026-01", "n": 1},
            {"m": "20_26-01", "n": 1},
            {"m": "\uff12\uff10\uff12\uff16-01", "n": 1},
            {"m": "2026-03", "n": 0},
            {"m": "2026-03", "n": -5},
            {"m": "2026-03", "n": 0.5},
            {"m": "2026-03", "n": None},
            {"m": "2026-03", "n": "15"},
            {"m": "2026-03", "n": b"15"},
            {"m": "2026-03", "n": float("inf")},
            {"m": "2026-03", "n": float("-inf")},
        ])

        _sql, sql_out = _run_sql(T, "dom pair", sc, ["m", "n"], rows)
        self.assertEqual(len(sql_out), len(rows))
        # Ensure hold_reason column is always emitted (len == 2)
        self.assertTrue(all(len(r) == 2 for r in sql_out))

        for row, srow in zip(rows, sql_out):
            py_res = _run_py3(T, "dom pair", sc, "row", row)
            sql_res = _norm_sql_row(srow)
            self.assertEqual(py_res[0], sql_res[0], f"status mismatch on {row!r}: py={py_res!r}, sql={sql_res!r}")
            if py_res[0] == "val":
                self.assertEqual(py_res[1], sql_res[1], f"value mismatch on {row!r}: py={py_res!r}, sql={sql_res!r}")
            else:
                self.assertTrue(sql_res[1], f"empty hold_reason on {row!r}")
                if row["m"] == "2026-01\x00":
                    self.assertIn("\\x00", sql_res[1])

        # Also verify Python bool day number holds cleanly (SQLite stores bool as int 1/0)
        self.assertEqual(_run_py3(T, "dom pair", sc, "row", {"m": "2026-03", "n": True})[0], "held")
        self.assertEqual(_run_py3(T, "dom pair", sc, "row", {"m": "2026-03", "n": False})[0], "held")

        # Fixed-expectation contract (PR 1090 review fold): numeric string day numbers succeed across
        # Python and SQLite, while malformed / non-ASCII / out-of-range strings hold with a reason.
        fixed_cases = [
            ({"m": "2024-02", "n": "1"}, ("val", "2024-02-01")),
            ({"m": "2024-02", "n": " 15 "}, ("val", "2024-02-15")),
            ({"m": "2024-02", "n": "\t29\n"}, ("val", "2024-02-29")),
            ({"m": "2024-02", "n": "+1"}, ("val", "2024-02-01")),
            ({"m": "2024-02", "n": "01"}, ("val", "2024-02-01")),
            ({"m": "2024-02", "n": "30"}, ("val", None)),
            ({"m": "2025-02", "n": "29"}, ("val", None)),
            ({"m": "2024-02", "n": "0"}, ("held", None)),
            ({"m": "2024-02", "n": "-1"}, ("held", None)),
            ({"m": "2024-02", "n": "abc"}, ("held", None)),
            ({"m": "2024-02", "n": "1.5"}, ("held", None)),
            ({"m": "2024-02", "n": "1x"}, ("held", None)),
            ({"m": "2024-02", "n": ""}, ("held", None)),
            ({"m": "2024-02", "n": "1\x00"}, ("held", None)),
            ({"m": "2024-02", "n": "\u0661"}, ("held", None)),  # Arabic-Indic digit
            # Oversized numeric strings exceeding Python's default 4,300-digit int-conversion limit (PR 1090 review fold)
            ({"m": "2024-02", "n": "0" * 5000 + "1"}, ("val", "2024-02-01")),
            ({"m": "2024-02", "n": "+" + "0" * 5000 + "29"}, ("val", "2024-02-29")),
            ({"m": "2025-02", "n": "0" * 5000 + "29"}, ("val", None)),
            ({"m": "2024-02", "n": "9" * 5000}, ("val", None)),
            ({"m": "2024-02", "n": "+" + "9" * 5000}, ("val", None)),
            ({"m": "2024-02", "n": "0" * 5000}, ("held", None)),
            ({"m": "2024-02", "n": "-" + "0" * 5000}, ("held", None)),
            ({"m": "2024-02", "n": "-" + "0" * 5000 + "1"}, ("held", None)),
            ({"m": "2024-02", "n": "-" + "9" * 5000}, ("held", None)),
            ({"m": "2024-13", "n": "9" * 5000}, ("held", None)),
        ]
        _sql_f, fixed_sql_out = _run_sql(T, "dom pair", sc, ["m", "n"], [r for r, _ in fixed_cases])
        for (row, want), srow in zip(fixed_cases, fixed_sql_out):
            py_res = _run_py3(T, "dom pair", sc, "row", row)
            sql_res = _norm_sql_row(srow)
            self.assertEqual(py_res[0], want[0], (row, py_res, want))
            self.assertEqual(sql_res[0], want[0], (row, sql_res, want))
            if want[0] == "val":
                self.assertEqual(py_res[1], want[1], (row, py_res, want))
                self.assertEqual(sql_res[1], want[1], (row, sql_res, want))
            else:
                self.assertTrue(sql_res[1], (row, sql_res))

    def test_month_of_and_gearwell_member_months_4engine(self):
        """day of row, month of row (healthcare/gearwell/member months), and direct month of match Python 100%."""
        T = dl.Language(packs=["healthcare"])
        scope = "healthcare/gearwell/member months"
        month_rows = [
            {"month": "2026-03"},
            {"month": " 2026-03 "},
            {"month": "2026-3"},
            {"month": "\t2024-2\n"},
            {"month": "0001-1"},
            {"month": "9999-12"},
            {"month": "2026-00"},
            {"month": "2026-13"},
            {"month": "2026-01-15"},
            {"month": ""},
            {"month": None},
            {"month": 202601},
            {"month": b"2026-01"},
            {"month": "0000-01"},
            {"month": "2026-01\x00"},
        ]

        for prog in ("day of row", "month of row"):
            _sql, sql_out = _run_sql(T, prog, scope, ["month"], month_rows)
            self.assertTrue(all(len(r) == 2 for r in sql_out), prog)
            for row, srow in zip(month_rows, sql_out):
                py_res = _run_py3(T, prog, scope, "row", row)
                sql_res = _norm_sql_row(srow)
                self.assertEqual(py_res[0], sql_res[0], f"{prog} status mismatch on {row!r}: py={py_res!r} sql={sql_res!r}")
                if py_res[0] == "val":
                    self.assertEqual(py_res[1], sql_res[1], f"{prog} val mismatch on {row!r}")
                else:
                    self.assertTrue(sql_res[1], f"{prog} missing hold_reason on {row!r}")

        # month of(day of month(m, n)) when day is past month-end (plain blank None -> Held "no day to take the month of")
        T2 = dl.Language()
        sc2 = "calendar"
        T2.programs[("month of dom", sc2)] = dict(
            program="month of dom", scope=sc2, takes="row", gives="answer",
            says="month of dom of {1}", about="month of dom", source="B35",
        )
        T2.steps[("month of dom", sc2)] = [
            dict(program="month of dom", scope=sc2, step="1", name="m", word="field", args='row|"m"'),
            dict(program="month of dom", scope=sc2, step="2", name="n", word="field", args='row|"n"'),
            dict(program="month of dom", scope=sc2, step="3", name="d", word="day of month", args="m|n"),
            dict(program="month of dom", scope=sc2, step="4", name="answer", word="month of", args="d"),
        ]
        chain_rows = [
            {"m": "2024-02", "n": 29},  # leap -> 2024-02
            {"m": "2025-02", "n": 29},  # non-leap -> dom=None -> month of=Held
            {"m": "2000-02", "n": 29},  # leap century -> 2000-02
            {"m": "1900-02", "n": 29},  # non-leap century -> dom=None -> month of=Held
            {"m": "2026-04", "n": 30},  # 30-day month -> 2026-04
            {"m": "2026-04", "n": 31},  # past end -> dom=None -> month of=Held
            {"m": "2026-01", "n": 31},  # 31-day month -> 2026-01
            {"m": "2026-00", "n": 1},   # bad month -> dom=Held -> month of=Held (original reason)
        ]
        _sql, chain_out = _run_sql(T2, "month of dom", sc2, ["m", "n"], chain_rows)
        for row, srow in zip(chain_rows, chain_out):
            py_res = _run_py3(T2, "month of dom", sc2, "row", row)
            sql_res = _norm_sql_row(srow)
            self.assertEqual(py_res[0], sql_res[0], (row, py_res, sql_res))
            if py_res[0] == "val":
                self.assertEqual(py_res[1], sql_res[1], (row, py_res, sql_res))
            else:
                self.assertTrue(sql_res[1], (row, sql_res))

        # Direct month of on raw column: valid Gregorian dates pass, invalid dates / NULL / non-text hold with reason
        T2.programs[("raw month of", sc2)] = dict(
            program="raw month of", scope=sc2, takes="row", gives="answer",
            says="raw month of of {1}", about="raw month of", source="B35",
        )
        T2.steps[("raw month of", sc2)] = [
            dict(program="raw month of", scope=sc2, step="1", name="d", word="field", args='row|"d"'),
            dict(program="raw month of", scope=sc2, step="2", name="answer", word="month of", args="d"),
        ]
        raw_cases = [
            ("2024-02-29", ("val", "2024-02")),
            ("2000-02-29", ("val", "2000-02")),
            ("2026-04-30", ("val", "2026-04")),
            ("2026-01-31", ("val", "2026-01")),
            ("0001-01-01", ("val", "0001-01")),
            ("9999-12-31", ("val", "9999-12")),
            ("2025-02-29", ("held", None)),
            ("1900-02-29", ("held", None)),
            ("2026-04-31", ("held", None)),
            ("2026-00-01", ("held", None)),
            ("2026-13-01", ("held", None)),
            ("not-a-date", ("held", None)),
            ("", ("held", None)),
            (None, ("held", None)),
            (20260101, ("held", None)),
            (b"2026-01-01", ("held", None)),
            ("2026-01-01\x00", ("held", None)),
        ]
        _sql, raw_out = _run_sql(T2, "raw month of", sc2, ["d"], [{"d": v} for v, _ in raw_cases])
        for (val, want), srow in zip(raw_cases, raw_out):
            sql_res = _norm_sql_row(srow)
            self.assertEqual(sql_res[0], want[0], (val, sql_res, want))
            if want[0] == "val":
                self.assertEqual(sql_res[1], want[1], (val, sql_res, want))
                py_res = _run_py3(T2, "raw month of", sc2, "row", {"d": dt.date.fromisoformat(val)})
                self.assertEqual(py_res, want)
            else:
                self.assertTrue(sql_res[1], (val, sql_res))
                py_res = _run_py3(T2, "raw month of", sc2, "row", {"d": val})
                self.assertEqual(py_res[0], "held", (val, py_res))

    def test_frozen_core_words_and_t1_t10_clean(self):
        T = dl.Language(packs=["healthcare"])
        self.assertEqual(len(dl.Language().words), 132)
        fails = [(tid, msg) for tid, ok_flag, msg in dl.check(T) if not ok_flag]
        self.assertEqual(fails, [], fails)


if __name__ == "__main__":
    unittest.main()
