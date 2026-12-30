import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / d) for d in ("tools/mutate", "modules/claims", "tools")]
import claims
import run
import merge_seam


class Integrity(unittest.TestCase):
    def test_target_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "lib/sub").mkdir(parents=True)
            targets = ["top.py", "lib/parent.py"]
            for target in targets:
                (root / target).write_bytes(b"original")
            with run.mirror(directory, "lib/sub", targets) as tmp:
                for target in targets:
                    self.assertFalse((Path(tmp) / target).samefile(root / target))

    def test_empty(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "mutants.csv").write_text("file,old,new,why\n")
            self.assertNotEqual(run.main([directory]), 0)

    def test_results(self):
        for output, expected in [
                ("FAILED tests/test_a.py::test_sum - AssertionError", "caught"),
                ("FAIL banner\nImportError: x\nRan 0 tests", "crash"),
                ("ERROR: test_runtime\nSyntaxError: input\nRan 1 test", "error")]:
            with self.subTest(output=output):
                self.assertEqual(run.verdict(1, output), expected)
        self.assertEqual(run.skipped("log: 2 skipped"), 0)

    def test_recipe(self):
        r = dict(claims.load()["reproduce"][0], op="value", where_column="")
        with self.assertRaises(ValueError):
            claims.run_recipe(r)
        with self.assertRaises(ValueError):
            claims.run_recipe(dict(r, op="count", where_column="missing"))

    def test_once(self):
        d = claims.load()
        self.assertEqual(len(claims.reproduce(d)), len(d["reproduce"]))

    def test_layout(self):
        header = "## Sources\n```\n```\n"
        body = "<!-- FILE: a -->\n\n## File: `a`\n\ntext\n\n---\n\n# Part inside\n"
        def layout(letter, tail):
            return merge_seam.layout((header + letter * 64 + "  prose\n" + body + tail).encode())
        self.assertEqual(layout("a", "one"), layout("a", "two"))
        self.assertNotEqual(layout("a", "one"), layout("b", "one"))


if __name__ == "__main__":
    unittest.main()
