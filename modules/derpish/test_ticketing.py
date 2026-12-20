"""Replay the B35 grid in both engines and test beyond its three-group limit."""
import csv
import json
from pathlib import Path
import unittest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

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

    def test_gaps_and_bad_inputs(self):
        for mode in (False, True):
            run = ticketing.make_queue(mode)
            groups = [dict(rank=i, size=size) for i, size in [(90, 1), (30, 4), (20, 2), (50, 1)]]
            self.assertEqual(run(5, 2, 1, groups), [20, 50, 90])
            self.assertEqual([g["rank"] for g in groups], [90, 30, 20, 50])
            for bad in [groups * 2, [dict(rank=1, size=0)], [dict(rank=True, size=2)]]:
                with self.assertRaises(ValueError):
                    run(5, 2, 1, bad)
            with self.assertRaises(ValueError):
                run(5, 2, 3, groups)


if __name__ == "__main__":
    unittest.main()
