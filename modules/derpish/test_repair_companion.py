"""Integer revisions and signed part quantities with unit prices in cents."""
from itertools import permutations
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compile as compiler
import derpish as d


class Repairs(unittest.TestCase):
    def test_shop(self):
        lang = d.Language(packs=["repair-shop"])

        def engines(name):
            key = name, "business/repair shop"
            return (lambda rows: d.run(lang, *key, dict(rows=rows), data="sandbox"),
                    compiler.load_python(lang, *key))

        events = [dict(job=j, revision=v, state=s) for j, v, s in [
            ("A", 2, "closed"), ("A", 10, "open"), ("B", 1, "closed"),
            ("B", 1, "closed"), ("C", 3, "open"), ("C", 3, "closed")]]
        for state in engines("shop checked state"):
            self.assertEqual(state([]), {})
            for order in permutations(events):
                result = state(list(order))
                self.assertEqual((result["A"], result["B"]), ("open", "closed"))
                self.assertIsInstance(result["C"], d.Held)
                self.assertEqual(result["C"].note, "conflicting latest states")
        parts = [dict(job=j, qty=q, cents=c) for j, q, c in [
            ("A", 2, 125), ("A", -1, 125), ("B", 3, 99), ("B", 1, 0)]]
        for bill in engines("shop repair bill"):
            self.assertEqual(bill([]), {})
            for order in permutations(parts):
                self.assertEqual(bill(list(order)), {"A": 125, "B": 297})
