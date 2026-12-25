"""Tests for modules/lenses: one planted bad row per check, the filters, prompt assembly, a fresh scoreboard."""
import csv
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lenses  # noqa: E402

REAL_ROWS = lenses.ROWS


class Planted(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        shutil.copytree(REAL_ROWS, os.path.join(self.tmp, "rows"))
        lenses.ROWS = os.path.join(self.tmp, "rows")
        lenses.REALISH.clear()
        lenses._init()

    def tearDown(self):
        lenses.ROWS = REAL_ROWS
        shutil.rmtree(self.tmp)

    def edit(self, name, fn):
        path = os.path.join(lenses.ROWS, name)
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
            fields = list(rows[0].keys())
        fn(rows)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    def flags(self, code):
        return [p for p in lenses.check() if p.startswith(code + " ")]

    def test_clean(self):
        self.assertEqual(lenses.check(), [])

    def test_ln1_ln2_unknown_axis_value(self):
        self.edit("lenses.csv", lambda r: r[0].update(stance="sarcastic"))
        self.assertTrue(self.flags("LN1"))
        self.assertTrue(self.flags("LN2"))

    def test_ln3_no_why(self):
        self.edit("lenses.csv", lambda r: r[0].update(why="because"))
        self.assertTrue(self.flags("LN3"))

    def test_ln4_unknown_lens(self):
        self.edit("runs.csv", lambda r: r[0].update(lens="L999"))
        self.assertTrue(self.flags("LN4"))

    def test_ln5_unknown_target(self):
        self.edit("runs.csv", lambda r: r[0].update(target="T999"))
        self.assertTrue(self.flags("LN5"))

    def test_ln6_orphan_claim(self):
        self.edit("claims.csv", lambda r: r[0].update(run="NOPE"))
        self.assertTrue(self.flags("LN6"))

    def test_ln7_unknown_verdict(self):
        self.edit("claims.csv", lambda r: r[0].update(verdict="maybe"))
        self.assertTrue(self.flags("LN7"))

    def test_ln8_real_without_bug(self):
        self.edit("claims.csv", lambda r: r[0].update(verdict="real", bug="NOT-A-BUG"))
        self.assertTrue(self.flags("LN8"))

    def test_ln9_checked_without_checker(self):
        self.edit("claims.csv", lambda r: r[0].update(verdict="phantom", verified_by=""))
        self.assertTrue(self.flags("LN9"))

    def test_ln9_shown_needs_no_checker(self):
        self.edit("claims.csv", lambda r: r[0].update(verdict="shown", verified_by="", bug=""))
        self.assertFalse(self.flags("LN9"))

    def test_ln10_count_mismatch(self):
        self.edit("runs.csv", lambda r: r[0].update(claims="999"))
        self.assertTrue(self.flags("LN10"))

    def test_phantom_counts_in_rate(self):
        first = None

        def mark(rows):
            nonlocal first
            first = rows[0]["run"]
            rows[0].update(verdict="phantom", verified_by="test", bug="")
        self.edit("claims.csv", mark)
        rows, metrics = lenses.score_rows()
        rate = [m["id"] for m in metrics if m["name"] == "phantom rate"][0]
        vals = dict((r["run"], v) for r, v in rows)[first]
        self.assertTrue(vals[rate].startswith("1/"))


class Pieces(unittest.TestCase):
    def setUp(self):
        lenses.REALISH.clear()
        lenses._init()

    def test_match(self):
        row = {"verdict": "real", "bug": "KCR-01", "shown": "yes"}
        self.assertTrue(lenses.match(row, "verdict=real|shown;bug~KCR"))
        self.assertFalse(lenses.match(row, "verdict!=real"))
        self.assertFalse(lenses.match(row, "bug~NB"))
        self.assertTrue(lenses.match(row, ""))

    def test_known_ids(self):
        self.assertEqual(lenses.known_ids("KCR-01..KCR-03"), {"KCR-01", "KCR-02", "KCR-03"})
        self.assertEqual(lenses.known_ids("A;B"), {"A", "B"})

    def test_prompt_has_every_part(self):
        for lens in lenses.load("lenses.csv"):
            text = lenses.prompt(lens["id"])
            self.assertIn(lens["perspective"], text)
            self.assertIn("Finish with a table", text)
            if lens["nothing_ok"] == "yes":
                self.assertIn("Finding nothing is a good result", text)
            if lens["stance"] == "quota":
                self.assertIn("at least three bugs", text)

    def test_prompt_does_not_leak_target_history(self):
        # a target's description goes into every prompt; it must not hint at known findings
        for t in lenses.load("targets.csv"):
            for word in ("cold-read", "cold read", "fix", "bug", "break"):
                self.assertNotIn(word, t["what"].lower(), t["id"])

    def test_scoreboard_fresh(self):
        _, text = lenses.scoreboard(write=False)
        with open(os.path.join(lenses.HERE, "SCOREBOARD.md"), encoding="utf-8") as f:
            self.assertEqual(f.read(), text, "run: python modules/lenses/lenses.py score")


if __name__ == "__main__":
    unittest.main()
