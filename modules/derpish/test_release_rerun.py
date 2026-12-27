"""Check every prefix of all four-release queues against cumulative demand."""
import csv
from itertools import product, accumulate
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from release_rerun import make_release_rerun


class ReleaseRerun(unittest.TestCase):
    def test_priority(self):
        engines = [make_release_rerun(mode) for mode in (False, True)]
        missed = []
        for sizes in product(range(1, 5), repeat=4):
            line = [dict(rank=i, size=sizes[i-1]) for i in (4, 3, 2, 1)]
            thresholds = list(accumulate(sizes))
            expected = []
            for seats in range(1, 5):
                winners = [i for i, n in enumerate(thresholds, 1) if n == seats]
                pending = [i for i, n in enumerate(thresholds, 1) if n > seats]
                free = seats - max([0] + [n for n in thresholds if n <= seats])
                expected.append((winners, pending, free))
            for run in engines:
                self.assertEqual(run(4, 4, iter([1]*4), iter(line)), expected)
            # Original greedy passes let later groups consume spare seats.
            remaining, free = list(range(1, 5)), 0
            for _ in range(4):
                free += 1
                for rank in remaining.copy():
                    if sizes[rank-1] <= free:
                        free -= sizes[rank-1]
                        remaining.remove(rank)
            if 1 in remaining:
                missed.append([''.join(map(str, sizes)), str(sizes[0])])
        self.assertEqual(len(missed), 108)
        with Path(__file__).with_name('release_rerun.csv').open() as f:
            self.assertEqual(list(csv.reader(f))[1:], missed)

    def test_multiple_offers_and_bounds(self):
        run = make_release_rerun()
        line = [dict(rank=i, size=n) for i, n in [(7, 2), (-1, 2), (9, 1)]]
        self.assertEqual(run(5, 4, [3, 1], line), [([-1, 7], [9], 0), ([9], [], 0)])
        for counts in ([1, 2], [True], [1.0], [-1]):
            with self.assertRaises(ValueError):
                run(2, 2, counts, [])
