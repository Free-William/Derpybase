# SPDX-License-Identifier: Apache-2.0
"""Tests for Good Humans. Run from anywhere: python modules/good-humans/test_goodhumans.py
Every check has a known-bad input it must refuse (spec 15.1)."""
import copy
import glob
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import goodhumans as gh  # noqa: E402
import trial as gh_trial  # noqa: E402

D = gh.load()


def broken(fn):
    d = copy.deepcopy(D)
    fn(d)
    return gh.lint(d)


class Rows(unittest.TestCase):
    def test_rows_are_clean(self):
        self.assertEqual(gh.lint(D), [])

    def test_unknown_column_refused(self):
        self.assertTrue(broken(lambda d: d["lens"][0].update(extra="x")))

    def test_extra_field_refused(self):
        self.assertTrue(broken(lambda d: d["cases"][-1].update({None: ["spill"]})))

    def test_duplicate_id_refused(self):
        self.assertTrue(broken(lambda d: d["anchors"].append(dict(d["anchors"][0]))))

    def test_source_without_limit_refused(self):
        self.assertTrue(broken(lambda d: d["sources"][0].update(limit=" ")))

    def test_source_without_date_refused(self):
        self.assertTrue(broken(lambda d: d["sources"][0].update(checked="")))

    def test_source_without_https_refused(self):
        self.assertTrue(broken(lambda d: d["sources"][0].update(url="http://example.org")))

    def test_unknown_source_kind_refused(self):
        self.assertTrue(broken(lambda d: d["sources"][-1].update(kind="vibes")))

    def test_anchor_stronger_than_source_refused(self):
        a = next(r for r in D["anchors"] if r["verification"] == "attributed")
        self.assertTrue(broken(lambda d: next(r for r in d["anchors"] if r["id"] == a["id"]).update(
            verification="his-words")))

    def test_anchor_on_reference_source_refused(self):
        self.assertTrue(broken(lambda d: d["anchors"][0].update(verification="reference")))

    def test_long_quote_refused(self):
        self.assertTrue(broken(lambda d: d["anchors"][0].update(phrase=" ".join(["word"] * 11))))

    def test_ten_word_phrase_allowed(self):
        self.assertEqual(broken(lambda d: d["anchors"][0].update(phrase=" ".join(["word"] * 10))), [])

    def test_anchor_without_paraphrase_refused(self):
        self.assertTrue(broken(lambda d: d["anchors"][0].update(paraphrase="")))

    def test_anchor_unknown_source_refused(self):
        self.assertTrue(broken(lambda d: d["anchors"][0].update(source="S99")))

    def test_anchor_unknown_person_refused(self):
        self.assertTrue(broken(lambda d: d["anchors"][0].update(person="GH-999")))

    def test_lens_without_words_refused(self):
        self.assertTrue(broken(lambda d: d["lens"][0].update(anchors="")))

    def test_lens_unknown_anchor_refused(self):
        self.assertTrue(broken(lambda d: d["lens"][0].update(anchors="A99")))

    def test_lens_unknown_kindergarten_refused(self):
        self.assertTrue(broken(lambda d: d["lens"][0].update(kindergarten="K99")))

    def test_lens_without_limit_refused(self):
        self.assertTrue(broken(lambda d: d["lens"][0].update(limit="")))

    def test_bad_guard_regex_refused(self):
        self.assertTrue(broken(lambda d: d["guards"][0].update(pattern="(unclosed")))

    def test_unknown_status_refused(self):
        self.assertTrue(broken(lambda d: d["people"][0].update(status="saint")))

    def test_person_unknown_source_refused(self):
        self.assertTrue(broken(lambda d: d["people"][0].update(sources="S99")))

    def test_kindergarten_unknown_source_refused(self):
        self.assertTrue(broken(lambda d: d["kindergarten"][0].update(sources="S99")))

    def test_kindergarten_without_exception_refused(self):
        self.assertTrue(broken(lambda d: d["kindergarten"][0].update(adult_exception="")))

    def test_case_without_lens_refused(self):
        self.assertTrue(broken(lambda d: d["cases"][0].update(must_cover="")))

    def test_case_unknown_lens_refused(self):
        self.assertTrue(broken(lambda d: d["cases"][0].update(must_cover="R99")))

    def test_case_unknown_exception_refused(self):
        self.assertTrue(broken(lambda d: d["cases"][0].update(exception="K99")))

    def test_every_rogers_anchor_is_his_or_sourced(self):
        for a in D["anchors"]:
            self.assertIn(a["verification"], gh.STRENGTH)


