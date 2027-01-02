# SPDX-License-Identifier: Apache-2.0
"""Audit 3 (2026-12-26, Antigravity P0-1 and P1-06): faithful.check reads quotes as matched pairs (an apostrophe is
not a quote), drops punctuation an American writer puts inside the quotes, reads a plain "ID" as the name it copies,
and doesn't read "dimension table" as a role; bench.score_tile never credits an invented field and doesn't fail a
topN that cuts nothing. Planted lies are still caught."""
import csv
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("explain", "fallback"):
    sys.path.insert(0, os.path.join(HERE, d))
import faithful as F  # noqa: E402


def rows(subject):
    with open(os.path.join(HERE, "explain", "sample_proposals.csv"), newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["subject"] == subject]


AGE = rows("column:dim_age_band.age_band")
SEX = rows("column:dim_member.sex")
MEMBER = rows("column:dim_member.member_id")
FK = rows("column:fct_claim.age_band_on_svc")


class Faithful(unittest.TestCase):
    def test_audit_red_case(self):
        # the audit's own case, on both subjects it names
        self.assertEqual(F.check('It\'s in "Age band," with ID member_id.', AGE + MEMBER), (True, []))
        self.assertEqual(F.check('It\'s shown as "Sex," in the "Members" folder.', SEX), (True, []))

    def test_an_apostrophe_never_opens_a_quote(self):
        ok, bad = F.check('It\'s located within the "Members" folder, and the provider\'s name is "Sex".', SEX)
        self.assertEqual((ok, bad), (True, []))

    def test_plain_id_reads_as_the_name_it_copies(self):
        self.assertEqual(F.check("This is the member ID column, a key.", MEMBER), (True, []))

    def test_dimension_table_is_not_a_role(self):
        self.assertEqual(F.check("It links to the dimension table for age bands.", FK), (True, []))

    def test_planted_lies_still_fail(self):
        self.assertFalse(F.check('It\'s shown as "Gender".', SEX)[0])                # invented caption
        self.assertFalse(F.check("'Gender' is the caption.", SEX)[0])                 # single quotes still quote
        self.assertFalse(F.check("It is a dimension.", FK)[0])                          # wrong role is still wrong
        self.assertFalse(F.check("It is the MBR_KEY column.", MEMBER)[0])               # an invented code
        self.assertFalse(F.check("The PK says so.", SEX)[0])                            # a code the rows don't hold


class ScoreTile(unittest.TestCase):
    def setUp(self):
        import bench
        self.B = bench

    def test_invented_field_is_never_right(self):
        want = {"measure": "m1", "by": "d1", "top": ""}
        obj = {"tiles": [{"rows": ["d1"], "vals": ["m1", "made_up"]}]}
        ok, why = self.B.score_tile(obj, want, {"m1", "d1"})
        self.assertFalse(ok)
        self.assertTrue(why.startswith("field not in the list"))

    def test_a_topn_that_cuts_nothing_is_not_a_miss(self):
        want = {"measure": "m1", "by": "season", "top": ""}
        four = {"tiles": [{"rows": ["season"], "vals": ["m1"], "topN": 4}]}
        three = {"tiles": [{"rows": ["season"], "vals": ["m1"], "topN": 3}]}
        ids = {"m1", "season"}
        self.assertEqual(self.B.score_tile(four, want, ids, levels={"season": 4}), (True, ""))
        ok, why = self.B.score_tile(three, want, ids, levels={"season": 4})
        self.assertFalse(ok)
        self.assertIn("topN", why)
        self.assertFalse(self.B.score_tile(four, want, ids)[0])   # unknown level count: still a miss


if __name__ == "__main__":
    unittest.main()
