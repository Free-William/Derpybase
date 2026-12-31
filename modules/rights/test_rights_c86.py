# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""C86 round two (Antigravity, 12-29): the rights findings RT-01 to RT-05, each as the break it found."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rights as r  # noqa: E402

k = r.k
NOW, TODAY = "2026-12-12T06:00Z", "2026-12-12"
ATTR = lambda t, col: "claim." + col.lower()  # noqa: E731


class ColumnsAndAggregates(unittest.TestCase):   # RT-01
    def setUp(self):
        self.c = r.demo()

    def test_a_wildcard_group_rule_never_relaxes_a_named_global_rule(self):
        s = r.Rights(self.c, NOW, TODAY)
        self.assertEqual(s.column("user:dana", "claim", "claim.dx")["treatment"], "hide")
        # aggregate_only is stricter than mask (no rows at all); what leaked was grouping by it, refused below
        self.assertIn(s.column("user:dana", "claim", "claim.member")["treatment"], ("mask", "aggregate_only"))
        out = r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.member", "project:claims", NOW, on=TODAY,
                          record=False)
        self.assertFalse({"m%02d" % i for i in range(1, 20)} & (set(out.get("cells", {})) | set(out.get("suppressed", []))))

    def test_suppressed_cells_never_name_a_value_the_asker_cannot_read(self):
        s = r.Rights(self.c, NOW, TODAY)
        self.assertEqual(s.column("user:dana", "claim", "claim.amount")["treatment"], "aggregate_only")
        amounts = {d["claim.amount"] for d in s.data["claim"].values()}
        out = r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.amount", "project:claims", NOW, on=TODAY,
                          record=False)
        self.assertTrue(out["suppressed"])   # every exact amount is its own one-row cell
        self.assertFalse(amounts & (set(out["cells"]) | set(out["suppressed"])))

    def test_a_placeholder_never_overwrites_a_real_group(self):   # PR 122 review F3 (codex on beast)
        from unittest import mock

        class Labelled(r.Rights):   # Dana's 22 visible claims get payer labels, one of which looks like a placeholder
            def __init__(s, *a, **kw):
                super().__init__(*a, **kw)
                vis = sorted(e for e, d in s.visible("user:dana", "claim").items() if d["visible"])
                assert len(vis) == 22, len(vis)
                for e, lab in zip(vis, ["(suppressed 1)"] * 3 + ["A", "B"] + ["C"] * 17):
                    s.data["claim"][e]["claim.payer"] = lab

            def column(s, p, kind, a):
                return {"treatment": "aggregate_only"} if a == "claim.payer" else super().column(p, kind, a)

            def setting(s, name):
                return 3 if name == "min_cell" else super().setting(name)

        with mock.patch.object(r, "Rights", Labelled):
            snap = r.Rights(self.c, NOW, TODAY)
            out = r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.payer", "project:claims", NOW,
                              on=TODAY, record=False)
        want = {}
        for e, d in snap.data["claim"].items():
            if snap.visible("user:dana", "claim")[e]["visible"]:
                want.setdefault(d["claim.payer"], []).append(float(d["claim.amount"]))
        self.assertEqual(len(out["cells"]), 4)
        self.assertEqual(len(out["suppressed"]), 2)
        self.assertEqual([out["cells"][g] for g in out["suppressed"]], [None, None])
        for g in ("(suppressed 1)", "C"):
            self.assertEqual(out["cells"][g], {"rows": len(want[g]), "sum": round(sum(want[g]), 2)})
        self.assertNotIn("(suppressed 1)", out["suppressed"])

    def test_hidden_diagnoses_never_come_back_as_keys(self):
        out = r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.dx", "project:claims", NOW, on=TODAY,
                          record=False)
        self.assertIn("refused", out)


class ObjectPaths(unittest.TestCase):   # RT-02
    def test_non_canonical_paths_fail_closed(self):
        s = r.Rights(r.demo(), NOW, TODAY)
        self.assertFalse(s.can("user:bob", "view", "project:claims/workbook:pmpm")["allowed"])
        for obj in ("project:claims//workbook:pmpm", "project:claims/./workbook:pmpm", "project:claims/workbook:pmpm ",
                    "project:claims/workbook:pmpm\\sheet:1", "project:claims/../project:claims/workbook:pmpm",
                    " project:claims", "project:claims/"):
            self.assertFalse(s.can("user:bob", "view", obj)["allowed"], obj)


