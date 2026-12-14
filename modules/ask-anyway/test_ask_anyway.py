"""Tests for ask_anyway.py: the views come from the rows, and every check catches a planted bad row. Stdlib only."""
import csv
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ask_anyway as a  # noqa: E402


class Planted(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for f in os.listdir(a.ROWS):
            shutil.copy(os.path.join(a.ROWS, f), self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, name, rid, col, value):
        path = os.path.join(self.tmp, name + ".csv")
        with open(path, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        head = list(rows[0].keys())
        hit = [r for r in rows if r[head[0]] == rid]
        self.assertTrue(hit, "no row %s in %s" % (rid, name))
        for r in hit:
            r[col] = value
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=head)
            w.writeheader()
            w.writerows(rows)

    def fails(self, cid):
        return [m for c, m in a.check(self.tmp) if c == cid]

    def test_clean_rows_pass(self):
        self.assertEqual(a.check(self.tmp), [])

    def test_aa1_duplicate_id(self):
        self.edit("asks", "A02", "id", "A01")
        self.assertTrue(self.fails("AA1"))

    def test_aa2_unknown_kind(self):
        self.edit("asks", "A01", "kinds", "K1 K99")
        self.assertTrue(self.fails("AA2"))

    def test_aa2_unknown_lever(self):
        self.edit("kinds", "K1", "levers", "L2, L42")
        self.assertTrue(self.fails("AA2"))

    def test_aa2_unknown_outcome(self):
        self.edit("asks", "A01", "outcome", "won")
        self.assertTrue(self.fails("AA2"))

    def test_aa3_bad_date(self):
        self.edit("asks", "A01", "date", "2026-02-30")
        self.assertTrue(self.fails("AA3"))

    def test_aa3_bad_ref(self):
        self.edit("asks", "A01", "refs", "PR 5, issue 9")
        self.assertTrue(self.fails("AA3"))

    def test_aa4_kept_without_ref(self):
        self.edit("asks", "A02", "refs", "")
        self.assertTrue(self.fails("AA4"))

    def test_aa5_names_who(self):
        self.edit("asks", "A03", "ask", "Claude suggested checking every page against games.")
        self.assertTrue(self.fails("AA5"))

    def test_aa5_screen_rows_too(self):
        self.edit("levers", "L7", "what_the_agent_does", "Anyone looking to hire drops an idea.")
        self.assertTrue(self.fails("AA5"))

    def test_views_are_fresh(self):
        for path, text in a.build().items():
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), text, "%s is stale: run ask_anyway.py build" % path)

    def test_ledger_counts_match_rows(self):
        d = a.load(self.tmp)
        text = a.page(d)
        self.assertIn("**%d asks**" % len(d["asks"]), text)
        for r in d["asks"]:
            self.assertIn(r["ask"].replace("|", "\\|"), text)

    def test_brief_quotes_the_words(self):
        text = a.brief("what if the dashboard could hum")
        self.assertIn('"what if the dashboard could hum"', text)
        self.assertEqual(text.count("**"), 2 * len(a.load()["brief"]))


if __name__ == "__main__":
    unittest.main()
