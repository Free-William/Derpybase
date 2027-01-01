# SPDX-License-Identifier: Apache-2.0
"""Red-first regression suite for C55 SQLite S1: arithmetic sql reasons and range-limit holds.

Covers:
  - Activated sql reason rows for times, plus, minus, and divided by
    (64-bit integer overflow, divide-by-zero, and >2^53 exact-division limits)
  - B35 batch sheets / sheet-fold: each(times) + add up preserves hold_reason
  - Downstream safety: SQLite arithmetic range limits stay held through
    is whole number, count where, any where, every where, and keep,
    while every where retains ordinary holds and count/any/keep treat them as false
    and unread sibling fields (e.g. overlap window length) do not poison callers.
"""

import os
import sqlite3
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp
import derpish as dl


def _add_prog(T, name, scope, takes, gives, steps):
    key = (name, scope)
    T.programs[key] = dict(
        program=name, scope=scope, takes=takes, gives=gives,
        says="%s {1}" % name, about="C55 SQLite S1 test", source="C55 S1",
    )
    T.steps[key] = [
        dict(program=name, scope=scope, step=str(i), name=n, word=w, args=a)
        for i, (n, w, a) in enumerate(steps, 1)
    ]
    return key


def _run_sql(T, prog, scope, cols, rows, *, order_col=None):
    con = sqlite3.connect(":memory:")
    try:
        cols_ddl = ", ".join('"%s"' % c.replace('"', '""') for c in cols)
        con.execute("CREATE TABLE t (%s)" % cols_ddl)
        if rows:
            ph = ", ".join("?" for _ in cols)
            con.executemany(
                "INSERT INTO t VALUES (%s)" % ph,
                [[r.get(c) for c in cols] for r in rows],
            )
        sql = cp.to_sql(T, prog, scope, "t", order_col=order_col)
        cur = con.execute(sql)
        col_names = [d[0] for d in cur.description]
        return col_names, cur.fetchall()
    finally:
        con.close()


