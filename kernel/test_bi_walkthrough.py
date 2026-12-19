#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for B37 walkthrough visuals & exports (Tableau & Power BI, with and without plugins)."""
import csv
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import bi_demo  # noqa: E402
import bi_walkthrough as bw  # noqa: E402


class WalkthroughTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="b37-test-")
        cls.out = os.path.join(cls.tmp, "out")
        cls.summary = bw.build_walkthrough(cls.out)
        cls.model = bi_demo.studio_model()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_matrix_has_40_cells_and_upgrades(self):
        rows = list(csv.DictReader(open(os.path.join(self.out, "matrix.csv"), encoding="utf-8")))
        self.assertEqual(len(rows), 40)
        self.assertEqual(len({r["visual_id"] for r in rows}), 10)
        self.assertEqual({r["target"] for r in rows}, {"powerbi_plain", "powerbi_plugin", "tableau_plain", "tableau_plugin"})
        self.assertGreaterEqual(self.summary["upgraded_cells"], 15)
        for r in rows:
            self.assertTrue(r["needs_interactive"].startswith("needs interactive:"))

    def test_zip3_suppression_primary_complementary_and_no_phi(self):
        rows, stats, _ = bw.build_zip3_summary(self.model)
        self.assertEqual(stats["visible_areas"], 7)
        self.assertEqual(stats["suppressed_areas"], 7)
        self.assertEqual(stats["visible_members"], 131)
        for r in rows:
            self.assertNotIn("member_key", r)
            if r["suppressed_flag"] == 1:
                self.assertIsNone(r["members_v"])
                self.assertIsNone(r["paid_v"])
                self.assertIsNone(r["pmpm_v"])
                self.assertEqual(r["cell_state"], "suppressed (<11)")
        # Adversarial complementary suppression test: synthetic model with exactly 1 area < 11
        fake = json.loads(json.dumps(self.model))
        fake["member_zip3"] = {("M%03d" % i): ("010" if i < 5 else ("011" if i < 20 else "012")) for i in range(50)}
        frows, fstats, _ = bw.build_zip3_summary(fake)
        self.assertEqual(fstats["suppressed_areas"], 2, "complementary suppression must hide next smallest area when exactly 1 is <11")
        self.assertEqual(set(fstats["suppressed_list"]), {"010", "011"})
        self.assertLess(self.summary["zip3_dax_svg_uri_chars"], 32766)

    def test_two_clock_runout_conservation(self):
        rows, cutoffs = bw.build_two_clock_runout(self.model)
        self.assertEqual(cutoffs, ["CUT-2024-YE", "CUT-2025-H1", "CUT-FINAL"])
        self.assertGreater(len(rows), 100)
        for r in rows:
            self.assertAlmostEqual(r["paid_at_cutoff"] + r["learned_later"], r["paid_final"], places=2)
            if r["cutoff"] == "CUT-FINAL":
                self.assertEqual(r["learned_later"], 0.0)
        self.assertLess(self.summary["two_clock_svg_uri_chars"], 32766)

    def test_powerbi_plain_pbip_pages_and_visuals(self):
        pbi = os.path.join(self.out, "powerbi_plain")
        self.assertEqual(self.summary["powerbi_plain"]["pages"], 4)
        self.assertEqual(self.summary["powerbi_plain"]["visuals"], 17)
        vtypes = set()
        for root_d, _dirs, files in os.walk(pbi):
            for fn in files:
                if fn == "visual.json":
                    doc = json.load(open(os.path.join(root_d, fn), encoding="utf-8"))
                    self.assertIn("$schema", doc)
                    vtypes.add(doc["visual"]["visualType"])
        for want in ("slicer", "lineChart", "pivotTable", "lineClusteredColumnComboChart", "clusteredBarChart", "tableEx", "card"):
            self.assertIn(want, vtypes)
        bim = json.load(open(os.path.join(pbi, "model.bim"), encoding="utf-8"))
        tnames = {t["name"] for t in bim["model"]["tables"]}
        self.assertIn("ZIP3 summary", tnames)
        self.assertIn("Cutoff runout", tnames)

    def test_tableau_plain_all_shape_checks_pass_and_r6_fixed(self):
        sc = self.summary["tableau_shape_checks"]
        self.assertEqual(sc["failed"], 0, "Failed Tableau shape checks: %r" % [x for x in sc["files"] if not x["pass"]])
        self.assertGreaterEqual(sc["total"], 17)
        # Verify multi-fact workbook contains dashboards and multi-mark sheets
        mf_twb = os.path.join(self.out, "tableau_plain", "multi-fact", "DERPYBase Walkthrough (Multi-Fact).twb")
        root = ET.parse(mf_twb).getroot()
        marks = {m.get("class") for m in root.iter("mark")}
        self.assertTrue({"Line", "Square", "Text", "Bar"} <= marks)
        dbs = [d.get("name") for d in root.findall("dashboards/dashboard")]
        self.assertEqual(len(dbs), 2)
        # Verify ZIP3 polygon workbook has 59*6=354 vertex rows and <path> encoding
        zip_twbx = os.path.join(self.out, "tableau_plain", "tableau", "ZIP3 hex map (suppressed).twbx")
        with zipfile.ZipFile(zip_twbx) as z:
            twb_name = [n for n in z.namelist() if n.endswith(".twb")][0]
            zroot = ET.fromstring(z.read(twb_name))
            self.assertIsNotNone(zroot.find(".//encodings/path"))
            csv_name = [n for n in z.namelist() if n.endswith(".csv")][0]
            self.assertEqual(len(z.read(csv_name).decode("utf-8").splitlines()) - 1, 354)
        # Regression check: Heronwood bi-three-ways .twbx has <columns> on every textscan relation (R6)
        hw_twbx = os.path.join(self.out, "tableau_plain", "heronwood-three-ways", "downloads", "DERPYBase native sheets - open me in Tableau.twbx")
        with zipfile.ZipFile(hw_twbx) as z:
            twb_name = [n for n in z.namelist() if n.endswith(".twb")][0]
            hroot = ET.fromstring(z.read(twb_name))
            rels = [r for r in hroot.iter("relation") if r.get("type") == "table"]
            self.assertGreaterEqual(len(rels), 5)
            for r in rels:
                self.assertIsNotNone(r.find("columns"), "relation %s missing <columns> (R6)" % r.get("name"))

    def test_plugins_carry_geo_and_rowmarks(self):
        states = os.path.join(self.out, "tableau_plugin", "derpy-states")
        for fn in ("viz.js", "geo-new-england.js", "rows.bundle.js", "rowmarks.js", "plugin_core.js", "derpy-states.trex"):
            self.assertTrue(os.path.isfile(os.path.join(states, fn)), "missing %s in derpy-states" % fn)
        hyb = os.path.join(self.out, "tableau_plugin", "derpy-hybrids")
        for fn in ("flow_core.js", "flow_view.js", "hybrid_entries.js", "derpy-hybrids.trex"):
            self.assertTrue(os.path.isfile(os.path.join(hyb, fn)), "missing %s in derpy-hybrids" % fn)
        cap = json.load(open(os.path.join(self.out, "powerbi_plugin", "capabilities-states-levelup.json"), encoding="utf-8"))
        marks = {e["value"] for e in cap["objects"]["view"]["properties"]["mark"]["type"]["enumeration"]}
        self.assertTrue({"map", "crosstab", "lollipop", "bump", "rose"} <= marks)

    def test_power_bi_pictures_decode_to_svg(self):
        """Power BI Desktop drew blank images when the whole SVG was escaped as text (checked on screen 2026-12-18)."""
        seen = 0
        for dirpath, _, files in os.walk(self.out):
            for fn in files:
                if not fn.endswith(".tmdl"):
                    continue
                with open(os.path.join(dirpath, fn), encoding="utf-8") as f:
                    for m in re.finditer(r'= "data:image/svg\+xml;utf8,((?:[^"\n]|"")*)"', f.read()):
                        ET.fromstring(urllib.parse.unquote(m.group(1).replace('""', '"')))
                        seen += 1
        self.assertGreaterEqual(seen, 2)

    def test_tableau_dashboard_windows_have_what_desktop_needs(self):
        """Tableau Desktop 2026.3 refused workbooks whose dashboard window held only a simple-id."""
        seen = 0
        for dirpath, _, files in os.walk(self.out):
            for fn in files:
                if fn.endswith(".twbx"):
                    with zipfile.ZipFile(os.path.join(dirpath, fn)) as z:
                        root = ET.fromstring(z.read([n for n in z.namelist() if n.endswith(".twb")][0]))
                    for w in root.iter("window"):
                        if w.get("class") == "dashboard":
                            self.assertEqual([c.tag for c in w], ["viewpoints", "active", "device-preview", "simple-id"], fn)
                            seen += 1
        self.assertGreaterEqual(seen, 3)

    def test_all_exported_svgs_are_well_formed_xml(self):
        svg_dir = os.path.join(self.out, "svgs")
        svgs = sorted(f for f in os.listdir(svg_dir) if f.endswith(".svg"))
        self.assertEqual(len(svgs), 4)
        for fn in svgs:
            root = ET.parse(os.path.join(svg_dir, fn)).getroot()
            self.assertTrue(root.tag.endswith("svg"), "%s root tag is %s" % (fn, root.tag))


if __name__ == "__main__":
    unittest.main(verbosity=2)
