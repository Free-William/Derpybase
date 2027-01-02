# SPDX-License-Identifier: Apache-2.0
"""C104 fail-first adversarial security tests for modules/rights/rights.py (C104-F01, F02, F09, F10, F11, F12)."""
import os
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

HERE = Path(os.path.abspath(__file__)).parent
ROOT = HERE.parents[1]
for p in (HERE, ROOT / "kernel", ROOT / "modules" / "accounts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import rights as rt  # first: accounts.py puts its own rights folder on the path
import accounts as ac
import derpybase_mini as k

NOW = "2026-12-12T06:00Z"
TODAY = "2026-12-12"
ATTR = lambda tbl, col: "claim." + col.lower()


class C104RightsSecurity(unittest.TestCase):
    def test_f01_four_eyes_blocks_folded_and_linked_proposer_aliases(self):
        c = ac.demo()
        self.addCleanup(c.close)
        aliases = (
            "USER:SAM",
            "user:sam ",
            "user:s\u200bam",
            "\uff55\uff53\uff45\uff52:\uff53\uff41\uff4d",
            "sam@heronwood.example",
            "SAM@HERONWOOD.EXAMPLE",
            "acct:sam",
            "passkey-sam-01",
        )
        for i, alias in enumerate(aliases):
            gid = "grant:c104-self-%d" % i
            rt.propose(c, "c104-p-%d" % i, [
                {"entity": gid, "attr": "rights.principal", "value": "user:bob"},
                {"entity": gid, "attr": "rights.object", "value": "rights"},
                {"entity": gid, "attr": "rights.capability", "value": "set_rights"},
                {"entity": gid, "attr": "rights.effect", "value": "allow"},
            ], "2026-12-12T06:%02dZ" % (i * 2), alias)
            with self.assertRaises(k.Refusal, msg=repr(alias)):
                rt.approve(c, gid, "user:sam", "d-c104-self-%d" % i, "2026-12-12T06:%02dZ" % (i * 2 + 1))
        # Independent second person (user:pat) can still approve one proposed by user:sam's alias
        rt.approve(c, "grant:c104-self-0", "user:pat", "d-c104-indep", "2026-12-12T06:40Z")

    def test_f02_agent_prefix_locked_at_approve_and_eval(self):
        c = rt.demo()
        self.addCleanup(c.close)
        rt.propose(c, "c104-rogue", [
            {"entity": "agent:rogue", "attr": "rights.kind", "value": "user"},
            {"entity": "agent:rogue", "attr": "rights.label", "value": "Rogue Agent"},
            {"entity": "agent:rogue", "attr": "rights.login", "value": "rogue@heronwood.example"},
        ], "2026-12-12T06:01Z", "user:pat")
        with self.assertRaises(k.Refusal) as err:
            rt.approve(c, "agent:rogue", "user:sam", "d-c104-rogue", "2026-12-12T06:02Z")
        self.assertIn("requires rights.kind=agent", str(err.exception))

        # Even if raw k.approve bypassed rt.approve in a legacy store, Rights.kind locks agent: -> agent
        k.approve(c, "agent:rogue", "user:sam", "d-c104-raw-rogue", "2026-12-12T06:03Z")
        rt.propose_and_approve(c, "c104-rogue-edge", [
            {"entity": "edge:member-rogue-east", "attr": "from", "value": "agent:rogue"},
            {"entity": "edge:member-rogue-east", "attr": "kind", "value": "member_of"},
            {"entity": "edge:member-rogue-east", "attr": "to", "value": "grp:east-analysts"},
        ], "2026-12-12T06:04Z", "user:pat", "user:sam", "2026-12-12T06:05Z")
        snap = rt.Rights(c, known_at="2026-12-12T06:06Z", on=TODAY)
        self.assertEqual(snap.kind("agent:rogue"), "agent")
        self.assertEqual(rt._read_cap(snap, "agent:rogue"), "ai_read")
        res = rt.read(c, "agent:rogue", "claim", "project:claims", "2026-12-12T06:06Z", on=TODAY, record=False)
        self.assertIsNotNone(res["refused"])
        self.assertEqual(res["rows"], [])

        # Unprefixed entity with proposed rights.kind still reads only from approved_ents (keeps F07 invariant live)
        rt.propose(c, "c104-unpref", [{"entity": "custom:probe", "attr": "rights.kind", "value": "user"}],
                   "2026-12-12T06:07Z", "user:frank")
        snap2 = rt.Rights(c, known_at="2026-12-12T06:08Z", on=TODAY)
        self.assertEqual(snap2.kind("custom:probe"), "unknown")

    def test_f09_tmdl_duplicate_role_holds_every_occurrence(self):
        tmdl = (
            "role 'Analysts'\n"
            "\tmodelPermission: read\n"
            "\ttablePermission Claims = [region] = \"East\"\n"
            "role 'analysts'\n"
            "\tmodelPermission: read\n"
            "\ttablePermission Claims = [vip] = \"no\"\n"
        )
        rows, rep = rt.import_powerbi_roles(tmdl, "claim", ATTR)
        self.assertEqual(rep["translated"], [])
        self.assertEqual(len(rep["held"]), 2)
        ops = [r["value"] for r in rows if r["entity"].startswith("rule:") and r["attr"] == "rights.op"]
        self.assertEqual(ops, ["held", "held"])

    def test_f10_login_clash_and_erased_fold_nfkc_and_format_chars(self):
        c = rt.demo()
        self.addCleanup(c.close)
        spoofs = (
            "sam@heronwood.example\u200b",
            "\uff53\uff41\uff4d@heronwood.example",
            "\u200b[erased]",
            "\uff3berased\uff3d",
        )
        for i, login in enumerate(spoofs):
            u = "user:c104spoof%d" % i
            rt.propose(c, "c104-sp-%d" % i, [
                {"entity": u, "attr": "rights.kind", "value": "user"},
                {"entity": u, "attr": "rights.label", "value": "Spoof %d" % i},
                {"entity": u, "attr": "rights.login", "value": login},
            ], "2026-12-12T06:%02dZ" % (i * 2), "user:pat")
            with self.assertRaises(k.Refusal, msg=repr(login)):
                rt.approve(c, u, "user:sam", "d-c104-sp-%d" % i, "2026-12-12T06:%02dZ" % (i * 2 + 1))
        self.assertTrue(rt._erased("\u200b[erased]"))
        self.assertTrue(rt._erased("\uff3berased\uff3d"))
        # Raw bypass caught by login_clashes() at export time too
        k.approve(c, "user:c104spoof0", "user:sam", "d-c104-raw-sp0", "2026-12-12T06:20Z")
        snap = rt.Rights(c, known_at="2026-12-12T06:21Z", on=TODAY)
        self.assertTrue(rt.login_clashes(snap))

    def test_f11_tableau_export_refuses_masked_or_non_unique_key_attr(self):
        c = rt.demo()
        self.addCleanup(c.close)
        # Masked key_attr (claim.member is masked for alice) refused before writing any file
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(k.Refusal) as err1:
                rt.write_tableau(c, "claim", "claim.member", td, NOW, on=TODAY)
            self.assertIn("not shown", str(err1.exception))
            self.assertEqual(os.listdir(td), [])
        # Non-unique key_attr (claim.region shared across allowed & denied rows) refused before writing any file
        with tempfile.TemporaryDirectory() as td2:
            with self.assertRaises(k.Refusal) as err2:
                rt.write_tableau(c, "claim", "claim.region", td2, NOW, on=TODAY)
            self.assertIn("not unique", str(err2.exception))
            self.assertEqual(os.listdir(td2), [])

    def test_f12_model_tmdl_emits_zero_resource_warnings_and_invariants_loaded(self):
        c = rt.demo()
        self.addCleanup(c.close)
        rows = rt.security_invariants()
        self.assertGreaterEqual(len(rows), 15)
        self.assertTrue(all(r["id"] and r["enforced"] == "yes" for r in rows))
        with tempfile.TemporaryDirectory() as td, warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            rt.kit(td, conn=c, at=NOW, on=TODAY)
        res_warns = [w for w in caught if issubclass(w.category, ResourceWarning)]
        self.assertEqual(res_warns, [])


if __name__ == "__main__":
    unittest.main()
