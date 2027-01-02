# SPDX-License-Identifier: Apache-2.0
"""Tests for T1b (bi-improve). Each check has a known-bad input. Run: python -m unittest test_improve -v"""
import csv
import os
import re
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
        # 31 since the warehouse gained dim_month.month_start (the Calendar date column, f4317c50): the source is built
        # from the warehouse's own catalog, so a new column there is a new field here
        self.assertEqual(len(f), 31)
        self.assertEqual((f["month_start"]["relation"], f["month_start"]["remote"]), ("dim_month", "month_start"))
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
        self.assertEqual(len(I.inventory(I.load(tdsx)["ds"])["fields"]), 31)
        ds = ET.fromstring(open(self.tds, encoding="utf-8").read())
        wb = ET.Element("workbook")
        dss = ET.SubElement(wb, "datasources")
        ET.SubElement(dss, "datasource", {"name": "Parameters"})
        dss.append(ds)
        twb = os.path.join(self.tmp, "team.twb")
        with open(twb, "w", encoding="utf-8") as f:
            f.write(ET.tostring(wb, encoding="unicode"))
        self.assertEqual(len(I.inventory(I.load(twb)["ds"])["fields"]), 31)       # Parameters is skipped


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
        self.assertEqual(cur["field:load_batch"]["caption"]["value"], "Load Batch")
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
        self.assertNotIn("field:paid_amt", subjects)                  # our layer's measure describes it now
        d2, _ = self.fresh(ours=False)
        with open(os.path.join(d2, "fill.csv"), newline="", encoding="utf-8") as f:
            self.assertIn("field:paid_amt", {r["subject"] for r in csv.DictReader(f)})   # "paid amount" alone is too thin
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
    def write(self, d, origin=None, hides=True):
        I.approve_all(os.path.join(d, "rows.csv"), origin, kinds=("captions", "descriptions", "pane") + (("hides",) if hides else ()))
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
        self.assertEqual(caps["load_batch"], "Load Batch")                  # a rule's proposal, approved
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


