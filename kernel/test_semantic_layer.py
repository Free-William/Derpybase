# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for semantic_layer v0.1 (draft), on the stage-A Heronwood demo store. Each test has a known-bad case
it must catch (the pilot rule). Run: python test_semantic_layer.py   (exits non-zero on any failure or if none ran)."""
import csv
import glob
import os
import sys
from collections import Counter
from decimal import Decimal

import derpybase_mini as k
import semantic_demo as demo
import semantic_layer as sl

CHECKS = {"n": 0, "failed": []}


def check(name, cond):
    CHECKS["n"] += 1
    if not cond:
        CHECKS["failed"].append(name)
        print("FAIL", name)


def serves_or_eligible(r, surface):
    return (r.get("served_by") or {}).get("surface") == surface or any(
        a["surface"] == surface and a["eligible"] for a in r.get("alternatives", []))


def fresh():
    conn, wit = demo.build()
    return conn, wit


Q = {"measures": ["paid_amount"], "dimensions": ["service_month", "claim_form"]}


def t1_witnesses_and_equivalence():
    conn, wit = fresh()
    check("all tuned surfaces pass their witness", all(not bad for bad in wit.values()))
    base = sl.plan(conn, dict(Q, force_surface="surface:tall"), record=False)
    for s in ("surface:tall_by_kind", "surface:wide_view", "surface:wide_table", "surface:paid_by_service_month_form"):
        r = sl.plan(conn, dict(Q, force_surface=s), record=False)
        check("same rows on %s as on S0" % s, r["rows"] == base["rows"])
    # known-bad: a rollup asked for a non-additive measure must not be eligible
    r = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["claim_form"]})
    check("rollup never serves a distinct count", r["served_by"]["form"] != "rollup")
    alt = [a for a in r["alternatives"] if a["form"] == "rollup"][0]
    check("and the reason says why", "additive" in alt["reason"])


def t2_planner_prefers_cheapest_and_explains():
    conn, _ = fresh()
    r = sl.plan(conn, Q)
    check("rollup chosen for its own grain", r["served_by"]["form"] == "rollup")
    check("S0 always eligible", any(a["surface"] == "surface:tall" and a["eligible"] for a in r["alternatives"]))
    check("intake never chosen for a governed answer",
          any(a["form"] == "intake" and not a["eligible"] for a in r["alternatives"]))
    check("receipt written", len(k.receipts(conn, r["receipt"])) >= 9)


def t3_two_clocks():
    conn, _ = fresh()
    req = {"measures": ["paid_amount"], "dimensions": ["claim_form"], "filters": {"service_month": "2024-01"}}
    now = sl.plan(conn, req)
    then = sl.plan(conn, dict(req, known_at="2024-04-06T00:00:00Z"))
    check("a later reversal changes January as known now", now["rows"] != then["rows"])
    check("earlier cutoff is not served by a current-only or later snapshot",
          then["served_by"]["form"] in ("tall", "tall_partitioned"))
    s0 = sl.plan(conn, dict(req, known_at="2024-04-06T00:00:00Z", force_surface="surface:tall"), record=False)
    check("S1 agrees with S0 at the earlier cutoff", s0["rows"] == then["rows"])


def t4_shape_change_drops_surface():
    conn, _ = fresh()
    demo.later_batch(conn)
    r = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"]})
    wide = [a for a in r["alternatives"] if a["surface"] == "surface:wide_view"][0]
    check("wide view leaves routing when a member's plan changes on its own date", not wide["eligible"] and "shape changed" in wide["reason"])
    vals = {row["plan_code"] for row in r["rows"]}
    check("both plans appear, each on its own dates", {"HMO-ADV", "HMO-ADV-PLUS"} <= vals)
    # known-bad: forcing the broken wide view is refused, not silently served
    f = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "force_surface": "surface:wide_view"}, record=False)
    check("forcing a surface whose shape broke is refused", f["status"] == "refused: no eligible surface")


def t5_holds_survive():
    conn, _ = fresh()
    demo.later_batch(conn)
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["bill_kind"], "filters": {"service_month": "2025-09"}})
    check("unknown bill kind shown as held, amount kept", r["rows"] == [{"bill_kind": "(held)", "paid_amount": 64.0}])
    check("hold counted", r["holds"] and r["holds"][0]["code"] == "HOLD-UNKNOWN-CODE")


def t6_refusals():
    conn, _ = fresh()
    check("role-played 'month' is held, not guessed",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["month"]})["status"] == "held: ambiguous name")
    r = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["paid_month"]})
    page = sl.field_page(conn, "claim_count")
    check("avoid_with refuses, citing the page's rule", r["status"] == "refused: pairing" and r["refusal_reason"] in page)
    check("restricted field refused for internal audience",
          sl.plan(conn, {"measures": ["claimant_count"], "dimensions": ["birth_year"]})["status"] == "refused: audience")
    check("restricted field allowed for restricted audience",
          sl.plan(conn, {"measures": ["claimant_count"], "dimensions": ["birth_year"], "audience": "restricted"})["status"] == "answered")
    check("a dimension isn't a measure",
          sl.plan(conn, {"measures": ["claim_form"]})["status"] == "refused: not a measure")


def t7_proposed_never_leaks():
    conn, _ = fresh()
    sl.admit_rows(conn, "new-measure", [("term:avg_paid", "meaning", "proposed average"), ("term:avg_paid", "type", "decimal"),
                                       ("term:avg_paid", "unit", "USD"), ("term:avg_paid", "grain", "claim"),
                                       ("term:avg_paid", "period_anchor", "service_from")], "2025-10-07T00:00:00Z", origin="inferred")
    sl.admit_rows(conn, "new-field", [("field:avg_paid", "role", "measure"), ("field:avg_paid", "entity_kind", "hwclm"),
                                     ("field:avg_paid", "source_attr", "paid_delta"), ("field:avg_paid", "aggregation", "sum"),
                                     ("field:avg_paid", "additivity", "additive"), ("field:avg_paid", "sensitivity", "internal")],
                  "2025-10-07T00:00:00Z", origin="inferred")
    check("proposed measure refused outside preview",
          sl.plan(conn, {"measures": ["avg_paid"]})["status"] == "refused: unapproved definition")
    # Codex 928: a preview is never an answer. The governed entry point refuses it; the synthetic one labels it.
    check("plan() refuses a preview request", sl.plan(conn, {"measures": ["avg_paid"], "preview": True})["status"].startswith("refused"))
    sp = sl.synthetic_preview(conn, {"measures": ["avg_paid"], "preview": True})
    check("a synthetic preview may use it, labelled", sp["synthetic"] and sp["status"] == "synthetic preview")


def t8_formulas():
    conn, _ = fresh()
    check("sum of a USD decimal is additive", sl.compile_formula(conn, "sum(paid_delta)")["additivity"] == "additive")
    r = sl.compile_formula(conn, "ratio(sum(paid_delta), count_distinct(member_key))")
    check("ratio is non-additive with a combined unit", r["ok"] and r["additivity"] == "non_additive" and "per" in r["unit"])
    check("avg refused with the ratio-of-sums reason", "ratio" in sl.compile_formula(conn, "avg(paid_delta)")["reason"])
    check("sum of a code refused", not sl.compile_formula(conn, "sum(bill_kind)")["ok"])


def t9_proposals_keep_last_valid():
    conn, _ = fresh()
    pid = sl.propose(conn, "field:paid_amount", "label", "Paid (net)", "ui:someone", "2025-10-07T00:00:00Z")
    check("approved label unchanged while a proposal waits", sl.field(conn, "paid_amount")["label"] == "Paid amount (settled)")
    check("proposal visible on the desk", any(p["entity"] == pid and p["approval"] == "proposed"
                                              for p in sl._rows(conn, "SELECT * FROM sem_proposals")))
    sl.accept_proposal(conn, pid, "a person (demo)", "2025-10-08T00:00:00Z")
    check("accepted proposal changes the label", sl.field(conn, "paid_amount")["label"] == "Paid (net)")


def t10_synthetic_preview_is_labelled_and_gated():
    conn, _ = fresh()
    p = sl.synthetic_preview(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form", "bill_kind"]}, effort=2)
    check("synthetic rows are labelled", p["synthetic"] and p["label"].startswith("SYNTHETIC"))
    real = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form", "bill_kind"]})
    check("effort 2 uses only combinations that occur", {(r["claim_form"], r["bill_kind"]) for r in p["rows"]} ==
          {(r["claim_form"], r["bill_kind"]) for r in real["rows"]})
    check("preview refuses what the answer would refuse",
          sl.synthetic_preview(conn, {"measures": ["claim_count"], "dimensions": ["paid_month"]})["rows"] == [])
    prof = sl.profile(conn, "internal")
    check("profile leaves out fields the audience can't read", "birth_year" not in prof["fields"])
    check("dimension frequencies are exact", sum(v["count"] for v in prof["fields"]["claim_form"]["values"]) == 281)


def t11_trees_and_flows():
    conn, _ = fresh()
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form", "bill_kind"], "shape": "tree"})
    check("tree answered from the same governed rows", r["status"] == "answered" and r["graph"]["nodes"])
    total = sum(n["weight"] for n in r["graph"]["nodes"] if n["level"] == 0)
    check("tree widths add up to the table total", round(total, 2) == round(sum(x["paid_amount"] for x in r["rows"]), 2))
    # known-bad: a Sankey of distinct counts would double count across branches
    check("flow refuses a non-additive measure", sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["claim_form", "bill_kind"],
                                                                "shape": "flow"})["status"].startswith("refused"))
    check("tree refuses a pair with no hierarchy row", sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form", "service_month"],
                                                                     "shape": "tree"})["status"] == "refused: not a hierarchy")
    g = sl.model_graph(conn)
    check("model graph has folders, kinds and the join", {"folder", "entity_kind", "field"} <= {n["type"] for n in g["nodes"]}
          and any(e["kind"] == "joins" for e in g["edges"]))


def t12_boolean_key_sets():
    conn, _ = fresh()
    ks = sl.keyset(conn, "zip3 = 022 and sex = F", "member")
    by_hand = {r[0] for r in conn.execute("SELECT a.entity FROM current a JOIN current b ON a.entity = b.entity WHERE a.attr='zip3'"
                                          " AND a.value='022' AND b.attr='sex' AND b.value='F' AND a.approval='approved'"
                                          " AND b.approval='approved'")}
    check("and is set intersection", set(r[0] for r in conn.execute("SELECT entity FROM " + ks["table"])) == by_hand)
    a = sl.keyset(conn, "has(plan_code)", "member")
    n = sl.keyset(conn, "not has(plan_code)", "member")
    check("not is the exact complement", a["count"] + n["count"] == a["of"])
    check("lacks(x) equals not has(x)", sl.keyset(conn, "lacks(bill_kind)", "hwclm")["count"] == sl.keyset(conn, "not has(bill_kind)", "hwclm")["count"])
    check("each atom reports its own count", [x["atom"] for x in ks["atoms"]] == ["zip3 = 022", "sex = F"])
    check("numbers compare as numbers", sl.keyset(conn, "paid_delta < 0", "hwclm")["count"] ==
          conn.execute("SELECT COUNT(DISTINCT entity) FROM current WHERE attr='paid_delta' AND CAST(value AS REAL) < 0").fetchone()[0])
    # known-bad: a restricted attribute, or one no field describes, must never filter keys for a narrower audience
    check("restricted attribute refused", sl.keyset(conn, "birth_date < 1960-01-01", "member")["status"] != "ok")
    check("restricted attribute allowed for restricted audience",
          sl.keyset(conn, "birth_date < 1960-01-01", "member", audience="restricted")["status"] == "ok")
    check("attribute without a field is denied by default", "deny" in sl.keyset(conn, "crosswalk_id = x", "member")["status"])
    check("bad grammar refused, not guessed", sl.keyset(conn, "zip3 = 022 and (sex = F", "member")["status"] != "ok")
    # The list form the interface sends compiles to the same set.
    lf = sl.key_filter(conn, "member", [{"op": "AND", "attribute": "zip3", "value": "022"},
                                        {"op": "AND NOT", "attribute": "sex", "value": "M"}])
    tf = sl.keyset(conn, "zip3 = 022 and not sex = M", "member")
    check("list form equals text form", lf["count"] == tf["count"] and lf["receipt"])
    check("key_filter writes a receipt", conn.execute("SELECT COUNT(*) FROM receipts WHERE run_id = ?", (lf["receipt"],)).fetchone()[0] == 4)
    # Into the planner: the same answer on every eligible surface, and the rollup steps aside.
    req = {"measures": ["paid_amount"], "dimensions": ["claim_form"], "keyset": {"kind": "member", "expr": "zip3 = 022 and sex = F"}}
    base = sl.plan(conn, dict(req, force_surface="surface:tall"), record=False)
    for s in ("surface:tall_by_kind", "surface:wide_view", "surface:wide_table", "surface:star"):
        check("key set gives the same rows on %s" % s, sl.plan(conn, dict(req, force_surface=s), record=False)["rows"] == base["rows"])
    r = sl.plan(conn, req)
    check("rollup steps aside for a key set", r["served_by"]["form"] != "rollup" and
          "no keys" in [x for x in r["alternatives"] if x["form"] == "rollup"][0]["reason"])
    check("served_by names the semi-join", "semi-join" in r["served_by"]["keyset"])
    full = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"]}, record=False)
    check("the key set narrows the answer", sum(x["paid_amount"] for x in r["rows"]) < sum(x["paid_amount"] for x in full["rows"]))
    check("a restricted key set refuses the whole query",
          sl.plan(conn, dict(req, keyset={"kind": "member", "expr": "birth_date < 1960-01-01"}))["status"].startswith("refused: key set"))
    demo.later_batch(conn)
    check("held(attr) finds keys with a held fact", sl.keyset(conn, "held(bill_kind)", "hwclm")["count"] == 1)


def t13_generated_star():
    conn, _ = fresh()
    q = {"measures": ["claim_count"], "dimensions": ["plan_code", "zip3"]}
    r = sl.plan(conn, q)
    check("the star serves joins when it's cheapest", r["served_by"]["surface"] == "surface:star")
    check("star keeps the gap label", any(x["plan_code"] == "(none on anchor date)" for x in
                                          sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"]})["rows"]))
    # known-bad 1: a star keyed on the wrong date must not answer a measure dated by another
    sl.build_star(conn, "hwclm", "member", "paid_date", "member_key", demo.SURFACES_AT)
    sl.witness(conn, "surface:star", demo.WITNESS_REQUESTS, demo.SURFACES_AT)
    r = sl.plan(conn, q)
    check("star keyed on paid_date doesn't serve a service-dated measure", r["served_by"]["surface"] != "surface:star")
    alt = [a for a in r["alternatives"] if a["surface"] == "surface:star"][0]
    check("and says which date it was keyed on", "paid_date" in alt["reason"])
    # known-bad 2: a star with one surrogate key pointed at the wrong row fails its witness
    sl.build_star(conn, "hwclm", "member", "service_from", "member_key", demo.SURFACES_AT)
    conn.execute("UPDATE star_fact_hwclm SET dim_sk = (SELECT MAX(dim_sk) FROM star_dim_member) WHERE entity = "
                 "(SELECT MIN(entity) FROM star_fact_hwclm WHERE dim_sk IS NOT NULL AND dim_sk <> (SELECT MAX(dim_sk) FROM star_dim_member))")
    bad = sl.witness(conn, "surface:star", demo.WITNESS_REQUESTS, demo.SURFACES_AT)
    check("a wrong surrogate key fails the witness", bool(bad))
    check("and a failed star never serves", sl.plan(conn, q)["served_by"]["surface"] != "surface:star")


def t14_codex_928_boundaries():
    conn, _ = fresh()
    q = {"measures": ["claim_count"], "dimensions": ["plan_code"]}
    # a caller can't borrow the witness runner's override
    sl.build_star(conn, "hwclm", "member", "service_from", "member_key", demo.SURFACES_AT)
    r = sl.plan(conn, dict(q, force_surface="surface:star", witnessing=True), record=False)
    check("'witnessing' in a request is ignored", r["status"] == "refused: no eligible surface")
    # a verdict belongs to one build
    sl.witness(conn, "surface:star", demo.WITNESS_REQUESTS, demo.SURFACES_AT)
    check("rebuilt star passes its own witness", serves_or_eligible(sl.plan(conn, q), "surface:star"))
    sl.admit_rows(conn, "rebuild-sim", [("surface:star", "built_at", "1")], demo.SURFACES_AT, origin="observed", source="test")
    r = sl.plan(conn, q)
    alt = [a for a in r["alternatives"] if a["surface"] == "surface:star"][0]
    check("a verdict for another build doesn't count", "not this build" in alt["reason"])
    sl.set_witness(conn, "surface:star", "passed", demo.SURFACES_AT, built_at="1", applicable=1)
    alt = [a for a in sl.plan(conn, q)["alternatives"] if a["surface"] == "surface:star"][0]
    check("one applicable request isn't enough", "at least" in alt["reason"])
    # audience before diagnostics: nothing about a restricted field is described
    r = sl.plan(conn, {"measures": ["claimant_count"], "dimensions": ["birth_year"]})
    check("restricted field refused at Q1, before Q2 to Q5", r["status"] == "refused: audience" and
          not any(st["joint"].startswith(("Q2", "Q3", "Q4", "Q5")) for st in r["steps"]))
    # the Boolean universe
    check("anyattr resolves the attributes it reads (date type includes a restricted one)",
          sl.keyset(conn, "anyattr(type=date)", "member")["status"] != "ok")
    ex = sl.keyset(conn, "approval(zip3) = proposed", "member")
    check("proposed provenance is labelled exploration", ex["status"] == "ok" and ex["exploration"])
    r = sl.plan(conn, dict(q, keyset={"kind": "member", "expr": "approval(zip3) = proposed"}))
    check("an exploration key set can't filter a governed answer", r["status"] == "refused: key set is exploration only")
    check("key sets say what 'not' is relative to", "relative to" in sl.keyset(conn, "not sex = F", "member")["universe"])
    # holds scoped to the kinds a question reads, and versions named in the receipt
    demo.later_batch(conn)
    check("member-only holds exclude claim holds", not [h for h in sl.hold_counts(conn, "9999-12-31T23:59:59Z", kinds={"member"})
                                                        if h["attr"] == "bill_kind"])
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["bill_kind"]})
    check("receipt names data and definition revisions", r["versions"]["definition_revision"] > 0 and
          "data_revision" in conn.execute("SELECT detail FROM receipts WHERE run_id = ? AND name = 'Q9 receipt'",
                                          (r["receipt"],)).fetchone()[0])
    check("held slice says how far it's scoped", "not yet narrowed" in r["holds_scope"])


def t15_polyglot_every_architecture_agrees():
    conn, wit = fresh()
    # every generated architecture answers like the tall table on every request its contract covers
    for name, bad in wit.items():
        check("%s passes its witness" % name, not bad)
    forms = {s["form"] for s in sl._rows(conn, "SELECT form FROM sem_surfaces WHERE witness = 'passed'")}
    check("star, snowflake, one big table, time series, graph, documents and index are all live",
          {"star", "snowflake", "obt", "timeseries", "graph", "document", "inverted_index", "rollup"} <= forms)
    served = {r["dimensions"][0] + "/" + r["measures"][0]: sl.plan(conn, r, record=False)["served_by"]["form"] for r in demo.WITNESS_REQUESTS}
    check("the planner routes to several architectures", len(set(served.values())) >= 5)
    # multi-hop: claim -> provider -> practice is one path; the snowflake and one big table agree with S0 on it
    q = {"measures": ["paid_amount"], "dimensions": ["practice_name", "claim_form"]}
    base = sl.plan(conn, dict(q, force_surface="surface:tall"), record=False)
    check("two-hop path is named in Q4", "practice on practice_key" in [x for x in base["steps"] if x["joint"] == "Q4 path"][0]["detail"])
    for s in ("surface:tall_by_kind", "surface:snowflake", "surface:obt"):
        check("practice by form on %s equals S0" % s, sl.plan(conn, dict(q, force_surface=s), record=False)["rows"] == base["rows"])
    # known-bad: a second path to practice (say, claims also naming a practice directly) is refused, not guessed
    sl.admit_rows(conn, "bad-path", [("edge:join-bad", "from", "kind:hwclm"), ("edge:join-bad", "kind", sl.P + "joins"),
                                     ("edge:join-bad", "to", "kind:practice"), ("edge:join-bad", "rule", "invented"),
                                     ("edge:join-bad", "join_from", "bill_kind"), ("edge:join-bad", "cardinality", "many_to_one")],
                  demo.LATER_AT)
    check("two routes are refused", sl.plan(conn, q, record=False)["status"] == "refused: no single join path")


def t16_polyglot_known_bad_builds_fail():
    conn, _ = fresh()
    sb, at = "surface:", demo.SURFACES_AT
    # one big table: one wrong cell
    conn.execute('UPDATE obt SET "provider.specialty" = \'Cardiology\' WHERE entity = (SELECT MIN(entity) FROM obt WHERE "provider.specialty" <> \'Cardiology\')')
    check("a wrong cell in the one big table fails its witness", bool(sl.witness(conn, sb + "obt", demo.WITNESS_REQUESTS, at)))
    # snowflake: a provider moved to another practice
    conn.execute("UPDATE sf_provider SET practice_key = 'practice:gullwing-orthopedics' WHERE entity = (SELECT MIN(entity) FROM sf_provider)")
    check("a wrong snowflake key fails its witness", bool(sl.witness(conn, sb + "snowflake", demo.WITNESS_REQUESTS, at)))
    # time series: one member-month dropped
    conn.execute("DELETE FROM ts_member WHERE rowid = (SELECT MIN(rowid) FROM ts_member)")
    check("a missing member-month fails its witness", bool(sl.witness(conn, sb + "timeseries_member", demo.WITNESS_REQUESTS, at)))
    # graph: one edge pointed elsewhere
    conn.execute("UPDATE g_edges SET dst = 'provider:9000104666' WHERE attr = 'provider_key' AND dst = (SELECT MIN(dst) FROM g_edges"
                 " WHERE attr = 'provider_key' AND dst IN (SELECT entity FROM current WHERE attr = 'specialty' AND value = 'Cardiology'))")
    check("a wrong graph edge fails its witness", bool(sl.witness_aux(conn, sb + "graph", demo.GRAPH_CASES, at)))
    # inverted index: one stale entry
    conn.execute("UPDATE si_values SET value = 'M' WHERE kind = 'member' AND attr = 'sex' AND entity IN (SELECT entity FROM si_values"
                 " WHERE attr = 'zip3' AND value = '022')")
    check("a stale index entry fails its witness", bool(sl.witness_aux(conn, sb + "value_index", demo.INDEX_CASES, at)))
    # documents: one edited document
    conn.execute("UPDATE sd_hwclm SET doc = replace(doc, '141.60', '999.99') WHERE grp = 'HW-0502323'")
    check("an edited document fails its witness", bool(sl.witness_aux(conn, sb + "documents", demo.DOC_CASES, at)))
    # and none of them serve once failed
    check("failed one big table never serves", not serves_or_eligible(sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["specialty"]},
                                                                          record=False), sb + "obt"))
    check("failed graph steps aside", "graph" not in sl.keyset(conn, demo.GRAPH_CASES[0][1], "member")["served_by"])
    check("failed index steps aside", "inverted_index" not in sl.keyset(conn, "sex = F", "member")["served_by"])
    check("failed documents step aside", sl.document(conn, "HW-0502323", record=False)["served_by"] == "surface:tall")


def t17_polyglot_contracts_and_staleness():
    conn, _ = fresh()
    ts = {"measures": ["member_months"], "dimensions": ["coverage_month"]}
    r = sl.plan(conn, ts, record=False)
    check("member months are served by the time series", r["served_by"]["form"] == "timeseries")
    star = [a for a in r["alternatives"] if a["surface"] == "surface:star"][0]
    check("a star can't answer a member-month question", not star["eligible"])
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"]}, record=False)
    t = [a for a in r["alternatives"] if a["form"] == "timeseries"][0]
    check("the time series answers entity-month questions only", "entity-month" in t["reason"])
    # known-bad: a calendar key with a non-series measure would read nothing; it's refused at Q2
    bad = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["coverage_month"]}, record=False)
    check("coverage month with paid amount is refused", bad["status"] == "refused: series key without a series measure")
    # known-bad: a provider gaining a validity span retires the snowflake (it assumed undated providers)
    sl.admit_rows(conn, "LATER-PRV", [("provider:9000104037", "specialty", "Family medicine", "2025-01-01", "9999-12-31")], demo.LATER_AT,
                  origin="observed", source="invented demo batch")
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["provider_kind"]}, record=False)
    check("a dated provider row retires the snowflake", r["served_by"]["surface"] != "surface:snowflake")
    # every generated surface predates the batch: aux surfaces step aside too, and answers fall back to S0
    check("stale graph steps aside", sl.keyset(conn, demo.GRAPH_CASES[0][1], "member")["served_by"] == "tall")
    check("stale documents step aside", sl.document(conn, "HW-0502323", record=False)["served_by"] == "surface:tall")
    # audience: a path through an attribute with no readable field is refused before it runs
    check("via() checks every attribute on the path", "deny by default" in sl.keyset(conn, "via(~member_key/provider_key/npi) = 1", "member")["status"])
    check("restricted end of a path is refused", "restricted" in sl.keyset(conn, "via(member_key/birth_date) < 1950-01-01", "hwclm")["status"])
    d = sl.document(conn, "HW-0502323", record=False)
    check("documents leave out what the audience can't read",
          d["withheld"] > 0 and all("birth_date" not in v["related"]["member"]["attrs"] for v in d["doc"]["versions"]))


def t18_stitched_ratio():
    conn, _ = fresh()
    r = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month", "plan_code"]})
    check("PMPM is answered", r["status"] == "answered")
    parts = r["served_by"]["parts"]
    check("its parts come from two architectures", sl._rows(conn, "SELECT COUNT(DISTINCT form) AS n FROM sem_surfaces WHERE entity IN (?, ?)",
                                                          tuple(parts.values()))[0]["n"] == 2)
    check("month conforms by role: service month and coverage month", "service_month as month" in r["steps"][1]["detail"]
          and "coverage_month as month" in r["steps"][1]["detail"])
    row = [x for x in r["rows"] if x["month"] == "2024-03" and x["plan_code"] == "HMO-ADV"][0]
    paid = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"], "filters": {"service_month": "2024-03"}}, record=False)
    mm = sl.plan(conn, {"measures": ["member_months"], "dimensions": ["plan_code"], "filters": {"coverage_month": "2024-03"}}, record=False)
    p = [x for x in paid["rows"] if x["plan_code"] == "HMO-ADV"][0]["paid_amount"]
    m = [x for x in mm["rows"] if x["plan_code"] == "HMO-ADV"][0]["member_months"]
    check("PMPM equals the two parts asked separately", row["pmpm"] == round(p / m, 2))
    check("months with no claims yet are blank, not zero", all(x["pmpm"] is None for x in r["rows"] if x["paid_amount"] is None))
    # known-bad: a dimension only one side has
    check("a dimension that doesn't conform is refused", sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["specialty"]},
                                                              record=False)["status"] == "refused: dimension doesn't conform")
    check("a ratio is audience-checked first", sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month"], "audience": "public"},
                                                       record=False)["status"] == "refused: audience")


def t19_review_round_one():
    """Known-bad cases from a fresh-context code review of the polyglot change."""
    conn, _ = fresh()
    # a kind is never pasted into SQL unchecked, and a key set must read at least one attribute
    bad = "zz' UNION SELECT entity FROM store WHERE attr='birth_date' AND entity LIKE '%"
    check("an undeclared kind is refused", "not a declared entity kind" in sl.keyset(conn, "has(sex)", bad, audience="public")["status"])
    check("a key set that reads nothing is refused", "reads no attribute" in sl.keyset(conn, "not anyattr(unit=NOPE)", "member")["status"])
    # drill-down says nothing to an audience that can't read the claim number, and drops unreadable links
    check("a document is refused when its group can't be read", sl.document(conn, "HW-0500981", audience="public", record=False)["status"]
          == "refused: audience")
    # stitch: a key set narrows both parts; a named role-played field keeps its own date
    ks = {"kind": "member", "expr": "zip3 = 022 and sex = F"}
    a = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"]}, record=False)
    b = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"], "keyset": ks}, record=False)
    check("a key set narrows a stitched ratio", b["status"] == "answered" and b["rows"] != a["rows"] and set(b["keyset"]) == {"paid_amount", "member_months"})
    check("paid month is not silently read as service month", sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["paid_month"]},
                                                                       record=False)["status"] == "refused: dimension doesn't conform")
    # one big table covers exactly what it materialised, including keys on the path
    q = {"measures": ["paid_amount"], "dimensions": ["practice_key"]}
    check("one big table answers a path key it covers", sl.plan(conn, q, record=False)["rows"] ==
          sl.plan(conn, dict(q, force_surface="surface:tall"), record=False)["rows"])
    # the index serves only kinds it indexed
    sl.build_value_index(conn, ["member"], demo.SURFACES_AT)
    sl.witness_aux(conn, "surface:value_index", demo.INDEX_CASES[:1] + [("member", "sex = F")], demo.SURFACES_AT)
    check("an index steps aside for a kind it doesn't hold", sl.keyset(conn, "provider_kind = SPEC", "provider")["served_by"] == "tall")
    # a held-only batch moves the revision, so baked labels go stale
    rev = sl.data_revision(conn)
    e = "hwclm:HW-HELD-1#1"
    try:
        sl.admit_rows(conn, "HELD-ONLY", [(e, "claim_form", "ZZZ")], demo.LATER_AT, origin="observed", source="invented")
    except k.Refusal:
        pass
    check("a held-only batch moves the data revision", sl.data_revision(conn) > rev)
    r = sl.plan(conn, Q, record=False)
    check("and the rollup steps aside", r["served_by"]["form"] != "rollup")


def t20_graph_keeps_no_result_apart_from_zero():
    """Known-bad: a row with no eligible result must not become a zero-weight node or edge (dataviz plan, Wave 1.1)."""
    rows = [{"a": "x", "b": "p", "m": 5.0}, {"a": "x", "b": "q", "m": None}, {"a": "y", "b": "q", "m": 0.0}]
    g = sl._graph(rows, ["a", "b"], "m", "flow")
    ids = {n["id"] for n in g["nodes"]}
    check("no eligible result is counted, not drawn", g["no_eligible_result"] == 1 and ("x", "q") not in
          {(e["source"][2:], e["target"][2:]) for e in g["edges"]})
    check("a confirmed zero still draws its node", "a=y" in ids and "b=q" in ids)
    check("weights add only real values", next(n for n in g["nodes"] if n["id"] == "a=x")["weight"] == 5.0)
    t = sl._graph([{"a": "x", "b": "p", "m": 1.0}, {"a": "y", "b": "p", "m": None}], ["a", "b"], "m", "tree")
    check("a second parent seen only on a no-result row is still a tree conflict", len(t["conflicts"]) == 1)


def t21_stored_names_never_become_sql():
    """Blind review run 2, finding 12: names stored as rows are spliced into SQL, so they must be plain identifiers."""
    conn, _ = fresh()
    bad = "claim_form') OR 1=1 --"
    why = None
    try:
        sl.admit_rows(conn, "inject-1", [("field:claim_form", "source_attr", bad)], "2099-01-01T00:00:00Z")
    except k.Refusal as e:
        why = str(e)
    check("a source_attr with quotes and comment marks is refused at the gate", why and "not a valid name" in why)
    check("positive control: the question still answers", sl.plan(conn, Q)["status"] == "answered")
    # a store admitted before the 'name' type existed: the bad row is already there
    conn.execute("UPDATE store SET value = ? WHERE entity = 'field:claim_form' AND attr = ? AND superseded_at IS NULL",
                 (bad, sl.P + "source_attr"))
    r = sl.plan(conn, Q)
    check("an old unsafe row is refused at compile time, before any SQL runs",
          r["status"] == "refused: unsafe name in the semantic rows")


def t22_one_interval_contract():
    """Spec 18.6/19.1 (Will, 2026-12-13): valid_to is the last valid day, read against calendar rows."""
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE s (valid_from TEXT, valid_to TEXT)")
    db.execute("INSERT INTO s VALUES ('2024-01-15', '2024-01-31')")
    day = lambda d: db.execute("SELECT COUNT(*) FROM s WHERE " + sl.covers_day("", "?", "?"), (d, d)).fetchone()[0]
    month = lambda m: db.execute("SELECT COUNT(*) FROM s WHERE " + sl.covers_month("", ":m"), {"m": m}).fetchone()[0]
    check("the last valid day is covered", day("2024-01-31") == 1)
    check("a time on the last valid day is read as that day", day("2024-01-31T23:59") == 1)
    check("the day after isn't", day("2024-02-01") == 0)
    check("the first day is covered, the day before isn't", day("2024-01-15") == 1 and day("2024-01-14") == 0)
    check("the month dimension: January is covered, February isn't", month("2024-01-01") == 1 and month("2024-02-01") == 0)
    check("Python's hop test agrees", sl._valid_on("2024-01-15", "2024-01-31", "2024-01-31T10:00")
          and not sl._valid_on("2024-01-15", "2024-01-31", "2024-02-01"))
    check("Heronwood's exclusive end becomes the last covered day at import; the open sentinel stays open",
          demo.exclusive_end_to_last_day("2024-07-01") == "2024-06-30" and demo.exclusive_end_to_last_day("9999-12-31") == "9999-12-31")


def t23_multi_level_dimensions_are_rows():
    """Will (2026-12-13): date -> week -> month -> year and code -> subgroup -> group are data-dictionary rows: each field
    names its level (transform), how levels nest (hierarchy_parent) and, for codes, each code's parent (dimval rows)."""
    conn, _ = fresh()
    total = lambda rows: round(sum(r["paid_amount"] for r in rows), 2)
    flat = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month"]})
    tree = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_year", "service_quarter", "service_month", "service_day"],
                          "shape": "tree"})
    check("year > quarter > month > day draws as a tree", tree["status"] == "answered")
    check("the tree's leaves add up to the same total as months", total(tree["rows"]) == total(flat["rows"]))
    check("every day sits in its own month, quarter and year", all(
        r["service_day"].startswith(r["service_month"]) and r["service_month"].startswith(r["service_year"])
        and r["service_quarter"] == "%s-Q%d" % (r["service_year"], (int(r["service_month"][5:7]) + 2) // 3) for r in tree["rows"]))
    week = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_week", "service_day"], "shape": "tree"})
    check("a day also rolls up to its week (two parents, one pipe-separated row)", week["status"] == "answered")
    wk = lambda d: conn.execute("SELECT " + sl.transform_sql({"transform": "week"}, "?"), (d,)).fetchone()[0]
    check("a week starts on Monday: Sunday 2024-02-04 is in the week of 2024-01-29; Monday is its own week start",
          wk("2024-02-04") == "2024-01-29" and wk("2024-01-29") == "2024-01-29")
    check("no hierarchy row, no tree: week under month is refused", sl.plan(conn, {"measures": ["paid_amount"], "dimensions": [
        "service_month", "service_week"], "shape": "tree"})["status"] == "refused: not a hierarchy")
    sl.admit_rows(conn, "bad-nest", [("field:service_week", "hierarchy_parent", "service_month")], "2099-01-01T00:00:00Z")
    check("a hierarchy row claiming a week nests in a month is refused: a week can straddle two months",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month", "service_week"], "shape": "tree"})["status"]
          == "refused: levels don't nest")
    # code -> subgroup -> group, one dimval: parent_value row per code
    groups = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["specialty_group", "specialty_subgroup", "specialty"],
                            "shape": "tree"})
    plain = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["specialty"]})
    check("specialty group > subgroup > specialty draws as a tree", groups["status"] == "answered")
    check("the code tree adds up to the plain specialty total", total(groups["rows"]) == total(plain["rows"]))
    check("each specialty sits under its subgroup and group from the rows",
          all(demo.SPECIALTY_SUBGROUP[r["specialty"]] == r["specialty_subgroup"]
              and demo.SUBGROUP_GROUP[r["specialty_subgroup"]] == r["specialty_group"] for r in groups["rows"]))
    up = lambda code: conn.execute("SELECT " + sl.transform_sql(sl.field(conn, "specialty_group"), ":c"), {"c": code}).fetchone()[0]
    check("a code with no parent row shows as (ungrouped), not as missing", up("Dermatology") == "(ungrouped)" and up("Cardiology")
          == "Clinicians")
    check("a missing code stays missing", up(None) is None)
    sl.admit_rows(conn, "loop", [("field:specialty_subgroup", "group_of", "specialty_group")], "2099-01-01T00:00:00Z")
    check("a group_of loop is refused, not followed", sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["specialty_group"]})[
        "status"] == "refused: broken group_of chain")
    check("the exported model names the new levels", {"day", "week", "quarter", "parent"} <= set(
        sl.export_model(conn, "2099-01-01T00:00:00Z")["operators"]["transforms"]))


