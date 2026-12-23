# SPDX-License-Identifier: Apache-2.0
"""Two connections, one deterministic scheduling point just before Q9."""
import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import derpybase_mini as k
import semantic_demo as demo
import semantic_layer as sl


class PlanSnapshot(unittest.TestCase):
    request = dict(measures=["paid_amount"], filters={"service_year": "2025"})

    @classmethod
    def setUpClass(cls):
        cls.source, _ = demo.build()
        cls.addClassCleanup(cls.source.close)

    def setUp(self):
        directory = tempfile.TemporaryDirectory(dir=".")
        self.addCleanup(directory.cleanup)
        path = directory.name + "/store.db"
        self.db = k.connect(path)
        self.addCleanup(self.db.close)
        self.source.backup(self.db)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.writer = k.connect(path)
        self.addCleanup(self.writer.close)
        for conn in (self.db, self.writer):
            conn.execute("PRAGMA busy_timeout=0")

    def admit(self):
        sl.admit_rows(self.writer, "change", [
            ("hwclm:C_NEW", field, value) for field, value in [
                ("claim_form", "professional"), ("paid_delta", "100"),
                ("member_key", "member:P008"), ("service_from", "2025-02-01")]],
            "2026-01-01T00:00:00Z", origin="observed")

    def ask(self, record=True):
        result = sl.plan(self.db, self.request, record=record)
        self.assertEqual(result["status"], "answered")
        if record:
            step = self.writer.execute("SELECT * FROM receipts WHERE run_id=? ORDER BY 3 DESC LIMIT 1",
                                       (result["receipt"],)).fetchone()
            self.assertEqual(json.loads(step[-1].split("; ", 1)[1]), result["versions"])
        self.assertFalse(self.db.in_transaction)
        return result["rows"][0]["paid_amount"], result["versions"]["data_revision"]

    def interleave(self, record):
        before = self.ask(record)
        versions = sl._versions

        def schedule(*args):
            if record:
                with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                    self.writer.execute("BEGIN IMMEDIATE")
            else:
                self.admit()
            return versions(*args)

        with patch.object(sl, "_versions", side_effect=schedule) as hook:
            self.assertEqual(self.ask(record), before)
            hook.assert_called_once()
        if record:
            self.admit()
        after = self.ask(record)
        self.assertAlmostEqual(float(after[0]) - float(before[0]), 100)
        self.assertGreater(after[1], before[1])

    def test_receipt_and_answer(self):
        self.interleave(True)

    def test_read_only_during_commit(self):
        self.db.execute("PRAGMA query_only=ON")
        self.interleave(False)

    def test_busy_and_retry(self):
        self.writer.execute("BEGIN IMMEDIATE")
        with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
            sl.plan(self.db, self.request)
        self.assertFalse(self.db.in_transaction)
        self.writer.rollback()
        self.ask()

    def count(self):
        return self.db.execute("SELECT count(*) FROM receipts").fetchone()[0]

    def test_stale_caller_snapshot_requires_caller_retry(self):
        old = self.ask()
        self.db.execute("BEGIN")
        before = self.count()  # pin the caller's WAL snapshot
        self.admit()
        with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
            sl.plan(self.db, self.request)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.count(), before)
        self.db.rollback()
        new = self.ask()
        self.assertAlmostEqual(float(new[0]) - float(old[0]), 100)
        self.assertGreater(new[1], old[1])

    def test_caller_owns_nested_receipts(self):
        before = self.count()
        self.db.execute("BEGIN")
        result = sl.plan(self.db, dict(self.request, nested={"grain": ["bill_kind"], "aggregation": "avg"}))
        self.assertEqual(result["status"], "answered")
        self.assertGreater(self.count(), before)
        self.assertTrue(self.db.in_transaction)
        self.db.rollback()
        self.assertEqual(self.count(), before)

    def test_usage_failure_removes_only_this_plans_receipts(self):
        self.db.execute("BEGIN")
        sl.plan(self.db, self.request)
        before = self.count()
        self.db.execute("CREATE TEMP TRIGGER fail_usage BEFORE INSERT ON sem_usage "
                        "BEGIN SELECT RAISE(ABORT, 'usage failure'); END")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "usage failure"):
            sl.plan(self.db, self.request)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.count(), before)


if __name__ == "__main__":
    unittest.main()
