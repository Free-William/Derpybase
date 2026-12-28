"""Red-first regression suite for cloud/635 item 1 (B35 warm-window).

Covers:
  1. Rule 0: a missing or Held reading inside a run makes longest-warm and
     warm-window programs Held, carrying that reading's reason, never warm.
  2. NaN and +/-inf are Held "not a number"; bool is Held "not a number: True" /
     "not a number: False" across interpreter, load_python, standalone Python,
     and SQLite (numeric columns, comparisons, and arithmetic).
  3. Strict RFC-8259 type-tagging JSON staging view (76/76 probes from
     packs/food-safety/window-probes.csv plus raw NUL payloads): JSON5, BLOB,
     raw NUL bytes, unpaired surrogates, >int64 overflow/rounded integers,
     malformed JSON, wrong array lengths, non-arrays, non-finite reals,
     booleans, text, and nested structures are all Held at staging with exact
     offending field/source type.
  4. 1,895 enumerated [17, 20) window-grid cases across all 4 engines
     (0 mismatches; 66 valid, 1,829 held).
  5. Core word freeze (132 words), T1-T12 pack checks, R8 proposed-program gate,
     and saved fork row fork:b35-json-staging in modules/forks/rows/log.csv.
"""

import csv
import decimal
import itertools
import json
import os
import sqlite3
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp
import derpish as dl

FS_SCOPE = "business/food pantry/food safety"
COLS = ["start", "end", "warmth", "window_start", "window_end"]
PROPOSED_PROGRAMS = (
    "part start",
    "part end",
    "window start",
    "window end",
    "good part",
    "good warmth",
    "good box part",
    "good window ends",
    "good table part",
    "part warm minutes",
    "pair warm",
    "window warm total",
    "window top warm run",
    "window warm table",
    "window warm table checked",
)


def _exec_standalone(T, program, scope):
    src = cp.to_python(T, program, scope)
    ns = {}
    exec(src, ns)
    return ns["answer"], ns["Held"]


def _run_py3(T, program, scope, args_dict, *, data="sandbox"):
    takes = T.program(program, scope)["takes"].split("|")
    positional = [args_dict[k] for k in takes]
    interp = dl.run(T, program, scope, args_dict, data=data)
    loaded = cp.load_python(T, program, scope)(*positional)
    st_fn, _ = _exec_standalone(T, program, scope)
    standalone = st_fn(*positional)
    for other_name, other in (("load_python", loaded), ("standalone", standalone)):
        if isinstance(interp, dl.Held):
            assert isinstance(other, dl.Held), (program, other_name, interp, other)
            assert (other.note, other.kind) == (interp.note, interp.kind), (
                program, other_name, interp, other
            )
        else:
            assert type(other) is type(interp) and other == interp, (
                program, other_name, interp, other
            )
    return interp


def _load_probe_payloads(row):
    kind = row["kind"]
    raw = row["payloads"]
    if kind == "json":
        return [json.dumps(item) for item in json.loads(raw)]
    if kind == "raw":
        return [raw]
    if kind == "sql_null":
        return [None]
    if kind == "sql_blob":
        return [raw.encode("utf-8")]
    if kind == "sql_int":
        return [int(raw)]
    raise ValueError(f"unknown probe kind {kind!r}")


