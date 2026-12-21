# SPDX-License-Identifier: Apache-2.0
import unittest
from unittest.mock import patch

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import trails as t


class Trails(unittest.TestCase):
    def test_sources(self):
        t.check()
        self.assertEqual(t.guidance("unknown"), t.guidance("default"))
        self.assertEqual(len(t.rows("sources")), 6)

    def test_longest_phrase(self):
        a = ("a:1", {"one"}, "waiting for stable case keys")
        b = ("b:2", {"two"}, "share stable case keys across runs")
        pair, = t.converge([a, b])
        self.assertEqual(pair["shared_piece"], "stable case keys")
        self.assertEqual((pair["left"], pair["right"]), ("a:1", "b:2"))

    def test_echo(self):
        a = ("a:1", {"one"}, "needs stable case keys")
        for b in [("b:2", {"one"}, "other stable case keys"),
                  ("a:2", set(), "share stable case keys"), ("b:2", {"two"}, a[2])]:
            self.assertEqual(list(t.converge([a, b])), [])

    def test_deal(self):
        p = dict(left="x", right="y", shared_piece="stable keys")
        hand = list(t.deal("will", "workshop", [p], 7))
        self.assertEqual([r[0] for r in hand].count("wildcard"), 1)
        self.assertEqual(len({r[2] for r in hand}), 5)
        self.assertNotIn("T03", str(hand))
        self.assertIn("x + y", str(hand))
        self.assertIn("A3", str(hand))
        self.assertIn("H1", str(hand))
        self.assertNotIn("H1", str(list(t.deal("unknown", None, [], 6))))
        self.assertEqual(list(t.deal("will", None, [], 1))[0][0], "wildcard")

    def test_guidance(self):
        read = t.rows
        def guided(name):
            if name == "human-goals":
                return [dict(person="will", kind="guided", says="reviewer links swapped")]
            return read(name)
        with patch.object(t, "rows", guided):
            hand = list(t.deal("will", None, [], 5))
            item = next(r for r in hand if r[2] == "T02")
            self.assertAlmostEqual(item[1], 2 + .7 * .3 * .4)
            self.assertIn("H2", item[-1])

    def test_live_sources_and_briefs(self):
        pieces = {r["phrase"]: r["proposal"] for r in t.rows("pieces")}
        pairs = list(t.converge(t.leads(), pieces))
        self.assertTrue(pairs)
        self.assertFalse(any(p["left"] == "trails:T01" and p["right"] == "trails:T04" for p in pairs))
        self.assertEqual(len(pairs), len({(p["left"], p["right"]) for p in pairs}))

    def test_bad_rows(self):
        read = t.rows
        for table, field, value in [("guidance", "mode", "oops"), ("trails", "status", ""),
                                    ("incentives", "nudges", "card:fake"),
                                    ("incentives", "nudges", "signal:fake")]:
            def changed(name):
                data = read(name)
                if name == table:
                    data[0][field] = value
                return data
            with patch.object(t, "rows", changed), self.assertRaises(ValueError):
                t.check()


if __name__ == "__main__":
    unittest.main()
