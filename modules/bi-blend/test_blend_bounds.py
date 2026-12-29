import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import blend
import dbconnect as db

HERE = Path(__file__).parent


class BlendBounds(unittest.TestCase):
    def database(self, sql):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        path = Path(d.name, "sample.db")
        con = sqlite3.connect(path)
        con.executescript(sql)
        con.close()
        obj = db.SQLite(path)
        self.addCleanup(obj.con.close)
        return obj

    def test_dbc01(self):
        for fn in ('"readfile"', 'read_text', 'glob', 'duckdb_secrets'):
            with self.assertRaises(db.ReadOnlyRefused):
                db.guard("SELECT " + fn + "()")

    def test_dbc02(self):
        for name in ("zip_code", "phone_number", "email_addr", "date_of_birth", "street_address_1", "patient_ssn_last4"):
            self.assertTrue(db.is_identifier({"tables": []}, dict(primary_key=[], foreign_keys=[]), name))

    def test_dbc03(self):
        cat = db.catalog(self.database("CREATE TABLE _derpy_comments(other TEXT);"))
        self.assertEqual(cat["tables"][0]["name"], "_derpy_comments")

    def test_dbc04(self):
        cat = db.catalog(self.database('CREATE TABLE d("a,b" PRIMARY KEY); CREATE TABLE f(x REFERENCES d);'))
        self.assertEqual(cat["tables"][0]["primary_key"], ["a,b"])
        self.assertEqual(cat["tables"][1]["foreign_keys"][0]["ref_columns"], ["a,b"])

    def test_dbc05(self):
        self.assertEqual(db.safe_url("sqlite://test:test@[::1]:5432/db?servicefile=x"), "sqlite://[::1]:5432/db")
        self.assertNotIn("test", db.safe_url("postgres://test:test@host:bad/db"))

    def test_dbc06(self):
        conn = self.database("CREATE TABLE f(g,x); INSERT INTO f VALUES ('a',1), (NULL,1), ('(null)',2);" +
                             "INSERT INTO f VALUES ('a',NULL);" * 20)
        ir = dict(tables=[dict(name="f", source=dict(db_table="f"), measures=[dict(name="m", formula="m")])])
        with patch.object(blend.b, "parse_formula", return_value=dict(table="f", op="sum", column="x")):
            results = blend.db_witness(conn, ir, [("m", "f.g")])["checks"][0]["results"]
            self.assertIsNone(results["a"]["value"])
            self.assertEqual(len(results), 3)

    def test_dbc07(self):
        for name in ("blend_page.html", "blend.html"):
            page = (HERE / name).read_text(encoding="utf-8")
            self.assertLess(page.index("$('#conn').innerHTML"), page.index("$('#conn').querySelectorAll"))

    def test_dbc08(self):
        xml = blend.tableau_connection(dict(kind="postgres", server="db", port=5432, dbname="db"), "[::1]:5433")
        self.assertIn('server="::1"', xml)
        self.assertIn('port="5433"', xml)

    def test_baseline(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "test_blend.py").write_text("raise RuntimeError('broken baseline')")
            r = subprocess.run([sys.executable, str(HERE.resolve() / "mutate.py")], cwd=d, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("baseline", r.stderr.lower())
            self.assertNotIn("CAUGHT", r.stdout)
