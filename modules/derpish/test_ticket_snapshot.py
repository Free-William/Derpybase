import sqlite3
import unittest
from unittest.mock import patch

import ticket_snapshot as example


class Snapshot(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE shows(pos, show_id, size, booked, cancelled)")
        self.db.executemany("INSERT INTO shows VALUES(?,?,?,?,?)",
                            [(30, "C", 5, 4, 0), (10, "A", 5, 1, 0), (20, "B", 5, 6, 0)])
        self.db.commit()

    def test_replace_between_reads(self):
        run = example.compiler.run_sql_table

        def replace(*args, **kwargs):
            self.db.execute("UPDATE shows SET pos=40, show_id='D' WHERE pos=10")
            self.db.commit()
            return run(*args, **kwargs)

        with patch.object(example.compiler, "run_sql_table", replace):
            self.assertEqual(example.balances(self.db),
                             [("A", 4, None), ("B", None, "bad seat counts"), ("C", 1, None)])
        self.assertEqual([r[0] for r in example.balances(self.db)], ["B", "C", "D"])

    def test_order(self):
        for pos in (None, 10, 1.5):
            self.db.execute("UPDATE shows SET pos=? WHERE show_id='C'", (pos,))
            self.db.commit()
            with self.assertRaises(example.compiler.SQLTableError):
                example.balances(self.db)

    def test_pending_write(self):
        self.db.execute("DELETE FROM shows")
        with self.assertRaises(ValueError):
            example.balances(self.db)
        self.assertTrue(self.db.in_transaction)
        self.db.commit()
        self.assertEqual(example.balances(self.db), [])
