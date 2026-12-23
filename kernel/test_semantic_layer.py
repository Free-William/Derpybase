# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for semantic_layer v0.1 (draft), on the stage-A Heronwood demo store. Each test has a known-bad case
it must catch (the pilot rule). Run: python test_semantic_layer.py   (exits non-zero on any failure or if none ran)."""
import sys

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


def t24_last_valid_day_counts_on_every_surface():
    """The interval contract (covers_day): a span's last day is valid. A claim on a member's last covered day must find
    that member's plan on the wide surfaces too, not '(none on anchor date)'. Found by the Cedar Valley layer's star
    witness (2026-12-16): the wide surfaces read the end as exclusive."""
    conn, _ = fresh()
    m, last = conn.execute("SELECT entity, valid_to FROM current WHERE entity LIKE 'member:%' AND attr = 'plan_code'"
                           " AND valid_to IS NOT NULL AND valid_to <> '9999-12-31' ORDER BY entity LIMIT 1").fetchone()
    e = "hwclm:HW-LASTDAY-1#1"
    sl.admit_rows(conn, "LAST-DAY", [(e, "hw_claim_id", "HW-LASTDAY-1"), (e, "adj_type", "ORIG"), (e, "member_key", m),
                                     (e, "claim_form", "PROF"), (e, "bill_kind", "OFFICE"), (e, "encounter_flag", "FFS"),
                                     (e, "service_from", last), (e, "paid_date", last), (e, "paid_delta", "12.34")],
                  "2099-02-01T00:00:00Z", origin="observed", source="test: a claim on the span's last day")
    q = {"measures": ["paid_amount"], "dimensions": ["plan_code"], "filters": {"service_month": last[:7]}}
    s0 = sl.plan(conn, dict(q, force_surface="surface:tall"), record=False)
    wide = sl.plan(conn, dict(q, force_surface="surface:wide_view"), record=False, _witness=True)
    check("S0 files the last-day claim under a plan", all(r["plan_code"] != "(none on anchor date)" for r in s0["rows"]))
    check("the wide view agrees with S0 on the last valid day", wide["rows"] == s0["rows"])


def t25_complete_semantic_layer_star_mart_and_key_set_together():
    """A complete semantic layer holds a star, a data mart and a key set at once (glossary: complete semantic layer).
    The mart is rows only: its subject, the fields it publishes, the surfaces it answers from, and a scope key set
    (its key flag). A key set asked inside the mart is combined with the scope and semi-joined onto the mart's star,
    and the answer matches the tall store asked the same question. Known-bad: a field outside the mart, a key set on
    another kind, a mart that only lists a rollup, an unknown mart."""
    conn, _ = fresh()
    sl.admit_rows(conn, "mart-hw", [("mart:hw_claims", a, v) for a, v in (
        ("mart_subject", "Heronwood claims by member plan, women only"),
        ("mart_fields", "claim_count|paid_amount|plan_code|claim_form|zip3"),
        ("mart_surfaces", "surface:star"), ("mart_scope_kind", "member"), ("mart_scope", "sex = F"))], demo.SURFACES_AT)
    q = {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "hw_claims", "keyset": {"kind": "member", "expr": "zip3 = 022"}}
    r = sl.plan(conn, q, record=False)
    check("a question in the mart is answered", r["status"] == "answered")
    check("by the mart's star", (r.get("served_by") or {}).get("surface") == "surface:star")
    check("with the scope and the asked key set combined", r.get("keyset", {}).get("expr") == "(sex = F) and (zip3 = 022)")
    ref = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "force_surface": "surface:tall",
                         "keyset": {"kind": "member", "expr": "(sex = F) and (zip3 = 022)"}}, record=False)
    check("and it matches the tall store asked the same thing", r.get("rows") == ref.get("rows") and ref["status"] == "answered")
    wide = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "keyset": {"kind": "member", "expr": "zip3 = 022"}}, record=False)
    check("the mart's scope narrows the answer", sum(x["claim_count"] for x in r["rows"]) < sum(x["claim_count"] for x in wide["rows"]))
    tall = [a for a in r["alternatives"] if a["surface"] == "surface:tall"]
    check("the tall store is passed over because the mart doesn't list it", tall and "not one of mart:hw_claims" in tall[0]["reason"])
    check("a field the mart doesn't publish is refused, never widened",
          sl.plan(conn, dict(q, dimensions=["service_month"]), record=False)["status"] == "refused: outside the mart")
    check("a key set on another kind than the mart's scope is refused",
          sl.plan(conn, dict(q, keyset={"kind": "hwclm", "expr": "has(bill_kind)"}), record=False)["status"].startswith("refused: key set and mart"))
    check("an unknown mart is refused", sl.plan(conn, dict(q, mart="nope"), record=False)["status"] == "refused: unknown mart")
    rollups = [s for s, in conn.execute("SELECT entity FROM sem_surfaces WHERE form = 'rollup'")]
    sl.admit_rows(conn, "mart-cube", [("mart:cube_only", a, v) for a, v in (
        ("mart_subject", "a mart that is only a rollup"), ("mart_fields", "paid_amount|claim_form"),
        ("mart_surfaces", "|".join(rollups)), ("mart_scope_kind", "member"), ("mart_scope", "sex = F"))], demo.SURFACES_AT)
    c = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"], "mart": "cube_only"}, record=False)
    check("a cube-shaped mart can't carry a key set, and says so", c["status"] == "refused: no eligible surface" and any(
        "no keys" in a["reason"] for a in c["alternatives"] if a["form"] == "rollup"))


def t26_fan_trap_answered_by_semi_join():
    """Fan trap: filtering a measure through a one-to-many path. An incomplete layer joins and multiplies (or refuses);
    a complete one filters by a key set, a semi-join on the measure's own key, so each member month counts once.
    Known-bad: the naive join of member months to that member's claims gives a bigger number."""
    conn, _ = fresh()
    expr = "via(~member_key/provider_key/specialty) = Cardiology"
    check("as a dimension, specialty is refused on member months (no single many-to-one path)",
          sl.plan(conn, {"measures": ["member_months"], "dimensions": ["specialty"]}, record=False)["status"] == "refused: no single join path")
    r = sl.plan(conn, {"measures": ["member_months"], "keyset": {"kind": "member", "expr": expr}}, record=False)
    check("as a key set the same question is answered", r["status"] == "answered" and "semi-join" in r["served_by"]["keyset"])
    ks = sl.keyset(conn, expr, "member")
    exact = conn.execute("SELECT COUNT(*) FROM ts_member WHERE entity IN (SELECT * FROM %s)" % ks["table"]).fetchone()[0]
    naive = conn.execute("SELECT COUNT(*) FROM ts_member t JOIN sv_wide_hwclm c ON c.member_key = t.entity "
                         "JOIN %s k ON k.entity = t.entity" % ks["table"]).fetchone()[0]
    check("the key set's answer is each member month once", r["rows"][0]["member_months"] == exact)
    check("the naive join fans out to a bigger number (what an incomplete layer serves)", naive > exact)
    CHECKS.setdefault("shown", {})["fan"] = (exact, naive)


def t27_chasm_trap_answered_at_each_grain():
    """Chasm trap: two facts (claims and member months) sharing a dimension (plan). An incomplete layer joins both facts
    through the member and inflates each by the other's row count. A complete one answers each measure at its own grain
    on its own surface and stitches on the conformed dimension (18.14). Known-bad: the joined sum."""
    conn, _ = fresh()
    r = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"]}, record=False)
    check("PMPM by plan is answered by stitching", r["status"] == "answered" and len(r["served_by"]["parts"]) == 2)
    paid = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"]}, record=False)
    mm = sl.plan(conn, {"measures": ["member_months"], "dimensions": ["plan_code"]}, record=False)
    by = lambda res, m: {x["plan_code"]: x[m] for x in res["rows"]}
    p, m = by(paid, "paid_amount"), by(mm, "member_months")
    row = {x["plan_code"]: x for x in r["rows"]}
    check("each part equals that measure asked alone", all(row[k2]["paid_amount"] == p.get(k2) and row[k2]["member_months"] == m.get(k2)
                                                            for k2 in row if k2 in p and k2 in m))
    total_paid = conn.execute("SELECT SUM(CAST(paid_delta AS REAL)) FROM sv_wide_hwclm").fetchone()[0]
    joined = conn.execute("SELECT SUM(CAST(c.paid_delta AS REAL)) FROM sv_wide_hwclm c JOIN ts_member t ON t.entity = c.member_key").fetchone()[0]
    check("the stitched paid total is the claims' own total", round(sum(v for v in p.values() if v), 2) == round(total_paid, 2))
    check("the joined sum is inflated (what an incomplete layer serves)", abs(joined) > abs(total_paid))
    CHECKS.setdefault("shown", {})["chasm"] = (round(total_paid, 2), round(joined, 2))


def t28_the_middle_is_explorable():
    """The audit trail is everything in the middle, so a complete semantic layer is explorable: every answer has a
    receipt, every field has a generated wiki page, any value walks back to the delivery row it came from, and an
    analyst can read the rawer middle (intake) without waiting on a load, labelled exploration and still behind the
    audience check. Known-bad: a restricted field stays refused on the raw path too."""
    conn, _ = fresh()
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"]})
    steps = k.receipts(conn, r["receipt"])
    check("every answer has a receipt with its joints", r["status"] == "answered" and any("Q7" in (x[1] or "") for x in steps))
    page = sl.field_page(conn, "paid_amount")
    check("every field has a wiki page with what breaks and where it's served", "## What breaks" in page and "Where it's served" in page)
    ks = sl.keyset(conn, "via(~member_key/provider_key/specialty) = Cardiology", "member")
    key = conn.execute("SELECT * FROM %s ORDER BY 1 LIMIT 1" % ks["table"]).fetchone()[0]
    src = conn.execute("SELECT stmt_id, source, origin, admitted_in, attr, value FROM store WHERE entity = ? AND attr = 'plan_code'", (key,)).fetchone()
    raw = conn.execute("SELECT source_row, source FROM intake WHERE batch_id = ? AND entity = ? AND attr = 'plan_code' AND value = ?",
                       (src[3], key, src[5])).fetchall()
    check("a key from a key set walks back to its stored value, its origin and its batch", src is not None and src[2] == "observed")
    check("and from there to the delivery row it arrived on", len(raw) >= 1 and raw[0][1] == src[1])
    e = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"], "explore": True}, record=False)
    check("the raw middle answers without a load, labelled exploration", e["status"] == "answered"
          and e["served_by"]["label"] == "exploration (unvalidated)")
    check("and the audience check still comes first there", sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["birth_year"],
          "explore": True}, record=False)["status"] == "refused: audience")


def t29_complete_means_it_explains_itself():
    """A layer that can't explain what's going on inside it isn't complete (Will, 2026-12-22). One call walks a value
    back to its delivery row and receipt; every non-field object (a surface, a mart) has a generated page with its
    rows, origins and links. Known-bad: an unrecorded value says so instead of inventing a trail."""
    conn, _ = fresh()
    t = sl.trace(conn, "member:P008", "plan_code")
    v = t["versions"][0] if t["versions"] else {}
    check("trace finds the value, its origin and its batch", t["found"] and v.get("origin") == "observed" and v.get("admitted_in"))
    check("and the delivery row it arrived on", v.get("delivery") and v["delivery"][0]["source"] == v["source"])
    check("and the receipt of the run that admitted it", len(v.get("receipt", [])) > 0)
    check("an unrecorded value says not found, never a made-up trail", not sl.trace(conn, "member:NOPE", "plan_code")["found"])
    sl.admit_rows(conn, "mart-page", [("mart:hw_claims", a, v2) for a, v2 in (
        ("mart_subject", "Heronwood claims"), ("mart_fields", "claim_count|plan_code"), ("mart_surfaces", "surface:star"))], demo.SURFACES_AT)
    page = sl.object_page(conn, "mart:hw_claims")
    check("a mart has a page with its rows and their origin", "mart_fields" in page and "supplied" in page)
    spage = sl.object_page(conn, "surface:star")
    check("a surface page shows its witness and the marts that answer from it", "witness" in spage and "mart:hw_claims" in spage)
    check("an unknown object says not recorded", "not recorded" in sl.object_page(conn, "surface:nope"))


def t30_m3_filters():
    conn, _ = fresh()
    def ask(name, op, value, **opts):
        return sl.plan(conn, dict(Q, filters={name: {"op": op, "value": value}}, **opts))
    months = ["2024-01", "2024-03"]
    r = ask("service_month", "between", months)
    ref = sl.plan(conn, dict(Q, force_surface="surface:tall"))["rows"]
    check("closed month interval", r["rows"] == [x for x in ref if months[0] <= x["service_month"] <= months[1]]
          and set(months) <= {x["service_month"] for x in r["rows"]})
    check("typed filter receipt", any(x["joint"] == "Q2 answer filters" for x in r["steps"]))
    check("membership", ask("service_month", "in", months)["rows"] == [x for x in ref if x["service_month"] in months])
    for name, op, value in [("claim_form", "between", [1, 9]), ("service_month", "<", "2024-13"),
                            ("service_month", "in", []), ("claim_form", "LIKE", "%")]:
        check("bad filter refused", ask(name, op, value)["status"].startswith("refused"))
    negative = ask("paid_amount", "<", 0)["rows"]
    check("negative facts", bool(negative) and all(x["paid_amount"] < 0 for x in negative))
    check("ordinary witness insufficient", ask("service_month", ">=", months[0],
          force_surface="surface:paid_by_service_month_form")["status"].startswith("refused"))
    for field, bad, good in [("service_year", "abc", "2024"), ("service_quarter", "2024-Q5", "2024-Q1"),
                             ("service_week", "2024-02-30", "2024-01-01")]:
        check(field + " invalid bound", ask(field, ">=", bad)["status"].startswith("refused"))
        check(field + " valid bound", bool(ask(field, ">=", good)["rows"]))
    ratio = {"measures": ["pmpm"], "dimensions": ["month"]}
    expected = [x for x in sl.plan(conn, ratio)["rows"] if months[0] <= x["month"] <= months[1]]
    check("both ratio parts filter by month", expected and ask("month", "between", months, **ratio).get("rows") == expected)

    before = ask("service_month", "<=", months[1], dimensions=[])["rows"]
    sl.admit_rows(conn, "MISSING-DATE", [
        ("hwclm:MISS1#1", "hw_claim_id", "MISS1"),
        ("hwclm:MISS1#1", "claim_form", "PROF"),
        ("hwclm:MISS1#1", "paid_delta", "777.00"),
    ], "2099-02-01T00:00:00Z", origin="observed")
    check("missing date remains selectable", sl.plan(conn, dict(Q, filters={"service_month": "(not recorded)"},
          force_surface="surface:tall"))["rows"] == [{"service_month": "(not recorded)", "claim_form": "PROF", "paid_amount": 777.0}])
    check("missing date excluded from groups", ask("service_month", "<", months[1])["rows"] ==
          [x for x in ref if x["service_month"] < months[1]])
    check("missing date excluded from total", ask("service_month", "<=", months[1], dimensions=[])["rows"] == before)
    k.admit(conn, "HELD-DATE", "2099-02-02T00:00:00Z", engine_holds=[{
        "source_row": "held-1", "entity": "hwclm:MISS1#1", "attr": "service_from",
        "code": "HOLD-DATE", "reason": "uncertain date", "source": "demo", "origin": "observed"}])
    check("held date visible", sl.plan(conn, dict(Q, filters={"service_month": "(held)"},
          force_surface="surface:tall"))["rows"] == [{"service_month": "(held)", "claim_form": "PROF", "paid_amount": 777.0}])
    check("held date excluded from total", ask("service_month", "<=", months[1], dimensions=[])["rows"] == before)
