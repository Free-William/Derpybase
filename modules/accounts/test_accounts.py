# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for accounts: each feature with the known-bad case it must refuse."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import accounts as ac  # noqa: E402
import steps as st  # noqa: E402

rt, k = ac.rt, ac.k


def latest(c):
    """The time a person acts in these tests: the latest the store has recorded."""
    return k._latest_time(c)
NOW, TODAY = "2026-12-12T06:00Z", "2026-12-12"
IDP = "https://login.heronwood.example"


def m06_claims():
    data = {}
    for x in rt.read_csv("demo-claims.csv"):
        data.setdefault(x["entity"], {})[x["attr"]] = x["value"]
    return {e for e, d in data.items() if d.get("claim.member") == "m06"}


class SignIn(unittest.TestCase):
    def setUp(self):
        self.c = ac.demo()

    def test_active_account_signs_in_as_its_principal(self):
        s = ac.sign_in(self.c, IDP, "8f3a-alice", NOW, on=TODAY)
        self.assertEqual((s["principal"], s["refused"]), ("user:alice", None))

    def test_suspended_account_is_refused(self):
        s = ac.sign_in(self.c, "urn:contractor-idp.example", "frank@contractor.example", NOW, on=TODAY)
        self.assertIsNone(s["principal"])
        self.assertIn("suspended", s["refused"])

    def test_suspension_is_dated(self):   # before the suspension was approved, frank could sign in
        s = ac.sign_in(self.c, "urn:contractor-idp.example", "frank@contractor.example", "2026-12-04T00:00Z")
        self.assertEqual(s["principal"], "user:frank")

    def test_unknown_identity_and_wrong_issuer_are_refused(self):
        self.assertIsNotNone(ac.sign_in(self.c, IDP, "nobody", NOW)["refused"])
        self.assertIsNotNone(ac.sign_in(self.c, "https://evil.example", "8f3a-alice", NOW)["refused"])

    def test_proposed_sign_in_method_grants_nothing(self):
        ac.propose(self.c, "new-signin", [{"entity": "signin:alice-2", "attr": a, "value": v} for a, v in
                                          (("acct.account", "acct:alice"), ("acct.method", "oidc"),
                                           ("acct.issuer", IDP), ("acct.subject", "second-alice"))], NOW, "user:sam")
        s = ac.sign_in(self.c, IDP, "second-alice", NOW)
        self.assertIsNone(s["principal"])
        self.assertIn("proposed", s["refused"] or "")

    def test_one_identity_on_two_accounts_is_refused(self):
        ac.propose(self.c, "dup", [{"entity": "signin:dup", "attr": a, "value": v} for a, v in
                                   (("acct.account", "acct:bob"), ("acct.method", "oidc"), ("acct.issuer", IDP),
                                    ("acct.subject", "8f3a-alice"))], NOW, "user:sam")
        ac.approve(self.c, "signin:dup", "user:carol", "dup-1", NOW)
        s = ac.sign_in(self.c, IDP, "8f3a-alice", NOW)
        self.assertIsNone(s["principal"])
        self.assertIn("more than one account", s["refused"])

    def test_every_attempt_writes_a_receipt(self):
        s = ac.sign_in(self.c, IDP, "nobody", NOW)
        self.assertEqual(k.receipts(self.c, s["receipt"])[0][3], "refused")

    def test_suspended_account_reads_nothing(self):
        r = ac.read_signed_in(self.c, "urn:contractor-idp.example", "frank@contractor.example", "claim", "project:claims",
                              NOW, on=TODAY)
        self.assertEqual(r["rows"], [])
        self.assertIn("suspended", r["refused"])

    def test_signed_in_read_matches_rights_read(self):
        a = ac.read_signed_in(self.c, IDP, "8f3a-alice", "claim", "project:claims", NOW, on=TODAY)
        b = rt.read(self.c, "user:alice", "claim", "project:claims", NOW, on=TODAY, record=False)
        self.assertEqual(a["rows"], b["rows"])
        self.assertTrue(a["rows"])


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.c = ac.demo()

    def test_closed_account_cannot_come_back(self):
        ac.change_status(self.c, "acct:bob", "closed", "user:sam", NOW)
        ac.approve(self.c, "acct:bob", "user:carol", "close-bob", NOW)
        ac.change_status(self.c, "acct:bob", "active", "user:sam", "2026-12-12T07:00Z")
        with self.assertRaises(k.Refusal) as e:
            ac.approve(self.c, "acct:bob", "user:carol", "reopen-bob", "2026-12-12T07:00Z")
        self.assertIn("no move from closed to active", str(e.exception))

    def test_four_eyes_on_accounts(self):
        ac.change_status(self.c, "acct:bob", "suspended", "user:sam", NOW)
        with self.assertRaises(k.Refusal):
            ac.approve(self.c, "acct:bob", "user:sam", "self-1", NOW)

    def test_approver_needs_set_accounts(self):
        ac.change_status(self.c, "acct:bob", "suspended", "user:sam", NOW)
        with self.assertRaises(k.Refusal) as e:
            ac.approve(self.c, "acct:bob", "user:alice", "alice-1", NOW)
        self.assertIn("set_accounts", str(e.exception))

    def test_entity_no_approvers_row_covers_is_refused(self):
        rt._stage_admit(self.c, "sneak", [{"entity": "claim:c01", "attr": "claim.dx", "value": "none"}], NOW, "user:bob",
                        rt.STRICT)
        with self.assertRaises(k.Refusal) as e:
            ac.approve(self.c, "claim:c01", "user:sam", "x-1", NOW)
        self.assertIn("no approvers row", str(e.exception))


class RoleAdmin(unittest.TestCase):
    def setUp(self):
        self.c = ac.demo()

    def test_added_member_waits_then_counts(self):
        eid = ac.add_member(self.c, "user:bob", "grp:east-analysts", "user:sam", NOW)
        screen = ac.role_admin(self.c, NOW, TODAY)
        self.assertIn({"member": "user:bob", "edge": eid, "state": "waiting to be added"}, screen["grp:east-analysts"])
        self.assertNotIn("grp:east-analysts", rt.Rights(self.c, NOW, TODAY).groups("user:bob"))
        ac.approve(self.c, eid, "user:pat", "add-bob", "2026-12-12T06:30Z")
        self.assertIn("grp:east-analysts", rt.Rights(self.c, "2026-12-12T06:30Z", TODAY).groups("user:bob"))

    def test_ending_a_membership_stands_until_approved_and_its_last_day(self):
        edge = "edge:member-alice-east-analysts"
        ac.end_member(self.c, edge, "user:sam", NOW, "2026-12-20")
        self.assertIn("waiting to end", [m["state"] for m in ac.role_admin(self.c, NOW, TODAY)["grp:east-analysts"]])
        self.assertIn("grp:east-analysts", rt.Rights(self.c, NOW, TODAY).groups("user:alice"))
        ac.approve(self.c, edge, "user:pat", "end-alice", "2026-12-12T06:30Z")
        self.assertIn("grp:east-analysts", rt.Rights(self.c, "2026-12-12T06:30Z", "2026-12-20").groups("user:alice"))
        self.assertNotIn("grp:east-analysts", rt.Rights(self.c, "2026-12-12T06:30Z", "2026-12-21").groups("user:alice"))


class WhatIf(unittest.TestCase):
    def setUp(self):
        self.c = ac.demo()

    def test_preview_respects_suspension(self):
        w = ac.what_if(self.c, "user:dana", "user:frank", NOW, TODAY, join=["grp:east-analysts"])
        self.assertEqual(w["can_read"], [False, False])
        self.assertEqual(w["readable_rows_gained"], [])

    def test_preview_requires_known_principal_approved_group_and_direct_leave(self):
        rt.propose(self.c, "new-group", [{"entity": "grp:new", "attr": "rights.kind", "value": "group"}],
                   NOW, "user:sam")
        for p, change in [("user:unknown", {"join": ["grp:analysts"]}),
                          ("user:alice", {"join": ["grp:new"]}), ("user:alice", {"leave": ["grp:analysts"]})]:
            with self.subTest(p=p, change=change), self.assertRaises(k.Refusal):
                ac.what_if(self.c, "user:dana", p, NOW, TODAY, **change)

    def test_what_if_matches_doing_it_and_writes_nothing(self):
        before = self.c.execute("SELECT COUNT(*) FROM store").fetchone()[0]
        w = ac.what_if(self.c, "user:dana", "user:bob", NOW, TODAY, join=["grp:east-analysts"])
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM store").fetchone()[0], before)
        self.assertTrue(w["rows_gained"])
        old = {e for e, d in rt.Rights(self.c, NOW, TODAY).visible("user:bob", "claim").items() if d["visible"]}
        eid = ac.add_member(self.c, "user:bob", "grp:east-analysts", "user:sam", NOW)
        ac.approve(self.c, eid, "user:pat", "do-it", "2026-12-12T06:30Z")
        new = {e for e, d in rt.Rights(self.c, "2026-12-12T06:30Z", TODAY).visible("user:bob", "claim").items() if d["visible"]}
        self.assertEqual(sorted(new - old), w["rows_gained"])
        self.assertEqual(sorted(old - new), w["rows_lost"])

    def test_leaving_contractors_gives_frank_download_back(self):
        w = ac.what_if(self.c, "user:dana", "user:frank", NOW, TODAY, leave=["grp:contractors"])
        self.assertIn("download_summary on project:claims", w["capabilities_gained"])

    def test_shows_no_values(self):
        w = ac.what_if(self.c, "user:dana", "user:bob", NOW, TODAY, join=["grp:east-analysts"])
        self.assertTrue(all(x.startswith("claim:") for x in w["rows_gained"]))
        self.assertNotIn("1972.42", repr(w))

    def test_needs_audit_or_set_rights(self):
        with self.assertRaises(k.Refusal):
            ac.what_if(self.c, "user:alice", "user:bob", NOW, TODAY, join=["grp:east-analysts"])

    def test_unknown_group_is_refused(self):
        with self.assertRaises(k.Refusal):
            ac.what_if(self.c, "user:dana", "user:bob", NOW, TODAY, join=["grp:nope"])


