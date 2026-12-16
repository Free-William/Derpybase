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


if __name__ == "__main__":
    unittest.main()