def t33_fact_statistics():
    """A rollup of sums cannot answer a fact mean, even at its own grain."""
    conn, _ = fresh()
    ops = ("min", "max", "avg")
    for op in ops:
        sl.admit_rows(conn, "stat-" + op, [("field:paid_amount", "aggregation", op),
                      ("field:paid_amount", "additivity", "non_additive")], "2099-01-0%dT00:00:00Z" % (ops.index(op)+1))
        r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"]})
        expected = conn.execute("SELECT claim_form, %s(CAST(paid_delta AS REAL)) FROM sv_wide_hwclm GROUP BY claim_form" % op).fetchall()
        actual = {x["claim_form"]: x["paid_amount"] for x in r.get("rows", [])}
        check(op + " over signed versions", len(actual) == len(expected) and all(abs(actual[f]-v) < 1e-7 for f, v in expected))
        check(op + " uses S0", r.get("served_by", {}).get("surface") == "surface:tall")
        check(op + " in receipt", any("M4" in s[1] for s in k.receipts(conn, r["receipt"])))
    check("rollup refused", sl.plan(conn, dict(Q, force_surface="surface:paid_by_service_month_form"))["status"]
          == "refused: no eligible surface")
    check("empty mean", sl.plan(conn, {"measures": ["paid_amount"], "filters": {"service_month": "1900-01"}})
          ["rows"] == [{"paid_amount": None}])
    sl.admit_rows(conn, "bad-stat", [("field:paid_amount", "source_attr", "claim_form")], "2099-02-01T00:00:00Z")
    check("text refused", sl.plan(conn, Q)["status"] == "refused: invalid fact statistic")
def t33_m5_percentiles():
    """Round D M5: median and percentiles as rows (aggregation=percentile, percentile_of in (0, 100), non-additive).
    Known-bad: a rollup or a star of pre-summed rows steps aside and says why; additive or out-of-range definitions
    refuse at Q2."""
    from decimal import Decimal
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    def add_pct(name, pct, attr="paid_delta", typ="decimal", add="non_additive", batch=None):
        rows = [
            ("term:" + name, "meaning", "p%s of %s" % (pct, attr)), ("term:" + name, "type", typ),
            ("term:" + name, "unit", "USD"), ("term:" + name, "grain", "claim version"),
            ("term:" + name, "period_anchor", "service_from"), ("term:" + name, "owner", "test"),
            ("field:" + name, "label", "P%s paid" % pct), ("field:" + name, "role", "measure"),
            ("field:" + name, "entity_kind", "hwclm"), ("field:" + name, "source_attr", attr),
            ("field:" + name, "transform", "none"), ("field:" + name, "aggregation", "percentile"),
            ("field:" + name, "additivity", add), ("field:" + name, "sensitivity", "internal"),
        ]
        if pct is not None:
            rows.append(("field:" + name, "percentile_of", str(pct)))
        sl.admit_rows(conn, batch or ("pct-" + name), rows, at)

    add_pct("p50_paid", 50)
    add_pct("p90_paid", 90)
    r = sl.plan(conn, {"measures": ["p50_paid", "p90_paid"], "dimensions": ["claim_form"]})
    check("percentiles answered on S0", r["status"] == "answered" and r["served_by"]["surface"] == "surface:tall")
    check("receipt names Q2 and Q8 percentile steps",
          any(s["joint"] == "Q2 percentile" and s["result"] == "pass" for s in r["steps"]) and
          any(s["joint"] == "Q8 percentile" and s["result"] == "pass" for s in r["steps"]))
    # Independent R-7 reference directly from store
    by_form = {}
    for form, amt in conn.execute("""
        SELECT COALESCE(cf.value, '(not recorded)'), pd.value
        FROM (SELECT DISTINCT entity FROM current WHERE entity LIKE 'hwclm:%' AND approval='approved') e
        LEFT JOIN current cf ON cf.entity = e.entity AND cf.attr = 'claim_form' AND cf.approval = 'approved'
        LEFT JOIN current pd ON pd.entity = e.entity AND pd.attr = 'paid_delta' AND pd.approval = 'approved'
    """):
        if amt is not None:
            by_form.setdefault(form, []).append(Decimal(amt))

    def ref_pct(vals, p):
        s = sorted(vals)
        pos = Decimal(p) / Decimal(100) * Decimal(len(s) - 1)
        lo, hi = int(pos), min(int(pos) + 1, len(s) - 1)
        return round(float(s[lo] + (pos - lo) * (s[hi] - s[lo])), 4)

    expected = [{"claim_form": fm, "p50_paid": ref_pct(vs, 50), "p90_paid": ref_pct(vs, 90)}
                for fm, vs in sorted(by_form.items())]
    check("p50 and p90 by claim_form match independent S0 R-7 calculation", r["rows"] == expected)
    # Grand total (no dimensions) + mixed with additive sum
    gt = sl.plan(conn, {"measures": ["paid_amount", "p90_paid"], "dimensions": []}, record=False)
    all_vals = [v for vs in by_form.values() for v in vs]
    check("grand total p90 and co-requested sum agree with S0",
          gt["rows"] == [{"paid_amount": round(float(sum(all_vals)), 2), "p90_paid": ref_pct(all_vals, 90)}])
    # Known-bad 1: rollup steps aside and says why; forcing it is refused
    roll = [a for a in r["alternatives"] if a["form"] == "rollup"][0]
    check("rollup steps aside with pre-summed/percentile reason",
          not roll["eligible"] and "pre-summed" in roll["reason"] and "percentile" in roll["reason"])
    check("forcing rollup is refused", sl.plan(conn, {"measures": ["p90_paid"], "dimensions": ["service_month", "claim_form"],
          "force_surface": "surface:paid_by_service_month_form"}, record=False)["status"].startswith("refused"))
    # Known-bad 2: a star of pre-summed rows steps aside and says why (even under witness or force)
    sl.admit_rows(conn, "pre-summed-star", [("surface:star_presummed", k2, v2) for k2, v2 in (
        ("tier", "S3"), ("form", "star"), ("sql_object", "star_fact_hwclm|star_dim_member"),
        ("covers", "*"), ("covers_kinds", "hwclm|member"), ("built_at", str(sl.data_revision(conn))),
        ("clocks", "current"), ("approval_filter", "approved"), ("keeps_holds", "yes"), ("audience", "internal"),
        ("assumes", "hwclm.*|pre_summed"), ("star_anchor", "service_from"), ("witness", "passed"),
        ("witness_of", "%s|2" % sl.data_revision(conn)))], at, origin="observed", source="test")
    r_star = sl.plan(conn, {"measures": ["p90_paid"], "dimensions": ["plan_code"]}, record=False)
    pstar = [a for a in r_star["alternatives"] if a["surface"] == "surface:star_presummed"][0]
    check("pre-summed star steps aside and says why", not pstar["eligible"] and "pre-summed" in pstar["reason"])
    check("forcing pre-summed star is refused", sl.plan(conn, {"measures": ["p90_paid"], "dimensions": ["plan_code"],
          "force_surface": "surface:star_presummed"}, record=False)["status"].startswith("refused"))
    # Known-bad 3: bad definitions refused at Q2 (additive, out-of-range rank, missing rank, text type)
    add_pct("p90_bad_add", 90, add="additive")
    add_pct("p100_bad", 100)
    add_pct("p0_bad", 0)
    add_pct("p_none_bad", None)
    add_pct("p50_text_bad", 50, attr="claim_form", typ="code")
    for bad_m in ("p90_bad_add", "p100_bad", "p0_bad", "p_none_bad", "p50_text_bad"):
        check("bad percentile definition %s refused at Q2" % bad_m,
              sl.plan(conn, {"measures": [bad_m], "dimensions": ["claim_form"]}, record=False)["status"].startswith("refused"))
    # Known-bad 4: flow/tree refused because non-additive
    check("flow refuses percentile", sl.plan(conn, {"measures": ["p90_paid"], "dimensions": ["claim_form", "bill_kind"],
          "shape": "flow"}, record=False)["status"].startswith("refused"))
    # Keyset + negative/missing paid_delta check (missing excluded, not zeroed)
    sl.admit_rows(conn, "PCT-SYN", [
        ("hwclm:PCT1#1", "hw_claim_id", "PCT1"), ("hwclm:PCT1#1", "claim_form", "PROF"),
        ("hwclm:PCT1#1", "service_from", "2042-01-01"), ("hwclm:PCT1#1", "paid_delta", "-10"),
        ("hwclm:PCT2#1", "hw_claim_id", "PCT2"), ("hwclm:PCT2#1", "claim_form", "PROF"),
        ("hwclm:PCT2#1", "service_from", "2042-01-02"), ("hwclm:PCT2#1", "paid_delta", "30"),
        ("hwclm:PCT3#1", "hw_claim_id", "PCT3"), ("hwclm:PCT3#1", "claim_form", "PROF"),
        ("hwclm:PCT3#1", "service_from", "2042-01-03"),  # missing paid_delta must not become 0
    ], "2099-02-01T00:00:00Z", origin="observed")
    r_syn = sl.plan(conn, {"measures": ["p50_paid"], "dimensions": ["claim_form"], "filters": {"service_year": "2042"}}, record=False)
    check("missing paid_delta excluded (median of -10 and 30 is 10, not 0)", r_syn["rows"] == [{"claim_form": "PROF", "p50_paid": 10.0}])
    r_ks = sl.plan(conn, {"measures": ["p50_paid"], "dimensions": ["claim_form"],
                          "keyset": {"kind": "member", "expr": "sex = F"}}, record=False)
    check("keyset combined with percentile runs on S0", r_ks["status"] == "answered" and r_ks["served_by"]["surface"] == "surface:tall" and bool(r_ks["rows"]))
    check("empty group set returns no rows", sl.plan(conn, {"measures": ["p50_paid"], "dimensions": ["claim_form"],
          "filters": {"service_year": "2099"}}, record=False)["rows"] == [])
    # Formula compiler + field page + export
    cf_ok = sl.compile_formula(conn, "percentile(paid_delta, 90)")
    check("compile_formula accepts percentile as non-additive", cf_ok["ok"] and cf_ok["additivity"] == "non_additive")
    check("compile_formula refuses text or out-of-range percentile",
          not sl.compile_formula(conn, "percentile(bill_kind, 90)")["ok"] and
          not sl.compile_formula(conn, "percentile(paid_delta, 100)")["ok"])
    check("field_page shows percentile_of", "percentile of | 90" in sl.field_page(conn, "p90_paid"))
    check("export_model lists percentile", "percentile" in sl.export_model(conn, at)["operators"]["aggregations"])
    # Regression (PR 961 review): decimal measure revised to read text/code source_attr must refuse at Q2, never crash Decimal
    conn_m, _ = fresh()
    sl.admit_rows(conn_m, "pct-mismatch", [
        ("field:paid_amount", "source_attr", "claim_form"),
        ("field:paid_amount", "additivity", "non_additive"),
        ("field:paid_amount", "aggregation", "percentile"),
        ("field:paid_amount", "percentile_of", "50"),
    ], "2099-02-01T00:00:00Z")
    r_mis = sl.plan(conn_m, {"measures": ["paid_amount"], "dimensions": []}, record=False)
    check("decimal percentile reading text source_attr refused at Q2 (no InvalidOperation)",
          r_mis["status"] == "refused: percentile needs numeric type" and
          any(s["joint"] == "Q2 percentile" and s["result"] == "refused" and "claim_form" in s["detail"] for s in r_mis["steps"]))
def t31_m6_windows():
    conn, _ = fresh()
    facts = []
    for i, (month, amount) in enumerate([("01", "10"), ("03", "5"), ("04", "-2")]):
        e = "hwclm:WINDOW%d#1" % i
        facts.extend([(e, "service_from", "2040-" + month + "-01"), (e, "paid_delta", amount),
                      (e, "hw_claim_id", "WINDOW%d" % i), (e, "claim_form", "PROF")])
    sl.admit_rows(conn, "WINDOW", facts, "2099-02-01T00:00:00Z", origin="observed")
    win = {"order": "service_month", "partition": ["claim_form"], "frame": "running"}
    q = dict(Q, window=win, filters={"service_year": "2040"})
    r = sl.plan(conn, q)
    check("blank month keeps running balance", [x["paid_amount"] for x in r["rows"]] == [10, None, 15, 13])
    check("calendar spine", [x["service_month"] for x in r["rows"]] == ["2040-0%d" % i for i in range(1, 5)])
    check("window receipt", any(x["joint"] == "Q8 window" for x in r["steps"]))
    moving = sl.plan(conn, dict(q, window=dict(win, frame="last", periods=2)))
    check("blank consumes one period", [x["paid_amount"] for x in moving["rows"]] == [10, None, 5, 3])
    split = sl.plan(conn, dict(Q, window=win, filters={"service_year": "2024"}))
    for form in {row["claim_form"] for row in split["rows"]}:
        one = sl.plan(conn, dict(Q, window=win, filters={"service_year": "2024", "claim_form": form}))
        check("independent partition", one["rows"] == [row for row in split["rows"] if row["claim_form"] == form])
    check("zero periods refused", sl.plan(conn, dict(q, window=dict(win, frame="last", periods=0)))["status"].startswith("refused"))
    check("distinct counts cannot be summed", sl.plan(conn, dict(q, measures=["claim_count"]))["status"].startswith("refused"))
    check("ordinary witness insufficient", sl.plan(conn, dict(Q, window=win,
          force_surface="surface:paid_by_service_month_form"))["status"].startswith("refused"))
