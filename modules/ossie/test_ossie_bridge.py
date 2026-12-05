# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for ossie_bridge: every check has a known-bad input it must reject (spec 15.1).

Run: python modules/ossie/test_ossie_bridge.py
"""
import copy
import warnings
import glob
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ossie_bridge as ob  # noqa: E402
import derpybase_mini as k  # noqa: E402
import semantic_layer as sl  # noqa: E402

try:
    import jsonschema  # noqa: F401
    HAVE_JSONSCHEMA = True
except ImportError:
    HAVE_JSONSCHEMA = False
try:
    import sqlglot
except ImportError:
    sqlglot = None
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False

T0 = "2024-01-01T00:00:00Z"
warnings.simplefilter("ignore", ResourceWarning)
APACHE = sorted(glob.glob(os.path.join(HERE, "fixtures", "apache", "*.yaml")))


def fresh():
    c = k.connect()
    sl.install(c, T0)
    ob.install(c, T0)
    return c


def requests(d):
    return [r for r in d.WITNESS_REQUESTS + d.POLYGLOT_QUESTIONS if "keyset" not in r]


def rt(doc):
    return json.loads(json.dumps(doc))


class Export(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn, cls.d = ob.demo_store()
        cls.at = cls.d.LATER_AT
        cls.doc, cls.rec = ob.export(cls.conn, cls.at, "internal", name="heronwood_claims")
        cls.doc_r, cls.rec_r = ob.export(cls.conn, cls.at, "restricted", name="heronwood_claims")

    def ds(self, doc, name):
        return next(d for d in doc["datasets"] if d["name"] == name)

    def obj(self, doc, ds, name):
        d = self.ds(doc, ds)
        return next(x for x in d.get("fields", []) + d.get("metrics", []) if x["name"] == name)

    # -- the file is an Ossie file
    @unittest.skipUnless(HAVE_JSONSCHEMA, "jsonschema not installed")
    def test_valid_against_apache_schema(self):
        for doc in (self.doc, self.doc_r):
            self.assertEqual(ob.check_schema(doc), [])
        bad = rt(self.doc)
        bad["datasets"][0]["primary_key"] = []   # known-bad: Ossie wants a non-empty key when one is given
        self.assertTrue(ob.check_schema(bad))

    @unittest.skipUnless(sqlglot, "sqlglot not installed")
    def test_every_expression_parses(self):
        for d in self.doc["datasets"]:
            for f in d.get("fields", []) + d.get("metrics", []):
                sqlglot.parse_one(f["expression"]["sql"])
        with self.assertRaises(Exception):
            sqlglot.parse_one("SUM(CAST(source.x AS DECIMAL)")   # known-bad: unbalanced

    # -- the tall table and attribute filtering
    def test_tall_dataset_is_the_store(self):
        tall = self.ds(self.doc, "tall")
        self.assertEqual(tall["primary_key"], ["stmt_id"])
        n = self.conn.execute(ob.ossie_query(self.doc, "fact_count", dataset="tall")).fetchone()[0]
        want = self.conn.execute("SELECT COUNT(*) FROM current WHERE approval = 'approved' AND learned_at <= ? AND entity NOT LIKE "
                                 "'surface:%' AND entity NOT LIKE 'proposal:%'", (self.at,)).fetchone()[0]
        self.assertEqual(n, want)

    def test_attribute_filter_on_tall_matches_planner(self):
        for m in ("paid_amount", "claim_count", "claimant_count"):
            got = self.conn.execute(ob.ossie_query(self.doc, m, dataset="tall")).fetchone()[0]
            want = sl.plan(self.conn, {"measures": [m]}, record=False)["rows"][0][m]
            self.assertAlmostEqual(float(got), float(want), places=6, msg=m)
        sql = self.obj(self.doc, "tall", "paid_amount")["expression"]["sql"]
        self.assertIn("FILTER (WHERE attr = 'paid_delta' AND kind = 'hwclm')", sql)
        # known-bad: the same aggregate without its attribute filter reads every value in the store and is wrong
        loose = rt(self.doc)
        m = next(x for x in self.ds(loose, "tall")["metrics"] if x["name"] == "paid_amount")
        m["expression"]["sql"] = "SUM(CAST(source.value AS DECIMAL)) FILTER (WHERE kind = 'hwclm')"
        got = self.conn.execute(ob.ossie_query(loose, "paid_amount", dataset="tall")).fetchone()[0]
        want = sl.plan(self.conn, {"measures": ["paid_amount"]}, record=False)["rows"][0]["paid_amount"]
        self.assertNotAlmostEqual(float(got), float(want), places=2)

    def test_tall_filters_on_provenance(self):
        got = dict(self.conn.execute(ob.ossie_query(self.doc, "fact_count", ["origin"], dataset="tall")).fetchall())
        self.assertGreater(got.get("inferred", 0), 0)   # the derived zip3 rows, approved by decision
        q = ob.ossie_query(self.doc, "fact_count", ["attr"], {"origin": "inferred"}, dataset="tall")
        self.assertEqual(dict(self.conn.execute(q).fetchall()), {"zip3": got["inferred"]})

    # -- the whole model answers like the planner
    def test_witness_every_answer_matches(self):
        res = ob.witness(self.conn, self.doc, requests(self.d))
        self.assertFalse([w for w in res if w["result"] == "MISMATCH"], res)
        self.assertGreaterEqual(sum(w["result"] == "match" for w in res), 18)
        served = {w["served_by"] for w in res if w["result"] == "match"}
        self.assertTrue({"surface:star", "surface:snowflake", "surface:timeseries_member"} <= served)

    def test_witness_catches_a_wrong_join(self):
        bad = rt(self.doc)   # known-bad: the claim -> provider relationship joins on the wrong column
        for r in bad["relationships"]:
            if r["name"] == "join_hwclm_provider":
                r["from_columns"] = ["member_key"]
        ob.ossie_query(bad, "paid_amount", ["specialty"])
        self.ds(bad, "hwclm")["fields"].append({"name": "member_key", "expression": {"sql": "member_key"}})
        res = ob.witness(self.conn, bad, [{"measures": ["paid_amount"], "dimensions": ["specialty"]}])
        self.assertEqual(res[0]["result"], "MISMATCH")

    def test_witness_catches_a_wrong_measure(self):
        bad = rt(self.doc)
        m = next(x for x in self.ds(bad, "hwclm")["metrics"] if x["name"] == "claim_count")
        m["expression"]["sql"] = "COUNT(source.hw_claim_id)"   # known-bad: counts versions, not claims
        res = ob.witness(self.conn, bad, [{"measures": ["claim_count"], "dimensions": ["claim_form"]}])
        self.assertEqual(res[0]["result"], "MISMATCH")

    # -- holds
    def test_holds_travel(self):
        n = self.conn.execute(ob.ossie_query(self.doc, "open_holds", dataset="holds")).fetchone()[0]
        self.assertEqual(n, sum(h["n"] for h in sl.hold_counts(self.conn, self.at)))
        self.assertEqual(n, 1)
        desc = self.obj(self.doc, "hwclm", "bill_kind")["description"]
        self.assertIn("Held: 1 value(s) (HOLD-UNKNOWN-CODE)", desc)
        self.assertNotIn("Held:", self.obj(self.doc, "hwclm", "claim_form")["description"])
        # known-bad: a cutoff before the hold was opened sees none
        early, _ = ob.export(self.conn, "2025-10-06T00:00:00Z")
        self.assertEqual(self.conn.execute(ob.ossie_query(early, "open_holds", dataset="holds")).fetchone()[0], 0)

    # -- nested dimensions, hierarchies, value meanings
    def test_nested_folders_hierarchies_and_values(self):
        adj = self.obj(self.doc, "hwclm", "adj_type")
        self.assertEqual(adj["extended_metadata"]["group_labels"], ["Claims/Claim type/Versions"])
        bk = self.obj(self.doc, "hwclm", "bill_kind")
        self.assertIn("Rolls up to claim_form", bk["description"])
        self.assertIn("CAP = ", self.obj(self.doc, "hwclm", "encounter_flag")["description"])
        rows = ob._ours(bk)["rows"]
        self.assertIn(["field:bill_kind", sl.P + "hierarchy_parent", "claim_form"], [r[:3] for r in rows])
        self.assertTrue(any(r[0].startswith("dimval:bill_kind/") for r in rows))
        self.assertTrue(any(r[2] == "folder:Claims/Claim type" for r in rows))
        paid = self.obj(self.doc, "hwclm", "paid_amount")
        self.assertEqual(paid["extended_metadata"]["group_labels"], ["Claims/Measures", "Finance/Cash view"])
        self.assertIn("Use with service_month", paid["ai_context"]["instructions"])

    def test_dated_dimension_keeps_its_spans(self):
        mem = self.ds(self.doc, "member")
        self.assertEqual(mem["primary_key"], ["dim_sk"])
        self.assertTrue({"valid_from", "valid_to"} <= {f["name"] for f in mem["fields"]})
        rel = next(r for r in self.doc["relationships"] if r["name"] == "join_hwclm_member")
        self.assertEqual((rel["from_columns"], rel["to_columns"]), (["dim_sk"], ["dim_sk"]))
        self.assertIn("valid on service_from", rel["ai_context"]["instructions"])

    # -- what doesn't travel says so
    def test_ratio_is_blocked_not_guessed(self):
        names = {x["name"] for d in self.doc["datasets"] for x in d.get("metrics", [])} | {m["name"] for m in self.doc.get("metrics", [])}
        self.assertNotIn("pmpm", names)
        self.assertTrue(any(i["item"] == "pmpm" and i["status"] == "blocked" and "stitched" in i["detail"] for i in self.rec["items"]))
        self.assertIn("field:pmpm", {r[0] for r in ob._ours(self.doc)["rows"]})

    def test_receipt_names_every_loss(self):
        statuses = {i["item"]: i["status"] for i in self.rec["items"]}
        for item, st in (("tall table", "native"), ("attribute filtering", "native"), ("nested folders", "fallback"),
                         ("hierarchies", "fallback"), ("result states", "fallback"), ("query receipts", "blocked"),
                         ("holds", "fallback"), ("key sets", "blocked")):
            self.assertEqual(statuses.get(item), st, item)
        self.assertEqual(self.rec["generated_from"]["rows_sha256"], ob._ours(self.doc)["generated_from"]["rows_sha256"])

    def test_audience_leaves_no_trace(self):
        text = json.dumps(self.doc)
        self.assertNotIn("birth_year", text)
        self.assertNotIn("Restricted", text.replace("restricted audience", ""))
        self.assertIn("birth_year", json.dumps(self.doc_r))
        res = ob.witness(self.conn, self.doc_r, [{"measures": ["claimant_count"], "dimensions": ["birth_year"], "audience": "restricted"}],
                         audience="restricted")
        self.assertEqual(res[0]["result"], "match")

    def test_shape_change_moves_towards_safety(self):
        conn, d = ob.demo_store(plan_change=True)   # a plan change mid-2025 breaks the star's shared-spans assumption
        doc, rec = ob.export(conn, d.LATER_AT)
        st = {i["item"]: i["status"] for i in rec["items"]}
        self.assertEqual(st["member"], "blocked")
        self.assertNotIn("member", [x["name"] for x in doc["datasets"]])
        res = ob.witness(conn, doc, requests(d))
        self.assertFalse([w for w in res if w["result"] == "MISMATCH"])
        self.assertEqual(ob.check_schema(doc) or [], [])

    def test_proposed_definition_is_not_offered(self):
        conn, d = ob.demo_store()
        sl.admit_rows(conn, "draft-field", [("field:tin_shown", "label", "TIN"), ("field:tin_shown", "role", "dimension"),
                                            ("field:tin_shown", "entity_kind", "provider"), ("field:tin_shown", "source_attr", "tin"),
                                            ("field:tin_shown", "sensitivity", "internal")], d.LATER_AT, origin="inferred")
        doc, rec = ob.export(conn, d.LATER_AT, "restricted")
        self.assertNotIn("tin_shown", [f["name"] for x in doc["datasets"] for f in x.get("fields", [])])
        self.assertTrue(any(i["item"] == "tin_shown" and i["status"] == "withheld" for i in rec["items"]))
        rows, _ = ob.import_doc(rt(doc))
        self.assertIn(("field:tin_shown", sl.P + "label", "TIN"), {r[:3] for r in rows})


class RoundTrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn, cls.d = ob.demo_store()
        cls.doc, _ = ob.export(cls.conn, cls.d.LATER_AT, "restricted")

    def test_rows_come_back_exactly(self):
        rows, rec = ob.import_doc(rt(self.doc))
        self.assertEqual(sorted(rows), sorted(ob.semantic_rows(self.conn)))
        self.assertEqual(rec["counts"], {"native": 1})
        self.assertGreater(rec["approved_in_file"], 0)

    def test_rows_pass_the_gate_into_a_fresh_store(self):
        rows, _ = ob.import_doc(rt(self.doc))
        c = fresh()
        res = ob.admit(c, rows, "ossie-in", "2025-12-01T00:00:00Z")
        self.assertEqual(sum(r["held"] for r in res), 0)
        key = lambda r: r[:5]   # noqa: E731
        self.assertEqual(sorted(map(key, ob.semantic_rows(c))), sorted(map(key, ob.semantic_rows(self.conn))))
        self.assertEqual({r[5] for r in ob.semantic_rows(c)}, {"proposed"})   # nothing imported is approved

    @unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
    def test_yaml_file_round_trip(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "m.yaml")
            ob.dump(self.doc, p)
            rows, rec = ob.import_doc(ob.load(p))
        self.assertEqual(sorted(rows), sorted(ob.semantic_rows(self.conn)))

    def test_tampered_extension_is_refused(self):
        bad = rt(self.doc)
        paid = next(x for d in bad["datasets"] if d["name"] == "hwclm" for x in d["metrics"] if x["name"] == "paid_amount")
        ext = ob._ours(paid)
        for r in ext["rows"]:
            if r[1] == sl.P + "aggregation":
                r[2] = "count_distinct"   # known-bad: an edited row
        rows, rec = ob.import_doc(bad)
        self.assertTrue(any(i["status"] == "refused" for i in rec["items"]))
        self.assertNotIn(("field:paid_amount", sl.P + "aggregation", "count_distinct"), {r[:3] for r in rows})

    def test_edits_elsewhere_come_home_as_proposals(self):
        ed = rt(self.doc)
        paid = next(x for d in ed["datasets"] if d["name"] == "hwclm" for x in d["metrics"] if x["name"] == "paid_amount")
        paid["display_name"] = "Settled paid"
        paid["extended_metadata"]["group_labels"] = ["Finance/Cash view"]
        rows, rec = ob.import_doc(ed)
        got = {r[:3] for r in rows}
        self.assertIn(("field:paid_amount", sl.P + "label", "Paid amount (settled)"), got)   # the approved value stays
        props = [i for i in rec["items"] if i["status"] == "proposed"]
        self.assertEqual(sorted(i["detail"].split(" changed")[0] for i in props), ["display_name", "group_labels"])
        self.assertIn("Settled paid", {r[2] for r in rows if r[1] == sl.P + "proposed_value"})
        unchanged, rec2 = ob.import_doc(rt(self.doc))   # known-bad's control: no edit, no proposal
        self.assertFalse([i for i in rec2["items"] if i["status"] == "proposed"])

    def test_object_added_elsewhere_is_mapped(self):
        ed = rt(self.doc)
        ed["datasets"].append({"name": "budget", "source": "finance.public.budget", "primary_key": ["month"],
                               "fields": [{"name": "month", "expression": {"sql": "month"}, "dimension": {"is_time": True}}],
                               "metrics": [{"name": "budget_usd", "expression": {"sql": "SUM(amount)"}}]})
        rows, rec = ob.import_doc(ed)
        got = {r[:3] for r in rows}
        self.assertIn(("field:budget_usd", sl.P + "aggregation", "sum"), got)
        self.assertIn(("kind:budget", sl.P + "layer", "source"), got)


class ApacheModels(unittest.TestCase):
    def test_apache_examples_come_back_as_they_went_in(self):
        self.assertGreaterEqual(len(APACHE), 6)
        for p in APACHE:
            with self.subTest(p=os.path.basename(p)):
                doc = ob.load(p) if HAVE_YAML else None
                if doc is None:
                    self.skipTest("PyYAML not installed")
                rows, rec = ob.import_doc(doc)
                self.assertFalse(rec.get("refused"))
                c = fresh()
                ob.admit(c, rows, "in", "2025-12-01T00:00:00Z")
                back = ob.export_imported(c)
                self.assertEqual(len(back), 1)
                self.assertEqual(rt(back[0]), rt(doc))
                if HAVE_JSONSCHEMA:
                    self.assertEqual(ob.check_schema(back[0]), [])

    @unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
    def test_tpcds_mapping_and_receipt(self):
        doc = ob.load(os.path.join(HERE, "fixtures", "apache", "tpcds_semantic_model.yaml"))
        rows, rec = ob.import_doc(doc)
        by = {}
        for r in rows:
            by.setdefault(r[0], {})[r[1].replace(sl.P, "")] = r[2]
        aggs = {e: a.get("aggregation") for e, a in by.items() if a.get("role") == "measure"}
        self.assertIn("sum", aggs.values())
        self.assertTrue(any(i["status"] == "fallback" and i["kind"] == "metric" for i in rec["items"]))
        self.assertTrue(all(r[5] == "proposed" for r in rows))

    @unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
    def test_a_derpybase_edit_goes_out_on_a_foreign_model(self):
        doc = ob.load(os.path.join(HERE, "fixtures", "apache", "minimal.yaml"))
        rows, _ = ob.import_doc(doc)
        c = fresh()
        ob.admit(c, rows, "in", "2025-12-01T00:00:00Z")
        sl.admit_rows(c, "steward-edit", [("field:order_id", "label", "Order number")], "2025-12-02T00:00:00Z")
        out = ob.export_imported(c)[0]
        self.assertEqual(out["datasets"][0]["fields"][0]["display_name"], "Order number")

    @unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
    def test_other_vendors_extensions_are_kept(self):
        doc = ob.load(os.path.join(HERE, "fixtures", "apache", "minimal.yaml"))
        doc["datasets"][0]["nonportable_extensions"] = [{"vendor_name": "SNOWFLAKE", "data": {"warehouse": "XS", "flag": "yes"}}]
        rows, rec = ob.import_doc(doc)
        c = fresh()
        ob.admit(c, rows, "in", "2025-12-01T00:00:00Z")
        self.assertEqual(rt(ob.export_imported(c)[0]), rt(doc))
        self.assertTrue(any(i["kind"] == "extension" for i in rec["items"]))

    def test_bad_documents_are_refused_whole(self):
        base = {"version": ob.OSSIE_VERSION, "name": "m", "datasets": [{"name": "a", "source": "x.y.a"}, {"name": "b", "source": "x.y.b"}]}
        for bad in (dict(base, relationships=[{"name": "r", "from": "a", "to": "b", "from_columns": ["k", "j"], "to_columns": ["k"]}]),
                    dict(base, relationships=[{"name": "r", "from": "a", "to": "zz", "from_columns": ["k"], "to_columns": ["k"]}]),
                    {"name": "m", "datasets": []},
                    dict(base, datasets=base["datasets"] + [{"name": "a", "source": "dup"}])):
            rows, rec = ob.import_doc(copy.deepcopy(bad))
            self.assertEqual(rows, [])
            self.assertTrue(rec.get("refused"))
        rows, rec = ob.import_doc(copy.deepcopy(base))   # control: the good one goes through
        self.assertTrue(rows)


if __name__ == "__main__":
    unittest.main(verbosity=1)
