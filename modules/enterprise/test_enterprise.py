#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Acceptance tests for modules/enterprise (Gearwell monthly close pipeline).

Covers requirements 3, 4, 5, and 6 — each with at least one known-bad input that must fail:
  (3) Row-driven step runner: waiting person rows, one-row person <-> tool swap with identical results,
      and known-bad illegal handoff / unknown tool / unauthorized sign-off failures.
  (4) Zero-vanish anomaly accounting & apps/rowapp tracker: every mismatch/buster becomes a ticket, kernel
      hold with reason, or named step failure; known-bad tampered MANIFEST sha256, missing feed, and
      vanished-anomaly detection must fail.
  (5) modules/rights enforcement on tickets: care managers see only own members' tickets, contractors see
      member & medicaid_id masked, admin & outsider see 0, 0 leaks across all principals; known-bad
      four-eyes self-approval, proposed-only allow rule (fail closed), and unmasked leak detection must fail.
  (6) Semantic-layer PMPM view: stitched ratio matches exact Decimal math with recorded receipt; known-bad
      unapproved measure is refused.
"""
import copy
import csv
import os
import sys
import tempfile
import unittest
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (HERE, os.path.join(REPO, "kernel"), os.path.join(REPO, "modules", "rights")):
    if p not in sys.path:
        sys.path.insert(0, p)

import derpybase_mini as k  # noqa: E402
import enterprise as ent  # noqa: E402
import rights as rt  # noqa: E402
import runner as rn  # noqa: E402
import semantic_layer as sl  # noqa: E402


class TestStep3Runner(unittest.TestCase):
    """Requirement 3: runner executes from rows, pauses at person steps as a row, one-row person<->tool swap."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.staging = ent.build_demo_staging(os.path.join(self.tmp.name, "staging"), "2026-11")

    def tearDown(self):
        self.tmp.cleanup()

    def test_person_step_waits_as_row_and_resumes(self):
        out_dir = os.path.join(self.tmp.name, "out")
        state = ent.run_monthly_close(self.staging, "2026-11", out_dir=out_dir)
        self.assertEqual(state["status"], "waiting")
        self.assertEqual(state["waiting_on"], "sign_off")
        waiting_ent = state["waiting_entity"]
        self.assertTrue(waiting_ent.startswith("close_step:"))

        # Waiting state is persisted as a real kernel store row
        conn = state["ctx"]["conn"]
        row = dict(conn.execute("SELECT attr, value FROM current WHERE entity=?", (waiting_ent,)).fetchall())
        self.assertEqual(row["close_step.status"], "waiting")
        self.assertEqual(row["close_step.done_by"], "person")
        self.assertEqual(row["close_step.step"], "sign_off")

        done = ent.sign_off_close(state, decided_by="user:clara_gear")
        self.assertEqual(done["status"], "done")
        row_after = dict(conn.execute("SELECT attr, value FROM current WHERE entity=?", (waiting_ent,)).fetchall())
        self.assertEqual(row_after["close_step.status"], "done")
        self.assertEqual(row_after["close_step.decided_by"], "user:clara_gear")

    def test_person_to_tool_one_row_change_identical_results(self):
        # Run A: reconcile_820 is done by 'tool' (default row in steps.csv)
        out_a = os.path.join(self.tmp.name, "out_a")
        st_a = ent.run_monthly_close(self.staging, "2026-11", out_dir=out_a)
        st_a = ent.sign_off_close(st_a)
        self.assertEqual(st_a["status"], "done")

        # Run B: ONE-ROW change in handoffs swaps reconcile_820 from tool -> person
        out_b = os.path.join(self.tmp.name, "out_b")
        one_row_handoff = [{"task_kind": "gearwell_monthly_close", "step": "reconcile_820",
                            "done_by": "person", "why": "Finance analyst runs reconciliation manually this month"}]
        st_b = ent.run_monthly_close(self.staging, "2026-11", out_dir=out_b, handoffs=one_row_handoff)
        self.assertEqual(st_b["status"], "waiting")
        self.assertEqual(st_b["waiting_on"], "reconcile_820")

        # Person completes reconcile_820 using the same registered workbench function, then continues to sign_off
        st_b = rn.resume(st_b, ent.TOOLS, conn=st_b["ctx"]["conn"], at="2026-11-10T09:30Z",
                         decided_by="user:owen_latch", run_tool=True)
        self.assertEqual(st_b["status"], "waiting")
        self.assertEqual(st_b["waiting_on"], "sign_off")
        st_b = ent.sign_off_close(st_b)
        self.assertEqual(st_b["status"], "done")

        # Exact identical outputs: ledger, anomalies, rights summary, and semantic PMPM rows
        self.assertEqual(st_a["ctx"]["ledger"], st_b["ctx"]["ledger"])
        self.assertEqual(st_a["ctx"]["anomalies"], st_b["ctx"]["anomalies"])
        self.assertEqual(st_a["ctx"]["rights_summary"], st_b["ctx"]["rights_summary"])
        self.assertEqual(st_a["ctx"]["pmpm"]["by_rate_cell"], st_b["ctx"]["pmpm"]["by_rate_cell"])
        self.assertEqual(st_a["ctx"]["pmpm"]["overall"], st_b["ctx"]["pmpm"]["overall"])

    def test_known_bad_illegal_handoff_refused(self):
        # sign_off has can_do=person; handing it to tool or agent MUST fail
        with self.assertRaises(ValueError) as ctx:
            rn.plan("gearwell_monthly_close", ent.ROWS, handoffs=[
                {"task_kind": "gearwell_monthly_close", "step": "sign_off", "done_by": "tool", "why": "skip human"}
            ])
        self.assertIn("refuses handoff", str(ctx.exception))

        # Unknown step MUST fail
        with self.assertRaises(ValueError):
            rn.plan("gearwell_monthly_close", ent.ROWS, handoffs=[
                {"task_kind": "gearwell_monthly_close", "step": "invented_step", "done_by": "tool", "why": "bogus"}
            ])

    def test_known_bad_unregistered_tool_and_unauthorized_signoff_fail(self):
        bad_steps = copy.deepcopy(rn.read_csv("steps.csv", ent.ROWS))
        bad_steps[0]["tool"] = "evil:not_registered"
        st = ent.run_monthly_close(self.staging, "2026-11", steps_rows=bad_steps)
        self.assertEqual(st["status"], "failed")
        self.assertEqual(st["failed_at"], "receive_manifest")
        self.assertIn("not registered", st["why"])

        # Unauthorized principal cannot complete sign_off
        st2 = ent.run_monthly_close(self.staging, "2026-11")
        st2 = ent.sign_off_close(st2, decided_by="user:rust_outsider")
        self.assertEqual(st2["status"], "failed")
        self.assertEqual(st2["failed_at"], "sign_off")
        self.assertIn("does not hold approve", st2["why"])