def _raw_heronwood_csv():
    """Independent Decimal totals computed straight from the frozen Heronwood header CSVs."""
    forms, service, paid = Counter(), Counter(), Counter()
    for path in sorted(glob.glob(os.path.join(demo.INPUTS, "hw_claims_header_*.csv"))):
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                amt = Decimal(r["paid_delta"])
                forms[r["claim_form"]] += amt
                service[r["from_dt"][:7]] += amt
                paid[r["paid_dt"][:7]] += amt
    return sum(forms.values()), dict(forms), dict(service), dict(paid)


def _clone(conn):
    c2 = k.connect()
    c2.deserialize(conn.serialize())
    return c2


def t24_duplicate_measures_and_aliases_p1():
    """Independent review finding P1: requesting a measure twice (by key or caption) must preserve the raw CSV total."""
    expected, forms_csv, _, _ = _raw_heronwood_csv()
    conn, _ = fresh()
    variants = (
        ["paid_amount", "paid_amount"],
        ["paid_amount", "Paid amount (settled)"],
        ["Paid amount (settled)", "paid_amount"],
    )
    for meas in variants:
        for opt in ({}, {"force_surface": "surface:tall"}, {"force_surface": "surface:wide_table"}):
            r = sl.plan(conn, {"measures": meas, **opt}, record=False)
            got = Decimal(str(r["rows"][0]["paid_amount"])) if r["status"] == "answered" else None
            check("P1 %s on %s equals raw CSV total" % (meas, opt.get("force_surface", "auto")),
                  r["status"] == "answered" and got == expected)
    # duplicate dimension aliases also coalesce cleanly and match raw CSV per-form sums
    r_dim = sl.plan(conn, {"measures": ["paid_amount", "Paid amount (settled)"],
                           "dimensions": ["claim_form", "Claim form"]}, record=False)
    by_form = {row["claim_form"]: Decimal(str(row["paid_amount"])) for row in r_dim.get("rows", [])}
    check("P1 duplicate measure + duplicate dimension agrees with raw CSV by form",
          r_dim["status"] == "answered" and by_form == forms_csv)
    check("P1 duplicate measure alias still chooses rollup when eligible",
          r_dim["served_by"]["form"] == "rollup")
    # stitched ratio alias deduplication vs distinct second measure
    r_pmpm_dup = sl.plan(conn, {"measures": ["pmpm", "Paid PMPM"], "dimensions": ["month", "month"]}, record=False)
    r_pmpm_one = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month"]}, record=False)
    check("P1 stitched ratio alias duplicate matches single request",
          r_pmpm_dup["status"] == "answered" and r_pmpm_dup["rows"] == r_pmpm_one["rows"])
    check("P1 stitched ratio with a distinct second measure is still refused",
          sl.plan(conn, {"measures": ["pmpm", "paid_amount"], "dimensions": ["month"]}, record=False)["status"]
          == "refused: a ratio is asked on its own")
    # synthetic preview resolves label-named measures too
    sp = sl.synthetic_preview(conn, {"measures": ["Paid amount (settled)"], "dimensions": ["Claim form"]})
    check("P1 synthetic preview resolves measure and dimension labels",
          sp["status"] == "synthetic preview" and all("paid_amount" in row and "claim_form" in row for row in sp["rows"]))


