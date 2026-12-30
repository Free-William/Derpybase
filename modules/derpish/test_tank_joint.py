"""Compare the proposed tank check with every ordering of small unit events."""
import os
import sys
import unittest
from itertools import combinations, product

sys.path.insert(0, os.path.dirname(__file__))
import compile as compiler
import derpish as d

KEY = "check tank report", "business/rain tank"
FIELDS = "capacity opening rain demand spill miss closing".split()


def outcomes(capacity, opening, rain, demand):
    for wet in combinations(range(rain + demand), rain):
        level = opening
        spill = miss = 0
        for i in range(rain + demand):
            if i in wet:
                if level == capacity:
                    spill += 1
                else:
                    level += 1
            elif level:
                level -= 1
            else:
                miss += 1
        yield spill, miss, level


class TankCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lang = d.Language(packs=["rain-tank"])
        ns = {}
        exec(compiler.to_python(cls.lang, *KEY, data="sandbox"), ns)
        cls.engines = (lambda row: d.run(cls.lang, *KEY, {"line": row}, data="sandbox"),
                       compiler.load_python(cls.lang, *KEY, data="sandbox"), ns["answer"])

    def compare(self, cases):
        rows = [dict(zip(FIELDS, values)) for values, _ in cases]
        results = compiler.run_sql_rows(self.lang, *KEY, rows, data="sandbox")
        self.assertEqual(len(rows), len(results))
        for row, (_, expected), (value, note) in zip(rows, cases, results):
            if expected is True:
                self.assertEqual((value, note), (1, None), row)
            else:
                self.assertIsNone(value, row)
                self.assertTrue(note, row)
                if isinstance(expected, str):
                    self.assertIn(expected, note, row)
            for engine in self.engines:
                got = engine(row)
                if expected is True:
                    self.assertIs(got, True, row)
                else:
                    self.assertEqual(got.note, note, row)

    def test_reachable_reports(self):
        cases = []
        for c in range(1, 4):
            for o, r, t in product(range(c+1), range(4), range(4)):
                valid = set(outcomes(c, o, r, t))
                for report in product(range(r+2), range(t+2), range(c+2)):
                    cases.append(((c, o, r, t, *report), report in valid))
        self.compare(cases)

    def test_reasons_and_limits(self):
        m = 2**63 - 1
        impossible = (2, 1, 2, 2, 1, 1, 1)
        cases = [(impossible, "cannot reach full and empty"),
                 ((2, 1, 2, 2, 0, 0, 2), "does not balance"),
                 ((2, 1, 1, 0, 1, 0, 1), "too little rain"),
                 ((2, 1, 0, 1, 0, 1, 1), "too few draws"),
                 ((0,)*7, "positive"), ((1, 2, 0, 1, 0, 0, 1), "opening above"),
                 ((m, m, m, m, 0, 0, m), True),
                 ((m, m, m, m, 0, 0, m-1), "does not balance")]
        for i, field in enumerate(FIELDS):
            for bad in (None, "01", 1.5, -1):
                row = list(impossible)
                row[i] = bad
                cases.append((row, field))
        self.compare(cases)