class PowerBiImport(unittest.TestCase):   # RT-03
    def imp(self, body):
        return r.import_powerbi_roles("role R\n\tmodelPermission: read\n" + body, "claim", ATTR)

    def test_second_line_of_a_filter_is_not_dropped(self):
        rows, rep = self.imp('\ttablePermission Claims = [Region] = "East"\n\t\t&& [VIP] <> "yes"\n')
        self.assertEqual(rep["translated"], [])
        self.assertEqual(len(rep["held"]), 1)
        self.assertIn('[VIP] <> "yes"', rep["held"][0]["expr"])

    def test_compound_in_is_held(self):
        rows, rep = self.imp('\ttablePermission Claims = [Region] IN {"East", "West"} && [VIP] IN {"no"}\n')
        self.assertEqual(rep["translated"], [])
        self.assertEqual(len(rep["held"]), 1)

    def test_plain_in_still_translates(self):
        rows, rep = self.imp('\ttablePermission Claims = [Region] IN {"East", "West"}\n')
        self.assertEqual(sorted(t["expr"] for t in rep["translated"])[0], '[Region] IN {"East", "West"}')
        self.assertEqual(sorted(x["value"] for x in rows if x["attr"] == "rights.arg"), ["East", "West"])

    def test_quoted_in_values_keep_their_commas_and_quotes(self):   # PR 122 review F2 (codex on beast)
        rows, rep = self.imp('\ttablePermission Claims = [Region] IN {"North, East", "West", "Say ""hi""", 7}\n')
        self.assertEqual((len(rep["translated"]), rep["held"]), (4, []))
        self.assertEqual([x["value"] for x in rows if x["attr"] == "rights.arg"], ["North, East", "West", 'Say "hi"', "7"])

    def test_an_in_list_that_is_not_plain_literals_is_held_whole(self):
        for body in ('{"East", [Other]}', '{"East",}', '{"East" "West"}', '{"East", "We"st"}', '{ }'):
            with self.subTest(body=body):
                rows, rep = self.imp('\ttablePermission Claims = [Region] IN %s\n' % body)
                self.assertEqual(rep["translated"], [])
                self.assertEqual(len(rep["held"]), 1)
                self.assertEqual([x["value"] for x in rows if x["attr"] == "rights.op"], ["held"])

    def test_column_hide_with_other_properties_between(self):
        rows, rep = self.imp('\ttablePermission Claims = [Region] = "East"\n\n\t\tcolumnPermission dx\n'
                             '\t\t\tlineageTag: 1d2c\n\t\t\tmetadataPermission: none\n')
        self.assertIn({"role": "R", "column": "dx", "op": "hide"}, rep["translated"])

    def test_table_level_none_is_held(self):
        rows, rep = self.imp('\ttablePermission SecretNotes\n\t\tmetadataPermission: none\n')
        self.assertEqual([h["table"] for h in rep["held"]], ["SecretNotes"])


class PowerBiExport(unittest.TestCase):   # RT-04
    def test_names_cannot_inject_dax(self):
        c = r.demo()
        with self.assertRaises(k.Refusal):
            r.write_powerbi(c, "claim", "Claims", tempfile.mkdtemp(), NOW, on=TODAY,
                            columns={"claim.region": "region] || TRUE() || Claims[region"})
        with self.assertRaises(k.Refusal):
            r.write_powerbi(c, "claim", "Claims[x] || TRUE() || Claims", tempfile.mkdtemp(), NOW, on=TODAY)

    def test_settings_the_filter_cannot_express_refuse_the_export(self):
        for name, value in (("default_effect", "allow"), ("deny_wins", "no")):
            c = r.demo()
            r.propose_and_approve(c, "s-" + name, [{"entity": "setting:" + name, "attr": "rights.setting", "value": value}],
                                  "2026-12-12T07:00Z", "user:pat", "user:sam", "2026-12-12T07:05Z")
            with self.assertRaises(k.Refusal, msg=name):
                r.write_powerbi(c, "claim", "Claims", tempfile.mkdtemp(), "2026-12-12T07:10Z", on=TODAY)