class TestStep4ZeroVanishAndRowapp(unittest.TestCase):
    """Requirement 4: every mismatch/buster becomes a rowapp ticket, hold with reason, or named failure."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.staging = ent.build_demo_staging(os.path.join(self.tmp.name, "staging"), "2026-11")

    def tearDown(self):
        self.tmp.cleanup()

    def test_all_busters_accounted_and_rowapp_builds(self):
        out_dir = os.path.join(self.tmp.name, "out")
        st = ent.run_monthly_close(self.staging, "2026-11", out_dir=out_dir)
        self.assertEqual(st["status"], "waiting")
        ctx = st["ctx"]
        ledger = ctx["ledger"]
        self.assertEqual(ledger["vanished"], [])
        self.assertEqual(ledger["anomalies"], 10)
        self.assertEqual(ledger["tickets"], 10)
        self.assertEqual(ledger["kernel_holds"], 3)

        # Verify every planted buster class was captured
        kinds = {a["issue_kind"] for a in ctx["anomalies"]}
        self.assertEqual(kinds, {
            "late_death_b12", "bad_date_b31", "bad_id_b42", "duplicate_834",
            "rate_cell_mismatch", "orphan_820", "missing_820", "negative_recoupment", "bad_amount",
        })

        # Kernel holds table has the 3 explicit holds with reasons
        holds = ctx["conn"].execute("SELECT code, reason FROM holds").fetchall()
        self.assertEqual(len(holds), 3)
        self.assertTrue(all(code.startswith("HOLD-") and reason for code, reason in holds))

        # apps/rowapp built self-contained app.html cleanly
        app_html = os.path.join(out_dir, "tracker_pack", "out", "app.html")
        self.assertTrue(os.path.exists(app_html))
        with open(app_html, encoding="utf-8") as fh:
            html_text = fh.read()
        self.assertIn("Gearwell Monthly Close Tracker", html_text)
        self.assertIn("ANOM-202611-0001", html_text)
        self.assertEqual(ctx["rowapp_result"]["holds"], 0)

    def test_known_bad_corrupt_manifest_sha256_fails_at_named_step(self):
        # Corrupt 1 byte of the staged 820 file after MANIFEST.csv was written
        cap_path = os.path.join(self.staging, "2026-11", "GWIC_820_202611.csv")
        with open(cap_path, "ab") as f:
            f.write(b" ")
        st = ent.run_monthly_close(self.staging, "2026-11")
        self.assertEqual(st["status"], "failed")
        self.assertEqual(st["failed_at"], "receive_manifest")
        self.assertTrue("byte-size mismatch" in st["why"] or "sha256 mismatch" in st["why"])

        # Same byte length but flipped character -> must fail sha256 check specifically
        with open(cap_path, "rb") as fh:
            raw = fh.read()[:-1]
        flipped = raw[:-1] + (b"X" if raw[-1:] != b"X" else b"Y")
        with open(cap_path, "wb") as f:
            f.write(flipped)
        st2 = ent.run_monthly_close(self.staging, "2026-11")
        self.assertEqual(st2["status"], "failed")
        self.assertEqual(st2["failed_at"], "receive_manifest")
        self.assertIn("sha256 mismatch", st2["why"])

    def test_known_bad_vanished_anomaly_fails_emit_exceptions(self):
        st = ent.run_monthly_close(self.staging, "2026-11", extra_ctx={"_drop_anomaly_ids": {"ANOM-202611-0001"}})
        self.assertEqual(st["status"], "failed")
        self.assertEqual(st["failed_at"], "emit_exceptions")
        self.assertIn("vanished", st["why"])


class TestStep5RightsZeroLeaks(unittest.TestCase):
    """Requirement 5: modules/rights on tickets — CM isolation, contractor masking, 0 leaks, known-bad failures."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.staging = ent.build_demo_staging(os.path.join(self.tmp.name, "staging"), "2026-11")

    def tearDown(self):
        self.tmp.cleanup()

    def test_every_principal_zero_leaks_and_contractor_masked(self):
        st = ent.run_monthly_close(self.staging, "2026-11")
        self.assertEqual(st["status"], "waiting")
        ctx = st["ctx"]
        self.assertEqual(ctx["rights_leaks"], [])
        summary = ctx["rights_summary"]

        # Care managers partition all tickets cleanly with no overlap and unmasked own members
        cm_sum = sum(summary[cm]["visible"] for cm in ent.CARE_MANAGERS)
        self.assertEqual(cm_sum, len(ctx["anomalies"]))
        for cm in ent.CARE_MANAGERS:
            self.assertEqual(summary[cm]["member_treatment"], "show")
            self.assertEqual(summary[cm]["medicaid_id_treatment"], "show")

        # Contractor & AI helper see tickets with member + medicaid_id strictly masked
        for masked_p in ("user:kestrel", "agent:triage_bot"):
            self.assertEqual(summary[masked_p]["visible"], len(ctx["anomalies"]))
            self.assertEqual(summary[masked_p]["member_treatment"], "mask")
            self.assertEqual(summary[masked_p]["medicaid_id_treatment"], "mask")

        # Site admin & outsider see 0 tickets (no admin bypass)
        self.assertEqual(summary["user:piston_admin"]["visible"], 0)
        self.assertEqual(summary["user:rust_outsider"]["visible"], 0)

    def test_known_bad_proposed_allow_and_self_approve_and_leak_detection(self):
        st = ent.run_monthly_close(self.staging, "2026-11")
        conn = st["ctx"]["conn"]
        at = "2026-11-10T11:00Z"

        # Known-bad A: proposed-only allow rule for outsider MUST NOT grant access (fail closed)
        rt.propose(conn, "outsider-sneak", [
            {"entity": "rule:outsider-sneak", "attr": "rights.principal", "value": "user:rust_outsider"},
            {"entity": "rule:outsider-sneak", "attr": "rights.applies_to", "value": "ticket"},
            {"entity": "rule:outsider-sneak", "attr": "rights.effect", "value": "allow"},
            {"entity": "rule:outsider-sneak", "attr": "rights.attr", "value": "*"},
            {"entity": "rule:outsider-sneak", "attr": "rights.op", "value": "all"},
            {"entity": "grant:outsider-view", "attr": "rights.principal", "value": "user:rust_outsider"},
            {"entity": "grant:outsider-view", "attr": "rights.object", "value": "tickets"},
            {"entity": "grant:outsider-view", "attr": "rights.capability", "value": "view"},
            {"entity": "grant:outsider-view", "attr": "rights.effect", "value": "allow"},
        ], at, "user:piston_admin")
        snap = rt.Rights(conn, known_at=at, on="2026-11-10")
        vis = [e for e, d in snap.visible("user:rust_outsider", "ticket").items() if d["visible"]]
        self.assertEqual(vis, [])

        # Known-bad B: self-approval of own proposal MUST be refused by four-eyes
        with self.assertRaises(k.Refusal):
            rt.approve(conn, "rule:outsider-sneak", "user:piston_admin", "self-approve", at)

        # Known-bad C: unmasked contractor read MUST be caught by verify_rights_zero_leaks / enforce_rights
        def leak_contractor(p, rows):
            if p == "user:kestrel" and rows:
                bad = [dict(r) for r in rows]
                bad[0]["ticket.member"] = "RAW LEAKED ROBOT NAME"
                return bad
            return rows

        st_leak = ent.run_monthly_close(self.staging, "2026-11", extra_ctx={"_tamper_read": leak_contractor})
        self.assertEqual(st_leak["status"], "failed")
        self.assertEqual(st_leak["failed_at"], "enforce_rights")
        self.assertIn("leaked unmasked member", st_leak["why"])


