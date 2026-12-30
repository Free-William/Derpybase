# SPDX-License-License-Identifier: Apache-2.0
"""C91 round two. Run with python3 kernel/test_c91.py from the repository root."""
from datetime import date, timedelta
import sqlite3
import sys
from unittest.mock import patch
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import derpybase_mini as db
import durability

IO = Path(__file__).resolve().parents[1] / "modules" / "data-io"
sys.path.insert(0, str(IO))
import io_core
import bring_in


def fact(value, attr="tier", start=None, end=None, source="crm", origin="observed", entity="cust:1"):
    return dict(entity=entity, attr=attr, value=value, source=source, origin=origin,
                valid_from=start, valid_to=end)


def term(attr, field, value, start=None, end=None, origin="supplied"):
    return fact(value, field, start, end, "owner", origin, "term:" + attr)


class KernelCases(unittest.TestCase):
    def test_r8_inferred(self):
        self.check_pending_retry("inferred")

    def test_r8_person(self):
        self.path += ".person"
        self.c = db.connect(self.path, real_clock=False, approval="person")
        self.addCleanup(self.c.close)
        self.put(1, term("status", "meaning", "status"), term("status", "type", "code"))
        db.approve(self.c, "term:status", "owner", "T1", "2026-01-01T00:01Z")
        self.check_pending_retry("observed")

    def check_pending_retry(self, origin):
        def allow(day, allowed):
            self.put(day, term("status", "allowed", allowed))
            if self.c.approval == "person":
                db.approve(self.c, "term:status", "owner", f"T{day}", f"2026-01-0{day}T00:01Z")

        allow(2, "A|C")
        self.put(3, fact("A", "status", "2026-04-02", "2026-12-31", "crm", origin))
        self.put(4, fact("B", "status", "2026-04-02", "2026-06-01", "crm", origin))
        self.put(5, fact("C", "status", "2026-04-01", "2026-05-31", "erp", origin))
        allow(6, "A|B|C")
        self.assertEqual(0, self.release()["overtaken"])
        query = ("SELECT value,source,valid_from,valid_to,approval FROM current"
                 " WHERE entity='cust:1' ORDER BY valid_from")
        spans = [("C", "erp", "2026-04-01", "2026-05-31"),
                 ("B", "crm", "2026-06-01", "2026-06-01"),
                 ("A", "crm", "2026-06-02", "2026-12-31")]
        pending = [spans[0], ("A", "crm", "2026-04-02", "2026-05-31"), *spans[1:]]
        self.assertEqual([s + ("proposed",) for s in pending], self.c.execute(query).fetchall())
        db.approve(self.c, "cust:1", "owner", "D1", "2026-01-12T00:00Z")
        self.assertEqual([s + ("approved",) for s in spans], self.c.execute(query).fetchall())
        self.assertEqual([], durability.check_invariants(self.path, positive_control=False))

    def test_r8_observed_no_overlap(self):
        self.put(2, term("status", "allowed", "A|C"))
        self.put(3, fact("A", "status", "2026-04-02", "2026-05-31", "ai", "inferred"))
        self.put(4, fact("B", "status", "2026-04-02", "2026-06-01"))
        self.put(5, fact("C", "status", "2026-04-01", "2026-05-31", "erp"))
        self.put(6, term("status", "allowed", "A|B|C"))
        query = "SELECT stmt_id FROM current WHERE entity='cust:1' AND value='A' AND approval='proposed'"
        old = self.c.execute(query).fetchone()
        self.assertIsNotNone(old)
        self.assertEqual(0, self.release()["overtaken"])
        self.assertEqual(old, self.c.execute(query).fetchone())

    def test_r8_open_mid_block(self):
        self.put(2, term("status", "allowed", "A|C"))
        self.put(3, fact("A", "status", None, None, "ai", "inferred"))
        self.put(4, fact("B", "status", None, "2026-06-01", "crm", "inferred"))
        self.put(5, fact("C", "status", "2026-05-01", "2026-05-31", "erp"))
        self.put(6, term("status", "allowed", "A|B|C"))
        self.assertEqual(0, self.release()["overtaken"])
        self.assertEqual([("B", None, "2026-04-30"), ("A", "2026-05-01", "2026-05-31"),
                          ("B", "2026-06-01", "2026-06-01"), ("A", "2026-06-02", None)],
                         self.c.execute("SELECT value,valid_from,valid_to FROM current WHERE entity='cust:1'"
                                        " AND approval='proposed' ORDER BY valid_from").fetchall())

    def test_r7_retry_preserves_blocked_days(self):
        for old_start, old_source in [("2026-01-01", "crm"), ("2026-04-02", "crm"),
                                      ("2026-04-02", "billing"), (None, "crm")]:
            for end in ["2026-04-30", "2026-05-01", "2026-06-30", None]:
                for reverse in [False, True]:
                    with self.subTest(old=old_start, source=old_source, end=end, reverse=reverse):
                        case = KernelCases()
                        case.setUp()
                        try:
                            case.check_retry_days(old_start, old_source, end, reverse)
                        finally:
                            case.doCleanups()

    def check_retry_days(self, old_start, old_source, end, reverse):
        self.put(2, term("status", "allowed", "A|C"))
        self.put(3, fact("A", "status", old_start, None, old_source))
        self.put(4, fact("B", "status", "2026-04-02", end))
        for day, month in enumerate(([6, 4] if reverse else [4, 6]), 5):
            self.put(day, fact("C", "status", f"2026-{month:02}-01", f"2026-{month:02}-30", "erp"))
        self.put(7, term("status", "allowed", "A|B|C"))

        def calendar():
            rows = self.c.execute("SELECT source,value,valid_from,valid_to FROM current"
                                  " WHERE entity='cust:1' AND approval='approved'").fetchall()
            days = [(date(2026, 1, 1) + timedelta(days=i)).isoformat() for i in range(365)]
            return {d: sorted((src, v) for src, v, a, b in rows if (not a or a <= d) and (not b or d <= b))
                    for d in days}

        before = calendar()
        self.assertEqual(int(end == "2026-04-30"), self.release()["overtaken"])
        for d, actual in calendar().items():
            recovered = "2026-04-02" <= d <= (end or "9999-12-31") and ("erp", "C") not in before[d]
            self.assertEqual([("crm", "B")] if recovered else before[d], actual, d)

    def test_r7_untouched_same_start_keeps_identity(self):
        self.put(2, term("status", "allowed", "A|C"))
        self.put(3, fact("A", "status", "2026-04-02", "2026-05-31"))
        self.put(4, fact("B", "status", "2026-04-02", "2026-06-01"))
        self.put(5, fact("C", "status", "2026-04-01", "2026-05-31", "erp"))
        self.put(6, term("status", "allowed", "A|B|C"))
        query = "SELECT stmt_id FROM current WHERE entity='cust:1' AND value='A'"
        old = self.c.execute(query).fetchone()
        self.assertIsNotNone(old)
        self.assertEqual(0, self.release()["overtaken"])
        self.assertEqual(old, self.c.execute(query).fetchone())

    def test_r7_piece_start_three_recovered_spans(self):
        self.put(2, term("status", "allowed", "A|C|X"))
        self.put(3, fact("A", "status", "2026-01-01", "2026-12-31"))
        self.put(4, fact("X", "status", "2026-01-02", "2026-04-01"))
        self.put(5, fact("B", "status", "2026-04-02", "2026-06-01"))
        self.put(6, fact("C", "status", "2026-04-10", "2026-04-15", "erp"))
        self.put(7, fact("C", "status", "2026-05-01", "2026-05-31", "hr"))
        self.put(8, term("status", "allowed", "A|B|C|X"))
        self.assertEqual(0, self.release()["overtaken"])
        self.assertEqual([
            ("A", "2026-01-01", "2026-01-01"), ("B", "2026-04-02", "2026-04-09"),
            ("A", "2026-04-10", "2026-04-15"), ("B", "2026-04-16", "2026-04-30"),
            ("A", "2026-05-01", "2026-05-31"), ("B", "2026-06-01", "2026-06-01"),
            ("A", "2026-06-02", "2026-12-31")], self.c.execute(
                "SELECT value,valid_from,valid_to FROM current WHERE entity='cust:1' AND source='crm'"
                " AND approval='approved' AND value IN ('A','B') ORDER BY valid_from").fetchall())

    def test_r6_observed(self):
        self.check_june_scope()

    def test_r6_inferred(self):
        self.check_june_scope(origin="inferred")

    def test_r6_other_source(self):
        self.check_june_scope(source="erp")

    def test_r6_different_start(self):
        self.check_june_scope(proposal_start="2026-02-28")

    def test_r6_after_trim(self):
        self.check_june_scope(trim=True)

    def test_r6_open_start(self):
        self.check_june_scope(start=None)

    def test_r6_cut_boundary(self):
        self.check_june_scope(start="2026-06-01", end="2026-07-31", remaining="2026-07-01")

    def check_june_scope(self, source="crm", origin="observed", start="2026-03-01", end="2026-03-31",
                         remaining=None, proposal_start="2026-03-01", trim=False):
        self.put(2, fact("B", "status", proposal_start, "2026-06-30", origin="inferred"))
        self.put(3, fact("A", "status", "2026-02-01", "2026-05-31"))
        self.put(4, fact("C", "status", start, end, source, origin))
        self.put(5, term("status", "allowed", "A|B|C"))
        first, second = self.c.execute("SELECT hold_id FROM holds ORDER BY hold_id")
        db.decide(self.c, "rel1", "holds:%d" % first, "release", "ok", "owner",
                  "2026-01-06T00:00Z", effect="release")
        db.retry_holds(self.c, "retry1", "2026-01-07T00:00Z", "rel1")
        db.approve(self.c, "cust:1", "owner", "D1", "2026-01-08T00:00Z",
                   reviewed={"status": ("B", "2026-06-01", "2026-06-30")})
        if trim:
            self.put(8, fact("A", "status", "2026-06-16", "2026-06-30"))
        db.decide(self.c, "rel2", "holds:%d" % second, "release", "ok", "owner",
                  "2026-01-09T00:00Z", effect="release")
        result = db.retry_holds(self.c, "retry2", "2026-01-10T00:00Z", "rel2")
        self.assertEqual(0, result["overtaken"])
        self.assertEqual([("D1",)], self.c.execute(
            "SELECT approved_by FROM current WHERE entity='cust:1' AND value='B'").fetchall())
        self.assertEqual([("B", "crm", "2026-06-01", "2026-06-15" if trim else "2026-06-30", "approved"),
                          ("C", source, remaining or start, end, "proposed" if origin == "inferred" else "approved")],
                         self.c.execute("SELECT value,source,valid_from,valid_to,approval FROM current"
                                        " WHERE entity='cust:1' AND value IN ('B','C') ORDER BY value").fetchall())

    def test_r5_observed(self):
        self.check_approval_order("observed")

    def test_r5_inferred(self):
        self.check_approval_order("inferred")

    def check_approval_order(self, origin):
        self.put(2, fact("A", "status", "2026-06-01", "2026-12-31"))
        self.put(3, fact("B", "status", "2026-03-01", "2026-06-30", origin="inferred"))
        self.put(4, fact("A", "status", "2026-04-01", "2026-05-31"))
        self.put(5, fact("C", "status", "2026-06-01", "2026-06-30", origin=origin))
        self.put(6, term("status", "allowed", "A|B|C"))
        first, second = self.c.execute("SELECT hold_id FROM holds ORDER BY hold_id")
        db.decide(self.c, "rel1", "holds:%d" % first, "release", "ok", "owner",
                  "2026-01-07T00:00Z", effect="release")
        db.retry_holds(self.c, "retry1", "2026-01-08T00:00Z", "rel1")
        db.approve(self.c, "cust:1", "owner", "D1", "2026-01-09T00:00Z")
        db.decide(self.c, "rel2", "holds:%d" % second, "release", "ok", "owner",
                  "2026-01-10T00:00Z", effect="release")
        result = db.retry_holds(self.c, "retry2", "2026-01-11T00:00Z", "rel2")
        self.assertEqual([("B", "D1", "2026-06-30")], self.c.execute(
            "SELECT value,approved_by,valid_to FROM current WHERE entity='cust:1'"
            " AND attr='status' AND valid_from='2026-06-01'").fetchall())
        self.assertEqual(1, result["overtaken"])

    def test_r4_second_approval(self):
        self.split_retry()
        db.approve(self.c, "cust:1", "owner", "D", "2026-01-12T00:00Z")
        self.put(13, fact("C", "status", "2026-06-01", "2026-06-15", "ai", "inferred"))
        db.approve(self.c, "cust:1", "owner", "E", "2026-01-14T00:00Z")
        self.assert_june()

    def assert_june(self):
        self.assertEqual([("C", "ai", "2026-06-01", "2026-06-15"),
                          ("B", "crm", "2026-06-16", "2026-06-30"),
                          ("A", "crm", "2026-07-01", "2026-12-31")], self.c.execute(
            "SELECT value,source,valid_from,valid_to FROM current WHERE entity='cust:1'"
            " AND valid_from>='2026-06-01' ORDER BY valid_from").fetchall())

    def test_r4_newer(self):
        self.split_retry("ai")
        # Approval can hide overlapping proposals. Check the pending days first.
        self.assertEqual([("B", "crm", "2026-03-01", "2026-03-31"),
                          ("C", "ai", "2026-06-01", "2026-06-15"),
                          ("B", "crm", "2026-06-16", "2026-06-30")], self.c.execute(
            "SELECT value,source,valid_from,valid_to FROM current WHERE entity='cust:1'"
            " AND attr='status' AND approval='proposed' ORDER BY valid_from,source").fetchall())
        db.approve(self.c, "cust:1", "owner", "D", "2026-01-12T00:00Z")
        self.assert_june()

    def test_r4_older(self):
        self.put(2, fact("A", "status", "2026-06-01", "2026-06-30", origin="inferred"))
        self.put(3, fact("B", "status", "2026-03-01", "2026-06-30", origin="inferred"))
        self.put(4, fact("A", "status", "2026-04-01", "2026-05-31"))
        self.put(5, term("status", "allowed", "A|B"))
        self.release()
        self.assertEqual([("B",)], self.c.execute(
            "SELECT value FROM current WHERE entity='cust:1' AND valid_from='2026-06-01'").fetchall())

    def test_r4_order(self):
        self.put(2, *[fact("B", "status", "2026-01-01", "2026-06-30", origin="inferred", entity=e)
                       for e in ("cust:1", "cust:2")])
        self.put(3, fact("C", "status", "2026-03-01", "2026-05-31"),
                 fact("C", "status", "2026-02-01", "2026-06-30", entity="cust:2"))
        self.put(4, term("status", "allowed", "A|B|C"))
        self.release()
        self.assertEqual([("cust:1", "2026-01-01", "2026-02-28"), ("cust:1", "2026-06-01", "2026-06-30"),
                          ("cust:2", "2026-01-01", "2026-01-31")], self.c.execute(
            "SELECT entity,valid_from,valid_to FROM current WHERE approval='proposed' ORDER BY entity,valid_from").fetchall())
        db.approve(self.c, "cust:1", "owner", "D", "2026-01-12T00:00Z")

    def test_r4_historical(self):
        self.put(2, term("tier", "type", "integer", "2026-07-01"))
        db.stage(self.c, "past", [dict(fact("blue", end="2026-06-30", origin="inferred"), source_row="1")])
        db.admit(self.c, "past", "2026-08-01T00:00Z")
        db.approve(self.c, "cust:1", "owner", "D", "2026-08-02T00:00Z")

    def test_r4_domain(self):
        self.put(2, term("status", "allowed", "A|B"))
        self.put(3, term("status", "allowed", "A", "2026-07-01"))
        for month in ("03", "08"):
            db.stage(self.c, month, [dict(fact("B", "status"), source_row="1")])
            with self.assertRaisesRegex(db.Refusal, "domain"):
                db.admit(self.c, month, "2026-%s-01T00:00Z" % month)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = str(Path(folder.name) / "test.sqlite")
        self.c = db.connect(self.path, real_clock=False)
        self.addCleanup(self.c.close)
        self.put(1, term("tier", "meaning", "tier"), term("tier", "type", "text"),
                 term("status", "meaning", "status"), term("status", "type", "code"),
                 term("status", "allowed", "A"))

    def put(self, day, *rows):
        batch = "b%d" % day
        db.stage(self.c, batch, [dict(row, source_row=str(i)) for i, row in enumerate(rows)])
        return db.admit(self.c, batch, "2026-01-%02dT00:00Z" % day)

    def release(self):
        db.decide(self.c, "release", "term:status", "release", "checked", "owner",
                  "2026-01-10T00:00Z", effect="release")
        return db.retry_holds(self.c, "retry", "2026-01-11T00:00Z", "release")

    def split_retry(self, newer_proposal=False):
        self.put(2, fact("A", "status", "2026-06-01", "2026-12-31"))
        self.put(3, fact("B", "status", "2026-03-01", "2026-06-30", origin="inferred"))
        self.put(4, fact("A", "status", "2026-04-01", "2026-05-31"))
        self.put(5, term("status", "allowed", "A|B|C"))
        if newer_proposal:
            self.put(6, fact("C", "status", "2026-06-01", "2026-06-15", source="ai" if newer_proposal == "ai" else "crm", origin="inferred"))
        self.release()

    def test_r3_01(self):
        self.split_retry()
        db.approve(self.c, "cust:1", "owner", "D", "2026-01-12T00:00Z")
        self.assertEqual([("A", "2026-07-01", "2026-12-31")], self.c.execute(
            "SELECT value, valid_from, valid_to FROM current WHERE entity='cust:1' AND valid_to='2026-12-31'").fetchall())

    def test_r3_02(self):
        self.put(2, term("tier", "type", "integer", "2026-07-01"))
        for n, mode in enumerate(("origin", "person"), 3):
            self.c.approval = mode
            with self.assertRaisesRegex(db.Refusal, "integer"):
                self.put(n, fact("blue", origin="inferred" if mode == "origin" else "observed"))

    def test_r3_03(self):
        self.put(2, term("tier", "type", "integer", "2025-01-01", "2025-12-31"))
        with self.assertRaisesRegex(db.Refusal, "integer"):
            self.put(3, fact("blue", end="2026-12-31"))

    def test_r3_04(self):
        self.put(2, term("tier", "type", "integer", "2026-07-01"))
        with self.assertRaisesRegex(db.Refusal, "integer"):
            self.put(3, fact("blue", start="2026-02-01"), fact("1", start="2026-02-01", source="erp"))

    def test_r3_05(self):
        self.put(2, fact("B", "status", "2026-03-01", "2026-04-30", origin="inferred"))
        self.put(3, fact("C", "status", "2026-01-01", "2026-12-31"))
        self.put(4, term("status", "allowed", "A|B|C"))
        self.assertEqual(1, self.release()["overtaken"])

    def test_r3_06(self):
        self.split_retry(True)
        self.assertEqual([("B", "2026-06-16"), ("C", "2026-06-01")], self.c.execute(
            "SELECT value, valid_from FROM current WHERE approval='proposed' AND valid_from>='2026-06-01' ORDER BY value").fetchall())

    def test_f01(self):
        self.put(2, fact("B", "status"))
        self.put(3, term("status", "type", "integer"))
        with self.assertRaises(db.Refusal):
            self.release()
        self.assertTrue(db.receipts(self.c, "run:retry"))
        self.assertEqual([], self.c.execute("SELECT * FROM intake WHERE batch_id='retry'").fetchall())
        self.assertEqual([(None, None)], self.c.execute("SELECT released_by, carried_to FROM holds").fetchall())

    def test_f02(self):
        self.put(2, fact("silver", "tier", "2026-01-01", "2026-12-31", "ai", "inferred"))
        self.put(3, fact("gold", "tier", "2026-03-01", "2026-06-30"))
        with self.assertRaises(db.Refusal):
            db.approve(self.c, "cust:1", "owner", "D", "2026-01-04T00:00Z")
        self.assertFalse(self.c.execute("SELECT 1 FROM decisions").fetchall())

    def test_f03(self):
        self.put(2, *[fact("B", "status", "2026-03-01", "2026-06-30", "crm", origin, ent)
                       for origin, ent in [("observed", "cust:1"), ("inferred", "cust:2")]])
        self.put(3, *[fact("A", "status", "2026-01-01", "2026-12-31", "erp", entity=ent)
                       for ent in ("cust:1", "cust:2")])
        self.put(4, term("status", "allowed", "A|B"))
        self.assertEqual(2, self.release()["overtaken"])
        self.assertFalse(self.c.execute("SELECT 1 FROM current WHERE value='B'").fetchall())

    def test_f04(self):
        self.put(2, term("tier", "type", "integer", "2026-07-01", "2026-07-31"))
        with self.assertRaises(db.Refusal):
            self.put(3, fact("blue", "tier", "2026-03-01", "2026-12-31"))

    def test_f05(self):
        self.put(2, fact("blue"))
        with self.assertRaises(db.Refusal):
            self.put(3, term("tier", "type", "integer", "2025-01-01", "2025-12-31"))

    def test_f06(self):
        self.put(2, term("tag", "meaning", "tag"), term("tag", "type", "text"))
        self.put(3, fact("blue", "tag", origin="inferred", entity="term:tier"))
        self.put(4, term("tag", "meaning", "tag", None, "2026-01-05"))
        with self.assertRaises(db.Refusal):
            db.approve(self.c, "term:tier", "owner", "D", "2026-01-06T00:00Z", attr="tag")

    def test_f07_trim(self):
        self.put(2, fact("silver", "tier", "2026-01-01"))
        self.put(3, fact("gold", "tier", "2026-06-01"))
        self.put(4, fact("blue", "tier", "2026-03-01", "2026-04-30", "ai", "inferred"))
        db.approve(self.c, "cust:1", "owner", "D", "2026-01-05T00:00Z")
        self.c.close()
        self.assertEqual([], durability.check_invariants(self.path, positive_control=False))

    def test_f07_lock(self):
        trace = []
        self.c.execute("PRAGMA journal_mode=WAL")
        self.c.set_trace_callback(trace.append)
        self.c.execute("CREATE TABLE sem_fields(id)")
        with patch.object(db, "admit", side_effect=db.Refusal(["stop after staging"])):
            with self.assertRaises(db.Refusal):
                bring_in._commit_stream(self.c, ("stage", dict(stream=None, batch="staged", staged=[])))
            with self.assertRaises(db.Refusal):
                bring_in._field_row(self.c, "cust", dict(attr="tier", column="Tier"),
                                    "dimension", None, None, "owner", "public", None, None, None)
        self.assertEqual(["BEGIN IMMEDIATE"] * 2, [q for q in trace if q.startswith("BEGIN")])

    def test_f07_upgrade(self):
        self.put(2, fact("B", "status"))
        self.release()
        legacy = self.path + ".legacy"
        old = sqlite3.connect(legacy, isolation_level=None)
        old.executescript(db.SCHEMA + io_core.INDEXES)
        old.executemany("INSERT INTO holds VALUES (" + ",".join("?" * len(self.c.execute(
            "SELECT * FROM holds").description)) + ")", self.c.execute("SELECT * FROM holds"))
        old.execute("UPDATE holds SET origin_batch=NULL, origin_hold=NULL, after_stmt=NULL")
        old.close()
        upgraded = io_core.open_store(legacy)
        self.addCleanup(upgraded.close)
        rows = upgraded.execute("SELECT origin_batch,origin_hold,after_stmt FROM holds ORDER BY hold_id").fetchall()
        self.assertEqual(2, len(rows))
        self.assertEqual(rows[0], rows[1])
        self.assertEqual("b2", rows[0][0])
        self.assertIsNotNone(rows[0][2])


    def test_f01_expired_retry(self):
        self.put(2, term("temp", "meaning", "temp"), term("temp", "type", "code"), term("temp", "allowed", "A"))
        self.put(3, fact("B", "temp"))
        self.put(4, term("temp", "meaning", "temp", None, "2026-01-05"),
                 term("temp", "type", "code", None, "2026-01-05"),
                 term("temp", "allowed", "A", None, "2026-01-05"))
        with self.assertRaisesRegex(db.Refusal, "2026-01-06"):
            self.put(5, fact("B", "temp"))
        db.decide(self.c, "release", "term:temp", "release", "ok", "owner",
                  "2026-01-10T00:00Z", effect="release")
        with self.assertRaises(db.Refusal):
            db.retry_holds(self.c, "retry", "2026-01-11T00:00Z", "release")
        with self.assertRaises(db.Refusal):
            db.admit(self.c, "retry", "2026-01-12T00:00Z")

    def test_f03_partial(self):
        self.put(2, *[fact("B", "status", "2026-03-01", "2026-06-30", "crm", origin, ent)
                       for origin, ent in [("observed", "cust:1"), ("inferred", "cust:2")]])
        self.put(3, *[fact("A", "status", "2026-04-01", "2026-05-31", "erp", entity=ent)
                       for ent in ("cust:1", "cust:2")])
        self.put(4, term("status", "allowed", "A|B"))
        self.assertEqual(0, self.release()["overtaken"])
        for entity, expected in [("cust:1", "approved"), ("cust:2", "proposed")]:
            spans = self.c.execute("SELECT valid_from,valid_to,approval FROM current"
                                   " WHERE entity=? AND value='B' ORDER BY valid_from", (entity,)).fetchall()
            self.assertEqual([("2026-03-01", "2026-03-31", expected),
                              ("2026-06-01", "2026-06-30", expected)], spans)

    def test_f04_expiry(self):
        self.put(2, term("tag", "meaning", "tag", None, "2026-01-05"), term("tag", "type", "text", None, "2026-01-05"))
        self.put(3, fact("ok", "tag", "2026-01-01", "2026-01-05"))
        with self.assertRaises(db.Refusal):
            self.put(4, fact("expired", "tag", "2026-01-01"))

    def test_f05_approval(self):
        self.put(2, term("tier", "type", "integer", "2025-01-01", "2025-12-31", "inferred"))
        self.put(3, fact("blue"))
        with self.assertRaisesRegex(db.Refusal, "stored value"):
            db.approve(self.c, "term:tier", "owner", "D", "2026-01-04T00:00Z")

    def test_f09(self):
        db.decide(self.c, "b2", "tier", "note", "ok", "owner", "2026-01-02T00:00Z")
        with self.assertRaises(db.Refusal):
            self.put(2, fact("blue"))
        self.assertFalse(self.c.execute("SELECT 1 FROM intake WHERE batch_id='b2'").fetchall())
        with self.assertRaises(db.Refusal):
            db.decide(self.c, "b1", "tier", "note", "ok", "owner", "2026-01-03T00:00Z")

    def test_f10(self):
        self.put(2, *[fact(v, a, entity="edge:x") for a, v in
                       [("from", "cust:1"), ("kind", "owns"), ("to", "cust:2"), ("rule", "manual")]])
        self.put(3, fact("note", origin="inferred", entity="edge:x"))
        self.assertEqual("approved", db.why(self.c, "cust:1")[0][5])
        self.c.execute("DROP VIEW relationships")
        self.c.execute(db.LEGACY_RELATIONSHIPS)
        self.c.close()
        reopened = db.connect(self.path)
        self.addCleanup(reopened.close)
        self.assertEqual("approved", db.why(reopened, "cust:1")[0][5])

    def test_f11(self):
        res = self.put(2, fact("bad", "tier", "2026-06-01", "2026-05-31"),
                       fact("ok", "tier", "2026-06-01", "2026-06-30"))
        self.assertEqual((1, 1), (res["held"], res["admitted"]))
        self.put(3, fact("A", entity="cust:2"))
        self.put(4, fact("B", source="ai", origin="inferred", entity="cust:2"))
        self.put(5, fact("A", source="ai", origin="inferred", entity="cust:2"))
        self.assertEqual([("A",)], self.c.execute("SELECT value FROM current WHERE entity='cust:2'").fetchall())

    def test_f12(self):
        self.assertIsNone(db._decision_scope("holds:²"))
        for _ in range(2):
            db.stage(self.c, "number", [dict(fact(42), source_row="1")])
        self.assertEqual([("42",)], self.c.execute("SELECT value FROM intake WHERE batch_id='number'").fetchall())

    def test_rules(self):
        rules = db._rows("c91.csv")
        self.assertEqual({"F%02d" % n for n in range(1, 13)}, {r["finding"] for r in rules})
        for rule in rules:
            if rule["finding"] == "F08":
                self.assertEqual("open", rule["test"])
                continue
            self.assertTrue(rule["rule"] and callable(getattr(self, rule["test"])))


if __name__ == "__main__":
    unittest.main()
