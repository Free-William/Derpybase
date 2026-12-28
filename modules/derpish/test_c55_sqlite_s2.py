# SPDX-License-Identifier: Apache-2.0
"""Red-first regression suite for C55 SQLite S2: typed boolean tags.

Verifies that SQLite keeps Derpish yes/no flags distinct from whole numbers
across:
  1. `is` (both directions, static/dynamic/conditional booleans, float/text/NULL
     controls, held-first precedence, and decisive `both`/`any of`).
  2. `is one of` against `@ctx` lists (integer lists, non-colliding integer
     lists, string lists, exact-match float/bool settlement, conditional flags).
  3. Per-row boolean tags (`b`) across scalar `_TRel` pipelines: `each`, `keep`,
     `without repeats`, `in order of`, `not in`, `count different`, `either` on
     lists, `first of`, `last of`, `smallest of`, `largest of`, and `is whole
     number` over mixed `[True, 1, False, 0]` lists (including reverse table
     insertion order with explicit `order_col`).
  4. `group` + `keys of` + `each pile` with mixed boolean/integer/float/held
     keys and mixed boolean/integer pile items (never merging `True` with `1`,
     while still merging identical `Held` keys regardless of boolean tag).
  5. `whole number field` on constructed rows holding computed booleans,
     `is empty` formatting, JSON serialization of mixed booleans, and memo
     isolation between `_StaticBool("1")` and integer literal `1`.
"""

import json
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
        says="%s {1}" % name, about="C55 SQLite S2 test", source="C55-S2",
        approval="approved",
    )
    T.steps[key] = [
        dict(program=name, scope=scope, step=str(i), name=n, word=w, args=a)
        for i, (n, w, a) in enumerate(steps, 1)
    ]
    return key


def _run_sql(T, prog, scope, cols, rows, *, reverse_insert=True):
    """Insert rows (reversed by default to verify order_col) and run to_sql."""
    con = sqlite3.connect(":memory:")
    try:
        all_cols = ["_ord"] + list(cols)
        cols_ddl = ", ".join('"%s"' % c.replace('"', '""') for c in all_cols)
        con.execute("CREATE TABLE t (%s)" % cols_ddl)
        numbered = [(i, [r.get(c) for c in cols]) for i, r in enumerate(rows)]
        if reverse_insert:
            numbered = list(reversed(numbered))
        if numbered:
            ph = ", ".join("?" for _ in all_cols)
            con.executemany(
                "INSERT INTO t VALUES (%s)" % ph,
                [[i] + vals for i, vals in numbered],
            )
        sql = cp.to_sql(T, prog, scope, "t", order_col="_ord")
        cur = con.execute(sql)
        col_names = [d[0] for d in cur.description]
        return col_names, cur.fetchall(), sql
    finally:
        con.close()


