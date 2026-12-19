# SPDX-License-Identifier: Apache-2.0
"""Hearth's training data: every part is there, nothing held out leaks into training, and the checker gives the
held set's own answers full marks and a chatty non-answer none."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hearth as H  # noqa: E402


class Hearth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.receipt = H.build(cls.dir)
        cls.train = [json.loads(l) for l in open(os.path.join(cls.dir, "train.jsonl"), encoding="utf-8")]
        cls.held = [json.loads(l) for l in open(os.path.join(cls.dir, "held.jsonl"), encoding="utf-8")]

    def test_every_part_trains_and_is_checked(self):
        for part in ("slices", "voice", "high", "steps"):   # character fills once Selves (PR 313) or box lines land
            self.assertGreater(self.receipt["counts"][part]["train"], 0, part)
            self.assertGreater(self.receipt["counts"][part]["test"], 0, part)

    def test_held_inputs_never_train(self):
        user = lambda e: e["messages"][1]["content"]  # noqa: E731
        self.assertFalse({user(e) for e in self.held} & {user(e) for e in self.train})

    def test_hearth_persona_and_habits_ride_along(self):
        sys_ = self.train[0]["messages"][0]["content"]
        self.assertIn("Your habit:", sys_)
        self.assertTrue(all(e["messages"][0]["content"] == sys_ for e in self.train + self.held))

    def test_checker(self):
        gold = os.path.join(self.dir, "gold.jsonl")
        bad = os.path.join(self.dir, "bad.jsonl")
        with open(gold, "w") as g, open(bad, "w") as b:
            for e in self.held:
                g.write(json.dumps({"answer": e["messages"][-1]["content"]}) + "\n")
                b.write(json.dumps({"answer": "Okay okay! Sure thing."}) + "\n")
        self.assertTrue(all(v["right"] == v["of"] for v in H.check(os.path.join(self.dir, "held.jsonl"), gold).values()))
        self.assertTrue(all(v["right"] == 0 for v in H.check(os.path.join(self.dir, "held.jsonl"), bad).values()))


    def test_flavour_may_vary_but_meaning_may_not(self):
        # Will 2026-12-19: each home leans into its own words; what a step means stays exact
        held = os.path.join(self.dir, "held.jsonl")
        voice = [e for e in self.held if e["check"] == "voice"][:5]
        path = os.path.join(self.dir, "voice-held.jsonl")
        with open(path, "w") as f:
            f.writelines(json.dumps(e) + "\n" for e in voice + voice)
        other = os.path.join(self.dir, "voice-answers.jsonl")
        with open(other, "w") as f:
            for e in voice:   # another opener: flavour differs, meaning kept
                a = e["messages"][-1]["content"]
                a = ("Go go! " + a[len("Okay okay! "):]) if a.startswith("Okay okay! ") else ("Okay okay! " + a[len("Go go! "):])
                f.write(json.dumps({"answer": a}) + "\n")
            for e in voice:   # a name swapped under the flavour: meaning lost
                f.write(json.dumps({"answer": e["messages"][-1]["content"].replace("*", "*x", 1)}) + "\n")
        got = H.check(path, other)
        kinds = {k: v for k, v in got.items() if k.endswith("meaning kept")}
        self.assertEqual(sum(v["right"] for v in kinds.values()), 5)
        self.assertEqual(sum(v["of"] for v in kinds.values()), 10)


    def test_character_lines_must_lean_into_the_home(self):
        H.MID = "wick-pocket"
        try:
            self.assertEqual(H.line_ok("wick-pocket", "Show me the ledger, and I'll check the source again."), [])
            self.assertTrue(H.line_ok("wick-pocket", "Sounds great, happy to help!"))
            self.assertTrue(H.line_ok("wick-pocket", "Show me the ledger: *total* is 42, checked."))
        finally:
            H.MID = "ember-pocket"


if __name__ == "__main__":
    unittest.main()
