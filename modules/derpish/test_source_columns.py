import csv
import sqlite3
import unittest
from pathlib import Path

import compile as cc
import derpish as dl


class Columns(unittest.TestCase):
    def setUp(self):
        self.t = dl.Language()
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)

    def test_missing_and_control_endings(self):
        self.db.execute("CREATE TABLE files(file)")
        sql = cc.to_sql(self.t, "folder for", "door", "files")
        # C53 C20 applies to a missing source column value as well as a field expression.
        missing = "file name must be text"
        key = "folder for", "door"
        for result in (dl.run(self.t, *key, {"file": None}), cc.load_python(self.t, *key)(None)):
            self.assertIsInstance(result, dl.Held)
            self.assertEqual(result.note, missing)
        for name, reason in [(None, missing), ("a.É", "needs Unicode case folding"),
                             ("a.É\x00", "control character in file name"),
                             ("a\x7f.É", "control character in file name")]:
            self.db.execute("DELETE FROM files")
            self.db.execute("INSERT INTO files VALUES(?)", (name,))
            self.assertEqual(self.db.execute(sql).fetchone(), (None, reason))

    def test_endings(self):
        with Path(__file__).with_name("rows").joinpath("case-endings.csv").open(encoding="utf8") as f:
            cases = list(csv.DictReader(f))
        self.db.execute("CREATE TABLE files(k TEXT PRIMARY KEY, file) WITHOUT ROWID")
        self.db.executemany("INSERT INTO files VALUES(?,?)", reversed([(str(i), r["file"]) for i, r in enumerate(cases)]))
        key = "folder for", "door"
        sql = cc.to_sql(self.t, *key, "files")
        self.assertNotIn("src.rowid", sql)
        got = self.db.execute(sql + " ORDER BY rowid").fetchall()
        self.t.program(*key)["gives"] = "end"
        fn = cc.load_python(self.t, *key)
        ends = self.db.execute(cc.to_sql(self.t, *key, "files") + " ORDER BY rowid").fetchall()
        for r, row, end in zip(cases, got, ends, strict=True):
            self.assertEqual(fn(r["file"]), r["ending"])
            self.assertEqual(dl.run(self.t, *key, {"file": r["file"]}), r["ending"])
            if r["hold"]:
                self.assertEqual(row, (None, r["hold"]))
                self.assertEqual(end, row)
            else:
                self.assertEqual(end, (r["ending"], None))

    def test_declared_key(self):
        self.db.execute("CREATE TABLE visits(a, b, person, PRIMARY KEY(a, b)) WITHOUT ROWID")
        self.db.executemany("INSERT INTO visits VALUES(?,?,?)", [(2, 1, "B"), (1, 2, "A"), (1, 1, "C")])
        sql = cc.load_sql(self.db, self.t, "person of", "healthcare/returns", "visits")
        self.assertEqual(self.db.execute(sql).fetchall(), [("C",), ("A",), ("B",)])

    def test_case(self):
        key = "person of", "healthcare/returns"
        self.db.execute("CREATE TABLE visits(Person)")
        row = {"Person": "A"}
        for result in (dl.run(self.t, *key, {"visit": row}), cc.load_python(self.t, *key)(row),
                       cc.load_sql(self.db, self.t, *key, "visits")):
            self.assertEqual(result.kind, "cannot judge")
            self.assertIn("person", result.note)
            self.assertIn("Person", result.note)


if __name__ == "__main__":
    unittest.main()
