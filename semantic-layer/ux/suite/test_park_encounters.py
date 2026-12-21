"""Check the shipped Studio example against the local census, offline."""
import csv
from collections import Counter, defaultdict
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / "data/examples/squirrel-census/tables"


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class ParkEncounters(unittest.TestCase):
    def test_sightings_and_overlapping_flags(self):
        shifts = {r["session_id"]: r["shift"] for r in read(SOURCE / "dim_session.csv")}
        dims = ("shift", "age", "primary_fur", "location", "approaches", "runs_from")
        counts = ("rows", "tail_flags", "tail_twitches", "eating", "foraging")
        expected = defaultdict(Counter)
        for r in read(SOURCE / "fact_sighting.csv"):
            r.update(shift=shifts[r["session_id"]], rows=1)
            expected[tuple(r[k] for k in dims)].update({k: int(r[k]) for k in counts})
        actual = read(HERE / "data/park-encounters.csv")
        self.assertEqual(sum(int(r["rows"]) for r in actual), 3023)
        self.assertEqual(sum(int(r["rows"]) for r in actual
                             if r["approaches"] == r["runs_from"] == "1"), 20)
        for r in actual:
            self.assertEqual(expected.pop(tuple(r[k] for k in dims)),
                             {k: int(r[k]) for k in counts})
        self.assertFalse(expected)
