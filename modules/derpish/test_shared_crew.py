import csv
import itertools
from pathlib import Path
import unittest

import compile as compiler
import derpish


def read(name):
    with (Path(__file__).parent / "examples" / "shared-crew" / name).open(newline="") as f:
        return list(csv.DictReader(f))


class SharedCrew(unittest.TestCase):
    def test_cleanup(self):
        lang = derpish.Language(packs=["booking"])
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

        key = "team list", "calendar/booking"
        loaded = compiler.load_python(lang, *key, data="sandbox")
        namespace = {}
        exec(compiler.to_python(lang, *key, data="sandbox"), namespace)
        paths = [loaded, namespace["answer"],
                 lambda **kw: derpish.run(lang, *key, kw, data="sandbox")]
        visit = dict(room="A", start=0, end=1, crew="X", cleanup=3)
        empty = dict(visit, room="B", start=1, end=2, cleanup=0)
        waived = dict(empty, **{"no cleanup": "yes"})
        for fn in paths:
            for flag in ({}, {"no cleanup": "no"}, {"no cleanup": ""}, {"no cleanup": True}):
                bad = dict(empty, **flag)
                for schedule, proposal in [([], bad), ([bad], visit), ([bad], waived),
                                           ([visit, dict(bad, crew="Y")], visit)]:
                    answer = fn(visits=schedule, first=proposal)
                    self.assertIsInstance(answer, derpish.Held, (fn, schedule, proposal))
                    self.assertIn("zero-minute cleanup", answer.note)
            self.assertEqual(fn(visits=[waived], first=visit), [])
            self.assertEqual(fn(visits=[visit], first=waived), [])
            self.assertIsInstance(fn(visits=[], first=dict(visit, cleanup=-1)), derpish.Held)
            self.assertIsInstance(fn(visits=[dict(visit, cleanup=-1)], first=visit), derpish.Held)

            numbered = dict(visit, crew=0)
            self.assertEqual(fn(visits=[numbered], first=numbered), [numbered])
            positive = dict(visit, **{"no cleanup": "yes"})
            self.assertEqual(fn(visits=[positive], first=positive), [positive])
            for field, values in [("cleanup", [-1, -999, 1.5, "bad", None, True]),
                                  ("end", ["bad", None, True, 1.5]),
                                  ("crew", [None, ""])]:
                for base in (positive, waived):
                    missing = base.copy()
                    del missing[field]
                    for bad in [missing, *(dict(base, **{field: v}) for v in values)]:
                        for schedule, proposal in [([], bad), ([bad], visit),
                                                   ([visit, bad], dict(visit, crew="Y"))]:
                            with self.subTest(field=field, row=bad, path=fn, first=proposal):
                                self.assertIsInstance(fn(visits=schedule, first=proposal), derpish.Held)

        def jobs(crew):
            return [dict(start=t-1, end=t, crew=crew, cleanup=n, room=crew,
                         **{"no cleanup": "no" if n else "yes"})
                    for t, n in itertools.product(range(1, 7), range(4))]

        def minutes(row):
            return {(row["crew"], t) for t in range(row["end"], row["end"] + row["cleanup"])}

        rows = jobs("X") + jobs("Y")
        for proposal in jobs("X"):
            for batch in [[], rows, rows[::-1], rows[::3]*2, *([v] for v in rows)]:
                expected = [v for v in batch if minutes(v) & minutes(proposal)]
                for fn in paths:
                    self.assertEqual(fn(visits=batch, first=proposal), expected)