class ReviewFindings(Base):
    """What two fresh reviewers (code, and a Tableau practitioner) found, each pinned by its known-bad input."""

    def team_text(self):
        with open(self.tds, encoding="utf-8") as f:
            return f.read()

    def put(self, name, text):
        path = os.path.join(tempfile.mkdtemp(dir=self.tmp), name)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return path

    def rows_with(self, *extra):
        d = tempfile.mkdtemp(dir=self.tmp)
        rp = os.path.join(d, "rows.csv")
        blend.write_rows(list(extra), rp)
        return d, rp

    def test_hides_only_true_duplicates_and_never_by_default(self):
        d, res = self.fresh(ours=False)
        cur = blend.current(res["rows"])
        hidden = {s for s, a in cur.items() if "hidden" in a}
        self.assertNotIn("field:svc_month", hidden)           # a date the team filed under Dates: not a duplicate
        for s in hidden:
            self.assertIn("Metadata API", cur[s]["hidden"]["note"])      # the reviewer's check, named on the proposal
        d, res = self.fresh()
        new = I.approve_all(os.path.join(d, "rows.csv"))
        self.assertFalse([r for r in new if r["attr"] == "hidden"])     # approve-all leaves hides alone
        dest, rep = I.publish(self.tds, os.path.join(d, "rows.csv"), os.path.join(d, "out"))
        caps = [f["caption"] or f["name"] for f in I.inventory(self.ds(dest))["fields"] if not f["hidden"]]
        self.assertEqual(len(caps), len(set(caps)), caps)                # both copies shown, told apart by table
        self.assertIn("Payer (fct_claim)", caps)

    def test_plain_rule_hides_only_unfiled_duplicate_keys(self):
        t = self.team_text()
        unfiled = re.sub(r"<folders-common>.*?</folders-common>", "", t, flags=re.S)
        self.assertNotEqual(unfiled, t)
        d = tempfile.mkdtemp(dir=self.tmp)
        cur = blend.current(I.run(self.put("unfiled.tds", unfiled), d)["rows"])
        hidden = {s for s, a in cur.items() if "hidden" in a}
        self.assertIn("field:payer_code", hidden)              # same column on both ends, filed nowhere
        self.assertNotIn("field:svc_month", hidden)            # svc_month and month_key: related, not the same column
        filed = t.replace('<folder-item name="[payer_name]" type="field" />', '<folder-item name="[payer_name]" type="field" /><folder-item name="[payer_code]" type="field" />')
        self.assertNotEqual(filed, t)
        d = tempfile.mkdtemp(dir=self.tmp)
        cur = blend.current(I.run(self.put("filed.tds", filed), d)["rows"])
        hidden = {s for s, a in cur.items() if "hidden" in a}
        self.assertNotIn("field:payer_code", hidden)           # the team filed the fact's copy: it's in use
        self.assertIn("field:member_id", hidden)

    def test_desktop_feature_flag_tags(self):
        t = self.team_text().replace("<object-graph>", "<_.fcp.ObjectModelEncapsulateLegacy.true...object-graph>").replace(
            "</object-graph>", "</_.fcp.ObjectModelEncapsulateLegacy.true...object-graph>")
        fc = t[t.index("<folders-common>"):t.index("</folders-common>") + len("</folders-common>")]
        pair = fc.replace("folders-common", "_.fcp.SchemaViewerObjectModel.false...folders-common") + fc.replace(
            "folders-common", "_.fcp.SchemaViewerObjectModel.true...folders-common")
        t = t.replace(fc, pair)
        path = self.put("flags.tds", t)
        inv = I.inventory(I.load(path)["ds"])
        self.assertIn(("payer_code", "payer_code (dim_payer)"), inv["relationships"])
        d, _ = self.fresh()
        I.approve_all(os.path.join(d, "rows.csv"))
        dest, rep = I.publish(path, os.path.join(d, "rows.csv"), os.path.join(d, "out"))
        ds = I.load(dest)["ds"]
        copies = I._all(ds, "folders-common")
        self.assertEqual(len(copies), 2)
        self.assertEqual([I._canon(x) for x in copies[0]], [I._canon(x) for x in copies[1]])   # both copies say the same
        self.assertNotIn("1. Measures", [f.get("name") for f in copies[0]])

    def test_relationship_change_caught_under_feature_flags(self):
        t = self.team_text().replace("object-graph>", "_.fcp.ObjectModelEncapsulateLegacy.true...object-graph>")
        bad = t.replace("<relationships>", "<relationships><relationship><expression op='='/></relationship>", 1)
        self.assertNotEqual(bad, t)
        self.assertTrue(I.untouched(t, bad))

    def test_unindented_file_is_not_refused(self):
        t = re.sub(r">\s+<", "><", self.team_text())
        path = self.put("flat.tds", t)
        d, rp = self.rows_with(blend.row("field:paid_amt", "caption", "Paid", "person"))
        dest, rep = I.publish(path, rp, os.path.join(d, "out"))
        self.assertEqual(I.inventory(I.load(dest)["ds"])["fields"][[f["name"] for f in I.inventory(I.load(dest)["ds"])["fields"]].index("paid_amt")]["caption"], "Paid")

    def test_existing_aliases_alone_change_nothing(self):
        t = self.team_text().replace("<column caption='Bill kind'", "<column caption='Bill kind'", 1)
        ds = ET.fromstring(t)
        col = next(c for c in ds.findall("column") if c.get("name") == "[bill_kind]") if any(c.get("name") == "[bill_kind]" for c in ds.findall("column")) else None
        if col is None:
            col = ET.SubElement(ds, "column", {"datatype": "string", "name": "[bill_kind]", "role": "dimension", "type": "nominal"})
        al = ET.SubElement(col, "aliases")
        ET.SubElement(al, "alias", {"key": '"OFFICE"', "value": "Office visit"})
        text = "<?xml version='1.0' encoding='utf-8' ?>\n<!-- saved by Desktop -->\n" + ET.tostring(ds, encoding="unicode")
        path = self.put("aliases.tds", text)
        src = I.load(path)
        rows = I.their_rows(I.inventory(src["ds"]))
        out, rep = I.write_back(src, rows)
        self.assertIsNone(out)
        d = tempfile.mkdtemp(dir=self.tmp)
        rp = os.path.join(d, "rows.csv")
        blend.write_rows(rows, rp)
        dest, _ = I.publish(path, rp, os.path.join(d, "out"))
        self.assertEqual(open(dest, "rb").read(), open(path, "rb").read())

    def test_fill_values_are_checked(self):
        d, res = self.fresh()
        fill = os.path.join(d, "bad_fill.csv")
        with open(fill, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, I.FILL_FIELDS)
            w.writeheader()
            for subj, attr, v in (("field:load_batch", "hidden", "yes"), ("field:paid_amt", "position", "first"),
                                  ("field:bill_kind", "value_labels", "OFFICE=Office"), ("field:paid_amt", "hidden", "1"),
                                  ("field:dx_code", "hidden", "FALSE")):
                w.writerow({"subject": subj, "attr": attr, "value": v})
        new, skipped = I.accept(fill, os.path.join(d, "rows.csv"))
        self.assertEqual(len(skipped), 4, skipped)
        self.assertEqual([(r["subject"], r["value"]) for r in new], [("field:dx_code", "false")])
        # a bad value that reached the rows some other way is refused at write time, not a crash
        blend.write_rows([blend.row("field:paid_amt", "position", "first", "person")], os.path.join(d, "rows.csv"), append=True)
        dest, rep = I.publish(self.tds, os.path.join(d, "rows.csv"), os.path.join(d, "out"))
        self.assertIn("field:paid_amt", {x["subject"] for x in rep["refused"]})

    def test_an_added_column_keeps_tableaus_role(self):
        t = self.team_text()
        ds = ET.fromstring(t)
        for c in [c for c in ds.findall("column") if c.get("name") == "[claim_count]"]:
            ds.remove(c)
        for rec in ds.iter("metadata-record"):
            if rec.findtext("local-name") == "[claim_count]":
                rec.find("aggregation").text = "Count"
        path = self.put("count.tds", ET.tostring(ds, encoding="unicode"))
        d, rp = self.rows_with(blend.row("field:claim_count", "caption", "Claim lines", "person"))
        dest, rep = I.publish(path, rp, os.path.join(d, "out"))
        col = next(c for c in I.load(dest)["ds"].findall("column") if c.get("name") == "[claim_count]")
        self.assertEqual(col.get("role"), "dimension")       # Count in the metadata record: Tableau made it a dimension

    def test_number_prefix_is_not_any_number(self):
        for name in ("30 Day Readmits", "90 Day Readmits", "07 Day Avg", "1. Year Retention", "7 Day Avg", "12 Month Total", "2 Midnight Rule",
                     "1-Year Retention", "24h Volume"):
            self.assertIsNone(I.strip_prefix(name)[1], name)
        for name, want in (("01 Payer", "Payer"), ("1. Measures", "Measures"), ("01b Payer Name", "Payer Name"), ("zz Other", "Other")):
            self.assertEqual(I.strip_prefix(name)[0], want)

    def workbook(self, second_db="warehouse", sheet_uses=None, proxy=False):
        ds = ET.fromstring(self.team_text())
        ds.set("name", "federated.one")
        wb = ET.Element("workbook")
        dss = ET.SubElement(wb, "datasources")
        ET.SubElement(dss, "datasource", {"name": "Parameters", "hasconnection": "false"})
        dss.append(ds)
        ds2 = ET.fromstring(self.team_text().replace('dbname="warehouse"', 'dbname="%s"' % second_db))
        ds2.set("name", "federated.two")
        ds2.set("caption", "Second")
        dss.append(ds2)
        if proxy:
            ds.find("connection").set("class", "sqlproxy")
        if sheet_uses:
            ws = ET.SubElement(ET.SubElement(wb, "worksheets"), "worksheet", {"name": "Sheet 1"})
            dep = ET.SubElement(ET.SubElement(ET.SubElement(ws, "table"), "view"), "datasource-dependencies", {"datasource": "federated.one"})
            ET.SubElement(dep, "column", {"name": "[%s]" % sheet_uses, "datatype": "string", "role": "dimension", "type": "nominal"})
        return ET.tostring(wb, encoding="unicode")

    def test_workbook_every_data_source_checked(self):
        t = self.workbook()
        self.assertTrue(I.untouched(t, t.replace('dbname="warehouse"', 'dbname="elsewhere"').replace(
            'dbname="elsewhere"', 'dbname="warehouse"', 1)))           # only the second data source changed
        path = self.put("two.twb", t)
        self.assertEqual(I.load(path, "Second")["ds"].get("name"), "federated.two")
        with self.assertRaises(ValueError):
            I.load(path, "nope")

    def test_workbook_on_a_published_source_is_refused(self):
        with self.assertRaises(ValueError) as e:
            I.load(self.put("proxy.twb", self.workbook(proxy=True)))
        self.assertIn("published data source", str(e.exception))

    def test_a_field_a_sheet_uses_is_not_hidden(self):
        path = self.put("used.twb", self.workbook(sheet_uses="payer_code"))
        d, rp = self.rows_with(blend.row("field:payer_code", "hidden", True, "person"))
        dest, rep = I.publish(path, rp, os.path.join(d, "out"))
        self.assertIn("field:payer_code", {x["subject"] for x in rep["refused"]})
        self.assertTrue(rep.get("unchanged", True))

    def test_pane_rebuild_keeps_what_nobody_moved(self):
        t = self.team_text()
        ds = ET.fromstring(t)
        dp = ET.Element("drill-paths")
        e = ET.SubElement(dp, "drill-path", {"name": "Payer drill"})
        ET.SubElement(e, "field").text = "[payer_code (dim_payer)]"
        ET.SubElement(e, "field").text = "[payer_name]"
        I._place(ds, dp)
        fc = I._one(ds, "folders-common")
        f3 = next(f for f in fc if f.get("name") == "3. Payer")
        f3.set("role", "dimensions")
        ET.SubElement(f3, "folder-item", {"name": "[Payer drill]", "type": "drillpath"})
        ET.SubElement(f3, "folder-item", {"name": "[Top payers]", "type": "field"})      # a set, not in the inventory
        ET.SubElement(fc, "folder", {"name": "Scratch"})                                   # the team's own empty folder
        path = self.put("drill.tds", ET.tostring(ds, encoding="unicode"))
        d, rp = self.rows_with(blend.row("field:dx_code", "folder", "Clinical", "person"))
        dest, rep = I.publish(path, rp, os.path.join(d, "out"))
        fc2 = I._one(I.load(dest)["ds"], "folders-common")
        f3b = next(f for f in fc2 if f.get("name") == "3. Payer")
        items = [(x.get("name"), x.get("type")) for x in f3b]
        self.assertIn(("[Payer drill]", "drillpath"), items)
        self.assertIn(("[Top payers]", "field"), items)
        self.assertEqual(f3b.get("role"), "dimensions")
        self.assertIn("Clinical", [f.get("name") for f in fc2])
        self.assertIn("Scratch", [f.get("name") for f in fc2])

    def test_alias_keys_by_type(self):
        self.assertEqual(I._alias_key("date", "2024-01-01"), "#2024-01-01#")
        self.assertEqual(I._alias_key("boolean", "True"), "true")
        self.assertEqual(I._alias_key("string", '"quoted'), '"""quoted"')
        self.assertEqual(I._alias_key("string", '"OFFICE"'), '"OFFICE"')
        self.assertEqual(I._alias_key("int64", 3), "3")

    def test_ratio_rule_ignores_safe_division(self):
        f = lambda fm: {"kind": "calc", "role": "measure", "aggregation": "Sum", "formula": fm}
        for fm in ("[paid_amt]/100", "DATEDIFF('day',[a],[b])/7", "[a] // per [b]", '"a/b"', "SUM([a])/SUM([b])", "STDEV([a])/[b]"):
            self.assertFalse(I._ratio_summed(f(fm)), fm)
        self.assertTrue(I._ratio_summed(f("[paid_amt] / [allowed_amt]")))

    def test_tdsx_streamed_and_kept(self):
        tdsx = os.path.join(self.tmp, "team3.tdsx")
        blob = os.urandom(4096)
        with zipfile.ZipFile(tdsx, "w") as z:
            z.comment = b"made by Desktop"
            z.write(self.tds, "team - Claims.tds", compress_type=zipfile.ZIP_DEFLATED)
            info = zipfile.ZipInfo("Data/Extracts/claims.hyper", date_time=(2024, 5, 6, 7, 8, 10))
            z.writestr(info, blob, compress_type=zipfile.ZIP_STORED)
        d, rp = self.rows_with()
        dest, rep = I.publish(tdsx, rp, os.path.join(d, "out"))
        self.assertEqual(open(dest, "rb").read(), open(tdsx, "rb").read())      # nothing approved: the file itself
        d, rp = self.rows_with(blend.row("field:paid_amt", "caption", "Paid", "person"))
        dest, rep = I.publish(tdsx, rp, os.path.join(d, "out"))
        with zipfile.ZipFile(dest) as z:
            i = z.getinfo("Data/Extracts/claims.hyper")
            self.assertEqual((i.compress_type, i.date_time, z.read(i)), (zipfile.ZIP_STORED, (2024, 5, 6, 7, 8, 10), blob))
            self.assertEqual(z.comment, b"made by Desktop")
        self.assertTrue(any("extract" in w for w in rep["warnings"]) is False)   # no hide, no extract warning

    def test_line_endings_and_bom_kept(self):
        raw = b"\xef\xbb\xbf" + self.team_text().replace("\n", "\r\n").encode("utf-8")
        path = os.path.join(tempfile.mkdtemp(dir=self.tmp), "crlf.tds")
        with open(path, "wb") as f:
            f.write(raw)
        d, rp = self.rows_with(blend.row("field:paid_amt", "caption", "Paid", "person"))
        dest, _ = I.publish(path, rp, os.path.join(d, "out"))
        out = open(dest, "rb").read()
        self.assertTrue(out.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\n", out.replace(b"\r\n", b""))

    def test_user_filters_stay_out_of_the_fill_sheet(self):
        t = self.team_text().replace("SUM([paid_amt]) / SUM([claim_count])", "ISMEMBEROF(&apos;Payers&apos;) OR USERNAME() = [payer_code]")
        self.assertNotEqual(t, self.team_text())
        path = self.put("rls.tds", t)
        d = tempfile.mkdtemp(dir=self.tmp)
        I.run(path, d)
        with open(os.path.join(d, "fill.csv"), newline="", encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("Calculation_1739204811", text)
        self.assertNotIn("USERNAME", text)

    def test_change_note_for_the_steward(self):
        d, rp = self.rows_with(blend.row("field:paid_amt", "caption", "Paid", "person"))
        I.publish(self.tds, rp, os.path.join(d, "out"))
        note = open(os.path.join(d, "out", "change-note.md"), encoding="utf-8").read()
        self.assertIn("02 Paid Amount → **Paid**", note)
        self.assertIn("same data source name", note)
        self.assertIn("not on the file name", note)


class ReviewGroups(unittest.TestCase):
    def test_adapter_scope_and_defaults(self):
        self.assertEqual(I.DEFAULT_KINDS, ("captions", "descriptions", "pane"))
        self.assertEqual(set(I.KINDS), set(I.WRITABLE) | {"levels"})
        self.assertNotIn("levels", I.WRITABLE)  # a Tableau drill, never a field fill

    def test_group_change_moves_only_the_requested_proposal(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "groups.csv")
            rows = os.path.join(d, "rows.csv")
            blend.write_rows([blend.row("field:x", a, "v", "fill", "proposed")
                              for a in ("description", "folder", "format")], rows)
            with open(path, "w", encoding="utf-8") as f:
                f.write("attr,kind\ndescription,pane\nfolder,descriptions\nformat,pane\n")
            groups, _ = I.bi_review.groups(("description", "folder"), path)
            result = I.bi_review.approve_all(rows, "fill", "tester", ("pane",), groups)
            self.assertEqual([r["attr"] for r in result], ["description"])

    def test_bad_rows_cannot_grant_hide_or_drop_a_group(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "groups.csv")
            for extra in ("", "hidden,pane", "hidden,hides\nfolder,pane", "hidden,typo", "hidden,hides,extra"):
                with self.subTest(extra=extra), self.assertRaisesRegex(ValueError, "groups.csv"):
                    with open(path, "w", encoding="utf-8") as f:
                        f.write("attr,kind\nfolder,pane\n" + extra)
                    I.bi_review.groups(("folder", "hidden"), path)

    def test_only_the_attr_kind_header_is_read(self):
        # C26 judge probe 11 (C26-F1): an extra named column used to pass, since only unnamed extra cells were refused.
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "groups.csv")
            for header in ("attr,kind,bypass", "attr,kind,kind", "kind,attr", "attr", "Attr,Kind"):
                with self.subTest(header=header), self.assertRaisesRegex(ValueError, "groups.csv:1: header"):
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(header + "\nfolder,pane,x\nhidden,hides,x\n")
                    I.bi_review.groups(("folder", "hidden"), path)
            with open(path, "w", encoding="utf-8-sig") as f:  # a BOM is still fine
                f.write("attr,kind\nfolder,pane\nhidden,hides\n")
            self.assertEqual(I.bi_review.groups(("folder", "hidden"), path)[0], {"folder": "pane", "hidden": "hides"})



class ValuesAnXmlFileCanCarry(unittest.TestCase):
    """C103-F08 & C118: a .tds is XML 1.0. Control characters, multiline captions/folders, non-finite/bool/hex
    positions, empty levels, and earlier-field caption hijacks are refused cleanly (twin of writers.js)."""

    def test_control_characters_and_line_breaks_are_refused(self):
        for attr, v in (("caption", "Paid\x07"), ("folder", "a\nb"), ("caption", "x\ry"), ("description", "bell\x07"),
                        ("value_labels", {"OFFICE": "Bad\x07"}), ("value_labels", {"K\x07": "Ok"}),
                        ("levels", ["bad\x07"]), ("levels", ["a\nb"]), ("levels", [])):
            self.assertIsNone(I.check_value(attr, v)[0], (attr, v))
        self.assertEqual(I.check_value("description", "two\nlines"), ("two\nlines", None))
        self.assertEqual(I.check_value("caption", "Paid"), ("Paid", None))
        self.assertEqual(I.check_value("levels", ["a", "b"]), (["a", "b"], None))

    def test_c118_position_rejects_bool_hex_and_non_finite(self):
        for bad in (True, False, "0x10", "Infinity", "-Infinity", float("inf"), float("nan")):
            self.assertIsNone(I.check_value("position", bad)[0], bad)
        self.assertEqual(I.check_value("position", "42.5"), (42.5, None))

    def test_c118_caption_hijack_refused_and_valid_swap_allowed(self):
        with tempfile.TemporaryDirectory() as d:
            tds = os.path.join(d, "team.tds")
            with open(tds, "w", encoding="utf-8") as fh:
                fh.write(T.team_tds(T.postgres_catalog()))
            src = I.load(tds)
            inv = I.inventory(src["ds"])
            f0, f1 = inv["fields"][0], inv["fields"][1]
            cap0, cap1 = f0["caption"] or f0["name"], f1["caption"] or f1["name"]
            # Hijack: f0 requests unmodified f1's caption -> f0 is refused, zero duplicate visible captions written
            txt, rep = I.write_back(src, I.their_rows(inv) + [blend.row("field:" + f0["name"], "caption", cap1, "person", "approved")])
            self.assertIsNone(txt)
            self.assertEqual([r["subject"] for r in rep["refused"]], ["field:" + f0["name"]])
            # Valid swap: f0 -> cap1, f1 -> cap0 -> both succeed with zero refusals
            src2 = I.load(tds)
            txt2, rep2 = I.write_back(src2, I.their_rows(inv) + [
                blend.row("field:" + f0["name"], "caption", cap1, "person", "approved"),
                blend.row("field:" + f1["name"], "caption", cap0, "person", "approved"),
            ])
            self.assertIsNotNone(txt2)
            self.assertEqual(rep2["refused"], [])
            after = {f["name"]: f["caption"] for f in I.inventory(ET.fromstring(txt2))["fields"]}
            self.assertEqual((after[f0["name"]], after[f1["name"]]), (cap1, cap0))

if __name__ == "__main__":
    unittest.main()
