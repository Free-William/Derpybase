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
    def test_retired_without_repeats_gold(self):
        # Keep the frozen answers byte-for-byte as supplied. A core reading
        # must work even when the dialect shelf is unavailable.
        from unittest.mock import patch
        import derpish as dl
        with open(P, encoding="utf-8") as prompts:
            affected = [json.loads(line) for line in prompts if "kept just one time, earliest first" in line]
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "answers.jsonl")
            # check() refuses an answer file that leaves prompts unanswered (audit3 CX-08), so the 21 go with a
            # prompts file of their own
            subset = os.path.join(directory, "prompts.jsonl")
            with open(path, "w", encoding="utf-8") as answers, open(subset, "w", encoding="utf-8") as asked:
                for row in affected[:21]:
                    print(json.dumps({"id": row["id"], "answer": row["gold"]}), file=answers)
                    print(json.dumps(row), file=asked)
            with patch.object(dl, "with_packs_for", side_effect=lambda T, words, **kwargs: (T, [])) as fallback:
                self.assertEqual(B.check(subset, path)["all | high right"], {"of": 21, "right": 21})
                fallback.assert_not_called()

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


    def test_backend_flips_only_on_repeated_wins_with_no_worse_answers(self):
        runs, defs = tempfile.mktemp(), tempfile.mktemp()
        old = B.RUNS, B.DEFAULTS
        B.RUNS, B.DEFAULTS = runs, defs
        try:
            with open(defs, "w") as f:
                f.write("profile,memory_gb,backend,runs,why\n")
            with open(runs, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["at", "profile", "memory_gb", "model", "backend", "answers", "read_tps", "write_tps",
                            "high_right", "gpu_gb", "answers_sha256", "notes"])
                for i in range(3):   # vulkan writes faster on 3 models but answers worse on one: 2 clean wins
                    w.writerow(["2026-12-2%dT00:00:00Z" % i, "DERPY", "32", "m%d" % i, "ollama", 153, 100, 50, 40, "", "", ""])
                    w.writerow(["2026-12-2%dT00:00:01Z" % i, "DERPY", "32", "m%d" % i, "llamacpp-vulkan", 153, 90, 70,
                                30 if i == 0 else 40, "", "", ""])
            self.assertEqual(B.defaults(), [])   # 2 wins of 3: under the 4 the rule asks for
            with open(runs, "a", newline="") as f:
                w = csv.writer(f)
                for i in range(3, 6):
                    w.writerow(["2026-12-2%dT00:00:00Z" % i, "DERPY", "32", "m%d" % i, "ollama", 153, 100, 50, 40, "", "", ""])
                    w.writerow(["2026-12-2%dT00:00:01Z" % i, "DERPY", "32", "m%d" % i, "llamacpp-vulkan", 153, 90, 70, 40, "", "", ""])
            # 5 wins of 6, but m0 answered 10 worse on vulkan: that vetoes the flip while m0 is in the window
            # (audit 3, Codex 09; this test used to expect the flip)
            self.assertEqual(B.defaults(), [])
            with open(runs, "a", newline="") as f:
                w = csv.writer(f)
                w.writerow(["2026-12-26T00:00:00Z", "DERPY", "32", "m6", "ollama", 153, 100, 50, 40, "", "", ""])
                w.writerow(["2026-12-26T00:00:01Z", "DERPY", "32", "m6", "llamacpp-vulkan", 153, 90, 70, 40, "", "", ""])
            got = B.defaults()   # m0 has left the window of 6: six clean wins
            self.assertEqual([(c["to"], c["runs"]) for c in got], [("llamacpp-vulkan", 6)])
        finally:
            B.RUNS, B.DEFAULTS = old


if __name__ == "__main__":
    unittest.main()
