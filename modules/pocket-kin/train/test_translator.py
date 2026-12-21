# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The translator kit: every part trains and is held out, held inputs never train, gold answers score full marks and
wrong ones none, and a step set with renamed steps still counts as the same translation."""
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import translator as TR


class Translator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.receipt = TR.build(cls.dir)
        cls.train = [json.loads(l) for l in open(os.path.join(cls.dir, "train.jsonl"), encoding="utf-8")]
        cls.held = [json.loads(l) for l in open(os.path.join(cls.dir, "held.jsonl"), encoding="utf-8")]

    def test_every_part_trains_and_is_held(self):
        for part, n in self.receipt["counts"].items():
            self.assertGreater(n["train"], 0, part)
            if part != "high":   # High words are vocabulary: all train
                self.assertGreater(n["test"], 0, part)

    def test_held_inputs_never_train(self):
        user = lambda e: e["messages"][1]["content"]  # noqa: E731
        self.assertFalse({user(e) for e in self.held} & {user(e) for e in self.train})

    def test_no_persona(self):
        self.assertTrue(all(e["messages"][0]["content"] == TR.system() for e in self.train + self.held))
        self.assertTrue(TR.system().startswith(TR.SYSTEM))

    def test_writer_habits_ride_in_the_prompt(self):
        import derpish as dl
        for h in dl.habits():
            self.assertIn(h["says"], TR.system())

    def test_checker(self):
        gold, bad = os.path.join(self.dir, "gold.jsonl"), os.path.join(self.dir, "bad.jsonl")
        with open(gold, "w") as g, open(bad, "w") as b:
            for e in self.held:
                g.write(json.dumps({"answer": e["messages"][-1]["content"]}) + "\n")
                b.write(json.dumps({"answer": "1. *x* is *y*."}) + "\n")
        held = os.path.join(self.dir, "held.jsonl")
        self.assertTrue(all(v["right"] == v["of"] for v in TR.check(held, gold).values()))
        self.assertTrue(all(v["right"] == 0 for k, v in TR.check(held, bad).items() if "Pip reads" not in k))

    def test_pack_shapes_ask_the_same_question_with_different_right_answers(self):
        """The contradiction test: one term, its pack on or off, two right answers; and one pack nothing trains on."""
        for shape in TR.SHAPES:
            self.assertGreater(self.receipt["packs"][shape]["unseen"], 0, shape)
            self.assertEqual(self.receipt["packs"][shape]["recall"], self.receipt["packs"]["tagged"]["recall"])
        by = {}
        for c in TR.pack_cases():
            by.setdefault(c["term"], set()).add(c["want"])
        self.assertTrue(all(len(v) >= 2 for v in by.values()))
        tagged = [json.loads(l) for l in open(os.path.join(self.dir, "packs-tagged", "train.jsonl"))]
        self.assertTrue(all(e["messages"][1]["content"].startswith("[packs: ") for e in tagged))
        ctx = [json.loads(l) for l in open(os.path.join(self.dir, "packs-context", "unseen.jsonl"))]
        self.assertTrue(any("- " in e["messages"][1]["content"] for e in ctx))   # an unseen pack arrives as rows
        self.assertTrue(os.path.exists(os.path.join(self.dir, "packs-adapter", "adapters", "ironsworn", "train.jsonl")))

    def test_pathway_high_opens_to_its_plain_part(self):
        """Every pathway's High part opens back to exactly its plain part, and the checker sees a broken one."""
        import derpish as dl
        if not hasattr(dl, "raise_steps"):
            self.skipTest("needs PR 611")
        paths = [e for e in self.train + self.held if e["check"] == "pathway"]
        self.assertGreater(len(paths), 100)
        raised = 0
        for e in paths[:60]:
            want = e["messages"][-1]["content"]
            self.assertTrue(all(TR.check_pathway(want, want).values()))
            u, hi, pl = TR.parts_of(want)
            raised += hi != pl
            broken = "Unclear:\n%s\nHigh:\n%s\nDerpish:\n%s" % (u, "\n".join(hi), "\n".join(pl[:-1]))
            if len(pl) > 1:
                self.assertFalse(TR.check_pathway(broken, want)["pathway steps"])
        self.assertGreater(raised, 0)

    def test_renamed_steps_are_the_same_translation(self):
        e = next(e for e in self.held if e["check"] == "same steps")
        want = e["messages"][-1]["content"]
        got = TR.steps_of(want)
        import re
        names = re.findall(r"^\d+\. \*([^*]+)\*", want, re.M)
        renamed = want
        for i, n in enumerate(names):
            renamed = renamed.replace("*%s*" % n, "*step%d*" % i)
        self.assertEqual(TR.steps_of(renamed), got)


if __name__ == "__main__":
    unittest.main()
