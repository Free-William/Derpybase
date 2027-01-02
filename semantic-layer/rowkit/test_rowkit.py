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
    def test_list_cells_are_copies_too(self):
        """audit3 AG-P2-2: table() copied each row but shared its list cells with the cache."""
        d = folder({"columns.csv": "table,column,type,meaning\na,tags,list,tags\n", "a.csv": "tags\nx|y\n"})
        self.addCleanup(shutil.rmtree, d)
        R = rowkit.Rows(d)
        for _ in range(2):            # the first call fills the cache, the second reads it
            R.table("a")[0]["tags"].append("changed")
        self.assertEqual(R.table("a")[0]["tags"], ["x", "y"])

    def test_schema_keys_must_be_unambiguous(self):
        for field, first in (("type", "text"), ("table", "b"), ("column", "other")):
            d = folder({"columns.csv": f"{field},table,column,type,meaning\n{first},a,id,int,key\n",
                        "a.csv": "id\n007\n"})
            self.addCleanup(shutil.rmtree, d)
            for strict in (False, True):
                with self.subTest(field=field, strict=strict):
                    with self.assertRaisesRegex(ValueError, f"columns.csv.*duplicate.*{field}"):
                        rowkit.Rows(d, strict=strict)

    def test_conflicting_column_types(self):
        header = "table,column,type,meaning\n"
        for first, second in (("text", "int"), ("int", "text")):
            d = folder({"columns.csv": header + f"a,id,{first},key\na,id,{second},key\n",
                        "a.csv": "id\n007\n"})
            self.addCleanup(shutil.rmtree, d)
            for strict in (False, True):
                with self.subTest(first=first, strict=strict):
                    with self.assertRaisesRegex(ValueError, f"columns.csv line 3: .*a.id.*{first}.*{second}"):
                        rowkit.Rows(d, strict=strict).table("a")

    def test_column_types_are_local_to_each_table(self):
        d = folder({"columns.csv": "table,column,type,meaning\na,id,text,key\nb,id,int,key\na,id,text,key\n",
                    "a.csv": "id\n007\n", "b.csv": "id\n007\n"})
        self.addCleanup(shutil.rmtree, d)
        rows = rowkit.Rows(d, strict=True)
        self.assertEqual(rows.tuples("a"), [("007",)])
        self.assertEqual(rows.tuples("b"), [(7,)])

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
    def test_failed_load_never_serves_partial_maps(self):
        from unittest.mock import patch

        first = "demo,int,integer\n"
        last = "demo,date,day\n"
        header = "map,from_type,to_type\n"
        d = folder({"typemap_index.csv": "map,fallback\ndemo,text\n",
                    "typemaps.csv": header + first + "unknown,x,y\n" + last})
        self.addCleanup(shutil.rmtree, d)
        with patch.object(rowkit, "HERE", d), patch.object(rowkit, "_MAPS", None):
            for attempt in range(2):
                with self.subTest(attempt=attempt), self.assertRaisesRegex(ValueError, "unknown"):
                    rowkit.type_map("demo")
            with open(os.path.join(d, "typemaps.csv"), "w", encoding="utf-8") as f:
                f.write(header + first + last)
            recovered = rowkit.type_map("demo")
            self.assertEqual(recovered, {"int": "integer", "date": "day"})
            self.assertEqual(recovered.fallback, "text")

    def test_yourlayer_covers_every_readable_tmdl_type(self):
        embedded = rowkit.type_map("tmdl.to.powerquery.yourlayer")
        direct = rowkit.type_map("interchange.to.powerquery")
        for spelling, kind in rowkit.type_map("tmdl.to.interchange").items():
            with self.subTest(spelling=spelling):
                self.assertEqual(embedded[spelling], direct[kind])

    def test_embedded_powerquery_types(self):
        import sqlite3
        sys.path.insert(0, os.path.join(ROOT, "modules", "bi-your-layer"))
        import your_layer

        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "demo.db")
            con = sqlite3.connect(db)
            con.execute("CREATE TABLE Events (value, day)")
            con.execute("INSERT INTO Events VALUES ('2026-12-21 16:45:12', '2026-12-21')")
            con.commit()
            con.close()
            for kind, expected in [("dateTime", "type datetime"), ("datetime", "type datetime"),
                                   ("boolean", "type logical")]:
                with self.subTest(kind=kind):
                    model = (f"table Events\n\tcolumn value\n\t\tdataType: {kind}\n\t\tsourceColumn: value\n"
                             "\tcolumn day\n\t\tdataType: dateTime\n\t\tsourceColumn: day\n"
                             "\t\tannotation UnderlyingDateTimeDataType = Date\n"
                             "\tpartition Events = m\n\t\tsource =\n\t\t\tPostgreSQL.Database()\n")
                    result = your_layer._embedded(model, {}, db)
                    self.assertIn('{"value", %s}, {"day", type date}' % expected, result)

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

    def test_typecheck_catches_direct_disagree_drift(self):
        """Known-bad: changing the direct Power Query date type must not match the accepted disagreement row."""
        with open(os.path.join(HERE, "typemaps.csv"), encoding="utf-8") as f:
            orig = f.read()
        key = "interchange.to.powerquery,date,type date\n"
        self.assertEqual(orig.count(key), 1)
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("typecheck.py", "typemap_index.csv", "typemap_losses.csv"):
                shutil.copyfile(os.path.join(HERE, name), os.path.join(tmp, name))
            for mutated in ("type text", "type logical"):
                with self.subTest(direct=mutated):
                    with open(os.path.join(tmp, "typemaps.csv"), "w", encoding="utf-8", newline="") as f:
                        f.write(orig.replace(key, f"interchange.to.powerquery,date,{mutated}\n"))
                    p = subprocess.run([sys.executable, "typecheck.py", "--all"], cwd=tmp,
                                       capture_output=True, text=True)
                    self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
                    self.assertIn("NEW  disagree", p.stdout)
                    self.assertIn(f"(direct {mutated})", p.stdout)

    def test_typecheck_disagree_resolves_declared_fallback(self):
        """A missing row on either side of a disagreement must resolve through its declared fallback."""
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("typecheck.py", "typemap_losses.csv"):
                shutil.copyfile(os.path.join(HERE, name), os.path.join(tmp, name))
            idx_rows = rowkit._read("typemap_index.csv")
            map_rows = rowkit._read("typemaps.csv")
            cases = [
                ("first", "interchange.to.tmdl", "int64", "string", "int64 -> type text (direct Int64.Type)"),
                ("undefined", "interchange.to.tmdl", "int64", "", None),
                ("direct", "interchange.to.powerquery", "date", "type text", "(direct type text)"),
                ("composed", "tmdl.to.powerquery.yourlayer", "int64", "type text", "int64 -> type text (direct Int64.Type)"),
            ]
            for label, target_map, drop_key, fallback, expected in cases:
                with self.subTest(side=label):
                    with open(os.path.join(tmp, "typemap_index.csv"), "w", encoding="utf-8", newline="") as f:
                        w = csv.DictWriter(f, fieldnames=list(idx_rows[0]))
                        w.writeheader()
                        for r in idx_rows:
                            row = dict(r)
                            if row["map"] == target_map:
                                row["fallback"] = fallback
                            if label == "undefined" and row["map"] == "tmdl.to.powerquery.yourlayer":
                                row["fallback"] = "type text"
                            w.writerow(row)
                    with open(os.path.join(tmp, "typemaps.csv"), "w", encoding="utf-8", newline="") as f:
                        w = csv.DictWriter(f, fieldnames=list(map_rows[0]))
                        w.writeheader()
                        w.writerows(r for r in map_rows if not (r["map"] == target_map and r["from_type"] == drop_key))
                    p = subprocess.run([sys.executable, "typecheck.py", "--all"], cwd=tmp,
                                       capture_output=True, text=True)
                    if expected is None:
                        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                        continue
                    self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
                    self.assertIn("NEW  disagree", p.stdout)
                    self.assertIn(expected, p.stdout)


if __name__ == "__main__":
    unittest.main()
