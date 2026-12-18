# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""rowkit: typed rows folders, the type crosswalk, and the drift check against the kernel's own maps.
    python test_rowkit.py"""
import ast
import csv
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import rowkit  # noqa: E402

FOLDERS = ["semantic-layer/campaign/rows", "modules/switchboard/genesis", "semantic-layer/ux/rows/pipeline", "semantic-layer/ux/rows/process"]


def folder(files):
    d = tempfile.mkdtemp()
    for name, text in files.items():
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            f.write(text)
    return d


class Cast(unittest.TestCase):
    def test_types(self):
        self.assertEqual(rowkit.cast("7", "int"), 7)
        self.assertIsNone(rowkit.cast("", "int?"))
        self.assertIsNone(rowkit.cast("", "text?"))
        self.assertEqual(rowkit.cast("", "text"), "")
        self.assertEqual(rowkit.cast("12", "num|text"), 12)
        self.assertEqual(rowkit.cast("1.5", "num|text"), 1.5)
        self.assertEqual(rowkit.cast("Gnome", "num|text"), "Gnome")
        self.assertEqual(rowkit.cast("a|b", "list"), ["a", "b"])
        self.assertEqual(rowkit.cast("", "list"), [])
        self.assertEqual(rowkit.cast("a|", "list|text"), ["a"])
        self.assertEqual(rowkit.cast("a", "list|text"), "a")
        self.assertIs(rowkit.cast("yes", "bool"), True)
        self.assertIs(rowkit.cast("", "bool"), False)

    def test_refusals(self):
        """Known-bad: a word in an int column, a maybe in a bool column, a type nobody declared."""
        for v, t in (("three", "int"), ("", "int"), ("maybe", "bool"), ("x", "colour")):
            with self.assertRaises(ValueError, msg=(v, t)):
                rowkit.cast(v, t)

    def test_every_type_has_a_row_and_a_reading(self):
        with open(os.path.join(HERE, "types.csv"), encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rowkit.cast("1", r["type"])   # raises if a declared type has no reading


class Folders(unittest.TestCase):
    def test_load_names_the_bad_cell(self):
        d = folder({"columns.csv": "table,column,type,meaning\nt,a,int,\nt,b,text,\n", "t.csv": "a,b\n1,x\nzz,y\n"})
        try:
            with self.assertRaises(ValueError) as e:
                rowkit.Rows(d).table("t")
            self.assertIn("line 3 column a", str(e.exception))
        finally:
            shutil.rmtree(d)

    def test_header_must_match_the_declaration(self):
        d = folder({"columns.csv": "table,column,type,meaning\nt,a,int,\n", "t.csv": "a,extra\n1,x\n"})
        try:
            with self.assertRaises(ValueError):
                rowkit.Rows(d).table("t")
        finally:
            shutil.rmtree(d)

    def test_unknown_type_is_refused_at_open(self):
        d = folder({"columns.csv": "table,column,type,meaning\nt,a,colour,\n", "t.csv": "a\n1\n"})
        try:
            with self.assertRaises(ValueError):
                rowkit.Rows(d)
        finally:
            shutil.rmtree(d)

    def test_a_returned_row_is_a_copy(self):
        d = folder({"columns.csv": "table,column,type,meaning\nt,a,int,\n", "t.csv": "a\n1\n"})
        try:
            R = rowkit.Rows(d)
            R.table("t")[0]["a"] = 99
            self.assertEqual(R.table("t")[0]["a"], 1)
        finally:
            shutil.rmtree(d)

    def test_every_rows_folder_in_the_repository_loads(self):
        for rel in FOLDERS:
            R = rowkit.Rows(os.path.join(ROOT, rel))
            for table in R.columns:
                R.table(table)


class TypeMaps(unittest.TestCase):
    def test_every_map_has_rows_and_an_index_row(self):
        idx = {r["map"] for r in rowkit._read("typemap_index.csv")}
        used = {r["map"] for r in rowkit._read("typemaps.csv")}
        self.assertEqual(idx, used)

    def test_fallback_and_lookup(self):
        m = rowkit.type_map("osi.to.postgres.tpcds")
        self.assertEqual(m["Decimal"], "numeric(7,2)")
        self.assertEqual(m.get("Mystery", m.fallback), "varchar(20)")
        with self.assertRaises(KeyError):
            rowkit.type_map("no.such.map")

    def test_kernel_maps_agree_with_the_rows(self):
        """The kernel's Power BI and Tableau writers keep their own literals (the kernel is reviewed on its own);
        the crosswalk rows must say exactly what they say, so a change in either is caught."""
        src = open(os.path.join(ROOT, "kernel", "bi_roundtrip.py"), encoding="utf-8").read()
        lits = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.walk(ast.parse(src))
                if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id.endswith("_TYPE")
                and isinstance(n.value, ast.Dict)}
        for r in rowkit._read("typemap_index.csv"):
            if r["used_by"] != "kernel/bi_roundtrip.py":
                continue
            name = {"interchange.to.tmdl": "_TMDL_TYPE", "interchange.to.powerquery": "_M_TYPE",
                    "interchange.to.tableau": "_TAB_TYPE", "interchange.to.tableau_remote": "_REMOTE_TYPE",
                    "tmdl.to.interchange": "_FROM_TOM_TYPE"}[r["map"]]
            self.assertEqual(dict(rowkit.type_map(r["map"])), lits[name], r["map"])

    def test_no_new_lossy_round_trip(self):
        p = subprocess.run([sys.executable, os.path.join(HERE, "typecheck.py")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)

    def test_missing_reverse_row_uses_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("typecheck.py", "typemap_index.csv", "typemap_losses.csv"):
                shutil.copyfile(os.path.join(HERE, name), os.path.join(tmp, name))
            rows = rowkit._read("typemaps.csv")
            with open(os.path.join(tmp, "typemaps.csv"), "w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(r for r in rows if not (r["map"] == "osi.to.kernel"
                                                          and r["from_type"] in ("Integer", "String")))
            p = subprocess.run([sys.executable, "typecheck.py"], cwd=tmp, capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertIn("NEW  round_trip kernel.to.osi then osi.to.kernel: integer -> text", p.stdout)
            self.assertNotIn("text -> text", p.stdout)

    def test_empty_reverse_map_still_uses_fallback(self):
        import typecheck
        from unittest.mock import patch

        read = typecheck.read
        for reverse, forward, source, fallback in (
            ("osi.to.kernel", "kernel.to.osi", "integer", "text"),
            ("kernel.to.interchange", "interchange.to.kernel", "date", "string"),
            ("csvw.to.interchange", "interchange.to.csvw", "decimal", "string"),
        ):
            def without_reverse(name):
                rows = read(name)
                return [r for r in rows if r["map"] != reverse] if name == "typemaps.csv" else rows

            with self.subTest(reverse=reverse), patch.object(typecheck, "read", without_reverse):
                self.assertIn(("round_trip", forward, reverse, source, fallback), typecheck.findings())

    def test_typecheck_catches_a_new_loss(self):
        """Known-bad: a map that turns date into string must be reported as new."""
        saved = open(os.path.join(HERE, "typemaps.csv"), encoding="utf-8").read()
        try:
            with open(os.path.join(HERE, "typemaps.csv"), "a", encoding="utf-8") as f:
                f.write("kernel.to.interchange,date,string\n")
            p = subprocess.run([sys.executable, os.path.join(HERE, "typecheck.py")], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            self.assertIn("NEW", p.stdout)
        finally:
            with open(os.path.join(HERE, "typemaps.csv"), "w", encoding="utf-8") as f:
                f.write(saved)


if __name__ == "__main__":
    unittest.main()
