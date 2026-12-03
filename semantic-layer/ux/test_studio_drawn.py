# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for Studio's drawn semantic layer (docs/23-drawn-from-rows.md).

    python -m unittest test_studio_drawn      (needs node with Playwright; skipped without it)

The page measures each declared join on its fact rows and draws each measure's months. This recounts both from
the model embedded in studio.html, in Python, at every cutoff, and compares them with what the page computed and drew.
"""
import json
import os
import shutil
import subprocess
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
COL = {"billing_npi": "npi", "dx1": "dx"}
JS = r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[1]+'#map');await p.waitForTimeout(800);
const out=await p.evaluate(()=>{const res={};for(const c of Object.keys(M.cutoffs)){state.cutoff=c;renderAll();
 res[c]={rels:Object.fromEntries(RELS.map(r=>[r.id,relStats(r)])),glyphs:document.querySelectorAll('#gsvg .relg').length,
  tab:state.tab,sparks:Object.fromEntries([...document.querySelectorAll('.obj svg.spark')].map(s=>[s.closest('.obj').dataset.id,
   [...s.querySelectorAll('rect')].map(r=>r.getAttribute('fill'))])),
  built:FIELDS.filter(f=>MEAS[f.id]&&f.status==='built'&&monthlySeries(f.id)).map(f=>f.id)}}return res});
console.log(JSON.stringify({out,errs}));await b.close()})();
"""
BROWSER = bool(shutil.which("node")) and subprocess.run(["node", "-e", "require('playwright')"], cwd=HERE,
                                                        capture_output=True).returncode == 0


def fact_rows(m, fact, cutoff):
    lo, hi = m["cutoffs"][cutoff]["window"]
    if fact == "member_month":
        return [r for r in m["facts"]["member_month"] if lo <= r["month"] <= hi]
    return m["facts"][fact][cutoff]


def measure(rows, col):
    per, missing = {}, 0
    for r in rows:
        v = r.get(col)
        if v is None or v == "":
            missing += 1
        else:
            per[v] = per.get(v, 0) + 1
    c = sorted(per.values())
    return {"rows": len(rows), "missing": missing, "keys": len(c), "min": c[0], "med": c[len(c) // 2], "max": c[-1]}


@unittest.skipUnless(BROWSER, "node with Playwright not found")
class StudioDrawn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(HERE, "studio.html"), encoding="utf-8") as f:   # the model the page itself carries
            page = f.read()
        a = page.index('<script id="model" type="application/json">') + 43
        cls.m = json.loads(page[a:page.index("</script>", a)].replace("<\\/", "</"))
        res = subprocess.run(["node", "-e", JS, os.path.join(HERE, "studio.html")], capture_output=True, text=True, cwd=HERE)
        cls.got = json.loads(res.stdout.strip().splitlines()[-1])

    def test_page_runs_and_hash_opens_the_map(self):
        self.assertEqual(self.got["errs"], [])
        self.assertTrue(all(v["tab"] == "map" for v in self.got["out"].values()))

    def test_every_join_to_a_fact_is_measured_as_the_rows_say(self):
        n = 0
        for cutoff, v in self.got["out"].items():
            for r in self.m["sem_relationships"]:
                got = v["rels"][r["id"]]
                if r["kind"] != "join" or r["to"] not in self.m["facts"]:
                    self.assertIsNone(got, r["id"])
                    continue
                want = measure(fact_rows(self.m, r["to"], cutoff), COL.get(r["keys"][0], r["keys"][0]))
                self.assertEqual({k: got[k] for k in want}, want, "%s at %s" % (r["id"], cutoff))
                self.assertEqual(sum(got["bins"]), want["keys"], "fan-out bars hold every key: %s" % r["id"])
                self.assertEqual(want["rows"], want["missing"] + sum(
                    1 for x in fact_rows(self.m, r["to"], cutoff) if x.get(COL.get(r["keys"][0], r["keys"][0])) not in (None, "")))
                n += 1
            self.assertEqual(v["glyphs"], sum(1 for x in v["rels"].values() if x), "one glyph per measured join at %s" % cutoff)
        self.assertGreaterEqual(n, 30)

    def test_a_known_bad_key_is_not_measured_as_matched(self):
        rows = [{"k": "a"}, {"k": ""}, {"k": None}, {}]
        self.assertEqual(measure(rows, "k")["missing"], 3)

    def test_each_built_measure_draws_its_months_grey_where_incomplete(self):
        for cutoff, v in self.got["out"].items():
            c = self.m["cutoffs"][cutoff]
            months = [x for x in self.m["months"] if c["window"][0] <= x <= c["window"][1]]
            grey = sum(1 for x in months if c["maturity"].get(x, "incomplete") != "mature")
            self.assertTrue(v["sparks"], "measures carry a sparkline at %s" % cutoff)
            for fid, fills in v["sparks"].items():
                self.assertIn(fid, v["built"])
                self.assertEqual(len(fills), len(months), "%s has one column per month at %s" % (fid, cutoff))
                self.assertEqual(sum(1 for f in fills if f != "#4b3fd1"), grey, "%s greys the incomplete months at %s" % (fid, cutoff))


if __name__ == "__main__":
    unittest.main()
