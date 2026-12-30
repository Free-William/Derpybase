"""Replay every pair of synthetic loans, including simultaneous returns and starts."""
import csv
import itertools
from pathlib import Path
import unittest

import compile as compiler
import derpish


def read(name):
    with (Path(__file__).parent / "examples" / "bike-guard" / name).open(newline="") as f:
        return list(csv.DictReader(f))


class BikeGuard(unittest.TestCase):
    def test_snapshot(self):
        lang = derpish.Language()
        for row in read("programs.csv"):
            key = row["program"], row["scope"]
            self.assertNotIn(key, lang.programs)
            self.assertEqual((row["approval"], row["origin"], row["approved_by"]),
                             ("proposed", "inferred", ""))
            lang.programs[key] = row
            lang.steps[key] = []
        for step in read("steps.csv"):
            lang.steps[step["program"], step["scope"]].append(step)
        for row in read("programs.csv"):
            self.assertFalse(derpish.round_trip(lang, row["program"], row["scope"]))
        for label, ok, why in derpish.check(lang):
            self.assertTrue(ok, (label, why))

        key = "thing list", "business"
        loaded = compiler.load_python(lang, *key, data="sandbox")
        loans = [dict(bike=2, start=s, due=d, back=b) for s in range(1, 4)
                 for d in range(s, 5) for b in [0, *range(s + 1, 6)]]
        held = clear = 0
        for a, b, tick, shop in itertools.product(loans, loans, range(7), ([], [2])):
            job = dict(tick=tick, fleet=[2, 10], loans=[a, b], shop=shop)
            active = [r for r in job["loans"] if tick in range(r["start"], r["back"] or 7)]
            if len(active) == 2:
                held += 1
            else:
                clear += 1
            for result in (loaded(job), derpish.run(lang, *key, {"thing": job}, data="sandbox")):
                if len(active) == 2:
                    self.assertIsInstance(result, derpish.Held, job)
                    self.assertEqual(result.note, "bike out twice", job)
                else:
                    self.assertEqual(result, dict(ready=[10] if active or shop else [2, 10],
                                                 away=[2] if active else [],
                                                 late=[2] if active and tick > active[0]["due"] else []), job)
        self.assertEqual((held, clear), (4798, 15418))
        both = dict(tick=3, fleet=[2, 10], loans=[dict(loans[0], bike=10), loans[0]], shop=[])
        self.assertEqual(loaded(both)["away"], [10, 2])