class TestB35WarmWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = dl.Language(packs=["food-safety"])

    def test_word_freeze_pack_checks_and_r8_gate(self):
        with open(os.path.join(HERE, "rows", "words.csv"), newline="", encoding="utf-8") as f:
            words = [r["word"] for r in csv.DictReader(f)]
        self.assertEqual(len(words), 132, "core word list stays frozen at 132 words")

        bad = [(cid, msg) for cid, ok, msg in dl.check(self.T) if not ok]
        self.assertEqual(bad, [], f"dl.check(food-safety) failed: {bad}")

        for name in PROPOSED_PROGRAMS:
            key = (name, FS_SCOPE)
            self.assertIn(key, self.T.programs, f"missing proposed program {name!r}")
            row = self.T.programs[key]
            self.assertEqual(row["approval"], "proposed", name)
            self.assertEqual(row["approved_by"], "", name)
            self.assertEqual(dl.round_trip(self.T, name, FS_SCOPE), [], f"round_trip failed on {name}")

        # R8 gate: proposed programs hold on approved/unstated and run on sandbox/proposed
        good_table = [{"start": 0, "end": 30, "warmth": 7, "window_start": 0, "window_end": 30}]
        for state in ("approved", "unstated"):
            got = dl.run(self.T, "window warm table checked", FS_SCOPE, {"readings": good_table}, data=state)
            self.assertIsInstance(got, dl.Held, f"proposed program must hold on data={state!r}")
        for state in ("sandbox", "proposed"):
            got = dl.run(self.T, "window warm table checked", FS_SCOPE, {"readings": good_table}, data=state)
            self.assertEqual(got, 30, f"proposed program must run on data={state!r}")

    def test_rule0_missing_and_held_reading_inside_run(self):
        # Missing warmth key, None warmth, Held warmth, and Held reading row must hold
        # carrying that reading's reason across all 3 Python paths and never count as warm.
        sensor_hold = dl.Held("sensor offline", "missing")
        row_hold = dl.Held("corrupt record", "cannot judge")

        cases = [
            ("missing_key_single", [{"start": 0, "end": 30}], "warmth is missing"),
            ("missing_key_mid", [
                {"start": 0, "end": 10, "warmth": 7},
                {"start": 10, "end": 20},
                {"start": 20, "end": 30, "warmth": 7},
            ], "warmth is missing"),
            ("none_warmth_single", [{"start": 0, "end": 30, "warmth": None}], "nothing on one side"),
            ("none_warmth_mid", [
                {"start": 0, "end": 10, "warmth": 7},
                {"start": 10, "end": 20, "warmth": None},
                {"start": 20, "end": 30, "warmth": 7},
            ], "nothing on one side"),
            ("held_warmth_single", [{"start": 0, "end": 30, "warmth": sensor_hold}], "sensor offline"),
            ("held_warmth_mid", [
                {"start": 0, "end": 10, "warmth": 7},
                {"start": 10, "end": 20, "warmth": sensor_hold},
                {"start": 20, "end": 30, "warmth": 7},
            ], "sensor offline"),
            # Even when the window also has a gap, the reading's own hold reason must not be erased.
            ("held_warmth_with_gap", [
                {"start": 0, "end": 10, "warmth": sensor_hold},
            ], "sensor offline"),
            ("held_row_in_run", [
                {"start": 0, "end": 10, "warmth": 7},
                row_hold,
                {"start": 20, "end": 30, "warmth": 7},
            ], "corrupt record"),
        ]

        for label, base_rows, expected_substr in cases:
            with self.subTest(case=label):
                for prog in ("window top warm run", "window warm total"):
                    got = _run_py3(self.T, prog, FS_SCOPE, {"readings": base_rows, "low": 0, "high": 30})
                    self.assertIsInstance(got, dl.Held, (label, prog, got))
                    self.assertIn(expected_substr, got.note, (label, prog, got))

                table_rows = [
                    r if isinstance(r, dl.Held) else dict(r, window_start=0, window_end=30)
                    for r in base_rows
                ]
                got_t = _run_py3(self.T, "window warm table checked", FS_SCOPE, {"readings": table_rows})
                self.assertIsInstance(got_t, dl.Held, (label, got_t))
                self.assertIn(expected_substr, got_t.note, (label, got_t))

        # Direct cold enough check on Held and None
        got_h = _run_py3(self.T, "cold enough", FS_SCOPE, {"box": {"warmth": sensor_hold}}, data="approved")
        self.assertEqual(got_h, sensor_hold)
        got_n = _run_py3(self.T, "cold enough", FS_SCOPE, {"box": {"warmth": None}}, data="approved")
        self.assertIsInstance(got_n, dl.Held)
        self.assertEqual(got_n.kind, "missing")

    def test_nan_inf_and_bool_holds_python_and_sql(self):
        non_finite_values = (
            float("nan"),
            float("inf"),
            float("-inf"),
            decimal.Decimal("NaN"),
            decimal.Decimal("Infinity"),
            decimal.Decimal("-Infinity"),
        )
        # 1. NaN and +/-inf are Held "not a number" across all 3 Python paths
        for bad in non_finite_values:
            with self.subTest(bad=bad):
                got_ce = _run_py3(self.T, "cold enough", FS_SCOPE, {"box": {"warmth": bad}}, data="approved")
                self.assertEqual(got_ce, dl.Held("not a number", "cannot judge"))
                got_top = _run_py3(
                    self.T, "window top warm run", FS_SCOPE,
                    {"readings": [{"start": 0, "end": 30, "warmth": bad}], "low": 0, "high": 30},
                )
                self.assertEqual(got_top, dl.Held("not a number", "cannot judge"))
                got_tbl = _run_py3(
                    self.T, "window warm table checked", FS_SCOPE,
                    {"readings": [{"start": 0, "end": 30, "warmth": bad, "window_start": 0, "window_end": 30}]},
                )
                self.assertEqual(got_tbl, dl.Held("not a number", "cannot judge"))

        # 2. bool is Held "not a number: True" / "not a number: False" across all 3 Python paths
        for flag in (True, False):
            want = dl.Held(f"not a number: {flag}", "cannot judge")
            with self.subTest(flag=flag):
                got_ce = _run_py3(self.T, "cold enough", FS_SCOPE, {"box": {"warmth": flag}}, data="approved")
                self.assertEqual(got_ce, want)
                got_top = _run_py3(
                    self.T, "window top warm run", FS_SCOPE,
                    {"readings": [{"start": 0, "end": 30, "warmth": flag}], "low": 0, "high": 30},
                )
                self.assertEqual(got_top, want)
                got_tbl = _run_py3(
                    self.T, "window warm table checked", FS_SCOPE,
                    {"readings": [{"start": 0, "end": 30, "warmth": flag, "window_start": 0, "window_end": 30}]},
                )
                self.assertEqual(got_tbl, want)

        # 3. Core arithmetic/comparison words in Python and SQLite
        T = dl.Language()
        sc = "tables"
        for op_name, word in (
            ("p_plus", "plus"),
            ("p_minus", "minus"),
            ("p_times", "times"),
            ("p_div", "divided by"),
            ("p_ge", "at least"),
            ("p_gt", "more than"),
            ("p_lt", "less than"),
        ):
            T.programs[(op_name, sc)] = dict(
                program=op_name, scope=sc, takes="row", gives="answer",
                says=f"{op_name} {{1}}", about="test", source="B35", approval="approved",
            )
            T.steps[(op_name, sc)] = [
                dict(program=op_name, scope=sc, step="1", name="a", word="field", args='row|"a"'),
                dict(program=op_name, scope=sc, step="2", name="b", word="field", args='row|"b"'),
                dict(program=op_name, scope=sc, step="3", name="answer", word=word, args="a|b"),
            ]
            # Python: NaN, +/-inf -> "not a number"; True/False -> "not a number: True"/"False"
            for bad in (float("nan"), float("inf"), float("-inf")):
                got = _run_py3(T, op_name, sc, {"row": {"a": 5, "b": bad}}, data="approved")
                self.assertEqual(got, dl.Held("not a number", "cannot judge"), (word, bad))
            for flag in (True, False):
                got = _run_py3(T, op_name, sc, {"row": {"a": 5, "b": flag}}, data="approved")
                self.assertEqual(got, dl.Held(f"not a number: {flag}", "cannot judge"), (word, flag))

            # SQLite: +/-inf -> (None, "not a number")
            con = sqlite3.connect(":memory:")
            con.execute("CREATE TABLE t(a, b)")
            con.executemany("INSERT INTO t VALUES (?, ?)", [(5, float("inf")), (5, float("-inf")), (5, 2)])
            sql_rows = cp.run_sql_table(con, "t", T, op_name, sc, data="approved")
            con.close()
            self.assertEqual(sql_rows[0], (None, "not a number"), (word, "+inf"))
            self.assertEqual(sql_rows[1], (None, "not a number"), (word, "-inf"))
            self.assertIsNotNone(sql_rows[2][0], (word, "valid"))

            # SQLite: computed boolean passed into numeric/comparison word -> "not a number: True"/"False"
            b_prog = op_name + "_bool"
            T.programs[(b_prog, sc)] = dict(
                program=b_prog, scope=sc, takes="row", gives="answer",
                says=f"{b_prog} {{1}}", about="test", source="B35", approval="approved",
            )
            T.steps[(b_prog, sc)] = [
                dict(program=b_prog, scope=sc, step="1", name="a", word="field", args='row|"a"'),
                dict(program=b_prog, scope=sc, step="2", name="flag", word="is", args="a|1"),
                dict(program=b_prog, scope=sc, step="3", name="answer", word=word, args="5|flag"),
            ]
            con = sqlite3.connect(":memory:")
            con.execute("CREATE TABLE t(a)")
            con.executemany("INSERT INTO t VALUES (?)", [(1,), (0,)])
            b_rows = cp.run_sql_table(con, "t", T, b_prog, sc, data="approved")
            con.close()
            self.assertEqual(b_rows[0], (None, "not a number: True"), (word, "sql True"))
            self.assertEqual(b_rows[1], (None, "not a number: False"), (word, "sql False"))

        # SQLite @numeric column (cold enough) rejects raw +/-inf as "not a number"
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE boxes(warmth)")
        con.executemany("INSERT INTO boxes VALUES (?)", [(float("inf"),), (float("-inf"),), (4,), (6,)])
        ce_rows = cp.run_sql_table(con, "boxes", self.T, "cold enough", FS_SCOPE, data="approved")
        con.close()
        self.assertEqual(ce_rows[0], (None, "not a number"))
        self.assertEqual(ce_rows[1], (None, "not a number"))
        self.assertEqual(ce_rows[2], (1, None))
        self.assertEqual(ce_rows[3], (0, None))

        # add up rejects NaN, inf, and bool in Python
        T.programs[("sum_vals", sc)] = dict(
            program="sum_vals", scope=sc, takes="xs", gives="answer",
            says="sum_vals {1}", about="test", source="B35", approval="approved",
        )
        T.steps[("sum_vals", sc)] = [
            dict(program="sum_vals", scope=sc, step="1", name="answer", word="add up", args="xs"),
        ]
        self.assertEqual(_run_py3(T, "sum_vals", sc, {"xs": [1, float("nan")]}, data="approved"),
                         dl.Held("not a number", "cannot judge"))
        self.assertEqual(_run_py3(T, "sum_vals", sc, {"xs": [1, float("inf")]}, data="approved"),
                         dl.Held("not a number", "cannot judge"))
        self.assertEqual(_run_py3(T, "sum_vals", sc, {"xs": [1, True]}, data="approved"),
                         dl.Held("not a number: True", "cannot judge"))

    def test_strict_json_staging_view_76_probes(self):
        # Verify the reusable strict RFC-8259 type-tagging JSON staging helper exists and passes 76/76 probes
        self.assertTrue(hasattr(cp, "json_staging_view_sql"), "compile.json_staging_view_sql must exist")
        self.assertTrue(hasattr(cp, "run_sql_json_rows"), "compile.run_sql_json_rows must exist")

        ddl = cp.json_staging_view_sql("source", "readings", COLS)
        self.assertIn("CREATE VIEW", ddl)
        self.assertIn("typeof", ddl)
        self.assertIn("json_valid", ddl)
        self.assertIn("char(0)", ddl)
        self.assertIn("json_array_length", ddl)

        probes_path = os.path.join(HERE, "packs", "food-safety", "window-probes.csv")
        with open(probes_path, newline="", encoding="utf-8") as f:
            probes = list(csv.DictReader(f))
        self.assertEqual(len(probes), 76, f"expected 76 probes, got {len(probes)}")

        for row in probes:
            case = row["case"]
            payloads = _load_probe_payloads(row)
            expected = row["expected_total"]
            reason_sub = row["expected_reason_substr"]
            with self.subTest(case=case):
                got = cp.run_sql_json_rows(
                    self.T, "window warm table checked", FS_SCOPE, COLS, payloads, data="sandbox",
                )
                self.assertEqual(len(got), 1, (case, got))
                val, reason = got[0]
                if expected == "Held":
                    self.assertIsNone(val, (case, got))
                    self.assertIsNotNone(reason, (case, got))
                    if reason_sub:
                        self.assertIn(reason_sub, reason, (case, got))
                else:
                    self.assertEqual(val, int(expected), (case, got))
                    self.assertIsNone(reason, (case, got))

    def test_json_whole_payload_and_printable_reason(self):
        # Raw NUL suffix, unpaired surrogates, and >int64 integers (400 nines & 2^63+1)
        # in warmth or minute slots must all hold cleanly with printable diagnostics.
        cases = (
            ("[0,30,7,0,30]\x00junk", "bad-row:malformed-rfc8259-json"),
            ("[0,30,7,0,30]\x00", "bad-row:malformed-rfc8259-json"),
            (r'[0,30,"\ud800",0,30]', 'text:"\\ud800"'),
            (r'[0,30,"\udfff",0,30]', 'text:"\\udfff"'),
            (r'[0,30,"\uD800",0,30]', 'text:"\\uD800"'),
            ("[0,30," + "9" * 400 + ",0,30]", "warmth 'overflow-integer:Inf'"),
            ("[" + "9" * 400 + ",30,7,0,30]", "start 'overflow-integer:Inf'"),
            ("[0,30,9223372036854775809,0,30]", "warmth 'overflow-integer:"),
            ("[0,30,-9223372036854775809,0,30]", "warmth 'overflow-integer:"),
            ("[0,9223372036854775809,7,0,9223372036854775809]", "end 'overflow-integer:"),
        )
        for payload, reason in cases:
            with self.subTest(payload=payload[:40]):
                result = cp.run_sql_json_rows(
                    self.T, "window warm table checked", FS_SCOPE,
                    COLS, [payload], data="sandbox",
                )
                self.assertEqual(len(result), 1, result)
                self.assertIsNone(result[0][0], result)
                self.assertIn(reason, result[0][1], result)

        # Escaped NUL ("a\u0000b"), truncated plain text ("a"), and literal backslash ("a\\u0000b")
        # must all hold with pairwise-distinct, printable diagnostics on both older (3.40.1) and newer SQLite.
        nul_triple = (
            (r'[0,30,"a\u0000b",0,30]', 'warmth \'text:"a\\u0000b"\' is not a number'),
            ('[0,30,"a",0,30]', "warmth 'text:a' is not a number"),
            (r'[0,30,"a\\u0000b",0,30]', 'warmth \'text:"a\\\\u0000b"\' is not a number'),
        )
        seen_reasons = set()
        for payload, expected_sub in nul_triple:
            with self.subTest(nul_pair=payload):
                res = cp.run_sql_json_rows(
                    self.T, "window warm table checked", FS_SCOPE,
                    COLS, [payload], data="sandbox",
                )
                self.assertEqual(len(res), 1, res)
                self.assertIsNone(res[0][0], res)
                self.assertIn(expected_sub, res[0][1], res)
                self.assertNotIn("\x00", res[0][1], res)
                seen_reasons.add(res[0][1])
        self.assertEqual(len(seen_reasons), 3, f"expected 3 distinct hold reasons, got {seen_reasons}")

        # Exact int64 extremes still pass staging (and valid timestamps still compute)
        ok_res = cp.run_sql_json_rows(
            self.T, "window warm table checked", FS_SCOPE,
            COLS, ["[0,30,9223372036854775807,0,30]"], data="sandbox",
        )
        self.assertEqual(ok_res, [(30, None)])

    def test_sql_cte_expansion_stays_under_sqlite_354_limit(self):
        # Guard against SQLite 3.54.1 "VIEWs and/or subqueries nested too deep" caused by
        # exponential CTE fan-out across reducers (first/last/smallest/largest/add up/every where).
        import re

        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE source(payload)")
        con.execute(cp.json_staging_view_sql("source", "readings", COLS))
        sql = cp.checked_sql(
            con, "readings", self.T, "window warm table checked", FS_SCOPE,
            order_col="rowid", require_raw=False, data="sandbox",
        )
        matches = list(re.finditer(r'"derpish t(\d+)" AS MATERIALIZED \(', sql))
        self.assertTrue(matches, "expected materialized CTEs")
        deps, sels = {}, {}
        for i, m in enumerate(matches):
            tid = int(m.group(1))
            end = matches[i + 1].start() if i + 1 < len(matches) else sql.rfind(") SELECT ")
            body = sql[m.end():end]
            deps[tid] = [int(x) for x in re.findall(r'"derpish t(\d+)"', body)]
            sels[tid] = body.count("SELECT")
        wexp = {}
        for tid in sorted(deps):
            wexp[tid] = sels[tid] + sum(wexp.get(r, 1) for r in deps[tid])
        total_wexp = wexp[max(deps)]
        self.assertLess(total_wexp, 700, f"SELECT-weighted CTE expansion {total_wexp} approaches SQLite 3.54 cap")

    def test_window_grid_1895_four_engines(self):
        # Exhaustive [17, 20) window grid (1,885 subinterval lists + 10 zero/reversed = 1,895)
        subintervals = [
            (a, b, w)
            for a in range(17, 20)
            for b in range(a + 1, 21)
            for w in (5, 7)
        ]
        bad_spans = [
            (a, b, 7)
            for a in range(17, 21)
            for b in range(17, a + 1)
        ]
        self.assertEqual(len(subintervals), 12)
        self.assertEqual(len(bad_spans), 10)

        cases = []
        for k in range(4):
            for tup in itertools.product(subintervals, repeat=k):
                cases.append(list(tup))
        for bsp in bad_spans:
            cases.append([(17, 20, 5), bsp])
        self.assertEqual(len(cases), 1895)

        loaded_total = cp.load_python(self.T, "window warm table checked", FS_SCOPE)
        st_total, _ = _exec_standalone(self.T, "window warm table checked", FS_SCOPE)

        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE source(payload)")
        con.execute(cp.json_staging_view_sql("source", "readings", COLS))
        sql = cp.checked_sql(
            con, "readings", self.T, "window warm table checked", FS_SCOPE,
            order_col="rowid", require_raw=False, data="sandbox",
        )

        valid_count = held_count = 0
        for raw_list in cases:
            # Ground truth via minute-by-minute coverage of [17, 20)
            cover = {m: [] for m in range(17, 20)}
            ok = bool(raw_list)
            for a, b, w in raw_list:
                if not (17 <= a < b <= 20):
                    ok = False
                    break
                for m in range(a, b):
                    cover[m].append(w)
            if ok and all(len(v) == 1 for v in cover.values()):
                want = sum(1 for v in cover.values() if v[0] > 5)
                valid_count += 1
            else:
                want = None
                held_count += 1

            rows = [
                {"start": a, "end": b, "warmth": w, "window_start": 17, "window_end": 20}
                for a, b, w in raw_list
            ]
            interp = dl.run(self.T, "window warm table checked", FS_SCOPE, {"readings": rows}, data="sandbox")
            got_l = loaded_total(rows)
            got_s = st_total(rows)

            con.execute("DELETE FROM source")
            if raw_list:
                con.executemany(
                    "INSERT INTO source VALUES (?)",
                    [(json.dumps([a, b, w, 17, 20]),) for a, b, w in raw_list],
                )
            sql_val, sql_reason = con.execute(sql).fetchone()

            if want is None:
                self.assertIsInstance(interp, dl.Held, raw_list)
                self.assertIsInstance(got_l, dl.Held, raw_list)
                self.assertIsInstance(got_s, dl.Held, raw_list)
                self.assertIsNone(sql_val, raw_list)
                self.assertIsNotNone(sql_reason, raw_list)
            else:
                self.assertEqual(interp, want, raw_list)
                self.assertEqual(got_l, want, raw_list)
                self.assertEqual(got_s, want, raw_list)
                self.assertEqual((sql_val, sql_reason), (want, None), raw_list)

        self.assertEqual((valid_count, held_count), (66, 1829))

    def test_json_staging_fork_recorded(self):
        forks_log = os.path.join(REPO, "modules", "forks", "rows", "log.csv")
        with open(forks_log, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        items = {r["item"] for r in rows}
        self.assertIn("fork:b35-json-staging", items)
        self.assertIn("fork:b35-json-staging/null-erasing", items)
        self.assertIn("fork:b35-json-staging/strict-type-tagged", items)
        chose = [r["value"] for r in rows if r["item"] == "fork:b35-json-staging" and r["attr"] == "chose"]
        self.assertEqual(chose, ["strict-type-tagged"])


if __name__ == "__main__":
    unittest.main()