def t34_period_offset():
    """Calendar offsets compare independently gated months, including missing and revised periods."""
    conn, _ = fresh()
    q = {"measures": ["paid_amount"], "dimensions": ["claim_form"],
         "filters": {"service_month": "2024-03"}, "offset": {"field": "service_month", "lag_months": 12}}
    r = sl.plan(conn, q)
    check("calendar year and missing prior", r.get("prior_period") == "2023-03" and r.get("rows")
          and all(x.get("prior", 0) is None for x in r["rows"]))
    count = sl.plan(conn, dict(q, measures=["claim_count"], dimensions=[]))
    check("missing ungrouped count stays blank", count["rows"][0].get("prior", 0) is None)
    check("two tall plans", len(r.get("parts", [])) == 2 and all(
        x["served_by"]["surface"] == "surface:tall" for x in r["parts"]))
    check("comparison receipt", any("M7" in s[1] for s in k.receipts(conn, r["receipt"])))
    check("no unwitnessed rollup", sl.plan(conn, dict(q, force_surface="surface:paid_by_service_month_form"))
          ["status"].startswith("refused"))
    check("audience", sl.plan(conn, dict(q, dimensions=["birth_year"]))["status"] == "refused: audience")
    check("bad lag", sl.plan(conn, dict(q, offset={"field": "service_month", "lag_months": True}))
          ["status"].startswith("refused"))
    prior = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"],
                          "filters": {"service_month": "2024-01"}, "force_surface": "surface:tall"})
    expected = {x["claim_form"]: x["paid_amount"] for x in prior["rows"]}
    r = sl.plan(conn, dict(q, offset={"field": "service_month", "lag_months": 2}))
    check("prior agrees with January", expected and {x["claim_form"]: x.get("prior") for x in r["rows"]
                                                   if x.get("prior") is not None} == expected)
    sl.admit_rows(conn, "redefinition", [("field:paid_amount", "label", "Revised paid definition")], demo.LATER_AT)
    check("revision warning", sl.plan(conn, q).get("definition_changed"))


def t34_m8_semi_additive():
    """Round D M8 (and Round B semi-additive): additivity=semi_additive with period_rule (last, first, avg) sums across
    non-time dimensions and picks/averages across time. Known-bad: summing a balance across months (semi_additive without
    period_rule, or via a rollup/tree/flow) is refused."""
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    # Admit daily enrollment/balance snapshots across two months and two plans
    sl.admit_rows(conn, "semi-dict", [
        ("term:snap_date", "meaning", "snapshot calendar day"), ("term:snap_date", "type", "date"), ("term:snap_date", "owner", "test"),
        ("term:snap_plan", "meaning", "plan on snapshot"), ("term:snap_plan", "type", "text"), ("term:snap_plan", "owner", "test"),
        ("term:snap_balance", "meaning", "account balance on snapshot day"), ("term:snap_balance", "type", "decimal"),
        ("term:snap_balance", "unit", "USD"), ("term:snap_balance", "owner", "test"),
        ("term:snap_member", "meaning", "enrolled member key on snapshot day"), ("term:snap_member", "type", "text"), ("term:snap_member", "owner", "test"),
        ("term:snap_month", "meaning", "snapshot calendar month"), ("term:snap_month", "type", "text"), ("term:snap_month", "owner", "test"),
        ("term:bal_last", "meaning", "ending balance (last day of period)"), ("term:bal_last", "type", "decimal"),
        ("term:bal_last", "unit", "USD"), ("term:bal_last", "grain", "plan-day"), ("term:bal_last", "period_anchor", "snap_date"), ("term:bal_last", "owner", "test"),
        ("term:bal_first", "meaning", "opening balance (first day of period)"), ("term:bal_first", "type", "decimal"),
        ("term:bal_first", "unit", "USD"), ("term:bal_first", "grain", "plan-day"), ("term:bal_first", "period_anchor", "snap_date"), ("term:bal_first", "owner", "test"),
        ("term:bal_avg", "meaning", "average daily balance"), ("term:bal_avg", "type", "decimal"),
        ("term:bal_avg", "unit", "USD"), ("term:bal_avg", "grain", "plan-day"), ("term:bal_avg", "period_anchor", "snap_date"), ("term:bal_avg", "owner", "test"),
        ("term:bal_unruled", "meaning", "semi-additive balance missing period_rule"), ("term:bal_unruled", "type", "decimal"),
        ("term:bal_unruled", "unit", "USD"), ("term:bal_unruled", "grain", "plan-day"), ("term:bal_unruled", "period_anchor", "snap_date"), ("term:bal_unruled", "owner", "test"),
        ("term:members_eom", "meaning", "members on the last day of each month"), ("term:members_eom", "type", "integer"),
        ("term:members_eom", "unit", "members"), ("term:members_eom", "grain", "member-day"), ("term:members_eom", "period_anchor", "snap_date"), ("term:members_eom", "owner", "test"),
    ], at)
    sl.admit_rows(conn, "semi-fields", [
        ("field:snap_month", "label", "Snapshot month"), ("field:snap_month", "role", "dimension"), ("field:snap_month", "entity_kind", "bal"),
        ("field:snap_month", "source_attr", "snap_date"), ("field:snap_month", "transform", "month"), ("field:snap_month", "sensitivity", "internal"),
        ("field:snap_plan", "label", "Snapshot plan"), ("field:snap_plan", "role", "dimension"), ("field:snap_plan", "entity_kind", "bal"),
        ("field:snap_plan", "source_attr", "snap_plan"), ("field:snap_plan", "transform", "none"), ("field:snap_plan", "sensitivity", "internal"),
        # last, first, avg, unruled (known-bad), and count_distinct members on last day
        ("field:bal_last", "label", "Ending balance"), ("field:bal_last", "role", "measure"), ("field:bal_last", "entity_kind", "bal"),
        ("field:bal_last", "source_attr", "snap_balance"), ("field:bal_last", "transform", "none"), ("field:bal_last", "aggregation", "sum"),
        ("field:bal_last", "additivity", "semi_additive"), ("field:bal_last", "period_rule", "last"), ("field:bal_last", "sensitivity", "internal"),
        ("field:bal_first", "label", "Opening balance"), ("field:bal_first", "role", "measure"), ("field:bal_first", "entity_kind", "bal"),
        ("field:bal_first", "source_attr", "snap_balance"), ("field:bal_first", "transform", "none"), ("field:bal_first", "aggregation", "sum"),
        ("field:bal_first", "additivity", "semi_additive"), ("field:bal_first", "period_rule", "first"), ("field:bal_first", "sensitivity", "internal"),
        ("field:bal_avg", "label", "Average balance"), ("field:bal_avg", "role", "measure"), ("field:bal_avg", "entity_kind", "bal"),
        ("field:bal_avg", "source_attr", "snap_balance"), ("field:bal_avg", "transform", "none"), ("field:bal_avg", "aggregation", "sum"),
        ("field:bal_avg", "additivity", "semi_additive"), ("field:bal_avg", "period_rule", "avg"), ("field:bal_avg", "sensitivity", "internal"),
        ("field:bal_unruled", "label", "Unruled balance"), ("field:bal_unruled", "role", "measure"), ("field:bal_unruled", "entity_kind", "bal"),
        ("field:bal_unruled", "source_attr", "snap_balance"), ("field:bal_unruled", "transform", "none"), ("field:bal_unruled", "aggregation", "sum"),
        ("field:bal_unruled", "additivity", "semi_additive"), ("field:bal_unruled", "sensitivity", "internal"),
        ("field:members_eom", "label", "Members on last day"), ("field:members_eom", "role", "measure"), ("field:members_eom", "entity_kind", "bal"),
        ("field:members_eom", "source_attr", "snap_member"), ("field:members_eom", "transform", "none"), ("field:members_eom", "aggregation", "count_distinct"),
        ("field:members_eom", "additivity", "semi_additive"), ("field:members_eom", "period_rule", "last"), ("field:members_eom", "sensitivity", "internal"),
    ], at)
    # Snapshots: Jan 15 (A: 80 M1, B: 40 M2), Jan 31 (A: 100 M1, A: 25 M3, B: 50 M2), Feb 29 (A: 120 M1, B: 60 M2)
    snaps = [
        ("bal:1", "2024-01-15", "A", "80.00", "M1"),
        ("bal:2", "2024-01-15", "B", "40.00", "M2"),
        ("bal:3", "2024-01-31", "A", "100.00", "M1"),
        ("bal:4", "2024-01-31", "A", "25.00", "M3"),
        ("bal:5", "2024-01-31", "B", "50.00", "M2"),
        ("bal:6", "2024-02-29", "A", "120.00", "M1"),
        ("bal:7", "2024-02-29", "B", "60.00", "M2"),
    ]
    rows = []
    for e, d, p, b, mem in snaps:
        rows += [(e, "snap_date", d), (e, "snap_plan", p), (e, "snap_balance", b), (e, "snap_member", mem)]
    sl.admit_rows(conn, "semi-data", rows, "2099-01-02T00:00:00Z", origin="observed")

    # 1. last: sums across plans (100+25+50=175 in Jan, 120+60=180 in Feb), never sums Jan 15 + Jan 31
    r_mo = sl.plan(conn, {"measures": ["bal_last"], "dimensions": ["snap_month"]})
    check("last sums across plans on last day of each month",
          r_mo["status"] == "answered" and r_mo["served_by"]["surface"] == "surface:tall" and
          r_mo["rows"] == [{"snap_month": "2024-01", "bal_last": 175.0}, {"snap_month": "2024-02", "bal_last": 180.0}])
    check("receipt names Q2 and Q8 semi-additive steps",
          any(s["joint"] == "Q2 semi-additive" and s["result"] == "pass" for s in r_mo["steps"]) and
          any(s["joint"] == "Q8 semi-additive" and s["result"] == "pass" for s in r_mo["steps"]))
    # Across plans without month: picks latest day (2024-02-29 -> 120 + 60 = 180), NEVER sums Jan + Feb (355)!
    r_gt = sl.plan(conn, {"measures": ["bal_last"], "dimensions": []}, record=False)
    check("grand total picks last snapshot (180), never sums months (355)", r_gt["rows"] == [{"bal_last": 180.0}])
    r_pl = sl.plan(conn, {"measures": ["bal_last"], "dimensions": ["snap_plan"]}, record=False)
    check("by plan across months picks each plan's last day", r_pl["rows"] == [
        {"snap_plan": "A", "bal_last": 120.0}, {"snap_plan": "B", "bal_last": 60.0}])
    # 2. first: Jan 15 -> 80+40=120, Feb 29 -> 120+60=180
    r_first = sl.plan(conn, {"measures": ["bal_first"], "dimensions": ["snap_month"]}, record=False)
    check("first picks opening day of each month", r_first["rows"] == [
        {"snap_month": "2024-01", "bal_first": 120.0}, {"snap_month": "2024-02", "bal_first": 180.0}])
    # 3. avg: Jan avg of daily totals (120 on Jan 15, 175 on Jan 31) = 147.5; Feb = 180.0
    r_avg = sl.plan(conn, {"measures": ["bal_avg"], "dimensions": ["snap_month"]}, record=False)
    check("avg averages daily totals within each month", r_avg["rows"] == [
        {"snap_month": "2024-01", "bal_avg": 147.5}, {"snap_month": "2024-02", "bal_avg": 180.0}])
    # 4. members on the last day of each month (count_distinct): Jan 31 has M1,M2,M3 (3); Feb 29 has M1,M2 (2)
    r_mem = sl.plan(conn, {"measures": ["members_eom"], "dimensions": ["snap_month"]}, record=False)
    check("members on last day of each month (count_distinct)", r_mem["rows"] == [
        {"snap_month": "2024-01", "members_eom": 3}, {"snap_month": "2024-02", "members_eom": 2}])
    # 5. Known-bad: summing a semi-additive balance without period_rule is refused at Q2!
    r_bad = sl.plan(conn, {"measures": ["bal_unruled"], "dimensions": ["snap_month"]}, record=False)
    check("semi-additive measure without period_rule refused at Q2",
          r_bad["status"] == "refused: semi-additive measure needs period_rule")
    # 6. Known-bad: rollup steps aside and says why; tree/flow refused
    roll = [a for a in r_mo["alternatives"] if a["form"] == "rollup"][0]
    check("rollup steps aside for semi-additive balance", not roll["eligible"] and "semi-additive" in roll["reason"])
    check("flow refuses semi-additive measure", sl.plan(conn, {"measures": ["bal_last"], "dimensions": ["snap_month", "snap_plan"],
          "shape": "flow"}, record=False)["status"].startswith("refused"))
    # 6b. Regressions (PR 962 review):
    # - Last-day snapshot missing every member key and balance returns None (never 0 members); recorded 0.00 balance is preserved
    sl.admit_rows(conn, "semi-missing-and-zero", [
        ("bal:88", "snap_date", "2024-03-31"), ("bal:88", "snap_plan", "A"),
        ("bal:89", "snap_date", "2024-04-30"), ("bal:89", "snap_plan", "A"),
        ("bal:89", "snap_balance", "0.00"), ("bal:89", "snap_member", "M1"),
    ], "2099-01-02T12:00:00Z", origin="observed")
    r_miss = sl.plan(conn, {"measures": ["members_eom", "bal_last"], "dimensions": ["snap_month"]}, record=False)
    check("missing member key on chosen day returns blank (never 0) and preserves recorded 0.00 balance",
          r_miss["rows"] == [
              {"snap_month": "2024-01", "members_eom": 3, "bal_last": 175.0},
              {"snap_month": "2024-02", "members_eom": 2, "bal_last": 180.0},
              {"snap_month": "2024-03", "members_eom": None, "bal_last": None},
              {"snap_month": "2024-04", "members_eom": 1, "bal_last": 0.0},
          ])
    # - Decimal semi-additive sum reading text/code source_attr refuses at Q2 (never mislabelled as invalid period_anchor date)
    conn_m, _ = fresh()
    sl.admit_rows(conn_m, "semi-mismatch", [
        ("field:paid_amount", "source_attr", "claim_form"),
        ("field:paid_amount", "additivity", "semi_additive"),
        ("field:paid_amount", "aggregation", "sum"),
        ("field:paid_amount", "period_rule", "last"),
    ], "2099-02-01T00:00:00Z")
    r_mis = sl.plan(conn_m, {"measures": ["paid_amount"], "dimensions": []}, record=False)
    check("decimal semi-additive sum reading text source_attr refused at Q2 (not invalid period_anchor date)",
          r_mis["status"] == "refused: semi-additive needs numeric type" and
          any(s["joint"] == "Q2 semi-additive" and s["result"] == "refused" and "claim_form" in s["detail"] for s in r_mis["steps"]))
    # 7. Known-bad: missing period_anchor date on a fact row is refused at Q8, never silently dropped
    sl.admit_rows(conn, "semi-nodate", [("bal:99", "snap_plan", "A"), ("bal:99", "snap_balance", "999.00")],
                  "2099-01-03T00:00:00Z", origin="observed")
    check("missing period_anchor date refused at Q8",
          sl.plan(conn, {"measures": ["bal_last"], "dimensions": ["snap_plan"]}, record=False)["status"] == "refused: invalid period_anchor date")
    # 8. Field page and export_model reflect period_rule
    check("field_page shows period_rule", "period rule | last" in sl.field_page(conn, "bal_last"))
    check("export_model lists semi_additive_rules", sl.export_model(conn, at)["operators"]["semi_additive_rules"] == ["last", "first", "avg"])


