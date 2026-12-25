# SPDX-License-Identifier: Apache-2.0
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import influence as I  # noqa: E402


class InfluenceRows(unittest.TestCase):
    def setUp(self):
        self.kinds = I.rows(I.HERE / "rows" / "kinds.csv")
        self.examples = I.rows(I.HERE / "rows" / "examples.csv")

    def test_rows_are_clean(self):
        self.assertEqual(I.problems(self.kinds, self.examples), [])

    def test_every_kind_has_an_example(self):
        used = {e["kind"] for e in self.examples}
        self.assertEqual(used, {k["kind"] for k in self.kinds})

    def test_quote_refused(self):
        bad = dict(self.examples[0], what='He said "do it"')
        self.assertTrue(any("quotation" in p for p in I.problems(self.kinds, [bad])))

    def test_missing_record_refused(self):
        bad = dict(self.examples[0], evidence="no/such/file.md")
        self.assertTrue(any("does not exist" in p for p in I.problems(self.kinds, [bad])))

    def test_unknown_kind_and_duplicate_refused(self):
        a = dict(self.examples[0], kind="vibes")
        ps = I.problems(self.kinds, [a, a])
        self.assertTrue(any("unknown kind" in p for p in ps))
        self.assertTrue(any("used 2 times" in p for p in ps))

    def test_rule_range_expands(self):
        n, will = I.rule_origins([{"rule": "P01-P03", "source": "PR 1"}, {"rule": "P04", "source": "Will, Dec 1"}])
        self.assertEqual((n, will), (4, ["P04"]))

    def test_fork_picks(self):
        log = [{"item": "fork:a", "attr": "ask", "value": "?"}, {"item": "fork:b", "attr": "ask", "value": "?"},
               {"item": "fork:a", "attr": "picked_by", "value": "will"}]
        self.assertEqual(I.fork_picks(log), (2, ["fork:a"]))


if __name__ == "__main__":
    unittest.main()
