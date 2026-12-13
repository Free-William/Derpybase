"""Tests for the tabletop module. Run: python -m unittest modules/tabletop/test_tabletop.py"""
import csv
import os
import random
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tabletop as tt  # noqa: E402


class Rows(unittest.TestCase):
    def setUp(self):
        self.t = tt.load()

    def test_checks_clean(self):
        bad = {k: v for k, v in tt.check(self.t).items() if v}
        self.assertEqual(bad, {})

    def test_mutants_all_caught(self):
        # M09 Plant-the-Mutant: every deliberate break in rows/mutants.csv is caught by its named check.
        self.assertEqual(tt.mutants(), [])

    def test_every_check_has_a_mutant(self):
        caught = {m["caught_by"] for m in self.t["mutants"]}
        untested = {c["check"] for c in self.t["checks"]} - caught
        # Pure reference checks on fixed vocabularies are allowed to go untested only if listed here.
        self.assertLessEqual(untested, {"C1", "C3", "C14", "C15", "C17", "C18"})

    def test_pass_is_free(self):
        # M12 Quiet Porch Light: passing is a plan kind and costs nothing.
        kinds = {k["kind"]: k for k in self.t["plan_kinds"]}
        self.assertEqual(kinds["pass"]["penalty"], "none")

    def test_both_claims_get_the_same_room(self):
        pts = self.t["claim_points"]
        for claim in {c["claim"] for c in self.t["claims"]}:
            self.assertGreaterEqual(sum(p["claim"] == claim and p["side"] == "case" for p in pts), 2)
            self.assertGreaterEqual(sum(p["claim"] == claim and p["side"] == "weakness" for p in pts), 1)

    def test_odalys_build_totals(self):
        dots = {}
        for r in self.t["character_stats"]:
            if r["character"] == "odalys" and r["stat"].startswith("action:"):
                dots[r["stat"]] = dots.get(r["stat"], 0) + int(r["value"])
        self.assertEqual(sum(dots.values()), 7)
        self.assertLessEqual(max(dots.values()), 2)

    def test_same_sound_never_answers_the_same_question(self):
        rows = self.t["dh01_same_sound"]
        self.assertEqual(len({r["sound"] for r in rows}), 1)
        a, b = rows
        self.assertNotEqual(a["answers"], b["answers"])
        self.assertNotEqual(a["can_push"][:3], b["can_push"][:3])

    def test_world_owners_make_final_calls_and_dockets_hold(self):
        t = tt.load()
        t["rulings"][0] = dict(t["rulings"][0], by="gemini")
        self.assertTrue(tt.check(t)["C19"])
        t2 = tt.load()
        t2["dockets"][0] = dict(t2["dockets"][0], status="ruled", owner_ruling="")
        self.assertTrue(tt.check(t2)["C21"])

    def test_clocks_and_hooks_are_grounded(self):
        self.assertGreaterEqual(len(self.t["clocks"]), 3)
        self.assertGreaterEqual(len(self.t["hooks"]), 3)
        t = tt.load()
        t["hooks"][0] = dict(t["hooks"][0], cite_clock="clk-missing")
        self.assertTrue(tt.check(t)["C21"])


class Gazette(unittest.TestCase):
    def test_builds_with_every_section(self):
        t = tt.load()
        page = tt.build(t)
        for s in t["sections"]:
            self.assertIn(f'id="{s["section"]}"', page)
        for c in t["claims"]:
            self.assertIn(c["claim"], page)
        self.assertIn("prefers-reduced-motion", page)
        self.assertIn("AI-made", page)
        self.assertIn("Creative Commons Attribution 3.0", page)
        self.assertNotIn("{tobias}", page)

    def test_twin_world_invariance(self):
        # M06 Twin-World: shuffling every row file must not change a single byte of the paper.
        want = tt.build(tt.load())
        d = tempfile.mkdtemp()
        try:
            rng = random.Random(7)
            for name in os.listdir(tt.ROWS):
                with open(os.path.join(tt.ROWS, name), newline="", encoding="utf-8") as f:
                    rows = list(csv.reader(f))
                head, body = rows[0], rows[1:]
                rng.shuffle(body)
                with open(os.path.join(d, name), "w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerows([head] + body)
            self.assertEqual(tt.build(tt.load(d)), want)
        finally:
            shutil.rmtree(d)

    def test_themes_cover_names(self):
        t = tt.load()
        base, themes = tt._names(t)
        self.assertEqual(themes["tiny-kaiju"]["names"]["odalys"], "Odalyzard")
        self.assertEqual(themes["default"]["names"], base)

    def test_committed_page_is_current(self):
        with open(os.path.join(tt.HERE, "gazette.html"), encoding="utf-8") as f:
            self.assertEqual(f.read(), tt.build(tt.load()), "run: python modules/tabletop/tabletop.py build")

    def test_clocks_dockets_hooks_and_filing_desk_render(self):
        page = tt.build(tt.load())
        self.assertIn("clock-svg", page)
        self.assertIn("DOCKETED", page)
        self.assertIn("Pull into Filing Desk", page)
        self.assertIn('id="desk-copy"', page)


if __name__ == "__main__":
    unittest.main()