def t25_conflicting_filters_order_independent_p2():
    """Independent review finding P2: conflicting filters on aliases must refuse identically in either order."""
    _, forms_csv, _, _ = _raw_heronwood_csv()
    conn, _ = fresh()
    f1 = {"claim_form": "INST", "Claim form": "PROF"}
    f2 = {"Claim form": "PROF", "claim_form": "INST"}
    r1 = sl.plan(conn, {"measures": ["paid_amount"], "filters": f1}, record=False)
    r2 = sl.plan(conn, {"measures": ["paid_amount"], "filters": f2}, record=False)
    check("P2 conflicting filters refuse in either insertion order",
          r1["status"] == "refused: conflicting filters" and r2["status"] == "refused: conflicting filters")
    check("P2 conflict explanation and structured details are order-independent",
          bool(r1.get("filter_conflicts")) and r1.get("filter_conflicts") == r2.get("filter_conflicts")
          and r1["steps"][-2]["detail"] == r2["steps"][-2]["detail"]
          and "claim_form" in r1["steps"][-2]["detail"])
    # identical conditions coalesce
    same = sl.plan(conn, {"measures": ["paid_amount"], "filters": {"claim_form": "INST", "Claim form": "INST"}}, record=False)
    check("P2 identical filter conditions coalesce and match CSV INST sum",
          same["status"] == "answered" and Decimal(str(same["rows"][0]["paid_amount"])) == forms_csv["INST"])
    # list-of-pairs form with contradiction also refused
    r_pairs = sl.plan(conn, {"measures": ["paid_amount"], "filters": [("claim_form", "INST"), ("claim_form", "PROF")]}, record=False)
    check("P2 list-of-pairs conflicting filters refused", r_pairs["status"] == "refused: conflicting filters")
    # audience before diagnostics: conflicting filters on a restricted field still refuse audience first
    r_aud = sl.plan(conn, {"measures": ["claimant_count"], "filters": {"birth_year": "1960", "Birth year": "1970"}}, record=False)
    check("P2 audience check runs before filter conflict diagnostics", r_aud["status"] == "refused: audience")
    # stitched ratio also detects conflicting filters order-independently
    s1 = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month"],
                        "filters": {"plan_code": "HMO-ADV", "Plan": "PPO-GOLD"}}, record=False)
    s2 = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month"],
                        "filters": {"Plan": "PPO-GOLD", "plan_code": "HMO-ADV"}}, record=False)
    check("P2 stitched ratio refuses conflicting filters identically in either order",
          s1["status"] == s2["status"] == "refused: conflicting filters"
          and bool(s1.get("filter_conflicts")) and s1.get("filter_conflicts") == s2.get("filter_conflicts"))