class Audit(unittest.TestCase):
    def setUp(self):
        self.c = ac.demo()

    def test_who_changed_which_right(self):
        a = ac.rights_audit(self.c, "user:dana", NOW, entity="acct:frank")
        susp = [x for x in a["changes"] if x["attr"] == "acct.status" and x["value"] == "suspended" and x["state"] == "approved"]
        self.assertEqual(len(susp), 1)
        self.assertEqual((susp[0]["proposed_by"], susp[0]["decided_by"], susp[0]["was"]), ("user:sam", "user:carol", "active"))

    def test_failed_sign_ins_are_in_the_audit(self):
        ac.sign_in(self.c, IDP, "nobody", NOW)
        self.assertIn("refused", [x["result"] for x in ac.rights_audit(self.c, "user:dana", NOW)["sign_ins"]])

    def test_needs_audit_rights(self):
        with self.assertRaises(k.Refusal):
            ac.rights_audit(self.c, "user:bob", NOW)


class Requests(unittest.TestCase):
    def setUp(self):
        self.c = ac.demo()

    def run_req(self, kind, asked_by="user:member-m06", out_dir=None, **kw):
        ac.ask(self.c, "req:r1", "acct:m06", kind, asked_by, NOW, **kw)
        return ac.handle(self.c, "req:r1", "user:pat", NOW, on=TODAY, out_dir=out_dir)

    def test_see_finds_exactly_their_records_and_masks_other_people(self):
        s = self.run_req("see")
        self.assertEqual(s["status"], "done")
        ans = s["ctx"]["answer"]
        self.assertEqual(set(ans["records"]), m06_claims())
        self.assertTrue(m06_claims())
        flat = repr(ans["records"])
        self.assertNotIn("user:erin", flat)
        self.assertIn("[another person]", flat)

    def test_expired_record_keeps_its_region_and_masks_former_staff(self):
        rows = [("user:former", "rights.kind", "user"), ("claim:past", "claim.member", "m06"),
                ("claim:past", "claim.region", "East"), ("claim:past", "claim.vip", "no"),
                ("claim:past", "claim.care_manager", "user:former")]
        k.stage(self.c, "past", [{"source_row": str(i), "entity": e, "attr": a, "value": v,
                                  "valid_to": "2026-11-30", "source": "warehouse", "origin": "supplied"}
                                 for i, (e, a, v) in enumerate(rows)])
        k.admit(self.c, "past", "2026-12-11T00:00Z")
        ans = self.run_req("see")["ctx"]["answer"]
        self.assertEqual(ans["records"]["claim:past"]["claim.care_manager"], "[another person]")
        self.assertIn("user:alice", ans["viewers"]["claim:past"])

    def test_row_visibility_alone_does_not_make_a_reader(self):
        from unittest.mock import patch
        ctx = self.run_req("see")["ctx"]
        snap = ctx["rights"]
        with patch.object(snap, "can", return_value={"allowed": False}):
            ac.who_could_see(ctx)
        self.assertTrue(ctx["viewers"])
        self.assertFalse(any(ctx["viewers"].values()))

    def test_see_lists_who_could_see_each_record(self):
        s = self.run_req("see")
        snap = rt.Rights(self.c, NOW, TODAY)
        reads = {p: rt.read(self.c, p, "claim", "project:claims", NOW, on=TODAY, record=False)
                 for p in snap.principals()}
        for ent, viewers in s["ctx"]["answer"]["viewers"].items():
            expected = sorted(p for p, result in reads.items() if any(r["entity"] == ent for r in result["rows"]))
            self.assertEqual(viewers, expected)

    def test_someone_else_asking_fails_at_verify(self):
        s = self.run_req("see", asked_by="user:bob")
        self.assertEqual((s["status"], s.get("failed_at")), ("failed", "verify"))

    def test_handler_needs_handle_requests(self):
        ac.ask(self.c, "req:r2", "acct:m06", "see", "user:member-m06", NOW)
        with self.assertRaises(k.Refusal):
            ac.handle(self.c, "req:r2", "user:alice", NOW, on=TODAY)

    def test_unknown_kind_is_refused(self):
        with self.assertRaises(k.Refusal):
            ac.ask(self.c, "req:r3", "acct:m06", "sell", "user:member-m06", NOW)

    def test_export_files_read_back_to_their_digests(self):
        with tempfile.TemporaryDirectory() as d:
            s = self.run_req("export", out_dir=d)
            self.assertEqual(s["status"], "done")
            import hashlib
            for name, digest in s["ctx"]["digests"].items():
                with open(os.path.join(d, name), encoding="utf-8", newline="") as f:
                    self.assertEqual(hashlib.sha256(f.read().encode()).hexdigest(), digest)

    def test_scope_protects_payment_and_membership(self):
        for attr in ("claim.amount", "claim.payer", "claim.member"):
            with self.subTest(attr=attr):
                ctx = {"req": {"req.target": "claim:c01." + attr}, "records": {"claim:c01": {attr: "x"}},
                       "links": [{"acct.kind": "claim.member"}]}
                self.assertFalse(ac.check_target(ctx)[0])

    def test_decision_requires_the_original_pending_statement(self):
        s = self.run_req("correct", target="claim:c01.claim.dx", value="asthma")
        self.assertEqual(s["status"], "waiting")
        rt.propose(self.c, "revision", [{"entity": "claim:c01", "attr": "claim.dx", "value": "flu"}],
                   "2026-12-12T06:01Z", "user:sam")
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:carol", at=latest(self.c), approve_it=True, decision_id="review")

    def test_a_prior_proposer_cannot_decide_the_correction(self):
        rt.propose(self.c, "prior", [{"entity": "claim:c01", "attr": "claim.dx", "value": "flu"}],
                   "2026-12-11T06:01Z", "user:carol")
        s = self.run_req("correct", target="claim:c01.claim.dx", value="asthma")
        self.assertEqual(s["status"], "waiting")
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:carol", at=latest(self.c), approve_it=False, decision_id="review")

    def test_correction_waits_beside_the_original_and_requester_cannot_decide(self):
        target = sorted(m06_claims())[0]
        s = self.run_req("correct", target=target + ".claim.dx", value="asthma")
        self.assertEqual((s["status"], s["waiting_on"]), ("waiting", "decide"))
        cur = self.c.execute("SELECT value, approval FROM current WHERE entity=? AND attr='claim.dx'", (target,)).fetchall()
        self.assertIn(("asthma", "proposed"), cur)
        self.assertEqual(len([x for x in cur if x[1] == "approved"]), 1)
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:member-m06", at=latest(self.c), approve_it=True, decision_id="c-self")
        with self.assertRaises(k.Refusal):   # break-it DSAR-02: handling requests isn't deciding them
            ac.resume_request(self.c, s, "user:pat", at=latest(self.c), approve_it=True, decision_id="c-pat")
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:bob", at=latest(self.c), approve_it=True, decision_id="c-bob")
        s = ac.resume_request(self.c, s, "user:carol", at=latest(self.c), approve_it=True, decision_id="c-carol")
        self.assertEqual(s["status"], "done")
        self.assertEqual(self.c.execute("SELECT value FROM current WHERE entity=? AND attr='claim.dx' AND approval='approved'",
                                        (target,)).fetchone()[0], "asthma")

    def test_correction_to_someone_elses_claim_fails_at_scope(self):
        s = self.run_req("correct", target="claim:c02.claim.dx", value="asthma")
        self.assertEqual((s["status"], s["failed_at"]), ("failed", "scope"))

    def test_forget_erases_every_version_keeps_what_law_keeps_and_lists_copies(self):
        target = sorted(m06_claims())[0]
        k.stage(self.c, "dx-fix", [{"source_row": "1", "entity": target, "attr": "claim.dx", "value": "flu",
                                    "source": "warehouse", "origin": "supplied"}])
        k.admit(self.c, "dx-fix", "2026-12-11T00:00Z")   # an older version now sits in history
        s = self.run_req("forget")
        self.assertEqual((s["status"], s["waiting_on"]), ("waiting", "approve"))
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:member-m06", at=latest(self.c), approve_it=True, decision_id="f-self",
                              digest=s["ctx"]["erase_digest"])
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:bob", at=latest(self.c), approve_it=True, decision_id="f-bob", digest=s["ctx"]["erase_digest"])
        with self.assertRaises(k.Refusal):   # an approval of a list nobody reviewed
            ac.resume_request(self.c, s, "user:dana", at=latest(self.c), approve_it=True, decision_id="f-stale", digest="0" * 64)
        s = ac.resume_request(self.c, s, "user:dana", at=latest(self.c), approve_it=True, decision_id="f-dana",
                              digest=s["ctx"]["erase_digest"])
        self.assertEqual((s["status"], s["waiting_on"]), ("waiting", "close"), s.get("why"))
        with self.assertRaises(k.Refusal):   # the handler proposed the closing, so can't approve it
            ac.resume_request(self.c, s, "user:pat", at=latest(self.c), approve_it=True, decision_id="f-close-pat")
        s = ac.resume_request(self.c, s, "user:carol", at=latest(self.c), approve_it=True, decision_id="f-close")
        self.assertEqual(s["status"], "done", s.get("why"))
        self.assertEqual(ac.sign_in(self.c, "https://members.heronwood.example", "member-m06", "2026-12-12T07:00Z")["refused"],
                         "no approved sign-in method matches that issuer and subject")
        for ent in m06_claims():
            for table in ("store", "intake", "outcomes"):
                vals = [v for (v,) in self.c.execute("SELECT value FROM %s WHERE entity=? AND attr IN ('claim.member','claim.dx')"
                                                     % table, (ent,))]
                self.assertTrue(all(v == ac.ERASED for v in vals), (table, ent, vals))
            amount = self.c.execute("SELECT value FROM current WHERE entity=? AND attr='claim.amount'", (ent,)).fetchone()[0]
            self.assertNotEqual(amount, ac.ERASED)   # kept by a retention row
        self.assertEqual(len(s["ctx"]["copies"]), len(ac.read_csv("copies.csv")))
        again = ac.ask(self.c, "req:r9", "acct:m06", "see", "user:member-m06", "2026-12-12T07:00Z")
        s2 = ac.handle(self.c, again, "user:pat", "2026-12-12T07:00Z", on=TODAY)
        self.assertEqual(s2["ctx"]["records"], {})

    def test_refused_erase_ends_the_request_and_erases_nothing(self):
        s = self.run_req("forget")
        s = ac.resume_request(self.c, s, "user:dana", at=latest(self.c), approve_it=False, decision_id="f-no")
        self.assertEqual((s["status"], s["failed_at"]), ("failed", "approve"))
        self.assertFalse(self.c.execute("SELECT 1 FROM store WHERE value=?", (ac.ERASED,)).fetchone())

    def test_erase_tool_without_a_decision_fails(self):
        s = self.run_req("forget")
        s["ctx"]["erase_decision"] = None
        ok, why = ac.erase(s["ctx"])
        self.assertFalse(ok, why)

    def test_deadlines(self):
        ac.ask(self.c, "req:r4", "acct:m06", "see", "user:member-m06", NOW)
        self.assertFalse(ac.due(self.c, NOW, "2027-01-11")[0]["overdue"])
        self.assertTrue(ac.due(self.c, NOW, "2027-01-12")[0]["overdue"])