class TestC55SqliteS2(unittest.TestCase):
    # ------------------------------------------------------------------ 1. `is`
    def test_s2_is_bool_vs_int_and_controls(self):
        T = dl.Language()
        sc = "tables"
        _add_prog(T, "s2_is_bi", sc, "row", "ans", [
            ("x", "field", 'row|"x"'),
            ("y", "field", 'row|"y"'),
            ("f", "at least", "x|1"),
            ("ans", "is", "f|y"),
        ])
        _add_prog(T, "s2_is_ib", sc, "row", "ans", [
            ("x", "field", 'row|"x"'),
            ("y", "field", 'row|"y"'),
            ("f", "at least", "x|1"),
            ("ans", "is", "y|f"),
        ])
        probe_rows = [
            {"x": 5, "y": 1},      # True vs 1 -> Held
            {"x": 0, "y": 0},      # False vs 0 -> Held
            {"x": 5, "y": 0},      # True vs 0 -> False
            {"x": 0, "y": 1},      # False vs 1 -> False
            {"x": 5, "y": 2},      # True vs 2 -> False
            {"x": 5, "y": 1.0},    # True vs 1.0 -> True (same_value only holds bool vs int)
            {"x": 0, "y": 0.0},    # False vs 0.0 -> True
            {"x": 5, "y": "1"},    # True vs "1" -> False
            {"x": 5, "y": None},   # True vs None -> False
            {"x": None, "y": 1},   # Held vs 1 -> original hold propagates (no collision)
        ]
        for pname in ("s2_is_bi", "s2_is_ib"):
            _, out, _ = _run_sql(T, pname, sc, ["x", "y"], probe_rows)
            for r, got in zip(probe_rows, out):
                want = dl.run(T, pname, sc, {"row": r})
                with self.subTest(prog=pname, row=r):
                    if isinstance(want, dl.Held):
                        self.assertIsNone(got[0])
                        if r["x"] is not None:
                            self.assertEqual(got[1], want.note)
                    else:
                        self.assertEqual(bool(got[0]), want)
                        self.assertIsNone(got[1])

        # Conditional boolean on one or both sides of `is`
        _add_prog(T, "s2_is_cond_both", sc, "row", "ans", [
            ("c1", "field", 'row|"c1"'),
            ("c2", "field", 'row|"c2"'),
            ("x", "field", 'row|"x"'),
            ("y", "field", 'row|"y"'),
            ("b1", "at least", "x|1"),
            ("b2", "at least", "y|1"),
            ("v1", "either", "c1|b1|x"),
            ("v2", "either", "c2|b2|y"),
            ("ans", "is", "v1|v2"),
        ])
        cond_rows = [
            {"c1": 1, "c2": 0, "x": 5, "y": 1},    # True vs int 1 -> Held
            {"c1": 0, "c2": 1, "x": 1, "y": 5},    # int 1 vs True -> Held
            {"c1": 1, "c2": 1, "x": 5, "y": 9},    # True vs True -> True
            {"c1": 0, "c2": 0, "x": 1, "y": 1},    # int 1 vs int 1 -> True
            {"c1": 1, "c2": 0, "x": 5, "y": 1.0},  # True vs float 1.0 -> True
            {"c1": 0, "c2": 1, "x": 1.0, "y": 5},  # float 1.0 vs True -> True
            {"c1": 1, "c2": 0, "x": 0, "y": 0},    # False vs int 0 -> Held
            {"c1": 1, "c2": 0, "x": 5, "y": 0},    # True vs int 0 -> False
        ]
        _, out_c, _ = _run_sql(T, "s2_is_cond_both", sc, ["c1", "c2", "x", "y"], cond_rows)
        for r, got in zip(cond_rows, out_c):
            want = dl.run(T, "s2_is_cond_both", sc, {"row": r})
            with self.subTest(cond_row=r):
                if isinstance(want, dl.Held):
                    self.assertIsNone(got[0])
                    self.assertEqual(got[1], want.note)
                else:
                    self.assertEqual(bool(got[0]), want)
                    self.assertIsNone(got[1])

        # Decisive `both`/`any of` override ordinary bool-vs-int hold, and `is whole number` returns False
        _add_prog(T, "s2_decisive_both", sc, "row", "ans", [
            ("x", "field", 'row|"x"'),
            ("y", "field", 'row|"y"'),
            ("g", "field", 'row|"g"'),
            ("f", "at least", "x|1"),
            ("eq", "is", "f|y"),
            ("ans", "both", "g|eq"),
        ])
        _add_prog(T, "s2_decisive_any", sc, "row", "ans", [
            ("x", "field", 'row|"x"'),
            ("y", "field", 'row|"y"'),
            ("g", "field", 'row|"g"'),
            ("f", "at least", "x|1"),
            ("eq", "is", "f|y"),
            ("ans", "any of", "g|eq"),
        ])
        _add_prog(T, "s2_whole_of_eq", sc, "row", "ans", [
            ("x", "field", 'row|"x"'),
            ("y", "field", 'row|"y"'),
            ("f", "at least", "x|1"),
            ("eq", "is", "f|y"),
            ("ans", "is whole number", "eq"),
        ])
        dec_rows = [{"x": 5, "y": 1, "g": 0}, {"x": 5, "y": 1, "g": 1}]
        _, ob, _ = _run_sql(T, "s2_decisive_both", sc, ["x", "y", "g"], dec_rows)
        self.assertEqual(ob[0], (0, None))
        self.assertIsNone(ob[1][0])
        self.assertEqual(ob[1][1], "value compares a yes/no flag with a whole number")
        _, oa, _ = _run_sql(T, "s2_decisive_any", sc, ["x", "y", "g"], dec_rows)
        self.assertIsNone(oa[0][0])
        self.assertEqual(oa[0][1], "value compares a yes/no flag with a whole number")
        self.assertEqual(oa[1], (1, None))
        _, ow, _ = _run_sql(T, "s2_whole_of_eq", sc, ["x", "y"], [{"x": 5, "y": 1}])
        self.assertEqual(ow[0][0], 0)

    # ------------------------------------------------------------ 2. `is one of`
    def test_s2_is_one_of_bool_vs_int(self):
        T = dl.Language()
        sc = "tables"
        T.context[(sc, "s2_ints_012")] = dict(name="s2_ints_012", scope=sc, value="0|1|2", kind="numbers")
        T.context[(sc, "s2_ints_12")] = dict(name="s2_ints_12", scope=sc, value="1|2", kind="numbers")
        T.context[(sc, "s2_ints_23")] = dict(name="s2_ints_23", scope=sc, value="2|3", kind="numbers")
        T.context[(sc, "s2_texts_01")] = dict(name="s2_texts_01", scope=sc, value="0|1", kind="list")

        for cname in ("s2_ints_012", "s2_ints_12", "s2_ints_23", "s2_texts_01"):
            _add_prog(T, "s2_in_" + cname, sc, "row", "ans", [
                ("x", "field", 'row|"x"'),
                ("f", "at least", "x|1"),
                ("ans", "is one of", "f|@" + cname),
            ])
            rows = [{"x": 5}, {"x": 0}]
            _, out, _ = _run_sql(T, "s2_in_" + cname, sc, ["x"], rows)
            for r, got in zip(rows, out):
                want = dl.run(T, "s2_in_" + cname, sc, {"row": r})
                with self.subTest(ctx=cname, row=r):
                    if isinstance(want, dl.Held):
                        self.assertIsNone(got[0])
                        self.assertEqual(got[1], want.note)
                    else:
                        self.assertEqual(bool(got[0]), want)
                        if len(got) > 1:
                            self.assertIsNone(got[1])

        # Conditional boolean in `is one of` (both row-level and table-level)
        _add_prog(T, "s2_in_cond_row", sc, "row", "ans", [
            ("c", "field", 'row|"c"'),
            ("x", "field", 'row|"x"'),
            ("f", "at least", "x|1"),
            ("v", "either", "c|f|x"),
            ("ans", "is one of", "v|@s2_ints_012"),
        ])
        _add_prog(T, "s2_in_cond_list", sc, "rows", "ans", [
            ("ans", "each", "rows|s2_in_cond_row"),
        ])
        cond_rows = [
            {"c": 1, "x": 5},    # True in [0,1,2] -> Held
            {"c": 1, "x": 0},    # False in [0,1,2] -> Held
            {"c": 0, "x": 1},    # int 1 in [0,1,2] -> True
            {"c": 0, "x": 9},    # int 9 in [0,1,2] -> False
            {"c": 0, "x": 1.0},  # float 1.0 in [0,1,2] -> True
        ]
        for pname, is_list in (("s2_in_cond_row", False), ("s2_in_cond_list", True)):
            _, out, _ = _run_sql(T, pname, sc, ["c", "x"], cond_rows)
            for r, got in zip(cond_rows, out):
                want = dl.run(T, "s2_in_cond_row", sc, {"row": r})
                with self.subTest(prog=pname, row=r):
                    if isinstance(want, dl.Held):
                        self.assertIsNone(got[0])
                        self.assertEqual(got[1], want.note)
                    else:
                        self.assertEqual(bool(got[0]), want)
                        self.assertIsNone(got[1])

    # ------------------------------------------ 3. Scalar `_TRel` boolean tags
    def test_s2_mixed_list_ops_and_selectors(self):
        T = dl.Language()
        sc = "tables"
        # Produces bool True/False when c=1, raw x (int/float/text/None) when c=0, or Held when h=1
        _add_prog(T, "s2_mix", sc, "row", "ans", [
            ("c", "field", 'row|"c"'),
            ("x", "field", 'row|"x"'),
            ("h", "field", 'row|"h"'),
            ("f", "at least", "x|1"),
            ("v", "either", "c|f|x"),
            ("ans", "held when", 'h|v|"bad"'),
        ])
        _add_prog(T, "s2_is_one", sc, "v", "ans", [
            ("ans", "is", "v|1"),
        ])
        _add_prog(T, "s2_id", sc, "v", "ans", [
            ("ans", "held when", '0|v|"never"'),
        ])
        _add_prog(T, "s2_cnt_diff", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("ans", "count different", "xs"),
        ])
        _add_prog(T, "s2_uniq", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("ans", "without repeats", "xs"),
        ])
        _add_prog(T, "s2_uniq_whole", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("u", "without repeats", "xs"),
            ("ans", "each", "u|is whole number"),
        ])
        _add_prog(T, "s2_each_is_one", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("ans", "each", "xs|s2_is_one"),
        ])
        _add_prog(T, "s2_keep_whole_cnt", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("ks", "keep", "xs|is whole number"),
            ("ans", "count", "ks"),
        ])
        _add_prog(T, "s2_first_is_whole", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("v", "first of", "xs"),
            ("ans", "is whole number", "v"),
        ])
        _add_prog(T, "s2_last_is_whole", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("v", "last of", "xs"),
            ("ans", "is whole number", "v"),
        ])
        _add_prog(T, "s2_first_is_1", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("v", "first of", "xs"),
            ("ans", "is", "v|1"),
        ])
        _add_prog(T, "s2_last_is_1", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("v", "last of", "xs"),
            ("ans", "is", "v|1"),
        ])
        _add_prog(T, "s2_smallest_is_whole", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("v", "smallest of", "xs"),
            ("ans", "is whole number", "v"),
        ])
        _add_prog(T, "s2_largest_is_whole", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("v", "largest of", "xs"),
            ("ans", "is whole number", "v"),
        ])
        _add_prog(T, "s2_smallest_is_1", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("v", "smallest of", "xs"),
            ("ans", "is", "v|1"),
        ])
        _add_prog(T, "s2_order_preserve_b", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("ys", "in order of", "xs|s2_id"),
            ("ans", "each", "ys|is whole number"),
        ])

        # Mix of True, 1, 1.0, False, 0, plus duplicate Held("bad") from both bool and int branches!
        rows = [
            {"c": 1, "x": 5, "h": 0},    # True
            {"c": 0, "x": 1, "h": 0},    # int 1
            {"c": 0, "x": 1.0, "h": 0},  # float 1.0
            {"c": 1, "x": 0, "h": 0},    # False
            {"c": 0, "x": 0, "h": 0},    # int 0
            {"c": 1, "x": 5, "h": 1},    # Held("bad") from bool arm
            {"c": 0, "x": 1, "h": 1},    # Held("bad") from int arm -> MUST merge with above Held!
        ]
        # count different: {True, 1, 1.0, False, 0, Held("bad")} = 6 (NOT 4, NOT 7!)
        _, out_cd, _ = _run_sql(T, "s2_cnt_diff", sc, ["c", "x", "h"], rows)
        want_cd = dl.run(T, "s2_cnt_diff", sc, {"rows": rows})
        self.assertEqual(want_cd, 6)
        self.assertEqual(out_cd, [(6,)])

        # without repeats: 6 items, preserving exact per-item boolean tags!
        _, out_u, _ = _run_sql(T, "s2_uniq", sc, ["c", "x", "h"], rows)
        want_u = dl.run(T, "s2_uniq", sc, {"rows": rows})
        self.assertEqual(len(out_u), len(want_u))
        self.assertEqual(len(out_u), 6)
        _, out_uw, _ = _run_sql(T, "s2_uniq_whole", sc, ["c", "x", "h"], rows)
        want_uw = dl.run(T, "s2_uniq_whole", sc, {"rows": rows})
        self.assertEqual([bool(r[0]) for r in out_uw], want_uw)

        # each(xs, is 1) -> True holds, int 1 is True, 1.0 is True, False is False, 0 is False, Held propagates "bad"
        _, out_e1, _ = _run_sql(T, "s2_each_is_one", sc, ["c", "x", "h"], rows)
        want_e1 = dl.run(T, "s2_each_is_one", sc, {"rows": rows})
        for got, want in zip(out_e1, want_e1):
            if isinstance(want, dl.Held):
                self.assertIsNone(got[0])
                self.assertEqual(got[1], want.note)
            else:
                self.assertEqual(bool(got[0]), want)
                self.assertIsNone(got[1])

        # keep(xs, is whole number) -> keeps only int 1 and int 0 -> count = 2
        _, out_kw, _ = _run_sql(T, "s2_keep_whole_cnt", sc, ["c", "x", "h"], rows)
        self.assertEqual(out_kw[0][0], 2)

        # Order-sensitive tie breaking for first/last/smallest/largest on [True, 1] vs [1, True]
        pair_bool_first = [{"c": 1, "x": 5, "h": 0}, {"c": 0, "x": 1, "h": 0}]  # [True, 1]
        pair_int_first = [{"c": 0, "x": 1, "h": 0}, {"c": 1, "x": 5, "h": 0}]   # [1, True]
        for label, pair in (("bool_first", pair_bool_first), ("int_first", pair_int_first)):
            for pname in (
                "s2_first_is_whole", "s2_last_is_whole",
                "s2_first_is_1", "s2_last_is_1",
                "s2_smallest_is_whole", "s2_largest_is_whole",
                "s2_smallest_is_1", "s2_order_preserve_b",
            ):
                with self.subTest(order=label, prog=pname):
                    _, out, _ = _run_sql(T, pname, sc, ["c", "x", "h"], pair)
                    want = dl.run(T, pname, sc, {"rows": pair})
                    if isinstance(want, list):
                        self.assertEqual([bool(r[0]) for r in out], want)
                    elif isinstance(want, dl.Held):
                        self.assertIsNone(out[0][0])
                        self.assertEqual(out[0][1], want.note)
                    else:
                        self.assertEqual(bool(out[0][0]), want)

        # `not in` keeps per-item boolean tags on surviving elements
        _add_prog(T, "s2_drop", sc, "row", "ans", [("ans", "field", 'row|"d"')])
        _add_prog(T, "s2_not_in_whole", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix"),
            ("ds", "each", "rows|s2_drop"),
            ("rem", "not in", "xs|ds"),
            ("ans", "each", "rem|is whole number"),
        ])
        ni_rows = [
            {"c": 1, "x": 5, "h": 0, "d": 9},  # True survives
            {"c": 0, "x": 1, "h": 0, "d": 9},  # int 1 survives
            {"c": 0, "x": 9, "h": 0, "d": 9},  # int 9 dropped
        ]
        _, out_ni, _ = _run_sql(T, "s2_not_in_whole", sc, ["c", "x", "h", "d"], ni_rows)
        self.assertEqual([bool(r[0]) for r in out_ni], [False, True])

        # `either` choosing between a boolean list and an integer list preserves per-item tags
        _add_prog(T, "s2_flag_item", sc, "row", "ans", [
            ("x", "field", 'row|"x"'),
            ("ans", "at least", "x|1"),
        ])
        _add_prog(T, "s2_int_item", sc, "row", "ans", [
            ("x", "field", 'row|"x"'),
            ("ans", "field", 'row|"x"'),
        ])
        _add_prog(T, "s2_either_list_whole", sc, "rows", "ans", [
            ("bs", "each", "rows|s2_flag_item"),
            ("ns", "each", "rows|s2_int_item"),
            ("c", "first of", "ns"),
            ("picked", "either", "c|bs|ns"),
            ("one", "first of", "picked"),
            ("ans", "is whole number", "one"),
        ])
        _, out_el_true, _ = _run_sql(T, "s2_either_list_whole", sc, ["x"], [{"x": 1}])
        _, out_el_false, _ = _run_sql(T, "s2_either_list_whole", sc, ["x"], [{"x": 0}])
        self.assertEqual(out_el_true[0][0], 0)   # picked bool list -> True -> not whole number
        self.assertEqual(out_el_false[0][0], 1)  # picked int list -> 0 -> whole number

        # Empty list control for mixed-boolean first/last/smallest/largest
        for pname in ("s2_first_is_whole", "s2_last_is_whole", "s2_smallest_is_whole", "s2_largest_is_whole"):
            _, out_empty, _ = _run_sql(T, pname, sc, ["c", "x", "h"], [])
            self.assertEqual(out_empty[0][0], 0, pname)

    # ------------------------------------- 4. `group` + `keys of` + `each pile`
    def test_s2_group_keys_and_each_pile_bool_vs_int(self):
        T = dl.Language()
        sc = "tables"
        _add_prog(T, "s2_key", sc, "row", "ans", [
            ("c", "field", 'row|"c"'),
            ("k", "field", 'row|"k"'),
            ("h", "field", 'row|"h"'),
            ("f", "at least", "k|1"),
            ("v", "either", "c|f|k"),
            ("ans", "held when", 'h|v|"bad key"'),
        ])
        _add_prog(T, "s2_val", sc, "row", "ans", [("ans", "field", 'row|"v"')])
        _add_prog(T, "s2_pile_sum", sc, "rows", "ans", [
            ("vs", "each", "rows|s2_val"),
            ("ans", "add up", "vs"),
        ])
        _add_prog(T, "s2_grp_sum", sc, "rows", "ans", [
            ("gs", "group", "rows|s2_key"),
            ("ans", "each pile", "gs|s2_pile_sum"),
        ])
        _add_prog(T, "s2_grp_keys_whole", sc, "rows", "ans", [
            ("gs", "group", "rows|s2_key"),
            ("ks", "keys of", "gs"),
            ("ans", "each", "ks|is whole number"),
        ])
        _add_prog(T, "s2_grp_keys_cnt", sc, "rows", "ans", [
            ("gs", "group", "rows|s2_key"),
            ("ks", "keys of", "gs"),
            ("ans", "count", "ks"),
        ])
        # Group over a scalar list of mixed booleans/ints, then `count different` inside each pile!
        _add_prog(T, "s2_scalar_grp_key", sc, "v", "ans", [
            ("ans", "is whole number", "v"),
        ])
        _add_prog(T, "s2_pile_cd", sc, "xs", "ans", [
            ("ans", "count different", "xs"),
        ])
        _add_prog(T, "s2_scalar_grp_cd", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_key"),
            ("gs", "group", "xs|s2_scalar_grp_key"),
            ("ans", "each pile", "gs|s2_pile_cd"),
        ])

        # Interleaved True, 1, 1.0, False, 0, plus Held("bad key") from both bool and int arms
        rows = [
            {"c": 1, "k": 5, "h": 0, "v": 10},    # key True
            {"c": 0, "k": 1, "h": 0, "v": 100},   # key int 1
            {"c": 0, "k": 1.0, "h": 0, "v": 1000},# key float 1.0
            {"c": 1, "k": 9, "h": 0, "v": 20},    # key True -> total 30
            {"c": 0, "k": 1, "h": 0, "v": 200},   # key int 1 -> total 300
            {"c": 1, "k": 0, "h": 0, "v": 3},     # key False -> total 3
            {"c": 0, "k": 0, "h": 0, "v": 7},     # key int 0 -> total 7
            {"c": 1, "k": 5, "h": 1, "v": 4},     # key Held("bad key") (bool arm)
            {"c": 0, "k": 1, "h": 1, "v": 5},     # key Held("bad key") (int arm) -> merges to total 9!
        ]
        want_g = dl.run(T, "s2_grp_sum", sc, {"rows": rows})
        _, out_g, _ = _run_sql(T, "s2_grp_sum", sc, ["c", "k", "h", "v"], rows)
        # Expected 6 groups in order: False(3), 0(7), True(30), 1(300), 1.0(1000), Held("bad key")(9)
        self.assertEqual(len(want_g), 6)
        self.assertEqual(len(out_g), 6)
        self.assertEqual([r[2] for r in out_g], [3, 7, 30, 300, 1000, 9])
        self.assertEqual([r[1] for r in out_g], [None, None, None, None, None, "bad key"])

        # `keys of` preserves per-key boolean tags -> [False, True, False, True, False, False]
        _, out_kw, _ = _run_sql(T, "s2_grp_keys_whole", sc, ["c", "k", "h", "v"], rows)
        want_kw = dl.run(T, "s2_grp_keys_whole", sc, {"rows": rows})
        self.assertEqual([bool(r[0]) for r in out_kw], want_kw)

        # Since #1242/#1272 (Held is never a value), counting keys that include a Held key is Held,
        # with that key's reason, in the interpreter and in SQLite alike.
        _, out_kc, _ = _run_sql(T, "s2_grp_keys_cnt", sc, ["c", "k", "h", "v"], rows)
        want_kc = dl.run(T, "s2_grp_keys_cnt", sc, {"rows": rows})
        self.assertIsInstance(want_kc, dl.Held)
        self.assertIn("bad key", str(want_kc))
        self.assertEqual(out_kc, [(None, "bad key")])

        # Grouped scalar list preserves per-item `b` inside each pile!
        _, out_scd, _ = _run_sql(T, "s2_scalar_grp_cd", sc, ["c", "k", "h", "v"], rows)
        want_scd = dl.run(T, "s2_scalar_grp_cd", sc, {"rows": rows})
        # False pile: {True, False, 1.0, Held("bad key")} = 4; True pile: {0, 1} = 2
        self.assertEqual([r[2] for r in out_scd], [want_scd[k] for k in dl.group_keys(want_scd)])
        self.assertEqual([r[2] for r in out_scd], [4, 2])

    # --------------------- 5. `whole number field`, `is empty`, JSON, memo key
    def test_s2_whole_field_json_and_static_bool_memo(self):
        T = dl.Language()
        sc = "tables"
        # whole number field on constructed row holding a computed boolean must HOLD (not accept 1/0)
        _add_prog(T, "s2_wf_bool", sc, "row", "ans", [
            ("c", "field", 'row|"c"'),
            ("x", "field", 'row|"x"'),
            ("f", "at least", "x|1"),
            ("v", "either", "c|f|x"),
            ("r2", "new row", '"n"|v'),
            ("ans", "whole number field", 'r2|"n"'),
        ])
        wf_rows = [
            {"c": 1, "x": 5},  # True -> Held("n True is not a whole number")
            {"c": 1, "x": 0},  # False -> Held("n False is not a whole number")
            {"c": 0, "x": 1},  # int 1 -> 1
        ]
        _, out_wf, _ = _run_sql(T, "s2_wf_bool", sc, ["c", "x"], wf_rows)
        for r, got in zip(wf_rows, out_wf):
            want = dl.run(T, "s2_wf_bool", sc, {"row": r})
            if isinstance(want, dl.Held):
                self.assertIsNone(got[0])
                self.assertEqual(got[1], want.note)
            else:
                self.assertEqual(got, (want, None))

        # `is empty` on a boolean says 'True is not text' / 'False is not text'
        _add_prog(T, "s2_empty_bool", sc, "row", "ans", [
            ("x", "field", 'row|"x"'),
            ("f", "at least", "x|1"),
            ("ans", "is empty", "f"),
        ])
        _, out_em, _ = _run_sql(T, "s2_empty_bool", sc, ["x"], [{"x": 5}, {"x": 0}])
        self.assertEqual(out_em, [(None, "True is not text"), (None, "False is not text")])

        # JSON serialization of mixed boolean/int (row-level + guarded `first of(mixed_list)`) emits JSON true vs 1
        _add_prog(T, "s2_mix_row", sc, "row", "ans", [
            ("c", "field", 'row|"c"'),
            ("x", "field", 'row|"x"'),
            ("f", "is", "x|5"),
            ("ans", "either", "c|f|x"),
        ])
        _add_prog(T, "s2_json_row", sc, "row", "ans", [
            ("v", "s2_mix_row", "row"),
            ("ans", "new row", '"v"|v'),
        ])
        _, out_jr, _ = _run_sql(T, "s2_json_row", sc, ["c", "x"], [{"c": 1, "x": 5}, {"c": 0, "x": 1}])
        self.assertIs(json.loads(out_jr[0][0])["v"], True)
        self.assertIs(type(json.loads(out_jr[1][0])["v"]), int)
        self.assertEqual(json.loads(out_jr[1][0])["v"], 1)

        _add_prog(T, "s2_json_first", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix_row"),
            ("one", "first of", "xs"),
            ("n", "count", "xs"),
            ("empty", "is", "n|0"),
            ("r", "new row", '"v"|one'),
            ("ans", "held when", 'empty|r|"empty"'),
        ])
        _, out_jb, _ = _run_sql(T, "s2_json_first", sc, ["c", "x"], [{"c": 1, "x": 5}])
        _, out_ji, _ = _run_sql(T, "s2_json_first", sc, ["c", "x"], [{"c": 0, "x": 1}])
        self.assertIs(json.loads(out_jb[0][0])["v"], True)
        self.assertIs(type(json.loads(out_ji[0][0])["v"]), int)
        self.assertEqual(json.loads(out_ji[0][0])["v"], 1)

        # Memo isolation: calling the same helper on _StaticBool("1") and literal 1 must not collide
        _add_prog(T, "s2_check_whole", sc, "v", "ans", [
            ("ans", "is whole number", "v"),
        ])
        _add_prog(T, "s2_memo_pair", sc, "rows", "ans", [
            ("r", "new row", '"a"|1'),
            ("ks", "keys of", "r"),
            ("sb", "is one of", '"a"|ks'),
            ("w_bool", "s2_check_whole", "sb"),
            ("w_int", "s2_check_whole", "1"),
            ("n_bool", "either", "w_bool|10|0"),
            ("n_int", "either", "w_int|1|0"),
            ("ans", "plus", "n_bool|n_int"),
        ])
        _, out_memo, _ = _run_sql(T, "s2_memo_pair", sc, ["x"], [{"x": 1}])
        want_memo = dl.run(T, "s2_memo_pair", sc, {"rows": [{"x": 1}]})
        self.assertEqual(want_memo, 1)  # w_bool=False -> 0, w_int=True -> 1 => 0 + 1 = 1
        self.assertEqual(out_memo[0][0], 1)

    # ----------- 6. Adversarial: selectors, held precedence, pre-group scalars
    def test_s2_adversarial_selectors_held_precedence_and_pre_group_scalars(self):
        T = dl.Language()
        sc = "tables"

        # 6a. smaller/larger/earlier/later of (flag, x) and (x, flag) fed into `is(..., 1)` and `is(..., 0)`
        for op in ("smaller of", "larger of", "earlier of", "later of"):
            for args in ("f|x", "x|f"):
                for target in ("0", "1"):
                    pname = "s2_%s_%s_%s" % (op.replace(" ", "_"), args.replace("|", "_"), target)
                    _add_prog(T, pname, sc, "row", "ans", [
                        ("a", "field", 'row|"a"'),
                        ("x", "field", 'row|"x"'),
                        ("f", "at least", "a|1"),
                        ("sel", op, args),
                        ("ans", "is", "sel|" + target),
                    ])
                    rows = [
                        {"a": 5, "x": 1},
                        {"a": 5, "x": 1.0},
                        {"a": 5, "x": 0},
                        {"a": 5, "x": 2},
                        {"a": 0, "x": 0},
                        {"a": 0, "x": 0.0},
                        {"a": 0, "x": 1},
                        {"a": 0, "x": -1},
                    ]
                    _, out, _ = _run_sql(T, pname, sc, ["a", "x"], rows)
                    for r, got in zip(rows, out):
                        want = dl.run(T, pname, sc, {"row": r})
                        with self.subTest(prog=pname, row=r):
                            if isinstance(want, dl.Held):
                                self.assertIsNone(got[0])
                                self.assertEqual(got[1], want.note)
                            else:
                                self.assertEqual(bool(got[0]), want)
                                self.assertIsNone(got[1])

        # 6b. `held when(c, flag, "note")` -> `is(h, 1)`: original hold beats bool-vs-int collision
        _add_prog(T, "s2_held_flag_is", sc, "row", "ans", [
            ("c", "field", 'row|"c"'),
            ("a", "field", 'row|"a"'),
            ("f", "at least", "a|1"),
            ("h", "held when", 'c|f|"original hold"'),
            ("ans", "is", "h|1"),
        ])
        _, out_hf, _ = _run_sql(T, "s2_held_flag_is", sc, ["c", "a"], [{"c": 1, "a": 5}, {"c": 0, "a": 5}, {"c": 0, "a": 0}])
        self.assertEqual(out_hf[0], (None, "original hold"))
        self.assertEqual(out_hf[1], (None, "value compares a yes/no flag with a whole number"))
        self.assertEqual(out_hf[2], (0, None))

        # 6c. Pre-group top-level scalar (guarded `either` over `each pile`) + mixed bool/int keys
        # plus tie-order reversal ([True, 1] vs [1, True])
        _add_prog(T, "s2_mix_key", sc, "row", "ans", [
            ("c", "field", 'row|"c"'),
            ("k", "field", 'row|"k"'),
            ("f", "at least", "k|1"),
            ("ans", "either", "c|f|k"),
        ])
        _add_prog(T, "s2_read_v", sc, "row", "ans", [("ans", "field", 'row|"v"')])
        _add_prog(T, "s2_pile_sum2", sc, "rows", "ans", [
            ("vs", "each", "rows|s2_read_v"),
            ("ans", "add up", "vs"),
        ])
        _add_prog(T, "s2_pre_scalar_grp", sc, "rows", "ans", [
            ("total_n", "count", "rows"),
            ("empty", "is", "total_n|0"),
            ("guard", "held when", 'empty|1|"empty table"'),
            ("gs", "group", "rows|s2_mix_key"),
            ("res", "each pile", "gs|s2_pile_sum2"),
            ("ans", "either", "guard|res|res"),
        ])
        rows_bt = [{"c": 1, "k": 5, "v": 10}, {"c": 0, "k": 1, "v": 100}]  # True first, then 1
        rows_ib = [{"c": 0, "k": 1, "v": 100}, {"c": 1, "k": 5, "v": 10}]  # 1 first, then True
        _, out_bt, _ = _run_sql(T, "s2_pre_scalar_grp", sc, ["c", "k", "v"], rows_bt)
        _, out_ib, _ = _run_sql(T, "s2_pre_scalar_grp", sc, ["c", "k", "v"], rows_ib)
        # True pile = 10, int-1 pile = 100, order matches first-seen!
        self.assertEqual([r[2] for r in out_bt], [10, 100])
        self.assertEqual([r[2] for r in out_ib], [100, 10])
        _, out_emp, _ = _run_sql(T, "s2_pre_scalar_grp", sc, ["c", "k", "v"], [])
        self.assertEqual(out_emp, [(None, None, None, "empty table")])

        # 6d. Cross-depth `s.` boolean join: top-level `first of(mixed)` compared inside `each`
        _add_prog(T, "s2_cmp_top_first", sc, "v", "ans", [
            ("ans", "is", "v|top_first"),
        ])
        _add_prog(T, "s2_cross_depth_is", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix_key"),
            ("top_first", "first of", "xs"),
            ("ans", "each", "xs|s2_cmp_top_first"),
        ])
        cd_rows = [{"c": 1, "k": 5}, {"c": 0, "k": 1}, {"c": 1, "k": 9}, {"c": 0, "k": 0}]  # [True, 1, True, 0]
        _, out_cd, _ = _run_sql(T, "s2_cross_depth_is", sc, ["c", "k"], cd_rows)
        # top_first = True: [True==True -> 1, 1==True -> Held, True==True -> 1, 0==True -> 0]
        self.assertEqual(out_cd[0], (1, None))
        self.assertEqual(out_cd[1], (None, "value compares a yes/no flag with a whole number"))
        self.assertEqual(out_cd[2], (1, None))
        self.assertEqual(out_cd[3], (0, None))

        # 6e. Inside `each pile`, `first of(pile) is 1` preserves per-group boolean tag
        _add_prog(T, "s2_grp_lbl", sc, "row", "ans", [("ans", "field", 'row|"g"')])
        _add_prog(T, "s2_pile_first_is_1", sc, "rows", "ans", [
            ("xs", "each", "rows|s2_mix_key"),
            ("f", "first of", "xs"),
            ("ans", "is", "f|1"),
        ])
        _add_prog(T, "s2_each_pile_first_is_1", sc, "rows", "ans", [
            ("gs", "group", "rows|s2_grp_lbl"),
            ("ans", "each pile", "gs|s2_pile_first_is_1"),
        ])
        ep_rows = [
            {"g": "A", "c": 1, "k": 5},  # pile A starts with True -> Held
            {"g": "A", "c": 0, "k": 1},
            {"g": "B", "c": 0, "k": 1},  # pile B starts with int 1 -> True (1)
            {"g": "B", "c": 1, "k": 5},
        ]
        _, out_ep, _ = _run_sql(T, "s2_each_pile_first_is_1", sc, ["g", "c", "k"], ep_rows)
        self.assertEqual(out_ep[0], ("A", None, None, "value compares a yes/no flag with a whole number"))
        self.assertEqual(out_ep[1], ("B", None, 1, None))

        # 6f. `is one of` exact-match float/bool settlement directly in _sql_apply_scalar
        val, h_col, r_col, e_col, nmh = cp._sql_apply_scalar(
            "is one of", cp.templates(T, "sql"), cp.templates(T, "sql reason"),
            ["1", "(1, 1.0)"], [None, None], [None, None], [None, None],
            boolean="1", flags=["1", None], choices_raw=[1, 1.0],
        )
        self.assertIsNone(r_col)
        con = sqlite3.connect(":memory:")
        try:
            self.assertEqual(con.execute("SELECT %s" % val).fetchone()[0], 1)
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