class Leftovers(unittest.TestCase):   # RT-05
    def setUp(self):
        self.c = r.demo()

    def test_view_as_needs_audit_rights_and_leaves_a_receipt(self):
        with self.assertRaises(k.Refusal):
            r.view_as(self.c, "user:frank", "user:frank", "user:pat", "claim", NOW, TODAY)
        before = self.c.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
        r.view_as(self.c, "user:pat", "user:frank", "user:pat", "claim", NOW, TODAY)
        self.assertGreater(self.c.execute("SELECT COUNT(*) FROM receipts").fetchone()[0], before)

    def test_view_as_asks_on_the_day_it_is_asked_too(self):   # C86-A1 (antigravity 12-31)
        r.propose_and_approve(self.c, "erin-aud", [{"entity": "grant:erin-aud", "attr": "rights." + a, "value": v,
                                                    "valid_to": "2026-12-08"} for a, v in
                                                   (("principal", "user:erin"), ("object", "rights"),
                                                    ("capability", "audit_rights"), ("effect", "allow"))],
                              NOW, "user:pat", "user:sam", NOW)
        self.assertTrue(r.Rights(self.c, NOW, "2026-12-07").can("user:erin", "audit_rights", "rights")["allowed"])
        with self.assertRaises(k.Refusal):   # ended on 12-08: an earlier day doesn't bring it back
            r.view_as(self.c, "user:erin", "user:alice", "user:pat", "claim", NOW, on="2026-12-07")
        r.view_as(self.c, "user:pat", "user:alice", "user:pat", "claim", NOW, on="2026-12-07")   # control

    def test_short_values_mask_completely(self):
        for v in ("m06", "TX", "abcd"):
            self.assertNotIn(v[-2:], r._mask(v))
        self.assertEqual(r._mask("member-0006"), "•••06")

    def test_proposed_data_is_not_read(self):
        r.propose(self.c, "prop", [{"entity": "claim:c98prop", "attr": "claim.region", "value": "West"},
                                   {"entity": "claim:c01", "attr": "claim.amount", "value": "0.01"}],
                  "2026-12-12T07:00Z", "user:erin")
        out = r.read(self.c, "user:pat", "claim", "project:claims", "2026-12-12T07:00Z", on=TODAY, record=False)
        ents = {x["entity"]: x for x in out["rows"]}
        self.assertNotIn("claim:c98prop", ents)
        self.assertNotEqual(ents.get("claim:c01", {}).get("claim.amount"), "0.01")

    def test_none_group_does_not_crash(self):
        r.load_data(self.c, "blank", [{"entity": "claim:c99", "attr": a, "value": v} for a, v in
                                      (("claim.amount", "5"), ("claim.vip", "no"), ("claim.care_manager", "user:carol"))],
                    "2026-12-12T07:00Z")
        out = r.aggregate(self.c, "user:pat", "claim", "claim.amount", "claim.region", "project:claims",
                          "2026-12-12T07:00Z", on=TODAY, record=False)
        self.assertNotIn("refused", out)


class Accounts(unittest.TestCase):   # ACC-06 at the rights level: an inactive account's principal holds nothing
    def acct(self, c, ent, principal, status, at):
        if not c.execute("SELECT 1 FROM store WHERE entity='term:acct.status'").fetchone():
            r._stage_admit(c, "acct-terms", [{"entity": "term:" + a, "attr": x, "value": v} for a in ("acct.principal", "acct.status")
                                             for x, v in (("meaning", "test account " + a), ("type", "text"), ("owner", "test"))],
                           "2026-12-29T23:00Z", "test", r.SCHEMA_POLICY)
        r._stage_admit(c, ent, [{"entity": ent, "attr": a, "value": v} for a, v in
                                (("acct.principal", principal), ("acct.status", status))], at, "user:sam", r.STRICT)
        k.approve(c, ent, "user:carol", ent + "@" + at, at)

    def test_suspended_principal_holds_no_capability(self):
        c = r.demo()
        self.acct(c, "acct:alice", "user:alice", "suspended", "2026-12-30T00:00Z")
        s = r.Rights(c, "2026-12-30T00:01Z", "2026-12-30")
        self.assertFalse(s.can("user:alice", "view", "project:claims")["allowed"])
        self.assertTrue(s.can("user:bob", "view", "project:claims")["allowed"])

    def test_an_old_closed_account_beside_an_active_one_blocks_nothing(self):
        c = r.demo()
        self.acct(c, "acct:alice-old", "user:alice", "closed", "2026-12-30T00:00Z")
        self.acct(c, "acct:alice", "user:alice", "active", "2026-12-30T00:01Z")
        s = r.Rights(c, "2026-12-30T00:02Z", "2026-12-30")
        self.assertTrue(s.can("user:alice", "view", "project:claims")["allowed"])
        self.acct(c, "acct:bob-old", "user:bob", "closed", "2026-12-30T00:03Z")
        self.assertFalse(r.Rights(c, "2026-12-30T00:04Z", "2026-12-30").can("user:bob", "view", "project:claims")["allowed"])


