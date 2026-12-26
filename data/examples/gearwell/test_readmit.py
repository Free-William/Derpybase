# SPDX-License-Identifier: Apache-2.0
"""The answer key's 30-day readmission flag: any later episode that opens at a non-psychiatric hospital."""
import datetime as dt
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score
sys.path.pop(0)

FAC = {"H": {"kind": "HOSP"}, "B": {"kind": "HOSP"}, "P": {"kind": "PSY"}}
HOME = dt.date(2024, 1, 5)


def ep(*parts):
    return [{"fac": f, "from": HOME + dt.timedelta(days=d0), "thru": HOME + dt.timedelta(days=d1)} for f, d0, d1 in parts]


class Readmitted(unittest.TestCase):
    def test_cases(self):
        cases = [
            ("acute return day 10", [ep(("B", 10, 13))], True),
            ("acute return day 30", [ep(("B", 30, 33))], True),
            ("acute return day 31", [ep(("B", 31, 33))], False),
            ("acute return then psych transfer", [ep(("B", 10, 13), ("P", 13, 25))], True),
            ("psych stay then acute return day 20", [ep(("P", 3, 8)), ep(("B", 20, 22))], True),
            ("psych stay then acute return day 31", [ep(("P", 3, 8)), ep(("B", 31, 33))], False),
            ("psych stay only", [ep(("P", 3, 8))], False),
            ("nothing later", [], False),
        ]
        for name, later, want in cases:
            with self.subTest(name):
                self.assertEqual(score.readmitted(later, HOME, FAC), want)


if __name__ == "__main__":
    unittest.main()
