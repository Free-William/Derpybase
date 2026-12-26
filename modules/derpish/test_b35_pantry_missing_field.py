"""Regression suite for B35 pantry missing-field SQL compilation (`check box`)
and constructed-row SQL support (`new row`, `with`, row-valued `either`,
constructed-row sub-program calls, and schema-aware `keys of`).
"""

from contextlib import closing
import csv
import itertools
import json
import math
import os
import re
import sqlite3
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp
import derpish as dl


FS_SCOPE = "business/food pantry/food safety"


def _exec_standalone(T, program, scope):
    src = cp.to_python(T, program, scope)
    ns = {}
    exec(src, ns)
    return ns["answer"]


from testkit import norm_held as _norm


def _max_nesting(sql):
    """Return (max_paren_depth, max_select_depth) ignoring quoted literals."""
    in_sq = in_dq = False
    depth = max_p = 0
    sel_stack = []
    max_sel = 0
    i, n = 0, len(sql)
    while i < n:
        ch = sql[i]
        if in_sq:
            if ch == "'":
                if i + 1 < n and sql[i + 1] == "'":
                    i += 2
                    continue
                in_sq = False
            i += 1
            continue
        if in_dq:
            if ch == '"':
                if i + 1 < n and sql[i + 1] == '"':
                    i += 2
                    continue
                in_dq = False
            i += 1
            continue
        if ch == "'":
            in_sq = True
        elif ch == '"':
            in_dq = True
        elif ch == "(":
            depth += 1
            if depth > max_p:
                max_p = depth
            rest = sql[i + 1:].lstrip()
            is_sel = bool(re.match(r"SELECT\b", rest, re.I))
            sel_stack.append(is_sel)
            if is_sel:
                cur_sel = sum(1 for x in sel_stack if x)
                if cur_sel > max_sel:
                    max_sel = cur_sel
        elif ch == ")":
            depth -= 1
            if sel_stack:
                sel_stack.pop()
        i += 1
    return max_p, max_sel


def _run_sql(T, program, scope, cols, rows, *, ddl=None, order_col=None, schema=None, require_raw=True):
    con = sqlite3.connect(":memory:")
    table = "t_rows"
    if ddl is not None:
        con.execute(ddl)
    else:
        con.execute("CREATE TABLE %s(%s)" % (table, ", ".join('"%s"' % c.replace('"', '""') for c in cols)))
    if rows:
        ph = ", ".join("?" for _ in cols)
        con.executemany(
            "INSERT INTO %s VALUES (%s)" % (table, ph),
            [[r.get(c) for c in cols] for r in rows],
        )
    got = cp.run_sql_table(
        con, table, T, program, scope,
        require_raw=require_raw, order_col=order_col, schema=schema,
    )
    con.close()
    return got


