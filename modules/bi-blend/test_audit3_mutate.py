# SPDX-License-Identifier: Apache-2.0
"""Audit 3 (2026-12-26, Antigravity P1-15c): bi-blend's mutation check edited blend.py and dbconnect.py in place with
no try/finally, counted any non-zero exit (a crash included) as caught, and always exited 0. It now runs on the
shared runner (tools/mutate/run.py): the unmutated suite first, every mutant in a temporary copy, a crash is not a
catch, and a survivor exits non-zero."""
import os
import runpy
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "..", "..", "tools", "mutate", "run.py")


class Mutate(unittest.TestCase):
    def test_mutate_never_writes_the_source(self):
        src = open(os.path.join(HERE, "mutate.py"), encoding="utf-8").read()
        self.assertNotIn('open(f, "w")', src)
        self.assertNotIn("shutil.move", src)
        self.assertIn(os.path.join("tools", "mutate", "run.py").replace(os.sep, '", "'), src.replace("/", '", "'))

    def test_every_break_is_a_row_that_applies_once(self):
        R = runpy.run_path(RUN)
        rows = R["load"](os.path.join(HERE, "mutants.csv"))
        self.assertEqual(len(rows), 43)
        for m in rows:
            with open(os.path.join(HERE, m["file"]), encoding="utf-8") as f:
                self.assertEqual(f.read().count(m["old"]), 1, m["why"])

    def test_the_runner_judges_strictly(self):
        R = runpy.run_path(RUN)
        self.assertEqual(R["verdict"](1, "Traceback\nSyntaxError: x\n"), "crash")       # a crash is not a catch
        self.assertEqual(R["verdict"](0, "Ran 3 tests\nOK\n"), "survived")
        self.assertNotIn("crash", R["COUNTED"])


if __name__ == "__main__":
    unittest.main()
