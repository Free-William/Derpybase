import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import carry  # noqa: E402


class CarryTests(unittest.TestCase):
    def test_rows_pass(self):
        self.assertFalse([p for p in carry.check() if p[0] in ("C1", "C2")])

    def test_t1_scores(self):
        s = {(r["form"], r["receiver"]): r["share"] for r in carry.score(carry.TRIALS / "t1")}
        self.assertEqual(s[("raw", "sonnet")], 1.0)
        self.assertLess(s[("spec", "sonnet")], s[("map", "sonnet")])

    def _copy(self):
        d = Path(tempfile.mkdtemp())
        shutil.copytree(carry.TRIALS, d / "trials")
        shutil.copytree(carry.ROWS, d / "rows")
        self.addCleanup(shutil.rmtree, d)
        return d

    def test_edited_key_is_caught(self):
        d = self._copy()
        k = d / "trials" / "t1" / "key.csv"
        k.write_text(k.read_text() + "K12,1,added later,me\n")
        self.assertIn("C1", [p[0] for p in carry.check(d / "trials", d / "rows")])

    def test_bad_landed_value_is_caught(self):
        d = self._copy()
        p = d / "trials" / "t1" / "landed.csv"
        p.write_text(p.read_text() + "raw,sonnet,K1,0.7\n")
        self.assertIn("C2", [x[0] for x in carry.check(d / "trials", d / "rows")])

    def test_key_after_replies_is_caught(self):
        d = self._copy()
        p = d / "rows" / "trials.csv"
        p.write_text(p.read_text().replace("2026-12-15T22:42:23Z", "2026-12-15T23:59:00Z"))
        self.assertIn("C1", [x[0] for x in carry.check(d / "trials", d / "rows")])

    # audit 3 (2026-12-26, Antigravity P1-15b): seals on the forms are checked, t4 (a rubric, no key.csv) is checked,
    # and the command exits non-zero on any problem
    def test_tampered_sealed_form_is_caught(self):
        d = self._copy()
        f = d / "trials" / "t5" / "form-answer.md"
        f.write_text(f.read_text() + " edited")
        self.assertIn(("C5", "t5"), [(p[0], p[1]) for p in carry.check(d / "trials", d / "rows")])

    def test_tampered_form_under_forms_sha256_is_caught(self):
        d = self._copy()
        f = d / "trials" / "t1" / "form-spec.md"
        f.write_text(f.read_text() + " edited")
        self.assertIn(("C5", "t1"), [(p[0], p[1]) for p in carry.check(d / "trials", d / "rows")])

    def test_missing_sealed_file_is_caught(self):
        d = self._copy()
        (d / "trials" / "t6" / "form-tree.md").unlink()
        self.assertIn(("C5", "t6"), [(p[0], p[1]) for p in carry.check(d / "trials", d / "rows")])

    def test_incomplete_seals_are_problems(self):
        d = self._copy()
        root = d / "trials"
        (root / "t1" / "forms.sha256").write_text("")
        (root / "t2" / "key.sha256").write_text("broken")
        (root / "t4" / "rubric.csv").unlink()
        (root / "t5" / "sealed.sha256").unlink()
        problems = carry.check(root, d / "rows")
        self.assertEqual({t for check, t, _ in problems if check == "C5"}, {"t1", "t2", "t4", "t5"})

    def test_t4_is_checked(self):
        self.assertIn("t4", [t.name for t in carry.trial_dirs()])
        d = self._copy()
        g = d / "trials" / "t4" / "grades-codex-beast.csv"
        g.write_text(g.read_text() + 'packet,sonnet,B9,1,"no such rubric item"\n')
        self.assertIn(("C2", "t4"), [(p[0], p[1]) for p in carry.check(d / "trials", d / "rows")])

    def test_every_problem_fails_the_command(self):
        d = self._copy()
        p = d / "trials" / "t1" / "gains.csv"
        rows = carry.read(p)
        rows[0]["status"] = ""
        import csv
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        probs = carry.check(d / "trials", d / "rows")
        self.assertIn("C4", [x[0] for x in probs])
        self.assertEqual(carry.exit_code(probs, d / "rows"), 1)
        self.assertEqual(carry.exit_code([], d / "rows"), 0)


if __name__ == "__main__":
    unittest.main()
