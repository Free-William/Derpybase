# SPDX-License-Identifier: Apache-2.0
"""Tests for the meaning router that need no model weights."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import route as R  # noqa: E402
import ollama_route as O  # noqa: E402


class Route(unittest.TestCase):
    def test_pick_needs_floor_and_margin(self):
        self.assertEqual(R.pick([(0.6, "a"), (0.5, "b")], 0.5, 0.05, 0), {"a"})
        self.assertEqual(R.pick([(0.6, "a"), (0.58, "b")], 0.5, 0.05, 0), set(), "too close to call")
        self.assertEqual(R.pick([(0.4, "a"), (0.1, "b")], 0.5, 0, 0), set(), "under the floor")
        self.assertEqual(R.pick([(0.6, "a"), (0.59, "b")], 0.5, 0, 0.02), {"a", "b"})

    def test_package_text_leaves_out_blind_set_cues(self):
        for name in os.listdir(R.C.CONTEXTS):
            tuned = [r["text"] for r in R.C.read(os.path.join(R.C.CONTEXTS, name, "detect.csv"))
                     if "blind set 1" in r.get("origin", "")]
            text = R.package_text(name).split(" . ")
            for t in tuned:
                self.assertNotIn(t, text, "%s: a cue written from blind set 1 leaks into the router" % name)

    def test_tuning_sets_are_named(self):
        self.assertEqual(set(R.TUNE), {"asks-antigravity.csv", "asks.csv"}, "settings may be chosen on these only")

    def test_model_setting_falls_back(self):
        self.assertEqual(O.model_setting("route_floor", "no-such-model"), R.setting("route_floor"))

    def test_fresh_detectors_drop_tuned_rows(self):
        for rows in R.fresh_detectors().values():
            self.assertFalse([r for r in rows if "blind set 1" in r.get("origin", "")])


if __name__ == "__main__":
    unittest.main()
