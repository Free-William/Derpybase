"""SQLite must never approve a box using storage-class order."""
import sqlite3
import unittest

import compile as cp
import derpish as dl


class PantryDays(unittest.TestCase):
    def setUp(self):
        self.lang = dl.Language(packs=["food-safety"])
        self.scope = "business/food pantry/food safety"
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute('create table boxes(warmth, "days left")')

    def check_box(self, warmth, days):
        self.db.execute("delete from boxes")
        self.db.execute("insert into boxes values (?,?)", (warmth, days))
        return cp.run_sql_table(self.db, "boxes", self.lang, "safe to give", self.scope)[0]

    def test_types(self):
        for warmth in (4, 5):
            for days, expected_note in (
                ("1", "not a number: 1"),
                ("", "not a number: "),
                ("bad", "not a number: bad"),
                (b"2", "not a number: 0x32"),
            ):
                with self.subTest(warmth=warmth, days=days):
                    got = dl.run(self.lang, "safe to give", self.scope,
                                 {"box": {"warmth": warmth, "days left": days}})
                    self.assertIsInstance(got, dl.Held)
                    self.assertEqual(got.kind, "cannot judge")
                    self.assertEqual(got.note, expected_note)
                    value, reason = self.check_box(warmth, days)
                    self.assertIsNone(value)
                    self.assertIn("days left", reason)
            self.assertEqual(self.check_box(warmth, None), (None, "days left is blank"))
            for days in (1, 1.5, 2, 2.5):
                self.assertEqual(self.check_box(warmth, days), (days >= 2, None))
        self.assertEqual(self.check_box(6, "bad"), (False, None))
        self.assertEqual(self.check_box("4", 3), (None, "warmth '4' is not a number"))

    def test_missing(self):
        for box in ({"warmth": 4}, {"days left": 3}, {}):
            self.assertEqual(dl.run(self.lang, "check box", self.scope, {"box": box})["status"], "review")
        self.db.execute("create table incomplete(warmth)")
        self.db.execute("insert into incomplete values (4)")
        import json
        value, reason = cp.run_sql_table(self.db, "incomplete", self.lang, "check box", self.scope)[0]
        self.assertIsNone(reason)
        self.assertEqual(json.loads(value), {"box": {"warmth": 4}, "missing field": "days left", "status": "review"})