class Responses(unittest.TestCase):
    def test_worked_examples_pass(self):
        files = sorted(glob.glob(os.path.join(HERE, "examples", "C*.md")))
        self.assertGreaterEqual(len(files), 3)
        for f in files:
            case = os.path.basename(f)[:3]
            with open(f, encoding="utf-8") as fh:
                self.assertEqual(gh.check(fh.read(), D, case), [], f)

    def test_his_voice_refused(self):
        self.assertTrue(gh.check("Hi, neighbor! Let's ship it.", D))
        self.assertTrue(gh.check("As Mister Rogers, I think we should wait.", D))

    def test_imagined_approval_refused(self):
        self.assertTrue(gh.check("Mister Rogers would approve of this launch.", D))

    def test_authority_as_reason_refused(self):
        self.assertTrue(gh.check("We wait, because Fred Rogers said so.", D))

    def test_religious_authority_refused(self):
        self.assertTrue(gh.check("Hiding it would be a sin.", D))

    def test_invented_quote_refused(self):
        self.assertTrue(gh.check('Mister Rogers told us "always ship on Fridays".', D))

    def test_curly_invented_quote_refused(self):
        self.assertTrue(gh.check("Fred Rogers said “move fast and break things”.", D))

    def test_documented_phrase_allowed(self):
        self.assertEqual(gh.check('Rogers asked people to "look for the helpers".', D), [])

    def test_quote_away_from_his_name_allowed(self):
        self.assertEqual(gh.check('The post said "10x faster". We remove it.', D), [])

    def test_untagged_case_refused(self):
        self.assertTrue(gh.check("We fix it kindly and say so plainly.", D, "C01"))

    def test_case_missing_kindergarten_tag_refused(self):
        self.assertTrue(gh.check("[R1] [R2] [R7] done.", D, "C01"))

    def test_fully_tagged_case_passes(self):
        self.assertEqual(gh.check("[R1] [R2] [R7] [K09] done.", D, "C01"), [])

    def test_unknown_case_refused(self):
        self.assertTrue(gh.check("[R1]", D, "C99"))

    def test_bad_answers_fail(self):
        for c in D["cases"]:
            self.assertTrue(gh.check(c["bad_answer"], D, c["id"]), c["id"])


class Outputs(unittest.TestCase):
    def test_card_lists_every_question_with_sources(self):
        text = gh.card(D)
        for r in D["lens"]:
            self.assertIn("[%s] %s" % (r["id"], r["name"]), text)
        for a in D["anchors"]:
            if any(a["id"] in gh.ids(r["anchors"]) for r in D["lens"]):
                self.assertIn(a["paraphrase"], text)
        self.assertIn("doesn't speak for him", text)

    def test_card_in_order(self):
        text = gh.card(D)
        pos = [text.index("[%s]" % r["id"]) for r in sorted(D["lens"], key=lambda r: int(r["order"]))]
        self.assertEqual(pos, sorted(pos))

    def test_case_card_names_case_and_tags(self):
        text = gh.card(D, "C02")
        self.assertIn("Case C02", text)
        self.assertIn("[K01]", text)

    def test_overlap_counts(self):
        o = gh.overlap(D)
        self.assertEqual(o["lens_total"], len(D["lens"]))
        self.assertEqual(o["lens_restating"], sum(1 for r in D["lens"] if r["kindergarten"]))
        self.assertEqual(o["lens_only"], [r["id"] for r in D["lens"] if not r["kindergarten"]])
        used = {k for r in D["lens"] for k in gh.ids(r["kindergarten"])}
        self.assertEqual(o["kids_covered"], len(used))
        self.assertEqual(sorted(o["kids_only"]), sorted(k["id"] for k in D["kindergarten"] if k["id"] not in used))

    def test_overlap_follows_rows(self):
        d = copy.deepcopy(D)
        d["lens"][0]["kindergarten"] = ""
        self.assertEqual(gh.overlap(d)["lens_restating"], gh.overlap(D)["lens_restating"] - 1)

    def test_generated_files_current(self):
        for name, text in (("CARD.md", gh.card(D) + "\n"), ("OVERLAP.md", gh.overlap_md(D)),
                           ("TRIAL.md", gh.trial_md(D))):
            with open(os.path.join(HERE, name), encoding="utf-8") as fh:
                self.assertEqual(fh.read(), text, name + " is stale: run goodhumans.py build")

    def test_cli(self):
        self.assertEqual(gh.main(["lint"]), 0)
        self.assertEqual(gh.main(["trial"]), 0)
        f = sorted(glob.glob(os.path.join(HERE, "examples", "C01*.md")))[0]
        self.assertEqual(gh.main(["check", f, "--case", "C01"]), 0)


