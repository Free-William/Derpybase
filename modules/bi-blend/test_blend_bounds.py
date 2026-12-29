import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import blend
import dbconnect as db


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
        repo = HERE.parent.parent
        cases = (
            ("raise RuntimeError('broken baseline')\n", [], 2, "broken baseline"),
            ("import unittest\nclass S(unittest.TestCase):\n    @unittest.skip('no Postgres')\n    def test_s(self): pass\n",
             [], 3, "skips 1 test"),
            ("", [], 2, "Ran 0 tests"),
            ("", ["--suite", "python -c \"import sys; sys.stderr.write('Ran 0 tests in 0.000s\\n\\nOK\\n')\""],
             2, "ran 0 tests"),
        )
        for body, extra, code, marker in cases:
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                (root / "tools" / "mutate").mkdir(parents=True)
                (root / "tools" / "mutate" / "run.py").write_bytes((repo / "tools" / "mutate" / "run.py").read_bytes())
                mod = root / "modules" / "bi-blend"
                mod.mkdir(parents=True)
                (mod / "mutate.py").write_bytes((HERE / "mutate.py").read_bytes())
                (mod / "mutate.csv").write_bytes((HERE / "mutate.csv").read_bytes())
                (mod / "mutants.csv").write_text("file,old,new,why\nblend.py,x = 1,x = 2,sample\n", encoding="utf-8")
                (mod / "blend.py").write_text("x = 1\n", encoding="utf-8")
                (mod / "test_blend.py").write_text(body, encoding="utf-8")
                r = subprocess.run([sys.executable, str(mod / "mutate.py")] + extra,
                                   cwd=HERE.parent, capture_output=True, text=True)
                out = r.stdout + "\n" + r.stderr
                self.assertEqual(r.returncode, code, out)
                self.assertIn(marker, out)
                self.assertNotIn("CAUGHT", out)

    def test_identifier_context(self):
        conn = self.database('CREATE TABLE t("glob"); INSERT INTO t VALUES (7);')
        for field in ('[glob]', '`glob`', '"glob"'):
            with self.assertRaises(db.ReadOnlyRefused):
                db.guard("SELECT " + field + " /* comment */ (1)")
            self.assertEqual(conn.query("SELECT " + field + " AS v FROM t"), [{"v": 7}])

    def test_comment_relation(self):
        conn = self.database("CREATE TABLE t(x); CREATE TABLE _derpy_comments(tbl,col,comment);"
                             "INSERT INTO _derpy_comments VALUES ('t',NULL,'note');")
        with patch.object(conn, "rel", wraps=conn.rel) as rel:
            self.assertEqual(db.catalog(conn)["tables"][0]["comment"], "note")
            rel.assert_any_call("_derpy_comments")

    def test_file_urls(self):
        for url in ("sqlite:///C:/example.db", "sqlite:////tmp/example.db", "duckdb:///example.db"):
            self.assertEqual(db.safe_url(url + "?password=x&mode=ro"), url + "?mode=ro")
        conn = self.database("CREATE TABLE t(x);")
        reopened = db.connect(db.safe_url("sqlite:///" + str(conn.path)))
        self.addCleanup(reopened.con.close)
        self.assertEqual(reopened.query("SELECT * FROM t"), [])


if __name__ == "__main__":
    unittest.main()
