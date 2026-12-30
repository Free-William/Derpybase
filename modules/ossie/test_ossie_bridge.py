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


ONE_SIDES = {"ManyToOne": ("to",), "OneToMany": ("from",), "OneToOne": ("from", "to")}


def key_coverage_warnings(doc):
    """Our own reading of Ossie's reference rule (spec: a relationship's one side covers a declared key of its dataset);
    written here from the rule, not copied from Apache's validator."""
    ds = {d["name"]: d for d in doc["datasets"]}
    out = []
    for r in doc.get("relationships") or []:
        for side in ONE_SIDES[r.get("cardinality") or "ManyToOne"]:
            d = ds[r[side]]
            keys = [set(x) for x in [d.get("primary_key")] + list(d.get("unique_keys") or []) if x]
            if keys and not any(kk <= set(r[side + "_columns"]) for kk in keys):
                out.append("%s: %s_columns %s cover no key of %s" % (r["name"], side, r[side + "_columns"], r[side]))
    return out


class C97Round2(unittest.TestCase):
    """C97R2-07 and C97R2-08 (Antigravity, master 228d5b77), written from its replay before the fix."""
    t0, t1, t2 = "2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z", "2026-01-03T00:00:00Z"

    def store(self, terms, fields):
        c = k.connect()
        sl.install(c, self.t0)
        ob.install(c, self.t0)
        for name, typ, extra in terms:
            sl.admit_rows(c, "t-" + name, [("term:" + name, "meaning", name), ("term:" + name, "type", typ), ("term:" + name, "owner", "t")]
                          + [("term:" + name, a, v) for a, v in extra.items()], self.t0)
        for name, role, kind, src, extra in fields:
            F = "field:" + name
            sl.admit_rows(c, "f-" + name, [(F, "role", role), (F, "label", name), (F, "entity_kind", kind), (F, "source_attr", src),
                                           (F, "sensitivity", "public")] + [(F, a, v) for a, v in extra.items()], self.t0)
        return c

    def test_07_a_name_needing_quotes_runs(self):
        c = self.store([("paid-amt", "decimal", {"unit": "USD", "grain": "claim"}), ("svc_date", "date", {})],
                       [("paid-amt", "measure", "claim", "paid-amt", {"aggregation": "sum", "additivity": "additive"}),
                        ("svc_date", "dimension", "claim", "svc_date", {})])
        sl.admit_rows(c, "d1", [("claim:1", "paid-amt", "100"), ("claim:1", "svc_date", "2026-06-15")], self.t0)
        doc, _ = ob.export(c, self.t0, audience="public")
        ds = next(d for d in doc["datasets"] if d["name"] == "claim")
        self.assertEqual(len(c.execute(ds["source"]).fetchall()), 1)
        m = next(f for f in ds["metrics"] if f["name"] == "paid-amt")
        self.assertIn('"paid-amt"', m["expression"]["sql"])
        c.execute("SELECT %s FROM (%s) AS source" % (m["expression"]["sql"], ds["source"])).fetchall()

    def _metrics_at(self, names, values):
        """Each named USD measure reads its own source attribute; day on t0, amounts on t2. Returns {cutoff: {metric: result}}."""
        c = self.store([("day", "date", {})] + [(n, "decimal", {"unit": "USD", "grain": "claim"}) for n in names],
                       [("day", "dimension", "claim", "day", {})]
                       + [(n, "measure", "claim", n, {"aggregation": "sum", "additivity": "additive"}) for n in names])
        sl.admit_rows(c, "d1", [("claim:1", "day", "2026-01-01")], self.t0)
        sl.admit_rows(c, "d2", [("claim:1", n, v) for n, v in zip(names, values)], self.t2)
        out = {}
        for at in (self.t0, self.t2):
            doc, _ = ob.export(c, at, audience="public")
            ds = next(d for d in doc["datasets"] if d["name"] == "claim")
            # by the field's own name: one that shares a column's name under casefold is sent as name_2 (C97 star helpers)
            out[at] = {ob._semname(m): c.execute("SELECT %s FROM (%s) AS source" % (m["expression"]["sql"], ds["source"])).fetchone()[0]
                       for m in ds["metrics"] if ob._semname(m) in names}
            self.assertEqual([f["name"] for f in ds["fields"] if f["name"] == "entity"], ["entity"])   # the key stays
        return out

    def test_pr125_names_sql_reads_as_one_column_each_read_their_own_value(self):
        # Codex, bd71f71d: 'paid' and 'PAID' were one column to SQLite (both metrics read 11); 'Paid' too
        got = self._metrics_at(["paid", "PAID"], ["10", "11"])
        self.assertEqual(got[self.t2], {"paid": 10, "PAID": 11})
        self.assertEqual(got[self.t0], {"paid": None, "PAID": None})
        got = self._metrics_at(["Paid", "PAID"], ["10", "11"])   # neither name is the folded one
        self.assertEqual(got[self.t2], {"Paid": 10, "PAID": 11})

    def test_pr125_an_attribute_named_entity_never_reads_the_key(self):
        # Codex: a measure over attribute 'entity' read the row key 'claim:1' and cast it to 0
        got = self._metrics_at(["entity"], ["10"])
        self.assertEqual(got[self.t2], {"entity": 10})
        self.assertEqual(got[self.t0], {"entity": None})

    def test_pr125_01_a_column_not_yet_populated_is_null_at_the_cutoff(self):
        # 125-01: exported at t0, before paid's first row, the metric failed with 'no such column source.paid'
        got = self._metrics_at(["paid"], ["10"])
        self.assertEqual(got, {self.t0: {"paid": None}, self.t2: {"paid": 10}})

    def test_pr125_02_a_reserved_word_is_a_column(self):
        # 125-02: a measure named 'order' went out bare: syntax error near order
        got = self._metrics_at(["order", "paid-amt"], ["10", "12"])
        self.assertEqual(got[self.t2], {"order": 10, "paid-amt": 12})
        self.assertEqual(ob._ident("order"), '"order"')
        self.assertEqual(ob._ident("hw_claim_id"), "hw_claim_id")   # a plain name stays bare

    def test_07_a_kind_dated_at_the_cutoff_is_read_at_the_cutoff(self):
        c = self.store([("paid", "decimal", {"unit": "USD", "grain": "claim"}), ("plan", "text", {})],
                       [("paid", "measure", "claim", "paid", {"aggregation": "sum", "additivity": "additive"}),
                        ("plan", "dimension", "member", "plan", {})])
        sl.admit_rows(c, "d1", [("member:1", "plan", "Gold", "2026-01-01", "2026-06-30"), ("member:1", "plan", "Silver", "2026-07-01", "2026-12-31"),
                                ("claim:1", "paid", "100")], self.t0, origin="observed", source="s1")
        sl.admit_rows(c, "d3", [("member:1", "plan", "Flat", None, None)], self.t2, origin="observed", source="s1")
        doc, _ = ob.export(c, self.t0, audience="public")
        mem = [d for d in doc["datasets"] if d["name"] == "member"]
        # at t0 member was dated (two spans): one row per entity would collapse them, so it doesn't travel as a view
        self.assertEqual(mem, [], mem and c.execute(mem[0]["source"]).fetchall())

    def test_08_holds_count_on_their_own_kind(self):
        c = self.store([("paid", "decimal", {"unit": "USD", "grain": "claim"}), ("member_key", "text", {}), ("plan", "text", {}),
                        ("tier_code", "code", {"allowed": "A|B"}), ("claim_tier", "code", {"allowed": "A|B"}), ("member_tier", "code", {"allowed": "A|B"})],
                       [("paid", "measure", "claim", "paid", {"aggregation": "sum", "additivity": "additive"}),
                        ("member_key", "dimension", "claim", "member_key", {}), ("plan", "dimension", "member", "plan", {}),
                        ("claim_tier", "dimension", "claim", "tier_code", {}), ("member_tier", "dimension", "member", "tier_code", {})])
        sl.admit_rows(c, "d1", [("member:1", "plan", "Gold"), ("member:1", "tier_code", "ZZ"), ("member:2", "plan", "Silver"),
                                ("member:2", "tier_code", "ZZ"), ("claim:1", "paid", "100"), ("claim:1", "member_key", "member:1"),
                                ("claim:1", "tier_code", "A")], self.t0, origin="observed", source="src")
        doc, _ = ob.export(c, self.t0, audience="public")
        desc = {f["name"]: f.get("description") or "" for d in doc["datasets"] for f in d.get("fields", [])}
        self.assertNotIn("Held:", desc["claim_tier"])
        self.assertIn("Held: 2 value(s)", desc["member_tier"])


