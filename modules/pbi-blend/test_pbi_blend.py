# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for P1, metadata on your database for Power BI (DRAFT). Every check has a known-bad input it must
reject.

  python -m unittest test_pbi_blend -v        (from modules/pbi-blend)

SQLite checks always run. Postgres checks run when a server is reachable (DERPY_PG_URL, as in modules/bi-blend).
Microsoft's own checks run when they're set up: DERPY_TOMCHECK (tools/bi-check/tomcheck, the Tabular Object Model
loads and validates the model) and DERPY_PBIR_SCHEMAS (a clone of microsoft/json-schemas).
"""
import glob
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pbi_blend as pb  # noqa: E402

blend, dbc, b = pb.blend, pb.dbc, pb.b
sys.path.insert(0, pb.BLEND)
import demo_warehouse as dw  # noqa: E402

TOOLS = os.path.join(HERE, "..", "..", "tools", "bi-check")
PG = os.environ.get("DERPY_PG_URL", "postgresql://postgres@localhost:55432/warehouse")
ROLE = "Paid amount (settled) by paid month"
WITNESS = [("paid", "dim_payer.payer_code"), ("pmpm", "dim_payer.payer_code"), ("paid", "dim_month.cal_year"),
           (ROLE, "dim_month.cal_year")]


def pg_up():
    try:
        return subprocess.run(["psql", "-X", "-d", PG, "-c", "select 1"], capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def read_model(out):
    sm = glob.glob(os.path.join(out, "*.SemanticModel", "definition"))[0]
    return {os.path.relpath(p, sm).replace(os.sep, "/"): text(p)
            for p in glob.glob(os.path.join(sm, "**", "*.tmdl"), recursive=True)}


def text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def tom(folder):
    exe = os.environ.get("DERPY_TOMCHECK")
    cmd = ["dotnet", exe, folder] if exe.endswith(".dll") else [exe, folder]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode not in (0, 1) or not p.stdout.strip():
        raise AssertionError(p.stderr)
    return json.loads(p.stdout)


class ModelReferences(unittest.TestCase):
    def test_c97_11_holds_references_use_declared_names(self):
        fixture = os.path.join(HERE, "..", "..", "kernel", "fixtures", "bi", "three_state.json")
        ir = json.loads(text(fixture))
        ir["tables"].append(dict(ir["tables"][0], name="derpy holds"))
        self.assertTrue(ir["holds"])
        for holds in (ir["holds"], []):
            ir["holds"] = holds
            files = pb.tmdl_files(ir, {"kind": "sqlite"}, "import")
            names = [t["name"] for t in ir["tables"]] + (["DERPY Holds"] if holds else [])
            model = files["model.tmdl"]
            self.assertEqual(json.loads(model.split("PBI_QueryOrder = ")[1].splitlines()[0]), names)
            self.assertEqual(re.findall(r"^ref table (.+)$", model, re.M), [b._q(n) for n in names])
            if holds:
                self.assertNotIn("tables/DERPY Holds.tmdl", files)
                self.assertIn("table 'DERPY Holds'", files["tables/%s.tmdl" % b._table_files(ir)["DERPY Holds"]].splitlines())


class C97Round3(unittest.TestCase):
    """C97R3-02 (Antigravity): role_measures' USERELATIONSHIP measures carried no sensitivity, so a restricted measure's
    role copy (or one over restricted keys) went out to an internal file."""

    def test_a_role_measure_is_no_wider_than_its_measure_and_keys(self):
        ir = b.new_ir("Roles", audience="internal")
        ir["tables"] = [
            {"name": "Claim", "columns": [{"name": "paid", "datatype": "decimal"}, {"name": "svc_month", "datatype": "string"},
                                          {"name": "paid_month", "datatype": "string"},
                                          {"name": "secret_month", "datatype": "string", "derpy": {"sensitivity": "restricted"}}],
             "measures": [{"name": "secret_m", "caption": "Secret Paid", "formula": "sum(Claim.paid)", "derpy": {"sensitivity": "restricted"}},
                          {"name": "open_m", "caption": "Open Paid", "formula": "sum(Claim.paid)"}], "hierarchies": []},
            {"name": "Calendar", "columns": [{"name": "month", "datatype": "string"}], "measures": [], "hierarchies": []}]
        R = lambda fc, active, role: {"from_table": "Claim", "from_column": fc, "to_table": "Calendar", "to_column": "month",
                                      "active": active, "role": role}
        ir["relationships"] = [R("svc_month", True, None), R("paid_month", False, "paid month"), R("secret_month", False, "secret month")]
        pb.role_measures(ir)
        text = b.tmdl_files(ir)["tables/Claim.tmdl"]
        self.assertNotIn("Secret Paid", text)
        self.assertNotIn("secret month", text)
        self.assertIn("measure 'Open Paid by paid month' =", text)

    def test_a_role_measure_follows_its_measure_through_every_reference(self):
        """PR 130 review (Codex CB01, Antigravity PR130-AG-03): a measure over a restricted column, or a ratio over a
        restricted measure, is left out of an internal file; its role copy went out anyway, naming the omitted measure."""
        def model(audience):
            ir = b.new_ir("Roles", audience=audience)
            ir["tables"] = [
                {"name": "Claim", "columns": [{"name": "paid", "datatype": "decimal", "derpy": {"sensitivity": "restricted"}},
                                              {"name": "cost", "datatype": "decimal"}, {"name": "svc_month", "datatype": "string"},
                                              {"name": "paid_month", "datatype": "string"}],
                 "measures": [{"name": "open_m", "caption": "Open Paid", "formula": "sum(Claim.paid)"},
                              {"name": "secret_m", "caption": "Secret Cost", "formula": "sum(Claim.cost)", "derpy": {"sensitivity": "restricted"}},
                              {"name": "ratio_m", "caption": "Cost Ratio", "formula": "ratio([secret_m], count_rows(Claim))"},
                              {"name": "cost_m", "caption": "Cost", "formula": "sum(Claim.cost)"}], "hierarchies": []},
                {"name": "Calendar", "columns": [{"name": "month", "datatype": "string"}], "measures": [], "hierarchies": []}]
            ir["relationships"] = [{"from_table": "Claim", "from_column": "svc_month", "to_table": "Calendar", "to_column": "month", "active": True},
                                   {"from_table": "Claim", "from_column": "paid_month", "to_table": "Calendar", "to_column": "month",
                                    "active": False, "role": "paid month"}]
            pb.role_measures(ir)
            return b.tmdl_files(ir)["tables/Claim.tmdl"]
        text = model("internal")
        for gone in ("Open Paid", "Cost Ratio", "Secret Cost"):
            self.assertNotIn(gone, text)
        self.assertIn("measure 'Cost by paid month' =", text)            # control
        text = model("restricted")
        for kept in ("Open Paid by paid month", "Cost Ratio by paid month"):   # the restricted file keeps both
            self.assertIn("measure '%s' =" % kept, text)


class C97Round2(unittest.TestCase):
    """C97R2-13 (Antigravity, master 228d5b77): written from its replay before the fix."""

    def test_parameters_escape_like_every_m_literal(self):
        text = pb.parameters_tmdl({"kind": "postgres", "server": "db", "dbname": "x"}, server='evil"\n\tannotation Injected = true\n//')
        self.assertNotIn("\n\tannotation Injected", text)
        self.assertEqual(len([l for l in text.split("\n") if l.startswith("expression ")]), 2)

    def _ir(self):
        ir = b.new_ir("DotModel")
        ir["tables"] = [
            {"name": "Sales", "source": {"kind": "m", "db_table": "sales", "m": "let\n    Source = 1,\ntable fake = 2\nin\n    Source"},
             "columns": [{"name": "member_id", "caption": "member.id", "source_column": "member_id", "datatype": "string"}],
             "measures": [], "hierarchies": []},
            {"name": "Dim", "source": {"kind": "m", "db_table": "dim", "m": "let x = 1 in x"},
             "columns": [{"name": "member_id", "caption": "member.id", "source_column": "member_id", "datatype": "string"}],
             "measures": [], "hierarchies": []}]
        ir["relationships"] = [{"from_table": "Sales", "from_column": "member_id", "to_table": "Dim", "to_column": "member_id", "active": True}]
        cat = {"tables": [{"name": "sales", "columns": [{"name": "member_id", "nullable": False}],
                           "foreign_keys": [{"columns": ["member_id"], "ref_table": "dim", "ref_columns": ["member_id"]}]},
                          {"name": "dim", "columns": [{"name": "member_id", "nullable": False}], "foreign_keys": []}]}
        return pb.tmdl_files(ir, {"kind": "sqlite", "file": "a.db"}, "import", cat=cat)

    def test_a_declared_key_with_a_dotted_caption_is_relied_on(self):
        self.assertIn("relyOnReferentialIntegrity", self._ir()["relationships.tmdl"])

    def test_lineage_tags_stay_out_of_m_expressions(self):
        sales = self._ir()["tables/Sales.tmdl"]
        self.assertNotIn("table fake = 2\n\t\t\t\t\tlineageTag:", sales)
        self.assertEqual(sum(1 for l in sales.split("\n") if l.strip().startswith("lineageTag:")), 2)   # the table and its one column


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="pbi-blend-")
        cls.url = dw.build_sqlite(os.path.join(cls.tmp, "sq"))
        cls.meta = os.path.join(cls.tmp, "sq", "metadata.csv")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def copy_db(self):
        d = tempfile.mkdtemp(dir=self.tmp)
        shutil.copy(self.url[len("sqlite:///"):], os.path.join(d, "heronwood.db"))
        shutil.copy(self.meta, os.path.join(d, "metadata.csv"))
        return "sqlite:///" + os.path.join(d, "heronwood.db"), os.path.join(d, "metadata.csv")

    def publish(self, **kw):
        url, meta = kw.pop("url", None), kw.pop("meta", None)
        if url is None:
            url, meta = self.copy_db()
        out = tempfile.mkdtemp(dir=self.tmp)
        r = pb.publish(url, meta, out, **kw)
        return r, out, read_model(out)


class Model(Base):
    def test_sqlite_imports_through_odbc_and_says_so(self):
        r, _out, files = self.publish()
        self.assertEqual(r["mode"], "import")                      # asked for DirectQuery; ODBC can't
        claim = files["tables/Claim.tmdl"]
        self.assertIn("mode: import", claim)
        self.assertNotIn("mode: directQuery", claim)
        self.assertIn("Odbc.Query", claim)
        conn = next(i for i in r["receipt"]["items"] if i["item"] == "connection")
        self.assertEqual(conn["status"], "fallback")
        self.assertIn("ODBC", conn["why"])

    def test_folders_nest_natively(self):
        r, _out, files = self.publish()
        self.assertIn("displayFolder: Cost\\Paid", files["tables/Claim.tmdl"])
        self.assertIn("displayFolder: Membership\\Members", files["tables/Member.tmdl"])
        self.assertNotIn(" / ", "".join(re.findall(r"displayFolder: [^\n]+", "".join(files.values()))))   # no Tableau flattening
        nested = [i for i in r["receipt"]["items"] if i["item"].endswith(" folder")]
        self.assertTrue(nested and all(i["status"] == "native" for i in nested))

    def test_order_is_a_named_fallback_and_rides_home(self):
        r, _out, files = self.publish()
        order = next(i for i in r["receipt"]["items"] if i["item"] == "field order")
        self.assertEqual(order["status"], "fallback")
        claim = files["tables/Claim.tmdl"]
        for part in (claim.split("\tcolumn ", 1)[0], "\tcolumn " + claim.split("\tcolumn ", 1)[1]):   # measures, then columns
            pos = [json.loads(x)["position"] for x in re.findall(r"annotation DERPY = (\{.*\})", part) if '"position"' in x]
            self.assertTrue(pos)
            self.assertEqual(pos, sorted(pos))                     # each written in the authored order

    def test_role_playing_date_travels_as_a_measure(self):
        r, _out, files = self.publish()
        claim = files["tables/Claim.tmdl"]
        self.assertIn("measure '%s' = CALCULATE([Paid amount (settled)], USERELATIONSHIP('Claim'[Paid month (key)], "
                      "'Calendar'[Month]))" % ROLE, claim)
        rel = files["relationships.tmdl"]
        self.assertIn("isActive: false", rel)
        # only the inactive relationship gets role measures, one per one-fact measure on its many side
        self.assertEqual(sorted(r["receipt"]["blend"]["role_measures"]), ["Claims (settled) by paid month", ROLE])
        # a measure that reads two facts gets no role variant: the role belongs to one of them
        self.assertNotIn("PMPM (paid per member per month) by", claim)
        item = next(i for i in r["receipt"]["items"] if i["item"].startswith("Claim.[" + ROLE))
        self.assertEqual(item["status"], "native")
        self.assertIn("USERELATIONSHIP", item["why"])

    def test_measures_across_facts_travel(self):
        _r, _out, files = self.publish()
        claim = files["tables/Claim.tmdl"]
        # the ratio of sums travels, behind the kernel's chasm guard (82ad7e10): a filter on a table only one side
        # reaches gives a blank, not a ratio with a repeated denominator
        line = next(l for l in claim.split("\n") if l.startswith("\tmeasure 'PMPM (paid per member per month)' = "))
        self.assertIn("DIVIDE(CONVERT([Paid amount (settled)] + 0, DOUBLE), CONVERT([Member months (any day)], DOUBLE))", line)
        self.assertRegex(line, r"= IF\(ISFILTERED\('Claim'\).*, BLANK\(\), DIVIDE\(")

    def test_no_login_in_the_file(self):
        _r, _out, files = self.publish()
        ex = files["expressions.tmdl"]
        self.assertIn("IsParameterQuery=true", ex)
        self.assertNotRegex("".join(files.values()), r"(?i)password|pwd=|uid=")

    def test_proposed_rows_never_reach_power_bi(self):
        r, _out, files = self.publish()
        text = "".join(files.values())
        props = [p for p in r["report"]["proposed"] if p["attr"] == "caption"]
        self.assertTrue(props)
        for p in props:
            self.assertNotIn("column '%s'" % p["value"], text)
            self.assertNotIn("column %s\n" % p["value"], text)
        r2, _out, files2 = self.publish(include_proposed=True)
        self.assertTrue(any(("'%s'" % p["value"]) in "".join(files2.values()) or ("column %s\n" % p["value"]) in "".join(files2.values())
                            for p in props))

    def test_a_dropped_column_holds_what_reads_it(self):
        url, meta = self.copy_db()
        con = sqlite3.connect(url[len("sqlite:///"):])
        con.execute("ALTER TABLE fct_claim DROP COLUMN paid_amt")
        con.commit()
        con.close()
        r, _out, files = self.publish(url=url, meta=meta)
        claim = files["tables/Claim.tmdl"]
        self.assertNotIn("measure 'Paid amount (settled)'", claim)
        self.assertNotIn("measure 'PMPM", claim)
        self.assertNotIn(ROLE, claim)                              # its role variant goes with it
        blocked = {i["item"] for i in r["receipt"]["items"] if i["status"] == "blocked"}
        self.assertTrue({"column:fct_claim.paid_amt", "measure:fct_claim.paid", "measure:fct_claim.pmpm"} <= blocked)

    def test_non_additive_columns_are_not_summed(self):
        url, meta = self.copy_db()
        blend.write_rows([blend.row("column:fct_claim.paid_amt", "summarize", "sum", "person"),
                          blend.row("column:fct_claim.paid_amt", "additivity", "non-additive", "person")], meta, append=True)
        r, _out, files = self.publish(url=url, meta=meta)
        self.assertIn("refused", json.dumps(r["receipt"]["items"]))
        block = files["tables/Claim.tmdl"].split("sourceColumn: paid_amt")[0].rsplit("\tcolumn ", 1)[1]
        self.assertIn("summarizeBy: none", block)

    def test_republish_drops_a_table_that_went(self):
        url, meta = self.copy_db()
        out = tempfile.mkdtemp(dir=self.tmp)
        pb.publish(url, meta, out)
        self.assertTrue(glob.glob(os.path.join(out, "*", "definition", "tables", "Held chain.tmdl")))
        con = sqlite3.connect(url[len("sqlite:///"):])
        con.execute("DROP TABLE held_chain")
        con.commit()
        con.close()
        pb.publish(url, meta, out)
        self.assertFalse(glob.glob(os.path.join(out, "*", "definition", "tables", "Held chain.tmdl")))

    def test_republish_keeps_the_teams_report(self):
        url, meta = self.copy_db()
        out = tempfile.mkdtemp(dir=self.tmp)
        pb.publish(url, meta, out, witness=WITNESS[:1])
        pages = glob.glob(os.path.join(out, "*.Report", "definition", "pages"))[0]
        os.makedirs(os.path.join(pages, "teampage"))
        with open(os.path.join(pages, "teampage", "page.json"), "w") as f:
            json.dump({"name": "teampage", "displayName": "Our page"}, f)
        with open(os.path.join(pages, "pages.json")) as f:
            order = json.load(f)
        order["pageOrder"].append("teampage")
        with open(os.path.join(pages, "pages.json"), "w") as f:
            json.dump(order, f)
        pb.publish(url, meta, out, witness=WITNESS[:2])
        self.assertTrue(os.path.exists(os.path.join(pages, "teampage", "page.json")))
        with open(os.path.join(pages, "pages.json")) as f:
            self.assertIn("teampage", json.load(f)["pageOrder"])
        checks = [d for d in os.listdir(pages) if d not in ("teampage", "pages.json")]
        self.assertEqual(len(checks), 1)
        self.assertEqual(len(os.listdir(os.path.join(pages, checks[0], "visuals"))), 2)      # the Checks page itself is ours to replace

    def test_republish_refuses_a_model_the_team_added_to(self):
        url, meta = self.copy_db()
        out = tempfile.mkdtemp(dir=self.tmp)
        pb.publish(url, meta, out)
        claim = glob.glob(os.path.join(out, "*.SemanticModel", "definition", "tables", "Claim.tmdl"))[0]
        with open(claim, "a") as f:
            f.write("\n\tmeasure 'Our own' = 1\n")
        with self.assertRaisesRegex(ValueError, "measure Our own"):
            pb.publish(url, meta, out)
        self.assertIn("Our own", text(claim))

    def test_a_bad_witness_writes_nothing(self):
        url, meta = self.copy_db()
        out = tempfile.mkdtemp(dir=self.tmp)
        pb.publish(url, meta, out)
        before = read_model(out)
        with self.assertRaisesRegex(ValueError, "isn't in the published model"):
            pb.publish(url, meta, out, witness=[("paid", "dim_payer.nope")])
        for bad in ([("no such measure", "dim_payer.payer_code")], [("paid", "dim_payer.nope")], [("paid",)]):
            with self.assertRaises((ValueError, KeyError)):
                pb.publish(url, meta, out, witness=bad)
        self.assertEqual(read_model(out), before)
        with self.assertRaises(SystemExit):
            pb.main(["publish", url, meta, out, "--witness", "paid"])

    def test_same_object_same_lineage_tag(self):
        r1, _o1, f1 = self.publish()
        r2, _o2, f2 = self.publish()
        tags = re.findall(r"lineageTag: (\S+)", f1["tables/Claim.tmdl"])
        self.assertTrue(tags)
        self.assertEqual(len(tags), len(set(tags)))
        self.assertEqual(tags, re.findall(r"lineageTag: (\S+)", f2["tables/Claim.tmdl"]))
        self.assertIn("annotation SummarizationSetBy = User", f1["tables/Claim.tmdl"])
        self.assertIn("ref table Claim", f1["model.tmdl"])

    def test_unreviewed_columns_say_so(self):
        r, _out, files = self.publish()
        self.assertIn("displayFolder: Unreviewed", files["tables/Member month.tmdl"])
        items = {i["item"]: i for i in r["receipt"]["items"]}
        self.assertIn("unreviewed columns", items)
        why = items["PMPM (paid per member per month) split by Member month-only fields"]["why"]
        # plan and age band became shared dimensions (f4317c50), so only dual_status is still Member month's alone
        self.assertIn("dual_status", why)
        self.assertNotIn("plan_code", why)

    def test_import_mode(self):
        r, _out, files = self.publish(mode="import")
        self.assertEqual(r["mode"], "import")
        with self.assertRaises(ValueError):
            self.publish(mode="dual")

    def test_checks_page_has_one_table_per_check(self):
        _r, out, _files = self.publish(witness=WITNESS)
        visuals = [json.loads(text(p)) for p in glob.glob(os.path.join(out, "*.Report", "definition", "pages", "*", "visuals", "*", "visual.json"))]
        self.assertEqual(len(visuals), len(WITNESS))
        titles = sorted(v["visual"]["visualContainerObjects"]["title"][0]["properties"]["text"]["expr"]["Literal"]["Value"] for v in visuals)
        self.assertTrue(any(ROLE in t for t in titles))
        self.assertTrue(all(v["visual"]["visualType"] == "tableEx" for v in visuals))


class Witness(Base):
    def test_role_measure_is_counted_by_its_own_date(self):
        r, _out, _f = self.publish(witness=WITNESS)
        checks = {(c["measure"], c["by"]): c for c in r["witness"]["checks"]}
        svc = checks[("Paid amount (settled)", "dim_month.cal_year")]["results"]
        paid = checks[(ROLE, "dim_month.cal_year")]["results"]
        self.assertIn("paid_month", checks[(ROLE, "dim_month.cal_year")]["through"])
        total = lambda res: round(sum(v["value"] or 0 for v in res.values()), 2)
        self.assertEqual(total(svc), total(paid))                  # same money, counted by another date
        self.assertNotEqual({k: v["value"] for k, v in svc.items()}, {k: v["value"] for k, v in paid.items()})
        con = sqlite3.connect(self.url[len("sqlite:///"):])
        want = dict(con.execute("SELECT m.cal_year, SUM(c.paid_amt) FROM fct_claim c JOIN dim_month m ON m.month_key = c.paid_month "
                                "GROUP BY m.cal_year").fetchall())
        for k, v in want.items():
            self.assertAlmostEqual(paid[str(k)]["value"], v, places=2)

    def test_same_rows_same_numbers_as_tableau(self):
        """One metadata.csv, two tools: Power BI's witness and Tableau's (T1's) agree to the cent."""
        url, meta = self.copy_db()
        r = pb.publish(url, meta, tempfile.mkdtemp(dir=self.tmp), witness=WITNESS[:3])
        db = dbc.connect(url)
        ir, _ = blend.build_ir(blend.read_rows(meta), dbc.catalog(db))
        t = blend.db_witness(db, ir, WITNESS[:3])
        strip = lambda res: {k: {a: v for a, v in x.items() if a != "label"} for k, x in res.items()}
        self.assertEqual([strip(c["results"]) for c in r["witness"]["checks"]], [c["results"] for c in t["checks"]])

    def test_value_labels_are_shown_beside_codes(self):
        r, _out, _f = self.publish(witness=[("paid", "fct_claim.bill_kind")])
        res = r["witness"]["checks"][0]["results"]
        self.assertTrue(any(v.get("label") for v in res.values()))


@unittest.skipUnless(os.environ.get("DERPY_TOMCHECK"), "set DERPY_TOMCHECK to run Microsoft's TOM")
class MicrosoftTOM(Base):
    def test_tom_loads_and_validates(self):
        for mode in ("directquery", "import"):
            r, out, _f = self.publish(mode=mode, witness=WITNESS)
            res = tom(glob.glob(os.path.join(out, "*.SemanticModel", "definition"))[0])
            self.assertEqual(res["errors"], [], mode)
            claim = next(t for t in res["tables"] if t["name"] == "Claim")
            self.assertIn(ROLE, [m["name"] for m in claim["measures"]])
            self.assertTrue(any(not x["isActive"] for x in res["relationships"]))

    def test_tom_rejects_a_broken_model(self):        # the known-bad input: TOM must catch a dangling reference
        _r, out, _f = self.publish()
        p = glob.glob(os.path.join(out, "*.SemanticModel", "definition", "relationships.tmdl"))[0]
        bad = text(p).replace("toColumn: Calendar.Month", "toColumn: Calendar.'No such column'", 1)
        self.assertIn("No such column", bad)
        with open(p, "w") as f:
            f.write(bad)
        try:
            res = tom(os.path.dirname(p))
        except (AssertionError, ValueError):
            return                                        # refused to load at all: also a catch
        self.assertTrue(res["errors"] or "?" in json.dumps(res["relationships"]), res["relationships"])


@unittest.skipUnless(os.environ.get("DERPY_PBIR_SCHEMAS"), "set DERPY_PBIR_SCHEMAS to run Microsoft's JSON schemas")
class MicrosoftSchemas(Base):
    def test_project_and_report_are_valid(self):
        sys.path.insert(0, TOOLS)
        import pbir_schema_check as pc
        _r, out, _f = self.publish(witness=WITNESS)
        res = [x for x in pc.check(os.environ["DERPY_PBIR_SCHEMAS"], out) if x[1]]
        self.assertTrue(len(res) >= 6)
        self.assertEqual([x for x in res if x[2]], [])


@unittest.skipUnless(pg_up(), "no Postgres reachable at DERPY_PG_URL or localhost:55432")
class PostgresLive(Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pg = dw.build_postgres(PG, os.path.join(cls.tmp, "pg"))
        cls.pg_meta = os.path.join(cls.tmp, "pg", "metadata.csv")

    def test_directquery_on_postgres(self):
        secret = "s3cret-Never-Written"
        u = urllib.parse.urlsplit(self.pg)
        withpw = self.pg.replace("//%s" % u.netloc, "//%s:%s@%s" % (u.username or "postgres", secret, u.hostname + (":%d" % u.port if u.port else "")), 1)
        out = tempfile.mkdtemp(dir=self.tmp)
        try:
            r = pb.publish(withpw, self.pg_meta, out, witness=WITNESS, server="warehouse.example:6432")
        except RuntimeError as e:          # a server that checks passwords refuses the made-up one: use the plain URL
            if "password" not in str(e).lower():
                raise
            r = pb.publish(self.pg, self.pg_meta, out, witness=WITNESS, server="warehouse.example:6432")
        self.assertEqual(r["mode"], "directquery")
        files = read_model(out)
        claim = files["tables/Claim.tmdl"]
        self.assertIn("mode: directQuery", claim)
        self.assertIn("mode: dual", files["tables/Payer.tmdl"])                       # dimensions: Dual
        rels = {re.search(r"fromColumn: (.+)", b_).group(1): b_ for b_ in files["relationships.tmdl"].split("\n\n") if "fromColumn" in b_}
        self.assertIn("relyOnReferentialIntegrity", rels["'Member month'.Member"])   # a declared NOT NULL foreign key
        self.assertNotIn("relyOnReferentialIntegrity", rels["Claim.Member"])           # declared, but the column allows NULL
        self.assertIn('PostgreSQL.Database(#"DERPY Server", #"DERPY Database")', claim)
        self.assertIn('Source{[Schema="heronwood", Item="fct_claim"]}[Data]', claim)
        self.assertIn('"warehouse.example:6432"', files["expressions.tmdl"])
        for f in glob.glob(os.path.join(out, "**", "*"), recursive=True):
            if os.path.isfile(f):
                self.assertNotIn(secret, text(f), f)
        pmpm = next(c for c in r["witness"]["checks"] if c["measure"].startswith("PMPM"))["results"]
        self.assertEqual({k: round(v["value"], 2) for k, v in pmpm.items()}, {"BB": 126.23, "EC": 390.61, "HW": 370.24})
        self.assertEqual(blend.drift(blend.read_rows(self.pg_meta), r["catalog"]), [])

    def test_same_rows_same_files_on_postgres(self):
        """Tableau (T1) and Power BI (P1) published from the one metadata.csv: same database numbers, same captions."""
        r = pb.publish(self.pg, self.pg_meta, tempfile.mkdtemp(dir=self.tmp), witness=WITNESS[:3])
        t = blend.publish(self.pg, self.pg_meta, tempfile.mkdtemp(dir=self.tmp), witness=WITNESS[:3])
        strip = lambda res: {k: {a: v for a, v in x.items() if a != "label"} for k, x in res.items()}
        self.assertEqual([strip(c["results"]) for c in r["witness"]["checks"]], [c["results"] for c in t["witness"]["checks"]])
        tab = "".join(t["files"].values())
        for m in ("Paid amount (settled)", "Member months (any day)"):
            self.assertIn(m, tab)
            self.assertIn("measure '%s'" % m, "".join(read_model(os.path.dirname(r["paths"]["pbip"])).values()))

    def test_role_measure_on_postgres(self):
        r = pb.publish(self.pg, self.pg_meta, tempfile.mkdtemp(dir=self.tmp), witness=WITNESS)
        paid = next(c for c in r["witness"]["checks"] if c["measure"] == ROLE)["results"]
        db = dbc.connect(self.pg)
        want = {str(x["g"]): float(x["v"]) for x in db.query(
            "SELECT m.cal_year AS g, SUM(c.paid_amt) AS v FROM heronwood.fct_claim c JOIN heronwood.dim_month m "
            "ON m.month_key = c.paid_month GROUP BY m.cal_year")}
        self.assertEqual(set(paid), set(want))
        for k in want:
            self.assertAlmostEqual(paid[k]["value"], want[k], places=2)


if __name__ == "__main__":
    unittest.main()
