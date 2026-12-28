#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""audit3 CW-P1-6, CW-P2-12, AG-P0-12b: the docs' break totals and PR counts come from rows, and say what runs in CI."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pr_counts  # noqa: E402
import totals  # noqa: E402


class Totals(unittest.TestCase):
    def test_docs_quote_the_rows(self):
        self.assertEqual(totals.check(), [])

    def test_a_drifted_doc_is_caught(self):
        rs = totals.rows()
        rs[0] = dict(rs[0], caught=str(int(rs[0]["caught"]) - 1))
        self.assertTrue(totals.check(rs=rs))

    def test_rows_refuse_more_caught_than_made(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.csv")
            with open(p, "w") as f:
                f.write("suite,caught,of,runner,counted\nx,3,2,,a run\n")
            with self.assertRaises(ValueError):
                totals.rows(p)

    def test_ci_status_is_read_from_the_workflows(self):
        text = ("run: python modules/forks/mutate.py\nrun: python tools/mutate/run.py semantic-layer/ux/voice\n"
                "paths: [\"modules/pocket/**\"]\n  working-directory: kernel\n  run: python mutations.py\n")
        self.assertTrue(totals.in_ci("modules/forks/mutate.py", text))
        self.assertTrue(totals.in_ci("semantic-layer/ux/voice", text))
        self.assertTrue(totals.in_ci("kernel/mutations.py", text))
        self.assertFalse(totals.in_ci("modules/pocket", text))            # a paths filter isn't a run
        self.assertFalse(totals.in_ci("modules/forks/mutate.py;modules/x/mutate.py", text))
        self.assertFalse(totals.in_ci("", text))

    def test_pr_counts_cut_at_a_time(self):
        prs = [{"created_at": "2026-12-01T00:00:00Z", "merged_at": "2026-12-02T00:00:00Z", "head": "box/codex/a"},
               {"created_at": "2026-12-01T00:00:00Z", "merged_at": None, "head": "claude/b"},
               {"created_at": "2026-12-01T00:00:00Z", "merged_at": "2026-12-30T00:00:00Z", "head": "claude/c"},
               {"created_at": "2026-12-29T00:00:00Z", "merged_at": "2026-12-29T01:00:00Z", "head": "box/x"}]
        self.assertEqual(pr_counts.count(prs, "2026-12-26T19:22:01Z"), {"opened": 3, "merged": 1, "merged_from_box": 1})


if __name__ == "__main__":
    unittest.main()
