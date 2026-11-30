# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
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
    check("rebuilt star passes its own witness", sl.plan(conn, q)["served_by"]["surface"] == "surface:star")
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


if __name__ == "__main__":
    tests = [v for kk, v in sorted(globals().items()) if kk.startswith("t") and kk[1:2].isdigit() and callable(v)]
    for t in tests:
        t()
    print("%d tests, %d checks, %d failed" % (len(tests), CHECKS["n"], len(CHECKS["failed"])))
    sys.exit(1 if CHECKS["failed"] or CHECKS["n"] == 0 else 0)
