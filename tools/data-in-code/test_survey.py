# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""survey.py finds data written as code, and leaves logic alone.   python tools/data-in-code/test_survey.py"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import survey  # noqa: E402

PY = '''
TABLE = [
    {"id": "a", "n": 1},
    {"id": "b", "n": 2},
    {"id": "c", "n": 3},
    {"id": "d", "n": 4},
    {"id": "e", "n": 5},
]
LOGIC = [
    f(1),
    g(2),
    h(3),
    k(4),
    m(5),
]
def q(db):
    return db.execute("""SELECT a, b
        FROM t
        WHERE a > 1""")
'''
JS = '''const MAP = {
  a: 'one',
  b: 'two',
  c: 'three',
  d: 'four',
  e: 'five',
};
const small = {a: 1};
'''


class Survey(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.d, "m"))
        open(os.path.join(self.d, "m", "x.py"), "w").write(PY)
        open(os.path.join(self.d, "m", "y.js"), "w").write(JS)
        open(os.path.join(self.d, "m", "test_x.py"), "w").write(PY)   # tests are left out

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_finds_tables_maps_and_sql_but_not_logic(self):
        found, note = survey.run(self.d)
        got = {(r["path"], r["name"], r["shape"]) for r in found}
        self.assertIn(("m/x.py", "TABLE", "table"), got)
        self.assertIn(("m/x.py", "call", "sql"), got)
        self.assertFalse(any(r["name"] == "LOGIC" and r["shape"] != "mixed" for r in found), got)
        self.assertFalse(any(r["path"] == "m/test_x.py" for r in found))

    def test_finds_maps_in_javascript(self):
        """Needs node and acorn. Without them this says so as a skip instead of passing quietly (audit3, AG-P1-15),
        and CI sets DERPY_REQUIRE_ACORN=1 so a missing acorn there fails."""
        found, note = survey.run(self.d)
        if not note.startswith("parsed"):
            if os.environ.get("DERPY_REQUIRE_ACORN") == "1":
                self.fail("DERPY_REQUIRE_ACORN=1 but JavaScript wasn't parsed: %s" % note)
            self.skipTest("JavaScript wasn't parsed (needs node + acorn on NODE_PATH): %s" % note)
        got = {(r["path"], r["name"], r["shape"]) for r in found}
        self.assertIn(("m/y.js", "MAP", "map"), got)
        self.assertFalse(any(r["name"] == "small" for r in found))


if __name__ == "__main__":
    unittest.main()
