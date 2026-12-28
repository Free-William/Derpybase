"""Checked rate order keeps exact integer comparisons on SQLite."""
from fractions import Fraction
from pathlib import Path
import random
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compile as compiler
import derpish


class RateOverflow(unittest.TestCase):
    def test_checked_batch(self):
        lang = derpish.Language(packs=["bi"])
        scope = "business/reporting"
        checked = compiler.to_sql(lang, "checked rate order", scope, "pairs")
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE pairs(first_count, first_total, next_count, next_total)")
        m = 2**63 - 1
        a, b = 1, 1
        while a + b <= m:
            a, b = b, a + b
        cases = [(0, m, m, m), (1, 4000000000, 3000000000, 3000000001),
                 (1, m, 1, m), (a, b, b-a, a), (m-2, m, m-3, m-1),
                 (m//2, m, m//2+1, m), (0, 2, 1, 3)]
        rng = random.Random(17)
        for _ in range(1000):
            b, d = rng.randint(1, m), rng.randint(1, m)
            cases.append((rng.randint(0, b), b, rng.randint(0, d), d))
        cases += [(c, d, a, b) for a, b, c, d in cases]
        bad = [(0, 0, 1, m), (-1, m, 0, m), (m, m-1, 0, m), (None, m, 0, m)]
        db.executemany("INSERT INTO pairs VALUES (?,?,?,?)", cases + bad)
        rows = db.execute(checked).fetchall()
        self.assertEqual(len(rows), len(cases) + len(bad))
        for values, result in zip(cases, rows):
            a, b, c, d = values
            self.assertEqual(result, (Fraction(a, b) >= Fraction(c, d), None), values)
        self.assertEqual(
            rows[len(cases):],
            [(None, "bad count or total")] * 3
            + [(None, "nothing on one side of at least; nothing on one side of smaller of")],
        )
        # A REAL in a product must never enter integer division in the retry.
        db.execute("DELETE FROM pairs")
        db.execute("INSERT INTO pairs VALUES (1.0, ?, 0, ?)", (m, m))
        self.assertEqual(db.execute(checked).fetchone(), (None, "times outside 64-bit integer range"))
        db.execute("DELETE FROM pairs")
        db.execute("INSERT INTO pairs VALUES (0, ?, ?, ?)", (m, m, m))
        raw = compiler.to_sql(lang, "rate at least as high", scope, "pairs")
        self.assertIsNone(db.execute(raw).fetchone()[0])

    def test_table_predicates(self):
        lang = derpish.Language(packs=["bi"])
        scope = "business/reporting"
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE pairs(first_count, first_total, next_count, next_total)")
        m = 2**63 - 1
        yes, tie, no = (1, m, 0, m), (0, m, 0, m), (0, m, 1, m)
        bad = (0, 0, 1, m)
        for word, rows, expected in [
            ("count where", [tie, yes], [(2, None)]),
            ("count where", [no, yes, bad], [(1, None)]),
            ("any where", [tie, yes], [(1, None)]),
            ("every where", [yes, tie], [(1, None)]),
            ("every where", [yes, bad], [(None, "bad count or total")]),
            ("each", [no, yes, tie, bad], [(0, None), (1, None), (1, None),
                                         (None, "bad count or total")]),
            ("each", [(1.0, m, 0, m)], [(None, "times outside 64-bit integer range")]),
        ]:
            with self.subTest(word=word, rows=rows):
                name = "probe " + word
                lang.programs[name, scope] = dict(program=name, scope=scope, takes="rows",
                                                   gives="answer")
                lang.steps[name, scope] = [dict(program=name, scope=scope, step="1",
                                                name="answer", word=word,
                                                args="rows|checked rate order")]
                db.execute("DELETE FROM pairs")
                db.executemany("INSERT INTO pairs VALUES (?,?,?,?)", rows)
                sql = compiler.to_sql(lang, name, scope, "pairs")
                self.assertEqual(db.execute(sql).fetchall(), expected)

    def test_grouped_rates(self):
        lang = derpish.Language(packs=["bi"])
        scope = "business/reporting"

        def add(name, takes, *steps):
            lang.programs[name, scope] = dict(program=name, scope=scope, takes=takes,
                                              gives="answer")
            lang.steps[name, scope] = [
                dict(program=name, scope=scope, step=str(i), name=result, word=word, args=args)
                for i, (result, word, args) in enumerate(steps, 1)]

        add("read batch", "row", ("answer", "whole number field", 'row|"batch"'))
        add("count rates", "rows", ("answer", "count where", "rows|checked rate order"))
        add("batch rates", "rows", ("groups", "group", "rows|read batch"),
            ("answer", "each pile", "groups|count rates"))
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE pairs(batch, first_count, first_total, next_count, next_total)")
        m = 2**63 - 1
        db.executemany("INSERT INTO pairs VALUES (?,?,?,?,?)",
                       [(2, 0, m, 1, m), (1, 0, m, 0, m), (2, 1, m, 0, m), (1, 1, m, 0, m)])
        sql = compiler.to_sql(lang, "batch rates", scope, "pairs")
        self.assertEqual(db.execute(sql).fetchall(), [(1, None, 2, None), (2, None, 1, None)])


if __name__ == "__main__":
    unittest.main()
