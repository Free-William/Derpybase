# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for claims.py: the real why-hard claims pass with their stops, the rules make check rows, and planted bad
rows and mutants are caught."""
import copy
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import claims  # noqa: E402

DATA = claims.load()
README = "modules/timelines/why-hard/README.md"


def claim(**kw):
    base = {"claim": "T1", "set": "test", "text": "planted", "where": README,
            "quote": "Three roots hold 96.6%", "stakes_kind": "finding", "made_by": "anthropic"}
    base.update(kw)
    return base


def fresh(*planted):
    d = copy.deepcopy(DATA)
    d["claims"].extend(planted)
    return d


def codes(d, stops=True):
    return {c for c, _, _ in claims.check(d, stops=stops)}


class RealSet(unittest.TestCase):
    def test_real_set_passes_with_its_stops(self):
        self.assertEqual(claims.check(copy.deepcopy(DATA), stops=True), [])

    def test_check_counts_the_unchecked_and_fails_on_any(self):
        d = copy.deepcopy(DATA)
        self.assertEqual(claims.unchecked(d), [("WH17", "other-family"), ("WH18", "other-family"),
                                               ("WH19", "other-family")])
        self.assertEqual(codes(d, stops=False), {"CL9"})

    def test_every_number_reproduces_from_its_rows(self):
        out = claims.reproduce(copy.deepcopy(DATA))
        self.assertEqual(len({o[0] for o in out}), 16)  # one result per reproduction check row; 16 recipes
        self.assertEqual([o for o in out if o[1] != o[2]], [])

    def test_plan_on_the_real_set_adds_nothing(self):
        self.assertEqual(claims.plan(copy.deepcopy(DATA)), [])

    def test_the_three_refusals_are_verdict_rows_with_reasons(self):
        rows = [c for c in DATA["checks"] if c["verdict"] == "refused"]
        openai_rows = [c for c in rows if c["checked_by"] == "openai"]
        self.assertEqual([(c["claim"], c["checked_by"]) for c in openai_rows],
                         [("WH17", "openai"), ("WH18", "openai"), ("WH19", "openai")])
        self.assertTrue(all("Codex" in c["evidence"] for c in openai_rows))
        self.assertTrue(all(c["evidence"].strip() for c in rows))
        self.assertTrue(all("refused" in s["why"].lower() for s in DATA["stops"]))

    def test_the_aside_needs_no_check(self):
        wh20 = next(c for c in DATA["claims"] if c["claim"] == "WH20")
        self.assertEqual(claims.needs_for(wh20, DATA), [])


class Rules(unittest.TestCase):
    def test_planted_high_stakes_claim_gets_a_pending_other_family_row(self):
        d = fresh(claim())
        self.assertIn("CL4", codes(d))
        new = claims.plan(d, today="2026-12-25")
        self.assertEqual([(r["claim"], r["need"], r["refuse_family"], r["verdict"]) for r in new],
                         [("T1", "other-family", "anthropic", "pending")])
        self.assertIn(("T1", "other-family"), claims.unchecked(d))
        self.assertEqual(codes(d), {"CL9"})

    def test_same_family_check_is_refused(self):
        d = fresh(claim())
        claims.plan(d)
        with self.assertRaisesRegex(ValueError, "refused: anthropic made T1"):
            claims.sign(d, "T1", "other-family", "anthropic", "stands", "read it")
        self.assertIn(("T1", "other-family"), claims.unchecked(d))

    def test_a_tool_cannot_sign_a_judgement(self):
        d = fresh(claim())
        claims.plan(d)
        with self.assertRaisesRegex(ValueError, "checker of kind"):
            claims.sign(d, "T1", "other-family", "tool", "stands", "ran")

    def test_another_family_closes_it(self):
        d = fresh(claim())
        claims.plan(d)
        claims.sign(d, "T1", "other-family", "openai", "stands", "Codex review, link")
        self.assertNotIn(("T1", "other-family"), claims.unchecked(d))
        self.assertEqual(codes(d), set())

    def test_a_second_verdict_is_a_new_row_and_a_disagreement_stays_open(self):
        d = fresh(claim())
        claims.plan(d)
        first = claims.sign(d, "T1", "other-family", "openai", "stands", "Codex review")
        n = len(d["checks"])
        second = claims.sign(d, "T1", "other-family", "google", "wrong", "Gemini review")
        self.assertEqual(len(d["checks"]), n + 1)
        self.assertEqual((first["checked_by"], first["verdict"]), ("openai", "stands"))
        self.assertNotEqual(first["check"], second["check"])
        self.assertIn(("T1", "other-family"), claims.unchecked(d))

    def test_a_refusal_keeps_the_claim_unchecked_and_a_later_stands_does_not_erase_it(self):
        d = copy.deepcopy(DATA)
        n = len(d["checks"])
        claims.sign(d, "WH17", "other-family", "google", "stands", "Gemini review")
        self.assertEqual(len(d["checks"]), n + 1)
        k17 = next(c for c in d["checks"] if c["check"] == "K17")
        self.assertEqual(k17["verdict"], "refused")
        self.assertIn(("WH17", "other-family"), claims.unchecked(d))

    def test_a_number_without_a_recipe_fails(self):
        d = fresh(claim(claim="T5", stakes_kind="number-in-docs", quote="21,073 host lines"))
        claims.plan(d)
        self.assertIn("CL8", codes(d))

    def test_duplicate_ids_fail(self):
        d = copy.deepcopy(DATA)
        d["claims"].append(dict(d["claims"][0]))
        self.assertIn("CL11", codes(d))
        d = copy.deepcopy(DATA)
        d["checks"].append(dict(d["checks"][0], verdict="pending", checked_by="", evidence=""))
        self.assertIn("CL11", codes(d))

    def test_low_stakes_claims_need_none(self):
        d = fresh(claim(claim="T2", stakes_kind="label"), claim(claim="T3", stakes_kind="aside"))
        self.assertEqual(claims.plan(d), [])
        self.assertEqual(codes(d), set())

    def test_security_needs_two_checks(self):
        d = fresh(claim(stakes_kind="security"))
        self.assertEqual(sorted(r["need"] for r in claims.plan(d)), ["other-family", "reproduction"])

    def test_a_wrong_number_is_caught_by_its_recipe(self):
        d = fresh(claim(claim="T4", stakes_kind="number-in-docs", quote="21,073 host lines"))
        d["reproduce"].append({"claim": "T4", "op": "count", "file": "modules/timelines/why-hard/rows/gaps.csv",
                               "column": "", "where_column": "", "where_value": "", "expect": "16", "why": "x"})
        claims.plan(d)
        claims.reproduce(d)
        self.assertIn("CL7", codes(d))


class Mutants(unittest.TestCase):
    def test_threshold_row_removed(self):
        d = fresh(claim())
        d["policy"] = [r for r in d["policy"] if r["key"] != "threshold"]
        self.assertEqual(claims.plan(d), [])
        self.assertIn("CL1", codes(d))

    def test_same_family_written_straight_into_checks(self):
        d = fresh(claim())
        claims.plan(d)
        d["checks"][-1].update(checked_by="anthropic", verdict="stands", evidence="self")
        self.assertIn("CL6", codes(d))

    def test_check_row_deleted(self):
        d = copy.deepcopy(DATA)
        d["checks"] = [c for c in d["checks"] if c["claim"] != "WH01"]
        self.assertIn("CL4", codes(d))

    def test_stale_number_no_longer_reproduces(self):
        d = copy.deepcopy(DATA)
        next(r for r in d["reproduce"] if r["claim"] == "WH05")["expect"] = "18"
        self.assertIn("CL8", codes(d))

    def test_doc_changed_under_the_claim(self):
        d = copy.deepcopy(DATA)
        d["claims"][0]["quote"] = "21,074 host lines"
        self.assertIn("CL10", codes(d))

    def test_rule_without_why(self):
        d = copy.deepcopy(DATA)
        d["stakes"][0]["why"] = ""
        self.assertIn("CL2", codes(d))

    def test_unknown_stakes_kind(self):
        self.assertIn("CL3", codes(fresh(claim(stakes_kind="vibes"))))

    def test_stop_for_a_closed_check(self):
        d = copy.deepcopy(DATA)
        d["stops"].append({"claim": "WH01", "need": "reproduction", "left": "x", "why": "x"})
        self.assertIn("CL9", codes(d))

    def test_overwriting_sign_is_killed(self):
        """Mutant: sign writes over the check's existing row (the old behaviour). The refusal K17 vanishes and WH17
        reads as checked, so the append-only test fails under it."""
        def overwrite(d, claim, need, family, verdict, evidence, today=None):
            row = next(c for c in d["checks"] if c["claim"] == claim and c["need"] == need)
            row.update(checked_by=family, verdict=verdict, evidence=evidence, date=today or "2026-12-25")
            return row
        with mock.patch.object(claims, "sign", overwrite):
            with self.assertRaises(AssertionError):
                Rules("test_a_refusal_keeps_the_claim_unchecked_and_a_later_stands_does_not_erase_it") \
                    .test_a_refusal_keeps_the_claim_unchecked_and_a_later_stands_does_not_erase_it()

    def test_stands_added_beside_a_refusal(self):
        """Mutant: a stands row hand-added beside a refusal. The refusal still holds the claim open."""
        d = copy.deepcopy(DATA)
        d["checks"].append(dict(next(c for c in d["checks"] if c["check"] == "K17"), check="K99", verdict="stands",
                                checked_by="google", evidence="x"))
        self.assertIn(("WH17", "other-family"), claims.unchecked(d))
        self.assertEqual(codes(d), set())

    def test_recipe_deleted(self):
        d = copy.deepcopy(DATA)
        d["reproduce"] = [r for r in d["reproduce"] if r["claim"] != "WH05"]
        self.assertIn("CL8", codes(d))

    def test_tool_signed_without_a_recipe(self):
        d = fresh(claim(claim="T6", stakes_kind="number-in-docs", quote="21,073 host lines"))
        claims.plan(d)
        d["checks"][-1].update(checked_by="tool", verdict="stands", evidence="trust me")
        self.assertIn("CL8", codes(d))

    def test_duplicate_claim_id(self):
        d = copy.deepcopy(DATA)
        d["claims"].append(dict(d["claims"][5], text="a second claim under the same id"))
        self.assertIn("CL11", codes(d))

    def test_duplicate_check_id(self):
        d = copy.deepcopy(DATA)
        d["checks"][1]["check"] = d["checks"][0]["check"]
        self.assertIn("CL11", codes(d))

    def test_unlisted_unchecked_claim(self):
        d = fresh(claim())
        claims.plan(d)
        self.assertIn("CL9", codes(d))


if __name__ == "__main__":
    unittest.main()
