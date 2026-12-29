import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lint


def rules(formula, mark="Bar", extra="", der="User"):
    root = lint.ET.fromstring(f'''<worksheet name="w"><mark class="{mark}"/>
        <datasource-dependencies datasource="d"><column name="[x]"><calculation formula="{formula}"/></column>
        <column-instance column="[x]" name="[i]" derivation="{der}"/></datasource-dependencies>
        <rows>[d].[i]</rows>{extra}</worksheet>''')
    return [x[0] for x in lint.lint_sheet(root, root, lint.calcs(root))]


class LintBounds(unittest.TestCase):
    def test_lint01(self):
        self.assertTrue(lint.row_ratio('IF [url]="https://example.invalid" THEN [a]/[b] END'))
        self.assertFalse(lint.row_ratio('1 /* [a]/[b] */'))

    def test_lint02(self):
        self.assertIn("L1", rules("SUM([a]/MAX([b],1))"))
        self.assertIn("L1a", rules("AVG([a]/[b])"))

    def test_lint03(self):
        for attr in ('include-zero="false"', 'range-type="fixed" max="-1"'):
            self.assertIn("L3", rules("1", extra=f'<encoding attr="space" field="[d].[i]" {attr}/>'))

    def test_lint04(self):
        for field in ("separate_claims", "claim_units", "birth_weight", "moderate_risk_members"):
            self.assertTrue(lint.row_ratio("[a]/[" + field + "]"))
        self.assertFalse(lint.row_ratio("[a]/([Parameters].[Threshold])"))

    def test_lint05(self):
        for formula in ("IFNULL(ABS(SUM([a])),0)", "IF ISNULL([a]) THEN 0 ELSE [a] END",
                        "IIF(ISNULL([a]),0,[a])", "ZN(WINDOW_SUM([a]))"):
            self.assertIn("L4", rules(formula, der="None"))

    def test_lint06(self):
        f = "COUNTD([x1])/TOTAL(COUNTD([x1]))"
        self.assertIn("L2", rules(f, "Pie"))
        self.assertNotIn("L2", rules(f, extra='<color column="[d].[i]"/>'))

    def test_lint07(self):
        cs = {("d", "[a]"): {"formula": "[a]" * 4}}
        self.assertLessEqual(len(lint._expand("[a]", "d", cs)), 65536)
        self.assertFalse(lint.calcs(lint.ET.fromstring('<datasource><column><calculation formula="1"/></column></datasource>')))

    def test_lint08(self):
        with tempfile.TemporaryDirectory() as d, patch.object(lint, "open", wraps=open) as files:
            p = Path(d, "w.twb")
            p.write_text("<workbook/>")
            lint.main([str(p), "--out", d])
            self.assertEqual([c.kwargs.get("encoding") for c in files.call_args_list], ["utf-8"] * 2)

    def test_caption(self):
        ds = '<datasource name="d"><column name="[Calculation_123]" caption="FX Rate"/></datasource>'
        for fn in ("SUM", "AVG"):
            self.assertEqual(rules(fn + "([paid_amt]/[Calculation_123])", extra=ds), [])

    def test_conversions(self):
        for field in ("conversion_factor", "usd_fx_rate", "currency_multiplier", "unit_conversion"):
            self.assertFalse(lint.row_ratio("[paid_amt]/[" + field + "]"))

    def test_null_branches(self):
        self.assertFalse(lint.fills_zero("IF ISNULL([a]) THEN 1 ELSEIF ([b] = 1) THEN 0 ELSE 2 END"))
        self.assertFalse(lint.fills_zero("IF ISNULL([a]) THEN 0 + 1 ELSE 2 END"))
        for expr in ("IIF(NOT ISNULL([a]), [a], 0)", "IF NOT ISNULL([a]) THEN [a] ELSE 0 END",
                     "IF ISNULL(SUM([a])) THEN 0 ELSE 1 END"):
            self.assertTrue(lint.fills_zero(expr))

    def test_axis(self):
        for attr in ('include-zero="false" range-type="fixed" min="100"',
                     'range-type="independentminfixedmax" max="-10"'):
            self.assertEqual(rules("1", extra=f'<encoding attr="space" field="[d].[i]" {attr}/>'), ["L3"])


if __name__ == "__main__":
    unittest.main()
