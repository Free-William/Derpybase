# SPDX-License-Identifier: Apache-2.0
"""Audit 3 (2026-12-26, Antigravity P1-05): the Hearth prompt and verdict() agree, and sft never trains a ladder item."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kin  # noqa: E402


class HearthPromptMatchesVerdict(unittest.TestCase):
    def test_the_words_the_member_is_told_are_the_words_verdict_reads(self):
        for m in kin.R("members"):
            mid = m["member"]
            told = kin.hearth_system(mid)
            # one verdict vocabulary, and only Derpish words (K1)
            self.assertEqual(kin.outside(mid, kin.hearth_handoff()), [], mid)
            self.assertIn(kin.hearth_handoff(), told)
            self.assertIn(kin.hearth_handoff(), kin.instructions(mid))
        for said, want in (("Yes, the row says so.", "confirm"), ("no - the row says Rivet keeps it", "correct"),
                           ("Not in the rows.", "not recorded"), ("CONFIRM: row says so.", "confirm"),
                           ("NOT RECORDED: no row", "not recorded"), ("nothing to say", ""), ("I think yes", "")):
            self.assertEqual(kin.verdict(said), want, said)

    def test_the_prompt_does_not_ask_for_two_shapes(self):
        told = kin.hearth_system("ember-pocket")
        self.assertNotIn("CONFIRM, CORRECT or NOT RECORDED", told)


class LadderStaysOutOfTraining(unittest.TestCase):
    def test_no_rung_prompt_is_trained(self):
        for m in kin.R("members"):
            mid = m["member"]
            trained = {x["messages"][0]["content"] for x in kin.sft(mid)}
            leaked = [it["id"] for it in kin.rungs(mid) if it["prompt"] in trained]
            self.assertEqual(leaked, [], mid)


if __name__ == "__main__":
    unittest.main()
