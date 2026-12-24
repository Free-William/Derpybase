"""Regression tests for C55/B35 SQL scalar and table truthiness parity.

Verifies 4-way agreement (interpreter == loaded Python == standalone Python == SQLite SQL)
for `either`, `held when`, `not`, `both`, `any of`, and table-level `_TableSQL._truthy`
(`keep`, `count where`, `any where`, `every where`, table `held when`, table `either`)
across NULL, numbers, empty and non-empty text (including `'0'`, `'abc'`, whitespace under
COLLATE RTRIM/NOCASE, and NUL bytes), empty and non-empty blobs, lazy Held branches,
Kleene three-valued logic with Held operands, and eager parse-error precedence.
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


SCALAR_VALUES = [
    ("none", None),
    ("zero_int", 0),
    ("zero_real", 0.0),
    ("neg_zero", -0.0),
    ("one_int", 1),
    ("neg_one", -1),
    ("half_real", 0.5),
    ("tiny_real", 1e-300),
    ("empty_str", ""),
    ("str_zero", "0"),
    ("str_zero_dot", "0.0"),
    ("str_abc", "abc"),
    ("str_false", "false"),
    ("str_space", " "),
    ("str_spaces", "   "),
    ("str_tab", "\t"),
    ("str_nul", "\x00"),
    ("str_nul_a", "\x00a"),
    ("str_1abc", "1abc"),
    ("empty_blob", b""),
    ("blob_nul", b"\x00"),
    ("blob_zero", b"0"),
    ("blob_one", b"1"),
    ("blob_a", b"a"),
    ("blob_x01", b"\x01"),
]


def _load_standalone(lang, program, scope):
    src = cp.to_python(lang, program, scope)
    ns = {}
    exec(compile(src, "<standalone:%s>" % program, "exec"), ns)
    return ns["answer"], ns["Held"]


def _norm_scalar(val, held_cls=dl.Held):
    if isinstance(val, held_cls):
        return ("HELD", val.note)
    if isinstance(val, bool):
        return ("VAL", int(val))
    return ("VAL", val)


def _eval_py(fn, *args, held_cls=dl.Held):
    try:
        return _norm_scalar(fn(*args), held_cls)
    except ValueError as exc:
        return ("HELD", str(exc))


def _norm_sql_row(row, cols):
    # Column names from cursor.description distinguish (answer, hold_reason) vs (answer, held, hold_reason).
    by_name = dict(zip(cols, row))
    ans = by_name["answer"]
    if "held" in by_name:
        if by_name["held"] is not None:
            return ("HELD", by_name.get("hold_reason"))
        return ("VAL", ans)
    if "hold_reason" in by_name:
        if by_name["hold_reason"] is not None:
            return ("HELD", by_name["hold_reason"])
        return ("VAL", ans)
    return ("VAL", ans)


def _norm_table_val(val, held_cls=dl.Held):
    if isinstance(val, held_cls):
        return ("HELD", val.note)
    if isinstance(val, bool):
        return ("VAL", int(val))
    if isinstance(val, list):
        return ("LIST", [_norm_scalar(x, held_cls) for x in val])
    return ("VAL", val)


def _run_sql_table(con, sql, kind):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    if kind == "table":
        assert len(rows) == 1, rows
        return _norm_sql_row(rows[0], cols)
    if kind == "list":
        if len(rows) == 1:
            n0 = _norm_sql_row(rows[0], cols)
            if n0[0] == "HELD" and rows[0][0] is None and "held" not in cols:
                # Whole-list held from table-level held when / either returns one (None, hold_reason) row.
                return n0
        return ("LIST", [_norm_sql_row(r, cols) for r in rows])
    raise AssertionError("unexpected kind %r" % (kind,))


def _build_test_lang():
    lang = dl.Language()
    sc = "probe/c55_truthy"
    lang.scopes[sc] = {"scope": sc, "uses": "", "says": "C55 SQL scalar and table truthiness matrix"}

    def add_prog(name, takes, steps):
        lang.programs[(name, sc)] = {
            "program": name,
            "scope": sc,
            "takes": takes,
            "gives": "answer",
            "says": name + " of {1}",
            "about": name,
            "source": "C55",
        }
        lang.steps[(name, sc)] = [
            {"program": name, "scope": sc, "step": str(i + 1), "name": sname, "word": word, "args": args}
            for i, (sname, word, args) in enumerate(steps)
        ]

    # Scalar programs (row-level)
    add_prog("p_either", "r", [
        ("v", "field", 'r|"v"'),
        ("answer", "either", 'v|"yes"|"no"'),
    ])
    add_prog("p_either_held_t", "r", [
        ("v", "field", 'r|"v"'),
        ("bad", "unsure as", '"cannot judge"|"then held"'),
        ("answer", "either", 'v|bad|"else ok"'),
    ])
    add_prog("p_either_held_e", "r", [
        ("v", "field", 'r|"v"'),
        ("bad", "unsure as", '"cannot judge"|"else held"'),
        ("answer", "either", 'v|"then ok"|bad'),
    ])
    add_prog("p_either_held_c", "r", [
        ("v", "field", 'r|"v"'),
        ("h", "field", 'r|"h"'),
        ("c", "held when", 'h|v|"cond held"'),
        ("answer", "either", 'c|"yes"|"no"'),
    ])
    add_prog("p_held_when", "r", [
        ("v", "field", 'r|"v"'),
        ("answer", "held when", 'v|"ok"|"flagged"'),
    ])
    add_prog("p_held_when_held_v", "r", [
        ("v", "field", 'r|"v"'),
        ("bad", "unsure as", '"cannot judge"|"val held"'),
        ("answer", "held when", 'v|bad|"flagged"'),
    ])
    add_prog("p_held_when_held_c", "r", [
        ("v", "field", 'r|"v"'),
        ("h", "field", 'r|"h"'),
        ("c", "held when", 'h|v|"cond held"'),
        ("answer", "held when", 'c|"ok"|"flagged"'),
    ])
    add_prog("p_not", "r", [
        ("v", "field", 'r|"v"'),
        ("answer", "not", "v"),
    ])
    add_prog("p_not_held", "r", [
        ("v", "field", 'r|"v"'),
        ("h", "field", 'r|"h"'),
        ("c", "held when", 'h|v|"cond held"'),
        ("answer", "not", "c"),
    ])
    add_prog("p_both_pair", "r", [
        ("a", "field", 'r|"a"'),
        ("b", "field", 'r|"b"'),
        ("answer", "both", "a|b"),
    ])
    add_prog("p_any_pair", "r", [
        ("a", "field", 'r|"a"'),
        ("b", "field", 'r|"b"'),
        ("answer", "any of", "a|b"),
    ])
    add_prog("p_both_held_right", "r", [
        ("v", "field", 'r|"v"'),
        ("bad", "unsure as", '"cannot judge"|"side held"'),
        ("answer", "both", "v|bad"),
    ])
    add_prog("p_both_held_left", "r", [
        ("v", "field", 'r|"v"'),
        ("bad", "unsure as", '"cannot judge"|"side held"'),
        ("answer", "both", "bad|v"),
    ])
    add_prog("p_any_held_right", "r", [
        ("v", "field", 'r|"v"'),
        ("bad", "unsure as", '"cannot judge"|"side held"'),
        ("answer", "any of", "v|bad"),
    ])
    add_prog("p_any_held_left", "r", [
        ("v", "field", 'r|"v"'),
        ("bad", "unsure as", '"cannot judge"|"side held"'),
        ("answer", "any of", "bad|v"),
    ])
    add_prog("p_both_eager", "r", [
        ("v", "field", 'r|"v"'),
        ("ds", "field", 'r|"d"'),
        ("dt", "read date", 'ds|"iso"'),
        ("answer", "both", "v|dt"),
    ])
    add_prog("p_any_eager", "r", [
        ("v", "field", 'r|"v"'),
        ("ds", "field", 'r|"d"'),
        ("dt", "read date", 'ds|"iso"'),
        ("answer", "any of", "v|dt"),
    ])
    add_prog("p_nested_expr", "r", [
        ("v", "field", 'r|"v"'),
        ("picked", "either", 'v|"nonempty"|""'),
        ("inv", "not", "picked"),
        ("answer", "held when", 'inv|"active"|"empty"'),
    ])

    # Table-level helpers and programs
    add_prog("row_flag", "r", [
        ("answer", "field", 'r|"v"'),
    ])
    add_prog("row_label", "r", [
        ("answer", "field", 'r|"lbl"'),
    ])
    add_prog("row_maybe_held_flag", "r", [
        ("v", "field", 'r|"v"'),
        ("h", "field", 'r|"h"'),
        ("answer", "held when", 'h|v|"row held"'),
    ])
    add_prog("t_keep_labels", "rows", [
        ("kept", "keep", "rows|row_flag"),
        ("answer", "each", "kept|row_label"),
    ])
    add_prog("t_count_where", "rows", [
        ("answer", "count where", "rows|row_flag"),
    ])
    add_prog("t_any_where", "rows", [
        ("answer", "any where", "rows|row_flag"),
    ])
    add_prog("t_every_where", "rows", [
        ("answer", "every where", "rows|row_flag"),
    ])
    add_prog("t_count_where_held", "rows", [
        ("answer", "count where", "rows|row_maybe_held_flag"),
    ])
    add_prog("t_held_when_list", "rows", [
        ("flags", "each", "rows|row_flag"),
        ("first_flag", "first of", "flags"),
        ("labels", "each", "rows|row_label"),
        ("answer", "held when", 'first_flag|labels|"batch flagged"'),
    ])
    add_prog("t_either_list", "rows", [
        ("flags", "each", "rows|row_flag"),
        ("first_flag", "first of", "flags"),
        ("labels", "each", "rows|row_label"),
        ("kept", "keep", "rows|row_flag"),
        ("kept_labels", "each", "kept|row_label"),
        ("answer", "either", "first_flag|kept_labels|labels"),
    ])
    return lang, sc


class C55SqlTruthyParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lang, cls.scope = _build_test_lang()

    def _assert_row_4way(self, program, rows, table_ddl, cols):
        loaded = cp.load_python(self.lang, program, self.scope)
        standalone, st_held = _load_standalone(self.lang, program, self.scope)
        sql = cp.to_sql(self.lang, program, self.scope, "cases", order_col="ord")
        con = sqlite3.connect(":memory:")
        try:
            con.execute(table_ddl)
            ph = ", ".join(["?"] * (len(cols) + 1))
            for idx, r in enumerate(rows):
                con.execute("INSERT INTO cases VALUES (%s)" % ph, [idx] + [r[c] for c in cols])
            cur = con.execute(sql)
            sql_cols = [d[0] for d in cur.description]
            sql_rows = [_norm_sql_row(r, sql_cols) for r in cur.fetchall()]
        finally:
            con.close()

        self.assertEqual(len(sql_rows), len(rows), "%s row count mismatch" % program)
        for idx, r in enumerate(rows):
            exp_interp = _eval_py(dl.run, self.lang, program, self.scope, {"r": r})
            exp_loaded = _eval_py(loaded, r)
            exp_standalone = _eval_py(standalone, r, held_cls=st_held)
            got_sql = sql_rows[idx]
            self.assertEqual(exp_loaded, exp_interp, "%s loaded mismatch on row %r" % (program, r))
            self.assertEqual(exp_standalone, exp_interp, "%s standalone mismatch on row %r" % (program, r))
            self.assertEqual(got_sql, exp_interp, "%s SQL mismatch on row %r" % (program, r))

    def test_scalar_words_all_types_and_collations(self):
        rows = [{"v": v, "h": 0} for _, v in SCALAR_VALUES]
        held_rows = [{"v": v, "h": 1} for _, v in SCALAR_VALUES[:5]]
        ddls = [
            "CREATE TABLE cases (ord INTEGER, v ANY, h INTEGER) STRICT",
            "CREATE TABLE cases (ord INTEGER, v ANY COLLATE RTRIM, h INTEGER) STRICT",
            "CREATE TABLE cases (ord INTEGER, v ANY COLLATE NOCASE, h INTEGER) STRICT",
            "CREATE TABLE cases (ord INTEGER, v, h)",
        ]
        single_progs = [
            "p_either",
            "p_either_held_t",
            "p_either_held_e",
            "p_either_held_c",
            "p_held_when",
            "p_held_when_held_v",
            "p_held_when_held_c",
            "p_not",
            "p_not_held",
            "p_both_held_right",
            "p_both_held_left",
            "p_any_held_right",
            "p_any_held_left",
            "p_nested_expr",
        ]
        for ddl in ddls:
            for prog in single_progs:
                self._assert_row_4way(prog, rows + held_rows, ddl, ["v", "h"])

    def test_both_and_any_of_pairwise_matrix(self):
        sample = [None, 0, 0.0, 1, 0.5, "", "0", "abc", " ", "\x00", b"", b"\x00", b"0", b"a"]
        rows = [{"a": a, "b": b} for a in sample for b in sample]
        ddl = "CREATE TABLE cases (ord INTEGER, a ANY COLLATE RTRIM, b ANY COLLATE NOCASE) STRICT"
        for prog in ("p_both_pair", "p_any_pair"):
            self._assert_row_4way(prog, rows, ddl, ["a", "b"])

    def test_both_and_any_of_eager_parse_precedence(self):
        sample = [None, 0, 1, "", "0", "abc", " ", "\x00", b"", b"\x00", b"0"]
        rows = [{"v": v, "d": d} for v in sample for d in ("2026-12-24", "not-a-date")]
        ddl = "CREATE TABLE cases (ord INTEGER, v ANY COLLATE RTRIM, d ANY) STRICT"
        for prog in ("p_both_eager", "p_any_eager"):
            self._assert_row_4way(prog, rows, ddl, ["v", "d"])

    def test_table_level_truthy_including_blobs_and_rtrim(self):
        datasets = [
            ("all_types", [{"lbl": lbl, "v": v, "h": 0} for lbl, v in SCALAR_VALUES]),
            ("blob_truthy_first", [
                {"lbl": "b_nul", "v": b"\x00", "h": 0},
                {"lbl": "b_empty", "v": b"", "h": 0},
                {"lbl": "b_zero", "v": b"0", "h": 0},
                {"lbl": "b_x01", "v": b"\x01", "h": 0},
            ]),
            ("blob_falsy_only", [
                {"lbl": "b_empty", "v": b"", "h": 0},
                {"lbl": "empty_str", "v": "", "h": 0},
                {"lbl": "zero", "v": 0, "h": 0},
                {"lbl": "none", "v": None, "h": 0},
            ]),
            ("rtrim_spaces_first", [
                {"lbl": "spaces", "v": "   ", "h": 0},
                {"lbl": "nul", "v": "\x00", "h": 0},
                {"lbl": "zero_str", "v": "0", "h": 0},
            ]),
            ("mixed_held_rows", [
                {"lbl": "held_blob", "v": b"\x01", "h": 1},
                {"lbl": "live_blob", "v": b"\x00", "h": 0},
                {"lbl": "held_text", "v": "abc", "h": 1},
                {"lbl": "live_text", "v": "0", "h": 0},
                {"lbl": "empty_blob", "v": b"", "h": 0},
            ]),
        ]
        table_progs = [
            "t_keep_labels",
            "t_count_where",
            "t_any_where",
            "t_every_where",
            "t_count_where_held",
            "t_held_when_list",
            "t_either_list",
        ]
        ddl = "CREATE TABLE cases (ord INTEGER, lbl TEXT, v ANY COLLATE RTRIM, h INTEGER) STRICT"
        for ds_name, rows in datasets:
            con = sqlite3.connect(":memory:")
            try:
                con.execute(ddl)
                for idx, r in enumerate(rows):
                    con.execute("INSERT INTO cases VALUES (?, ?, ?, ?)", (idx, r["lbl"], r["v"], r["h"]))
                for prog in table_progs:
                    loaded = cp.load_python(self.lang, prog, self.scope)
                    standalone, st_held = _load_standalone(self.lang, prog, self.scope)
                    sql = cp.to_sql(self.lang, prog, self.scope, "cases", order_col="ord")
                    kind = cp.sql_kind(self.lang, prog, self.scope)
                    exp_interp = _norm_table_val(dl.run(self.lang, prog, self.scope, {"rows": rows}))
                    exp_loaded = _norm_table_val(loaded(rows))
                    exp_standalone = _norm_table_val(standalone(rows), st_held)
                    got_sql = _run_sql_table(con, sql, kind)
                    self.assertEqual(exp_loaded, exp_interp, "%s/%s loaded mismatch" % (ds_name, prog))
                    self.assertEqual(exp_standalone, exp_interp, "%s/%s standalone mismatch" % (ds_name, prog))
                    self.assertEqual(got_sql, exp_interp, "%s/%s SQL mismatch" % (ds_name, prog))
            finally:
                con.close()

    def test_held_when_rejects_truthy_text_and_blob_never_silently_passes(self):
        # Direct witness of the B35 S2 audit bug: held when('abc', 'ok', 'flagged') previously passed in SQL.
        sql = cp.to_sql(self.lang, "p_held_when", self.scope, "cases", order_col="ord")
        con = sqlite3.connect(":memory:")
        try:
            con.execute("CREATE TABLE cases (ord INTEGER, v ANY COLLATE RTRIM) STRICT")
            truthy = ["abc", "0", " ", "   ", "\x00", b"\x00", b"0", b"\x01", 1, 0.5]
            falsy = [None, 0, 0.0, -0.0, "", b""]
            for i, v in enumerate(truthy + falsy):
                con.execute("INSERT INTO cases VALUES (?, ?)", (i, v))
            cur = con.execute(sql)
            sql_cols = [d[0] for d in cur.description]
            got = cur.fetchall()
            for i, v in enumerate(truthy):
                self.assertEqual(_norm_sql_row(got[i], sql_cols), ("HELD", "flagged"), "must hold on %r" % (v,))
            for j, v in enumerate(falsy):
                self.assertEqual(_norm_sql_row(got[len(truthy) + j], sql_cols), ("VAL", "ok"), "must pass on %r" % (v,))
        finally:
            con.close()

    def test_aggregate_predicates_bind_steps_linearly_without_sql_blowup(self):
        # Regression for PR 1073 review finding: chained truthiness predicates inside
        # count where / any where / every where must grow linearly in SQL length and stay flat.
        rows = [{"ord": 1, "v": 1, "h": 0}]
        mixed_rows = [
            {"ord": 1, "v": 1, "h": 0},
            {"ord": 2, "v": 0, "h": 0},
            {"ord": 3, "v": "0", "h": 0},
            {"ord": 4, "v": "", "h": 0},
            {"ord": 5, "v": b"\x00", "h": 0},
            {"ord": 6, "v": b"", "h": 0},
            {"ord": 7, "v": None, "h": 0},
        ]
        for agg_word in ("count where", "any where", "every where"):
            prev_len = None
            for depth in range(1, 9):
                lang, sc = _build_test_lang()
                steps = [{"program": "row_flag", "scope": sc, "step": "1", "name": "v", "word": "field", "args": 'r|"v"'}]
                for k in range(1, depth + 1):
                    src = "v" if k == 1 else "a%d" % (k - 1)
                    dst = "answer" if k == depth else "a%d" % k
                    steps.append({"program": "row_flag", "scope": sc, "step": str(k + 1),
                                  "name": dst, "word": "not", "args": src})
                lang.steps[("row_flag", sc)] = steps
                lang.steps[("t_count_where", sc)][0]["word"] = agg_word

                sql = cp.to_sql(lang, "t_count_where", sc, "cases", order_col="ord")
                if prev_len is not None:
                    self.assertLess(len(sql) - prev_len, 400,
                                    "%s depth %d grew super-linearly: %d -> %d" % (agg_word, depth, prev_len, len(sql)))
                prev_len = len(sql)
                self.assertLess(len(sql), 4500, "%s depth %d SQL too large: %d" % (agg_word, depth, len(sql)))

                loaded = cp.load_python(lang, "t_count_where", sc)
                standalone, st_held = _load_standalone(lang, "t_count_where", sc)
                for ds in (rows, mixed_rows):
                    con = sqlite3.connect(":memory:")
                    try:
                        con.execute("CREATE TABLE cases (ord INTEGER, v ANY COLLATE RTRIM, h INTEGER) STRICT")
                        for r in ds:
                            con.execute("INSERT INTO cases VALUES (?, ?, ?)", (r["ord"], r["v"], r["h"]))
                        got_sql = _run_sql_table(con, sql, cp.sql_kind(lang, "t_count_where", sc))
                    finally:
                        con.close()
                    exp = _norm_table_val(dl.run(lang, "t_count_where", sc, {"rows": ds}))
                    self.assertEqual(_norm_table_val(loaded(ds)), exp)
                    self.assertEqual(_norm_table_val(standalone(ds), st_held), exp)
                    self.assertEqual(got_sql, exp, "%s depth %d mismatch" % (agg_word, depth))

    def test_aggregate_predicates_preserve_filtered_held_and_correlated_refs(self):
        lang, sc = _build_test_lang()

        def add_prog(name, takes, steps):
            lang.programs[(name, sc)] = {
                "program": name,
                "scope": sc,
                "takes": takes,
                "gives": "answer",
                "says": name + " of {1}",
                "about": name,
                "source": "C55",
            }
            lang.steps[(name, sc)] = [
                {"program": name, "scope": sc, "step": str(i + 1), "name": sname, "word": word, "args": args}
                for i, (sname, word, args) in enumerate(steps)
            ]

        add_prog("row_keep_flag", "r", [("answer", "field", 'r|"k"')])
        add_prog("row_chained_mixed", "r", [
            ("v", "field", 'r|"v"'),
            ("h", "field", 'r|"h"'),
            ("a1", "either", 'v|"yes"|""'),
            ("a2", "not", "a1"),
            ("a3", "not", "a2"),
            ("a4", "held when", 'h|a3|"row held"'),
            ("a5", "not", "a4"),
            ("answer", "not", "a5"),
        ])
        add_prog("row_outer_scalar_pred", "r", [
            ("v", "field", 'r|"v"'),
            ("a1", "not", "v"),
            ("a2", "not", "a1"),
            ("answer", "both", "a2|gate"),
        ])
        add_prog("row_corr_inner", "r2", [
            ("v2", "field", 'r2|"v"'),
            ("eq", "is", "v2|outer_v"),
            ("n1", "not", "eq"),
            ("n2", "not", "n1"),
            ("n3", "not", "n2"),
            ("n4", "not", "n3"),
            ("answer", "not", "n4"),
        ])
        add_prog("row_corr_count", "r1", [
            ("outer_v", "field", 'r1|"v"'),
            ("sub", "keep", "rows|row_keep_flag"),
            ("c", "count where", "sub|row_corr_inner"),
            ("a", "any where", "sub|row_corr_inner"),
            ("e", "every where", "sub|row_corr_inner"),
            ("ae", "either", "a|c|0"),
            ("answer", "either", "e|ae|c"),
        ])
        for agg, pname in (("count where", "t_filt_count"), ("any where", "t_filt_any"), ("every where", "t_filt_every")):
            add_prog(pname, "rows", [
                ("kept", "keep", "rows|row_keep_flag"),
                ("answer", agg, "kept|row_chained_mixed"),
            ])
        for agg, pname in (("count where", "t_held_count"), ("any where", "t_held_any"), ("every where", "t_held_every")):
            add_prog(pname, "rows", [
                ("flags", "each", "rows|row_keep_flag"),
                ("f0", "first of", "flags"),
                ("guarded", "held when", 'f0|rows|"batch held"'),
                ("answer", agg, "guarded|row_chained_mixed"),
            ])
        for agg, pname in (("count where", "t_scalar_count"), ("any where", "t_scalar_any"), ("every where", "t_scalar_every")):
            add_prog(pname, "rows", [
                ("kept", "keep", "rows|row_keep_flag"),
                ("gate", "count", "kept"),
                ("c0", agg, "rows|row_outer_scalar_pred"),
                ("answer", "either", "gate|c0|c0"),
            ])
        add_prog("t_corr_each", "rows", [
            ("answer", "each", "rows|row_corr_count"),
        ])

        datasets = [
            ("mixed", [
                {"ord": 1, "k": 1, "v": "0", "h": 0},
                {"ord": 2, "k": 1, "v": b"\x00", "h": 0},
                {"ord": 3, "k": 1, "v": "", "h": 0},
                {"ord": 4, "k": 1, "v": "abc", "h": 1},
                {"ord": 5, "k": 0, "v": 0, "h": 0},
            ]),
            ("filtered_all_true", [
                {"ord": 1, "k": 0, "v": "", "h": 0},
                {"ord": 2, "k": 1, "v": "abc", "h": 0},
                {"ord": 3, "k": 1, "v": b"1", "h": 0},
            ]),
            ("filtered_empty", [
                {"ord": 1, "k": 0, "v": 0, "h": 0},
                {"ord": 2, "k": 0, "v": "", "h": 1},
            ]),
        ]
        progs = [
            "t_filt_count", "t_filt_any", "t_filt_every",
            "t_held_count", "t_held_any", "t_held_every",
            "t_scalar_count", "t_scalar_any", "t_scalar_every",
            "t_corr_each",
        ]
        for ds_name, rows in datasets:
            con = sqlite3.connect(":memory:")
            try:
                con.execute("CREATE TABLE cases (ord INTEGER, k INTEGER, v ANY COLLATE RTRIM, h INTEGER) STRICT")
                for r in rows:
                    con.execute("INSERT INTO cases VALUES (?, ?, ?, ?)", (r["ord"], r["k"], r["v"], r["h"]))
                for prog in progs:
                    sql = cp.to_sql(lang, prog, sc, "cases", order_col="ord")
                    self.assertLess(len(sql), 8000, "%s SQL unexpectedly large: %d" % (prog, len(sql)))
                    got_sql = _run_sql_table(con, sql, cp.sql_kind(lang, prog, sc))
                    if prog in ("t_held_count", "t_held_any", "t_held_every") and rows[0]["k"]:
                        self.assertEqual(got_sql, ("HELD", "batch held"), "%s/%s held SQL" % (ds_name, prog))
                        continue
                    loaded = cp.load_python(lang, prog, sc)
                    standalone, st_held = _load_standalone(lang, prog, sc)
                    exp = _norm_table_val(dl.run(lang, prog, sc, {"rows": rows}))
                    self.assertEqual(_norm_table_val(loaded(rows)), exp, "%s/%s loaded" % (ds_name, prog))
                    self.assertEqual(_norm_table_val(standalone(rows), st_held), exp, "%s/%s standalone" % (ds_name, prog))
                    self.assertEqual(got_sql, exp, "%s/%s SQL" % (ds_name, prog))
            finally:
                con.close()

    def test_grouped_each_pile_aggregate_predicates_linear_and_exact(self):
        # Verify group + each pile works with layered count where / any where / every where predicates.
        lang, sc = _build_test_lang()

        def add_prog(name, takes, steps):
            lang.programs[(name, sc)] = {
                "program": name,
                "scope": sc,
                "takes": takes,
                "gives": "answer",
                "says": name + " of {1}",
                "about": name,
                "source": "C55",
            }
            lang.steps[(name, sc)] = [
                {"program": name, "scope": sc, "step": str(i + 1), "name": sname, "word": word, "args": args}
                for i, (sname, word, args) in enumerate(steps)
            ]

        add_prog("row_grp", "r", [("answer", "field", 'r|"g"')])
        add_prog("row_neg5", "r", [
            ("v", "field", 'r|"v"'),
            ("a1", "not", "v"),
            ("a2", "not", "a1"),
            ("a3", "not", "a2"),
            ("a4", "not", "a3"),
            ("answer", "not", "a4"),
        ])
        for agg, pile_p, grp_p in (
            ("count where", "pile_c", "grp_c"),
            ("any where", "pile_a", "grp_a"),
            ("every where", "pile_e", "grp_e"),
        ):
            add_prog(pile_p, "pile", [("answer", agg, "pile|row_neg5")])
            add_prog(grp_p, "rows", [
                ("g", "group", "rows|row_grp"),
                ("answer", "each pile", "g|" + pile_p),
            ])

        rows = [
            {"ord": 1, "g": "A", "v": 1},
            {"ord": 2, "g": "A", "v": ""},
            {"ord": 3, "g": "B", "v": "0"},
            {"ord": 4, "g": "B", "v": b"\x00"},
            {"ord": 5, "g": "C", "v": 0},
            {"ord": 6, "g": "C", "v": b""},
        ]
        con = sqlite3.connect(":memory:")
        try:
            con.execute("CREATE TABLE cases (ord INTEGER, g TEXT, v ANY COLLATE RTRIM) STRICT")
            for r in rows:
                con.execute("INSERT INTO cases VALUES (?, ?, ?)", (r["ord"], r["g"], r["v"]))
            for prog in ("grp_c", "grp_a", "grp_e"):
                sql = cp.to_sql(lang, prog, sc, "cases", order_col="ord")
                self.assertLess(len(sql), 4500, "%s SQL too large: %d" % (prog, len(sql)))
                got = {r[0]: r[2] for r in con.execute(sql).fetchall()}
                exp_raw = dl.run(lang, prog, sc, {"rows": rows})
                exp = {k: int(v) if isinstance(v, bool) else v for k, v in exp_raw.items()}
                self.assertEqual(got, exp, "%s grouped SQL mismatch" % prog)
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
