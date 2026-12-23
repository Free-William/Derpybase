# SPDX-License-Identifier: Apache-2.0
"""C78: schedule a real second writer between aggregation and version lookup."""
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch

import derpybase_mini as k
import semantic_demo as demo
import semantic_layer as sl


class SnapshotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, _ = demo.build()
        cls.addClassCleanup(cls.source.close)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=".")
        self.addCleanup(tmp.cleanup)
        self.path = tmp.name + "/store.db"
        self.c = k.connect(self.path)
        self.addCleanup(self.c.close)
        self.source.backup(self.c)
        self.c.execute("PRAGMA journal_mode=WAL")
        self.w = k.connect(self.path)
        self.addCleanup(self.w.close)
        for conn in (self.c, self.w):
            conn.execute("PRAGMA busy_timeout=0")
        self.req = dict(measures=["paid_amount"], filters={"service_year": "2025"})

    def admit(self):
        attrs = dict(claim_form="professional", paid_delta="100",
                     member_key="member:P008", service_from="2025-02-01")
        sl.admit_rows(self.w, "change", [("hwclm:C_NEW", a, v) for a, v in attrs.items()],
                      "2026-01-01T00:00:00Z", origin="observed")

    def ask(self, conn, record=True):
        r = sl.plan(conn, self.req, record)
        self.assertEqual(r["status"], "answered")
        if record:
            detail, = conn.execute("SELECT detail FROM receipts WHERE run_id=? AND name='Q9 receipt'",
                                   (r["receipt"],)).fetchone()
            self.assertEqual(json.loads(detail.split("; ", 1)[1]), r["versions"])
        return r["rows"][0]["paid_amount"], r["versions"]["data_revision"]

    def race(self, conn, record):
        before = self.ask(conn, record)
        versions = sl._versions

        def interleave(*args):
            if record:
                with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                    self.w.execute("BEGIN IMMEDIATE")
            else:
                self.admit()  # a WAL reader must let this commit
            return versions(*args)

        with patch.object(sl, "_versions", side_effect=interleave) as hook:
            self.assertEqual(self.ask(conn, record), before)
            hook.assert_called_once()
        self.assertFalse(conn.in_transaction)
        if record:
            self.admit()
        after = self.ask(conn, record)
        self.assertAlmostEqual(after[0] - before[0], 100)
        self.assertGreater(after[1], before[1])

    def test_auto(self):
        self.race(self.c, True)

    def test_tall(self):
        self.req["force_surface"] = "surface:tall"
        self.race(self.c, True)

    def test_read_only(self):
        with closing(sqlite3.connect("file:" + self.path + "?mode=ro", uri=True)) as reader:
            self.race(reader, False)

    def test_stale_caller_snapshot_requires_caller_retry(self):
        self.c.execute("BEGIN")
        original = self.ask(self.c, record=False)  # pin the caller's WAL snapshot
        count = "SELECT count(*) FROM receipts"
        before = self.c.execute(count).fetchone()
        self.admit()
        with self.assertRaisesRegex(sqlite3.OperationalError, "locked") as failure:
            sl.plan(self.c, self.req)
        if hasattr(failure.exception, "sqlite_errorcode"):
            self.assertEqual(failure.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY_SNAPSHOT)
        self.assertTrue(self.c.in_transaction)
        self.assertEqual(self.c.execute(count).fetchone(), before)
        self.assertEqual(self.ask(self.c, record=False), original)
        self.c.rollback()
        amount, revision = self.ask(self.c)
        self.assertAlmostEqual(amount - original[0], 100)
        self.assertGreater(revision, original[1])

    def test_caller_owns_nested(self):
        self.c.execute("BEGIN")
        r = sl.plan(self.c, dict(measures=["paid_amount"], dimensions=["service_month", "claim_form"],
                                 nested={"grain": ["bill_kind"], "aggregation": "avg"}))
        ids = (r["receipt"], r["inner_receipt"])
        sql = "SELECT count(*) FROM receipts WHERE run_id IN (?,?)"
        self.assertGreater(self.c.execute(sql, ids).fetchone()[0], 0)
        self.assertTrue(self.c.in_transaction)
        self.c.rollback()
        self.assertEqual(self.c.execute(sql, ids).fetchone()[0], 0)

    def test_direct_receipt_paths(self):
        versions = sl._versions

        def check_snapshot(*args):
            self.assertTrue(self.c.in_transaction)
            return versions(*args)

        with patch.object(sl, "_versions", side_effect=check_snapshot) as hook:
            for query, args in ((sl.document, ("HW-0502323",)),
                                (sl.key_filter, ("member", "zip3 = 022")),
                                (sl.stitch, ({"measures": ["pmpm"]},))):
                with self.subTest(query=query.__name__):
                    hook.reset_mock()
                    query(self.c, *args)
                    self.assertTrue(hook.called)
                    self.assertFalse(self.c.in_transaction)

    def test_busy_and_failed_usage(self):
        self.w.execute("BEGIN IMMEDIATE")
        with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
            self.ask(self.c)
        self.assertFalse(self.c.in_transaction)
        self.w.rollback()
        self.c.execute("CREATE TEMP TRIGGER fail BEFORE INSERT ON sem_usage "
                       "BEGIN SELECT RAISE(ABORT, 'usage failed'); END")
        count = "SELECT count(*) FROM receipts"
        before = self.c.execute(count).fetchone()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "usage failed"):
            self.ask(self.c)
        self.assertFalse(self.c.in_transaction)
        self.assertEqual(self.c.execute(count).fetchone(), before)
        self.c.execute("BEGIN")
        self.c.execute("CREATE TABLE caller_work(x)")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "usage failed"):
            self.ask(self.c)
        self.assertTrue(self.c.in_transaction)
        self.c.execute("SELECT * FROM caller_work")
        self.assertEqual(self.c.execute(count).fetchone(), before)
        self.c.rollback()


if __name__ == "__main__":
    unittest.main()