class Handoffs(unittest.TestCase):
    def setUp(self):
        self.c = ac.demo()

    def test_one_row_moves_a_tool_step_to_a_person_and_the_result_is_the_same(self):
        ac.ask(self.c, "req:r1", "acct:m06", "see", "user:member-m06", NOW)
        auto = ac.handle(self.c, "req:r1", "user:pat", NOW, on=TODAY)
        ac.ask(self.c, "req:r2", "acct:m06", "see", "user:member-m06", NOW)   # a closed request doesn't rerun (C86-A3)
        hand = ac.handle(self.c, "req:r2", "user:pat", NOW, on=TODAY,
                         handoffs=[{"task_kind": "see", "step": "others", "done_by": "person", "why": "privacy wants to look"}])
        self.assertEqual((hand["status"], hand["waiting_on"]), ("waiting", "others"))
        hand["ctx"]["shown"] = auto["ctx"]["shown"]   # the person masks by hand and gets what the tool got
        hand = ac.resume_request(self.c, hand, "user:pat", at=latest(self.c), ok=True)
        self.assertEqual(hand["status"], "done")
        self.assertEqual(hand["ctx"]["answer"]["records"], auto["ctx"]["answer"]["records"])

    def test_handoff_outside_can_do_is_refused(self):
        with self.assertRaises(ValueError):
            st.plan("see", ac.ROWS, [{"task_kind": "see", "step": "gather", "done_by": "person"}])
        with self.assertRaises(ValueError):
            st.plan("forget", ac.ROWS, [{"task_kind": "forget", "step": "approve", "done_by": "tool"}])

    def test_every_step_names_a_check_and_a_known_bad_case(self):
        for s in ac.read_csv("steps.csv"):
            self.assertTrue(s["check"] and s["known_bad"], s)
            self.assertTrue(s["done_by"] in s["can_do"].split("|"), s)
            if s["tool"]:
                self.assertIn(s["tool"], ac.TOOLS, s)



class BreakIt(unittest.TestCase):
    """Antigravity's break-it round on master 3ce0312e (2026-12-24): each critical finding, as a test."""

    def setUp(self):
        self.c = ac.demo()

    def ask(self, req, acct, kind, by, **kw):
        ac.ask(self.c, req, acct, kind, by, NOW, **kw)
        return ac.handle(self.c, req, "user:pat", NOW, on=TODAY)

    def test_dsar01_a_care_manager_sees_only_their_own_records(self):
        s = self.ask("req:f1", "acct:frank", "see", "user:frank")
        self.assertEqual(s["ctx"]["records"], {})
        s = self.ask("req:f2", "acct:frank", "correct", "user:frank", target="claim:c04.claim.amount", value="0.01")
        self.assertEqual((s["status"], s["failed_at"]), ("failed", "scope"))

    def test_dsar01_forget_for_a_care_manager_erases_no_patient(self):
        s = self.ask("req:f3", "acct:frank", "forget", "user:frank")
        self.assertEqual(s["ctx"]["to_erase"], [])

    def test_dsar03_forget_reaches_expired_rows_holds_and_old_requests(self):
        target = sorted(m06_claims())[0]
        k.stage(self.c, "old", [{"source_row": "1", "entity": "claim:old-m06", "attr": a, "value": v, "valid_to": "2025-01-31",
                                 "source": "warehouse", "origin": "supplied"} for a, v in (("claim.member", "m06"), ("claim.dx", "gout"))])
        k.admit(self.c, "old", "2026-12-11T00:00Z")
        self.c.execute("INSERT INTO holds (batch_id, source_row, entity, attr, value, code, reason, held_at) VALUES "
                       "('h', '1', 'claim:held-m06', 'claim.member', 'm06', 'X', 'held', '2026-12-11T00:00Z'),"
                       "('h', '1', 'claim:held-m06', 'claim.dx', 'migraine', 'X', 'held', '2026-12-11T00:00Z')")
        ac.ask(self.c, "req:r0", "acct:m06", "correct", "user:member-m06", "2026-12-11T01:00Z",
               target=target + ".claim.dx", value="my-secret-dx")
        s = self.ask("req:r1", "acct:m06", "forget", "user:member-m06")
        self.assertIn("claim:old-m06", s["ctx"]["records"])
        self.assertIn("claim:held-m06", s["ctx"]["records"])
        s = ac.resume_request(self.c, s, "user:dana", at=latest(self.c), approve_it=True, decision_id="f", digest=s["ctx"]["erase_digest"])
        self.assertTrue(
            self.c.execute(
                "SELECT 1 FROM current WHERE entity='acct:m06' AND attr='acct.status' AND value='closed' AND approval='proposed'"
            ).fetchone(),
            "erase must propose closing the forgotten account",
        )
        s = ac.resume_request(self.c, s, "user:carol", at=latest(self.c), approve_it=True, decision_id="fc")
        self.assertEqual(s["status"], "done", s.get("why"))
        for secret in ("gout", "migraine", "my-secret-dx"):
            for table, col in (("store", "value"), ("holds", "value"), ("intake", "value"), ("receipts", "detail")):
                hit = self.c.execute("SELECT count(*) FROM %s WHERE %s LIKE ?" % (table, col), ("%" + secret + "%",)).fetchone()[0]
                self.assertEqual(hit, 0, (secret, table))
        # the sign-in subject and label go; the principal id stays as the key of the audit trail
        for table in ("store", "intake"):
            vals = {v for (v,) in self.c.execute("SELECT value FROM %s WHERE (entity='signin:m06-oidc' AND attr='acct.subject')"
                                                 " OR (entity='acct:m06' AND attr='acct.label')" % table)}
            self.assertEqual(vals, {ac.ERASED}, table)
        self.assertEqual(ac.Accounts(self.c, "2026-12-12T07:00Z").accounts()["acct:m06"]["acct.status"], "closed")

    def test_acct01_a_later_close_beats_an_earlier_dated_active(self):
        rt.propose_and_approve(self.c, "zed-user", [{"entity": "user:zed", "attr": "rights.kind", "value": "user"}],
                               "2026-12-05T23:00Z", "user:pat", "user:sam", "2026-12-05T23:01Z")
        rows = [{"entity": "acct:zed", "attr": a, "value": v, "valid_from": "2026-12-01"}
                for a, v in (("acct.principal", "user:zed"), ("acct.status", "active"))]
        rows += [{"entity": "signin:zed", "attr": a, "value": v, "valid_from": "2026-12-01"}
                 for a, v in (("acct.account", "acct:zed"), ("acct.method", "oidc"), ("acct.issuer", "i"), ("acct.subject", "z"))]
        ac.propose(self.c, "zed", rows, "2026-12-06T00:00Z", "user:sam")
        ac.approve(self.c, "acct:zed", "user:carol", "z1", "2026-12-06T00:01Z")
        ac.approve(self.c, "signin:zed", "user:carol", "z2", "2026-12-06T00:01Z")
        self.assertIsNone(ac.sign_in(self.c, "i", "z", "2026-12-06T01:00Z", on="2026-12-06")["refused"])
        ac.change_status(self.c, "acct:zed", "closed", "user:sam", "2026-12-07T00:00Z")
        ac.approve(self.c, "acct:zed", "user:carol", "z3", "2026-12-07T00:01Z")
        self.assertEqual(ac.sign_in(self.c, "i", "z", NOW, on=TODAY)["refused"], "the account acct:zed is closed")

    def test_acct05_set_rights_cannot_approve_an_account_and_closed_stays_closed(self):
        ac.change_status(self.c, "acct:frank", "active", "user:dana", "2026-12-08T00:00Z")
        with self.assertRaises(k.Refusal):
            rt.approve(self.c, "acct:frank", "user:sam", "x", "2026-12-08T00:01Z")
        ac.change_status(self.c, "acct:bob", "closed", "user:sam", "2026-12-08T00:02Z")
        ac.approve(self.c, "acct:bob", "user:carol", "b1", "2026-12-08T00:03Z")
        ac.change_status(self.c, "acct:bob", "active", "user:sam", "2026-12-08T00:04Z")
        with self.assertRaises(k.Refusal):
            ac.approve(self.c, "acct:bob", "user:carol", "b2", "2026-12-08T00:05Z")

    def test_approving_a_sign_in_needs_set_accounts(self):
        ac.propose(self.c, "new-signin", [{"entity": "signin:bob-key", "attr": a, "value": v} for a, v in
                                          (("acct.account", "acct:bob"), ("acct.method", "passkey"),
                                           ("acct.issuer", "https://login.heronwood.example"), ("acct.subject", "bob-key"))],
                   NOW, "user:sam")
        with self.assertRaises(k.Refusal):
            ac.approve(self.c, "signin:bob-key", "user:dana", "s1", "2026-12-12T06:01Z")

    def test_dsar02_a_requester_who_holds_correct_data_still_cannot_decide_their_own(self):
        rt.propose_and_approve(self.c, "g2", [{"entity": "grant:m06-correct", "attr": "rights." + a, "value": v}
                                              for a, v in (("principal", "user:member-m06"), ("object", "requests"),
                                                           ("capability", "correct_data"), ("effect", "allow"))],
                               "2026-12-12T05:00Z", "user:pat", "user:sam", "2026-12-12T05:01Z")
        target = sorted(m06_claims())[0]
        s = self.ask("req:c1", "acct:m06", "correct", "user:member-m06", target=target + ".claim.dx", value="asthma")
        with self.assertRaisesRegex(k.Refusal, "asked for this correction"):
            ac.resume_request(self.c, s, "user:member-m06", at=latest(self.c), approve_it=True, decision_id="self")

    def test_acct06_an_expired_grant_grants_nothing(self):
        rt.propose_and_approve(self.c, "g", [{"entity": "grant:dana-acc", "attr": "rights." + a, "value": v, "valid_to": "2026-12-07"}
                                             for a, v in (("principal", "user:dana"), ("object", "accounts"),
                                                          ("capability", "set_accounts"), ("effect", "allow"))],
                               "2026-12-06T10:00Z", "user:pat", "user:sam", "2026-12-06T10:01Z")
        ac.change_status(self.c, "acct:bob", "suspended", "user:sam", "2026-12-10T00:00Z")
        with self.assertRaises(k.Refusal):
            ac.approve(self.c, "acct:bob", "user:dana", "y", "2026-12-10T00:01Z")
        with self.assertRaises(k.Refusal):
            ac.rights_audit(self.c, "user:bob", NOW)


