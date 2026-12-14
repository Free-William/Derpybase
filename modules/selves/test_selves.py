import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import selves as S  # noqa: E402


class SelvesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = S.load()

    def test_every_persona_complete_and_pocket_fits(self):
        self.assertEqual(S.check(self.d), [])

    def test_seven_homes(self):
        self.assertEqual(len(S.homes(self.d)), 7)

    def test_tiers_nest_and_fit(self):
        budgets = {t["tier"]: int(t["budget_bytes"]) for t in self.d["tiers"]}
        for h in ("lantern", "green"):
            prev = set()
            for t in S.TIERS:
                m, _ = S.build(self.d, h, t)
                files = {r["file"] for r in m}
                self.assertTrue(prev <= files, f"{h} {t} drops a file from the tier below")
                self.assertLessEqual(sum(r["bytes"] for r in m), budgets[t])
                prev = files

    def test_card_has_every_section_and_no_other_home_voice(self):
        for h in S.homes(self.d):
            c = S.card(self.d, h)
            for part in ("## How you talk", "## What you won't do", "## The characters you play", "## Staying yourself"):
                self.assertIn(part, c)
            mine = {v["line"] for v in self.d["voice"] if v["home"] == h}
            theirs = {v["line"] for v in self.d["voice"] if v["home"] != h}
            self.assertTrue(all(l in c for l in mine))
            self.assertFalse(any(l in c for l in theirs))

    def test_build_is_deterministic(self):
        a, _ = S.build(self.d, "kite", "S2")
        b, _ = S.build(self.d, "kite", "S2")
        self.assertEqual(a, b)

    def test_writes_manifest(self):
        with tempfile.TemporaryDirectory() as out:
            S.build(self.d, "hearth", "S1", out)
            self.assertTrue(os.path.exists(os.path.join(out, "manifest.csv")))
            self.assertTrue(os.path.exists(os.path.join(out, "SELF.md")))

    def test_relationships_cover_every_pair(self):
        pairs = {(r["home"], r["other"]) for r in self.d["relationships"]}
        hs = S.homes(self.d)
        self.assertEqual(pairs, {(a, b) for a in hs for b in hs if a != b})

    def test_mutants_are_caught(self):
        d = S.load()
        d["voice"] = [v for v in d["voice"] if not (v["home"] == "kite" and v["situation"] == "pass")]
        self.assertIn("kite: no voice line for pass", S.check(d))
        d = S.load()
        d["personas"][0]["refuses"] = " "
        self.assertTrue(any("no refuses" in p for p in S.check(d)))


if __name__ == "__main__":
    unittest.main()
