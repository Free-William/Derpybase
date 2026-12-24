# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for T7, workbook lint (DRAFT). Every flagged sheet in team_workbook.py has a twin that must not be
flagged: that twin is the rule's known-bad input.

  python -m unittest test_lint -v        (from modules/bi-lint)

Set DERPY_TWB_XSD to a clone of tableau/tableau-document-schemas to check the fixture's sheets against Tableau's
2026.3 schema (advisory: the schema wants explain-data, which Desktop's own files don't carry).
"""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lint  # noqa: E402
import team_workbook as tw  # noqa: E402


class Lint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="lint-")
        cls.twb = os.path.join(cls.tmp, "team.twb")
        with open(cls.twb, "w", encoding="utf-8") as f:
            f.write(tw.workbook())
        cls.res = lint.lint(cls.twb)

    def test_every_sheet_gets_exactly_its_rule(self):
        got = {}
        for f in self.res["findings"]:
            for sh in [f["sheet"]] + f.get("also_on", []):          # one L4 finding per field, naming every sheet
                got.setdefault(sh, set()).add(f["rule"])
        for name, rule, _s in tw.SHEETS:
            self.assertEqual(got.get(name, set()), {rule} if rule else set(), name)
        self.assertEqual(self.res["sheets"], len(tw.SHEETS))

    def test_findings_name_the_field_and_the_fix(self):
        f = next(x for x in self.res["findings"] if x["rule"] == "L1")
        self.assertEqual(f["field"], "Paid per claim (row)")
        self.assertIn("[paid_amt] / [claim_count]", f["detail"])
        self.assertIn("SUM([a]) / SUM([b])", f["fix"])
        l3 = next(x for x in self.res["findings"] if x["rule"] == "L3")
        self.assertEqual(l3["field"], "Paid")
        self.assertIn("100000", l3["detail"])

    def test_row_ratio(self):
        yes = ["[a] / [b]", "[a]/[b]", "{FIXED : SUM([a])} / [b]", "([a] - [c]) / [b]", "[a] / ([b] + 1)", "IIF([b] = 0, 0, [a] / [b])",
               "[a] / [lod_b]", "[a] / -[b]"]
        no = ["SUM([a]) / SUM([b])", "[a] / 100", "[a] / 1.5", "{FIXED [p] : SUM([a]) / SUM([b])}", '"a / b"', "[a] // per claim / no",
              "WINDOW_SUM(SUM([a])) / 2", "[a] * [b]", "[a] / (100)", "[a] / -1", "[a] / 1e3", "[a] / [Parameters].[Scale]",
              "[paid_amt] / [fx_rate]", "[qty] / [units_per_case]", "[a] / [d]"]
        for f in yes:
            self.assertTrue(lint.row_ratio(f), f)
        for f in no:
            self.assertFalse(lint.row_ratio(f, dims={"[d]"}), f)
        self.assertFalse(lint.row_ratio("[a] / [x]", names={"[x]": "EUR per USD rate"}))       # its caption says conversion

    def test_once_per_field_and_averages_are_a_check(self):
        l4 = [f for f in self.res["findings"] if f["rule"] == "L4" and f["field"] == "Paid, blanks as zero"]
        self.assertEqual(len(l4), 1)
        self.assertEqual(l4[0]["also_on"], ["Paid, blanks as zero, again"])
        avg = next(f for f in self.res["findings"] if f["sheet"] == "Paid per claim, averaged")
        self.assertEqual(avg["severity"], "check")
        self.assertEqual(next(f for f in self.res["findings"] if f["sheet"] == "Paid per claim by payer")["severity"], "misleading")

    def test_zero_fill(self):
        for f in ("ZN([a])", "zn( [a] )", "IFNULL([a], 0)", "IFNULL(SUM([a]), 0.0)"):
            self.assertTrue(lint.ZERO_FILL.search(f), f)
        for f in ("IFNULL([a], [b])", "IFNULL([a], 10)", "ISNULL([a])", '"ZN( is a function"'):
            self.assertFalse(lint.ZERO_FILL.search(lint._strip(f)), f)

    def test_twbx_and_feature_flag_tags(self):
        text = tw.workbook().replace("<datasource-dependencies", "<_.fcp.ObjectModelEncapsulateLegacy.true...datasource-dependencies") \
            .replace("</datasource-dependencies>", "</_.fcp.ObjectModelEncapsulateLegacy.true...datasource-dependencies>")
        p = os.path.join(self.tmp, "team.twbx")
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("team.twb", text)
            z.writestr("Data/extract.hyper", b"\0" * 16)
        res = lint.lint(p)
        self.assertEqual(sorted(f["rule"] for f in res["findings"]), sorted(f["rule"] for f in self.res["findings"]))

    def test_never_writes_the_workbook(self):
        before = open(self.twb, "rb").read()
        out = os.path.join(self.tmp, "out")
        rc = lint.main([self.twb, "--out", out])
        self.assertEqual(rc, 1)                                   # something was flagged
        self.assertEqual(open(self.twb, "rb").read(), before)
        j = json.load(open(os.path.join(out, "lint.json")))
        self.assertEqual([r["id"] for r in j["rules"]], ["L1", "L2", "L3", "L4"])
        self.assertIn("Read-only", open(os.path.join(out, "lint.md")).read())

    def test_a_clean_workbook_exits_zero(self):
        clean = [s for s in tw.SHEETS if s[1] is None]
        p = os.path.join(self.tmp, "clean.twb")
        with open(p, "w") as f:
            f.write(tw.workbook(clean))
        self.assertEqual(lint.main([p, "--out", os.path.join(self.tmp, "clean")]), 0)

    def test_rules_and_conversions_loaded_from_csv_rows(self):
        self.assertTrue(os.path.exists(os.path.join(lint.ROWS_DIR, "rules.csv")))
        self.assertTrue(os.path.exists(os.path.join(lint.ROWS_DIR, "conversions.csv")))
        self.assertTrue(os.path.exists(os.path.join(lint.ROWS_DIR, "pbi_patterns.csv")))
        self.assertEqual([r["id"] for r in lint.load_rules()], ["L1", "L2", "L3", "L4"])

    def test_powerbi_tmdl_and_visual_json_use_same_rules(self):
        pbi_dir = tempfile.mkdtemp(prefix="pbi-lint-")
        with open(os.path.join(pbi_dir, "claims.tmdl"), "w", encoding="utf-8") as fh:
            fh.write("\n".join([
                "table Claims",
                "  measure 'Bad Ratio' = SUMX(Claims, [paid_amt] / [claim_count])",
                "  measure 'Avg Ratio' = AVERAGEX(Claims, DIVIDE([paid_amt], [claim_count]))",
                "  measure 'Good Ratio' = DIVIDE(SUM(Claims[paid_amt]), SUM(Claims[claim_count]))",
                "  measure 'Good FX' = SUMX(Claims, [paid_amt] / [fx_rate])",
                "  measure 'Zero Fill' = COALESCE(SUM(Claims[paid_amt]), 0)",
                "  measure 'Blank Clean' = SUM(Claims[paid_amt])",
            ]))
        with open(os.path.join(pbi_dir, "report.json"), "w", encoding="utf-8") as fh:
            json.dump({"visuals": [
                {"name": "Truncated Bars", "visualType": "clusteredBarChart", "valueAxis": {"field": "Paid", "start": 5000}},
                {"name": "Log Bars", "visualType": "clusteredColumnChart", "valueAxis": {"field": "Paid", "axisScale": "Log"}},
                {"name": "Clean Bars", "visualType": "clusteredBarChart", "valueAxis": {"field": "Paid", "start": 0}},
                {"name": "Line Truncated OK", "visualType": "lineChart", "valueAxis": {"field": "Paid", "start": 5000}},
            ]}, fh)
        res = lint.lint(pbi_dir)
        by_field = {(f["rule"], f["sheet"], f["field"]): f["severity"] for f in res["findings"]}
        self.assertEqual(by_field.get(("L1", "claims.tmdl", "Bad Ratio")), "misleading")
        self.assertEqual(by_field.get(("L1", "claims.tmdl", "Avg Ratio")), "check")
        self.assertEqual(by_field.get(("L4", "claims.tmdl", "Zero Fill")), "check")
        self.assertEqual(by_field.get(("L3", "Truncated Bars", "Paid")), "misleading")
        self.assertEqual(by_field.get(("L3", "Log Bars", "Paid")), "misleading")
        # Known-bad twins must NOT be flagged
        fields_flagged = {f["field"] for f in res["findings"]}
        sheets_flagged = {f["sheet"] for f in res["findings"]}
        self.assertNotIn("Good Ratio", fields_flagged)
        self.assertNotIn("Good FX", fields_flagged)
        self.assertNotIn("Blank Clean", fields_flagged)
        self.assertNotIn("Clean Bars", sheets_flagged)
        self.assertNotIn("Line Truncated OK", sheets_flagged)

    def test_waivers_active_and_expired(self):
        wpath = os.path.join(self.tmp, "waivers.csv")
        with open(wpath, "w", encoding="utf-8") as fh:
            fh.write("rule,workbook,sheet,field,owner,reason,expires_on\n")
            fh.write("L3,team.twb,*,Paid,will,Approved executive zoom,2026-12-31\n")
            fh.write("L1,team.twb,Paid per claim by payer,*,pat,Temporary legacy report,2026-06-01\n")
        waivers = lint.load_waivers(wpath)
        res = lint.lint(self.twb, waivers=waivers, today="2026-12-15")
        # Active L3 waiver suppresses L3 findings into res["waived"]
        self.assertFalse(any(f["rule"] == "L3" for f in res["findings"]))
        self.assertTrue(any(f["rule"] == "L3" and f["waiver"]["owner"] == "will" for f in res.get("waived", [])))
        # Expired L1 waiver does NOT suppress the finding and marks waiver_expired
        l1_hits = [f for f in res["findings"] if f["rule"] == "L1" and f["sheet"] == "Paid per claim by payer"]
        self.assertEqual(len(l1_hits), 1)
        self.assertEqual(l1_hits[0]["waiver_expired"]["expires_on"], "2026-06-01")
        md = lint.lint_md([res])
        self.assertIn("### Waived findings", md)
        self.assertIn("EXPIRED WAIVER 2026-06-01", md)

    @unittest.skipUnless(os.environ.get("DERPY_TWB_XSD"), "set DERPY_TWB_XSD to check sheets against Tableau's schema")
    def test_fixture_sheets_match_tableaus_schema(self):
        chk = os.path.join(HERE, "..", "..", "tools", "bi-check", "twb_xsd_check.py")
        p = subprocess.run([sys.executable, chk, os.environ["DERPY_TWB_XSD"], self.twb], capture_output=True, text=True)
        errors = [l for l in p.stdout.splitlines() + p.stderr.splitlines() if "ERROR" in l]
        self.assertEqual([e for e in errors if "explain-data" not in e], [])


if __name__ == "__main__":
    unittest.main()
