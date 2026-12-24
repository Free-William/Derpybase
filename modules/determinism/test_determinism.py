"""Tests for the determinism ledger: a planted bad row for every check, and the view is fresh."""
import csv
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import determinism as D  # noqa: E402


class Ledger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        shutil.copytree(D.ROWS, os.path.join(self.tmp, "rows"))
        self.rows = os.path.join(self.tmp, "rows")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, name, rid, field, value):
        p = os.path.join(self.rows, name)
        rows = list(csv.reader(open(p, encoding="utf-8")))
        h = rows[0]
        for r in rows[1:]:
            if r[0] == rid:
                r[h.index(field)] = value
        with open(p, "w", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\n").writerows(rows)

    def ids(self):
        return {p[0] for p in D.problems(D.load(self.rows), doc=None)}

    def test_shipped_rows_pass(self):
        self.assertEqual(D.problems(D.load()), [])

    def test_view_is_fresh(self):
        with open(D.DOC, encoding="utf-8") as f:
            self.assertEqual(f.read(), D.render(D.load()))

    def test_dt1_duplicate_id(self):
        p = os.path.join(self.rows, "tasks.csv")
        with open(p, encoding="utf-8") as f:
            lines = f.read().splitlines()
        with open(p, "a", encoding="utf-8") as f:
            f.write(lines[1] + "\n")
        self.assertIn("DT1", self.ids())

    def test_dt2_unknown_verdict(self):
        self.edit("tasks.csv", "T01", "verdict", "maybe")
        self.assertIn("DT2", self.ids())

    def test_dt3_rows_with_model(self):
        self.edit("tasks.csv", "T02", "ai_edge", "a model tidies the SQL")
        self.assertIn("DT3", self.ids())

    def test_dt3_core_without_edge(self):
        self.edit("tasks.csv", "T01", "ai_edge", "none")
        self.assertIn("DT3", self.ids())

    def test_dt4_missing_path(self):
        self.edit("tasks.csv", "T02", "have", "modules/derpish/no_such_file.py")
        self.assertIn("DT4", self.ids())

    def test_dt5_dangling_task(self):
        self.edit("gaps.csv", "G01", "tasks", "T99")
        self.assertIn("DT5", self.ids())

    def test_dt5_dangling_gap_in_win(self):
        self.edit("wins.csv", "W01", "gaps", "G99")
        self.assertIn("DT5", self.ids())

    def test_dt6_single_option(self):
        self.edit("gaps.csv", "G01", "options", "Haiku judge")
        self.assertIn("DT6", self.ids())

    def test_dt6_closer_kind(self):
        self.edit("gaps.csv", "G01", "closer_kind", "hope")
        self.assertIn("DT6", self.ids())

    def test_dt7_score_range(self):
        self.edit("wins.csv", "W01", "effort", "0")
        self.assertIn("DT7", self.ids())

    def test_dt8_observed_without_evidence(self):
        self.edit("tasks.csv", "T02", "evidence", "")
        self.assertIn("DT8", self.ids())

    def test_dt8_stale_view(self):
        doc = os.path.join(self.tmp, "LEDGER.md")
        with open(doc, "w", encoding="utf-8") as f:
            f.write("old\n")
        self.assertIn("DT8", {p[0] for p in D.problems(D.load(self.rows), doc=doc)})

    def test_ranking_is_arithmetic(self):
        wins = [{"id": "a", "saves": "2", "confidence": "2", "effort": "4"},
                {"id": "b", "saves": "3", "confidence": "3", "effort": "1"}]
        self.assertEqual([w["id"] for w in D.ranked(wins)], ["b", "a"])

    def test_every_check_has_a_row(self):
        ids = {r["id"] for r in D.read("checks.csv")[1]}
        self.assertEqual(ids, {"DT%d" % i for i in range(1, 9)})

    def test_runcheck_covers_gap_categories(self):
        cats = {r["cat"] for r in csv.DictReader(open(os.path.join(
            D.REPO, "modules", "terrain", "derpish-gaps", "rows", "categories.csv"), encoding="utf-8"))}
        self.assertEqual(cats, {r["cat"] for r in D.read("runcheck.csv")[1]})


if __name__ == "__main__":
    unittest.main()