class C97Round4(unittest.TestCase):
    """C97 star helpers (Codex, master 228d5b7731): member dimensions named dim_sk, valid_from and valid_to lost
    all 15 definition rows on the round trip, each receipted native, with no import warning."""
    # name, kind, role: the member's star helpers (and a casefold twin), the fact's provider join column (casefold) and,
    # as a measure, the fact's star join column; ordinary_alias is the control; month reads the time series' own month
    # column, so it takes the helper's place (the in-place path)
    CLASH = [("dim_sk", "member", "dimension"), ("valid_from", "member", "dimension"), ("valid_to", "member", "dimension"),
             ("entity", "member", "dimension"), ("DIM_SK", "member", "dimension"), ("ordinary_alias", "member", "dimension"),
             ("PROVIDER_KEY", "hwclm", "dimension"), ("Dim_Sk", "hwclm", "measure"), ("month", "member_month", "dimension")]
    names = [n for n, _, _ in CLASH]

    @classmethod
    def setUpClass(cls):
        conn, d = ob.demo_store()
        at = d.LATER_AT
        rows = []
        for name, kind, role in cls.CLASH:
            src = {"member": "plan_code", "hwclm": "adj_type", "member_month": "@month"}[kind]
            kind = "member" if kind == "member_month" else kind
            rows += [("field:" + name, a, v) for a, v in (("entity_kind", kind), ("label", name), ("role", role),
                                                          ("sensitivity", "internal"), ("source_attr", src))]
            if role == "measure":
                rows.append(("field:" + name, "aggregation", "count_distinct"))
        sl.admit_rows(conn, "alias-check", rows, at)
        sl.build_star(conn, "hwclm", "member", "service_from", "member_key", at, audience="restricted")
        sl.build_snowflake(conn, "hwclm", ["provider", "practice"], at, audience="restricted")
        sl.build_timeseries(conn, "member", at, audience="restricted")
        for s in ("surface:star", "surface:snowflake", "surface:timeseries_member"):
            sl.witness(conn, s, d.WITNESS_REQUESTS, at)
        cls.conn, cls.d, cls.at = conn, d, at
        cls.doc, cls.receipt = ob.export(conn, at)

    def test_every_definition_row_comes_back_exactly(self):
        before = ob.layer_rows(self.conn, "internal")[0]
        after, imp = ob.import_doc(rt(self.doc))
        for n in self.names:
            want = sorted(tuple(r) for r in before if r[0] == "field:" + n)
            got = sorted(tuple(r)[:len(want[0])] for r in after if r[0] == "field:" + n)
            self.assertEqual(len(want), 5 + (n == "Dim_Sk"), n)
            self.assertEqual(got, want, n)
        self.assertEqual([i for i in imp["items"] if i["status"] in ("refused", "not applied")], [])

    def test_the_helpers_and_keys_stay_as_they_were(self):
        ds = {d["name"]: d for d in self.doc["datasets"]}
        mem = ds["member"]
        self.assertEqual(mem["primary_key"], ["dim_sk"])
        for col in ("dim_sk", "entity", "valid_from", "valid_to"):
            got = [f for f in mem["fields"] if f["name"] == col]
            self.assertEqual(len(got), 1, col)
            self.assertEqual(got[0]["expression"]["sql"], col)
            self.assertTrue(ob._ours(got[0]).get("helper"), col)
        for d in self.doc["datasets"]:   # one name per column, as SQL reads names
            names = [x["name"].casefold() for x in d["fields"] + d["metrics"]]
            self.assertEqual(len(names), len(set(names)), d["name"])
        for r in self.doc["relationships"]:   # every join column is the helper, not a field that borrowed its name
            for side, cols in (("from", r["from_columns"]), ("to", r["to_columns"])):
                for col in cols:
                    f = next(x for x in ds[r[side]]["fields"] if x["name"] == col)
                    self.assertNotIn("field", ob._ours(f) or {}, (r["name"], col))
                    self.assertNotIn("plan_code", f["expression"]["sql"], (r["name"], col))
                    self.assertNotIn("adj_type", f["expression"]["sql"], (r["name"], col))
        self.assertEqual(key_coverage_warnings(self.doc), [])
        month = [f for f in ds["member_month"]["fields"] if f["name"] == "month"]   # the field took the helper's place
        self.assertEqual([(f["expression"]["sql"], ob._semname(f)) for f in month], [("month", "month")])
        self.assertFalse(ob._ours(month[0]).get("helper"))

    def test_a_renamed_field_says_so_and_keeps_its_name(self):
        items = {i["item"]: i for i in self.receipt["items"] if i["kind"] in ("field", "metric")}
        home = {n: kind for n, kind, _ in self.CLASH}
        sent = {(d["name"], ob._semname(x)): x["name"] for d in self.doc["datasets"] for x in d["fields"] + d["metrics"]
                if not (ob._ours(x) or {}).get("helper") and not (ob._ours(x) or {}).get("copy_of")}
        for n in self.names:
            self.assertIn((home[n], n), sent, n)
            renamed = n not in ("ordinary_alias", "month")
            self.assertEqual(items[n]["status"], "fallback" if renamed else "native", n)
            self.assertEqual(sent[home[n], n] != n, renamed, (n, sent[home[n], n]))
            if renamed:
                self.assertIn("sent as %s" % sent[home[n], n], items[n]["detail"])
        self.assertNotEqual(sent["member", "dim_sk"].casefold(), sent["member", "DIM_SK"].casefold())

    def test_the_ossie_sql_reads_a_renamed_field_by_its_own_name(self):
        # the new fields aren't approved, so plan() won't answer them: each reads plan_code, so it must group like plan_code
        def run(dim):
            return sorted(self.conn.execute(ob.ossie_query(self.doc, "claim_count", [dim])).fetchall(), key=str)
        want = run("plan_code")
        self.assertTrue(want)
        for n in ("dim_sk", "valid_from", "valid_to", "entity", "DIM_SK", "ordinary_alias"):
            self.assertEqual(run(n), want, n)
        self.assertIn('"f__%s"' % next(x["name"] for d in self.doc["datasets"] if d["name"] == "member" for x in d["fields"]
                                       if ob._semname(x) == "dim_sk" and not ob._ours(x).get("helper")),
                      ob.ossie_query(self.doc, "claim_count", ["dim_sk"]))

    def test_an_edit_to_a_renamed_field_proposes_against_its_own_name(self):
        doc = rt(self.doc)
        f = next(x for d in doc["datasets"] if d["name"] == "member" for x in d["fields"]
                 if ob._semname(x) == "dim_sk" and not ob._ours(x).get("helper"))
        self.assertNotEqual(f["name"], "dim_sk")
        f["display_name"] = "Surrogate, edited"
        rows, _ = ob.import_doc(doc)
        subj = [r[2] for r in rows if r[1] == sl.P + "subject" and r[0].startswith("proposal:ossie")]
        self.assertEqual(subj, ["field:dim_sk"])


