# SPDX-License-Identifier: Apache-2.0
"""Tests for T1b (bi-improve). Each check has a known-bad input. Run: python -m unittest test_improve -v"""
import csv
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import improve as I  # noqa: E402
import team_source as T  # noqa: E402
import blend  # noqa: E402
import demo_warehouse as dw  # noqa: E402


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="improve-")
        cls.cat = T.postgres_catalog()
        cls.tds = os.path.join(cls.tmp, "team - Claims.tds")
        with open(cls.tds, "w", encoding="utf-8") as f:
            f.write(T.team_tds(cls.cat))
        cls.ours = dw.semantic_rows(cls.cat)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def fresh(self, ours=True):
        d = tempfile.mkdtemp(dir=self.tmp)
        res = I.run(self.tds, d, self.ours if ours else None, self.cat if ours else None)
        return d, res

    def ds(self, path):
        return I.load(path)["ds"]


class Step1Read(Base):
    def test_reads_every_field_with_its_tableau_name_and_column(self):
        inv = I.inventory(self.ds(self.tds))
        f = {x["name"]: x for x in inv["fields"]}
        self.assertEqual(len(f), 30)
        self.assertEqual((f["paid_amt"]["caption"], f["paid_amt"]["relation"], f["paid_amt"]["remote"]), ("02 Paid Amount", "fct_claim", "paid_amt"))
        self.assertEqual(f["payer_code (dim_payer)"]["relation"], "dim_payer")         # Desktop's duplicate naming, read as is
        self.assertEqual(f["Calculation_1739204812"]["formula"], "[paid_amt] / [allowed_amt]")
        self.assertEqual(f["bill_kind"]["folder"], "zz Other")
        self.assertIn(("payer_code", "payer_code (dim_payer)"), inv["relationships"])
        self.assertEqual(inv["ordering"], "alphabetic")

    def test_reads_a_tdsx_and_a_workbook(self):
        tdsx = os.path.join(self.tmp, "team.tdsx")
        with zipfile.ZipFile(tdsx, "w") as z:
            z.write(self.tds, "team - Claims.tds")
            z.writestr("Data/Extracts/claims.hyper", b"\x00not really an extract\x00")
        self.assertEqual(len(I.inventory(I.load(tdsx)["ds"])["fields"]), 30)
        ds = ET.fromstring(open(self.tds, encoding="utf-8").read())
        wb = ET.Element("workbook")
        dss = ET.SubElement(wb, "datasources")
        ET.SubElement(dss, "datasource", {"name": "Parameters"})
        dss.append(ds)
        twb = os.path.join(self.tmp, "team.twb")
        with open(twb, "w", encoding="utf-8") as f:
            f.write(ET.tostring(wb, encoding="unicode"))
        self.assertEqual(len(I.inventory(I.load(twb)["ds"])["fields"]), 30)       # Parameters is skipped


class Step2Issues(Base):
    def test_names_what_makes_the_pane_hard(self):
        iss = I.issues(I.inventory(self.ds(self.tds)))
        kinds = {x["kind"] for x in iss}
        for k in ("number prefix", "no description", "thin description", "database name", "ratio summed",
                  "key shown twice", "A to Z", "no drill paths", "internal name"):
            self.assertIn(k, kinds)
        self.assertEqual([x["subject"] for x in iss if x["kind"] == "ratio summed"], ["Calculation_1739204812"])
        # a ratio of sums is fine: Paid per Claim isn't flagged; nor is a row-level difference, which adds up fine
        self.assertNotIn("Calculation_1739204811", [x["subject"] for x in iss if x["kind"] == "ratio summed"])
        inv = I.inventory(self.ds(self.tds))
        inv["fields"].append(dict(inv["fields"][-1], name="Calculation_9", formula="[billed_amt] - [paid_amt]", caption="Write-off"))
        self.assertEqual([x["subject"] for x in I.issues(inv) if x["kind"] == "ratio summed"], ["Calculation_1739204812"])

    def test_prefixes_are_read_as_order(self):
        self.assertEqual(I.strip_prefix("01 Payer"), ("Payer", 1.0))
        self.assertEqual(I.strip_prefix("01b Payer Name"), ("Payer Name", 1.02))
        self.assertEqual(I.strip_prefix("1. Measures"), ("Measures", 1.0))
        self.assertEqual(I.strip_prefix("zz Other"), ("Other", 999.0))
        for keep in ("2024 Plan", "3M share", "Q1 sales", "Payer", "1"):    # a year, a unit, a quarter: not sort prefixes
            self.assertIsNone(I.strip_prefix(keep)[1], keep)


