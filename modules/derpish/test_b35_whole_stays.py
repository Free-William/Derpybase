# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""B35 whole-stays follow-up tests:
  a) Frozen core words: T9 exception row for 'match all by' (tiny agent hands it
     to the big one; rename stays on the post-freeze list; core stays at 132 words).
  b) Wrapped 'read cents' matching 'read date': malformed money returns Held with
     a reason across interpreter, load_python, standalone to_python, SQLite, and
     clean named refusal in metal.
"""
import csv
import os
import sqlite3
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
METAL_DIR = os.path.join(HERE, "findings", "metal")
for _p in (HERE, METAL_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import compile as cp  # noqa: E402
import derpish as dl  # noqa: E402
import lower  # noqa: E402
try:
    import piles  # noqa: E402
except ImportError:
    piles = None


def _add_prog(T, name, scope, takes, steps, gives="answer"):
    key = (name, scope)
    T.programs[key] = {
        "program": name,
        "scope": scope,
        "takes": takes,
        "gives": gives,
        "says": f"probe {name} {{1}}",
        "about": f"test {name}",
        "source": "B35 whole stays",
        "approval": "proposed",
        "origin": "inferred",
        "approved_by": "",
    }
    T.steps[key] = [
        {"program": name, "scope": scope, "step": str(i), "name": nm, "word": w, "args": a}
        for i, (nm, w, a) in enumerate(steps, 1)
    ]
    return key


def _run_py3(T, prog, scope, arg_name, value):
    r_interp = dl.run(T, prog, scope, {arg_name: value}, data="sandbox")
    fn_load = cp.load_python(T, prog, scope, data="sandbox")
    r_load = fn_load(value)
    ns = {}
    exec(cp.to_python(T, prog, scope, data="sandbox"), ns)
    r_sa = ns["answer"](value)
    return r_interp, r_load, r_sa


def _norm_py(v):
    if isinstance(v, dl.Held) or type(v).__name__ == "Held":
        return ("held", v.note, v.kind)
    return ("val", type(v).__name__, v)


class T9MatchAllByExceptionTest(unittest.TestCase):
    def test_core_words_frozen_and_t9_exception_row_present(self):
        T = dl.Language()
        self.assertEqual(len(T.words), 132)
        self.assertIn("match all by", T.words)
        self.assertEqual(
            T.voices[("little", "match all by")]["says"],
            "each of {1}, with the one in {2} that has the same {3}, and no one left out",
        )
        exc_path = os.path.join(HERE, "rows", "t9-exceptions.csv")
        self.assertTrue(os.path.exists(exc_path), "rows/t9-exceptions.csv must exist")
        with open(exc_path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        by_word = {r["word"]: r for r in rows}
        self.assertIn("match all by", by_word)
        row = by_word["match all by"]
        self.assertTrue(row.get("reason", "").strip())
        combined = (row.get("handoff", "") + " " + row.get("reason", "")).lower()
        self.assertIn("tiny", combined)
        self.assertIn("big", combined)
        self.assertTrue(row.get("post_freeze", "").strip())

    def test_program_using_match_all_by_passes_t8_and_t9_and_tiny_agent_hands_off(self):
        T = dl.Language()
        _add_prog(
            T,
            "pair all stays",
            "tables",
            "left|right",
            [("answer", "match all by", 'left|right|"id"')],
        )
        # T8 round-trip in little and butler voices stays exact
        res = {cid: (passed, bad) for cid, passed, bad in dl.check(T, only={"T8", "T9"})}
        self.assertTrue(res["T8"][0], f"T8 failed: {res['T8'][1]}")
        self.assertTrue(res["T9"][0], f"T9 failed: {res['T9'][1]}")

        # Tiny agent (little voice, derpish tier) hands match all by to the big one
        little_derpish = dl.render_steps(T, "pair all stays", "tables", "little", tier="derpish")
        self.assertEqual(len(little_derpish), 1)
        self.assertIn("Big one", little_derpish[0])
        self.assertIn("match all by", little_derpish[0])
        words_in_line = len(dl.re.sub(r'[*"()]', " ", little_derpish[0]).split())
        self.assertLessEqual(words_in_line, dl.TINY_WORDS)

    def test_t9_still_catches_non_excepted_long_line_and_bad_exception_row(self):
        T = dl.Language()
        _add_prog(
            T,
            "too wordy step",
            "tables",
            "row",
            [(
                "a very long step name that pushes a normal core word far past the twenty word tiny kaiju limit",
                "field",
                'row|"a"',
            )],
        )
        res = {cid: (passed, bad) for cid, passed, bad in dl.check(T, only={"T9"})}
        self.assertFalse(res["T9"][0], "T9 must still reject non-excepted >20-word lines")

        T2 = dl.Language()
        T2.t9_exceptions["not a core word"] = {
            "word": "not a core word",
            "handoff": "tiny agent hands it to the big one",
            "reason": "bogus",
            "post_freeze": "none",
        }
        res2 = {cid: (passed, bad) for cid, passed, bad in dl.check(T2, only={"T9"})}
        self.assertFalse(res2["T9"][0], "T9 must reject exception rows naming unknown words")


class ReadCentsParityTest(unittest.TestCase):
    def _lang_with_cents_prog(self):
        T = dl.Language()
        _add_prog(
            T,
            "cents of row",
            "tables",
            "row",
            [
                ("raw", "field", 'row|"amt"'),
                ("answer", "read cents", "raw"),
            ],
        )
        return T

    def test_public_read_cents_still_raises_value_error(self):
        self.assertEqual(dl.read_cents("28.05"), 2805)
        for bad in ("$12.34", "12.345", "", None, 123, (1, 2)):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    dl.read_cents(bad)

    def test_valid_amounts_python_and_sql_parity(self):
        T = self._lang_with_cents_prog()
        cases = [
            ("0", 0),
            ("-0", 0),
            ("0.0", 0),
            ("-0.00", 0),
            ("28.05", 2805),
            ("12.5", 1250),
            ("12.50", 1250),
            ("-250.00", -25000),
            ("-1.01", -101),
            ("-0.05", -5),
            ("  28.05 \t\n", 2805),
            ("\u00a028.05\u3000", 2805),
            ("00000000000000000007.50", 750),
            ("92233720368547758.07", 9223372036854775807),
            ("-92233720368547758.07", -9223372036854775807),
        ]
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE t(id INTEGER, amt)")
        db.executemany("INSERT INTO t VALUES (?, ?)", [(i, raw) for i, (raw, _) in enumerate(cases)])
        sql = cp.to_sql(T, "cents of row", "tables", "t", data="sandbox")
        sql_rows = db.execute(sql).fetchall()
        self.assertEqual(len(sql_rows), len(cases))

        for (raw, want), sql_got in zip(cases, sql_rows):
            with self.subTest(raw=raw):
                r_i, r_l, r_s = _run_py3(T, "cents of row", "tables", "row", {"amt": raw})
                self.assertEqual(_norm_py(r_i), ("val", "int", want))
                self.assertEqual(_norm_py(r_l), ("val", "int", want))
                self.assertEqual(_norm_py(r_s), ("val", "int", want))
                self.assertEqual(sql_got, (want, None))
                self.assertIs(type(sql_got[0]), int)

    def test_malformed_amounts_hold_across_python_and_sql(self):
        T = self._lang_with_cents_prog()
        sql_bad_cases = [
            None,
            "",
            "   ",
            "$12.34",
            "12.345",
            "12.",
            ".50",
            ".",
            "-",
            "+12.34",
            "--12.34",
            "1,234.56",
            "12.34\x00",
            "12\x00.34",
            "12.3.4",
            "12..",
            "abc",
            "NaN",
            "inf",
            "12 34",
            "12\n34",
            "\u0662\u0668.\u0660\u0665",
            123,
            12.34,
            b"12.34",
        ]
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE t(id INTEGER, amt)")
        db.executemany("INSERT INTO t VALUES (?, ?)", [(i, bad) for i, bad in enumerate(sql_bad_cases)])
        sql = cp.to_sql(T, "cents of row", "tables", "t", data="sandbox")
        sql_rows = db.execute(sql).fetchall()

        for bad, sql_got in zip(sql_bad_cases, sql_rows):
            with self.subTest(bad=bad):
                r_i, r_l, r_s = _run_py3(T, "cents of row", "tables", "row", {"amt": bad})
                for label, r in (("interp", r_i), ("load", r_l), ("standalone", r_s)):
                    n = _norm_py(r)
                    self.assertEqual(n[0], "held", f"{label} did not hold on {bad!r}: {r!r}")
                    self.assertEqual(n[2], "cannot judge")
                    self.assertIn("is not an amount", n[1])
                self.assertEqual(_norm_py(r_i), _norm_py(r_l))
                self.assertEqual(_norm_py(r_i), _norm_py(r_s))
                self.assertIsNone(sql_got[0], f"SQL did not return NULL for {bad!r}: {sql_got!r}")
                self.assertIsNotNone(sql_got[1], f"SQL missing hold_reason for {bad!r}")
                self.assertIn("is not an amount", sql_got[1])

        # Python-only non-SQLite types (bool, tuple, dict, Held)
        for bad in (True, False, (1, 2), ["12.34"], {"a": 1}):
            with self.subTest(py_bad=bad):
                r_i, r_l, r_s = _run_py3(T, "cents of row", "tables", "row", {"amt": bad})
                self.assertEqual(_norm_py(r_i)[0], "held")
                self.assertEqual(_norm_py(r_i), _norm_py(r_l))
                self.assertEqual(_norm_py(r_i), _norm_py(r_s))

        # Upstream Held passes through with its original note across Python and SQL
        _add_prog(
            T,
            "held then cents",
            "tables",
            "row",
            [
                ("raw", "field", 'row|"amt"'),
                ("stop", "field", 'row|"stop"'),
                ("guarded", "held when", 'stop|raw|"upstream hold"'),
                ("answer", "read cents", "guarded"),
            ],
        )
        for sample in (
            {"amt": "12.50", "stop": True},
            {"amt": "$bad", "stop": True},
            {"amt": "$bad", "stop": False},
            {"amt": "12.50", "stop": False},
        ):
            r_i, r_l, r_s = _run_py3(T, "held then cents", "tables", "row", sample)
            self.assertEqual(_norm_py(r_i), _norm_py(r_l))
            self.assertEqual(_norm_py(r_i), _norm_py(r_s))
            sql_row = cp.run_sql_rows(
                T, "held then cents", "tables",
                [{"amt": sample["amt"], "stop": 1 if sample["stop"] else 0}],
                data="sandbox",
            )[0]
            if sample["stop"]:
                self.assertEqual(_norm_py(r_i)[0], "held")
                self.assertEqual(_norm_py(r_i)[1], "upstream hold")
                self.assertEqual(sql_row, (None, "upstream hold"))
            elif sample["amt"] == "$bad":
                self.assertEqual(_norm_py(r_i)[0], "held")
                self.assertIn("is not an amount", _norm_py(r_i)[1])
                self.assertIsNone(sql_row[0])
                self.assertIn("is not an amount", sql_row[1])
            else:
                self.assertEqual(_norm_py(r_i), ("val", "int", 1250))
                self.assertEqual(sql_row, (1250, None))

    def test_sql_64bit_overflow_holds_instead_of_saturating(self):
        T = self._lang_with_cents_prog()
        overflows = ["92233720368547758.08", "-92233720368547758.08", "999999999999999999.99"]
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE t(amt)")
        db.executemany("INSERT INTO t VALUES (?)", [(s,) for s in overflows])
        sql = cp.to_sql(T, "cents of row", "tables", "t", data="sandbox")
        for s, got in zip(overflows, db.execute(sql).fetchall()):
            with self.subTest(s=s):
                self.assertIsNone(got[0], f"SQL must hold 64-bit overflow {s!r}, got {got!r}")
                self.assertIsNotNone(got[1], f"SQL must provide a hold reason on overflow {s!r}")

    def test_leading_zero_padding_parity_across_all_four_paths(self):
        """Leading zeros must not trip Python's int_max_str_digits limit while SQLite strips them."""
        T = self._lang_with_cents_prog()
        valid_cases = [
            ("0" * 4299 + "1.23", 123),
            ("0" * 4300 + "1.23", 123),
            ("0" * 5000 + "1.23", 123),
            ("-" + "0" * 4300 + "1.23", -123),
            ("-" + "0" * 5000 + "0.05", -5),
            ("0" * 4305, 0),
            ("-" + "0" * 4305 + ".00", 0),
            ("0" * 4300 + "92233720368547758.07", 9223372036854775807),
            ("-" + "0" * 4300 + "92233720368547758.07", -9223372036854775807),
            ("  " + "0" * 4300 + "42.5  ", 4250),
        ]
        sql_valid = cp.run_sql_rows(T, "cents of row", "tables", [{"amt": raw} for raw, _ in valid_cases], data="sandbox")
        for (raw, want), sql_got in zip(valid_cases, sql_valid):
            with self.subTest(n_chars=len(raw), want=want):
                r_i, r_l, r_s = _run_py3(T, "cents of row", "tables", "row", {"amt": raw})
                self.assertEqual(r_i, want)
                self.assertEqual(r_l, want)
                self.assertEqual(r_s, want)
                self.assertEqual(sql_got, (want, None))

        invalid_cases = [
            "0" * 4300 + "1.234",
            "0" * 4300 + "$1.23",
            "-" + "0" * 4300 + ".",
        ]
        sql_bad = cp.run_sql_rows(T, "cents of row", "tables", [{"amt": raw} for raw in invalid_cases], data="sandbox")
        for raw, sql_got in zip(invalid_cases, sql_bad):
            with self.subTest(bad_tail=raw[-8:]):
                r_i, r_l, r_s = _run_py3(T, "cents of row", "tables", "row", {"amt": raw})
                for r in (r_i, r_l, r_s):
                    n = _norm_py(r)
                    self.assertEqual(n[0], "held")
                    self.assertEqual(n[2], "cannot judge")
                    self.assertIn("is not an amount", n[1])
                self.assertIsNone(sql_got[0])
                self.assertIsNotNone(sql_got[1])
                self.assertIn("is not an amount", sql_got[1])

    def test_composed_ops_and_batch_add_up_parity(self):
        T = self._lang_with_cents_prog()
        # is whole number resolves ordinary holds from read cents (like read date)
        _add_prog(
            T,
            "is valid cents",
            "tables",
            "row",
            [
                ("raw", "field", 'row|"amt"'),
                ("c", "read cents", "raw"),
                ("answer", "is whole number", "c"),
            ],
        )
        # both(False, read cents("bad")) -> False; any of(True, read cents("bad")) -> True
        _add_prog(
            T,
            "short circuit cents",
            "tables",
            "row",
            [
                ("raw", "field", 'row|"amt"'),
                ("c", "read cents", "raw"),
                ("flag", "field", 'row|"flag"'),
                ("answer", "both", "flag|c"),
            ],
        )
        # batch add up of read cents holds cleanly on a single malformed row
        _add_prog(
            T,
            "sum cents batch",
            "tables",
            "rows",
            [
                ("vals", "each", "rows|cents of row"),
                ("answer", "add up", "vals"),
            ],
        )

        rows = [{"amt": "10.00", "flag": 0}, {"amt": "$bad", "flag": 0}, {"amt": "5.25", "flag": 1}]
        for r in rows:
            ri, rl, rs = _run_py3(T, "is valid cents", "tables", "row", r)
            self.assertEqual(ri, rl)
            self.assertEqual(ri, rs)
        sql_valid = cp.run_sql_rows(T, "is valid cents", "tables", rows, data="sandbox")
        self.assertEqual([x[0] for x in sql_valid], [1, 0, 1])

        for r in rows:
            ri, rl, rs = _run_py3(T, "short circuit cents", "tables", "row", r)
            self.assertEqual(_norm_py(ri), _norm_py(rl))
            self.assertEqual(_norm_py(ri), _norm_py(rs))
        self.assertIs(_run_py3(T, "short circuit cents", "tables", "row", {"amt": "$bad", "flag": False})[0], False)

        # Batch sum: clean batch succeeds; poisoned batch holds cleanly in all 4 engines
        clean_batch = [{"amt": "10.00"}, {"amt": "5.25"}]
        for v in _run_py3(T, "sum cents batch", "tables", "rows", clean_batch):
            self.assertEqual(v, 1525)
        self.assertEqual(cp.run_sql_rows(T, "sum cents batch", "tables", clean_batch, data="sandbox"), [(1525, None)])

        bad_batch = [{"amt": "10.00"}, {"amt": "$bad"}, {"amt": "5.25"}]
        for v in _run_py3(T, "sum cents batch", "tables", "rows", bad_batch):
            self.assertEqual(_norm_py(v)[0], "held")
            self.assertIn("is not an amount", _norm_py(v)[1])
        sql_bad = cp.run_sql_rows(T, "sum cents batch", "tables", bad_batch, data="sandbox")
        self.assertEqual(len(sql_bad), 1)
        self.assertIsNone(sql_bad[0][0])
        self.assertIn("is not an amount", sql_bad[0][1])

        # share_out propagates a Held amount from read cents cleanly (e.g. East Calder '$' amounts)
        ec_line = {"svc_from": "01/30/2024", "svc_to": "02/02/2024", "paid": "$25.00"}
        ec_res = _run_py3(T, "adds up", "healthcare/east calder/claim lines", "line", ec_line)
        for v in ec_res:
            self.assertEqual(_norm_py(v)[0], "held")
            self.assertIn("is not an amount", _norm_py(v)[1])
        self.assertEqual(_norm_py(ec_res[0]), _norm_py(ec_res[1]))
        self.assertEqual(_norm_py(ec_res[0]), _norm_py(ec_res[2]))

    def test_metal_refuses_read_cents_by_name_like_read_date(self):
        T = self._lang_with_cents_prog()
        with self.assertRaises(NotImplementedError) as cm:
            lower.Program(T, "cents of row", "tables", "row", data="sandbox")
        self.assertIn("read cents", str(cm.exception))

        _add_prog(
            T,
            "sum cents batch",
            "tables",
            "rows",
            [
                ("vals", "each", "rows|cents of row"),
                ("answer", "add up", "vals"),
            ],
        )
        if piles is not None:
            with self.assertRaises(NotImplementedError) as cm2:
                piles.Pile(T, "sum cents batch", "tables", data="sandbox")
            self.assertIn("read cents", str(cm2.exception))


if __name__ == "__main__":
    unittest.main()
