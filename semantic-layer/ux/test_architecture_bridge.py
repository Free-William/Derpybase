# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witnesses for architecture_bridge.py (DRAFT). Run: python -m unittest test_architecture_bridge   (from this folder)

The hourglass page is a picture, so the risk is that it drifts from the runs it claims to show. These check that every
count comes from pipeline.json or Studio's model (recomputed here a second way), that the template types no count of
its own, and that the built page is current. If Playwright is installed, one more check draws every chapter.
"""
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
import architecture_bridge as ab  # noqa: E402


class ArchitectureBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = ab.build()
        with open(os.path.join(HERE, "pipeline.json"), encoding="utf-8") as f:
            cls.p = json.load(f)
        cls.m = ab.studio_model(ab.read("studio.html"))
        cls.app = ab.read("architecture_app.html")

    def test_input_side_matches_the_kernel_run(self):
        d, p = self.d, self.p
        self.assertEqual(d["store_rows"], p["generated"]["store_rows"])
        trimmed = sum(n for _b, _a, outcome, n in p["outcomes"] if outcome == "trimmed")
        self.assertEqual(d["trimmed"], trimmed)
        self.assertEqual(d["store_rows"], sum(x["admitted"] for x in p["log"]) + trimmed)
        self.assertEqual(d["fact_rows"] + d["dictionary_rows"], d["store_rows"])
        self.assertEqual(d["attempts"], len(p["log"]))
        self.assertEqual(d["attempts"] - d["admitted_attempts"], 1, "stage A has exactly one refused unit")
        # the refused unit left no rows, and its retry is a new batch (a retry may not change staged input)
        ref = next(x for x in p["log"] if x["batch"] == d["refused"]["batch"])
        self.assertFalse(ref["ok"]); self.assertEqual(ref["admitted"], 0)
        self.assertIn(d["refused"]["retry"], p["intake_batches"])
        self.assertEqual(d["holds_gate"], len(p["holds"]))
        self.assertEqual(d["holds_intake"], len(p["pre_holds"]))
        # files and rows: count the loaded input files a second way, from the file names
        loaded = [f for f in p["files"] if f.get("batch") in set(p["intake_batches"])]
        self.assertEqual(d["files"], len(loaded))
        self.assertEqual(d["rows_in"], sum(f["rows"] for f in loaded))
        self.assertFalse(any("planted" in f["file"] for f in p["files"]), "the page never shows planted/ files")

    def test_output_side_matches_studios_model(self):
        d, m = self.d, self.m
        s = {x["id"]: x for x in d["surfaces"]}
        self.assertEqual(s["mat"]["rows"], len(m["facts"]["member_month"]))
        self.assertEqual(s["tall"]["rows"], len(m["facts"]["claim_event"]["CUT-FINAL"]))
        self.assertEqual(s["held"]["rows"], len(m["facts"]["claim_held"]["CUT-FINAL"]))
        cells = {(r["payer"], r["svc_month"]) for r in m["facts"]["claim_event"]["CUT-FINAL"]}
        self.assertEqual(s["rollup"]["rows"], len(cells))
        self.assertIsNone(s["wide"]["rows"], "the wide view is proposed, not built: it must not show a count")
        L = d["layers"]
        self.assertEqual(L["fin"]["fields"] + L["care"]["fields"] + len(L["shared"]["keys"]) + len(L["shared"]["combined"]),
                         len(m["sem_fields"]))

    def test_template_types_no_counts(self):
        """Every number the page shows comes from D. A count typed into the template would drift silently."""
        script = self.app.split("<script>", 1)[1]
        d = self.d
        nums = {d["rows_in"], d["store_rows"], d["fact_rows"], d["files"], d["dictionary_rows"], d["attempts"],
                d["holds_gate"] + d["holds_intake"]} | {x["rows"] for x in d["surfaces"] if x["rows"]} \
            | {d["layers"]["fin"]["fields"], d["layers"]["care"]["fields"]}
        for n in nums:
            for form in {str(n), "{:,}".format(n)}:
                hits = [mm.start() for mm in re.finditer(r"(?<![\w.#-])%s(?![\w.%%])" % re.escape(form), script)]
                # small numbers are common in drawing code; only flag them inside quoted words
                if n < 100:
                    hits = [h for h in hits if re.search(r"[`'\"][^`'\"]*%s\s+(held|fields|files|rows|loads)" % re.escape(form),
                                                         script[max(0, h - 60):h + 20])]
                self.assertEqual(hits, [], "count %s typed into architecture_app.html" % form)

    def test_held_dots_equal_held_values(self):
        self.assertIn("Array.from({length: held}", self.app)
        self.assertIn("const held = D.holds_gate + D.holds_intake", self.app)

    def test_built_page_is_current(self):
        tmp = tempfile.mkdtemp()
        try:
            for name in ("architecture_bridge.py", "architecture_app.html", "pipeline.json", "studio.html", "app.html"):
                shutil.copy(os.path.join(HERE, name), tmp)
            os.mkdir(os.path.join(tmp, "pagekit"))
            shutil.copy(os.path.join(HERE, "pagekit", "pagekit.py"), os.path.join(tmp, "pagekit"))
            subprocess.run([sys.executable, "architecture_bridge.py"], cwd=tmp, check=True, capture_output=True)
            with open(os.path.join(tmp, "architecture.html"), encoding="utf-8") as a, \
                    open(os.path.join(HERE, "architecture.html"), encoding="utf-8") as b:
                self.assertEqual(a.read(), b.read(), "architecture.html is stale: run python architecture_bridge.py")
        finally:
            shutil.rmtree(tmp)

    def test_every_chapter_draws(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        js = r"""
const { chromium } = require('playwright');
(async () => {
  // node -e: the first argument after the script is argv[1]
  const b = await chromium.launch(); const errs = [];
  for (const vp of [{width:1280,height:720},{width:390,height:844}]){
    const p = await b.newPage({viewport: vp}); p.on('pageerror', e => errs.push(e.message));
    await p.goto('file://' + process.argv[1] + '?rec=1&t=0');
    const ch = await p.evaluate(() => window.__CH);
    for (const t of ch.concat([33.9])) await p.evaluate(t => window.__seek(t + 2), t);
    const sub = await p.evaluate(() => { window.__seek(window.__CH[4] + 2); return document.querySelector('#sub').textContent; });
    errs.push(...(sub.includes(process.argv[2]) ? [] : ['store caption lacks the store row count: ' + sub]));
    await p.close();
  }
  await b.close(); console.log(JSON.stringify(errs));
})().catch(e => { console.log(JSON.stringify(['playwright: ' + e.message])); });
"""
        r = subprocess.run([node, "-e", js, os.path.join(HERE, "architecture.html"),
                            "{:,}".format(self.d["store_rows"])], capture_output=True, text=True, timeout=120)
        out = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else '["no output: %s"]' % r.stderr[:200]
        errs = json.loads(out)
        if errs and errs[0].startswith("playwright: Cannot find module"):
            self.skipTest("Playwright not installed")
        self.assertEqual(errs, [])


if __name__ == "__main__":
    unittest.main()