class TestB35PantryMissingField(unittest.TestCase):
    def setUp(self):
        self.fs = dl.Language(packs=["food-safety"])

    def test_core_word_freeze_intact(self):
        words_path = os.path.join(HERE, "rows", "words.csv")
        with open(words_path, newline="", encoding="utf-8") as f:
            words = [r["word"] for r in csv.DictReader(f)]
        self.assertEqual(len(words), 132)

    def test_check_box_56_matrix_all_compile_and_14_absent_key_cases_exact(self):
        """All 56 pantry matrix combinations compile and execute in checked SQL; all 14 absent-key
        review cases and all 22 non-TypeError complete cases match interpreter, loaded, and standalone Python."""
        loaded = cp.load_python(self.fs, "check box", FS_SCOPE)
        standalone = _exec_standalone(self.fs, "check box", FS_SCOPE)
        self.assertEqual(cp.sql_kind(self.fs, "check box", FS_SCOPE), "row")

        absent_ok = 0
        complete_ok = 0
        compiled_total = 0
        for w, d in itertools.product(
            [4, 5, 6, None, "4", "bad", ...],
            [1, 2, 3, None, "1", "", "bad", ...],
        ):
            b = {k: v for k, v in [("warmth", w), ("days left", d)] if v is not ...}
            cols = list(b) or ["other"]
            py_box = b if b else {"other": None}
            sql_rows = _run_sql(self.fs, "check box", FS_SCOPE, cols, [b])
            compiled_total += 1
            self.assertEqual(len(sql_rows), 1)
            ans = sql_rows[0][0]
            reason = sql_rows[0][1] if len(sql_rows[0]) > 1 else None

            try:
                interp = dl.run(self.fs, "check box", FS_SCOPE, {"box": py_box})
                got_loaded = loaded(py_box)
                got_standalone = standalone(py_box)
            except TypeError:
                # Malformed text vs int comparisons on complete boxes belong to b35-pantry-days.
                self.assertIn("warmth", b)
                self.assertIn("days left", b)
                continue

            self.assertEqual(_norm(interp), _norm(got_loaded))
            self.assertEqual(_norm(interp), _norm(got_standalone))

            if isinstance(interp, dict):
                self.assertIsNone(reason)
                self.assertIsInstance(ans, str)
                self.assertEqual(json.loads(ans), interp, (b, ans))
                absent_ok += 1
            elif isinstance(interp, dl.Held):
                self.assertIsNone(ans)
                complete_ok += 1
            elif isinstance(interp, bool):
                self.assertIsNone(reason)
                self.assertIn(ans, (0, 1))
                self.assertEqual(bool(ans), interp, (b, ans))
                complete_ok += 1
            else:
                self.fail(f"unexpected interpreter result: {interp!r}")

        self.assertEqual(compiled_total, 56)
        self.assertEqual(absent_ok, 14)
        self.assertEqual(complete_ok, 22)

    def test_check_box_multi_row_extra_columns_case_mismatch_and_special_values(self):
        """Extra columns, case-mismatched column names, empty tables, special values, and blobs."""
        # 1. Multi-row incomplete table with extra columns preserves all columns and row order.
        cols = ["id", "days left", "note"]
        rows = [
            {"id": 1, "days left": 3, "note": "ok"},
            {"id": 2, "days left": None, "note": ""},
            {"id": 3, "days left": 2**63 - 1, "note": 'q"b\\n\n\t'},
            {"id": 4, "days left": -(2**63), "note": "a\x00b"},
            {"id": 5, "days left": 1.5, "note": "utf8:\u00e9\U0001f34e"},
        ]
        sql_out = _run_sql(self.fs, "check box", FS_SCOPE, cols, rows)
        self.assertEqual(len(sql_out), len(rows))
        for row, (ans, reason) in zip(rows, sql_out):
            want = dl.run(self.fs, "check box", FS_SCOPE, {"box": row})
            self.assertIsNone(reason)
            self.assertEqual(json.loads(ans), want)

        # 2. Case-mismatched "Warmth" is NOT "warmth": review flags missing "warmth" and preserves "Warmth" key!
        case_rows = [{"Warmth": 4, "days left": 3}]
        case_out = _run_sql(self.fs, "check box", FS_SCOPE, ["Warmth", "days left"], case_rows)
        want_case = dl.run(self.fs, "check box", FS_SCOPE, {"box": case_rows[0]})
        self.assertEqual(want_case, {"box": {"Warmth": 4, "days left": 3}, "missing field": "warmth", "status": "review"})
        self.assertIsNone(case_out[0][1])
        self.assertEqual(json.loads(case_out[0][0]), want_case)

        # 3. Empty incomplete table returns empty result without error.
        self.assertEqual(_run_sql(self.fs, "check box", FS_SCOPE, ["days left"], []), [])

        # 4. BLOB column in incomplete box holds cleanly instead of crashing json_object.
        blob_rows = [{"days left": 3, "raw": b"\x00\x01abc"}, {"days left": 2, "raw": "ok"}]
        blob_out = _run_sql(self.fs, "check box", FS_SCOPE, ["days left", "raw"], blob_rows)
        self.assertIsNone(blob_out[0][0])
        self.assertIn("blob", blob_out[0][1].lower())
        self.assertIsNone(blob_out[1][1])
        self.assertEqual(
            json.loads(blob_out[1][0]),
            {"box": {"days left": 2, "raw": "ok"}, "missing field": "warmth", "status": "review"},
        )

    def test_check_box_wide_table_exceeds_sqlite_function_arg_limit(self):
        """A table with >50 columns (130 json_object args) chunks cleanly without hitting SQLITE_MAX_FUNCTION_ARG."""
        cols = ["c%02d" % i for i in range(65)]
        row_ok = {c: (i if i % 3 else None) for i, c in enumerate(cols)}
        row_ok["c05"] = "a\x00b"
        row_ok["c64"] = 'quote"slash\\'
        row_blob = dict(row_ok, c50=b"blob")

        sql_out = _run_sql(self.fs, "check box", FS_SCOPE, cols, [row_ok, row_blob])
        self.assertIsNone(sql_out[0][1])
        self.assertEqual(
            json.loads(sql_out[0][0]),
            {"box": row_ok, "missing field": "warmth", "status": "review"},
        )
        self.assertIsNone(sql_out[1][0])
        self.assertIn("blob", sql_out[1][1].lower())

    def test_check_box_standalone_to_sql_without_cols_and_with_cols(self):
        """Standalone to_sql(..., cols=None) works on complete tables and holds cleanly on case-mismatched
        tables instead of silently dropping or renaming columns; explicit cols=... works on any schema."""
        sql_no_cols = cp.to_sql(self.fs, "check box", FS_SCOPE, "boxes")
        con = sqlite3.connect(":memory:")
        con.execute('CREATE TABLE boxes("warmth", "days left")')
        con.executemany("INSERT INTO boxes VALUES (?, ?)", [(4, 3), (6, 3), (4, 1), (None, 3)])
        got = con.execute(sql_no_cols + " ORDER BY rowid").fetchall()
        self.assertEqual(got, [(1, None), (0, None), (0, None), (None, "warmth is blank")])
        con.close()

        # Case mismatch without cols holds cleanly instead of producing wrong JSON keys.
        con2 = sqlite3.connect(":memory:")
        con2.execute('CREATE TABLE boxes("Warmth", "days left", "extra")')
        con2.execute("INSERT INTO boxes VALUES (4, 3, 'keep')")
        got2 = con2.execute(sql_no_cols).fetchall()
        self.assertIsNone(got2[0][0])
        self.assertIn("checked_sql", got2[0][1])
        con2.close()

        # Explicit cols=... works directly on incomplete tables.
        sql_with_cols = cp.to_sql(self.fs, "check box", FS_SCOPE, "boxes", cols=["warmth"])
        con3 = sqlite3.connect(":memory:")
        con3.execute('CREATE TABLE boxes("warmth")')
        con3.execute("INSERT INTO boxes VALUES (4)")
        got3 = con3.execute(sql_with_cols).fetchall()
        self.assertIsNone(got3[0][1])
        self.assertEqual(
            json.loads(got3[0][0]),
            {"box": {"warmth": 4}, "missing field": "days left", "status": "review"},
        )
        con3.close()

    def test_check_box_preflight_raw_strict_without_rowid_view_load_sql_and_schema_switch(self):
        """Preflight boundaries, load_sql, and TEMP vs main schema switching stay strict for check box."""
        con = sqlite3.connect(":memory:", cached_statements=128)
        # STRICT ANY incomplete table passes require_raw=True.
        con.execute('CREATE TABLE s_inc("days left" ANY) STRICT')
        con.execute("INSERT INTO s_inc VALUES (3)")
        self.assertEqual(cp.sql_table_problems(con, "s_inc", self.fs, "check box", FS_SCOPE), [])
        out = cp.run_sql_table(con, "s_inc", self.fs, "check box", FS_SCOPE)
        self.assertEqual(json.loads(out[0][0]), {"box": {"days left": 3}, "missing field": "warmth", "status": "review"})

        # Typed incomplete table is still rejected under require_raw=True (including unmentioned extra typed col serialized into box).
        con.execute('CREATE TABLE t_typed("days left", note TEXT)')
        probs = cp.sql_table_problems(con, "t_typed", self.fs, "check box", FS_SCOPE)
        self.assertTrue(any("note" in p and "TEXT" in p for p in probs), probs)

        # Complete table ignores unreferenced extra typed column under require_raw=True.
        con.execute('CREATE TABLE t_comp("warmth", "days left", note TEXT)')
        self.assertEqual(cp.sql_table_problems(con, "t_comp", self.fs, "check box", FS_SCOPE), [])

        # WITHOUT ROWID incomplete table requires order_col and works with it.
        con.execute('CREATE TABLE wr_inc(ord INTEGER PRIMARY KEY, "days left" ANY) WITHOUT ROWID')
        con.executemany("INSERT INTO wr_inc VALUES (?, ?)", [(20, 3), (10, 1)])
        probs_wr = cp.sql_table_problems(con, "wr_inc", self.fs, "check box", FS_SCOPE)
        self.assertTrue(any("WITHOUT ROWID" in p for p in probs_wr), probs_wr)
        wr_out = cp.run_sql_table(con, "wr_inc", self.fs, "check box", FS_SCOPE, order_col="ord", require_raw=False)
        self.assertEqual(
            [json.loads(r[0]) for r in wr_out],
            [
                {"box": {"ord": 10, "days left": 1}, "missing field": "warmth", "status": "review"},
                {"box": {"ord": 20, "days left": 3}, "missing field": "warmth", "status": "review"},
            ],
        )

        # load_sql works on incomplete table with primary key and on case-mismatched Warmth.
        con.execute('CREATE TABLE pk_inc(id PRIMARY KEY, "days left")')
        con.executemany("INSERT INTO pk_inc VALUES (?, ?)", [(2, 5), (1, 2)])
        lsql = cp.load_sql(con, self.fs, "check box", FS_SCOPE, "pk_inc")
        self.assertIsInstance(lsql, str)
        lout = con.execute(lsql).fetchall()
        self.assertEqual(
            [json.loads(r[0]) for r in lout],
            [
                {"box": {"id": 1, "days left": 2}, "missing field": "warmth", "status": "review"},
                {"box": {"id": 2, "days left": 5}, "missing field": "warmth", "status": "review"},
            ],
        )

        # TEMP vs main schema switch with statement cache enabled: main is complete, temp is incomplete!
        con.execute('CREATE TABLE sw("warmth", "days left")')
        con.execute("INSERT INTO sw VALUES (4, 3)")
        self.assertEqual(cp.run_sql_table(con, "sw", self.fs, "check box", FS_SCOPE), [(1, None)])
        con.execute('CREATE TEMP TABLE sw("days left")')
        con.execute("INSERT INTO temp.sw VALUES (3)")
        temp_out = cp.run_sql_table(con, "sw", self.fs, "check box", FS_SCOPE)
        self.assertEqual(
            json.loads(temp_out[0][0]),
            {"box": {"days left": 3}, "missing field": "warmth", "status": "review"},
        )
        self.assertEqual(cp.run_sql_table(con, "sw", self.fs, "check box", FS_SCOPE, schema="main"), [(1, None)])
        con.close()

    def test_table_level_each_check_box_and_group_each_pile(self):
        """Table-level `each(boxes, check box)` and grouped `each pile` compile and match Python."""
        T = dl.Language(packs=["food-safety"])
        T.programs[("check all boxes", FS_SCOPE)] = dict(
            program="check all boxes", scope=FS_SCOPE, takes="boxes", gives="answer",
            says="check all boxes of {1}", about="check every box", source="B35",
        )
        T.steps[("check all boxes", FS_SCOPE)] = [
            dict(program="check all boxes", scope=FS_SCOPE, step="1", name="answer", word="each", args="boxes|check box"),
        ]
        self.assertEqual(cp.sql_kind(T, "check all boxes", FS_SCOPE), "list")

        # Complete table
        comp_rows = [{"warmth": 4, "days left": 3}, {"warmth": 6, "days left": 3}, {"warmth": None, "days left": 3}]
        got_c = _run_sql(T, "check all boxes", FS_SCOPE, ["warmth", "days left"], comp_rows)
        self.assertEqual(got_c, [(1, None), (0, None), (None, "warmth is blank")])
        for program in ("check box", "check all boxes"):
            cases = [{"warmth": 4, "days left": d} for d in ("1", "", "bad", b"2", 2)]
            results = _run_sql(T, program, FS_SCOPE, list(cases[0]), cases)
            self.assertEqual(len(results), 5)
            for value, reason in results[:-1]:
                self.assertIsNone(value)
                self.assertIn("days left", reason)
            self.assertEqual(results[-1], (1, None))

        # Incomplete table (missing warmth)
        inc_rows = [{"days left": 3}, {"days left": 1}, {"days left": None}]
        got_i = _run_sql(T, "check all boxes", FS_SCOPE, ["days left"], inc_rows)
        want_i = dl.run(T, "check all boxes", FS_SCOPE, {"boxes": inc_rows})
        self.assertEqual([json.loads(r[0]) for r in got_i], want_i)
        self.assertTrue(all(r[1] is None for r in got_i))

        # Grouped first review per lot
        T.programs[("lot of", FS_SCOPE)] = dict(
            program="lot of", scope=FS_SCOPE, takes="box", gives="answer",
            says="lot of {1}", about="lot", source="B35",
        )
        T.steps[("lot of", FS_SCOPE)] = [
            dict(program="lot of", scope=FS_SCOPE, step="1", name="answer", word="field", args='box|"lot"'),
        ]
        T.programs[("first check", FS_SCOPE)] = dict(
            program="first check", scope=FS_SCOPE, takes="boxes", gives="answer",
            says="first check of {1}", about="first check", source="B35",
        )
        T.steps[("first check", FS_SCOPE)] = [
            dict(program="first check", scope=FS_SCOPE, step="1", name="checked", word="each", args="boxes|check box"),
            dict(program="first check", scope=FS_SCOPE, step="2", name="answer", word="first of", args="checked"),
        ]
        T.programs[("lot checks", FS_SCOPE)] = dict(
            program="lot checks", scope=FS_SCOPE, takes="boxes", gives="answer",
            says="lot checks of {1}", about="lot checks", source="B35",
        )
        T.steps[("lot checks", FS_SCOPE)] = [
            dict(program="lot checks", scope=FS_SCOPE, step="1", name="g", word="group", args="boxes|lot of"),
            dict(program="lot checks", scope=FS_SCOPE, step="2", name="answer", word="each pile", args="g|first check"),
        ]
        lot_rows = [{"lot": "B", "days left": 3}, {"lot": "A", "days left": 1}]
        got_g = _run_sql(T, "lot checks", FS_SCOPE, ["lot", "days left"], lot_rows)
        want_g = dl.run(T, "lot checks", FS_SCOPE, {"boxes": lot_rows})
        self.assertEqual({k: json.loads(v) for k, kr, v, vr in got_g}, want_g)

    def test_constructed_rows_general_cases_and_held_field_refusal(self):
        """Runtime row-valued either, constructed-row sub-programs, groovy routes, healthcare missing stay kind,
        and refusal to silently turn Held fields into JSON null."""
        # 1. Runtime-conditional constructed row passed to sub-program (`safe to give`).
        T = dl.Language(packs=["food-safety"])
        T.programs[("cond patch", FS_SCOPE)] = dict(
            program="cond patch", scope=FS_SCOPE, takes="box", gives="answer",
            says="cond patch of {1}", about="conditional row patch", source="B35",
        )
        T.steps[("cond patch", FS_SCOPE)] = [
            dict(program="cond patch", scope=FS_SCOPE, step="1", name="override", word="field", args='box|"override"'),
            dict(program="cond patch", scope=FS_SCOPE, step="2", name="use_cold", word="is", args="override|1"),
            dict(program="cond patch", scope=FS_SCOPE, step="3", name="patched", word="with", args='box|"warmth"|4'),
            dict(program="cond patch", scope=FS_SCOPE, step="4", name="eff", word="either", args="use_cold|patched|box"),
            dict(program="cond patch", scope=FS_SCOPE, step="5", name="answer", word="safe to give", args="eff"),
        ]
        rows = [
            {"override": 1, "warmth": 9, "days left": 3},
            {"override": 0, "warmth": 9, "days left": 3},
            {"override": 1, "warmth": 9, "days left": 1},
            {"override": 1, "warmth": None, "days left": 3},
            {"override": 0, "warmth": None, "days left": 3},
        ]
        got = _run_sql(T, "cond patch", FS_SCOPE, ["override", "warmth", "days left"], rows)
        for row, srow in zip(rows, got):
            want = dl.run(T, "cond patch", FS_SCOPE, {"box": row})
            if isinstance(want, dl.Held):
                self.assertIsNone(srow[0])
            else:
                self.assertEqual(bool(srow[0]), want, (row, want, srow))

        # 2. Constructed row carrying a Held field works when read back via `field`,
        #    but refuses JSON serialization so Held never silently becomes JSON null.
        T.programs[("held field read", FS_SCOPE)] = dict(
            program="held field read", scope=FS_SCOPE, takes="box", gives="answer",
            says="held field read of {1}", about="read held field from constructed row", source="B35",
        )
        T.steps[("held field read", FS_SCOPE)] = [
            dict(program="held field read", scope=FS_SCOPE, step="1", name="w", word="whole number field", args='box|"warmth"'),
            dict(program="held field read", scope=FS_SCOPE, step="2", name="r", word="new row", args='"w"|w'),
            dict(program="held field read", scope=FS_SCOPE, step="3", name="answer", word="field", args='r|"w"'),
        ]
        hrows = [{"warmth": 4}, {"warmth": "bad"}, {"warmth": None}]
        hgot = _run_sql(T, "held field read", FS_SCOPE, ["warmth"], hrows)
        self.assertEqual(hgot[0], (4, None))
        self.assertIsNone(hgot[1][0])
        self.assertIn("not a whole number", hgot[1][1])
        self.assertIsNone(hgot[2][0])
        self.assertIn("blank", hgot[2][1])

        core = dl.Language()
        # W06: `end both ways` encodes held fields explicitly as {"held": reason} (never silent JSON null),
        # and `buy boxes` compiles as a `record_patch` carrying `"derpish hold_reason"` (never silent NULL).
        self.assertEqual(cp.sql_kind(core, "end both ways", "healthcare/heronwood/eligibility"), "record")
        end_out = _run_sql(core, "end both ways", "healthcare/heronwood/eligibility", ["span_end_exclusive"],
                           [{"span_end_exclusive": None}])
        self.assertIn("held", json.loads(end_out[0][0])["written down"])
        self.assertEqual(cp.sql_kind(core, "buy boxes", "business/food pantry"), "record_patch")
        self.assertIn("derpish hold_reason", cp.to_sql(core, "buy boxes", "business/food pantry", "state", cols=["money", "boxes"]))

        # 3. Groovy `main route` & `room send` compile and match Python in both row and `each` SQL.
        channels = [{"channel": "kick", "kind": "drum"}, {"channel": "lead", "kind": "synth"}]
        for prog in ("main route", "room send"):
            cols = ["channel", "kind"] if prog == "main route" else ["channel"]
            g_out = _run_sql(core, prog, "music/groovy", cols, channels)
            for ch, srow in zip(channels, g_out):
                self.assertEqual(json.loads(srow[0]), dl.run(core, prog, "music/groovy", {"channel": ch}))

        # 4. Healthcare `missing stay kind` works on a table missing `clm_type_cd` without column error!
        hc = dl.Language(packs=["healthcare"])
        hc_out = _run_sql(hc, "missing stay kind", "healthcare/gearwell/stays", ["id"], [{"id": 1}, {"id": 2}])
        self.assertEqual(hc_out, [(1,), (1,)])

        # 5. Healthcare `rejected stay` works via checked_sql / run_sql_table!
        rej_out = _run_sql(hc, "rejected stay", "healthcare/gearwell/stays", ["id"], [{"id": 2}])
        self.assertEqual(
            json.loads(rej_out[0][0]),
            {"stay": {"id": 2}, "reason": "missing clm_type_cd"},
        )

    def test_parser_depth_stays_shallow_for_sqlite_3_40_1(self):
        """All generated SQL shapes stay well within SQLite 3.40.1 YYSTACKDEPTH=100."""
        cases = [
            cp.to_sql(self.fs, "check box", FS_SCOPE, "boxes"),
            cp.to_sql(self.fs, "check box", FS_SCOPE, "boxes", cols=["warmth", "days left"]),
            cp.to_sql(self.fs, "check box", FS_SCOPE, "boxes", cols=["days left"]),
            cp.to_sql(self.fs, "check box", FS_SCOPE, "boxes", cols=["c%02d" % i for i in range(65)]),
            cp.to_sql(self.fs, "check box", FS_SCOPE, "boxes", cols=["f%d" % i for i in range(300)]),
        ]
        for sql in cases:
            max_p, max_sel = _max_nesting(sql)
            self.assertLessEqual(max_p, 12, (max_p, max_sel, sql[:200]))
            self.assertLessEqual(max_sel, 4, (max_p, max_sel, sql[:200]))

    def _exact_json_equal(self, a, b):
        if isinstance(a, bool) or isinstance(b, bool):
            return type(a) is type(b) and a == b
        if isinstance(a, dict) and isinstance(b, dict):
            return a.keys() == b.keys() and all(self._exact_json_equal(a[k], b[k]) for k in a)
        if isinstance(a, list) and isinstance(b, list):
            return len(a) == len(b) and all(self._exact_json_equal(x, y) for x, y in zip(a, b))
        return type(a) is type(b) and a == b

    def _assert_real_result(self, result, number, expected):
        # JSON1 precision varies by build. Check the serialized number with an independent decoder.
        value, reason = result
        with closing(sqlite3.connect(":memory:")) as db:
            encoded, = db.execute("SELECT json_quote(?)", (number,)).fetchone()
        if math.isfinite(number) and json.loads(encoded) == number:
            self.assertIsNone(reason, result)
            self.assertTrue(self._exact_json_equal(json.loads(value), expected), result)
        else:
            self.assertIsNone(value, result)
            self.assertIn("real", reason.lower())

    def test_json_real_fidelity_and_non_finite_holds_preserve_adjacent_rows(self):
        """Silent REAL rounding and +/-inf are held before JSON nesting while adjacent valid rows survive."""
        T = dl.Language(packs=["food-safety"])
        T.programs[("check all boxes", FS_SCOPE)] = dict(
            program="check all boxes", scope=FS_SCOPE, takes="boxes", gives="answer",
            says="check all boxes of {1}", about="check every box", source="B35",
        )
        T.steps[("check all boxes", FS_SCOPE)] = [
            dict(program="check all boxes", scope=FS_SCOPE, step="1", name="answer", word="each", args="boxes|check box"),
        ]
        rows = [
            {"days left": 3, "extra": 0.1},
            {"days left": 3, "extra": 1.0000000000000002},
            {"days left": 3, "extra": 1.2345678901234567},
            {"days left": 3, "extra": float("inf")},
            {"days left": 3, "extra": float("-inf")},
            {"days left": 3, "extra": 1.7976931348623157e+308},
            {"days left": 3, "extra": 2.5},
        ]
        for prog in ("check box", "check all boxes"):
            got = _run_sql(T, prog, FS_SCOPE, ["days left", "extra"], rows)
            self.assertEqual(len(got), len(rows))
            # Valid adjacent rows at indices 0 and 6 survive intact with exact float values.
            for idx in (0, 6):
                val, reason = got[idx]
                self.assertIsNone(reason, (prog, idx, got[idx]))
                want = dl.run(T, "check box", FS_SCOPE, {"box": rows[idx]})
                self.assertTrue(self._exact_json_equal(json.loads(val), want), (prog, idx, val, want))
            for idx in (1, 2, 3, 4, 5):
                want = dl.run(T, "check box", FS_SCOPE, {"box": rows[idx]})
                self._assert_real_result(got[idx], rows[idx]["extra"], want)

    def test_mixed_either_preserves_nested_objects_and_json_strings(self):
        """Mixed row/scalar `either` preserves nested objects vs JSON-looking strings in both row and table SQL."""
        T = dl.Language(packs=["food-safety"])
        def add(name, takes, steps):
            T.programs[(name, FS_SCOPE)] = dict(
                program=name, scope=FS_SCOPE, takes=takes, gives="answer",
                says=name, about=name, source="B35",
            )
            T.steps[(name, FS_SCOPE)] = [
                dict(program=name, scope=FS_SCOPE, step=str(i), name=n, word=w, args=a)
                for i, (n, w, a) in enumerate(steps, 1)
            ]
        base = [("x", "field", 'box|"x"'), ("y", "field", 'box|"y"'), ("b", "is", "x|1"), ("inner", "new row", '"z"|42')]
        add("mixed_lit", "box", base + [("m", "either", 'b|inner|"text"'), ("answer", "new row", '"value"|m')])
        add("mixed_col", "box", base + [("m", "either", 'b|inner|y'), ("answer", "new row", '"value"|m')])
        add("each_mixed_col", "boxes", [("answer", "each", "boxes|mixed_col")])

        got_lit = _run_sql(T, "mixed_lit", FS_SCOPE, ["x", "y"], [{"x": 1, "y": 0}, {"x": 0, "y": 0}])
        self.assertTrue(self._exact_json_equal(json.loads(got_lit[0][0]), {"value": {"z": 42}}))
        self.assertTrue(self._exact_json_equal(json.loads(got_lit[1][0]), {"value": "text"}))

        rows = [
            {"x": 1, "y": b"untaken_blob"},
            {"x": 0, "y": '{"z":42}'},
            {"x": 0, "y": "text"},
            {"x": 0, "y": b"taken_blob"},
            {"x": 0, "y": 1.0000000000000002},
            {"x": 0, "y": float("inf")},
            {"x": 0, "y": None},
        ]
        for prog in ("mixed_col", "each_mixed_col"):
            got = _run_sql(T, prog, FS_SCOPE, ["x", "y"], rows)
            self.assertEqual(len(got), len(rows))
            self.assertTrue(self._exact_json_equal(json.loads(got[0][0]), {"value": {"z": 42}}))
            self.assertIsNone(got[0][1])
            self.assertTrue(self._exact_json_equal(json.loads(got[1][0]), {"value": '{"z":42}'}))
            self.assertIsNone(got[1][1])
            self.assertTrue(self._exact_json_equal(json.loads(got[2][0]), {"value": "text"}))
            self.assertIsNone(got[2][1])
            self.assertIsNone(got[3][0]); self.assertIn("blob", got[3][1].lower())
            self._assert_real_result(got[4], rows[4]["y"], {"value": rows[4]["y"]})
            self.assertIsNone(got[5][0]); self.assertIn("real", got[5][1].lower())
            self.assertTrue(self._exact_json_equal(json.loads(got[6][0]), {"value": None}))
            self.assertIsNone(got[6][1])

        # Unsupported scalar/field/held uses of mixed either refuse with NoSQL instead of corrupting values.
        add("bad_is", "box", base + [("m", "either", 'b|inner|"text"'), ("answer", "is", 'm|"text"')])
        add("bad_field", "box", base + [("m", "either", 'b|inner|"text"'), ("answer", "field", 'm|"z"')])
        add("bad_held", "box", base + [("m", "either", 'b|inner|"text"'), ("hm", "held when", 'b|m|"stop"'), ("answer", "new row", '"v"|hm')])
        for bad_prog in ("bad_is", "bad_field", "bad_held"):
            with self.assertRaises(cp.NoSQL, msg=bad_prog):
                cp.to_sql(T, bad_prog, FS_SCOPE, "t", cols=["x", "y"])

    def test_wide_300_column_direct_and_each_with_guards(self):
        """300-column wide rows compile with bounded tree depth and round-trip or hold cleanly on both paths."""
        T = dl.Language(packs=["food-safety"])
        T.programs[("check all boxes", FS_SCOPE)] = dict(
            program="check all boxes", scope=FS_SCOPE, takes="boxes", gives="answer",
            says="check all boxes of {1}", about="check every box", source="B35",
        )
        T.steps[("check all boxes", FS_SCOPE)] = [
            dict(program="check all boxes", scope=FS_SCOPE, step="1", name="answer", word="each", args="boxes|check box"),
        ]
        cols = ["f%d" % i for i in range(300)]
        row_ok = {c: i for i, c in enumerate(cols)}
        row_blob = dict(row_ok); row_blob["f299"] = b"bad"
        row_inf = dict(row_ok); row_inf["f299"] = float("inf")
        row_rnd = dict(row_ok); row_rnd["f299"] = 1.0000000000000002
        for prog in ("check box", "check all boxes"):
            got = _run_sql(T, prog, FS_SCOPE, cols, [row_ok, row_blob, row_inf, row_rnd])
            self.assertEqual(len(got), 4)
            self.assertIsNone(got[0][1])
            self.assertTrue(self._exact_json_equal(json.loads(got[0][0])["box"], row_ok))
            self.assertIsNone(got[1][0]); self.assertIn("blob", got[1][1].lower())
            self.assertIsNone(got[2][0]); self.assertIn("real", got[2][1].lower())
            want = dl.run(T, "check box", FS_SCOPE, {"box": row_rnd})
            self._assert_real_result(got[3], row_rnd["f299"], want)

    def test_json_boolean_type_fidelity_and_pantry_numeric_matrix(self):
        """Computed booleans emit JSON true/false (not 1/0) and complete pantry boxes never falsely approve."""
        import itertools
        T = dl.Language(packs=["food-safety"])
        def add(name, takes, steps):
            T.programs[(name, FS_SCOPE)] = dict(
                program=name, scope=FS_SCOPE, takes=takes, gives="answer",
                says=name, about=name, source="B35",
            )
            T.steps[(name, FS_SCOPE)] = [
                dict(program=name, scope=FS_SCOPE, step=str(i), name=n, word=w, args=a)
                for i, (n, w, a) in enumerate(steps, 1)
            ]
        add("flag_row", "box", [
            ("x", "field", 'box|"x"'), ("b", "is", "x|1"), ("m", "either", "b|b|1"),
            ("r1", "new row", '"flag"|b'), ("answer", "with", 'r1|"mixed"|m'),
        ])
        add("each_flag_row", "boxes", [("answer", "each", "boxes|flag_row")])
        for prog in ("flag_row", "each_flag_row"):
            got = _run_sql(T, prog, FS_SCOPE, ["x"], [{"x": 1}, {"x": 0}])
            p0, p1 = json.loads(got[0][0]), json.loads(got[1][0])
            self.assertTrue(self._exact_json_equal(p0, {"flag": True, "mixed": True}), (prog, p0))
            self.assertTrue(self._exact_json_equal(p1, {"flag": False, "mixed": 1}), (prog, p1))

        add("check all boxes", "boxes", [("answer", "each", "boxes|check box")])
        for prog in ("check box", "check all boxes"):
            rows = [
                {"warmth": w, "days left": d}
                for w, d in itertools.product([4, 5, 5.5, None, "4", b"4"], [1, 2, 2.5, None, "1", "", "bad", b"2"])
            ]
            got = _run_sql(T, prog, FS_SCOPE, ["warmth", "days left"], rows)
            self.assertEqual(len(got), 48)
            for row, tup in zip(rows, got):
                a, r = (tup + (None,))[:2]
                w, d = row["warmth"], row["days left"]
                bad_field = "warmth" if type(w) not in (int, float) else (
                    "days left" if w <= 5 and type(d) not in (int, float) else None
                )
                if bad_field:
                    self.assertIsNone(a, (prog, row, a, r))
                    self.assertIsNotNone(r, (prog, row, a, r))
                    self.assertIn(bad_field, r, (prog, row, a, r))
                else:
                    self.assertIsNone(r, (prog, row, a, r))
                    self.assertEqual(bool(a), (w <= 5 and d >= 2), (prog, row, a, r))


if __name__ == "__main__":
    unittest.main()