class TestStep6SemanticPmpm(unittest.TestCase):
    """Requirement 6: semantic-layer PMPM view matches exact Decimal math; unapproved measure refused."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.staging = ent.build_demo_staging(os.path.join(self.tmp.name, "staging"), "2026-11")

    def tearDown(self):
        self.tmp.cleanup()

    def test_pmpm_exact_math_and_receipt_and_html(self):
        out_dir = os.path.join(self.tmp.name, "out")
        st = ent.run_monthly_close(self.staging, "2026-11", out_dir=out_dir)
        self.assertEqual(st["status"], "waiting")
        ctx = st["ctx"]
        pmpm = ctx["pmpm"]
        self.assertTrue(pmpm["receipt"].startswith("query-"))
        self.assertTrue(os.path.exists(ctx["pmpm_html"]))
        with open(ctx["pmpm_html"], encoding="utf-8") as fh:
            self.assertIn("semantic_layer.plan()", fh.read())

        # Cross-check overall PMPM against exact reconciled Decimal capitation / active member-months
        want_cap = sum((c["capitation_amount"] for c in ctx["reconciled_caps"]), Decimal("0"))
        want_mm = sum(1 for v in ctx["roster"].values() if v["active"])
        ov = pmpm["overall"][0]
        self.assertEqual(ov["member_months"], want_mm)
        self.assertAlmostEqual(ov["capitation_paid"], float(want_cap), places=2)
        self.assertAlmostEqual(ov["pmpm"], round(float(want_cap / want_mm), 2), places=2)

    def test_known_bad_unapproved_measure_refused_by_semantic_layer(self):
        st = ent.run_monthly_close(self.staging, "2026-11")
        sconn = st["ctx"]["semantic_conn"]
        sl.admit_rows(sconn, "draft-pmpm", [
            ("term:pmpm_draft", "meaning", "Unapproved draft PMPM"),
            ("term:pmpm_draft", "type", "decimal"), ("term:pmpm_draft", "grain", "month"),
            ("term:pmpm_draft", "period_anchor", "pay_date"), ("term:pmpm_draft", "owner", "gearwell"),
            ("field:pmpm_draft", "label", "Draft PMPM"), ("field:pmpm_draft", "role", "measure"),
            ("field:pmpm_draft", "entity_kind", "gw_cap"), ("field:pmpm_draft", "source_attr", "cap_amount"),
            ("field:pmpm_draft", "transform", "none"), ("field:pmpm_draft", "aggregation", "sum"),
            ("field:pmpm_draft", "additivity", "additive"), ("field:pmpm_draft", "sensitivity", "internal"),
        ], "2026-11-10T12:00Z", origin="inferred", policy={"name": "strict-draft", "auto_approve": ()})
        res = sl.plan(sconn, {"measures": ["pmpm_draft"], "dimensions": []}, record=False)
        self.assertEqual(res["status"], "refused: unapproved definition")


if __name__ == "__main__":
    unittest.main(verbosity=2)