class C97Round6(unittest.TestCase):
    """PR 125 round 6: Antigravity's PR125-R3-AG-02, R4-AG-01 and R3-AG-03 (r4 recheck on b6b8d5149e6e), and
    Codex's C97 tall metrics (master 228d5b7731), each written from its replay before the fix."""
    t0 = "2026-01-01T00:00:00Z"
    store = C97Round2.store

    def _join_store(self, field_name, card, edge_policy=None, snowflake=True):
        c = self.store([("day", "date", {}), ("amt", "decimal", {"unit": "USD", "grain": "claim", "period_anchor": "day"}),
                        ("order", "text", {}), ("member_ref", "text", {}), ("plan", "text", {})],
                       [("day", "dimension", "claim", "day", {}),
                        ("amt", "measure", "claim", "amt", {"aggregation": "sum", "additivity": "additive"}),
                        (field_name, "dimension", "claim", "order", {"transform": "left3"} if not snowflake else {}),
                        ("plan", "dimension", "member", "plan", {})])
        sl.admit_rows(c, "j", [("edge:c-m", "from", "kind:claim"), ("edge:c-m", "kind", sl.P + "joins"),
                               ("edge:c-m", "to", "kind:member"), ("edge:c-m", "rule", "c to m"),
                               ("edge:c-m", sl.P + "join_from", "order"), ("edge:c-m", sl.P + "cardinality", card)],
                      self.t0, **({"policy": edge_policy} if edge_policy else {}))
        sl.admit_rows(c, "d1", [("member:1", "plan", "Gold"), ("claim:1", "day", "2026-01-01"), ("claim:1", "amt", "100"),
                                ("claim:1", "order", "member:1")], self.t0)
        if snowflake:
            sl.admit_rows(c, "surf-tall", [("surface:tall", a, v) for a, v in (
                ("tier", "S0"), ("form", "tall"), ("sql_object", "store"), ("covers", "*"), ("covers_kinds", "*"),
                ("built_at", "live"), ("clocks", "both"), ("approval_filter", "approved"), ("keeps_holds", "yes"),
                ("audience", "restricted"), ("assumes", ""), ("witness", "passed"))], self.t0, origin="observed",
                source="surface-generator")
            sl.build_snowflake(c, "claim", ["member"], self.t0, audience="public")
            sl.witness(c, "surface:snowflake", [{"measures": ["amt"], "dimensions": [], "audience": "public"},
                                                {"measures": ["amt"], "dimensions": ["plan"], "audience": "public"}], self.t0)
        return c

    def test_ag02_a_snowflake_join_on_a_reserved_word_parses(self):
        # export (one_to_one) and witness (many_to_one) failed: near "order": syntax error; a field named 'order' over the
        # join column itself went out as order_2
        for field_name in ("member_ref", "order"):
            for card in ("one_to_one", "many_to_one"):
                c = self._join_store(field_name, card)
                doc, rec = ob.export(c, self.t0, audience="public")
                claim = next(d for d in doc["datasets"] if d["name"] == "claim")
                cols = {f["name"]: f["expression"]["sql"] for f in claim["fields"]}
                self.assertEqual(cols.get("order"), '"order"', (field_name, card, cols))
                self.assertEqual(ob._semname(next(f for f in claim["fields"] if f["name"] == "order")), "order")
                status = [i["status"] for i in rec["items"] if i["item"] == field_name]
                self.assertEqual(status, ["native"], (field_name, card))
                w = ob.witness(c, doc, [{"measures": ["amt"], "dimensions": ["plan"], "audience": "public"}],
                               audience="public", known_at=self.t0)
                self.assertEqual([x["result"] for x in w], ["match"], (field_name, card, w))

    def test_r4_ag01_an_unapproved_edge_reserves_no_name(self):
        # a proposed join edge sends no relationship, yet renamed the field over its column to ref_key_2 (fallback)
        c = self._join_store("order", "many_to_one", edge_policy={"name": "hold", "auto_approve": ()}, snowflake=False)
        doc, rec = ob.export(c, self.t0, audience="public")
        self.assertEqual(doc["relationships"], [])
        claim = next(d for d in doc["datasets"] if d["name"] == "claim")
        self.assertEqual([f["name"] for f in claim["fields"] if ob._semname(f) == "order"], ["order"])
        self.assertEqual([i["status"] for i in rec["items"] if i["item"] == "order"], ["native"])

    def test_r3_ag03_true_and_false_are_columns(self):
        # a bare true or false is SQLite's literal 1 or 0 when no column of that name is in scope
        self.assertEqual((ob._ident("true"), ob._ident("FALSE")), ('"true"', '"FALSE"'))

    def test_tall_counts_answer_for_themselves_in_any_order(self):
        # three sums over paid_delta named fact_count, entity_count and paid_control: on tall, fact_count answered 3095 and
        # entity_count 377 or the sum, by metric order; fact_count_2 is a measure's own name too (a preoccupied suffix)
        c, d = ob.demo_store()
        at = d.LATER_AT
        c.create_function("CONCAT", -1, lambda *a: "".join(str(x) for x in a if x is not None))
        names = ["fact_count", "entity_count", "paid_control", "fact_count_2"]
        sl.admit_rows(c, "tall-check", [("field:" + n, kk, v) for n in names for kk, v in dict(
            entity_kind="hwclm", label=n, role="measure", aggregation="sum", additivity="additive", sensitivity="internal",
            source_attr="paid_delta", transform="none").items()], at)
        sl.build_star(c, "hwclm", "member", "service_from", "member_key", at, audience="restricted")
        sl.witness(c, "surface:star", d.WITNESS_REQUESTS, at)
        doc, rec = ob.export(c, at)
        tall = next(s for s in doc["datasets"] if s["name"] == "tall")
        n_facts, n_ents = c.execute("SELECT COUNT(*), COUNT(DISTINCT entity) FROM (%s)" % tall["source"]).fetchone()
        paid = c.execute(ob.ossie_query(doc, "paid_control", dataset="hwclm")).fetchone()[0]
        self.assertNotIn(paid, (n_facts, n_ents))
        for d_ in doc["datasets"]:
            seen = [x["name"].casefold() for x in d_["fields"] + d_["metrics"]]
            self.assertEqual(len(seen), len(set(seen)), d_["name"])
        for flip in (False, True):
            if flip:
                tall["metrics"].reverse()
            got = {n: c.execute(ob.ossie_query(doc, n, dataset="tall")).fetchone()[0] for n in ("fact_count", "entity_count")}
            self.assertEqual(got, {"fact_count": n_facts, "entity_count": n_ents}, flip)
            copies = {ob._ours(m)["copy_of"]: m for m in tall["metrics"] if (ob._ours(m) or {}).get("copy_of") in names}
            self.assertEqual(sorted(copies), sorted(names))
            for n, m in copies.items():
                self.assertEqual(c.execute("SELECT %s FROM %s AS d0" % (m["expression"]["sql"].replace("source.", "d0."),
                                                                    ob._ds_sql(tall))).fetchone()[0], paid, n)
                self.assertEqual(c.execute(ob.ossie_query(doc, n, dataset="hwclm")).fetchone()[0], paid, n)
        mapped = {i["item"]: i["detail"] for i in rec["items"] if i["item"].startswith("tall.")}
        for n, m in copies.items():
            if m["name"] != n:
                self.assertIn("copy of %s on tall is sent as %s" % (n, m["name"]), mapped.get("tall." + m["name"], ""), n)
        self.assertEqual(sorted(k_[5:] for k_ in mapped), sorted(m["name"] for n, m in copies.items() if m["name"] != n))

    def test_renamed_tall_copies_answer_by_their_sent_names(self):
        # PR125 R6 (Codex): a copy sent to tall as fact_count_2 answered with tall's own count or raised
        # StopIteration when asked for by the name an Ossie consumer sees; with and without a preoccupied suffix
        for names in (["fact_count", "entity_count", "paid_control"],
                      ["fact_count", "entity_count", "paid_control", "fact_count_2"]):
            c, d = ob.demo_store()
            at = d.LATER_AT
            c.create_function("CONCAT", -1, lambda *a: "".join(str(x) for x in a if x is not None))
            sl.admit_rows(c, "tall-check", [("field:" + n, kk, v) for n in names for kk, v in dict(
                entity_kind="hwclm", label=n, role="measure", aggregation="sum", additivity="additive",
                sensitivity="internal", source_attr="paid_delta", transform="none").items()], at)
            sl.build_star(c, "hwclm", "member", "service_from", "member_key", at, audience="restricted")
            sl.witness(c, "surface:star", d.WITNESS_REQUESTS, at)
            doc, _ = ob.export(c, at)
            tall = next(s for s in doc["datasets"] if s["name"] == "tall")
            n_facts, n_ents = c.execute("SELECT COUNT(*), COUNT(DISTINCT entity) FROM (%s)" % tall["source"]).fetchone()
            paid = c.execute(ob.ossie_query(doc, "paid_control", dataset="hwclm")).fetchone()[0]
            renamed = [m["name"] for m in tall["metrics"] if (ob._ours(m) or {}).get("copy_of") in names
                       and m["name"] != ob._ours(m)["copy_of"]]
            self.assertIn("entity_count_2", renamed, names)   # tall's own fact_count and entity_count hold the plain names
            self.assertTrue(any(n.startswith("fact_count_") for n in renamed), (names, renamed))
            for flip in (False, True):
                if flip:
                    tall["metrics"].reverse()
                for n in renamed:
                    self.assertEqual(c.execute(ob.ossie_query(doc, n, dataset="tall")).fetchone()[0], paid, (names, n, flip))
                got = {n: c.execute(ob.ossie_query(doc, n, dataset="tall")).fetchone()[0] for n in ("fact_count", "entity_count")}
                self.assertEqual(got, {"fact_count": n_facts, "entity_count": n_ents}, (names, flip))
            with self.assertRaises(KeyError):
                ob.ossie_query(doc, "no_such_metric", dataset="tall")


