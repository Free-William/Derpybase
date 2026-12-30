"""Compare the proposed deadline example with a unit-by-unit FIFO queue."""
import csv
from datetime import date, timedelta
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compile as compiler
import derpish as d


def rows(name):
    with (Path(__file__).parent / "examples" / "fifo-deadlines" / name).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


class Deadlines(unittest.TestCase):
    def test_fifo(self):
        lang = d.Language()
        for row in rows("programs.csv"):
            key = row["program"], row["scope"]
            self.assertNotIn(key, lang.programs)
            lang.programs[key] = row
            lang.steps[key] = []
        for row in rows("steps.csv"):
            lang.steps[row["program"], row["scope"]].append(row)
        for label, ok, why in d.check(lang):
            self.assertTrue(ok, (label, why))
        for row in rows("programs.csv"):
            self.assertFalse(d.round_trip(lang, row["program"], row["scope"]))
        key = "late units", "business"
        ns = {}
        exec(compiler.to_python(lang, *key, data="sandbox"), ns)
        runs = [lambda a: d.run(lang, *key, {"a": a}, data="sandbox"),
                compiler.load_python(lang, *key, data="sandbox"), ns["answer"]]
        close = date(2024, 3, 1)

        def check(seq, expected):
            events = [dict(units=u, due=close + timedelta(days=t)) for u, t in seq]
            for run in runs:
                result = run(dict(close=close, events=events))
                self.assertIs(type(result), int)
                self.assertEqual(result, expected, seq)

        for case in rows("cases.csv"):
            seq = [tuple(map(int, pair.split())) for pair in case["events"].split("|")]
            check(seq, int(case["late"]))
        choices = [(0, 0), (1, 0), (3, 0)] + list(product([-1, -3], [-1, 0, 4]))
        misses = 0
        for size in range(5):
            for seq in product(choices, repeat=size):
                demand = [due for u, due in seq for _ in range(-u)]
                supply = sum(max(u, 0) for u, _ in seq)
                late = sum(day < 0 for day in demand[supply:])
                check(seq, late)
                misses += late != max(0, sum(day < 0 for day in demand) - supply)
        self.assertEqual(misses, 878)


if __name__ == "__main__":
    unittest.main()
