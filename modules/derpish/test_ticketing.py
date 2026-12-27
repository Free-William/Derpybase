"""Replay the B35 grid in both engines and test beyond its three-group limit."""
import csv
import json
from pathlib import Path
import unittest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compile as compiler
import derpish
import ticketing


class Ticketing(unittest.TestCase):
    def test_pack(self):
        language = derpish.Language(packs=["ticketing"])
        self.assertFalse(derpish.cut_problems(language, "ticketing"))
        for key, ok, detail in derpish.check(language):
            self.assertTrue(ok, (key, detail))

    def test_replay(self):
        engines = [ticketing.make_queue(mode) for mode in (False, True)]
        path = Path(__file__).parent / "packs/ticketing/replay.csv"
        with path.open(encoding="utf-8", newline="") as f:
            cases = list(csv.DictReader(f))
        self.assertEqual(len(cases), 1288)
        for row in cases:
            sizes = json.loads(row["sizes_by_rank"])
            groups = [dict(rank=i, size=sizes[i-1]) for i in json.loads(row["input_order"])]
            for run in engines:
                got = run(int(row["capacity"]), int(row["booked"]), int(row["cancelled"]), groups)
                self.assertEqual(got, json.loads(row["greedy_ranks"]), row)

    def test_direct_calls_hold_bad_counts(self):
        language = derpish.Language(packs=["ticketing"])
        scope = ticketing.SCOPE

        def results(name, **inputs):
            yield derpish.run(language, name, scope, inputs)
            fields = language.program(name, scope)["takes"].split("|")
            yield compiler.load_python(language, name, scope)(*(inputs[k] for k in fields))

        for booked, cancelled in [(6, 0), (2, 4), (2, -1), (None, 0)]:
            for answer in results("seats free", size=5, booked=booked, cancelled=cancelled):
                self.assertIsInstance(answer, derpish.Held)
        for free, size in [(5, -2), (5, 0), (-1, 2), (5, None), (2, 1.5), (2.5, 1), (2, True), (2, "2"), ("2", 2)]:
            for offer in results("offer seats", free=free, it=dict(rank=1, size=size)):
                self.assertIsInstance(offer["fits"], derpish.Held)
                self.assertIsInstance(offer["left"], derpish.Held)

    def test_seats_free_whole_counts(self):
        lang = derpish.Language(packs=["ticketing"])
        key = "seats free", ticketing.SCOPE
        ns = {}
        exec(compiler.to_python(lang, *key), ns)
        fields = ("size", "booked", "cancelled")
        engines = (lambda *args: derpish.run(lang, *key, dict(zip(fields, args))),
                   compiler.load_python(lang, *key), ns["answer"])
        for engine in engines:
            # An earlier invalid count must never replace a later source diagnostic.
            first = derpish.Held("verify source", "missing")
            second = derpish.Held("check cancellation", "cannot judge")
            for args in [("", first, 0), ("", 2, first), (5, "", first),
                         ("", first, second), (first, "", second), ("", "", first)]:
                with self.subTest(args=args):
                    result = engine(*args)
                    self.assertIsInstance(result, derpish.Held)
                    self.assertEqual((result.note, result.kind), (first.note, first.kind))
            for position in range(3):
                for bad in (True, False, 1.0, 1.5, "1", "", None, float("nan")):
                    args = [5, 2, 0]
                    args[position] = bad
                    with self.subTest(position=position, bad=bad):
                        result = engine(*args)
                        self.assertIsInstance(result, derpish.Held)
                        self.assertEqual(result.note, "bad seat counts")
            for args, expected in [((5, 2, 1), 4), ((0, 0, 0), 0), ((5, 5, 0), 0)]:
                self.assertEqual(engine(*args), expected)

    def test_gaps_and_bad_inputs(self):
        for mode in (False, True):
            run = ticketing.make_queue(mode)
            groups = [dict(rank=i, size=size) for i, size in [(90, 1), (30, 4), (20, 2), (50, 1)]]
            self.assertEqual(run(5, 2, 1, groups), [20, 50, 90])
            self.assertEqual([g["rank"] for g in groups], [90, 30, 20, 50])
            self.assertEqual(run(5, 2, 1, iter(groups)), [20, 50, 90])
            for bad in [[dict(rank=1, size=True)], None, {}, "", [None], [{"rank": 1}],
                        [{"size": 1}], groups * 2, [dict(rank=True, size=2)],
                        [dict(rank=1, size=0)], [dict(rank=1, size=-1)]]:
                with self.assertRaises(ValueError):
                    run(5, 2, 1, bad)
            for counts in [(5, 2, 3), (True, 0, 0), (5, 2, -1), (5, 6, 1)]:
                with self.assertRaises(ValueError):
                    run(*counts, groups)


if __name__ == "__main__":
    unittest.main()
