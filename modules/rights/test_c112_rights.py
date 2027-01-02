# SPDX-License-Identifier: Apache-2.0
"""C112 fail-first regression tests for modules/rights/rights.py (SG-02..SG-05)."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (HERE, ROOT / "kernel", ROOT / "modules" / "accounts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import accounts as ac
import rights as rt
import derpybase_mini as k

NOW = "2026-12-12T06:00Z"
TODAY = "2026-12-12"
ATTR = lambda tbl, col: "claim." + col.lower()


class C112RightsHardening(unittest.TestCase):
    def test_sg02_self_rule_never_matches_erased_or_blank_login(self):
        c = ac.demo()
        self.addCleanup(c.close)
        rt.propose_and_approve(c, "c112-self", [
            {"entity": "user:m01", "attr": "rights.kind", "value": "user"},
            {"entity": "user:m01", "attr": "rights.label", "value": "Member m01"},
            {"entity": "user:m01", "attr": "rights.login", "value": "m01@example"},
            {"entity": "rule:c112-self", "attr": "rights.principal", "value": "*"},
            {"entity": "rule:c112-self", "attr": "rights.applies_to", "value": "claim"},
            {"entity": "rule:c112-self", "attr": "rights.effect", "value": "allow"},
            {"entity": "rule:c112-self", "attr": "rights.attr", "value": "claim.member"},
            {"entity": "rule:c112-self", "attr": "rights.op", "value": "self"},
            {"entity": "grant:c112-m06-view", "attr": "rights.principal", "value": "user:member-m06"},
            {"entity": "grant:c112-m06-view", "attr": "rights.object", "value": "project:claims"},
            {"entity": "grant:c112-m06-view", "attr": "rights.capability", "value": "view"},
            {"entity": "grant:c112-m06-view", "attr": "rights.effect", "value": "allow"},
            {"entity": "col:c112-m06-show", "attr": "rights.principal", "value": "user:member-m06"},
            {"entity": "col:c112-m06-show", "attr": "rights.applies_to", "value": "claim"},
            {"entity": "col:c112-m06-show", "attr": "rights.attr", "value": "*"},
            {"entity": "col:c112-m06-show", "attr": "rights.treatment", "value": "show"},
        ], "2026-12-06T09:00Z", "user:pat", "user:sam", "2026-12-06T09:05Z")
        ac.propose(c, "c112-accts", [
            {"entity": "acct:m01", "attr": "acct.principal", "value": "user:m01"},
            {"entity": "acct:m01", "attr": "acct.status", "value": "active"},
            {"entity": "acct:m01", "attr": "acct.label", "value": "M01"},
            {"entity": "link:m01", "attr": "acct.account", "value": "acct:m01"},
            {"entity": "link:m01", "attr": "acct.kind", "value": "claim.member"},
            {"entity": "link:m01", "attr": "acct.value", "value": "m01"},
            {"entity": "acct:m06-2", "attr": "acct.principal", "value": "user:member-m06"},
            {"entity": "acct:m06-2", "attr": "acct.status", "value": "active"},
            {"entity": "acct:m06-2", "attr": "acct.label", "value": "M06 second"},
        ], "2026-12-06T09:10Z", "user:sam")
        for i, ent in enumerate(("acct:m01", "link:m01", "acct:m06-2")):
            ac.approve(c, ent, "user:carol", "d-sg02-%d" % i, "2026-12-06T09:15Z")
        for idx, (acct_id, u_id) in enumerate((("acct:m01", "user:m01"), ("acct:m06", "user:member-m06"))):
            rid = "req:sg02-%d" % idx
            ac.ask(c, rid, acct_id, "forget", u_id, "2026-12-12T06:%02dZ" % (idx * 10), why="forget")
            s = ac.handle(c, rid, "user:pat", "2026-12-12T06:%02dZ" % (idx * 10 + 1), on=TODAY)
            s = ac.resume_request(c, s, "user:dana", "2026-12-12T06:%02dZ" % (idx * 10 + 2),
                                  approve_it=True, decision_id="d-er-sg02-%d" % idx, digest=s["ctx"]["erase_digest"])
            ac.resume_request(c, s, "user:carol", "2026-12-12T06:%02dZ" % (idx * 10 + 3),
                              approve_it=True, decision_id="d-cl-sg02-%d" % idx)
        snap = rt.Rights(c, known_at="2026-12-12T06:30Z", on=TODAY)
        self.assertEqual([e for e, d in snap.visible("user:member-m06", "claim").items() if d["visible"]], [])
        out = rt.read(c, "user:member-m06", "claim", "project:claims", "2026-12-12T06:30Z", on=TODAY, record=False)
        self.assertEqual(out["rows"], [])
        native, _ = rt.native_entitlements(snap, "claim", principals=["user:member-m06"])
        self.assertFalse(any(row["value"] == rt.ERASED_LOGIN for row in native))

    def test_sg03_aggregate_refuses_masked_measure_under_wildcard_or_proposed_aggregate_only(self):
        c = rt.demo()
        self.addCleanup(c.close)
        rt.propose_and_approve(c, "sg03-a", [
            {"entity": "col:sg03-mask", "attr": "rights.principal", "value": "grp:east-analysts"},
            {"entity": "col:sg03-mask", "attr": "rights.applies_to", "value": "claim"},
            {"entity": "col:sg03-mask", "attr": "rights.attr", "value": "claim.amount"},
            {"entity": "col:sg03-mask", "attr": "rights.treatment", "value": "mask"},
            {"entity": "col:sg03-agg", "attr": "rights.principal", "value": "user:alice"},
            {"entity": "col:sg03-agg", "attr": "rights.applies_to", "value": "claim"},
            {"entity": "col:sg03-agg", "attr": "rights.attr", "value": "*"},
            {"entity": "col:sg03-agg", "attr": "rights.treatment", "value": "aggregate_only"},
            {"entity": "setting:min_cell", "attr": "rights.setting", "value": "2"},
        ], "2026-12-03T09:00Z", "user:pat", "user:sam", "2026-12-03T09:05Z")
        res_a = rt.aggregate(c, "user:alice", "claim", "claim.amount", "claim.region", "project:claims", NOW, record=False)
        self.assertIn("refused", res_a)

        # Unapproved aggregate_only proposal must never unlock summing a masked column
        c2 = rt.demo()
        self.addCleanup(c2.close)
        rt.propose_and_approve(c2, "sg03-b1", [
            {"entity": "col:sg03-bmask", "attr": "rights.principal", "value": "user:alice"},
            {"entity": "col:sg03-bmask", "attr": "rights.applies_to", "value": "claim"},
            {"entity": "col:sg03-bmask", "attr": "rights.attr", "value": "claim.amount"},
            {"entity": "col:sg03-bmask", "attr": "rights.treatment", "value": "mask"},
            {"entity": "setting:min_cell", "attr": "rights.setting", "value": "2"},
        ], "2026-12-03T09:00Z", "user:pat", "user:sam", "2026-12-03T09:05Z")
        rt.propose(c2, "sg03-bevil", [
            {"entity": "col:sg03-bevil", "attr": "rights.principal", "value": "*"},
            {"entity": "col:sg03-bevil", "attr": "rights.applies_to", "value": "claim"},
            {"entity": "col:sg03-bevil", "attr": "rights.attr", "value": "claim.amount"},
            {"entity": "col:sg03-bevil", "attr": "rights.treatment", "value": "aggregate_only"},
        ], "2026-12-04T09:00Z", "user:alice")
        res_b = rt.aggregate(c2, "user:alice", "claim", "claim.amount", "claim.region", "project:claims", NOW, record=False)
        self.assertIn("refused", res_b)

        # Proposed emergency *:mask stops aggregate() even when principal already has *:aggregate_only
        c3 = rt.demo()
        self.addCleanup(c3.close)
        rt.propose_and_approve(c3, "sg03-c1", [
            {"entity": "col:sg03-cagg", "attr": "rights.principal", "value": "user:bob"},
            {"entity": "col:sg03-cagg", "attr": "rights.applies_to", "value": "claim"},
            {"entity": "col:sg03-cagg", "attr": "rights.attr", "value": "*"},
            {"entity": "col:sg03-cagg", "attr": "rights.treatment", "value": "aggregate_only"},
            {"entity": "setting:min_cell", "attr": "rights.setting", "value": "2"},
        ], "2026-12-03T09:00Z", "user:pat", "user:sam", "2026-12-03T09:05Z")
        rt.propose(c3, "sg03-cemerg", [
            {"entity": "col:sg03-cemerg", "attr": "rights.principal", "value": "*"},
            {"entity": "col:sg03-cemerg", "attr": "rights.applies_to", "value": "claim"},
            {"entity": "col:sg03-cemerg", "attr": "rights.attr", "value": "*"},
            {"entity": "col:sg03-cemerg", "attr": "rights.treatment", "value": "mask"},
        ], "2026-12-04T09:00Z", "user:pat")
        res_c = rt.aggregate(c3, "user:bob", "claim", "claim.amount", "claim.region", "project:claims", NOW, record=False)
        self.assertIn("refused", res_c)

    def test_sg03_aggregate_refuses_a_measure_masked_only_by_a_wildcard(self):
        # no rule names claim.amount, so nothing marks it "named"; its treatment alone must stop the sum
        c = rt.demo()
        self.addCleanup(c.close)
        rt.propose_and_approve(c, "sg03-d", [
            {"entity": "col:sg03-dmask", "attr": "rights.principal", "value": "user:alice"},
            {"entity": "col:sg03-dmask", "attr": "rights.applies_to", "value": "claim"},
            {"entity": "col:sg03-dmask", "attr": "rights.attr", "value": "*"},
            {"entity": "col:sg03-dmask", "attr": "rights.treatment", "value": "mask"},
        ], "2026-12-03T09:00Z", "user:pat", "user:sam", "2026-12-03T09:05Z")
        col = rt.Rights(c, known_at=NOW, on=TODAY).column("user:alice", "claim", "claim.amount")
        self.assertEqual(col["treatment"], "mask")
        self.assertNotIn(col.get("named"), ("hide", "mask"))
        self.assertFalse(col.get("masked"))
        res = rt.aggregate(c, "user:alice", "claim", "claim.amount", "claim.region", "project:claims", NOW, record=False)
        self.assertIn("refused", res)

    def test_sg05_a_tablepermission_the_reader_did_not_place_holds_the_role_and_says_why(self):
        # a second tablePermission nested under the first is not a block of its own: the role is held as not read,
        # and the reason says so, rather than offering a joined filter that only fails later in translation
        _, rep = rt.import_powerbi_roles(
            'role \'East\'\n\tmodelPermission: read\n\ttablePermission Claims = [region] = "East"\n'
            '\t\ttablePermission Members = [vip] = "no"\n', "claim", ATTR)
        self.assertEqual(rep["translated"], [])
        self.assertEqual(len(rep["held"]), 1)
        self.assertIn("2 tablePermission lines, 1 placed", rep["held"][0]["expr"])

    def test_sg04_proposed_emergency_deny_blocks_direct_and_child_allows(self):
        c = rt.demo()
        self.addCleanup(c.close)
        rt.propose_and_approve(c, "sg04-allow", [
            {"entity": "grant:sg04-wb", "attr": "rights.principal", "value": "user:alice"},
            {"entity": "grant:sg04-wb", "attr": "rights.object", "value": "project:claims/workbook:q4"},
            {"entity": "grant:sg04-wb", "attr": "rights.capability", "value": "view"},
            {"entity": "grant:sg04-wb", "attr": "rights.effect", "value": "allow"},
        ], "2026-12-03T09:00Z", "user:pat", "user:sam", "2026-12-03T09:05Z")
        rt.propose(c, "sg04-deny", [
            {"entity": "grant:sg04-emerg", "attr": "rights.principal", "value": "*"},
            {"entity": "grant:sg04-emerg", "attr": "rights.object", "value": "project:claims"},
            {"entity": "grant:sg04-emerg", "attr": "rights.capability", "value": "view"},
            {"entity": "grant:sg04-emerg", "attr": "rights.effect", "value": "deny"},
        ], "2026-12-04T09:00Z", "user:pat")
        snap = rt.Rights(c, known_at=NOW, on=TODAY)
        self.assertFalse(snap.can("user:alice", "view", "project:claims/workbook:q4")["allowed"])
        self.assertFalse(snap.can("user:alice", "view", "project:claims")["allowed"])

    def test_sg05_powerbi_tmdl_import_fails_closed_on_four_bypasses(self):
        # modelPermission: none must be held
        _, rep_a = rt.import_powerbi_roles(
            'role \'Blocked\'\n\tmodelPermission: none\n\ttablePermission Claims = [region] = "East"\n',
            "claim", ATTR)
        self.assertEqual(rep_a["translated"], [])
        self.assertEqual(len(rep_a["held"]), 1)

        # Two tablePermission filters (Power BI AND) must never flatten to OR allow rules
        _, rep_b = rt.import_powerbi_roles(
            'role \'EastActive\'\n\tmodelPermission: read\n'
            '\ttablePermission Claims = [region] = "East"\n'
            '\ttablePermission Members = [status] = "Active"\n',
            "claim", ATTR)
        self.assertEqual(rep_b["translated"], [])
        self.assertEqual(len(rep_b["held"]), 1)

        # Stray continuation line under columnPermission must be held
        _, rep_c = rt.import_powerbi_roles(
            'role \'EastNotVIP\'\n\tmodelPermission: read\n'
            '\ttablePermission Claims =\n\t\t[region] = "East"\n'
            '\t\tcolumnPermission dx\n\t\t\tmetadataPermission: none\n\t\t\t&& [vip] <> "yes"\n',
            "claim", ATTR)
        self.assertEqual(rep_c["translated"], [])
        self.assertEqual(len(rep_c["held"]), 1)

        # Duplicate role name must not emit colliding rule IDs and holds every duplicate occurrence (C104-F09)
        rows_d, rep_d = rt.import_powerbi_roles(
            'role \'East\'\n\tmodelPermission: read\n\ttablePermission Claims = [region] = "East"\n\n'
            'role \'East\'\n\tmodelPermission: read\n\ttablePermission Claims = [region] = "West"\n',
            "claim", ATTR)
        rids = [r["entity"] for r in rows_d if r["entity"].startswith("rule:") and r["attr"] == "rights.op"]
        self.assertEqual(len(rids), len(set(rids)))
        self.assertEqual(rep_d["translated"], [])
        self.assertEqual(len(rep_d["held"]), 2)


if __name__ == "__main__":
    unittest.main()


def _deny(c, ent, obj, cap, principal="*", by="user:pat", at="2026-12-04T09:00Z"):
    rt.propose(c, ent, [dict(entity=ent, attr="rights." + a, value=v) for a, v in (
        ("principal", principal), ("object", obj), ("capability", cap), ("effect", "deny"))], at, by)


def _wb_allow(c):
    rt.propose_and_approve(c, "wb", [dict(entity="grant:wb", attr="rights." + a, value=v) for a, v in (
        ("principal", "user:alice"), ("object", "project:claims/workbook:q4"), ("capability", "view"), ("effect", "allow"))],
        "2026-12-03T09:00Z", "user:pat", "user:sam", "2026-12-03T09:05Z")


class C112ReviewFollowUps(unittest.TestCase):
    """Claude on DERPY's bypass replay of PR 253, C1: the early proposed-deny refusal must not lock approvers out."""

    def test_c1_a_proposed_deny_never_takes_set_rights_from_its_holders(self):
        c = rt.demo()
        self.addCleanup(c.close)
        _deny(c, "grant:lock", "rights", "set_rights", by="user:pat")
        snap = rt.Rights(c, known_at=NOW, on=TODAY)
        self.assertEqual(sorted(p for p in snap.principals() if snap.can(p, "set_rights", "rights")["allowed"]),
                         ["user:pat", "user:sam"])

    def test_c1_a_proposed_deny_never_takes_set_accounts_from_an_approver(self):
        c = ac.demo()
        self.addCleanup(c.close)
        _deny(c, "grant:lock2", "accounts", "set_accounts", by="user:pat", at="2026-12-06T09:00Z")
        ac.propose(c, "lbl", [{"entity": "acct:bob", "attr": "acct.label", "value": "Bob B"}], "2026-12-12T05:00Z", "user:sam")
        ac.approve(c, "acct:bob", "user:carol", "d-lbl", "2026-12-12T05:10Z")

    def test_c1_only_an_emergency_from_someone_holding_set_rights_fails_closed_early(self):
        c = rt.demo()
        self.addCleanup(c.close)
        _wb_allow(c)
        rt.propose(c, "edge", [dict(entity="edge:x", attr=a, value=v) for a, v in (
            ("kind", "member_of"), ("from", "user:alice"), ("to", "grp:quarantine"))], "2026-12-04T08:00Z", "user:frank")
        _deny(c, "grant:frank", "project:claims", "view", principal="grp:quarantine", by="user:frank")
        self.assertTrue(rt.Rights(c, known_at=NOW, on=TODAY).can("user:alice", "view", "project:claims/workbook:q4")["allowed"])
        _deny(c, "grant:emerg", "project:claims", "view", by="user:pat")
        r = rt.Rights(c, known_at=NOW, on=TODAY).can("user:alice", "view", "project:claims/workbook:q4")
        self.assertEqual((r["allowed"], r["by"]), (False, ["grant:emerg"]))

    def test_d1_a_later_proposal_on_the_grant_cannot_disarm_an_emergency_deny(self):
        for by, effect in (("user:frank", "deny"), ("user:frank", "allow"), ("user:alice", "deny")):
            c = rt.demo()
            _wb_allow(c)
            _deny(c, "grant:emerg", "project:claims", "view", by="user:pat")
            rt.propose(c, "again", [{"entity": "grant:emerg", "attr": "rights.effect", "value": effect}],
                       "2026-12-05T09:00Z", by)
            r = rt.Rights(c, known_at=NOW, on=TODAY).can("user:alice", "view", "project:claims/workbook:q4")
            self.assertEqual((r["allowed"], r["by"]), (False, ["grant:emerg"]), (by, effect))
            c.close()

    def test_d1_a_decision_still_ends_the_emergency(self):
        c = rt.demo()
        self.addCleanup(c.close)
        _wb_allow(c)
        _deny(c, "grant:emerg", "project:claims", "view", by="user:pat")
        k.reject(c, "grant:emerg", "user:sam", "d-rej", "2026-12-05T09:00Z")
        self.assertTrue(rt.Rights(c, known_at=NOW, on=TODAY).can("user:alice", "view", "project:claims/workbook:q4")["allowed"])