class BreakItRest(unittest.TestCase):
    """The non-critical accounts findings from the same round (ACCT-02..10, DSAR-05..07, WHATIF-01/04)."""

    def setUp(self):
        self.c = ac.demo()

    def zed(self, signin_rows=None, principal="user:zed", at="2026-12-06T00:00Z"):
        rt.propose_and_approve(self.c, "zed-user", [{"entity": "user:zed", "attr": "rights.kind", "value": "user"}],
                               at, "user:pat", "user:sam", at[:-3] + "01Z")
        rows = [{"entity": "acct:zed", "attr": a, "value": v} for a, v in (("acct.principal", principal), ("acct.status", "active"))]
        rows += signin_rows or [{"entity": "signin:zed", "attr": a, "value": v} for a, v in
                                (("acct.account", "acct:zed"), ("acct.method", "oidc"), ("acct.issuer", "i"), ("acct.subject", "z"))]
        ac.propose(self.c, "zed", rows, at[:-3] + "02Z", "user:sam")

    def test_acct02_an_expired_sign_in_row_refuses_without_a_date(self):
        self.zed([{"entity": "signin:zed", "attr": a, "value": v, "valid_to": "2026-12-08"} for a, v in
                  (("acct.account", "acct:zed"), ("acct.method", "oidc"), ("acct.issuer", "i"), ("acct.subject", "z"))])
        ac.approve(self.c, "acct:zed", "user:carol", "z1", "2026-12-06T00:03Z")
        ac.approve(self.c, "signin:zed", "user:carol", "z2", "2026-12-06T00:03Z")
        self.assertIsNone(ac.sign_in(self.c, "i", "z", "2026-12-07T00:00Z")["refused"])
        self.assertIsNotNone(ac.sign_in(self.c, "i", "z", NOW)["refused"])

    def test_acct03_a_sign_in_with_no_method_refuses(self):
        self.zed([{"entity": "signin:zed", "attr": a, "value": v} for a, v in
                  (("acct.account", "acct:zed"), ("acct.issuer", "i"), ("acct.subject", "z"))])
        ac.approve(self.c, "acct:zed", "user:carol", "z1", "2026-12-06T00:03Z")
        ac.approve(self.c, "signin:zed", "user:carol", "z2", "2026-12-06T00:03Z")
        self.assertIn("method", ac.sign_in(self.c, "i", "z", NOW)["refused"])

    def test_acct04_an_account_cannot_sign_in_as_a_group(self):
        self.zed(principal="grp:privacy")
        with self.assertRaises(k.Refusal):
            ac.approve(self.c, "acct:zed", "user:carol", "z1", "2026-12-06T00:03Z")

    def test_acct07_two_waiting_moves_are_refused(self):
        ac.change_status(self.c, "acct:bob", "suspended", "user:sam", "2026-12-08T00:00Z")
        ac.propose(self.c, "b2", [{"entity": "acct:bob", "attr": "acct.status", "value": "closed", "valid_from": "2026-12-09"}],
                   "2026-12-08T00:01Z", "user:sam")
        with self.assertRaises(k.Refusal):
            ac.approve(self.c, "acct:bob", "user:carol", "b", "2026-12-08T00:02Z")

    def test_acct08_re_proposing_does_not_wash_out_who_started(self):
        ac.change_status(self.c, "acct:bob", "suspended", "user:sam", "2026-12-08T00:00Z")
        ac.change_status(self.c, "acct:bob", "suspended", "user:dana", "2026-12-08T00:01Z", batch="again")
        with self.assertRaises(k.Refusal):
            ac.approve(self.c, "acct:bob", "user:sam", "b", "2026-12-08T00:02Z")

    def test_acct09_edges_keep_their_kind_and_spans_stay_forward(self):
        self.assertNotEqual(ac.add_member(self.c, "user:x", "grp:auditors", "user:sam", NOW),
                            ac.add_member(self.c, "agent:x", "grp:auditors", "user:sam", "2026-12-12T06:01Z"))
        ac.add_member(self.c, "user:bob", "grp:auditors", "user:sam", "2026-12-12T06:02Z", valid_to="2027-01-01")
        bob = [m for m in ac.role_admin(self.c, "2026-12-12T06:03Z", TODAY)["grp:auditors"] if m["member"] == "user:bob"]
        self.assertEqual(bob[0]["state"], "waiting to be added")
        edge = ac.add_member(self.c, "user:alice", "grp:privacy", "user:sam", "2026-12-12T06:04Z", valid_from="2026-12-20")
        ac.approve(self.c, edge, "user:pat", "a", "2026-12-12T06:05Z")
        with self.assertRaises(k.Refusal):
            ac.end_member(self.c, edge, "user:sam", "2026-12-12T06:06Z", "2026-12-15")

    def test_acct10_seconds_and_minutes_name_the_same_moment(self):
        a = ac.rights_audit(self.c, "user:dana", "2026-12-05T10:05Z", entity="acct:frank")
        b = ac.rights_audit(self.c, "user:dana", "2026-12-05T10:05:00Z", entity="acct:frank")
        self.assertEqual(a["changes"], b["changes"])

    def test_dsar05_a_later_proposal_cannot_turn_a_see_into_a_forget_and_done_requests_leave_due(self):
        ac.ask(self.c, "req:r1", "acct:m06", "see", "user:member-m06", NOW)
        ac.propose(self.c, "evil", [{"entity": "req:r1", "attr": "req.kind", "value": "forget"}], "2026-12-12T06:01Z", "user:bob")
        self.assertEqual(ac.Accounts(self.c, "2026-12-12T06:02Z").requests()["req:r1"]["req.kind"], "see")
        self.assertEqual(ac.handle(self.c, "req:r1", "user:pat", "2026-12-12T06:02Z", on=TODAY)["status"], "done")
        self.assertEqual(ac.due(self.c, "2026-12-12T06:03Z", TODAY), [])

    def test_dsar06_a_correction_to_a_dated_row_replaces_it(self):
        k.stage(self.c, "dated", [{"source_row": "1", "entity": "claim:dated-m06", "attr": a, "value": v, "valid_from": "2026-01-01",
                                   "source": "warehouse", "origin": "supplied"} for a, v in (("claim.member", "m06"), ("claim.dx", "flu"))])
        k.admit(self.c, "dated", "2026-12-11T00:00Z")
        ac.ask(self.c, "req:c1", "acct:m06", "correct", "user:member-m06", NOW, target="claim:dated-m06.claim.dx", value="asthma")
        s = ac.handle(self.c, "req:c1", "user:pat", NOW, on=TODAY)
        s = ac.resume_request(self.c, s, "user:carol", at=latest(self.c), approve_it=True, decision_id="c")
        self.assertEqual(s["status"], "done", s.get("why"))
        vals = {v for (e, a, v, appr, *_r) in k.believed(self.c, "2026-12-12T07:00Z", valid_on=TODAY)
                if e == "claim:dated-m06" and a == "claim.dx" and appr == "approved"}
        self.assertEqual(vals, {"asthma"})

    def test_dsar07_blank_values_survive_ask_and_export(self):
        ac.ask(self.c, "req:c2", "acct:m06", "correct", "user:member-m06", NOW, target="x.y", value="")
        # the blank reaches the store as a declared blank (terms.csv says what it means), not dropped
        self.assertIn("req.value", ac.Accounts(self.c, "2026-12-12T06:01Z").requests()["req:c2"])
        ok, why = ac.write_files({"shown": {"claim:z": {"claim.note": None, "claim.dx": "flu"}}, "out_dir": None})
        self.assertTrue(ok, why)

    def test_whatif01_rows_gained_says_whether_a_read_would_show_them(self):
        w = ac.what_if(self.c, "user:dana", "user:bob", NOW, TODAY, join=["grp:east-analysts"])
        if w["can_read"][1]:
            self.assertEqual(w["readable_rows_gained"], w["rows_gained"])
        else:
            self.assertEqual(w["readable_rows_gained"], [])
        r = rt.read(self.c, "user:bob", "claim", "project:claims", NOW, on=TODAY, record=False)
        self.assertEqual(w["can_read"][0], r["refused"] is None)

    def test_whatif04_leaving_ends_only_approved_memberships(self):
        ac.add_member(self.c, "user:bob", "grp:contractors", "user:sam", NOW)   # proposed, not approved
        w = ac.what_if(self.c, "user:dana", "user:bob", "2026-12-12T06:01Z", TODAY, leave=["grp:contractors"])
        self.assertEqual((w["capabilities_gained"], w["rows_gained"]), ([], []))

    def test_a_read_only_preview_writes_no_receipt(self):
        before = self.c.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
        ac.what_if(self.c, "user:dana", "user:bob", NOW, TODAY, join=["grp:east-analysts"], record=False)
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM receipts").fetchone()[0], before)