class Step3Propose(Base):
    def test_our_layer_fills_what_it_knows(self):
        d, res = self.fresh()
        cur = blend.current(res["rows"])
        paid = cur["field:paid_amt"]
        self.assertEqual(paid["caption"]["status"], "proposed")
        self.assertEqual(paid["caption"]["origin"], "derpybase")
        spec = cur["field:specialty"]["description"]
        self.assertEqual(spec["origin"], "derpybase")
        self.assertTrue(spec["value"].endswith("Team note: spec group"))                # their words kept
        self.assertEqual(blend.decode("value_labels", cur["field:bill_kind"]["value_labels"]["value"])["OFFICE"], "office or clinic visit")
        self.assertEqual(blend.decode("levels", cur["drill:Year > Month"]["levels"]["value"]), ["cal_year", "month_key"])

    def test_without_our_layer_rules_still_help(self):
        d, res = self.fresh(ours=False)
        cur = blend.current(res["rows"])
        self.assertEqual(cur["field:paid_amt"]["caption"]["value"], "Paid Amount")
        self.assertEqual(cur["field:payer_name"]["position"]["value"], str(10000 + 1.02 * 10))
        self.assertEqual(cur["field:load_batch"]["caption"]["value"], "Load batch")
        self.assertEqual(cur["field:bill_kind"]["folder"]["value"], "Other")
        self.assertEqual(cur["field:payer_code"]["hidden"]["value"], "true")         # the fact's copy, not the dimension's
        self.assertNotIn("hidden", cur["field:payer_code (dim_payer)"])
        self.assertIn("ratio of sums", cur["field:Calculation_1739204812"]["description"]["value"])

    def test_fill_sheet_and_accept(self):
        d, res = self.fresh()
        with open(os.path.join(d, "fill.csv"), newline="", encoding="utf-8") as f:
            fill = list(csv.DictReader(f))
        subjects = {r["subject"] for r in fill}
        self.assertIn("field:Calculation_1739204811", subjects)        # Paid per Claim: nobody described it
        self.assertIn("field:paid_amt", subjects)                     # "paid amount" is too thin to count
        self.assertNotIn("field:specialty", subjects)                 # our layer described it
        self.assertNotIn("field:payer_code", subjects)                # about to be hidden
        for r in fill:
            if r["subject"] == "field:Calculation_1739204811":
                r["value"] = "Paid dollars per settled claim: total paid over the claim count."
        fill.append({"subject": "field:paid_amt", "attr": "formula", "value": "SUM([x])", "caption_now": "", "reads": "", "note": ""})
        with open(os.path.join(d, "fill.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, I.FILL_FIELDS)
            w.writeheader()
            w.writerows(fill)
        new, skipped = I.accept(os.path.join(d, "fill.csv"), os.path.join(d, "rows.csv"))
        self.assertEqual([(r["subject"], r["status"], r["origin"]) for r in new], [("field:Calculation_1739204811", "proposed", "fill")])
        self.assertEqual(len(skipped), 1)                              # a formula can't come in through fill.csv


class Step5Write(Base):
    def write(self, d, origin=None):
        I.approve_all(os.path.join(d, "rows.csv"), origin)
        out = os.path.join(d, "out")
        dest, rep = I.publish(self.tds, os.path.join(d, "rows.csv"), out)
        return dest, rep

    def test_same_names_same_calculations_same_connection(self):
        d, _ = self.fresh()
        dest, rep = self.write(d)
        with open(self.tds, encoding="utf-8") as f:
            before = f.read()
        with open(dest, encoding="utf-8") as f:
            after = f.read()
        self.assertEqual(I.untouched(before, after), [])
        self.assertEqual(os.path.basename(dest), os.path.basename(self.tds))     # republishing overwrites theirs
        names_before = {x["name"] for x in I.inventory(ET.fromstring(before))["fields"]}
        names_after = {x["name"] for x in I.inventory(ET.fromstring(after))["fields"]}
        self.assertEqual(names_before, names_after)

    def test_the_pane_after(self):
        d, _ = self.fresh()
        dest, rep = self.write(d)
        ds = self.ds(dest)
        cap = {c.get("name"): c.get("caption") or c.get("name") for c in ds.findall("column")}
        shown = [c for c in ds.findall("column") if c.get("hidden") != "true" and c.get("datatype") != "table"]
        caps = [cap[c.get("name")] for c in shown]
        self.assertEqual(len(caps), len(set(caps)), caps)                           # each key once
        self.assertFalse([c for c in caps if I.strip_prefix(c)[1] is not None])     # no number prefixes
        fc = next(e for e in ds if e.tag.endswith("folders-common"))
        self.assertFalse([f.get("name") for f in fc if I.strip_prefix(f.get("name"))[1] is not None])
        self.assertEqual(ds.find("layout").get("dim-ordering"), "ordinal")
        order = [cap[x.get("field")] for x in ds.find("field-sort-info")]
        self.assertLess(order.index("Payer"), order.index("Bill kind"))
        where = {i.get("name"): f.get("name") for f in fc for i in f if i.get("type") == "drillpath"}
        self.assertEqual(where.get("[Year > Month]"), "Time")
        self.assertEqual(ds.find("drill-paths/drill-path").get("name"), "Year > Month")

    def test_proposals_wait(self):
        d, _ = self.fresh()
        # Desktop's own formatting (single quotes, a comment) must survive when nothing is approved
        mine = os.path.join(d, os.path.basename(self.tds))
        with open(self.tds, encoding="utf-8") as f:
            t = f.read()
        with open(mine, "w", encoding="utf-8") as f:
            f.write(t.replace("?>\n", "?>\n<!-- as Desktop saved it -->\n", 1).replace('version="18.1"', "version='18.1'", 1))
        dest, rep = I.publish(mine, os.path.join(d, "rows.csv"), os.path.join(d, "out"))
        with open(self.tds, encoding="utf-8") as f:
            before = I.inventory(ET.fromstring(f.read()))
        after = I.inventory(self.ds(dest))
        self.assertEqual([(x["name"], x["caption"]) for x in before["fields"]], [(x["name"], x["caption"]) for x in after["fields"]])
        self.assertGreater(rep["proposed"], 50)
        self.assertEqual(rep["changed"], [])
        with open(mine, "rb") as a, open(dest, "rb") as z:
            self.assertEqual(a.read(), z.read())                # nothing approved: their file, byte for byte

    def test_one_origin_at_a_time(self):
        d, _ = self.fresh()
        dest, rep = self.write(d, origin="inferred")
        caps = {x["name"]: x["caption"] for x in I.inventory(self.ds(dest))["fields"]}
        self.assertEqual(caps["load_batch"], "Load batch")                  # a rule's proposal, approved
        self.assertEqual(caps["paid_amt"], "02 Paid Amount")                 # ours still waits

    def test_our_layer_alone_hides_keys_not_measures(self):
        d, _ = self.fresh()
        dest, rep = self.write(d, origin="derpybase")
        ds = self.ds(dest)
        shown = [c for c in ds.findall("column") if c.get("hidden") != "true" and c.get("datatype") != "table"]
        caps = [c.get("caption") or c.get("name") for c in shown]
        self.assertEqual(len(caps), len(set(caps)), caps)
        names = {c.get("name") for c in shown}
        self.assertIn("[paid_amt]", names)              # a measure their workbooks use stays visible
        self.assertNotIn("[payer_code]", names)         # the fact's copy of a key doesn't
        self.assertEqual(rep["refused"], [])

    def test_refuses_what_it_must_not_write(self):
        d, _ = self.fresh()
        rp = os.path.join(d, "rows.csv")
        blend.write_rows([blend.row("field:paid_amt", "name", "paid", "person"),
                          blend.row("field:gone_field", "caption", "Gone", "person"),
                          blend.row("field:payer_name", "caption", "Payer", "person"),      # would duplicate Payer
                          blend.row("field:payer_code (dim_payer)", "caption", "Payer", "person")], rp, append=True)
        dest, rep = I.publish(self.tds, rp, os.path.join(d, "out"))
        why = {x["subject"]: x["why"] for x in rep["refused"]}
        self.assertIn("field:paid_amt", why)
        self.assertIn("field:payer_name", why)
        self.assertEqual([h["subject"] for h in rep["held"]], ["field:gone_field"])
        caps = {x["name"]: x["caption"] for x in I.inventory(self.ds(dest))["fields"]}
        self.assertEqual(caps["payer_name"], "01b Payer Name")

    def test_the_promise_is_checked(self):
        with open(self.tds, encoding="utf-8") as f:
            before = f.read()
        for bad in (before.replace('name="[paid_amt]"', 'name="[paid]"', 1),
                    before.replace("[paid_amt] / [allowed_amt]", "[paid_amt]", 1),
                    before.replace('dbname="warehouse"', 'dbname="other"', 1),
                    before.replace('aggregation="Sum"', 'aggregation="Avg"', 1)):
            self.assertNotEqual(bad, before)
            self.assertTrue(I.untouched(before, bad), bad[:0])

    def test_tdsx_keeps_everything_else(self):
        tdsx = os.path.join(self.tmp, "team2.tdsx")
        blob = b"\x00\x01extract bytes\x02"
        with zipfile.ZipFile(tdsx, "w") as z:
            z.write(self.tds, "team - Claims.tds")
            z.writestr("Data/Extracts/claims.hyper", blob)
        d, _ = self.fresh()
        I.approve_all(os.path.join(d, "rows.csv"))
        dest, rep = I.publish(tdsx, os.path.join(d, "rows.csv"), os.path.join(d, "out"))
        with zipfile.ZipFile(dest) as z:
            self.assertEqual(z.read("Data/Extracts/claims.hyper"), blob)
            self.assertIn('caption="Payer"', z.read("team - Claims.tds").decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
