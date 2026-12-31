"""Normalized judge IDs and integer marks, grouped by entry."""
from itertools import permutations, product
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compile as compiler
import derpish as d


def panel(entry, ids, marks):
    return [dict(entry=entry, judge=j, mark=m) for j, m in zip(ids, marks)]


class Judging(unittest.TestCase):
    def test_panels(self):
        lang = d.Language(packs=["judged-events"])
        key = "checked results", "games/judged events"
        for score in (lambda rows: d.run(lang, *key, dict(rows=rows), data="sandbox"),
                      compiler.load_python(lang, *key, data="sandbox")):
            self.assertEqual(score([]), {})
            for marks in product((0, 2, 9, 10), repeat=5):
                self.assertEqual(score(panel("A", "abcde", marks)),
                                 {"A": sum(sorted(marks)[1:-1])})
            good = panel("B", "abcde", [0, 2, 2, 9, 10])
            for ids in ("abcd", "abcdee", "abcdea", "abcdef", "aabcd", "aabbc"):
                for order in permutations(panel("A", ids, [2] * len(ids))):
                    result = score(list(order) + good)
                    self.assertEqual(result["B"], 13)
                    self.assertIsInstance(result["A"], d.Held)
                    self.assertEqual(result["A"].note, "need five rows and five judges")
