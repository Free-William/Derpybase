# SPDX-License-Identifier: Apache-2.0
"""The snap kit (snap/kit.js) on the explainer (explain.html) and the whole road (pipeline.html): the bridge's data is
read from the kernel by rule, both pages embed the kit rather than a copy, and the browser checks and the mutation run
pass. Run: python test_snap_kit.py"""
import os
import shutil
import subprocess
import unittest

import explain_bridge as eb

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(HERE, "snap")
NODE = shutil.which("node")


class Data(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = eb.build()

    def test_reshape_sample_is_chosen_by_rule(self):
        r = self.d["reshape"]
        claims = {v.split("#")[0] for v in r["versions"]}
        self.assertGreaterEqual(len(claims), 2, "the member needs two or more claims")
        self.assertGreater(len(r["versions"]), len(claims), "and a claim re-sent as a new version")
        self.assertTrue(r["replaces"], "the re-sends come with the store's own 'replaces' links")

    def test_teeth_are_measured_not_declared(self):
        t = self.d["reshape"]["teeth"]
        # Paid total really changes between versions of one claim in this member's rows (the store-wide measure must agree)
        rows = [x for x in self.d["reshape"]["rows"] if x["attr"] == "paid_total"]
        per_claim = {}
        for x in rows:
            per_claim.setdefault(x["entity"].split("#")[0], set()).add(x["value"])
        self.assertTrue(any(len(v) > 1 for v in per_claim.values()))
        self.assertEqual(t["paid_total"], ["member", "claim", "version"])
        for a in ("sex", "dob", "zip", "payer"):
            self.assertEqual(t[a], ["member"], a)

    def test_shape_sample_fans_out(self):
        s = self.d["shape"]
        per = {}
        for line in s["lines"]:
            per.setdefault(line["version"], set()).add(line["entity"])
        self.assertTrue(any(len(v) >= 2 for v in per.values()), "a raw join of lines must repeat something to refuse")
        self.assertEqual(set(per), set(s["versions"]))

    def test_gate_pieces_are_the_kernel_holds(self):
        g = self.d["gate"]
        self.assertEqual(len(g["holds"]), 15)
        overlap = [h for h in g["holds"] if h["code"] == "HOLD-CONFLICT" and h["attr"] == "coverage"]
        self.assertEqual({h["source_row"] for h in overlap}, {"BBE-00012", "BBE-00013"})
        self.assertTrue(all(h["release"] is None for h in overlap))
        self.assertEqual(len(g["pre"]), 3)
        reversed_spans = [h for h in g["holds"] if h["code"] == "HOLD-REVERSED-SPAN"]
        self.assertEqual(len(reversed_spans), 3)
        for h in reversed_spans:
            self.assertEqual(h["check"], "interval")
            self.assertIsNone(h["release"])
        for h in g["holds"] + g["pre"]:
            self.assertIn(h["check"], dict(g["checks"]))
            if h["release"]:
                self.assertIn(h["release"], g["adjustments"])

    def test_never_reads_planted(self):
        src = open(os.path.join(HERE, "explain_bridge.py")).read()
        code = src.split('"""', 2)[2]            # everything after the module docstring
        self.assertNotIn("planted", code)


@unittest.skipUnless(NODE, "node is not installed")
class Browser(unittest.TestCase):
    def run_js(self, name):
        r = subprocess.run([NODE, os.path.join(SNAP, name), os.path.join(HERE, "explain.html"), os.path.join(HERE, "pipeline.html")],
                           capture_output=True, text=True, timeout=1800)
        if "SKIP" in r.stdout:
            self.skipTest(r.stdout.strip())
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-2000:])

    def test_pages_embed_the_kit_not_a_copy(self):
        kit = open(os.path.join(SNAP, "kit.js")).read().replace("</script", "<\\/script")
        for page in ("explain.html", "pipeline.html"):
            self.assertIn(kit, open(os.path.join(HERE, page)).read(), page + " is stale: run its bridge")
        snapcss = open(os.path.join(SNAP, "snap.css")).read()
        for page in ("explain.html", "pipeline.html"):
            self.assertIn(snapcss, open(os.path.join(HERE, page)).read(), page + " must load Studio's own snap.css")

    def test_browser_checks(self):
        self.run_js("test_kit.js")

    def test_every_mutation_caught(self):
        self.run_js("mutations_kit.js")


if __name__ == "__main__":
    unittest.main()
