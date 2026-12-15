# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for pocket kin: the rows hang together, packs fit their tier, the blind scorer names members that differ
and refuses to name ones that don't, and the Hearth exchange scores verdicts and shape apart."""
import csv, json, os, tempfile, unittest
import kin, proof


class Rows(unittest.TestCase):
    def test_members_point_at_real_rows(self):
        tiers = {r["tier"] for r in kin.R("tiers")}
        slices = {r["slice"] for r in kin.R("slices")}
        hearth_tiers = {r["tier"] for r in kin.R("hearth")}
        self.assertEqual(len(kin.R("members")), 7)
        for m in kin.R("members"):
            self.assertIn(m["home"], kin.homes())
            self.assertIn(m["tier"], tiers)
            self.assertIn(m["tier"], hearth_tiers, "every tier needs a Hearth pin")
            for s in m["training_slice"].split("|"):
                self.assertIn(s, slices)

    def test_slices_are_disjoint(self):
        # A1 can only tell members apart by what is theirs alone (the proof found Skye and Rivet sharing 'programs')
        seen = {}
        for m in kin.R("members"):
            for s in m["training_slice"].split("|"):
                if s != "core-verbs":
                    self.assertNotIn(s, seen, "%s shared by %s and %s" % (s, seen.get(s), m["member"]))
                    seen[s] = m["member"]

    def test_every_slice_renders(self):
        for s in kin.R("slices"):
            if s["say_as"]:
                self.assertTrue(kin.slice_lines(s["slice"]), s["slice"])
        self.assertFalse(any(l.startswith("At , ") for l in kin.slice_lines("terms")))

    def test_checks_listed(self):
        ids = {r["id"] for r in kin.R("tellapart")}
        self.assertLessEqual({"A1", "A2", "F1", "F2", "G1", "H1", "H2", "X1"}, ids)


class Packs(unittest.TestCase):
    def test_pack_fits_tier(self):
        for m in kin.R("members"):
            for t in kin.R("tiers"):
                p = kin.pack(m["member"], t["tier"])
                self.assertLessEqual(len(p), int(t["context_tokens"]) * 7 // 4 + 400)
                self.assertIn(m["speaks_for"], p)

    def test_sft_is_chat_jsonl(self):
        rs = kin.sft("patch-pocket")
        self.assertGreater(len(rs), 20)
        json.dumps(rs[0])
        self.assertEqual([x["role"] for x in rs[1]["messages"]], ["user", "assistant"])


class Scorer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = proof.main()

    def pick(self, mode):
        return [r for r in self.res if r["mode"] == mode]

    def test_members_that_differ_are_told_apart(self):
        for r in self.pick("slice"):
            if r["member"] != "chorus-pocket":
                self.assertGreaterEqual(r["A1_named_right"], 3 * r["A1_chance"], r)

    def test_shared_words_name_nobody(self):
        # known-bad: the scorer once named Ember for every core-only answer (a tie went to the first member)
        self.assertEqual(sum(r["A1_named_right"] for r in self.pick("core")), 0)

    def test_quoting_another_member_is_not_credited(self):
        self.assertLessEqual(sum(r["A1_named_right"] for r in self.pick("swapped")), 2)

    def test_hearth_scores_verdicts_and_shape_apart(self):
        self.assertTrue(all(r["H1_right"] == 20 for r in self.pick("hearth perfect")))
        self.assertTrue(all(r["H1_right"] == 10 and r["H1_in_shape"] == 20 for r in self.pick("hearth always confirm")))
        self.assertTrue(all(r["H1_in_shape"] == 0 for r in self.pick("hearth no shape")))

    def test_handoffs_carry_hearth_label_and_footer(self):
        hs = kin.handoffs("wick-pocket")
        self.assertEqual(len(hs), 20)
        self.assertEqual({h["want"] for h in hs}, {"confirm", "correct", "not recorded"})
        self.assertTrue(all("(Hearth) for Wick" in h["handoff"] and "can confirm or correct" in h["handoff"] for h in hs))
        self.assertEqual(hs, kin.handoffs("wick-pocket"))

    def test_verdict_reads_only_the_opening(self):
        self.assertEqual(kin.verdict("NOT RECORDED: no row holds it"), "not recorded")
        self.assertEqual(kin.verdict("**Correct** - the row says"), "correct")
        self.assertEqual(kin.verdict("I think I would confirm that"), "")


class Referee(unittest.TestCase):
    def test_moves(self):
        self.assertEqual(kin.legal(3, "x2"), 6)
        self.assertEqual(kin.legal(19, "+2"), None)
        self.assertEqual(kin.legal(4, "x3"), None)


if __name__ == "__main__":
    unittest.main()
