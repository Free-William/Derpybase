"""identity-canonical-or-held: an ID is made canonical by a rule declared on its field, or it is Held.

It never splits silently. rows/identity.csv holds the one rule row. This check sweeps padded and
invisible variants of one loan ID through circulation report on the interpreter, loaded Python,
standalone Python and SQLite. The library-circulation pack ships with `loan id = as written`, so
every padded or invisible variant holds with the rule's reason. Switching `loan id` to `trim`
canonicalises edge whitespace while still holding listed marks and controls (including NUL and inner
CR/LF/tab). Clean IDs that only look alike (inner space, case, fullwidth, decomposed accent,
emoji) stay separate keys with no hold under both modes.
"""
import csv
from pathlib import Path
import sqlite3
import unicodedata
import unittest

import compile as cp
import derpish as dl

HERE = Path(__file__).resolve().parent
KEY = "circulation report", "business/library circulation"
CLEAN = ["A", "a", "\uff21", "A B", "\u00e9", "e\u0301", "\U0001f600"]
PADDED = [
    " A", "A ", "A\t", "A\n", "\u00a0A", "A\u3000",
]
EXTRA = [
    "A\u3164", "A\u115f", "A\u1160", "A\uffa0", "A\u2800", "A\u034f",
    "A\ufe0f", "A\u180b", "A\U000e0100", "A\u2028B", "A\u2029B",
]
INVISIBLE = EXTRA + [
    "\u200bA", "A\u200b", "A\u200bB", "\ufeffA", "A\u2060",
    "A\u200d", "A\u200c", "A\u00ad",
    "A\tB", "A\rB", "A\nB", "A\x00suffix", "A\x00 ",
]
DIRTY = PADDED + INVISIBLE


def scans(*ids):
    rows = []
    for x in ids:
        rows.append(dict(loan=x, copy="X", kind="out", day="2024-02-23", due="2024-02-27"))
    return rows


def unclear(x):
    return x != x.strip() or any(
        unicodedata.category(c) in ("Cf", "Cc", "Zl", "Zp")
        or c in "\u3164\u115f\u1160\uffa0\u2800\u034f\ufe0f\u180b\U000e0100" for c in x)


def _make_engines(lang):
    ns = {}
    exec(cp.to_python(lang, *KEY), ns)
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE scans(loan ANY, copy ANY, kind ANY, day ANY, due ANY) STRICT")
    sql = cp.checked_sql(con, "scans", lang, *KEY)

    def run_sql(rows):
        con.execute("DELETE FROM scans")
        con.executemany(
            "INSERT INTO scans VALUES (?, ?, ?, ?, ?)",
            [(r["loan"], r["copy"], r["kind"], r["day"], r["due"]) for r in rows],
        )
        got = con.execute(sql).fetchall()
        held = [r[3] for r in got if r[3] is not None]
        if len(got) == 1 and got[0][:3] == (None, None, None) and held:
            return dl.Held(held[0])
        return {r[0]: r[2] for r in got}

    return con, (
        ("run", lambda rows: dl.run(lang, *KEY, {"rows": rows})),
        ("loaded", cp.load_python(lang, *KEY)),
        ("standalone", ns["answer"]),
        ("sqlite", run_sql),
    )