class TestC55SqliteS1(unittest.TestCase):
    def test_nonnumeric_arithmetic_is_an_ordinary_hold(self):
        T = dl.Language()
        fields = [(c, "field", 'row|"%s"' % c) for c in "ab"]
        for word in ("plus", "minus", "times"):
            for args in ("a|b", "b|a", "a|a"):
                key = _add_prog(T, "observe " + word + args, "tables", "row", "ans",
                                fields + [("p", word, args), ("ans", "is whole number", "p")])
                rows = [dict(a=a, b=1) for a in ("4", b"\xff", 3)]
                _, out = _run_sql(T, *key, ["a", "b"], rows)
                self.assertEqual(out, [(0, None), (0, None), (1, None)], (word, args))

    def test_repeated_column_matches_two_equal_inputs(self):
        T = dl.Language()
        fields = [(c, "field", 'row|"%s"' % c) for c in "ab"]
        edge = 2**62
        xs = [None, "4", b"\xff", 0, 1.5, -edge, 1-edge, edge-1, edge, -(2**63), 2**63-1]
        rows = [dict(a=x, b=x) for x in xs]
        for observe in (False, True):
            outputs = []
            for args in ("a|b", "a|a"):
                steps = fields + [("p", "plus", args)]
                if observe:
                    steps.append(("ans", "is whole number", "p"))
                key = _add_prog(T, "double " + args + str(observe), "tables", "row", steps[-1][0], steps)
                outputs.append(_run_sql(T, *key, ["a", "b"], rows))
            self.assertEqual(outputs[0], outputs[1], observe)

    def test_round_limits(self):
        T = dl.Language()
        fields = [(c, "field", 'row|"%s"' % c) for c in "ab"]
        for direction, edge in (("up", 2**63-1), ("down", 1-2**63)):
            word = "rounded %s to nearest" % direction
            for args in ("a|b", "p|b", "b|p"):
                steps = fields + ([("p", "times", "a|a")] if "p" in args else [])
                k = _add_prog(T, "round limit " + direction + args.replace("|", ""), "tables", "row", "ans",
                              steps + [("r", word, args), ("ans", "is whole number", "r")])
                def run(a, b):
                    return _run_sql(T, *k, ["a", "b"], [dict(a=a, b=b)])[1][0]
                with self.subTest(word=word, args=args):
                    if "p" not in args:
                        self.assertEqual(run(edge, 2), (None, word + " outside 64-bit integer range"))
                        for a, b in ((2.5, 1), (30, 12.0)):
                            self.assertEqual(run(a, b), (None, word + " in SQL takes whole numbers only"))
                        self.assertEqual(run(12, 3), (1, None))
                    else:
                        for b in [None, "abc", float("inf")] + ([0, -3] if args == "p|b" else []):
                            self.assertEqual(run(2**40, b), (0, None))
                        self.assertEqual(run(2**40, 2), (None, "times outside 64-bit integer range"))
        k = _add_prog(T, "missing division", "tables", "row", "ans", fields + [
            ("q", "divided by", "a|b"), ("ans", "is whole number", "q")])
        self.assertEqual(_run_sql(T, *k, ["a", "b"], [dict(a=None, b=2**60)])[1], [(0, None)])

    def test_s1_arithmetic_reasons_and_batch_add_up(self):
        T = dl.Language()
        sc = "tables"
        cases = [
            ("mul_ovf_pos", "times", {"a": 16384, "b": 2**49}, "outside 64-bit integer range"),
            ("mul_ovf_neg", "times", {"a": -2, "b": 2**62}, "outside 64-bit integer range"),
            ("add_ovf_pos", "plus", {"a": 2**63 - 1, "b": 1}, "outside 64-bit integer range"),
            ("sub_ovf_neg", "minus", {"a": -(2**63 - 1), "b": 1}, "outside 64-bit integer range"),
            ("div_zero", "divided by", {"a": 10, "b": 0}, "divided by zero"),
            ("div_gt_2p53_lhs", "divided by", {"a": 2**53 + 1, "b": 1}, "53-bit"),
            ("div_gt_2p53_rhs", "divided by", {"a": 1, "b": 2**53 + 1}, "53-bit"),
        ]
        for label, word, row, substr in cases:
            with self.subTest(label=label):
                key = _add_prog(T, "s1_" + label, sc, "row", "ans", [
                    ("a", "field", 'row|"a"'),
                    ("b", "field", 'row|"b"'),
                    ("ans", word, "a|b"),
                ])
                cols, out = _run_sql(T, *key, ["a", "b"], [row])
                self.assertEqual(cols, ["answer", "hold_reason"])
                self.assertIsNone(out[0][0])
                self.assertIsNotNone(out[0][1])
                self.assertIn(substr, out[0][1])

        # Control: in-range arithmetic succeeds with hold_reason None
        key_mul = _add_prog(T, "s1_mul_ok", sc, "row", "ans", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("ans", "times", "a|b"),
        ])
        _, out_ok = _run_sql(T, *key_mul, ["a", "b"], [{"a": 33, "b": 5}])
        self.assertEqual(out_ok, [(165, None)])

        # B35 batch sheets reproducer: each(times) + add up must report hold_reason
        _add_prog(T, "s1_batch_sum", sc, "rows", "ans", [
            ("prods", "each", "rows|s1_mul_ok"),
            ("ans", "add up", "prods"),
        ])
        rows = [{"a": 33, "b": 5}, {"a": 16384, "b": 2**49}, {"a": 33, "b": 5}]
        _, out_sum = _run_sql(T, "s1_batch_sum", sc, ["a", "b"], rows)
        self.assertEqual(len(out_sum), 1)
        self.assertIsNone(out_sum[0][0])
        self.assertIsNotNone(out_sum[0][1])
        self.assertIn("outside 64-bit integer range", out_sum[0][1])

        # each(divided by) + add up on div0 must report 'divided by zero'
        _add_prog(T, "s1_div_row", sc, "row", "ans", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("ans", "divided by", "a|b"),
        ])
        _add_prog(T, "s1_div_sum", sc, "rows", "ans", [
            ("qs", "each", "rows|s1_div_row"),
            ("ans", "add up", "qs"),
        ])
        _, out_dsum = _run_sql(T, "s1_div_sum", sc, ["a", "b"], [{"a": 10, "b": 2}, {"a": 10, "b": 0}])
        self.assertEqual(len(out_dsum), 1)
        self.assertIsNone(out_dsum[0][0])
        self.assertEqual(out_dsum[0][1], "line 2: divided by zero")

    def test_s1_range_limit_holds_through_consumers_but_div0_stays_ordinary(self):
        T = dl.Language()
        sc = "tables"

        # is whole number(overflow) must stay held (Python produces exact int -> True, never False)
        key_iwn = _add_prog(T, "s1_iwn", sc, "row", "ans", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("p", "times", "a|b"),
            ("ans", "is whole number", "p"),
        ])
        _, out_iwn = _run_sql(T, *key_iwn, ["a", "b"], [{"a": 2**40, "b": 2**40}, {"a": 3, "b": 4}])
        self.assertIsNone(out_iwn[0][0])
        self.assertIn("outside 64-bit integer range", out_iwn[0][1])
        self.assertEqual(out_iwn[1], (1, None))

        # Ordinary hold (div0) in is whole number still returns 0 (matching Python is_whole_number(Held) -> False)
        key_iwn_div = _add_prog(T, "s1_iwn_div", sc, "row", "ans", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("q", "divided by", "a|b"),
            ("ans", "is whole number", "q"),
        ])
        _, out_iwn_div = _run_sql(T, *key_iwn_div, ["a", "b"], [{"a": 10, "b": 0}, {"a": 10, "b": 2}])
        self.assertEqual(out_iwn_div, [(0, None), (0, None)])

        # Predicate using overflowing product in count where / any where / every where / keep must hold
        _add_prog(T, "s1_prod_pos", sc, "row", "ans", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("p", "times", "a|b"),
            ("ans", "at least", "p|1"),
        ])
        ovf_rows = [{"a": 2, "b": 3}, {"a": 16384, "b": 2**49}]
        for word in ("count where", "any where", "every where"):
            with self.subTest(word=word):
                k = _add_prog(T, "s1_" + word.replace(" ", "_"), sc, "rows", "ans", [
                    ("ans", word, "rows|s1_prod_pos"),
                ])
                _, out = _run_sql(T, *k, ["a", "b"], ovf_rows)
                self.assertEqual(len(out), 1)
                self.assertIsNone(out[0][0])
                self.assertIn("outside 64-bit integer range", out[0][1])

        # keep + count must also hold on range-limit overflow
        _add_prog(T, "s1_keep_count", sc, "rows", "ans", [
            ("kept", "keep", "rows|s1_prod_pos"),
            ("ans", "count", "kept"),
        ])
        _, out_kc = _run_sql(T, "s1_keep_count", sc, ["a", "b"], ovf_rows)
        self.assertEqual(len(out_kc), 1)
        self.assertIsNone(out_kc[0][0])
        self.assertIn("outside 64-bit integer range", out_kc[0][1])

        # Control: div0 inside count where is an ordinary hold. Since gap Q10 (12-31) a held row test holds the count
        # with its reason (was: counts as False, PR 493); it is still not a range-limit tag
        _add_prog(T, "s1_div_pos", sc, "row", "ans", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("q", "divided by", "a|b"),
            ("ans", "at least", "q|1"),
        ])
        _add_prog(T, "s1_cw_div0", sc, "rows", "ans", [
            ("ans", "count where", "rows|s1_div_pos"),
        ])
        _, out_cw_div = _run_sql(T, "s1_cw_div0", sc, ["a", "b"], [{"a": 10, "b": 2}, {"a": 10, "b": 0}])
        self.assertEqual(out_cw_div, [(None, "divided by zero")])

        # Control: range-limit tag survives through either branch
        _add_prog(T, "s1_either_ovf", sc, "row", "ans", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("flag", "field", 'row|"flag"'),
            ("p", "times", "a|b"),
            ("chosen", "either", "flag|p|0"),
            ("ans", "is whole number", "chosen"),
        ])
        _, out_eo = _run_sql(T, "s1_either_ovf", sc, ["a", "b", "flag"], [
            {"a": 2**40, "b": 2**40, "flag": 1},
            {"a": 2**40, "b": 2**40, "flag": 0},
        ])
        self.assertIsNone(out_eo[0][0])
        self.assertIn("outside 64-bit integer range", out_eo[0][1])
        self.assertEqual(out_eo[1], (1, None))

        # Chained scalar list: each(rows, times) -> count where(prods, at_least_1) must preserve range-limit hold
        _add_prog(T, "s1_mul_row", sc, "row", "ans", [
            ("a", "field", 'row|"a"'),
            ("b", "field", 'row|"b"'),
            ("ans", "times", "a|b"),
        ])
        _add_prog(T, "s1_val_pos", sc, "x", "ans", [
            ("ans", "at least", "x|1"),
        ])
        _add_prog(T, "s1_each_then_cw", sc, "rows", "ans", [
            ("prods", "each", "rows|s1_mul_row"),
            ("ans", "count where", "prods|s1_val_pos"),
        ])
        _, out_ecw = _run_sql(T, "s1_each_then_cw", sc, ["a", "b"], ovf_rows)
        self.assertEqual(len(out_ecw), 1)
        self.assertIsNone(out_ecw[0][0])
        self.assertIn("outside 64-bit integer range", out_ecw[0][1])

    def test_s1_runtime_limit_channel_ignores_ordinary_notes(self):
        """PR 1264 review blocker #1: ordinary notes never impersonate arithmetic limits, even with identical text."""
        T = dl.Language()
        sc = "tables"
        fields = [("a", "field", 'row|"a"'), ("b", "field", 'row|"b"')]

        for idx, note in enumerate((
            "temperature outside normal range",
            "times outside 64-bit integer range",
            "missing",
        )):
            with self.subTest(note=note):
                k = _add_prog(T, "s1_note_%d" % idx, sc, "row", "ans", fields + [
                    ("p", "times", "a|b"),
                    ("flag", "at least", "a|1"),
                    ("h", "held when", 'flag|p|"%s"' % note),
                    ("ans", "is whole number", "h"),
                ])
                # In-range a=2, b=3: ordinary hold note wins -> False, never NULL.
                self.assertIs(dl.run(T, *k, {"row": {"a": 2, "b": 3}}), False)
                _, out_in = _run_sql(T, *k, ["a", "b"], [{"a": 2, "b": 3}])
                self.assertEqual(out_in, [(0, None)])

                # Untaken overflow branch a=b=2^40 with flag=True: ordinary note still wins -> False.
                self.assertIs(dl.run(T, *k, {"row": {"a": 2**40, "b": 2**40}}), False)
                _, out_untaken = _run_sql(T, *k, ["a", "b"], [{"a": 2**40, "b": 2**40}])
                self.assertEqual(out_untaken, [(0, None)])

                # Untaken note (flag=False) with in-range product -> True.
                self.assertIs(dl.run(T, *k, {"row": {"a": 0, "b": 3}}), True)
                _, out_ok = _run_sql(T, *k, ["a", "b"], [{"a": 0, "b": 3}])
                self.assertEqual(out_ok, [(1, None)])

        # Untaken note (flag=False) with real overflow -> preserves arithmetic range hold.
        k_fall = _add_prog(T, "s1_note_fallthrough", sc, "row", "ans", fields + [
            ("p", "times", "a|b"),
            ("flag", "less than", "a|0"),
            ("h", "held when", 'flag|p|"times outside 64-bit integer range"'),
            ("ans", "is whole number", "h"),
        ])
        _, out_fall = _run_sql(T, *k_fall, ["a", "b"], [{"a": 2**40, "b": 2**40}])
        self.assertEqual(out_fall, [(None, "times outside 64-bit integer range")])

        # Fake note matching arithmetic wording inside count where / any where / every where / keep stays ordinary.
        _add_prog(T, "s1_pred_fake_note", sc, "row", "ans", fields + [
            ("p", "times", "a|b"),
            ("flag", "at least", "a|1"),
            ("h", "held when", 'flag|p|"times outside 64-bit integer range"'),
            ("ans", "at least", "h|1"),
        ])
        for op in ("count where", "any where", "every where"):
            with self.subTest(table_op=op):
                k = _add_prog(T, "s1_fake_" + op.replace(" ", "_"), sc, "rows", "ans", [
                    ("ans", op, "rows|s1_pred_fake_note"),
                ])
                _, out = _run_sql(T, *k, ["a", "b"], [{"a": 2, "b": 3}])
                # Master #1286 preserves ordinary holds for every where; since gap Q10 (12-31) count where and
                # any where do too (they used to count the row as no, PR 493).
                want = (None, "times outside 64-bit integer range")
                self.assertEqual(out, [want])
        # A downstream observer still distinguishes identical reason text.
        k_seen = _add_prog(T, "s1_observe_every", sc, "rows", "ans", [
            ("all", "every where", "rows|s1_pred_fake_note"),
            ("ans", "is whole number", "all"),
        ])
        self.assertEqual(_run_sql(T, *k_seen, ["a", "b"], [{"a": 2, "b": 3}])[1], [(0, None)])
        self.assertEqual(_run_sql(T, *k_seen, ["a", "b"], [{"a": -2**40, "b": 2**40}])[1],
                         [(None, "times outside 64-bit integer range")])
        k_keep = _add_prog(T, "s1_fake_keep", sc, "rows", "ans", [
            ("kept", "keep", "rows|s1_pred_fake_note"),
            ("ans", "count", "kept"),
        ])
        self.assertEqual(_run_sql(T, *k_keep, ["a", "b"], [{"a": 2, "b": 3}])[1],
                         [(None, "times outside 64-bit integer range")])   # gap Q10: keep holds on a held test

        # divided by(2^60, 0) is divide-by-zero (ordinary hold -> False), while divided by(2^60, 2) hits >2^53 limit.
        k_div = _add_prog(T, "s1_div_iwn_edge", sc, "row", "ans", fields + [
            ("q", "divided by", "a|b"),
            ("ans", "is whole number", "q"),
        ])
        self.assertEqual(_run_sql(T, *k_div, ["a", "b"], [{"a": 2**60, "b": 0}])[1], [(0, None)])
        self.assertEqual(
            _run_sql(T, *k_div, ["a", "b"], [{"a": 2**60, "b": 2}])[1],
            [(None, "divided by outside 53-bit exact integer range")],
        )

        # Short-circuit booleans and unread siblings stay lazy for range limits (not promoted to eager errors).
        k_both_false = _add_prog(T, "s1_both_false_ovf", sc, "row", "ans", fields + [
            ("p", "times", "a|b"),
            ("w", "is whole number", "p"),
            ("f", "is", "a|0"),
            ("ans", "both", "f|w"),
        ])
        self.assertEqual(_run_sql(T, *k_both_false, ["a", "b"], [{"a": 2**40, "b": 2**40}])[1], [(0, None)])
        k_any_true = _add_prog(T, "s1_any_true_ovf", sc, "row", "ans", fields + [
            ("p", "times", "a|b"),
            ("w", "is whole number", "p"),
            ("tr", "at least", "a|1"),
            ("ans", "any of", "tr|w"),
        ])
        self.assertEqual(_run_sql(T, *k_any_true, ["a", "b"], [{"a": 2**40, "b": 2**40}])[1], [(1, None)])
        k_sib = _add_prog(T, "s1_unread_sib_iwn", sc, "row", "ans", fields + [
            ("p", "times", "a|b"),
            ("w", "is whole number", "p"),
            ("r1", "new row", '"w"|w'),
            ("r2", "with", 'r1|"k"|42'),
            ("ans", "field", 'r2|"k"'),
        ])
        self.assertEqual(_run_sql(T, *k_sib, ["a", "b"], [{"a": 2**40, "b": 2**40}])[1], [(42,)])

        # Ordinary hold + overflow in strict arithmetic stays an ordinary hold (-> False in is whole number).
        k_ord_ovf = _add_prog(T, "s1_ord_plus_ovf", sc, "row", "ans", fields + [
            ("p", "times", "a|b"),
            ("h", "held when", '1|5|"missing"'),
            ("s", "plus", "h|p"),
            ("ans", "is whole number", "s"),
        ])
        self.assertEqual(_run_sql(T, *k_ord_ovf, ["a", "b"], [{"a": 2**40, "b": 2**40}])[1], [(0, None)])

    def test_s1_list_reductions_carry_limit_with_unselected_controls(self):
        """PR 1264 review blocker #2: add up, first/last/smallest/largest of preserve range limits and stay lazy."""
        T = dl.Language()
        sc = "tables"
        fields = [("a", "field", 'row|"a"'), ("b", "field", 'row|"b"')]
        _add_prog(T, "s1_prodrow", sc, "row", "ans", fields + [("ans", "times", "a|b")])

        for op in ("add up", "first of", "last of", "smallest of", "largest of"):
            with self.subTest(op=op):
                k = _add_prog(T, "s1_red_" + op.replace(" ", "_"), sc, "rows", "ans", [
                    ("ps", "each", "rows|s1_prodrow"),
                    ("s", op, "ps"),
                    ("ans", "is whole number", "s"),
                ])
                # Single overflowing item -> range hold across all 5 ops.
                # Checked add up also rejects out-of-range input integers in Python.
                self.assertIs(dl.run(T, *k, {"rows": [{"a": 2**40, "b": 2**40}]}), op != "add up")
                self.assertEqual(
                    _run_sql(T, *k, ["a", "b"], [{"a": 2**40, "b": 2**40}])[1],
                    [(None, "times outside 64-bit integer range")],
                )
                # In-range control -> True (1, None).
                self.assertIs(dl.run(T, *k, {"rows": [{"a": 2, "b": 3}]}), True)
                self.assertEqual(_run_sql(T, *k, ["a", "b"], [{"a": 2, "b": 3}])[1], [(1, None)])
                # Empty list control -> matches Python (True for add up -> 0; False for held empty picks).
                py_empty = dl.run(T, *k, {"rows": []})
                self.assertEqual(_run_sql(T, *k, ["a", "b"], [])[1], [(1 if py_empty else 0, None)])

        # Negative controls for first of / last of: unselected overflowing item must NOT taint the selected item.
        self.assertEqual(
            _run_sql(T, "s1_red_first_of", sc, ["a", "b"], [{"a": 2, "b": 3}, {"a": 2**40, "b": 2**40}])[1],
            [(1, None)],
        )
        self.assertEqual(
            _run_sql(T, "s1_red_last_of", sc, ["a", "b"], [{"a": 2**40, "b": 2**40}, {"a": 2, "b": 3}])[1],
            [(1, None)],
        )
        # Positive controls: selected overflowing item holds even beside an in-range item.
        self.assertEqual(
            _run_sql(T, "s1_red_first_of", sc, ["a", "b"], [{"a": 2**40, "b": 2**40}, {"a": 2, "b": 3}])[1],
            [(None, "times outside 64-bit integer range")],
        )
        self.assertEqual(
            _run_sql(T, "s1_red_last_of", sc, ["a", "b"], [{"a": 2, "b": 3}, {"a": 2**40, "b": 2**40}])[1],
            [(None, "times outside 64-bit integer range")],
        )

        # Mix a fake-note ordinary hold ("times outside 64-bit integer range") with a real overflow in one list.
        _add_prog(T, "s1_maybe_fake", sc, "row", "ans", fields + [
            ("p", "times", "a|b"),
            ("flag", "is", "a|2"),
            ("ans", "held when", 'flag|p|"times outside 64-bit integer range"'),
        ])
        mix_rows = [{"a": 2, "b": 3}, {"a": 2**40, "b": 2**40}]
        for op in ("first of", "last of", "smallest of", "largest of", "add up"):
            with self.subTest(mix_op=op):
                k = _add_prog(T, "s1_mix_" + op.replace(" ", "_"), sc, "rows", "ans", [
                    ("ps", "each", "rows|s1_maybe_fake"),
                    ("s", op, "ps"),
                    ("ans", "is whole number", "s"),
                ])
                got = _run_sql(T, *k, ["a", "b"], mix_rows)[1]
                if op == "last of":
                    self.assertEqual(got, [(None, "times outside 64-bit integer range")])
                else:
                    # first picks the ordinary note; smallest/largest/add up definitely hold on row 0 in Python.
                    self.assertIs(dl.run(T, *k, {"rows": mix_rows}), False)
                    self.assertEqual(got, [(0, None)])

        # Direct add up integer overflow (all items in-range, sum > 2^63-1) -> is whole number preserves range hold.
        _add_prog(T, "s1_just_a", sc, "row", "ans", [("ans", "field", 'row|"a"')])
        k_sum = _add_prog(T, "s1_add_up_self_ovf", sc, "rows", "ans", [
            ("xs", "each", "rows|s1_just_a"),
            ("s", "add up", "xs"),
            ("ans", "is whole number", "s"),
        ])
        self.assertEqual(
            _run_sql(T, *k_sum, ["a"], [{"a": 2**62}, {"a": 2**62}])[1],
            [(None, "add up outside 64-bit integer range")],
        )

        # Grouped (each pile) correlated reductions also preserve range limits and unselected controls.
        _add_prog(T, "s1_gkey", sc, "row", "ans", [("ans", "field", 'row|"g"')])
        for op in ("add up", "first of", "last of", "smallest of", "largest of"):
            with self.subTest(grouped_op=op):
                pile = _add_prog(T, "s1_pile_" + op.replace(" ", "_"), sc, "rows", "ans", [
                    ("ps", "each", "rows|s1_prodrow"),
                    ("s", op, "ps"),
                    ("ans", "is whole number", "s"),
                ])
                grp = _add_prog(T, "s1_grp_" + op.replace(" ", "_"), sc, "rows", "ans", [
                    ("gs", "group", "rows|s1_gkey"),
                    ("ans", "each pile", "gs|%s" % pile[0]),
                ])
                rows = [
                    {"g": "A", "a": 2, "b": 3},
                    {"g": "A", "a": 2**40, "b": 2**40},
                    {"g": "B", "a": 2, "b": 3},
                ]
                got = _run_sql(T, *grp, ["g", "a", "b"], rows)[1]
                if op == "first of":
                    self.assertEqual(got, [("A", None, 1, None), ("B", None, 1, None)])
                else:
                    self.assertEqual(got, [("A", None, None, "times outside 64-bit integer range"), ("B", None, 1, None)])


if __name__ == "__main__":
    unittest.main()
