#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""B35 number-words-on-text: 'plus' and every other word with number inputs hold as
Held('not a number: <value>', 'cannot judge') on text in Python and SQLite alike.

Covers:
  - The 520 clean 2+-day library renewal histories (390 open + 130 late) and the missed
    1-day dispute (2024-02-20/02-28 + 2024-02-20/03-05) where 'plus' on raw date text
    concatenated in Python ('2024-02-202024-02-28') and added 2024+2024=4048 in SQLite.
  - Proposed date-word renewal programs (existing words only, zero 'plus' on text)
    verified across all 1,111 histories and the 1-day dispute.
  - Every word in rows/words.csv with a 'number' input slot across interpreter,
    load_python, standalone to_python, and SQLite (where supported).
"""
import collections
import csv
import datetime as dt
import itertools
import os
import sqlite3
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import compile as cp  # noqa: E402
import derpish as dl  # noqa: E402

SC = "tables"
LIB_SC = "business/library circulation"
CUTOFF = "2024-03-01"

SQL_ARITH = ("plus", "minus", "times", "divided by")
SQL_ROUND = ("rounded up to nearest", "rounded down to nearest")
SQL_ORDER = ("at least", "more than", "less than", "smaller of", "larger of")
PY_ONLY_NUM = (
    "distance between",
    "out of",
    "is within",
    "is between",
    "rounded to places",
    "rounded down to places",
    "rounded up to places",
    "rounded to nearest",
    "share out",
    "first group",
    "last group",
    "days after",
    "days after within",
    "first n of",
    "last n of",
    "every nth",
    "numbered from",
    "from place",
    "up to n tries",
    "wait for",
    "came in time",
    "local time",
    "every day at",
    "day each month",
)
# C93 PR 1329/1330 explicitly aligns day_of_month("2026-05", "15") across all 4 engines.
EXEMPT_C93 = {"day of month"}


def _norm(v):
    if isinstance(v, dl.Held):
        return ("Held", v.kind, v.note)
    if isinstance(v, dt.date):
        return ("val", v.isoformat())
    return ("val", v)


def _norm_sql(row):
    if len(row) >= 2 and row[1] is not None:
        return ("Held", row[1])
    return ("val", row[0])


def _standalone(T, name, scope):
    ns = {}
    exec(cp.to_python(T, name, scope), ns)
    return ns["answer"]


def _add_prog(T, scope, name, takes, steps, *, approval="proposed"):
    key = (name, scope)
    T.programs[key] = dict(
        program=name, scope=scope, takes=takes, gives="answer",
        says=name + " for {1}", about="Check due dates.", source="B35",
        approval=approval, origin="inferred", approved_by="",
    )
    T.steps[key] = [
        dict(program=name, scope=scope, step=str(i), name=n, word=w, args=a)
        for i, (n, w, a) in enumerate(steps, 1)
    ]
    return key


def _renewal_grid():
    choices = [
        (a, b)
        for a in ("02-25", "02-27", "03-02")
        for b in ("02-29", "03-01", "03-05", "03-07")
        if a <= b
    ]
    return [ev for n in range(4) for ev in itertools.product(choices, repeat=n)]


def _make_renewal_rows(events):
    return [{"loan": "007", "copy": "X", "kind": "out", "day": "2024-02-20", "due": "2024-02-28"}] + [
        {"loan": "007", "copy": "X", "kind": "renew", "day": "2024-" + a, "due": "2024-" + b}
        for a, b in events
    ]


def _pure_renewal(events):
    scans = [("2024-02-20", "2024-02-28")] + [("2024-" + a, "2024-" + b) for a, b in events]
    visible = [(day, due) for day, due in scans if day <= CUTOFF]
    by_day = collections.defaultdict(set)
    for day, due in visible:
        by_day[day].add(due)
    newest = max(by_day)
    newest_dues = by_day[newest]
    latest = "hold" if len(newest_dues) > 1 else ("late" if next(iter(newest_dues)) < CUTOFF else "open")
    strict = "hold" if any(len(s) > 1 for s in by_day.values()) else latest
    return latest, strict, len(by_day)


def _renewal_lang():
    T = dl.Language(packs=["library-circulation"])
    # Broken plus-on-text prototype (reproducer for the 520 histories + missed 1-day dispute).
    _add_prog(T, LIB_SC, "scan pair", "row", [
        ("day text", "field", 'row|"day"'),
        ("due text", "field", 'row|"due"'),
        ("answer", "plus", "day text|due text"),
    ])
    _add_prog(T, LIB_SC, "on latest day", "row", [
        ("day", "scan day", "row"),
        ("answer", "is", "day|newest"),
    ])
    _add_prog(T, LIB_SC, "all days state", "rows", [
        ("visible", "keep", "rows|scan visible"),
        ("days", "each", "visible|scan day"),
        ("pairs", "each", "visible|scan pair"),
        ("day count", "count different", "days"),
        ("pair count", "count different", "pairs"),
        ("agree", "is", "day count|pair count"),
        ("newest", "largest of", "days"),
        ("latest", "keep", "visible|on latest day"),
        ("dates", "each", "latest|scan due"),
        ("due", "first of", "dates"),
        ("late", "is before", "due|@cutoff"),
        ("state", "either", 'late|"late"|"open"'),
        ("issue", "unsure as", '"disagree"|"conflicting due dates"'),
        ("answer", "either", "agree|state|issue"),
    ])
    # Date-word strict prototype (no number words on dates; existing words only).
    _add_prog(T, LIB_SC, "day due count", "rows", [
        ("dues", "each", "rows|scan due"),
        ("answer", "count different", "dues"),
    ])
    _add_prog(T, LIB_SC, "all days checked", "rows", [
        ("visible", "keep", "rows|scan visible"),
        ("by day", "group", "visible|scan day"),
        ("per day", "each pile", "by day|day due count"),
        ("counts", "values of", "per day"),
        ("most", "largest of", "counts"),
        ("agree", "is", "most|1"),
        ("days", "each", "visible|scan day"),
        ("newest", "largest of", "days"),
        ("latest", "keep", "visible|on latest day"),
        ("dates", "each", "latest|scan due"),
        ("due", "first of", "dates"),
        ("late", "is before", "due|@cutoff"),
        ("state", "either", 'late|"late"|"open"'),
        ("issue", "unsure as", '"disagree"|"conflicting due dates"'),
        ("answer", "either", "agree|state|issue"),
    ])
    # Date-word latest-day prototype that also compiles to SQLite (all 4 engines).
    _add_prog(T, LIB_SC, "latest state checked", "rows", [
        ("visible", "keep", "rows|scan visible"),
        ("days", "each", "visible|scan day"),
        ("newest", "largest of", "days"),
        ("has newest", "is", "newest|newest"),
        ("latest", "keep", "visible|on latest day"),
        ("dates", "each", "latest|scan due"),
        ("different", "count different", "dates"),
        ("agree", "is", "different|1"),
        ("due", "first of", "dates"),
        ("late", "is before", "due|@cutoff"),
        ("state", "either", 'late|"late"|"open"'),
        ("issue", "unsure as", '"disagree"|"conflicting due dates"'),
        ("checked", "either", "agree|state|issue"),
        ("answer", "either", "has newest|checked|newest"),
    ])
    return T


class TestNumberWordsOnText(unittest.TestCase):
    def test_520_renewal_histories_and_missed_1_day_dispute(self):
        """Reproduce the 520 clean 2+-day renewal histories and the missed 1-day dispute:
        'plus' on date text holds as 'not a number: <day>' in Python and SQLite alike (no
        concatenation and no 2024+2024), while date-word programs handle all 1,111 histories
        and the 1-day dispute cleanly."""
        T = _renewal_lang()
        all_ev = _renewal_grid()
        self.assertEqual(len(all_ev), 1111)

        # 1) Direct 'scan pair' (plus on date text) must hold in all 4 engines — never concat, never 4048.
        pair_load = cp.load_python(T, "scan pair", LIB_SC)
        pair_std = _standalone(T, "scan pair", LIB_SC)
        sample_rows = [
            {"day": "2024-02-20", "due": "2024-02-28"},
            {"day": "2024-02-20", "due": "2024-03-05"},
            {"day": "2024-02-25", "due": "2024-03-01"},
            {"day": "2024-02-27", "due": "2024-03-07"},
        ]
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE scans(ord, loan, copy, kind, day, due)")
        con.executemany(
            "INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?)",
            [(i, "007", "X", "out", r["day"], r["due"]) for i, r in enumerate(sample_rows)],
        )
        pair_sql = cp.checked_sql(con, "scans", T, "scan pair", LIB_SC, order_col="ord", data="sandbox")
        pair_sql_rows = con.execute(pair_sql).fetchall()
        for row, srow in zip(sample_rows, pair_sql_rows):
            want = ("Held", "cannot judge", "not a number: " + row["day"])
            self.assertEqual(_norm(dl.run(T, "scan pair", LIB_SC, {"row": row}, data="sandbox")), want)
            self.assertEqual(_norm(pair_load(row)), want)
            self.assertEqual(_norm(pair_std(row)), want)
            self.assertEqual(_norm_sql(srow), ("Held", "not a number: " + row["day"]))

        # 2) Identify the exact 520 clean 2+-day histories (390 open + 130 late) that failed in SQLite.
        clean_520 = []
        open_2plus = late_2plus = 0
        for ev in all_ev:
            _, strict, ndays = _pure_renewal(ev)
            if strict in ("open", "late") and ndays >= 2:
                clean_520.append((ev, strict))
                if strict == "open":
                    open_2plus += 1
                else:
                    late_2plus += 1
        self.assertEqual((len(clean_520), open_2plus, late_2plus), (520, 390, 130))

        # 3) On all 520 histories + the 1-day dispute, SQLite and Python must agree on all days state
        #    (no 2024+2024=4048 false holds on the 520 clean histories).
        ads_load = cp.load_python(T, "all days state", LIB_SC)
        ads_std = _standalone(T, "all days state", LIB_SC)
        ads_sql = cp.checked_sql(con, "scans", T, "all days state", LIB_SC, order_col="ord", data="sandbox")

        # Missed 1-day dispute: two scans on 2024-02-20 with different dues.
        dispute_1day = [
            {"loan": "007", "copy": "X", "kind": "out", "day": "2024-02-20", "due": "2024-02-28"},
            {"loan": "007", "copy": "X", "kind": "renew", "day": "2024-02-20", "due": "2024-03-05"},
        ]

        def _run_ads_sql(rows):
            con.execute("DELETE FROM scans")
            con.executemany(
                "INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?)",
                [(i, r["loan"], r["copy"], r["kind"], r["day"], r["due"]) for i, r in enumerate(rows)],
            )
            return con.execute(ads_sql).fetchall()[0]

        for ev, _ in clean_520:
            rows = _make_renewal_rows(ev)
            r_i = _norm(dl.run(T, "all days state", LIB_SC, {"rows": rows}, data="sandbox"))
            r_l = _norm(ads_load(rows))
            r_s = _norm(ads_std(rows))
            r_q = _norm_sql(_run_ads_sql(rows))
            self.assertEqual(r_i, r_l, ev)
            self.assertEqual(r_i, r_s, ev)
            # Python and SQLite must agree (neither computes 2024+2024 -> false hold!).
            if r_i[0] == "Held":
                self.assertEqual(r_q, ("Held", r_i[2]), ev)
            else:
                self.assertEqual(r_q, r_i, ev)

        # 4) Renewal dates go through date words, not number words:
        #    all days checked (strict, group + each pile) passes all 1,111 histories + 1-day dispute
        #    and fails closed in SQLite (NoSQL); latest state sql passes all 1,111 + 1-day dispute in all 4 engines.
        self.assertEqual([x for x in dl.check(T) if not x[1]], [])
        self.assertEqual(dl.round_trip(T, "all days checked", LIB_SC), [])
        with self.assertRaises(cp.NoSQL):
            cp.to_sql(T, "all days checked", LIB_SC, "scans", data="sandbox")

        adc_load = cp.load_python(T, "all days checked", LIB_SC)
        adc_std = _standalone(T, "all days checked", LIB_SC)
        lat_load = cp.load_python(T, "latest state checked", LIB_SC)
        lat_std = _standalone(T, "latest state checked", LIB_SC)
        lat_sql = cp.checked_sql(con, "scans", T, "latest state checked", LIB_SC, order_col="ord", data="sandbox")

        def _run_lat_sql(rows):
            con.execute("DELETE FROM scans")
            con.executemany(
                "INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?)",
                [(i, r["loan"], r["copy"], r["kind"], r["day"], r["due"]) for i, r in enumerate(rows)],
            )
            return con.execute(lat_sql).fetchall()[0]

        for ev in all_ev:
            want_lat, want_strict, _ = _pure_renewal(ev)
            rows = _make_renewal_rows(ev)
            want_s = ("Held", "disagree", "conflicting due dates") if want_strict == "hold" else ("val", want_strict)
            self.assertEqual(_norm(dl.run(T, "all days checked", LIB_SC, {"rows": rows}, data="sandbox")), want_s, ev)
            self.assertEqual(_norm(adc_load(rows)), want_s, ev)
            self.assertEqual(_norm(adc_std(rows)), want_s, ev)

            want_l = ("Held", "disagree", "conflicting due dates") if want_lat == "hold" else ("val", want_lat)
            self.assertEqual(_norm(dl.run(T, "latest state checked", LIB_SC, {"rows": rows}, data="sandbox")), want_l, ev)
            self.assertEqual(_norm(lat_load(rows)), want_l, ev)
            self.assertEqual(_norm(lat_std(rows)), want_l, ev)
            sq = _norm_sql(_run_lat_sql(rows))
            self.assertEqual(sq, ("Held", "conflicting due dates") if want_lat == "hold" else ("val", want_lat), ev)

        # Missed 1-day dispute is caught cleanly by both date-word programs across all engines.
        dispute_want = ("Held", "disagree", "conflicting due dates")
        self.assertEqual(_norm(dl.run(T, "all days checked", LIB_SC, {"rows": dispute_1day}, data="sandbox")), dispute_want)
        self.assertEqual(_norm(adc_load(dispute_1day)), dispute_want)
        self.assertEqual(_norm(adc_std(dispute_1day)), dispute_want)
        self.assertEqual(_norm(dl.run(T, "latest state checked", LIB_SC, {"rows": dispute_1day}, data="sandbox")), dispute_want)
        self.assertEqual(_norm(lat_load(dispute_1day)), dispute_want)
        self.assertEqual(_norm(lat_std(dispute_1day)), dispute_want)
        self.assertEqual(_norm_sql(_run_lat_sql(dispute_1day)), ("Held", "conflicting due dates"))

    def test_sql_arithmetic_words_hold_text_and_dates_across_all_4_engines(self):
        T = dl.Language()
        for w in SQL_ARITH:
            _add_prog(T, SC, "p " + w, "row", [
                ("a", "field", 'row|"a"'),
                ("b", "field", 'row|"b"'),
                ("got", w, "a|b"),
                ("answer", "held when", '0|got|"never"'),
            ])
            _add_prog(T, SC, "d " + w, "row", [
                ("a", "field", 'row|"a"'),
                ("b", "field", 'row|"b"'),
                ("da", "read date", 'a|"iso"'),
                ("db", "read date", 'b|"iso"'),
                ("got", w, "da|db"),
                ("answer", "held when", '0|got|"never"'),
            ])
        # Same-column doubling (plus x|x) and range-limit separation (is whole number after text hold).
        _add_prog(T, SC, "same plus", "row", [
            ("a", "field", 'row|"a"'),
            ("got", "plus", "a|a"),
            ("answer", "held when", '0|got|"never"'),
        ])
        for w in SQL_ARITH:
            _add_prog(T, SC, "lim " + w, "row", [
                ("a", "field", 'row|"a"'),
                ("b", "field", 'row|"b"'),
                ("got", w, "a|b"),
                ("answer", "is whole number", "got"),
            ])

        cases = [
            ("2024-02-20", "2024-02-28", "2024-02-20"),
            ("2024-02-20", 2, "2024-02-20"),
            (2, "2024-02-28", "2024-02-28"),
            ("1", "2", "1"),
            ("abc", 2, "abc"),
            (2, "abc", "abc"),
            ("", 2, ""),
            (2, "", ""),
            ("2024-02-20", 0, "2024-02-20"),
            (10, "0", "0"),
            (b"\xff\x00", 2, "0xFF00"),
            (2, b"\xff\x00", "0xFF00"),
        ]
        for w in SQL_ARITH:
            name = "p " + w
            load_fn = cp.load_python(T, name, SC)
            std_fn = _standalone(T, name, SC)
            rows = [{"a": a, "b": b} for a, b, _ in cases]
            sql_out = cp.run_sql_rows(T, name, SC, rows, data="sandbox")
            for (a, b, shown), row, srow in zip(cases, rows, sql_out):
                want = ("Held", "cannot judge", "not a number: " + shown)
                with self.subTest(word=w, a=a, b=b):
                    self.assertEqual(_norm(dl.run(T, name, SC, {"row": row}, data="sandbox")), want)
                    self.assertEqual(_norm(load_fn(row)), want)
                    self.assertEqual(_norm(std_fn(row)), want)
                    self.assertEqual(_norm_sql(srow), ("Held", "not a number: " + shown))

            # Parsed dates through arithmetic words also hold with identical note across all 4 engines.
            dname = "d " + w
            drow = {"a": "2024-02-20", "b": "2024-02-28"}
            dwant = ("Held", "cannot judge", "not a number: 2024-02-20")
            self.assertEqual(_norm(dl.run(T, dname, SC, {"row": drow}, data="sandbox")), dwant, w)
            self.assertEqual(_norm(cp.load_python(T, dname, SC)(drow)), dwant, w)
            self.assertEqual(_norm(_standalone(T, dname, SC)(drow)), dwant, w)
            self.assertEqual(
                _norm_sql(cp.run_sql_rows(T, dname, SC, [drow], data="sandbox")[0]),
                ("Held", "not a number: 2024-02-20"),
                w,
            )

            # Text hold is an ordinary hold, NOT a SQLite range limit (is whole number returns False/0).
            lname = "lim " + w
            lrows = [{"a": "2024-02-20", "b": 2**54}, {"a": 2**54, "b": "abc"}]
            lsql = cp.run_sql_rows(T, lname, SC, lrows, data="sandbox")
            for lrow, lsrow in zip(lrows, lsql):
                self.assertIs(dl.run(T, lname, SC, {"row": lrow}, data="sandbox"), False, (w, lrow))
                self.assertEqual(_norm_sql(lsrow), ("val", 0), (w, lrow, lsrow))

        # Same-column plus(a, a) on text and blob.
        for val, shown in [("2024-02-20", "2024-02-20"), ("", ""), (b"\xab\xcd", "0xABCD")]:
            row = {"a": val}
            want = ("Held", "cannot judge", "not a number: " + shown)
            self.assertEqual(_norm(dl.run(T, "same plus", SC, {"row": row}, data="sandbox")), want)
            self.assertEqual(_norm(cp.load_python(T, "same plus", SC)(row)), want)
            self.assertEqual(_norm(_standalone(T, "same plus", SC)(row)), want)
            self.assertEqual(
                _norm_sql(cp.run_sql_rows(T, "same plus", SC, [row], data="sandbox")[0]),
                ("Held", "not a number: " + shown),
            )

    def test_sql_rounding_and_ordering_words_hold_text_across_all_4_engines(self):
        T = dl.Language()
        for w in SQL_ROUND + SQL_ORDER:
            _add_prog(T, SC, "p " + w, "row", [
                ("a", "field", 'row|"a"'),
                ("b", "field", 'row|"b"'),
                ("got", w, "a|b"),
                ("answer", "held when", '0|got|"never"'),
            ])

        round_cases = [
            ("2024-02-20", 10, "2024-02-20"),
            ("10", 5, "10"),
            (10, "5", "5"),
            (5, "abc", "abc"),
            ("10", "5", "10"),
            ("", 5, ""),
            (b"\xff\x00", 5, "0xFF00"),
            (5, b"\xff\x00", "0xFF00"),
        ]
        for w in SQL_ROUND:
            name = "p " + w
            load_fn = cp.load_python(T, name, SC)
            std_fn = _standalone(T, name, SC)
            rows = [{"a": a, "b": b} for a, b, _ in round_cases]
            sql_out = cp.run_sql_rows(T, name, SC, rows, data="sandbox")
            for (a, b, shown), row, srow in zip(round_cases, rows, sql_out):
                want = ("Held", "cannot judge", "not a number: " + shown)
                with self.subTest(word=w, a=a, b=b):
                    self.assertEqual(_norm(dl.run(T, name, SC, {"row": row}, data="sandbox")), want)
                    self.assertEqual(_norm(load_fn(row)), want)
                    self.assertEqual(_norm(std_fn(row)), want)
                    self.assertEqual(_norm_sql(srow), ("Held", "not a number: " + shown))

        order_mixed = [
            ("2024-02-20", 2, "2024-02-20"),
            (2, "2024-02-20", "2024-02-20"),
            ("1", 0, "1"),
            (1.5, "x", "x"),
            (b"\xff\x00", 1, "0xFF00"),
            (1, b"\xff\x00", "0xFF00"),
        ]
        for w in SQL_ORDER:
            name = "p " + w
            load_fn = cp.load_python(T, name, SC)
            std_fn = _standalone(T, name, SC)
            rows = [{"a": a, "b": b} for a, b, _ in order_mixed]
            sql_out = cp.run_sql_rows(T, name, SC, rows, data="sandbox")
            for (a, b, shown), row, srow in zip(order_mixed, rows, sql_out):
                want = ("Held", "cannot judge", "not a number: " + shown)
                with self.subTest(word=w, a=a, b=b):
                    self.assertEqual(_norm(dl.run(T, name, SC, {"row": row}, data="sandbox")), want)
                    self.assertEqual(_norm(load_fn(row)), want)
                    self.assertEqual(_norm(std_fn(row)), want)
                    self.assertEqual(_norm_sql(srow), ("Held", "not a number: " + shown))
            # Text vs text still orders (matches test_b35_row_order.py and PR 1311).
            tt = {"a": "apple", "b": "pear"}
            exp_tt = {"at least": False, "more than": False, "less than": True, "smaller of": "apple", "larger of": "pear"}[w]
            self.assertEqual(dl.run(T, name, SC, {"row": tt}, data="sandbox"), exp_tt, w)
            self.assertEqual(load_fn(tt), exp_tt, w)
            self.assertEqual(std_fn(tt), exp_tt, w)
            sq_tt = cp.run_sql_rows(T, name, SC, [tt], data="sandbox")[0]
            self.assertEqual(_norm_sql(sq_tt), ("val", int(exp_tt) if isinstance(exp_tt, bool) else exp_tt), w)

    def test_every_python_number_input_word_holds_text(self):
        """Every single word in rows/words.csv with 'number' in takes is accounted for,
        and every Python-only number word gives Held('not a number: <value>', 'cannot judge')
        on text across interpreter, load_python, and standalone to_python."""
        with (HERE / "rows" / "words.csv").open(encoding="utf-8", newline="") as f:
            num_words = {r["word"] for r in csv.DictReader(f) if "number" in r["takes"].split("|")}
        covered = set(SQL_ARITH) | set(SQL_ROUND) | set(SQL_ORDER) | set(PY_ONLY_NUM) | EXEMPT_C93
        self.assertEqual(num_words, covered, f"missing={num_words - covered}, extra={covered - num_words}")

        T = dl.Language()
        d1, d2 = dt.date(2024, 2, 20), dt.date(2024, 2, 25)
        wait_act = {"act": "wait for", "what": "review", "within": 5}
        # (word, takes, step_args, base_inputs, number_param_names, text_samples)
        specs = [
            ("distance between", "a|b", "a|b", {"a": 10, "b": 4}, ("a", "b"), ("2024-02-20", "5", "")),
            ("out of", "a|b", "a|b", {"a": 3, "b": 4}, ("a", "b"), ("2024-02-20", "3", "")),
            ("is within", "a|b|c", "a|b|c", {"a": 5, "b": 5, "c": 1}, ("a", "b", "c"), ("2024-02-20", "5", "")),
            ("is between", "a|b|c", "a|b|c", {"a": 5, "b": 1, "c": 10}, ("a", "b", "c"), ("2024-02-20", "5", "")),
            ("rounded to places", "a|b", "a|b", {"a": 2.5, "b": 1}, ("a", "b"), ("2.5", "abc", "")),
            ("rounded down to places", "a|b", "a|b", {"a": 2.5, "b": 1}, ("a", "b"), ("2.5", "abc", "")),
            ("rounded up to places", "a|b", "a|b", {"a": 2.5, "b": 1}, ("a", "b"), ("2.5", "abc", "")),
            ("rounded to nearest", "a|b", "a|b", {"a": 17, "b": 5}, ("a", "b"), ("2024-02-20", "5", "")),
            ("share out", "a|b", "a|b", {"a": 100, "b": {"x": 1, "y": 2}}, ("a",), ("100", "abc", "")),
            ("first group", "a|b", "a|b", {"a": {"x": 1, "y": 2}, "b": 100}, ("b",), ("100", "abc", "")),
            ("last group", "a|b", "a|b", {"a": {"x": 1, "y": 2}, "b": 100}, ("b",), ("100", "abc", "")),
            ("days after", "a|b", "a|b", {"a": d1, "b": 5}, ("b",), ("5", "2024-02-28", "")),
            ("days after within", "a|b|c", "a|b|c", {"a": d2, "b": d1, "c": 10}, ("c",), ("10", "abc", "")),
            ("first n of", "a|b", "a|b", {"a": [1, 2, 3], "b": 2}, ("b",), ("2", "abc", "")),
            ("last n of", "a|b", "a|b", {"a": [1, 2, 3], "b": 2}, ("b",), ("2", "abc", "")),
            ("every nth", "a|b", "a|b", {"a": [1, 2, 3, 4], "b": 2}, ("b",), ("2", "abc", "")),
            ("numbered from", "a|b", "a|b", {"a": ["x", "y"], "b": 1}, ("b",), ("1", "abc", "")),
            ("from place", "a|b", "a|b", {"a": ["x", "y", "z"], "b": 2}, ("b",), ("2", "abc", "")),
            ("up to n tries", "a|b", "month of|a|b", {"a": d1, "b": 2}, ("b",), ("2", "abc", "")),
            ("wait for", "a|b", "a|b", {"a": "review", "b": 2}, ("b",), ("2", "abc", "")),
            ("came in time", "a|b", "a|b", {"a": wait_act, "b": 2}, ("b",), ("2", "abc", "")),
            ("every day at", "a|b|c|d", "a|b|c|d", {"a": d1, "b": 2, "c": "09:00", "d": "UTC"}, ("b",), ("2", "abc", "")),
            ("day each month", "a|b|c", "a|b|c", {"a": 15, "b": d1, "c": d2}, ("a",), ("15", "abc", "")),
        ]
        for word, takes, step_args, base, num_params, samples in specs:
            pname = "py " + word
            _add_prog(T, SC, pname, takes, [("answer", word, step_args)])
            load_fn = cp.load_python(T, pname, SC)
            std_fn = _standalone(T, pname, SC)
            order = takes.split("|")
            for param in num_params:
                for bad in samples + (b"\xff\x00",):
                    ins = dict(base)
                    ins[param] = bad
                    shown = "0x" + bad.hex().upper() if isinstance(bad, bytes) else bad
                    want = ("Held", "cannot judge", "not a number: " + shown)
                    with self.subTest(word=word, param=param, bad=bad):
                        self.assertEqual(_norm(dl.run(T, pname, SC, dict(ins), data="sandbox")), want)
                        self.assertEqual(_norm(load_fn(*(ins[k] for k in order))), want)
                        self.assertEqual(_norm(std_fn(*(ins[k] for k in order))), want)

        # is between on all-text inputs must also hold (takes=number|number|number).
        self.assertEqual(
            _norm(dl.run(T, "py is between", SC, {"a": "b", "b": "a", "c": "c"}, data="sandbox")),
            ("Held", "cannot judge", "not a number: b"),
        )

        # local time offset (skip only if host lacks tzdata for UTC).
        try:
            import zoneinfo
            zoneinfo.ZoneInfo("UTC")
            has_utc = True
        except Exception:
            has_utc = False
        if has_utc:
            pname = "py local time"
            _add_prog(T, SC, pname, "a|b|c|d", [("answer", "local time", "a|b|c|d")])
            load_fn = cp.load_python(T, pname, SC)
            std_fn = _standalone(T, pname, SC)
            for bad, shown in [("0", "0"), ("-240", "-240"), ("abc", "abc"), (b"\xff\x00", "0xFF00")]:
                ins = {"a": d1, "b": "09:00", "c": "UTC", "d": bad}
                want = ("Held", "cannot judge", "not a number: " + shown)
                with self.subTest(word="local time", bad=bad):
                    self.assertEqual(_norm(dl.run(T, pname, SC, dict(ins), data="sandbox")), want)
                    self.assertEqual(_norm(load_fn(d1, "09:00", "UTC", bad)), want)
                    self.assertEqual(_norm(std_fn(d1, "09:00", "UTC", bad)), want)

    def test_targets_csv_rows_match_python_number_guard(self):
        """Data first: every SQL-supported numeric word (except C93 day of month) carries
        'not a number: ' in rows/targets.csv and its bare sql template returns NULL on text."""
        with (HERE / "rows" / "targets.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        reason_words = sorted({
            r["word"] for r in rows
            if r["lang"] == "sql reason" and "not a number: " in r["template"]
        })
        self.assertEqual(reason_words, sorted(SQL_ARITH + SQL_ROUND + SQL_ORDER))
        sql_tpls = {r["word"]: r["template"] for r in rows if r["lang"] == "sql"}
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        for w in SQL_ARITH + SQL_ROUND:
            q = "SELECT " + cp.fill(sql_tpls[w], ["?1", "?2"])
            self.assertEqual(con.execute(q, ("2024-02-20", "2024-02-28")).fetchone(), (None,), w)
            self.assertEqual(con.execute(q, ("2024-02-20", 2)).fetchone(), (None,), w)
            self.assertEqual(con.execute(q, (2, "2024-02-28")).fetchone(), (None,), w)
        for w in SQL_ORDER:
            q = "SELECT " + cp.fill(sql_tpls[w], ["?1", "?2"])
            self.assertEqual(con.execute(q, ("1", 2)).fetchone(), (None,), w)
            self.assertEqual(con.execute(q, (2, "1")).fetchone(), (None,), w)


if __name__ == "__main__":
    unittest.main()