class IdentityCanonicalOrHeld(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (HERE / "rows" / "identity.csv").open(encoding="utf-8", newline="") as f:
            cls.rule, = csv.DictReader(f)
        cls.lang = dl.Language(packs=["library-circulation"])
        cls._con, cls.engines = _make_engines(cls.lang)
        cls.trim_lang = dl.Language(packs=["library-circulation"])
        cls.trim_lang.context[(KEY[1], "loan id")] = dict(
            cls.trim_lang.context[(KEY[1], "loan id")], value="trim"
        )
        cls._trim_con, cls.trim_engines = _make_engines(cls.trim_lang)

    @classmethod
    def tearDownClass(cls):
        cls._con.close()
        cls._trim_con.close()

    def test_one_rule_row(self):
        self.assertEqual(self.rule["rule"], "identity-canonical-or-held")
        self.assertEqual(self.rule["otherwise"], "Held")
        self.assertEqual(self.rule["reason"], "invisible or padded characters in id")
        self.assertEqual(self.lang.ctx("loan id", KEY[1])["value"], "as written")

    def test_sweep_matches_the_rule_marks(self):
        self.assertTrue(all(unclear(x) for x in DIRTY))
        self.assertFalse(any(unclear(x) for x in CLEAN))

    def test_range_boundaries_match_in_python_and_sql(self):
        pattern = "*[" + cp._SQL_ID_BAD_NO_NUL + "]*"
        for lo, hi in dl._ID_RANGES:
            for n in (ord(lo) - 1, ord(lo), ord(hi), ord(hi) + 1):
                c = chr(n)
                expected = lo <= c <= hi or unicodedata.category(c) in ("Cf", "Cc", "Zl", "Zp")
                with self.subTest(code=hex(n)):
                    self.assertEqual(isinstance(dl.id_gate("A" + c + "B", "as written"), dl.Held), expected)
                    self.assertEqual(self._con.execute("SELECT ? GLOB ?", (c, pattern)).fetchone()[0], expected)

    def test_clean_lookalikes_stay_separate_without_a_hold(self):
        for mode, engines in (("as written", self.engines), ("trim", self.trim_engines)):
            for a in CLEAN:
                for b in CLEAN:
                    if a == b:
                        continue
                    for name, run in engines:
                        with self.subTest(mode=mode, a=a, b=b, engine=name):
                            got = run(scans(a, b))
                            self.assertNotIsInstance(got, dl.Held)
                            self.assertEqual(set(got), {a, b})

    def test_padded_or_invisible_id_holds_on_every_path(self):
        for dirty in DIRTY:
            for rows in (scans("A", dirty), scans(dirty, "A"), scans(dirty)):
                for name, run in self.engines:
                    with self.subTest(dirty=ascii(dirty), order=[ascii(r["loan"]) for r in rows], engine=name):
                        got = run(rows)
                        self.assertTrue(hasattr(got, "note"), "split silently: %r" % (got,))
                        self.assertIn(self.rule["reason"], got.note)

    def test_trim_canonicalises_edges_and_still_holds_invisible_or_controls(self):
        # Codex's case: an out for 'A' and a back for padded 'A'.
        # Under 'trim', one closed loan 'A'; under 'as written', the report holds.
        for padded in PADDED:
            rows = [
                dict(loan="A", copy="X", kind="out", day="2024-02-23", due="2024-02-27"),
                dict(loan=padded, copy="X", kind="back", day="2024-02-23", due=""),
            ]
            for order in (rows, list(reversed(rows))):
                for name, run in self.trim_engines:
                    with self.subTest(mode="trim", padded=ascii(padded), engine=name):
                        self.assertEqual(run(order), {"A": "closed"})
                for name, run in self.engines:
                    with self.subTest(mode="as written", padded=ascii(padded), engine=name):
                        got = run(order)
                        self.assertTrue(hasattr(got, "note"), "split silently: %r" % (got,))
                        self.assertIn(self.rule["reason"], got.note)

        # Invisible (Cf) and control (Cc, including NUL and inner tab/CR/LF) still hold under 'trim'.
        for bad in INVISIBLE:
            for rows in (scans("A", bad), scans(bad, "A"), scans(bad)):
                for name, run in self.trim_engines:
                    with self.subTest(mode="trim", bad=ascii(bad), engine=name):
                        got = run(rows)
                        self.assertTrue(hasattr(got, "note"), "split silently under trim: %r" % (got,))
                        self.assertIn(self.rule["reason"], got.note)

    def test_rtrim_text_column_all_three_encodings_as_written_and_trim(self):
        # Codex on beast's RTRIM fixture across UTF-8, UTF-16le, and UTF-16be:
        # both STRICT ANY COLLATE RTRIM (checked_sql default) and TEXT COLLATE RTRIM
        # (require_raw=False) with 'A ' must hold under 'as written' and collapse to
        # one closed loan 'A' under 'trim' (never bypassed by RTRIM collation).
        rows = [
            dict(loan="A", copy="X", kind="out", day="2024-02-23", due="2024-02-27"),
            dict(loan="A ", copy="X", kind="back", day="2024-02-23", due=""),
        ]
        ddls = (
            ("strict_any_rtrim", "CREATE TABLE scans(loan ANY COLLATE RTRIM, copy ANY, kind ANY, day ANY, due ANY) STRICT", True),
            ("text_rtrim", "CREATE TABLE scans(loan TEXT COLLATE RTRIM, copy TEXT, kind TEXT, day TEXT, due TEXT)", False),
        )
        for enc in ("UTF-8", "UTF-16le", "UTF-16be"):
            for label, ddl, require_raw in ddls:
                con = sqlite3.connect(":memory:")
                try:
                    con.execute(f"PRAGMA encoding = '{enc}'")
                    con.execute(ddl)
                    sql_aw = cp.checked_sql(con, "scans", self.lang, *KEY, require_raw=require_raw)
                    sql_tr = cp.checked_sql(con, "scans", self.trim_lang, *KEY, require_raw=require_raw)
                    for sql_gen in (sql_aw, sql_tr):
                        self.assertIn("COLLATE BINARY) <> trim(", sql_gen)
                        self.assertNotIn("AS BLOB", sql_gen)
                    for mode in ("as written", "trim"):
                        expr_val, _, _, _, _ = cp._sql_col_expr(("@id column", mode), "loan", "coalesce(loan, '')")
                        self.assertIn("COLLATE BINARY) <> trim(", expr_val)
                        self.assertNotIn("AS BLOB", expr_val)
                    for order in (rows, list(reversed(rows))):
                        con.execute("DELETE FROM scans")
                        con.executemany(
                            "INSERT INTO scans VALUES (?, ?, ?, ?, ?)",
                            [(r["loan"], r["copy"], r["kind"], r["day"], r["due"]) for r in order],
                        )
                        with self.subTest(enc=enc, ddl=label, mode="as written", first=ascii(order[0]["loan"])):
                            got_aw = con.execute(sql_aw).fetchall()
                            self.assertEqual(len(got_aw), 1, got_aw)
                            self.assertEqual(got_aw[0][:3], (None, None, None), got_aw)
                            self.assertIn(self.rule["reason"], got_aw[0][3] or "")
                        with self.subTest(enc=enc, ddl=label, mode="trim", first=ascii(order[0]["loan"])):
                            got_tr = con.execute(sql_tr).fetchall()
                            self.assertEqual(got_tr, [("A", None, "closed", None)], got_tr)
                finally:
                    con.close()


if __name__ == "__main__":
    unittest.main()