def t32_m9_nested():
    conn, _ = fresh()
    q = dict(Q, nested={"grain": ["bill_kind"], "aggregation": "avg"})
    r = sl.plan(conn, q)
    roll = "surface:paid_by_service_month_form"
    check("coarse rollup steps aside", not serves_or_eligible(r, roll) and
          any(a["surface"] == roll and "grain" in a["reason"] for a in r["alternatives"]))
    check("forced rollup refused", sl.plan(conn, dict(q, force_surface=roll))["status"].startswith("refused"))
    check("inner has own receipt", r["inner_receipt"] != r["receipt"] and
          any(x["joint"] == "Q8 nested" and r["inner_receipt"] in x["detail"] for x in r["steps"]))
    check("inner receipt recorded", conn.execute(
        "SELECT 1 FROM receipts WHERE run_id=? AND name='Q2 inner grain' AND result='pass'",
        (r["inner_receipt"],)).fetchone() is not None)
    check("duplicate grain refused", sl.plan(conn, dict(Q, nested={"grain": ["claim_form"],
          "aggregation": "avg"}))["status"].startswith("refused"))
    sl.admit_rows(conn, "MEMBER-GRAIN", [("field:member_key", a, v) for a, v in (
        ("role", "dimension"), ("entity_kind", "hwclm"), ("source_attr", "member_key"),
        ("transform", "none"), ("sensitivity", "restricted"))], "2099-01-01T00:00:00Z")
    by_plan = dict(measures=["paid_amount"], dimensions=["plan_code"], audience="restricted")
    nested = dict(by_plan, nested={"grain": ["member_key"], "aggregation": "avg"})
    check("inner sensitivity enforced", sl.plan(conn, dict(nested, audience="internal"))["status"].startswith("refused"))
    answer = sl.plan(conn, nested)
    ref = sl.plan(conn, dict(by_plan, measures=["paid_amount", "claimant_count"], force_surface="surface:tall"))
    check("mean of member totals by plan", bool(answer["rows"]) and all(
          abs(a["paid_amount"] - b["paid_amount"] / b["claimant_count"]) < 1e-7 and a["plan_code"] == b["plan_code"]
          for a, b in zip(answer["rows"], ref["rows"])) and len(answer["rows"]) == len(ref["rows"]))


def t35_m10_locality():
    """Round D M10 (and Round B aggregate locality): a locality row names the entity kind whose distinct rows a measure
    runs over across joins (Malloy aggregate locality). Known-bad: a measure crossing a one-to-many path without a
    locality row is refused at Q4; naive claim-level join inflates high-utilizer members."""
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    # Admit member_age (undated integer per member) and a one_to_many join edge member -> hwclm on member_key
    sl.admit_rows(conn, "loc-dict", [
        ("term:member_age", "meaning", "member age in years"), ("term:member_age", "type", "integer"),
        ("term:member_age", "unit", "years"), ("term:member_age", "owner", "test"),
        ("term:avg_member_age", "meaning", "average member age counted once per distinct member"),
        ("term:avg_member_age", "type", "decimal"), ("term:avg_member_age", "unit", "years"),
        ("term:avg_member_age", "grain", "member"), ("term:avg_member_age", "period_anchor", "member_age"), ("term:avg_member_age", "owner", "test"),
        ("term:sum_member_age_local", "meaning", "sum of member ages counted once per distinct member"),
        ("term:sum_member_age_local", "type", "integer"), ("term:sum_member_age_local", "unit", "years"),
        ("term:sum_member_age_local", "grain", "member"), ("term:sum_member_age_local", "period_anchor", "member_age"), ("term:sum_member_age_local", "owner", "test"),
        ("term:sum_member_age_noloc", "meaning", "sum of member ages with NO locality row"),
        ("term:sum_member_age_noloc", "type", "integer"), ("term:sum_member_age_noloc", "unit", "years"),
        ("term:sum_member_age_noloc", "grain", "member"), ("term:sum_member_age_noloc", "period_anchor", "member_age"), ("term:sum_member_age_noloc", "owner", "test"),
        ("term:bad_loc_kind", "meaning", "bad locality kind"), ("term:bad_loc_kind", "type", "decimal"),
        ("term:bad_loc_kind", "unit", "years"), ("term:bad_loc_kind", "grain", "member"), ("term:bad_loc_kind", "period_anchor", "member_age"), ("term:bad_loc_kind", "owner", "test"),
        ("term:bad_loc_add", "meaning", "bad additive locality"), ("term:bad_loc_add", "type", "integer"),
        ("term:bad_loc_add", "unit", "years"), ("term:bad_loc_add", "grain", "member"), ("term:bad_loc_add", "period_anchor", "member_age"), ("term:bad_loc_add", "owner", "test"),
    ], at)
    sl.admit_rows(conn, "loc-model", [
        ("edge:join-member-hwclm", "from", "kind:member"), ("edge:join-member-hwclm", "kind", sl.P + "joins"),
        ("edge:join-member-hwclm", "to", "kind:hwclm"), ("edge:join-member-hwclm", "rule", "one member has many claim versions"),
        ("edge:join-member-hwclm", "join_from", "member_key"), ("edge:join-member-hwclm", "cardinality", "one_to_many"),
        ("field:avg_member_age", "label", "Average member age"), ("field:avg_member_age", "role", "measure"),
        ("field:avg_member_age", "entity_kind", "member"), ("field:avg_member_age", "source_attr", "member_age"),
        ("field:avg_member_age", "transform", "none"), ("field:avg_member_age", "aggregation", "avg"),
        ("field:avg_member_age", "locality", "member"), ("field:avg_member_age", "additivity", "non_additive"),
        ("field:avg_member_age", "sensitivity", "internal"),
        ("field:sum_member_age_local", "label", "Distinct member age sum"), ("field:sum_member_age_local", "role", "measure"),
        ("field:sum_member_age_local", "entity_kind", "member"), ("field:sum_member_age_local", "source_attr", "member_age"),
        ("field:sum_member_age_local", "transform", "none"), ("field:sum_member_age_local", "aggregation", "sum"),
        ("field:sum_member_age_local", "locality", "member"), ("field:sum_member_age_local", "additivity", "non_additive"),
        ("field:sum_member_age_local", "sensitivity", "internal"),
        ("field:sum_member_age_noloc", "label", "Unlocalized member age sum"), ("field:sum_member_age_noloc", "role", "measure"),
        ("field:sum_member_age_noloc", "entity_kind", "member"), ("field:sum_member_age_noloc", "source_attr", "member_age"),
        ("field:sum_member_age_noloc", "transform", "none"), ("field:sum_member_age_noloc", "aggregation", "sum"),
        ("field:sum_member_age_noloc", "additivity", "additive"), ("field:sum_member_age_noloc", "sensitivity", "internal"),
        ("field:bad_loc_kind", "label", "Bad loc kind"), ("field:bad_loc_kind", "role", "measure"),
        ("field:bad_loc_kind", "entity_kind", "member"), ("field:bad_loc_kind", "source_attr", "member_age"),
        ("field:bad_loc_kind", "transform", "none"), ("field:bad_loc_kind", "aggregation", "avg"),
        ("field:bad_loc_kind", "locality", "bogus"), ("field:bad_loc_kind", "additivity", "non_additive"),
        ("field:bad_loc_kind", "sensitivity", "internal"),
        ("field:bad_loc_add", "label", "Bad loc additive"), ("field:bad_loc_add", "role", "measure"),
        ("field:bad_loc_add", "entity_kind", "member"), ("field:bad_loc_add", "source_attr", "member_age"),
        ("field:bad_loc_add", "transform", "none"), ("field:bad_loc_add", "aggregation", "sum"),
        ("field:bad_loc_add", "locality", "member"), ("field:bad_loc_add", "additivity", "additive"),
        ("field:bad_loc_add", "sensitivity", "internal"),
    ], at)
    # Two controlled synthetic members in year 2045: M_OLD (age 70) has 4 PROF claims; M_YOUNG (age 30) has 1 PROF claim & 1 INST claim.
    # Distinct member average for PROF = (70 + 30)/2 = 50.0 (naive claim-weighted join gives (4*70 + 30)/5 = 62.0!).
    syn = [
        ("member:LOC1", "member_age", "70"), ("member:LOC1", "sex", "F"),
        ("member:LOC2", "member_age", "30"), ("member:LOC2", "sex", "M"),
    ]
    for i in range(4):
        e = "hwclm:LOCA%d#1" % i
        syn += [(e, "hw_claim_id", "LOCA%d" % i), (e, "member_key", "member:LOC1"), ("hwclm:LOCA%d#1" % i, "claim_form", "PROF"),
                (e, "service_from", "2045-01-0%d" % (i + 1)), (e, "provider_key", "provider:9000104037")]
    syn += [("hwclm:LOCB1#1", "hw_claim_id", "LOCB1"), ("hwclm:LOCB1#1", "member_key", "member:LOC2"),
            ("hwclm:LOCB1#1", "claim_form", "PROF"), ("hwclm:LOCB1#1", "service_from", "2045-01-05"),
            ("hwclm:LOCB1#1", "provider_key", "provider:9000104037"),
            ("hwclm:LOCB2#1", "hw_claim_id", "LOCB2"), ("hwclm:LOCB2#1", "member_key", "member:LOC2"),
            ("hwclm:LOCB2#1", "claim_form", "INST"), ("hwclm:LOCB2#1", "service_from", "2045-01-06"),
            ("hwclm:LOCB2#1", "provider_key", "provider:9000104037")]
    sl.admit_rows(conn, "loc-data", syn, "2099-01-02T00:00:00Z", origin="observed")

    # 1. Known-bad: crossing one-to-many without a locality row is refused at Q4 (fan-out)
    r_bad = sl.plan(conn, {"measures": ["sum_member_age_noloc"], "dimensions": ["claim_form"], "filters": {"service_year": "2045"}}, record=False)
    check("measure crossing one-to-many without locality refused at Q4", r_bad["status"] == "refused: fan-out")

    # 2. With locality='member': exact distinct-member average (50.0, NOT naive 62.0) and sum (100.0, NOT naive 310.0)!
    r_avg = sl.plan(conn, {"measures": ["avg_member_age"], "dimensions": ["claim_form"], "filters": {"service_year": "2045"}})
    check("locality avg answered on S0", r_avg["status"] == "answered" and r_avg["served_by"]["surface"] == "surface:tall")
    check("distinct-member average for PROF is 50.0 (not naive 62.0) and INST is 30.0",
          r_avg["rows"] == [{"claim_form": "INST", "avg_member_age": 30.0}, {"claim_form": "PROF", "avg_member_age": 50.0}])
    check("receipt names Q2 and Q8 locality steps",
          any(s["joint"] == "Q2 locality" and s["result"] == "pass" for s in r_avg["steps"]) and
          any(s["joint"] == "Q8 locality" and s["result"] == "pass" for s in r_avg["steps"]))
    r_sum = sl.plan(conn, {"measures": ["sum_member_age_local"], "dimensions": ["claim_form"], "filters": {"service_year": "2045"}}, record=False)
    check("distinct-member sum for PROF is 100.0 (not naive 310.0)",
          r_sum["rows"] == [{"claim_form": "INST", "sum_member_age_local": 30.0}, {"claim_form": "PROF", "sum_member_age_local": 100.0}])

    # 3. Multi-hop past one-to-many: member -> hwclm (1:N) -> provider (N:1) -> specialty
    r_spec = sl.plan(conn, {"measures": ["avg_member_age"], "dimensions": ["specialty"], "filters": {"service_year": "2045"}}, record=False)
    check("multi-hop through one-to-many then many-to-one deduplicates per member",
          r_spec["status"] == "answered" and len(r_spec["rows"]) == 1 and r_spec["rows"][0]["avg_member_age"] == 50.0)

    # 4. Keyset combined with locality
    r_ks = sl.plan(conn, {"measures": ["avg_member_age"], "dimensions": ["claim_form"], "filters": {"service_year": "2045"},
                          "keyset": {"kind": "member", "expr": "sex = F"}}, record=False)
    check("keyset narrows locality query to matching members", r_ks["rows"] == [{"claim_form": "PROF", "avg_member_age": 70.0}])

    # 5. Known-bad: non-S0 surface forced refused, bad locality definitions refused at Q2
    check("non-S0 surface refused for locality", sl.plan(conn, {"measures": ["avg_member_age"], "dimensions": ["claim_form"],
          "filters": {"service_year": "2045"}, "force_surface": "surface:star"}, record=False)["status"].startswith("refused"))
    check("unknown locality kind refused at Q2", sl.plan(conn, {"measures": ["bad_loc_kind"], "dimensions": ["claim_form"]}, record=False)["status"] == "refused: unknown locality kind")
    check("additive locality measure refused at Q2", sl.plan(conn, {"measures": ["bad_loc_add"], "dimensions": ["claim_form"]}, record=False)["status"] == "refused: locality measure must be non-additive")
    check("field_page shows locality", "locality | member" in sl.field_page(conn, "avg_member_age"))
    # Regression (PR 960 review): decimal measure revised to read text/code source_attr must refuse at Q2, never crash Decimal
    conn_m, _ = fresh()
    sl.admit_rows(conn_m, "loc-mismatch", [
        ("field:paid_amount", "source_attr", "claim_form"),
        ("field:paid_amount", "additivity", "non_additive"),
        ("field:paid_amount", "aggregation", "avg"),
        ("field:paid_amount", "locality", "hwclm"),
    ], "2099-02-01T00:00:00Z")
    r_mis = sl.plan(conn_m, {"measures": ["paid_amount"], "dimensions": []}, record=False)
    check("decimal locality avg reading text source_attr refused at Q2 (no InvalidOperation)",
          r_mis["status"] == "refused: locality numeric type" and
          any(s["joint"] == "Q2 locality" and s["result"] == "refused" and "claim_form" in s["detail"] for s in r_mis["steps"]))


