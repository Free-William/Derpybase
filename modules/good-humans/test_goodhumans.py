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

    def test_card_carries_the_satire_rules(self):
        c = gh.card(D)
        self.assertIn("## When it's satire", c)
        for r in D["satire"]:
            self.assertIn("[%s] %s." % (r["id"], r["name"]), c)
        self.assertTrue(all(r["source"].startswith("process:") for r in D["satire"]))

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
        for name, text in (("CARD.md", gh.card(D) + "\n"), ("OVERLAP.md", gh.overlap_md(D))):
            with open(os.path.join(HERE, name), encoding="utf-8") as fh:
                self.assertEqual(fh.read(), text, name + " is stale: run goodhumans.py build")

    def test_cli(self):
        self.assertEqual(gh.main(["lint"]), 0)
        f = sorted(glob.glob(os.path.join(HERE, "examples", "C01*.md")))[0]
        self.assertEqual(gh.main(["check", f, "--case", "C01"]), 0)


if __name__ == "__main__":
    unittest.main()