class Recheck(unittest.TestCase):
    """What Antigravity's and Codex's recheck of PR 1096 still found (2026-12-24)."""

    def setUp(self):
        self.c = ac.demo()

    def grant(self, who, cap, at="2026-12-12T05:00Z"):
        rt.propose_and_approve(self.c, "g-" + cap, [{"entity": "grant:t-" + cap, "attr": "rights." + a, "value": v}
                                                     for a, v in (("principal", who), ("object", "requests"),
                                                                  ("capability", cap), ("effect", "allow"))],
                               at, "user:pat", "user:sam", at)

    def handed(self, kind, step, **kw):
        ac.ask(self.c, "req:h1", "acct:m06", kind, "user:member-m06", NOW, **kw)
        return ac.handle(self.c, "req:h1", "user:pat", NOW, on=TODAY,
                         handoffs=[{"task_kind": kind, "step": step, "done_by": "person"}])

    def test_dsar04_a_handed_verify_needs_a_rightful_person_and_still_checks(self):
        self.grant("user:member-m06", "erase_data")
        self.grant("user:member-m06", "handle_requests", at="2026-12-12T05:10Z")   # even holding it, not on their own
        s = self.handed("forget", "verify")
        self.assertEqual(s["waiting_on"], "verify")
        for who in ("user:frank", "user:member-m06"):
            with self.assertRaises(k.Refusal):
                ac.resume_request(self.c, s, who, at=latest(self.c), ok=True)
        s = ac.resume_request(self.c, s, "user:pat", at=latest(self.c), ok=True)
        self.assertEqual(s["waiting_on"], "approve")
        with self.assertRaises(k.Refusal):   # the subject can't approve their own erase, even with erase_data
            ac.resume_request(self.c, s, "user:member-m06", at=latest(self.c), approve_it=True, decision_id="x", digest=s["ctx"]["erase_digest"])

    def test_dsar04_a_handed_correct_verify_keeps_the_subject_from_deciding(self):
        self.grant("user:member-m06", "correct_data")
        target = sorted(m06_claims())[0]
        s = self.handed("correct", "verify", target=target + ".claim.dx", value="asthma")
        s = ac.resume_request(self.c, s, "user:pat", at=latest(self.c), ok=True)
        self.assertEqual(s["waiting_on"], "decide")
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:member-m06", at=latest(self.c), approve_it=True, decision_id="x")

    def test_dsar04_handed_retain_and_others_fill_what_later_steps_need(self):
        s = ac.resume_request(self.c, self.handed("forget", "retain"), "user:pat", at=latest(self.c), ok=True)
        self.assertEqual(s["waiting_on"], "approve")
        self.assertIn("to_erase", s["ctx"])
        self.c = ac.demo()
        s = ac.resume_request(self.c, self.handed("export", "others"), "user:pat", at=latest(self.c), ok=True)
        self.assertEqual(s["status"], "done", s.get("why"))

    def test_acct01_a_close_in_the_same_minute_still_wins(self):
        rt.propose_and_approve(self.c, "zed-user", [{"entity": "user:zed", "attr": "rights.kind", "value": "user"}],
                               "2026-12-12T06:00Z", "user:pat", "user:sam", "2026-12-12T06:00Z")
        rows = [{"entity": "acct:zed", "attr": a, "value": v, "valid_from": "2026-12-01"}
                for a, v in (("acct.principal", "user:zed"), ("acct.status", "active"))]
        rows += [{"entity": "signin:zed", "attr": a, "value": v} for a, v in
                 (("acct.account", "acct:zed"), ("acct.method", "oidc"), ("acct.issuer", "i"), ("acct.subject", "z"))]
        ac.propose(self.c, "zed", rows, "2026-12-12T06:00Z", "user:sam")
        ac.approve(self.c, "acct:zed", "user:carol", "z1", "2026-12-12T06:00Z")
        ac.approve(self.c, "signin:zed", "user:carol", "z2", "2026-12-12T06:00Z")
        ac.change_status(self.c, "acct:zed", "closed", "user:sam", "2026-12-12T06:00Z")
        ac.approve(self.c, "acct:zed", "user:carol", "z3", "2026-12-12T06:00Z")
        self.assertEqual(ac.sign_in(self.c, "i", "z", "2026-12-12T06:00Z")["refused"], "the account acct:zed is closed")

    def test_acct08_a_decided_proposer_can_approve_the_next_round(self):
        ac.change_status(self.c, "acct:bob", "suspended", "user:sam", "2026-12-12T06:00Z")
        ac.approve(self.c, "acct:bob", "user:carol", "b1", "2026-12-12T06:00Z")
        ac.change_status(self.c, "acct:bob", "active", "user:carol", "2026-12-12T06:05Z")
        ac.approve(self.c, "acct:bob", "user:sam", "b2", "2026-12-12T06:06Z")   # sam's round ended at b1
        self.assertEqual(ac.Accounts(self.c, "2026-12-12T06:07Z").accounts()["acct:bob"]["acct.status"], "active")

    def test_dsar05_an_old_deadline_report_replays_the_same(self):
        ac.ask(self.c, "req:r1", "acct:m06", "see", "user:member-m06", NOW)
        before = ac.due(self.c, "2026-12-12T06:01Z", TODAY)
        ac.handle(self.c, "req:r1", "user:pat", "2026-12-12T06:02Z", on=TODAY)
        self.assertEqual(ac.due(self.c, "2026-12-12T06:01Z", TODAY), before)
        self.assertEqual(ac.due(self.c, "2026-12-12T06:03Z", TODAY), [])

    def test_dsar03_forget_takes_the_principals_label_and_login(self):
        ac.ask(self.c, "req:r1", "acct:m06", "forget", "user:member-m06", NOW)
        s = ac.handle(self.c, "req:r1", "user:pat", NOW, on=TODAY)
        s = ac.resume_request(self.c, s, "user:dana", at=latest(self.c), approve_it=True, decision_id="f", digest=s["ctx"]["erase_digest"])
        vals = {v for (v,) in self.c.execute("SELECT value FROM store WHERE entity='user:member-m06' "
                                             "AND attr IN ('rights.label', 'rights.login')")}
        self.assertEqual(vals, {ac.ERASED})


class SecondRecheck(unittest.TestCase):
    """Antigravity's and Codex's recheck at 0e26eb05 (2026-12-25)."""

    def setUp(self):
        self.c = ac.demo()

    def test_an_unapproved_repeat_cannot_reopen_a_closed_account(self):
        rt.propose_and_approve(self.c, "zed-user", [{"entity": "user:zed", "attr": "rights.kind", "value": "user"}],
                               "2026-12-12T06:00Z", "user:pat", "user:sam", "2026-12-12T06:00Z")
        rows = [{"entity": "acct:zed", "attr": a, "value": v, "valid_from": "2026-12-01"}
                for a, v in (("acct.principal", "user:zed"), ("acct.status", "active"))]
        rows += [{"entity": "signin:zed", "attr": a, "value": v} for a, v in
                 (("acct.account", "acct:zed"), ("acct.method", "oidc"), ("acct.issuer", "i"), ("acct.subject", "z"))]
        ac.propose(self.c, "zed", rows, "2026-12-12T06:00Z", "user:sam")
        ac.approve(self.c, "acct:zed", "user:carol", "z1", "2026-12-12T06:00Z")
        ac.approve(self.c, "signin:zed", "user:carol", "z2", "2026-12-12T06:00Z")
        ac.change_status(self.c, "acct:zed", "closed", "user:sam", "2026-12-12T06:00Z")
        ac.approve(self.c, "acct:zed", "user:carol", "z3", "2026-12-12T06:00Z")
        ac.propose(self.c, "evil", [{"entity": "acct:zed", "attr": "acct.status", "value": "active", "valid_from": "2026-12-01",
                                     "valid_to": "2026-12-31"}], "2026-12-12T06:00Z", "user:bob")
        self.assertEqual(ac.sign_in(self.c, "i", "z", "2026-12-12T06:00Z")["refused"], "the account acct:zed is closed")

    def test_resuming_later_closes_the_request_then_not_before(self):
        ac.ask(self.c, "req:r1", "acct:m06", "forget", "user:member-m06", NOW)
        s = ac.handle(self.c, "req:r1", "user:pat", NOW, on=TODAY)
        k.decide(self.c, "unrelated", "x", "note", "something else happened", "user:sam", "2026-12-12T08:00Z")
        report = ac.due(self.c, "2026-12-12T07:00Z", TODAY)
        s = ac.resume_request(self.c, s, "user:dana", at=latest(self.c), approve_it=True, decision_id="f", digest=s["ctx"]["erase_digest"])
        s = ac.resume_request(self.c, s, "user:carol", at="2026-12-12T09:00Z", approve_it=True, decision_id="fc")
        self.assertEqual(s["status"], "done", s.get("why"))
        self.assertEqual(ac.due(self.c, "2026-12-12T07:00Z", TODAY), report)   # the past report is unchanged
        self.assertEqual(ac.due(self.c, "2026-12-12T09:00Z", TODAY), [])

    def test_a_handler_whose_grant_ended_before_the_day_cannot_do_a_handed_step(self):
        rt.propose_and_approve(self.c, "g", [{"entity": "grant:bob-handle", "attr": "rights." + a, "value": v, "valid_to": "2026-12-10"}
                                             for a, v in (("principal", "user:bob"), ("object", "requests"),
                                                          ("capability", "handle_requests"), ("effect", "allow"))],
                               "2026-12-08T00:00Z", "user:pat", "user:sam", "2026-12-08T00:00Z")
        ac.ask(self.c, "req:h1", "acct:m06", "see", "user:member-m06", "2026-12-09T00:00Z")
        s = ac.handle(self.c, "req:h1", "user:pat", "2026-12-09T00:00Z", on="2026-12-12",
                      handoffs=[{"task_kind": "see", "step": "verify", "done_by": "person"}])
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:bob", at=latest(self.c), ok=True)


