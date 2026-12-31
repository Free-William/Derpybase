"""Compare the proposed dated wait rows with a queue of individual units."""
import csv
from datetime import date, timedelta
from itertools import product
from pathlib import Path
import unittest

import compile as compiler
import derpish

EXAMPLE = Path(__file__).parent / "examples" / "fifo-days"


def read(name):
    with (EXAMPLE / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def history(changes, gaps):
    day = date(2024, 2, 28)
    rows = []
    for i, units in enumerate(changes):
        if i:
            day += timedelta(days=gaps[i - 1])
        rows.append(dict(day=day, units=units))
    return rows


def queue(rows, newest=False):
    opened = []
    served = stock = 0
    for row in rows:
        day, units = row["day"], row["units"]
        stock += max(units, 0)
        opened.extend([day] * max(-units, 0))
        while stock and opened:
            served += (day - opened.pop(-1 if newest else 0)).days
            stock -= 1
    pending = sum((day - start).days for start in opened)
    return dict(total=served + pending, served=served, pending=pending)


class FifoDays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lang = derpish.Language()
        for row in read("programs.csv"):
            key = row["program"], row["scope"]
            if key in lang.programs:
                raise ValueError(key)
            lang.programs[key] = row
            lang.steps[key] = []
        for step in read("steps.csv"):
            lang.steps[step["program"], step["scope"]].append(step)
        for label, ok, why in derpish.check(lang):
            if not ok:
                raise ValueError((label, why))
        for row in read("programs.csv"):
            if derpish.round_trip(lang, row["program"], row["scope"]):
                raise ValueError(row)
        target = "dated wait", "business"
        namespace = {}
        exec(compiler.to_python(lang, *target, data="sandbox"), namespace)
        cls.paths = [compiler.load_python(lang, *target, data="sandbox"), namespace["answer"],
                     lambda rows: derpish.run(lang, *target, dict(list=rows), data="sandbox")]

    def verify(self, rows, expected):
        for fn in self.paths:
            self.assertEqual(fn(rows), expected, (fn, rows))

    def test_elapsed(self):
        self.verify(history([-2, 2], [2]), dict(total=4, pending=0, served=4))
        self.verify(history([-5, -4, 6], [4, 1]), dict(total=29, pending=3, served=26))
        self.verify(history([-2, 1, -3, 2, 0], [0, 0, 400, 2]),
                    dict(total=1604, pending=804, served=800))
        big = 2**53 + 3
        self.verify(history([-big, big-2], [400]),
                    dict(total=400*big, pending=800, served=400*(big-2)))

    def test_grid(self):
        count = ordinal = lifo = 0
        for n in range(5):
            for changes in product((-3, -1, 0, 1, 3), repeat=n):
                for gaps in product((0, 1, 4), repeat=max(0, n-1)):
                    rows = history(changes, gaps)
                    expected = queue(rows)
                    self.verify(rows, expected)
                    count += 1
                    ordinal += queue(history(changes, [1]*n)) != expected
                    lifo += queue(rows, newest=True) != expected
        self.assertEqual([(r["alternative"], int(r["histories"]), int(r["changed"]))
                          for r in read("findings.csv")],
                         [("one day per row", count, ordinal), ("newest first", count, lifo)])


if __name__ == "__main__":
    unittest.main()