def t26_cutoff_validation_and_normalization_p3():
    """Independent review finding P3: cutoffs must match the kernel calendar and normalize minute/second precision."""
    conn, _ = fresh()
    for bad_ts in ("2025-02-30T00:00:00Z", "2025-02-29T00:00:00Z", "2024-04-31T00:00:00Z", "", "not-a-date", 12345):
        k_refused = False
        try:
            k.believed(conn, bad_ts)
        except k.Refusal:
            k_refused = True
        r = sl.plan(conn, {"measures": ["paid_amount"], "known_at": bad_ts}, record=True)
        check("P3 invalid cutoff %r refused by both kernel and planner" % (bad_ts,),
              k_refused and r["status"] == "refused: invalid cutoff" and r["versions"]["data_revision"] is None)
    # valid leap day accepted
    r_leap = sl.plan(conn, {"measures": ["paid_amount"], "known_at": "2024-02-29T00:00:00Z"}, record=False)
    check("P3 valid leap day 2024-02-29 accepted", r_leap["status"] == "answered")
    # equivalent minute and second timestamps normalize to one value across reads, routing and receipt
    r_min = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"], "known_at": "2024-04-06T00:00Z"}, record=True)
    r_sec = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"], "known_at": "2024-04-06T00:00:00Z"}, record=True)
    check("P3 minute and second timestamps agree on rows, surface and normalized receipt cutoff",
          r_min["status"] == r_sec["status"] == "answered"
          and r_min["rows"] == r_sec["rows"]
          and r_min["served_by"]["surface"] == r_sec["served_by"]["surface"]
          and r_min["versions"]["data_cutoff"] == r_sec["versions"]["data_cutoff"] == "2024-04-06T00:00:00Z"
          and r_min["versions"]["data_revision"] == r_sec["versions"]["data_revision"])
    # sub-minute boundary: 01:00Z normalizes to 01:00:00Z and must NOT include a 01:00:30Z batch
    c_sub = _clone(conn)
    e = "hwclm:HW-SUBMIN-1#1"
    sl.admit_rows(c_sub, "SUBMIN-30S", [
        (e, "hw_claim_id", "HW-SUBMIN-1"), (e, "adj_type", "ORIG"), (e, "member_key", "member:P008"),
        (e, "claim_form", "PROF"), (e, "bill_kind", "OFFICE"), (e, "encounter_flag", "FFS"),
        (e, "service_from", "2025-09-15"), (e, "paid_date", "2025-10-06"), (e, "paid_delta", "100.00"),
    ], "2025-10-06T01:00:30Z", origin="observed", source="test-submin")
    q_min = sl.plan(c_sub, {"measures": ["paid_amount"], "known_at": "2025-10-06T01:00Z"}, record=False)
    q_sec = sl.plan(c_sub, {"measures": ["paid_amount"], "known_at": "2025-10-06T01:00:00Z"}, record=False)
    q_after = sl.plan(c_sub, {"measures": ["paid_amount"], "known_at": "2025-10-06T01:00:30Z"}, record=False)
    check("P3 01:00Z excludes a 01:00:30Z batch just like 01:00:00Z",
          q_min["rows"] == q_sec["rows"] and q_after["rows"][0]["paid_amount"] == round(q_sec["rows"][0]["paid_amount"] + 100.0, 2))
    c_sub.close()
    # adjacent entry points also enforce calendar cutoff
    check("P3 stitch refuses invalid cutoff",
          sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month"], "known_at": "2025-02-30T00:00:00Z"}, record=False)["status"]
          == "refused: invalid cutoff")
    check("P3 keyset refuses invalid cutoff and invalid valid_on",
          sl.keyset(conn, "sex = F", "member", known_at="2025-02-30T00:00:00Z")["status"].startswith("refused: invalid cutoff")
          and sl.keyset(conn, "sex = F", "member", valid_on="2025-02-30")["status"].startswith("refused: invalid valid_on"))
    check("P3 document refuses invalid cutoff",
          sl.document(conn, "HW-0502323", known_at="2025-02-30T00:00:00Z", record=False)["status"] == "refused: invalid cutoff")


