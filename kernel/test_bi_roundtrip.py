# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for bi_roundtrip (DRAFT). Run: python test_bi_roundtrip.py

Standard library only for the core checks. Three optional checks run Microsoft's and Tableau's own validators
when they're available (each is skipped, and says so, otherwise):
  DERPY_TOMCHECK=path/to/tomcheck(.dll)     tools/bi-check/tomcheck, built with dotnet 8 (TOM loads and validates)
  DERPY_TWB_XSD=path/to/tableau-document-schemas/schemas   (lxml; Tableau's published XSD: advisory, not the gate)
  DERPY_PBIR_SCHEMAS=path/to/microsoft/json-schemas         (jsonschema; Power BI project and report schemas)
None of these opens a file in Power BI Desktop or Tableau Desktop. See docs/14-studio-bi-roundtrip.md, section 7.
"""
import io
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "fixtures", "bi"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "bi-check"))
import bi_roundtrip as b  # noqa: E402
import make_fixtures as mf  # noqa: E402

FIX = os.path.join(HERE, "fixtures", "bi")
STUDIO = os.path.join(HERE, "..", "semantic-layer", "ux", "studio.html")


def studio_model():
    h = Path(STUDIO).read_text(encoding="utf-8")
    return json.loads(re.search(r'<script id="model" type="application/json">(.*?)</script>', h, re.S).group(1))


def dax_refs_resolve(files):
    """Every 'Table'[Column] and [Measure] in the exported DAX names an object in the model (a static check: TOM's
    Validate() doesn't parse DAX, and no DAX engine runs here)."""
    tables, measures, problems = {}, set(), []
    for rel, text in files.items():
        if not rel.startswith("tables/"):
            continue
        tname = b._tmdl_name(re.search(r"^table (.+)$", text, re.M).group(1))[0]
        cols = set()
        for m in re.finditer(r"^\t(column|measure) (.+?)(?: =.*)?$", text, re.M):
            name = b._tmdl_name(m.group(2))[0]
            (cols if m.group(1) == "column" else measures).add(name)
        tables[tname] = cols
    for rel, text in files.items():
        if not rel.startswith("tables/"):
            continue
        text = re.sub(r"\tpartition [^\n]*= m\n(?:\t\t[^\n]*\n?|\n)*", "", text)   # M queries aren't DAX
        for line in text.split("\n"):
            if "sourceColumn" in line or line.strip().startswith(("annotation", "///", "column:")):
                continue
            for m in re.finditer(r"('(?:[^']|'')+'|\b[A-Za-z_][A-Za-z0-9_]*)\[([^\]]+)\]", line):
                t = b._tmdl_name(m.group(1))[0]
                if t in tables and m.group(2) not in tables[t] and m.group(2) != "attr":
                    problems.append("%s: %s[%s]" % (rel, t, m.group(2)))
            for m in re.finditer(r"(?<![\w'\]])\[([^\]]+)\]", line):
                if m.group(1) not in measures and not any(m.group(1) in c for c in tables.values()) and "DATATABLE" not in text:
                    problems.append("%s: [%s]" % (rel, m.group(1)))
    return problems


class ThreeStates(unittest.TestCase):
    """Codex 929's fixture: Cedar partial 185, Fir confirmed zero, Birch no eligible result."""

    def setUp(self):
        self.ir = mf.three_state()

    def test_reference_results(self):
        r = b.evaluate(self.ir, "approved_cost", "Region.region")
        self.assertEqual(r["CED"], {"value": 185, "state": "partial"})
        self.assertEqual(r["FIR"], {"value": 0, "state": "confirmed zero"})
        self.assertEqual(r["BIR"], {"value": None, "state": "no eligible result"})
        self.assertEqual(b.evaluate(self.ir, "avg_cost", "Region.region")["CED"]["state"], "partial")   # a ratio inherits partial

    def test_power_bi_carries_states_natively(self):
        files = b.tmdl_files(self.ir)
        cost = files["tables/Repair cost.tmdl"]
        self.assertIn("measure 'Approved cost state' =", cost)
        self.assertIn('"no eligible result"', cost)
        self.assertIn('"confirmed zero"', cost)
        self.assertIn("DATATABLE(", files["tables/DERPY Holds.tmdl"])
        self.assertIn("'DERPY Holds'.region", files["relationships.tmdl"])
        self.assertNotIn("HOLD", cost.split("annotation")[0].split("partition")[0].replace("Held", ""))   # held values stay out
        self.assertEqual(dax_refs_resolve(files), [])
        rec = b.receipt(self.ir, "powerbi")
        self.assertIn(("Repair cost.[Approved cost] result states", "native"), [(i["item"], i["status"]) for i in rec["items"]])

    def test_tableau_says_fallback_for_partial(self):
        rec = b.receipt(self.ir, "tableau")
        self.assertIn(("Repair cost.[Approved cost] result states", "fallback"), [(i["item"], i["status"]) for i in rec["items"]])

    def test_deterministic(self):
        self.assertEqual(b.tmdl_files(self.ir), b.tmdl_files(mf.three_state()))
        self.assertEqual(b.to_tds(self.ir), b.to_tds(mf.three_state()))
        self.assertEqual(json.dumps(b.to_bim(self.ir)), json.dumps(b.to_bim(mf.three_state())))


class RoundTrips(unittest.TestCase):
    def setUp(self):
        self.ir = mf.three_state()
        self.ir["tables"][0]["columns"][0]["sort_by"] = "region_order"
        self.c0 = b.canonical(self.ir)
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_equivalent_desktop_formats(self):
        for token, native in (("date", "YYYY-MM-DD"),
                              ("currency:USD:2", "$#,0.00;-$#,0.00;$#,0.00")):
            with self.subTest(native=native):
                self.ir["tables"][1]["measures"][0]["format"] = token
                model = b.to_bim(self.ir)
                model["model"]["tables"][1]["measures"][0]["formatString"] = native
                result = b.import_bim(model)
                self.assertFalse(result["inventory"]["unresolved"])
                self.assertEqual(result["tables"][1]["measures"][0]["format"], token)
                self.assertEqual(b.fmt_from("pbi", native), token)

    def test_currency_sections_must_agree(self):
        for native in ("$#,0.00;-$#,0.00;-", "$#,0.00;-$#,0;$#,0.00",
                       "$#,0.00;-$#,0.00;$#,0.00;@", "$#,0.00;"):
            self.assertEqual(b.fmt_from("pbi", native), {"pbi": native})
        self.assertEqual(b.fmt_from("pbi", r"\$#,0;-$#,0;\$#,0"), "currency:USD:0")

    def test_native_format_edits(self):
        for kind in ("bim", "tmdl"):
            custom = "$#,0.00;($#,0.00);-"
            for new, expected in (("0.00%", "percent:2"), (custom, {"pbi": custom}), (None, None)):
                with self.subTest(kind=kind, new=new):
                    if kind == "bim":
                        model = b.to_bim(self.ir)
                        table = model["model"]["tables"][1]
                        for key, name in (("columns", "Work date"), ("measures", "Cost per fact")):
                            field = next(x for x in table[key] if x["name"] == name)
                            if new is None:
                                del field["formatString"]
                            else:
                                field["formatString"] = new
                        result = b.import_bim(model)
                    else:
                        b.write_tmdl(self.ir, self.tmp)
                        path = os.path.join(self.tmp, "tables", "Repair cost.tmdl")
                        with open(path, encoding="utf-8") as f:
                            text = f.read()
                        for old in ("yyyy-mm-dd", "#,0.0"):
                            line = "\t\tformatString: %s\n"
                            text = text.replace(line % old, line % new if new else "")
                        with open(path, "w", encoding="utf-8") as f:
                            f.write(text)
                        result = b.import_tmdl(self.tmp)
                    self.assertEqual(len(result["inventory"]["unresolved"]), 2)
                    for hop in (result, b.import_bim(b.to_bim(result))):
                        table = next(t for t in hop["tables"] if t["name"] == "Repair cost")
                        for key, name in (("columns", "Work date"), ("measures", "Cost per fact")):
                            field = next(x for x in table[key] if b.caption(x) == name)
                            self.assertEqual(field.get("format"), expected)
                    self.assertFalse(hop["inventory"]["unresolved"])

    def test_bim(self):
        ir2 = b.import_bim(json.dumps(b.to_bim(self.ir)))
        self.assertEqual(b.diff(self.c0, b.canonical(ir2)), [])
        self.assertEqual(ir2["holds"], self.ir["holds"])

    def test_tmdl(self):
        b.write_tmdl(self.ir, os.path.join(self.tmp, "def"))
        ir2 = b.import_tmdl(os.path.join(self.tmp, "def"))
        self.assertEqual(b.diff(self.c0, b.canonical(ir2)), [])
        self.assertEqual(ir2["holds"], self.ir["holds"])

    def test_powerbi_date_hint_after_type_edit(self):
        table = self.ir["tables"][0]
        table["columns"].append({"name": "service_day", "datatype": "date", "description": "Visit day"})
        bim = b.to_bim(self.ir)
        col = next(c for c in bim["model"]["tables"][0]["columns"] if c["name"] == "service_day")
        folder = os.path.join(self.tmp, "date-model")
        b.write_tmdl(self.ir, folder)
        path = os.path.join(folder, "tables", table["name"] + ".tmdl")
        with open(path, encoding="utf-8") as f:
            original = f.read()
        prefix, tail = original.split("column service_day", 1)
        for native, expected in (("dateTime", "date"), ("string", "string"), ("int64", "int64")):
            col["dataType"] = native
            with open(path, "w", encoding="utf-8") as f:
                f.write(prefix + "column service_day" + tail.replace("dataType: dateTime", "dataType: " + native, 1))
            for fmt, restored in (("bim", b.import_bim(json.dumps(bim))), ("tmdl", b.import_tmdl(folder))):
                with self.subTest(fmt=fmt, native=native):
                    field = next(c for c in b.table(restored, table["name"])["columns"] if c["name"] == "service_day")
                    self.assertEqual(field["datatype"], expected)
                    self.assertEqual(field["description"], "Visit day")
                    issues = [r for r in restored["inventory"]["unresolved"] if "service_day" in r["item"]]
                    self.assertEqual(len(issues), int(native != "dateTime"))

    def test_tds(self):
        ir2 = b.import_tableau(b.to_tds(self.ir))
        self.assertEqual(b.diff(self.c0, b.canonical(ir2)), [])

    def test_tableau_native_type_overrides_old_date_hint(self):
        for native, expected in (("string", "string"), ("integer", "int64"), ("real", "double"),
                                 ("datetime", "datetime"), ("boolean", "boolean"), ("date", "date"),
                                 (None, "date"), ("unknown", "date")):
            with self.subTest(native=native):
                ds = ET.fromstring(b.to_tds(self.ir))
                rec = ds.find(".//metadata-record[remote-name='work_date']")
                col = ds.find("./column[@name='[work_date]']")
                if native is None:
                    rec.remove(rec.find("local-type"))
                    del col.attrib["datatype"]
                else:
                    rec.find("local-type").text = native
                    col.set("datatype", native)
                ir = b.import_tableau(ET.tostring(ds, encoding="unicode"))
                field = b.column(b.table(ir, "Repair cost"), "work_date")
                self.assertEqual(field["datatype"], expected)
                self.assertEqual(field["description"], b.column(b.table(self.ir, "Repair cost"), "work_date")["description"])
                conflicts = [u for u in ir["inventory"]["unresolved"] if "date hint" in u["why"]]
                self.assertEqual(len(conflicts), int(expected != "date"))
                again = b.import_tableau(b.to_tds(ir))
                self.assertEqual(b.column(b.table(again, "Repair cost"), "work_date")["datatype"], expected)
                self.assertFalse(any("date hint" in u["why"] for u in again["inventory"]["unresolved"]))

    def test_tableau_column_type_fallback_and_disagreement(self):
        for local, declared, expected, conflict in (
                (None, "integer", "int64", False), ("unknown", "real", "double", False),
                ("", "boolean", "boolean", False), ("integer", "real", "double", True),
                ("integer", "unknown", "int64", False), ("integer", None, "int64", False),
                (None, None, "string", False)):
            with self.subTest(local=local, declared=declared):
                ds = ET.fromstring(b.to_tds(self.ir))
                rec = ds.find(".//metadata-record[remote-name='cost_cents']")
                col = ds.find("./column[@name='[cost_cents]']")
                if local is None:
                    rec.remove(rec.find("local-type"))
                else:
                    rec.find("local-type").text = local
                if declared is None:
                    del col.attrib["datatype"]
                else:
                    col.set("datatype", declared)
                ir = b.import_tableau(ET.tostring(ds, encoding="unicode"))
                field = b.column(b.table(ir, "Repair cost"), "cost_cents")
                self.assertEqual(field["datatype"], expected)
                issues = [u for u in ir["inventory"]["unresolved"] if "column datatype" in u["why"]]
                self.assertEqual(len(issues), int(conflict))
                if conflict:
                    self.assertEqual(issues[0]["item"], "column Repair cost.cost_cents")
                    self.assertIn("integer", issues[0]["why"])
                    self.assertIn("real", issues[0]["why"])
                    self.assertIn("kept column datatype", issues[0]["why"])

    def test_tableau_column_only_edit_survives_stale_metadata_and_date_hint(self):
        for declared, expected in (("datetime", "datetime"), ("integer", "int64"), ("string", "string")):
            with self.subTest(declared=declared):
                ds = ET.fromstring(b.to_tds(self.ir))
                ds.find("./column[@name='[work_date]']").set("datatype", declared)
                ir = b.import_tableau(ET.tostring(ds, encoding="unicode"))
                for count in (1, 0):
                    self.assertEqual(b.column(b.table(ir, "Repair cost"), "work_date")["datatype"], expected)
                    reasons = [u["why"] for u in ir["inventory"]["unresolved"]
                               if u["item"] == "column Repair cost.work_date"]
                    for issue in ("column datatype", "date hint"):
                        self.assertEqual(sum(issue in why for why in reasons), count)
                    ir = b.import_tableau(b.to_tds(ir))

    def test_tableau_declared_type_beats_stale_date_when_local_missing(self):
        ds = ET.fromstring(b.to_tds(self.ir))
        rec = ds.find(".//metadata-record[remote-name='work_date']")
        rec.remove(rec.find("local-type"))
        ds.find("./column[@name='[work_date]']").set("datatype", "datetime")
        ir = b.import_tableau(ET.tostring(ds, encoding="unicode"))
        for conflicts in (1, 0):
            self.assertEqual(b.column(b.table(ir, "Repair cost"), "work_date")["datatype"], "datetime")
            self.assertEqual(sum("date hint" in u["why"] for u in ir["inventory"]["unresolved"]), conflicts)
            ir = b.import_tableau(b.to_tds(ir))

    def test_second_trip_and_cross_tool(self):
        via_tds = b.import_tableau(b.to_tds(self.ir))
        via_both = b.import_bim(b.to_bim(via_tds))
        self.assertEqual(b.diff(self.c0, b.canonical(via_both)), [])

    def test_tableau_without_derpy_attribute(self):
        """If Tableau drops the user:derpy attribute on re-save (untested), what survives is the native part."""
        tds = re.sub(r' user:derpy="[^"]*"', "", b.to_tds(self.ir))
        lost = b.diff(self.c0, b.canonical(b.import_tableau(tds)))
        self.assertTrue(lost)   # descriptions come back with the caveats folded in, folders flattened, etc.
        self.assertFalse([d for d in lost if "/relationships" in d or "/datatype" in d])

    def test_measure_ids_survive(self):
        ir2 = b.import_bim(b.to_bim(self.ir))
        b.tmdl_files(ir2)   # formulas still resolve after the trip (measure ids travel in the DERPY annotation)

    def test_tableau_format_edits(self):
        b.column(self.ir["tables"][1], "cost_cents")["format"] = "decimal:1"
        original = b.to_tds(self.ir)
        old = ' default-format="n#,##0.0;-#,##0.0"'
        self.assertEqual(original.count(old), 2)
        for native, expected in ((None, None), ("p0.00%", "percent:2"),
                                 ("n#,##0.0;(#,##0.0)", {"tableau": "n#,##0.0;(#,##0.0)"}),
                                 ('c"$"#,##0.0;("$"#,##0.0)', {"tableau": 'c"$"#,##0.0;("$"#,##0.0)'})):
            with self.subTest(native=native):
                attr = ' default-format="%s"' % native.replace('"', '&quot;') if native else ""
                back = b.import_tableau(original.replace(old, attr))
                for trip in (back, b.import_tableau(b.to_tds(back))):
                    for group, name in (("columns", "cost_cents"), ("measures", "avg_cost")):
                        field = next(f for t in trip["tables"] for f in t[group] if f["name"] == name)
                        self.assertEqual(field.get("format"), expected)
                self.assertEqual(sum("default-format" in r["why"] for r in back["inventory"]["unresolved"]), 2)


class Imports(unittest.TestCase):
    def test_native_categories_and_key_survive_bim_and_tmdl_import(self):
        model = {"name": "Demo", "relationships": [], "tables": [{
            "name": "Calendar", "data_category": "Time",
            "columns": [{"name": "Day", "datatype": "date", "is_key": True},
                        {"name": "Link", "datatype": "string", "data_category": "WebUrl"}],
            "measures": [{"name": "Pic", "data_category": "ImageUrl",
                          "expression": {"dax": '"https://example.invalid/a.png"'}}],
        }]}
        for kind in ("BIM", "TMDL"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as folder:
                if kind == "BIM":
                    imported = b.import_bim(b.to_bim(model))
                else:
                    b.write_tmdl(model, folder)
                    imported = b.import_tmdl(folder)
                self.assertEqual(imported["inventory"]["unresolved"], [])
                table = b.to_bim(imported)["model"]["tables"][0]
                columns = {c["name"]: c for c in table["columns"]}
                self.assertEqual(table.get("dataCategory"), "Time")
                self.assertIs(columns["Day"].get("isKey"), True)
                self.assertFalse(columns["Link"].get("isKey"))
                self.assertEqual(columns["Link"].get("dataCategory"), "WebUrl")
                self.assertEqual(table["measures"][0].get("dataCategory"), "ImageUrl")

    def test_power_bi_inventory(self):
        ir = b.import_bim(Path(os.path.join(FIX, "foreign_orchard.bim")).read_text(encoding="utf-8"), "foreign_orchard.bim")
        inv = ir["inventory"]
        self.assertEqual(sorted(o["why"].split(":")[1].strip() for o in inv["opaque"]),
                         ["filter-context change (CALCULATE)", "time intelligence"])
        self.assertEqual(len(inv["unresolved"]), 2)   # Margin % reads a missing column; r4 names a missing table
        rec = [r for r in inv["recognized"] if r.startswith("measure")]
        self.assertEqual(len(rec), 3)
        self.assertIn("ratio([Total Sales], [Orders])", " ".join(rec))
        sales = b.table(ir, "Sales")
        custom = r"\$#,0.00;(\$#,0.00);\$#,0.00"
        self.assertEqual(b.column(sales, "Amount")["format"], {"pbi": custom})
        exported = next(t for t in b.to_bim(ir)["model"]["tables"] if t["name"] == "Sales")
        for key, name in (("columns", "Line Amount"), ("measures", "Total Sales")):
            field = next(x for x in exported[key] if x["name"] == name)
            self.assertEqual(field["formatString"], custom)
        self.assertEqual(b.column(sales, "Amount")["folder"], "Money/Raw")
        self.assertFalse([r for r in ir["relationships"] if r["from_column"] == "ShipDate"][0]["active"])
        self.assertIn("CALCULATE(", [m for m in sales["measures"] if m["name"] == "Big Sales"][0]["expression"]["dax"])   # verbatim

    def test_tableau_inventory(self):
        ir = b.import_tableau(os.path.join(FIX, "foreign_orchard.tds"))
        inv = ir["inventory"]
        self.assertEqual(sorted(o["why"] for o in inv["opaque"]),
                         ["opaque: level of detail expression", "opaque: table calculation (depends on the view's layout)"])
        self.assertEqual([u["item"] for u in inv["unresolved"]], ["measure [Discounted]"])
        lines = b.table(ir, "order_lines")
        pr = [m for m in lines["measures"] if m["name"] == "Profit ratio"][0]
        self.assertEqual(pr["formula"], "ratio(sum(order_lines.Profit), sum(order_lines.Amount))")
        self.assertEqual(b.column(lines, "Region")["value_labels"], {"N": "North", "S": "South"})
        self.assertEqual(b.table(ir, "growers")["hierarchies"][0]["levels"], ["Valley", "Grower"])
        self.assertNotIn("not-a-real-secret", ir["origin"]["tableau_connection"])   # credentials never carried
        self.assertNotIn("someone", ir["origin"]["tableau_connection"])

    def test_blocked_items_are_left_out(self):
        tb = b.import_tableau(os.path.join(FIX, "foreign_orchard.tds"))
        files = b.tmdl_files(tb)
        allt = "\n".join(files.values())
        self.assertNotIn("Customer lifetime sales", allt)   # an LOD can't become DAX: blocked, not faked
        self.assertNotIn("BLANK()", allt)
        rec = b.receipt(tb, "powerbi")
        self.assertEqual(rec["counts"]["blocked"], 3)


class Audience(unittest.TestCase):
    def test_restricted_field_left_out(self):
        ir = mf.three_state()
        b.column(b.table(ir, "Repair cost"), "work_date")["derpy"] = {"sensitivity": "restricted"}
        self.assertNotIn("Work date", "\n".join(b.tmdl_files(ir).values()))
        self.assertNotIn("Work date", b.to_tds(ir))
        self.assertNotIn("work_date", json.dumps(b.to_bim(ir)))
        rec = b.receipt(ir, "powerbi")
        self.assertIn(("Repair cost.work_date", "blocked"), [(i["item"], i["status"]) for i in rec["items"]])
        ir["audience"] = "restricted"
        self.assertIn("Work date", b.to_tds(ir))


class StudioExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = studio_model()
        cls.ir = b.ir_from_studio(cls.model)

    def test_paid_matches_store_rows(self):
        got = b.evaluate(self.ir, "paid", "Payer.payer")
        want = {}
        for r in self.model["facts"]["claim_event"]["CUT-FINAL"]:
            want[r["payer"]] = want.get(r["payer"], 0) + (r.get("paid") or 0)
        for p, v in want.items():
            self.assertAlmostEqual(got[p]["value"], v / 100.0, places=2)
            self.assertEqual(got[p]["state"], "partial")   # four chains are held at CUT-FINAL

    def test_context_travels(self):
        tmdl = "\n".join(b.tmdl_files(self.ir).values())
        self.assertIn("displayFolder: Cost\\Paid", tmdl)
        self.assertIn("displayFolder: Utilization\\Claims\\Lineage", tmdl)   # nested three deep
        self.assertIn("/// Caveat:", tmdl)
        self.assertIn("measure 'Paid amount (settled) state'", tmdl)
        self.assertEqual(dax_refs_resolve(b.tmdl_files(self.ir)), [])

    def test_tableau_split_into_trees(self):
        parts = b.tableau_split(self.ir)
        self.assertEqual(sorted(p["name"].split(" - ")[-1] for p in parts), ["Claim", "Held chain", "Member month"])
        self.assertTrue(all(b.is_tree(p) for p in parts))
        rec = b.receipt(self.ir, "tableau")
        blocked = {i["item"] for i in rec["items"] if i["status"] == "blocked"}
        self.assertIn("Claim.[PMPM (paid per member per month)]", blocked)
        self.assertIn("Claim.paid_month -> Calendar.month", blocked)

    def test_packages(self):
        tmp = tempfile.mkdtemp()
        try:
            paths = b.write_tdsx(self.ir, os.path.join(tmp, "studio.tdsx"))
            self.assertEqual(len(paths), 3)
            with zipfile.ZipFile(paths[0]) as z:
                names = z.namelist()
            self.assertTrue(any(n.endswith(".tds") for n in names) and any(n.startswith("Data/derpy/") for n in names))
            out = b.write_pbip(self.ir, os.path.join(tmp, "pbi"), report={"pages": [{"name": "P", "visuals": [
                {"type": "column", "title": "Paid by payer", "category": ["Payer.payer"], "values": ["paid", "paid state"]}]}]})
            self.assertTrue(os.path.exists(out["pbip"]))
            self.assertFalse(os.path.exists(os.path.join(tmp, "pbi", "data")))   # rows travel inside the model
            folder = b.write_pbip(dict(self.ir, pbi_data_folder=os.path.join(tmp, "pbi2", "data")), os.path.join(tmp, "pbi2"))
            self.assertTrue(os.path.exists(os.path.join(tmp, "pbi2", "data", "claim.csv")))
            expr = Path(os.path.join(folder["semantic_model"], "definition", "expressions.tmdl")).read_text(encoding="utf-8")
            self.assertIn(os.path.join(tmp, "pbi2", "data").replace("\\", "/"), expr)   # the path is explicit (Codex 989)
        finally:
            shutil.rmtree(tmp)


class NativeFindings(unittest.TestCase):
    """Each finding from the native Desktop runs (Habitat 434, 441, 442) as a witness that fails on the old export."""

    @classmethod
    def setUpClass(cls):
        cls.ir = b.ir_from_studio(studio_model())
        cls.fx = mf.three_state()

    def test_table_visual_projections_carry_no_active_flag(self):
        files = b.pbir_files(self.ir, "R", "S", {"pages": [{"name": "P", "visuals": [
            {"type": "table", "title": "T", "category": ["Payer.payer"], "values": ["paid", "paid state", "pmpm"]}]}]})
        vis = [v for k, v in files.items() if k.endswith("visual.json")][0]
        self.assertNotIn('"active"', json.dumps(vis))   # BEAST-Claude 434 #2: with it, only the first column drew

    def test_ratio_divides_as_double(self):
        tmdl = "\n".join(b.tmdl_files(self.ir).values())
        self.assertIn("DIVIDE(CONVERT([Paid amount (settled)] + 0, DOUBLE), CONVERT([Member months (any day)], DOUBLE))", tmdl)
        self.assertIn("dataType: decimal", tmdl)   # money itself stays exact (Codex 989)
        self.assertEqual(b.dax_to_formula(self.ir, "DIVIDE(CONVERT([Paid amount (settled)], DOUBLE), CONVERT([Member months (any day)], DOUBLE))")[0],
                         "ratio([paid], [mm_any])")
        w = b.witness(self.ir, [("pmpm", "Payer.payer"), ("paid", "Payer.payer")])
        self.assertIn("double", w["checks"][0]["precision"]["powerbi"])
        self.assertIn("fixed decimal", w["checks"][1]["precision"]["powerbi"])

    def test_year_state_rolls_holds_up_through_calendar(self):
        got = b.evaluate(self.ir, "claim_events", "Calendar.year")
        self.assertEqual({g: v["state"] for g, v in got.items()}, {2024: "partial", 2025: "partial"})   # BEAST-Claude 434 #4

    def test_unplaced_grain_reads_unknown(self):
        self.assertEqual(b.unplaced_dims(self.ir, _m(self.ir, "paid")), ["Age band", "Member", "Plan", "Provider"])
        got = b.evaluate(self.ir, "paid", "Provider.provider")
        self.assertEqual({v["state"] for v in got.values()}, {"unknown"})   # NW-4: never "confirmed"
        tmdl = "\n".join(b.tmdl_files(self.ir).values())
        self.assertIn("VAR u = ISFILTERED('Age band') || ISFILTERED('Member') || ISFILTERED('Plan') || ISFILTERED('Provider')", tmdl)
        self.assertIn('h > 0 && u, "unknown"', tmdl)
        self.assertEqual(b.unplaced_dims(self.fx, _m(self.fx, "approved_cost")), [])   # the fixture's holds cover its only dimension

    def test_fact_column_grain_reads_unknown_and_derived_measures_get_states(self):
        got = b.evaluate(self.ir, "paid", "Claim.bill_kind")   # a fact column: holds aren't placed there either
        self.assertEqual({v["state"] for v in got.values()}, {"unknown"})
        tmdl = "\n".join(b.tmdl_files(self.ir).values())
        self.assertIn("ISFILTERED('Claim')", tmdl)
        self.assertIn("measure 'Claims per 1,000 member-years state'", tmdl)   # reads Claims (settled), which has holds
        self.assertIn("table 'DERPY Holds'\n\tisHidden", tmdl)
        files = b.pbir_files(self.ir, "R", "S", {"pages": [{"name": "P", "visuals": [
            {"type": "line", "title": "L", "category": ["Calendar.month"], "values": ["mm_any"]}]}]})
        vis = [v for k, v in files.items() if k.endswith("visual.json")][0]
        self.assertEqual(vis["visual"]["query"]["sortDefinition"]["sort"][0]["direction"], "Ascending")

    def test_pmpm_by_specialty_is_refused_or_explicit(self):
        """Studio refuses PMPM by Specialty (a chasm trap) and offers 'PMPM contribution (all-member denominator)'. The
        export agrees: PMPM is BLANK and 'refused' when a table that reaches one fact only filters it (a star would
        otherwise divide paid by specialty by ALL member months, silently), and the explicit measure is there."""
        tmdl = "\n".join(b.tmdl_files(self.ir).values())
        self.assertIn("measure 'PMPM (paid per member per month)' = IF(ISFILTERED('Claim') || ISFILTERED('Member month') || ISFILTERED('Provider'), BLANK(), DIVIDE(", tmdl)
        self.assertIn('r, "refused: its numerator and denominator are on different facts', tmdl)
        self.assertIn("CALCULATE([Member months (any day)], REMOVEFILTERS('Claim'[Claim chain], ", tmdl)
        self.assertIn("), REMOVEFILTERS('Provider'))", tmdl)
        self.assertEqual({v["state"] for v in b.evaluate(self.ir, "pmpm", "Provider.specialty").values()}, {"refused"})
        self.assertEqual({v["state"] for v in b.evaluate(self.ir, "per_1000", "Claim.bill_kind").values()}, {"refused"})
        overall = b.evaluate(self.ir, "pmpm")["(all)"]["value"]
        parts = b.evaluate(self.ir, "pmpm_allmm", "Provider.specialty")
        self.assertGreater(len(parts), 3)
        self.assertAlmostEqual(sum(v["value"] or 0 for v in parts.values()), overall, places=6)   # contributions add up
        by_payer = b.evaluate(self.ir, "pmpm_allmm", "Payer.payer")   # known-bad: a denominator left whole by payer too
        self.assertEqual({k: v["value"] for k, v in by_payer.items()}, {k: v["value"] for k, v in b.evaluate(self.ir, "pmpm", "Payer.payer").items()})
        self.assertEqual({v["state"] for v in b.evaluate(self.ir, "pmpm_allmm", "Member.sex").values()} - {"unknown", "partial", "confirmed"}, set())
        cap = _m(self.ir, "pmpm_allmm")
        self.assertEqual(cap["caption"], "PMPM contribution (all-member denominator)")
        self.assertIn("not a rate for that group's own members", cap["description"])
        guarded = b.measure_dax(self.ir, _m(self.ir, "pmpm"))
        self.assertEqual(b.dax_to_formula(self.ir, guarded), ("ratio([paid], [mm_any])", "recognized"))   # round trip stays lossless
        rec = {i["item"]: i for i in b.receipt(self.ir, "powerbi")["items"]}
        self.assertIn("refused", rec["Claim.[PMPM (paid per member per month)] chasm guard"]["why"])
        self.assertIn("REMOVEFILTERS", rec["Claim.[PMPM contribution (all-member denominator)] denominator"]["why"])
        tab = {i["item"]: i for i in b.receipt(self.ir, "tableau")["items"]}
        self.assertEqual(tab["Claim.[PMPM contribution (all-member denominator)]"]["status"], "blocked")   # Tableau: one data source per fact
        self.assertNotIn("blending, not attempted", tab["Claim.[PMPM (paid per member per month)]"]["why"])

    def test_rows_travel_inside_the_model(self):
        files = b.tmdl_files(self.ir)
        self.assertNotIn("expressions.tmdl", files)
        text = files["tables/Claim.tmdl"]
        import base64, zlib
        rows = json.loads(zlib.decompress(base64.b64decode(re.search(r'Binary.FromText\("([^"]+)"', text).group(1)), -15))
        claim = b.table(self.ir, "Claim")
        cols = [c for c in b.visible_columns(self.ir, claim) if not c.get("calc")]
        self.assertEqual(len(rows), len(claim["rows"]))
        self.assertEqual(rows[0], [None if claim["rows"][0].get(c["name"]) is None else str(claim["rows"][0][c["name"]]) for c in cols])

    def test_tableau_shape_matches_desktop(self):
        import tableau_shape_check as sc
        for ir in (self.fx, self.ir, b.import_bim(Path(os.path.join(FIX, "foreign_orchard.bim")).read_text(encoding="utf-8"))):
            for flavor in ("modern", "flagged"):
                for part in b.tableau_split(ir):
                    self.assertEqual(sc.check_root(ET.fromstring(b.to_tds(part, flavor=flavor).encode())), [], (ir["name"], part["name"], flavor))
                sheets = b.tableau_sheets(ir, [("approved_cost", "Region.region"), ("paid", "Payer.payer")])
                self.assertEqual(sc.check_root(ET.fromstring(b.to_twb(ir, sheets=sheets, flavor=flavor).encode())), [], (ir["name"], flavor))

    def test_tableau_shape_check_catches_each_refusal(self):
        import tableau_shape_check as sc
        good = b.to_twb(self.fx)
        bads = {"R1": good.replace('version="18.1"', 'version="26.3"', 1),                      # Habitat 441: 'number' / Sort-G errors
                "R2": re.sub(r"<ObjectModelEncapsulateLegacy />", "", good),                   # 'no declaration found for object-graph'
                "R3": good.replace("</workbook>", "<explain-data /></workbook>"),
                "R4": good.replace("region (region.csv)", "region (Region)"),                   # Habitat 442 layer 3
                "R5": re.sub(r"(<object-id>\[)region\.csv_", r"\1repair_cost.csv_", good, count=1),
                "R6": re.sub(r"<columns [^>]*>.*?</columns>", "", good, count=1, flags=re.S),
                "R2 ": good.replace("<layout ", "<table-description><formatted-text><run>x</run></formatted-text></table-description><layout ", 1)}
        sheet = b.to_twb(self.fx, sheets=b.tableau_sheets(self.fx, [("approved_cost", "Region.region")]))
        self.assertEqual(sc.check_root(ET.fromstring(sheet.encode())), [])
        root = ET.fromstring(sheet.encode())
        dep = next(root.iter("datasource-dependencies"))
        dep.remove(next(c for c in dep.findall("column") if c.get("name") == "[cost_cents]"))
        bads["R7"] = ET.tostring(root, encoding="unicode")
        claim = next(p for p in b.tableau_split(self.ir) if any(t["name"] == "Claim" for t in p["tables"]))
        root = ET.fromstring(b.to_tds(claim).encode())
        coll = next(r for r in root.find("connection") if r.get("type") == "collection")
        rest = list(coll)[1:]
        for r in rest:
            coll.remove(r)
        for r in reversed(rest):                          # BEAST-Claude 447: model order, not object order
            coll.append(r)
        bads["R8"] = ET.tostring(root, encoding="unicode")
        for rule, text in bads.items():
            errs = sc.check_root(ET.fromstring(text.encode()))
            rule = rule.strip()
            self.assertTrue(any(e.split(": ", 1)[-1].startswith(rule) or e.startswith(rule) for e in errs), (rule, errs))

    def test_tableau_relations_pair_with_objects_by_position(self):
        # BEAST-Claude 447: Desktop pairs the non-root relations with the objects by position. On five tables, model
        # order shifted Calendar, Member and Payer fields around a cycle and four of five sheets failed.
        for part in b.tableau_split(self.ir):
            root = ET.fromstring(b.to_tds(part).encode())
            coll = [r.get("name") for r in next(r for r in root.find("connection") if r.get("type") == "collection")]
            objs = [o.find("properties/relation").get("name") for o in root.iter("object")]
            self.assertEqual(coll[1:], [n for n in objs if n != coll[0]], part["name"])
            self.assertGreater(len(coll), 2)

    def test_tableau_names_follow_desktop(self):
        names = b.tableau_names(self.fx)
        self.assertEqual(names[("Repair cost", "region")], "region")              # the first relation keeps the header
        self.assertEqual(names[("Region", "region")], "region (region.csv)")      # a later duplicate gets '(relation)'

    def test_workbook_has_a_value_sheet_and_packs_data(self):
        tmp = tempfile.mkdtemp()
        try:
            sheets = b.tableau_sheets(self.fx, [("approved_cost", "Region.region")])
            p = b.write_twbx(self.fx, os.path.join(tmp, "f.twbx"), sheets=sheets)
            with zipfile.ZipFile(p) as z:
                names = sorted(z.namelist())
                twb = z.read("f.twb").decode()
            self.assertEqual(names, ["Data/derpy/region.csv", "Data/derpy/repair_cost.csv", "f.twb"])
            self.assertIn("<text column=", twb)
            self.assertIn("[none:region (region.csv):nk]", twb)
            again = b.write_twbx(self.fx, os.path.join(tmp, "g.twbx"), sheets=sheets)
            with zipfile.ZipFile(p) as z1, zipfile.ZipFile(again) as z2:
                self.assertEqual([i.date_time for i in z1.infolist()], [i.date_time for i in z2.infolist()])   # declared dates (BEAST-Claude 434)
            self.assertEqual(len(b.tableau_sheets(self.ir, [("paid", "Payer.payer"), ("mm_any", "Payer.payer"), ("pmpm", "Payer.payer")])), 2)   # PMPM is blocked
        finally:
            shutil.rmtree(tmp)

    def test_old_tableau_export_is_still_importable(self):
        flagged = b.to_tds(self.fx, flavor="flagged")
        back = b.import_tableau(flagged)
        self.assertEqual(sorted(t["name"] for t in back["tables"]), ["Region", "Repair cost"])
        self.assertEqual(len(back["relationships"]), 1)


class LaunchReview(unittest.TestCase):
    """The senior BI practitioner's launch-eve review (2026-12-04): each finding fails on the export before the fix."""

    @classmethod
    def setUpClass(cls):
        cls.ir = b.ir_from_studio(studio_model())
        cls.tmdl = "\n".join(b.tmdl_files(cls.ir).values())

    @staticmethod
    def expanded_clears(ir, dax):
        """Tables whose filters a REMOVEFILTERS(<table>) in this DAX clears through the expanded table: the table
        itself plus everything it reaches along active many-to-one relationships."""
        out = set()
        for tn in re.findall(r"REMOVEFILTERS\('((?:[^']|'')+)'\)", dax):
            out |= b._reach(ir, {tn.replace("''", "'")})
        return out

    def test_contribution_denominator_keeps_payer_and_period(self):
        """Finding 1: REMOVEFILTERS('Claim') cleared the expanded Claim table, Payer and Calendar with it, so
        Heronwood's contribution read $306,190 / 2,646 member months instead of / 827."""
        dax = b.measure_dax(self.ir, _m(self.ir, "pmpm_allmm"))
        self.assertNotIn("REMOVEFILTERS('Claim')", dax)
        self.assertEqual(self.expanded_clears(self.ir, dax) & {"Payer", "Calendar", "Member", "Plan", "Age band"}, set())
        old = dax.replace(dax[dax.index("REMOVEFILTERS('Claim'["):dax.index("), REMOVEFILTERS('Provider')") + 1], "REMOVEFILTERS('Claim')")
        self.assertIn("Payer", self.expanded_clears(self.ir, old))   # known-bad: the old denominator clears payer
        self.assertIn("Calendar", self.expanded_clears(self.ir, old))
        w = {c["measure"]: c["results"] for c in b.witness(self.ir, [("pmpm_allmm", "Payer.payer"), ("pmpm", "Payer.payer")])["checks"]}
        self.assertAlmostEqual(w["pmpm_allmm"]["HW"]["value"], w["pmpm"]["HW"]["value"], places=9)
        mm_hw = sum(r["mm_any_v"] or 0 for r in b.table(self.ir, "Member month")["rows"] if r["payer"] == "HW")
        mm_all = sum(r["mm_any_v"] or 0 for r in b.table(self.ir, "Member month")["rows"])
        paid_hw = sum(r["paid_v"] or 0 for r in b.table(self.ir, "Claim")["rows"] if r["payer"] == "HW")
        self.assertAlmostEqual(w["pmpm_allmm"]["HW"]["value"], paid_hw / mm_hw, places=6)
        self.assertNotAlmostEqual(w["pmpm_allmm"]["HW"]["value"], paid_hw / mm_all, places=2)   # the value the review saw

    def test_pmpm_splits_by_plan_and_age_band(self):
        """Finding 2: Plan and Age band lived on 'Member month', so the chasm guard blanked PMPM by them although
        Studio computes it. They are conformed now: claims relate by the plan and age band on the service date."""
        g = b.chasm_tables(self.ir, _m(self.ir, "pmpm"))
        self.assertNotIn("Plan", g)
        self.assertNotIn("Age band", g)
        self.assertIn("Member month", g)   # dual status still lives on member months only: refused, as in Studio
        rows_mm, rows_c = b.table(self.ir, "Member month")["rows"], b.table(self.ir, "Claim")["rows"]
        for by, kmm, kc in (("Plan.plan", "plan", "plan_on_svc"), ("Age band.age_band", "age_band", "age_band_on_svc")):
            got = b.evaluate(self.ir, "pmpm", by)
            self.assertNotIn("refused", {v["state"] for v in got.values()})
            for g_, v in got.items():
                mm = sum(r["mm_any_v"] or 0 for r in rows_mm if r[kmm] == g_)
                paid = sum(r["paid_v"] or 0 for r in rows_c if r[kc] == g_)
                self.assertEqual(v["value"], paid / mm if mm else None, (by, g_))
        self.assertNotIn("ISFILTERED('Plan')", b.measure_dax(self.ir, _m(self.ir, "pmpm")))
        self.assertIn("Member month.plan -> Plan.plan", [i["item"] for i in b.receipt(self.ir, "powerbi")["items"]])
        # known-bad: the old shape (plan as a column of Member month) is guarded, so PMPM by Plan is BLANK
        old = json.loads(json.dumps(self.ir))
        old["relationships"] = [r for r in old["relationships"] if r["to_table"] not in ("Plan", "Age band")]
        old["tables"] = [t for t in old["tables"] if t["name"] not in ("Plan", "Age band")]
        b.column(b.table(old, "Member month"), "plan")["hidden"] = False
        self.assertEqual({v["state"] for v in b.evaluate(old, "pmpm", "Member month.plan").values()}, {"refused"})

    def test_enrolled_with_no_claims_is_a_real_zero(self):
        """Finding 7: a member month with no claim is PMPM 0, not 'no eligible result'; no denominator stays blank."""
        got = b.evaluate(self.ir, "pmpm", "Member.member_key")
        with_mm = {r["member_key"] for r in b.table(self.ir, "Member month")["rows"] if r["mm_any_v"]}
        with_claims = {r["member_key"] for r in b.table(self.ir, "Claim")["rows"]}
        zero = sorted(with_mm - with_claims)
        self.assertTrue(zero)
        self.assertEqual({got[k]["value"] for k in zero}, {0})
        no_mm = [k for k, v in got.items() if k not in with_mm]
        self.assertTrue(all(got[k]["value"] is None for k in no_mm))
        self.assertIn("CONVERT([Paid amount (settled)] + 0, DOUBLE)", self.tmdl)   # DAX: BLANK + 0 = 0; DIVIDE(0, BLANK) = BLANK
        self.assertIn("([Claims (settled)] + 0) * 12000", self.tmdl)
        self.assertEqual(b.dax_to_formula(self.ir, b.measure_dax(self.ir, _m(self.ir, "pmpm"))), ("ratio([paid], [mm_any])", "recognized"))

    def test_calendar_is_a_marked_date_table(self):
        """Finding 8: Month was a string and nothing was marked, so YTD, SPLY and rolling 12 couldn't work."""
        cal = self.tmdl[self.tmdl.index("table Calendar"):]
        cal = cal[:cal.index("\n\tpartition")]
        self.assertIn("\tdataCategory: Time", cal)
        blk = cal[cal.index("column 'Month start'"):]
        blk = blk[:blk.index("sourceColumn")]
        self.assertIn("dataType: dateTime", blk)
        self.assertIn("isKey", blk)
        bim = next(t for t in b.to_bim(self.ir)["model"]["tables"] if t["name"] == "Calendar")
        self.assertEqual(bim.get("dataCategory"), "Time")
        self.assertTrue(next(c for c in bim["columns"] if c["name"] == "Month start").get("isKey"))
        rows = b.table(self.ir, "Calendar")["rows"]
        self.assertTrue(all(r["date"] == r["month"] + "-01" for r in rows))
        self.assertEqual(len({r["date"] for r in rows}), len(rows))   # a key: one row per date
        self.assertIn("date", [c.get("datatype") for c in b.table(b.tableau_split(self.ir)[0], "Calendar")["columns"]])   # Tableau too
        # known-bad: the export before the fix has no date-typed column in Calendar
        self.assertNotIn("date", [c["datatype"] for c in b.table(self.ir, "Calendar")["columns"] if c["name"] != "date"])

    def test_tableau_receipt_names_the_t1c_module(self):
        """Finding 10: no ratio across facts is in the plain Tableau export; the receipt says it needs T1c."""
        tab = {i["item"]: i for i in b.receipt(self.ir, "tableau")["items"]}
        for cap in ("PMPM (paid per member per month)", "PMPM contribution (all-member denominator)"):
            self.assertEqual(tab["Claim.[%s]" % cap]["status"], "blocked")
            self.assertIn("T1c module (modules/bi-blend", tab["Claim.[%s]" % cap]["why"])
        for part in b.tableau_split(self.ir):
            self.assertNotIn("pmpm", [m["name"] for t in part["tables"] for m in t.get("measures", [])])

    def test_witness_says_which_export_was_opened(self):
        """Finding 11: 'Not yet compared against a real tool' was stale; it names the export opened and what came after."""
        note = b.witness(self.ir, [("paid", "Payer.payer")])["note"]
        self.assertNotIn("Not yet compared", note)
        self.assertIn(b.OPENED_EXPORT, note)
        self.assertIn("checked by hand", note); self.assertNotIn("Habitat", note); self.assertNotIn("Claude", note)   # no internal names on screen
        self.assertIn("kernel tests only", note)


def _m(ir, name):
    return b._find_measure(ir, name)[1]


class TableauModel:
    """What Tableau's documented multi-fact semantics compute from an exported workbook, read from the .twb XML and
    the exported CSV files alone (never the IR): each aggregate runs on its own base table, broken down only by view
    fields on tables that base table reaches; a field it doesn't reach repeats its total ("Measure values are repeated
    for unrelated dimension values") and a filter on such a field doesn't reach it ("A filter doesn't impact the
    values of fields it isn't related to"), Tableau's multi-fact docs. EXCLUDE drops fields from the view's grain.
    Enough of the calculation language to run what mf_calc() writes: SUM, COUNT, MIN, ABS, + - * /, comparisons,
    AND, IF ... THEN ... [ELSE ...] END, and {EXCLUDE [f], ... : expr}. This is our reading of the docs, not Tableau."""

    def __init__(self, twb, csvs, ds_index=0):
        import csv as _csv
        root = ET.fromstring(twb.encode()) if isinstance(twb, str) else twb
        ds = (root.find("datasources").findall("datasource") if root.tag == "workbook" else [root])[ds_index]
        self.ds = ds
        conn = ds.find("connection")
        self.field = {m.get("key"): tuple(x.strip("[]") for x in m.get("value").split("].[")) for m in conn.find("cols")}
        obj_rel = {o.get("id"): o.find("properties/relation").get("name") for o in ds.iter("object")}
        self.rels = []
        for r in ds.iter("relationship"):
            l, rr = [e.get("op") for e in r.find("expression").findall("expression")]
            self.rels.append((obj_rel[r.find("first-end-point").get("object-id")], self.field[l][1],
                              obj_rel[r.find("second-end-point").get("object-id")], self.field[rr][1]))
        self.rows = {}
        for rel in set(obj_rel.values()):
            self.rows[rel] = list(_csv.DictReader(io.StringIO(csvs["Data/derpy/" + rel])))
        seconds = {r[2] for r in self.rels}
        self.bases = sorted({r[0] for r in self.rels} - seconds)
        self.calcs = {c.get("name"): c.find("calculation").get("formula") for c in ds.findall("column") if c.find("calculation") is not None}
        self.by_caption = {c.get("caption"): c.get("name") for c in ds.findall("column")}
        self._path = {}

    def reach(self, base):
        memo = self.__dict__.setdefault("_reach", {})
        if base not in memo:
            memo[base] = self._reach_of(base)
        return memo[base]

    def _reach_of(self, base):
        out, todo = {base}, [base]
        while todo:
            n = todo.pop()
            for a, _ac, z, _zc in self.rels:
                if a == n and z not in out and z not in self.bases:
                    out.add(z)
                    todo.append(z)
        return out

    def value(self, base, row, field):
        """The value of a view field for one base-table row, following relationships; None when unrelated."""
        memo = self.__dict__.setdefault("_vals", {})
        key = (base, id(row), field)
        if key not in memo:
            memo[key] = self._value(base, row, field)
        return memo[key]

    def _value(self, base, row, field):
        rel, col = self.field[field]
        if rel == base:
            return row[col]
        for a, ac, z, zc in self.rels:
            if z == rel and a in self.reach(base):
                parent = row if a == base else self._row_in(base, row, a)
                key = None if parent is None else parent[ac]
                idx = self._path.setdefault((z, zc), {})
                if not idx:
                    for x in self.rows[z]:
                        idx.setdefault(x[zc], x)
                hit = idx.get(key)
                return None if hit is None else hit[col]
        raise KeyError(field)

    def _row_in(self, base, row, rel):
        for a, ac, z, zc in self.rels:
            if z == rel and a in self.reach(base):
                parent = row if a == base else self._row_in(base, row, a)
                idx = self._path.setdefault((z, zc), {})
                if not idx:
                    for x in self.rows[z]:
                        idx.setdefault(x[zc], x)
                return None if parent is None else idx.get(parent[ac])
        return None

    def agg(self, fn, field, cell, filters):
        base = self.field[field][0]
        reach = self.reach(base)
        vals = []
        for r in self.rows[base]:
            ok = True
            for f, v in list(cell.items()) + [(f, None) for f in filters]:
                if self.field[f][0] not in reach:
                    continue          # unrelated: the total repeats, and its filter doesn't reach this base table
                got = self.value(base, r, f)
                if (v is not None and got != v) or (v is None and got not in filters[f]):
                    ok = False
                    break
            if ok:
                vals.append(r[self.field[field][1]])
        if fn == "COUNT":
            return len([v for v in vals if v != ""]) or None
        nums = [float(v) for v in vals if v != ""]
        return sum(nums) if nums else None

    # --- the calculation language
    _TOK = re.compile(r"\s*(\{|\}|\[[^\]]+\]|\d+\.\d+|\d+|<=|>=|<>|[-+*/()<>=,:]|[A-Z_]+)")

    def run(self, formula, cell, filters=None):
        toks = self._TOK.findall(formula)
        assert "".join(toks) == re.sub(r"\s+(?![^\[]*\])", "", formula), formula
        self._t, self._i = toks, 0
        out = self._if_or_expr(dict(cell), filters or {})
        assert self._i == len(toks), (formula, toks[self._i:])
        return out

    def _peek(self):
        return self._t[self._i] if self._i < len(self._t) else None

    def _eat(self, want=None):
        tok = self._t[self._i]
        assert want is None or tok == want, (want, tok, self._t)
        self._i += 1
        return tok

    def _if_or_expr(self, cell, flt):
        if self._peek() != "IF":
            return self._or(cell, flt)
        self._eat("IF")
        cond = self._or(cell, flt)
        self._eat("THEN")
        a = self._or(cell, flt)
        b2 = None
        if self._peek() == "ELSE":
            self._eat()
            b2 = self._or(cell, flt)
        self._eat("END")
        return a if cond else b2          # a NULL condition isn't true

    def _or(self, cell, flt):
        v = self._and(cell, flt)
        while self._peek() == "OR":
            self._eat()
            w = self._and(cell, flt)
            v = bool(v) or bool(w)
        return v

    def _and(self, cell, flt):
        v = self._cmp(cell, flt)
        while self._peek() == "AND":
            self._eat()
            w = self._cmp(cell, flt)
            v = None if v is None or w is None else (v and w)
        return v

    def _cmp(self, cell, flt):
        v = self._add(cell, flt)
        if self._peek() in ("<", "<=", ">", ">=", "=", "<>"):
            op = self._eat()
            w = self._add(cell, flt)
            if v is None or w is None:
                return None
            return {"<": v < w, "<=": v <= w, ">": v > w, ">=": v >= w, "=": v == w, "<>": v != w}[op]
        return v

    def _add(self, cell, flt):
        v = self._mul(cell, flt)
        while self._peek() in ("+", "-"):
            op = self._eat()
            w = self._mul(cell, flt)
            v = None if v is None or w is None else (v + w if op == "+" else v - w)
        return v

    def _mul(self, cell, flt):
        v = self._atom(cell, flt)
        while self._peek() in ("*", "/"):
            op = self._eat()
            w = self._atom(cell, flt)
            v = None if v is None or w is None else (v * w if op == "*" else (v / w if w else None))
        return v

    def _atom(self, cell, flt):
        tok = self._eat()
        if tok == "(":
            v = self._if_or_expr(cell, flt)
            self._eat(")")
            return v
        if tok == "{":
            kind = self._eat()
            fields = []
            while self._peek() != ":":
                f = self._eat()
                if f != ",":
                    fields.append(f)
            self._eat(":")
            if kind == "EXCLUDE":
                inner = {k: v for k, v in cell.items() if k not in fields}
            elif kind == "FIXED":                     # FIXED ignores the view and dimension filters
                inner, flt = {k: v for k, v in cell.items() if k in fields}, {}
            else:
                raise AssertionError(kind)
            v = self._if_or_expr(inner, flt)
            self._eat("}")
            return v
        if re.match(r"\d", tok):
            return float(tok)
        if tok in ("SUM", "COUNT", "MIN", "ABS", "ZN"):
            self._eat("(")
            if tok in ("SUM", "COUNT") and self._peek().startswith("[") and self._peek() in self.field:
                v = self.agg(tok, self._eat(), cell, flt)
            else:
                v = self._if_or_expr(cell, flt)
                if tok == "ABS":
                    v = None if v is None else abs(v)
                elif tok == "ZN":
                    v = 0.0 if v is None else v
                elif tok != "MIN":
                    raise AssertionError("aggregate of an expression: " + tok)
            self._eat(")")
            return v
        if tok.startswith("[") and tok in self.calcs:
            return self.run_nested(self.calcs[tok], cell, flt)
        raise AssertionError("unknown token " + tok)

    def run_nested(self, formula, cell, flt):
        saved = (self._t, self._i)
        try:
            self._t, self._i = self._TOK.findall(formula), 0
            return self._if_or_expr(cell, flt)
        finally:
            self._t, self._i = saved

    def by(self, formula, field, filters=None):
        rel, col = self.field[field]
        groups = sorted({r[col] for r in self.rows[rel]})
        return {g: self.run(formula, {field: g}, filters) for g in groups}


def mf_structure_problems(root, facts=("claim.csv", "member_month.csv", "held_chain.csv"),
                          shared=("payer.csv", "calendar.csv", "member.csv", "plan.csv", "age_band.csv")):
    """What split='multi-fact' must look like: one data source; every fact a base table (only ever the first end of
    a relationship); no relationship between two facts; Claim and Member month both related to every shared
    dimension; the inactive paid-month relationship left out; and no calculation refers to another (a published
    multi-fact data source can't hold nested calculations)."""
    errs = []
    dss = root.find("datasources").findall("datasource") if root.tag == "workbook" else [root]
    if len(dss) != 1:
        return ["%d data sources, not one" % len(dss)]
    ds = dss[0]
    obj = {o.get("id"): o.find("properties/relation").get("name") for o in ds.iter("object")}
    cols = {m.get("key"): m.get("value") for m in ds.find("connection").find("cols")}
    pairs = []
    for r in ds.iter("relationship"):
        a, z = obj[r.find("first-end-point").get("object-id")], obj[r.find("second-end-point").get("object-id")]
        l, rr = [cols[e.get("op")] for e in r.find("expression").findall("expression")]
        pairs.append((a, z, l, rr))
    seconds = {z for _a, z, _l, _r in pairs}
    for f in facts:
        if f in seconds:
            errs.append("%s is the second end of a relationship, so it isn't a base table" % f)
        if f not in obj.values():
            errs.append("%s missing" % f)
    for a, z, l, rr in pairs:
        if a in facts and z in facts:
            errs.append("fact to fact: %s -> %s" % (a, z))
        if "paid_month" in l:
            errs.append("inactive relationship written: %s" % l)
    for f in ("claim.csv", "member_month.csv"):
        for d in shared:
            if not any(a == f and z == d for a, z, _l, _r in pairs):
                errs.append("%s not related to %s" % (f, d))
    for c in ds.findall("column"):
        calc = c.find("calculation")
        if calc is not None and "[Calculation_" in (calc.get("formula") or ""):
            errs.append("nested calculation in %s" % c.get("caption"))
    return errs


def mf_calc_problems(formula, kind):
    """A cross-fact ratio's calculation: guarded against fields one side reaches (kind 'ratio'), or only against
    member-month-only fields (kind 'contribution'), inline, and dividing two aggregates."""
    errs = []
    if "[Calculation_" in formula:
        errs.append("refers to another calculation")
    if not re.match(r"^IF .* THEN \(.*\) / \(.*\) END$", formula):
        errs.append("not IF <guard> THEN <ratio> END")
    claim_side = "{EXCLUDE" in formula and "[specialty]" in formula and "[bill_kind]" in formula
    mm_side = "[plan]" in formula and "[age_band]" in formula
    if kind == "ratio" and not (claim_side and mm_side):
        errs.append("guard misses one side")
    if kind == "contribution" and (claim_side or not mm_side):
        errs.append("contribution must be guarded on member-month fields only")
    if "FIXED" in formula:
        errs.append("FIXED ignores the shared fields and their filters")
    return errs


class MultiFact(unittest.TestCase):
    """split='multi-fact' (opt-in): one Tableau data source over the CSV files with every fact as a base table.
    Nothing here opens Tableau. The witness runs the exported formulas over the exported CSVs under Tableau's
    documented multi-fact semantics (TableauModel) and compares with Studio's evaluate()."""

    @classmethod
    def setUpClass(cls):
        cls.ir = b.ir_from_studio(studio_model())
        cls.mf = b.with_split(cls.ir, "multi-fact")
        cls.sheets = b.tableau_sheets(cls.mf, [("pmpm", "Payer.payer"), ("per_1000", "Payer.payer"), ("paid", "Payer.payer")])
        cls.twb = b.to_twb(cls.mf, sheets=cls.sheets)
        cls.root = ET.fromstring(cls.twb.encode())
        cls.csvs = b.tableau_data_files(cls.mf)
        cls.tm = TableauModel(cls.root, cls.csvs)
        cls.f = {cap: cls.tm.calcs[name] for cap, name in cls.tm.by_caption.items() if name in cls.tm.calcs}

    def test_default_is_unchanged(self):
        self.assertEqual(b.to_twb(self.ir), b.to_twb(b.with_split(self.ir, "per-fact")))
        self.assertEqual(len(b.tableau_split(self.ir)), 3)
        self.assertNotIn("EXCLUDE", b.to_twb(self.ir))
        with self.assertRaises(ValueError):
            b.with_split(self.ir, "multifact")
        with self.assertRaises(ValueError):
            b.tableau_split(dict(self.ir, tableau_split="blend"))

    def test_structure(self):
        self.assertEqual(mf_structure_problems(self.root), [])
        self.assertEqual(self.tm.bases, ["claim.csv", "held_chain.csv", "member_month.csv"])
        self.assertEqual(sorted(self.csvs), sorted("Data/derpy/%s.csv" % n for n in
                         ("age_band", "calendar", "claim", "held_chain", "member", "member_month", "payer", "plan", "provider")))
        # known-bad: the default export (three data sources), a fact related to a fact, a nested calculation
        self.assertIn("3 data sources, not one", mf_structure_problems(ET.fromstring(b.to_twb(self.ir).encode())))
        bad = ET.fromstring(self.twb.encode())
        mm_id = bad.find(".//object[@caption='Member month']").get("id")
        claim_id = bad.find(".//object[@caption='Claim']").get("id")
        rel = next(r for r in bad.iter("relationship") if r.find("first-end-point").get("object-id") == claim_id)
        rel.find("second-end-point").set("object-id", mm_id)       # Claim related straight to Member month
        self.assertTrue(any("fact to fact" in e for e in mf_structure_problems(bad)))
        nested = re.sub(r'formula="IF [^"]*"', 'formula="[Calculation_0123456789abcdef] / 2"', self.twb, count=1)
        self.assertTrue(any("nested" in e for e in mf_structure_problems(ET.fromstring(nested.encode()))))

    def test_calcs(self):
        pmpm, per, contrib = (self.f[c] for c in ("PMPM (paid per member per month)", "Claims per 1,000 member-years",
                                                  "PMPM contribution (all-member denominator)"))
        self.assertEqual(mf_calc_problems(pmpm, "ratio"), [])
        self.assertEqual(mf_calc_problems(per, "ratio"), [])
        self.assertIn("* 12000", per)
        self.assertEqual(mf_calc_problems(contrib, "contribution"), [])
        self.assertTrue(pmpm.endswith("THEN (ZN(SUM([paid_v]))) / (SUM([mm_any_v])) END"))
        self.assertIn("ZN(SUM([counts_v])) * 12000", per)
        for conformed in ("[plan (plan.csv)]", "[age_band (age_band.csv)]"):   # reached by both facts: not guarded
            self.assertNotIn(conformed, pmpm)
        # known-bad: the unguarded ratio T1c writes, a guard on one side only, and a FIXED denominator
        self.assertIn("not IF <guard> THEN <ratio> END", mf_calc_problems("(SUM([paid_v])) / (SUM([mm_any_v]))", "ratio"))
        self.assertIn("guard misses one side", mf_calc_problems(contrib, "ratio"))
        self.assertIn("contribution must be guarded on member-month fields only", mf_calc_problems(pmpm, "contribution"))
        self.assertTrue(mf_calc_problems("IF 1 THEN (SUM([paid_v])) / (MIN({FIXED : SUM([mm_any_v])})) END", "contribution"))
        self.assertEqual([s["name"] for s in self.sheets], ["PMPM (paid per member per month) by Payer",
                         "Claims per 1,000 member-years by Payer", "Paid amount (settled) by Payer"])

    def _f(self, ref):
        t, c = b._find_col(self.mf, ref)
        part = b.tableau_split(self.mf)[0]
        return "[%s]" % b.tableau_names(part)[(t["name"], c["name"])]

    def _close(self, got, want):
        self.assertEqual(set(got), set(want))
        for k in want:
            if want[k] is None:
                self.assertIsNone(got[k], k)
            else:
                self.assertIsNotNone(got[k], k)
                self.assertLess(abs(got[k] - want[k]), 1e-9 * max(1, abs(want[k])), k)

    def test_witness_pmpm_by_payer(self):
        got = self.tm.by(self.f["PMPM (paid per member per month)"], self._f("Payer.payer"))
        studio = {k: v["value"] for k, v in b.evaluate(self.ir, "pmpm", "Payer.payer").items()}
        self._close(got, studio)
        hw = next(r["payer"] for r in b.table(self.ir, "Payer")["rows"] if r["payer_name"] == "Heronwood Advantage")
        self.assertAlmostEqual(got[hw], 370.24240628778716, places=9)     # Studio's PMPM for Heronwood Advantage, CUT-FINAL
        by_name = self.tm.by(self.f["PMPM (paid per member per month)"], self._f("Payer.payer_name"))
        self.assertAlmostEqual(by_name["Heronwood Advantage"], got[hw], places=9)
        per = self.tm.by(self.f["Claims per 1,000 member-years"], self._f("Payer.payer"))
        self._close(per, {k: v["value"] for k, v in b.evaluate(self.ir, "per_1000", "Payer.payer").items()})   # the scale is in the formula (C97R3-01)
        by_month = self.tm.by(self.f["PMPM (paid per member per month)"], self._f("Calendar.month"))
        self._close(by_month, {k: v["value"] for k, v in b.evaluate(self.ir, "pmpm", "Calendar.month").items()})
        # known-bad: the same aggregation from the per-fact export can't be built (PMPM isn't in it), and a CSV
        # with one claim's paid changed moves Heronwood's number
        self.assertNotIn("PMPM (paid per member per month)", b.to_twb(self.ir))
        lines = self.csvs["Data/derpy/claim.csv"].split("\r\n")
        hdr = lines[0].split(",")
        i = next(n for n, l in enumerate(lines[1:], 1) if l.split(",")[hdr.index("payer")] == hw and l.split(",")[hdr.index("paid_v")] not in ("", "0", "0.0"))
        cells = lines[i].split(",")
        cells[hdr.index("paid_v")] = str(float(cells[hdr.index("paid_v")]) + 1)
        lines[i] = ",".join(cells)
        tampered = TableauModel(self.root, dict(self.csvs, **{"Data/derpy/claim.csv": "\r\n".join(lines)}))
        self.assertNotAlmostEqual(tampered.by(self.f["PMPM (paid per member per month)"], self._f("Payer.payer"))[hw], got[hw], places=6)

    def test_conformed_dimensions_and_real_zero(self):
        """Plan and Age band are conformed (both facts relate to them), so PMPM by them equals Studio's, as in Power
        BI; Dual is a member-month column and stays refused. An enrolled member with no claims is a real 0."""
        pmpm = self.f["PMPM (paid per member per month)"]
        studio = {ref: b.evaluate(self.ir, "pmpm", ref) for ref in ("Plan.plan", "Age band.age_band", "Member.member_key", "Calendar.date")}
        for ref, want in studio.items():
            self._close(self.tm.by(pmpm, self._f(ref)), {k: v["value"] for k, v in want.items()})
        self.assertEqual({v["state"] for v in b.evaluate(self.ir, "pmpm", "Member month.dual").values()}, {"refused"})
        self.assertEqual(set(self.tm.by(pmpm, self._f("Member month.dual")).values()), {None})
        members = self.tm.by(pmpm, self._f("Member.member_key"))
        zeros = [k for k, v in studio["Member.member_key"].items() if v["value"] == 0]
        self.assertTrue(zeros)
        self.assertTrue(all(members[k] == 0 for k in zeros))
        # known-bad: without ZN the guard's comparison is NULL there and the member shows nothing, not 0
        plain = pmpm.replace("ZN(", "(")
        self.assertTrue(all(self.tm.by(plain, self._f("Member.member_key"))[k] is None for k in zeros))
        # known-bad: the claim's own plan column (a fact column, not the conformed table) is still refused
        self.assertEqual(set(self.tm.by(pmpm, self._f("Claim.plan_on_svc")).values()), {None})

    def test_chasm_is_refused_like_studio(self):
        spec = self._f("Provider.specialty")
        got = self.tm.by(self.f["PMPM (paid per member per month)"], spec)
        self.assertEqual({k: v["state"] for k, v in b.evaluate(self.ir, "pmpm", "Provider.specialty").items()} and set(got.values()), {None})
        for ref in ("Claim.bill_kind", "Member month.plan", "Member month.age_band", "Member month.dual", "Provider.provider"):
            self.assertEqual(set(self.tm.by(self.f["PMPM (paid per member per month)"], self._f(ref)).values()), {None}, ref)
        self.assertEqual(set(self.tm.by(self.f["Claims per 1,000 member-years"], spec).values()), {None})
        # known-bad: the unguarded ratio (T1c's) shows a number for every specialty: paid by specialty over ALL
        # member months, i.e. the contribution, labelled PMPM
        plain = self.tm.by("(SUM([paid_v])) / (SUM([mm_any_v]))", spec)
        self.assertNotIn(None, plain.values())
        contrib = {k: v["value"] for k, v in b.evaluate(self.ir, "pmpm_allmm", "Provider.specialty").items()}
        self._close(plain, contrib)

    def test_contribution_matches_studio(self):
        c = self.f["PMPM contribution (all-member denominator)"]
        spec = self.tm.by(c, self._f("Provider.specialty"))
        self._close(spec, {k: v["value"] for k, v in b.evaluate(self.ir, "pmpm_allmm", "Provider.specialty").items()})
        self._close(self.tm.by(c, self._f("Payer.payer")), {k: v["value"] for k, v in b.evaluate(self.ir, "pmpm_allmm", "Payer.payer").items()})
        self._close(self.tm.by(c, self._f("Claim.bill_kind")), {k: v["value"] for k, v in b.evaluate(self.ir, "pmpm_allmm", "Claim.bill_kind").items()})
        self.assertEqual({v["state"] for v in b.evaluate(self.ir, "pmpm_allmm", "Member month.plan").values()}, {"refused"})
        self.assertEqual(set(self.tm.by(c, self._f("Member month.plan")).values()), {None})
        # known-bad: a FIXED denominator (the obvious LOD) agrees by specialty but not by payer, where it divides
        # each payer's paid by every payer's member months
        fixed = "(SUM([paid_v])) / (MIN({FIXED : SUM([mm_any_v])}))"
        self._close(self.tm.by(fixed, self._f("Provider.specialty")), {k: v["value"] for k, v in b.evaluate(self.ir, "pmpm_allmm", "Provider.specialty").items()})
        by_payer = self.tm.by(fixed, self._f("Payer.payer"))
        studio = {k: v["value"] for k, v in b.evaluate(self.ir, "pmpm_allmm", "Payer.payer").items()}
        self.assertTrue(any(abs(by_payer[k] - studio[k]) > 1 for k in studio))

    def test_filter_blind_spot_is_real_and_in_the_receipt(self):
        """The guard can't see the Filters shelf. This pins the limitation so it can't be claimed away."""
        pmpm = self.f["PMPM (paid per member per month)"]
        spec = self._f("Provider.specialty")
        one = sorted({r["specialty"] for r in b.table(self.ir, "Provider")["rows"]})[0]
        filtered = self.tm.by(pmpm, self._f("Payer.payer"), {spec: {one}})
        whole = self.tm.by(pmpm, self._f("Payer.payer"))
        self.assertTrue(all(v is not None for v in filtered.values()))
        self.assertTrue(any(abs((filtered[k] or 0) - whole[k]) > 1e-6 for k in whole))   # a silently different number
        rec = {i["item"]: i for i in b.receipt(self.mf, "tableau")["items"]}
        self.assertIn("no calculation can see it", rec["Claim.[PMPM (paid per member per month)] filters"]["why"])
        self.assertIn("NULL when a field from Provider", rec["Claim.[PMPM (paid per member per month)] chasm guard"]["why"])
        self.assertIn("Held chain", rec["Claim.[PMPM (paid per member per month)] unrelated tables"]["why"])
        self.assertIn("2024.2.1", rec["model shape"]["why"])
        self.assertNotIn("Claim.[PMPM (paid per member per month)]", {i for i, v in rec.items() if v["status"] == "blocked"})
        old = {i["item"]: i for i in b.receipt(self.ir, "tableau")["items"]}
        self.assertEqual(old["Claim.[PMPM (paid per member per month)]"]["status"], "blocked")   # default unchanged

    def test_shape_and_packages(self):
        import tableau_shape_check as sc
        for flavor in ("modern", "flagged"):
            self.assertEqual(sc.check_root(ET.fromstring(b.to_twb(self.mf, sheets=self.sheets, flavor=flavor).encode())), [], flavor)
            self.assertEqual(sc.check_root(ET.fromstring(b.to_tds(b.tableau_split(self.mf)[0], flavor=flavor).encode())), [], flavor)
        tmp = tempfile.mkdtemp()
        try:
            self.assertEqual(len(b.write_tdsx(self.mf, os.path.join(tmp, "s.tdsx"))), 1)
            with zipfile.ZipFile(b.write_twbx(self.mf, os.path.join(tmp, "s.twbx"), sheets=self.sheets)) as z:
                self.assertEqual(len([n for n in z.namelist() if n.endswith(".csv")]), 9)
        finally:
            shutil.rmtree(tmp)
        back = b.import_tableau(b.to_tds(b.tableau_split(self.mf)[0]))
        self.assertEqual(len(back["tables"]), 9)
        self.assertEqual(_m(back, "pmpm")["formula"], "ratio([paid], [mm_any])")   # the guard doesn't leak into the IR


class GatherAndSynthesize(unittest.TestCase):
    def test_sql_pack_runs_and_synthetic_keeps_shape(self):
        model = studio_model()
        ir = b.ir_from_studio(model)
        db = sqlite3.connect(":memory:")
        for t in ir["tables"]:
            cols = [c for c in t["columns"] if not c.get("calc")]
            db.execute('CREATE TABLE "%s" (%s)' % (t["name"], ", ".join('"%s"' % (c.get("source_column") or c["name"]) for c in cols)))
            db.executemany('INSERT INTO "%s" VALUES (%s)' % (t["name"], ",".join("?" * len(cols))), [[r.get(c["name"]) for c in cols] for r in t["rows"]])
        tmp = tempfile.mkdtemp()
        try:
            b.gather_pack(ir, tmp, sql_dialect="sqlite")
            self.assertTrue(os.path.exists(os.path.join(tmp, "derpy_gather.dax")))
            rows = []
            for stmt in Path(os.path.join(tmp, "derpy_gather.sql")).read_text(encoding="utf-8").split(";\n"):
                stmt = "\n".join(l for l in stmt.split("\n") if not l.startswith("--"))
                if "SELECT" in stmt:
                    rows += [dict(zip(("tbl", "col", "metric", "v", "n"), ["" if x is None else str(x) for x in r])) for r in db.execute(stmt)]
        finally:
            shutil.rmtree(tmp)
        prof = b.ingest_profile(rows)
        self.assertEqual(prof["fields"]["Claim.bill_kind"]["rows"], 785)
        syn = b.synthetic_rows(b.ir_from_studio(model, include_rows=False), prof, effort=1)
        self.assertTrue(syn["synthetic"])
        claim, payer = b.table(syn, "Claim"), b.table(syn, "Payer")
        keys = {r["payer"] for r in payer["rows"]}
        self.assertTrue(all(r["payer"] in keys for r in claim["rows"]))   # no orphans invented
        self.assertEqual(len(b.table(syn, "Calendar")["rows"]), 22)
        p = prof["fields"]["Claim.paid_v"]
        self.assertTrue(all(p["min"] <= r["paid_v"] <= p["max"] for r in claim["rows"]))   # inside the gathered range
        share = sum(r["bill_kind"] == "OFFICE" for r in claim["rows"]) / len(claim["rows"])
        self.assertAlmostEqual(share, 0.7376, delta=0.06)
        self.assertIn("SYNTHETIC", b.to_tds(b.tableau_split(syn)[0]))
        model = b.tmdl_files(syn)["model.tmdl"].split("\n")
        self.assertIn('"synthetic": true', "\n".join(model))
        # Desktop reads a /// description as belonging to the object below it: above 'model Model', never inside it
        # (BEAST-Claude, Habitat 534 P1: "Unexpected line type: Property ... Line 3")
        self.assertEqual(model[:2], ["/// " + b.SYNTH_LABEL, "model Model"])
        self.assertFalse(any(l.lstrip().startswith("///") for l in model[2:]))

    def test_pbip_page_holds_every_visual(self):
        # a page of four rows of visuals must be tall enough that Fit to page shows the bottom row (Habitat 534 P2)
        vis = [{"type": "card", "title": "v%d" % i, "values": [], "x": 20 + (i % 3) * 420, "y": 20 + (i // 3) * 300, "w": 400, "h": 280}
               for i in range(11)]
        files = b.pbir_files(mf.three_state(), "r.Report", "m.SemanticModel", {"pages": [{"name": "P", "visuals": vis}]})
        page = next(v for k, v in files.items() if k.endswith("page.json"))
        self.assertGreaterEqual(page["height"], 920 + 280)

    def test_structure_only(self):
        syn = b.synthetic_rows(mf.three_state(), None, rows_per_fact=40, effort=0)
        self.assertEqual({r["region"] for r in b.table(syn, "Region")["rows"]}, {"CED", "FIR", "BIR"})   # value meanings seed keys


class External(unittest.TestCase):
    """Microsoft's and Tableau's own validators, when available."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.irs = {"three_state": mf.three_state(), "studio": b.ir_from_studio(studio_model()),
                    "orchard_bim": b.import_bim(Path(os.path.join(FIX, "foreign_orchard.bim")).read_text(encoding="utf-8")),
                    "orchard_tds": b.import_tableau(os.path.join(FIX, "foreign_orchard.tds"))}

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def _tom(self, path, *extra):
        exe = os.environ.get("DERPY_TOMCHECK")
        cmd = (["dotnet", exe] if exe.endswith(".dll") else [exe]) + [path] + list(extra)
        return json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)

    @unittest.skipUnless(os.environ.get("DERPY_TOMCHECK"), "set DERPY_TOMCHECK to run Microsoft's TOM")
    def test_tom_loads_and_validates(self):
        for name, ir in self.irs.items():
            if name == "orchard_bim":
                ir = json.loads(json.dumps(ir))
            d = os.path.join(self.tmp, name)
            b.write_tmdl(ir, d)
            res = self._tom(d)
            self.assertEqual(res["errors"], [], name)
            Path(d + ".bim").write_text(json.dumps(b.to_bim(ir)), encoding="utf-8")
            self.assertEqual(self._tom(d + ".bim")["errors"], [], name)

    @unittest.skipUnless(os.environ.get("DERPY_TOMCHECK"), "set DERPY_TOMCHECK to run Microsoft's TOM")
    def test_import_tmdl_written_by_microsoft(self):
        ir = mf.three_state()
        p = os.path.join(self.tmp, "m.bim")
        Path(p).write_text(json.dumps(b.to_bim(ir)), encoding="utf-8")
        self._tom(p, "--to-tmdl", os.path.join(self.tmp, "ms_tmdl"))
        back = b.import_tmdl(os.path.join(self.tmp, "ms_tmdl"))
        self.assertEqual(b.diff(b.canonical(ir), b.canonical(back)), [])

    @unittest.skipUnless(os.environ.get("DERPY_TWB_XSD"), "set DERPY_TWB_XSD to run Tableau's published schema")
    def test_tableau_xsd_is_not_the_gate(self):
        """Advisory only. Workbooks Desktop saved itself fail the published XSD, and files that passed it were refused
        by Desktop 2026.2 and 2026.3 (Habitat 434, 441). What's checked here: the XSD finds nothing in our files beyond
        the differences it also finds in Desktop's own saves (no explain-data; feature-flag attributes)."""
        import twb_xsd_check as x
        schema, _ = x.load_schema(os.environ["DERPY_TWB_XSD"])
        desktop_too = ("explain-data )", "_.fcp.")   # what the XSD also reports on Desktop's own saves
        for name, ir in self.irs.items():
            for fn, text in list(b.to_tableau_sources(ir).items()) + [(name + ".twb", b.to_twb(ir))]:
                p = os.path.join(self.tmp, fn)
                Path(p).write_text(text, encoding="utf-8")
                _ok, errs = x.check(schema, p)
                self.assertEqual([e for e in errs if not any(d in e for d in desktop_too)], [], "%s %s" % (name, fn))

    @unittest.skipUnless(os.environ.get("DERPY_PBIR_SCHEMAS"), "set DERPY_PBIR_SCHEMAS to run Microsoft's JSON schemas")
    def test_pbir_schemas(self):
        import pbir_schema_check as pc
        b.write_pbip(self.irs["studio"], os.path.join(self.tmp, "pbi"), report={"pages": [{"name": "Dashboard", "visuals": [
            {"type": "column", "title": "Paid by payer", "category": ["Payer.payer"], "values": ["paid"]},
            {"type": "line", "title": "Member months", "category": ["Calendar.month"], "values": ["mm_any"]},
            {"type": "table", "title": "States", "category": ["Payer.payer"], "values": ["paid", "paid state", "pmpm"]},
            {"type": "card", "title": "Held chains", "values": ["held_chains"]}]}]})
        res = pc.check(os.environ["DERPY_PBIR_SCHEMAS"], os.path.join(self.tmp, "pbi"))
        self.assertTrue(res)
        self.assertEqual([(p, e) for p, _u, e in res if e], [])



class _CountingRows(list):
    """A table's rows that count how often they're walked (NB70: evaluate walked them once per group and fact row)."""
    walks = 0

    def __iter__(self):
        type(self).walks += 1
        return super().__iter__()


class LensEscapingAndScale(unittest.TestCase):
    """Review lenses R2 (NB70, NB71): names that need escaping or encoding, file-name collisions, evaluate's scale."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def roundtrip(self, ir):
        d = tempfile.mkdtemp(dir=self.tmp)
        b.write_tmdl(ir, d)
        return b.import_tmdl(d)

    def test_nb71b_dax_column_refs_escape_and_read_back_brackets(self):
        ir = mf.three_state()
        b.column(b.table(ir, "Region"), "region")["caption"] = "Region [code]"   # it has value labels
        lab = [x for x in b.tmdl_files(ir)["tables/Region.tmdl"].split("\n") if "SWITCH" in x][0]
        self.assertIn("'Region'[Region [code]]]", lab)
        self.assertNotIn("[Region [code]],", lab)
        self.assertEqual(b._dax_col("a]b"), "[a]]b]")
        ir = mf.three_state()
        rc = b.table(ir, "Repair cost")
        rc["measures"][0]["caption"] = "Approved cost [net]"
        b.column(rc, "cost_cents")["caption"] = "Cost [cents]"
        # the importer reads ']]' back as ']' instead of calling the measure opaque
        self.assertEqual(b.dax_to_formula(ir, b.measure_dax(ir, rc["measures"][2])),
                         ("ratio([approved_cost], [facts])", "recognized"))
        self.assertEqual(b.dax_to_formula(ir, b.measure_dax(ir, rc["measures"][0])),
                         ("sum(Repair cost.cost_cents)", "recognized"))

    def test_nb71c_control_characters_in_names_are_refused_clearly(self):
        ir = mf.three_state()
        b.table(ir, "Region")["name"] = "Region\nEast"
        ir["relationships"][0]["to_table"] = "Region\nEast"
        with self.assertRaises(ValueError) as cm:
            b.tmdl_files(ir)
        self.assertIn("control character", str(cm.exception))
        self.assertIn(repr("Region\nEast"), str(cm.exception))
        ir = mf.three_state()
        b.table(ir, "Repair cost")["measures"][0]["caption"] = "Approved\tcost"
        with self.assertRaises(ValueError):
            b.tmdl_files(ir)

    def test_nb71d_file_name_collisions_keep_both_tables(self):
        ir = mf.three_state()
        ir["tables"].append(dict(mf.three_state()["tables"][0], name="Region/1"))
        ir["tables"].append(dict(mf.three_state()["tables"][0], name="Region_1"))
        files = [x for x in b.tmdl_files(ir) if x.startswith("tables/")]
        self.assertEqual(len(files), len(ir["tables"]) + 1, files)   # every table plus the holds table
        self.assertEqual(sorted(t["name"] for t in self.roundtrip(ir)["tables"]),
                         sorted(["Region", "Region/1", "Region_1", "Repair cost"]))
        self.assertEqual(b._file_names(["Region/1", "Region_1"]), b._file_names(["Region/1", "Region_1"]))   # deterministic
        names = b._file_names(["Region/1", "Region_1", "Region", "region"])
        self.assertEqual(len({v.lower() for v in names.values()}), 4, names)
        self.assertEqual(b._file_names(["Region", "Repair cost"]), {"Region": "Region", "Repair cost": "Repair cost"})

    def test_nb70_evaluate_walks_rows_a_bounded_number_of_times(self):
        def ir_of(n):
            ir = mf.three_state()
            g = n // 4
            b.table(ir, "Region")["rows"] = _CountingRows({"region": "R%d" % j, "region_order": j} for j in range(g))
            b.table(ir, "Repair cost")["rows"] = _CountingRows(
                {"fact_id": "F%d" % i, "region": "R%d" % (i % g), "work_date": "2024-03-04", "cost_cents": 1} for i in range(n))
            return ir
        walks = []
        for n in (40, 400):
            ir = ir_of(n)
            _CountingRows.walks = 0
            r = b.evaluate(ir, "avg_cost", "Region.region")
            walks.append(_CountingRows.walks)
            self.assertEqual(len(r), n // 4)
            self.assertTrue(all(v["value"] == 1 and v["state"] == "confirmed" for v in r.values()), r)
            r = b.evaluate(ir, "approved_cost", "Region.region")
            self.assertTrue(all(v["value"] == 4 for v in r.values()))
        self.assertEqual(walks[0], walks[1], "row walks grow with the number of groups: %s" % walks)


def _two_facts(n1, n2):
    """three_state with its fact table copied under two names and a second dimension, so the model isn't a tree for
    Tableau and splits into one data source per fact. Each fact's rows carry their own cost (1000 vs 2000 cents)."""
    import copy
    ir = mf.three_state()
    fact = b.table(ir, "Repair cost")
    rel = [r for r in ir["relationships"] if r["from_table"] == "Repair cost"][0]
    ir["tables"] = [t for t in ir["tables"] if t["name"] != "Repair cost"]
    ir["relationships"] = [r for r in ir["relationships"] if r["from_table"] != "Repair cost"]
    ir["holds"] = []
    r2 = copy.deepcopy(b.table(ir, "Region"))
    r2["name"] = "Region2"
    ir["tables"].append(r2)
    for i, n in enumerate((n1, n2)):
        t = copy.deepcopy(fact)
        t["name"], t["measures"] = n, []
        for row in t.get("rows") or []:
            row["cost_cents"] = (i + 1) * 1000
        ir["tables"].append(t)
        ir["relationships"] += [dict(rel, from_table=n), dict(rel, from_table=n, to_table="Region2")]
    return ir


def _dax_bracket_names(text):
    """Every [name] in DAX text, read the way DAX reads it (strings "..", quoted tables '..', // comments, ']]' an
    escaped ']'), plus any stray ']' or unterminated '[' as an error."""
    names, errors, i, n = [], [], 0, len(text)
    while i < n:
        ch = text[i]
        if text.startswith("//", i):
            i = text.find("\n", i) % (n + 1) if "\n" in text[i:] else n
        elif ch in "\"'":
            j = i + 1
            while j < n and not (text[j] == ch and text[j + 1:j + 2] != ch):
                j += 2 if text[j] == ch else 1
            i = j + 1
        elif ch == "[":
            j, buf = i + 1, []
            while j < n and not (text[j] == "]" and text[j + 1:j + 2] != "]"):
                buf.append(text[j])
                j += 2 if text[j] == "]" else 1
            if j >= n:
                errors.append("unterminated [ at %d: %r" % (i, text[i:i + 40]))
            names.append("".join(buf))
            i = j + 1
        elif ch == "]":
            errors.append("stray ] at %d: %r" % (i, text[max(0, i - 30):i + 10]))
            i += 1
        else:
            i += 1
    return names, errors


class LensRound2(unittest.TestCase):
    """Review round 2 on the lens fixes (Antigravity, Codex BEAST): the sites NB71b-d missed, and one structural check
    that every bracketed DAX name and every packaged file name goes through the shared helpers."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_nb71b_gather_pack_relationship_refs_escape_brackets(self):
        ir = mf.three_state()
        b.column(b.table(ir, "Region"), "region")["caption"] = "Region [key]"
        b.gather_pack(ir, self.tmp)
        dax = Path(os.path.join(self.tmp, "derpy_gather.dax")).read_text(encoding="utf-8")
        rel = dax[dax.index("// relationship"):]
        self.assertIn("RELATED('Region'[Region [key]]])", rel)
        self.assertIn("DISTINCTCOUNT('Region'[Region [key]]])", rel)
        names, errors = _dax_bracket_names(dax.split("EVALUATE INFO.VIEW.RELATIONSHIPS()", 1)[1])
        self.assertEqual(errors, [])
        self.assertIn("Region [key]", names)

    def test_nb71c_source_column_control_characters_refused(self):
        ir = mf.three_state()
        b.column(b.table(ir, "Region"), "region")["source_column"] = "region\n\t\tisHidden"
        for write in (b.tmdl_files, b.to_bim):
            with self.assertRaises(ValueError) as cm:
                write(ir)
            self.assertIn("control character", str(cm.exception))
            self.assertIn(repr("region\n\t\tisHidden"), str(cm.exception))
        # nothing reaches a TMDL line that could flip a property: the importer never sees isHidden
        ir = mf.three_state()
        b.column(b.table(ir, "Region"), "region")["data_category"] = "Place\n\t\tisHidden"
        with self.assertRaises(ValueError):
            b.tmdl_files(ir)

    def test_nb71c_value_label_newline_refused_not_split(self):
        ir = mf.three_state()
        c = b.column(b.table(ir, "Region"), "region")
        k0 = list(c["value_labels"])[0]
        c["value_labels"][k0] = "East\nside"
        with self.assertRaises(ValueError) as cm:
            b.tmdl_files(ir)
        self.assertIn(repr("East\nside"), str(cm.exception))
        ir = mf.three_state()
        c = b.column(b.table(ir, "Region"), "region")
        c["value_labels"]["X\rY"] = "x"
        with self.assertRaises(ValueError):
            b.tmdl_files(ir)
        # a held candidate's text lands in the holds table's DATATABLE: the same rule
        ir = mf.three_state()
        ir["holds"][0]["reason"] = "line one\nline two"
        with self.assertRaises(ValueError):
            b.tmdl_files(ir)

    def test_nb71d_tdsx_parts_never_share_a_file(self):
        for n1, n2 in (("Cost/1", "Cost_1"), ("North - net", "South - net"), ("Cost", "cost")):
            ir = _two_facts(n1, n2)
            d = tempfile.mkdtemp(dir=self.tmp)
            paths = b.write_tdsx(ir, os.path.join(d, "m.tdsx"))
            self.assertEqual(len(b.tableau_split(ir)), 2)
            self.assertEqual(len({p.lower() for p in paths}), 2, paths)
            self.assertEqual(len(os.listdir(d)), 2, os.listdir(d))
            seen = set()
            for p in paths:
                with zipfile.ZipFile(p) as z:
                    tds = [z.read(x).decode("utf-8") for x in z.namelist() if x.endswith(".tds")][0]
                seen |= {n for n in (n1, n2) if ("[%s]" % n) in tds or ('caption="%s"' % n) in tds}
            self.assertEqual(seen, {n1, n2}, (n1, n2))

    def test_nb71d_twbx_synthetic_facts_keep_their_own_csv(self):
        for n1, n2 in (("Cost/1", "Cost_1"), ("Cost", "cost")):
            ir = b.synthetic_rows(_two_facts(n1, n2))
            files = [b.table(ir, n)["source"]["file"] for n in (n1, n2)]
            self.assertEqual(len({f.lower() for f in files}), 2, files)
            p = b.write_twbx(ir, os.path.join(self.tmp, "w.twbx"))
            with zipfile.ZipFile(p) as z:
                data = [x for x in z.namelist() if x.startswith("Data/")]
                twb = [z.read(x).decode("utf-8") for x in z.namelist() if x.endswith(".twb")][0]
            self.assertEqual(len({x.lower() for x in data}), 4, data)   # two facts, two dimensions
            for f in files:
                self.assertIn("Data/derpy/" + f, data)
                self.assertIn(f, twb)
        # real rows (not synthetic) under names that only differ in case or by a file-unsafe character
        for n1, n2 in (("Cost/1", "Cost_1"), ("Cost", "cost")):
            ir = _two_facts(n1, n2)
            data = b.tableau_data_files(ir)
            self.assertEqual(len({x.lower() for x in data}), 4, sorted(data))
            self.assertTrue(all(x.count("/") == 2 for x in data), sorted(data))   # Data/derpy/<file>, no subfolder
            import csv
            costs = sorted(tuple(sorted({r["cost_cents"] for r in csv.DictReader(io.StringIO(v))}))
                           for k, v in data.items() if "egion" not in k)
            self.assertEqual(costs, [("1000",), ("2000",)])   # each fact's CSV holds its own rows

    def test_nb71d_pbip_folder_mode_csvs_never_share_a_file(self):
        for n1, n2 in (("Cost/1", "Cost_1"), ("Cost", "cost")):
            ir = dict(_two_facts(n1, n2), pbi_data_folder="C:/data")
            out = tempfile.mkdtemp(dir=self.tmp)
            b.write_pbip(ir, out)
            csvs = sorted(os.listdir(os.path.join(out, "data")))
            self.assertEqual(len({x.lower() for x in csvs}), 4, csvs)
            tmdl = b.tmdl_files(ir)
            for f in csvs:   # each CSV is the one a partition reads
                self.assertEqual(sum(('"/%s"' % f) in v for v in tmdl.values()), 1, f)

    def test_nb71_every_dax_name_and_file_name_goes_through_the_helpers(self):
        """Structural: (1) no exporter source builds a DAX [name] by hand (a table reference glued to '[%s]', or a
        bare '([%s]'), so _dax_col is the only way in; (2) a packaged data file name is spelled in one place
        (_own_file) and side-by-side file names come from _file_names; (3) with ']' in every caption, every [name] in
        every DAX text the Power BI writers emit reads back as a real name."""
        root = os.path.join(HERE, "..")
        srcs = ["kernel/bi_roundtrip.py", "kernel/bi_flex.py", "kernel/bi_demo.py", "modules/pbi-blend/pbi_blend.py",
                "modules/bi-blend/blend.py"]
        by_hand = re.compile(r"%s\[%s\]|[A-Z]\(\[%s\]")   # Table[%s] or FUNC([%s]: DAX shapes (Tableau [x] is fine)
        bad = []
        for rel in srcs:
            for i, ln in enumerate(Path(os.path.join(root, rel)).read_text(encoding="utf-8").splitlines(), 1):
                if by_hand.search(ln) and not ln.lstrip().startswith("#") and "\"unresolved " not in ln:   # importer messages
                    bad.append("%s:%d: %s" % (rel, i, ln.strip()))
        self.assertEqual(bad, [], "DAX [name] built without _dax_col")
        src = Path(os.path.join(HERE, "bi_roundtrip.py")).read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r'\+ "\.csv"', src)), 1, "a data file name spelled outside _own_file")
        self.assertEqual(re.findall(r'%s\.(?:tdsx|tds)"', src), [], "a packaged file name built outside _file_names")
        import inspect
        for fn in (b.tableau_split, b.tds_element, b.tmdl_files, b.to_bim, b.write_pbip):
            self.assertIn("_with_data_files(", inspect.getsource(fn), fn.__name__)
        for fn in (b.write_tdsx, b.write_twbx, b.tableau_data_files, b.to_twb, b.to_tableau_sources, b.to_tds):
            self.assertTrue(re.search(r"tableau_split\(|tds_element\(|to_twb\(|to_tds\(", inspect.getsource(fn)), fn.__name__)
        ir = mf.three_state()
        for t in ir["tables"]:
            for o in t["columns"] + t.get("measures", []):
                o["caption"] = "%s [x]" % b.caption(o)
        known = {b.caption(o) for t in ir["tables"] for o in t["columns"] + t.get("measures", [])}
        known |= {b.caption(o) + " (label)" for t in ir["tables"] for o in t["columns"]}
        known |= {"attr", "code", "reason", "region", "__n"} | {n + " state" for n in known}
        bim = b.to_bim(ir)
        texts = []
        for t in bim["model"]["tables"]:
            for o in t.get("measures", []) + t.get("columns", []) + [p["source"] for p in t.get("partitions", [])
                                                                       if p["source"].get("type") == "calculated"]:
                ex = o.get("expression")
                if ex:
                    texts.append(ex if isinstance(ex, str) else "\n".join(ex))
        b.gather_pack(ir, self.tmp)
        texts.append(Path(os.path.join(self.tmp, "derpy_gather.dax")).read_text(encoding="utf-8").split("RELATIONSHIPS()", 1)[1])
        self.assertGreater(len(texts), 5)
        seen = set()
        for text in texts:
            names, errors = _dax_bracket_names(text)
            self.assertEqual(errors, [], text[:400])
            seen |= set(names)
        self.assertEqual(sorted(seen - known), [], "a [name] in emitted DAX that isn't a real name")
        self.assertTrue(any(n.endswith(" [x]") for n in seen))


class C93PbirSeries(unittest.TestCase):
    """K12: pbir_files emits Series/color projections natively and refuses invalid Power BI shapes."""

    def setUp(self):
        self.ir = b.new_ir("Trial", tables=[dict(
            name="Sales",
            columns=[dict(name="Region"), dict(name="Month"),
                     dict(name="Tier", value_labels={"1": "Gold", "2": "Silver"})],
            measures=[dict(name="Revenue"), dict(name="Cost")],
        )])

    def _vis(self, chart):
        files = b.pbir_files(self.ir, "Report", "Model", {"pages": [{"name": "Trial", "visuals": [chart]}]})
        return next(v for name, v in files.items() if name.endswith("/visual.json"))["visual"]

    def test_bar_column_line_emit_series_from_series_color_or_colour(self):
        for vtype, extra in (
            ("bar", {"series": ["Region"]}),
            ("bar", {"color": "Region"}),
            ("column", {"colour": "Region"}),
            ("bar", {"series": ["Region"], "color": "Sales.Region"}),
            ("line", {"category": ["Month"], "color": "Region"}),
        ):
            vis = self._vis(dict(type=vtype, values=["Revenue"], **extra))
            state = vis["query"]["queryState"]
            self.assertIn("Series", state, (vtype, extra))
            projs = state["Series"]["projections"]
            self.assertEqual(len(projs), 1, (vtype, extra))
            self.assertEqual(projs[0]["queryRef"], "Sales.Region")
            self.assertEqual(projs[0]["field"], {"Column": {"Expression": {"SourceRef": {"Entity": "Sales"}}, "Property": "Region"}})
            self.assertNotIn("active", projs[0])
            self.assertEqual([p["queryRef"] for p in state["Y"]["projections"]], ["Sales.Revenue"])
            if vtype == "line":
                self.assertEqual(vis["query"]["sortDefinition"]["sort"][0]["field"]["Column"]["Property"], "Month")

    def test_multi_value_visual_without_series_keeps_all_measures(self):
        vis = self._vis(dict(type="bar", values=["Revenue", "Cost"]))
        state = vis["query"]["queryState"]
        self.assertNotIn("Series", state)
        self.assertEqual([p["queryRef"] for p in state["Y"]["projections"]], ["Sales.Revenue", "Sales.Cost"])

    def test_series_uses_value_label_column_when_present(self):
        vis = self._vis(dict(type="bar", color="Tier", values=["Revenue"]))
        proj = vis["query"]["queryState"]["Series"]["projections"][0]
        self.assertEqual(proj["queryRef"], "Sales.Tier (label)")
        self.assertEqual(proj["field"]["Column"]["Property"], "Tier (label)")

    def test_unsupported_visual_types_refuse_series_instead_of_dropping(self):
        for vtype in ("table", "card"):
            for key in ("series", "color", "colour"):
                with self.assertRaises(ValueError, msg=(vtype, key)):
                    self._vis(dict(type=vtype, values=["Revenue"], **{key: "Region"}))

    def test_series_refuses_multiple_fields(self):
        for extra in ({"series": ["Region", "Tier"]}, {"series": "Region", "color": "Tier"}):
            with self.assertRaises(ValueError, msg=extra):
                self._vis(dict(type="bar", values=["Revenue"], **extra))

    def test_series_refuses_measure_field(self):
        for extra in ({"series": "Revenue"}, {"color": "Cost"}, {"colour": ["Revenue"]}):
            with self.assertRaises(ValueError, msg=extra):
                self._vis(dict(type="bar", values=["Revenue"], **extra))

    def test_series_refuses_multiple_values(self):
        for vtype in ("bar", "column", "line"):
            with self.assertRaises(ValueError, msg=vtype):
                self._vis(dict(type=vtype, series="Region", values=["Revenue", "Cost"]))

    def test_unknown_series_field_raises_key_error(self):
        with self.assertRaises(KeyError):
            self._vis(dict(type="bar", color="DoesNotExist", values=["Revenue"]))


class C97Escapes(unittest.TestCase):
    """C97 break-it repros (Antigravity, 2026-12-27): each failed on master 981c20cf."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_c97_09_bracketed_column_names_round_trip(self):
        ir = b.new_ir("BracketModel")
        ir["tables"].append({"name": "Sales", "columns": [{"name": "paid [USD]", "datatype": "decimal", "summarize": "sum"},
                                                         {"name": "[code]", "datatype": "string"}, {"name": "[x", "datatype": "string"}],
                             "measures": [], "hierarchies": [], "source": {"kind": "csv", "file": "Sales.csv"}})
        want = ["paid [USD]", "[code]", "[x"]
        self.assertEqual([c["name"] for c in b.import_bim(b.to_bim(ir))["tables"][0]["columns"]], want)
        b.write_tmdl(ir, self.tmp)
        self.assertEqual([c["name"] for c in b.import_tmdl(self.tmp)["tables"][0]["columns"]], want)
        # Power BI's own [Name] sourceColumn (a calculated table's) still reads as Name, ']]' as ']'
        self.assertEqual([b._unbracket(s) for s in ("[Col]", "[a]]b]", "[a]b]", "paid [USD]", "[", "[]")],
                         ["Col", "a]b", "[a]b]", "paid [USD]", "[", ""])

    def test_c97_13_gather_sql_quotes_identifiers(self):
        ir = b.new_ir("GatherSQL")
        ir["tables"].append({"name": 'Sales"2026', "columns": [{"name": 'amt"usd', "datatype": "decimal"},
                                                               {"name": 'who";DROP', "datatype": "string"}],
                             "measures": [], "hierarchies": []})
        b.gather_pack(ir, self.tmp, sql_dialect="sqlite")
        text = Path(os.path.join(self.tmp, "derpy_gather.sql")).read_text(encoding="utf-8")
        con = sqlite3.connect(":memory:")
        con.execute('CREATE TABLE "Sales""2026" ("amt""usd" REAL, "who"";DROP" TEXT)')
        con.execute('INSERT INTO "Sales""2026" VALUES (10.5, \'a\')')
        body = "\n".join(ln for ln in text.splitlines() if not ln.startswith("--"))
        stmts = [s.strip() for s in body.split(";\n") if s.strip()]
        self.assertEqual(len(stmts), 2)
        got = [row for s in stmts for row in con.execute(s).fetchall()]
        self.assertIn(('Sales"2026', 'amt"usd', "rows", "", 1), got)
        self.assertIn(('Sales"2026', 'who";DROP', "value", "a", 1), got)

    def test_c97_gather_literal_names_and_source_references(self):
        for table, source, column, want in (
                ("Sales", {}, None, "wanted"), ("[Sales]", {}, "[code]", "wanted"),
                ('"Sales', {}, None, "wanted"), ("[Sales", {}, None, "wanted"),
                ("Model", {"sql_table": '"Sales"'}, "[other]", "mapped"),
                ("Model", {"tableau_table": "[main].[Sales]"}, "[other]", "mapped")):
            with self.subTest(table=table, source=source):
                ir = b.new_ir("GatherNames")
                field = {"name": "[code]", "datatype": "string"}
                if column:
                    field["source_column"] = column
                ir["tables"].append({"name": table, "source": source, "columns": [field], "measures": [], "hierarchies": []})
                b.gather_pack(ir, self.tmp, sql_dialect="sqlite")
                with open(os.path.join(self.tmp, "derpy_gather.sql"), encoding="utf-8") as f:
                    query = f.read()
                con = sqlite3.connect(":memory:")
                self.addCleanup(con.close)
                physical = b._sql_ident("Sales" if source else table)
                con.execute('CREATE TABLE ' + physical + ' ("[code]" TEXT, code TEXT, other TEXT)')
                con.execute('INSERT INTO ' + physical + ' VALUES (?, ?, ?)', ("wanted", "wrong", "mapped"))
                self.assertIn((table, "[code]", "value", want, 1), con.execute(query).fetchall())

    def test_c97_14_dot_dot_is_never_a_data_file(self):
        self.assertEqual([b._safe_file(n) for n in ("..", ".", "", " . ", "a..b", "..x")], ["__", "_", "_", "___", "a..b", "..x"])
        ir = b.new_ir("DotDot", pbi_data_folder="C:/tmp/data")
        ir["tables"].append({"name": "Evil", "source": {"kind": "csv", "file": ".."}, "columns": [{"name": "id", "datatype": "string"}],
                             "measures": [], "hierarchies": [], "rows": [{"id": "1"}]})
        self.assertNotIn(b._own_file(b._with_data_files(ir)["tables"][0]), ("..", "."))
        for path in b.tableau_data_files(ir):
            self.assertNotIn("..", path.split("/"), path)
        out = os.path.join(self.tmp, "pbip")
        b.write_pbip(ir, out)
        for root, _dirs, files in os.walk(self.tmp):
            self.assertTrue(os.path.realpath(root).startswith(os.path.realpath(out)) or root == self.tmp, root)

    def test_c97_10_folder_refused_and_sql_escaped_in_m(self):
        ir = b.new_ir("FolderInject", pbi_data_folder='C:/data"\n\tannotation Evil = true\n//')
        ir["tables"].append({"name": "T", "columns": [{"name": "id", "datatype": "string"}], "measures": [], "hierarchies": []})
        with self.assertRaisesRegex(ValueError, "data folder"):
            b.tmdl_files(ir)
        with self.assertRaisesRegex(ValueError, "data folder"):
            b.to_bim(ir)
        ir = b.new_ir("SqlNL")
        ir["tables"].append({"name": "T", "source": {"kind": "sql", "sql": "SELECT 1\r\nFROM t\tWHERE x = '#(lf)' AND y = \"q\""},
                             "columns": [{"name": "id", "datatype": "string"}], "measures": [], "hierarchies": []})
        text = b.tmdl_files(ir)["tables/T.tmdl"]
        self.assertNotIn("SELECT 1\n", text)
        self.assertIn('"SELECT 1#(cr)#(lf)FROM t#(tab)WHERE x = \'#(#)(lf)\' AND y = ""q"""', text)
        self.assertEqual([b._m_esc(s) for s in ("plain", 'a"b', "#(", "#x", "a\x01b")],
                         ["plain", 'a""b', "#(#)(", "#x", "a#(0001)b"])

    def test_c97_12_tableau_field_names_with_close_bracket(self):
        ir = b.new_ir("TabBracket")
        ir["tables"].append({
            "name": "Sales",
            "columns": [{"name": "region", "datatype": "string"}, {"name": "paid [USD]", "datatype": "decimal", "summarize": "sum"},
                        {"name": "a/b (c]", "datatype": "decimal", "summarize": "sum"}],
            "measures": [{"name": "Total Paid", "formula": "sum(Sales.paid [USD])"},
                         {"name": "Odd ratio", "formula": "ratio(sum(Sales.paid [USD]), sum(Sales.a/b (c]))"}],
            "hierarchies": [], "source": {"kind": "csv", "file": "Sales.csv"}, "rows": [{"region": "East", "paid [USD]": 42.0, "a/b (c]": 2.0}]})
        root = ET.fromstring(b.to_tds(ir).encode("utf-8"))
        names = [c.get("name") for c in root.findall("column")]
        self.assertIn("[paid [USD]]]", names)
        self.assertIn("[a/b (c]]]", names)
        for col in root.findall("column"):   # no DERPY payload: the formulas must be read from the Tableau calcs alone
            col.attrib.pop("{http://www.tableausoftware.com/xml/user}derpy", None)
        back = b.import_tableau(ET.tostring(root, encoding="unicode"))
        self.assertIn("paid [USD]", [c["name"] for c in back["tables"][0]["columns"]])
        got = sorted(m.get("formula") or m.get("_opaque") or m.get("_unresolved") for t in back["tables"] for m in t["measures"])
        self.assertEqual(got, ["ratio(sum(Sales.paid [USD]), sum(Sales.a/b (c]))", "sum(Sales.paid [USD])"])
        twb = b.to_twb(ir, sheets=b.tableau_sheets(ir, [("Odd ratio", "Sales.region")]))
        deps = [c.get("name") for c in ET.fromstring(twb.encode("utf-8")).findall(".//datasource-dependencies/column")]
        self.assertIn("[paid [USD]]]", deps)
        self.assertIn("[a/b (c]]]", deps)
        # _tab_br's inverse; a compound name, or a file from before C97-12 with ']' left single, reads as it did
        self.assertEqual([b._unbr(s) for s in ("[a]]b]", "[paid [USD]]]", "[paid [USD]]", "[x].[y]", "plain", "[]")],
                         ["a]b", "paid [USD]", "paid [USD]", "x].[y", "plain", ""])


class C97Round2(unittest.TestCase):
    """C97 round 2 (Antigravity, master 228d5b77): BI export findings C97R2-05, 06, 10, 11 and 12, each written from
    Antigravity's replay before its fix."""

    def test_05_semantic_holds_reach_the_model(self):
        # export_model's hold_counts rows carry n, not count; two codes on one attribute add up
        exp = {"hold_counts": [{"attr": "paid", "code": "HOLD-BLANK", "n": 2}, {"attr": "paid", "code": "HOLD-UNKNOWN-CODE", "n": 1}]}
        self.assertEqual(b._semantic_holds(exp), {"paid": 3})

    def test_05_semantic_export_end_to_end(self):
        import derpybase_mini as k
        import semantic_layer as sl
        t0 = "2026-01-01T00:00:00Z"
        conn = k.connect(":memory:")
        sl.install(conn, t0)
        sl.admit_rows(conn, "t", [("term:paid", "meaning", "paid"), ("term:paid", "type", "decimal"), ("term:paid", "owner", "t"),
                                  ("term:paid", "unit", "USD"), ("term:paid", "grain", "claim")], t0)
        sl.admit_rows(conn, "f", [("field:paid", a, v) for a, v in (("role", "measure"), ("label", "paid"), ("entity_kind", "claim"),
                                  ("source_attr", "paid"), ("sensitivity", "public"), ("aggregation", "sum"), ("additivity", "additive"))], t0)
        sl.admit_rows(conn, "d", [("claim:1", "paid", "100"), ("claim:2", "paid", ""), ("claim:3", "paid", "")], t0, origin="observed", source="src")
        exp = sl.export_model(conn, t0, audience="public")
        self.assertEqual(sum(h["n"] for h in exp["hold_counts"]), 2)
        ir = b.ir_from_semantic(exp, audience="public")
        m = b.table(ir, "claim")["measures"][0]
        self.assertEqual(m["derpy"]["holds"], 2)
        self.assertIn("Held:", b.tmdl_files(ir)["tables/claim.tmdl"])

    def _leak_ir(self):
        ir = b.new_ir("LeakModel", audience="public")
        ir["tables"] = [
            {"name": "Member", "columns": [{"name": "member_id", "datatype": "string", "derpy": {"sensitivity": "public"}},
                                           {"name": "ssn_secret", "datatype": "string", "derpy": {"sensitivity": "restricted"}}],
             "measures": [], "hierarchies": []},
            {"name": "Claim", "columns": [{"name": "member_id", "datatype": "string", "derpy": {"sensitivity": "public"}},
                                          {"name": "secret_key", "datatype": "string", "derpy": {"sensitivity": "restricted"}},
                                          {"name": "paid", "datatype": "decimal", "derpy": {"sensitivity": "public"}}],
             "measures": [{"name": "total_paid", "formula": "sum(Claim.paid)", "derpy": {"sensitivity": "public"}}], "hierarchies": []}]
        ir["relationships"] = [{"from_table": "Claim", "from_column": "secret_key", "to_table": "Member", "to_column": "ssn_secret", "active": True}]
        ir["holds"] = [{"attr": "ssn_secret", "code": "HOLD-PII", "reason": "SECRET_SSN_12345", "keys": {"ssn_secret": "999-00-1111"}},
                       {"attr": "paid", "code": "HOLD-BLANK", "reason": "open reason", "keys": {"member_id": "M1"}}]
        return ir

    def test_06_holds_table_keeps_only_what_the_audience_reads(self):
        ir = self._leak_ir()
        text = json.dumps([b.tmdl_files(ir), b.to_bim(ir)])
        for secret in ("SECRET_SSN_12345", "999-00-1111", "ssn_secret", "secret_key"):
            self.assertNotIn(secret, text)
        self.assertIn("open reason", text)   # an open hold on a column the audience reads is still exported

    def test_06_gather_pack_reads_visible_columns_only(self):
        ir = self._leak_ir()
        with tempfile.TemporaryDirectory() as td:
            b.gather_pack(ir, td)
            text = "".join(Path(os.path.join(td, f)).read_text(encoding="utf-8") for f in os.listdir(td) if os.path.isfile(os.path.join(td, f)))
        self.assertNotIn("ssn_secret", text)
        self.assertNotIn("secret_key", text)
        self.assertIn("member_id", text)

    def test_10_holds_with_braces_and_quotes_round_trip(self):
        ir = b.new_ir("HoldsTest")
        ir["tables"] = [{"name": "Sales", "columns": [{"name": "id", "datatype": "string"}], "measures": [], "hierarchies": []}]
        ir["holds"] = [{"attr": "paid", "code": "HOLD-JSON", "reason": "bad {payload}", "keys": {'col"x': "v1"}}]
        text = b.tmdl_files(ir)["tables/DERPY Holds.tmdl"]
        self.assertNotIn('"col"x", STRING', text)
        with tempfile.TemporaryDirectory() as td:
            b.write_tmdl(ir, td)
            ir2 = b.import_tmdl(td)
        ir3 = b.import_bim(b.to_bim(ir))
        for got in (ir2["holds"], ir3["holds"]):
            self.assertEqual(len(got), 1, got)
            self.assertEqual(got[0]["reason"], "bad {payload}")
            self.assertEqual(got[0]["keys"], {'col"x': "v1"})

    def test_11_source_names_calcs_and_source_columns_are_escaped(self):
        ir = b.new_ir("EscTest")
        ir["tables"] = [{"name": "Sales", "source": {"kind": "table", "tableau_table": "Sales\n; DROP TABLE audit; --"},
                         "columns": [{"name": "amt", "source_column": "paid 'net' = 1", "datatype": "decimal"},
                                     {"name": "calc_c", "datatype": "decimal", "calc": {"dialect": "dax", "text": "-- comment\n1 + 1"}}],
                         "measures": [], "hierarchies": []}]
        self.assertTrue(any("tableau_table" in p or "source" in p for p in b._pbi_name_problems(ir)), b._pbi_name_problems(ir))
        ir["tables"][0]["source"]["tableau_table"] = "Sales"
        tmdl = b.tmdl_files(ir)["tables/Sales.tmdl"]
        self.assertNotIn("calc_c = -- comment 1 + 1", tmdl)
        with tempfile.TemporaryDirectory() as td:
            b.write_tmdl(ir, td)
            ir2 = b.import_tmdl(td)
        t2 = b.table(ir2, "Sales")
        amt = next(c for c in t2["columns"] if b.caption(c) == "amt")
        self.assertEqual(amt.get("source_column"), "paid 'net' = 1")   # round trips as written (the TMDL line ends at the newline only)
        self.assertEqual(b.column(t2, "calc_c")["calc"]["text"].replace("\r", ""), "-- comment\n1 + 1")

    def test_12_bracketed_measure_names_and_quoted_alias_keys(self):
        ir = b.new_ir("ParseTest")
        ir["tables"] = [{"name": "Sales", "columns": [{"name": "amt", "datatype": "decimal"}, {"name": "k", "datatype": "string"}],
                         "measures": [{"name": "paid [USD]", "formula": "sum(Sales.amt)"}, {"name": "cnt", "formula": "count_distinct(Sales.k)"}],
                         "hierarchies": []}]
        b.parse_formula(ir, "ratio([paid [USD]], [cnt])")   # raised 'ratio takes two formulas'
        ir = b.new_ir("TabTest")
        ir["tables"] = [
            {"name": "Alpha", "columns": [{"name": "k", "datatype": "string", "value_labels": {'"A"': "Quoted A", '"': "Bare Quote"}}],
             "measures": [], "hierarchies": []},
            {"name": "Sales", "columns": [{"name": "k", "datatype": "string"}, {"name": "amt", "datatype": "decimal"}],
             "measures": [{"name": "paid [USD]", "formula": "sum(Sales.amt)"}, {"name": "cnt", "formula": "count_distinct(Sales.k)"}],
             "hierarchies": []}]
        ir["tables"][1]["measures"].append({"name": "rate", "expression": {"tableau": "([%s]) / ([%s])" % (
            b.tableau_measure_name(ir, "Sales", "paid [USD]"), b.tableau_measure_name(ir, "Sales", "cnt"))}})
        ir["relationships"] = [{"from_table": "Sales", "from_column": "k", "to_table": "Alpha", "to_column": "k", "active": True}]
        ir2 = b.import_tableau(b.to_tds(ir).replace("user:derpy=", "user:other="))
        self.assertEqual(b.column(b.table(ir2, "Alpha"), "k").get("value_labels"), {'"A"': "Quoted A", '"': "Bare Quote"})
        home = next(t["name"] for t in ir2["tables"] for m in t["measures"] if m["name"] == "rate")
        self.assertEqual(home, "Sales")


class C97Round5(unittest.TestCase):
    """C97R3-04 (Antigravity, master 228d5b77 and PR 125 R3): the semantic export to BI seam. Hold counts keep their
    kind, a dimension and a measure over one attribute share its column whichever sorts first, and nothing doubles
    or silently replaces the key column. Written from Antigravity's replay before the fix."""
    T0, AT = "2026-01-01T00:00:00Z", "2026-01-03T00:00:00Z"

    def _store(self, fields, data, terms):
        import derpybase_mini as k
        import semantic_layer as sl
        conn = k.connect(":memory:")
        sl.install(conn, self.T0)
        types = {name: typ for name, typ, *_a in terms}   # a field is approved once its own name has a term too
        terms = list(terms) + [(f[0], types[f[2]]) for f in fields if f[0] not in types]
        sl.admit_rows(conn, "b0", [r for name, typ, *allowed in terms for r in
                                   [("term:" + name, "meaning", name), ("term:" + name, "type", typ)] +
                                   [("term:" + name, "allowed", a) for a in allowed]], self.T0)
        rows = []
        for name, kind, src, role, *agg in fields:
            rows += [("field:" + name, "entity_kind", kind), ("field:" + name, "source_attr", src), ("field:" + name, "role", role),
                     ("field:" + name, "sensitivity", "internal"), ("field:" + name, "label", name.replace("_", " ").title())]
            if agg:
                rows += [("field:" + name, "aggregation", agg[0]), ("field:" + name, "additivity", "additive")]
        sl.admit_rows(conn, "b1", rows + data, self.T0)
        return conn, sl

    def _ir(self, conn, sl, at=None):
        exp = sl.export_model(conn, at or self.AT, audience="internal")
        return exp, b.ir_from_semantic(exp, audience="internal")

    def test_holds_stay_on_their_kind(self):
        conn, sl = self._store([("claim_stage", "claim", "stage_code", "dimension"), ("member_stage", "member", "stage_code", "dimension"),
                                ("claim_clean", "claim", "clean_code", "dimension")],
                               [("claim:1", "stage_code", "A"), ("claim:1", "clean_code", "A"), ("member:1", "stage_code", "A")],
                               [("stage_code", "code", "A|B"), ("clean_code", "code", "A|B")])
        sl.admit_rows(conn, "b2", [("member:%d" % i, "stage_code", "ZZZ") for i in (2, 3, 4)], "2026-01-02T00:00:00Z")
        exp, ir = self._ir(conn, sl)
        self.assertEqual([(h["kind"], h["attr"], h["n"]) for h in exp["hold_counts"]], [("member", "stage_code", 3)])
        self.assertEqual(b.column(b.table(ir, "member"), "member_stage")["derpy"]["holds"], 3)
        self.assertIsNone(b.column(b.table(ir, "claim"), "claim_stage")["derpy"]["holds"])     # member's holds aren't claim's
        self.assertIsNone(b.column(b.table(ir, "claim"), "claim_clean")["derpy"]["holds"])     # control
        # an older export's rows carry no kind: they still count, for every kind
        self.assertEqual(b._semantic_holds({"hold_counts": [{"attr": "x", "code": "H", "n": 2}]}, "claim"), {"x": 2})

    def _shared(self, dim, measure):
        conn, sl = self._store([(dim, "claim", "paid", "dimension"), (measure, "claim", "paid", "measure", "sum")],
                               [("claim:1", "paid", "100")], [("paid", "decimal")])
        ir = self._ir(conn, sl)[1]
        t = b.table(ir, "claim")
        self.assertEqual([c["name"] for c in t["columns"]], ["entity", dim])             # one column for the attribute
        self.assertEqual(b.column(t, dim)["source_column"], "paid")
        self.assertEqual(t["measures"][0]["name"], measure)
        self.assertEqual(t["measures"][0]["formula"], "sum(claim.%s)" % dim)            # the measure sums that column
        self.assertIn("'claim'[%s]" % b.column(t, dim).get("caption", dim), b.tmdl_files(ir)["tables/claim.tmdl"])
        b.to_bim(ir)
        b.to_tds(ir)
        self.assertEqual(ir["inventory"]["unresolved"], [])

    def test_dimension_before_measure_on_one_attribute(self):
        self._shared("paid_dim", "paid_sum")          # crashed: unresolved column claim.paid

    def test_measure_before_dimension_on_one_attribute(self):
        self._shared("z_paid_dim", "a_paid_sum")      # the dimension was dropped without a word

    def test_entity_never_doubles_the_key(self):
        conn, sl = self._store([("entity", "claim", "entity", "dimension"), ("Entity_name", "claim", "label", "dimension"),
                                ("ENTITY", "claim", "code", "dimension"), ("paid", "claim", "paid", "measure", "sum")],
                               [("claim:1", "entity", "E1"), ("claim:1", "label", "L"), ("claim:1", "code", "C"), ("claim:1", "paid", "5")],
                               [("entity", "text"), ("label", "text"), ("code", "text"), ("paid", "decimal")])
        ir = self._ir(conn, sl)[1]
        t = b.table(ir, "claim")
        names = [c["name"] for c in t["columns"]]
        self.assertEqual(len({n.casefold() for n in names}), len(names), names)
        self.assertEqual([c for c in t["columns"] if c["name"] == "entity"][0].get("source_column"), None)   # the key, untouched
        renamed = next(c for c in t["columns"] if c.get("source_column") == "code")
        self.assertEqual((renamed["name"], renamed["derpy"]["field"]), ("ENTITY_2", "ENTITY"))
        self.assertEqual([u["item"] for u in ir["inventory"]["unresolved"]], ["field claim.entity"])   # listed, not doubled
        b.tmdl_files(ir)
        b.to_bim(ir)


class C97Round7(unittest.TestCase):
    """PR125-R5-AG-01 (Antigravity, PR 125 R5): ir_from_semantic's relationship loop matched join_from by exact case and
    by column name, so a field MEMBER_ID over another attribute and join_from member_id gave two casefold-equal columns,
    and a field named member_id over another attribute would have carried the join. Written from the replay."""

    @staticmethod
    def _exp(fields, join_from="member_id"):
        fs = [{"entity_kind": k, "field": f, "source_attr": s, "role": "dimension", "datatype": "text",
               "sensitivity": "internal", "label": f} for k, f, s in fields + [("member", "plan", "plan")]]
        return {"generated_from": "test", "fields": fs, "relationships": [{"from_kind": "claim", "to_kind": "member", "join_from": join_from}],
                "display_paths": [], "context": [], "dimension_values": [], "pairings": [], "hold_counts": []}

    def _join(self, fields):
        ir = b.ir_from_semantic(self._exp(fields), audience="internal")
        t = b.table(ir, "claim")
        names = [c["name"] for c in t["columns"]]
        self.assertEqual(len({n.casefold() for n in names}), len(names), names)
        rel = ir["relationships"][0]
        jc = b.column(t, rel["from_column"])
        self.assertEqual(jc.get("source_column") or jc["name"], "member_id")       # the join reads the join attribute
        b.tmdl_files(ir)
        b.to_bim(ir)
        b.to_tds(ir)
        return names, rel["from_column"]

    def test_case_only_twin_gets_its_own_name(self):
        self.assertEqual(self._join([("claim", "MEMBER_ID", "other_col")]), (["entity", "MEMBER_ID", "member_id_2"], "member_id_2"))

    def test_same_named_field_over_another_attribute_is_not_the_join(self):
        self.assertEqual(self._join([("claim", "member_id", "other_col")]), (["entity", "member_id", "member_id_2"], "member_id_2"))

    def test_field_over_the_join_attribute_carries_it(self):            # control: reused, nothing added
        self.assertEqual(self._join([("claim", "member_ref", "member_id")]), (["entity", "member_ref"], "member_ref"))

    def test_no_field_adds_the_bare_column(self):                        # control: the old shape, unchanged
        self.assertEqual(self._join([("claim", "stage", "stage")]), (["entity", "stage", "member_id"], "member_id"))


class C97Round9(unittest.TestCase):
    """PR 125 R7 (Codex, the team's replay notes): Power BI names
    a column by its caption, so a label 'member_id_2' beside a join column member_id_2, or two fields labelled 'Ref',
    wrote two same-named columns and reimport joined other_col; and a column whose own name is 'entity (member.csv)'
    took the Tableau field name Member's entity gets. Written from the replays."""

    def _ir(self, attrs):
        e = C97Round7._exp([("claim", n, s) for n, s, _ in attrs])
        for f, (_, _, label) in zip(e["fields"], attrs):
            f["label"] = label
        return b.ir_from_semantic(e, audience="internal")

    def _sources(self, ir):
        """The join's source attribute after a BIM, a reversed-column BIM and a TMDL round trip."""
        out = []
        model = b.to_bim(ir)["model"]
        caps = [c["name"].casefold() for c in next(t for t in model["tables"] if t["name"] == "claim")["columns"]]
        self.assertEqual(len(caps), len(set(caps)), caps)
        backs = [b.import_bim({"model": model})]
        rev = json.loads(json.dumps(model))
        next(t for t in rev["tables"] if t["name"] == "claim")["columns"].reverse()
        backs.append(b.import_bim({"model": rev}))
        with tempfile.TemporaryDirectory() as folder:
            b.write_tmdl(ir, folder)
            backs.append(b.import_tmdl(folder))
        for back in backs:
            fc = b.column(b.table(back, "claim"), back["relationships"][0]["from_column"])
            out.append(fc.get("source_column") or fc["name"])
        return out

    def test_label_holding_the_join_name_keeps_the_join(self):
        self.assertEqual(self._sources(self._ir([("member_id", "other_col", "member_id_2")])), ["member_id"] * 3)

    def test_two_fields_with_one_label_keep_the_join_in_both_orders(self):
        for attrs in ([("a", "member_id", "Ref"), ("b", "other_col", "Ref")], [("b", "other_col", "Ref"), ("a", "member_id", "Ref")]):
            ir = self._ir(attrs)
            caps = sorted(b.caption(c) for c in b.table(ir, "claim")["columns"] if b.caption(c).startswith("Ref"))
            self.assertEqual(caps, ["Ref", "Ref_2"])
            self.assertEqual(self._sources(ir), ["member_id"] * 3)

    def test_distinct_labels_are_unchanged(self):                       # control
        ir = self._ir([("a", "member_id", "Ref"), ("b", "other_col", "Other")])
        self.assertEqual(sorted(b.caption(c) for c in b.table(ir, "claim")["columns"]), ["Other", "Ref", "claim key"])
        self.assertEqual(self._sources(ir), ["member_id"] * 3)

    def test_export_refuses_two_columns_with_one_power_bi_name(self):
        ir = self._ir([("a", "member_id", "Ref"), ("b", "other_col", "Other")])
        b.column(b.table(ir, "claim"), "b")["caption"] = "REF"
        for write in (b.to_bim, b.tmdl_files):
            with self.assertRaisesRegex(ValueError, "table 'claim': a and b"):
                write(ir)

    def test_import_holds_a_relationship_two_columns_answer_to(self):
        ir = self._ir([("member_id", "other_col", "member_id_2")])
        model = b.to_bim(ir)["model"]
        cols = next(t for t in model["tables"] if t["name"] == "claim")["columns"]
        end = model["relationships"][0]["fromColumn"]
        twin = next(c for c in cols if c["name"] != end and c["name"] != "entity")
        twin["name"] = end.upper()
        back = b.import_bim({"model": model})
        self.assertEqual(back["relationships"], [])
        self.assertTrue(any("not guessed" in u["why"] for u in back["inventory"]["unresolved"]), back["inventory"]["unresolved"])

    def test_tableau_refuses_a_literal_name_that_doubles_a_generated_one(self):
        ir = self._ir([("odd", "entity (member.csv)", "odd")])
        with self.assertRaisesRegex(ValueError, "claim.odd and member.entity as 'entity \\(member.csv\\)'"):
            b.to_tds(ir)
        # codex's case: the literal sits in Member itself; and a case variant, since Desktop's renaming rule ignores case
        for attr in ("entity (member.csv)", "ENTITY (member.csv)"):
            e = C97Round7._exp([("claim", "x", "other"), ("member", "a", attr)])
            with self.assertRaisesRegex(ValueError, "member.entity and member.a|member.a and member.entity"):
                b.to_tds(b.ir_from_semantic(e, audience="internal"))
        ok = self._ir([("odd", "entity (claim.csv)", "odd")])             # control: no field gets that name
        back = b.import_tableau(b.to_tds(ok))
        fc = b.column(b.table(back, "claim"), back["relationships"][0]["from_column"])
        self.assertEqual(fc.get("source_column") or fc["name"], "member_id")

    def test_tableau_import_holds_a_relationship_two_fields_answer_to(self):
        tds = b.to_tds(self._ir([("odd", "odd", "odd")]))
        self.assertEqual(tds.count("<local-name>[odd]</local-name>"), 1)
        back = b.import_tableau(tds.replace("<local-name>[odd]</local-name>", "<local-name>[member_id]</local-name>"))
        self.assertEqual(back["relationships"], [])
        self.assertTrue(any("not guessed" in u["why"] for u in back["inventory"]["unresolved"]), back["inventory"]["unresolved"])


class C97Round10(unittest.TestCase):
    """PR 125 R9: Codex's replay notes (a relation named 'east]].csv' went
    out as object-id '[east]].csv_X]', read back as 'east].csv_X', missed the graph and became a third table the join
    moved to, with nothing unresolved) and antigravity's PR125-R9-AG-01 (Tableau twin field names compared by exact
    case). Written from the replays before the fix."""
    NAMES = ["plain.csv", "east].csv", "east]].csv", "east]]west.csv", "east&west.csv", "east]]]].csv"]

    def _tds(self, relation):
        ir = mf.three_state()
        ir["tables"][0]["source"]["tableau_relation"] = relation
        return ir, b.to_tds(ir)

    def _check(self, ir, back, relation):
        counts = {t["name"]: len(t["columns"]) for t in back["tables"]}
        self.assertEqual(counts, {"Region": 2, "Repair cost": 4}, relation)
        self.assertEqual(back["relationships"], ir["relationships"], relation)
        self.assertEqual(back["inventory"]["unresolved"], [], relation)

    @staticmethod
    def _legacy(tds):
        """The same file with each object-id written the old way: the raw ID in brackets, ']' left single."""
        root = ET.fromstring(tds)
        for el in root.iter("object-id"):
            el.text = "[%s]" % b._unbr(el.text)
        return ET.tostring(root, encoding="unicode")

    def test_a_relation_with_brackets_keeps_its_table_and_join(self):
        for relation in self.NAMES:
            ir, tds = self._tds(relation)
            self._check(ir, b.import_tableau(tds), relation)

    def test_a_file_written_before_the_fix_still_reads(self):
        for relation in self.NAMES:
            ir, tds = self._tds(relation)
            self._check(ir, b.import_tableau(self._legacy(tds)), relation)

    def test_an_object_id_two_objects_answer_to_is_held(self):
        ir, tds = self._tds("east]].csv")
        root = ET.fromstring(self._legacy(tds))
        objects = root.find(".//object-graph/objects")
        real = next(o for o in objects.findall("object") if "]]" in o.get("id"))
        ghost = ET.fromstring(ET.tostring(real))
        ghost.set("id", real.get("id").replace("]]", "]"))   # the decoded reading names this one, the literal the real one
        ghost.set("caption", "Ghost")
        objects.append(ghost)
        back = b.import_tableau(ET.tostring(root, encoding="unicode"))
        held = [u for u in back["inventory"]["unresolved"] if "names two objects" in u["why"]]
        self.assertEqual(len(held), 2, back["inventory"]["unresolved"])
        self.assertEqual({t["name"]: len(t["columns"]) for t in back["tables"]}.get("Region"), 0)

    def test_tableau_twin_field_names_compare_without_case(self):
        tds = b.to_tds(C97Round9()._ir([("odd", "odd", "odd")]))
        for twin in ("member_id", "MEMBER_ID", "Member_Id"):
            back = b.import_tableau(tds.replace("<local-name>[odd]</local-name>", "<local-name>[%s]</local-name>" % twin))
            self.assertEqual(back["relationships"], [], twin)
            self.assertTrue(any("not guessed" in u["why"] for u in back["inventory"]["unresolved"]), twin)
        self.assertEqual(len(b.import_tableau(tds)["relationships"]), 1)   # control


class C97Round11(unittest.TestCase):
    """PR 125 R10: Codex's replay notes. The Tableau importer tagged
    measure references with the string 'measure' in the table slot, so a table named 'measure' lost its column folders
    and drill path and its columns parsed as measure references. Written from the replay before the fix."""
    NAMES = ["Region", "measure", "Measure", "measures"]

    def _back(self, name, path=False):
        ir = mf.three_state()
        ir["tables"][0]["name"] = ir["relationships"][0]["to_table"] = name
        if path:
            ir["tables"][0]["hierarchies"] = [{"name": "Geo", "levels": ["region", "region_order"]}]
        back = b.import_tableau(b.to_tds(ir))
        self.assertEqual(back["relationships"], ir["relationships"], name)
        self.assertEqual(back["inventory"]["unresolved"], [], name)
        return back, b.table(back, name)

    def test_a_table_named_measure_keeps_its_column_folder(self):
        for name in self.NAMES:
            self.assertEqual(self._back(name)[1]["columns"][0].get("folder"), "Places", name)

    def test_a_table_named_measure_keeps_its_drill_path(self):
        for name in self.NAMES:
            self.assertEqual([h["name"] for h in self._back(name, path=True)[1]["hierarchies"]], ["Geo"], name)

    def test_a_column_of_a_table_named_measure_is_not_a_measure_reference(self):
        for name in self.NAMES:
            back = self._back(name)[0]
            names = {"region_order": (name, "region_order")}
            self.assertEqual(b.tableau_calc_to_formula(back, "SUM([region_order])", names),
                             ("sum(%s.region_order)" % name, "recognized"), name)
            self.assertEqual(b.tableau_calc_to_formula(back, "[region_order]", names)[0], None, name)

    def test_a_measure_reference_still_reads_as_one(self):
        names = {"Total": (b.MEASURE, "Total")}
        self.assertEqual(b.tableau_calc_to_formula(None, "[Total]", names), ("[Total]", "recognized"))
        self.assertEqual(b.tableau_calc_to_formula(None, "SUM([Total])", names)[0], None)


class C97Leftovers(unittest.TestCase):
    """The three C97 findings that reproduced on master outside PR 125: Codex's TMDL whitespace P1,
    its shared-level drill P2 and its calc-id P2. Written from the replays before the fix."""
    SPACED = ["region ", " region", "region "]

    def _spaced(self, src, as_source=False):
        ir = mf.three_state()
        cost = b.table(ir, "Repair cost")
        col = {"name": "area", "source_column": src} if as_source else {"name": src}
        cost["columns"].append(dict(col, caption="Area", datatype="string"))
        ir["relationships"][0]["from_column"] = col["name"]
        return ir

    def test_tmdl_refuses_a_source_column_with_boundary_space(self):
        for src in self.SPACED:
            for as_source in (False, True):
                with tempfile.TemporaryDirectory() as d:
                    with self.assertRaisesRegex(ValueError, "TMDL export refused.*'Repair cost'.*" + re.escape(repr(src))) as cm:
                        b.write_tmdl(self._spaced(src, as_source), d)
                    self.assertIn(".bim export keeps", str(cm.exception))

    def test_bim_keeps_the_spaced_source_column_and_its_join(self):
        for src in self.SPACED:
            ir = self._spaced(src)
            back = b.import_bim(b.to_bim(ir))
            fc = b.column(b.table(back, "Repair cost"), back["relationships"][0]["from_column"])
            self.assertEqual(fc.get("source_column") or fc["name"], src, repr(src))
            again = b.to_bim(back)["model"]["relationships"][0]   # the second export's endpoint
            self.assertEqual(again["fromColumn"], "Area", repr(src))

    def test_tmdl_control_without_boundary_space_still_writes(self):
        for src in ("region2", "re gion", "region.(x)"):
            with tempfile.TemporaryDirectory() as d:
                b.write_tmdl(self._spaced(src), d)
                back = b.import_tmdl(d)
                fc = b.column(b.table(back, "Repair cost"), back["relationships"][0]["from_column"])
                self.assertEqual(fc.get("source_column") or fc["name"], src)

    @staticmethod
    def _shared(order):
        ir = mf.three_state()
        region = b.table(ir, "Region")
        region["columns"] += [{"name": n, "datatype": "string"} for n in ("area", "site", "worker")]
        hs = {"A": {"name": "A", "levels": ["area", "site"]}, "B": {"name": "B", "levels": ["area", "worker"]}}
        region["hierarchies"] = [hs[k] for k in order]
        return ir

    @staticmethod
    def _drill_paths(tds):
        return [p.get("name") for p in ET.fromstring(tds).iter("drill-path")]

    def test_tableau_receipt_never_calls_a_missing_drill_path_native(self):
        for order in ("AB", "BA"):
            ir = self._shared(order)
            items = {i["item"]: i for i in b.receipt(ir, "tableau")["items"]}
            paths = self._drill_paths(b.to_tds(ir))
            self.assertEqual(paths, [order[0]], order)
            for h in "AB":
                it = items["Region hierarchy %s" % h]
                self.assertEqual(it["status"] == "native", h in paths, (order, it))
            left = items["Region hierarchy %s" % order[1]]
            self.assertEqual(left["status"], "blocked")
            self.assertIn("area", left["why"])
            self.assertIn(repr(order[0]), left["why"])

    def test_power_bi_keeps_both_shared_level_hierarchies(self):
        ir = self._shared("AB")
        items = {i["item"]: i["status"] for i in b.receipt(ir, "powerbi")["items"]}
        self.assertEqual((items["Region hierarchy A"], items["Region hierarchy B"]), ("native", "native"))

    def test_disjoint_drill_paths_both_stay_native(self):
        ir = self._shared("AB")
        b.table(ir, "Region")["hierarchies"][1]["levels"] = ["worker", "site"]
        b.table(ir, "Region")["hierarchies"][0]["levels"] = ["area", "region"]
        items = {i["item"]: i["status"] for i in b.receipt(ir, "tableau")["items"]}
        self.assertEqual(sorted(self._drill_paths(b.to_tds(ir))), ["A", "B"])
        self.assertEqual((items["Region hierarchy A"], items["Region hierarchy B"]), ("native", "native"))

    def test_tableau_refuses_a_column_named_like_a_generated_calculation(self):
        ir = mf.three_state()
        calc = b.tableau_measure_name(ir, "Repair cost", "approved_cost")
        b.table(ir, "Repair cost")["columns"].append({"name": calc, "datatype": "string"})
        with self.assertRaisesRegex(ValueError, "Repair cost.%s and Repair cost measure \\[Approved cost\\]" % calc):
            b.to_tds(ir)

    def test_tableau_import_holds_a_column_and_calculation_of_one_name(self):
        ir = mf.three_state()
        calc = b.tableau_measure_name(ir, "Repair cost", "approved_cost")
        b.table(ir, "Repair cost")["columns"].append({"name": "physx", "datatype": "string"})
        tds = b.to_tds(ir)
        for flat in (False, True):
            text = tds.replace("physx", calc)
            if flat:   # without folders, the measure was missing silently
                root = ET.fromstring(text)
                for fc in list(root.iter("folders-common")):
                    root.remove(fc)
                text = ET.tostring(root, encoding="unicode")
            back = b.import_tableau(text)
            held = [u for u in back["inventory"]["unresolved"] if u["item"] == "field [%s]" % calc]
            self.assertEqual(len(held), 1, back["inventory"]["unresolved"])
            col = b.column(b.table(back, "Repair cost"), calc)
            self.assertNotIn("formula", col)
            self.assertNotEqual(col.get("caption"), "Approved cost")
            self.assertNotIn("approved_cost", [m["name"] for t in back["tables"] for m in t["measures"]])
            self.assertEqual(back["relationships"], ir["relationships"])

    def test_tableau_import_without_a_twin_keeps_the_measure(self):
        ir = mf.three_state()
        b.table(ir, "Repair cost")["columns"].append({"name": "physx", "datatype": "string"})
        back = b.import_tableau(b.to_tds(ir))
        self.assertIn("approved_cost", [m["name"] for t in back["tables"] for m in t["measures"]])
        self.assertEqual(back["inventory"]["unresolved"], [])


class C97LeftoversBreakIt(unittest.TestCase):
    """Antigravity's break-it pass on the C97 leftovers patch: C97L-AG-01..04 and the write_pbip note, ported from the
    replay, each with a paired control.
    Written before the fix."""

    @staticmethod
    def _held(back, nm):
        return [u for u in back["inventory"]["unresolved"] if u["item"] == "field [%s]" % nm]

    @staticmethod
    def _metadata_only(ir, phys, target, folders=True, derpy=True):
        """Desktop writes no <column> for a physical column nobody edited: only its metadata record names it."""
        root = ET.fromstring(b.to_tds(ir))
        for col in list(root.findall("column")):
            if col.get("name") == "[%s]" % phys:
                root.remove(col)
        if not folders:
            for fc in list(root.iter("folders-common")):
                root.remove(fc)
        if not derpy:
            for el in root.iter():
                el.attrib.pop("{http://www.tableausoftware.com/xml/user}derpy", None)
        return ET.tostring(root, encoding="unicode").replace(phys, target) if target else ET.tostring(root, encoding="unicode")

    # C97L-AG-01 (P1): a calculation whose name matches a physical column that has only a metadata record
    def test_import_holds_a_calculation_named_like_a_metadata_only_column(self):
        for folders, derpy in ((True, True), (False, True), (False, False)):
            ir = mf.three_state()
            calc = b.tableau_measure_name(ir, "Repair cost", "approved_cost")
            b.table(ir, "Repair cost")["columns"].append({"name": "physx", "datatype": "string"})
            back = b.import_tableau(self._metadata_only(ir, "physx", calc, folders, derpy))   # was a KeyError with folders
            self.assertEqual(len(self._held(back, calc)), 1, (folders, derpy, back["inventory"]["unresolved"]))
            col = b.column(b.table(back, "Repair cost"), calc)
            self.assertNotIn("formula", col)
            self.assertIsNone(col.get("caption"))
            self.assertNotIn(col.get("summarize"), ("sum",))
            self.assertNotIn("approved_cost", [m["name"] for t in back["tables"] for m in t["measures"]])
            self.assertNotIn("Approved cost", [m["name"] for t in back["tables"] for m in t["measures"]])

    def test_import_holds_a_calculated_dimension_named_like_a_metadata_only_column(self):
        ir = mf.three_state()
        cost = b.table(ir, "Repair cost")
        cost["columns"] += [{"name": "physx", "datatype": "string"},
                            {"name": "calc_dim", "datatype": "string", "calc": {"dialect": "tableau", "text": "UPPER([region])"}}]
        back = b.import_tableau(self._metadata_only(ir, "physx", "calc_dim", folders=False))
        self.assertEqual(len(self._held(back, "calc_dim")), 1, back["inventory"]["unresolved"])
        self.assertFalse([c for t in back["tables"] for c in t["columns"] if c["name"] == "calc_dim" and c.get("calc")])

    def test_control_a_metadata_only_column_without_a_twin_keeps_everything(self):
        ir = mf.three_state()
        b.table(ir, "Repair cost")["columns"].append({"name": "physx", "datatype": "string"})
        back = b.import_tableau(self._metadata_only(ir, "physx", None))
        self.assertEqual(back["inventory"]["unresolved"], [])
        self.assertIn("physx", [c["name"] for c in b.table(back, "Repair cost")["columns"]])
        self.assertIn("approved_cost", [m["name"] for t in back["tables"] for m in t["measures"]])

    # C97L-AG-03 (P2): twins that differ only in case, and nameless <column> elements
    def test_import_holds_twins_that_differ_only_in_case(self):
        ir = mf.three_state()
        calc = b.tableau_measure_name(ir, "Repair cost", "approved_cost")
        b.table(ir, "Repair cost")["columns"].append({"name": "physx", "datatype": "string"})
        back = b.import_tableau(b.to_tds(ir).replace("physx", calc.lower()))
        self.assertTrue([u for u in back["inventory"]["unresolved"] if u["item"].startswith("field [")], back["inventory"])
        self.assertNotIn("approved_cost", [m["name"] for t in back["tables"] for m in t["measures"]])
        # two calculations whose names differ only in case
        root = ET.fromstring(b.to_tds(mf.three_state()))
        mcol = next(c for c in root.findall("column") if c.get("name") == "[%s]" % calc)
        twin = ET.fromstring(ET.tostring(mcol))
        twin.set("name", "[%s]" % calc.lower())
        twin.set("caption", "Approved cost twin")
        root.append(twin)
        back = b.import_tableau(ET.tostring(root, encoding="unicode"))
        self.assertTrue([u for u in back["inventory"]["unresolved"] if u["item"].startswith("field [")], back["inventory"])
        ms = [m["name"] for t in back["tables"] for m in t["measures"]]
        self.assertNotIn("Approved cost twin", ms)
        self.assertNotIn("approved_cost", ms)

    def test_import_survives_nameless_columns(self):
        ir = mf.three_state()
        calc = b.tableau_measure_name(ir, "Repair cost", "approved_cost")
        b.table(ir, "Repair cost")["columns"].append({"name": "physx", "datatype": "string"})
        for text in (b.to_tds(ir).replace("physx", calc), b.to_tds(ir)):
            root = ET.fromstring(text)
            ET.SubElement(root, "column", {"datatype": "string"})
            ET.SubElement(root, "column", {"datatype": "string"})
            back = b.import_tableau(ET.tostring(root, encoding="unicode"))   # was TypeError / AttributeError
            nameless = [u for u in back["inventory"]["unresolved"] if u["item"] == "column without a name"]
            self.assertEqual(len(nameless), 2, back["inventory"]["unresolved"])

    def test_control_case_distinct_calculations_both_import(self):
        ir = mf.three_state()
        cost = b.table(ir, "Repair cost")
        cost["measures"].append({"name": "approved_cost_2", "caption": "Approved cost 2", "formula": "sum(Repair cost.cost_cents)"})
        back = b.import_tableau(b.to_tds(ir))
        self.assertEqual([u for u in back["inventory"]["unresolved"] if u["item"].startswith("field [")], [])
        captions = [b.caption(m) for t in back["tables"] for m in t["measures"]]
        self.assertIn("Approved cost 2", captions)

    # C97L-AG-02 (P1) and C97L-AG-04c (P2): drill paths through levels Tableau can't place
    @staticmethod
    def _dax_level_ir():
        ir = mf.three_state()
        reg = b.table(ir, "Region")
        reg["columns"] += [{"name": "dax_tier", "datatype": "string", "calc": {"dialect": "dax", "text": "'Region'[region]"}},
                           {"name": "area", "datatype": "string"}]
        reg["hierarchies"] = [{"name": "H_DAX", "levels": ["dax_tier", "region"]},
                              {"name": "H_VALID", "levels": ["region", "area"]}]
        return ir

    def test_a_drill_path_through_an_unexportable_level_is_blocked_without_collateral(self):
        ir = self._dax_level_ir()
        items = {i["item"]: i for i in b.receipt(ir, "tableau")["items"]}
        self.assertEqual(items["Region hierarchy H_DAX"]["status"], "blocked")
        self.assertIn("dax_tier", items["Region hierarchy H_DAX"]["why"])
        self.assertEqual(items["Region hierarchy H_VALID"]["status"], "native", items["Region hierarchy H_VALID"])
        tds = b.to_tds(ir)
        self.assertEqual([p.get("name") for p in ET.fromstring(tds).iter("drill-path")], ["H_VALID"])
        self.assertNotIn("[dax_tier]", tds)
        back = b.import_tableau(tds)
        self.assertEqual([h["name"] for h in b.table(back, "Region")["hierarchies"]], ["H_VALID"])

    def test_control_power_bi_keeps_a_hierarchy_through_a_dax_column(self):
        ir = self._dax_level_ir()
        items = {i["item"]: i["status"] for i in b.receipt(ir, "powerbi")["items"]}
        self.assertEqual((items["Region hierarchy H_DAX"], items["Region hierarchy H_VALID"]), ("native", "native"))
        bim = next(t for t in b.to_bim(ir)["model"]["tables"] if t["name"] == "Region")
        self.assertEqual([h["name"] for h in bim["hierarchies"]], ["H_DAX", "H_VALID"])
        self.assertIn('hierarchy H_DAX', b.tmdl_files(ir)["tables/Region.tmdl"])

    def test_power_bi_receipt_and_bim_agree_with_tmdl_on_left_out_hierarchies(self):
        ir = mf.three_state()
        reg = b.table(ir, "Region")
        reg["columns"].append({"name": "tab_tier", "datatype": "string", "calc": {"dialect": "tableau", "text": "UPPER([region])"}})
        reg["hierarchies"] = [{"name": "H_TABCALC", "levels": ["tab_tier", "region"]}, {"name": "H_EMPTY", "levels": []}]
        items = {i["item"]: i for i in b.receipt(ir, "powerbi")["items"]}
        bim = next(t for t in b.to_bim(ir)["model"]["tables"] if t["name"] == "Region")
        tmdl = b.tmdl_files(ir)["tables/Region.tmdl"]
        for h in ("H_TABCALC", "H_EMPTY"):
            self.assertEqual(items["Region hierarchy %s" % h]["status"], "blocked", items["Region hierarchy %s" % h])
            self.assertNotIn(h, [x["name"] for x in bim.get("hierarchies", [])])
            self.assertNotIn(h, tmdl)
        self.assertIn("tab_tier", items["Region hierarchy H_TABCALC"]["why"])
        # audience-hidden level
        ir = mf.three_state()
        ir["audience"] = "public"
        reg = b.table(ir, "Region")
        for c in reg["columns"]:
            c.setdefault("derpy", {})["sensitivity"] = "public"
        reg["columns"].append({"name": "secret_area", "datatype": "string", "derpy": {"sensitivity": "internal"}})
        reg["hierarchies"] = [{"name": "H_SECRET", "levels": ["secret_area", "region"]}, {"name": "H_OPEN", "levels": ["region"]}]
        items = {i["item"]: i["status"] for i in b.receipt(ir, "powerbi")["items"]}
        self.assertEqual((items["Region hierarchy H_SECRET"], items["Region hierarchy H_OPEN"]), ("blocked", "native"))
        bim = next(t for t in b.to_bim(ir)["model"]["tables"] if t["name"] == "Region")
        self.assertEqual([h["name"] for h in bim["hierarchies"]], ["H_OPEN"])

    def test_tableau_blocks_drill_paths_it_cannot_read_back(self):
        ir = mf.three_state()
        reg = b.table(ir, "Region")
        reg["columns"] += [{"name": "tab_tier", "datatype": "string", "calc": {"dialect": "tableau", "text": "UPPER([region])"}},
                           {"name": "area", "datatype": "string"}]
        reg["hierarchies"] = [{"name": "H_TAB", "levels": ["tab_tier", "region"]}, {"name": "H_EMPTY", "levels": []},
                              {"name": "H_OK", "levels": ["region", "area"]}]
        items = {i["item"]: i["status"] for i in b.receipt(ir, "tableau")["items"]}
        self.assertEqual((items["Region hierarchy H_TAB"], items["Region hierarchy H_EMPTY"], items["Region hierarchy H_OK"]),
                         ("blocked", "blocked", "native"))
        tds = b.to_tds(ir)
        self.assertEqual([p.get("name") for p in ET.fromstring(tds).iter("drill-path")], ["H_OK"])
        back = b.import_tableau(tds)   # the receipt and the round trip agree
        self.assertEqual([h["name"] for h in b.table(back, "Region")["hierarchies"]], ["H_OK"])
        self.assertFalse([u for u in back["inventory"]["unresolved"] if u["item"].startswith("drill path")])

    # C97L-AG-04a (P2): each clashing field names the path that kept it
    def test_a_multi_clash_names_each_fields_own_path(self):
        ir = mf.three_state()
        reg = b.table(ir, "Region")
        reg["columns"] += [{"name": n, "datatype": "string"} for n in ("area", "site", "worker", "zone")]
        reg["hierarchies"] = [{"name": "PathA", "levels": ["area", "site"]}, {"name": "PathB", "levels": ["worker", "zone"]},
                              {"name": "PathC", "levels": ["area", "worker"]}]
        why = {i["item"]: i for i in b.receipt(ir, "tableau")["items"]}["Region hierarchy PathC"]["why"]
        self.assertRegex(why, r"area is already in drill path 'PathA'")
        self.assertRegex(why, r"worker is already in drill path 'PathB'")

    # C97L-AG-04b (P2): a measure the .tds never writes can't collide
    def test_a_dax_only_measure_does_not_block_a_column_with_its_id(self):
        ir = mf.three_state()
        cost = b.table(ir, "Repair cost")
        cost["measures"].append({"name": "dax_only", "expression": {"dax": "SUM('Repair cost'[paid])"}})
        cid = b.tableau_measure_name(ir, "Repair cost", "dax_only")
        cost["columns"].append({"name": cid, "datatype": "string"})
        self.assertIn("[%s]" % cid, b.to_tds(ir))

    def test_control_a_tableau_expression_measure_still_blocks_its_id(self):
        ir = mf.three_state()
        cost = b.table(ir, "Repair cost")
        cost["measures"].append({"name": "tab_only", "expression": {"tableau": "SUM([paid])"}})
        cid = b.tableau_measure_name(ir, "Repair cost", "tab_only")
        cost["columns"].append({"name": cid, "datatype": "string"})
        with self.assertRaisesRegex(ValueError, "Tableau export refused"):
            b.to_tds(ir)

    # NOTE-PBIP-ATOM: a refused TMDL export leaves nothing behind
    def test_write_pbip_refusal_writes_nothing(self):
        ir = C97Leftovers()._spaced("region ")
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "pbip")
            with self.assertRaisesRegex(ValueError, "TMDL export refused"):
                b.write_pbip(ir, out)
            left = [os.path.join(r, f) for r, _d, fs in os.walk(d) for f in fs]
            self.assertEqual(left, [])


def _r3_aud_ir():
    """C97R3-02's model: internal export of a model with restricted columns, a restricted measure, measures over them,
    a sort-by column, a relationship on restricted keys, and a hold on a restricted column's source attribute."""
    ir = b.new_ir("AudTest", audience="internal")
    ir["tables"] = [
        {"name": "Member", "columns": [
            {"name": "member_id", "datatype": "string", "derpy": {"sensitivity": "internal"}},
            {"name": "ssn", "caption": "Member SSN", "datatype": "string", "derpy": {"sensitivity": "restricted"}},
            {"name": "secret_sort", "caption": "Secret Risk Rank", "datatype": "int64", "derpy": {"sensitivity": "restricted"}},
            {"name": "tier", "datatype": "string", "sort_by": "secret_sort", "derpy": {"sensitivity": "internal"}}],
         "measures": [], "hierarchies": []},
        {"name": "Claim", "columns": [
            {"name": "claim_id", "datatype": "string"},
            {"name": "member_ssn", "caption": "Claim SSN Key", "datatype": "string", "derpy": {"sensitivity": "restricted"}},
            {"name": "paid", "datatype": "decimal", "derpy": {"sensitivity": "internal"}},
            {"name": "secret_cost", "caption": "Secret Rebate", "datatype": "decimal", "derpy": {"sensitivity": "restricted"}},
            {"name": "svc_month", "datatype": "string"}, {"name": "paid_month", "datatype": "string"},
            {"name": "secret_flag", "caption": "Secret Flag", "source_column": "secret_source_attr", "datatype": "string",
             "derpy": {"sensitivity": "restricted"}}],
         "measures": [
            {"name": "secret_m", "caption": "Secret Paid", "formula": "sum(Claim.paid)", "derpy": {"sensitivity": "restricted"}},
            {"name": "leak_col_m", "caption": "Leaked Col Measure", "formula": "sum(Claim.secret_cost)", "derpy": {"sensitivity": "internal"}},
            {"name": "leak_meas_m", "caption": "Leaked Meas Ratio", "formula": "ratio([secret_m], count_rows(Claim))", "derpy": {"sensitivity": "internal"}},
            {"name": "safe_m", "caption": "Safe Paid", "formula": "sum(Claim.paid)",
             "derpy": {"sensitivity": "internal", "holds": 1, "hold_attr": "secret_source_attr"}}],
         "hierarchies": []},
        {"name": "Calendar", "columns": [{"name": "month", "datatype": "string"}], "measures": [], "hierarchies": []}]
    ir["relationships"] = [
        {"from_table": "Claim", "from_column": "member_ssn", "to_table": "Member", "to_column": "ssn", "active": True},
        {"from_table": "Claim", "from_column": "svc_month", "to_table": "Calendar", "to_column": "month", "active": True},
        {"from_table": "Claim", "from_column": "paid_month", "to_table": "Calendar", "to_column": "month", "active": False, "role": "paid month"}]
    ir["holds"] = [{"attr": "secret_source_attr", "code": "H1", "reason": "restricted hold detail", "keys": {"month": "2026-01"}}]
    return ir


def _r3_snow_ir():
    """C97R3-03's multi-fact snowflake: Claim -> Provider -> Clinic, Claim and MemberMonth share Calendar and Member."""
    ir = b.new_ir("SnowStar")
    T = lambda n, cols, ms, rows: {"name": n, "columns": [{"name": c, "datatype": d} for c, d in cols], "measures": ms,
                                   "hierarchies": [], "rows": rows}
    ir["tables"] = [
        T("Claim", [("prov_id", "string"), ("month", "string"), ("member_id", "string"), ("paid", "decimal")],
          [{"name": "paid_sum", "formula": "sum(Claim.paid)"}, {"name": "pmpm", "formula": "ratio([paid_sum], [mm_sum])"}],
          [{"prov_id": "PR1", "month": "2026-01", "member_id": "M1", "paid": 100.0}]),
        T("MemberMonth", [("month", "string"), ("member_id", "string"), ("mm", "int64")], [{"name": "mm_sum", "formula": "sum(MemberMonth.mm)"}],
          [{"month": "2026-01", "member_id": "M1", "mm": 1}]),
        T("Provider", [("prov_id", "string"), ("clinic_id", "string")], [], [{"prov_id": "PR1", "clinic_id": "CL1"}]),
        T("Clinic", [("clinic_id", "string"), ("region", "string")], [], [{"clinic_id": "CL1", "region": "North"}]),
        T("Calendar", [("month", "string")], [], [{"month": "2026-01"}]),
        T("Member", [("member_id", "string")], [], [{"member_id": "M1"}])]
    R = lambda ft, fc, tt, tc: {"from_table": ft, "from_column": fc, "to_table": tt, "to_column": tc, "active": True}
    ir["relationships"] = [R("Claim", "prov_id", "Provider", "prov_id"), R("Provider", "clinic_id", "Clinic", "clinic_id"),
                           R("Claim", "month", "Calendar", "month"), R("Claim", "member_id", "Member", "member_id"),
                           R("MemberMonth", "month", "Calendar", "month"), R("MemberMonth", "member_id", "Member", "member_id")]
    return ir


class C97Round3(unittest.TestCase):
    """C97 round 3 (Antigravity's BI export audit, reproduced on 228d5b7 and on PR 125): written before the fix."""

    def test_01_a_scaled_ratio_keeps_its_scale_everywhere(self):
        ir = b.ir_from_studio(studio_model())
        ce, mm = b.evaluate(ir, "claim_events")["(all)"]["value"], b.evaluate(ir, "mm_any")["(all)"]["value"]
        got = b.evaluate(ir, "per_1000")["(all)"]["value"]
        self.assertAlmostEqual(got, ce * 12000.0 / mm, places=6)
        cap = "Claims per 1,000 member-years"

        def bim_expr(bim):
            return next(m["expression"] for t in bim["model"]["tables"] if t["name"] == "Claim" for m in t["measures"] if m["name"] == cap)
        bim1 = b.to_bim(ir)
        bim2 = b.to_bim(b.import_bim(json.dumps(bim1)))
        self.assertIn("12000", bim_expr(bim1))
        self.assertEqual(bim_expr(bim1), bim_expr(bim2))
        tmp = tempfile.mkdtemp()
        try:
            b.write_tmdl(ir, tmp)
            line = [x for x in b.tmdl_files(b.import_tmdl(tmp))["tables/Claim.tmdl"].splitlines() if x.startswith("\tmeasure '%s' =" % cap)]
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        self.assertTrue(line and "12000" in line[0], line)

        def tab_formula(xml_text):
            for c in ET.fromstring(xml_text).findall("column"):
                if "1,000" in (c.get("caption") or ""):
                    return c.find("calculation").get("formula")
        tds1 = next(iter(b.to_tableau_sources(b.with_split(ir, "multi-fact")).values()))
        tds2 = next(iter(b.to_tableau_sources(b.with_split(b.import_tableau(tds1), "multi-fact")).values()))
        self.assertIn("12000", tab_formula(tds1))
        self.assertIn("12000", tab_formula(tds2))
        self.assertEqual(b.formula_text(b.parse_formula(ir, "ratio([claim_events], [mm_any], 12000)")),
                         "ratio([claim_events], [mm_any], 12000)")
        with self.assertRaises(ValueError):
            b.parse_formula(ir, "ratio([claim_events], [mm_any], -3)")

    def test_02_an_audience_file_names_nothing_it_omits(self):
        ir = _r3_aud_ir()
        tmdl, bim, tds = b.tmdl_files(ir), b.to_bim(ir), b.to_tds(ir)
        text = json.dumps(tmdl) + json.dumps(bim) + tds
        for secret in ("Secret Risk Rank", "Secret Rebate", "Secret Paid", "secret_cost", "member_ssn", "Claim SSN Key",
                       "Member SSN", "restricted hold detail", "Leaked Col Measure", "Leaked Meas Ratio"):
            self.assertNotIn(secret, text)
        self.assertIn("Safe Paid", text)
        for target in ("powerbi", "tableau"):
            st = {i["item"]: i["status"] for i in b.receipt(ir, target)["items"]}
            self.assertNotEqual(st.get("Claim.member_ssn -> Member.ssn"), "native", target)
        self.assertEqual(dax_refs_resolve(tmdl), [])

    def test_03_split_handles_disconnected_tables_and_snowflakes(self):
        ir = b.new_ir("Disc")
        ir["tables"] = [{"name": n, "columns": [{"name": c, "datatype": "int64"}], "measures": [], "hierarchies": []} for n, c in (("A", "x"), ("B", "y"))]
        parts = b.tableau_split(ir)
        self.assertEqual(sorted(t["name"] for p in parts for t in p["tables"]), ["A", "B"])
        self.assertEqual(sorted(t["name"] for t in b.tableau_split(b.with_split(ir, "multi-fact"))[0]["tables"]), ["A", "B"])
        b.to_twb(ir)
        ir = _r3_snow_ir()
        claim_part = next(p for p in b.tableau_split(ir) if any(t["name"] == "Claim" for t in p["tables"]))
        self.assertTrue({"Provider", "Clinic", "Calendar", "Member"} <= {t["name"] for t in claim_part["tables"]})
        self.assertFalse(any(p["name"].endswith("- Provider") for p in b.tableau_split(ir)))
        mf_part = b.tableau_split(b.with_split(ir, "multi-fact"))[0]
        sides = b.mf_ratio_sides(mf_part, next(m for m in b.table(mf_part, "Claim")["measures"] if m["name"] == "pmpm"))
        self.assertNotIn("Clinic", sides[4])
        self.assertNotIn("Provider", sides[4])
        self.assertEqual(b.evaluate(ir, "paid_sum", "Clinic.region")["North"]["value"], 100.0)

    def test_05_tableau_round_trip_keeps_folders_and_calculated_columns(self):
        ir = mf.three_state()
        ir["tables"][0]["columns"][0]["folder"] = "Geo/Regions"
        ir["tables"][0]["columns"][1]["folder"] = "Geo/Plain"
        ir["tables"][0]["hierarchies"] = [{"name": "H1", "levels": ["region"], "folder": "Geo/Regions"}]
        t1 = ir["tables"][1]["name"]
        ir["tables"][1]["columns"] += [
            {"name": "doubled_cost", "caption": "Doubled Cost", "datatype": "double", "calc": {"dialect": "tableau", "text": "[cost] * 2"},
             "summarize": "sum", "folder": "Calc/Extra", "format": "currency:USD:2", "hidden": True},
            {"name": "bucket_dim", "caption": "Bucket Dim", "datatype": "string", "calc": {"dialect": "tableau", "text": 'IF [cost] > 10 THEN "Hi" ELSE "Lo" END'},
             "folder": "Calc/Extra", "hidden": True, "value_labels": {"Hi": "High"}}]
        ir2 = b.import_tableau(b.to_tds(ir))
        t0 = ir["tables"][0]["name"]
        self.assertEqual(b.column(b.table(ir2, t0), ir["tables"][0]["columns"][0]["name"]).get("folder"), "Geo/Regions")
        self.assertEqual(b.column(b.table(ir2, t0), ir["tables"][0]["columns"][1]["name"]).get("folder"), "Geo/Plain")
        self.assertFalse(any(m["name"] in ("Doubled Cost", "doubled_cost") for m in b.table(ir2, t0)["measures"]))
        cols = {c["name"]: c for c in b.table(ir2, t1)["columns"]}
        for n in ("doubled_cost", "bucket_dim"):
            self.assertIn(n, cols)
            self.assertEqual(cols[n].get("folder"), "Calc/Extra")
            self.assertTrue(cols[n].get("hidden"))
            self.assertTrue(cols[n].get("calc"))
        self.assertEqual(cols["bucket_dim"].get("value_labels"), {"Hi": "High"})


def _without(ir, keep):
    """A copy of `ir` holding only the relationships `keep` says yes to (what the export audience's file holds)."""
    out = json.loads(json.dumps(ir, default=str))
    out["relationships"] = [r for r in out["relationships"] if keep(r)]
    return out


class C97Round3Review(unittest.TestCase):
    """PR 130 review (Antigravity PR130-AG-01..06, Codex CB01..03) on e88d178a: written from their replays before the fix."""

    def test_ag01_an_all_member_denominator_keeps_the_scale(self):
        ir = b.ir_from_studio(studio_model())
        claim = b.table(ir, "Claim")
        claim["measures"].append({"name": "per_1000_allmm", "caption": "Per 1000 all", "formula": "ratio([claim_events], [mm_any], 12000)",
                                  "den_all": True})
        self.assertIn("* 12000", b.measure_dax(ir, claim["measures"][-1]))
        self.assertIn("* 12000", b.measure_dax(ir, b._find_measure(ir, "per_1000")[1]))   # control: no den_all

    def test_ag02_scaled_ratios_read_back_from_dax_and_tableau(self):
        ir = b.ir_from_studio(studio_model())
        tree = b.parse_formula(ir, "ratio([claim_events], [mm_any], 12000)")
        self.assertEqual(b.dax_to_formula(ir, b.to_dax(ir, tree)), ("ratio([claim_events], [mm_any], 12000)", "recognized"))
        self.assertEqual(b.dax_to_formula(ir, b.to_dax(ir, b.parse_formula(ir, "ratio([claim_events], [mm_any], 2.5)")))[0],
                         "ratio([claim_events], [mm_any], 2.5)")
        names = {b.tableau_measure_name(ir, t["name"], m["name"]): (b.MEASURE, m["name"]) for t, m in b._all_measures(ir)}
        self.assertEqual(b.tableau_calc_to_formula(ir, b.to_tableau_calc(ir, tree), names),
                         ("ratio([claim_events], [mm_any], 12000)", "recognized"))
        plain = b.parse_formula(ir, "ratio([claim_events], [mm_any])")   # control
        self.assertEqual(b.dax_to_formula(ir, b.to_dax(ir, plain))[0], "ratio([claim_events], [mm_any])")
        self.assertEqual(b.tableau_calc_to_formula(ir, b.to_tableau_calc(ir, plain), names)[0], "ratio([claim_events], [mm_any])")
        # a product that isn't a scale stays opaque
        self.assertIsNone(b.dax_to_formula(ir, "DIVIDE(CONVERT(([Claim events] + 0) * [Claim events], DOUBLE), CONVERT([mm_any], DOUBLE))")[0])

    def test_ag05_a_scale_is_finite(self):
        ir = b.ir_from_studio(studio_model())
        with self.assertRaises(ValueError):
            b.parse_formula(ir, "ratio([claim_events], [mm_any], %s)" % ("9" * 400))

    def test_ag03_the_receipt_blocks_what_the_file_leaves_out(self):
        ir = _r3_aud_ir()
        for target in ("powerbi", "tableau"):
            st = {i["item"]: i["status"] for i in b.receipt(ir, target)["items"]}
            for m in ("Claim.[Leaked Col Measure]", "Claim.[Leaked Meas Ratio]"):
                self.assertEqual(st.get(m), "blocked", (target, m))
            self.assertEqual(st.get("Claim.[Safe Paid]"), "native", target)   # control

    def test_cb02_a_row_count_never_names_a_left_out_column(self):
        ir = _r3_aud_ir()
        claim = b.table(ir, "Claim")
        claim["columns"].insert(0, {"name": "secret_key", "caption": "Secret Key", "datatype": "string", "derpy": {"sensitivity": "restricted"}})
        claim["measures"].append({"name": "events", "caption": "Events", "formula": "count_rows(Claim)"})
        ir["tables"].append({"name": "Secret", "columns": [{"name": "only", "caption": "Only Secret", "datatype": "string",
                                                             "derpy": {"sensitivity": "restricted"}}],
                             "measures": [{"name": "secret_rows", "caption": "Secret Rows", "formula": "count_rows(Secret)"}], "hierarchies": []})
        text = "".join(b.to_tableau_sources(ir).values())
        self.assertIn("Events", text)
        for secret in ("secret_key", "Secret Key", "Only Secret", "Secret Rows"):
            self.assertNotIn(secret, text)
        st = {i["item"]: i["status"] for i in b.receipt(ir, "tableau")["items"]}
        self.assertEqual(st.get("Secret.[Secret Rows]"), "blocked")

    def test_ag04_graph_helpers_read_the_files_relationships(self):
        """Every graph helper answers on the audience's model as it does on a model without the left-out relationship."""
        ir = _r3_snow_ir()
        b.column(b.table(ir, "Claim"), "member_id")["derpy"] = {"sensitivity": "restricted"}
        ir["tables"][0]["measures"].append({"name": "pmpm_all", "formula": "ratio([paid_sum], [mm_sum])", "den_all": True})
        cut = _without(ir, lambda r: not (r["from_table"] == "Claim" and r["to_table"] == "Member"))
        self.assertEqual(len(b.visible_relationships(ir)), len(cut["relationships"]))
        self.assertEqual(b.is_tree(ir), b.is_tree(cut))
        self.assertEqual(b._facts(ir), b._facts(cut))
        self.assertEqual(b._reach(ir, ["Claim"]), b._reach(cut, ["Claim"]))
        self.assertEqual(sorted(sorted(t["name"] for t in p["tables"]) for p in b.tableau_split(ir)),
                         sorted(sorted(t["name"] for t in p["tables"]) for p in b.tableau_split(cut)))
        for name in ("pmpm", "pmpm_all"):
            m = b._find_measure(ir, name)[1]
            self.assertEqual(b.chasm_tables(ir, m), b.chasm_tables(cut, m), name)
            self.assertEqual(b.measure_dax(ir, m), b.measure_dax(cut, m), name)
            self.assertEqual(b.unplaced_dims(ir, m), b.unplaced_dims(cut, m), name)
        mf_ir, mf_cut = (b.tableau_split(b.with_split(x, "multi-fact"))[0] for x in (ir, cut))
        pm = lambda x: next(m for m in b.table(x, "Claim")["measures"] if m["name"] == "pmpm")
        self.assertEqual(b.mf_ratio_sides(mf_ir, pm(mf_ir)), b.mf_ratio_sides(mf_cut, pm(mf_cut)))
        # two tables whose only relationship is on restricted keys: no Tableau source holds both without a relationship
        ir2 = _r3_aud_ir()
        ir2["tables"] = [t for t in ir2["tables"] if t["name"] in ("Claim", "Member")]
        ir2["relationships"] = ir2["relationships"][:1]
        self.assertFalse(b.is_tree(ir2))
        for p in b.tableau_split(ir2):
            self.assertEqual(len(p["tables"]), 1, [t["name"] for t in p["tables"]])

    def test_ag06_cycles_standalone_tables_held_measures_and_hierarchies(self):
        ir = b.new_ir("Emp")
        ir["tables"] = [{"name": "Emp", "columns": [{"name": "id", "datatype": "string"}, {"name": "mgr_id", "datatype": "string"}],
                         "measures": [{"name": "n", "formula": "count_rows(Emp)"}], "hierarchies": []},
                        {"name": "Dept", "columns": [{"name": "d", "datatype": "string"}], "measures": [], "hierarchies": []}]
        ir["relationships"] = [{"from_table": "Emp", "from_column": "mgr_id", "to_table": "Emp", "to_column": "id", "active": True}]
        self.assertEqual(b._facts(ir), ["Emp"])
        b.to_twb(ir)                                   # StopIteration before
        st = {i["item"]: (i["status"], i["why"]) for i in b.receipt(ir, "tableau")["items"]}
        self.assertEqual(st.get("Dept", ("",))[0], "blocked", st)   # the standalone table is named, not dropped in silence
        ir = _r3_aud_ir()
        claim = b.table(ir, "Claim")
        claim["measures"].append({"name": "held_secret", "caption": "Held Secret", "formula": "sum(Claim.paid)",
                                  "derpy": {"sensitivity": "restricted", "holds": 1, "hold_attr": "secret_chain"}})
        ir["holds"].append({"attr": "secret_chain", "code": "H9", "reason": "chain secret reason", "keys": {"month": "2026-01"}})
        self.assertNotIn("secret_chain", json.dumps(b.holds_table(ir)))
        b.table(ir, "Member")["hierarchies"] = [{"name": "Tier > SSN", "levels": ["tier", "ssn"]},
                                                {"name": "Tier only", "levels": ["tier"]}]
        for target in ("powerbi", "tableau"):
            st = {i["item"]: i["status"] for i in b.receipt(ir, target)["items"]}
            self.assertEqual(st.get("Member hierarchy Tier > SSN"), "blocked", target)
            self.assertEqual(st.get("Member hierarchy Tier only"), "native", target)   # control

    def test_cb03_a_shared_source_takes_one_sensitivity_in_any_order(self):
        rnd = C97Round5("test_holds_stay_on_their_kind")
        conn, sl = rnd._store([("m_public", "claim", "amount", "measure", "sum"), ("m_restricted", "claim", "amount", "measure", "sum")],
                              [("claim:1", "amount", "10")], [("amount", "decimal")])
        exp = sl.export_model(conn, rnd.AT, audience="restricted")
        for f in exp["fields"]:
            f["sensitivity"] = {"m_public": "public", "m_restricted": "restricted"}.get(f["field"], f["sensitivity"])
        seen = []
        for order in (1, -1):
            e = dict(exp, fields=sorted(exp["fields"], key=lambda f: f["field"])[::order])
            ir = b.ir_from_semantic(e, audience="public")
            t = b.table(ir, "claim")
            seen.append(([c["name"] for c in b.visible_columns(ir, t)], [m["name"] for m in b.visible_measures(ir, t)]))
        self.assertEqual(seen[0], seen[1])
        self.assertNotIn("m_restricted", seen[0][1])


    def test_r2_ag01_multi_fact_reads_the_files_relationships(self):
        """PR130-R2-AG-01 (Antigravity, e5161959): multi_fact_part kept the raw relationships while _facts dropped a
        table only a restricted relationship reached, so to_twb raised KeyError 'no table Member'."""
        ir = _r3_snow_ir()
        b.column(b.table(ir, "Claim"), "member_id")["derpy"] = {"sensitivity": "restricted"}
        b.column(b.table(ir, "MemberMonth"), "member_id")["derpy"] = {"sensitivity": "restricted"}
        mf_ir = b.with_split(ir, "multi-fact")
        part = b.tableau_split(mf_ir)[0]
        names = {t["name"] for t in part["tables"]}
        self.assertTrue(all(r["from_table"] in names and r["to_table"] in names for r in part["relationships"]))
        b.to_twb(mf_ir)
        st = {i["item"]: i["status"] for i in b.receipt(mf_ir, "tableau")["items"]}
        self.assertEqual(st.get("Member"), "blocked")   # R2-AG-04: left out of the multi-fact source, and said so

    def test_r2_ag03_a_small_scale_round_trips(self):
        """PR130-R2-AG-03 (Antigravity): ratio(a, b, 0.00001) printed as 1e-05, which parse_formula refused."""
        ir = b.ir_from_studio(studio_model())
        for sc in ("0.00001", "2.5", "12000", "0.0000000000000001", "1234.5678"):   # + PR130-R3-AG-02
            f = "ratio([claim_events], [mm_any], %s)" % sc
            tree = b.parse_formula(ir, f)
            self.assertEqual(b.formula_text(tree), f)
            self.assertEqual(b.formula_text(b.parse_formula(ir, b.formula_text(tree))), f)
            self.assertEqual(b.dax_to_formula(ir, b.to_dax(ir, tree))[0], f)
            names = {b.tableau_measure_name(ir, t["name"], m["name"]): (b.MEASURE, m["name"]) for t, m in b._all_measures(ir)}
            self.assertEqual(b.tableau_calc_to_formula(ir, b.to_tableau_calc(ir, tree), names)[0], f)
            self.assertNotIn("e-", b.to_dax(ir, tree))

    def test_r2_ag04_the_note_says_which_column_a_measure_sums(self):
        """PR130-R2-AG-04 (Antigravity): with a public dimension on the attribute, the measures sum the dimension's
        column, so 'the column takes the narrowest' was untrue."""
        rnd = C97Round5("test_holds_stay_on_their_kind")
        conn, sl = rnd._store([("amount_dim", "claim", "amount", "dimension"), ("m_public", "claim", "amount", "measure", "sum"),
                               ("m_restricted", "claim", "amount", "measure", "sum")],
                              [("claim:1", "amount", "10")], [("amount", "decimal")])
        exp = sl.export_model(conn, rnd.AT, audience="restricted")
        for f in exp["fields"]:
            f["sensitivity"] = {"amount_dim": "public", "m_public": "public", "m_restricted": "restricted"}.get(f["field"], f["sensitivity"])
        ir = b.ir_from_semantic(exp, audience="public")
        notes = [u["why"] for u in ir["inventory"]["unresolved"] if "sensitivit" in u["why"]]
        self.assertTrue(notes)
        self.assertFalse(any("takes the narrowest" in n for n in notes), notes)
        self.assertTrue(any("amount_dim" in n for n in notes), notes)

    def test_c118_f01_tmdl_multiline_dax_and_same_line_m_source(self):
        """C118-F01: parse_tmdl preserves multi-line DAX starting on the '=' line and same-line `source = let`."""
        tmdl = (
            "table fct_sales\n"
            "\tcolumn amount\n\t\tdataType: double\n\t\tsourceColumn: amount\n\n"
            "\tmeasure 'Net Margin' = DIVIDE(\n"
            "\t\tSUM(fct_sales[amount]),\n"
            "\t\tCOUNTROWS(fct_sales)\n"
            "\t)\n"
            "\t\tformatString: 0.0%\n\n"
            "\tpartition fct_sales = m\n\t\tmode: import\n"
            "\t\tsource = let\n\t\t\tSource = 1\n\t\tin\n\t\t\tSource\n"
        )
        parsed = b.parse_tmdl(tmdl)["model"]["tables"][0]
        m = parsed["measures"][0]
        self.assertIn("COUNTROWS(fct_sales)", m["expression"])
        self.assertEqual(m.get("formatString"), "0.0%")
        self.assertIn("Source = 1", parsed["partitions"][0]["source"]["expression"])

    def test_c118_f01_tmdl_bare_dax_words_blank_continuations_and_genuine_ishidden(self):
        """C118 v2: bare DAX words (RETURN/Total), blank lines after 'DIVIDE(', and genuine isHidden flags."""
        tmdl = (
            "table Sales\n"
            "\tcolumn Amount\n\t\tdataType: double\n\t\tsourceColumn: Amount\n\n"
            "\tmeasure Margin = VAR Total = SUM(Sales[Amount])\n"
            "\t\tRETURN\n"
            "\t\tTotal\n"
            "\t\tlineageTag: 11111111-1111-1111-1111-111111111111\n\n"
            "\tmeasure BlankDivide = DIVIDE(\n"
            "\n"
            "\t\tSUM(Sales[Amount]),\n"
            "\t\tCOUNTROWS(Sales)\n"
            "\t)\n"
            "\t\tlineageTag: 22222222-2222-2222-2222-222222222222\n\n"
            "\tmeasure HiddenMargin = VAR Total = SUM(Sales[Amount])\n"
            "\t\tRETURN\n"
            "\t\tTotal\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 33333333-3333-3333-3333-333333333333\n\n"
            "\tmeasure SimpleWithBlank = SUM(Sales[Amount])\n"
            "\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 44444444-4444-4444-4444-444444444444\n"
        )
        ms = {m["name"]: m for m in b.parse_tmdl(tmdl)["model"]["tables"][0]["measures"]}
        self.assertEqual(ms["Margin"]["expression"], "VAR Total = SUM(Sales[Amount])\nRETURN\nTotal")
        self.assertNotIn("RETURN", ms["Margin"])
        self.assertNotIn("Total", ms["Margin"])
        self.assertEqual(ms["Margin"]["lineageTag"], "11111111-1111-1111-1111-111111111111")
        self.assertIn("SUM(Sales[Amount]),", ms["BlankDivide"]["expression"])
        self.assertIn("COUNTROWS(Sales)", ms["BlankDivide"]["expression"])
        self.assertEqual(ms["BlankDivide"]["lineageTag"], "22222222-2222-2222-2222-222222222222")
        self.assertEqual(ms["HiddenMargin"]["expression"], "VAR Total = SUM(Sales[Amount])\nRETURN\nTotal")
        self.assertTrue(ms["HiddenMargin"].get("isHidden"))
        self.assertEqual(ms["HiddenMargin"]["lineageTag"], "33333333-3333-3333-3333-333333333333")
        self.assertEqual(ms["SimpleWithBlank"]["expression"], "SUM(Sales[Amount])")
        self.assertTrue(ms["SimpleWithBlank"].get("isHidden"))

    def test_c118_v3_tmdl_bare_flag_in_dax_never_flips_visibility(self):
        """C118 v3: bare TMDL flag words inside incomplete DAX never truncate expression or flip isHidden."""
        tmdl = (
            "table Sales\n"
            "\tcolumn Amount\n\t\tdataType: double\n\t\tsourceColumn: Amount\n\n"
            "\tmeasure FlagMulti = VAR isHidden = 1\n"
            "\t\tRETURN\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 11111111-1111-1111-1111-111111111111\n\n"
            "\tmeasure FlagFirst = VAR isHidden = 1 RETURN\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 22222222-2222-2222-2222-222222222222\n\n"
            "\tmeasure FlagAndHidden = VAR isHidden = 1\n"
            "\t\tRETURN\n"
            "\t\tisHidden\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 33333333-3333-3333-3333-333333333333\n\n"
            "\tmeasure FlagInParen = IF(\n"
            "\t\tTRUE(),\n"
            "\t\tisHidden\n"
            "\t\t)\n"
            "\t\tlineageTag: 44444444-4444-4444-4444-444444444444\n\n"
            "\tmeasure FlagAfterComment = VAR isHidden = 1\n"
            "\t\tRETURN\n"
            "\t\t/* return var */\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 55555555-5555-5555-5555-555555555555\n\n"
            "\tmeasure FlagAfterOp = VAR isHidden = 1\n"
            "\t\tRETURN\n"
            "\t\t1 +\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 66666666-6666-6666-6666-666666666666\n\n"
            "\tmeasure StringReturnHidden = \"RETURN\"\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 77777777-7777-7777-7777-777777777777\n\n"
            "\tmeasure FlagAfterPow = VAR isHidden = 2 RETURN 3 ^\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 88888888-8888-8888-8888-888888888888\n\n"
            "\tmeasure FlagAfterPowComment = VAR isHidden = 2 RETURN 3 ^ // exponent\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 99999999-9999-9999-9999-999999999999\n\n"
            "\tmeasure FlagCompletePowCtrl = VAR isHidden = 2 RETURN 3\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa\n\n"
            "\tmeasure FlagInBrace = 1 IN {\n"
            "\t\tisHidden\n"
            "\t\t}\n"
            "\t\tlineageTag: bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb\n\n"
            "\tmeasure FlagInBlockComment = 1 + /* note\n"
            "\t\tisHidden\n"
            "\t\t*/ 2\n"
            "\t\tlineageTag: cccccccc-cccc-cccc-cccc-cccccccccccc\n\n"
            "\tmeasure BrkOpenParen = [Profit (est.]\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: dddddddd-dddd-dddd-dddd-dddddddddddd\n\n"
            "\tmeasure BrkApostrophe = [Bob's Sales]\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee\n\n"
            "\tmeasure BrkSlashComment = [Sales // net]\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: ffffffff-ffff-ffff-ffff-ffffffffffff\n\n"
            "\tmeasure BrkEscapedClose = [Profit ]] (est.]\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 10101010-1010-1010-1010-101010101010\n\n"
            "\tmeasure BrkUnclosedEsc = [Profit ]]\n"
            "\t\tisHidden\n"
            "\t\tlineageTag: 20202020-2020-2020-2020-202020202020\n"
        )
        ms = {m["name"]: m for m in b.parse_tmdl(tmdl)["model"]["tables"][0]["measures"]}
        self.assertEqual(ms["FlagMulti"]["expression"], "VAR isHidden = 1\nRETURN\nisHidden")
        self.assertFalse(ms["FlagMulti"].get("isHidden"))
        self.assertEqual(ms["FlagMulti"]["lineageTag"], "11111111-1111-1111-1111-111111111111")

        self.assertEqual(ms["FlagFirst"]["expression"], "VAR isHidden = 1 RETURN\nisHidden")
        self.assertFalse(ms["FlagFirst"].get("isHidden"))
        self.assertEqual(ms["FlagFirst"]["lineageTag"], "22222222-2222-2222-2222-222222222222")

        self.assertEqual(ms["FlagAndHidden"]["expression"], "VAR isHidden = 1\nRETURN\nisHidden")
        self.assertTrue(ms["FlagAndHidden"].get("isHidden"))
        self.assertEqual(ms["FlagAndHidden"]["lineageTag"], "33333333-3333-3333-3333-333333333333")

        self.assertEqual(ms["FlagInParen"]["expression"], "IF(\nTRUE(),\nisHidden\n)")
        self.assertFalse(ms["FlagInParen"].get("isHidden"))

        self.assertIn("isHidden", ms["FlagAfterComment"]["expression"])
        self.assertFalse(ms["FlagAfterComment"].get("isHidden"))

        self.assertEqual(ms["FlagAfterOp"]["expression"], "VAR isHidden = 1\nRETURN\n1 +\nisHidden")
        self.assertFalse(ms["FlagAfterOp"].get("isHidden"))

        self.assertEqual(ms["StringReturnHidden"]["expression"], '"RETURN"')
        self.assertTrue(ms["StringReturnHidden"].get("isHidden"))

        self.assertEqual(ms["FlagAfterPow"]["expression"], "VAR isHidden = 2 RETURN 3 ^\nisHidden")
        self.assertFalse(ms["FlagAfterPow"].get("isHidden"))
        self.assertEqual(ms["FlagAfterPow"]["lineageTag"], "88888888-8888-8888-8888-888888888888")

        self.assertEqual(ms["FlagAfterPowComment"]["expression"], "VAR isHidden = 2 RETURN 3 ^ // exponent\nisHidden")
        self.assertFalse(ms["FlagAfterPowComment"].get("isHidden"))
        self.assertEqual(ms["FlagAfterPowComment"]["lineageTag"], "99999999-9999-9999-9999-999999999999")

        self.assertEqual(ms["FlagCompletePowCtrl"]["expression"], "VAR isHidden = 2 RETURN 3")
        self.assertTrue(ms["FlagCompletePowCtrl"].get("isHidden"))
        self.assertEqual(ms["FlagCompletePowCtrl"]["lineageTag"], "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")

        self.assertEqual(ms["FlagInBrace"]["expression"], "1 IN {\nisHidden\n}")
        self.assertFalse(ms["FlagInBrace"].get("isHidden"))

        self.assertEqual(ms["FlagInBlockComment"]["expression"], "1 + /* note\nisHidden\n*/ 2")
        self.assertFalse(ms["FlagInBlockComment"].get("isHidden"))

        for mname, exp_expr in [
            ("BrkOpenParen", "[Profit (est.]"),
            ("BrkApostrophe", "[Bob's Sales]"),
            ("BrkSlashComment", "[Sales // net]"),
            ("BrkEscapedClose", "[Profit ]] (est.]"),
        ]:
            self.assertEqual(ms[mname]["expression"], exp_expr, mname)
            self.assertTrue(ms[mname].get("isHidden"), mname)
        self.assertEqual(ms["BrkUnclosedEsc"]["expression"], "[Profit ]]\nisHidden")
        self.assertFalse(ms["BrkUnclosedEsc"].get("isHidden"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
