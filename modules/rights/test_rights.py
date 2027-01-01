# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for the rights module. Every parity row marked meets or beyond names one of these."""
import csv
import json
import os
import random
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rights as r  # noqa: E402

k = r.k
NOW = "2026-12-12T06:00Z"
TODAY = "2026-12-12"
KIT_ROLES = {"DERPYBase rights %d" % i for i in range(1, 5)}   # desktop-checks RK-1: dana isn't exported (C86-R3)


def rows(*specs):
    return [{"entity": e, "attr": a, "value": v, "valid_from": vf, "valid_to": vt}
            for (e, a, v, *rest) in specs for vf, vt in [(rest + [None, None])[:2]]]


def visible(conn, p, at=NOW, on=TODAY):
    return {e for e, d in r.Rights(conn, known_at=at, on=on).visible(p, "claim").items() if d["visible"]}


def claims(where):
    data = {}
    for x in r.read_csv("demo-claims.csv"):
        data.setdefault(x["entity"], {})[x["attr"]] = x["value"]
    return {e for e, d in data.items() if where(d)}


class Rights(unittest.TestCase):
    def setUp(self):
        self.c = r.demo()

    def test_a_later_undated_row_beats_an_earlier_dated_one_in_the_same_minute(self):
        # break-it ACCT-01 at the rights level: fold rows in recorded order, statement id breaking a same-minute tie
        at = "2026-12-30T00:00Z"
        r._stage_admit(self.c, "s1", [{"entity": "setting:tie", "attr": "rights.setting", "value": "old", "valid_from": "2026-01-01"}],
                       at, "user:pat", r.STRICT)
        r.approve(self.c, "setting:tie", "user:sam", "t1", at)
        r._stage_admit(self.c, "s2", [{"entity": "setting:tie", "attr": "rights.setting", "value": "new"}], at, "user:pat", r.STRICT)
        r.approve(self.c, "setting:tie", "user:sam", "t2", at)
        self.assertEqual(r.Rights(self.c, known_at=at, on="2026-12-30").setting("tie"), "new")

    def test_set_rights_approves_only_rights_entities(self):
        # break-it ACCT-05: an account or any other module's entity has its own approver
        r._stage_admit(self.c, "acct", [{"entity": "acct:x", "attr": "rights.label", "value": "x"}], "2026-12-30T00:00Z",
                       "user:pat", r.STRICT)
        with self.assertRaises(r.k.Refusal):
            r.approve(self.c, "acct:x", "user:sam", "a", "2026-12-30T00:01Z")

    # ---------------------------------------------------------------- rows
    def test_group_entitlement_through_nested_groups(self):
        self.assertEqual(visible(self.c, "user:alice"), claims(lambda d: d["claim.region"] == "East" and d["claim.vip"] == "no"))
        ex = r.Rights(self.c, on=TODAY).explain("user:alice", "claim", sorted(visible(self.c, "user:alice"))[0])
        self.assertIn("grp:analysts", ex["groups"])
        self.assertTrue(any("rule:analysts-region" in x for x in ex["lines"]))

    def test_self_rule_care_manager(self):
        self.assertEqual(visible(self.c, "user:erin"),
                         claims(lambda d: d["claim.care_manager"] == "user:erin" and d["claim.vip"] == "no"))

    def test_manager_sees_reports_at_any_depth(self):
        self.assertEqual(visible(self.c, "user:carol"), claims(lambda d: d["claim.vip"] == "no"))
        # Alice sees only her region; once Erin reports to her, Erin's claims in other regions come with the tree
        # only for managers: Alice isn't one, so nothing changes for her until she joins the group.
        before = visible(self.c, "user:alice")
        r.propose_and_approve(self.c, "alice-mgr", rows(("edge:member-alice-managers", "from", "user:alice"),
                                                         ("edge:member-alice-managers", "kind", "member_of"),
                                                         ("edge:member-alice-managers", "to", "grp:managers")),
                              "2026-12-12T07:00Z", "user:pat", "user:sam", "2026-12-12T07:05Z")
        after = visible(self.c, "user:alice", at="2026-12-12T08:00Z")
        self.assertTrue(before < after)
        self.assertEqual(after - before, claims(lambda d: d["claim.care_manager"] == "user:erin" and d["claim.region"] != "East"
                                                 and d["claim.vip"] == "no"))

    def test_proposed_membership_never_grants_a_capability(self):
        # Box leak hunt 12-21 (PR 885): can() and column() read group levels in the deny direction, so a member_of edge
        # still waiting for approval let its group's allow grants through. Proposed memberships may only restrict.
        self.assertFalse(r.Rights(self.c).can("user:alice", "share", "project:claims")["allowed"])
        r.propose(self.c, "alice-wants-managers", rows(("edge:member-alice-mgr2", "from", "user:alice"),
                                                       ("edge:member-alice-mgr2", "kind", "member_of"),
                                                       ("edge:member-alice-mgr2", "to", "grp:managers")),
                  "2026-12-12T07:00Z", "user:alice")
        snap = r.Rights(self.c, known_at="2026-12-12T08:00Z")
        self.assertFalse(snap.can("user:alice", "share", "project:claims")["allowed"])
        r.approve(self.c, "edge:member-alice-mgr2", "user:pat", "alice-mgr2:0", "2026-12-12T08:30Z")
        self.assertTrue(r.Rights(self.c, known_at="2026-12-12T09:00Z").can("user:alice", "share", "project:claims")["allowed"])

    def test_deny_with_unless_only_privacy_sees_vip(self):
        vip = claims(lambda d: d["claim.vip"] == "yes")
        snap = r.Rights(self.c, on=TODAY)
        for e in vip:
            self.assertEqual(sorted(snap.who_can_see("claim", e)), ["user:pat"])

    def test_temporary_cover_ends_on_its_date(self):
        north = claims(lambda d: d["claim.region"] == "North" and d["claim.vip"] == "no")
        self.assertTrue(north <= visible(self.c, "user:bob", on="2026-11-15"))
        self.assertFalse(north & visible(self.c, "user:bob", on=TODAY))

    def test_admin_holds_set_rights_but_sees_no_rows(self):
        snap = r.Rights(self.c, on=TODAY)
        self.assertTrue(snap.can("user:sam", "set_rights", "rights")["allowed"])
        self.assertEqual(visible(self.c, "user:sam"), set())
        self.assertIn("may not view", r.read(self.c, "user:sam", "claim", "project:claims", NOW, TODAY)["refused"])
        self.assertEqual(snap.setting("author_bypass"), "no")

    def test_agent_on_behalf_of_gets_the_intersection(self):
        alone = r.read(self.c, "agent:savant", "claim", "project:claims", NOW, TODAY)
        self.assertEqual(len(alone["rows"]), 22)
        both = r.read(self.c, "agent:savant", "claim", "project:claims", NOW, TODAY, on_behalf_of="user:alice")
        self.assertEqual({x["entity"] for x in both["rows"]}, visible(self.c, "user:alice"))
        self.assertEqual(both["columns"]["claim.member"]["treatment"], "hide")   # agent's hide beats alice's mask
        self.assertTrue(all("claim.member" not in x and "claim.dx" not in x for x in both["rows"]))
        r.propose_and_approve(self.c, "alice-payer", rows(("col:alice-payer", "rights.principal", "user:alice"),
                                                           ("col:alice-payer", "rights.applies_to", "claim"),
                                                           ("col:alice-payer", "rights.attr", "claim.payer"),
                                                           ("col:alice-payer", "rights.treatment", "hide")),
                              "2026-12-12T07:00Z", "user:pat", "user:sam", "2026-12-12T07:01Z")
        later = r.read(self.c, "agent:savant", "claim", "project:claims", "2026-12-12T07:02Z", TODAY, on_behalf_of="user:alice")
        self.assertEqual(later["columns"]["claim.payer"]["treatment"], "hide")   # the person's stricter rule wins too
        self.assertTrue(all("claim.payer" not in x for x in later["rows"]))
        # an agent reads with ai_read; a person without it can't stand in for one
        self.assertFalse(r.Rights(self.c).can("user:alice", "ai_read", "project:claims")["allowed"])

    def test_bad_rule_rows_are_held_and_never_grant(self):
        r.propose(self.c, "typo", rows(("rule:typo", "rights.principal", "user:alice"), ("rule:typo", "rights.applies_to", "claim"),
                                        ("rule:typo", "rights.effect", "allow"), ("rule:typo", "rights.attr", "*"),
                                        ("rule:typo", "rights.op", "everything")), "2026-12-12T07:00Z", "user:pat")
        held = self.c.execute("SELECT code FROM holds WHERE entity='rule:typo'").fetchall()
        self.assertEqual(held, [("HOLD-UNKNOWN-CODE",)])
        r.approve(self.c, "rule:typo", "user:sam", "d-typo", "2026-12-12T07:05Z")
        self.assertEqual(visible(self.c, "user:alice", at="2026-12-12T08:00Z"), visible(self.c, "user:alice"))
        with self.assertRaises(k.Refusal):   # a region outside the domain is held too; a wrong type is refused
            r.propose(self.c, "typo2", rows(("ent:x", "rights.principal", "user:alice"), ("ent:x", "rights.key", "claim.region"),
                                             ("ent:x", "rights.value", "West", "2026-13-01", None)), "2026-12-12T07:10Z", "user:pat")

    # ---------------------------------------------------------------- governance
    def test_proposed_allow_grants_nothing_proposed_deny_denies(self):
        west = claims(lambda d: d["claim.region"] == "West" and d["claim.vip"] == "no")
        r.propose(self.c, "alice-west", rows(("ent:alice-west", "rights.principal", "user:alice"),
                                              ("ent:alice-west", "rights.key", "claim.region"),
                                              ("ent:alice-west", "rights.value", "West")), "2026-12-12T07:00Z", "user:pat")
        self.assertFalse(west & visible(self.c, "user:alice", at="2026-12-12T07:01Z"))
        r.approve(self.c, "ent:alice-west", "user:sam", "d-aw", "2026-12-12T07:02Z")
        self.assertTrue(west <= visible(self.c, "user:alice", at="2026-12-12T07:03Z"))
        r.propose(self.c, "no-payer", rows(("rule:no-larkspur", "rights.principal", "grp:analysts"),
                                            ("rule:no-larkspur", "rights.applies_to", "claim"), ("rule:no-larkspur", "rights.effect", "deny"),
                                            ("rule:no-larkspur", "rights.attr", "claim.payer"), ("rule:no-larkspur", "rights.op", "eq"),
                                            ("rule:no-larkspur", "rights.arg", "Larkspur Mutual")), "2026-12-12T07:04Z", "user:pat")
        seen = visible(self.c, "user:alice", at="2026-12-12T07:05Z")
        self.assertTrue(seen)
        self.assertFalse(seen & claims(lambda d: d["claim.payer"] == "Larkspur Mutual"))

    def test_proposed_membership_never_grants_capabilities_or_set_rights(self):
        # P1: proposing member_of into a group with an approved allow grant must not grant view before approval
        self.assertFalse(r.Rights(self.c, known_at=NOW, on=TODAY).can("user:sam", "view", "project:claims")["allowed"])
        r.propose(self.c, "sam-staff", rows(("edge:sam-all", "from", "user:sam"), ("edge:sam-all", "kind", "member_of"),
                                            ("edge:sam-all", "to", "grp:all-staff")), "2026-12-12T07:00Z", "user:sam")
        self.assertFalse(r.Rights(self.c, known_at="2026-12-12T07:01Z", on=TODAY).can("user:sam", "view", "project:claims")["allowed"])
        # Nested proposed chain (user:sam -> grp:admins -> grp:all-staff) must not grant either
        r.propose(self.c, "admins-staff", rows(("edge:adm-all", "from", "grp:admins"), ("edge:adm-all", "kind", "member_of"),
                                               ("edge:adm-all", "to", "grp:all-staff")), "2026-12-12T07:02Z", "user:sam")
        self.assertFalse(r.Rights(self.c, known_at="2026-12-12T07:03Z", on=TODAY).can("user:sam", "view", "project:claims")["allowed"])
        # P2: proposing member_of into a group holding set_rights must not bypass approve()
        r.propose_and_approve(self.c, "adm-set", rows(("grant:adm-set", "rights.principal", "grp:admins"),
                                                      ("grant:adm-set", "rights.object", "rights"),
                                                      ("grant:adm-set", "rights.capability", "set_rights"),
                                                      ("grant:adm-set", "rights.effect", "allow")),
                              "2026-12-12T07:04Z", "user:pat", "user:sam", "2026-12-12T07:05Z")
        r.propose(self.c, "alice-share", rows(("grant:alice-share", "rights.principal", "user:alice"),
                                              ("grant:alice-share", "rights.object", "project:claims"),
                                              ("grant:alice-share", "rights.capability", "share"),
                                              ("grant:alice-share", "rights.effect", "allow")),
                  "2026-12-12T07:06Z", "user:pat")
        r.propose(self.c, "alice-esc", rows(("edge:alice-adm", "from", "user:alice"), ("edge:alice-adm", "kind", "member_of"),
                                            ("edge:alice-adm", "to", "grp:admins")), "2026-12-12T07:07Z", "user:alice")
        with self.assertRaises(k.Refusal) as e:
            r.approve(self.c, "grant:alice-share", "user:alice", "d-esc", "2026-12-12T07:08Z")
        self.assertIn("set_rights", str(e.exception))
        # P3: proposing member_of into a group with a child-object allow must not shadow a parent deny
        r.propose_and_approve(self.c, "child-allow", rows(("grp:special", "rights.kind", "group"),
                                                          ("grant:special-pmpm", "rights.principal", "grp:special"),
                                                          ("grant:special-pmpm", "rights.object", "project:claims/workbook:pmpm"),
                                                          ("grant:special-pmpm", "rights.capability", "view"),
                                                          ("grant:special-pmpm", "rights.effect", "allow"),
                                                          ("grant:sam-deny", "rights.principal", "user:sam"),
                                                          ("grant:sam-deny", "rights.object", "project:claims"),
                                                          ("grant:sam-deny", "rights.capability", "view"),
                                                          ("grant:sam-deny", "rights.effect", "deny")),
                              "2026-12-12T07:09Z", "user:pat", "user:sam", "2026-12-12T07:10Z")
        r.propose(self.c, "sam-special", rows(("edge:sam-special", "from", "user:sam"), ("edge:sam-special", "kind", "member_of"),
                                              ("edge:sam-special", "to", "grp:special")), "2026-12-12T07:11Z", "user:sam")
        self.assertFalse(r.Rights(self.c, known_at="2026-12-12T07:12Z", on=TODAY).can("user:sam", "view", "project:claims/workbook:pmpm")["allowed"])
        # Fail-closed direction still holds: proposing member_of into a deny group denies immediately
        self.assertTrue(r.Rights(self.c, known_at="2026-12-12T07:12Z", on=TODAY).can("user:erin", "download_summary", "project:claims")["allowed"])
        r.propose(self.c, "erin-con", rows(("edge:erin-con", "from", "user:erin"), ("edge:erin-con", "kind", "member_of"),
                                           ("edge:erin-con", "to", "grp:contractors")), "2026-12-12T07:13Z", "user:pat")
        self.assertFalse(r.Rights(self.c, known_at="2026-12-12T07:14Z", on=TODAY).can("user:erin", "download_summary", "project:claims")["allowed"])
        # Once approved, the allow membership takes effect normally
        r.approve(self.c, "edge:sam-all", "user:pat", "d-sam-all", "2026-12-12T07:15Z")
        self.assertFalse(r.Rights(self.c, known_at="2026-12-12T07:16Z", on=TODAY).can("user:sam", "view", "project:claims")["allowed"])  # user deny beats group allow
        r.approve(self.c, "edge:sam-special", "user:pat", "d-sam-sp", "2026-12-12T07:17Z")
        self.assertTrue(r.Rights(self.c, known_at="2026-12-12T07:18Z", on=TODAY).can("user:sam", "view", "project:claims/workbook:pmpm")["allowed"])

    def test_proposed_column_rules_and_memberships_only_tighten(self):
        # P4 & P6: proposing member_of into groups with show or aggregate_only must not relax * = hide
        self.assertEqual(r.Rights(self.c, known_at=NOW, on=TODAY).column("user:sam", "claim", "claim.dx")["treatment"], "hide")
        r.propose(self.c, "sam-cm", rows(("edge:sam-cm", "from", "user:sam"), ("edge:sam-cm", "kind", "member_of"),
                                         ("edge:sam-cm", "to", "grp:care-managers")), "2026-12-12T07:00Z", "user:sam")
        self.assertEqual(r.Rights(self.c, known_at="2026-12-12T07:01Z", on=TODAY).column("user:sam", "claim", "claim.dx")["treatment"], "hide")
        r.propose(self.c, "sam-aud", rows(("edge:sam-aud", "from", "user:sam"), ("edge:sam-aud", "kind", "member_of"),
                                          ("edge:sam-aud", "to", "grp:auditors")), "2026-12-12T07:02Z", "user:sam")
        self.assertEqual(r.Rights(self.c, known_at="2026-12-12T07:03Z", on=TODAY).column("user:sam", "claim", "claim.dx")["treatment"], "hide")
        # P5: proposing a user-level mask rule must not relax a hide column
        r.propose(self.c, "alice-relax", rows(("col:alice-relax", "rights.principal", "user:alice"),
                                              ("col:alice-relax", "rights.applies_to", "claim"),
                                              ("col:alice-relax", "rights.attr", "claim.dx"),
                                              ("col:alice-relax", "rights.treatment", "mask")), "2026-12-12T07:04Z", "user:alice")
        self.assertEqual(r.Rights(self.c, known_at="2026-12-12T07:05Z", on=TODAY).column("user:alice", "claim", "claim.dx")["treatment"], "hide")
        # P7: a decoy proposed user-level mask must not shadow a proposed group-level hide
        r.propose(self.c, "cm-hide", rows(("col:cm-dx-hide", "rights.principal", "grp:care-managers"),
                                          ("col:cm-dx-hide", "rights.applies_to", "claim"),
                                          ("col:cm-dx-hide", "rights.attr", "claim.dx"),
                                          ("col:cm-dx-hide", "rights.treatment", "hide")), "2026-12-12T07:06Z", "user:pat")
        r.propose(self.c, "erin-decoy", rows(("col:erin-decoy", "rights.principal", "user:erin"),
                                             ("col:erin-decoy", "rights.applies_to", "claim"),
                                             ("col:erin-decoy", "rights.attr", "claim.dx"),
                                             ("col:erin-decoy", "rights.treatment", "mask")), "2026-12-12T07:07Z", "user:erin")
        self.assertEqual(r.Rights(self.c, known_at="2026-12-12T07:08Z", on=TODAY).column("user:erin", "claim", "claim.dx")["treatment"], "hide")
        # Fail-closed tightening via proposed member_of into a stricter group still applies immediately
        self.assertEqual(r.Rights(self.c, known_at="2026-12-12T07:08Z", on=TODAY).column("user:erin", "claim", "claim.member")["treatment"], "show")
        r.propose(self.c, "erin-aud", rows(("edge:erin-aud", "from", "user:erin"), ("edge:erin-aud", "kind", "member_of"),
                                           ("edge:erin-aud", "to", "grp:auditors")), "2026-12-12T07:09Z", "user:pat")
        self.assertEqual(r.Rights(self.c, known_at="2026-12-12T07:10Z", on=TODAY).column("user:erin", "claim", "claim.member")["treatment"], "aggregate_only")

    def test_proposed_edits_never_weaken_approved_rows_or_settings(self):
        vip = claims(lambda d: d["claim.vip"] == "yes")
        # P8a & P8b & P8j: proposed edits to an approved deny rule (effect, arg, unless) must not leak VIP rows
        r.propose(self.c, "edit-vip-eff", rows(("rule:vip-deny", "rights.effect", "allow")), "2026-12-12T07:00Z", "user:alice")
        self.assertFalse(vip & visible(self.c, "user:alice", at="2026-12-12T07:01Z"))
        r.propose(self.c, "edit-vip-arg", rows(("rule:vip-deny", "rights.arg", "never"),
                                               ("rule:vip-deny", "rights.unless", "grp:analysts")), "2026-12-12T07:02Z", "user:alice")
        self.assertFalse(vip & visible(self.c, "user:alice", at="2026-12-12T07:03Z"))
        # P8c: proposed edit flipping an approved hide column to show must not unhide it
        r.propose(self.c, "edit-col", rows(("col:dx-default", "rights.treatment", "show")), "2026-12-12T07:04Z", "user:alice")
        self.assertEqual(r.Rights(self.c, known_at="2026-12-12T07:05Z", on=TODAY).column("user:alice", "claim", "claim.dx")["treatment"], "hide")
        # P8d: proposed edit flipping an approved deny grant to allow must not grant access
        r.propose(self.c, "edit-grant", rows(("grant:bob-pmpm", "rights.effect", "allow")), "2026-12-12T07:06Z", "user:bob")
        self.assertFalse(r.Rights(self.c, known_at="2026-12-12T07:07Z", on=TODAY).can("user:bob", "view", "project:claims/workbook:pmpm")["allowed"])
        # P8e: proposed edit redirecting an approved member_of away from a deny group must keep deny active
        r.propose(self.c, "edit-edge", rows(("edge:member-frank-contractors", "to", "grp:all-staff")), "2026-12-12T07:08Z", "user:frank")
        snap = r.Rights(self.c, known_at="2026-12-12T07:09Z", on=TODAY)
        self.assertFalse(snap.can("user:frank", "download_summary", "project:claims")["allowed"])
        self.assertEqual(snap.column("user:frank", "claim", "claim.dx")["treatment"], "hide")
        # P8f: proposed edit to setting:four_eyes must not disable four-eyes before approval
        r.propose(self.c, "edit-4eyes", rows(("setting:four_eyes", "rights.setting", "no")), "2026-12-12T07:10Z", "user:pat")
        r.propose(self.c, "pat-self", rows(("grant:pat-share", "rights.principal", "user:pat"),
                                           ("grant:pat-share", "rights.object", "project:claims"),
                                           ("grant:pat-share", "rights.capability", "share"),
                                           ("grant:pat-share", "rights.effect", "allow")), "2026-12-12T07:11Z", "user:pat")
        with self.assertRaises(k.Refusal) as e:
            r.approve(self.c, "grant:pat-share", "user:pat", "d-self", "2026-12-12T07:12Z")
        self.assertIn("four eyes", str(e.exception))
        # P8g: proposed edit to setting:untranslated_rule must not open a held table
        r.propose_and_approve(self.c, "held-r", rows(("rule:held-a", "rights.principal", "user:alice"),
                                                     ("rule:held-a", "rights.applies_to", "claim"),
                                                     ("rule:held-a", "rights.effect", "allow"),
                                                     ("rule:held-a", "rights.attr", "*"),
                                                     ("rule:held-a", "rights.op", "held"),
                                                     ("rule:held-a", "rights.arg", "PATHCONTAINS(x)")),
                              "2026-12-12T07:13Z", "user:pat", "user:sam", "2026-12-12T07:14Z")
        self.assertEqual(visible(self.c, "user:alice", at="2026-12-12T07:15Z"), set())
        r.propose(self.c, "edit-held", rows(("setting:untranslated_rule", "rights.setting", "ignore")), "2026-12-12T07:16Z", "user:alice")
        self.assertEqual(visible(self.c, "user:alice", at="2026-12-12T07:17Z"), set())
        # P8k & P8l: proposed edits to user login or agent kind must not hijack self rules or ai_read
        r.propose(self.c, "edit-id", rows(("user:alice", "rights.login", "erin@heronwood.example"),
                                          ("agent:savant", "rights.kind", "user")), "2026-12-12T07:18Z", "user:alice")
        snap2 = r.Rights(self.c, known_at="2026-12-12T07:19Z", on=TODAY)
        self.assertEqual(snap2.ents["user:alice"]["login"], "alice@heronwood.example")
        self.assertEqual(snap2.kind("agent:savant"), "agent")

    def test_random_fail_closed_monotonicity_under_proposals(self):
        """Property check: adding arbitrary proposed rows or proposed edits to approved entities never relaxes
        row visibility, column treatment, or capabilities, and the BI export twin still agrees under pending proposals."""
        rng = random.Random(20261222)
        users = ["user:u0", "user:u1", "user:u2", "user:u3"]
        groups = ["grp:g0", "grp:g1", "grp:g2"]
        objs = ["project:claims", "project:claims/workbook:pmpm"]
        caps = ["view", "share", "download_summary"]
        attrs = ["claim.dx", "claim.member", "claim.amount"]
        treats = ["show", "mask", "aggregate_only", "hide"]
        for world in range(25):
            c = k.connect()
            try:
                r.install(c, "2026-12-01T09:00Z", owner="user:will")
                r.load_data(c, "d", r.read_csv("demo-claims.csv"), "2026-12-01T09:05Z")
                base_spec = [("setting:four_eyes", "rights.setting", "yes"),
                             ("setting:deny_wins", "rights.setting", "yes"),
                             ("setting:default_effect", "rights.setting", "deny"),
                             ("setting:column_default", "rights.setting", rng.choice(["show", "hide"])),
                             ("setting:proposed_deny_counts", "rights.setting", "yes"),
                             ("setting:proposed_allow_counts", "rights.setting", "no")]
                for u in users:
                    base_spec += [(u, "rights.kind", "user"), (u, "rights.login", u[5:] + "@x.example")]
                for g in groups:
                    base_spec.append((g, "rights.kind", "group"))
                for i, u in enumerate(users):
                    if rng.random() < 0.7:
                        base_spec += [("edge:m%d" % i, "from", u), ("edge:m%d" % i, "kind", "member_of"),
                                      ("edge:m%d" % i, "to", rng.choice(groups))]
                for i in range(4):
                    rid = "rule:r%d" % i
                    base_spec += [(rid, "rights.principal", rng.choice(users + groups + ["*"])),
                                  (rid, "rights.applies_to", "claim"),
                                  (rid, "rights.effect", "deny" if i >= 2 else "allow"),
                                  (rid, "rights.attr", "claim.region" if i % 2 == 0 else "claim.vip"),
                                  (rid, "rights.op", "eq"),
                                  (rid, "rights.arg", rng.choice(["East", "West"]) if i % 2 == 0 else "yes")]
                for i in range(4):
                    cid = "col:c%d" % i
                    base_spec += [(cid, "rights.principal", rng.choice(users + groups + ["*"])),
                                  (cid, "rights.applies_to", "claim"),
                                  (cid, "rights.attr", rng.choice(attrs + ["*"])),
                                  (cid, "rights.treatment", rng.choice(treats))]
                for i in range(4):
                    gid = "grant:g%d" % i
                    base_spec += [(gid, "rights.principal", rng.choice(users + groups + ["*"])),
                                  (gid, "rights.object", rng.choice(objs)),
                                  (gid, "rights.capability", rng.choice(caps)),
                                  (gid, "rights.effect", rng.choice(["allow", "deny"]))]
                r.propose_and_approve(c, "base%d" % world, rows(*base_spec), "2026-12-01T09:10Z",
                                      "user:pat", "user:sam", "2026-12-01T09:20Z")
                before = r.Rights(c, known_at="2026-12-01T09:25Z")
                b_vis = {u: {e for e, d in before.visible(u, "claim").items() if d["visible"]} for u in users}
                b_col = {(u, a): r.RESTRICT[before.column(u, "claim", a)["treatment"]] for u in users for a in attrs}
                b_can = {(u, cap, o): before.can(u, cap, o)["allowed"] for u in users for cap in caps for o in objs}
                # Propose random new edges, rules, cols, grants, and hostile edits to approved entities
                prop_spec = [
                    ("edge:pm0", "from", rng.choice(users)), ("edge:pm0", "kind", "member_of"), ("edge:pm0", "to", rng.choice(groups)),
                    ("edge:pm1", "from", rng.choice(groups)), ("edge:pm1", "kind", "member_of"), ("edge:pm1", "to", rng.choice(groups)),
                    ("rule:p0", "rights.principal", rng.choice(users + groups + ["*"])), ("rule:p0", "rights.applies_to", "claim"),
                    ("rule:p0", "rights.effect", rng.choice(["allow", "deny"])), ("rule:p0", "rights.attr", "claim.region"),
                    ("rule:p0", "rights.op", "eq"), ("rule:p0", "rights.arg", rng.choice(["East", "West"])),
                    ("col:p0", "rights.principal", rng.choice(users + groups + ["*"])), ("col:p0", "rights.applies_to", "claim"),
                    ("col:p0", "rights.attr", rng.choice(attrs + ["*"])), ("col:p0", "rights.treatment", rng.choice(treats)),
                    ("grant:p0", "rights.principal", rng.choice(users + groups + ["*"])), ("grant:p0", "rights.object", rng.choice(objs)),
                    ("grant:p0", "rights.capability", rng.choice(caps)), ("grant:p0", "rights.effect", rng.choice(["allow", "deny"])),
                    ("rule:r2", "rights.effect", "allow"),
                    ("col:c0", "rights.treatment", "show"),
                    ("grant:g0", "rights.effect", "allow"),
                    ("setting:deny_wins", "rights.setting", "no"),
                ]
                r.propose(c, "prop%d" % world, rows(*prop_spec), "2026-12-01T09:30Z", "user:u0")
                after = r.Rights(c, known_at="2026-12-01T09:35Z")
                table, _ = r.native_entitlements(after, "claim")
                for u in users:
                    vis_now = {e for e, d in after.visible(u, "claim").items() if d["visible"]}
                    self.assertTrue(vis_now <= b_vis[u], (world, u, vis_now - b_vis[u]))
                    got = {e for e, row in after.data["claim"].items() if r.simulate_native(table, u[5:] + "@x.example", row)}
                    self.assertEqual(got, vis_now, (world, u))
                    for a in attrs:
                        self.assertGreaterEqual(r.RESTRICT[after.column(u, "claim", a)["treatment"]], b_col[(u, a)], (world, u, a))
                    for cap in caps:
                        for o in objs:
                            if not b_can[(u, cap, o)]:
                                self.assertFalse(after.can(u, cap, o)["allowed"], (world, u, cap, o))
            finally:
                c.close()

    def test_four_eyes(self):
        r.propose(self.c, "self-grant", rows(("grant:pat-share", "rights.principal", "user:pat"), ("grant:pat-share", "rights.object", "project:claims"),
                                              ("grant:pat-share", "rights.capability", "share"), ("grant:pat-share", "rights.effect", "allow")),
                  "2026-12-12T07:00Z", "user:pat")
        with self.assertRaises(k.Refusal) as e:
            r.approve(self.c, "grant:pat-share", "user:pat", "d1", "2026-12-12T07:01Z")
        self.assertIn("four eyes", str(e.exception))
        with self.assertRaises(k.Refusal) as e:
            r.approve(self.c, "grant:pat-share", "user:alice", "d2", "2026-12-12T07:01Z")
        self.assertIn("set_rights", str(e.exception))
        r.approve(self.c, "grant:pat-share", "user:sam", "d3", "2026-12-12T07:02Z")
        self.assertTrue(r.Rights(self.c).can("user:pat", "share", "project:claims")["allowed"])

    def test_time_travel_who_could_see_before_approval(self):
        e = sorted(claims(lambda d: d["claim.region"] == "East" and d["claim.vip"] == "no"))[0]
        before = r.Rights(self.c, known_at="2026-12-01T09:15Z", on=TODAY).who_can_see("claim", e)
        after = r.Rights(self.c, known_at=NOW, on=TODAY).who_can_see("claim", e)
        self.assertEqual(before, {})                   # proposed, not yet approved: nobody
        self.assertIn("user:alice", after)
        self.assertIn("rule:analysts-region", after["user:alice"]["allowed_by"])

    def test_every_read_writes_a_receipt(self):
        out = r.read(self.c, "user:alice", "claim", "project:claims", NOW, TODAY)
        steps = k.receipts(self.c, out["receipt"])
        self.assertGreaterEqual(len(steps), 3)
        self.assertTrue(any("claim.dx=hide" in (s[-1] or "") for s in steps))

    # ---------------------------------------------------------------- columns
    def test_column_precedence(self):
        snap = r.Rights(self.c)
        self.assertEqual(snap.column("user:alice", "claim", "claim.dx")["treatment"], "hide")
        self.assertEqual(snap.column("user:erin", "claim", "claim.dx")["treatment"], "show")
        self.assertEqual(snap.column("user:frank", "claim", "claim.dx")["treatment"], "hide")   # two groups: deny wins
        self.assertEqual(snap.column("user:alice", "claim", "claim.member")["treatment"], "mask")
        self.assertEqual(snap.column("agent:savant", "claim", "claim.member")["treatment"], "hide")
        rowsa = r.read(self.c, "user:alice", "claim", "project:claims", NOW, TODAY)["rows"]
        self.assertTrue(all(x["claim.member"].startswith("•••") and "claim.dx" not in x for x in rowsa))

    def test_small_cells_and_complementary_suppression(self):
        # claim.dx is hidden for everyone but care (C86 RT-01: a group's "*" rule no longer relaxes it), so the small
        # cells here come from grouping by claim.amount, which auditors may only aggregate: their names are withheld too
        self.assertIn("refused", r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.dx", "project:claims", NOW, TODAY))
        out = r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.amount", "project:claims", NOW, TODAY)
        self.assertEqual(out["min_cell"], 3)
        counts = {}
        snap = r.Rights(self.c, on=TODAY)
        for e in visible(self.c, "user:dana"):
            g = snap.data["claim"][e].get("claim.amount")
            counts[g] = counts.get(g, 0) + 1
        small = {g for g, n in counts.items() if n < 3}
        self.assertTrue(small)
        self.assertGreaterEqual(len(out["suppressed"]), len(small))
        self.assertFalse(small & set(out["cells"]))
        self.assertNotEqual(len(out["suppressed"]), 1)
        for g in out["suppressed"]:
            self.assertIsNone(out["cells"][g])
        self.assertIn("refused", r.aggregate(self.c, "user:alice", "claim", "claim.amount", "claim.dx", "project:claims", NOW, TODAY))
        self.assertIsNotNone(r.read(self.c, "user:dana", "claim", "project:claims", NOW, TODAY)["refused"])
        self.assertIn("masked", r.aggregate(self.c, "user:alice", "claim", "claim.amount", "claim.member", "project:claims", NOW, TODAY)["refused"])

    def test_one_small_cell_takes_a_neighbour_with_it(self):
        r.propose_and_approve(self.c, "min7", rows(("setting:min_cell", "rights.setting", "7")), "2026-12-12T07:00Z",
                              "user:pat", "user:sam", "2026-12-12T07:01Z")
        out = r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.region", "project:claims", "2026-12-12T07:02Z", TODAY)
        self.assertEqual(out["min_cell"], 7)
        self.assertEqual(len(out["suppressed"]), 2)   # North (6 < 7) alone would be back-solvable from the total

    def test_a_pending_setting_edit_keeps_the_approved_value(self):
        # four_eyes now fails closed on its own, so P8f no longer shows a dropped approved setting: min_cell does
        r.propose_and_approve(self.c, "min7", rows(("setting:min_cell", "rights.setting", "7")), "2026-12-12T07:00Z",
                              "user:pat", "user:sam", "2026-12-12T07:01Z")
        r.propose(self.c, "min3", rows(("setting:min_cell", "rights.setting", "3")), "2026-12-12T07:02Z", "user:pat")
        out = r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.region", "project:claims", "2026-12-12T07:03Z", TODAY)
        self.assertEqual(out["min_cell"], 7)

    def test_min_cell_zero_or_junk_falls_back_closed(self):
        # C86-R6 (antigravity 12-31): "0" turned suppression off and "oops" raised ValueError; "1" suppresses nothing
        # either, since no group has fewer than one row (R6-B1, antigravity's f98dd882 review)
        for i, bad in enumerate(["0", "-5", "oops", "1.5", "1"]):
            at = "2026-12-12T07:%02dZ" % (10 + 3 * i)
            r.propose_and_approve(self.c, "bad%d" % i, rows(("setting:min_cell", "rights.setting", bad)), at,
                                  "user:pat", "user:sam", at)
            out = r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.region", "project:claims", at, TODAY)
            self.assertEqual(out["min_cell"], r.MIN_CELL_DEFAULT, bad)
            self.assertTrue(out["suppressed"], bad)

    def test_an_ended_account_still_marks_its_principal_inactive(self):
        # C86-R2 (antigravity 12-31): a dated account that had ended dropped out, and its principal read everything
        self.assertTrue(r.read(self.c, "user:alice", "claim", "project:claims", NOW, TODAY, record=False)["rows"])
        span = ("2026-12-01", "2026-12-10")
        r.load_data(self.c, "acct-terms", rows(*[("term:" + a, f, v) for a in ("acct.principal", "acct.status")
                                                 for f, v in (("meaning", a), ("type", "text"), ("owner", "test"))]),
                    "2026-12-12T06:59Z")
        r._stage_admit(self.c, "acct", rows(("acct:alice-t", "acct.principal", "user:alice", *span),
                                            ("acct:alice-t", "acct.status", "active", *span)),
                       "2026-12-12T07:00Z", "user:sam", r.STRICT)
        k.approve(self.c, "acct:alice-t", "user:carol", "acct-t", "2026-12-12T07:01Z")
        self.assertNotIn("user:alice", r.Rights(self.c, known_at="2026-12-12T07:02Z", on="2026-12-08").inactive)
        self.assertIn("user:alice", r.Rights(self.c, known_at="2026-12-12T07:02Z", on=TODAY).inactive)
        out = r.read(self.c, "user:alice", "claim", "project:claims", "2026-12-12T07:02Z", TODAY, record=False)
        self.assertEqual(out["rows"], [])
        self.assertTrue(out["refused"])

    def test_fresh_install_has_four_eyes_on(self):
        # C86-R1 (antigravity 12-31): bootstrap has no setting:four_eyes row, and == "yes" read that as off
        c = k.connect()
        r.install(c, "2026-12-01T09:00Z", owner="user:will")
        self.assertEqual(r.Rights(c, known_at="2026-12-01T09:01Z").setting("four_eyes"), "yes")
        r.propose(c, "self-grant", rows(("grant:will-x", "rights.principal", "user:will"),
                                        ("grant:will-x", "rights.object", "project:claims"),
                                        ("grant:will-x", "rights.capability", "view"),
                                        ("grant:will-x", "rights.effect", "allow")), "2026-12-01T09:05Z", "user:will")
        with self.assertRaises(k.Refusal) as e:
            r.approve(c, "grant:will-x", "user:will", "self", "2026-12-01T09:10Z")
        self.assertIn("four eyes", str(e.exception))

    # ---------------------------------------------------------------- C93 fresh cases (antigravity on derpy, 12-27)
    def _fresh(self, data=None, extra=()):
        """A fresh install (bootstrap only: no setting:untranslated_rule row) with one user, user:u0, who may view."""
        c = k.connect()
        r.install(c, "2026-12-01T09:00Z", owner="user:will")
        r.load_data(c, "d", data if data is not None else r.read_csv("demo-claims.csv"), "2026-12-01T09:05Z")
        spec = [("user:u0", "rights.kind", "user"), ("user:u0", "rights.login", "u0@x.example"),
                ("grant:u0-view", "rights.principal", "user:u0"), ("grant:u0-view", "rights.object", "project:claims"),
                ("grant:u0-view", "rights.capability", "view"), ("grant:u0-view", "rights.effect", "allow")] + list(extra)
        r.propose_and_approve(c, "u0", rows(*spec), "2026-12-01T09:10Z", "user:will", "user:sam", "2026-12-01T09:20Z")
        return c

    def test_fresh_install_held_allow_stays_closed(self):
        # K10: bootstrap has no untranslated_rule row; None != "deny_all" let a held ALLOW show every row, VIPs too
        c = self._fresh(extra=[("rule:h", "rights.principal", "user:u0"), ("rule:h", "rights.applies_to", "claim"),
                               ("rule:h", "rights.effect", "allow"), ("rule:h", "rights.attr", "*"),
                               ("rule:h", "rights.op", "held"), ("rule:h", "rights.arg", "PATHCONTAINS(x)")])
        snap = r.Rights(c, known_at="2026-12-01T09:25Z")
        self.assertIsNone(snap.settings.get("untranslated_rule"))
        self.assertEqual(snap.setting("untranslated_rule"), "deny_all")
        self.assertEqual({e for e, d in snap.visible("user:u0", "claim").items() if d["visible"]}, set())
        table, closed = r.native_entitlements(snap, "claim")
        self.assertIn("u0@x.example", closed)
        self.assertFalse(any(r.simulate_native(table, "u0@x.example", row) for row in snap.data["claim"].values()))

    def test_incomplete_deny_rule_fails_closed(self):
        # K10: an approved DENY with op=eq and no arg compared val == None and silently let every row through
        before = visible(self.c, "user:alice")
        self.assertTrue(before)
        r.propose_and_approve(self.c, "no-arg", rows(("rule:alice-no-vip", "rights.principal", "user:alice"),
                                                     ("rule:alice-no-vip", "rights.applies_to", "claim"),
                                                     ("rule:alice-no-vip", "rights.effect", "deny"),
                                                     ("rule:alice-no-vip", "rights.attr", "claim.vip"),
                                                     ("rule:alice-no-vip", "rights.op", "eq")),
                              "2026-12-12T07:00Z", "user:pat", "user:sam", "2026-12-12T07:05Z")
        snap = r.Rights(self.c, known_at="2026-12-12T08:00Z", on=TODAY)
        self.assertEqual({e for e, d in snap.visible("user:alice", "claim").items() if d["visible"]}, set())
        self.assertTrue(any(x.startswith("denied by rule:alice-no-vip")
                            for x in snap.explain("user:alice", "claim", sorted(before)[0])["lines"]))
        table, closed = r.native_entitlements(snap, "claim")
        self.assertIn("alice@heronwood.example", closed)
        for ent, row in snap.data["claim"].items():   # the export twin agrees: closed there too
            self.assertFalse(r.simulate_native(table, "alice@heronwood.example", row), ent)
        # a complete rule of the same shape still only takes the rows it names
        r.propose_and_approve(self.c, "with-arg", rows(("rule:alice-no-vip", "rights.arg", "yes")),
                              "2026-12-12T09:00Z", "user:pat", "user:sam", "2026-12-12T09:05Z")
        self.assertEqual(visible(self.c, "user:alice", at="2026-12-12T10:00Z"), before)

    def _agg_world(self, east_amounts, extra_cells=()):
        data = []
        for i, amt in enumerate(east_amounts):
            data += rows(("claim:e%d" % i, "claim.region", "East"))
            data += rows(*[("claim:e%d" % i, "claim.amount", a) for a in (amt if isinstance(amt, tuple) else (amt,))
                           if a is not None])
        for region, n in extra_cells:
            for i in range(n):
                data += rows(("claim:%s%d" % (region, i), "claim.region", region), ("claim:%s%d" % (region, i), "claim.amount", "10"))
        return self._fresh(data, extra=[("rule:u0-all", "rights.principal", "user:u0"), ("rule:u0-all", "rights.applies_to", "claim"),
                                        ("rule:u0-all", "rights.effect", "allow"), ("rule:u0-all", "rights.attr", "*"),
                                        ("rule:u0-all", "rights.op", "all"),
                                        ("col:u0-show", "rights.principal", "user:u0"), ("col:u0-show", "rights.applies_to", "claim"),
                                        ("col:u0-show", "rights.attr", "*"), ("col:u0-show", "rights.treatment", "show"),
                                        ("setting:min_cell", "rights.setting", "3")])

    def test_aggregate_total_never_gives_back_a_suppressed_cell(self):
        # K10: one cell under min_cell was suppressed, yet total carried its exact row count and sum
        c = self._agg_world(["9876.54"])
        out = r.aggregate(c, "user:u0", "claim", "claim.amount", "claim.region", "project:claims", "2026-12-01T09:30Z")
        self.assertEqual(out["suppressed"], ["East"])
        self.assertIsNone(out["cells"]["East"])
        self.assertIsNone(out["total"])
        # two small cells suppressed together still add up to fewer than min_cell rows: the total goes too
        c = self._agg_world(["5"], extra_cells=[("North", 1), ("West", 4)])
        out = r.aggregate(c, "user:u0", "claim", "claim.amount", "claim.region", "project:claims", "2026-12-01T09:30Z")
        self.assertEqual(out["suppressed"], ["East", "North"])
        self.assertIsNone(out["total"])
        # once the suppressed cells together reach min_cell, the total is safe to show (complementary suppression)
        c = self._agg_world(["5", "5"], extra_cells=[("North", 1), ("West", 4)])
        out = r.aggregate(c, "user:u0", "claim", "claim.amount", "claim.region", "project:claims", "2026-12-01T09:30Z")
        self.assertEqual(out["suppressed"], ["East", "North"])
        self.assertEqual(out["total"], {"rows": 7, "sum": 60.0})

    def test_aggregate_never_reads_a_missing_or_held_amount_as_zero(self):
        # K04: a missing amount and a HOLD-CONFLICT amount (never believed) were each summed as 0.0, with no sign
        c = self._agg_world(["100", None, ("50", "75")], extra_cells=[("West", 3)])
        snap = r.Rights(c, known_at="2026-12-01T09:30Z")
        self.assertNotIn("claim.amount", snap.data["claim"]["claim:e1"])
        self.assertNotIn("claim.amount", snap.data["claim"]["claim:e2"])
        out = r.aggregate(c, "user:u0", "claim", "claim.amount", "claim.region", "project:claims", "2026-12-01T09:30Z")
        self.assertEqual(out["cells"]["East"], {"rows": 3, "sum": None, "unread": 2})
        self.assertEqual(out["cells"]["West"], {"rows": 3, "sum": 30.0})
        self.assertEqual(out["total"], {"rows": 6, "sum": None, "unread": 2})
        steps = c.execute("SELECT * FROM receipts WHERE run_id=?", (out["receipt"],)).fetchall()
        self.assertTrue(any("2 rows with no readable claim.amount" in str(s) for s in steps))

    # ---------------------------------------------------------------- capabilities
    def test_capabilities_deny_wins_and_content_overrides(self):
        s = r.Rights(self.c)
        self.assertTrue(s.can("user:bob", "view", "project:claims")["allowed"])
        self.assertFalse(s.can("user:bob", "view", "project:claims/workbook:pmpm")["allowed"])
        self.assertTrue(s.can("user:alice", "view", "project:claims/workbook:pmpm")["allowed"])
        self.assertFalse(s.can("user:frank", "download_summary", "project:claims")["allowed"])   # contractors deny wins
        self.assertTrue(s.can("user:erin", "download_summary", "project:claims")["allowed"])
        self.assertFalse(s.can("user:alice", "share", "project:claims")["allowed"])               # nothing said: denied
        self.assertTrue(s.can("user:carol", "share", "project:claims")["allowed"])
        self.assertTrue(s.can("agent:savant", "ai_read", "project:claims")["allowed"])
        self.assertFalse(s.can("agent:savant", "export_to_tool", "project:claims")["allowed"])
        caps = {x["capability"] for x in r.read_csv("capabilities.csv")}
        self.assertTrue({g["capability"] for g in s.grants.values()} <= caps)

    # ---------------------------------------------------------------- testing tools
    def test_view_as_uses_each_real_identity(self):
        d = r.view_as(self.c, "user:pat", "user:alice", "user:frank", "claim", NOW, TODAY)
        self.assertEqual(set(d["only_user:frank"]), visible(self.c, "user:frank") - visible(self.c, "user:alice"))
        self.assertEqual(set(d["only_user:alice"]), visible(self.c, "user:alice") - visible(self.c, "user:frank"))
        self.assertTrue(d["only_user:alice"] and d["only_user:frank"])

    def test_explain_and_who_can_see(self):
        vip = sorted(claims(lambda d: d["claim.vip"] == "yes"))[0]
        ex = r.Rights(self.c).explain("user:carol", "claim", vip)
        self.assertFalse(ex["visible"])
        self.assertTrue(any(x.startswith("denied by rule:vip-deny") for x in ex["lines"]))
        self.assertTrue(any(x.startswith("allowed by rule:managers-under") for x in ex["lines"]))
        plain = sorted(claims(lambda d: d["claim.vip"] == "no"))[0]
        ex2 = r.Rights(self.c).explain("user:sam", "claim", plain)
        self.assertEqual(ex2["lines"], ["no rule allows it, and the default is deny"])

    def test_explain_preserves_approved_and_proposed_reasons(self):
        p, e = "user:alice", "claim:c01"
        self.assertIn(e, visible(self.c, p))
        r.propose(self.c, "audit", rows(("rule:analysts-region", "rights.effect", "deny"),
                                        ("rule:analysts-region", "rights.why", "Temporary review hold")),
                  "2026-12-12T05:00Z", "user:sam")
        s = r.Rights(self.c, on=TODAY)
        dec = s.row_decision(p, "claim", e, s.data["claim"][e])
        self.assertEqual(dec, {"visible": False, "allowed_by": ["rule:analysts-region"], "denied_by": ["rule:analysts-region"]})
        ex = s.explain(p, "claim", e)
        self.assertFalse(ex["visible"])
        self.assertIn("allowed by rule:analysts-region: Analysts see the regions they are entitled to", ex["lines"])
        self.assertIn("denied by rule:analysts-region (proposed): Temporary review hold", ex["lines"])
        self.assertFalse(r.simulate_native(r.native_entitlements(s, "claim")[0], s.ents[p]["login"], s.data["claim"][e]))
        r.approve(self.c, "rule:analysts-region", "user:pat", "audit-ok", "2026-12-12T07:00Z")
        ex_after = r.Rights(self.c, on=TODAY).explain(p, "claim", e)
        self.assertFalse(ex_after["visible"])
        self.assertEqual(ex_after["lines"], ["denied by rule:analysts-region: Temporary review hold"])
        self.assertEqual(r.Rights(self.c, known_at=NOW, on=TODAY).explain(p, "claim", e), ex)
        # Brand-new proposed deny rule and proposed reason edit on an approved deny rule both label proposed text
        r.propose(self.c, "hold-new", rows(("rule:tmp-hold", "rights.principal", "grp:managers"),
                                           ("rule:tmp-hold", "rights.applies_to", "claim"),
                                           ("rule:tmp-hold", "rights.effect", "deny"),
                                           ("rule:tmp-hold", "rights.attr", "claim.vip"),
                                           ("rule:tmp-hold", "rights.op", "eq"),
                                           ("rule:tmp-hold", "rights.arg", "yes"),
                                           ("rule:tmp-hold", "rights.why", "Audit freeze"),
                                           ("rule:vip-deny", "rights.why", "Expanded VIP hold")),
                  "2026-12-12T08:00Z", "user:sam")
        vip = sorted(claims(lambda d: d["claim.vip"] == "yes"))[0]
        s2 = r.Rights(self.c, on=TODAY)
        dec2 = s2.row_decision("user:carol", "claim", vip, s2.data["claim"][vip])
        self.assertEqual(dec2["denied_by"], ["rule:tmp-hold", "rule:vip-deny"])
        ex2 = s2.explain("user:carol", "claim", vip)
        self.assertIn("denied by rule:tmp-hold (proposed): Audit freeze", ex2["lines"])
        self.assertTrue(any(line.startswith("denied by rule:vip-deny: ") for line in ex2["lines"]))
        self.assertIn("denied by rule:vip-deny (proposed): Expanded VIP hold", ex2["lines"])

    # ---------------------------------------------------------------- out and back
    def test_powerbi_export_matches_ours_for_everyone(self):
        snap = r.Rights(self.c, on=TODAY)
        table, closed = r.native_entitlements(snap, "claim")
        self.assertEqual(closed, [])
        for p in snap.principals():
            login = snap.ents[p].get("login")
            want = {e for e, d in snap.visible(p, "claim").items() if d["visible"]}
            got = {e for e, row in snap.data["claim"].items() if r.simulate_native(table, login, row)}
            self.assertEqual(got, want, p)
        with tempfile.TemporaryDirectory() as out:
            rec = r.write_powerbi(self.c, "claim", "Claims", out, NOW)
            roles = sorted(os.listdir(os.path.join(out, "roles")))
            self.assertEqual(len(roles), len(rec["roles"]))
            text = open(os.path.join(out, "roles", roles[0]), encoding="utf-8").read()
            self.assertIn("USERPRINCIPALNAME()", text)
            self.assertIn("tablePermission Claims =", text)
            logins = [m for v in rec["roles"].values() for m in v["members"]]
            self.assertEqual(len(logins), len(set(logins)))      # each person in exactly one role (no RLS/OLS mixing)

    def test_mask_and_aggregate_only_go_out_stricter(self):
        # one aggregate-only column beside columns alice reads: it goes over hidden. Someone who may only aggregate
        # every column (dana) gets no role at all, and the receipt says so (C86-R3)
        r.propose_and_approve(self.c, "alice-agg", [{"entity": "col:alice-amount", "attr": "rights." + a, "value": v} for a, v in
                                                    (("principal", "user:alice"), ("applies_to", "claim"),
                                                     ("attr", "claim.amount"), ("treatment", "aggregate_only"))],
                              NOW, "user:pat", "user:sam", NOW)
        with tempfile.TemporaryDirectory() as out:
            rec = r.write_powerbi(self.c, "claim", "Claims", out, NOW)
            self.assertTrue(any(s["ours"] == "mask" and s["power_bi"] == "hidden (OLS)" for s in rec["stricter"]))
            self.assertTrue(any(s["ours"] == "aggregate_only" and s["column"] == "claim.amount" for s in rec["stricter"]))
            self.assertEqual([x["login"] for x in rec["not_exported"]], ["dana@heronwood.example"])
            alice_role = next(n for n, v in rec["roles"].items() if "alice@heronwood.example" in v["members"])
            text = open(os.path.join(out, "roles", alice_role + ".tmdl"), encoding="utf-8").read()
            self.assertIn("\n\t\tcolumnPermission member\n\t\t\tmetadataPermission: none", text)
            self.assertIn("\n\t\tcolumnPermission dx\n\t\t\tmetadataPermission: none", text)

    def test_tableau_export_matches_ours_exactly(self):
        snap = r.Rights(self.c, on=TODAY)
        with tempfile.TemporaryDirectory() as out:
            rec = r.write_tableau(self.c, "claim", "claim.id", out, NOW)
            with open(os.path.join(out, "Entitlements (exact).csv"), encoding="utf-8") as f:
                pairs = {(x["Login"], x["Key"]) for x in csv.DictReader(f)}
            left_out = {x["login"] for x in rec["not_exported"]}
            self.assertEqual(left_out, {"dana@heronwood.example"})   # aggregate only: no row keys (C86-R3)
            for p in snap.principals():
                login = snap.ents[p]["login"]
                want = set() if login in left_out else {e for e, d in snap.visible(p, "claim").items() if d["visible"]}
                self.assertEqual({key for lg, key in pairs if lg == login}, want, p)
            self.assertEqual(rec["columns"]["alice@heronwood.example"], {"claim.dx": "hide", "claim.member": "mask"})
            self.assertEqual(rec["filter"], "USERNAME() = [Login]")

    def test_a_shared_login_refuses_both_exports(self):
        # C86-R4 (antigravity 12-31): a second principal with alice's login (case and a space aside) raised her Tableau
        # pairs 8 -> 24 and put her in 2 Power BI roles, whose OLS unions hide into show. It got past r.approve here
        # (k.approve straight), so the export refuses on its own.
        at = "2026-12-12T07:00Z"
        r._stage_admit(self.c, "twin", rows(("user:mallory", "rights.kind", "user"),
                                            ("user:mallory", "rights.login", " Alice@Heronwood.example"),
                                            ("grant:mallory-view", "rights.principal", "user:mallory"),
                                            ("grant:mallory-view", "rights.object", "project:claims"),
                                            ("grant:mallory-view", "rights.capability", "view"),
                                            ("grant:mallory-view", "rights.effect", "allow")), at, "user:pat", r.STRICT)
        for ent in ("user:mallory", "grant:mallory-view"):
            k.approve(self.c, ent, "user:sam", "twin-" + ent, at)
        for write in (lambda out: r.write_tableau(self.c, "claim", "claim.id", out, at),
                      lambda out: r.write_powerbi(self.c, "claim", "Claims", out, at)):
            with tempfile.TemporaryDirectory() as out:
                with self.assertRaises(k.Refusal) as e:
                    write(out)
                self.assertIn("alice@heronwood.example", str(e.exception))
                self.assertIn("user:mallory", str(e.exception))
                self.assertEqual(os.listdir(out), [])   # nothing half-written
        # the old clash doesn't block a principal with a login of its own, nor the fix of the clash itself
        at2 = "2026-12-12T07:05Z"
        r.propose(self.c, "zed", rows(("user:zed", "rights.kind", "user"), ("user:zed", "rights.login", "zed@heronwood.example")),
                  at2, "user:pat")
        r.approve(self.c, "user:zed", "user:sam", "zed-ok", at2)
        r.propose(self.c, "fix", rows(("user:mallory", "rights.login", "mallory@heronwood.example")), at2, "user:pat")
        r.approve(self.c, "user:mallory", "user:sam", "fix-ok", at2)
        with tempfile.TemporaryDirectory() as out:
            rec = r.write_tableau(self.c, "claim", "claim.id", out, at2)
            self.assertTrue(rec["pairs"])

    def test_approve_refuses_a_login_another_principal_has(self):
        # C86-R4: the collision is stopped where it would come in; a login of its own approves as before
        at = "2026-12-12T07:00Z"
        r.propose(self.c, "twin", rows(("user:mallory", "rights.kind", "user"),
                                       ("user:mallory", "rights.login", "ALICE@heronwood.example")), at, "user:pat")
        with self.assertRaises(k.Refusal) as e:
            r.approve(self.c, "user:mallory", "user:sam", "twin-ok", at)
        self.assertIn("shared by user:alice, user:mallory", str(e.exception))
        r.propose(self.c, "own", rows(("user:mallory", "rights.login", "mallory@heronwood.example")), at, "user:pat")
        r.approve(self.c, "user:mallory", "user:sam", "own-ok", at)
        self.assertEqual(r.Rights(self.c, known_at=at).approved_ents["user:mallory"]["login"], "mallory@heronwood.example")

    def test_random_rule_sets_export_twin_agrees(self):
        """Fork twin: the flattened table + the tool-side filter (simulate_native) and the evaluator agree on random
        worlds, deny rules, nested groups and management trees included."""
        rng = random.Random(7)
        for world in range(12):
            c = r.k.connect()
            r.install(c, "2026-12-01T09:00Z", owner="user:will")
            r.load_data(c, "claims", r.read_csv("demo-claims.csv"), "2026-12-01T09:05Z")
            users = ["user:u%d" % i for i in range(5)]
            groups = ["grp:g%d" % i for i in range(3)]
            spec = []
            for u in users:
                spec += [(u, "rights.kind", "user"), (u, "rights.login", u[5:] + "@x.example")]
            for g in groups:
                spec.append((g, "rights.kind", "group"))
            for i, (a, b) in enumerate([(rng.choice(users + groups[:1]), rng.choice(groups[1:])) for _ in range(5)]):
                spec += [("edge:m%d" % i, "from", a), ("edge:m%d" % i, "kind", "member_of"), ("edge:m%d" % i, "to", b)]
            for i in range(3):
                a, b = rng.sample(users, 2)
                spec += [("edge:r%d" % i, "from", a), ("edge:r%d" % i, "kind", "reports_to"), ("edge:r%d" % i, "to", b)]
            regions = ["East", "West", "North"]
            for i in range(4):
                spec += [("ent:e%d" % i, "rights.principal", rng.choice(users + groups)), ("ent:e%d" % i, "rights.key", "claim.region"),
                         ("ent:e%d" % i, "rights.value", rng.choice(regions))]
            ops = [("entitled", "claim.region", "claim.region"), ("eq", "claim.payer", "Heronwood Health"),
                   ("under", "claim.care_manager", ""), ("self", "claim.care_manager", ""), ("all", "*", ""),
                   ("eq", "claim.vip", "yes"), ("eq", "claim.region", "North")]
            for i in range(5):
                op, attr, arg = rng.choice(ops)
                eff = "deny" if i >= 3 else "allow"
                rid = "rule:x%d" % i
                spec += [(rid, "rights.principal", rng.choice(users + groups + ["*"])), (rid, "rights.applies_to", "claim"),
                         (rid, "rights.effect", eff), (rid, "rights.attr", attr), (rid, "rights.op", op), (rid, "rights.arg", arg)]
            r.propose_and_approve(c, "w%d" % world, rows(*spec), "2026-12-01T09:10Z", "user:pat", "user:sam", "2026-12-01T09:20Z")
            snap = r.Rights(c)
            table, _ = r.native_entitlements(snap, "claim")
            for p in users:
                want = {e for e, d in snap.visible(p, "claim").items() if d["visible"]}
                got = {e for e, row in snap.data["claim"].items() if r.simulate_native(table, p[5:] + "@x.example", row)}
                self.assertEqual(got, want, (world, p))

    def test_import_powerbi_roles(self):
        tmdl = ("role 'East sales'\n\tmodelPermission: read\n\n\ttablePermission Claims = [Region] = \"East\"\n\n"
                "role Nurses\n\tmodelPermission: read\n\n\ttablePermission Claims = [care_manager] = USERPRINCIPALNAME()\n"
                "\t\tcolumnPermission dx\n\t\t\tmetadataPermission: none\n\n"
                "role 'Two regions'\n\tmodelPermission: read\n\n\ttablePermission Claims = [Region] IN {\"West\", \"North\"}\n\n"
                "role Tricky\n\tmodelPermission: read\n\n\ttablePermission Claims = PATHCONTAINS(Claims[Path], LOOKUPVALUE(Staff[Id], Staff[Upn], USERPRINCIPALNAME()))\n")
        attr_for = lambda t, col: "claim." + col.lower()  # noqa: E731
        new, rep = r.import_powerbi_roles(tmdl, "claim", attr_for)
        self.assertEqual(len(rep["held"]), 1)
        self.assertIn("PATHCONTAINS", rep["held"][0]["expr"])
        self.assertEqual(sorted(x["op"] for x in rep["translated"]), ["eq", "eq", "eq", "hide", "self"])
        # put Alice in the Tricky role and Bob in East sales; approve all; Tricky closes the table for Alice
        new = [dict(x, valid_from=None, valid_to=None) for x in new]
        new += rows(("edge:t-alice", "from", "user:alice"), ("edge:t-alice", "kind", "member_of"), ("edge:t-alice", "to", "grp:pbi-tricky"),
                    ("edge:e-bob", "from", "user:bob"), ("edge:e-bob", "kind", "member_of"), ("edge:e-bob", "to", "grp:pbi-east-sales"))
        r.propose_and_approve(self.c, "pbi", new, "2026-12-12T07:00Z", "user:pat", "user:sam", "2026-12-12T07:05Z")
        self.assertEqual(visible(self.c, "user:alice", at="2026-12-12T08:00Z"), set())
        self.assertEqual(visible(self.c, "user:bob", at="2026-12-12T08:00Z"),
                         claims(lambda d: d["claim.region"] in ("East", "West") and d["claim.vip"] == "no"))

    def test_kit_roles_match_what_rk1_asks_desktop_for(self):
        # the same names the TOM check expects, pinned without TOM so drift shows in every run (codex KIT1)
        with tempfile.TemporaryDirectory() as out:
            r.kit(out, conn=self.c)
            pbi = os.path.join(out, "power-bi")
            rec = json.load(open(os.path.join(pbi, "receipt-powerbi.json"), encoding="utf-8"))
            self.assertEqual(set(rec["roles"]), KIT_ROLES)
            self.assertEqual({f[:-len(".tmdl")] for f in os.listdir(os.path.join(pbi, "roles"))}, KIT_ROLES)
            self.assertNotIn("dana@heronwood.example", {m for x in rec["roles"].values() for m in x["members"]})
        rk1 = [x for x in r.read_csv("desktop-checks.csv") if x["id"] == "RK-1"][0]
        self.assertIn("four roles DERPYBase rights 1-4", rk1["expect"])

    @unittest.skipUnless(os.environ.get("DERPY_TOMCHECK"), "set DERPY_TOMCHECK to Microsoft's TOM check (tools/bi-check/tomcheck)")
    def test_tom_loads_the_roles(self):
        import json
        import subprocess
        exe = os.environ["DERPY_TOMCHECK"]
        with tempfile.TemporaryDirectory() as out:
            r.kit(out, conn=self.c)
            folder = os.path.join(out, "power-bi", "definition")
            run = lambda: subprocess.run((["dotnet", exe] if exe.endswith(".dll") else [exe]) + [folder, "--to-bim",  # noqa: E731
                                                                                                  os.path.join(out, "m.bim")],
                                         capture_output=True, text=True)
            p = run()
            self.assertEqual(json.loads(p.stdout)["errors"], [])
            bim = json.load(open(os.path.join(out, "m.bim"), encoding="utf-8"))
            roles = {x["name"]: x for x in bim["model"]["roles"]}
            # C86-R3: the aggregate-only reader (dana) gets no RLS role, so four (codex KIT1)
            self.assertEqual(set(roles), KIT_ROLES)
            for role in roles.values():
                tp = {t["name"]: t for t in role["tablePermissions"]}
                self.assertIn("USERPRINCIPALNAME", "".join(tp["Claims"]["filterExpression"]))
            path = os.path.join(folder, "roles", sorted(os.listdir(os.path.join(folder, "roles")))[0])
            open(path, "a", encoding="utf-8").write("\n\t\tcolumnPermission nosuchcolumn\n\t\t\tmetadataPermission: none\n")
            self.assertNotEqual(run().returncode, 0)      # the known-bad input: TOM refuses a dangling column

    # ---------------------------------------------------------------- the inventory
    def test_parity_rows_name_real_tests_and_sources(self):
        names = {n for n in dir(self) if n.startswith("test_")}
        for row in r.read_csv("parity.csv"):
            self.assertIn(row["status"], ("meets", "beyond", "open", "not_planned"), row["id"])
            if row["status"] in ("meets", "beyond"):
                self.assertIn(row["test"], names, row["id"])
                self.assertTrue(re.match(r"https://", row["source"]), row["id"])


if __name__ == "__main__":
    unittest.main()
