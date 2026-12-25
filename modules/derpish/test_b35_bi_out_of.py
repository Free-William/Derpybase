#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""3-engine parity tests (interpreter, compiled Python, SQLite SQL) for BI SQL 'out of' support."""
from fractions import Fraction
import itertools
import math
import sqlite3
import unittest

import compile as cp
import derpish as dl

BI_SCOPE = "business/reporting"
INEXACT_REASON = "exact share cannot be kept without rounding in SQL"
UNVERIFIED_REASON = "exact share cannot be verified in SQL"
TIMES_OVERFLOW_REASON = "times outside 64-bit integer range"


def _exec_standalone(T, program, scope):
    ns = {}
    exec(cp.to_python(T, program, scope), ns)
    return ns["answer"]


def _norm_py(v):
    if type(v).__name__ == "Held" and hasattr(v, "note") and hasattr(v, "kind"):
        return ("held", v.note)
    if isinstance(v, dict):
        return [(_norm_py(k), _norm_py(val)) for k, val in v.items()]
    if isinstance(v, list):
        return [_norm_py(x) for x in v]
    return v


def _run_py_engines(T, program, scope, arg_name, value):
    interp = dl.run(T, program, scope, {arg_name: value})
    loaded = cp.load_python(T, program, scope)(value)
    standalone = _exec_standalone(T, program, scope)(value)
    assert _norm_py(interp) == _norm_py(loaded) == _norm_py(standalone), (
        f"Python engine mismatch on {program} ({scope}): "
        f"interp={interp!r}, loaded={loaded!r}, standalone={standalone!r}"
    )
    return interp


def _run_sql(T, program, scope, cols, rows, *, ddl=None, order_col=None, require_raw=True, encoding="UTF-8"):
    con = sqlite3.connect(":memory:")
    try:
        if encoding != "UTF-8":
            con.execute(f'PRAGMA encoding = "{encoding}"')
        if ddl is not None:
            con.execute(ddl)
        else:
            con.execute("CREATE TABLE src(%s) STRICT" % ", ".join('"%s" ANY' % c for c in cols))
        if rows:
            con.executemany(
                "INSERT INTO src VALUES (%s)" % ", ".join("?" for _ in cols),
                [[r.get(c) for c in cols] for r in rows],
            )
        return cp.run_sql_table(con, "src", T, program, scope, order_col=order_col, require_raw=require_raw)
    finally:
        con.close()