def t29_type3_dimension():
    conn, _ = fresh()
    at = "2099-02-01T00:00:00Z"
    args = ("member", "plan_code", "2024-02-29", "2024-03-01")
    e = "member:TYPE3"
    sl.admit_rows(conn, "T3", [(e, "plan_code", "OLD", "2024-01-01", args[2]),
                                (e, "plan_code", "NEW", args[3], None),
                                ("member:OVER", "plan_code", "A", "2024-01-01", args[2]),
                                ("member:OVER", "plan_code", "B", args[2], None),
                                ("member:GAP", "plan_code", "NEW", args[3], None)],
                  at, origin="observed", source="test: type 3")
    sl.build_type3(conn, *args, at)

    def refused(audience):
        try:
            sl.type3_keys(conn, *args, "prior", "OLD", audience)
        except k.Refusal:
            return True
        return False

    check("unwitnessed type 3 refused", refused("restricted"))
    check("two dated S0 columns agree", not sl.witness_type3(conn, at))
    check("prior includes last valid day", e in sl.type3_keys(conn, *args, "prior", "OLD", "restricted"))
    check("current includes first valid day", e in sl.type3_keys(conn, *args, "current", "NEW", "restricted"))
    check("gap preserved", tuple(conn.execute("SELECT prior_value, prior_count FROM dim_type3 WHERE entity='member:GAP'").fetchone()) == (None, 0))
    check("overlap preserved", tuple(conn.execute(
        "SELECT prior_value, prior_count FROM dim_type3 WHERE entity='member:OVER'").fetchone()) == (None, 2))
    check("type 3 audience enforced", refused("public"))
    for interrupted in (False, True):
        if interrupted:
            conn.execute("""CREATE TEMP TRIGGER prevent_registration BEFORE INSERT ON intake
                            BEGIN SELECT RAISE(ABORT, 'registration interrupted'); END""")
        try:
            sl.build_type3(conn, *args[:2], args[3], "2024-03-02", at if interrupted else "2099-01-31T00:00:00Z")
        except Exception as exc:
            check("expected registration failure", ("registration interrupted" if interrupted else
                  "earlier than the latest recorded time") in str(exc))
        else:
            raise AssertionError("replacement unexpectedly admitted")
        conn.rollback()
        if interrupted:
            conn.execute("DROP TRIGGER prevent_registration")
        check("failed rebuild preserves witnessed prior", e in sl.type3_keys(conn, *args, "prior", "OLD", "restricted"))
    conn.execute("UPDATE dim_type3 SET prior_value=current_value WHERE entity=?", (e,))
    check("overwriting history fails only prior day", sl.witness_type3(conn, at) == [args[2]])
    check("failed build refused", refused("restricted"))
    sl.build_type3(conn, *args, at)
    check("rebuild needs a new witness", refused("restricted"))
    check("rebuild repairs history", not sl.witness_type3(conn, at) and not refused("restricted"))
    sl.admit_rows(conn, "T3-LATE", [("member:LATE", "plan_code", "NEW", args[3], None)],
                  "2099-02-02T00:00:00Z", origin="observed", source="test: late")
    check("stale comparison refused", refused("restricted"))


def t30_blind_round_a_mart_stitch_trace_breaks():
    """Round A blind attack (antigravity-derpy, pre-seal sha256:acdd6a75e0b51abef6a1619546736899f2064ad1845f3561e72d24bb82b6baa4).
    Failed on claude/complete-semantic-layer @ d7922d45 on 4 confirmed breaks (CL16-CL19); all fixed in the synthesis:
      1. CL16 (Attack 1): Q1c mart field check misses caller keyset via() and anyattr(), reading unpublished attrs.
      2. CL17 (Attack 3): plan() dispatches stitched ratios (pmpm) before Q1c and stitch() drops req['mart']
         (answering unpublished pmpm, unknown marts, unscoped all-member totals and non-mart surfaces).
      3. CL18 (Attack 5): trace(), object_page() and field_page() accept no audience parameter and leak restricted
         birth_date/birth_year values; trace(known_at=...) leaks holds admitted after known_at.
      4. CL19 (Attack 4b): explore=True ignores known_at and leaks newly staged intake rows into historical cutoffs.
    Also records held attacks as passing evidence: unpublished mart filter refused, stale mart surface does not fall
    back to surface:tall, explore audience check + receipt, via() restricted-leaf refusal, via() cutoff parity,
    not via() universe complement, and star + Type-2 keyset parity with S0."""
    import inspect

    # --- Attack 1 (CL16) + Attack 2 (held) ---
    conn, _ = fresh()
    sl.admit_rows(conn, "mart-hw-a", [("mart:hw_claims", a, v) for a, v in (
        ("mart_subject", "Heronwood claims by member plan, women only"),
        ("mart_fields", "claim_count|paid_amount|plan_code|claim_form|zip3"),
        ("mart_surfaces", "surface:star"), ("mart_scope_kind", "member"), ("mart_scope", "sex = F"))], demo.SURFACES_AT)
    q = {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "hw_claims"}
    r_via = sl.plan(conn, dict(q, keyset={"kind": "member", "expr": "via(~member_key/provider_key/specialty) = Cardiology"}), record=False)
    check("CL16: mart keyset via() reading unpublished specialty is refused outside the mart",
          r_via["status"] == "refused: outside the mart")
    r_any = sl.plan(conn, dict(q, keyset={"kind": "member", "expr": "anyattr(type=code)"}), record=False)
    check("CL16: mart keyset anyattr() reading unpublished sex is refused outside the mart",
          r_any["status"] == "refused: outside the mart")
    check("held A1d: mart filter on unpublished service_month is refused outside the mart",
          sl.plan(conn, dict(q, filters={"service_month": "2025-01"}), record=False)["status"] == "refused: outside the mart")
    sl.admit_rows(conn, "stale-bump-a", [("hwclm:C_STALE", "claim_form", "professional"),
                                         ("hwclm:C_STALE", "paid_delta", "100"),
                                         ("hwclm:C_STALE", "member_key", "member:P008"),
                                         ("hwclm:C_STALE", "service_from", "2025-02-01")], "2026-01-01T00:00:00Z", origin="observed")
    r_stale = sl.plan(conn, q, record=False)
    check("held A2: stale mart surface refuses instead of falling back to surface:tall",
          r_stale["status"] == "refused: no eligible surface" and r_stale.get("served_by") is None)

    # --- Attack 3 (CL17): stitched ratio (chasm trap) vs data marts ---
    conn, _ = fresh()
    sl.admit_rows(conn, "mart-hw-b", [("mart:hw_claims", a, v) for a, v in (
        ("mart_subject", "Heronwood claims by member plan, women only"),
        ("mart_fields", "claim_count|paid_amount|plan_code|claim_form|zip3"),
        ("mart_surfaces", "surface:star"), ("mart_scope_kind", "member"), ("mart_scope", "sex = F"))], demo.SURFACES_AT)
    check("CL17: stitched ratio outside mart_fields is refused outside the mart",
          sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"], "mart": "hw_claims"}, record=False)["status"]
          == "refused: outside the mart")
    check("CL17: stitched ratio in unknown mart is refused",
          sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"], "mart": "no_such_mart"}, record=False)["status"]
          == "refused: unknown mart")
    sl.admit_rows(conn, "mart-pmpm-w", [("mart:pmpm_women", a, v) for a, v in (
        ("mart_subject", "PMPM women only"),
        ("mart_fields", "pmpm|paid_amount|member_months|plan_code"),
        ("mart_surfaces", "surface:star"), ("mart_scope_kind", "member"), ("mart_scope", "sex = F"))], demo.SURFACES_AT)
    r_mart = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"], "mart": "pmpm_women"}, record=False)
    r_women = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"],
                             "keyset": {"kind": "member", "expr": "sex = F"}}, record=False)
    sl.admit_rows(conn, "mart-pmpm-w2", [("mart:pmpm_women_any", a, v) for a, v in (
        ("mart_subject", "PMPM women only, any witnessed surface"),
        ("mart_fields", "pmpm|paid_amount|member_months|plan_code"),
        ("mart_surfaces", "surface:star|surface:obt|surface:timeseries_member|surface:tall"),
        ("mart_scope_kind", "member"), ("mart_scope", "sex = F"))], demo.SURFACES_AT)
    r_mart_any = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"], "mart": "pmpm_women_any"}, record=False)
    r_all = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"]}, record=False)
    check("CL17: stitched ratio in scoped mart applies mart_scope (matches women-only, not all members)",
          r_mart_any["status"] == "answered" and r_mart_any["rows"] == r_women["rows"] and r_mart_any["rows"] != r_all["rows"])
    check("CL17: a star-only mart refuses the part the star can't answer, naming it",
          r_mart["status"] == "refused: part member_months (refused: no eligible surface)")
    part_surfaces = {p["served_by"]["surface"] for p in (r_mart.get("parts") or {}).values() if p.get("served_by")}
    check("CL17: stitched ratio in mart honors mart_surfaces (never serves outside surface:star)",
          r_mart["status"] != "answered" or part_surfaces <= {"surface:star"})

    # --- Attack 4 (CL19 + held A4a/A4c): explorable middle ---
    conn, _ = fresh()
    check("held A4a: explore=True refuses restricted birth_year for internal audience",
          sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["birth_year"], "explore": True, "audience": "internal"},
                  record=False)["status"] == "refused: audience")
    k.stage(conn, "late-explore-a", [
        {"source_row": "lea-1", "entity": "hwclm:C_LATE_EXP", "attr": "claim_form", "value": "dental", "source": "late.csv", "origin": "observed"},
        {"source_row": "lea-2", "entity": "hwclm:C_LATE_EXP", "attr": "paid_delta", "value": "99900", "source": "late.csv", "origin": "observed"},
    ])
    r_exp_past = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"], "explore": True,
                                "known_at": "2024-01-01T00:00:00Z"}, record=False)
    check("CL19: explore=True respects known_at and does not leak later staged intake rows",
          not any(x.get("claim_form") == "dental" for x in (r_exp_past.get("rows") or [])))
    r_exp_rec = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"], "explore": True}, record=True)
    check("held A4c: explore=True writes a query receipt", bool(r_exp_rec.get("receipt")))

    # --- Attack 5 (CL18): self-explanation audience & known_at ---
    conn, _ = fresh()
    check("CL18: trace() refuses restricted birth_date for internal and shows nothing",
          sl.trace(conn, "member:P008", "birth_date")["status"] == "refused: audience"
          and not sl.trace(conn, "member:P008", "birth_date")["versions"])
    check("CL18: trace() shows birth_date to restricted",
          sl.trace(conn, "member:P008", "birth_date", audience="restricted")["found"])
    page_int = sl.object_page(conn, "member:P008")
    page_res = sl.object_page(conn, "member:P008", audience="restricted")
    check("CL18: object_page() omits restricted birth_date for internal and says rows are hidden",
          "| birth_date |" not in page_int and "not readable by 'internal'" in page_int and "| birth_date |" in page_res)
    check("CL18: field_page() gates restricted birth_year for internal",
          "not readable by 'internal'" in sl.field_page(conn, "birth_year")
          and "not readable" not in sl.field_page(conn, "birth_year", audience="restricted"))
    check("CL18: trace() keeps audience defaults in its signature",
          inspect.signature(sl.trace).parameters["audience"].default == "internal")
    k.stage(conn, "late-hold-a", [])
    k.admit(conn, "late-hold-a", "2026-06-01T00:00:00Z", engine_holds=[
        {"source_row": "lha-1", "entity": "member:P008", "attr": "plan_code", "value": "BAD",
         "code": "HOLD-TEST", "reason": "future hold", "source": "late.csv", "origin": "observed"}
    ])
    t_past = sl.trace(conn, "member:P008", "plan_code", known_at="2024-01-01T00:00:00Z")
    check("CL18: trace(known_at=...) excludes holds admitted after known_at",
          len(t_past["holds"]) == 0)

    # --- Attack 6 (held evidence): fan-trap via(), universe complement, star + Type-2 keyset ---
    conn, _ = fresh()
    check("held A6a: via() to restricted birth_date is refused for internal audience",
          sl.keyset(conn, "via(member_key/birth_date) = 1959-08-19", "hwclm", audience="internal")["status"] != "ok")
    ks_auto = sl.keyset(conn, "via(~member_key/provider_key/specialty) = Cardiology", "member", known_at=demo.T0)
    ks_tall = sl.keyset(conn, "via(~member_key/provider_key/specialty) = Cardiology", "member", known_at=demo.T0, _use="tall")
    check("held A6b: via() at earlier known_at steps aside from graph and matches S0",
          ks_auto.get("count") == ks_tall.get("count") and ks_auto.get("sample") == ks_tall.get("sample"))
    ks_pos = sl.keyset(conn, "via(~member_key/provider_key/specialty) = Cardiology", "member")
    ks_neg = sl.keyset(conn, "not via(~member_key/provider_key/specialty) = Cardiology", "member")
    check("held A6c: not via() is exact complement in declared member universe",
          ks_pos["count"] + ks_neg["count"] == ks_pos["of"])
    r_star = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"], "force_surface": "surface:star",
                            "keyset": {"kind": "member", "expr": "plan_code = HMO-ADV"}}, record=False)
    r_tall = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"], "force_surface": "surface:tall",
                            "keyset": {"kind": "member", "expr": "plan_code = HMO-ADV"}}, record=False)
    check("held A6d: star + Type-2 keyset on plan_code matches S0 (non-empty)",
          r_star["status"] == "answered" and len(r_star["rows"]) > 0 and r_star["rows"] == r_tall["rows"])