class Pr122Antigravity(unittest.TestCase):   # PR 122 review, antigravity on derpy 12-29: each break as reproduced
    AT, AT2 = "2026-12-12T07:00Z", "2026-12-12T07:05Z"

    def setUp(self):
        self.c = r.demo()

    def snap(self):
        return r.Rights(self.c, "2026-12-12T07:10Z", TODAY)

    def test_f03_a_same_level_wildcard_hide_beats_a_named_show(self):
        r.propose_and_approve(self.c, "lock", [
            {"entity": "grp:lockdown", "attr": "rights.kind", "value": "group"},
            {"entity": "col:lockdown-all", "attr": "rights.principal", "value": "grp:lockdown"},
            {"entity": "col:lockdown-all", "attr": "rights.applies_to", "value": "claim"},
            {"entity": "col:lockdown-all", "attr": "rights.attr", "value": "*"},
            {"entity": "col:lockdown-all", "attr": "rights.treatment", "value": "hide"},
            {"entity": "edge:member-erin-lockdown", "attr": "kind", "value": "member_of"},
            {"entity": "edge:member-erin-lockdown", "attr": "from", "value": "user:erin"},
            {"entity": "edge:member-erin-lockdown", "attr": "to", "value": "grp:lockdown"}],
            self.AT, "user:pat", "user:sam", self.AT2)
        self.assertEqual(self.snap().column("user:erin", "claim", "claim.dx")["treatment"], "hide")

    def test_f04_a_proposed_emergency_hide_tightens_at_every_level(self):
        self.assertEqual(self.snap().column("user:erin", "claim", "claim.dx")["treatment"], "show")
        r.propose(self.c, "emerg", [{"entity": "col:emerg-dx", "attr": "rights." + a, "value": v} for a, v in
                                    (("principal", "*"), ("applies_to", "claim"), ("attr", "claim.dx"),
                                     ("treatment", "hide"))], self.AT, "user:pat")
        for p in ("user:erin", "user:pat"):
            col = self.snap().column(p, "claim", "claim.dx")
            self.assertEqual((col["treatment"], col.get("named")), ("hide", "hide"), p)

    def test_p2_1_a_proposed_named_mask_stops_grouping_by_it(self):
        before = r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.region", "project:claims",
                             self.AT, on=TODAY, record=False)
        self.assertNotIn("refused", before)
        r.propose(self.c, "mask", [{"entity": "col:region-mask", "attr": "rights." + a, "value": v} for a, v in
                                   (("principal", "*"), ("applies_to", "claim"), ("attr", "claim.region"),
                                    ("treatment", "mask"))], self.AT, "user:pat")
        out = r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.region", "project:claims",
                          "2026-12-12T07:10Z", on=TODAY, record=False)
        self.assertIn("refused", out)

    def test_p2_1_placeholders_come_after_the_shown_groups(self):
        from unittest import mock

        class Labelled(r.Rights):
            def __init__(s, *a, **kw):
                super().__init__(*a, **kw)
                vis = sorted(e for e, d in s.visible("user:dana", "claim").items() if d["visible"])
                for e, lab in zip(vis, ["A"] * 10 + ["B", "Bb"] + ["C"] * 10):
                    s.data["claim"][e]["claim.payer"] = lab

            def column(s, p, kind, a):
                return {"treatment": "aggregate_only"} if a == "claim.payer" else super().column(p, kind, a)

            def setting(s, name):
                return 3 if name == "min_cell" else super().setting(name)

        with mock.patch.object(r, "Rights", Labelled):
            out = r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.payer", "project:claims", NOW,
                              on=TODAY, record=False)
        self.assertEqual(list(out["cells"]), ["A", "C", "(suppressed 1)", "(suppressed 2)"])

    def test_f07_a_proposed_principal_is_what_its_prefix_says(self):
        r.propose(self.c, "rogue", [{"entity": "agent:rogue", "attr": "rights.kind", "value": "user"},
                                    {"entity": "agent:rogue", "attr": "rights.login", "value": "m06"}],
                  self.AT, "user:frank")
        s = self.snap()
        self.assertEqual(s.kind("agent:rogue"), "agent")
        self.assertFalse(s._match({"op": "self", "attr": "claim.member", "effect": "allow"},
                                  {"claim.member": "m06"}, "agent:rogue"))
        self.assertEqual(r._read_cap(s, "agent:rogue"), "ai_read")

    def test_p2_3_an_edge_missing_its_other_end_joins_nothing(self):
        r.propose(self.c, "half", [{"entity": "edge:half", "attr": "kind", "value": "member_of"},
                                   {"entity": "edge:half", "attr": "from", "value": "user:erin"}], self.AT, "user:frank")
        s = self.snap()
        self.assertEqual(s.groups("user:erin", "deny"), r.Rights(r.demo(), NOW, TODAY).groups("user:erin", "deny"))

    def imp(self, text):
        return r.import_powerbi_roles(text, "claim", ATTR)

    def test_f05_a_conditional_inside_in_is_held(self):
        rows, rep = self.imp('role R\n\ttablePermission Claims = [Region] IN {"East", IF([VIP] = "yes", "Blocked", "West")}\n')
        self.assertEqual((rep["translated"], len(rep["held"])), ([], 1))

    def test_f06_space_indented_tmdl_is_read(self):
        rows, rep = self.imp('role R\n    modelPermission: read\n    tablePermission Claims = [Region] = "East"\n'
                             '        columnPermission dx\n            metadataPermission: none\n'
                             '    tablePermission SecretNotes\n        metadataPermission: none\n')
        self.assertIn({"role": "R", "column": "dx", "op": "hide"}, rep["translated"])
        self.assertIn("eq", [t["op"] for t in rep["translated"]])
        self.assertEqual([h["table"] for h in rep["held"]], ["SecretNotes"])

    def test_f06_a_tab_after_the_colon_still_means_none(self):
        rows, rep = self.imp('role R\n\ttablePermission Claims = [Region] = "East"\n\t\tcolumnPermission dx\n'
                             '\t\t\tmetadataPermission:\tnone\n\ttablePermission SecretNotes\n\t\tmetadataPermission:\tnone\n')
        self.assertIn({"role": "R", "column": "dx", "op": "hide"}, rep["translated"])
        self.assertEqual([h["table"] for h in rep["held"]], ["SecretNotes"])

    def test_f06_a_layout_that_hides_a_block_holds_the_role(self):
        rows, rep = self.imp('role R\n  tablePermission A = [Region] = "East"\n tablePermission B = [Region] = "West"\n')
        self.assertEqual((rep["translated"], len(rep["held"])), ([], 1))

    def test_p2_2_east_west_and_east_hyphen_west_stay_two_groups(self):
        rows, rep = self.imp('role East/West\n\ttablePermission Claims = [Region] = "East"\n'
                             'role East-West\n\ttablePermission Claims = [Region] = "West"\n')
        groups = {x["entity"] for x in rows if x["attr"] == "rights.kind"}
        self.assertEqual(len(groups), 2)
        self.assertEqual(len({x["entity"] for x in rows if x["entity"].startswith("rule:")}), 2)


