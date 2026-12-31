# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witnesses for tall_table_bridge.py (DRAFT). Run: python -m unittest test_tall_table_bridge   (from this folder)

The three metaphors show real rows. These check that the hero row's cells are the kernel's own intake and store rows,
that every count is recomputed a second way, that the template types no count or value of its own, that the built
page is current, and (with Playwright) that every step of every metaphor draws.
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pipeline_bridge as pb  # noqa: E402
import tall_table_bridge as tb  # noqa: E402

DATA = os.path.join(HERE, "..", "..", "data", "stage-a", "inputs")


class TallTableBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn, cls.it, cls.log, _ = pb.run()
        cls.d = tb.build(cls.conn, cls.it, cls.log)
        with open(os.path.join(HERE, "tall_table_app.html"), encoding="utf-8") as f:
            cls.app = f.read()

    def q(self, sql, a=()):
        return self.conn.execute(sql, a).fetchall()

    def test_hero_row_is_the_source_file_row(self):
        h = self.d["hero"]
        path = [os.path.join(r, f) for r, _, fs in os.walk(DATA) for f in fs if f == h["file"]][0]
        with open(path, newline="") as f:
            row = next(r for r in csv.DictReader(f) if r["source_row_id"] == h["source_row"])
        self.assertEqual(len(row), h["wide_cols"])
        for c in h["cells"]:
            if c["col"]:
                self.assertEqual(row[c["col"]], c["raw"], c["attr"])
            stored = self.q("SELECT value, approval FROM store WHERE entity=? AND attr=?", (h["entity"], c["attr"]))
            self.assertEqual(stored, [(c["stored"], h["approval"])])
        blank = next(c for c in h["cells"] if c["attr"] == "admit_date")
        self.assertEqual((blank["raw"], blank["stored"]), ("", None), "a blank with a declared meaning is stored as no value")
        self.assertTrue(blank["blank"])

    def test_counts(self):
        d = self.d
        self.assertEqual(d["intake_rows"], self.q("SELECT count(*) FROM intake")[0][0])
        self.assertEqual(d["store_rows"], sum(c["rows"] for c in d["composition"]))
        self.assertEqual(d["store_rows"], sum(d["approvals"].values()))
        self.assertEqual(d["holds"], len(self.q("SELECT 1 FROM holds")))
        self.assertEqual(d["inferred"]["rows"], d["approvals"].get("proposed", 0), "only the inferred link is proposed")
        self.assertEqual(set(d["gained"]) & set(d["intake_cols"]), set())
        self.assertIn("learned_at", d["gained"]); self.assertIn("approval", d["gained"])
        # the intake accounting the tower shows: every intake row is admitted, refused, a repeat or held
        self.assertEqual(sum(d["intake_fate"].values()), d["intake_rows"])
        # every store row is an admitted intake row, or what's left of one after a later period trimmed it
        self.assertEqual(d["intake_fate"]["admitted"] + d["trimmed"], d["store_rows"])
        self.assertEqual(d["trimmed"], len(self.q("SELECT 1 FROM outcomes WHERE outcome = 'trimmed'")))
        self.assertEqual(sum(d["intake_kinds"].values()), d["intake_rows"])
        self.assertEqual(d["intake_fate"].get("held", 0), d["holds"])
        self.assertEqual(d["intake_fate"]["refused unit"], d["refused"]["rows"])
        self.assertEqual(d["null_values"], len(self.q("SELECT 1 FROM store WHERE value IS NULL")))
        for k in d["known"]:
            n = self.q("SELECT count(DISTINCT entity) FROM store WHERE entity LIKE 'clm:%' AND learned_at <= ?",
                       (k["as_of"] + "T00:00:00Z",))[0][0]
            self.assertGreaterEqual(n, k["claims"], "claims known at a cutoff can't exceed versions learned by then")

    def test_wording_matches_the_kernel(self):
        """Review findings: the store keeps learned_at (not 'arrived'), a row's source is its batch, and no semantic
        layer reads this store yet."""
        script = self.app.split("<script>", 1)[1]
        for w in ("arrived ${", "received ${", "Finance and Care", "per team", "nothing is guessed"):
            self.assertNotIn(w, script, w)

    def test_template_types_no_counts_or_values(self):
        script = self.app.split("<script>", 1)[1]
        d, h = self.d, self.d["hero"]
        nums = {d["intake_rows"], d["store_rows"], d["rows_in"], d["approvals"].get("approved")} | \
            {c["rows"] for c in d["composition"]} | {k["claims"] for k in d["known"]}
        for n in nums:
            for form in {str(n), "{:,}".format(n)}:
                self.assertIsNone(re.search(r"(?<![\w.#-])%s(?![\w.%%])" % re.escape(form), script), form)
        for v in (h["source_row"], h["file"], "28.00", "Ashdown", h["learned_at"][:10], h["valid_from"]):
            self.assertNotIn(v, script, "value %s typed into the template" % v)

    def test_built_page_is_current(self):
        tmp = tempfile.mkdtemp()
        try:
            app = os.path.join(tmp, "tall_table_app.html")
            shutil.copy(os.path.join(HERE, "tall_table_app.html"), app)
            blob = json.dumps(self.d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
            with open(os.path.join(HERE, "tall_table.html"), encoding="utf-8") as f:
                self.assertEqual(f.read(), self.app.replace("/*DATA*/null", blob), "tall_table.html is stale")
        finally:
            shutil.rmtree(tmp)

    def test_every_step_draws(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        js = r"""
const { chromium } = require('playwright');
(async () => {
  // node -e: the first argument after the script is argv[1]
  const b = await chromium.launch(); const errs = [];
  const p = await b.newPage({viewport: {width: 1280, height: 720}}); p.on('pageerror', e => errs.push(e.message));
  await p.goto('file://' + process.argv[1] + '?rec=1&t=0');
  for (const sc of ['tower', 'bags', 'cards']){
    const T = await p.evaluate(s => window.__scene(s), sc), ch = await p.evaluate(() => window.__CH());
    for (const t of ch.concat([T - .1])) await p.evaluate(t => window.__seek(t + 1.5), t);
  }
  await b.close(); console.log(JSON.stringify(errs));
})().catch(e => console.log(JSON.stringify(['playwright: ' + e.message])));
"""
        r = subprocess.run([node, "-e", js, os.path.join(HERE, "tall_table.html")], capture_output=True, text=True, timeout=120)
        out = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else '["no output: %s"]' % r.stderr[:200]
        errs = json.loads(out)
        if errs and errs[0].startswith("playwright: Cannot find module"):
            self.skipTest("Playwright not installed")
        self.assertEqual(errs, [])


if __name__ == "__main__":
    unittest.main()