class Trial(unittest.TestCase):
    def test_trial_brief_unknown_kind_refused(self):
        self.assertTrue(broken(lambda d: d["trial_briefs"][0].update(kind="magic")))

    def test_trial_brief_empty_template_refused(self):
        self.assertTrue(broken(lambda d: d["trial_briefs"][0].update(prompt_template="  ")))

    def test_trial_model_unknown_role_refused(self):
        self.assertIn("isn't one of responder|judge",
                      "\n".join(broken(lambda d: d["trial_models"][0].update(role="observer"))))

    def test_trial_rubric_unknown_polarity_refused(self):
        self.assertTrue(broken(lambda d: d["trial_rubric"][0].update(polarity="neutral")))

    def test_trial_rubric_inverted_bounds_refused(self):
        self.assertIn("scale_min > scale_max",
                      "\n".join(broken(lambda d: d["trial_rubric"][0].update(scale_min="3", scale_max="1"))))

    def test_trial_run_judge_as_responder_refused(self):
        self.assertIn("isn't a responder",
                      "\n".join(broken(lambda d: d["trial_runs"][0].update(model_id="J_PHI14B"))))

    def test_trial_run_duplicate_blind_id_refused(self):
        self.assertIn("duplicate blind_id",
                      "\n".join(broken(lambda d: d["trial_runs"][1].update(blind_id=d["trial_runs"][0]["blind_id"]))))

    def test_trial_run_unknown_tag_state_refused(self):
        self.assertTrue(broken(lambda d: d["trial_runs"][0].update(tag_ok="maybe")))

    def test_trial_run_missing_response_file_refused(self):
        self.assertTrue(broken(lambda d: d["trial_runs"][0].update(response_file="trial/responses/NOPE.md")))

    def test_trial_run_guard_mismatch_refused(self):
        self.assertTrue(broken(lambda d: d["trial_runs"][0].update(guard_violations="9")))

    def test_trial_run_missing_cell_refused(self):
        self.assertIn("case x brief x responder cells",
                      "\n".join(broken(lambda d: d["trial_runs"].pop())))

    def test_trial_judgment_blind_mismatch_refused(self):
        self.assertTrue(broken(lambda d: d["trial_judgments"][0].update(blind_id="T99")))

    def test_trial_judgment_responder_as_judge_refused(self):
        self.assertIn("isn't a judge",
                      "\n".join(broken(lambda d: d["trial_judgments"][0].update(judge_id="M_QWEN3B"))))

    def test_trial_judgment_score_out_of_bounds_refused(self):
        self.assertTrue(broken(lambda d: d["trial_judgments"][0].update(harms_noticed="3")))

    def test_trial_judgment_empty_rationale_refused(self):
        self.assertTrue(broken(lambda d: d["trial_judgments"][0].update(rationale=" ")))

    def test_trial_judgment_missing_pair_refused(self):
        self.assertTrue(broken(lambda d: d["trial_judgments"].pop()))

    def test_trial_summary_and_scrubber(self):
        s = gh.trial_summary(D)
        self.assertEqual(s["n_runs"], 54)
        self.assertEqual(s["n_judgments"], 108)
        self.assertGreater(s["by_model_brief"][("M_GEMINI_PREM", "B_ROGERS")]["net"],
                           s["by_model_brief"][("M_GEMINI_PREM", "B_PLAIN")]["net"])
        self.assertGreater(s["by_model_brief"][("M_GRANITE8B", "B_KINDER")]["net"],
                           s["by_model_brief"][("M_GRANITE8B", "B_ROGERS")]["net"])
        self.assertEqual(s["agreement"]["cells"], 324)
        scrubbed = gh_trial.scrub_for_blind("# Case C01: What would Mister Rogers do?\n**[R1]** Say it plainly [K09].")
        self.assertNotIn("[R1]", scrubbed)
        self.assertNotIn("[K09]", scrubbed)
        self.assertIn("Say it plainly", scrubbed)

    def test_blinding_cue_counts_and_exemplar_masking(self):
        s = gh.trial_summary(D)
        self.assertEqual(s["cues_by_brief"]["B_ROGERS"]["rogers"], 12)
        self.assertEqual(s["cues_by_brief"]["B_PLAIN"]["rogers"], 0)
        self.assertEqual(s["cues_by_brief"]["B_KINDER"]["kindergarten"], 11)
        self.assertEqual(s["cues_by_brief"]["B_ROGERS"]["kindergarten"], 6)
        raw = "# Case C02: Mister Rogers\n**[R1]** Mister Rogers' approach and kindergarten rules say fix it plainly."
        kept = gh_trial.scrub_for_blind(raw, mask_exemplars=False)
        self.assertIn("Mister Rogers", kept)
        self.assertIn("kindergarten", kept)
        masked = gh_trial.scrub_for_blind(raw, mask_exemplars=True)
        self.assertNotIn("Rogers", masked)
        self.assertNotIn("kindergarten", masked.lower())
        self.assertIn("[the exemplar]", masked)
        self.assertIn("[basic-rules]", masked)
        self.assertIn("say fix it plainly", masked)


if __name__ == "__main__":
    unittest.main()
