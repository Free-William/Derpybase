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

    def test_carried_hold_is_one_held_cell_and_none_once_released(self):   # NB67 follow-up
        sys.path.insert(0, IO)
        import io_core as ioc
        k = ioc.k
        p = os.path.join(self.tmp, "carried")
        conn = ioc.open_store(p)

        def terms(batch, at, rows):
            k.stage(conn, batch, [{"source_row": "%s.%s" % (e, a), "entity": e, "attr": a, "value": v, "source": "t",
                                   "origin": "supplied"} for e, a, v in rows])
            k.admit(conn, batch, at)
        terms("dict", "2026-01-01T00:00:00Z", [("term:thing_colour", "meaning", "colour"), ("term:thing_colour", "type", "code"),
                                               ("term:thing_colour", "allowed", "red|blue"), ("term:thing_name", "meaning", "name"),
                                               ("term:thing_name", "type", "text")])
        k.stage(conn, "b1", [{"source_row": "r1.%s" % a, "entity": "thing:A", "attr": a, "value": v, "source": "t", "origin": "observed"}
                             for a, v in (("thing_name", "Anvil"), ("thing_colour", "green"))])
        k.admit(conn, "b1", "2026-01-02T00:00:00Z")
        k.decide(conn, "D1", "term:thing_colour", "retry", "recheck", "steward", "2026-01-03T00:00:00Z", effect="release")
        k.retry_holds(conn, "b1-retry", "2026-01-03T00:00:00Z", "D1")   # green is held again: the hold is carried

        def held():
            html = os.path.join(self.tmp, "carried.html")
            r = run("store_studio.py", p, html)
            self.assertEqual(r.returncode, 0, r.stderr)
            return [len(t["holds"]) for t in self.page_data(html)["tables"] if t["name"] == "thing"]
        self.assertEqual(held(), [1])
        terms("dict2", "2026-01-04T00:00:00Z", [("term:thing_colour", "allowed", "red|blue|green")])
        k.decide(conn, "D2", "term:thing_colour", "add green", "green is real", "steward", "2026-01-04T00:00:00Z", effect="release")
        k.retry_holds(conn, "b1-retry2", "2026-01-04T00:00:00Z", "D2")
        conn.close()
        self.assertEqual(held(), [0])

    # ---------------------------------------------------------------- audit3 (2026-12-26)
    def test_audit3_store_path_with_uri_characters(self):
        """AG-P2-3: the store path went into a SQLite URI unescaped, so a folder named with ? or # opened the wrong
        file (or none). Path.as_uri() quotes it."""
        # ? can't be in a Windows file name; # and %41 still break an unquoted URI there
        odd = os.path.join(self.tmp, "a#c %41 d" if os.name == "nt" else "a?b#c %41 d")
        os.makedirs(odd, exist_ok=True)
        import shutil
        store = os.path.join(odd, "store")
        shutil.copy(self.store, store)
        html = os.path.join(self.tmp, "odd.html")
        r = run("store_studio.py", store, html)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.page_data(html)["tables"][0]["name"], "budget")

    def test_audit3_hostile_column_and_big_measure_in_a_browser(self):
        """AG-P0-9c and AG-P2-3 (Math.min spread): see test_audit3_store_studio.js."""
        import shutil
        if not shutil.which("node"):
            self.skipTest("needs node")
        sys.path.insert(0, HERE)
        import store_studio as ss
        evil = 'x"><img src=x onerror="window.__xss=1">'
        n = 300000
        data = {"store": "s", "built_at": "now", "tables": [{"name": "t", "holds": [],
                "cols": [{"name": evil, "type": "text", "meaning": "", "approval": "approved", "unit": ""},
                         {"name": "big_amount", "type": "decimal", "meaning": "", "approval": "approved", "unit": ""}],
                "rows": [{evil: "v%d" % (i % 3), "big_amount": i, "__id": str(i), "__held": [], "__proposed": []} for i in range(n)]}]}
        real = ss.payload
        ss.payload = lambda store: data
        try:
            html = os.path.join(self.tmp, "hostile.html")
            ss.build("ignored", html)
        finally:
            ss.payload = real
        r = subprocess.run(["node", os.path.join(HERE, "test_audit3_store_studio.js"), html], capture_output=True,
                           text=True, timeout=300, cwd=HERE)
        out = (r.stdout + r.stderr).strip()
        if out.startswith("SKIP"):
            self.skipTest(out)
        self.assertEqual(r.returncode, 0, out)


if __name__ == "__main__":
    unittest.main()