class TestB35BiOutOfSQL(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bi = dl.Language(packs=["bi"])

    def test_bi_out_of_programs_compile_to_expected_sql_kinds(self):
        self.assertEqual(cp.sql_kind(self.bi, "exact sample", BI_SCOPE), "row")
        self.assertEqual(cp.sql_kind(self.bi, "pooled mean", BI_SCOPE), "table")
        self.assertEqual(cp.sql_kind(self.bi, "site pooled means", BI_SCOPE), "groups")

    def test_exact_sample_three_engine_parity(self):
        """BI exact sample (out of value, 1) matches across interpreter, compiled Python, and SQLite."""
        rows = [
            {"value": 0},
            {"value": 1},
            {"value": -42},
            {"value": 2**53 - 1},
            {"value": 2**53},
            {"value": 2**53 + 1},
            {"value": 2**63 - 1},
            {"value": -(2**63 - 1)},
            {"value": 0.5},
            {"value": -1.25},
            {"value": None},
        ]
        sql_out = _run_sql(self.bi, "exact sample", BI_SCOPE, ["value"], rows)
        self.assertEqual(len(sql_out), len(rows))
        for row, (sval, sreason) in zip(rows, sql_out):
            py_val = _run_py_engines(self.bi, "exact sample", BI_SCOPE, "row", row)
            if isinstance(py_val, dl.Held):
                self.assertIsNone(sval, (row, sval, sreason))
                self.assertEqual(sreason, py_val.note, (row, py_val, sreason))
            else:
                self.assertIsNone(sreason, (row, sval, sreason))
                self.assertEqual(Fraction(sval), py_val, (row, sval, py_val))

        # Non-finite and non-numeric inputs hold cleanly in SQL without coercion.
        bad_rows = [{"value": "abc"}, {"value": b"1"}, {"value": float("inf")}, {"value": float("-inf")}]
        bad_sql = _run_sql(self.bi, "exact sample", BI_SCOPE, ["value"], bad_rows)
        for row, (sval, sreason) in zip(bad_rows, bad_sql):
            self.assertIsNone(sval, (row, sval, sreason))
            self.assertEqual(sreason, "out of needs finite numbers", (row, sval, sreason))

    def test_pooled_mean_three_engine_parity(self):
        """BI pooled mean matches across interpreter, compiled Python, and SQLite (exact, holds, and rounding boundary)."""
        big = 2**53
        cases = [
            ("empty", [], ("held", "nothing to take the smallest of")),
            ("exact_int", [{"mean": 10, "n": 1}, {"mean": 20, "n": 1}], 15),
            ("exact_half", [{"mean": 1, "n": 1}, {"mean": 2, "n": 1}], Fraction(3, 2)),
            ("exact_quarter", [{"mean": 1, "n": 3}, {"mean": 2, "n": 1}], Fraction(5, 4)),
            ("exact_zero_mean", [{"mean": 0, "n": 4}], 0),
            ("exact_negative_mean", [{"mean": -5, "n": 2}, {"mean": 2, "n": 2}], Fraction(-3, 2)),
            ("exact_large_int_past_2p53", [{"mean": big + 1, "n": 1}], big + 1),
            ("zero_weight_ignored", [{"mean": 5, "n": 1}, {"mean": 2, "n": 0}], 5),
            ("all_zero_n", [{"mean": 10, "n": 0}, {"mean": 20, "n": 0}], ("held", "out of nothing")),
            ("negative_n", [{"mean": 10, "n": -1}], ("held", "negative sample size")),
            ("negative_n_cancels_zero_den", [{"mean": 10, "n": -1}, {"mean": 10, "n": 1}], ("held", "negative sample size")),
            ("blank_mean_and_negative_n", [{"mean": None, "n": -1}], ("held", "mean is blank; negative sample size")),
            ("blank_mean_n_pos", [{"mean": 5, "n": 1}, {"mean": None, "n": 1}], ("held", "mean is blank")),
            ("blank_mean_n_zero", [{"mean": 5, "n": 1}, {"mean": None, "n": 0}], ("held", "mean is blank")),
            ("text_mean", [{"mean": "3", "n": 2}], ("held", "mean '3' is not a whole number")),
            ("blank_n", [{"mean": 5, "n": 1}, {"mean": 2, "n": None}], ("held", "n is blank")),
            ("text_n", [{"mean": 5, "n": "2"}], ("held", "n '2' is not a whole number")),
        ]
        for label, rows, expected in cases:
            for ordered in (rows, rows[::-1]):
                py_val = _run_py_engines(self.bi, "pooled mean", BI_SCOPE, "pile", ordered)
                sql_rows = _run_sql(self.bi, "pooled mean", BI_SCOPE, ["mean", "n"], ordered)
                self.assertEqual(len(sql_rows), 1, (label, sql_rows))
                sval, sreason = sql_rows[0]
                if isinstance(expected, tuple):
                    self.assertEqual(_norm_py(py_val), expected, (label, ordered, py_val))
                    self.assertIsNone(sval, (label, ordered, sval, sreason))
                    self.assertEqual(sreason, expected[1], (label, ordered, sval, sreason))
                else:
                    self.assertEqual(py_val, expected, (label, ordered, py_val))
                    self.assertIsNone(sreason, (label, ordered, sval, sreason))
                    self.assertEqual(Fraction(sval), py_val, (label, ordered, sval, py_val))

        # Non-dyadic shares and >53-bit half-integers stay exact Fractions in Python and HOLD in SQL rather than rounding.
        inexact_cases = [
            ("one_third", [{"mean": 10, "n": 1}, {"mean": 20, "n": 2}], Fraction(50, 3)),
            ("cutoff_2p53_half", [{"mean": big, "n": 1}, {"mean": big - 1, "n": 1}], Fraction(2 * big - 1, 2)),
        ]
        for label, rows, want_frac in inexact_cases:
            py_val = _run_py_engines(self.bi, "pooled mean", BI_SCOPE, "pile", rows)
            self.assertEqual(py_val, want_frac, label)
            sql_rows = _run_sql(self.bi, "pooled mean", BI_SCOPE, ["mean", "n"], rows)
            self.assertEqual(sql_rows, [(None, INEXACT_REASON)], (label, sql_rows))

    def test_site_pooled_means_three_engine_parity_and_isolation(self):
        """BI site pooled means matches across all engines, isolates per-site holds, and honors COLLATE BINARY / encodings."""
        big = 2**53
        rows = [
            {"site": "A", "mean": 10, "n": 1},
            {"site": "A", "mean": 20, "n": 1},
            {"site": "a", "mean": 1, "n": 1},
            {"site": "a", "mean": 2, "n": 1},
            {"site": "A ", "mean": 1, "n": 3},
            {"site": "A ", "mean": 2, "n": 1},
            {"site": "01", "mean": big + 1, "n": 1},
            {"site": "1", "mean": 0, "n": 2},
            {"site": "A\x00x", "mean": 10, "n": -1},
            {"site": "A\x00y", "mean": 10, "n": 0},
            {"site": "bad_mean", "mean": None, "n": 1},
            {"site": "bad_n", "mean": 7, "n": None},
            {"site": "inexact_third", "mean": 10, "n": 1},
            {"site": "inexact_third", "mean": 20, "n": 2},
            {"site": "inexact_2p53", "mean": big, "n": 1},
            {"site": "inexact_2p53", "mean": big - 1, "n": 1},
        ]
        inexact_sites = {"inexact_third", "inexact_2p53"}

        for ordered in (rows, rows[::-1]):
            py_got = _run_py_engines(self.bi, "site pooled means", BI_SCOPE, "rows", ordered)
            for encoding in ("UTF-8", "UTF-16le", "UTF-16be"):
                sql_got = _run_sql(
                    self.bi, "site pooled means", BI_SCOPE, ["site", "mean", "n"], ordered, encoding=encoding
                )
                self.assertEqual(len(sql_got), len(py_got), (encoding, sql_got))
                for (py_k, py_v), (gk, gkr, ans, ar) in zip(py_got.items(), sql_got):
                    self.assertIsNone(gkr, (encoding, gk, gkr))
                    self.assertEqual((type(gk), gk), (type(py_k), py_k), (encoding, gk, py_k))
                    if py_k in inexact_sites:
                        self.assertIsInstance(py_v, Fraction)
                        self.assertIsNone(ans, (encoding, py_k, ans, ar))
                        self.assertEqual(ar, INEXACT_REASON, (encoding, py_k, ar))
                    elif isinstance(py_v, dl.Held):
                        self.assertIsNone(ans, (encoding, py_k, ans, ar))
                        self.assertEqual(ar, py_v.note, (encoding, py_k, py_v, ar))
                    else:
                        self.assertIsNone(ar, (encoding, py_k, ans, ar))
                        self.assertEqual(Fraction(ans), py_v, (encoding, py_k, ans, py_v))

        # COLLATE NOCASE / RTRIM columns on source table must NOT merge 'A', 'a', 'A ', 'A\0x', 'A\0y'
        ddl_nc = "CREATE TABLE src(site COLLATE NOCASE, mean, n)"
        sql_nc = _run_sql(self.bi, "site pooled means", BI_SCOPE, ["site", "mean", "n"], rows, ddl=ddl_nc, require_raw=False)
        self.assertEqual(len(sql_nc), 11, sql_nc)

        # WITHOUT ROWID table with explicit order_col works cleanly
        ddl_wr = "CREATE TABLE src(ord INTEGER PRIMARY KEY, site ANY, mean ANY, n ANY) WITHOUT ROWID"
        wr_rows = [{"ord": i + 1, **r} for i, r in enumerate(rows[:6])]
        sql_wr = _run_sql(
            self.bi, "site pooled means", BI_SCOPE, ["ord", "site", "mean", "n"], wr_rows,
            ddl=ddl_wr, order_col="ord", require_raw=False,
        )
        self.assertEqual([(gk, ans, ar) for gk, _gkr, ans, ar in sql_wr], [
            ("A", 15, None),
            ("A ", 1.25, None),
            ("a", 1.5, None),
        ])

    def test_site_pooled_means_sql_four_mixed_key_types_all_24_perms(self):
        """SQLite STRICT ANY site pooled means preserves None, int 1, text '1', and bytes b'1' in all 24 permutations."""
        keys = [None, 1, "1", b"1"]
        expected = [(type(k), k, v) for k, v in zip(keys, [1.5, 11.5, 21.5, 31.5])]
        for order in itertools.permutations(range(4)):
            rows = []
            for r in (1, 2):
                for i in (order if r == 1 else reversed(order)):
                    rows.append({"site": keys[i], "mean": i * 10 + r, "n": 1})
            sql_got = _run_sql(self.bi, "site pooled means", BI_SCOPE, ["site", "mean", "n"], rows)
            got = [(type(gk), gk, ar if ar is not None else ans) for gk, _gkr, ans, ar in sql_got]
            self.assertEqual(got, expected, (order, got))

    def test_out_of_scalar_precedence_consumers_and_cutoff_never_flips(self):
        """SQL out of matches Python left-to-right _held2 precedence, consumer semantics, and never flips cutoffs."""
        T = dl.Language()
        sc = "tables"

        def add_prog(name, takes, steps):
            T.programs[(name, sc)] = dict(
                program=name, scope=sc, takes=takes, gives=steps[-1][0],
                says=name, about=name, source="B35",
            )
            T.steps[(name, sc)] = [
                dict(program=name, scope=sc, step=str(i), name=nm, word=w, args=a)
                for i, (nm, w, a) in enumerate(steps, 1)
            ]

        add_prog("raw share", "row", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("answer", "out of", "a|b"),
        ])
        add_prog("held order", "row", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("fa", "field", 'row|"fa"'),
            ("fb", "field", 'row|"fb"'),
            ("la", "held when", 'fa|a|"left held"'),
            ("rb", "held when", 'fb|b|"right held"'),
            ("answer", "out of", "la|rb"),
        ])
        add_prog("rate cutoff", "row", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("c", "field", 'row|"c"'),
            ("r", "out of", "a|b"),
            ("answer", "at least", "r|c"),
        ])
        add_prog("rate not", "row", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("r", "out of", "a|b"),
            ("answer", "not", "r"),
        ])
        add_prog("rate both false", "row", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("r", "out of", "a|b"),
            ("answer", "both", "0|r"),
        ])
        add_prog("rate any true", "row", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("r", "out of", "a|b"),
            ("answer", "any of", "1|r"),
        ])
        add_prog("div then out of", "row", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("q", "divided by", "a|b"),
            ("answer", "out of", "q|b"),
        ])
        add_prog("chain 5", "row", [
            ("a", "field", 'row|"a"'),
            ("r1", "out of", "a|2"),
            ("r2", "out of", "r1|2"),
            ("r3", "out of", "r2|2"),
            ("r4", "out of", "r3|2"),
            ("answer", "out of", "r4|2"),
        ])

        # 1. Left-to-right hold and missing precedence: left hold -> left None -> right hold -> right None -> b==0
        prec_rows = [
            {"a": 1, "b": 2, "fa": 1, "fb": 1},       # left held beats right held
            {"a": 1, "b": None, "fa": 1, "fb": 0},    # left held beats right None
            {"a": None, "b": 2, "fa": 0, "fb": 1},    # left None beats right held
            {"a": 1, "b": 0, "fa": 0, "fb": 1},       # right held beats b==0
            {"a": 1, "b": None, "fa": 0, "fb": 0},    # right None
            {"a": 1, "b": 0, "fa": 0, "fb": 0},       # out of nothing
            {"a": 9, "b": 6, "fa": 0, "fb": 0},       # exact 1.5
        ]
        sql_prec = _run_sql(T, "held order", sc, ["a", "b", "fa", "fb"], prec_rows)
        for row, (sval, sreason) in zip(prec_rows, sql_prec):
            py_val = _run_py_engines(T, "held order", sc, "row", row)
            if isinstance(py_val, dl.Held):
                self.assertIsNone(sval, (row, sval, sreason))
                self.assertEqual(sreason, py_val.note, (row, py_val, sreason))
            else:
                self.assertIsNone(sreason)
                self.assertEqual(Fraction(sval), py_val)

        # 2. Cutoff check near 2^53 and non-dyadic 1/3 NEVER flips!
        big = 2**53
        cut_rows = [
            {"a": 3, "b": 2, "c": 1},                  # 1.5 >= 1 -> True (1)
            {"a": 3, "b": 2, "c": 2},                  # 1.5 >= 2 -> False (0)
            {"a": 2 * big - 1, "b": 2, "c": big},      # (2^54 - 1)/2 < 2^53 -> SQL holds instead of flipping to 1!
            {"a": 1, "b": 3, "c": 0},                  # 1/3 -> SQL holds instead of rounding
        ]
        sql_cut = _run_sql(T, "rate cutoff", sc, ["a", "b", "c"], cut_rows)
        self.assertEqual(sql_cut[0], (1, None))
        self.assertEqual(sql_cut[1], (0, None))
        self.assertEqual(sql_cut[2], (None, INEXACT_REASON))
        self.assertEqual(sql_cut[3], (None, INEXACT_REASON))

        # 3. Logic consumers: not(0/5) == 1, not(1/3) == NULL(held), both(0, 1/0) == 0, any of(1, 1/0) == 1
        logic_rows = [{"a": 0, "b": 5}, {"a": 3, "b": 2}, {"a": 1, "b": 0}, {"a": 1, "b": 3}]
        self.assertEqual(_run_sql(T, "rate not", sc, ["a", "b"], logic_rows), [
            (1, None),
            (0, None),
            (None, "out of nothing"),
            (None, INEXACT_REASON),
        ])
        self.assertEqual(_run_sql(T, "rate both false", sc, ["a", "b"], logic_rows), [(0, None)] * 4)
        self.assertEqual(_run_sql(T, "rate any true", sc, ["a", "b"], logic_rows), [(1, None)] * 4)

        # 4. Prior divided-by-zero hold is not overwritten by 'out of nothing'
        div_sql = _run_sql(T, "div then out of", sc, ["a", "b"], [{"a": 1, "b": 0}, {"a": 35, "b": -1}])
        self.assertIsNone(div_sql[0][0])
        self.assertIsNone(div_sql[0][1])
        self.assertEqual(div_sql[1], (35, None))

        # 5. Chained out of (5 steps) stays linear (~8.6 KB/step) and exact
        chain_sql = cp.to_sql(T, "chain 5", sc, "src")
        self.assertLess(len(chain_sql), 50000, len(chain_sql))
        self.assertEqual(_run_sql(T, "chain 5", sc, ["a"], [{"a": 32}, {"a": 1}]), [(1, None), (0.03125, None)])

    def test_out_of_exact_integer_and_real_matrix(self):
        """Exhaustive SQL exactness matrix: zero inexact values, zero overflows, exact parity on int64 and normal binary64 pairs."""
        T = dl.Language()
        sc = "tables"
        T.programs[("s", sc)] = dict(program="s", scope=sc, takes="row", gives="answer", says="s", about="s", source="B35")
        T.steps[("s", sc)] = [
            dict(program="s", scope=sc, step="1", name="a", word="field", args='row|"a"'),
            dict(program="s", scope=sc, step="2", name="b", word="field", args='row|"b"'),
            dict(program="s", scope=sc, step="3", name="answer", word="out of", args="a|b"),
        ]
        # Explicit positive assertions for exact REAL cancellation and >2^53 power-of-two denominators (PR 1076 review).
        exact_real_cases = [
            (0.75, 1.5, Fraction(1, 2)),
            (1.5, 3, Fraction(1, 2)),
            (1, float(2**54), Fraction(1, 2**54)),
            (1, 2**54, Fraction(1, 2**54)),
            (1, 2, Fraction(1, 2)),
            (1.5, 0.5, Fraction(3, 1)),
            (0.75, -0.25, Fraction(-3, 1)),
            (3 * (2**53 + 1), 3.0, Fraction(2**53 + 1, 1)),
            (2.0**-1000, 2.0**-500, Fraction(1, 2**500)),
            (2.0**1000, 2.0**500, Fraction(2**500, 1)),
        ]
        real_sql = _run_sql(T, "s", sc, ["a", "b"], [{"a": a, "b": b} for a, b, _ in exact_real_cases])
        for (a, b, want), (got, rsn) in zip(exact_real_cases, real_sql):
            py_val = _run_py_engines(T, "s", sc, "row", {"a": a, "b": b})
            self.assertEqual(py_val, want, (a, b, py_val))
            self.assertIsNone(rsn, (a, b, rsn))
            self.assertIsNotNone(got, (a, b))
            self.assertEqual(Fraction(got), want, (a, b, got, want))

        # Conservative unverified subset vs proven rounding/overflow distinction.
        distinction_cases = [
            (2**53 + 1, 0.5, UNVERIFIED_REASON),          # >53-bit integer + non-integer REAL
            (2.0**-1022, 2.0, UNVERIFIED_REASON),         # subnormal exact quotient (2^-1023)
            (1, 3, INEXACT_REASON),                       # proven non-dyadic integer share
            (0.1, 0.3, INEXACT_REASON),                   # proven inexact normal binary64 share
            (1e308, 0.5, INEXACT_REASON),                 # proven binary64 overflow
            (1e-308, 1e308, INEXACT_REASON),              # proven underflow to zero
        ]
        dist_sql = _run_sql(T, "s", sc, ["a", "b"], [{"a": a, "b": b} for a, b, _ in distinction_cases])
        for (a, b, want_rsn), (got, rsn) in zip(distinction_cases, dist_sql):
            self.assertIsNone(got, (a, b, got))
            self.assertEqual(rsn, want_rsn, (a, b, rsn))

        vals = [
            0, 1, -1, 2, -2, 3, -3, 4, 6, 9, 15,
            2**53 - 1, 2**53, 2**53 + 1, 2**54 - 1, 2**62, 2**63 - 1, -2**63,
            3 * (2**55 + 1), 2 * (2**55 + 1),
            0.0, 1.0, -1.0, 0.5, -0.5, 0.75, 1.5, 35.0, float(2**54), 0.3, 1e-308, 1e308,
            float("inf"), float("-inf"), None, "abc", b"1",
        ]
        rows = [{"a": a, "b": b} for a in vals for b in vals]
        sql_out = _run_sql(T, "s", sc, ["a", "b"], rows)
        self.assertEqual(len(sql_out), len(rows))
        min_normal = 2.2250738585072014e-308
        for row, (got, rsn) in zip(rows, sql_out):
            a, b = row["a"], row["b"]
            if a is None or b is None:
                self.assertIsNone(got)
                self.assertEqual(rsn, "nothing on one side of out of")
            elif isinstance(b, (int, float)) and b == 0:
                self.assertIsNone(got)
                self.assertEqual(rsn, "out of nothing")
            elif not isinstance(a, (int, float)) or not isinstance(b, (int, float)) or not math.isfinite(a) or not math.isfinite(b):
                self.assertIsNone(got)
                self.assertEqual(rsn, "out of needs finite numbers")
            else:
                want = Fraction(a) / Fraction(b)
                if got is not None:
                    self.assertIsNone(rsn)
                    self.assertEqual(Fraction(got), want, (a, b, got, want))
                else:
                    self.assertIn(rsn, (INEXACT_REASON, UNVERIFIED_REASON), (a, b, rsn))
                    if isinstance(a, int) and isinstance(b, int):
                        self.assertEqual(rsn, INEXACT_REASON, (a, b, rsn))
                        q_den = want.denominator
                        p_num = abs(want.numerator)
                        is_exact_int = q_den == 1 and (-2**63 <= want.numerator <= 2**63)
                        is_exact_dyadic = q_den > 1 and (q_den & (q_den - 1)) == 0 and p_num < 2**53
                        self.assertFalse(is_exact_int or is_exact_dyadic, (a, b, want))
                    elif rsn == INEXACT_REASON:
                        # Any pair rejected with INEXACT_REASON must NOT be an exact int64 or normal binary64.
                        try:
                            fv = float(want)
                        except OverflowError:
                            fv = float("inf")
                        is_exact_int = want.denominator == 1 and (-2**63 <= want.numerator <= 2**63 - 1)
                        is_exact_norm = math.isfinite(fv) and abs(fv) >= min_normal and Fraction(fv) == want
                        self.assertFalse(is_exact_int or is_exact_norm, (a, b, want))

    def test_weighted_product_overflow_preserves_diagnostics(self):
        """BI pooled mean and site pooled means preserve overflow diagnostics instead of silent (None, None)."""
        T = dl.Language(packs=["bi"])
        for m in (2**62 - 1, 2**62, -(2**62), 2**62 + 1):
            pile = [{"mean": m, "n": 2}]
            rows = [{"site": "A", "mean": m, "n": 2}, {"site": "B", "mean": 7, "n": 1}]
            py_pooled = _run_py_engines(T, "pooled mean", BI_SCOPE, "pile", pile)
            sql_pooled = _run_sql(T, "pooled mean", BI_SCOPE, ["mean", "n"], pile)
            sql_sites = _run_sql(T, "site pooled means", BI_SCOPE, ["site", "mean", "n"], rows)
            if m == 2**62 - 1:
                self.assertEqual(py_pooled, Fraction(m, 1))
                self.assertEqual(sql_pooled, [(m, None)])
                self.assertEqual(sql_sites, [("A", None, m, None), ("B", None, 7, None)])
            else:
                self.assertEqual(py_pooled, Fraction(m, 1))
                self.assertEqual(sql_pooled, [(None, TIMES_OVERFLOW_REASON)], m)
                self.assertEqual(sql_sites, [("A", None, None, TIMES_OVERFLOW_REASON), ("B", None, 7, None)], m)
        # Prior field validation hold note still wins over times overflow.
        blank_pile = [{"mean": None, "n": 2}]
        self.assertEqual(_run_sql(T, "pooled mean", BI_SCOPE, ["mean", "n"], blank_pile), [(None, "mean is blank")])

    def test_out_of_arithmetic_composition_refuses_sql(self):
        """Exact shares from out of refuse SQL compilation when composed with lossy SQL arithmetic (PR 1076 review)."""
        T = dl.Language()
        sc = "tables"

        def add_prog(name, takes, steps):
            T.programs[(name, sc)] = dict(program=name, scope=sc, takes=takes, gives=steps[-1][0], says=name, about=name, source="B35")
            T.steps[(name, sc)] = [
                dict(program=name, scope=sc, step=str(i), name=n, word=w, args=a)
                for i, (n, w, a) in enumerate(steps, 1)
            ]

        # Direct codex-derpy reproducer: 2^53 + (-1 out of 2) >= 2^53 is False in Python and refused in SQL.
        add_prog("cut_plus", "row", [
            ("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'), ("c", "field", 'row|"c"'),
            ("r", "out of", "a|b"), ("s", "plus", "r|c"), ("ok", "at least", "s|c"),
        ])
        self.assertIs(_run_py_engines(T, "cut_plus", sc, "row", {"a": -1, "b": 2, "c": 2**53}), False)
        with self.assertRaises(cp.NoSQL):
            cp.to_sql(T, "cut_plus", sc, "src")

        # All lossy arithmetic consumers (both operand positions) refuse SQL compilation.
        for op in ("plus", "minus", "times", "divided by"):
            for tag, expr in (("lhs", "r|c"), ("rhs", "c|r")):
                pname = f"comp_{op}_{tag}"
                add_prog(pname, "row", [
                    ("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'), ("c", "field", 'row|"c"'),
                    ("r", "out of", "a|b"), ("s", op, expr),
                ])
                with self.assertRaises(cp.NoSQL, msg=pname):
                    cp.to_sql(T, pname, sc, "src")

        # Propagation through either, held when, smaller of, subprograms, and table-level each/add up/first of/group.
        add_prog("share_row", "row", [
            ("a", "field", 'row|"a"'), ("b", "field", 'row|"b"'), ("r", "out of", "a|b"),
        ])
        add_prog("via_either", "row", [
            ("r", "share_row", "row"), ("c", "field", 'row|"c"'),
            ("g", "either", "1|r|0"), ("s", "plus", "g|c"),
        ])
        add_prog("via_held_when", "row", [
            ("r", "share_row", "row"), ("c", "field", 'row|"c"'),
            ("g", "held when", '0|r|"nope"'), ("s", "minus", "c|g"),
        ])
        add_prog("via_smaller", "row", [
            ("r", "share_row", "row"), ("c", "field", 'row|"c"'),
            ("g", "smaller of", "r|c"), ("s", "times", "g|c"),
        ])
        add_prog("tbl_add_up", "rows", [
            ("rs", "each", "rows|share_row"), ("total", "add up", "rs"),
        ])
        add_prog("tbl_first_plus", "rows", [
            ("rs", "each", "rows|share_row"), ("top", "first of", "rs"), ("s", "plus", "top|1"),
        ])
        add_prog("tbl_group_keys_add_up", "rows", [
            ("g", "group", "rows|share_row"), ("ks", "keys of", "g"), ("s", "add up", "ks"),
        ])
        for pname in ("via_either", "via_held_when", "via_smaller", "tbl_add_up", "tbl_first_plus", "tbl_group_keys_add_up"):
            with self.assertRaises(cp.NoSQL, msg=pname):
                cp.to_sql(T, pname, sc, "src")

        # Table-level composition on BI pooled mean also refuses SQL compilation.
        Tbi = dl.Language(packs=["bi"])
        Tbi.programs[("pooled plus", BI_SCOPE)] = dict(
            program="pooled plus", scope=BI_SCOPE, takes="pile", gives="s",
            says="pooled plus", about="test", source="B35",
        )
        Tbi.steps[("pooled plus", BI_SCOPE)] = [
            dict(program="pooled plus", scope=BI_SCOPE, step="1", name="m", word="pooled mean", args="pile"),
            dict(program="pooled plus", scope=BI_SCOPE, step="2", name="s", word="plus", args="m|1"),
        ]
        with self.assertRaises(cp.NoSQL):
            cp.to_sql(Tbi, "pooled plus", BI_SCOPE, "src")

    def test_out_of_sql_parser_depth_and_alias_isolation(self):
        """Flattened out-of SQL stays well within SQLite 3.40.1 parser stack bounds and never shadows source columns."""
        import re

        def depth_stats(sql):
            cur = mx = sel_cur = sel_mx = 0
            stack = []
            i = 0
            n = len(sql)
            in_str = None
            while i < n:
                ch = sql[i]
                if in_str:
                    if ch == in_str:
                        if i + 1 < n and sql[i + 1] == in_str:
                            i += 2
                            continue
                        in_str = None
                    i += 1
                    continue
                if ch in ("'", '"'):
                    in_str = ch
                    i += 1
                    continue
                if ch == "(":
                    cur += 1
                    if cur > mx:
                        mx = cur
                    is_sel = bool(re.match(r"\s*SELECT\b", sql[i + 1:i + 15], re.I))
                    stack.append(is_sel)
                    if is_sel:
                        sel_cur += 1
                        if sel_cur > sel_mx:
                            sel_mx = sel_cur
                elif ch == ")":
                    cur -= 1
                    if stack and stack.pop():
                        sel_cur -= 1
                i += 1
            return mx, sel_mx

        for prog in ("exact sample", "pooled mean", "site pooled means"):
            sql = cp.to_sql(self.bi, prog, BI_SCOPE, "src")
            max_paren, max_select = depth_stats(sql)
            self.assertLessEqual(max_select, 7, (prog, max_paren, max_select))
            self.assertLessEqual(max_paren, 14, (prog, max_paren, max_select))

        # Source columns named after internal template aliases must not shadow in row or correlated grouped SQL.
        T = dl.Language()
        sc = "tables"
        T.programs[("alias share", sc)] = dict(
            program="alias share", scope=sc, takes="row", gives="ans",
            says="alias share", about="test", source="B35",
        )
        T.steps[("alias share", sc)] = [
            dict(program="alias share", scope=sc, step="1", name="x", word="field", args='row|"_a"'),
            dict(program="alias share", scope=sc, step="2", name="y", word="field", args='row|"_b"'),
            dict(program="alias share", scope=sc, step="3", name="ans", word="out of", args="x|y"),
        ]
        T.programs[("alias key", sc)] = dict(
            program="alias key", scope=sc, takes="row", gives="k",
            says="alias key", about="test", source="B35",
        )
        T.steps[("alias key", sc)] = [
            dict(program="alias key", scope=sc, step="1", name="k", word="field", args='row|"_q"'),
        ]
        T.programs[("alias pile", sc)] = dict(
            program="alias pile", scope=sc, takes="pile", gives="ans",
            says="alias pile", about="test", source="B35",
        )
        T.steps[("alias pile", sc)] = [
            dict(program="alias pile", scope=sc, step="1", name="xs", word="each", args="pile|alias share"),
            dict(program="alias pile", scope=sc, step="2", name="ans", word="first of", args="xs"),
        ]
        T.programs[("alias grouped", sc)] = dict(
            program="alias grouped", scope=sc, takes="rows", gives="out",
            says="alias grouped", about="test", source="B35",
        )
        T.steps[("alias grouped", sc)] = [
            dict(program="alias grouped", scope=sc, step="1", name="g", word="group", args="rows|alias key"),
            dict(program="alias grouped", scope=sc, step="2", name="out", word="each pile", args="g|alias pile"),
        ]
        alias_cols = ["_a", "_b", "_q", "_v", "_ai", "_bi", "_fa", "_fb", "_qs", "_fbs", "_ob", "_p2"]
        rows = [
            {"_a": 3, "_b": 2, "_q": "g1", "_v": 999, "_ai": 0, "_bi": 0, "_fa": 7, "_fb": 8, "_qs": 9, "_fbs": 10, "_ob": 11, "_p2": 12},
            {"_a": 1, "_b": 3, "_q": "g2", "_v": 1, "_ai": 1, "_bi": 1, "_fa": 1, "_fb": 1, "_qs": 1, "_fbs": 1, "_ob": 1, "_p2": 1},
            {"_a": 1, "_b": 0, "_q": "g3", "_v": 1, "_ai": 1, "_bi": 1, "_fa": 1, "_fb": 1, "_qs": 1, "_fbs": 1, "_ob": 1, "_p2": 1},
            {"_a": 0.75, "_b": 1.5, "_q": "g4", "_v": 0, "_ai": 1, "_bi": 1, "_fa": 9, "_fb": 9, "_qs": 9, "_fbs": 9, "_ob": 9, "_p2": 9},
        ]
        self.assertEqual(_run_sql(T, "alias share", sc, alias_cols, rows), [
            (1.5, None),
            (None, INEXACT_REASON),
            (None, "out of nothing"),
            (0.5, None),
        ])
        self.assertEqual(_run_sql(T, "alias grouped", sc, alias_cols, rows), [
            ("g1", None, 1.5, None),
            ("g2", None, None, INEXACT_REASON),
            ("g3", None, None, "out of nothing"),
            ("g4", None, 0.5, None),
        ])


if __name__ == "__main__":
    unittest.main()
