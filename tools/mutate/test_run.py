# SPDX-License-Identifier: Apache-2.0
"""The shared mutation runner: strict verdicts, a temp copy every time, stale rows named.  python tools/mutate/test_run.py"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run  # noqa: E402

LIB = "def half(n):\n    return n // 2\n"
TEST = ("import unittest\nimport lib\n\nclass T(unittest.TestCase):\n    def test_half(self):\n"
        "        self.assertEqual(lib.half(10), 5)\n\nif __name__ == '__main__':\n    unittest.main()\n")


class Runner(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.put("lib.py", LIB)
        self.put("test_lib.py", TEST)

    def tearDown(self):
        shutil.rmtree(self.d)

    def put(self, name, text):
        with open(os.path.join(self.d, name), "w", encoding="utf-8") as f:
            f.write(text)

    def one(self, old, new):
        return run.run_one(self.d, {"file": "lib.py", "old": old, "new": new, "why": "x"}, "python -m unittest", 60)[0]

    def test_a_failed_check_is_caught(self):
        self.assertEqual(self.one("n // 2", "n // 3"), "caught")

    def test_a_crash_is_not_caught(self):
        self.assertEqual(self.one("return n // 2", "return n //"), "crash")        # a syntax error, not a witness
        self.assertEqual(self.one("return n // 2", "return m // 2"), "crash")      # a NameError, not a witness

    def test_an_unchanged_result_survives(self):
        self.assertEqual(self.one("n // 2", "int(n / 2)"), "survived")

    def test_old_text_must_occur_exactly_once(self):
        self.assertEqual(self.one("not there", "x"), "stale")
        self.put("lib.py", LIB + LIB.replace("half", "halve"))
        self.assertEqual(self.one("return n // 2", "return 0"), "stale")

    def test_the_real_source_is_never_touched(self):
        self.one("n // 2", "n // 3")
        with open(os.path.join(self.d, "lib.py"), encoding="utf-8") as f:
            self.assertEqual(f.read(), LIB)

    def test_rows_need_file_old_and_why_and_spell_newlines(self):
        p = os.path.join(self.d, "m.csv")
        self.put("m.csv", "file,old,new,why\nlib.py,return n // 2\\n,,deleted line\n")
        rows = run.load(p)
        self.assertEqual(rows[0]["old"], "return n // 2\n")
        self.put("m.csv", "file,old,new,why\nlib.py,return n // 2,,\n")
        with self.assertRaises(ValueError):
            run.load(p)

    def test_exit_code_is_zero_only_when_every_mutant_is_caught(self):
        self.put("mutants.csv", "file,old,new,why\nlib.py,n // 2,n // 3,wrong divisor\n")
        self.assertEqual(run.main([self.d]), 0)
        self.put("mutants.csv", "file,old,new,why\nlib.py,n // 2,n // 3,wrong divisor\nlib.py,n // 2,int(n / 2),same answer\n")
        self.assertEqual(run.main([self.d]), 1)


if __name__ == "__main__":
    unittest.main()
