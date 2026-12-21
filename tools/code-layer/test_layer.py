# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The code layer on a tiny invented repository: shapes are found, every member derives back exactly, a wrong
fill is caught, cuts are measured, and nothing too small or too different is called a template."""
import ast
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layer  # noqa: E402

READ_A = '''
import csv, os
HERE = "."
def read_people(name):
    """Load people."""
    with open(os.path.join(HERE, name), encoding="utf-8", newline="") as f:
        out = list(csv.DictReader(f))
    for r in out:
        r["seen"] = r.get("seen", "no")
    return out
'''
READ_B = '''
import csv, os
ROWS = "rows"
def load_pets(path):
    with open(os.path.join(ROWS, path), encoding="utf-8", newline="") as fh:
        out = list(csv.DictReader(fh))
    for r in out:
        r["kind"] = r.get("kind", "cat")
    return out

def tiny(x):
    return x + 1

def other(a, b):
    total = 0
    for i in range(a):
        for j in range(b):
            total += i * j - (i + j) // 2 + abs(i - j) % 3
    return total
'''
USE = '''
from b.pets import load_pets
def main():
    pets = load_pets("p.csv")
    return len(pets)
'''


class Layer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp()
        for rel, src in (("a/people.py", READ_A), ("b/pets.py", READ_B), ("c/use.py", USE)):
            os.makedirs(os.path.join(cls.root, os.path.dirname(rel)), exist_ok=True)
            with open(os.path.join(cls.root, rel), "w") as f:
                f.write(src)
        cls.out = os.path.join(cls.root, "_out")
        cls.r = layer.run(cls.root, cls.out, False)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root)

    def test_one_shape_across_two_folders(self):
        fams = self.r["fams"]
        self.assertEqual(len(fams), 1)
        ids = sorted(m["id"] for m in fams[0]["members"])
        self.assertEqual(ids, ["py:a/people.py::read_people", "py:b/pets.py::load_pets"])
        self.assertEqual(fams[0]["groups"], ["a", "b"])

    def test_every_member_derives_from_text_and_fills(self):
        rep = self.r["report"]
        self.assertEqual(rep["rebuilt"], rep["template_members"])
        self.assertEqual(rep["derived_from_text"], rep["template_members"])
        row = [s for s in self.r["shapes"] if s[0] == "T001"][0]
        self.assertRegex(row[1], r"^py-[0-9a-f]{12}$")
        text = row[3]
        self.assertIn("{1}", text)
        self.assertIn("csv.DictReader", text)  # fixed words stay written in

    def test_a_wrong_fill_is_caught(self):
        fam = self.r["fams"][0]
        text = layer.template_text(fam)
        m, fl = fam["members"][0], fam["fills"][0]
        blanks = {k + 1: fl[layer.MARK + str(i + 1)] for k, i in enumerate(fam["varying"])}
        orig = layer.copy.deepcopy(m["node"])
        orig.body = layer.strip_doc(orig)[1]
        self.assertTrue(layer.derive_ok(text, blanks, orig))
        bad = dict(blanks)
        bad[1], bad[2] = bad[2], bad[1]
        self.assertFalse(layer.derive_ok(text, bad, orig))

    def test_small_and_unlike_functions_are_not_templates(self):
        members = {m["id"] for f in self.r["fams"] for m in f["members"]}
        self.assertNotIn("py:b/pets.py::tiny", members)
        self.assertNotIn("py:b/pets.py::other", members)

    def test_imported_call_is_a_link(self):
        f = {x["id"]: x for x in self.r["fns"]}
        links = layer.link_calls(self.r["fns"], {"c/use.py": {"load_pets"}})
        self.assertIn(("py:c/use.py::main", "py:b/pets.py::load_pets", "imported, unique name"), links)
        self.assertIn("py:c/use.py::main", f)

    def test_cuts_measure_split_shapes(self):
        cuts = {c["cut"]: c for c in self.r["cuts"]}
        self.assertEqual(cuts["repo"]["templates_split"], 1)
        self.assertEqual(cuts["templates"]["templates_split"], 0)
        self.assertGreater(cuts["repo"]["repeated_lines_across_groups"], 0)

    def test_objects_are_tall_rows_with_origin(self):
        with open(os.path.join(self.out, "objects.csv")) as f:
            head = f.readline().strip()
            rows = f.read()
        self.assertEqual(head, "entity,attr,value,origin")
        self.assertIn("py:b/pets.py::load_pets,fills,T001", rows)
        self.assertIn("inferred: imported, unique name", rows)

    def test_each_card_carries_its_robustness_rows(self):
        with open(os.path.join(self.out, "cards.csv")) as f:
            lines = [l.split(",") for l in f.read().splitlines()[1:]]
        key = [s for s in self.r["shapes"] if s[0] == "T001"][0][1]
        rows = [l[1] for l in lines if l[0] == key]
        for attr in ("kind", "members", "rebuilt", "derived", "tests_reaching", "blank:1:kind", "blank:1:distinct"):
            self.assertIn(attr, rows)
        self.assertEqual(rows.count("member"), 2)

    def test_framer_keeps_fstring_text_fixed(self):
        fn = ast.parse('def f(x):\n    return f"total {x} rows"').body[0]
        fr = layer.frame(fn)
        self.assertIn("total ", ast.dump(fr["tree"]))


if __name__ == "__main__":
    unittest.main()