class ThirdRecheck(unittest.TestCase):
    """Codex's and Antigravity's recheck at 80d00ca6 (2026-12-25): the time and day a person acts."""

    def setUp(self):
        self.c = ac.demo()

    def forget(self):
        ac.ask(self.c, "req:r1", "acct:m06", "forget", "user:member-m06", NOW)
        return ac.handle(self.c, "req:r1", "user:pat", NOW, on=TODAY)

    def test_a_stale_time_refuses_before_anything_happens(self):
        s = self.forget()
        k.decide(self.c, "later", "x", "note", "something else", "user:sam", "2026-12-12T08:00Z")
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:dana", at="2026-12-12T07:00Z", approve_it=True, decision_id="f",
                              digest=s["ctx"]["erase_digest"])
        self.assertFalse(self.c.execute("SELECT 1 FROM store WHERE value=?", (ac.ERASED,)).fetchone())
        self.assertFalse(self.c.execute("SELECT 1 FROM decisions WHERE decision_id='f'").fetchone())

    def test_a_stale_time_on_a_handed_step_refuses_before_delivering(self):
        ac.ask(self.c, "req:h1", "acct:m06", "see", "user:member-m06", NOW)
        s = ac.handle(self.c, "req:h1", "user:pat", NOW, on=TODAY,
                      handoffs=[{"task_kind": "see", "step": "verify", "done_by": "person"}])
        k.decide(self.c, "later", "x", "note", "something else", "user:sam", "2026-12-12T08:00Z")
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:pat", at="2026-12-12T07:00Z", ok=True)
        self.assertFalse(self.c.execute("SELECT 1 FROM receipts WHERE run_id='request:req:h1:deliver'").fetchone())

    def test_a_grant_that_ended_before_the_person_acts_grants_nothing(self):
        rt.propose_and_approve(self.c, "g", [{"entity": "grant:bob-erase", "attr": "rights." + a, "value": v, "valid_to": "2026-12-15"}
                                             for a, v in (("principal", "user:bob"), ("object", "requests"),
                                                          ("capability", "erase_data"), ("effect", "allow"))],
                               "2026-12-12T05:00Z", "user:pat", "user:sam", "2026-12-12T05:00Z")
        s = self.forget()
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:bob", at="2026-12-20T06:00Z", approve_it=True, decision_id="f",
                              digest=s["ctx"]["erase_digest"])


class FourthRecheck(unittest.TestCase):
    """Antigravity's recheck at 6895e59a (2026-12-25)."""

    def setUp(self):
        self.c = ac.demo()

    def test_a_person_cannot_act_before_the_request_was_handled(self):
        ac.ask(self.c, "req:h1", "acct:m06", "see", "user:member-m06", NOW)
        s = ac.handle(self.c, "req:h1", "user:pat", "2026-12-12T06:05Z", on=TODAY,
                      handoffs=[{"task_kind": "see", "step": "verify", "done_by": "person"}])
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:pat", at=NOW, ok=True)

    def test_a_refused_attempt_leaves_the_day_for_a_rightful_retry(self):
        rt.propose_and_approve(self.c, "g", [{"entity": "grant:bob-erase", "attr": "rights." + a, "value": v, "valid_to": "2026-12-18"}
                                             for a, v in (("principal", "user:bob"), ("object", "requests"),
                                                          ("capability", "erase_data"), ("effect", "allow"))],
                               "2026-12-12T05:00Z", "user:pat", "user:sam", "2026-12-12T05:00Z")
        ac.ask(self.c, "req:r1", "acct:m06", "forget", "user:member-m06", NOW)
        s = ac.handle(self.c, "req:r1", "user:pat", NOW, on=TODAY)
        with self.assertRaises(k.Refusal):   # a stranger, far in the future: refused, and the request untouched
            ac.resume_request(self.c, s, "user:alice", at="2026-12-20T06:00Z", approve_it=True, decision_id="x",
                              digest=s["ctx"]["erase_digest"])
        self.assertEqual((s["ctx"]["at"], s["ctx"]["on"]), (NOW, TODAY))
        s = ac.resume_request(self.c, s, "user:bob", at="2026-12-14T06:00Z", approve_it=True, decision_id="f",
                              digest=s["ctx"]["erase_digest"])
        self.assertEqual(s["waiting_on"], "close")


class DeeperBreakIt(unittest.TestCase):
    """Antigravity's deeper break-it round on PR 1096 (C86, 2026-12-25): the parts this PR introduced or widened."""

    def setUp(self):
        self.c = ac.demo()

    def poison(self):
        ac.propose(self.c, "poison", [{"entity": "claim:c04", "attr": "claim.member", "value": "m06"}], NOW, "user:bob")

    def test_f1_a_proposed_link_value_cannot_steer_a_see_or_a_forget(self):
        self.poison()
        ac.ask(self.c, "req:s1", "acct:m06", "see", "user:member-m06", "2026-12-12T06:01Z")
        s = ac.handle(self.c, "req:s1", "user:pat", "2026-12-12T06:01Z", on=TODAY)
        self.assertNotIn("claim:c04", s["ctx"]["records"])
        ac.ask(self.c, "req:f1", "acct:m06", "forget", "user:member-m06", "2026-12-12T06:02Z")
        s = ac.handle(self.c, "req:f1", "user:pat", "2026-12-12T06:02Z", on=TODAY)
        self.assertFalse([e for e, a in s["ctx"]["to_erase"] if e == "claim:c04"])

    def test_forget_preserves_unrelated_audit_text(self):
        bob = ac.sign_in(self.c, IDP, "77c1-bob", NOW)
        self.assertEqual(bob["principal"], "user:bob")
        ac.ask(self.c, "req:prior", "acct:m06", "correct", "user:member-m06", NOW,
               target=sorted(m06_claims())[0] + ".claim.dx", value="as", why="1")
        def audit():
            return self.c.execute("SELECT * FROM receipts WHERE run_id=? OR run_id GLOB 'run:status-frank-*' "
                                  "ORDER BY run_id, attempt, step", (bob["receipt"],)).fetchall()
        before = audit()
        self.assertGreater(len(before), 1)
        ac.ask(self.c, "req:forget", "acct:m06", "forget", "user:member-m06", NOW)
        s = ac.handle(self.c, "req:forget", "user:pat", NOW, on=TODAY)
        ac.resume_request(self.c, s, "user:dana", NOW, approve_it=True, decision_id="forget",
                          digest=s["ctx"]["erase_digest"])
        self.assertEqual(audit(), before)

    def test_f2_forget_leaves_shared_values_in_other_peoples_receipts(self):
        k._receipts(self.c, "elsewhere", [("note", "", "", "", "pass", "care manager user:frank reviewed claim:c02")])
        ac.ask(self.c, "req:f1", "acct:m06", "forget", "user:member-m06", NOW)
        s = ac.handle(self.c, "req:f1", "user:pat", NOW, on=TODAY)
        ac.resume_request(self.c, s, "user:dana", at=latest(self.c), approve_it=True, decision_id="f",
                          digest=s["ctx"]["erase_digest"])
        detail = self.c.execute("SELECT detail FROM receipts WHERE run_id='elsewhere'").fetchone()[0]
        self.assertIn("user:frank", detail)

    def test_f5_refusing_a_closing_takes_set_accounts(self):
        ac.ask(self.c, "req:f1", "acct:m06", "forget", "user:member-m06", NOW)
        s = ac.handle(self.c, "req:f1", "user:pat", NOW, on=TODAY)
        s = ac.resume_request(self.c, s, "user:dana", at=latest(self.c), approve_it=True, decision_id="f",
                              digest=s["ctx"]["erase_digest"])
        self.assertEqual(s["waiting_on"], "close")
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:alice", at=latest(self.c), approve_it=False, decision_id="no")
        s = ac.resume_request(self.c, s, "user:carol", at=latest(self.c), approve_it=True, decision_id="fc")
        self.assertEqual(s["status"], "done", s.get("why"))


