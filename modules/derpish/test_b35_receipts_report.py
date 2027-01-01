"""Two independent reviewer lists. No preprocessing of rows."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compile as compiler
import derpish as d


class ReviewerReport(unittest.TestCase):
    def test_report(self):
        lang = d.Language(packs=["reviewer-receipts"])
        key = ("conflicting findings", "tables/review")
        ns = {}
        exec(compiler.to_python(lang, *key, data="sandbox"), ns)
        loaded = compiler.load_python(lang, *key, data="sandbox")
        a = {"id": "A", "verdict": "yes", "notes": "first"}
        b = {"id": "B", "verdict": "no"}
        other = dict(a, verdict="no")
        for left, right, expected in [
            ([dict(a, id="A ")], [other], "spaces around finding id"),
            ([a], [dict(other, id="\tA")], "spaces around finding id"),
            ([], [dict(other, id="A\u00a0")], "spaces around finding id"),
            ([dict(a, id="A B")], [dict(other, id="A B")], ["A B"]),
            ([dict(a, id=7)], [], "7 is not text"),
            ([], [dict(a, verdict=False)], "False is not text"),
            ([], [], []), ([a], [b], []), ([a], [a], []),
            ([a, dict(a, notes="edit"), b], [other, other], ["A"]),
            ([other, b], [dict(b, verdict="yes"), a], ["A", "B"]),
            ([a, other], [], None), ([b], [other, a], None),
            ([a], [other, a], None), ([a, other], [a], None),
            ([dict(a, id=" ")], [b], "id and verdict require nonblank text"), ([a], [dict(b, verdict=None)], None),
            ([{}], [], None), ([], [{"id": "A"}], None),
        ]:
            with self.subTest(left=left, right=right):
                args = {"left": left, "right": right}
                for result in (d.run(lang, *key, args, data="sandbox"),
                               loaded(left, right), ns["answer"](left, right)):
                    if isinstance(expected, str):
                        self.assertIsInstance(result, d.Held)
                        self.assertEqual(result.note, expected)
                    elif expected is None:
                        self.assertIsInstance(result, d.Held)
                    else:
                        self.assertCountEqual(result, expected)
        self.assertIsInstance(d.run(lang, *key, args, data="approved"), d.Waits)


if __name__ == "__main__":
    unittest.main()
