#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""C93 K05/K17: `day of month` holds a fractional day instead of truncating it, the same way in the interpreter,
compiled Python, compiled SQLite and the bare SQL template row; and a Python bool never reaches SQLite as day 1."""
import contextlib
import datetime as dt
import decimal
import os
import sqlite3
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp  # noqa: E402
import derpish as dl  # noqa: E402

SC = "calendar"
PROGRAM = "c93 dom"
FRACTIONAL = [15.7, 31.9, 7.5, 0.5, -0.5, 0.9999999999999999, 31.999999]
WHOLE_REALS = [(15.0, "2026-05-15"), (31.0, "2026-05-31"), (32.0, None), (1e20, None)]


def _language():
    T = dl.Language()
    T.programs[(PROGRAM, SC)] = dict(program=PROGRAM, scope=SC, takes="row", gives="answer",
                                     says="c93 dom of {1}", about="C93 K05", source="C93")
    T.steps[(PROGRAM, SC)] = [
        dict(program=PROGRAM, scope=SC, step="1", name="m", word="field", args='row|"m"'),
        dict(program=PROGRAM, scope=SC, step="2", name="n", word="field", args='row|"n"'),
        dict(program=PROGRAM, scope=SC, step="3", name="answer", word="day of month", args="m|n"),
    ]
    return T


def _norm(v):
    if isinstance(v, dl.Held):
        return ("held", v.note)
    if isinstance(v, dt.date):
        return ("val", v.isoformat())
    return ("val", v)


def _norm_sql(row):
    if len(row) >= 2 and row[1] is not None:
        return ("held", row[1])
    return ("val", row[0])


class TestC93DayOfMonth(unittest.TestCase):
    def test_python_holds_fractional_day(self):
        for n in FRACTIONAL + [decimal.Decimal("15.7")]:
            got = dl.day_of_month("2026-05", n)
            self.assertIsInstance(got, dl.Held, "%r was truncated to %r" % (n, got))
            self.assertEqual(got.note, "a day number with a fraction is no day of '2026-05'")
        # A month that can't be read still says so first, as before; a real day is left out of that note too.
        self.assertEqual(dl.day_of_month("2026-13", 15.7).note, "no day of '2026-13'")
        self.assertEqual(dl.day_of_month("2026-13", "15").note, "no day '15' of '2026-13'")
        for n, want in WHOLE_REALS + [(decimal.Decimal("15"), "2026-05-15")]:
            got = dl.day_of_month("2026-05", n)
            self.assertEqual(got.isoformat() if got else got, want, n)

    def test_four_engines_agree_and_hold(self):
        T = _language()
        rows = [{"m": "2026-05", "n": n} for n in FRACTIONAL] + [{"m": "2026-05", "n": n} for n, _ in WHOLE_REALS]
        load = cp.load_python(T, PROGRAM, SC)
        sql_out = cp.run_sql_rows(T, PROGRAM, SC, rows)
        for row, srow in zip(rows, sql_out):
            interp, compiled, sql = _norm(dl.run(T, PROGRAM, SC, {"row": row})), _norm(load(row)), _norm_sql(srow)
            self.assertEqual(interp, compiled, row)
            self.assertEqual(interp, sql, row)
        for row, srow in zip(rows[:len(FRACTIONAL)], sql_out):
            self.assertEqual(_norm_sql(srow)[0], "held", row)

    def test_unreadable_month_note_agrees(self):
        """C93 (codex on derpy's PR 1329 review): with a month that can't be read, Python said 'no day 15' for 15.7 and
        SQLite 'no day 15.7'; across this grid 57 of 112 notes differed. Every engine now gives the same hold note."""
        T = _language()
        months = ["2026-05", "2026-13", "2026-00", "0-05", "abc", "10000-01", "", 202605]
        days = [15, 15.0, 15.7, 0.9999999999999999, 1e20, -0.5, 0.0, -3.0, 1e300, float("inf"), float("-inf"),
                "15", " 15 ", "-2", "x", 7, -7, 0, 0.1 + 0.2, 123456789.5]
        rows = [{"m": m, "n": n} for m in months for n in days]
        load = cp.load_python(T, PROGRAM, SC)
        for row, srow in zip(rows, cp.run_sql_rows(T, PROGRAM, SC, rows)):
            interp = _norm(dl.run(T, PROGRAM, SC, {"row": row}))
            self.assertEqual(interp, _norm(load(row)), row)
            self.assertEqual(interp, _norm_sql(srow), row)
        self.assertEqual(dl.day_of_month("2026-05", float("inf")).note,
                         "a day number that is not finite is no day of '2026-05'")

    def test_real_month_and_int64_floor_notes_agree(self):
        """C93 follow-up: real months, huge negative whole reals / digit strings at or below -2^63, and non-finite
        Decimal days keep identical hold notes across interpreter, compiled Python, and SQLite."""
        T = _language()
        load = cp.load_python(T, PROGRAM, SC)
        rows = [
            {"m": m, "n": n}
            for m in [1e20, float("inf"), float("-inf"), 0.1 + 0.2, 2026.05, -0.0, 0.0]
            for n in [15, 15.7, float("inf"), "15", "x", None]
        ] + [
            {"m": "2026-05", "n": n}
            for n in [
                -9223372036854774784.0, -9223372036854775808.0, -9223372036854777856.0,
                -1e20, -1e300, -9223372036854775807, -9223372036854775808,
                "-2000000000000000000", "-9223372036854775807", "-9223372036854775808",
                "-9223372036854775809", "-99999999999999999999", "99999999999999999999",
                "-0", "+0",
            ]
        ]
        for row, srow in zip(rows, cp.run_sql_rows(T, PROGRAM, SC, rows)):
            interp = _norm(dl.run(T, PROGRAM, SC, {"row": row}))
            self.assertEqual(interp, _norm(load(row)), row)
            self.assertEqual(interp, _norm_sql(srow), row)
        self.assertEqual(dl.day_of_month(1e20, 15).note, "no day 15 of that month")
        self.assertEqual(dl.day_of_month(1e20, 15.7).note, "no day of that month")
        self.assertEqual(dl.day_of_month("2026-05", -1e300).note,
                         "a negative day number out of range is not a day")
        for n in (decimal.Decimal("Infinity"), decimal.Decimal("-Infinity"), decimal.Decimal("NaN")):
            self.assertEqual(dl.day_of_month("2026-05", n).note,
                             "a day number that is not finite is no day of '2026-05'")
        self.assertEqual(dl.day_of_month("2026-13", decimal.Decimal("15.7")).note, "no day of '2026-13'")

    def test_sql_template_row_blanks_fractional_day(self):
        """The bare template in rows/targets.csv has no reason column; a fractional day must give no date."""
        T = _language()
        query = "SELECT " + cp.fill(cp.templates(T, "sql")["day of month"], ["?1", "?2"])
        with contextlib.closing(sqlite3.connect(":memory:")) as db:
            for n in FRACTIONAL:
                self.assertIsNone(db.execute(query, ("2026-05", n)).fetchone()[0], n)
            for n, want in WHOLE_REALS:
                self.assertEqual(db.execute(query, ("2026-05", n)).fetchone()[0], want, n)

    def test_bool_day_is_refused_before_sqlite(self):
        """K17: SQLite has no boolean, so True would arrive as day 1. Python holds it; the SQL path refuses to bind it."""
        T = _language()
        self.assertIsInstance(dl.day_of_month("2026-05", True), dl.Held)
        self.assertIsInstance(dl.run(T, PROGRAM, SC, {"row": {"m": "2026-05", "n": True}}), dl.Held)
        with self.assertRaises(cp.SQLTableError):
            cp.run_sql_rows(T, PROGRAM, SC, [{"m": "2026-05", "n": True}])


if __name__ == "__main__":
    unittest.main()