class MasterBreakIt(unittest.TestCase):
    """Antigravity's post-PR187 break-it on master (C86, 2026-12-31): R2, A2, A3."""

    def setUp(self):
        self.c = ac.demo()

    def test_r2_an_expired_account_keeps_its_principal_inactive(self):
        rt.propose_and_approve(self.c, "temp-user", [
            {"entity": "user:temp", "attr": "rights.kind", "value": "user"},
            {"entity": "user:temp", "attr": "rights.label", "value": "Temp"},
            {"entity": "user:temp", "attr": "rights.login", "value": "temp@heronwood.example"},
            {"entity": "edge:member-temp-east", "attr": "from", "value": "user:temp"},
            {"entity": "edge:member-temp-east", "attr": "kind", "value": "member_of"},
            {"entity": "edge:member-temp-east", "attr": "to", "value": "grp:east-analysts"},
        ], "2026-12-06T10:00Z", "user:pat", "user:sam", "2026-12-06T10:05Z")
        span = {"valid_from": "2026-12-01", "valid_to": "2026-12-10"}
        ac.propose(self.c, "temp-acct", [
            dict(span, entity="acct:temp", attr="acct.principal", value="user:temp"),
            dict(span, entity="acct:temp", attr="acct.status", value="active"),
            dict(span, entity="acct:temp", attr="acct.label", value="Temp"),
        ], "2026-12-06T10:10Z", "user:sam")
        ac.approve(self.c, "acct:temp", "user:carol", "ap-t1", "2026-12-06T10:15Z")
        before = rt.read(self.c, "user:temp", "claim", "project:claims", "2026-12-08T06:00Z", on="2026-12-08", record=False)
        self.assertGreater(len(before["rows"]), 0)   # control: while the account runs, it reads
        snap = rt.Rights(self.c, known_at=NOW, on=TODAY)
        self.assertIn("user:temp", snap.inactive)
        after = rt.read(self.c, "user:temp", "claim", "project:claims", NOW, on=TODAY, record=False)
        self.assertEqual(after["rows"], [])
        self.assertTrue(after["refused"])
        with tempfile.TemporaryDirectory() as td:
            rt.write_tableau(self.c, "claim", "id", td, NOW, on=TODAY)
            with open(os.path.join(td, "Entitlements (exact).csv"), encoding="utf-8") as f:
                self.assertNotIn("temp@heronwood.example", f.read())

    def test_a2_a_suspension_cannot_end_on_a_date(self):
        ac.propose(self.c, "susp-exp", [{"entity": "acct:alice", "attr": "acct.status", "value": "suspended",
                                         "valid_from": "2026-12-06", "valid_to": "2026-12-10"}],
                   "2026-12-06T10:00Z", "user:sam")
        with self.assertRaises(k.Refusal):
            ac.approve(self.c, "acct:alice", "user:carol", "ap-se", "2026-12-06T10:05Z")
        self.assertEqual(ac.sign_in(self.c, IDP, "8f3a-alice", "2026-12-12T10:00Z", on=TODAY)["principal"], "user:alice")

    def test_a3_handle_refuses_a_closed_request(self):
        ac.ask(self.c, "req:f-reopen", "acct:m06", "forget", "user:member-m06", NOW)
        s = ac.handle(self.c, "req:f-reopen", "user:pat", "2026-12-12T06:05Z")
        s = ac.resume_request(self.c, s, "user:dana", "2026-12-12T06:10Z", approve_it=False, decision_id="ref-1",
                              digest=s["ctx"]["erase_digest"])
        self.assertEqual(s["status"], "failed")
        with self.assertRaises(k.Refusal):
            ac.handle(self.c, "req:f-reopen", "user:pat", "2026-12-12T06:15Z")
        self.assertTrue(ac.Accounts(self.c, known_at="2026-12-12T06:20Z", on=TODAY).accounts().get("acct:m06"))

    def refused_forget(self, req):
        """A forget Dana refuses at 06:10Z, with a copy of the run saved while it waited on her."""
        import copy
        ac.ask(self.c, req, "acct:m06", "forget", "user:member-m06", NOW)
        s = ac.handle(self.c, req, "user:pat", "2026-12-12T06:05Z")
        saved = dict(s, ctx=dict(s["ctx"]), steps=copy.deepcopy(s["steps"]))
        s = ac.resume_request(self.c, s, "user:dana", "2026-12-12T06:10Z", approve_it=False, decision_id="ref-" + req[4:],
                              digest=s["ctx"]["erase_digest"])
        self.assertEqual(s["status"], "failed")
        return saved

    def assert_m06_kept(self):
        at = latest(self.c)
        self.assertTrue(ac.Accounts(self.c, known_at=at, on=TODAY).accounts().get("acct:m06"))
        data = rt.Rights(self.c, known_at=at, on=TODAY).data["claim"]
        self.assertEqual({e for e, d in data.items() if d.get("claim.member") == "m06"}, m06_claims())

    def test_a3_b1_a_saved_waiting_run_cannot_finish_a_refused_request(self):
        # antigravity's f98dd882 review P1: replaying the copy saved before the refusal approved and erased
        saved = self.refused_forget("req:f-replay")
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, saved, "user:dana", "2026-12-12T06:15Z", approve_it=True, decision_id="replay",
                              digest=saved["ctx"]["erase_digest"])
        self.assert_m06_kept()

    def test_a3_b2_a_backdated_handle_cannot_reopen_a_refused_request(self):
        # antigravity's f98dd882 review P6: handle at 06:06Z saw the 06:10Z close as not yet made
        self.refused_forget("req:f-bd2")
        for at in ("2026-12-12T06:06Z", "2026-12-12T06:15Z"):
            with self.assertRaises(k.Refusal):
                ac.handle(self.c, "req:f-bd2", "user:pat", at)
        self.assert_m06_kept()

    def test_a3_b2_handle_refuses_a_time_before_the_store(self):
        ac.ask(self.c, "req:s-bd", "acct:m06", "see", "user:member-m06", "2026-12-12T06:10Z")
        with self.assertRaises(k.Refusal):
            ac.handle(self.c, "req:s-bd", "user:pat", "2026-12-12T06:05Z")

    def grant(self, grants, **span):
        """Erin's grants (id, object, capability), all approved in one batch, each with the same span."""
        rt.propose_and_approve(self.c, "erin-grants", [dict(span, entity=gid, attr="rights." + a, value=v)
                                                       for gid, obj, cap in grants for a, v in
                                                       (("principal", "user:erin"), ("object", obj), ("capability", cap),
                                                        ("effect", "allow"))],
                               "2026-12-06T09:00Z", "user:pat", "user:sam", "2026-12-06T09:05Z")

    def test_a1_an_earlier_on_does_not_bring_back_an_ended_grant(self):
        self.grant([("grant:erin-accts", "accounts", "set_accounts"), ("grant:erin-aud", "rights", "audit_rights"),
                    ("grant:erin-hr", "requests", "handle_requests")], valid_to="2026-12-08")
        ac.propose(self.c, "evil-si", [{"entity": "signin:backdate", "attr": a, "value": v} for a, v in
                                       (("acct.account", "acct:alice"), ("acct.method", "oidc"),
                                        ("acct.issuer", "https://evil.example"), ("acct.subject", "attacker"))],
                   NOW, "user:sam")
        at = "2026-12-12T06:05Z"
        for on in (None, "2026-12-07"):
            with self.assertRaises(k.Refusal):
                ac.approve(self.c, "signin:backdate", "user:erin", "ap-%s" % on, at, on=on)
            with self.assertRaises(k.Refusal):
                ac.what_if(self.c, "user:erin", "user:alice", at, on or TODAY, join=["grp:west-analysts"], record=False)
            with self.assertRaises(k.Refusal):
                rt.view_as(self.c, "user:erin", "user:alice", "user:pat", "claim", at, on=on)
        ac.ask(self.c, "req:bd", "acct:m06", "see", "user:member-m06", NOW)
        with self.assertRaises(k.Refusal):
            ac.handle(self.c, "req:bd", "user:erin", at, on="2026-12-07")
        self.assertIsNone(ac.sign_in(self.c, "https://evil.example", "attacker", "2026-12-12T06:10Z", on=TODAY)["principal"])
        # control: someone whose grant runs today still asks about an earlier day
        self.assertIn("only_user:pat", rt.view_as(self.c, "user:dana", "user:alice", "user:pat", "claim", at, on="2026-12-07"))

    def test_a1_a_later_on_does_not_bring_forward_a_grant_not_yet_started(self):
        self.grant([("grant:erin-aud", "rights", "audit_rights")], valid_from="2026-12-20")
        with self.assertRaises(k.Refusal):
            rt.view_as(self.c, "user:erin", "user:alice", "user:pat", "claim", NOW, on="2026-12-21")
        with self.assertRaises(k.Refusal):
            ac.what_if(self.c, "user:erin", "user:alice", NOW, "2026-12-21", join=["grp:west-analysts"], record=False)

    def test_a4_a_resumed_run_reads_rights_and_accounts_as_they_stand(self):
        ac.ask(self.c, "req:stale-1", "acct:m06", "see", "user:member-m06", NOW)
        s = ac.handle(self.c, "req:stale-1", "user:pat", "2026-12-12T06:05Z",
                      handoffs=[{"task_kind": "see", "step": "verify", "done_by": "person"}])
        self.assertEqual(s["status"], "waiting")
        ac.change_status(self.c, "acct:savant", "suspended", "user:sam", "2026-12-13T09:00Z")
        ac.approve(self.c, "acct:savant", "user:carol", "susp-sav", "2026-12-13T09:05Z")
        s = ac.resume_request(self.c, s, "user:pat", "2026-12-15T06:00Z", ok=True)
        self.assertEqual(s["status"], "done", s.get("why"))
        viewers = s["ctx"]["answer"]["viewers"]
        self.assertTrue(viewers)
        self.assertFalse([e for e, who in viewers.items() if "agent:savant" in who])
        self.assertEqual(s["ctx"]["rights"].on, "2026-12-15")

    def test_a4_a_refused_resume_puts_the_old_snapshots_back(self):
        ac.ask(self.c, "req:stale-2", "acct:m06", "see", "user:member-m06", NOW)
        s = ac.handle(self.c, "req:stale-2", "user:pat", "2026-12-12T06:05Z",
                      handoffs=[{"task_kind": "see", "step": "verify", "done_by": "person"}])
        before = (s["ctx"]["rights"], s["ctx"]["accounts"])
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:alice", "2026-12-15T06:00Z", ok=True)
        self.assertIs(s["ctx"]["rights"], before[0])
        self.assertIs(s["ctx"]["accounts"], before[1])

    def test_r3_an_aggregate_only_reader_gets_no_row_level_export(self):
        self.assertTrue(rt.read(self.c, "user:dana", "claim", "project:claims", NOW, on=TODAY, record=False)["refused"])
        import csv
        with tempfile.TemporaryDirectory() as td:
            tab = rt.write_tableau(self.c, "claim", "id", os.path.join(td, "t"), NOW, on=TODAY)
            pbi = rt.write_powerbi(self.c, "claim", "Claims", os.path.join(td, "p"), NOW, on=TODAY)
            for path in (os.path.join(td, "t", "Entitlements (exact).csv"), os.path.join(td, "p", "Entitlements.csv")):
                with open(path, newline="", encoding="utf-8") as f:
                    logins = {row["Login"] for row in csv.DictReader(f)}
                self.assertNotIn("dana@heronwood.example", logins)
                self.assertIn("alice@heronwood.example", logins)   # control: a row reader still goes over
        self.assertFalse([n for n, info in pbi["roles"].items() if "dana@heronwood.example" in info["members"]])
        for rec in (tab, pbi):
            self.assertIn("dana@heronwood.example", [x["login"] for x in rec["not_exported"]])