class Order(unittest.TestCase):
    def test_the_later_of_two_proposals_is_the_pending_one(self):
        # the kernel now supersedes a same-minute approval itself, so the recorded order shows on proposals
        c = r.demo()
        r._stage_admit(c, "p1", [{"entity": "setting:tie2", "attr": "rights.setting", "value": "first",
                                  "valid_from": "2026-01-01"}], "2026-12-30T00:00Z", "user:pat", r.STRICT)
        r._stage_admit(c, "p2", [{"entity": "setting:tie2", "attr": "rights.setting", "value": "second"}],
                       "2026-12-30T00:01Z", "user:pat", r.STRICT)
        self.assertEqual(r.Rights(c, "2026-12-30T00:02Z", "2026-12-30").ents["setting:tie2"]["setting"], "second")


class FoldRecheck(unittest.TestCase):   # Antigravity's Windows recheck of the two PR 122 folds (12-29)
    def imp(self, body):
        return r.import_powerbi_roles("role R\n" + body, "claim", ATTR)

    def test_f2_01_uneven_indent_holds_the_role(self):
        for body in ('    modelPermission: read\n    tablePermission Claims = [Region] = "East"\n'
                     '      columnPermission dx\n        metadataPermission: none\n',
                     '\tmodelPermission: read\n\ttablePermission Claims = [Region] = "East"\n'
                     '\t  columnPermission dx\n\t    metadataPermission: none\n',
                     '    tablePermission Claims = [Region] = "East"\n    tablePermission SecretNotes\n'
                     '      metadataPermission: none\n',
                     # no none line at all: the uneven continuation would be dropped and the filter read as East alone
                     '    tablePermission Claims = [Region] = "East"\n      && [VIP] <> "yes"\n',
                     # each line even on its own, but a tab head and a four-space continuation are both depth 1
                     '\ttablePermission Claims = [Region] = "East"\n    && [VIP] <> "yes"\n',
                     # PR122-F3-01 (antigravity): the rest of the mixed shapes ...
                     '\ttablePermission Claims = [Region] = "East"\n  && [VIP] <> "yes"\n',
                     '    tablePermission Claims = [Region] = "East"\n\t&& [VIP] <> "yes"\n',
                     '  modelPermission: read\n\ttablePermission Claims = [Region] = "East"\n  && [VIP] <> "yes"\n',
                     # ... a continuation on the head's own depth, spaces or tabs ...
                     '    tablePermission Claims = [Region] = "East"\n    && [VIP] <> "yes"\n',
                     '\ttablePermission Claims = [Region] = "East"\n\t&& [VIP] <> "yes"\n',
                     # ... and one indented with no-break spaces, which lstrip(" \\t") reads as depth 0
                     '    tablePermission Claims = [Region] = "East"\n' + ' ' * 8 + '&& [VIP] <> "yes"\n',
                     # an annotation or a comment between the head and its continuation closed the block
                     '\ttablePermission Claims = [Region] = "East"\n\tannotation Owner = ops\n\t\t&& [VIP] <> "yes"\n',
                     '\ttablePermission Claims = [Region] = "East"\n\t// note\n\t\t&& [VIP] <> "yes"\n',
                     # a tablePermission indented under a member (strays and the head count both see it) ...
                     '\tmember pat@example.com\n\t\ttablePermission Claims = [Region] = "East"\n',
                     # ... or under a columnPermission, where it is skipped as a column line: only the head count
                     # sees this one
                     '\ttablePermission Claims = [Region] = "East"\n\t\tcolumnPermission dx\n'
                     '\t\t\ttablePermission SecretNotes\n',
                     # NOTE-MEMBER-CHILD (antigravity on ed3400c): a member closed the head, and anything under it,
                     # a continuation or an unknown line, was skipped as the member's own
                     '\ttablePermission Claims = [Region] = "East"\n\tmember pat@example.com\n\t\t&& [VIP] <> "yes"\n',
                     '\ttablePermission Claims = [Region] = "East"\n\tmember pat@example.com\n\t\tallowAll = true\n',
                     # only the indent check sees these: a table's none read as a column hide by one stray space,
                     # or by a two-space comment setting the level for a tab-indented role
                     '\ttablePermission SecretNotes\n\t\tcolumnPermission dx\n\t\t metadataPermission: none\n',
                     '\ttablePermission SecretNotes\n  // note\n\t\tcolumnPermission dx\n'
                     '          metadataPermission: none\n'):
            rows, rep = self.imp(body)
            self.assertEqual(rep["translated"], [], body)
            self.assertTrue(rep["held"], body)

    def test_f2_01_even_spaces_still_translate(self):
        rows, rep = self.imp('    modelPermission: read\n    tablePermission Claims = [Region] = "East"\n'
                             '        columnPermission dx\n            metadataPermission: none\n')
        self.assertEqual(sorted(t["op"] for t in rep["translated"]), ["eq", "hide"])
        self.assertEqual(rep["held"], [])

    def test_f3_01_known_role_lines_are_not_strays(self):
        # members, annotations and comments sit beside tablePermission; only an unknown line holds the role
        rows, rep = self.imp('\t// who sees East\n\tmodelPermission: read\n\tmember pat@example.com\n'
                             '\t\tmemberType: user\n\tannotation Owner = ops\n'
                             '\ttablePermission Claims = [Region] = "East"\n'
                             '\tmember ops@example.com\n\t\tmemberType: group\n\t\tidentityProvider: AzureAD\n'
                             '\t\tannotation Source = hr\n')
        self.assertEqual([t["op"] for t in rep["translated"]], ["eq"])
        self.assertEqual(rep["held"], [])

    def test_note_win_bom_a_windows_bom_still_reads_the_role(self):
        # antigravity on ed3400c: a leading UTF-8 BOM hid the first role, so it came in as nothing at all
        for nl in ("\n", "\r\n"):
            rows, rep = r.import_powerbi_roles(nl.join(("\ufeffrole R", '\ttablePermission Claims = [Region] = "East"',
                                                        "\t\tcolumnPermission dx", "\t\t\tmetadataPermission: none", "")),
                                               "claim", ATTR)
            self.assertEqual(sorted(t["op"] for t in rep["translated"]), ["eq", "hide"], repr(nl))
            self.assertEqual(rep["held"], [])

    def setup_rule(self, c, principal_rule, group, group_rule, attr, treatment):
        p, star = principal_rule
        r.propose_and_approve(c, "f2-02", [
            {"entity": "col:f2-own", "attr": "rights." + a, "value": v} for a, v in
            (("principal", p), ("applies_to", "claim"), ("attr", "*"), ("treatment", star))] + [
            {"entity": group, "attr": "rights.kind", "value": "group"},
            {"entity": group, "attr": "rights.label", "value": group}] + [
            {"entity": "col:f2-grp", "attr": "rights." + a, "value": v} for a, v in
            (("principal", group), ("applies_to", "claim"), ("attr", attr), ("treatment", treatment))],
            "2026-12-30T00:00Z", "user:pat", "user:sam", "2026-12-30T00:01Z")
        r.propose(c, "f2-02-edge", [{"entity": "edge:f2", "attr": a, "value": v} for a, v in
                                    (("from", p), ("kind", "member_of"), ("to", group))], "2026-12-30T00:02Z", "user:pat")

    def test_f2_02_a_named_hide_through_a_proposed_membership_tightens_now(self):
        c = r.demo()
        self.setup_rule(c, ("user:erin", "show"), "grp:lockdown", "grp:lockdown", "claim.dx", "hide")
        s = r.Rights(c, "2026-12-30T00:03Z", "2026-12-30")
        self.assertEqual(s.column("user:erin", "claim", "claim.dx")["treatment"], "hide")

    def test_f2_02_a_named_mask_through_a_proposed_membership_refuses_the_group(self):
        c = r.demo()
        self.setup_rule(c, ("user:dana", "aggregate_only"), "grp:mask-region", "grp:mask-region", "claim.region", "mask")
        out = r.aggregate(c, "user:dana", "claim", "claim.amount", "claim.region", "project:claims", "2026-12-30T00:03Z",
                          on="2026-12-30", record=False)
        self.assertIn("refused", out)


