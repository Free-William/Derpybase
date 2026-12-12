# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for T7, workbook lint (DRAFT). Every flagged sheet in team_workbook.py has a twin that must not be
flagged: that twin is the rule's known-bad input.

  python -m unittest test_lint -v        (from modules/bi-lint)

Set DERPY_TWB_XSD to a clone of tableau/tableau-document-schemas to check the fixture's sheets against Tableau's
2026.3 schema (advisory: the schema wants explain-data, which Desktop's own files don't carry).
"""
import csv
import io
import json
import os
import shutil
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

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _write_rules(self, rows, fields=lint.RULE_FIELDS):
        p = os.path.join(tempfile.mkdtemp(dir=self.tmp), "rules.csv")
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        return p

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
        with open(self.twb, "rb") as fh:
            before = fh.read()
        out = os.path.join(self.tmp, "out")
        rc = lint.main([self.twb, "--out", out])
        self.assertEqual(rc, 1)                                   # something was flagged
        with open(self.twb, "rb") as fh:
            self.assertEqual(fh.read(), before)
        with open(os.path.join(out, "lint.json"), encoding="utf-8") as fh:
            j = json.load(fh)
        self.assertEqual([r["id"] for r in j["rules"]], ["L1", "L2", "L3", "L4"])
        with open(os.path.join(out, "lint.md"), encoding="utf-8") as fh:
            self.assertIn("Read-only", fh.read())

    def test_rules_table_is_valid_and_shared(self):
        rows = lint.load_rules()
        keys = {(r["id"], r["tool"], r["variant"]) for r in rows}
        self.assertEqual(keys, {
            ("L1", "tableau", "base"), ("L1", "tableau", "avg"), ("L1", "powerbi", "dax"),
            ("L2", "tableau", "base"), ("L3", "tableau", "base"), ("L4", "tableau", "base"),
        })
        self.assertEqual(lint.RULES, lint.public_rules())
        self.assertEqual(lint.main(["--check-rules"]), 0)
        with self.assertRaises(KeyError):
            lint.rule("L99")

    def test_rules_table_rejects_known_bad_rows(self):
        good = lint.load_rules()
        # 1. missing required column
        bad_cols = self._write_rules([{k: r[k] for k in lint.RULE_FIELDS if k != "fix"} for r in good],
                                     fields=[k for k in lint.RULE_FIELDS if k != "fix"])
        with self.assertRaisesRegex(ValueError, "missing required column"):
            lint.load_rules(bad_cols)
        # 2. empty table
        empty = self._write_rules([])
        with self.assertRaisesRegex(ValueError, "empty"):
            lint.load_rules(empty)
        # 3. blank required field
        blank = [dict(r) for r in good]
        blank[0]["why"] = ""
        with self.assertRaisesRegex(ValueError, "missing required field 'why'"):
            lint.load_rules(self._write_rules(blank))
        # 4. unknown tool
        bad_tool = [dict(r) for r in good]
        bad_tool[0]["tool"] = "excel"
        with self.assertRaisesRegex(ValueError, "unknown tool"):
            lint.load_rules(self._write_rules(bad_tool))
        # 5. unknown severity
        bad_sev = [dict(r) for r in good]
        bad_sev[0]["severity"] = "warning"
        with self.assertRaisesRegex(ValueError, "unknown severity"):
            lint.load_rules(self._write_rules(bad_sev))
        # 6. duplicate key
        dup = [dict(r) for r in good] + [dict(good[0])]
        with self.assertRaisesRegex(ValueError, "duplicate rule key"):
            lint.load_rules(self._write_rules(dup))
        # 7. inconsistent name for same rule id across tools
        bad_name = [dict(r) for r in good]
        for r in bad_name:
            if r["id"] == "L1" and r["tool"] == "powerbi":
                r["name"] = "different-name"
        with self.assertRaisesRegex(ValueError, "disagrees"):
            lint.load_rules(self._write_rules(bad_name))
        # 8. invalid regex pattern
        bad_pat = [dict(r) for r in good]
        bad_pat[-1]["pattern"] = "[unclosed"
        bad_pat_path = self._write_rules(bad_pat)
        with self.assertRaisesRegex(ValueError, "invalid regex"):
            lint.load_rules(bad_pat_path)
        self.assertEqual(lint.main(["--check-rules", "--rules", bad_pat_path]), 1)

    def test_dax_row_ratio_uses_shared_rule_row(self):
        yes = [
            "AVERAGEX(fct_claim, DIVIDE(fct_claim[allowed_amt], fct_claim[billed_amt]))",
            "SUMX('Fact Claim', 'Fact Claim'[paid_amt] / 'Fact Claim'[claim_count])",
            "averagex(t, t[a]/t[b])",
        ]
        no = [
            "",
            None,
            "DIVIDE(SUM(fct_claim[paid_amt]), SUM(fct_claim[claim_count]))",
            "// AVERAGEX(fct_claim, DIVIDE(fct_claim[a], fct_claim[b]))\nSUM(fct_claim[a])",
            "-- SUMX(fct_claim, fct_claim[a] / fct_claim[b])\nSUM(fct_claim[a])",
            "/* AVERAGEX(t, DIVIDE(t[a], t[b])) */ SUM(t[a])",
            '"AVERAGEX(t, DIVIDE(t[a], t[b]))"',
        ]
        for expr in yes:
            self.assertTrue(lint.dax_row_ratio(expr), expr)
        for expr in no:
            self.assertFalse(lint.dax_row_ratio(expr), expr)
        # editing the powerbi rule pattern in a temp rules.csv changes what dax_row_ratio flags
        custom = [dict(r) for r in lint.load_rules()]
        for r in custom:
            if (r["id"], r["tool"], r["variant"]) == ("L1", "powerbi", "dax"):
                r["pattern"] = r"\bCUSTOM_RATIO_FN\s*\("
        p = self._write_rules(custom)
        self.assertFalse(lint.dax_row_ratio(yes[0], path=p))
        self.assertTrue(lint.dax_row_ratio("CUSTOM_RATIO_FN(fct_claim[a])", path=p))

    def test_custom_rules_csv_drives_lint_output(self):
        custom = [dict(r) for r in lint.load_rules()]
        for r in custom:
            if (r["id"], r["tool"], r["variant"]) == ("L1", "tableau", "base"):
                r["why"] = "SENTINEL_L1_WHY"
                r["fix"] = "SENTINEL_L1_FIX"
            elif (r["id"], r["tool"], r["variant"]) == ("L1", "tableau", "avg"):
                r["severity"] = "misleading"
                r["why"] = "SENTINEL_L1_AVG_WHY"
        p = self._write_rules(custom)
        res = lint.lint(self.twb, rules_path=p)
        summed = next(f for f in res["findings"] if f["sheet"] == "Paid per claim by payer")
        avg = next(f for f in res["findings"] if f["sheet"] == "Paid per claim, averaged")
        self.assertEqual(summed["why"], "SENTINEL_L1_WHY")
        self.assertEqual(summed["fix"], "SENTINEL_L1_FIX")
        self.assertEqual(avg["severity"], "misleading")
        self.assertEqual(avg["why"], "SENTINEL_L1_AVG_WHY")

    def test_a_clean_workbook_exits_zero(self):
        clean = [s for s in tw.SHEETS if s[1] is None]
        p = os.path.join(self.tmp, "clean.twb")
        with open(p, "w") as f:
            f.write(tw.workbook(clean))
        self.assertEqual(lint.main([p, "--out", os.path.join(self.tmp, "clean")]), 0)

    @unittest.skipUnless(os.environ.get("DERPY_TWB_XSD"), "set DERPY_TWB_XSD to check sheets against Tableau's schema")
    def test_fixture_sheets_match_tableaus_schema(self):
        chk = os.path.join(HERE, "..", "..", "tools", "bi-check", "twb_xsd_check.py")
        p = subprocess.run([sys.executable, chk, os.environ["DERPY_TWB_XSD"], self.twb], capture_output=True, text=True)
        errors = [l for l in p.stdout.splitlines() + p.stderr.splitlines() if "ERROR" in l]
        self.assertEqual([e for e in errors if "explain-data" not in e], [])


if __name__ == "__main__":
    unittest.main()
