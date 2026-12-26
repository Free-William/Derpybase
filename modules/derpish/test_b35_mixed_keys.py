#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Regressions for B35 mixed numeric/text (and broader scalar) group keys across all Python paths."""
from collections.abc import Mapping
import datetime as dt
from decimal import Decimal
from fractions import Fraction
import math
import sqlite3
import unittest

import compile as cp
import derpish as dl


def _norm_val(v):
    return ("held", v.note, v.kind) if type(v).__name__ == "Held" else v


def _norm_items(d):
    return [
        ((("held", k.note, k.kind) if type(k).__name__ == "Held" else (type(k), k)), _norm_val(v))
        for k, v in d.items()
    ]


def _three_engines(T, program, scope):
    ns = {}
    exec(cp.to_python(T, program, scope), ns)
    loaded = cp.load_python(T, program, scope)
    return [
        ("interpreter", lambda *args: dl.run(T, program, scope, dict(zip(T.program(program, scope)["takes"].split("|"), args))), dl.Held),
        ("loaded", loaded, dl.Held),
        ("standalone", ns["answer"], ns["Held"]),
    ]


class TestB35MixedKeys(unittest.TestCase):
    def test_three_pack_mixed_scalar_ids_all_python_paths(self):
        """All 108 cases (3 programs x 6 ID pairs x 2 input orders x 3 Python paths) pass and preserve key types, plus PR 1064 library-circulation text/non-text guard."""
        cases = [
            (
                "receipt-replay",
                "receipt report",
                "tables/replay",
                "id",
                [dict(rev=1, units=10), dict(rev=1, units=20)],
                [10, 20],
            ),
            (
                "bi",
                "site pooled means",
                "business/reporting",
                "site",
                [dict(mean=10, n=1), dict(mean=20, n=1)],
                [Fraction(10, 1), Fraction(20, 1)],
            ),
            (
                "bi",
                "site approximate means",
                "business/reporting",
                "site",
                [dict(mean=10, n=1), dict(mean=20, n=1)],
                [10.0, 20.0],
            ),
        ]
        id_pairs = [
            (1, 2),
            ("01", "1"),
            (1, "1"),
            (0, "0"),
            (1.5, "1.5"),
            (10, "02"),
        ]
        checked = 0
        for pack, program, scope, key, payload, answers in cases:
            T = dl.Language(packs=[pack])
            engines = _three_engines(T, program, scope)
            for ids in id_pairs:
                expected = [((type(k), k), ans) for k, ans in zip(ids, answers)]
                for reverse in (False, True):
                    rows = [{key: k, **p} for k, p in zip(ids, payload)]
                    if reverse:
                        rows.reverse()
                    for mode, fn, _H in engines:
                        got = fn(rows)
                        self.assertIsInstance(got, Mapping, (pack, ids, reverse, mode))
                        self.assertEqual(
                            _norm_items(got),
                            expected,
                            f"{pack}/{program} ids={ids!r} reverse={reverse} mode={mode} got={got!r}",
                        )
                        checked += 1
        self.assertEqual(checked, 108)

        # library-circulation validates text loan keys before grouping (PR 1064):
        # distinct text spellings stay separate; non-text loan keys hold cleanly.
        T_lib = dl.Language(packs=["library-circulation"])
        lib_engines = _three_engines(T_lib, "circulation report", "business/library circulation")
        lib_payload = [
            dict(kind="out", day="2024-02-20", due="2024-02-27"),
            dict(kind="back", day="2024-02-21", due=""),
        ]
        for reverse in (False, True):
            rows = [{"loan": k, **p} for k, p in zip(("01", "1"), lib_payload)]
            if reverse:
                rows.reverse()
            for mode, fn, _H in lib_engines:
                got = fn(rows)
                self.assertEqual(
                    _norm_items(got),
                    [((str, "01"), "late"), ((str, "1"), ("held", "return without checkout", "missing"))],
                    (reverse, mode, got),
                )
            bad_rows = [{"loan": k, **p} for k, p in zip((1, "1"), lib_payload)]
            if reverse:
                bad_rows.reverse()
            for mode, fn, H in lib_engines:
                got = fn(bad_rows)
                self.assertIsInstance(got, H, (reverse, mode, got))
                self.assertEqual(_norm_val(got), ("held", "1 is not text", "cannot judge"), (reverse, mode, got))

    def test_numeric_int_float_and_text_separation(self):
        """Numeric ties keep separate types in first-seen order; text stays separate after numbers."""
        T = dl.Language(packs=["receipt-replay"])
        engines = _three_engines(T, "receipt report", "tables/replay")
        cases = [
            (
                "int_then_real_plus_text",
                [
                    {"id": "1", "rev": 1, "units": 99},
                    {"id": 1, "rev": 1, "units": 10},
                    {"id": 1.0, "rev": 2, "units": 20},
                ],
                [((int, 1), 10), ((float, 1.0), 20), ((str, "1"), 99)],
            ),
            (
                "real_then_int_plus_text",
                [
                    {"id": "1", "rev": 1, "units": 99},
                    {"id": 1.0, "rev": 1, "units": 10},
                    {"id": 1, "rev": 2, "units": 20},
                ],
                [((float, 1.0), 10), ((int, 1), 20), ((str, "1"), 99)],
            ),
            (
                "zero_neg_zero_plus_text",
                [
                    {"id": "0", "rev": 1, "units": 99},
                    {"id": -0.0, "rev": 1, "units": 10},
                    {"id": 0, "rev": 2, "units": 20},
                ],
                [((float, -0.0), 10), ((int, 0), 20), ((str, "0"), 99)],
            ),
            (
                "float_boundary_2p53_and_max_int64_plus_text",
                [
                    {"id": "9007199254740992", "rev": 1, "units": 99},
                    {"id": float(2**63 - 1), "rev": 1, "units": 40},
                    {"id": 2**63 - 1, "rev": 1, "units": 30},
                    {"id": 2**53 + 1, "rev": 1, "units": 15},
                    {"id": 2**53, "rev": 1, "units": 10},
                    {"id": float(2**53), "rev": 2, "units": 20},
                ],
                [
                    ((int, 2**53), 10),
                    ((float, float(2**53)), 20),
                    ((int, 2**53 + 1), 15),
                    ((int, 2**63 - 1), 30),
                    ((float, float(2**63 - 1)), 40),
                    ((str, "9007199254740992"), 99),
                ],
            ),
        ]
        for label, rows, expected in cases:
            for mode, fn, _H in engines:
                got = fn(rows)
                self.assertEqual(_norm_items(got), expected, (label, mode, got))

    def test_all_seven_grouping_words_on_mixed_keys_and_holds(self):
        """group, count by, keys of, values of, first group, last group, share out all follow group_keys order."""
        T = dl.Language()
        sc = "tables"
        T.programs[("raw k", sc)] = dict(
            program="raw k", scope=sc, takes="row", gives="answer",
            says="raw k of {1}", about="raw key", source="B35",
        )
        T.steps[("raw k", sc)] = [
            dict(program="raw k", scope=sc, step="1", name="answer", word="field", args='row|"k"'),
        ]

        def add_prog(name, takes, word, args):
            T.programs[(name, sc)] = dict(
                program=name, scope=sc, takes=takes, gives="answer",
                says=name, about=name, source="B35",
            )
            T.steps[(name, sc)] = [
                dict(program=name, scope=sc, step="1", name="answer", word=word, args=args),
            ]

        add_prog("g rows", "rows", "group", "rows|raw k")
        add_prog("c rows", "rows", "count by", "rows|raw k")
        add_prog("k of", "piles", "keys of", "piles")
        add_prog("v of", "piles", "values of", "piles")
        add_prog("fg", "piles|amount", "first group", "piles|amount")
        add_prog("lg", "piles|amount", "last group", "piles|amount")
        add_prog("sh", "amount|piles", "share out", "amount|piles")

        for prog, word in (("g rows", "group"), ("c rows", "count by")):
            for mode, fn, H in _three_engines(T, prog, sc):
                hz, ha = H("zzz", "cannot judge"), H("aaa", "missing")
                rows = [
                    {"k": hz, "v": 1},
                    {"k": "02", "v": 2},
                    {"k": 10, "v": 3},
                    {"k": None, "v": 4},
                    {"k": b"x", "v": 5},
                    {"k": 1.5, "v": 6},
                    {"k": "1", "v": 7},
                    {"k": 1, "v": 8},
                    {"k": ha, "v": 9},
                    {"k": H("zzz", "cannot judge"), "v": 10},
                ]
                got = fn(rows)
                want_keys = [None, 1, 1.5, 10, "02", "1", b"x", hz, ha]
                self.assertEqual(list(got.keys()), want_keys, (word, mode))
                self.assertEqual([type(k) for k in got.keys()], [type(k) for k in want_keys], (word, mode))
                if word == "count by":
                    self.assertEqual(list(got.values()), [1, 1, 1, 1, 1, 1, 1, 2, 1], (word, mode))
                else:
                    self.assertEqual([len(v) for v in got.values()], [1, 1, 1, 1, 1, 1, 1, 2, 1], (word, mode))

        for prog in ("k of", "v of", "fg", "lg", "sh"):
            for mode, fn, H in _three_engines(T, prog, sc):
                hz, ha = H("z"), H("a")
                piles = {hz: 1, "02": 1, 10: 1, None: 1, 1: 1, ha: 1}
                want_order = [None, 1, 10, "02", hz, ha]
                if prog == "k of":
                    got = fn(piles)
                    self.assertEqual(got, want_order, mode)
                    self.assertEqual([type(k) for k in got], [type(k) for k in want_order], mode)
                elif prog == "v of":
                    piles_v = {hz: "hz", "02": "s02", 10: "n10", None: "none", 1: "n1", ha: "ha"}
                    self.assertEqual(fn(piles_v), ["none", "n1", "n10", "s02", "hz", "ha"], mode)
                elif prog == "fg":
                    self.assertEqual(fn(piles, 99), {None: 99}, mode)
                    self.assertEqual(fn({"1": 1, 10: 1}, 99), {10: 99}, mode)
                elif prog == "lg":
                    self.assertEqual(fn(piles, 99), {ha: 99}, mode)
                    self.assertEqual(fn({"1": 1, 10: 1}, 99), {"1": 99}, mode)
                elif prog == "sh":
                    # 8 shared across 6 equal piles of size 1: remainder 2 goes to earliest 2 keys (None and 1)
                    got = fn(8, piles)
                    self.assertEqual(list(got.keys()), want_order, mode)
                    self.assertEqual(list(got.values()), [2, 2, 1, 1, 1, 1], mode)

    def test_extended_python_key_types_decimal_fraction_nan_dates_tuples(self):
        """Decimal, Fraction, inf, NaN, dates, naive/aware datetimes, and mixed tuples sort cleanly without TypeError."""
        T = dl.Language()
        sc = "tables"
        T.programs[("k of", sc)] = dict(
            program="k of", scope=sc, takes="piles", gives="answer",
            says="k of {1}", about="keys", source="B35",
        )
        T.steps[("k of", sc)] = [
            dict(program="k of", scope=sc, step="1", name="answer", word="keys of", args="piles"),
        ]
        d1 = dt.date(2024, 1, 1)
        d2 = dt.date(2024, 2, 1)
        t_naive = dt.datetime(2024, 1, 1, 12, 0)
        t_utc = dt.datetime(2024, 1, 1, 12, 0, tzinfo=dt.timezone.utc)
        t_plus1 = dt.datetime(2024, 1, 1, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=1)))  # 11:00 UTC < 12:00 UTC
        nan_f = float("nan")
        nan_d = Decimal("NaN")

        for mode, fn, H in _three_engines(T, "k of", sc):
            h1, h2 = H("later"), H("earlier")
            piles = {
                h1: 1,
                ("1", "a"): 1,
                (1, "b"): 1,
                t_utc: 1,
                t_plus1: 1,
                t_naive: 1,
                d2: 1,
                d1: 1,
                b"ab": 1,
                "02": 1,
                nan_f: 1,
                nan_d: 1,
                float("inf"): 1,
                Decimal("2.5"): 1,
                Fraction(3, 2): 1,
                1: 1,
                float("-inf"): 1,
                None: 1,
                h2: 1,
            }
            got = fn(piles)
            self.assertEqual(len(got), len(piles), mode)
            # Check exact class ordering: None, -inf < 1 < 3/2 < 2.5 < +inf < NaNs (input order), str, bytes, date, naive dt, aware dt, tuple, Held
            self.assertIsNone(got[0])
            self.assertEqual(got[1], float("-inf"))
            self.assertEqual((type(got[2]), got[2]), (int, 1))
            self.assertEqual(got[3], Fraction(3, 2))
            self.assertEqual(got[4], Decimal("2.5"))
            self.assertEqual(got[5], float("inf"))
            self.assertTrue(isinstance(got[6], float) and math.isnan(got[6]))
            self.assertTrue(isinstance(got[7], Decimal) and got[7].is_nan())
            self.assertEqual(got[8:], [
                "02",
                b"ab",
                d1,
                d2,
                t_naive,
                t_plus1,
                t_utc,
                (1, "b"),
                ("1", "a"),
                h1,
                h2,
            ], mode)

    def test_sqlite_order_agreement_on_mixed_scalar_keys(self):
        """Python group_keys order matches SQLite STRICT ANY (+k) COLLATE BINARY order on None/int/float/text/bytes."""
        T = dl.Language(packs=["receipt-replay"])
        py_engines = _three_engines(T, "receipt report", "tables/replay")
        has_group_sql = cp.sql_kind(T, "receipt report", "tables/replay") == "groups"
        cases = [
            [(1, 10), (2, 20)],
            [("01", 10), ("1", 20)],
            [(1, 10), ("1", 20)],
            [(0, 10), ("0", 20)],
            [(1.5, 10), ("1.5", 20)],
            [(10, 10), ("02", 20)],
            [(None, 5), (0, 10), (1.5, 15), (10, 20), ("", 25), ("02", 30), ("1", 35), (b"a", 40)],
        ]
        for pairs in cases:
            for reverse in (False, True):
                rows = [{"id": k, "rev": 1, "units": u} for k, u in pairs]
                if reverse:
                    rows.reverse()
                con = sqlite3.connect(":memory:")
                try:
                    con.execute("CREATE TABLE scans(id ANY, rev ANY, units ANY) STRICT")
                    con.executemany(
                        "INSERT INTO scans VALUES (?, ?, ?)",
                        [(r["id"], r["rev"], r["units"]) for r in rows],
                    )
                    sql_keys = [
                        (type(r[0]), r[0])
                        for r in con.execute(
                            "SELECT id FROM scans "
                            "GROUP BY CASE WHEN typeof(id) IN ('integer', 'real') THEN 'num' ELSE typeof(id) END, "
                            "(+id) COLLATE BINARY "
                            "ORDER BY (+id) COLLATE BINARY"
                        ).fetchall()
                    ]
                    sql_got = None
                    if has_group_sql:
                        sql_got = [
                            ((type(k), k), ("held", reason, None) if reason is not None else v)
                            for k, _kr, v, reason in cp.run_sql_table(con, "scans", T, "receipt report", "tables/replay")
                        ]
                finally:
                    con.close()
                for mode, fn, _H in py_engines:
                    py_got = _norm_items(fn(rows))
                    self.assertEqual([k for k, _v in py_got], sql_keys, (pairs, reverse, mode, py_got, sql_keys))
                    if sql_got is not None:
                        self.assertEqual(py_got, sql_got, (pairs, reverse, mode, py_got, sql_got))

    def test_non_grouping_ordering_words_keep_held_last_strictness(self):
        """held_last is not relaxed globally: mixed None/text in oldest/newest/nearest/in order of still raises TypeError."""
        T = dl.Language()
        sc = "tables"
        T.programs[("raw k", sc)] = dict(
            program="raw k", scope=sc, takes="row", gives="answer",
            says="raw k of {1}", about="raw key", source="B35",
        )
        T.steps[("raw k", sc)] = [
            dict(program="raw k", scope=sc, step="1", name="answer", word="field", args='row|"k"'),
        ]
        for word in ("in order of", "oldest of", "newest of", "nearest of"):
            pname = "do " + word
            T.programs[(pname, sc)] = dict(
                program=pname, scope=sc, takes="rows", gives="answer",
                says=pname, about=pname, source="B35",
            )
            T.steps[(pname, sc)] = [
                dict(program=pname, scope=sc, step="1", name="answer", word=word, args="rows|raw k"),
            ]
            for mode, fn, H in _three_engines(T, pname, sc):
                # Mixed date + None must NOT silently pick None as oldest/nearest
                with self.assertRaises(TypeError, msg=(word, mode, "date+None")):
                    fn([{"k": dt.date(2024, 1, 2)}, {"k": None}])
                # Mixed int + str must NOT silently pick str as newest or int as oldest
                with self.assertRaises(TypeError, msg=(word, mode, "int+str")):
                    fn([{"k": 5}, {"k": "bad"}])
                # Comparable values + Held still put Held last in input order
                h1, h2 = H("z"), H("a")
                rows_ok = [{"k": h1}, {"k": 10}, {"k": 2}, {"k": h2}]
                got = fn(rows_ok)
                if word == "in order of":
                    self.assertEqual(got, [{"k": 2}, {"k": 10}, {"k": h1}, {"k": h2}], (word, mode))
                elif word in ("oldest of", "nearest of"):
                    self.assertEqual(got, {"k": 2}, (word, mode))
                elif word == "newest of":
                    self.assertEqual(got, {"k": h2}, (word, mode))

    def test_group_keys_helper_name_does_not_collide_with_program_or_input(self):
        """A program or input literally named 'group keys' compiles and runs cleanly."""
        T = dl.Language()
        sc = "tables"
        T.programs[("group keys", sc)] = dict(
            program="group keys", scope=sc, takes="group keys", gives="answer",
            says="group keys of {1}", about="collision check", source="B35",
        )
        T.steps[("group keys", sc)] = [
            dict(program="group keys", scope=sc, step="1", name="answer", word="keys of", args="group keys"),
        ]
        sample = {"1": "text", 1: "num"}
        for mode, fn, _H in _three_engines(T, "group keys", sc):
            got = fn(sample)
            self.assertEqual([(type(k), k) for k in got], [(int, 1), (str, "1")], mode)


if __name__ == "__main__":
    unittest.main()