def t27_witness_requires_real_answered_evidence_p4():
    """Independent review finding P4: witness must count only distinct real answered comparisons for the same build."""
    expected, _, _, _ = _raw_heronwood_csv()
    conn, _ = fresh()
    name = "p4_month_form"
    surf = "surface:" + name
    sl.build_surfaces(conn, "hwclm", ["member", "provider", "practice"],
                      (name, "paid_amount", ["service_month", "claim_form"]), "2025-10-07T00:00:00Z")

    def state(c=conn, ent=surf):
        r = sl._rows(c, "SELECT * FROM sem_surfaces WHERE entity = ?", (ent,))[0]
        return r["witness"], r.get("witness_of") or "", r.get("witness_refused")

    check("P4 fresh rollup starts proposed", state()[0] == "proposed")
    # 1) two unknown measure refusals must NOT certify
    sl.witness(conn, surf, [{"measures": ["missing_a"]}, {"measures": ["missing_b"]}], "2025-10-07T00:01:00Z")
    st = state()
    check("P4 two refusals leave rollup proposed and track refusals separately",
          st[0] == "proposed" and st[1].endswith("|0") and st[2] == "2"
          and sl.plan(conn, {"measures": ["paid_amount"], "force_surface": surf}, record=False)["status"] == "refused: no eligible surface")
    # 2) same valid question twice (including alias variant) counts once -> still proposed
    q1 = {"measures": ["paid_amount"], "dimensions": ["service_month"]}
    q1_alias = {"measures": ["Paid amount (settled)"], "dimensions": ["Service month"]}
    sl.witness(conn, surf, [q1, q1_alias], "2025-10-07T00:02:00Z")
    st = state()
    check("P4 same valid question twice (key + alias) leaves rollup proposed with 1 applicable",
          st[0] == "proposed" and st[1].endswith("|1"))
    # 3) one valid question + one refused question -> still proposed
    sl.witness(conn, surf, [q1, {"measures": ["missing_a"]}], "2025-10-07T00:03:00Z")
    st = state()
    check("P4 one valid + one refusal leaves rollup proposed",
          st[0] == "proposed" and st[1].endswith("|1") and st[2] == "1")
    # 4) one valid question + one uncovered question -> still proposed
    sl.witness(conn, surf, [q1, {"measures": ["paid_amount"], "dimensions": ["plan_code"]}], "2025-10-07T00:04:00Z")
    st = state()
    check("P4 one valid + one uncovered question leaves rollup proposed",
          st[0] == "proposed" and st[1].endswith("|1"))
    # 5) negative control: deliberately wrong aggregate fails witness
    q2 = {"measures": ["paid_amount"], "dimensions": ["claim_form"]}
    c_bad = _clone(conn)
    c_bad.execute("UPDATE sr_%s SET m_cents = m_cents + 100 WHERE rowid = (SELECT MIN(rowid) FROM sr_%s)" % (name, name))
    bad = sl.witness(c_bad, surf, [q1, q2], "2025-10-07T00:05:00Z")
    st_bad = state(c_bad)[0]
    check("P4 deliberately wrong rollup fails witness and cannot serve",
          bool(bad) and st_bad == "failed"
          and sl.plan(c_bad, {"measures": ["paid_amount"], "force_surface": surf}, record=False)["status"] == "refused: no eligible surface")
    c_bad.close()
    # 6) positive control: two distinct valid questions certify the clean rollup
    bad_ok = sl.witness(conn, surf, [q1, q2], "2025-10-07T00:06:00Z")
    st = state()
    ans = sl.plan(conn, {"measures": ["paid_amount"], "force_surface": surf}, record=False)
    check("P4 two distinct valid questions certify rollup and match raw CSV",
          not bad_ok and st[0] == "passed" and st[1].endswith("|2") and st[2] == "0"
          and ans["status"] == "answered" and Decimal(str(ans["rows"][0]["paid_amount"])) == expected)
    # 7) auxiliary document witness also rejects two not-found IDs and duplicate IDs
    c_doc = _clone(conn)
    sl.build_documents(c_doc, "hwclm", "hw_claim_id", "prior_version", "service_from", "2025-10-07T00:07:00Z")
    sl.witness_aux(c_doc, "surface:documents", ["NO-SUCH-1", "NO-SUCH-2"], "2025-10-07T00:08:00Z")
    dst1 = state(c_doc, "surface:documents")
    sl.witness_aux(c_doc, "surface:documents", ["HW-0502323", "HW-0502323"], "2025-10-07T00:09:00Z")
    dst2 = state(c_doc, "surface:documents")
    check("P4 witness_aux rejects missing-doc pairs and duplicate doc IDs",
          dst1[0] == "proposed" and dst1[1].endswith("|0") and dst1[2] == "2"
          and dst2[0] == "proposed" and dst2[1].endswith("|1"))
    c_doc.close()


