#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for Studio's charts (viz/viz.js, wired into app.html). Runs from this folder:

    python test_studio_charts.py

1. the engine's own checks (viz/test_viz.js) and its mutation check (viz/mutations.js), with node;
2. the data behind "belief over time": claim versions known per service month at every cutoff, from Studio's store,
   equal the counts the kernel's believed() gives the pipeline build (pipeline.json);
3. the graph files Studio writes for Gephi (GEXF 1.3) and Cytoscape/yEd (GraphML) parse as XML and keep states;
4. the built page in a real browser (viz/test_studio_page.js), and ZIP3 through the paths drawn outside the engine
   (viz/test_restricted.js) with its mutation run (viz/mutations_restricted.js), when Playwright is installed; skipped otherwise.
Needs node 18+; Python standard library only."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
VIZ = os.path.join(HERE, "viz")
NODE = shutil.which("node")


def node(script, *args, env=None):
    e = dict(os.environ, **(env or {}))
    gl = subprocess.run([NODE, "-e", "process.stdout.write(require('path').resolve(process.execPath,'..','..','lib','node_modules'))"],
                        capture_output=True, text=True).stdout if NODE else ""
    if gl and os.path.isdir(gl):
        e["NODE_PATH"] = os.pathsep.join(x for x in (e.get("NODE_PATH"), gl) if x)
    return subprocess.run([NODE, os.path.join(VIZ, script), *args], capture_output=True, text=True, env=e, cwd=VIZ, timeout=600)


@unittest.skipUnless(NODE, "node is not installed")
class Engine(unittest.TestCase):
    def test_engine_checks_pass(self):
        r = node("test_viz.js")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"\d+ checks, 0 failed")

    def test_every_mutation_is_caught(self):
        r = node("mutations.js")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"(\d+)/\1 mutations caught")

    def test_graph_files_parse_and_keep_states(self):
        d = tempfile.mkdtemp()
        try:
            base = os.path.join(d, "g")
            self.assertEqual(node("test_viz.js", env={"WRITE_GRAPH": base}).returncode, 0)
            gx = ET.parse(base + ".gexf").getroot()
            ns = {"g": "http://gexf.net/1.3"}
            self.assertEqual(gx.get("version"), "1.3")
            self.assertEqual(len(gx.findall(".//g:node", ns)), 2)
            self.assertIn("partial", [a.get("value") for a in gx.findall(".//g:attvalue", ns)])
            gm = ET.parse(base + ".graphml").getroot()
            gns = {"m": "http://graphml.graphdrawing.org/xmlns"}
            self.assertEqual(len(gm.findall(".//m:edge", gns)), 1)
            self.assertIn("partial", [x.text for x in gm.findall(".//m:data", gns)])
        finally:
            shutil.rmtree(d)


class BeliefMatchesKernel(unittest.TestCase):
    def test_versions_known_per_month_match_believed(self):
        store, pipe = os.path.join(HERE, "store.json"), os.path.join(HERE, "pipeline.json")
        if not os.path.exists(store):
            subprocess.run([sys.executable, "studio_bridge.py"], cwd=HERE, check=True, capture_output=True)
        m, known = json.load(open(store)), json.load(open(pipe))["known"]
        self.assertEqual(set(m["cutoffs"]), set(known))
        for c in m["cutoffs"]:
            per = Counter()
            for r in m["facts"]["claim_event"][c] + m["facts"]["claim_held"][c]:
                per[r["svc_month"]] += r.get("versions", 1)
            self.assertEqual(dict(per), known[c], c)
        self.assertLess(sum(known["CUT-2024-YE"].values()), sum(known["CUT-FINAL"].values()), "later cutoffs know more")

    def test_known_bad_a_dropped_claim_is_noticed(self):
        m, known = json.load(open(os.path.join(HERE, "store.json"))), json.load(open(os.path.join(HERE, "pipeline.json")))["known"]
        rows = m["facts"]["claim_event"]["CUT-FINAL"][1:] + m["facts"]["claim_held"]["CUT-FINAL"]
        per = Counter()
        for r in rows:
            per[r["svc_month"]] += r.get("versions", 1)
        self.assertNotEqual(dict(per), known["CUT-FINAL"])


@unittest.skipUnless(NODE, "node is not installed")
class Page(unittest.TestCase):
    def test_built_page(self):
        page = os.path.join(HERE, "studio.html")
        if not os.path.exists(page):
            self.skipTest("studio.html not built")
        r = node("test_studio_page.js", page)
        if "SKIP" in r.stdout:
            self.skipTest(r.stdout.strip())
        self.assertEqual(r.returncode, 0, r.stdout[-3000:] + r.stderr[-2000:])

    def test_restricted_paths(self):
        page = os.path.join(HERE, "studio.html")
        if not os.path.exists(page):
            self.skipTest("studio.html not built")
        for script in ("test_restricted.js", "mutations_restricted.js"):
            r = node(script, page)
            if "SKIP" in r.stdout:
                self.skipTest(r.stdout.strip())
            self.assertEqual(r.returncode, 0, script + ": " + r.stdout[-3000:] + r.stderr[-2000:])

    def test_page_embeds_engine_not_a_copy(self):
        app = open(os.path.join(HERE, "app.html")).read()
        self.assertIn("<script>/*VIZJS*/</script>", app)
        self.assertNotIn("DV.MARKS", app, "the engine is embedded at build time, never copied into app.html")
        page = open(os.path.join(HERE, "studio.html")).read()
        self.assertIn(open(os.path.join(VIZ, "viz.js")).read().replace("</script", "<\\/script"), page, "studio.html is stale: run embed.py")
        self.assertIn("Copyright (c) 2016-2026, The Cytoscape Consortium", page, "Cytoscape ships with its licence notice")


if __name__ == "__main__":
    unittest.main(verbosity=1)
