#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for B35 exact binary SQL grouping, dropping COLLATE NOCASE, and compiling all 17 library programs to SQL."""
import itertools
from pathlib import Path
import sqlite3
import unittest

import compile as cp
import derpish as dl

HERE = Path(__file__).resolve().parent
LIB_SCOPE = "business/library circulation"
IDS_12 = [
    "A",
    "a",
    "A ",
    "A\x00x",
    "A\x00y",
    "01",
    "1",
    "\u00e9",
    "e\u0301",
    "\ufeffA",
    "\U0001f600",
    "\uff21",
]
ALL_17_LIBRARY = [
    "scan loan",
    "scan kind",
    "scan is out",
    "scan is back",
    "has day field",
    "missing day field",
    "day is blank",
    "day ready",
    "scan day",
    "has due field",
    "missing due field",
    "due is blank",
    "due ready",
    "scan due",
    "scan visible",
    "loan status",
    "circulation report",
]


def _decode_sql_val(val, reason):
    return ("held", reason) if reason is not None else ("val", val)


def _encode_py_val(val):
    if isinstance(val, dl.Held):
        return ("held", val.note)
    return ("val", val)


def _encode_py_groups(got):
    out = []
    for k, v in got.items():
        if isinstance(k, dl.Held):
            ks = ("held", k.note)
        else:
            ks = ("val", k)
        out.append((ks, _encode_py_val(v)))
    return out


def _encode_sql_groups(rows):
    return [
        (_decode_sql_val(gk, gkr), _decode_sql_val(ans, ar))
        for gk, gkr, ans, ar in rows
    ]