def t28_definition_revision_and_historical_vs_restated_p5():
    """Independent review finding P5: routes must agree on restated and historical definitions, with revision in receipt."""
    _, _, svc_csv, paid_csv = _raw_heronwood_csv()
    conn, _ = fresh()
    rev_before = sl.data_revision(conn, demo.SURFACES_AT)
    def_before = sl.definition_revision(conn)

    def monthly(r):
        return {row["service_month"]: Decimal(str(row["paid_amount"])) for row in r.get("rows", [])}

    # baseline before binding change
    b_auto = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month"], "known_at": demo.SURFACES_AT}, record=False)
    b_tall = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month"], "known_at": demo.SURFACES_AT,
                            "force_surface": "surface:tall"}, record=False)
    check("P5 baseline auto and tall agree with raw CSV service-date months",
          monthly(b_auto) == monthly(b_tall) == svc_csv and b_auto["served_by"]["form"] == "rollup")

    # change only field:service_month binding on Oct 8 (facts untouched)
    sl.admit_rows(conn, "p5-rebind", [("field:service_month", "source_attr", "paid_date")], "2025-10-08T00:00:00Z")
    def_after = sl.definition_revision(conn)
    try:
        def_hist = sl.definition_revision(conn, demo.SURFACES_AT)
    except TypeError:
        def_hist = None
    check("P5 binding change advances definition_revision while historical definition_revision stays fixed",
          def_after > def_before and def_hist == def_before)

    # 1) Restated view (default definitions='current') at Oct 6 cutoff: every eligible route returns payment-date months
    r_auto = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month"], "known_at": demo.SURFACES_AT}, record=True)
    r_tall = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month"], "known_at": demo.SURFACES_AT,
                            "force_surface": "surface:tall"}, record=False)
    r_s1 = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month"], "known_at": demo.SURFACES_AT,
                          "force_surface": "surface:tall_by_kind"}, record=False)
    check("P5 restated view agrees across auto, S1 and S0 and matches raw CSV payment-date totals",
          r_auto["status"] == r_tall["status"] == r_s1["status"] == "answered"
          and monthly(r_auto) == monthly(r_tall) == monthly(r_s1) == paid_csv)
    rollup_alt = next((a for a in r_auto.get("alternatives", []) if a["surface"] == "surface:paid_by_service_month_form"), None)
    check("P5 stale rollup excluded on restated view with definition-revision reason",
          rollup_alt is not None and not rollup_alt["eligible"] and "definition revision" in rollup_alt["reason"])
    check("P5 forcing stale rollup on restated view is refused",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month"], "known_at": demo.SURFACES_AT,
                         "force_surface": "surface:paid_by_service_month_form"}, record=False)["status"]
          == "refused: no eligible surface")
    check("P5 restated receipt records data_revision and current definition_revision",
          r_auto["versions"].get("definitions_mode") == "current"
          and r_auto["versions"]["data_revision"] == rev_before
          and r_auto["versions"]["definition_revision"] == def_after)

    # 2) Historical view (definitions='as_of') at Oct 6 cutoff: rollup and tall both return service-date months
    h_auto = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month"], "known_at": demo.SURFACES_AT,
                            "definitions": "as_of"}, record=True)
    h_tall = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month"], "known_at": demo.SURFACES_AT,
                            "definitions": "as_of", "force_surface": "surface:tall"}, record=False)
    h_wide = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month"], "known_at": demo.SURFACES_AT,
                            "definitions": "as_of", "force_surface": "surface:wide_table"}, record=False)
    check("P5 historical view agrees across rollup, wide_table and S0 and matches raw CSV service-date totals",
          h_auto["status"] == h_tall["status"] == h_wide["status"] == "answered"
          and h_auto["served_by"]["form"] == "rollup"
          and monthly(h_auto) == monthly(h_tall) == monthly(h_wide) == svc_csv)
    check("P5 historical receipt records historical definition_revision",
          h_auto["versions"].get("definitions_mode") == "as_of"
          and h_auto["versions"]["data_revision"] == rev_before
          and h_auto["versions"]["definition_revision"] == def_before)

    # 3) Unsupported combinations declined with explanation
    bad_mode = sl.plan(conn, {"measures": ["paid_amount"], "definitions": "mixed"}, record=False)
    bad_explore = sl.plan(conn, {"measures": ["paid_amount"], "known_at": demo.SURFACES_AT,
                                 "definitions": "as_of", "explore": True}, record=False)
    check("P5 unsupported definitions mode and explore+as_of are declined",
          bad_mode["status"] == "refused: unsupported definitions mode"
          and bad_explore["status"] == "refused: unsupported definitions mode")

    # 4) dimval parent_value change and term unit change also advance definition_revision cleanly
    c_dv = _clone(conn)
    sl.admit_rows(c_dv, "p5-dimval", [("dimval:specialty/cardiology", "parent_value", "Heart center")], "2025-10-09T00:00:00Z")
    dv_cur = sl.plan(c_dv, {"measures": ["paid_amount"], "dimensions": ["specialty_subgroup"],
                            "known_at": demo.SURFACES_AT}, record=False)
    dv_old = sl.plan(c_dv, {"measures": ["paid_amount"], "dimensions": ["specialty_subgroup"],
                            "known_at": demo.SURFACES_AT, "definitions": "as_of"}, record=False)
    check("P5 dimval parent_value change separates restated vs historical views",
          any(r["specialty_subgroup"] == "Heart center" for r in dv_cur.get("rows", []))
          and not any(r["specialty_subgroup"] == "Heart center" for r in dv_old.get("rows", [])))
    c_dv.close()

    c_unit = _clone(conn)
    def_before_unit = sl.definition_revision(c_unit)
    sl.admit_rows(c_unit, "p5-unit", [("term:paid_amount", "unit", "USD (restated)")], "2025-10-09T00:00:00Z")
    check("P5 term unit change advances definition_revision", sl.definition_revision(c_unit) > def_before_unit)
    c_unit.close()


if __name__ == "__main__":
    tests = [v for kk, v in sorted(globals().items()) if kk.startswith("t") and kk[1:2].isdigit() and callable(v)]
    for t in tests:
        t()
    print("%d tests, %d checks, %d failed" % (len(tests), CHECKS["n"], len(CHECKS["failed"])))
    sys.exit(1 if CHECKS["failed"] or CHECKS["n"] == 0 else 0)