class C97Round10(unittest.TestCase):
    """PR125-R6-AG-01 (Antigravity, R6-R9 recheck on 4265b929): SQLite drops a subquery alias "true" or "false"
    (any case) and names the column columnN, so a dimension over attribute 'true' read the string 'true' and a measure
    over 'false' failed with no such column. Written from the replay before the fix."""
    t0 = "2026-01-01T00:00:00Z"
    store = C97Round2.store

    def _tf_store(self, dim_attr, meas_attr):
        money = {"unit": "USD", "grain": "claim", "period_anchor": "day"}
        c = self.store([("day", "date", {}), ("amt", "decimal", money), (dim_attr, "text", {}), (meas_attr, "decimal", money),
                        ("flag_t", "text", {}), ("sum_f", "decimal", money)],
                       [("day", "dimension", "claim", "day", {}),
                        ("amt", "measure", "claim", "amt", {"aggregation": "sum", "additivity": "additive"}),
                        ("flag_t", "dimension", "claim", dim_attr, {}),
                        ("sum_f", "measure", "claim", meas_attr, {"aggregation": "sum", "additivity": "additive"})])
        sl.admit_rows(c, "surf-tall", [("surface:tall", a, v) for a, v in (
            ("tier", "S0"), ("form", "tall"), ("sql_object", "store"), ("covers", "*"), ("covers_kinds", "*"),
            ("built_at", "live"), ("clocks", "both"), ("approval_filter", "approved"), ("keeps_holds", "yes"),
            ("audience", "restricted"), ("assumes", ""), ("witness", "passed"))], self.t0, origin="observed",
            source="surface-generator")
        sl.admit_rows(c, "d1", [("claim:1", "day", "2026-01-01"), ("claim:1", "amt", "100"),
                                ("claim:1", dim_attr, "YES_VAL"), ("claim:1", meas_attr, "42")], self.t0)
        return c

    def test_attributes_named_true_and_false_read_their_values(self):
        for dim_attr, meas_attr in (("true", "false"), ("TRUE", "FALSE"), ("order", "select")):   # the last is the control
            c = self._tf_store(dim_attr, meas_attr)
            doc, _ = ob.export(c, self.t0, audience="public")
            claim = next(d for d in doc["datasets"] if d["name"] == "claim")
            self.assertEqual([r[0] for r in c.execute("SELECT * FROM (%s) LIMIT 0" % claim["source"]).description
                              if r[0].startswith("column")], [], dim_attr)
            w = ob.witness(c, doc, [{"measures": ["amt"], "dimensions": ["flag_t"], "audience": "public"},
                                    {"measures": ["sum_f"], "dimensions": ["day"], "audience": "public"}],
                           audience="public", known_at=self.t0)
            self.assertEqual([x["result"] for x in w], ["match", "match"], (dim_attr, w))
            self.assertEqual(c.execute(ob.ossie_query(doc, "amt", ["flag_t"])).fetchall(), [("YES_VAL", 100)], dim_attr)
            self.assertEqual(c.execute(ob.ossie_query(doc, "sum_f", ["day"])).fetchall(), [("2026-01-01", 42)], dim_attr)

    def test_the_reserved_view_names_are_rows(self):
        self.assertTrue({"entity", "true", "false"} <= {n.casefold() for n in ob.VIEW_RESERVED})
        self.assertEqual(ob._view_columns(["True", "x", "FALSE", "Entity"]),
                         {"True": "True_2", "x": "x", "FALSE": "FALSE_2", "Entity": "Entity_2"})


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
        # every approved fact on an attribute some field open to this audience reads (the planner's deny-by-default rule)
        want = self.conn.execute(
            "SELECT COUNT(*) FROM current c WHERE approval = 'approved' AND learned_at <= ? AND EXISTS (SELECT 1 FROM sem_fields f "
            "WHERE f.source_attr = c.attr AND c.entity LIKE f.entity_kind || ':%') AND NOT EXISTS (SELECT 1 FROM sem_fields f "
            "WHERE f.source_attr = c.attr AND c.entity LIKE f.entity_kind || ':%' AND (f.sensitivity IS NULL OR f.sensitivity = 'restricted'))",
            (self.at,)).fetchone()[0]
        self.assertEqual(n, want)
        self.assertIn("source_name", [f["name"] for f in tall["fields"]])
        self.assertNotIn("source", [f["name"] for f in tall["fields"] + self.ds(self.doc, "holds")["fields"]])   # R3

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

    def test_carried_hold_counts_once_and_closes_on_release(self):   # NB67 follow-up
        conn, d = ob.demo_store()

        def n_open(at):
            doc, _ = ob.export(conn, at)
            return conn.execute(ob.ossie_query(doc, "open_holds", dataset="holds")).fetchone()[0]
        k.decide(conn, "D-OB1", "term:bill_kind", "retry", "recheck TELE", "steward", "2025-11-02T00:00:00Z", effect="release")
        k.retry_holds(conn, "ob-retry1", "2025-11-02T00:00:00Z", "D-OB1")   # TELE is held again: the hold is carried
        self.assertEqual(n_open("2025-11-02T00:00:00Z"), 1)
        sl.admit_rows(conn, "ob-dom", [("term:bill_kind", "allowed", "OFFICE|ED|ED-PROF|OUTPT|OBS|INPT|INPT-PROF|SNF|SNF-PROF|TELE")],
                      "2025-11-03T00:00:00Z")
        k.decide(conn, "D-OB2", "term:bill_kind", "add TELE", "telehealth bills are real", "steward", "2025-11-03T00:00:00Z", effect="release")
        k.retry_holds(conn, "ob-retry2", "2025-11-03T00:00:00Z", "D-OB2")
        self.assertEqual(n_open("2025-11-03T00:00:00Z"), 0)
        self.assertEqual(n_open("2025-11-02T12:00:00Z"), 1)   # as of between carry and release, still one

    def test_cutoff_is_read_the_stores_way_and_kinds_exactly(self):   # C97-01 + C97-04 (Antigravity)
        conn = fresh()
        auto = {"name": "auto", "auto_approve": ["supplied", "observed"]}
        sl.admit_rows(conn, "c97-def", [
            ("term:status", "meaning", "status"), ("term:status", "type", "code"), ("term:status", "allowed", "OK|DONE"),
            ("field:status", sl.P + "label", "Status"), ("field:status", sl.P + "role", "dimension"),
            ("field:status", sl.P + "entity_kind", "pay_a"), ("field:status", sl.P + "source_attr", "status"),
            ("field:status", sl.P + "transform", "none"), ("field:status", sl.P + "sensitivity", "internal")],
            "2026-01-01T00:00:00Z")

        def admit(batch, rows, at):
            k.stage(conn, batch, [{"source_row": str(i), "entity": e, "attr": "status", "value": v, "source": "s",
                                   "origin": "supplied"} for i, (e, v) in enumerate(rows)])
            k.admit(conn, batch, at, policy=auto)
        admit("c97-1", [("pay_a:1", "OK"), ("pay-a:1", "OK"), ("pay1a:1", "OK")], "2026-01-01T00:00:00Z")
        admit("c97-2", [("pay_a:2", "BAD_CODE"), ("pay_a:3", "DONE")], "2026-01-01T00:00:30Z")
        doc, rc = ob.export(conn, "2026-01-01T00:00Z", audience="internal")   # a minutes cutoff on a seconds store
        ds = {d["name"]: d for d in doc["datasets"]}
        self.assertEqual(conn.execute(ds["holds"]["source"]).fetchall(), [])   # the 00:00:30Z hold is later
        self.assertEqual([r[0] for r in conn.execute(ds["pay_a"]["source"]).fetchall()], ["pay_a:1"])   # not pay-a, pay1a, later rows
        later, _ = ob.export(conn, "2026-01-01T00:01Z", audience="internal")
        ds = {d["name"]: d for d in later["datasets"]}
        self.assertEqual(len(conn.execute(ds["holds"]["source"]).fetchall()), 1)
        self.assertEqual(sorted(r[0] for r in conn.execute(ds["pay_a"]["source"]).fetchall()), ["pay_a:1", "pay_a:3"])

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

    def test_public_file_carries_nothing_above_public(self):   # R1, R2
        pub, rec = ob.export(self.conn, self.at, "public")
        text = json.dumps(pub)
        for name in ("birth_year", "birth_date", "date of birth", "plan_code", "paid_delta", "claim_form"):
            self.assertNotIn(name, text)
        for ds in ("tall", "holds"):
            q = ob.ossie_query(pub, "fact_count" if ds == "tall" else "open_holds", dataset=ds)
            self.assertEqual(self.conn.execute(q).fetchone()[0], 0)
        self.assertNotIn("field(s)", json.dumps(rec))   # no count of what was withheld
        # internal: restricted attributes are nowhere, not even in tall's rows
        q = ob.ossie_query(self.doc, "fact_count", ["attr"], dataset="tall")
        self.assertNotIn("birth_date", dict(self.conn.execute(q).fetchall()))
        self.assertNotIn("member's date of birth", json.dumps(self.doc))

    def test_field_with_no_sensitivity_is_withheld(self):   # R10
        conn, d = ob.demo_store()
        sl.admit_rows(conn, "nosens", [("field:tin_plain", "label", "TIN"), ("field:tin_plain", "role", "dimension"),
                                       ("field:tin_plain", "entity_kind", "provider"), ("field:tin_plain", "source_attr", "tin")], d.LATER_AT)
        doc, _ = ob.export(conn, d.LATER_AT, "restricted")
        self.assertNotIn("tin_plain", json.dumps(doc))

    def test_time_series_key_is_a_field(self):   # R6
        mm = self.ds(self.doc, "member_month")
        names = {f["name"] for f in mm["fields"]}
        self.assertTrue(set(mm["primary_key"]) <= names)
        for d in self.doc["datasets"]:
            self.assertTrue(set(d.get("primary_key") or []) <= {f["name"] for f in d.get("fields", [])}, d["name"])

    def test_past_cutoff_blocks_later_surfaces(self):   # R5
        early, rec = ob.export(self.conn, "2025-10-06T00:30:00Z")
        st = {i["item"]: i for i in rec["items"]}
        self.assertEqual(st["surface:star"]["status"], "blocked")
        self.assertIn("after the knowledge cutoff", st["surface:star"]["detail"])
        self.assertNotIn("member", [x["name"] for x in early["datasets"]])
        res = ob.witness(self.conn, early, requests(self.d), known_at="2025-10-06T00:30:00Z")
        self.assertFalse([w for w in res if w["result"] == "MISMATCH"], res)
        self.assertGreaterEqual(sum(w["result"] == "match" for w in res), 6)

    def test_tall_at_a_past_cutoff_keeps_superseded_facts(self):   # R4
        conn, d = ob.demo_store()
        e = "hwclm:HW-DEMO-1#1"
        before = conn.execute("SELECT value FROM current WHERE entity = ? AND attr = 'paid_delta'", (e,)).fetchone()[0]
        sl.admit_rows(conn, "fix-paid", [(e, "paid_delta", "65.00")], "2025-11-15T00:00:00Z", origin="observed", source="correction")
        doc, _ = ob.export(conn, d.LATER_AT)   # a cutoff before the correction
        got = conn.execute(ob.ossie_query(doc, "paid_amount", dataset="tall")).fetchone()[0]
        want = sl.plan(conn, {"measures": ["paid_amount"], "known_at": d.LATER_AT}, record=False)["rows"][0]["paid_amount"]
        self.assertAlmostEqual(float(got), float(want), places=6)
        q = ob.ossie_query(doc, "fact_count", filters={"entity": e, "attr": "paid_delta"}, dataset="tall")
        self.assertEqual(conn.execute(q).fetchone()[0], 1)
        self.assertEqual(before, "64.00")

    def test_surfaces_built_for_a_narrower_audience_are_not_used(self):   # R1
        conn, d = ob.demo_store(surface_audience="internal")
        doc, rec = ob.export(conn, d.LATER_AT, "restricted")
        st = {i["item"]: i for i in rec["items"]}
        self.assertEqual(st["surface:star"]["status"], "blocked")
        self.assertIn("narrower", st["surface:star"]["detail"])
        self.assertNotIn("member", [x["name"] for x in doc["datasets"]])
        ok, _ = ob.export(conn, d.LATER_AT, "internal")   # control: the same surfaces serve an internal file
        self.assertIn("member", [x["name"] for x in ok["datasets"]])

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
        # the restricted file carries the whole layer, less dictionary entries for attributes no field reads
        rows, rec = ob.import_doc(rt(self.doc))
        self.assertEqual(sorted(rows), sorted(ob.layer_rows(self.conn, "restricted")[0]))
        self.assertEqual(rec["counts"], {"native": 1})
        self.assertGreater(rec["approved_in_file"], 0)

    def test_rows_pass_the_gate_into_a_fresh_store(self):
        rows, _ = ob.import_doc(rt(self.doc))
        c = fresh()
        res = ob.admit(c, rows, "ossie-in", "2025-12-01T00:00:00Z")
        self.assertEqual(sum(r["held"] for r in res), 0)
        key = lambda r: r[:5]   # noqa: E731
        self.assertEqual(sorted(map(key, ob.semantic_rows(c))), sorted(map(key, ob.layer_rows(self.conn, "restricted")[0])))
        self.assertEqual({r[5] for r in ob.semantic_rows(c)}, {"proposed"})   # nothing imported is approved

    @unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
    def test_yaml_file_round_trip(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "m.yaml")
            ob.dump(self.doc, p)
            rows, rec = ob.import_doc(ob.load(p))
        self.assertEqual(sorted(rows), sorted(ob.layer_rows(self.conn, "restricted")[0]))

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

    def test_fields_added_or_removed_elsewhere_are_reported(self):   # R9
        ed = rt(self.doc)
        hw = next(d for d in ed["datasets"] if d["name"] == "hwclm")
        hw["fields"].append({"name": "paid_year", "expression": {"sql": "SUBSTRING(paid_date, 1, 4)"}, "dimension": {"is_time": True}})
        hw["fields"] = [f for f in hw["fields"] if f["name"] != "adj_type"]
        rows, rec = ob.import_doc(ed)
        st = {i["item"]: i["status"] for i in rec["items"]}
        self.assertEqual(st.get("hwclm.paid_year"), "proposed")
        self.assertEqual(st.get("hwclm.adj_type"), "not applied")
        self.assertIn(("field:paid_year", sl.P + "formula", "SUBSTRING(paid_date, 1, 4)"), {r[:3] for r in rows})
        self.assertNotIn(("field:adj_type", sl.P + "role", "dimension"), {r[:3] for r in rows})   # its rows left with it
        self.assertFalse([i for i in rec["items"] if i["status"] == "refused"])   # a removal isn't tampering
        self.assertFalse(any(r[0] == "kind:hwclm" for r in rows if r[7] and r[7].startswith("ossie import")))

    def test_object_added_elsewhere_is_mapped(self):
        ed = rt(self.doc)
        ed["datasets"].append({"name": "budget", "source": "finance.public.budget", "primary_key": ["month"],
                               "fields": [{"name": "month", "expression": {"sql": "month"}, "dimension": {"is_time": True}}],
                               "metrics": [{"name": "budget_usd", "expression": {"sql": "SUM(source.amount)"}}]})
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
                self.assertEqual(ob.compare_docs(doc, back[0]), [])
                if HAVE_JSONSCHEMA:
                    self.assertEqual(ob.check_schema(back[0]), [])

    def test_two_part_key_keeps_its_column_pairs_in_order(self):   # Codex 1097
        doc = {"version": ob.OSSIE_VERSION, "name": "pairs", "datasets": [
            {"name": "lines", "source": "s.lines", "primary_key": ["line_id"], "fields": [
                {"name": "line_id", "expression": {"sql": "line_id"}}, {"name": "order_no", "expression": {"sql": "order_no"}},
                {"name": "region", "expression": {"sql": "region"}}]},
            {"name": "orders", "source": "s.orders", "primary_key": ["order_no", "region"], "fields": [
                {"name": "order_no", "expression": {"sql": "order_no"}}, {"name": "region", "expression": {"sql": "region"}}]}],
            "relationships": [{"name": "line_order", "from": "lines", "to": "orders",
                               "from_columns": ["order_no", "region"], "to_columns": ["order_no", "region"]}]}
        rows, rec = ob.import_doc(doc)
        self.assertFalse(rec.get("refused"))
        c = fresh()
        ob.admit(c, rows, "in", "2025-12-01T00:00:00Z")
        back = ob.export_imported(c)[0]
        self.assertEqual(ob.compare_docs(doc, back), [])
        # negative control: swap only the target-side order; both copies pass check_doc, the comparison must not
        swapped = json.loads(json.dumps(doc))
        swapped["relationships"][0]["to_columns"] = ["region", "order_no"]
        self.assertEqual(ob.check_doc(swapped), [])
        diffs = ob.compare_docs(doc, swapped)
        self.assertEqual(len(diffs), 1)
        self.assertIn("line_order column pairs", diffs[0])
        many = json.loads(json.dumps(doc))
        many["relationships"][0]["cardinality"] = "ManyToMany"
        self.assertEqual(ob.compare_docs(doc, many), ["relationship line_order cardinality None became ManyToMany"])
        dropped = json.loads(json.dumps(doc))
        dropped["datasets"][0]["fields"].pop()
        self.assertIn("dataset lines field region only in first", ob.compare_docs(doc, dropped))

    def test_one_to_one_is_declared_only_when_the_data_holds_it(self):   # BEAST 540, Codex 1099
        conn, d = ob.demo_store()
        doc, rec = ob.export(conn, d.LATER_AT, "internal", name="hw")
        rel = next(r for r in doc["relationships"] if r["name"] == "join_hwclm_prior")
        hw = next(x for x in doc["datasets"] if x["name"] == "hwclm")
        # the planted repeated reversal (two versions name one prior) breaks one-to-one: say so, send ManyToOne
        self.assertEqual(rel["cardinality"], "ManyToOne")
        self.assertNotIn(["prior_version"], hw.get("unique_keys") or [])
        line = [i for i in rec["items"] if i["item"] == "edge:join-hwclm-prior"]
        self.assertEqual([i["status"] for i in line], ["fallback"])
        self.assertIn("repeats", line[0]["detail"])
        self.assertEqual(key_coverage_warnings(doc), [])
        # control: take the repeat away and the declaration holds, with the key it needs
        conn.execute("DELETE FROM star_fact_hwclm WHERE rowid = (SELECT MAX(rowid) FROM star_fact_hwclm WHERE prior_version = "
                     "(SELECT prior_version FROM star_fact_hwclm WHERE prior_version IS NOT NULL GROUP BY 1 HAVING COUNT(*) > 1))")
        doc2, rec2 = ob.export(conn, d.LATER_AT, "internal", name="hw")
        rel2 = next(r for r in doc2["relationships"] if r["name"] == "join_hwclm_prior")
        hw2 = next(x for x in doc2["datasets"] if x["name"] == "hwclm")
        self.assertEqual(rel2["cardinality"], "OneToOne")
        self.assertIn(["prior_version"], hw2.get("unique_keys") or [])
        self.assertEqual(key_coverage_warnings(doc2), [])
        if HAVE_JSONSCHEMA:
            self.assertEqual(ob.check_schema(doc2), [])
        # and the rule itself bites: a one-to-one with no key on its from side is reported
        bad = rt(doc2)
        next(x for x in bad["datasets"] if x["name"] == "hwclm").pop("unique_keys")
        self.assertEqual(len(key_coverage_warnings(bad)), 1)

    def test_import_reads_source_columns_and_fields_apart(self):   # R7, R8
        doc = {"version": ob.OSSIE_VERSION, "name": "m", "datasets": [{"name": "o", "source": "s.o", "primary_key": ["id"], "fields": [
            {"name": "id", "expression": {"sql": "id"}}, {"name": "gross", "expression": {"sql": "net"}},
            {"name": "amount", "expression": {"sql": "amt_usd"}}, {"name": "calc", "expression": {"sql": "a + b"}}],
            "metrics": [{"name": "m_src", "expression": {"sql": "SUM(source.gross)"}},
                        {"name": "m_fld", "expression": {"sql": "SUM(gross)"}},
                        {"name": "m_dist", "expression": {"sql": "SUM(DISTINCT gross)"}},
                        {"name": "m_calc", "expression": {"sql": "SUM(calc)"}}]}],
               "metrics": [{"name": "m_model", "expression": {"sql": "SUM(o.amount)"}}]}
        rows, rec = ob.import_doc(doc)
        by = {}
        for r in rows:
            by.setdefault(r[0], {})[r[1].replace(sl.P, "")] = r[2]
        self.assertEqual(by["field:m_src"]["source_attr"], "gross")   # source.x is a column as written
        self.assertEqual(by["field:m_fld"]["source_attr"], "net")     # a field maps through its expression
        self.assertEqual(by["field:m_model"]["source_attr"], "amt_usd")
        for n in ("m_dist", "m_calc"):
            self.assertNotIn("aggregation", by["field:" + n])
            self.assertEqual(by["field:" + n]["status"], "not_built")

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