class Review9687(unittest.TestCase):   # antigravity's review of 9687ba51 (C86, 2026-12-31): R3-B1, A1-R1, PC4
    def setUp(self):
        self.c = r.demo()

    def test_r3_b1_a_masked_column_is_no_reason_to_export_rows(self):
        # dana: aggregate only, plus a mask on claim.member; neither BI tool can mask, so both would hide it
        r.propose_and_approve(self.c, "dana-mask", [{"entity": "col:dana-mask", "attr": "rights." + a, "value": v}
                                                     for a, v in (("principal", "user:dana"), ("applies_to", "claim"),
                                                                  ("attr", "claim.member"), ("treatment", "mask"))],
                              NOW, "user:pat", "user:sam", NOW)
        self.assertEqual(r.Rights(self.c, NOW, TODAY).column("user:dana", "claim", "claim.member")["treatment"], "mask")
        import csv
        with tempfile.TemporaryDirectory() as td:
            tab = r.write_tableau(self.c, "claim", "id", os.path.join(td, "t"), NOW, on=TODAY)
            pbi = r.write_powerbi(self.c, "claim", "Claims", os.path.join(td, "p"), NOW, on=TODAY)
            with open(os.path.join(td, "t", "Entitlements (exact).csv"), newline="", encoding="utf-8") as f:
                self.assertNotIn("dana@heronwood.example", {row["Login"] for row in csv.DictReader(f)})
        self.assertFalse([n for n, info in pbi["roles"].items() if "dana@heronwood.example" in info["members"]])
        for rec in (tab, pbi):
            why = [x["why"] for x in rec["not_exported"] if x["login"] == "dana@heronwood.example"]
            self.assertEqual(len(why), 1)
            self.assertIn("can't mask", why[0])   # PC4: says why for hide-only and mask-only alike

    def grant_aud(self, **span):
        r.propose_and_approve(self.c, "erin-aud", [dict(span, entity="grant:erin-aud", attr="rights." + a, value=v)
                                                   for a, v in (("principal", "user:erin"), ("object", "rights"),
                                                                ("capability", "audit_rights"), ("effect", "allow"))],
                              NOW, "user:pat", "user:sam", NOW)

    def test_a1_r1_view_as_asks_on_today_alone(self):
        self.grant_aud(valid_from="2026-12-10", valid_to="2026-12-20")
        for on in ("2026-12-07", "2026-12-25"):   # hired since, leaving soon: today's grant covers any day asked about
            r.view_as(self.c, "user:erin", "user:alice", "user:pat", "claim", NOW, on=on)
        with self.assertRaises(k.Refusal):
            r.view_as(self.c, "user:erin", "user:alice", "user:pat", "claim", "2026-12-21T06:00Z", on=TODAY)


