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
        for part in ("slices", "high", "steps"):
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


if __name__ == "__main__":
    unittest.main()
