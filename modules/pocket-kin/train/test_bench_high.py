# SPDX-License-Identifier: Apache-2.0
"""The English to High Derpish bench scores the gold as right and a pathway with no High words as wrong where High fits."""
import csv
import json
import os
import tempfile
import unittest

import bench_high as B
import translator as TR

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "bench", "high-611", "prompts.jsonl")


class BenchHigh(unittest.TestCase):
    def answers(self, make):
        f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False)
        for line in open(P, encoding="utf-8"):
            r = json.loads(line)
            f.write(json.dumps({"id": r["id"], "answer": make(r["gold"])}) + "\n")
        f.close()
        return B.check(P, f.name)

    def test_gold_right_and_plain_only_not_raised(self):
        self.assertEqual(self.answers(lambda g: g)["all | high right"]["right"], sum(1 for _ in open(P)))

        def flat(g):
            u, h, d = TR.parts_of(g)
            return "Unclear:\n%s\nHigh:\n%s\nDerpish:\n%s" % (u, "\n".join(d), "\n".join(d))
        got = self.answers(flat)
        self.assertEqual(got["all | steps"]["right"], got["all | steps"]["of"])
        self.assertEqual(got["all | high raised"]["right"], got.get("plain | high raised", {}).get("right", 0)
                         + got.get("plain long | high raised", {}).get("right", 0))

    def test_models_are_rows(self):
        rows = list(csv.DictReader(open(os.path.join(HERE, "rows", "local-models.csv"), encoding="utf-8")))
        self.assertTrue({"BEAST", "DERPY"} <= {r["profile"] for r in rows})
        for r in rows:
            self.assertIn(r["status"], ("candidate", "keep", "swapped out"))
            self.assertTrue(r["why"])


if __name__ == "__main__":
    unittest.main()