class Review163(unittest.TestCase):   # antigravity's recheck of 163b8fa6 (C86, 2026-12-31): R4-B1, R4-B2, R4-N1
    AT = "2026-12-12T07:00Z"

    def setUp(self):
        self.c = r.demo()

    def person(self, ent, logins, at, approve=True):
        """A new user whose login rows are (value, valid_from, valid_to); approved by Sam unless approve is False."""
        r.propose(self.c, ent, [{"entity": ent, "attr": "rights.kind", "value": "user"},
                                {"entity": ent, "attr": "rights.label", "value": ent}] +
                  [{"entity": ent, "attr": "rights.login", "value": v, "valid_from": f, "valid_to": t} for v, f, t in logins],
                  at, "user:pat")
        if approve:
            r.approve(self.c, ent, "user:sam", "ap-" + ent, at[:-3] + "%02dZ" % (int(at[-3:-1]) + 1))

    def force_login(self, ent, login, at):
        """A login row approved straight through the kernel, as accounts.erase() and other modules can."""
        r.propose(self.c, "force-" + ent, [{"entity": ent, "attr": "rights.login", "value": login}], at, "user:pat")
        k.approve(self.c, ent, "user:sam", "dec-force-" + ent, at[:-3] + "%02dZ" % (int(at[-3:-1]) + 1))

    def test_r4_b1_two_erased_logins_do_not_stop_the_exports(self):
        self.force_login("user:frank", r.ERASED_LOGIN, "2026-12-12T07:00Z")
        self.force_login("user:bob", r.ERASED_LOGIN, "2026-12-12T07:02Z")
        snap = r.Rights(self.c, "2026-12-12T07:04Z", TODAY)
        self.assertEqual(r.login_clashes(snap), [])
        with tempfile.TemporaryDirectory() as td:
            r.write_tableau(self.c, "claim", "id", os.path.join(td, "t"), "2026-12-12T07:04Z", on=TODAY)
            pbi = r.write_powerbi(self.c, "claim", "Claims", os.path.join(td, "p"), "2026-12-12T07:04Z", on=TODAY)
        self.assertFalse([n for n, info in pbi["roles"].items() if r.ERASED_LOGIN in info["members"]])

    def test_r4_b1_no_one_may_take_the_erased_placeholder(self):
        r.propose(self.c, "erin-erased", [{"entity": "user:erin", "attr": "rights.login", "value": " [ERASED] "}],
                  self.AT, "user:pat")
        with self.assertRaises(k.Refusal):
            r.approve(self.c, "user:erin", "user:sam", "ap-erased", "2026-12-12T07:01Z")

    def test_r4_b2_every_dated_login_row_is_checked(self):
        # a borrowed login now, hidden behind a later decoy row (its own batch, so a higher stmt_id)
        self.person("user:mallory", [("alice@heronwood.example", "2026-12-01", "2026-12-31")], self.AT, approve=False)
        r.propose(self.c, "decoy", [{"entity": "user:mallory", "attr": "rights.login", "value": "mallory@heronwood.example",
                                     "valid_from": "2026-12-20", "valid_to": "2026-12-21"}], "2026-12-12T07:01Z", "user:pat")
        self.assertEqual(self.c.execute("SELECT COUNT(*) FROM current WHERE entity='user:mallory' AND attr='rights.login' "
                                        "AND approval='proposed'").fetchone()[0], 2)
        with self.assertRaises(k.Refusal):
            r.approve(self.c, "user:mallory", "user:sam", "ap-mal", "2026-12-12T07:02Z")

    def test_r4_b2_future_a_login_someone_holds_later_clashes_now(self):
        self.person("user:future", [("future@heronwood.example", "2026-12-20", "2026-12-31")], self.AT)
        self.person("user:mallory", [("Future@heronwood.example", None, None)], "2026-12-12T07:02Z", approve=False)
        with self.assertRaises(k.Refusal):
            r.approve(self.c, "user:mallory", "user:sam", "ap-mal", "2026-12-12T07:03Z")
        # control: a login whose spans share no day goes through
        self.person("user:after", [("future@heronwood.example", "2027-01-01", None)], "2026-12-12T07:04Z")

    def test_r4_b2_surviving_an_approved_login_a_new_row_leaves_standing_counts(self):
        # antigravity-beast's 0b867f10 recheck: a new login from 12-20 leaves the undated borrowed one in the store
        self.force_login("user:mallory", "alice@heronwood.example", self.AT)
        r.propose(self.c, "mal-new", [{"entity": "user:mallory", "attr": "rights.login", "value": "mallory@heronwood.example",
                                       "valid_from": "2026-12-20"}], "2026-12-12T07:02Z", "user:pat")
        with self.assertRaises(k.Refusal):
            r.approve(self.c, "user:mallory", "user:sam", "ap-mal", "2026-12-12T07:03Z")
        # control: a row on the same (blank) valid_from replaces the borrowed login, so it goes through
        r.propose(self.c, "mal-fix", [{"entity": "user:mallory", "attr": "rights.login", "value": "mallory@heronwood.example"}],
                  "2026-12-12T07:04Z", "user:pat")
        r.approve(self.c, "user:mallory", "user:sam", "ap-mal-fix", "2026-12-12T07:05Z")
        self.assertEqual(r.login_clashes(r.Rights(self.c, "2026-12-12T07:06Z", TODAY)), [])

    def test_r4_n1_the_kit_writes_nothing_when_logins_clash(self):
        self.force_login("user:frank", "alice@heronwood.example", self.AT)
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "kit")
            with self.assertRaises(k.Refusal):
                r.kit(out, conn=self.c, at="2026-12-12T07:02Z")
            self.assertFalse(os.path.exists(os.path.join(out, "Claims.csv")))


if __name__ == "__main__":
    unittest.main()