class Review9687(unittest.TestCase):
    """Antigravity's review of 9687ba51 (C86, 2026-12-31): A1-B1, A4-B1, A1-R1."""

    def setUp(self):
        self.c = ac.demo()

    def grant(self, who, gid, obj, cap, **span):
        rt.propose_and_approve(self.c, gid, [dict(span, entity=gid, attr="rights." + a, value=v) for a, v in
                                             (("principal", who), ("object", obj), ("capability", cap),
                                              ("effect", "allow"))],
                               "2026-12-06T09:00Z", "user:pat", "user:sam", "2026-12-06T09:05Z")

    def test_a1_b1_an_earlier_on_does_not_lend_the_requester_an_ended_grant(self):
        self.grant("user:erin", "grant:erin-hr", "requests", "handle_requests", valid_to="2026-12-08")
        ac.ask(self.c, "req:sneak", "acct:m06", "see", "user:erin", "2026-12-12T06:06Z")
        s = ac.handle(self.c, "req:sneak", "user:pat", "2026-12-12T06:07Z", on="2026-12-07")
        self.assertEqual(s["status"], "failed", s.get("why"))
        self.assertFalse((s["ctx"].get("answer") or {}).get("records"))

    def test_a1_b1_a_later_on_does_not_lend_the_requester_a_grant_not_yet_started(self):
        self.grant("user:erin", "grant:erin-hr", "requests", "handle_requests", valid_from="2026-12-20")
        ac.ask(self.c, "req:early", "acct:m06", "see", "user:erin", "2026-12-12T06:06Z")
        s = ac.handle(self.c, "req:early", "user:pat", "2026-12-12T06:07Z", on="2026-12-21")
        self.assertEqual(s["status"], "failed", s.get("why"))

    def test_a1_b1_the_requester_needed_the_grant_on_the_day_they_asked(self):
        self.grant("user:erin", "grant:erin-hr", "requests", "handle_requests", valid_from="2026-12-13")
        ac.ask(self.c, "req:before", "acct:m06", "see", "user:erin", "2026-12-12T06:06Z")
        s = ac.handle(self.c, "req:before", "user:pat", "2026-12-14T06:07Z")
        self.assertEqual(s["status"], "failed", s.get("why"))
        # control: asked once the grant runs, the same request goes through
        ac.ask(self.c, "req:after", "acct:m06", "see", "user:erin", "2026-12-14T06:08Z")
        s = ac.handle(self.c, "req:after", "user:pat", "2026-12-14T06:09Z")
        self.assertEqual(s["status"], "done", s.get("why"))

    def test_a4_b1_a_resumed_run_knows_the_subject_an_account_names_now(self):
        self.grant("user:dana", "grant:dana-hr", "requests", "handle_requests")   # so only her being the subject stops her
        span = {"valid_from": "2026-12-14"}
        ac.propose(self.c, "dana2", [dict(span, entity="acct:dana2", attr="acct." + a, value=v) for a, v in
                                     (("principal", "user:dana"), ("status", "active"), ("label", "Dana 2"))],
                   "2026-12-12T06:01Z", "user:sam")
        ac.approve(self.c, "acct:dana2", "user:carol", "ap-d2", "2026-12-12T06:02Z")
        ac.ask(self.c, "req:stale-subj", "acct:dana2", "see", "user:pat", "2026-12-12T06:05Z")
        s = ac.handle(self.c, "req:stale-subj", "user:pat", "2026-12-12T06:06Z",
                      handoffs=[{"task_kind": "see", "step": "verify", "done_by": "person"}])
        self.assertEqual(s["status"], "waiting", s.get("why"))
        self.assertIsNone(s["ctx"]["subject_principal"])   # on 12-12 acct:dana2 names nobody yet
        before = s["ctx"]["rights"]
        with self.assertRaises(k.Refusal):
            ac.resume_request(self.c, s, "user:dana", "2026-12-15T06:00Z", ok=True)
        self.assertIs(s["ctx"]["rights"], before)   # refused: the run is as it was
        self.assertIsNone(s["ctx"]["subject_principal"])

    def test_a1_r1_what_if_asks_on_today_alone(self):
        # hired on 12-10: may look back to 12-07; leaving on 12-20: may look ahead to 12-25
        self.grant("user:erin", "grant:erin-aud", "rights", "audit_rights", valid_from="2026-12-10", valid_to="2026-12-20")
        for on in ("2026-12-07", "2026-12-25"):
            ac.what_if(self.c, "user:erin", "user:alice", NOW, on, join=["grp:west-analysts"], record=False)
        with self.assertRaises(k.Refusal):   # but not once the grant has ended
            ac.what_if(self.c, "user:erin", "user:alice", "2026-12-21T06:00Z", "2026-12-12", join=["grp:west-analysts"],
                       record=False)

    def test_a3_b2b_a_revoked_handler_cannot_start_a_run_before_the_revocation(self):
        # antigravity's 163b8fa6 recheck: handle at 06:06Z read the grant as it stood before the 06:10Z deny
        self.grant("user:erin", "grant:erin-hr", "requests", "handle_requests")
        ac.ask(self.c, "req:fgt-open", "acct:m06", "forget", "user:member-m06", "2026-12-12T06:05Z")
        rt.propose_and_approve(self.c, "erin-deny", [{"entity": "grant:erin-deny", "attr": "rights." + a, "value": v}
                                                     for a, v in (("principal", "user:erin"), ("object", "requests"),
                                                                  ("capability", "handle_requests"), ("effect", "deny"))],
                               "2026-12-12T06:10Z", "user:pat", "user:sam", "2026-12-12T06:11Z")
        for at in ("2026-12-12T06:06Z", "2026-12-12T06:15Z"):
            with self.assertRaises(k.Refusal):
                ac.handle(self.c, "req:fgt-open", "user:erin", at)
        self.assertTrue(ac.Accounts(self.c, known_at="2026-12-12T06:20Z", on=TODAY).accounts().get("acct:m06"))

    def test_erased_is_one_placeholder(self):
        self.assertEqual(ac.ERASED, rt.ERASED_LOGIN)

    def test_an_ended_audit_grant_cannot_read_the_rights_audit(self):
        # cloud/816: _Acting always names a day, so rights_audit is where _rights_on's own default must hold
        self.grant("user:erin", "grant:erin-aud", "rights", "audit_rights", valid_to="2026-12-08")
        self.assertTrue(ac.rights_audit(self.c, "user:erin", "2026-12-07T10:00Z")["changes"])   # control: while it ran
        with self.assertRaises(k.Refusal):
            ac.rights_audit(self.c, "user:erin", "2026-12-09T10:00Z")

    def test_a4_b2_the_subject_cannot_decide_closing_their_own_account(self):
        # antigravity-derpy's 0b867f10 recheck: a subject holding set_accounts could refuse the closing and leave
        # their forgotten account erased but open (DSAR-03, DSAR-04)
        self.grant("user:member-m06", "grant:m06-accts", "accounts", "set_accounts")
        ac.ask(self.c, "req:own-close", "acct:m06", "forget", "user:pat", NOW)
        s = ac.handle(self.c, "req:own-close", "user:pat", NOW, on=TODAY)
        s = ac.resume_request(self.c, s, "user:dana", at=latest(self.c), approve_it=True, decision_id="e",
                              digest=s["ctx"]["erase_digest"])
        self.assertEqual(s["waiting_on"], "close", s.get("why"))
        for approve_it in (False, True):
            with self.assertRaises(k.Refusal):
                ac.resume_request(self.c, s, "user:member-m06", at=latest(self.c), approve_it=approve_it,
                                  decision_id="own-%s" % approve_it)
        self.assertEqual((s["status"], s["waiting_on"]), ("waiting", "close"))
        s = ac.resume_request(self.c, s, "user:carol", at=latest(self.c), approve_it=True, decision_id="fc")
        self.assertEqual(s["status"], "done", s.get("why"))


if __name__ == "__main__":
    unittest.main()
