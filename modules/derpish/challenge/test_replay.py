import unittest
import replay
import deck


class Replay(unittest.TestCase):
    def test_split(self):
        loose, strict = replay.split()
        self.assertEqual(loose[2], strict[2])
        self.assertEqual([len(loose[1]), len(strict[1]), len(strict[2])], [934, 190, 324])
        self.assertFalse({r["program"] for r in strict[1]} & {r["program"] for r in strict[2]})

    def test_counts(self):
        self.assertEqual([r["answer"] for r in replay.unsure.returns_twin()["readings"]], [14, 19])
        self.assertEqual([k["counts"] for _, _, k in replay.worlds()],
                         [(14, 19)] * 3 + [(14, 15)] * 3 + [(14, 14)])

    def test_mutants(self):
        data = list(replay.probes())
        self.assertEqual(len(data), 44)
        self.assertTrue(all((e == "copy") == bool(c) for _, e, _, _, c in data))
        self.assertEqual(sum(b and not c for _, _, _, b, c in data), 19)

    def test_pairing(self):
        pairs = list(deck.deck())
        self.assertEqual(len(pairs), 14)
        for x, y in zip(pairs[::2], pairs[1::2]):
            self.assertEqual((x[0], x[-1]), (y[0], y[-1]))
            self.assertNotEqual(x[1], y[1])
            self.assertNotIn(x[-1], x[3])
