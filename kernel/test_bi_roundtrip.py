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
import json
import os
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
    h = open(STUDIO, encoding="utf-8").read()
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

    def test_bim(self):
        ir2 = b.import_bim(json.dumps(b.to_bim(self.ir)))
        self.assertEqual(b.diff(self.c0, b.canonical(ir2)), [])
        self.assertEqual(ir2["holds"], self.ir["holds"])

    def test_tmdl(self):
        b.write_tmdl(self.ir, os.path.join(self.tmp, "def"))
        ir2 = b.import_tmdl(os.path.join(self.tmp, "def"))
        self.assertEqual(b.diff(self.c0, b.canonical(ir2)), [])
        self.assertEqual(ir2["holds"], self.ir["holds"])

    def test_tds(self):
        ir2 = b.import_tableau(b.to_tds(self.ir))
        self.assertEqual(b.diff(self.c0, b.canonical(ir2)), [])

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


class Imports(unittest.TestCase):
    def test_power_bi_inventory(self):
        ir = b.import_bim(open(os.path.join(FIX, "foreign_orchard.bim")).read(), "foreign_orchard.bim")
        inv = ir["inventory"]
        self.assertEqual(sorted(o["why"].split(":")[1].strip() for o in inv["opaque"]),
                         ["filter-context change (CALCULATE)", "time intelligence"])
        self.assertEqual(len(inv["unresolved"]), 2)   # Margin % reads a missing column; r4 names a missing table
        rec = [r for r in inv["recognized"] if r.startswith("measure")]
        self.assertEqual(len(rec), 3)
        self.assertIn("ratio([Total Sales], [Orders])", " ".join(rec))
        sales = b.table(ir, "Sales")
        self.assertEqual(b.column(sales, "Amount")["format"], "currency:USD:2")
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
            expr = open(os.path.join(folder["semantic_model"], "definition", "expressions.tmdl")).read()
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
        for ir in (self.fx, self.ir, b.import_bim(open(os.path.join(FIX, "foreign_orchard.bim")).read())):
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
        self.assertIn("Habitat 449", note)
        self.assertIn("kernel tests only", note)


def _m(ir, name):
    return b._find_measure(ir, name)[1]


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
            for stmt in open(os.path.join(tmp, "derpy_gather.sql")).read().split(";\n"):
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
        self.assertIn('"synthetic": true', b.tmdl_files(syn)["model.tmdl"])

    def test_structure_only(self):
        syn = b.synthetic_rows(mf.three_state(), None, rows_per_fact=40, effort=0)
        self.assertEqual({r["region"] for r in b.table(syn, "Region")["rows"]}, {"CED", "FIR", "BIR"})   # value meanings seed keys


class External(unittest.TestCase):
    """Microsoft's and Tableau's own validators, when available."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.irs = {"three_state": mf.three_state(), "studio": b.ir_from_studio(studio_model()),
                    "orchard_bim": b.import_bim(open(os.path.join(FIX, "foreign_orchard.bim")).read()),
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
            open(d + ".bim", "w").write(json.dumps(b.to_bim(ir)))
            self.assertEqual(self._tom(d + ".bim")["errors"], [], name)

    @unittest.skipUnless(os.environ.get("DERPY_TOMCHECK"), "set DERPY_TOMCHECK to run Microsoft's TOM")
    def test_import_tmdl_written_by_microsoft(self):
        ir = mf.three_state()
        p = os.path.join(self.tmp, "m.bim")
        open(p, "w").write(json.dumps(b.to_bim(ir)))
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
                open(p, "w", encoding="utf-8").write(text)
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
