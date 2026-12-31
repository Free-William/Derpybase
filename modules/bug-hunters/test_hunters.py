"""Tests for the small-model bug hunters: rows agree, cards carry their support, scores count what was judged."""
import csv
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hunters as h  # noqa: E402


class Rows(unittest.TestCase):
    def test_the_rows_agree(self):
        self.assertEqual(h.check(), [])

    def test_every_real_miss_names_who_missed_it(self):
        for t in h.rows("targets"):
            if t["origin"] == "real-miss":
                self.assertTrue(t["missed_by"].strip("- "), t["target"])
                self.assertTrue(t["found_by"].strip("- "), t["target"])


    def test_every_real_miss_truth_is_fixed_on_master_with_a_test(self):
        # H5: a real-miss target is a frozen excerpt of code that has since been fixed; each truth names the fix and
        # the regression test, so nobody mistakes a target for a live hole
        fixed = {r["truth"]: r for r in h.rows("fixed")}
        real = {t["target"] for t in h.rows("targets") if t["origin"] == "real-miss"}
        for r in h.rows("truths"):
            if r["target"] in real:
                self.assertIn(r["truth"], fixed)
                self.assertTrue(fixed[r["truth"]]["fixed_in"] and fixed[r["truth"]]["test"])

    def test_every_target_says_what_it_is_and_where_it_runs(self):
        for t in h.rows("targets"):
            self.assertTrue(t["provenance"].strip(), t["target"])


class Cards(unittest.TestCase):
    def test_bare_card_carries_the_excerpt_and_no_truth(self):
        p = h.card("T06", "bare")[0]
        self.assertIn("%.15f", p)
        for r in h.rows("truths"):
            self.assertNotIn(r["what"][:40], p)

    def test_brief_and_kinds_add_their_text(self):
        self.assertIn("audience levels", h.card("T01", "brief")[0])
        self.assertIn("usability", h.card("T01", "kinds")[0])
        self.assertNotIn("audience levels", h.card("T01", "bare")[0])

    def test_nocomments_drops_comments_but_keeps_code(self):
        p = h.card("T01", "nocomments")[0]
        self.assertNotIn("C100-03a", p)
        self.assertIn("_anchor_open", p)

    def test_chunk_splits_into_parts(self):
        parts = h.card("T05", "chunk", chunk=10)
        self.assertGreater(len(parts), 1)
        self.assertIn("Part 1 of %d" % len(parts), parts[0])


class Scores(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for f in os.listdir(h.ROWS):
            shutil.copy(os.path.join(h.ROWS, f), self.tmp)
        self.old, h.ROWS = h.ROWS, self.tmp
        rows = [
            ["R1", "qwen3.5-4b", "bare", "T01", "1", "c1", "anchor with no readers opens", "T01-a", "hit", "j", "r"],
            ["R1", "phi4-mini", "bare", "T01", "1", "c2", "anchor with no readers opens", "T01-a", "hit", "j", "r"],
            ["R1", "qwen3.5-4b", "bare", "T06", "1", "c3", "1e-16 prints as 0", "T06-a", "hit", "j", "r"],
            ["R1", "phi4-mini", "bare", "T06", "1", "c4", "SQL injection", "-", "phantom", "j", "r"],
        ]
        with open(os.path.join(self.tmp, "catches.csv"), "a", newline="") as f:
            csv.writer(f).writerows(rows)

    def tearDown(self):
        h.ROWS = self.old
        shutil.rmtree(self.tmp)

    def test_unique_recall_and_phantoms(self):
        self.assertEqual(h.check(), [])
        t = {(r["model"], r["support"]): r for r in h.score("R1")}
        q, p = t[("qwen3.5-4b", "bare")], t[("phi4-mini", "bare")]
        self.assertEqual(q["unique"], 1)            # only qwen hit T06-a
        self.assertEqual(p["unique"], 0)            # both hit T01-a
        self.assertEqual(q["recall"], 1.0)          # T01 has 1 truth, T06 has 1: both hit
        self.assertEqual(p["phantom_rate"], 0.5)
        self.assertEqual(q["missed_by_big"], 2)

    def test_a_hit_on_a_truth_of_another_target_fails_the_check(self):
        with open(os.path.join(self.tmp, "catches.csv"), "a", newline="") as f:
            csv.writer(f).writerow(["R1", "gemma3-4b", "bare", "T06", "1", "c5", "x", "T01-a", "hit", "j", "r"])
        self.assertTrue(any(b.startswith("H3") for b in h.check()))

    def test_next_prefers_untried_cells_and_cheap_models(self):
        cells = h.next_cells("R1", n=3)
        self.assertEqual(cells[0][0], "qwen3.5-0.8b")
        self.assertNotIn(("qwen3.5-4b", "bare", "leak"), cells)


if __name__ == "__main__":
    unittest.main()