class TestB35IdBinary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = dl.Language(packs=["library-circulation"])
        cls.core = dl.Language()

    def test_no_collate_nocase_in_compiler(self):
        src = (HERE / "compile.py").read_text(encoding="utf-8")
        self.assertNotIn("COLLATE NOCASE", src)

    def test_case_only_table_mismatch_is_held_and_rejected(self):
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE Visits(person)")
        con.execute("INSERT INTO Visits VALUES ('A')")

        # load_sql must hold a case-only table mismatch as 'cannot judge'
        got = cp.load_sql(con, self.core, "person of", "healthcare/returns", "visits")
        self.assertIsInstance(got, dl.Held)
        self.assertEqual(got.kind, "cannot judge")
        self.assertIn("visits", got.note)
        self.assertIn("Visits", got.note)

        # sql_table_problems / check_sql_table / run_sql_table must reject case-only table mismatch
        probs = cp.sql_table_problems(con, "visits", self.core, "person of", "healthcare/returns")
        self.assertTrue(probs, "expected case-only table mismatch problem")
        self.assertTrue(any("Visits" in p and "visits" in p for p in probs), probs)
        with self.assertRaises(cp.SQLTableError):
            cp.checked_sql(con, "visits", self.core, "person of", "healthcare/returns")

        # Fallback sqlite_master lookup (_use_table_list=False) must also reject case-only mismatch
        meta = cp._sql_table_meta(con, "visits", _use_table_list=False)
        self.assertEqual(meta[0], None)
        meta_exact = cp._sql_table_meta(con, "Visits", _use_table_list=False)
        self.assertEqual(meta_exact[:2], ("main", "Visits"))

        # Exact table spelling works cleanly
        self.assertEqual(cp.sql_table_problems(con, "Visits", self.core, "person of", "healthcare/returns"), [])
        self.assertEqual(cp.run_sql_table(con, "Visits", self.core, "person of", "healthcare/returns"), [("A",)])

        # A case-only TEMP table shadowing main.visits must be held unqualified, while schema='main' succeeds
        con2 = sqlite3.connect(":memory:")
        self.addCleanup(con2.close)
        con2.execute("CREATE TABLE visits(person)")
        con2.execute("INSERT INTO visits VALUES ('M')")
        con2.execute("CREATE TEMP TABLE Visits(person)")
        con2.execute("INSERT INTO temp.Visits VALUES ('T')")
        got_sh = cp.load_sql(con2, self.core, "person of", "healthcare/returns", "visits")
        self.assertIsInstance(got_sh, dl.Held)
        self.assertEqual(got_sh.kind, "cannot judge")
        probs_sh = cp.sql_table_problems(con2, "visits", self.core, "person of", "healthcare/returns")
        self.assertTrue(any("Visits" in p for p in probs_sh), probs_sh)
        self.assertEqual(
            cp.run_sql_table(con2, "visits", self.core, "person of", "healthcare/returns", schema="main"),
            [("M",)],
        )

        # SQLite identifier lookup folds ASCII A-Z only: temp."STRASSE" does NOT shadow main."straße"
        con3 = sqlite3.connect(":memory:")
        self.addCleanup(con3.close)
        con3.execute('CREATE TABLE main."stra\u00dfe"(person)')
        con3.execute('INSERT INTO main."stra\u00dfe" VALUES (\'ok\')')
        con3.execute('CREATE TEMP TABLE "STRASSE"(person)')
        self.assertEqual(
            cp._sql_table_meta(con3, "stra\u00dfe", _use_table_list=True)[:2],
            ("main", "stra\u00dfe"),
        )
        self.assertEqual(
            cp._sql_table_meta(con3, "stra\u00dfe", _use_table_list=False)[:2],
            ("main", "stra\u00dfe"),
        )
        self.assertEqual(
            cp._sql_table_case_mismatch(con3, "stra\u00dfe", _use_table_list=True),
            (None, None),
        )
        self.assertEqual(
            cp._sql_table_case_mismatch(con3, "stra\u00dfe", _use_table_list=False),
            (None, None),
        )
        self.assertEqual(
            cp.sql_table_problems(con3, "stra\u00dfe", self.core, "person of", "healthcare/returns"),
            [],
        )
        sql_s = cp.load_sql(con3, self.core, "person of", "healthcare/returns", "stra\u00dfe")
        self.assertIsInstance(sql_s, str, sql_s)
        self.assertEqual(con3.execute(sql_s).fetchall(), [("ok",)])
        self.assertEqual(
            cp.run_sql_table(con3, "stra\u00dfe", self.core, "person of", "healthcare/returns"),
            [("ok",)],
        )
        # Missing "straße" when only main."STRASSE" exists must report not found, not a case mismatch
        con4 = sqlite3.connect(":memory:")
        self.addCleanup(con4.close)
        con4.execute('CREATE TABLE "STRASSE"(person)')
        self.assertEqual(cp._sql_table_case_mismatch(con4, "stra\u00dfe", _use_table_list=True), (None, None))
        self.assertEqual(cp._sql_table_case_mismatch(con4, "stra\u00dfe", _use_table_list=False), (None, None))
        probs4 = cp.sql_table_problems(con4, "stra\u00dfe", self.core, "person of", "healthcare/returns")
        self.assertTrue(any("not found" in p for p in probs4), probs4)

    def test_all_17_library_programs_compile_to_sql(self):
        for prog in ALL_17_LIBRARY:
            sql = cp.to_sql(self.lib, prog, LIB_SCOPE, "scans")
            self.assertIsInstance(sql, str, prog)
            self.assertTrue(sql.strip(), prog)
        self.assertEqual(cp.sql_kind(self.lib, "has day field", LIB_SCOPE), "row")
        self.assertEqual(cp.sql_kind(self.lib, "missing day field", LIB_SCOPE), "row")
        self.assertEqual(cp.sql_kind(self.lib, "has due field", LIB_SCOPE), "row")
        self.assertEqual(cp.sql_kind(self.lib, "missing due field", LIB_SCOPE), "row")
        self.assertEqual(cp.sql_kind(self.lib, "loan status", LIB_SCOPE), "table")
        self.assertEqual(cp.sql_kind(self.lib, "circulation report", LIB_SCOPE), "groups")

    def test_field_presence_programs_exact_binary_schema_match(self):
        # Tables with exact columns, missing columns, and case-only mismatched columns
        for ddl, rows_in, exp_day, exp_due in (
            ("CREATE TABLE scans(loan, kind, day, due)", [("L1", "out", "2024-02-23", "2024-02-27")], 1, 1),
            ("CREATE TABLE scans(loan, kind)", [("L1", "out")], 0, 0),
            ("CREATE TABLE scans(loan, kind, Day, Due)", [("L1", "out", "2024-02-23", "2024-02-27")], 0, 0),
            ("CREATE TABLE scans(loan, kind, day)", [("L1", "out", "2024-02-23")], 1, 0),
        ):
            con = sqlite3.connect(":memory:")
            con.execute(ddl)
            placeholders = ", ".join("?" * len(rows_in[0]))
            con.executemany(f"INSERT INTO scans VALUES ({placeholders})", rows_in)
            for prog, exp in (
                ("has day field", exp_day),
                ("missing day field", 1 - exp_day),
                ("has due field", exp_due),
                ("missing due field", 1 - exp_due),
            ):
                got = cp.run_sql_table(con, "scans", self.lib, prog, LIB_SCOPE)
                self.assertEqual(got, [(exp,)], (ddl, prog, got))
            con.close()

    def test_loan_status_sql_parity_across_lifecycle_and_holds(self):
        py_loaded = cp.load_python(self.lib, "loan status", LIB_SCOPE)
        cases = [
            ("empty", []),
            ("closed", [
                {"loan": "L1", "copy": "X", "kind": "out", "day": "2024-02-20", "due": "2024-02-27"},
                {"loan": "L1", "copy": "X", "kind": "back", "day": "2024-02-25", "due": ""},
            ]),
            ("open", [
                {"loan": "L1", "copy": "X", "kind": "out", "day": "2024-02-20", "due": "2024-03-05"},
            ]),
            ("late", [
                {"loan": "L1", "copy": "X", "kind": "out", "day": "2024-02-20", "due": "2024-02-27"},
            ]),
            ("future", [
                {"loan": "L1", "copy": "X", "kind": "out", "day": "2024-03-02", "due": "2024-03-09"},
            ]),
            ("blank_day", [
                {"loan": "L1", "copy": "X", "kind": "out", "day": "", "due": "2024-02-27"},
            ]),
            ("null_day", [
                {"loan": "L1", "copy": "X", "kind": "out", "day": None, "due": "2024-02-27"},
            ]),
            ("blank_due", [
                {"loan": "L1", "copy": "X", "kind": "out", "day": "2024-02-20", "due": ""},
            ]),
            ("orphan_return", [
                {"loan": "L1", "copy": "X", "kind": "back", "day": "2024-02-25", "due": ""},
            ]),
            ("return_before_checkout", [
                {"loan": "L1", "copy": "X", "kind": "out", "day": "2024-02-25", "due": "2024-02-27"},
                {"loan": "L1", "copy": "X", "kind": "back", "day": "2024-02-20", "due": ""},
            ]),
            ("due_before_checkout", [
                {"loan": "L1", "copy": "X", "kind": "out", "day": "2024-02-25", "due": "2024-02-20"},
            ]),
            ("conflicting_checkout", [
                {"loan": "L1", "copy": "X", "kind": "out", "day": "2024-02-20", "due": "2024-02-27"},
                {"loan": "L1", "copy": "X", "kind": "out", "day": "2024-02-21", "due": "2024-02-27"},
            ]),
            ("conflicting_due", [
                {"loan": "L1", "copy": "X", "kind": "out", "day": "2024-02-20", "due": "2024-02-27"},
                {"loan": "L1", "copy": "X", "kind": "out", "day": "2024-02-20", "due": "2024-02-28"},
            ]),
        ]
        for label, rows in cases:
            py_interp = dl.run(self.lib, "loan status", LIB_SCOPE, {"rows": rows})
            self.assertEqual(py_interp, py_loaded(rows), label)
            con = sqlite3.connect(":memory:")
            con.execute("CREATE TABLE scans(loan ANY, copy ANY, kind ANY, day ANY, due ANY) STRICT")
            con.executemany(
                "INSERT INTO scans VALUES (?, ?, ?, ?, ?)",
                [(r["loan"], r["copy"], r["kind"], r["day"], r["due"]) for r in rows],
            )
            got = cp.run_sql_table(con, "scans", self.lib, "loan status", LIB_SCOPE)
            con.close()
            self.assertEqual(len(got), 1, label)
            self.assertEqual(_decode_sql_val(*got[0]), _encode_py_val(py_interp), (label, got, py_interp))

    def test_circulation_report_binary_grouping_864_cases_nocase_rtrim_and_encodings(self):
        # Isolate raw binary grouping on a fixture without the declared 'loan id' gate
        # (matches the numeric-fixture pattern; public circulation report clean/rejected tests follow).
        raw_lib = dl.Language(packs=["library-circulation"])
        raw_lib.context.pop((LIB_SCOPE, "loan id"), None)
        source = ("circulation report", LIB_SCOPE)
        target = ("raw report", LIB_SCOPE)
        raw_lib.programs[target] = dict(raw_lib.programs[source], program=target[0], gives="report")
        raw_lib.steps[target] = [dict(step, program=target[0], step=str(i))
                                 for i, step in enumerate(
                                     (s for s in raw_lib.steps[source] if s["name"] in ("groups", "report")), 1)]
        py_loaded = cp.load_python(raw_lib, "raw report", LIB_SCOPE)
        ns = {}
        exec(cp.to_python(raw_lib, "raw report", LIB_SCOPE), ns)
        py_standalone = ns["answer"]

        # 1. Full 144 ordered pairs x 2 event orders x 3 SQLite encodings = 864 cases under STRICT ANY COLLATE NOCASE
        checked = 0
        for enc in ("UTF-8", "UTF-16le", "UTF-16be"):
            con = sqlite3.connect(":memory:")
            con.execute(f"PRAGMA encoding = '{enc}'")
            con.execute(
                "CREATE TABLE scans(loan ANY COLLATE NOCASE, copy ANY, kind ANY, day ANY, due ANY) STRICT"
            )
            sql = cp.checked_sql(con, "scans", raw_lib, "raw report", LIB_SCOPE)
            for a, b in itertools.product(IDS_12, repeat=2):
                base_rows = [
                    {"loan": a, "copy": "X", "kind": "out", "day": "2024-02-23", "due": "2024-02-27"},
                    {"loan": a, "copy": "X", "kind": "back", "day": "2024-02-23", "due": ""},
                ]
                if a != b:
                    base_rows.append(
                        {"loan": b, "copy": "X", "kind": "out", "day": "2024-02-23", "due": "2024-02-27"}
                    )
                for order in (base_rows, list(reversed(base_rows))):
                    expected = dl.run(raw_lib, "raw report", LIB_SCOPE, {"rows": order})
                    self.assertEqual(expected, py_loaded(order))
                    self.assertEqual(expected, py_standalone(order))
                    con.execute("DELETE FROM scans")
                    con.executemany(
                        "INSERT INTO scans VALUES (?, ?, ?, ?, ?)",
                        [(r["loan"], r["copy"], r["kind"], r["day"], r["due"]) for r in order],
                    )
                    got = con.execute(sql).fetchall()
                    got_enc = _encode_sql_groups(got)
                    exp_enc = _encode_py_groups(expected)
                    if enc == "UTF-8":
                        self.assertEqual(
                            got_enc,
                            exp_enc,
                            f"enc={enc} pair=({a!r}, {b!r}) got={got!r} expected={expected!r}",
                        )
                    else:
                        # SQLite UTF-16 COLLATE BINARY groups identically (zero merges) while sorting by UTF-16 bytes.
                        self.assertEqual(len(got_enc), len(exp_enc), (enc, a, b, got, expected))
                        self.assertEqual(
                            dict(got_enc),
                            dict(exp_enc),
                            f"enc={enc} pair=({a!r}, {b!r}) got={got!r} expected={expected!r}",
                        )
                    checked += 1
            con.close()
        self.assertEqual(checked, 864)

        # 2. RTRIM collation + WITHOUT ROWID with order_col + empty table on raw grouping
        con2 = sqlite3.connect(":memory:")
        self.addCleanup(con2.close)
        con2.execute(
            "CREATE TABLE scans_rtrim("
            "ord INTEGER PRIMARY KEY, loan ANY COLLATE RTRIM, copy ANY, kind ANY, day ANY, due ANY"
            ") WITHOUT ROWID"
        )
        # Empty table -> empty result
        self.assertEqual(
            cp.run_sql_table(con2, "scans_rtrim", raw_lib, "raw report", LIB_SCOPE,
                             order_col="ord", require_raw=False),
            [],
        )
        # Trailing space ('A' vs 'A ') and embedded NUL ('A\0x' vs 'A\0y') stay separate in raw grouping under RTRIM
        rows = [
            (1, "A", "X", "out", "2024-02-23", "2024-02-27"),
            (2, "A", "X", "back", "2024-02-23", ""),
            (3, "A ", "X", "out", "2024-02-23", "2024-02-27"),
            (4, "A\x00x", "X", "out", "2024-02-23", "2024-02-27"),
            (5, "A\x00x", "X", "back", "2024-02-23", ""),
            (6, "A\x00y", "X", "out", "2024-02-23", "2024-02-27"),
        ]
        con2.executemany("INSERT INTO scans_rtrim VALUES (?, ?, ?, ?, ?, ?)", rows)
        got2 = cp.run_sql_table(
            con2, "scans_rtrim", raw_lib, "raw report", LIB_SCOPE,
            order_col="ord", require_raw=False,
        )
        py_rows = [
            {"loan": r[1], "copy": r[2], "kind": r[3], "day": r[4], "due": r[5]}
            for r in rows
        ]
        exp2 = dl.run(raw_lib, "raw report", LIB_SCOPE, {"rows": py_rows})
        self.assertEqual(_encode_sql_groups(got2), _encode_py_groups(exp2))
        self.assertEqual(len(got2), 4)

    def test_public_circulation_report_clean_and_rejected_keys_all_three_encodings(self):
        # Public circulation report (shipped loan id = 'as written') across UTF-8, UTF-16le, UTF-16be
        # and COLLATE NOCASE / COLLATE RTRIM: clean look-alikes stay distinct; padded/invisible/NUL hold.
        clean_ids = ["A", "a", "01", "1", "\u00e9", "e\u0301", "\U0001f600", "\uff21"]
        rejected_ids = ["A ", " A", "\ufeffA", "A\x00x", "A\x00y", "A\x00 ", "A\rB", "A\nB", "A\tB"]
        py_loaded = cp.load_python(self.lib, "circulation report", LIB_SCOPE)
        ns = {}
        exec(cp.to_python(self.lib, "circulation report", LIB_SCOPE), ns)
        py_standalone = ns["answer"]
        clean_rows = [
            {"loan": k, "copy": "X", "kind": "out", "day": "2024-02-23", "due": "2024-02-27"}
            for k in clean_ids
        ]
        exp_clean = dl.run(self.lib, "circulation report", LIB_SCOPE, {"rows": clean_rows})
        self.assertEqual(exp_clean, py_loaded(clean_rows))
        self.assertEqual(exp_clean, py_standalone(clean_rows))
        self.assertEqual(len(exp_clean), len(clean_ids))

        for enc in ("UTF-8", "UTF-16le", "UTF-16be"):
            for collation in ("NOCASE", "RTRIM"):
                con = sqlite3.connect(":memory:")
                con.execute(f"PRAGMA encoding = '{enc}'")
                con.execute(
                    f"CREATE TABLE scans(loan ANY COLLATE {collation}, copy ANY, kind ANY, day ANY, due ANY) STRICT"
                )
                sql = cp.checked_sql(con, "scans", self.lib, "circulation report", LIB_SCOPE)
                con.executemany(
                    "INSERT INTO scans VALUES (?, ?, ?, ?, ?)",
                    [(r["loan"], r["copy"], r["kind"], r["day"], r["due"]) for r in clean_rows],
                )
                got_clean = con.execute(sql).fetchall()
                self.assertEqual(len(got_clean), len(clean_ids), (enc, collation, got_clean))
                self.assertEqual(dict(_encode_sql_groups(got_clean)), dict(_encode_py_groups(exp_clean)))

                for bad in rejected_ids:
                    bad_rows = [
                        {"loan": "A", "copy": "X", "kind": "out", "day": "2024-02-23", "due": "2024-02-27"},
                        {"loan": bad, "copy": "X", "kind": "out", "day": "2024-02-23", "due": "2024-02-27"},
                    ]
                    exp_bad = dl.run(self.lib, "circulation report", LIB_SCOPE, {"rows": bad_rows})
                    self.assertIsInstance(exp_bad, dl.Held, (enc, collation, bad))
                    self.assertIn("invisible or padded characters in id", exp_bad.note)
                    self.assertEqual(py_loaded(bad_rows), exp_bad)
                    self.assertEqual(py_standalone(bad_rows), exp_bad)
                    con.execute("DELETE FROM scans")
                    con.executemany(
                        "INSERT INTO scans VALUES (?, ?, ?, ?, ?)",
                        [(r["loan"], r["copy"], r["kind"], r["day"], r["due"]) for r in bad_rows],
                    )
                    got_bad = con.execute(sql).fetchall()
                    self.assertEqual(got_bad, [(None, None, None, exp_bad.note)], (enc, collation, bad, got_bad))
                con.close()

    def test_group_each_pile_mixed_types_and_held_keys_order(self):
        # Verify mixed text '1' vs int 1 stay separate and held keys sort last in input order
        T = dl.Language(packs=["receipt-replay"])
        rows = [
            {"id": "1", "rev": 1, "units": 10},
            {"id": 1, "rev": 1, "units": 20},
            {"id": "A", "rev": 1, "units": 30},
            {"id": "a", "rev": 1, "units": 40},
        ]
        # receipt-replay's receipt report uses group + each pile
        sql_k = cp.sql_kind(T, "receipt report", "tables/replay")
        self.assertEqual(sql_k, "groups")
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE recs(id ANY COLLATE NOCASE, rev ANY, units ANY) STRICT")
        con.executemany("INSERT INTO recs VALUES (?, ?, ?)", [(r["id"], r["rev"], r["units"]) for r in rows])
        got = cp.run_sql_table(con, "recs", T, "receipt report", "tables/replay")
        keys = [r[0] for r in got]
        # Distinct keys for 1, '1', 'A', 'a' (4 groups, none merged)
        self.assertEqual(len(got), 4, got)
        self.assertEqual(set(keys), {1, "1", "A", "a"})

        # Held group keys (from whole number field on blank/text) sort after valid keys in first-seen input order
        H = dl.Language()
        sc = "tables"
        H.programs[("read k", sc)] = dict(program="read k", scope=sc, takes="row", gives="answer",
                                          says="read k of {1}", about="k", source="B35")
        H.steps[("read k", sc)] = [dict(program="read k", scope=sc, step="1", name="answer", word="whole number field", args='row|"k"')]
        H.programs[("pile count", sc)] = dict(program="pile count", scope=sc, takes="rows", gives="answer",
                                              says="pile count of {1}", about="c", source="B35")
        H.steps[("pile count", sc)] = [dict(program="pile count", scope=sc, step="1", name="answer", word="count", args="rows")]
        H.programs[("count by k", sc)] = dict(program="count by k", scope=sc, takes="rows", gives="answer",
                                              says="count by k of {1}", about="ck", source="B35")
        H.steps[("count by k", sc)] = [
            dict(program="count by k", scope=sc, step="1", name="g", word="group", args="rows|read k"),
            dict(program="count by k", scope=sc, step="2", name="answer", word="each pile", args="g|pile count"),
        ]
        # Non-alphabetical first-seen held reasons ('zzz' before 'aaa' before blank) must preserve input order
        h_rows = [{"k": "zzz"}, {"k": 2}, {"k": "aaa"}, {"k": None}, {"k": 1}, {"k": "zzz"}, {"k": 2}]
        exp_h = dl.run(H, "count by k", sc, {"rows": h_rows})
        con.execute("CREATE TABLE hrecs(k ANY COLLATE NOCASE) STRICT")
        con.executemany("INSERT INTO hrecs VALUES (?)", [(r["k"],) for r in h_rows])
        got_h = cp.run_sql_table(con, "hrecs", H, "count by k", sc)
        self.assertEqual(_encode_sql_groups(got_h), _encode_py_groups(exp_h))

        # Raw group keys: None vs "" vs 0 vs "0" stay 4 distinct groups
        H.programs[("raw k", sc)] = dict(program="raw k", scope=sc, takes="row", gives="answer",
                                         says="raw k of {1}", about="rk", source="B35")
        H.steps[("raw k", sc)] = [dict(program="raw k", scope=sc, step="1", name="answer", word="field", args='row|"k"')]
        H.programs[("count raw k", sc)] = dict(program="count raw k", scope=sc, takes="rows", gives="answer",
                                               says="count raw k of {1}", about="crk", source="B35")
        H.steps[("count raw k", sc)] = [
            dict(program="count raw k", scope=sc, step="1", name="g", word="group", args="rows|raw k"),
            dict(program="count raw k", scope=sc, step="2", name="answer", word="each pile", args="g|pile count"),
        ]
        con.execute("CREATE TABLE rawk(k ANY COLLATE RTRIM) STRICT")
        con.executemany("INSERT INTO rawk VALUES (?)", [(None,), ("",), (" ",), (0,), ("0",), ("0",)])
        got_rk = cp.run_sql_table(con, "rawk", H, "count raw k", sc)
        self.assertEqual(len(got_rk), 5, got_rk)
        self.assertEqual({(type(r[0]), r[0]): r[2] for r in got_rk}, {
            (type(None), None): 1,
            (str, ""): 1,
            (str, " "): 1,
            (int, 0): 1,
            (str, "0"): 2,
        })

        # Single-quote in table name works with pragma_table_xinfo for has day field
        con.execute("""CREATE TABLE "no'day"(loan, kind, day, due)""")
        con.execute("""INSERT INTO "no'day" VALUES ('L1', 'out', '2024-02-23', '2024-02-27')""")
        self.assertEqual(cp.run_sql_table(con, "no'day", self.lib, "has day field", LIB_SCOPE), [(1,)])

    def test_report_guard_precedes_groups_even_with_reversed_scan(self):
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE TABLE scans(seq INTEGER PRIMARY KEY, loan ANY, kind ANY, day ANY, due ANY) STRICT")
        sql = cp.checked_sql(con, "scans", self.lib, "circulation report", LIB_SCOPE, order_col="seq")
        for reverse in (0, 1):
            con.execute("PRAGMA reverse_unordered_selects=%d" % reverse)
            con.execute("DELETE FROM scans")
            self.assertEqual(con.execute(sql).fetchall(), [])
            con.executemany("INSERT INTO scans VALUES (?, ?, 'out', '2024-02-23', ?)",
                            [(2, "B", "2024-02-27"), (1, "A", "")])
            local = con.execute(sql).fetchall()
            self.assertEqual(len(local), 2)
            self.assertEqual(local[0][:3], ("A", None, None))
            self.assertTrue(local[0][3])
            self.assertEqual(local[1], ("B", None, "late", None))
            for bad in (1, 1.0, 9007199254740993, "", None, " ", "\u2003", b"A"):
                con.execute("DELETE FROM scans WHERE seq > 2")
                con.executemany("INSERT INTO scans VALUES (?, ?, 'out', '2024-02-23', '2024-02-27')",
                                [(4, 23), (3, bad)])
                rows = [dict(loan=loan, kind="out", day="2024-02-23", due="2024-02-27")
                        for loan in ("A", "B", bad, 23)]
                expected = dl.run(self.lib, "circulation report", LIB_SCOPE, {"rows": rows})
                self.assertIsInstance(expected, dl.Held)
                # SQLite spells the offending blob as a hex literal.
                note = expected.note.replace("b'A'", "X'41'")
                self.assertEqual(con.execute(sql).fetchall(), [(None, None, None, note)])

    def test_numeric_group_and_join_parity_int_real_and_float_boundary(self):
        # Exercise the same group/join with numeric keys on a separate
        # fixture. The public circulation report requires text loan IDs.
        numeric = dl.Language(packs=["library-circulation"])
        source = ("circulation report", LIB_SCOPE)
        target = ("numeric report", LIB_SCOPE)
        numeric.programs[target] = dict(numeric.programs[source], program=target[0], gives="report")
        numeric.steps[target] = [dict(step, program=target[0], step=str(i))
                                 for i, step in enumerate(
                                     (s for s in numeric.steps[source] if s["name"] in ("groups", "report")), 1)]
        py_loaded = cp.load_python(numeric, "numeric report", LIB_SCOPE)
        cases = [
            # Equal values of different storage classes stay distinct.
            (
                "int_then_real",
                [
                    {"loan": 1, "kind": "out", "day": "2024-02-20", "due": "2024-02-27"},
                    {"loan": 1.0, "kind": "back", "day": "2024-02-21", "due": ""},
                ],
                [(int, 1), (float, 1.0)],
            ),
            # Ties retain the input order.
            (
                "real_then_int",
                [
                    {"loan": 1.0, "kind": "out", "day": "2024-02-20", "due": "2024-02-27"},
                    {"loan": 1, "kind": "back", "day": "2024-02-21", "due": ""},
                ],
                [(float, 1.0), (int, 1)],
            ),
            # Both storage classes survive at 2**53, while 2**53+1 stays distinct (never coerced through float)
            (
                "float_precision_boundary_2p53",
                [
                    {"loan": 9007199254740992, "kind": "out", "day": "2024-02-20", "due": "2024-02-27"},
                    {"loan": 9007199254740992.0, "kind": "back", "day": "2024-02-21", "due": ""},
                    {"loan": 9007199254740993, "kind": "out", "day": "2024-02-20", "due": "2024-02-27"},
                ],
                [(int, 9007199254740992), (float, 9007199254740992.0), (int, 9007199254740993)],
            ),
            # Reversed storage classes at 2**53 + distinct 2**53+1 + 2**53+2 float/int pair
            (
                "float_precision_boundary_reversed",
                [
                    {"loan": 9007199254740992.0, "kind": "out", "day": "2024-02-20", "due": "2024-02-27"},
                    {"loan": 9007199254740992, "kind": "back", "day": "2024-02-21", "due": ""},
                    {"loan": 9007199254740993, "kind": "out", "day": "2024-02-20", "due": "2024-02-27"},
                    {"loan": 9007199254740994.0, "kind": "back", "day": "2024-02-21", "due": ""},
                ],
                [(float, 9007199254740992.0), (int, 9007199254740992), (int, 9007199254740993), (float, 9007199254740994.0)],
            ),
            # Max int64 stays distinct from float(2**63 - 1) == 2**63
            (
                "max_int64_vs_float",
                [
                    {"loan": 9223372036854775807, "kind": "out", "day": "2024-02-20", "due": "2024-02-27"},
                    {"loan": float(9223372036854775807), "kind": "back", "day": "2024-02-21", "due": ""},
                ],
                [(int, 9223372036854775807), (float, float(9223372036854775807))],
            ),
        ]
        for label, rows, expected_keys in cases:
            py_interp = dl.run(numeric, "numeric report", LIB_SCOPE, {"rows": rows})
            py_comp = py_loaded(rows)
            self.assertEqual(py_interp, py_comp, label)
            con = sqlite3.connect(":memory:")
            con.execute("CREATE TABLE scans(loan ANY, kind ANY, day ANY, due ANY) STRICT")
            con.executemany(
                "INSERT INTO scans VALUES (?, ?, ?, ?)",
                [(r["loan"], r["kind"], r["day"], r["due"]) for r in rows],
            )
            got = cp.run_sql_table(con, "scans", numeric, "numeric report", LIB_SCOPE)
            con.close()
            self.assertEqual(_encode_sql_groups(got), _encode_py_groups(py_interp), (label, got, py_interp))
            self.assertEqual([(type(r[0]), r[0]) for r in got], expected_keys, (label, got))

        # Numeric 1 and 1.0 still stay distinct from text '1' in SQLite
        con_mix = sqlite3.connect(":memory:")
        self.addCleanup(con_mix.close)
        con_mix.execute("CREATE TABLE scans(loan ANY, kind ANY, day ANY, due ANY) STRICT")
        con_mix.executemany(
            "INSERT INTO scans VALUES (?, ?, ?, ?)",
            [
                (1, "out", "2024-02-20", "2024-02-27"),
                (1.0, "back", "2024-02-21", ""),
                ("1", "out", "2024-02-20", "2024-02-27"),
            ],
        )
        got_mix = cp.run_sql_table(con_mix, "scans", numeric, "numeric report", LIB_SCOPE)
        self.assertEqual(len(got_mix), 3, got_mix)
        self.assertEqual([(type(r[0]), r[0], r[2], r[3]) for r in got_mix], [
            (int, 1, "late", None),
            (float, 1.0, None, "return without checkout"),
            (str, "1", "late", None),
        ])


if __name__ == "__main__":
    unittest.main()
