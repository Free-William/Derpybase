# SPDX-License-Identifier: Apache-2.0
"""C104 fail-first adversarial security tests for modules/accounts/accounts.py (C104-F01, F03..F08, F12)."""
import os
import sys
import unittest
from pathlib import Path

HERE = Path(os.path.abspath(__file__)).parent
ROOT = HERE.parents[1]
for p in (HERE, ROOT / "kernel", ROOT / "modules" / "rights"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import accounts as ac
import derpybase_mini as k
import rights as rt

NOW = "2026-12-12T06:00Z"
TODAY = "2026-12-12"
IDP = "https://login.heronwood.example"


class C104AccountsSecurity(unittest.TestCase):
    def test_f01_accounts_approve_blocks_aliased_self_approval(self):
        c = ac.demo()
        self.addCleanup(c.close)
        cases = (
            ("user:carol", "USER:CAROL"),
            ("user:carol", "carol@heronwood.example"),
            ("user:carol", "user:c\u200barol"),
            ("user:sam", "USER:SAM"),
            ("user:sam", "sam@heronwood.example"),
            ("user:sam", "acct:sam"),
            ("user:sam", "passkey-sam-01"),
        )
        for i, (approver, alias) in enumerate(cases):
            sid = "signin:c104-evil-%d" % i
            ac.propose(c, "c104-ac-p-%d" % i, [
                {"entity": sid, "attr": "acct.account", "value": "acct:bob"},
                {"entity": sid, "attr": "acct.method", "value": "oidc"},
                {"entity": sid, "attr": "acct.issuer", "value": "https://evil.example"},
                {"entity": sid, "attr": "acct.subject", "value": "attacker-%d" % i},
            ], "2026-12-12T06:%02dZ" % (i * 2), alias)
            with self.assertRaises(k.Refusal, msg=(approver, alias)):
                ac.approve(c, sid, approver, "d-c104-ac-%d" % i, "2026-12-12T06:%02dZ" % (i * 2 + 1))

    def test_f01_dsar_decide_and_close_block_aliased_proposer(self):
        c = ac.demo()
        self.addCleanup(c.close)
        # Propose a closing move on acct:m06 under carol's alias, then try to approve closing as user:carol
        ac.ask(c, "req:c104-alias-cl", "acct:m06", "forget", "user:member-m06", "2026-12-12T06:01Z", why="erase")
        st = ac.handle(c, "req:c104-alias-cl", "user:pat", "2026-12-12T06:02Z", on=TODAY)
        self.assertEqual(st["status"], "waiting")
        st = ac.resume_request(c, st, "user:dana", "2026-12-12T06:03Z",
                               approve_it=True, decision_id="d-c104-er", digest=st["ctx"]["erase_digest"])
        ac.change_status(c, "acct:m06", "closed", "USER:CAROL", "2026-12-12T06:04Z", batch="alias-close")
        with self.assertRaises(k.Refusal):
            ac.resume_request(c, st, "user:carol", "2026-12-12T06:05Z", approve_it=True, decision_id="d-c104-cl")

    def test_f03_closed_account_cannot_reopen_via_trimmed_active_piece(self):
        c = ac.demo()
        self.addCleanup(c.close)
        ac.propose(c, "c104-dated", [
            {"entity": "acct:temp", "attr": "acct.principal", "value": "user:bob"},
            {"entity": "acct:temp", "attr": "acct.status", "value": "active",
             "valid_from": "2026-12-01", "valid_to": "2026-12-31"},
            {"entity": "acct:temp", "attr": "acct.label", "value": "Temp Bob"},
        ], "2026-12-12T06:01Z", "user:sam")
        ac.approve(c, "acct:temp", "user:carol", "d-temp-1", "2026-12-12T06:02Z")
        ac.propose(c, "c104-close-dated", [
            {"entity": "acct:temp", "attr": "acct.status", "value": "closed", "valid_from": "2026-12-10"},
        ], "2026-12-12T06:03Z", "user:sam")
        ac.approve(c, "acct:temp", "user:carol", "d-temp-2", "2026-12-12T06:04Z")
        ac.change_status(c, "acct:temp", "suspended", "user:sam", "2026-12-12T06:05Z")
        with self.assertRaises(k.Refusal) as err:
            ac.approve(c, "acct:temp", "user:carol", "d-temp-3", "2026-12-12T06:06Z")
        self.assertIn("no move from closed to suspended", str(err.exception))

        # Mid-span suspension trims active with higher stmt_id: order_by_word_pos keeps suspended as latest
        ac.propose(c, "c104-susp-1", [
            {"entity": "acct:temp2", "attr": "acct.principal", "value": "user:bob"},
            {"entity": "acct:temp2", "attr": "acct.status", "value": "active",
             "valid_from": "2026-12-01", "valid_to": "2026-12-31"},
            {"entity": "acct:temp2", "attr": "acct.label", "value": "Temp2 Bob"},
        ], "2026-12-12T06:07Z", "user:sam")
        ac.approve(c, "acct:temp2", "user:carol", "d-t2-1", "2026-12-12T06:08Z")
        ac.propose(c, "c104-susp-2", [
            {"entity": "acct:temp2", "attr": "acct.status", "value": "suspended", "valid_from": "2026-12-10"},
        ], "2026-12-12T06:09Z", "user:sam")
        ac.approve(c, "acct:temp2", "user:carol", "d-t2-2", "2026-12-12T06:10Z")
        # Suspended -> active must succeed (would fail as active -> active if trimmed active beat suspended)
        ac.change_status(c, "acct:temp2", "active", "user:sam", "2026-12-12T06:11Z")
        self.assertEqual(ac._lifecycle_problems(c, "acct:temp2", "2026-12-12T06:12Z"), [])
        ac.approve(c, "acct:temp2", "user:carol", "d-t2-3", "2026-12-12T06:12Z")

        # Legacy store with raw-approved closed earlier than an approved active still treats closed as terminal
        ac.propose(c, "c104-term-1", [
            {"entity": "acct:temp3", "attr": "acct.principal", "value": "user:bob"},
            {"entity": "acct:temp3", "attr": "acct.status", "value": "closed", "valid_from": "2026-12-01"},
            {"entity": "acct:temp3", "attr": "acct.label", "value": "Temp3 Bob"},
        ], "2026-12-12T06:13Z", "user:sam")
        k.approve(c, "acct:temp3", "user:carol", "d-t3-1", "2026-12-12T06:14Z")
        ac.propose(c, "c104-term-2", [
            {"entity": "acct:temp3", "attr": "acct.status", "value": "active", "valid_from": "2026-12-05"},
        ], "2026-12-12T06:15Z", "user:sam")
        k.approve(c, "acct:temp3", "user:carol", "d-t3-2", "2026-12-12T06:16Z")
        ac.change_status(c, "acct:temp3", "suspended", "user:sam", "2026-12-12T06:17Z")
        with self.assertRaises(k.Refusal) as err2:
            ac.approve(c, "acct:temp3", "user:carol", "d-t3-3", "2026-12-12T06:18Z")
        self.assertIn("no move from closed to suspended", str(err2.exception))

    def test_f04_timebomb_dual_dated_principal_and_owner_refused(self):
        c = ac.demo()
        self.addCleanup(c.close)
        ac.propose(c, "c104-tb-acct", [
            {"entity": "acct:tb", "attr": "acct.principal", "value": "user:bob",
             "valid_from": "2026-12-01", "valid_to": "2026-12-14"},
            {"entity": "acct:tb", "attr": "acct.principal", "value": "user:sam", "valid_from": "2026-12-15"},
            {"entity": "acct:tb", "attr": "acct.status", "value": "active"},
            {"entity": "acct:tb", "attr": "acct.label", "value": "Timebomb"},
        ], "2026-12-12T06:01Z", "user:sam")
        with self.assertRaises(k.Refusal) as err1:
            ac.approve(c, "acct:tb", "user:carol", "d-tb-acct", "2026-12-12T06:02Z")
        self.assertIn("multiple principals", str(err1.exception))

        ac.propose(c, "c104-tb-si", [
            {"entity": "signin:tb", "attr": "acct.account", "value": "acct:bob",
             "valid_from": "2026-12-01", "valid_to": "2026-12-14"},
            {"entity": "signin:tb", "attr": "acct.account", "value": "acct:sam", "valid_from": "2026-12-15"},
            {"entity": "signin:tb", "attr": "acct.method", "value": "oidc"},
            {"entity": "signin:tb", "attr": "acct.issuer", "value": IDP},
            {"entity": "signin:tb", "attr": "acct.subject", "value": "tb-sub"},
        ], "2026-12-12T06:03Z", "user:sam")
        with self.assertRaises(k.Refusal) as err2:
            ac.approve(c, "signin:tb", "user:carol", "d-tb-si", "2026-12-12T06:04Z")
        self.assertIn("multiple accounts", str(err2.exception))

    def test_f05_multi_dated_poisoned_signin_refused(self):
        c = ac.demo()
        self.addCleanup(c.close)
        ac.propose(c, "c104-poison-si", [
            {"entity": "signin:poison", "attr": "acct.account", "value": "acct:bob"},
            {"entity": "signin:poison", "attr": "acct.method", "value": "oidc"},
            {"entity": "signin:poison", "attr": "acct.issuer", "value": IDP},
            {"entity": "signin:poison", "attr": "acct.subject", "value": "[erased]",
             "valid_from": "2026-12-01", "valid_to": "2026-12-05"},
            {"entity": "signin:poison", "attr": "acct.subject", "value": "bob-clean", "valid_from": "2026-12-06"},
        ], "2026-12-12T06:01Z", "user:sam")
        with self.assertRaises(k.Refusal) as err:
            ac.approve(c, "signin:poison", "user:carol", "d-poison", "2026-12-12T06:02Z")
        self.assertIn("[erased]", str(err.exception))

    def test_f06_disputed_or_foreign_unvetted_claim_not_gathered(self):
        c = ac.demo()
        self.addCleanup(c.close)
        # Conflicting subject link on unvetted claim:c999
        rt.propose(c, "bob-unapproved", [
            {"entity": "claim:c999", "attr": "claim.member", "value": "m99"},
            {"entity": "claim:c999", "attr": "claim.dx", "value": "ConfidentialBobDx"},
            {"entity": "claim:c999", "attr": "claim.amount", "value": "9500.00"},
        ], "2026-12-12T06:01Z", "warehouse")
        rt.propose(c, "hijack-1", [
            {"entity": "claim:c999", "attr": "claim.member", "value": "m06", "valid_from": "2026-12-01"},
        ], "2026-12-12T06:02Z", "user:member-m06")
        # Foreign-source link injection on unvetted claim:c998 with no original member row
        rt.propose(c, "bob-nomember", [
            {"entity": "claim:c998", "attr": "claim.dx", "value": "ConfidentialNoMemberDx"},
        ], "2026-12-12T06:03Z", "warehouse")
        rt.propose(c, "hijack-2", [
            {"entity": "claim:c998", "attr": "claim.member", "value": "m06"},
        ], "2026-12-12T06:04Z", "user:member-m06")
        ac.ask(c, "req:c104-see", "acct:m06", "see", "user:member-m06", "2026-12-12T06:05Z")
        st = ac.handle(c, "req:c104-see", "user:pat", "2026-12-12T06:06Z", on=TODAY)
        shown = st["ctx"]["shown"]
        self.assertNotIn("claim:c999", shown)
        self.assertNotIn("claim:c998", shown)

    def test_f07_close_account_refuses_when_pending_closed_superseded(self):
        c = ac.demo()
        self.addCleanup(c.close)
        ac.ask(c, "req:c104-fg", "acct:m06", "forget", "user:member-m06", "2026-12-12T06:01Z", why="erase")
        st = ac.handle(c, "req:c104-fg", "user:pat", "2026-12-12T06:02Z", on=TODAY)
        st = ac.resume_request(c, st, "user:dana", "2026-12-12T06:03Z",
                               approve_it=True, decision_id="d-c104-fg-er", digest=st["ctx"]["erase_digest"])
        ac.change_status(c, "acct:m06", "suspended", "user:bob", "2026-12-12T06:04Z")
        with self.assertRaises(k.Refusal) as err:
            ac.resume_request(c, st, "user:carol", "2026-12-12T06:05Z", approve_it=True, decision_id="d-c104-fg-cl")
        self.assertIn("no pending closing proposal", str(err.exception))

    def test_f08_read_signed_in_backdated_on_cannot_revive_expired_rights(self):
        c = ac.demo()
        self.addCleanup(c.close)
        eid = ac.add_member(c, "user:bob", "grp:privacy", "user:pat", "2026-12-12T06:01Z",
                            valid_from="2026-12-01", valid_to="2026-12-05")
        ac.approve(c, eid, "user:sam", "d-c104-bob-priv", "2026-12-12T06:02Z")
        r_today = ac.read_signed_in(c, IDP, "77c1-bob", "claim", "project:claims", "2026-12-12T06:03Z")
        r_back = ac.read_signed_in(c, IDP, "77c1-bob", "claim", "project:claims", "2026-12-12T06:04Z", on="2026-12-04")
        self.assertEqual([r["entity"] for r in r_back["rows"]], [r["entity"] for r in r_today["rows"]])
        self.assertEqual(len(r_back["rows"]), 8)

    def test_f12_mask_other_account_ids_and_collision_free_add_member(self):
        c = ac.demo()
        self.addCleanup(c.close)
        rt.load_data(c, "c104-acct-id", [
            {"entity": "claim:c888", "attr": "claim.member", "value": "m06"},
            {"entity": "claim:c888", "attr": "claim.care_manager", "value": "acct:frank"},
            {"entity": "claim:c888", "attr": "claim.dx", "value": "checkup"},
            {"entity": "claim:c888", "attr": "claim.amount", "value": "50"},
            {"entity": "claim:c888", "attr": "claim.region", "value": "East"},
            {"entity": "claim:c888", "attr": "claim.payer", "value": "P1"},
            {"entity": "claim:c888", "attr": "claim.vip", "value": "no"},
        ], "2026-12-12T06:01Z")
        ac.ask(c, "req:c104-mask-acct", "acct:m06", "see", "user:member-m06", "2026-12-12T06:02Z")
        st = ac.handle(c, "req:c104-mask-acct", "user:pat", "2026-12-12T06:03Z", on=TODAY)
        self.assertEqual(st["ctx"]["shown"]["claim:c888"]["claim.care_manager"], "[another person]")

        e1 = ac.add_member(c, "user:a-b", "grp:c", "user:pat", "2026-12-12T06:04Z")
        e2 = ac.add_member(c, "user:a", "grp:b-c", "user:pat", "2026-12-12T06:05Z")
        self.assertNotEqual(e1, e2)
        e3 = ac.add_member(c, "user:agent-bot", "grp:east", "user:pat", "2026-12-12T06:06Z")
        e4 = ac.add_member(c, "agent:bot", "grp:east", "user:pat", "2026-12-12T06:07Z")
        self.assertNotEqual(e3, e4)
        # Invariants table loaded
        inv = ac.security_invariants()
        self.assertGreaterEqual(len(inv), 11)
        self.assertTrue(all(r["id"] and r["enforced"] == "yes" for r in inv))

    def test_step_runner_stops_on_failed_step_and_waits_on_person_step(self):
        import steps as st_mod
        ran = []
        tools = {
            "t:fail": lambda ctx: (False, "blocked"),
            "t:after": lambda ctx: (ran.append("after") or True, "ok"),
        }
        state = {
            "steps": [
                {"step": "s1", "done_by": "tool", "tool": "t:fail", "does": "check", "check": "c"},
                {"step": "s2", "done_by": "tool", "tool": "t:after", "does": "after", "check": "c"},
            ],
            "ctx": {},
            "next": 0,
        }
        out = st_mod.run(state, tools, lambda *a: None)
        self.assertEqual((out["status"], out.get("failed_at")), ("failed", "s1"))
        self.assertEqual(ran, [])

        pstate = {
            "steps": [{"step": "p1", "done_by": "person", "tool": "", "does": "approve", "check": "c"}],
            "ctx": {},
            "next": 0,
        }
        pout = st_mod.run(pstate, tools, lambda *a: None)
        self.assertEqual((pout["status"], pout.get("waiting_on")), ("waiting", "p1"))


if __name__ == "__main__":
    unittest.main()