class CommandLine(unittest.TestCase):   # BEAST 540: the roundtrip command, through its real entry point
    def run_cli(self, *args):
        import io
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = ob.main(list(args))
        return code, buf.getvalue()

    def test_roundtrip_of_a_derpybase_file_refuses_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "back.yaml")
            code, text = self.run_cli("roundtrip", os.path.join(HERE, "examples", "heronwood_claims.yaml"), out)
            self.assertEqual(code, 2)
            self.assertFalse(os.path.exists(out))   # no partial output
            msg = json.loads(text)
            self.assertEqual(msg["refused"], "roundtrip")
            self.assertIsNone(msg["wrote"])
            self.assertEqual(msg["receipt"][0]["status"], "native")
            self.assertIn("restored exactly", msg["receipt"][0]["detail"])

    def test_roundtrip_of_a_foreign_model_writes_it_back(self):
        if not HAVE_YAML:
            self.skipTest("PyYAML not installed")
        src = os.path.join(HERE, "fixtures", "apache", "tpcds_semantic_model.yaml")
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "back.yaml")
            code, _ = self.run_cli("roundtrip", src, out)
            self.assertEqual(code, 0)
            self.assertEqual(ob.compare_docs(ob.load(src), ob.load(out)), [])
            self.assertEqual(rt(ob.load(out)), rt(ob.load(src)))

    def test_roundtrip_refuses_a_broken_file_without_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "bad.json")
            with open(bad, "w") as f:
                json.dump({"version": ob.OSSIE_VERSION, "name": "x", "datasets": [{"name": "a"}, {"name": "a"}]}, f)
            out = os.path.join(tmp, "back.yaml")
            code, _ = self.run_cli("roundtrip", bad, out)
            self.assertEqual(code, 2)
            self.assertFalse(os.path.exists(out))



class KindsMatchExactly(unittest.TestCase):   # NB64 (lens R2): kind hw_x never reads hwax: or HW_X: rows
    def test_kind_hw_x_does_not_match_hwax_or_HW_X(self):
        c = fresh()
        sl.admit_rows(c, "dict", [("term:amt", a, v) for a, v in (("meaning", "amount"), ("type", "decimal"), ("unit", "USD"),
                                  ("owner", "t"), ("grain", "row"), ("period_anchor", "amt"))], T0)
        dated = lambda e: (e, "amt", "1", "2024-01-01", "2024-12-31")  # noqa: E731
        sl.admit_rows(c, "data", [dated("hwax:1"), dated("HW_X:1"), ("Field:x", "amt", "2")], "2024-01-02T00:00:00Z",
                      origin="observed")
        self.assertFalse(ob._dated(c, "hw_x"))   # only hwax:/HW_X: rows are dated
        self.assertNotIn("Field:x", [r[0] for r in ob.semantic_rows(c)])   # a data row, not a field: prefixes match case-exactly
        sl.admit_rows(c, "data2", [dated("hw_x:1")], "2024-01-03T00:00:00Z", origin="observed")
        self.assertTrue(ob._dated(c, "hw_x"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
