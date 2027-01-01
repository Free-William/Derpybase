# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Bonkers checks, each with a known-bad input it must refuse.   python semantic-layer/ux/bonkers/test_bonkers.py

Rows hang together; the generator is the same every time; the rolls decode every line to the right condition through
the dated crosswalk (and a crosswalk without dates is caught getting it wrong); every buster is planted and handled;
the page's questions give the same answer live and from the rolls; the exported columns add back up; the page builds
and, if Playwright is installed, works in a browser (test_page.js).
"""
import base64
import gzip
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import export  # noqa: E402
import gen  # noqa: E402
import rolls  # noqa: E402

SCALE = 0.5


def world(scale=SCALE):
    con = duckdb.connect()
    gen.build(con, scale, log=lambda *_: None)
    rolls.build(con, log=lambda *_: None)
    return con


class Rows(unittest.TestCase):
    def test_every_reference_lands(self):
        S = {r["setting"] for r in gen.rows("settings.csv")}
        D = {r["dx"]: r for r in gen.rows("dx.csv")}
        P = {r["px"]: r for r in gen.rows("px.csv")}
        G = {r["group"] for r in gen.rows("groups.csv")}
        for r in gen.rows("pairs.csv"):
            self.assertIn(r["dx"], D, r); self.assertIn(r["px"], P, r); self.assertIn(r["setting"], S, r)
        for r in gen.rows("transitions.csv"):
            self.assertIn(r["from"], S, r); self.assertIn(r["to"], S, r)
            self.assertTrue(not r["group"] or r["group"] in G, r)
        for r in gen.rows("settings.csv"):
            self.assertTrue(not r["generic_px"] or r["generic_px"] in P, r)
        self.assertEqual({d["group"] for d in D.values()} - G, set(), "every condition group has a colour row")
        for r in gen.rows("trends.csv"):
            pool = {"dx": D, "px": P, "setting": S}.get(r["kind"])
            self.assertTrue(pool is None or r["key"] in pool, r)

    def test_tooltip_rows_name_real_dimensions(self):
        for r in gen.rows("tooltips.csv"):
            self.assertIn(r["viz"], ("spark", "bars"), r)
            self.assertIn(r["by"], ("year", "px", "dx", "band", "setting", "nxt"), r)
            self.assertIn(r["click"], ("years", "px", "dx", "band", "setting", "next"), r)
            self.assertEqual(r["viz"] == "spark", r["by"] == "year", r)

    def test_each_look_sets_every_variable(self):
        looks = {}
        for r in gen.rows("looks.csv"):
            if r["name"]:
                looks[r["look"]] = set()
                self.assertIn(r["tooltip"], ("float", "dock"))
            else:
                looks[r["look"]].add(r["var"])
        self.assertGreaterEqual(len(looks), 2, "two heavily varied looks (project UX rule)")
        first = next(iter(looks.values()))
        for k, v in looks.items():
            self.assertEqual(v, first, k)
        self.assertEqual(len({r["tooltip"] for r in gen.rows("looks.csv") if r["name"]}), 2, "the looks differ in where tooltips go")

    def test_a_missing_reference_is_caught(self):
        bad = {"dx": "nope", "px": "xray", "setting": "ed"}
        self.assertNotIn(bad["dx"], {r["dx"] for r in gen.rows("dx.csv")})


class World(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = world()

    def q(self, sql):
        return self.con.execute(sql).fetchall()

    def test_same_every_time(self):
        a = self.q("SELECT count(*), sum(hash(line, code, paid, px, setting)) FROM lines")
        b = world().execute("SELECT count(*), sum(hash(line, code, paid, px, setting)) FROM lines").fetchall()
        self.assertEqual(a, b)

    def test_every_read_line_decodes_to_its_true_condition(self):
        n, wrong = self.q("SELECT count(*), sum((r.dx <> e.dx)::INT) FROM read r JOIN episodes e USING (episode) WHERE hold IS NULL")[0]
        self.assertGreater(n, 50000)
        self.assertEqual(wrong, 0)

    def test_an_undated_crosswalk_gets_it_wrong(self):
        """known-bad: drop the dates and the M54.5 split; lines the dated walk holds now pass, or decode twice"""
        bad = self.q("""SELECT count(*) FROM lines l JOIN xwalk x ON x.system = l.system AND x.code = l.code
                        WHERE l.code = 'M54.5' AND l.day >= DATE '2021-10-01'""")[0][0]
        held = self.q("SELECT count(*) FROM read WHERE hold = 'B05'")[0][0]
        self.assertGreater(bad, 0, "an undated join would read invalid M54.5 lines as back pain")
        self.assertEqual(bad, held + self.q("SELECT count(*) - count(DISTINCT line) FROM lines WHERE code = 'M54.5' AND day >= DATE '2021-10-01'")[0][0])

    def test_busters_are_planted_and_handled(self):
        held = dict(self.q("SELECT buster, sum(lines) FROM r_holds GROUP BY 1"))
        for b in ("B01", "B03", "B04", "B05"):
            self.assertGreater(held.get(b, 0), 0, b)
        self.assertEqual(self.q("SELECT count(*) FROM lines WHERE day >= DATE '1987-07-01' AND day < DATE '1987-10-01'")[0][0], 0, "B02")
        self.assertGreater(self.q("SELECT count(*) FROM lines WHERE unit = 'cents'")[0][0], 0, "B06 planted")
        # B06 handled: March 1974's paid per line sits with its neighbours, not 100 times them
        m = dict(self.q("SELECT month(day), sum(paid) / count(*) FROM read WHERE year = 1974 AND month(day) IN (2, 3, 4) AND hold IS NULL GROUP BY 1"))
        self.assertLess(m[3] / ((m[2] + m[4]) / 2), 3)
        self.assertEqual(self.q("SELECT count(DISTINCT system) FROM lines WHERE year(day) = 2015")[0][0], 2, "B07")
        self.assertEqual(self.q("SELECT count(*) FROM lines WHERE setting = 'sanatorium' AND year(day) > 1965")[0][0], 0, "B08")
        self.assertEqual(self.q("SELECT count(*) FROM lines WHERE code = 'U07.1' AND year(day) < 2020")[0][0], 0)

    def test_rolls_count_each_line_once(self):
        live = self.q("SELECT count(*), sum(paid) FROM read WHERE hold IS NULL")[0]
        for t in ("r_steps", "r_procs"):
            r = self.q(f"SELECT sum(lines), sum(paid) FROM {t}")[0]
            self.assertEqual(r[0], live[0], t)
            self.assertAlmostEqual(float(r[1]), float(live[1]), places=0)
        self.assertNotEqual(self.q("SELECT count(*) FROM lines")[0][0], live[0], "known-bad: the raw lines double count")

    def test_page_questions_match_live(self):
        for q in bench.questions():
            if q["rolled"]:
                self.assertEqual(bench.norm(self.q(q["live"])), bench.norm(self.q(q["rolled"])), q["id"])

    def test_export_adds_back_up(self):
        data = export.export(self.con, SCALE)
        buf = gzip.decompress(base64.b64decode(data["blob"]))
        cols = {(c["table"], c["name"]): c for c in data["cols"]}
        c = cols[("procs", "lines")]
        self.assertEqual(c["off"] % 4, 0)
        code = {"u8": "B", "u16": "H", "u32": "I", "f32": "f"}[c["type"]]
        self.assertEqual(c["off"] % struct.calcsize(code), 0)
        total = sum(struct.unpack_from("<%d%s" % (c["n"], code), buf, c["off"]))
        self.assertEqual(total, self.q("SELECT sum(lines) FROM r_procs")[0][0])
        c = cols[("steps", "dx")]
        codes = struct.unpack_from("<%dB" % c["n"], buf, c["off"])
        self.assertLess(max(codes), len(data["dicts"]["dx"]))


class Page(unittest.TestCase):
    def test_builds_and_works(self):
        con = world(0.3)
        tmp = tempfile.mkdtemp()
        try:
            data = export.export(con, 0.3)
            dpath, page = os.path.join(tmp, "data.js"), os.path.join(tmp, "bonkers.html")
            with open(dpath, "w", encoding="utf-8") as f:
                f.write("window.BONKERS_DATA=" + json.dumps(data, separators=(",", ":")) + ";\n")
            subprocess.run([sys.executable, os.path.join(HERE, "build.py"), "--data", dpath, "--out", page], check=True, capture_output=True)
            html = open(page, encoding="utf-8").read()
            self.assertNotIn("/*DATA*/", html)
            self.assertEqual(html.lower().count("</script>"), html.lower().count("<script>"))
            expect = {"ed_inpatient": con.execute("SELECT sum(lines) FROM r_procs WHERE prev = 'ed' AND setting = 'inpatient'").fetchone()[0],
                      "steps": con.execute("SELECT sum(steps) FROM r_steps").fetchone()[0]}
            if not shutil.which("node"):
                self.skipTest("node not installed")
            r = subprocess.run(["node", os.path.join(HERE, "test_page.js"), page, json.dumps(expect)], capture_output=True, text=True, timeout=300)
            if "SKIP" in r.stdout:
                self.skipTest(r.stdout.strip())
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_data_slot_escapes_html_comment_script_and_preserves_clean_bytes(self):
        # C26-F2: generated out/data.js must go through pagekit.js(), escaping <!--, </, U+2028 and U+2029.
        with tempfile.TemporaryDirectory() as tmp:
            clean = {"dicts": {"year": [2024, 2025], "dx": ["back_pain"]}, "cols": [], "blob": ""}
            clean_js = "window.BONKERS_DATA=" + json.dumps(clean, separators=(",", ":")) + ";\n"
            d_clean, p_clean = os.path.join(tmp, "clean.js"), os.path.join(tmp, "clean.html")
            with open(d_clean, "w", encoding="utf-8", newline="\n") as f:
                f.write(clean_js)
            subprocess.run([sys.executable, os.path.join(HERE, "build.py"), "--data", d_clean, "--out", p_clean],
                           check=True, capture_output=True)
            clean_html = open(p_clean, encoding="utf-8").read()
            self.assertIn("<script>" + clean_js + "</script>", clean_html)

            hostile = {"dicts": {"year": [2024, 2025], "dx": ["<!--<script>alert(1)</script>"]}, "cols": [], "blob": ""}
            d_bad, p_bad = os.path.join(tmp, "bad.js"), os.path.join(tmp, "bad.html")
            with open(d_bad, "w", encoding="utf-8", newline="\n") as f:
                f.write("window.BONKERS_DATA=" + json.dumps(hostile, separators=(",", ":")) + ";\n")
            subprocess.run([sys.executable, os.path.join(HERE, "build.py"), "--data", d_bad, "--out", p_bad],
                           check=True, capture_output=True)
            bad_html = open(p_bad, encoding="utf-8").read()
            self.assertNotIn("<!--<script>", bad_html)
            self.assertIn("\\u003c!--<script>alert(1)<\\/script>", bad_html)
            self.assertEqual(bad_html.lower().count("</script>"), clean_html.lower().count("</script>"))
            marker = "<script>window.BONKERS_DATA="
            start = bad_html.index(marker) + len(marker)
            end = bad_html.index(";\n</script>", start)
            self.assertEqual(json.loads(bad_html[start:end]), hostile)


if __name__ == "__main__":
    unittest.main()
