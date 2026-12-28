"""Red-first regression suite for cloud/635 item 2 (B35 window-top-runs).

Covers:
  1. U9 "window top three runs" compiles to real SQLite SQL on frozen core words
     (132 words) and passes T1-T12 + R8 proposed-program gate.
  2. 0-mismatch evidence across ALL 4 engines (interpreter, load_python,
     standalone Python, real compiled SQLite SQL) on ALL 3,905 published
     warm-gaps cases (reversed order, +17 shifted) from
     packs/food-safety/window-top-runs-cases.csv.
  3. 0-mismatch evidence across ALL 4 engines on ALL 1,895 enumerated [17, 20)
     window-grid cases (66 valid, 1,829 held).
  4. k=4 necessity witnesses (runs 1,4,2,1 -> 4 vs 1,3,3,1 -> 3): arbitrary-k
     "window top run table" distinguishes 4 vs 3 across all 3 Python paths,
     while "window top three runs" cleanly holds both as "over three runs"
     across all 4 engines (never a silent wrong answer).
  5. "numbered from" and "match by" recorded on rows/post-freeze-words.csv
     (layer=sql, status=parked) while rows/words.csv stays frozen at 132 words.
"""

import csv
import itertools
import os
import random
import sqlite3
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp
import derpish as dl

FS_SCOPE = "business/food pantry/food safety"
COLS = ["start", "end", "warmth", "window_start", "window_end"]
TOP_RUN_PROGRAMS = (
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
    "is warm part",
    "run size",
    "window top run table",
    "window top three runs",
)


def _exec_standalone(T, program, scope):
    src = cp.to_python(T, program, scope)
    ns = {}
    exec(src, ns)
    return ns["answer"]


def _parse_intervals(spec, offset=17):
    """Turn '15@7|15@5|30@7' into reversed reading rows shifted by +offset."""
    rows = []
    cur = offset
    for token in spec.split("|"):
        dur_s, w_s = token.split("@")
        dur = int(dur_s)
        w = int(w_s)
        rows.append({"start": cur, "end": cur + dur, "warmth": w})
        cur += dur
    hi = cur
    for r in rows:
        r["window_start"] = offset
        r["window_end"] = hi
    rows.reverse()
    return rows


def _ground_truth_longest_run(raw_list, lo=17, hi=20):
    if not raw_list:
        return None
    cover = {m: [] for m in range(lo, hi)}
    for a, b, w in raw_list:
        if not (lo <= a < b <= hi):
            return None
        for m in range(a, b):
            cover[m].append(w)
    if not all(len(v) == 1 for v in cover.values()):
        return None
    best = cur = 0
    for m in range(lo, hi):
        if cover[m][0] > 5:
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 0
    return best


