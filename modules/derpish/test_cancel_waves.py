"""Compare recorded releases with an independent pool of individual seats."""
import csv
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cancel_waves import make_cancel_waves


def model(sizes, releases):
    pool, pending, history = [], [1, 2, 3], []
    for step, count in enumerate(releases):
        pool.extend((step, i) for i in range(count))
        winners = []
        for rank in pending.copy():
            need = sizes[rank - 1]
            if need <= len(pool):
                del pool[:need]
                pending.remove(rank)
                winners.append(rank)
        history.append((winners, pending.copy(), len(pool)))
    return history


class CancelWaves(unittest.TestCase):
    def test_ordered_replay(self):
        engines = [make_cancel_waves(mode) for mode in (False, True)]
        changed = []
        for cap in range(2, 7):
            for a in range(1, cap):
                for b in range(1, cap - a + 1):
                    for sizes in product(range(1, 5), repeat=3):
                        line = [dict(rank=i, size=sizes[i-1]) for i in (3, 1, 2)]
                        expected = model(sizes, (a, b))
                        batch = model(sizes, (a+b,))[0][0]
                        first, second = (step[0] for step in expected)
                        if set(first + second) != set(batch):
                            changed.append([str(cap), str(a), str(b), ''.join(map(str, sizes)),
                                            str(first), str(second), str(batch)])
                        for replay in engines:
                            self.assertEqual(replay(cap, cap, iter((a, b)), iter(line)), expected)
        self.assertEqual(len(changed), 365)
        with Path(__file__).with_name('cancel_waves.csv').open() as f:
            self.assertEqual(list(csv.reader(f))[1:], changed)

    def test_bounds(self):
        replay = make_cancel_waves()
        self.assertEqual(replay(5, 4, [1, 2, 1], [dict(rank=7, size=3)]),
                         [([], [7], 2), ([7], [], 1), ([], [], 2)])
        for counts in ([1, 2], [True], [1.0], [-1]):
            with self.assertRaises(ValueError):
                replay(2, 2, counts, [])
