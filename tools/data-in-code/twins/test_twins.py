"""Checks for the twin check: rows drive every decision, claims resolve, totals add up."""
import os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import twins as tw


class Twins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.units, cls.summary, cls.bad = tw.build()

    def test_claims_resolve(self):
        self.assertEqual(self.bad, [], "every claim names a real unit, twin, check and symbol")

    def test_a_broken_claim_is_caught(self):
        claim = dict(tw.rows("claims.csv")[0], twin="modules/nowhere/rows.csv")
        self.assertTrue(any("does not exist" in b for b in tw.broken_claims([claim])))
        claim = dict(tw.rows("claims.csv")[0], check="modules/derpish/test_derpish.py::no_such_check")
        self.assertTrue(any("has no no_such_check" in b for b in tw.broken_claims([claim])))

    def test_claims_make_units_partial(self):
        status = {u["unit"]: u["status"] for u in self.units}
        for c in tw.rows("claims.csv"):
            self.assertIn(status.get(c["unit"]), ("partial", "twin", "generated"), c["unit"])

    def test_markers_are_rows(self):
        """Drop every marker row and nothing is generated any more: the rows decide, not the code."""
        units = [dict(u) for u in self.units if u["status"] == "generated"]
        self.assertTrue(units)
        tw.classify(units, [], [], int(tw.setting("header_lines")))
        self.assertEqual({u["status"] for u in units}, {"alone"})

    def test_a_mention_is_not_a_header(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.md")
            open(p, "w").write("# Notes\n\nThis page talks about files generated from rows, but is written by hand.\n")
            units = [{"unit": p, "kind": "doc", "layer": "x", "lines": 3}]
            tw.classify(units, tw.rows("markers.csv"), [], 15)
            self.assertEqual(units[0]["status"], "alone")
            open(p, "w").write("<!-- Drawn from x/rows by x.py build. Change the rows and rerun; don't edit this file. -->\n# X\n")
            tw.classify(units, tw.rows("markers.csv"), [], 15)
            self.assertEqual(units[0]["status"], "generated")

    def test_doc_globs_stay_in_their_folder(self):
        self.assertTrue(tw.glob_re("modules/*/README.md").match("modules/forks/README.md"))
        self.assertFalse(tw.glob_re("modules/*/README.md").match("modules/forks/views/README.md"))
        self.assertTrue(tw.glob_re("spec/**/*.md").match("spec/a/b/c.md"))

    def test_summary_adds_up(self):
        for r in self.summary:
            self.assertEqual(r["units"], sum(r[s + " units"] for s in tw.STATUSES))
            self.assertEqual(r["lines"], sum(r[s + " lines"] for s in tw.STATUSES))
        for kind in ("code", "doc"):
            parts = [r for r in self.summary if r["kind"] == kind and r["layer"] != "all"]
            whole = next(r for r in self.summary if r["kind"] == kind and r["layer"] == "all")
            self.assertEqual(whole["lines"], sum(r["lines"] for r in parts))


if __name__ == "__main__":
    unittest.main()
