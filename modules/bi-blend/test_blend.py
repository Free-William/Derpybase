# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for T1, metadata on your database (DRAFT). Every check has a known-bad input it must reject.

  python -m unittest test_blend -v        (from modules/bi-blend)

SQLite checks always run. Postgres checks run when a server is reachable: DERPY_PG_URL (a database the test may
create a schema in), else postgresql://postgres@localhost:55432/warehouse. They skip, and say so, otherwise.
"""
import copy
import re
import xml.etree.ElementTree as ET
import glob
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blend  # noqa: E402
import dbconnect as dbc  # noqa: E402
import demo_warehouse as dw  # noqa: E402

b = blend.b
SHAPE = os.path.join(HERE, "..", "..", "tools", "bi-check", "tableau_shape_check.py")
PG = os.environ.get("DERPY_PG_URL", "postgresql://postgres@localhost:55432/warehouse")
WITNESS = [("paid", "dim_payer.payer_code"), ("pmpm", "dim_payer.payer_code"), ("mm_any", "dim_payer.payer_code"), ("claim_events", "dim_month.cal_year"),
           ("held_chains", "dim_payer.payer_code"), ("paid", "dim_provider.specialty")]
STUDIO_BY = {"dim_payer.payer_code": "Payer.payer", "dim_month.cal_year": "Calendar.year", "dim_provider.specialty": "Provider.specialty"}


def pg_up():
    try:
        p = subprocess.run(["psql", "-X", "-d", PG, "-c", "select 1"], capture_output=True, timeout=10)
        return p.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="blend-")
        cls.url = dw.build_sqlite(os.path.join(cls.tmp, "sq"))
        cls.meta = os.path.join(cls.tmp, "sq", "metadata.csv")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def copy_db(self):
        d = tempfile.mkdtemp(dir=self.tmp)
        src = self.url[len("sqlite:///"):]
        shutil.copy(src, os.path.join(d, "heronwood.db"))
        shutil.copy(self.meta, os.path.join(d, "metadata.csv"))
        return "sqlite:///" + os.path.join(d, "heronwood.db"), os.path.join(d, "metadata.csv")


class Step1Connect(Base):
    def test_guard_refuses_writes(self):
        for bad in ("DELETE FROM fct_claim", "SELECT 1; DROP TABLE fct_claim", "WITH x AS (DELETE FROM fct_claim RETURNING 1) SELECT * FROM x",
                    "UPDATE fct_claim SET paid_amt = 0", "select 1 /* fine */ ; insert into t values (1)", "PRAGMA writable_schema = 1",
                    "ATTACH DATABASE 'x.db' AS x", "  copy fct_claim to '/tmp/x'", "SELECT 1; SELECT 2"):
            with self.assertRaises(dbc.ReadOnlyRefused, msg=bad):
                dbc.guard(bad)
        # review round one: stacked statements hidden by quoting the simple reader got wrong, and risky functions
        for bad in ("SELECT $$'$$; COMMIT; SET default_transaction_read_only=off; CREATE TEMP TABLE zz(x int); SELECT $$'$$",
                    "SELECT E'\\''; SELECT 1 AS x; --'", "SELECT 1 -- it's\n; DELETE FROM t; --'",
                    "SELECT set_config('default_transaction_read_only','off',false)", "SELECT pg_read_file('/etc/passwd')",
                    "SELECT * FROM dblink('host=x', 'select 1') AS t(a int)", "SELECT 'a' /* ' */ ; SELECT 2"):
            with self.assertRaises(dbc.ReadOnlyRefused, msg=bad):
                dbc.guard(bad)
        # a string literal, quoted identifier or comment can say anything
        dbc.guard("SELECT 'please delete me; drop table x' AS note, \"update\" FROM t -- it's; fine")
        dbc.guard("SELECT 'it''s' AS a /* ; delete */ FROM t;")
        with self.assertRaisesRegex(ValueError, "options"):
            dbc.connect("postgresql://h/db?options=-c%20default_transaction_read_only%3Doff")

    def test_database_itself_refuses_writes(self):
        db = dbc.connect(self.url)
        with self.assertRaises(sqlite3.OperationalError):
            db._raw("DELETE FROM fct_claim")
        self.assertGreater(int(db.query("SELECT COUNT(*) AS n FROM fct_claim")[0]["n"]), 700)

    def test_catalog_reads_keys_and_comments(self):
        cat = dbc.catalog(dbc.connect(self.url))
        t = {x["name"]: x for x in cat["tables"]}
        self.assertNotIn("_derpy_comments", t)
        self.assertEqual(t["fct_claim"]["primary_key"], ["chain_id"])
        fks = {(f["columns"][0], f["ref_table"]) for f in t["fct_claim"]["foreign_keys"]}
        self.assertIn(("payer_code", "dim_payer"), fks)
        self.assertNotIn(("provider_name", "dim_provider"), fks)   # deliberately undeclared
        self.assertTrue(t["fct_claim"]["comment"].startswith("Settled claim chains"))
        self.assertEqual({c["name"]: c["datatype"] for c in t["fct_claim"]["columns"]}["paid_amt"], "decimal")

    def test_safe_url_drops_credentials(self):
        self.assertEqual(dbc.safe_url("postgresql://will:hunter2@db.example:5432/wh?schema=s"), "postgresql://db.example:5432/wh?schema=s")
        self.assertEqual(dbc.safe_url("postgresql://db.example/wh?user=will&password=hunter2&schema=s&sslmode=require"),
                         "postgresql://db.example/wh?schema=s&sslmode=require")

    def test_password_in_the_query_string_stays_off_the_command_line(self):
        pg = dbc.connect("postgresql://db.example/wh?user=will&password=hunter2&schema=s")
        self.assertNotIn("hunter2", pg._libpq)
        self.assertEqual(pg._env()["PGPASSWORD"], "hunter2")

    def test_types_are_read_exactly(self):
        for native, want in (("integer", "int64"), ("INTEGER", "int64"), ("integer[]", "string"), ("interval", "string"),
                             ("int4range", "string"), ("point", "string"), ("money", "string"), ("numeric(12,2)", "decimal"),
                             ("timestamp with time zone", "datetime"), ("date", "date"), ("double precision", "double"),
                             ("character varying(40)", "string"), ("uuid", "string"), ("jsonb", "string")):
            self.assertEqual(dbc._norm_type(native), want, native)


def _has_duckdb():
    try:
        import duckdb  # noqa: F401
        return True
    except ImportError:
        return False


class CatalogAsRows(unittest.TestCase):
    """The catalog queries are files named by rows (sql/queries.csv): every dialect answers the same three questions."""

    def test_every_dialect_answers_every_purpose_from_a_file(self):
        import csv as _csv
        rows = list(_csv.DictReader(open(os.path.join(HERE, "sql", "queries.csv"))))
        for d in {r["dialect"] for r in rows}:
            self.assertEqual({r["purpose"] for r in rows if r["dialect"] == d}, {"relations", "columns", "constraints"}, d)
        for r in rows:
            self.assertTrue(os.path.exists(os.path.join(HERE, "sql", r["file"])), r["file"])
        with self.assertRaises(RuntimeError):
            dbc.catalog_sql("mysql", "columns")   # known-bad: a dialect with no rows

    def test_schema_goes_in_as_a_literal(self):
        sql = dbc.catalog_sql("postgres", "relations", "it's")
        self.assertIn("'it''s'", sql)
        self.assertNotIn(":schema", sql)

    @unittest.skipUnless(_has_duckdb(), "duckdb not installed")
    def test_duckdb_catalog_matches_sqlite_from_three_files(self):
        import duckdb
        d = tempfile.mkdtemp()
        try:
            url = dw.build_sqlite(d)
            p = os.path.join(d, "w.duckdb")
            con = duckdb.connect(p)
            con.execute(dw.warehouse_sql(dw.warehouse_ir(), "sqlite"))
            con.close()

            def shape(c):
                # SQLite lets a non-INTEGER primary key hold NULL (a known SQLite quirk), so key columns compare on
                # name and type only; every other column's nullability must match
                return {t["name"]: ([(x["name"], x["datatype"], x["nullable"] or x["name"] in t["primary_key"])
                                     for x in t["columns"]], t["primary_key"],
                        sorted((tuple(f["columns"]), f["ref_table"], tuple(f["ref_columns"])) for f in t["foreign_keys"]))
                        for t in c["tables"]}
            self.assertEqual(shape(dbc.catalog(dbc.connect("duckdb:///" + p))), shape(dbc.catalog(dbc.connect(url))))
        finally:
            shutil.rmtree(d)


class Step2Profile(Base):
    def test_small_cells_never_written(self):
        db = dbc.connect(self.url)
        prof = dbc.profile(db, dbc.catalog(db))
        values = [r for r in prof if r["metric"] == "value"]
        self.assertTrue(values)
        self.assertTrue(all(int(r["n"]) >= dbc.SMALL_CELL for r in values))
        # identifiers are counted, never read: P014 with 79 claims says something about a person
        self.assertFalse([r for r in values if r["col"] in ("member_id", "chain_id", "payer_code")])
        self.assertTrue([r for r in prof if r["metric"] == "identifier" and r["tbl"] == "fct_claim" and r["col"] == "member_id"])
        # a value seen fewer than SMALL_CELL times is held back (dim_month has 22 months, one row each)
        self.assertTrue([r for r in prof if r["metric"] == "small_cells" and r["tbl"] == "dim_month" and r["col"] == "maturity"])
        # review round one: an undeclared foreign key is an identifier too (provider names on claims)
        self.assertTrue([r for r in prof if r["metric"] == "identifier" and r["tbl"] == "fct_claim" and r["col"] == "provider_name"])
        # no count from 1 to 10 is written anywhere, under any metric
        for r in prof:
            if r["n"] not in ("", None):
                self.assertFalse(0 < int(r["n"]) < dbc.SMALL_CELL, r)
        # complementary suppression: what isn't listed never adds up to a small count
        by = {}
        for r in prof:
            by.setdefault((r["tbl"], r["col"]), []).append(r)
        for (t, c), rs in by.items():
            m = {r["metric"]: r for r in rs}
            if "value" in m and "rows" in m and "blank" in m:
                rest = int(m["rows"]["n"]) - int(m["blank"]["n"]) - sum(int(r["n"]) for r in rs if r["metric"] == "value")
                self.assertFalse(0 < rest < dbc.SMALL_CELL, (t, c, rest))
        # min and max follow the same rule
        for r in prof:
            if r["metric"] in ("p0", "p1"):
                n = int(db.query("SELECT COUNT(*) AS n FROM %s WHERE %s = %s" % (dbc.qi(r["tbl"]), dbc.qi(r["col"]), r["v"]))[0]["n"])
                self.assertGreaterEqual(n, dbc.SMALL_CELL, r)

    def test_skip_reads_no_values(self):
        db = dbc.connect(self.url)
        prof = dbc.profile(db, dbc.catalog(db), skip={"fct_claim.dx_code"})
        dx = [r for r in prof if r["tbl"] == "fct_claim" and r["col"] == "dx_code"]
        self.assertEqual({r["metric"] for r in dx}, {"rows", "distinct", "blank", "skipped"})

    def test_profile_reads_back_through_the_round_trip(self):
        db = dbc.connect(self.url)
        p = b.ingest_profile([dict(r, n=str(r["n"])) for r in dbc.profile(db, dbc.catalog(db))])
        self.assertIn("fct_claim.paid_amt", p["fields"])
        self.assertEqual(p["relationships"]["fct_claim.payer_code"]["orphans->dim_payer.payer_code"], 0)


class Step3Rows(Base):
    def test_cold_start_publishes_nothing_inferred(self):
        db = dbc.connect(self.url)
        cat = dbc.catalog(db)
        rows = blend.facts_rows(cat) + blend.propose(cat, dbc.profile(db, cat), db)
        ir, rep = blend.build_ir(rows, cat)
        self.assertEqual([m for t in ir["tables"] for m in t["measures"]], [])
        rels = {(r["from_table"], r["from_column"]) for r in ir["relationships"]}
        self.assertNotIn(("fct_claim", "provider_name"), rels)      # inferred, so proposed
        self.assertIn(("fct_claim", "payer_code"), rels)             # declared by the owners
        self.assertTrue(all(not c.get("caption") for t in ir["tables"] for c in t["columns"]))
        inferred = [r for r in rows if r["subject"] == "relationship:fct_claim.provider_name->dim_provider.provider_name"]
        self.assertEqual(inferred[0]["status"], "proposed")
        self.assertIn("0 orphan rows", inferred[0]["note"])
        # a table nothing approved links to a fact is named in the receipt, not dropped without a word
        blocked = {i["item"]: i["why"] for i in blend.blend_receipt(ir, rep, [])["items"] if i["status"] == "blocked"}
        self.assertIn("no approved relationship", blocked.get("held_chain", ""))
        # ... and including proposals is a deliberate switch
        ir2, _ = blend.build_ir(rows, cat, include_proposed=True)
        self.assertTrue([m for t in ir2["tables"] for m in t["measures"]])

    def test_approval_is_a_row(self):
        url, meta = self.copy_db()
        db = dbc.connect(url)
        cat = dbc.catalog(db)
        blend.write_rows(blend.facts_rows(cat) + blend.propose(cat, (), db), meta)
        s = "relationship:fct_claim.provider_name->dim_provider.provider_name"
        before = len(blend.read_rows(meta))
        blend.approve(meta, s)
        rows = blend.read_rows(meta)
        self.assertEqual(len(rows), before + 1)                      # appended, nothing overwritten
        ir, _ = blend.build_ir(rows, cat)
        self.assertIn(("fct_claim", "provider_name"), {(r["from_table"], r["from_column"]) for r in ir["relationships"]})

    def test_new_foreign_key_is_published(self):
        cat = dbc.catalog(dbc.connect(self.url))
        cat2 = copy.deepcopy(cat)
        rows = blend.facts_rows(cat2) + blend.propose(cat2)
        t = next(t for t in cat2["tables"] if t["name"] == "fct_claim")
        t["foreign_keys"].append({"columns": ["provider_name"], "ref_table": "dim_provider", "ref_columns": ["provider_name"], "name": "fk_new"})
        rows += blend.drift(rows, cat2)
        ir, rep = blend.build_ir(rows, cat2)
        self.assertIn(("fct_claim", "provider_name"), {(r["from_table"], r["from_column"]) for r in ir["relationships"]})

    def test_captions_stay_unique(self):
        cat = dbc.catalog(dbc.connect(self.url))
        cat2 = copy.deepcopy(cat)
        cat2["tables"].append({"name": "dim_claim", "comment": None, "primary_key": ["chain_id"], "foreign_keys": [],
                               "columns": [{"name": "chain_id", "native": "text", "datatype": "string", "nullable": False, "comment": None}]})
        rows = blend.facts_rows(cat2) + blend.propose(cat2)
        ir, _ = blend.build_ir(rows, cat2, include_proposed=True)
        names = [t["name"] for t in ir["tables"]]
        self.assertEqual(len(names), len(set(names)), names)

    def test_measure_named_by_caption_and_proposed_additivity(self):
        cat = dbc.catalog(dbc.connect(self.url))
        rows = blend.read_rows(self.meta) + [
            blend.row("measure:fct_claim.paid_x2", "formula", "ratio([Paid amount (settled)], [claim_events])", "person"),
            blend.row("column:fct_claim.paid_amt", "additivity", "non-additive", "inferred", "proposed")]
        ir, rep = blend.build_ir(rows, cat)
        names = {m["name"] for t in ir["tables"] for m in t["measures"]}
        self.assertIn("paid_x2", names)             # a caption is a fine way to name a measure
        self.assertIn("paid", names)                # a proposal can't refuse an approved measure
        self.assertEqual(b.column(b.table(ir, "Claim"), "paid_amt")["summarize"], "sum")

    def test_sum_of_a_non_additive_column_is_refused(self):
        db = dbc.connect(self.url)
        cat = dbc.catalog(db)
        rows = blend.read_rows(self.meta) + [blend.row("column:fct_claim.paid_amt", "additivity", "non-additive", "person")]
        ir, rep = blend.build_ir(rows, cat)
        refused = {x["subject"] for x in rep["refused"]}
        self.assertIn("measure:fct_claim.paid", refused)
        self.assertIn("column:fct_claim.paid_amt", refused)
        names = {m["name"] for t in ir["tables"] for m in t["measures"]}
        self.assertNotIn("paid", names)
        self.assertNotIn("pmpm", names)                              # reads [paid], so it goes too
        # a cold-start proposal never offers a sum of a rate-named column
        cat2 = copy.deepcopy(cat)
        next(t for t in cat2["tables"] if t["name"] == "fct_claim")["columns"].append(
            {"name": "denial_rate", "native": "REAL", "datatype": "double", "nullable": True, "comment": None})
        prop = {(r["subject"], r["attr"]): r["value"] for r in blend.propose(cat2)}
        self.assertEqual(prop[("column:fct_claim.denial_rate", "summarize")], "none")
        self.assertNotIn(("measure:fct_claim.denial_rate_total", "formula"), prop)

    def test_studio_proposals_stay_proposed(self):
        cat = dbc.catalog(dbc.connect(self.url))
        ir, rep = blend.build_ir(blend.read_rows(self.meta), cat)
        names = {m["name"] for t in ir["tables"] for m in t["measures"]}
        self.assertIn("paid", names)
        self.assertNotIn("per_1000", names)                          # Studio marks it proposed
        self.assertIn("measure:fct_claim.per_1000", {p["subject"] for p in rep["proposed"]})

    def test_database_comments_are_kept_beside_ours(self):
        cat = dbc.catalog(dbc.connect(self.url))
        ir, rep = blend.build_ir(blend.read_rows(self.meta), cat)
        spec = b.column(b.table(ir, "Provider"), "specialty")
        self.assertIn("Database comment: Specialty group as billed", spec["description"])
        self.assertTrue(spec["description"].index("Database comment") > 0)   # Studio's description first
        self.assertIn("Database comment: Settled claim chains", b.table(ir, "Claim")["description"])


class Step4Drift(Base):
    def test_renamed_column_holds_what_reads_it_and_frees_it_on_return(self):
        url, meta = self.copy_db()
        path = url[len("sqlite:///"):]
        con = sqlite3.connect(path)
        con.execute("ALTER TABLE fct_claim RENAME COLUMN paid_amt TO paid_amount")
        con.commit()
        cat = dbc.catalog(dbc.connect(url))
        new = blend.drift(blend.read_rows(meta), cat)
        by = {(r["subject"], r["attr"]): r for r in new}
        self.assertEqual(by[("column:fct_claim.paid_amt", "_state")]["status"], "held")
        self.assertEqual(by[("column:fct_claim.paid_amount", "caption")]["status"], "proposed")
        blend.write_rows(new, meta, append=True)
        ir, rep = blend.build_ir(blend.read_rows(meta), cat)
        held = {h["subject"] for h in rep["held"]}
        self.assertTrue({"column:fct_claim.paid_amt", "measure:fct_claim.paid", "measure:fct_claim.pmpm"} <= held)
        self.assertNotIn("paid", {m["name"] for t in ir["tables"] for m in t["measures"]})
        self.assertEqual(blend.drift(blend.read_rows(meta), cat), [])   # nothing new the second time
        con.execute("ALTER TABLE fct_claim RENAME COLUMN paid_amount TO paid_amt")
        con.commit()
        cat = dbc.catalog(dbc.connect(url))
        back = blend.drift(blend.read_rows(meta), cat)
        self.assertIn(("column:fct_claim.paid_amt", "_state", "approved"), {(r["subject"], r["attr"], r["status"]) for r in back})
        blend.write_rows(back, meta, append=True)
        ir, rep = blend.build_ir(blend.read_rows(meta), cat)
        self.assertIn("paid", {m["name"] for t in ir["tables"] for m in t["measures"]})

    def test_rename_is_proposed_as_a_remap_and_keeps_tableau_names(self):
        url, meta = self.copy_db()
        con = sqlite3.connect(url[len("sqlite:///"):])
        con.execute("ALTER TABLE fct_claim RENAME COLUMN paid_amt TO paid_amount")
        con.commit()
        con.close()
        cat = dbc.catalog(dbc.connect(url))
        new = blend.drift(blend.read_rows(meta), cat)
        rm = [r for r in new if r["attr"] == "renamed_to"]
        self.assertEqual([(r["subject"], r["value"], r["status"]) for r in rm], [("column:fct_claim.paid_amt", "paid_amount", "proposed")])
        blend.write_rows(new, meta, append=True)
        before, _ = blend.build_ir(blend.read_rows(meta), cat)
        self.assertNotIn("paid", {m["name"] for t in before["tables"] for m in t["measures"]})   # not until a person says so
        blend.approve(meta, "column:fct_claim.paid_amt", "renamed_to")
        ir, rep = blend.build_ir(blend.read_rows(meta), cat)
        claim = b.table(ir, "Claim")
        paid = next(m for m in claim["measures"] if m["name"] == "paid")
        self.assertEqual(paid["formula"], "sum(Claim.paid_amount)")
        self.assertEqual(paid["caption"], "Paid amount (settled)")
        self.assertEqual(b.column(claim, "paid_amount")["caption"], "Paid (row, USD)")   # its old description follows it
        self.assertIn("pmpm", {m["name"] for m in claim["measures"]})
        self.assertNotIn("column:fct_claim.paid_amt", {h["subject"] for h in rep["held"]})
        self.assertEqual(rep["remapped"], ["fct_claim.paid_amt -> paid_amount"])
        # the Tableau calculation keeps its name, so a workbook that used it still finds it
        self.assertEqual(b.tableau_measure_name(ir, "Claim", "paid"), b.tableau_measure_name(before, "Claim", "paid"))

    def test_accepting_a_type_change_sticks(self):
        url, meta = self.copy_db()
        cat = dbc.catalog(dbc.connect(url))
        cat2 = copy.deepcopy(cat)
        next(c for t in cat2["tables"] if t["name"] == "fct_claim" for c in t["columns"] if c["name"] == "claim_count")["datatype"] = "double"
        blend.write_rows(blend.drift(blend.read_rows(meta), cat2), meta, append=True)
        blend.approve(meta, "column:fct_claim.claim_count", "_state")
        self.assertEqual(blend.drift(blend.read_rows(meta), cat2), [])

    def test_type_change_is_held(self):
        cat = dbc.catalog(dbc.connect(self.url))
        cat2 = copy.deepcopy(cat)
        col = next(c for t in cat2["tables"] if t["name"] == "fct_claim" for c in t["columns"] if c["name"] == "paid_amt")
        col["datatype"] = "string"
        new = blend.drift(blend.read_rows(self.meta), cat2)
        st = [r for r in new if r["subject"] == "column:fct_claim.paid_amt" and r["attr"] == "_state"]
        self.assertEqual(st[0]["status"], "held")
        self.assertIn("decimal to string", st[0]["note"])

    def test_dropped_table_holds_its_relationships(self):
        cat = dbc.catalog(dbc.connect(self.url))
        cat2 = copy.deepcopy(cat)
        cat2["tables"] = [t for t in cat2["tables"] if t["name"] != "dim_provider"]
        new = blend.drift(blend.read_rows(self.meta), cat2)
        held = {r["subject"] for r in new if r["status"] == "held"}
        self.assertIn("table:dim_provider", held)
        self.assertIn("relationship:fct_claim.provider_name->dim_provider.provider_name", held)
        self.assertIn("hierarchy:dim_provider.Specialty > Provider", held)


class Step5Publish(Base):
    def test_sqlite_has_no_tableau_connector(self):
        cat = dbc.catalog(dbc.connect(self.url))
        ir, _ = blend.build_ir(blend.read_rows(self.meta), cat)
        with self.assertRaisesRegex(ValueError, "no built-in connector for sqlite"):
            blend.to_live_tds(ir, cat)

    def _pane(self):
        """The Claim data source as Tableau would get it, with the SQLite catalog standing in for a Postgres one."""
        cat = copy.deepcopy(dbc.catalog(dbc.connect(self.url)))
        cat["database"] = {"kind": "postgres", "server": "warehouse.example", "port": 5432, "dbname": "warehouse",
                           "schema": "heronwood", "sslmode": "require"}
        ir, _ = blend.build_ir(blend.read_rows(self.meta), cat)
        tds = blend.to_live_tds(ir, cat)
        root = ET.fromstring(next(v for k, v in tds.items() if "Claim" in k))
        return ir, root if root.tag == "datasource" else root.find(".//datasource")

    def test_data_pane_keeps_our_order_without_number_prefixes(self):
        ir, ds = self._pane()
        cap = {c.get("name"): c.get("caption") for c in ds.findall("column")}
        lay = ds.find("layout")
        self.assertEqual((lay.get("dim-ordering"), lay.get("measure-ordering")), ("ordinal", "ordinal"))   # not alphabetic
        fsi = ds.find("field-sort-info")
        self.assertEqual(fsi.get("field-sort-order-type"), "custom-order")
        listed = [cap[x.get("field")] for x in fsi]
        # the order we authored, not A to Z: Payer before Bill kind, and the money before the count
        self.assertLess(listed.index("Payer"), listed.index("Bill kind"))
        self.assertLess(listed.index("Paid amount (settled)"), listed.index("Claims (settled)"))
        self.assertNotEqual(listed, sorted(listed))
        self.assertFalse([c for c in listed if re.match(r"\d", c)])            # no "01 " prefixes anywhere
        # the database's undescribed columns come last, in the database's order
        self.assertEqual(listed[-3:], ["load_batch", "paid_date", "loaded_at"])
        # folders follow their first field, so Membership / Coverage leads, as in Studio
        fc = next(e for e in ds if e.tag.endswith("folders-common"))
        names = [f.get("name") for f in fc]
        self.assertEqual(names[0], "Membership / Coverage")
        self.assertNotEqual(names, sorted(names))
        for f in fc:     # no folder lists a dimension key twice
            caps = [cap.get(i.get("name"), i.get("name")) for i in f]
            self.assertEqual(len(caps), len(set(caps)), (f.get("name"), caps))

    def test_drill_paths_sit_inside_their_folders(self):
        ir, ds = self._pane()
        fc = next(e for e in ds if e.tag.endswith("folders-common"))
        where = {i.get("name"): f.get("name") for f in fc for i in f if i.get("type") == "drillpath"}
        self.assertEqual(where, {"[Year > Month]": "Time", "[Specialty > Provider]": "Providers"})
        for f in fc:     # a drill path leads its folder
            kinds = [i.get("type") for i in f]
            self.assertEqual(kinds, sorted(kinds, key=lambda k: k != "drillpath"))

    def test_columns_follow_the_authored_order(self):
        rows = blend.read_rows(self.meta)
        pos = {r["subject"].split(".", 1)[1]: float(r["value"]) for r in rows
               if r["attr"] == "position" and r["subject"].startswith("column:fct_claim.") and r["status"] == "approved"}
        ir, _ = blend.build_ir(rows, dbc.catalog(dbc.connect(self.url)))
        names = [c["name"] for c in b.table(ir, "Claim")["columns"]]
        placed = [n for n in names if n in pos]
        self.assertEqual(placed, sorted(placed, key=pos.get))
        self.assertNotEqual(placed, sorted(placed))
        # what nobody placed (or placed only in a proposal) goes last, in the database's order
        self.assertEqual(names[-5:], ["plan_on_svc", "age_band_on_svc", "load_batch", "paid_date", "loaded_at"])

    def test_keys_on_the_many_side_are_hidden_on_a_cold_start(self):
        cat = dbc.catalog(dbc.connect(self.url))
        ir, _ = blend.build_ir(blend.facts_rows(cat) + blend.propose(cat), cat)
        fct = next(t for t in ir["tables"] if t["source"]["db_table"] == "fct_claim")
        dim = next(t for t in ir["tables"] if t["source"]["db_table"] == "dim_payer")
        self.assertTrue(b.column(fct, "payer_code").get("hidden"))
        self.assertFalse(b.column(dim, "payer_code").get("hidden"))

    def test_one_workbook_to_hand_off(self):
        cat = copy.deepcopy(dbc.catalog(dbc.connect(self.url)))
        cat["database"] = {"kind": "postgres", "server": "warehouse.example", "port": 5432, "dbname": "warehouse",
                           "schema": "heronwood", "sslmode": ""}
        ir, _ = blend.build_ir(blend.read_rows(self.meta), cat)
        wb = ET.fromstring(blend.to_live_twb(ir, cat, witness=WITNESS))
        dss = wb.find("datasources").findall("datasource")
        self.assertEqual(len(dss), 3)                                   # every part, one file
        for ds in dss:
            self.assertEqual(ds.find("layout").get("dim-ordering"), "ordinal")
            self.assertEqual(ds.find(".//connection[@class='postgres']").get("server"), "warehouse.example")
        sheets = [w.get("name") for w in wb.iter("worksheet")]
        # a check sheet per witness request Tableau can draw (PMPM reads two facts: the database answers it, not a sheet)
        self.assertEqual(sheets, ["Paid amount (settled) by Payer", "Member months (any day) by Payer",
                                  "Claims (settled) by Calendar year", "Held claim chains by Payer",
                                  "Paid amount (settled) by Specialty"])

    def test_several_facts_in_one_data_source(self):
        """T1c: every fact in one data source (Tableau 2024.2+), so PMPM travels as a ratio of two sums."""
        cat = copy.deepcopy(dbc.catalog(dbc.connect(self.url)))
        cat["database"] = {"kind": "postgres", "server": "warehouse.example", "port": 5432, "dbname": "warehouse",
                           "schema": "heronwood", "sslmode": ""}
        ir, rep = blend.build_ir(blend.read_rows(self.meta), cat)
        split = b.tableau_split
        with blend.several_facts():
            files = blend.to_live_tds(ir, cat)
            wb = ET.fromstring(blend.to_live_twb(ir, cat, witness=WITNESS))
            rec = blend.blend_receipt(ir, rep, sorted(files), True)
        self.assertIs(b.tableau_split, split)                             # the kernel's split is back
        self.assertEqual(len(files), 1)
        ds = ET.fromstring(next(iter(files.values())))
        rels = [(r.find("first-end-point").get("object-id").split("_")[1], r.find("second-end-point").get("object-id").split("_")[1])
                for r in ds.iter("relationship")]
        self.assertIn(("claim", "payer"), [(a[:5], b_[:5]) for a, b_ in rels])
        self.assertIn(("membe", "payer"), [(a[:5], b_[:5]) for a, b_ in rels])            # two facts share Payer
        calc = {c.get("caption"): c.find("calculation").get("formula") for c in ds.findall("column") if c.find("calculation") is not None}
        pmpm = calc["PMPM (paid per member per month)"]
        self.assertEqual(pmpm, "(SUM([paid_amt])) / (SUM([mm_any]))")      # inline: multi-fact sources can't publish nested calcs
        self.assertTrue(any(v == "SUM([mm_any])" for v in calc.values()))
        blocked = [i["item"] for i in rec["items"] if i["status"] == "blocked"]
        self.assertFalse([x for x in blocked if "PMPM" in x])
        fb = [i["item"] for i in rec["items"] if i["status"] == "fallback" and "PMPM" in i["item"]]
        self.assertIn("Claim.[PMPM (paid per member per month)] by Provider fields", fb)     # member months can't reach it
        self.assertIn("Claim.[PMPM (paid per member per month)] by Member month fields", fb)  # plan, age band: one fact only
        self.assertNotIn("Claim.[PMPM (paid per member per month)] by Payer fields", fb)      # shared by both: fine
        self.assertFalse([i for i in rec["items"] if i["item"] == "model shape"])             # the split note doesn't apply
        self.assertFalse([i for i in rec["items"] if "Raw header" in i["item"]])               # only cross-fact measures
        desc = next(c for c in ds.findall("column") if c.get("caption") == "PMPM (paid per member per month)")
        self.assertIn("split or filter it only by fields from Age band, Calendar, Member, Payer, Plan", ET.tostring(desc, encoding="unicode"))
        self.assertTrue(rec["blend"]["several_facts"])
        self.assertIn("PMPM (paid per member per month) by Payer", [w.get("name") for w in wb.iter("worksheet")])
        d = tempfile.mkdtemp(dir=self.tmp)
        path = os.path.join(d, "warehouse.tds")
        with open(path, "w", encoding="utf-8") as f:
            f.write(next(iter(files.values())))
        p = subprocess.run([sys.executable, SHAPE, path], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_several_facts_leaves_unlinked_tables_out(self):
        cat = dbc.catalog(dbc.connect(self.url))
        ir, rep = blend.build_ir(blend.facts_rows(cat) + blend.propose(cat), cat)       # cold start: some tables unlinked
        with blend.several_facts():
            missing = blend.unplaced(ir)
            part = b.tableau_split(ir)[0]
            rec = blend.blend_receipt(ir, rep, [], True)
        with blend.several_facts(False):
            self.assertEqual(sorted(missing), sorted(blend.unplaced(ir)))    # the same tables the split leaves out
        self.assertTrue(missing)
        self.assertFalse({t["name"] for t in part["tables"]} & set(missing))
        self.assertEqual(sorted(i["item"] for i in rec["items"] if i["status"] == "blocked" and i["item"] in missing), sorted(missing))

    def test_several_facts_nests_and_locks(self):
        split = b.tableau_split
        with blend.several_facts():
            self.assertIsNot(b.tableau_split, split)
            with blend.several_facts(False):
                self.assertIs(b.tableau_split, blend._KERNEL_SPLIT)
            self.assertIsNot(b.tableau_split, split)
        self.assertIs(b.tableau_split, split)

    def test_several_facts_restores_the_split_on_error(self):
        split = b.tableau_split
        with self.assertRaises(RuntimeError):
            with blend.several_facts():
                raise RuntimeError("boom")
        self.assertIs(b.tableau_split, split)

    def test_keys_on_the_many_side_are_hidden(self):
        ir, ds = self._pane()
        self.assertTrue(b.column(b.table(ir, "Claim"), "payer_code").get("hidden"))
        self.assertFalse(b.column(b.table(ir, "Payer"), "payer_code").get("hidden"))
        shown = [c.get("caption") for c in ds.findall("column") if c.get("hidden") != "true" and c.get("datatype") != "table"]
        self.assertEqual(len(shown), len(set(shown)), shown)

    def test_witness_by_sqlite_matches_studio(self):
        db = dbc.connect(self.url)
        cat = dbc.catalog(db)
        ir, _ = blend.build_ir(blend.read_rows(self.meta), cat)
        self._match(blend.db_witness(db, ir, WITNESS))

    def test_witness_shows_rows_with_no_key_as_null(self):
        url, meta = self.copy_db()
        con = sqlite3.connect(url[len("sqlite:///"):])
        con.execute("PRAGMA foreign_keys = OFF")
        con.execute("UPDATE fct_claim SET payer_code = NULL WHERE rowid IN (SELECT rowid FROM fct_claim LIMIT 50)")
        con.commit()
        total = con.execute("SELECT SUM(paid_amt) FROM fct_claim").fetchone()[0]
        con.close()
        db = dbc.connect(url)
        ir, _ = blend.build_ir(blend.read_rows(meta), dbc.catalog(db))
        res = blend.db_witness(db, ir, [("paid", "dim_payer.payer_code")])["checks"][0]["results"]
        self.assertIn("(null)", res)
        self.assertAlmostEqual(sum(v["value"] for v in res.values()), total, places=2)

    def test_witness_keeps_no_eligible_result_apart_from_zero(self):
        url, meta = self.copy_db()
        con = sqlite3.connect(url[len("sqlite:///"):])
        con.execute("INSERT INTO dim_payer VALUES ('ZZ', 'A payer with no claims yet')")
        # eleven member months with zero coverage counted: PMPM's denominator is 0, its numerator has no rows
        con.execute("INSERT INTO fct_member_month SELECT member_id, 'ZZ', month_key, plan_code, age_band, dual_status, 0, 0, 0 "
                    "FROM (SELECT DISTINCT member_id, month_key, plan_code, age_band, dual_status FROM fct_member_month LIMIT 11)")
        con.commit()
        con.close()
        db = dbc.connect(url)
        ir, _ = blend.build_ir(blend.read_rows(meta), dbc.catalog(db))
        w = blend.db_witness(db, ir, [("pmpm", "dim_payer.payer_code"), ("paid", "dim_payer.payer_code")])
        for chk in w["checks"]:
            self.assertEqual(chk["results"]["ZZ"], {"value": None, "state": "no eligible result"}, chk["measure"])
            self.assertEqual(chk["results"]["BB"]["state"], "value")

    def _match(self, wit):
        studio = dw.studio_ir()
        for chk, (m, by) in zip(wit["checks"], WITNESS):
            ref = b.evaluate(studio, m, STUDIO_BY[by])
            got = {k: v["value"] for k, v in chk["results"].items()}
            want = {str(k): v["value"] for k, v in ref.items()}
            self.assertEqual(set(got), set(want), (m, by))
            for k in want:
                if chk["results"][k]["state"].startswith("suppressed"):
                    self.assertIsNone(got[k])        # small group: the value is never written
                    continue
                if want[k] is None:
                    self.assertIsNone(got[k], (m, by, k))
                else:
                    self.assertAlmostEqual(got[k], want[k], places=6, msg=(m, by, k))


@unittest.skipUnless(pg_up(), "no Postgres reachable at DERPY_PG_URL or localhost:55432")
class PostgresLive(Step5Publish):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pg_dir = os.path.join(cls.tmp, "pg")
        cls.pg = dw.build_postgres(PG, cls.pg_dir)
        cls.pg_meta = os.path.join(cls.pg_dir, "metadata.csv")

    def test_server_itself_refuses_writes(self):
        db = dbc.connect(self.pg)
        with self.assertRaisesRegex(RuntimeError, "read-only"):
            db._raw("DELETE FROM heronwood.fct_claim")

    def test_publish_live_tds(self):
        out = os.path.join(self.tmp, "pub")
        secret = "s3cret-Never-Written"
        u = self.pg.replace("postgresql://postgres@", "postgresql://postgres:%s@" % secret)
        r = blend.publish(u, self.pg_meta, out, witness=WITNESS, synthetic=True, tableau_server="warehouse.example:6432")
        tds = sorted(glob.glob(os.path.join(out, "*.tds")))
        self.assertEqual(len(tds), 3)                                  # one per fact, as the round trip splits
        p = subprocess.run([sys.executable, SHAPE] + tds, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        for f in glob.glob(os.path.join(out, "*")) + [self.pg_meta]:
            with open(f, encoding="utf-8") as fh:
                self.assertNotIn(secret, fh.read(), f)
        self.assertNotIn(secret, dbc.connect(u)._libpq)          # not on psql's command line either
        with open(next(t for t in tds if "Claim" in t), encoding="utf-8") as f:
            text = f.read()
        self.assertIn('class="postgres"', text)
        self.assertIn('server="warehouse.example"', text)
        self.assertIn('port="6432"', text)
        self.assertIn("[SYNTHETIC]", text)
        self.assertTrue(r["receipt"]["synthetic"])
        self.assertIn('username=""', text)
        self.assertNotIn("password=", text)
        self.assertIn('table="[heronwood].[fct_claim]"', text)
        self.assertNotIn("textscan", text)
        self.assertIn("user:derpy", text)
        self.assertIn("SUM([paid_amt])", text)
        self._match(r["witness"])
        self.assertEqual(blend.drift(blend.read_rows(self.pg_meta), r["catalog"]), [])

    def test_several_facts_publish_replaces_the_split(self):
        out = os.path.join(self.tmp, "pub-mf")
        blend.publish(self.pg, self.pg_meta, out, synthetic=True)
        self.assertEqual(len(glob.glob(os.path.join(out, "*.tds"))), 3)
        r = blend.publish(self.pg, self.pg_meta, out, witness=WITNESS, synthetic=True, multi_fact=True)
        self.assertEqual([os.path.basename(x) for x in glob.glob(os.path.join(out, "*.tds"))], ["warehouse.tds"])   # old parts gone
        pm = next(c for c in r["witness"]["checks"] if c["measure"].startswith("PMPM") and "payer" in c["by"])
        self.assertAlmostEqual(pm["results"]["HW"]["value"], 370.24, places=2)
        p = subprocess.run([sys.executable, SHAPE] + glob.glob(os.path.join(out, "*.t*")), capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_witness_by_postgres_matches_studio(self):
        db = dbc.connect(self.pg)
        cat = dbc.catalog(db)
        ir, _ = blend.build_ir(blend.read_rows(self.pg_meta), cat)
        self._match(blend.db_witness(db, ir, WITNESS))

    def test_sqlite_has_no_tableau_connector(self):
        pass

    def test_witness_by_sqlite_matches_studio(self):
        pass



class RealDataFindings(unittest.TestCase):
    """What CMS's Medicare inpatient files turned up (real_cms/README.md)."""

    def test_captions_keep_abbreviations_and_spell_short_forms(self):
        self.assertEqual(blend._caption("drg_desc"), "DRG description")
        self.assertEqual(blend._caption("ccn"), "CCN")
        self.assertEqual(blend._caption("zip5"), "ZIP5")
        self.assertEqual(blend._caption("member_id"), "Member ID")
        self.assertEqual(blend._caption("paid_amt"), "Paid amount")
        self.assertEqual(blend._caption("idle_days"), "Idle days")        # "id" inside a word stays put

    def test_payments_and_discharges_read_as_additive(self):
        for n in ("medicare_payments", "total_discharges", "copay_payment"):
            self.assertTrue(blend.ADDITIVE.search(n), n)
        self.assertTrue(blend.NON_ADDITIVE.search("avg_medicare_payment"))   # and the average still wins: checked first

    def _ir(self, extra):
        cat = {"database": {"kind": "postgres", "dbname": "w", "schema": "s"}, "tables": [
            {"name": "fct", "primary_key": [], "foreign_keys": [{"name": "fk", "columns": ["k"], "ref_table": "dim", "ref_columns": ["k"]}],
             "columns": [{"name": "k", "datatype": "string", "native": "text"}, {"name": "pay", "datatype": "real", "native": "numeric"}]},
            {"name": "dim", "primary_key": ["k"], "foreign_keys": [],
             "columns": [{"name": "k", "datatype": "string", "native": "text"}]}]}
        rows = blend.facts_rows(cat) + [blend.row("column:fct.pay", "additivity", "additive", "person"),
                                         blend.row("column:fct.pay", "summarize", "sum", "person")] + extra
        return blend.build_ir(rows, cat)

    def test_one_caption_one_field(self):
        ir, rep = self._ir([blend.row("column:fct.pay", "caption", "Payments", "person"),
                            blend.row("measure:fct.p", "formula", "sum(fct.pay)", "person"),
                            blend.row("measure:fct.p", "caption", "Payments", "person"),
                            blend.row("column:fct.k", "caption", "Key", "person"),
                            blend.row("column:dim.k", "caption", "Key", "person")])
        caps = [f.get("caption") for t in ir["tables"] for f in t["columns"] + t["measures"] if f.get("caption")]
        self.assertEqual(len(caps), len({c.lower() for c in caps}), caps)
        fct = next(t for t in ir["tables"] if t["source"]["db_table"] == "fct")
        self.assertEqual(fct["measures"][0]["caption"], "Payments")                       # the measure keeps the name
        self.assertEqual(next(c for c in fct["columns"] if c["name"] == "pay")["caption"], "Payments (column)")   # same table: "the column"
        self.assertEqual(next(c for c in fct["columns"] if c["name"] == "k")["caption"], "Key (fct)")   # the hidden key gives way
        self.assertEqual(len(rep["recaptioned"]), 2)
        self.assertEqual(blend.blend_receipt(ir, rep, [])["blend"]["recaptioned"], rep["recaptioned"])   # and the receipt says so

    def test_a_formula_follows_a_measure_that_lost_its_caption(self):
        # "payments" on the fact wins; "Payments" on the dimension is told apart; the ratio that named it must still resolve
        ir, rep = self._ir([blend.row("measure:fct.p", "formula", "sum(fct.pay)", "person"),
                            blend.row("measure:fct.p", "caption", "payments", "person"),
                            blend.row("measure:dim.a", "formula", "count_rows(dim)", "person"),
                            blend.row("measure:dim.a", "caption", "Payments", "person"),
                            blend.row("measure:fct.r", "formula", "ratio([Payments], count_rows(fct))", "person")])
        dim = next(t for t in ir["tables"] if t["source"]["db_table"] == "dim")
        self.assertEqual(dim["measures"][0]["caption"], "Payments (dim)")
        r = next(m for t in ir["tables"] for m in t["measures"] if m["name"] == "r")
        self.assertIn("[Payments (dim)]", r["formula"])
        tree = blend.b.parse_formula(ir, r["formula"])                     # and it resolves to the measure it always meant
        self.assertEqual(tree["args"][0]["measure"], "a")

    def test_a_name_nobody_captioned_is_taken_too(self):
        ir, rep = self._ir([blend.row("measure:fct.p", "formula", "sum(fct.pay)", "person"),
                            blend.row("measure:fct.p", "caption", "pay", "person")])      # the column shows as "pay" already
        fct = next(t for t in ir["tables"] if t["source"]["db_table"] == "fct")
        self.assertNotEqual(fct["measures"][0]["caption"].lower(), "pay")
        self.assertIsNone(next(c for c in fct["columns"] if c["name"] == "pay").get("caption"))

    def test_a_label_or_an_extreme_is_not_an_amount(self):
        cat = {"database": {"kind": "postgres", "dbname": "w", "schema": "s"}, "tables": [
            {"name": "fct_x", "primary_key": [], "foreign_keys": [], "columns": [
                {"name": n, "datatype": "int64", "native": "int"} for n in
                ("payment_year", "visits_rank", "max_payment", "admissions_flag", "medicare_payments", "total_discharges")]}]}
        got = {r["subject"] for r in blend.propose(cat) if r["attr"] == "formula" and r["value"].startswith("sum(")}
        self.assertEqual(got, {"measure:fct_x.medicare_payments_total", "measure:fct_x.total_discharges_total"})

    def test_add_rows_needs_a_header_and_a_person(self):
        d = tempfile.mkdtemp()
        md, typed = os.path.join(d, "metadata.csv"), os.path.join(d, "typed.csv")
        blend.write_rows([blend.row("table:t", "exists", "yes", "catalog")], md)
        with open(typed, "w") as f:
            f.write("measure:t.m,formula,sum(t.x)\n")                     # no header line: not "added 0 rows"
        with self.assertRaisesRegex(ValueError, "first line"):
            blend.add_rows(md, typed)
        with open(typed, "w") as f:
            f.write("subject,attr,value\ncolumn:t.x,caption,X\n")
        for who in ("catalog", "db_fk", "inferred", " "):                 # origins DERPYBase writes itself can't be claimed
            with self.assertRaisesRegex(ValueError, "nothing added"):
                blend.add_rows(md, typed, who)
        self.assertEqual(blend.add_rows(md, typed, "dana")[0]["origin"], "dana")

    def test_a_typed_row_never_releases_a_hold(self):
        cat = {"database": {"kind": "postgres", "dbname": "w", "schema": "s"}, "tables": [
            {"name": "t", "primary_key": [], "foreign_keys": [], "columns": [{"name": "x", "datatype": "integer", "native": "int"}]}]}
        d = tempfile.mkdtemp()
        md, typed = os.path.join(d, "metadata.csv"), os.path.join(d, "typed.csv")
        blend.write_rows(blend.facts_rows(cat) + [blend.row("column:t.x", "caption", "X", "person")], md)
        cat["tables"][0]["columns"][0]["datatype"] = "string"              # the database changed under the description
        blend.write_rows(blend.drift(blend.read_rows(md), cat), md, append=True)
        self.assertTrue(blend.is_held(blend.current(blend.read_rows(md))["column:t.x"]))
        with open(typed, "w") as f:
            f.write("subject,attr,value\ncolumn:t.x,datatype,string\n")
        with self.assertRaises(ValueError):
            blend.add_rows(md, typed)
        with open(typed, "w") as f:
            f.write("subject,attr,value\ncolumn:t.x,description,Fine now\n")
        blend.add_rows(md, typed)
        blend.write_rows(blend.drift(blend.read_rows(md), cat), md, append=True)
        self.assertTrue(blend.is_held(blend.current(blend.read_rows(md))["column:t.x"]))    # still held: only approve accepts it

    def test_distinct_captions_are_left_alone(self):
        ir, rep = self._ir([blend.row("column:fct.pay", "caption", "Paid", "person"), blend.row("column:dim.k", "caption", "Key", "person")])
        self.assertEqual(rep["recaptioned"], [])

    def test_add_rows_checks_everything_before_writing_anything(self):
        d = tempfile.mkdtemp()
        md, typed = os.path.join(d, "metadata.csv"), os.path.join(d, "typed.csv")
        blend.write_rows([blend.row("table:t", "exists", "yes", "catalog")], md)
        with open(typed, "w") as f:
            f.write('subject,attr,value\nmeasure:t.m,formula,sum(t.x)\nhierarchy:t.H,levels,"[""a"", ""b""]"\ncolumn:t.x,hidden,true\n')
        new = blend.add_rows(md, typed)
        self.assertEqual([r["status"] for r in new], ["approved"] * 3)
        cur = blend.current(blend.read_rows(md))
        self.assertEqual(blend.decode("levels", cur["hierarchy:t.H"]["levels"]["value"]), ["a", "b"])
        self.assertIs(blend.decode("hidden", cur["column:t.x"]["hidden"]["value"]), True)
        with open(md) as f:
            before = f.read()
        for bad in ('measure:t.m2,formula,sum(t.x)\nhierarchy:t.H,levels,[a b]\n', 'thing:t,caption,X\n', 'column:t.x,_state,held\n',
                    'column:t.x,caption,\n',
                    'column:t.x,datatype,integer\n',        # what the database states isn't typed: this would release a hold
                    'column:t.x,exists,yes\n', 'column:t.x,renamed_to,y\n',
                    'measure:t,formula,sum(t.x)\n', 'hierarchy:t,levels,"[""a""]"\n',   # no name: build_ir would crash on it
                    'column:t.x,position,abc\n', 'column:t.x,captoin,X\n', 'column:t.x,hidden,"""yes"""\n',
                    'column:t.x,summarize,total\n', 'table:t,formula,sum(t.x)\n', ''):
            with open(typed, "w") as f:
                f.write("subject,attr,value\n" + bad)
            with self.assertRaisesRegex(ValueError, "nothing added"):
                blend.add_rows(md, typed)
            with open(md) as f:
                self.assertEqual(f.read(), before)


if __name__ == "__main__":
    unittest.main()
