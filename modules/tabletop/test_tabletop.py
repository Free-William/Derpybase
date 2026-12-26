"""Tests for the tabletop module. Run: python -m unittest modules/tabletop/test_tabletop.py"""
import copy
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

    def test_c11_rejects_negative_dot_cancellation(self):
        # Split negative cancellation: +2/+2/-2 sums to 2 free dots (4 added) and keeps every rating <= 2.
        t = copy.deepcopy(self.t)
        for r in t["character_stats"]:
            if r["stat"] in ("action:sway", "action:finesse"):
                r["value"] = "2"
        t["character_stats"].append({
            "character": "odalys", "stat": "action:hunt", "value": "-2", "source": "free", "house": "no",
        })
        c11 = tt.check(t)["C11"]
        self.assertTrue(any("action:hunt" in m and "invalid dot value" in m for m in c11), c11)
        self.assertTrue(any("6 added dots" in m for m in c11), c11)

        # Same-action negative cancellation: +4/-2 on action:sway sums to rating 2 and 4 added.
        t2 = copy.deepcopy(self.t)
        t2["character_stats"] = [r for r in t2["character_stats"] if r["stat"] != "action:finesse"]
        for r in t2["character_stats"]:
            if r["stat"] == "action:sway":
                r["value"] = "4"
        t2["character_stats"].append({
            "character": "odalys", "stat": "action:sway", "value": "-2", "source": "free", "house": "no",
        })
        c11_2 = tt.check(t2)["C11"]
        self.assertTrue(any("invalid dot value" in m for m in c11_2), c11_2)
        self.assertTrue(any("action:sway at 4" in m for m in c11_2), c11_2)

    def test_c11_rejects_zero_and_malformed_dots(self):
        # Zero dot row must fail even when all totals remain valid.
        t0 = copy.deepcopy(self.t)
        t0["character_stats"].append({
            "character": "odalys", "stat": "action:hunt", "value": "0", "source": "free", "house": "no",
        })
        c11_0 = tt.check(t0)["C11"]
        self.assertTrue(any("action:hunt" in m and "invalid dot value" in m for m in c11_0), c11_0)

        # Non-integer, float, signed, blank, padded, and Unicode digits must fail cleanly without ValueError.
        for bad_val in ("-1", "1.5", "abc", "", " 1 ", "+1", "\u0661"):
            t = copy.deepcopy(self.t)
            for r in t["character_stats"]:
                if r["stat"] == "action:sway":
                    r["value"] = bad_val
            c11 = tt.check(t)["C11"]
            self.assertTrue(any("invalid dot value" in m for m in c11), (bad_val, c11))

    def test_c11_catches_zero_row_fitd_player(self):
        # Promoting a 0-row FitD NPC to role=player must fail C11.
        t = copy.deepcopy(self.t)
        for r in t["characters"]:
            if r["character"] == "tobias":
                r["role"] = "player"
        c11 = tt.check(t)["C11"]
        self.assertTrue(any(m.startswith("tobias: 0 playbook dots") for m in c11), c11)

        # Deleting all stat rows for odalys must also fail C11.
        t2 = copy.deepcopy(self.t)
        t2["character_stats"] = [r for r in t2["character_stats"] if r["character"] != "odalys"]
        c11_2 = tt.check(t2)["C11"]
        self.assertTrue(any(m.startswith("odalys: 0 playbook dots") for m in c11_2), c11_2)

        # Non-FitD player characters (e.g. nell in daggerheart) are not flagged by C11.
        self.assertEqual(tt.check(self.t)["C11"], [])

    def test_c11_rejects_disallowed_dot_sources_and_excludes_from_totals(self):
        for bad_src in ("cheat", "", " free "):
            t = copy.deepcopy(self.t)
            for r in t["character_stats"]:
                if r["stat"] == "action:sway":
                    r["source"] = bad_src
            c11 = tt.check(t)["C11"]
            self.assertTrue(any("disallowed dot source" in m for m in c11), (bad_src, c11))
            self.assertTrue(any("3 added dots, needs 4" in m for m in c11), (bad_src, c11))

    def test_c11_rejects_unknown_action_even_with_bad_value(self):
        t = copy.deepcopy(self.t)
        t["character_stats"].append({
            "character": "odalys", "stat": "action:fly", "value": "abc", "source": "free", "house": "no",
        })
        c11 = tt.check(t)["C11"]
        self.assertTrue(any("action:fly is not an action" in m for m in c11), c11)
        self.assertTrue(any("action:fly has invalid dot value" in m for m in c11), c11)

    def test_c4_rejects_impossible_malformed_and_blank_dates(self):
        bad_dates = (
            "2026-02-30", "2026-02-29", "1900-02-29", "2026-13-01",
            "2026-12-1", "20261212", "not-a-date", "", "   ", "2026-12-12 ",
            "\u0662\u0660\u0662\u0666-\u0661\u0662-\u0661\u0662",
        )
        for bad in bad_dates:
            t = copy.deepcopy(self.t)
            t["turns"][0]["opens"] = bad
            c4 = tt.check(t)["C4"]
            self.assertTrue(any("not a valid YYYY-MM-DD date" in m for m in c4), (bad, c4))

    def test_c4_accepts_valid_leap_years_and_enforces_order(self):
        for leap_day, next_day, post_day in (
            ("2024-02-29", "2024-03-01", "2024-03-02"),
            ("2000-02-29", "2000-03-01", "2000-03-02"),
        ):
            t = copy.deepcopy(self.t)
            t["turns"][0].update(opens=leap_day, plans_due=next_day, results_by=post_day)
            self.assertEqual(tt.check(t)["C4"], [])

        t_bad = copy.deepcopy(self.t)
        t_bad["turns"][0].update(opens="2024-03-01", plans_due="2024-02-29", results_by="2024-03-02")
        c4 = tt.check(t_bad)["C4"]
        self.assertTrue(any("out of order" in m for m in c4), c4)

    def test_order_non_date_rejects_blank(self):
        t = copy.deepcopy(self.t)
        c = {"table": "turns", "column": "opens|plans_due|results_by", "target": ""}
        t["turns"][0]["opens"] = ""
        res = tt._order(t, c)
        self.assertTrue(any("is empty" in m for m in res), res)

    def test_c19_rejects_orphan_character_stats(self):
        t = copy.deepcopy(self.t)
        t["character_stats"].append({
            "character": "ghost", "stat": "action:sway", "value": "1", "source": "free", "house": "no",
        })
        c19 = tt.check(t)["C19"]
        self.assertTrue(any("ghost" in m for m in c19), c19)

    def test_rules_driven_by_rows(self):
        c4 = next(c for c in self.t["checks"] if c["check"] == "C4")
        self.assertEqual(c4["target"], "date")
        rules = {r["rule"]: r["value"] for r in self.t["build_rules"] if r["system"] == "fitd"}
        self.assertEqual(rules["min_dot_value"], "1")
        self.assertEqual(set(rules["allowed_dot_sources"].split("|")), {"playbook", "heritage", "background", "free"})
        self.assertEqual(set(rules["checked_roles"].split("|")), {"player"})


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


if __name__ == "__main__":
    unittest.main()