def t36_c78_f2_nonadditive_co_measures():
    """C78 F2: M4 stats (min/max/avg) paired with M5 percentile, M8 semi-additive, or M10 locality compute exact stats, never count_distinct."""
    at = "2099-01-01T00:00:00Z"
    # F2a: M5 percentile + M4 min/max/avg on {10, 10, 100}
    conn, _ = fresh()
    sl.admit_rows(conn, "f2a-defs", [
        ("term:p50_paid", "meaning", "median paid"), ("term:p50_paid", "type", "decimal"), ("term:p50_paid", "unit", "USD"),
        ("term:p50_paid", "grain", "claim version"), ("term:p50_paid", "period_anchor", "service_from"), ("term:p50_paid", "owner", "c78"),
        ("field:p50_paid", "label", "Median paid"), ("field:p50_paid", "role", "measure"), ("field:p50_paid", "entity_kind", "hwclm"),
        ("field:p50_paid", "source_attr", "paid_delta"), ("field:p50_paid", "transform", "none"), ("field:p50_paid", "aggregation", "percentile"),
        ("field:p50_paid", "percentile_of", "50"), ("field:p50_paid", "additivity", "non_additive"), ("field:p50_paid", "sensitivity", "internal"),
        ("term:min_paid", "meaning", "min paid"), ("term:min_paid", "type", "decimal"), ("term:min_paid", "unit", "USD"),
        ("term:min_paid", "grain", "claim version"), ("term:min_paid", "period_anchor", "service_from"), ("term:min_paid", "owner", "c78"),
        ("field:min_paid", "label", "Min paid"), ("field:min_paid", "role", "measure"), ("field:min_paid", "entity_kind", "hwclm"),
        ("field:min_paid", "source_attr", "paid_delta"), ("field:min_paid", "transform", "none"), ("field:min_paid", "aggregation", "min"),
        ("field:min_paid", "additivity", "non_additive"), ("field:min_paid", "sensitivity", "internal"),
        ("term:max_paid", "meaning", "max paid"), ("term:max_paid", "type", "decimal"), ("term:max_paid", "unit", "USD"),
        ("term:max_paid", "grain", "claim version"), ("term:max_paid", "period_anchor", "service_from"), ("term:max_paid", "owner", "c78"),
        ("field:max_paid", "label", "Max paid"), ("field:max_paid", "role", "measure"), ("field:max_paid", "entity_kind", "hwclm"),
        ("field:max_paid", "source_attr", "paid_delta"), ("field:max_paid", "transform", "none"), ("field:max_paid", "aggregation", "max"),
        ("field:max_paid", "additivity", "non_additive"), ("field:max_paid", "sensitivity", "internal"),
        ("term:avg_paid", "meaning", "avg paid"), ("term:avg_paid", "type", "decimal"), ("term:avg_paid", "unit", "USD"),
        ("term:avg_paid", "grain", "claim version"), ("term:avg_paid", "period_anchor", "service_from"), ("term:avg_paid", "owner", "c78"),
        ("field:avg_paid", "label", "Avg paid"), ("field:avg_paid", "role", "measure"), ("field:avg_paid", "entity_kind", "hwclm"),
        ("field:avg_paid", "source_attr", "paid_delta"), ("field:avg_paid", "transform", "none"), ("field:avg_paid", "aggregation", "avg"),
        ("field:avg_paid", "additivity", "non_additive"), ("field:avg_paid", "sensitivity", "internal"),
    ], at)
    sl.admit_rows(conn, "f2a-data", [
        ("hwclm:M4A#1", "hw_claim_id", "M4A"), ("hwclm:M4A#1", "claim_form", "PROF"), ("hwclm:M4A#1", "service_from", "2046-01-01"), ("hwclm:M4A#1", "paid_delta", "10"),
        ("hwclm:M4B#1", "hw_claim_id", "M4B"), ("hwclm:M4B#1", "claim_form", "PROF"), ("hwclm:M4B#1", "service_from", "2046-01-02"), ("hwclm:M4B#1", "paid_delta", "10"),
        ("hwclm:M4C#1", "hw_claim_id", "M4C"), ("hwclm:M4C#1", "claim_form", "PROF"), ("hwclm:M4C#1", "service_from", "2046-01-03"), ("hwclm:M4C#1", "paid_delta", "100"),
    ], "2099-01-02T00:00:00Z", origin="observed")
    r_m5 = sl.plan(conn, {"measures": ["p50_paid", "min_paid", "max_paid", "avg_paid"],
                          "dimensions": ["claim_form"], "filters": {"service_year": "2046"}}, record=False)
    check("C78 F2a: M5 percentile + M4 min/max/avg returns exact values",
          r_m5["status"] == "answered" and len(r_m5["rows"]) == 1
          and r_m5["rows"][0]["p50_paid"] == 10.0 and r_m5["rows"][0]["min_paid"] == 10.0
          and r_m5["rows"][0]["max_paid"] == 100.0 and r_m5["rows"][0]["avg_paid"] == 40.0)

    # F2b: M8 semi-additive + M4 max/avg on {80, 100, 100}
    conn, _ = fresh()
    sl.admit_rows(conn, "f2b-defs", [
        ("term:snap_date", "meaning", "day"), ("term:snap_date", "type", "date"), ("term:snap_date", "owner", "c78"),
        ("term:snap_balance", "meaning", "bal"), ("term:snap_balance", "type", "decimal"), ("term:snap_balance", "unit", "USD"), ("term:snap_balance", "owner", "c78"),
        ("term:snap_month", "meaning", "mo"), ("term:snap_month", "type", "text"), ("term:snap_month", "owner", "c78"),
        ("term:bal_last", "meaning", "end bal"), ("term:bal_last", "type", "decimal"), ("term:bal_last", "unit", "USD"), ("term:bal_last", "grain", "plan-day"), ("term:bal_last", "period_anchor", "snap_date"), ("term:bal_last", "owner", "c78"),
        ("term:max_bal", "meaning", "max bal"), ("term:max_bal", "type", "decimal"), ("term:max_bal", "unit", "USD"), ("term:max_bal", "grain", "plan-day"), ("term:max_bal", "period_anchor", "snap_date"), ("term:max_bal", "owner", "c78"),
        ("term:avg_bal", "meaning", "avg bal"), ("term:avg_bal", "type", "decimal"), ("term:avg_bal", "unit", "USD"), ("term:avg_bal", "grain", "plan-day"), ("term:avg_bal", "period_anchor", "snap_date"), ("term:avg_bal", "owner", "c78"),
        ("field:snap_month", "label", "SM"), ("field:snap_month", "role", "dimension"), ("field:snap_month", "entity_kind", "bal"), ("field:snap_month", "source_attr", "snap_date"), ("field:snap_month", "transform", "month"), ("field:snap_month", "sensitivity", "internal"),
        ("field:bal_last", "label", "BL"), ("field:bal_last", "role", "measure"), ("field:bal_last", "entity_kind", "bal"), ("field:bal_last", "source_attr", "snap_balance"), ("field:bal_last", "transform", "none"), ("field:bal_last", "aggregation", "sum"), ("field:bal_last", "additivity", "semi_additive"), ("field:bal_last", "period_rule", "last"), ("field:bal_last", "sensitivity", "internal"),
        ("field:max_bal", "label", "MB"), ("field:max_bal", "role", "measure"), ("field:max_bal", "entity_kind", "bal"), ("field:max_bal", "source_attr", "snap_balance"), ("field:max_bal", "transform", "none"), ("field:max_bal", "aggregation", "max"), ("field:max_bal", "additivity", "non_additive"), ("field:max_bal", "sensitivity", "internal"),
        ("field:avg_bal", "label", "AB"), ("field:avg_bal", "role", "measure"), ("field:avg_bal", "entity_kind", "bal"), ("field:avg_bal", "source_attr", "snap_balance"), ("field:avg_bal", "transform", "none"), ("field:avg_bal", "aggregation", "avg"), ("field:avg_bal", "additivity", "non_additive"), ("field:avg_bal", "sensitivity", "internal"),
    ], at)
    sl.admit_rows(conn, "f2b-data", [
        ("bal:1", "snap_date", "2024-01-15"), ("bal:1", "snap_balance", "80"),
        ("bal:2", "snap_date", "2024-01-31"), ("bal:2", "snap_balance", "100"),
        ("bal:3", "snap_date", "2024-01-31"), ("bal:3", "snap_balance", "100"),
    ], "2099-01-02T00:00:00Z", origin="observed")
    r_m8 = sl.plan(conn, {"measures": ["bal_last", "max_bal", "avg_bal"], "dimensions": ["snap_month"]}, record=False)
    r_m8_avg_solo = sl.plan(conn, {"measures": ["avg_bal"], "dimensions": ["snap_month"]}, record=False)
    check("C78 F2b: M8 semi-additive + M4 max/avg returns exact values matching standalone",
          r_m8["status"] == "answered" and len(r_m8["rows"]) == 1
          and r_m8["rows"][0]["bal_last"] == 200.0 and r_m8["rows"][0]["max_bal"] == 100
          and r_m8["rows"][0]["avg_bal"] == r_m8_avg_solo["rows"][0]["avg_bal"]
          and abs(r_m8["rows"][0]["avg_bal"] - (280.0 / 3.0)) < 1e-12)

    # F2c: M10 locality + M4 min/max on {70, 30, 30}
    conn, _ = fresh()
    sl.admit_rows(conn, "f2c-defs", [
        ("term:member_age", "meaning", "age"), ("term:member_age", "type", "integer"), ("term:member_age", "unit", "years"), ("term:member_age", "owner", "c78"),
        ("term:avg_age_loc", "meaning", "avg age"), ("term:avg_age_loc", "type", "decimal"), ("term:avg_age_loc", "unit", "years"), ("term:avg_age_loc", "grain", "member"), ("term:avg_age_loc", "period_anchor", "member_age"), ("term:avg_age_loc", "owner", "c78"),
        ("term:min_age", "meaning", "min age"), ("term:min_age", "type", "integer"), ("term:min_age", "unit", "years"), ("term:min_age", "grain", "member"), ("term:min_age", "period_anchor", "member_age"), ("term:min_age", "owner", "c78"),
        ("term:max_age", "meaning", "max age"), ("term:max_age", "type", "integer"), ("term:max_age", "unit", "years"), ("term:max_age", "grain", "member"), ("term:max_age", "period_anchor", "member_age"), ("term:max_age", "owner", "c78"),
        ("field:avg_age_loc", "label", "AL"), ("field:avg_age_loc", "role", "measure"), ("field:avg_age_loc", "entity_kind", "member"), ("field:avg_age_loc", "source_attr", "member_age"), ("field:avg_age_loc", "transform", "none"), ("field:avg_age_loc", "aggregation", "avg"), ("field:avg_age_loc", "locality", "member"), ("field:avg_age_loc", "additivity", "non_additive"), ("field:avg_age_loc", "sensitivity", "internal"),
        ("field:min_age", "label", "MI"), ("field:min_age", "role", "measure"), ("field:min_age", "entity_kind", "member"), ("field:min_age", "source_attr", "member_age"), ("field:min_age", "transform", "none"), ("field:min_age", "aggregation", "min"), ("field:min_age", "additivity", "non_additive"), ("field:min_age", "sensitivity", "internal"),
        ("field:max_age", "label", "MA"), ("field:max_age", "role", "measure"), ("field:max_age", "entity_kind", "member"), ("field:max_age", "source_attr", "member_age"), ("field:max_age", "transform", "none"), ("field:max_age", "aggregation", "max"), ("field:max_age", "additivity", "non_additive"), ("field:max_age", "sensitivity", "internal"),
    ], at)
    sl.admit_rows(conn, "f2c-data", [("member:LA", "member_age", "70"), ("member:LB", "member_age", "30"), ("member:LC", "member_age", "30")],
                  "2099-01-02T00:00:00Z", origin="observed")
    r_m10 = sl.plan(conn, {"measures": ["avg_age_loc", "min_age", "max_age"], "dimensions": []}, record=False)
    check("C78 F2c: M10 locality + M4 min/max returns exact values",
          r_m10["status"] == "answered" and len(r_m10["rows"]) == 1
          and abs(r_m10["rows"][0]["avg_age_loc"] - 43.3333) < 1e-4
          and r_m10["rows"][0]["min_age"] == 30 and r_m10["rows"][0]["max_age"] == 70)

    # F2d: shared sum/rounding parity with standalone SQL on sub-cent values, half-cent ties (even & odd, pos & neg), and float traps
    for raw, want in (("0.005", 0.01), ("-0.005", -0.01), ("0.025", 0.03), ("-0.025", -0.03),
                      ("2.675", 2.68), ("-2.675", -2.68), ("1.005", 1.01), ("-1.005", -1.01)):
        check("C78 F2d: _agg_co_measure sum %s rounds to %s" % (raw, want),
              sl._agg_co_measure("sum", [raw]) == want)
    f2d_cases = [
        ("subcent-with-100", "2046", ("0.004", "0.004", "100"), 100.0),
        ("subcent-all", "2047", ("0.004", "0.004", "0.004"), 0.0),
        ("half-even-pos", "2048", ("0.005", "0", "0"), 0.01),
        ("half-even-neg", "2049", ("-0.005", "0", "0"), -0.01),
        ("half-even-3x-pos", "2056", ("0.005", "0.005", "0.005"), 0.03),
        ("half-even-3x-neg", "2057", ("-0.005", "-0.005", "-0.005"), -0.03),
        ("half-025-pos", "2050", ("0.025", "0", "0"), 0.03),
        ("half-025-neg", "2051", ("-0.025", "0", "0"), -0.03),
        ("half-odd-2675-pos", "2052", ("2.675", "0", "0"), 2.68),
        ("half-odd-2675-neg", "2053", ("-2.675", "0", "0"), -2.68),
        ("half-float-1005-pos", "2054", ("1.005", "0", "0"), 1.01),
        ("half-float-1005-neg", "2055", ("-1.005", "0", "0"), -1.01),
    ]
    conn, _ = fresh()
    sl.admit_rows(conn, "f2d-defs", [
        ("term:p50_paid", "meaning", "median paid"), ("term:p50_paid", "type", "decimal"), ("term:p50_paid", "unit", "USD"),
        ("term:p50_paid", "grain", "claim version"), ("term:p50_paid", "period_anchor", "service_from"), ("term:p50_paid", "owner", "c78"),
        ("field:p50_paid", "label", "Median paid"), ("field:p50_paid", "role", "measure"), ("field:p50_paid", "entity_kind", "hwclm"),
        ("field:p50_paid", "source_attr", "paid_delta"), ("field:p50_paid", "transform", "none"), ("field:p50_paid", "aggregation", "percentile"),
        ("field:p50_paid", "percentile_of", "50"), ("field:p50_paid", "additivity", "non_additive"), ("field:p50_paid", "sensitivity", "internal"),
    ], at)
    f2d_rows = []
    for idx, (_label, yr, vals, _want) in enumerate(f2d_cases):
        for j, v in enumerate(vals):
            cid = "S%d_%d" % (idx, j)
            ent = "hwclm:%s#1" % cid
            f2d_rows.extend([
                (ent, "hw_claim_id", cid), (ent, "claim_form", "PROF"),
                (ent, "service_from", "%s-01-0%d" % (yr, j + 1)), (ent, "paid_delta", v),
            ])
    sl.admit_rows(conn, "f2d-data", f2d_rows, "2099-01-02T00:00:00Z", origin="observed")
    for label, yr, _vals, want in f2d_cases:
        r_solo = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"],
                                "filters": {"service_year": yr}, "force_surface": "surface:tall"}, record=False)
        for order in (["paid_amount", "p50_paid"], ["p50_paid", "paid_amount"]):
            r_pair = sl.plan(conn, {"measures": order, "dimensions": ["claim_form"],
                                    "filters": {"service_year": yr}, "force_surface": "surface:tall"}, record=False)
            check("C78 F2d (%s): %s paid_amount matches standalone (%s)" % (label, order, want),
                  r_solo["status"] == "answered" and r_pair["status"] == "answered"
                  and r_solo["rows"][0]["paid_amount"] == want
                  and r_pair["rows"][0]["paid_amount"] == r_solo["rows"][0]["paid_amount"])

    # F2e: exact integer extrema > 2^53 (9007199254740993) match standalone SQLite without float precision loss
    big = "9007199254740993"
    conn, _ = fresh()
    sl.admit_rows(conn, "f2e-defs", [
        ("term:p50_paid", "meaning", "median paid"), ("term:p50_paid", "type", "decimal"), ("term:p50_paid", "unit", "USD"),
        ("term:p50_paid", "grain", "claim version"), ("term:p50_paid", "period_anchor", "service_from"), ("term:p50_paid", "owner", "c78"),
        ("field:p50_paid", "label", "Median paid"), ("field:p50_paid", "role", "measure"), ("field:p50_paid", "entity_kind", "hwclm"),
        ("field:p50_paid", "source_attr", "paid_delta"), ("field:p50_paid", "transform", "none"), ("field:p50_paid", "aggregation", "percentile"),
        ("field:p50_paid", "percentile_of", "50"), ("field:p50_paid", "additivity", "non_additive"), ("field:p50_paid", "sensitivity", "internal"),
        ("term:max_paid", "meaning", "max paid"), ("term:max_paid", "type", "decimal"), ("term:max_paid", "unit", "USD"),
        ("term:max_paid", "grain", "claim version"), ("term:max_paid", "period_anchor", "service_from"), ("term:max_paid", "owner", "c78"),
        ("field:max_paid", "label", "Max paid"), ("field:max_paid", "role", "measure"), ("field:max_paid", "entity_kind", "hwclm"),
        ("field:max_paid", "source_attr", "paid_delta"), ("field:max_paid", "transform", "none"), ("field:max_paid", "aggregation", "max"),
        ("field:max_paid", "additivity", "non_additive"), ("field:max_paid", "sensitivity", "internal"),
        ("term:min_paid", "meaning", "min paid"), ("term:min_paid", "type", "decimal"), ("term:min_paid", "unit", "USD"),
        ("term:min_paid", "grain", "claim version"), ("term:min_paid", "period_anchor", "service_from"), ("term:min_paid", "owner", "c78"),
        ("field:min_paid", "label", "Min paid"), ("field:min_paid", "role", "measure"), ("field:min_paid", "entity_kind", "hwclm"),
        ("field:min_paid", "source_attr", "paid_delta"), ("field:min_paid", "transform", "none"), ("field:min_paid", "aggregation", "min"),
        ("field:min_paid", "additivity", "non_additive"), ("field:min_paid", "sensitivity", "internal"),
    ], at)
    sl.admit_rows(conn, "f2e-data", [
        ("hwclm:B1#1", "hw_claim_id", "B1"), ("hwclm:B1#1", "claim_form", "PROF"), ("hwclm:B1#1", "service_from", "2046-01-01"), ("hwclm:B1#1", "paid_delta", "10"),
        ("hwclm:B2#1", "hw_claim_id", "B2"), ("hwclm:B2#1", "claim_form", "PROF"), ("hwclm:B2#1", "service_from", "2046-01-02"), ("hwclm:B2#1", "paid_delta", "10"),
        ("hwclm:B3#1", "hw_claim_id", "B3"), ("hwclm:B3#1", "claim_form", "PROF"), ("hwclm:B3#1", "service_from", "2046-01-03"), ("hwclm:B3#1", "paid_delta", big),
    ], "2099-01-02T00:00:00Z", origin="observed")
    r_max_solo = sl.plan(conn, {"measures": ["max_paid"], "dimensions": [], "filters": {"service_year": "2046"}}, record=False)
    for order in (["max_paid", "p50_paid"], ["p50_paid", "max_paid"]):
        r_max_pair = sl.plan(conn, {"measures": order, "dimensions": [], "filters": {"service_year": "2046"}}, record=False)
        got = r_max_pair["rows"][0]["max_paid"]
        check("C78 F2e: %s preserves exact integer max 9007199254740993" % (order,),
              r_max_solo["status"] == "answered" and r_max_pair["status"] == "answered"
              and got == 9007199254740993 and isinstance(got, int)
              and got == r_max_solo["rows"][0]["max_paid"])

    # F2f: AVG parity (no 4dp truncation, no float accumulation drift), JSON-safe MIN/MAX types, and out-of-range refusals
    import json
    from decimal import Decimal, localcontext
    from fractions import Fraction
    big_int = "1" + "0" * 310
    big_frac = big_int + ".5"
    f2f_avg_cases = [
        ("whole-cents-repeating", "2060", ("10", "10", "100.01"), float(Fraction(12001, 300))),
        ("five-decimal-exact", "2061", ("1.23445", "1.23445", "1.23445"), 1.23445),
        ("cancellation-immune", "2062", ("100000000000000000000", "1", "-100000000000000000000"), float(Fraction(1, 3))),
    ]
    f2f_extrema_cases = [
        ("high-prec-decimal-max", "2063", ("12.123456789012345678", "12.123456789012345678", "12.123456789012345678"),
         "max_paid", 12.123456789012346, float),
        ("high-prec-decimal-min", "2063", ("12.123456789012345678", "12.123456789012345678", "12.123456789012345678"),
         "min_paid", 12.123456789012346, float),
        ("int-gt-int64-max", "2064", ("10", "10", "100000000000000000001"),
         "max_paid", 100000000000000000001, int),
        ("311-digit-int-max", "2065", ("10", "10", big_int),
         "max_paid", int(big_int), int),
    ]
    f2f_range_refusals = [
        ("311-digit-int-avg", "2065", ("10", "10", big_int), "avg_paid"),
        ("311-digit-frac-avg", "2066", ("10", "10", big_frac), "avg_paid"),
        ("311-digit-frac-max", "2066", ("10", "10", big_frac), "max_paid"),
        ("neg-311-digit-frac-min", "2067", ("10", "10", "-" + big_frac), "min_paid"),
    ]
    conn, _ = fresh()
    sl.admit_rows(conn, "f2f-defs", [
        ("term:p50_paid", "meaning", "median paid"), ("term:p50_paid", "type", "decimal"), ("term:p50_paid", "unit", "USD"),
        ("term:p50_paid", "grain", "claim version"), ("term:p50_paid", "period_anchor", "service_from"), ("term:p50_paid", "owner", "c78"),
        ("field:p50_paid", "label", "Median paid"), ("field:p50_paid", "role", "measure"), ("field:p50_paid", "entity_kind", "hwclm"),
        ("field:p50_paid", "source_attr", "paid_delta"), ("field:p50_paid", "transform", "none"), ("field:p50_paid", "aggregation", "percentile"),
        ("field:p50_paid", "percentile_of", "50"), ("field:p50_paid", "additivity", "non_additive"), ("field:p50_paid", "sensitivity", "internal"),
        ("term:avg_paid", "meaning", "avg paid"), ("term:avg_paid", "type", "decimal"), ("term:avg_paid", "unit", "USD"),
        ("term:avg_paid", "grain", "claim version"), ("term:avg_paid", "period_anchor", "service_from"), ("term:avg_paid", "owner", "c78"),
        ("field:avg_paid", "label", "Avg paid"), ("field:avg_paid", "role", "measure"), ("field:avg_paid", "entity_kind", "hwclm"),
        ("field:avg_paid", "source_attr", "paid_delta"), ("field:avg_paid", "transform", "none"), ("field:avg_paid", "aggregation", "avg"),
        ("field:avg_paid", "additivity", "non_additive"), ("field:avg_paid", "sensitivity", "internal"),
        ("term:min_paid", "meaning", "min paid"), ("term:min_paid", "type", "decimal"), ("term:min_paid", "unit", "USD"),
        ("term:min_paid", "grain", "claim version"), ("term:min_paid", "period_anchor", "service_from"), ("term:min_paid", "owner", "c78"),
        ("field:min_paid", "label", "Min paid"), ("field:min_paid", "role", "measure"), ("field:min_paid", "entity_kind", "hwclm"),
        ("field:min_paid", "source_attr", "paid_delta"), ("field:min_paid", "transform", "none"), ("field:min_paid", "aggregation", "min"),
        ("field:min_paid", "additivity", "non_additive"), ("field:min_paid", "sensitivity", "internal"),
        ("term:max_paid", "meaning", "max paid"), ("term:max_paid", "type", "decimal"), ("term:max_paid", "unit", "USD"),
        ("term:max_paid", "grain", "claim version"), ("term:max_paid", "period_anchor", "service_from"), ("term:max_paid", "owner", "c78"),
        ("field:max_paid", "label", "Max paid"), ("field:max_paid", "role", "measure"), ("field:max_paid", "entity_kind", "hwclm"),
        ("field:max_paid", "source_attr", "paid_delta"), ("field:max_paid", "transform", "none"), ("field:max_paid", "aggregation", "max"),
        ("field:max_paid", "additivity", "non_additive"), ("field:max_paid", "sensitivity", "internal"),
    ], at)
    f2f_rows, seen_yrs = [], set()
    for _lbl, yr, vals, *_rest in list(f2f_avg_cases) + list(f2f_extrema_cases) + list(f2f_range_refusals):
        if yr in seen_yrs:
            continue
        seen_yrs.add(yr)
        for j, v in enumerate(vals):
            cid = "F2F_%s_%d" % (yr, j)
            ent = "hwclm:%s#1" % cid
            f2f_rows.extend([
                (ent, "hw_claim_id", cid), (ent, "claim_form", "PROF"),
                (ent, "service_from", "%s-01-0%d" % (yr, j + 1)), (ent, "paid_delta", v),
            ])
    sl.admit_rows(conn, "f2f-data", f2f_rows, "2099-01-02T00:00:00Z", origin="observed")
    for prec in (28, 6):
        with localcontext() as ctx:
            ctx.prec = prec
            for label, yr, _vals, want in f2f_avg_cases:
                r_solo = sl.plan(conn, {"measures": ["avg_paid"], "dimensions": ["claim_form"],
                                        "filters": {"service_year": yr}, "force_surface": "surface:tall"}, record=False)
                for order in (["avg_paid", "p50_paid"], ["p50_paid", "avg_paid"]):
                    r_pair = sl.plan(conn, {"measures": order, "dimensions": ["claim_form"],
                                            "filters": {"service_year": yr}, "force_surface": "surface:tall"}, record=False)
                    v_solo, v_pair = r_solo["rows"][0]["avg_paid"], r_pair["rows"][0]["avg_paid"]
                    check("C78 F2f (%s, prec=%d): %s avg_paid matches standalone (%r) and is JSON-safe" % (label, prec, order, want),
                          r_solo["status"] == "answered" and r_pair["status"] == "answered"
                          and v_solo == want and v_pair == v_solo and type(v_pair) is type(v_solo) is float
                          and bool(json.dumps(r_pair["rows"])))
            for label, yr, _vals, meas, want, want_type in f2f_extrema_cases:
                r_solo = sl.plan(conn, {"measures": [meas], "dimensions": ["claim_form"],
                                        "filters": {"service_year": yr}, "force_surface": "surface:tall"}, record=False)
                for order in ([meas, "p50_paid"], ["p50_paid", meas]):
                    r_pair = sl.plan(conn, {"measures": order, "dimensions": ["claim_form"],
                                            "filters": {"service_year": yr}, "force_surface": "surface:tall"}, record=False)
                    v_solo, v_pair = r_solo["rows"][0][meas], r_pair["rows"][0][meas]
                    check("C78 F2f (%s, prec=%d): %s %s matches standalone (%s) and is JSON-safe" % (label, prec, order, meas, want_type.__name__),
                          r_solo["status"] == "answered" and r_pair["status"] == "answered"
                          and v_solo == want and v_pair == v_solo
                          and type(v_solo) is want_type and type(v_pair) is want_type
                          and bool(json.dumps(r_solo["rows"])) and bool(json.dumps(r_pair["rows"])))
            for label, yr, _vals, meas in f2f_range_refusals:
                r_solo = sl.plan(conn, {"measures": [meas], "dimensions": ["claim_form"],
                                        "filters": {"service_year": yr}, "force_surface": "surface:tall"}, record=False)
                for order in ([meas, "p50_paid"], ["p50_paid", meas]):
                    r_pair = sl.plan(conn, {"measures": order, "dimensions": ["claim_form"],
                                            "filters": {"service_year": yr}, "force_surface": "surface:tall"}, record=False)
                    check("C78 F2f (%s, prec=%d): %s %s returns structured range refusal" % (label, prec, order, meas),
                          r_solo["status"] == "refused: numeric result out of range"
                          and r_pair["status"] == "refused: numeric result out of range")

    # F2g: tree and flow graph accumulation on mixed exact-Decimal + float money values (both orders, shared edges, prec 6 & 28)
    want_total = Decimal("90071992547412.93")
    conn, _ = fresh()
    sl.admit_rows(conn, "f2g-data", [
        ("hwclm:G1#1", "hw_claim_id", "G1"), ("hwclm:G1#1", "claim_form", "PROF"), ("hwclm:G1#1", "service_from", "2046-01-01"), ("hwclm:G1#1", "paid_delta", "90071992547409.93"),
        ("hwclm:G2#1", "hw_claim_id", "G2"), ("hwclm:G2#1", "claim_form", "PROF"), ("hwclm:G2#1", "service_from", "2046-01-02"), ("hwclm:G2#1", "paid_delta", "1"),
        ("hwclm:G3#1", "hw_claim_id", "G3"), ("hwclm:G3#1", "claim_form", "PROF"), ("hwclm:G3#1", "service_from", "2046-01-03"), ("hwclm:G3#1", "paid_delta", "2"),
        ("hwclm:G4#1", "hw_claim_id", "G4"), ("hwclm:G4#1", "claim_form", "PROF"), ("hwclm:G4#1", "service_from", "2047-01-01"), ("hwclm:G4#1", "paid_delta", "1"),
        ("hwclm:G5#1", "hw_claim_id", "G5"), ("hwclm:G5#1", "claim_form", "PROF"), ("hwclm:G5#1", "service_from", "2047-01-02"), ("hwclm:G5#1", "paid_delta", "2"),
        ("hwclm:G6#1", "hw_claim_id", "G6"), ("hwclm:G6#1", "claim_form", "PROF"), ("hwclm:G6#1", "service_from", "2047-01-03"), ("hwclm:G6#1", "paid_delta", "90071992547409.93"),
    ], "2099-01-02T00:00:00Z", origin="observed")
    for prec in (28, 6):
        with localcontext() as ctx:
            ctx.prec = prec
            for yr in ("2046", "2047"):
                r_tbl = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month", "service_day"],
                                       "filters": {"service_year": yr}, "force_surface": "surface:tall", "shape": "table"}, record=False)
                vals_tbl = sorted((r["paid_amount"] for r in r_tbl["rows"]), key=Decimal)
                check("C78 F2g (yr=%s, prec=%d): table preserves exact Decimal and floats" % (yr, prec),
                      r_tbl["status"] == "answered" and vals_tbl == [1.0, 2.0, Decimal("90071992547409.93")]
                      and isinstance(vals_tbl[2], Decimal))
                for shape in ("flow", "tree"):
                    r_g2 = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month", "service_day"],
                                          "filters": {"service_year": yr}, "force_surface": "surface:tall", "shape": shape}, record=False)
                    n_mo2 = next(n for n in r_g2["graph"]["nodes"] if n["id"] == "service_month=%s-01" % yr)
                    check("C78 F2g (yr=%s, 2-lvl %s, prec=%d): month node equals exact %s" % (yr, shape, prec, want_total),
                          r_g2["status"] == "answered" and n_mo2["weight"] == want_total and isinstance(n_mo2["weight"], Decimal))
                    r_g3 = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_quarter", "service_month", "service_day"],
                                          "filters": {"service_year": yr}, "force_surface": "surface:tall", "shape": shape}, record=False)
                    n_mo3 = next(n for n in r_g3["graph"]["nodes"] if n["id"] == "service_month=%s-01" % yr)
                    e_qm = next(e for e in r_g3["graph"]["edges"]
                                if e["source"] == "service_quarter=%s-Q1" % yr and e["target"] == "service_month=%s-01" % yr)
                    check("C78 F2g (yr=%s, 3-lvl %s, prec=%d): node and shared edge weights equal exact %s" % (yr, shape, prec, want_total),
                          r_g3["status"] == "answered" and n_mo3["weight"] == want_total and isinstance(n_mo3["weight"], Decimal)
                          and e_qm["weight"] == want_total and isinstance(e_qm["weight"], Decimal))
    # Direct _graph checks: mixed Decimal+float without explicit flag, and non-money float rounding semantics when money=False
    g_direct = sl._graph([{"q": "Q1", "m": "01", "d": "01", "v": Decimal("90071992547409.93")},
                          {"q": "Q1", "m": "01", "d": "02", "v": 1.0},
                          {"q": "Q1", "m": "01", "d": "03", "v": 2.0}], ["q", "m", "d"], "v", "tree")
    check("C78 F2g: direct _graph handles mixed Decimal+float on nodes and shared edges",
          next(n for n in g_direct["nodes"] if n["id"] == "m=01")["weight"] == want_total
          and next(e for e in g_direct["edges"] if e["source"] == "q=Q1" and e["target"] == "m=01")["weight"] == want_total)
    g_nonmoney = sl._graph([{"a": "x", "b": "p", "m": 1.005}, {"a": "x", "b": "q", "m": 0.0}], ["a", "b"], "m", "flow", money=False)
    check("C78 F2g: non-money _graph retains float rounding semantics",
          next(n for n in g_nonmoney["nodes"] if n["id"] == "a=x")["weight"] == 1.0)
    # All-float cancellation planner regression: (8e13, 0.01, -8e13) across all 6 orders in tree and flow
    from itertools import permutations
    cancel_orders = list(permutations(("80000000000000", "0.01", "-80000000000000")))
    cancel_rows = []
    for idx, vals in enumerate(cancel_orders):
        yr = str(2048 + idx)
        for j, v in enumerate(vals):
            cid = "CANC_%s_%d" % (yr, j)
            ent = "hwclm:%s#1" % cid
            cancel_rows.extend([
                (ent, "hw_claim_id", cid), (ent, "claim_form", "PROF"),
                (ent, "service_from", "%s-01-0%d" % (yr, j + 1)), (ent, "paid_delta", v),
            ])
    sl.admit_rows(conn, "f2g-cancel", cancel_rows, "2099-01-03T00:00:00Z", origin="observed")
    for idx in range(len(cancel_orders)):
        yr = str(2048 + idx)
        for shape in ("tree", "flow"):
            r_c = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_quarter", "service_month", "service_day"],
                                 "filters": {"service_year": yr}, "force_surface": "surface:tall", "shape": shape}, record=False)
            n_q = next(n for n in r_c["graph"]["nodes"] if n["id"] == "service_quarter=%s-Q1" % yr)
            n_m = next(n for n in r_c["graph"]["nodes"] if n["id"] == "service_month=%s-01" % yr)
            e_qm = next(e for e in r_c["graph"]["edges"]
                        if e["source"] == "service_quarter=%s-Q1" % yr and e["target"] == "service_month=%s-01" % yr)
            check("C78 F2g (cancel order %d, %s): all-float money graph keeps exact 0.01 on nodes and edge" % (idx, shape),
                  r_c["status"] == "answered" and n_q["weight"] == 0.01 and n_m["weight"] == 0.01 and e_qm["weight"] == 0.01)

    # F2h: caller Decimal context isolation across every Decimal division / quantize path
    import decimal
    hostile_contexts = [
        ("hostile-prec2-down-traps", decimal.Context(
            prec=2, rounding=decimal.ROUND_DOWN, Emax=4, Emin=-4, clamp=1,
            traps=[decimal.InvalidOperation, decimal.DivisionByZero, decimal.Overflow,
                   decimal.Inexact, decimal.Rounded, decimal.Subnormal, decimal.Underflow, decimal.Clamped])),
        ("prec6-ceiling", decimal.Context(prec=6, rounding=decimal.ROUND_CEILING)),
        ("prec6-floor", decimal.Context(prec=6, rounding=decimal.ROUND_FLOOR)),
    ]
    # Direct _cents_to_money and _ratio_to_cents checks
    base_big_money = sl._cents_to_money(10000000000000000)
    check("C78 F2h: _cents_to_money quantizes large exact sums to 2 decimal places (no scientific notation)",
          base_big_money == Decimal("100000000000000.00") and str(base_big_money) == "100000000000000.00")
    check("C78 F2h: _ratio_to_cents handles large Decimal numerator and ROUND_HALF_EVEN half-cent ties",
          sl._ratio_to_cents(Decimal("90071992547412.93"), 3) == 30023997515804.31
          and sl._ratio_to_cents(Decimal("90071992547412.93"), 1) == Decimal("90071992547412.93")
          and sl._ratio_to_cents(1, 200) == 0.0 and sl._ratio_to_cents(3, 200) == 0.02 and sl._ratio_to_cents(5, 200) == 0.02)
    # Build fixtures for semi-additive avg, nested, stitched ratio, and paired percentile+avg/sum/max under hostile contexts
    conn_h, _ = fresh()
    sl.admit_rows(conn_h, "f2h-defs", [
        ("term:p50_paid", "meaning", "median paid"), ("term:p50_paid", "type", "decimal"), ("term:p50_paid", "unit", "USD"),
        ("term:p50_paid", "grain", "claim version"), ("term:p50_paid", "period_anchor", "service_from"), ("term:p50_paid", "owner", "c78"),
        ("field:p50_paid", "label", "Median paid"), ("field:p50_paid", "role", "measure"), ("field:p50_paid", "entity_kind", "hwclm"),
        ("field:p50_paid", "source_attr", "paid_delta"), ("field:p50_paid", "transform", "none"), ("field:p50_paid", "aggregation", "percentile"),
        ("field:p50_paid", "percentile_of", "50"), ("field:p50_paid", "additivity", "non_additive"), ("field:p50_paid", "sensitivity", "internal"),
        ("term:avg_paid", "meaning", "avg paid"), ("term:avg_paid", "type", "decimal"), ("term:avg_paid", "unit", "USD"),
        ("term:avg_paid", "grain", "claim version"), ("term:avg_paid", "period_anchor", "service_from"), ("term:avg_paid", "owner", "c78"),
        ("field:avg_paid", "label", "Avg paid"), ("field:avg_paid", "role", "measure"), ("field:avg_paid", "entity_kind", "hwclm"),
        ("field:avg_paid", "source_attr", "paid_delta"), ("field:avg_paid", "transform", "none"), ("field:avg_paid", "aggregation", "avg"),
        ("field:avg_paid", "additivity", "non_additive"), ("field:avg_paid", "sensitivity", "internal"),
        ("term:max_paid", "meaning", "max paid"), ("term:max_paid", "type", "decimal"), ("term:max_paid", "unit", "USD"),
        ("term:max_paid", "grain", "claim version"), ("term:max_paid", "period_anchor", "service_from"), ("term:max_paid", "owner", "c78"),
        ("field:max_paid", "label", "Max paid"), ("field:max_paid", "role", "measure"), ("field:max_paid", "entity_kind", "hwclm"),
        ("field:max_paid", "source_attr", "paid_delta"), ("field:max_paid", "transform", "none"), ("field:max_paid", "aggregation", "max"),
        ("field:max_paid", "additivity", "non_additive"), ("field:max_paid", "sensitivity", "internal"),
        ("term:snap_date", "meaning", "day"), ("term:snap_date", "type", "date"), ("term:snap_date", "owner", "c78"),
        ("term:snap_balance", "meaning", "bal"), ("term:snap_balance", "type", "decimal"), ("term:snap_balance", "unit", "USD"), ("term:snap_balance", "owner", "c78"),
        ("term:snap_month", "meaning", "mo"), ("term:snap_month", "type", "text"), ("term:snap_month", "owner", "c78"),
        ("term:bal_avg", "meaning", "avg bal"), ("term:bal_avg", "type", "decimal"), ("term:bal_avg", "unit", "USD"),
        ("term:bal_avg", "grain", "plan-day"), ("term:bal_avg", "period_anchor", "snap_date"), ("term:bal_avg", "owner", "c78"),
        ("field:snap_month", "label", "SM"), ("field:snap_month", "role", "dimension"), ("field:snap_month", "entity_kind", "bal"),
        ("field:snap_month", "source_attr", "snap_date"), ("field:snap_month", "transform", "month"), ("field:snap_month", "sensitivity", "internal"),
        ("field:bal_avg", "label", "BA"), ("field:bal_avg", "role", "measure"), ("field:bal_avg", "entity_kind", "bal"),
        ("field:bal_avg", "source_attr", "snap_balance"), ("field:bal_avg", "transform", "none"), ("field:bal_avg", "aggregation", "sum"),
        ("field:bal_avg", "additivity", "semi_additive"), ("field:bal_avg", "period_rule", "avg"), ("field:bal_avg", "sensitivity", "internal"),
    ], at)
    sl.admit_rows(conn_h, "f2h-data", [
        ("hwclm:H1#1", "hw_claim_id", "H1"), ("hwclm:H1#1", "claim_form", "PROF"), ("hwclm:H1#1", "service_from", "2070-01-01"), ("hwclm:H1#1", "paid_delta", "10"),
        ("hwclm:H2#1", "hw_claim_id", "H2"), ("hwclm:H2#1", "claim_form", "PROF"), ("hwclm:H2#1", "service_from", "2070-01-02"), ("hwclm:H2#1", "paid_delta", "10"),
        ("hwclm:H3#1", "hw_claim_id", "H3"), ("hwclm:H3#1", "claim_form", "PROF"), ("hwclm:H3#1", "service_from", "2070-01-03"), ("hwclm:H3#1", "paid_delta", "100.01"),
        ("bal:H1", "snap_date", "2070-01-01"), ("bal:H1", "snap_balance", "10"),
        ("bal:H2", "snap_date", "2070-01-02"), ("bal:H2", "snap_balance", "10"),
        ("bal:H3", "snap_date", "2070-01-03"), ("bal:H3", "snap_balance", "100.01"),
    ], "2099-01-02T00:00:00Z", origin="observed")
    h_queries = [
        ("paired-m5-m4", {"measures": ["p50_paid", "paid_amount", "avg_paid", "max_paid"], "dimensions": ["claim_form"],
                          "filters": {"service_year": "2070"}, "force_surface": "surface:tall"}),
        ("standalone-avg", {"measures": ["avg_paid"], "dimensions": ["claim_form"],
                            "filters": {"service_year": "2070"}, "force_surface": "surface:tall"}),
        ("semi-avg", {"measures": ["bal_avg"], "dimensions": ["snap_month"]}),
        ("nested-avg", {"measures": ["paid_amount"], "dimensions": ["claim_form"], "filters": {"service_year": "2024"},
                        "nested": {"grain": ["bill_kind"], "aggregation": "avg"}}),
        ("stitched-pmpm", {"measures": ["pmpm"], "dimensions": ["month", "plan_code"]}),
        ("tree-money", {"measures": ["paid_amount"], "dimensions": ["service_quarter", "service_month", "service_day"],
                        "filters": {"service_year": "2070"}, "force_surface": "surface:tall", "shape": "tree"}),
    ]
    baseline_h = {name: sl.plan(conn_h, q, record=False) for name, q in h_queries}
    for ctx_name, hctx in hostile_contexts:
        with localcontext(hctx) as active:
            orig_prec, orig_round, orig_emax = active.prec, active.rounding, active.Emax
            check("C78 F2h (%s): _cents_to_money and _ratio_to_cents ignore caller context" % ctx_name,
                  sl._cents_to_money(10000000000000000) == base_big_money
                  and sl._ratio_to_cents(Decimal("90071992547412.93"), 3) == 30023997515804.31
                  and sl._ratio_to_cents(1, 200) == 0.0 and sl._ratio_to_cents(3, 200) == 0.02)
            for q_name, q in h_queries:
                got = sl.plan(conn_h, q, record=False)
                ref = baseline_h[q_name]
                check("C78 F2h (%s, %s): matches default Decimal context exactly" % (ctx_name, q_name),
                      got["status"] == ref["status"] == "answered"
                      and got["rows"] == ref["rows"]
                      and got.get("graph") == ref.get("graph"))
            cur_ctx = decimal.getcontext()
            check("C78 F2h (%s): caller Decimal context restored unchanged" % ctx_name,
                  cur_ctx.prec == orig_prec and cur_ctx.rounding == orig_round and cur_ctx.Emax == orig_emax)


if __name__ == "__main__":
    tests = [v for kk, v in sorted(globals().items()) if kk.startswith("t") and kk[1:2].isdigit() and callable(v)]
    for t in tests:
        t()
    print("%d tests, %d checks, %d failed" % (len(tests), CHECKS["n"], len(CHECKS["failed"])))
    sys.exit(1 if CHECKS["failed"] or CHECKS["n"] == 0 else 0)
