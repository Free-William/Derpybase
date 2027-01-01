# SPDX-License-Identifier: Apache-2.0
"""C112 fail-first regression tests for modules/accounts (SG-01, SG-06..SG-09)."""
import copy
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (HERE, ROOT / "kernel", ROOT / "modules" / "rights"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import accounts as ac
import derpybase_mini as k
import rights as rt
import steps as st

NOW = "2026-12-12T06:00Z"
TODAY = "2026-12-12"


class C112AccountsHardening(unittest.TestCase):
    def test_sg01_sign_in_refuses_erased_subject_and_approve_refuses_erased_signin(self):
        c = ac.demo()
        self.addCleanup(c.close)
        ac.ask(c, "req:sg01-f", "acct:m06", "forget", "user:member-m06", NOW, why="erase")
        s = ac.handle(c, "req:sg01-f", "user:pat", "2026-12-12T06:05Z", on=TODAY)
        s = ac.resume_request(c, s, "user:dana", "2026-12-12T06:10Z",
                              approve_it=True, decision_id="d-sg01-er", digest=s["ctx"]["erase_digest"])
        ac.resume_request(c, s, "user:carol", "2026-12-12T06:15Z", approve_it=False, decision_id="d-sg01-cl")
        res = ac.sign_in(c, "https://members.heronwood.example", "[erased]", "2026-12-12T06:20Z")
        self.assertIsNone(res["principal"])
        self.assertIsNotNone(res["refused"])

        ac.propose(c, "sg01-bad-si", [
            {"entity": "signin:bad-erased", "attr": "acct.account", "value": "acct:bob"},
            {"entity": "signin:bad-erased", "attr": "acct.method", "value": "oidc"},
            {"entity": "signin:bad-erased", "attr": "acct.issuer", "value": "https://login.heronwood.example"},
            {"entity": "signin:bad-erased", "attr": "acct.subject", "value": "[erased]"},
        ], "2026-12-12T06:21Z", "user:sam")
        with self.assertRaises(k.Refusal):
            ac.approve(c, "signin:bad-erased", "user:carol", "d-sg01-bad", "2026-12-12T06:22Z")

    def test_sg01_backdated_on_cannot_revive_expired_signin(self):
        c = ac.demo()
        self.addCleanup(c.close)
        ac.propose(c, "sg01-exp", [
            {"entity": "signin:temp-alice", "attr": "acct.account", "value": "acct:alice",
             "valid_from": "2026-12-01", "valid_to": "2026-12-10"},
            {"entity": "signin:temp-alice", "attr": "acct.method", "value": "oidc",
             "valid_from": "2026-12-01", "valid_to": "2026-12-10"},
            {"entity": "signin:temp-alice", "attr": "acct.issuer", "value": "https://temp.idp",
             "valid_from": "2026-12-01", "valid_to": "2026-12-10"},
            {"entity": "signin:temp-alice", "attr": "acct.subject", "value": "temp-sub",
             "valid_from": "2026-12-01", "valid_to": "2026-12-10"},
        ], NOW, "user:sam")
        ac.approve(c, "signin:temp-alice", "user:carol", "d-sg01-exp", "2026-12-12T06:01Z")
        out = ac.read_signed_in(c, "https://temp.idp", "temp-sub", "claim", "project:claims",
                                "2026-12-12T06:05Z", on="2026-12-09")
        self.assertEqual(out["rows"], [])
        self.assertIsNotNone(out["refused"])

    def test_sg06_approved_account_principal_cannot_be_reassigned(self):
        c = ac.demo()
        self.addCleanup(c.close)
        ac.propose(c, "sg06-repoint", [{"entity": "acct:bob", "attr": "acct.principal", "value": "user:sam"}],
                   "2026-12-06T09:00Z", "user:pat")
        with self.assertRaises(k.Refusal):
            ac.approve(c, "acct:bob", "user:carol", "d-sg06", "2026-12-06T09:05Z")

    def test_sg07_completed_person_step_cannot_be_replayed_mid_run(self):
        c = ac.demo()
        self.addCleanup(c.close)
        ac.ask(c, "req:sg07-rep", "acct:m06", "forget", "user:member-m06", NOW, why="erase")
        s1 = ac.handle(c, "req:sg07-rep", "user:pat", "2026-12-12T06:05Z", on=TODAY)
        s1_saved = dict(s1, steps=copy.deepcopy(s1["steps"]), ctx=dict(s1["ctx"]), log=list(s1.get("log", [])))
        s2 = ac.resume_request(c, s1, "user:dana", "2026-12-12T06:10Z",
                               approve_it=True, decision_id="d-sg07-1", digest=s1["ctx"]["erase_digest"])
        with self.assertRaises(k.Refusal):
            ac.resume_request(c, s1_saved, "user:dana", "2026-12-12T06:11Z",
                              approve_it=False, decision_id="d-sg07-abort")
        done = ac.resume_request(c, s2, "user:carol", "2026-12-12T06:12Z",
                                 approve_it=True, decision_id="d-sg07-close")
        self.assertEqual(done["status"], "done")

    def test_sg08_steps_plan_refuses_typo_task_kind_and_duplicate_handoffs(self):
        with self.assertRaisesRegex(ValueError, "unknown task kind"):
            st.plan("forget", handoffs=[{"task_kind": "foget", "step": "retain", "done_by": "person", "why": "typo"}])
        with self.assertRaisesRegex(ValueError, "more than one handoff"):
            st.plan("forget", handoffs=[
                {"task_kind": "forget", "step": "retain", "done_by": "person", "why": "a"},
                {"task_kind": "forget", "step": "retain", "done_by": "tool", "why": "b"},
            ])

    def test_sg09_forget_erases_rejected_signin_and_mask_others_hides_labels_subjects_and_case(self):
        c = ac.demo()
        self.addCleanup(c.close)
        ac.propose(c, "sg09-rej", [
            {"entity": "signin:m06-rejected", "attr": "acct.account", "value": "acct:m06"},
            {"entity": "signin:m06-rejected", "attr": "acct.method", "value": "oidc"},
            {"entity": "signin:m06-rejected", "attr": "acct.issuer", "value": "https://members.heronwood.example"},
            {"entity": "signin:m06-rejected", "attr": "acct.subject", "value": "m06-secret-email@private.example"},
        ], "2026-12-06T09:00Z", "user:sam")
        k.reject(c, "signin:m06-rejected", "user:carol", "d-sg09-rej", "2026-12-06T09:05Z")
        rt.propose_and_approve(c, "sg09-login", [
            {"entity": "user:frank", "attr": "rights.login", "value": "frank-new@contractor.example"},
        ], "2026-12-06T09:06Z", "user:pat", "user:sam", "2026-12-06T09:07Z")
        rt.load_data(c, "sg09-claim", [
            {"entity": "claim:c99", "attr": "claim.member", "value": "m06"},
            {"entity": "claim:c99", "attr": "claim.region", "value": "East"},
            {"entity": "claim:c99", "attr": "claim.amount", "value": "100"},
            {"entity": "claim:c99", "attr": "claim.dx", "value": "Frank (contractor)"},
            {"entity": "claim:c99", "attr": "claim.payer", "value": "frank@contractor.example"},
            {"entity": "claim:c99", "attr": "claim.care_manager", "value": "USER:FRANK"},
        ], "2026-12-07T09:00Z")
        ac.ask(c, "req:sg09-see", "acct:m06", "see", "user:member-m06", NOW)
        seen = ac.handle(c, "req:sg09-see", "user:pat", "2026-12-12T06:01Z", on=TODAY)
        c99 = seen["ctx"]["shown"]["claim:c99"]
        self.assertEqual(c99["claim.dx"], "[another person]")
        self.assertEqual(c99["claim.payer"], "[another person]")
        self.assertEqual(c99["claim.care_manager"], "[another person]")

        ac.ask(c, "req:sg09-f", "acct:m06", "forget", "user:member-m06", "2026-12-12T06:02Z", why="forget")
        s = ac.handle(c, "req:sg09-f", "user:pat", "2026-12-12T06:03Z", on=TODAY)
        s = ac.resume_request(c, s, "user:dana", "2026-12-12T06:04Z",
                              approve_it=True, decision_id="d-sg09-er", digest=s["ctx"]["erase_digest"])
        ac.resume_request(c, s, "user:carol", "2026-12-12T06:05Z", approve_it=True, decision_id="d-sg09-cl")
        for table in ("store", "intake", "holds", "outcomes"):
            left = c.execute("SELECT value FROM %s WHERE value LIKE '%%m06-secret-email%%'" % table).fetchall()
            self.assertEqual(left, [], table)


if __name__ == "__main__":
    unittest.main()
