# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for the rights module. Every parity row marked meets or beyond names one of these."""
import csv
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
        out = r.aggregate(self.c, "user:dana", "claim", "claim.amount", "claim.dx", "project:claims", NOW, TODAY)
        self.assertEqual(out["min_cell"], 3)
        counts = {}
        snap = r.Rights(self.c, on=TODAY)
        for e in visible(self.c, "user:dana"):
            g = snap.data["claim"][e]["claim.dx"]
            counts[g] = counts.get(g, 0) + 1
        small = {g for g, n in counts.items() if n < 3}
        self.assertTrue(small <= set(out["suppressed"]))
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
        d = r.view_as(self.c, "user:alice", "user:frank", "claim", NOW, TODAY)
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
        with tempfile.TemporaryDirectory() as out:
            rec = r.write_powerbi(self.c, "claim", "Claims", out, NOW)
            self.assertTrue(any(s["ours"] == "mask" and s["power_bi"] == "hidden (OLS)" for s in rec["stricter"]))
            self.assertTrue(any(s["ours"] == "aggregate_only" for s in rec["stricter"]))
            alice_role = next(n for n, v in rec["roles"].items() if "alice@heronwood.example" in v["members"])
            text = open(os.path.join(out, "roles", alice_role + ".tmdl"), encoding="utf-8").read()
            self.assertIn("\n\t\tcolumnPermission member\n\t\t\tmetadataPermission: none", text)
            self.assertIn("\n\t\tcolumnPermission dx\n\t\t\tmetadataPermission: none", text)

    def test_tableau_export_matches_ours_exactly(self):
        snap = r.Rights(self.c)
        with tempfile.TemporaryDirectory() as out:
            rec = r.write_tableau(self.c, "claim", "claim.id", out, NOW)
            with open(os.path.join(out, "Entitlements (exact).csv"), encoding="utf-8") as f:
                pairs = {(x["Login"], x["Key"]) for x in csv.DictReader(f)}
            for p in snap.principals():
                login = snap.ents[p]["login"]
                want = {e for e, d in snap.visible(p, "claim").items() if d["visible"]}
                self.assertEqual({key for lg, key in pairs if lg == login}, want, p)
            self.assertEqual(rec["columns"]["alice@heronwood.example"], {"claim.dx": "hide", "claim.member": "mask"})
            self.assertEqual(rec["filter"], "USERNAME() = [Login]")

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
            self.assertEqual(len(roles), 5)
            for role in roles.values():
                tp = {t["name"]: t for t in role["tablePermissions"]}
                self.assertIn("USERPRINCIPALNAME", "".join(tp["Claims"]["filterExpression"]))
            path = os.path.join(folder, "roles", sorted(os.listdir(os.path.join(folder, "roles")))[0])
            open(path, "a", encoding="utf-8").write("\n\t\tcolumnPermission nosuchcolumn\n\t\t\tmetadataPermission: none\n")
            self.assertNotEqual(run().returncode, 0)      # the known-bad input: TOM refuses a dangling column

    # ---------------------------------------------------------------- security & static audit redo
    def test_proposed_membership_never_grants_show_or_allow_capability(self):
        """Regression for privilege escalation: unapproved member_of must NEVER grant show columns or allow grants,
        while still applying fail-closed deny/hide."""
        r.propose(self.c, "evil-priv", rows(
            ("edge:evil-alice-privacy", "from", "user:alice"),
            ("edge:evil-alice-privacy", "kind", "member_of"),
            ("edge:evil-alice-privacy", "to", "grp:privacy"),
            ("edge:evil-sam-analysts", "from", "user:sam"),
            ("edge:evil-sam-analysts", "kind", "member_of"),
            ("edge:evil-sam-analysts", "to", "grp:analysts"),
            ("edge:prop-erin-contractors", "from", "user:erin"),
            ("edge:prop-erin-contractors", "kind", "member_of"),
            ("edge:prop-erin-contractors", "to", "grp:contractors"),
        ), "2026-12-12T07:00Z", "user:alice")
        snap = r.Rights(self.c, known_at="2026-12-12T07:01Z", on=TODAY)
        # Alice MUST NOT gain claim.dx=show from unapproved grp:privacy membership
        self.assertEqual(snap.column("user:alice", "claim", "claim.dx")["treatment"], "hide")
        # Sam MUST NOT gain view on project:claims from unapproved grp:analysts membership
        self.assertFalse(snap.can("user:sam", "view", "project:claims")["allowed"])
        # Fail-closed direction STILL works: proposed grp:contractors membership hides claim.dx and denies download_summary
        self.assertEqual(snap.column("user:erin", "claim", "claim.dx")["treatment"], "hide")
        self.assertFalse(snap.can("user:erin", "download_summary", "project:claims")["allowed"])

    def test_proof_carrying_explain_includes_unless_paths_and_skipped_proposed(self):
        vip_claim = sorted(claims(lambda d: d["claim.vip"] == "yes"))[0]
        r.propose(self.c, "prop-allow-pat", rows(
            ("rule:prop-all-pat", "rights.principal", "user:pat"),
            ("rule:prop-all-pat", "rights.applies_to", "claim"),
            ("rule:prop-all-pat", "rights.effect", "allow"),
            ("rule:prop-all-pat", "rights.attr", "*"),
            ("rule:prop-all-pat", "rights.op", "all"),
            ("rule:prop-all-pat", "rights.arg", ""),
        ), "2026-12-12T07:00Z", "user:pat")
        snap = r.Rights(self.c, known_at="2026-12-12T07:01Z", on=TODAY)
        ex = snap.explain("user:pat", "claim", vip_claim)
        self.assertTrue(ex["visible"])
        self.assertTrue(any(e["unless"] == "grp:privacy" for e in ex["exempted_by"]))
        self.assertIn("rule:prop-all-pat", ex["skipped_proposed"])
        self.assertEqual(ex["group_paths"]["grp:privacy"], ["user:pat", "grp:privacy"])
        self.assertEqual(ex["group_paths"]["grp:all-staff"], ["user:pat", "grp:privacy", "grp:all-staff"])

    def test_static_policy_audit_clean_demo_and_detects_all_four_hazards(self):
        # Clean demo world has zero audit findings
        self.assertEqual(r.Rights(self.c, on=TODAY).audit(), [])
        # Inject all 4 hazards: member_of cycle, reports_to cycle, shadowed allow, dangling principal
        r.propose_and_approve(self.c, "hazards", rows(
            ("edge:cyc-m1", "from", "grp:all-staff"), ("edge:cyc-m1", "kind", "member_of"), ("edge:cyc-m1", "to", "grp:east-analysts"),
            ("edge:cyc-r1", "from", "user:carol"), ("edge:cyc-r1", "kind", "reports_to"), ("edge:cyc-r1", "to", "user:erin"),
            ("rule:deny-north", "rights.principal", "*"), ("rule:deny-north", "rights.applies_to", "claim"),
            ("rule:deny-north", "rights.effect", "deny"), ("rule:deny-north", "rights.attr", "claim.region"),
            ("rule:deny-north", "rights.op", "eq"), ("rule:deny-north", "rights.arg", "North"),
            ("rule:allow-north-dead", "rights.principal", "user:alice"), ("rule:allow-north-dead", "rights.applies_to", "claim"),
            ("rule:allow-north-dead", "rights.effect", "allow"), ("rule:allow-north-dead", "rights.attr", "claim.region"),
            ("rule:allow-north-dead", "rights.op", "eq"), ("rule:allow-north-dead", "rights.arg", "North"),
            ("rule:typo-grp", "rights.principal", "grp:ghosts"), ("rule:typo-grp", "rights.applies_to", "claim"),
            ("rule:typo-grp", "rights.effect", "allow"), ("rule:typo-grp", "rights.attr", "*"),
            ("rule:typo-grp", "rights.op", "all"), ("rule:typo-grp", "rights.arg", ""),
        ), "2026-12-12T07:00Z", "user:pat", "user:sam", "2026-12-12T07:05Z")
        findings = r.Rights(self.c, known_at="2026-12-12T07:06Z", on=TODAY).audit()
        kinds = {f["kind"] for f in findings}
        self.assertEqual(kinds, {"cycle_member", "cycle_reports", "shadowed_allow", "dangling_principal"})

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
