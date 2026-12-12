# SPDX-License-Identifier: Apache-2.0
"""Tests for Swatch Hartley (modules/swatch/swatch.py) and the palette CI gate.

Run from anywhere: python -m unittest modules/swatch/test_swatch.py
"""
import csv
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import swatch  # noqa: E402


def write_csv(path, fieldnames, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


class CoreMath(unittest.TestCase):
    def test_contrast_known_values(self):
        self.assertAlmostEqual(swatch.contrast(swatch.parse("#000"), swatch.parse("#fff")), 21.0, places=2)
        self.assertAlmostEqual(swatch.contrast(swatch.parse("#777"), swatch.parse("#fff")), 4.48, places=2)

    def test_bad_colour_refused(self):
        for bad in ("#12345g", "not-a-hex", "#12", "#1234567"):
            with self.assertRaises(ValueError):
                swatch.parse(bad)

    def test_low_contrast_flagged(self):
        found = swatch.check(["#eeeeee"], "#ffffff")
        self.assertTrue(any(f[0] == "contrast" for f in found))

    def test_red_green_pair_flagged_for_deutan_not_typical(self):
        found = swatch.check(["#d97706", "#ca8a04"], "#000000", min_text=1)
        visions = {f[2] for f in found if f[0] == "tell-apart"}
        self.assertIn("deutan", visions)
        self.assertNotIn("typical", visions)

    def test_duplicate_colour_caught(self):
        found = swatch.check(["#1d4ed8", "#1D4ED8"], "#ffffff", min_text=3.0)
        tell = [f for f in found if f[0] == "tell-apart"]
        self.assertEqual(len(tell), 4)
        self.assertTrue(all(f[3] == 0.0 for f in tell))

    def test_good_pair_passes(self):
        self.assertEqual(swatch.check(["#1d4ed8", "#b45309"], "#ffffff", min_text=3.0), [])

    def test_check_cli_exit_codes(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc_ok = swatch.main(["check", "#1d4ed8,#b45309", "--on", "#ffffff"])
        self.assertEqual(rc_ok, 0)
        self.assertEqual(json.loads(buf.getvalue()), [])

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc_bad = swatch.main(["check", "#d97706,#ca8a04", "--on", "#ffffff"])
        self.assertEqual(rc_bad, 1)
        self.assertTrue(json.loads(buf.getvalue()))


class PaletteGate(unittest.TestCase):
    def make_tree(self, colours=None, js_colours=None, baseline_rows=None, extract="csv:color", min_c="3.0"):
        root = tempfile.mkdtemp(prefix="swatch-gate-")
        self.addCleanup(shutil.rmtree, root)
        cols = colours if colours is not None else ["#1d4ed8", "#b45309"]
        src_rel = "sample/palette.csv" if extract.startswith("csv:") else "sample/palette.js"
        src_path = os.path.join(root, *src_rel.split("/"))
        os.makedirs(os.path.dirname(src_path), exist_ok=True)
        if extract.startswith("csv:"):
            write_csv(src_path, ["name", "color"], [{"name": f"c{i}", "color": c} for i, c in enumerate(cols)])
        else:
            live = js_colours if js_colours is not None else cols
            with open(src_path, "w", encoding="utf-8") as fh:
                fh.write("const PAL = [" + ", ".join(f"'{c}'" for c in live) + "];\n")
        pal_path = os.path.join(root, "modules", "swatch", "palettes.csv")
        write_csv(pal_path, swatch.PALETTE_COLS, [{
            "id": "sample", "group": "test", "name": "Sample", "source": src_rel,
            "extract": extract, "bg": "#ffffff", "min_contrast": min_c, "min_de": "12.0",
            "colours": "|".join(cols), "notes": "fixture",
        }])
        base_path = os.path.join(root, "modules", "swatch", "baseline.csv")
        write_csv(base_path, swatch.BASELINE_COLS, baseline_rows or [])
        return root, pal_path, base_path

    def test_clean_palette_passes_gate(self):
        root, pal, base = self.make_tree()
        res = swatch.gate(root=root, palettes_path=pal, baseline_path=base)
        self.assertTrue(res["ok"])
        self.assertEqual(res["findings"], [])
        self.assertEqual(res["palettes"][0]["status"], "pass")

    def test_bad_pair_fails_gate_and_cli(self):
        root, pal, base = self.make_tree(colours=["#d97706", "#ca8a04"])
        res = swatch.gate(root=root, palettes_path=pal, baseline_path=base)
        self.assertFalse(res["ok"])
        self.assertTrue(any(f["check"] == "tell-apart" and f["vision"] == "deutan" for f in res["new_findings"]))
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = swatch.main(["gate", "--root", root, "--palettes", pal, "--baseline", base])
        self.assertEqual(rc, 1)
        self.assertIn("NEW", buf.getvalue())

    def test_low_contrast_fails_gate(self):
        root, pal, base = self.make_tree(colours=["#1d4ed8", "#eeeeee"])
        res = swatch.gate(root=root, palettes_path=pal, baseline_path=base)
        self.assertFalse(res["ok"])
        self.assertTrue(any(f["check"] == "contrast" for f in res["new_findings"]))

    def test_js_extraction_and_source_drift_caught(self):
        root, pal, base = self.make_tree(
            colours=["#1d4ed8", "#b45309"],
            js_colours=["#1d4ed8", "#991b1b"],
            extract="js:const PAL =",
        )
        res = swatch.gate(root=root, palettes_path=pal, baseline_path=base)
        self.assertFalse(res["ok"])
        self.assertEqual(res["new_findings"][0]["check"], "sync")

    def test_js_unique_deduplicates_intentional_aliases(self):
        root, pal, base = self.make_tree(
            colours=["#1d4ed8", "#b45309"],
            js_colours=["#1d4ed8", "#b45309", "#1d4ed8"],
            extract="js-unique:const PAL =",
        )
        res = swatch.gate(root=root, palettes_path=pal, baseline_path=base)
        self.assertTrue(res["ok"])

    def test_missing_source_caught(self):
        root, pal, base = self.make_tree()
        os.remove(os.path.join(root, "sample", "palette.csv"))
        res = swatch.gate(root=root, palettes_path=pal, baseline_path=base)
        self.assertFalse(res["ok"])
        self.assertEqual(res["new_findings"][0]["check"], "sync")

    def test_baseline_ratchet_and_strict_and_stale(self):
        bad_cols = ["#b8401f", "#2e7a3c"]
        # One known protan finding:
        base_rows = [{
            "palette": "sample", "check": "tell-apart", "colours": "#b8401f|#2e7a3c",
            "vision": "protan", "value": "10.3", "reason": "known",
        }]
        root, pal, base = self.make_tree(colours=bad_cols, baseline_rows=base_rows)
        res = swatch.gate(root=root, palettes_path=pal, baseline_path=base)
        self.assertTrue(res["ok"])
        self.assertEqual(res["palettes"][0]["status"], "baseline")
        self.assertEqual(res["stale_baseline"], [])

        # Strict mode ignores baseline and fails:
        strict_res = swatch.gate(root=root, palettes_path=pal, baseline_path=base, strict=True)
        self.assertFalse(strict_res["ok"])

        # Once fixed, baseline row is flagged stale and --fail-on-stale exits 1:
        root2, pal2, base2 = self.make_tree(colours=["#b8401f", "#1d7a52"], baseline_rows=base_rows)
        res2 = swatch.gate(root=root2, palettes_path=pal2, baseline_path=base2)
        self.assertTrue(res2["ok"])
        self.assertEqual(len(res2["stale_baseline"]), 1)
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = swatch.main(["gate", "--root", root2, "--palettes", pal2, "--baseline", base2, "--fail-on-stale"])
        self.assertEqual(rc, 1)

    def test_validation_refuses_bad_rows(self):
        root, pal, _ = self.make_tree()
        # Duplicate id
        with open(pal, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        write_csv(pal, swatch.PALETTE_COLS, [rows[0], rows[0]])
        with self.assertRaises(ValueError):
            swatch.load_palettes(pal)

        # Negative min_de
        bad = dict(rows[0], min_de="0")
        write_csv(pal, swatch.PALETTE_COLS, [bad])
        with self.assertRaises(ValueError):
            swatch.load_palettes(pal)

        # Duplicate baseline row
        base = os.path.join(root, "dup-base.csv")
        brow = {"palette": "a", "check": "contrast", "colours": "#eee", "vision": "typical", "value": "1.1", "reason": "x"}
        write_csv(base, swatch.BASELINE_COLS, [brow, brow])
        with self.assertRaises(ValueError):
            swatch.load_baseline(base)

    def test_repo_palette_gate_passes_and_findings_match(self):
        if not os.path.isfile(os.path.join(REPO, "modules", "swatch", "palettes.csv")):
            self.skipTest("running outside full repository")
        res = swatch.gate(root=REPO)
        self.assertTrue(res["ok"], res["new_findings"])
        self.assertEqual(res["stale_baseline"], [])
        ids = {s["id"]: s for s in res["palettes"]}
        for required in ("studio-viz-8", "hybrids-kcol-light", "groovy-channels", "groovy-patterns", "homes-light", "homes-dark"):
            self.assertIn(required, ids)
        self.assertEqual(ids["homes-light"]["status"], "pass")
        self.assertEqual(ids["homes-dark"]["status"], "pass")
        self.assertEqual(ids["studio-feel-toy"]["status"], "pass")
        # Committed findings.csv matches live audit count
        with open(os.path.join(REPO, "modules", "swatch", "findings.csv"), encoding="utf-8") as fh:
            committed = list(csv.DictReader(fh))
        self.assertEqual(len(committed), len(res["findings"]))


if __name__ == "__main__":
    unittest.main(verbosity=1)