class TestB35WindowTopRuns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = dl.Language(packs=["food-safety"])

    def test_word_freeze_post_freeze_list_and_pack_checks(self):
        with open(os.path.join(HERE, "rows", "words.csv"), newline="", encoding="utf-8") as f:
            words = [r["word"] for r in csv.DictReader(f)]
        self.assertEqual(len(words), 132, "core word list stays frozen at 132 words")

        pf_path = os.path.join(HERE, "rows", "post-freeze-words.csv")
        with open(pf_path, newline="", encoding="utf-8") as f:
            pf_rows = {r["word"]: r for r in csv.DictReader(f)}
        for word in ("numbered from", "match by"):
            self.assertIn(word, pf_rows, f"{word!r} must be listed on rows/post-freeze-words.csv")
            self.assertEqual(pf_rows[word]["status"], "parked")
            self.assertEqual(pf_rows[word]["layer"], "sql")
            self.assertIn("window top three runs", pf_rows[word]["evidence"])
            self.assertTrue(pf_rows[word]["why"].strip())

        bad = [(cid, msg) for cid, ok, msg in dl.check(self.T) if not ok]
        self.assertEqual(bad, [], f"dl.check(food-safety) failed: {bad}")

        for name in TOP_RUN_PROGRAMS:
            key = (name, FS_SCOPE)
            self.assertIn(key, self.T.programs, f"missing proposed program {name!r}")
            row = self.T.programs[key]
            self.assertEqual(row["approval"], "proposed", name)
            self.assertEqual(row["approved_by"], "", name)
            self.assertEqual(dl.round_trip(self.T, name, FS_SCOPE), [], f"round_trip failed on {name}")

        self.assertEqual(len(self.T.steps[("good warmth", FS_SCOPE)]), 7)

        # R8 gate: proposed programs hold on approved/unstated and run on sandbox/proposed
        sample = [{"start": 0, "end": 10, "warmth": 7, "window_start": 0, "window_end": 10}]
        for state in ("approved", "unstated"):
            got = dl.run(self.T, "window top three runs", FS_SCOPE, {"readings": sample}, data=state)
            self.assertIsInstance(got, dl.Held, f"must hold on data={state!r}")
        for state in ("sandbox", "proposed"):
            got = dl.run(self.T, "window top three runs", FS_SCOPE, {"readings": sample}, data=state)
            self.assertEqual(got, 10, f"must run on data={state!r}")

    def test_sqlite_lowering_and_arbitrary_k_blocker(self):
        self.assertEqual(cp.sql_kind(self.T, "window top three runs", FS_SCOPE, data="sandbox"), "table")
        sql = cp.to_sql(self.T, "window top three runs", FS_SCOPE, "readings", data="sandbox")
        self.assertIn("SELECT", sql)

        # Arbitrary-k table program still hits the exact 2-word SQL lowering boundary (numbered from / match by)
        with self.assertRaisesRegex(cp.NoSQL, "numbered from|match by"):
            cp.to_sql(self.T, "window top run table", FS_SCOPE, "readings", data="sandbox")

        # Split control: total warm is 20, longest continuous warm run is 10
        split_rows = [
            {"start": 20, "end": 30, "warmth": 7, "window_start": 0, "window_end": 30},
            {"start": 10, "end": 20, "warmth": 5, "window_start": 0, "window_end": 30},
            {"start": 0, "end": 10, "warmth": 7, "window_start": 0, "window_end": 30},
        ]
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE readings(start, end, warmth, window_start, window_end)")
        con.executemany(
            "INSERT INTO readings VALUES (?, ?, ?, ?, ?)",
            [[r[c] for c in COLS] for r in split_rows],
        )
        self.assertEqual(
            cp.run_sql_table(con, "readings", self.T, "window top three runs", FS_SCOPE, data="sandbox"),
            [(10, None)],
        )
        self.assertEqual(
            dl.run(self.T, "window top three runs", FS_SCOPE, {"readings": split_rows}, data="sandbox"),
            10,
        )

    def test_3905_warm_gaps_and_k4_witnesses_zero_mismatches(self):
        cases_path = os.path.join(HERE, "packs", "food-safety", "window-top-runs-cases.csv")
        with open(cases_path, newline="", encoding="utf-8") as f:
            cases = list(csv.DictReader(f))
        warm_cases = [c for c in cases if c["kind"] == "warm_gaps"]
        k4_cases = [c for c in cases if c["kind"] == "k4_witness"]
        self.assertEqual(len(warm_cases), 3905)
        self.assertEqual(len(k4_cases), 2)

        loaded_top3 = cp.load_python(self.T, "window top three runs", FS_SCOPE)
        st_top3 = _exec_standalone(self.T, "window top three runs", FS_SCOPE)
        loaded_any = cp.load_python(self.T, "window top run table", FS_SCOPE)
        st_any = _exec_standalone(self.T, "window top run table", FS_SCOPE)

        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE readings(start, end, warmth, window_start, window_end)")
        sql_top3 = cp.checked_sql(con, "readings", self.T, "window top three runs", FS_SCOPE, data="sandbox")

        # All 3,905 published warm-gaps cases (reversed, +17 shifted): 0 mismatches across 4 engines
        for row in warm_cases:
            want = int(row["expected_top_run"])
            readings = _parse_intervals(row["intervals"], offset=17)
            got_i = dl.run(self.T, "window top three runs", FS_SCOPE, {"readings": readings}, data="sandbox")
            got_l = loaded_top3(readings)
            got_s = st_top3(readings)
            self.assertEqual(got_i, want, row["case_id"])
            self.assertEqual(got_l, want, row["case_id"])
            self.assertEqual(got_s, want, row["case_id"])

            # Arbitrary-k Python program also agrees
            self.assertEqual(loaded_any(readings), want, row["case_id"])

            con.execute("DELETE FROM readings")
            con.executemany(
                "INSERT INTO readings VALUES (?, ?, ?, ?, ?)",
                [[r[c] for c in COLS] for r in readings],
            )
            sql_val, sql_reason = con.execute(sql_top3).fetchone()
            self.assertEqual((sql_val, sql_reason), (want, None), row["case_id"])

        # Both k=4 necessity witnesses: 4 vs 3 in arbitrary-k Python, cleanly Held "over three runs" in top-3 SQL & Python
        for row in k4_cases:
            want_any = int(row["expected_top_run"])
            readings = _parse_intervals(row["intervals"], offset=0)
            self.assertEqual(
                dl.run(self.T, "window top run table", FS_SCOPE, {"readings": readings}, data="sandbox"),
                want_any,
                row["case_id"],
            )
            self.assertEqual(loaded_any(readings), want_any, row["case_id"])
            self.assertEqual(st_any(readings), want_any, row["case_id"])

            for fn_name, got in (
                ("interp", dl.run(self.T, "window top three runs", FS_SCOPE, {"readings": readings}, data="sandbox")),
                ("loaded", loaded_top3(readings)),
                ("standalone", st_top3(readings)),
            ):
                self.assertIsInstance(got, dl.Held, (row["case_id"], fn_name, got))
                self.assertEqual(got.note, "over three runs", (row["case_id"], fn_name, got))

            con.execute("DELETE FROM readings")
            con.executemany(
                "INSERT INTO readings VALUES (?, ?, ?, ?, ?)",
                [[r[c] for c in COLS] for r in readings],
            )
            self.assertEqual(con.execute(sql_top3).fetchone(), (None, "over three runs"), row["case_id"])

    def test_1895_window_grid_four_engines_zero_mismatches(self):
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
        cases = []
        for k in range(4):
            for tup in itertools.product(subintervals, repeat=k):
                cases.append(list(tup))
        for bsp in bad_spans:
            cases.append([(17, 20, 5), bsp])
        self.assertEqual(len(cases), 1895)

        loaded_top3 = cp.load_python(self.T, "window top three runs", FS_SCOPE)
        st_top3 = _exec_standalone(self.T, "window top three runs", FS_SCOPE)

        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE readings(start, end, warmth, window_start, window_end)")
        sql_top3 = cp.checked_sql(con, "readings", self.T, "window top three runs", FS_SCOPE, data="sandbox")

        valid_count = held_count = 0
        for raw_list in cases:
            want = _ground_truth_longest_run(raw_list, 17, 20)
            rows = [
                {"start": a, "end": b, "warmth": w, "window_start": 17, "window_end": 20}
                for a, b, w in raw_list
            ]
            got_i = dl.run(self.T, "window top three runs", FS_SCOPE, {"readings": rows}, data="sandbox")
            got_l = loaded_top3(rows)
            got_s = st_top3(rows)

            con.execute("DELETE FROM readings")
            if raw_list:
                con.executemany(
                    "INSERT INTO readings VALUES (?, ?, ?, ?, ?)",
                    [(a, b, w, 17, 20) for a, b, w in raw_list],
                )
            sql_val, sql_reason = con.execute(sql_top3).fetchone()

            if want is None:
                held_count += 1
                self.assertIsInstance(got_i, dl.Held, raw_list)
                self.assertIsInstance(got_l, dl.Held, raw_list)
                self.assertIsInstance(got_s, dl.Held, raw_list)
                self.assertIsNone(sql_val, raw_list)
                self.assertIsNotNone(sql_reason, raw_list)
            else:
                valid_count += 1
                self.assertEqual(got_i, want, raw_list)
                self.assertEqual(got_l, want, raw_list)
                self.assertEqual(got_s, want, raw_list)
                self.assertEqual((sql_val, sql_reason), (want, None), raw_list)

        self.assertEqual((valid_count, held_count), (66, 1829))

    def test_nonnumeric_and_malformed_warmth_four_engines_and_arbitrary_k(self):
        # Regression for PR 35 review: text warmth ("7", "oops"), non-finite floats,
        # blank/None, and booleans must never raise TypeError or lose hold reasons
        # across all 4 engines on window top three runs AND all 3 Python paths on
        # arbitrary-k window top run table (which shares good warmth).
        loaded_top3 = cp.load_python(self.T, "window top three runs", FS_SCOPE)
        st_top3 = _exec_standalone(self.T, "window top three runs", FS_SCOPE)
        loaded_any = cp.load_python(self.T, "window top run table", FS_SCOPE)
        st_any = _exec_standalone(self.T, "window top run table", FS_SCOPE)

        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE readings(start, end, warmth, window_start, window_end)")
        sql_top3 = cp.checked_sql(con, "readings", self.T, "window top three runs", FS_SCOPE, data="sandbox")

        # 1. Text warmth ("7", "oops"), non-finite (+/-inf, nan), and blank (None)
        cases = (
            ("7", "not a number: 7", "warmth '7' is not a number"),
            ("oops", "not a number: oops", "warmth 'oops' is not a number"),
            (float("inf"), "not a number", "not a number"),
            (float("-inf"), "not a number", "not a number"),
            (float("nan"), "not a number", "warmth is blank"),
            (None, "nothing on one side", "warmth is blank"),
        )
        for bad_w, py_substr, sql_substr in cases:
            rows = [{"start": 0, "end": 3, "warmth": bad_w, "window_start": 0, "window_end": 3}]
            with self.subTest(warmth=bad_w):
                for prog, fn_l, fn_s in (
                    ("window top three runs", loaded_top3, st_top3),
                    ("window top run table", loaded_any, st_any),
                ):
                    for eng, got in (
                        ("interp", dl.run(self.T, prog, FS_SCOPE, {"readings": rows}, data="sandbox")),
                        ("load_python", fn_l(rows)),
                        ("standalone", fn_s(rows)),
                    ):
                        self.assertIsInstance(got, dl.Held, (prog, eng, bad_w, got))
                        self.assertIn(py_substr, got.note, (prog, eng, bad_w, got))

                con.execute("DELETE FROM readings")
                con.execute("INSERT INTO readings VALUES (0, 3, ?, 0, 3)", (bad_w,))
                sql_val, sql_reason = con.execute(sql_top3).fetchone()
                self.assertIsNone(sql_val, (bad_w, sql_val, sql_reason))
                self.assertIsNotNone(sql_reason, (bad_w, sql_val, sql_reason))
                self.assertNotIn("no reason given", sql_reason, (bad_w, sql_reason))
                self.assertIn(sql_substr, sql_reason, (bad_w, sql_reason))

        # 2. Decimal warmth passes all 4 engines (and arbitrary-k)
        dec_rows = [{"start": 0, "end": 3, "warmth": 5.5, "window_start": 0, "window_end": 3}]
        self.assertEqual(dl.run(self.T, "window top three runs", FS_SCOPE, {"readings": dec_rows}, data="sandbox"), 3)
        self.assertEqual(loaded_top3(dec_rows), 3)
        self.assertEqual(st_top3(dec_rows), 3)
        self.assertEqual(dl.run(self.T, "window top run table", FS_SCOPE, {"readings": dec_rows}, data="sandbox"), 3)
        self.assertEqual(loaded_any(dec_rows), 3)
        self.assertEqual(st_any(dec_rows), 3)
        con.execute("DELETE FROM readings")
        con.execute("INSERT INTO readings VALUES (0, 3, 5.5, 0, 3)")
        self.assertEqual(con.execute(sql_top3).fetchone(), (3, None))

        # 3. Booleans hold in Python (all 3 paths x both programs) AND through typed JSON staging in SQLite
        for flag, json_tok in ((True, "true"), (False, "false")):
            rows = [{"start": 0, "end": 3, "warmth": flag, "window_start": 0, "window_end": 3}]
            want_py = f"not a number: {flag}"
            with self.subTest(flag=flag):
                for prog, fn_l, fn_s in (
                    ("window top three runs", loaded_top3, st_top3),
                    ("window top run table", loaded_any, st_any),
                ):
                    for eng, got in (
                        ("interp", dl.run(self.T, prog, FS_SCOPE, {"readings": rows}, data="sandbox")),
                        ("load_python", fn_l(rows)),
                        ("standalone", fn_s(rows)),
                    ):
                        self.assertIsInstance(got, dl.Held, (prog, eng, flag, got))
                        self.assertIn(want_py, got.note, (prog, eng, flag, got))

                staged = cp.run_sql_json_rows(
                    self.T, "window top three runs", FS_SCOPE,
                    COLS, [f"[0, 3, {json_tok}, 0, 3]"], data="sandbox",
                )
                self.assertEqual(len(staged), 1)
                self.assertIsNone(staged[0][0])
                self.assertIn(f"warmth 'bool:{json_tok}' is not a number", staged[0][1])

        # 4. Typed JSON staging protects window top three runs against raw NUL, surrogates, and >int64
        for payload, substr in (
            ("[0,3,7,0,3]\x00junk", "bad-row:malformed-rfc8259-json"),
            (r'[0,3,"\ud800",0,3]', 'text:"\\ud800"'),
            ("[0,3,9223372036854775809,0,3]", "warmth 'overflow-integer:"),
        ):
            staged = cp.run_sql_json_rows(
                self.T, "window top three runs", FS_SCOPE, COLS, [payload], data="sandbox",
            )
            self.assertEqual(len(staged), 1)
            self.assertIsNone(staged[0][0])
            self.assertIn(substr, staged[0][1])

        # 5. Escaped NUL ("a\u0000b"), plain text ("a"), and literal backslash ("a\\u0000b")
        # must all hold with pairwise-distinct, printable diagnostics on both older (3.40.1) and newer SQLite.
        nul_reasons = set()
        for payload, substr in (
            (r'[0,30,"a\u0000b",0,30]', 'warmth \'text:"a\\u0000b"\' is not a number'),
            ('[0,30,"a",0,30]', "warmth 'text:a' is not a number"),
            (r'[0,30,"a\\u0000b",0,30]', 'warmth \'text:"a\\\\u0000b"\' is not a number'),
        ):
            staged = cp.run_sql_json_rows(
                self.T, "window top three runs", FS_SCOPE, COLS, [payload], data="sandbox",
            )
            self.assertEqual(len(staged), 1)
            self.assertIsNone(staged[0][0])
            self.assertIn(substr, staged[0][1])
            self.assertNotIn("\x00", staged[0][1])
            nul_reasons.add(staged[0][1])
        self.assertEqual(len(nul_reasons), 3, f"expected 3 distinct hold reasons, got {nul_reasons}")

        # 6. Guard against SQLite 3.54.1 "VIEWs and/or subqueries nested too deep" on window top three runs
        import re
        con_depth = sqlite3.connect(":memory:")
        self.addCleanup(con_depth.close)
        con_depth.execute("CREATE TABLE source(payload)")
        con_depth.execute(cp.json_staging_view_sql("source", "readings", COLS))
        sql_staged = cp.checked_sql(
            con_depth, "readings", self.T, "window top three runs", FS_SCOPE,
            order_col="rowid", require_raw=False, data="sandbox",
        )
        matches = list(re.finditer(r'"derpish t(\d+)" AS MATERIALIZED \(', sql_staged))
        self.assertTrue(matches)
        deps, sels = {}, {}
        for idx_m, m in enumerate(matches):
            tid = int(m.group(1))
            end = matches[idx_m + 1].start() if idx_m + 1 < len(matches) else sql_staged.rfind(") SELECT ")
            body = sql_staged[m.end():end]
            deps[tid] = [int(x) for x in re.findall(r'"derpish t(\d+)"', body)]
            sels[tid] = body.count("SELECT")
        wexp = {}
        for tid in sorted(deps):
            wexp[tid] = sels[tid] + sum(wexp.get(r, 1) for r in deps[tid])
        self.assertLess(wexp[max(deps)], 950, f"SELECT-weighted CTE expansion {wexp[max(deps)]} too close to SQLite 3.54 cap")

    def test_256_shuffled_eight_part_patterns_and_extremes(self):
        loaded_top3 = cp.load_python(self.T, "window top three runs", FS_SCOPE)
        st_top3 = _exec_standalone(self.T, "window top three runs", FS_SCOPE)

        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE readings(start, end, warmth, window_start, window_end)")
        sql_top3 = cp.checked_sql(con, "readings", self.T, "window top three runs", FS_SCOPE, data="sandbox")

        # Extreme timestamps: 2^53 and negative intervals agree; -2^63 holds cleanly across all 4 engines
        for x, y, want in ((2**53, 2**53 + 1, 1), (-17, -1, 16), (-2**63, 2**63 - 1, None)):
            rows = [{"start": x, "end": y, "warmth": 7, "window_start": x, "window_end": y}]
            got_i = dl.run(self.T, "window top three runs", FS_SCOPE, {"readings": rows}, data="sandbox")
            got_l = loaded_top3(rows)
            got_s = st_top3(rows)
            con.execute("DELETE FROM readings")
            con.execute("INSERT INTO readings VALUES (?, ?, 7, ?, ?)", (x, y, x, y))
            sql_val, sql_reason = con.execute(sql_top3).fetchone()
            if want is None:
                self.assertIsInstance(got_i, dl.Held)
                self.assertIsInstance(got_l, dl.Held)
                self.assertIsInstance(got_s, dl.Held)
                self.assertIsNone(sql_val)
                self.assertIsNotNone(sql_reason)
            else:
                self.assertEqual((got_i, got_l, got_s), (want, want, want))
                self.assertEqual((sql_val, sql_reason), (want, None))

        # All 256 8-part warm/cold patterns (durations 1..8, start=-24, shuffled with seed 35)
        rng = random.Random(35)
        for i in range(256):
            bits = f"{i:08b}"
            x = -24
            rows = []
            cur = best = 0
            for j, b in enumerate(bits):
                n = j + 1
                rows.append({"start": x, "end": x + n, "warmth": 7 if b == "1" else 5, "window_start": -24, "window_end": 12})
                x += n
                cur = cur + n if b == "1" else 0
                best = max(best, cur)
            rng.shuffle(rows)
            got_i = dl.run(self.T, "window top three runs", FS_SCOPE, {"readings": rows}, data="sandbox")
            got_l = loaded_top3(rows)
            got_s = st_top3(rows)
            con.execute("DELETE FROM readings")
            con.executemany(
                "INSERT INTO readings VALUES (?, ?, ?, ?, ?)",
                [[r[c] for c in COLS] for r in rows],
            )
            sql_val, sql_reason = con.execute(sql_top3).fetchone()
            if ("0" + bits).count("01") > 3:
                for got in (got_i, got_l, got_s):
                    self.assertIsInstance(got, dl.Held, (i, got))
                    self.assertEqual(got.note, "over three runs", (i, got))
                self.assertEqual((sql_val, sql_reason), (None, "over three runs"), i)
            else:
                self.assertEqual((got_i, got_l, got_s), (best, best, best), i)
                self.assertEqual((sql_val, sql_reason), (best, None), i)


if __name__ == "__main__":
    unittest.main()
