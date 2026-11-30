# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for bi_roundtrip (DRAFT). Run: python test_bi_roundtrip.py

Standard library only for the core checks. Three optional checks run Microsoft's and Tableau's own validators
when they're available (each is skipped, and says so, otherwise):
  DERPY_TOMCHECK=path/to/tomcheck(.dll)     tools/bi-check/tomcheck, built with dotnet 8 (TOM loads and validates)
  DERPY_TWB_XSD=path/to/tableau-document-schemas/schemas   (lxml; Tableau's published workbook XSD)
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
            self.assertTrue(os.path.exists(os.path.join(tmp, "pbi", "data", "claim.csv")))
        finally:
            shutil.rmtree(tmp)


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
    def test_tableau_xsd(self):
        import twb_xsd_check as x
        schema, _ = x.load_schema(os.environ["DERPY_TWB_XSD"])
        for name, ir in self.irs.items():
            for fn, text in list(b.to_tableau_sources(ir).items()) + [(name + ".twb", b.to_twb(ir))]:
                p = os.path.join(self.tmp, fn)
                open(p, "w", encoding="utf-8").write(text)
                ok, errs = x.check(schema, p)
                self.assertTrue(ok, "%s %s %s" % (name, fn, errs))
        ok, errs = x.check(schema, os.path.join(FIX, "foreign_orchard.tds"))
        self.assertTrue(ok, errs)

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
