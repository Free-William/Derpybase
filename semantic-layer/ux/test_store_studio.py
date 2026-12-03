# SPDX-License-Identifier: Apache-2.0
"""Witnesses for store_studio.py: a store made by bring_in becomes one offline page, held cells stay held,
and the failure cases give a one-line reason and a nonzero exit.  python3 -m unittest test_store_studio"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
IO = os.path.join(HERE, "..", "..", "modules", "data-io")
CSV = "date,category,amount,note\n2026-11-01,food,10.50,a\n2026-11-02,food,,b\n2026-11-09,fuel,40,c\n"


def read(p, mode="r"):
    with open(p, mode) as fh:
        return fh.read()


def run(*args):
    return subprocess.run([sys.executable] + list(args), capture_output=True, text=True, cwd=HERE)


class StoreStudio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        src = os.path.join(cls.tmp, "budget.csv")
        with open(src, "w") as fh:
            fh.write(CSV)
        out = os.path.join(cls.tmp, "plan")
        cls.store = os.path.join(cls.tmp, "store")
        for a in (["plan", src, out], ["approve", os.path.join(out, "mapping.csv"), "budget"],
                  ["load", src, os.path.join(out, "mapping.csv"), cls.store]):
            r = run(os.path.join(IO, "bring_in.py"), *a)
            assert r.returncode == 0, r.stderr

    def page_data(self, html):
        m = re.search(r'<script id="data" type="application/json">(.*?)</script>', read(html), re.S)
        return json.loads(m.group(1).replace("<\\/", "</"))

    def test_store_becomes_one_page(self):
        html = os.path.join(self.tmp, "yours.html")
        r = run("store_studio.py", self.store, html)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("1 table, 3 rows, 1 held cells", r.stdout)
        d = self.page_data(html)
        t = d["tables"][0]
        self.assertEqual(t["name"], "budget")
        self.assertEqual({c["name"]: c["type"] for c in t["cols"]}, {"date": "date", "category": "text", "amount": "decimal", "note": "text"})
        # the blank amount is held, never written as a zero, and the hold keeps its code
        blank = [r for r in t["rows"] if r["amount"] is None]
        self.assertEqual(len(blank), 1)
        self.assertEqual(blank[0]["__held"], ["amount"])
        self.assertEqual([(h["col"], h["code"]) for h in t["holds"]], [("amount", "HOLD-BLANK")])
        self.assertAlmostEqual(sum(r["amount"] for r in t["rows"] if r["amount"] is not None), 50.5)
        # offline: no external scripts, styles or fetches
        page = read(html)
        self.assertNotRegex(page, r'<script[^>]+src=|<link[^>]+href=|fetch\(|XMLHttpRequest|localStorage|sessionStorage|document\.cookie')
        self.assertIn("--accent:", page)   # Studio's own colours, read from app.html

    def test_store_is_opened_read_only(self):
        before = os.path.getmtime(self.store), read(self.store, "rb")
        run("store_studio.py", self.store, os.path.join(self.tmp, "again.html"))
        self.assertEqual(read(self.store, "rb"), before[1])

    def test_no_store(self):
        r = run("store_studio.py", os.path.join(self.tmp, "nope"), os.path.join(self.tmp, "x.html"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("no store at", r.stderr)
        self.assertEqual(len(r.stderr.strip().splitlines()), 1)

    def test_not_a_store(self):
        p = os.path.join(self.tmp, "other.db")
        c = sqlite3.connect(p)
        c.execute("CREATE TABLE t (x)")
        c.close()
        r = run("store_studio.py", p, os.path.join(self.tmp, "x.html"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("isn't a DERPYBase store", r.stderr)

    def test_empty_store(self):
        sys.path.insert(0, IO)
        import io_core as ioc
        p = os.path.join(self.tmp, "empty")
        ioc.open_store(p).close()
        r = run("store_studio.py", p, os.path.join(self.tmp, "x.html"))
        self.assertEqual(r.returncode, 3)
        self.assertIn("no approved rows yet", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "x.html")))


if __name__ == "__main__":
    unittest.main()
