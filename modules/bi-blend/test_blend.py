# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for T1, metadata on your database (DRAFT). Every check has a known-bad input it must reject.

  python -m unittest test_blend -v        (from modules/bi-blend)

SQLite checks always run. Postgres checks run when a server is reachable: DERPY_PG_URL (a database the test may
create a schema in), else postgresql://postgres@localhost:55432/warehouse. They skip, and say so, otherwise.
"""
import copy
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
        # a string literal or quoted identifier can say anything
        dbc.guard("SELECT 'please delete me; drop table x' AS note, \"update\" FROM t")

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
        # a value seen fewer than SMALL_CELL times is held back as a count (dim_month has 22 months, one row each)
        self.assertTrue([r for r in prof if r["metric"] == "small_cells" and r["tbl"] == "dim_month" and r["col"] == "maturity"])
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

    def test_witness_by_sqlite_matches_studio(self):
        db = dbc.connect(self.url)
        cat = dbc.catalog(db)
        ir, _ = blend.build_ir(blend.read_rows(self.meta), cat)
        self._match(blend.db_witness(db, ir, WITNESS))

    def test_witness_keeps_no_eligible_result_apart_from_zero(self):
        url, meta = self.copy_db()
        con = sqlite3.connect(url[len("sqlite:///"):])
        con.execute("INSERT INTO dim_payer VALUES ('ZZ', 'A payer with no claims yet')")
        # one member month with zero coverage days counted: PMPM's denominator is 0, its numerator has no rows
        con.execute("INSERT INTO fct_member_month SELECT member_id, 'ZZ', month_key, plan_code, age_band, dual_status, 0, 0, 0 "
                    "FROM fct_member_month LIMIT 1")
        con.commit()
        con.close()
        db = dbc.connect(url)
        ir, _ = blend.build_ir(blend.read_rows(meta), dbc.catalog(db))
        w = blend.db_witness(db, ir, [("pmpm", "dim_payer.payer_code"), ("paid", "dim_payer.payer_code")])
        for chk in w["checks"]:
            self.assertEqual(chk["results"]["ZZ"], {"value": None, "state": "no eligible result"}, chk["measure"])
            self.assertEqual(chk["results"]["BB"]["state"], "confirmed")

    def _match(self, wit):
        studio = dw.studio_ir()
        for chk, (m, by) in zip(wit["checks"], WITNESS):
            ref = b.evaluate(studio, m, STUDIO_BY[by])
            got = {k: v["value"] for k, v in chk["results"].items()}
            want = {str(k): v["value"] for k, v in ref.items()}
            self.assertEqual(set(got), set(want), (m, by))
            for k in want:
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
        r = blend.publish(u, self.pg_meta, out, witness=WITNESS)
        tds = sorted(glob.glob(os.path.join(out, "*.tds")))
        self.assertEqual(len(tds), 3)                                  # one per fact, as the round trip splits
        p = subprocess.run([sys.executable, SHAPE] + tds, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        for f in glob.glob(os.path.join(out, "*")) + [self.pg_meta]:
            self.assertNotIn(secret, open(f, encoding="utf-8").read(), f)
        text = open(next(t for t in tds if "Claim" in t), encoding="utf-8").read()
        self.assertIn('class="postgres"', text)
        self.assertIn('username=""', text)
        self.assertNotIn("password=", text)
        self.assertIn('table="[heronwood].[fct_claim]"', text)
        self.assertNotIn("textscan", text)
        self.assertIn("user:derpy", text)
        self.assertIn("SUM([paid_amt])", text)
        self._match(r["witness"])
        self.assertEqual(blend.drift(blend.read_rows(self.pg_meta), r["catalog"]), [])

    def test_witness_by_postgres_matches_studio(self):
        db = dbc.connect(self.pg)
        cat = dbc.catalog(db)
        ir, _ = blend.build_ir(blend.read_rows(self.pg_meta), cat)
        self._match(blend.db_witness(db, ir, WITNESS))

    def test_sqlite_has_no_tableau_connector(self):
        pass

    def test_witness_by_sqlite_matches_studio(self):
        pass


if __name__ == "__main__":
    unittest.main()
