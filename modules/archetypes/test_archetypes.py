import csv, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import archetypes as A

HERE = Path(__file__).resolve().parent


class T(unittest.TestCase):
    def test_rows_pass(self):
        self.assertEqual(A.check(), 0)

    def test_card_has_no_host(self):
        for r in A.rows("archetypes.csv"):
            self.assertIsNone(A.HOST_WORDS.search(A.card(r["archetype"])))

    def test_duo_counts(self):
        self.assertEqual(len(A.duos("five")), 20)
        self.assertEqual(len(A.duos("seven")), 42)
        self.assertTrue(set(A.duos("five")) <= set(A.duos("seven")))

    def _broken(self, edit):
        tmp = Path(tempfile.mkdtemp())
        shutil.copytree(A.ROWS, tmp / "rows")
        p = tmp / "rows" / "archetypes.csv"
        rs = list(csv.DictReader(open(p)))
        edit(rs)
        with open(p, "w", newline="") as f:
            w = csv.DictWriter(f, rs[0].keys()); w.writeheader(); w.writerows(rs)
        old = A.ROWS
        A.ROWS = tmp / "rows"
        try:
            return A.check()
        finally:
            A.ROWS = old

    def test_host_name_caught(self):
        self.assertEqual(self._broken(lambda rs: rs[0].update(role="runs on llama")), 1)

    def test_shared_lens_caught(self):
        self.assertEqual(self._broken(lambda rs: rs[1].update(lens=rs[0]["lens"])), 1)

    def test_unknown_home_caught(self):
        self.assertEqual(self._broken(lambda rs: rs[0].update(home="nowhere")), 1)

    def test_move_not_question_caught(self):
        self.assertEqual(self._broken(lambda rs: rs[0].update(off_field_move="Look around.")), 1)


if __name__ == "__main__":
    unittest.main()
