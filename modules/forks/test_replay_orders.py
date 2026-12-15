"""All order-preserving weaves of two independent decision histories."""
from itertools import combinations
import unittest

import forks


def history(key):
    events = [("", "ask", "Which " + key + "?"), ("/a", "label", key),
              ("/a", "evidence", "branch:" + key), ("/a", "verdict", "dropped")]
    return [dict(item="fork:" + key + suffix, attr=attr, value=value,
                 at="2026-12-15T00:00Z", by="codex/test") for suffix, attr, value in events]


class Replay(unittest.TestCase):
    def test_all_schedules(self):
        left, right = history("left"), history("right")
        for slots in combinations(range(8), 4):
            a, b = iter(left), iter(right)
            log = [next(a if i in slots else b) for i in range(8)]
            with self.subTest(slots=slots):
                state = forks.fold(log)["decisions"]
                for key in ("left", "right"):
                    option = state[key]["options"]["a"]
                    self.assertEqual(option["verdict"], "dropped")
                    self.assertEqual(option["evidence"], ["branch:" + key])
                    for attr in ("label", "evidence", "verdict"):
                        positions = [i for i, r in enumerate(log)
                                     if r["item"] == "fork:" + key + "/a" and r["attr"] == attr]
                        self.assertEqual(option["_all"][attr], positions)
                    before = forks.fold(log[:option["_last"]["verdict"]])
                    self.assertNotIn("verdict", before["decisions"][key]["options"]["a"])


if __name__ == "__main__":
    unittest.main()
