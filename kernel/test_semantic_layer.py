# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for semantic_layer v0.1 (draft), on the stage-A Heronwood demo store. Each test has a known-bad case
it must catch (the pilot rule). Run: python test_semantic_layer.py   (exits non-zero on any failure or if none ran)."""
import json
import sqlite3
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


def t3_c78_hold_span():
    conn, _ = fresh()
    days = ("2046-05-31", "2046-06-01", "2046-06-30", "2046-07-01")
    rows = []
    for i, day in enumerate(days):
        entity = "hwclm:DAY%d#1" % i
        rows.extend([(entity, "hw_claim_id", "DAY%d" % i), (entity, "service_from", day),
                     (entity, "paid_delta", "64.00"), (entity, "claim_form", "PROF"),
                     (entity, "bill_kind", "TELE", days[1], days[2])])
    sl.admit_rows(conn, "day-holds", rows, "2099-02-01T00:00:00Z", origin="observed")
    for day, count in zip((*days, None), (0, 4, 4, 0, 4)):
        pos = sl.keyset(conn, "held(bill_kind)", "hwclm", valid_on=day)
        neg = sl.keyset(conn, "not held(bill_kind)", "hwclm", valid_on=day)
        check("held keys and complement on %s" % day, pos["count"] == neg["of"] - neg["count"] == count)
    check("valid days cannot reveal future holds", sl.keyset(conn, "held(bill_kind)", "hwclm",
          valid_on=days[1], known_at=demo.SURFACES_AT)["count"] == 0)
    for month, label, amount in (("05", "(not recorded)", 64), ("06", "(held)", 128), ("07", "(not recorded)", 64)):
        req = dict(measures=["paid_amount"], dimensions=["bill_kind"], filters={"service_month": "2046-" + month})
        r = sl.plan(conn, req, record=False)
        check("hold label on service month " + month, r["rows"] == [{"bill_kind": label, "paid_amount": amount}])

    sl.admit_rows(conn, "month-hold", [
        ("member:H", "plan_code", "SPAN", "2024-05-01", "2024-07-31"),
        ("member:H", "sex", "X", "2024-06-30", "2024-06-30")], "2099-03-01T00:00:00Z", origin="observed")
    sl.build_timeseries(conn, "member", "2099-03-02T00:00:00Z")
    for surface in ("surface:tall", "surface:timeseries_member"):
        req = dict(measures=["member_months"], dimensions=["coverage_month", "sex"],
                   filters={"plan_code": "SPAN"}, force_surface=surface)
        r = sl.plan(conn, req, record=False, _witness=True)
        check("one held day affects only its month on " + surface, r.get("rows") == [
            {"coverage_month": "2024-" + month, "sex": label, "member_months": 1}
            for month, label in (("05", "(not recorded)"), ("06", "(held)"), ("07", "(not recorded)"))])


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


def t3_c78_surface_cutoff():
    conn, _ = fresh()
    for form, req in (("rollup", Q), ("materialized", Q), ("star", demo.WITNESS_REQUESTS[3]),
                      ("obt", demo.WITNESS_REQUESTS[7]), ("timeseries", demo.WITNESS_REQUESTS[13])):
        for cutoff, expected in ((demo.MODEL_AT, False), (demo.SURFACES_AT, True)):
            r = sl.plan(conn, dict(req, known_at=cutoff), record=False)
            eligible = r["served_by"]["form"] == form or any(
                a["form"] == form and a["eligible"] for a in r["alternatives"])
            check("%s respects build time at %s" % (form, cutoff), eligible == expected)
            ref = sl.plan(conn, dict(req, known_at=cutoff, force_surface="surface:tall"), record=False)
            check("%s cutoff agrees with S0" % form, r["rows"] == ref["rows"])

    demo.later_batch(conn)
    past = dict(Q, known_at=demo.SURFACES_AT)
    check("later facts preserve historical rollup reuse",
          sl.plan(conn, past, record=False)["served_by"]["form"] == "rollup")
    before = sl.definition_revision(conn)
    sl.admit_rows(conn, "remap", [("dimval:specialty/primary-care", "parent_value", "Facilities")],
                  "2099-01-01T00:00:00Z")
    check("parent remap advances definition revision", sl.definition_revision(conn) > before)
    r = sl.plan(conn, past, record=False)
    check("a current parent edit invalidates historical materializations",
          not any(a["eligible"] and a["form"] in ("rollup", "materialized", "star", "obt")
                  for a in r["alternatives"]) and r["served_by"]["form"] in ("tall", "tall_partitioned"))


def t78_builds():
    import sqlite3
    base, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    later = "2099-01-02T00:00:00Z"
    roll = "surface:paid_by_service_month_form"
    for entity, attr, value, surface, req in (
            ("kind:member", "series_window", "2024-01|2024-06", "surface:timeseries_member", demo.WITNESS_REQUESTS[13]),
            ("edge:join-hwclm-provider", "join_from", "member_key", "surface:obt", demo.WITNESS_REQUESTS[7]),
            ("edge:join-hwclm-provider", "join_from", "member_key", "surface:star", demo.WITNESS_REQUESTS[3]),
            ("field:paid_amount", "source_attr", "hw_claim_id", roll, Q),
            ("dimval:specialty/primary-care", "parent_value", "Facilities", roll, Q)):
        c = k.connect(real_clock=False)   # the demo store's simulated 2099 clock comes too
        base.backup(c)
        q = dict(req, known_at=demo.SURFACES_AT, force_surface=surface)
        check("baseline " + surface, sl.plan(c, q)["status"] == "answered")
        sl.admit_rows(c, "change", [(entity, attr, value)], at)
        check("model invalidates " + surface, sl.plan(c, q)["status"] == "refused: no eligible surface")
    rev = sl.data_revision(c)
    rebuild = k.connect(real_clock=False)
    c.commit()
    c.backup(rebuild)
    sl.admit_rows(c, "rewrite", [(roll, "built_at", str(rev))], later, source="contract-sync")
    check("metadata cannot refresh a build", sl.plan(c, Q)["served_by"]["form"] != "rollup")
    c = rebuild  # no metadata rewrite on the genuine same-revision rebuild path
    sl.admit_rows(c, "proposal", [("dimval:pending", "parent_value", "Facilities")], later, origin="inferred")
    sl.build_surfaces(c, "hwclm", ["member", "provider", "practice"],
                      (roll.split(":")[1], "paid_amount", Q["dimensions"]), later)
    sl.witness(c, roll, demo.WITNESS_REQUESTS[:3], later)
    check("real rebuild restores eligibility", sl.plan(c, Q)["served_by"]["form"] == "rollup")
    k.approve(c, "dimval:pending", "test", "approve-parent", "2099-01-03T00:00:00Z")
    check("later approval invalidates", sl.plan(c, dict(Q, known_at=later))["served_by"]["form"] != "rollup")

    e = "hwclm:EXPIRED#1"
    sl.admit_rows(base, "expired", [(e, "service_from", "2040-05-01"), (e, "paid_delta", "200"),
                  (e, "provider_key", "provider:9000104037", None, "2040-04-30")], at, origin="observed")
    sl.build_obt(base, "hwclm", demo.OBT_COLUMNS, "service_from", later)
    r = sl.plan(base, dict(measures=["paid_amount"], dimensions=["specialty"], force_surface="surface:obt"),
                record=False, _witness=True)
    check("expired first hop cannot earn a witness", r["status"] == "refused: no eligible surface")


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


def t78_safety():
    conn, _ = fresh()
    for value in ("New Town", 'A "quoted" place', "A|B", ")", "and"):
        for form in (value, [value], {"cmp": "=", "value": value}):
            r = sl.key_filter(conn, "member", [{"attribute": "zip3", "value": form}])
            check("literal round trip " + repr(form), r["status"] == "ok" and r["count"] == 0
                  and sl.keyset(conn, r["plan_keyset"]["expr"], "member")["count"] == 0)
    for form in ("Family medicine", ["Family medicine", "No such specialty"], {"cmp": "=", "value": "Family medicine"}):
        result = sl.key_filter(conn, "provider", [{"attribute": "specialty", "value": form}])
        check("spaced specialty selects eight providers", result.get("count") == 8)
    check("Boolean words remain data", sl.key_filter(conn, "member", [
          {"attribute": "sex", "value": "F or sex = M"}]).get("count") == 0)
    before = sl.plan(conn, Q)["rows"]
    for entity, attr in (("dimval:specialty_subgroup/primary-care", "parent_value"),
                         ("field:paid_amount", "label"), ("surface:tall", "sql_object")):
        view = {"dimval": "sem_dimvals", "field": "sem_field_rows", "surface": "sem_surfaces"}[entity.split(":")[0]]
        def snapshot():
            return conn.execute("SELECT * FROM " + view + " WHERE entity=?", (entity,)).fetchall()
        old = snapshot()
        sl.admit_rows(conn, "pending-" + attr, [(entity, attr, "Pending")], "2099-01-01T00:00:00Z",
                      origin="inferred", policy={"name": "pending", "auto_approve": ()})
        check("pending row present " + entity, conn.execute(
            "SELECT 1 FROM current WHERE entity=? AND attr=? AND approval='proposed'", (entity, sl.P + attr)).fetchone())
        check("approved pivot survives proposal " + entity, old and snapshot() == old)
    check("proposal leaves governed rows intact", sl.plan(conn, Q).get("rows") == before)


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


def t12_c78_keyset():
    conn, _ = fresh()
    key = "hwclm:SPAN#1"
    sl.admit_rows(conn, "SPAN", [(key, "paid_delta", "42.00", "2039-12-01", "2040-01-31"),
                                 (key, "bill_kind", "TELE", "2040-01-01", "2040-02-29")],
                  "2099-01-01T00:00:00Z", origin="observed")
    for day, expected in [("2040-01-31", [key]), ("2040-02-01", [])]:
        a, b, c = [sl.key_filter(conn, "hwclm", prefix + "held(bill_kind)", valid_on=day, record=False)
                   for prefix in ("", "not ", "not not ")]
        check("held atom stays in the approved universe on " + day,
              a["keys"] == c["keys"] == expected and a["atoms"][0]["count"] == len(expected)
              and a["count"] + b["count"] == a["of"])
    sl.admit_rows(conn, "new-only", [("member:PROPOSED", "zip3", "022")], "2099-01-02T00:00:00Z", origin="inferred", policy={"name": "prop-only", "auto_approve": ()})
    check("fixture has a proposed-only member", conn.execute(
        "SELECT approval FROM store WHERE entity='member:PROPOSED'").fetchall() == [("proposed",)])
    for prefix in ("", "not not "):
        r = sl.keyset(conn, prefix + "approval(zip3) = proposed", "member")
        check("proposed-only key excluded from " + prefix + "exploration", r["exploration"] and r["count"] == 0)
    for expr in ("paid_delta < abc", "paid_delta = 42x", "paid_delta in (42|bad)", "paid_delta = NaN",
                 "via(~member_key/paid_delta) > bad"):
        kind, hidden = ("member", "member_key") if expr.startswith("via") else ("hwclm", "paid_delta")
        r = sl.keyset(conn, expr, kind)
        check("refuse invalid numeric comparison " + expr, "numeric" in r["status"])
        denied = sl.keyset(conn, expr, kind, audience="public")
        check("audience precedes numeric validation " + expr,
              denied["status"] == "'%s' is internal; audience is public" % hidden)
    check("numeric IN and equality agree", sl.keyset(conn, "paid_delta in (42)", "hwclm")["count"] ==
          sl.keyset(conn, "paid_delta = 42", "hwclm")["count"] > 0)


def t12_c78_explicit_ids():
    conn, _ = fresh()
    q = {"measures": ["pmpm"]}
    original = sl.plan(conn, q)["rows"]
    sl.admit_rows(conn, "hidden", [("field:member_id", "label", "pmpm")], "2099-01-01T00:00:00Z")
    check("hidden label cannot divert a ratio", sl.plan(conn, q).get("rows") == original)
    sl.admit_rows(conn, "draft", [("field:draft", "label", "pmpm"), ("field:draft", "role", "measure"),
                  ("field:draft", "sensitivity", "internal")], "2099-01-02T00:00:00Z", origin="inferred")
    check("draft label cannot divert a ratio", "draft" in sl._resolve(conn, "pmpm")
          and sl.plan(conn, q).get("rows") == original)
    check("direct stitch accepts an explicit ratio", sl.stitch(conn, {"measures": ["field:pmpm"]}).get("rows") == original)
    ratio = dict(q, dimensions=["field:sex"], filters={"field:sex": "F"})
    base = dict(measures=["field:paid_amount"], dimensions=["field:claim_form"])
    offset = dict(base, filters={"field:service_month": "2024-03"},
                  offset={"field": "field:service_month", "lag_months": 12})
    window = dict(base, dimensions=["field:claim_form", "field:service_month"],
                  window={"order": "field:service_month", "partition": ["field:claim_form"], "frame": "running"})
    cases = [ratio, offset, window]
    expected = [sl.plan(conn, r)["rows"] for r in cases]
    sl.admit_rows(conn, "shared", [("field:zip3", "label", "sex"), ("field:specialty", "label", "paid_amount"),
                  ("field:specialty_group", "label", "service_month")], "2099-01-03T00:00:00Z")
    for r, rows in zip(cases, expected):
        answer = sl.plan(conn, r)
        check("explicit IDs survive shared labels " + str(r), answer.get("rows") == rows
              and all(answer["request"][k] == v for k, v in r.items()))


def t78_receipt_followup():
    conn, _ = fresh()
    q = dict(measures=["pmpm"], dimensions=["month"])
    check("unfiltered stitch has no keyset", sl.plan(conn, q)["served_by"]["keyset"] is None)
    r = sl.plan(conn, dict(q, keyset={"kind": "member", "expr": "sex = F", "valid_on": "2025-01-01"}))
    check("stitched receipt identifies both semi-joins", r["served_by"]["keyset"] ==
          {p: x["applied_as"] for p, x in r["keyset"].items()})
    check("both parts preserve effective date", all(x["valid_on"] == "2025-01-01" for x in r["keyset"].values()))
    day = "2025-01-01"
    keys = sl.key_filter(conn, "member", "sex = F", valid_on=day)
    simple = sl.plan(conn, dict(measures=["paid_amount"], keyset=keys["plan_keyset"]))
    for answer in (keys, simple, r):
        check("stored receipt spells out the effective day", day in str(k.receipts(conn, answer["receipt"])))
    sl.admit_rows(conn, "role-label", [("field:sex", "label", "month")], "2099-01-01T00:00:00Z")
    for use in (q, dict(measures=["pmpm"], filters={"month": "2025-01"})):
        held = sl.plan(conn, use)
        check("visible label cannot disappear behind a role", held["status"] == "held: ambiguous name"
              and "sex" in held.get("choices", []))
    check("explicit field bypasses role", sl.plan(conn, dict(q, dimensions=["field:sex"]))["status"] == "answered")


def t12_c78_receipts():
    conn, _ = fresh()
    def digest(r):
        return r["versions"].get("receipt_hash")

    q = dict(measures=["paid_amount"], dimensions=["specialty_group"], force_surface="surface:tall",
             known_at="2098-01-01T00:00:00Z")
    initial_sequence = sl._seq["n"]
    first = sl.plan(conn, q)
    check("stable request hash independent of dictionary order and run id",
          digest(first) and digest(first) == digest(sl.plan(conn, dict(reversed(list(q.items()))))))
    # Simulate a new process reusing the same store with its sequence reset.
    sequence = sl._seq["n"]
    try:
        sl._seq["n"] = initial_sequence
        again = sl.plan(conn, q)
        check("a reset process cannot reuse a saved query ID", again["receipt"] != first["receipt"])
    finally:
        sl._seq["n"] = sequence
    explicit, plain = [sl.plan(conn, {"measures": [name]}) for name in ("field:pmpm", "pmpm")]
    check("explicit ratio ID is preserved in the request hash",
          explicit["status"] == plain["status"] == "answered" and explicit["rows"] == plain["rows"]
          and digest(explicit) != digest(plain))
    check("a request change changes the receipt", digest(first) != digest(sl.plan(conn, dict(q, limit=1))))
    sl.admit_rows(conn, "move-parent", [("dimval:specialty_subgroup/primary-care", "parent_value", "Facilities")],
                  "2099-01-01T00:00:00Z")
    moved = sl.plan(conn, q)
    check("replay at a fixed cutoff records a changed mapping",
          first["rows"] != moved["rows"] and digest(first) != digest(moved)
          and first["versions"]["data_revision"] == moved["versions"]["data_revision"])
    sl.admit_rows(conn, "collision", [("field:specialty_group", "label", "specialty")], "2099-01-02T00:00:00Z")
    ambiguous = sl.plan(conn, dict(q, dimensions=["specialty"]))
    check("a shared label cannot silently select the leaf", ambiguous["status"] == "held: ambiguous name"
          and set(ambiguous["choices"]) == {"specialty", "specialty_group"})
    check("explicit field IDs still select both grains",
          [len(sl.plan(conn, dict(q, dimensions=["field:" + name])).get("rows", []))
           for name in ("specialty", "specialty_group")] == [8, 3])

    keys = sl.key_filter(conn, "member", "sex = F")["keys"]
    defs = dict(mart_subject="Monthly", mart_fields="pmpm|paid_amount|member_months|service_month|coverage_month|sex",
                mart_surfaces="surface:tall", mart_scope_kind="member", mart_scope="flag:cohort")
    sl.admit_rows(conn, "monthly", [("mart:monthly", a, v) for a, v in defs.items()] +
                  [("flag:cohort", "flag_kind", "member"), ("flag:cohort", "flag_sensitivity", "internal"),
                   ("flag:cohort", "flag_keys", "|".join(keys[:5]))], "2099-01-03T00:00:00Z")
    rate = dict(measures=["pmpm"], mart="monthly", force_surface="surface:tall")
    a = sl.plan(conn, rate)
    sl.admit_rows(conn, "swap", [("flag:cohort", "flag_keys", "|".join(keys[5:10]))], "2099-01-04T00:00:00Z")
    b = sl.plan(conn, rate)
    check("implicit mart cohorts bind both stitched parts by content",
          a["status"] == b["status"] == "answered" and digest(a) != digest(b)
          and all(a["keyset"][m]["count"] == b["keyset"][m]["count"] == 5
                  and a["keyset"][m]["keys_hash"] != b["keyset"][m]["keys_hash"]
                  for m in ("paid_amount", "member_months")))
    # Changing the predicate while keeping the cohort is a different scope.
    sl.admit_rows(conn, "scope-change", [("mart:monthly", "mart_scope", "flag:cohort and sex = F")],
                  "2099-01-05T00:00:00Z")
    same = sl.plan(conn, rate)
    check("scope change with identical members changes the stored hash",
          same["status"] == "answered" and same["rows"] == b["rows"] and digest(same) != digest(b)
          and digest(same) in str(k.receipts(conn, same["receipt"])))
    check("stored Q9 contains digest without raw keys", digest(b) and digest(b) in str(k.receipts(conn, b["receipt"]))
          and keys[5] not in str(k.receipts(conn, b["receipt"])))
    dates = [sl.key_filter(conn, "member", "sex = F", valid_on=d) for d in ("2025-01-01", "2025-01-02")]
    check("same membership on different valid days gives different K4 hashes",
          dates[0]["keys"] == dates[1]["keys"] and digest(dates[0]) != digest(dates[1]))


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


def t18_stitched_filter_aliases():
    conn, _ = fresh()

    def ask(pairs):
        return sl.plan(conn, dict(measures=["pmpm"], dimensions=["month"], filters=dict(pairs)), record=False)

    for key, alias, value, other in [
            ("month", "Month", "2024-01", "2025-01"),
            ("month", "Month", "2025-01", "2025-01"),
            ("month", "Month", {"op": "bad", "value": "2024-01"}, "2025-01"),
            ("plan_code", sl.field(conn, "plan_code")["label"], "A", "B")]:
        pair = [(key, value), (alias, other)]
        answers = [ask(pair), ask(pair[::-1])]
        check("stitched aliases held in either order %r" % pair,
              all(r["status"] == "held: duplicate filter" and "rows" not in r
                  and r["steps"][1]["joint"] == "S1 conform" for r in answers))
        detail = answers[0]["steps"][1]["detail"]
        check("same explanation names both filters %r" % pair,
              detail == answers[1]["steps"][1]["detail"] and key in detail and alias in detail)
    single = ask([("month", "2025-01")])
    check("single month still groups and filters both parts",
          single["rows"] == ask([("Month", "2025-01")])["rows"]
          and len(single["rows"]) == 1 and single["rows"][0]["pmpm"] == 790.9)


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
    check("a code with no parent row shows as (ungrouped), not as missing",
          sl._dimension_label(up("Dermatology")) == "(ungrouped)" and up("Dermatology") == sl._dimension_key("(ungrouped)")
          and up("Cardiology") == "Clinicians")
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
    check("missing date has no position above a month", ask("service_month", ">", months[1])["rows"] ==
          [x for x in ref if x["service_month"] > months[1]])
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
        check(op + " over signed versions", len(actual) == len(expected) and all(abs(actual[f] - (round(v, 2) if op == "avg" else v)) < 1e-7 for f, v in expected))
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
        return float(round(s[lo] + (pos - lo) * (s[hi] - s[lo]), 2))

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
    facts = [("hwclm:F%d#1" % i, attr, value) for i in range(100)
             for attr, value in [("hw_claim_id", "F%d" % i), ("service_from", "2044-01-01"),
                                 ("claim_form", "PROF"), ("paid_delta", "0.125")]]
    sl.admit_rows(conn, "fractional", facts, "2099-03-02T00:00:00Z", origin="observed")
    for extra in ([], ["p50_paid"]):
        q = {"measures": ["paid_amount"] + extra, "dimensions": [], "filters": {"service_year": "2044"}}
        check("sum before rounding with %s" % extra, sl.plan(conn, q, record=False)["rows"][0]["paid_amount"] == 12.50)


def t37_exact_frames():
    from decimal import Decimal, localcontext
    with localcontext() as ctx:
        ctx.prec = 5
        check("exact cancellation", sl._decimal_sum(["1000000000000000000000.125", "-1000000000000000000000", "0.125"]) == Decimal("0.25"))
    check("ties to even after summing", sl._money(sl._decimal_sum(["-0.125", "-0.130"])) == -0.26)
    rows = [{"month": "2044-0%d" % n, "paid": Decimal("0.125")} for n in range(1, 4)]
    frame = sl._monthly_window(rows, {"order": "month", "partition": [], "frame": "last", "periods": 2}, ["paid"])
    check("window keeps fractions until the last step", [sl._money(r["paid"]) for r in frame] == [0.12, 0.25, 0.25])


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

    for measures in (["members_eom", "bal_last"], ["bal_last", "members_eom"]):
        empty = sl.plan(conn, {"measures": measures, "dimensions": [], "filters": {"snap_month": "2041-01"}}, record=False)
        check("empty snapshot %s" % measures, empty.get("rows") == [{"members_eom": 0, "bal_last": None}])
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
    # - Last-day snapshot missing every member key and balance counts zero recorded IDs and no amount; recorded 0.00 balance is preserved
    sl.admit_rows(conn, "semi-missing-and-zero", [
        ("bal:88", "snap_date", "2024-03-31"), ("bal:88", "snap_plan", "A"),
        ("bal:89", "snap_date", "2024-04-30"), ("bal:89", "snap_plan", "A"),
        ("bal:89", "snap_balance", "0.00"), ("bal:89", "snap_member", "M1"),
    ], "2099-01-02T12:00:00Z", origin="observed")
    r_miss = sl.plan(conn, {"measures": ["members_eom", "bal_last"], "dimensions": ["snap_month"]}, record=False)
    check("missing member key on chosen day counts zero recorded IDs and preserves recorded 0.00 balance",
          r_miss["rows"] == [
              {"snap_month": "2024-01", "members_eom": 3, "bal_last": 175.0},
              {"snap_month": "2024-02", "members_eom": 2, "bal_last": 180.0},
              {"snap_month": "2024-03", "members_eom": 0, "bal_last": None},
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


def t78_nested_offset():
    conn, _ = fresh()
    q = dict(Q, filters={"service_month": "2024-03"},
             nested={"grain": ["bill_kind"], "aggregation": "avg"},
             offset={"field": "service_month", "lag_months": 1})
    r = sl.plan(conn, q)
    check("nested period comparison is never silently dropped",
          r["status"].startswith("refused: nested with period offset")
          and r["steps"][0]["joint"] == "Q2 admit" and "rows" not in r)


def t78_rollup_states():
    conn, _ = fresh()
    facts = []
    for i, form in enumerate([None, "INVALID", "PROF"]):
        attrs = dict(hw_claim_id="STATE%d" % i, service_from="2040-02-01", paid_delta=str(10 * (i + 1)))
        if form is not None:
            attrs["claim_form"] = form
        facts.extend(("hwclm:STATE%d#1" % i, k, v) for k, v in attrs.items())
    sl.admit_rows(conn, "states", facts, "2099-01-01T00:00:00Z", origin="observed")
    sl.build_surfaces(conn, "hwclm", ["member", "provider", "practice"],
                      ("by_state", "paid_amount", Q["dimensions"]), "2099-01-02T00:00:00Z")
    q = dict(Q, filters={"service_month": "2040-02"})
    cases = [q] + [dict(q, filters=dict(q["filters"], claim_form=v)) for v in ("(held)", "(not recorded)")]
    check("rollup preserves dimension states and order", not sl.witness(
        conn, "surface:by_state", cases, "2099-01-03T00:00:00Z"))
    for case, amount in zip(cases[1:], [20, 10]):
        result = sl.plan(conn, dict(case, force_surface="surface:by_state"))
        check("rollup selects " + case["filters"]["claim_form"],
              [r["paid_amount"] for r in result.get("rows", [])] == [amount])


def t78_dimension_states():
    conn, _ = fresh()
    facts = []
    for i, plan in enumerate([None, "(not recorded)", "(held)", r"\(held)", "BLUE"]):
        member = "member:LABEL%d" % i
        facts.append((member, "sex", "F"))
        if plan is not None:
            facts.append((member, "plan_code", plan))
        attrs = dict(member_key=member, hw_claim_id="LABEL%d" % i, service_from="2040-02-01",
                     paid_delta=str(10 * (i + 1)), claim_form="PROF")
        facts.extend(("hwclm:LABEL%d#1" % i, k, v) for k, v in attrs.items())
    sl.admit_rows(conn, "labels", facts, "2099-01-01T00:00:00Z", origin="observed")
    q = dict(measures=["paid_amount"], dimensions=["plan_code"], force_surface="surface:tall",
             filters={"service_year": "2040"})
    expected = {"(not recorded)": 10, r"\(not recorded)": 20, r"\(held)": 30, r"\\(held)": 40, "BLUE": 50}
    rows = sl.plan(conn, q)["rows"]
    check("state and recorded labels group separately", {r["plan_code"]: r["paid_amount"] for r in rows} == expected)
    for label, amount in list(expected.items()) + [("(held)", None)]:
        got = sl.plan(conn, dict(q, filters=dict(q["filters"], plan_code=label)))["rows"]
        check("select back " + label, got == ([] if amount is None else [{"plan_code": label, "paid_amount": amount}]))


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
          abs(a["paid_amount"] - round(b["paid_amount"] / b["claimant_count"], 2)) < 1e-7 and a["plan_code"] == b["plan_code"]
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


def t36_duplicate_measure_and_dimension_aliases():
    """C78: duplicate resolved measure/dimension aliases must be held at Q1/S1 (never double-divide sums or emit
    duplicate columns), while preserving audience/ambiguity precedence and empty-measure refusal."""
    conn, _ = fresh()
    paid_lbl = sl.field(conn, "paid_amount")["label"]
    cnt_lbl = sl.field(conn, "claim_count")["label"]
    yr_lbl = sl.field(conn, "service_year")["label"]
    plan_lbl = sl.field(conn, "plan_code")["label"]

    # 1. Duplicate measures in plan(): key+label, reverse, exact repeat, 3-way permutations, window, rollup grain
    base_yr = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_year"]}, record=False)
    for pair in (["paid_amount", paid_lbl], [paid_lbl, "paid_amount"], ["paid_amount", "paid_amount"],
                 ["paid_amount", paid_lbl, paid_lbl.upper()], [paid_lbl.upper(), "paid_amount", paid_lbl],
                 ["claim_count", cnt_lbl], [cnt_lbl, "claim_count"]):
        r = sl.plan(conn, {"measures": pair, "dimensions": ["service_year"]}, record=False)
        check("duplicate measure held %r" % (pair,),
              r["status"] == "held: duplicate measure" and "rows" not in r and r["steps"][0]["joint"] == "Q1 resolve")
    r_a = sl.plan(conn, {"measures": ["paid_amount", paid_lbl], "dimensions": ["service_year"]}, record=False)
    r_b = sl.plan(conn, {"measures": [paid_lbl, "paid_amount"], "dimensions": ["service_year"]}, record=False)
    check("duplicate measure detail is order-independent and names both aliases",
          r_a["steps"][0]["detail"] == r_b["steps"][0]["detail"]
          and "paid_amount" in r_a["steps"][0]["detail"] and paid_lbl in r_a["steps"][0]["detail"])
    r_3a = sl.plan(conn, {"measures": ["paid_amount", paid_lbl, paid_lbl.upper()], "dimensions": ["service_year"]}, record=False)
    r_3b = sl.plan(conn, {"measures": [paid_lbl.upper(), "paid_amount", paid_lbl], "dimensions": ["service_year"]}, record=False)
    check("3-alias duplicate measure detail is permutation-independent",
          r_3a["steps"][0]["detail"] == r_3b["steps"][0]["detail"] and paid_lbl.upper() in r_3a["steps"][0]["detail"])
    r_win = sl.plan(conn, {"measures": ["paid_amount", paid_lbl], "dimensions": ["service_month"],
                           "window": {"order": "service_month", "frame": "running"}}, record=False)
    check("duplicate measure held in window", r_win["status"] == "held: duplicate measure" and "rows" not in r_win)
    r_roll = sl.plan(conn, {"measures": ["paid_amount", paid_lbl], "dimensions": ["service_month", "claim_form"],
                            "force_surface": "surface:paid_by_service_month_form"}, record=False)
    check("duplicate measure held even with force_surface", r_roll["status"] == "held: duplicate measure")
    check("single measure by label matches canonical key",
          sl.plan(conn, {"measures": [paid_lbl], "dimensions": ["service_year"]}, record=False)["rows"] == base_yr["rows"])
    check("two distinct measures by label match canonical keys",
          sl.plan(conn, {"measures": [paid_lbl, cnt_lbl], "dimensions": ["service_year"]}, record=False)["rows"]
          == sl.plan(conn, {"measures": ["paid_amount", "claim_count"], "dimensions": ["service_year"]}, record=False)["rows"])

    # 2. Duplicate dimensions in plan(): key+label, reverse, exact repeat, flow self-loop, offset, nested alias overlap
    for pair in (["service_year", yr_lbl], [yr_lbl, "service_year"], ["service_year", "service_year"],
                 ["service_year", yr_lbl, yr_lbl.upper()]):
        r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": pair}, record=False)
        check("duplicate dimension held %r" % (pair,),
              r["status"] == "held: duplicate dimension" and "rows" not in r and r["steps"][0]["joint"] == "Q1 resolve")
    d_a = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_year", yr_lbl]}, record=False)
    d_b = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": [yr_lbl, "service_year"]}, record=False)
    check("duplicate dimension detail is order-independent and names both aliases",
          d_a["steps"][0]["detail"] == d_b["steps"][0]["detail"]
          and "service_year" in d_a["steps"][0]["detail"] and yr_lbl in d_a["steps"][0]["detail"])
    check("duplicate dimension held in flow (blocks self-loop)",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code", plan_lbl], "shape": "flow"},
                  record=False)["status"] == "held: duplicate dimension")
    check("duplicate dimension held in offset",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form", sl.field(conn, "claim_form")["label"]],
                         "filters": {"service_month": "2024-03"}, "offset": {"field": "service_month", "lag_months": 1}},
                  record=False)["status"] == "held: duplicate dimension")
    check("single dimension by label matches canonical key",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": [yr_lbl]}, record=False)["rows"] == base_yr["rows"])
    check("grouping and filtering on the same field via alias still works",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": [yr_lbl], "filters": {"service_year": "2024"}},
                  record=False)["rows"] == [{"service_year": "2024", "paid_amount": 198415.77}])
    check("nested alias overlap still refused as invalid inner grain",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"],
                         "nested": {"grain": [sl.field(conn, "claim_form")["label"]], "aggregation": "avg"}},
                  record=False)["status"] == "refused: invalid inner grain")

    # 3. Precedence (audience & ambiguity before duplicate holds), receipt recording, immutability, synthetic_preview
    for dims in (["service_year", yr_lbl, "birth_year"], ["birth_year", "service_year", yr_lbl]):
        check("audience refusal precedes duplicate dimension hold %r" % (dims,),
              sl.plan(conn, {"measures": ["paid_amount"], "dimensions": dims, "audience": "internal"},
                      record=False)["status"] == "refused: audience")
    check("audience refusal precedes duplicate measure hold",
          sl.plan(conn, {"measures": ["paid_amount", paid_lbl], "dimensions": ["birth_year"], "audience": "internal"},
                  record=False)["status"] == "refused: audience")
    check("ambiguous role-play precedes duplicate measure hold",
          sl.plan(conn, {"measures": ["paid_amount", paid_lbl], "dimensions": ["month"]},
                  record=False)["status"] == "held: ambiguous name")
    caller_req = {"measures": ["paid_amount", paid_lbl], "dimensions": ["service_year"]}
    rec = sl.plan(conn, caller_req, record=True)
    check("duplicate measure hold writes receipt and keeps caller request unchanged",
          rec["status"] == "held: duplicate measure" and bool(k.receipts(conn, rec["receipt"]))
          and caller_req == {"measures": ["paid_amount", paid_lbl], "dimensions": ["service_year"]})
    sp_m = sl.synthetic_preview(conn, {"measures": ["paid_amount", paid_lbl], "dimensions": ["service_year"]})
    sp_d = sl.synthetic_preview(conn, {"measures": ["paid_amount"], "dimensions": ["service_year", yr_lbl]})
    check("synthetic_preview rejects duplicate measure and dimension aliases",
          sp_m["status"].startswith("synthetic preview refused:") and sp_m["rows"] == []
          and sp_d["status"].startswith("synthetic preview refused:") and sp_d["rows"] == [])

    # 4. Duplicate dimensions in stitch(): role-play, key+label, exact repeat, part-2-only collision, audience precedence
    for pair in (["month", "Month"], ["Month", "month"], ["month", "month"],
                 ["plan_code", plan_lbl], [plan_lbl, "plan_code"],
                 ["coverage_month", "month"], ["month", "coverage_month"]):
        r = sl.plan(conn, {"measures": ["pmpm"], "dimensions": pair}, record=False)
        check("stitched duplicate dimension held %r" % (pair,),
              r["status"] == "held: duplicate dimension" and "rows" not in r and r["steps"][1]["joint"] == "S1 conform")
    s_a = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month", "Month"]}, record=False)
    s_b = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["Month", "month"]}, record=False)
    check("stitched duplicate dimension detail is order-independent",
          s_a["steps"][1]["detail"] == s_b["steps"][1]["detail"]
          and "month" in s_a["steps"][1]["detail"] and "Month" in s_a["steps"][1]["detail"])
    s_p2a = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["coverage_month", "month"]}, record=False)
    s_p2b = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month", "coverage_month"]}, record=False)
    check("stitched part-2-only collision cites member_months identically in either order",
          s_p2a["steps"][1]["detail"] == s_p2b["steps"][1]["detail"]
          and "member_months" in s_p2a["steps"][1]["detail"])
    for dims in (["month", "Month", "birth_year"], ["birth_year", "month", "Month"]):
        check("stitched restricted dimension refused before duplicate hold %r" % (dims,),
              sl.plan(conn, {"measures": ["pmpm"], "dimensions": dims, "audience": "internal"},
                      record=False)["status"] == "refused: dimension doesn't conform")
    st_single = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month"], "filters": {"Month": "2025-01"}}, record=False)
    check("stitched single dimension + alias filter on same role still works",
          st_single["status"] == "answered" and len(st_single["rows"]) == 1 and st_single["rows"][0]["pmpm"] == 790.9)

    # 5. Empty or missing measures cleanly refused instead of raising IndexError/KeyError
    check("empty measures refused cleanly",
          sl.plan(conn, {"measures": [], "dimensions": ["service_year"]}, record=False)["status"] == "refused: no measure")
    check("missing measures key refused cleanly",
          sl.plan(conn, {}, record=False)["status"] == "refused: no measure")
    check("empty measures still enforces audience first",
          sl.plan(conn, {"measures": [], "dimensions": ["birth_year"], "audience": "internal"},
                  record=False)["status"] == "refused: audience")
    check("direct stitch with empty measures refused cleanly",
          sl.stitch(conn, {"measures": []}, record=False)["status"] == "refused: a ratio is asked on its own")
    check("direct stitch with unknown ratio refused cleanly",
          sl.stitch(conn, {"measures": ["no_such_ratio"]}, record=False)["status"] == "refused: unknown name")


def t29_type3_dimension():
    conn, _ = fresh()
    at = "2099-02-01T00:00:00Z"
    args = ("member", "plan_code", "2024-02-29", "2024-03-01")
    e = "member:TYPE3"
    sl.admit_rows(conn, "T3", [(e, "plan_code", "OLD", "2024-01-01", args[2]),
                                (e, "plan_code", "NEW", args[3], None),
                                ("member:OVER", "plan_code", "A", "2024-01-01", args[2]),
                                ("member:GAP", "plan_code", "NEW", args[3], None)],
                  at, origin="observed", source="test: type 3")
    # a second batch: the kernel holds overlapping, disagreeing periods that arrive in ONE batch (cold read 2026-12-25,
    # break 7), so the overlap this test needs downstream arrives the way it still can, from a later source
    sl.admit_rows(conn, "T3-over", [("member:OVER", "plan_code", "B", args[2], None)],
                  at, origin="observed", source="test: type 3, second source")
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


def t36_governed_key_list_flags():
    """narrow-next-keylist: governed key-list flags as DERPYBase rows on flag:<id> so marks-only marts run through
    Q1c + Q5b on witnessed surfaces, failing closed on unapproved, restricted, unknown-key, mixed-kind, unpublished-
    field, or stale-revision flags, while respecting two clocks (known_at/valid_on) and audience-gated trace/object_page."""
    conn, _ = fresh()
    # Ground-truth women in Heronwood (as a marks-only key list, no expression on the flag)
    ks_women = sl.keyset(conn, "sex = F", "member")
    women = [r[0] for r in conn.execute("SELECT entity FROM %s ORDER BY entity" % ks_women["table"])]
    check("setup: Heronwood has women members", len(women) >= 2)
    rev0 = sl.data_revision(conn)

    # 1. Unapproved marks-only mart fails closed BEFORE flag admission and while flag is proposed only
    sl.admit_rows(conn, "mart-marks-women", [("mart:marks_women", a, v) for a, v in (
        ("mart_subject", "Heronwood claims for selected marks"),
        ("mart_fields", "claim_count|paid_amount|plan_code|claim_form|zip3"),
        ("mart_surfaces", "surface:star"),
        ("mart_scope_kind", "member"),
        ("mart_scope", "flag:marks_women"))], "2026-01-01T00:00:00Z")
    q_m = {"measures": ["claim_count", "paid_amount"], "dimensions": ["plan_code"], "mart": "marks_women"}
    r_missing = sl.plan(conn, q_m, record=False)
    check("unresolved marks-only flag fails closed at Q5b",
          r_missing["status"] == "refused: key set (no approved key flag named 'flag:marks_women')")

    flag_def = [
        ("flag:marks_women", "flag_label", "Selected Heronwood women"),
        ("flag:marks_women", "flag_kind", "member"),
        ("flag:marks_women", "flag_sensitivity", "internal"),
        ("flag:marks_women", "flag_keys", "|".join(women)),
        ("flag:marks_women", "flag_revision", str(rev0)),
        ("flag:marks_women", "flag_from_view", "Heronwood marks"),
        ("flag:marks_women", "flag_made_by", "test-steward"),
    ]
    sl.admit_rows(conn, "flag-marks-prop", flag_def, "2026-01-02T00:00:00Z", origin="inferred")
    check("proposed-only key flag is invisible to key_flag()", sl.key_flag(conn, "flag:marks_women") is None)
    r_prop = sl.plan(conn, q_m, record=False)
    check("proposed-only key flag fails closed in Q1c/Q5b",
          r_prop["status"] == "refused: key set (no approved key flag named 'flag:marks_women')")
    check("proposed-only key flag is hidden on object_page()",
          "not readable by 'internal'" in sl.object_page(conn, "flag:marks_women")
          and women[0] not in sl.object_page(conn, "flag:marks_women"))
    check("proposed-only key flag is refused by trace()",
          sl.trace(conn, "flag:marks_women", "local.sem.flag_keys")["status"] == "refused: audience")

    # 2. Approve via recorded decision: data_revision stays unchanged (NON_DATA), so surface:star stays fresh!
    k.approve(conn, "flag:marks_women", "steward", "dec-marks-women", "2026-01-03T00:00:00Z")
    check("approving a flag: entity does not move data_revision (star stays witnessed)",
          sl.data_revision(conn) == rev0)
    kf = sl.key_flag(conn, "marks_women")
    check("key_flag() reads approved marks flag metadata and keys",
          kf is not None and kf["entity"] == "flag:marks_women" and kf["keys"] == women and kf["revision"] == rev0)

    # 3. Marks-only mart runs through Q1c + Q5b on surface:star and matches S0 & expression baseline
    r_star = sl.plan(conn, q_m, record=False)
    r_expr = sl.plan(conn, {"measures": ["claim_count", "paid_amount"], "dimensions": ["plan_code"],
                            "keyset": {"kind": "member", "expr": "sex = F"}}, record=False)
    r_tall = sl.plan(conn, {"measures": ["claim_count", "paid_amount"], "dimensions": ["plan_code"],
                            "force_surface": "surface:tall",
                            "keyset": {"kind": "member", "expr": "flag(marks_women)"}}, record=False)
    check("approved marks-only mart answers on surface:star",
          r_star["status"] == "answered" and r_star["served_by"]["surface"] == "surface:star"
          and r_star["keyset"]["flags"] == ["flag:marks_women"])
    check("marks-only mart matches expression baseline and S0 flag() exact rows",
          bool(r_star["rows"]) and r_star["rows"] == r_expr["rows"] == r_tall["rows"])
    check("object_page() lists the scoped mart while its scope evaluates (NB63 round 3)",
          "mart:marks_women" in sl.object_page(conn, "flag:marks_women", audience="internal"))

    # 4. Caller keyset combined with marks-only mart_scope, boolean ops, key_filter(), and stitch()
    r_comb = sl.plan(conn, dict(q_m, keyset={"kind": "member", "expr": "zip3 = 022"}), record=False)
    r_comb_ref = sl.plan(conn, {"measures": ["claim_count", "paid_amount"], "dimensions": ["plan_code"],
                                "force_surface": "surface:tall",
                                "keyset": {"kind": "member", "expr": "(sex = F) and (zip3 = 022)"}}, record=False)
    check("marks-only mart combines with caller keyset on surface:star and matches S0",
          r_comb["status"] == "answered" and r_comb["served_by"]["surface"] == "surface:star"
          and r_comb["rows"] == r_comb_ref["rows"])
    ks_pos = sl.keyset(conn, "flag(marks_women)", "member")
    ks_neg = sl.keyset(conn, "not flag:marks_women", "member")
    check("not flag: is exact complement in approved member universe",
          ks_pos["status"] == "ok" and ks_neg["status"] == "ok" and ks_pos["count"] + ks_neg["count"] == ks_pos["of"])
    kf_res = sl.key_filter(conn, "member", [{"op": "AND", "flag": "marks_women"}, {"op": "AND", "attribute": "zip3", "value": "022"}],
                           record=True)
    check("key_filter() supports flag steps with receipt and flags metadata",
          kf_res["status"] == "ok" and kf_res["flags"] == ["flag:marks_women"] and bool(kf_res["receipt"]))

    # Stitched ratio (PMPM) in a marks-only mart
    sl.admit_rows(conn, "mart-pmpm-marks", [("mart:pmpm_marks", a, v) for a, v in (
        ("mart_subject", "PMPM for marks-only cohort"),
        ("mart_fields", "pmpm|paid_amount|member_months|plan_code"),
        ("mart_surfaces", "surface:star|surface:obt|surface:timeseries_member|surface:tall"),
        ("mart_scope_kind", "member"), ("mart_scope", "flag:marks_women"))], "2026-01-03T00:01:00Z")
    r_pmpm_m = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"], "mart": "pmpm_marks"}, record=False)
    r_pmpm_e = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"],
                              "keyset": {"kind": "member", "expr": "sex = F"}}, record=False)
    check("stitched ratio in marks-only mart matches expression baseline",
          r_pmpm_m["status"] == "answered" and r_pmpm_m["rows"] == r_pmpm_e["rows"])

    # 5. Mart boundaries: unpublished field, missing scope_kind, cube-only mart, caller flag_fields leak
    check("unpublished dimension in marks-only mart still refused",
          sl.plan(conn, dict(q_m, dimensions=["service_month"]), record=False)["status"] == "refused: outside the mart")
    sl.admit_rows(conn, "mart-no-kind", [("mart:no_kind", a, v) for a, v in (
        ("mart_subject", "Broken mart without scope_kind"),
        ("mart_fields", "claim_count|plan_code"),
        ("mart_surfaces", "surface:star"),
        ("mart_scope", "flag:marks_women"))], "2026-01-03T00:02:00Z")
    check("mart_scope without mart_scope_kind refused at Q1c",
          sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "no_kind"}, record=False)["status"]
          == "refused: mart scope missing kind")
    rollups = [s for s, in conn.execute("SELECT entity FROM sem_surfaces WHERE form = 'rollup'")]
    sl.admit_rows(conn, "mart-marks-cube", [("mart:marks_cube", a, v) for a, v in (
        ("mart_subject", "Cube mart with marks flag"), ("mart_fields", "paid_amount|claim_form"),
        ("mart_surfaces", "|".join(rollups)), ("mart_scope_kind", "member"),
        ("mart_scope", "flag:marks_women"))], "2026-01-03T00:03:00Z")
    r_cube = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"], "mart": "marks_cube"}, record=False)
    check("rollup-only mart scoped to marks flag refuses (no keys)",
          r_cube["status"] == "refused: no eligible surface")
    sl.admit_rows(conn, "flag-unpub-field", [
        ("flag:cardio_marks", "flag_label", "Cardio narrowed marks"),
        ("flag:cardio_marks", "flag_kind", "member"),
        ("flag:cardio_marks", "flag_sensitivity", "internal"),
        ("flag:cardio_marks", "flag_keys", "|".join(women[:1])),
        ("flag:cardio_marks", "flag_fields", "specialty"),
    ], "2026-01-03T00:04:00Z")
    check("caller keyset flag with unpublished flag_fields is refused at Q1c",
          sl.plan(conn, dict(q_m, keyset={"kind": "member", "expr": "flag:cardio_marks"}), record=False)["status"]
          == "refused: outside the mart")
    check("flag on wrong entity kind refused",
          "on member keys, not hwclm" in sl.keyset(conn, "flag:marks_women", "hwclm")["status"])
    check("flag with operator or empty name refused",
          sl.keyset(conn, "flag:marks_women = yes", "member")["status"].startswith("can't read")
          and sl.keyset(conn, "flag()", "member")["status"].startswith("can't read"))

    # 6. Audience, sensitivity, laundering, JSON encoding, malformed/mixed keys, zero existence oracle
    sl.admit_rows(conn, "flag-nosens", [
        ("flag:no_sens", "flag_kind", "member"),
        ("flag:no_sens", "flag_keys", women[0]),
    ], "2026-01-03T00:05:00Z")
    check("flag without flag_sensitivity denied by default",
          "deny by default" in sl.keyset(conn, "flag:no_sens", "member")["status"])
    sl.admit_rows(conn, "flag-restricted", [
        ("flag:secret_marks", "flag_label", "Restricted cohort"),
        ("flag:secret_marks", "flag_kind", "member"),
        ("flag:secret_marks", "flag_sensitivity", "restricted"),
        ("flag:secret_marks", "flag_keys", json.dumps(women)),
    ], "2026-01-03T00:06:00Z")
    check("restricted flag refused for internal, allowed for restricted (JSON array keys)",
          "is restricted; audience is internal" in sl.keyset(conn, "flag:secret_marks", "member", audience="internal")["status"]
          and sl.keyset(conn, "flag:secret_marks", "member", audience="restricted")["count"] == len(women))
    check("object_page and trace gate restricted flag by audience",
          "not readable by 'internal'" in sl.object_page(conn, "flag:secret_marks", audience="internal")
          and "Restricted cohort" in sl.object_page(conn, "flag:secret_marks", audience="restricted")
          and sl.trace(conn, "flag:secret_marks", "local.sem.flag_keys", audience="internal")["status"] == "refused: audience"
          and sl.trace(conn, "flag:secret_marks", "local.sem.flag_keys", audience="restricted")["found"])
    sl.admit_rows(conn, "flag-launder", [
        ("flag:launder", "flag_kind", "member"),
        ("flag:launder", "flag_sensitivity", "internal"),
        ("flag:launder", "flag_keys", women[0]),
        ("flag:launder", "flag_fields", "birth_year"),
    ], "2026-01-03T00:07:00Z")
    check("internal flag naming restricted flag_fields cannot launder restricted access",
          "is restricted; audience is internal" in sl.keyset(conn, "flag:launder", "member", audience="internal")["status"]
          and "not readable by 'internal'" in sl.object_page(conn, "flag:launder", audience="internal"))
    sl.admit_rows(conn, "flag-mixed", [
        ("flag:mixed_kind", "flag_kind", "member"),
        ("flag:mixed_kind", "flag_sensitivity", "internal"),
        ("flag:mixed_kind", "flag_keys", women[0] + "|hwclm:C001"),
    ], "2026-01-03T00:08:00Z")
    check("mixed-kind flag_keys fails closed",
          "invalid or mixed key list" in sl.keyset(conn, "flag:mixed_kind", "member")["status"])
    # Existence oracle check: ghost key vs restricted-only member produce identical refusal message
    sl.admit_rows(conn, "member-secret-only", [("member:P_SECRET", "birth_date", "1970-01-01")],
                  "2026-01-03T00:09:00Z", origin="observed")
    sl.admit_rows(conn, "flag-oracle-pair", [
        ("flag:has_ghost", "flag_kind", "member"), ("flag:has_ghost", "flag_sensitivity", "internal"),
        ("flag:has_ghost", "flag_keys", women[0] + "|member:P_DOES_NOT_EXIST"),
        ("flag:has_secret_only", "flag_kind", "member"), ("flag:has_secret_only", "flag_sensitivity", "internal"),
        ("flag:has_secret_only", "flag_keys", women[0] + "|member:P_SECRET"),
    ], "2026-01-03T00:10:00Z")
    st_ghost = sl.keyset(conn, "flag:has_ghost", "member", audience="internal")["status"].replace("flag:has_ghost", "F")
    st_sec = sl.keyset(conn, "flag:has_secret_only", "member", audience="internal")["status"].replace("flag:has_secret_only", "F")
    check("unknown key and restricted-only key yield identical refusal (no existence oracle)",
          "unknown or unreadable by 'internal'" in st_ghost and st_ghost == st_sec)
    check("restricted-only key IS visible to restricted audience",
          sl.keyset(conn, "flag:has_secret_only", "member", audience="restricted")["count"] == 2)
    # Public audience has no readable member attributes -> even a public-tagged flag cannot expose internal-only members
    sl.admit_rows(conn, "flag-pub-esc", [
        ("flag:pub_esc", "flag_kind", "member"), ("flag:pub_esc", "flag_sensitivity", "public"),
        ("flag:pub_esc", "flag_keys", women[0]),
    ], "2026-01-03T00:10:30Z")
    check("public-tagged flag cannot expose members when public has no readable member attributes",
          "unknown or unreadable by 'public'" in sl.keyset(conn, "flag:pub_esc", "member", audience="public")["status"])

    # 7. Two clocks (known_at, valid_on), supersession, proposed edit isolation, revision staleness, object_page
    # Note: member-secret-only bumped data_revision above rev0, so flag:marks_women (bound at rev0) is now stale!
    r_stale = sl.plan(conn, q_m, record=False)
    check("changed data_revision invalidates bound flag_revision at current time",
          r_stale["status"].startswith("refused: key set") and "refresh the flag" in r_stale["status"])
    r_hist = sl.plan(conn, {"measures": ["claim_count", "paid_amount"], "dimensions": ["plan_code"],
                            "force_surface": "surface:tall", "known_at": "2026-01-03T00:05:00Z",
                            "keyset": {"kind": "member", "expr": "flag:marks_women"}}, record=False)
    check("historical known_at at bound revision stays reproducible",
          r_hist["status"] == "answered" and r_hist["rows"] == r_tall["rows"])
    r_pre = sl.keyset(conn, "flag:marks_women", "member", known_at="2026-01-02T12:00:00Z")
    check("historical known_at before flag approval fails closed",
          "no approved key flag" in r_pre["status"])
    # Supersede flag_keys at T2, then stage a proposed edit at T3 (proposed must not override approved)
    sl.admit_rows(conn, "flag-v1", [
        ("flag:ver_marks", "flag_label", "Versioned marks"), ("flag:ver_marks", "flag_kind", "member"),
        ("flag:ver_marks", "flag_sensitivity", "internal"), ("flag:ver_marks", "flag_keys", women[0]),
    ], "2026-01-04T00:00:00Z")
    sl.admit_rows(conn, "flag-v2", [("flag:ver_marks", "flag_keys", "|".join(women[:2]))], "2026-01-05T00:00:00Z")
    sl.admit_rows(conn, "flag-v3-prop", [("flag:ver_marks", "flag_keys", women[0])], "2026-01-06T00:00:00Z", origin="inferred")
    check("two-clock flag supersession returns T1 keys at T1 and T2 keys at T2/now, ignoring proposed T3 edit",
          sl.keyset(conn, "flag:ver_marks", "member", known_at="2026-01-04T12:00:00Z")["count"] == 1
          and sl.keyset(conn, "flag:ver_marks", "member", known_at="2026-01-05T12:00:00Z")["count"] == 2
          and sl.keyset(conn, "flag:ver_marks", "member")["count"] == 2)
    # valid_on narrows flag keys to entities valid on that calendar day and preserves complement
    ks_vo = sl.keyset(conn, "flag:ver_marks", "member", valid_on="2024-06-15")
    ks_vo_not = sl.keyset(conn, "not flag:ver_marks", "member", valid_on="2024-06-15")
    check("valid_on narrows governed key flag and preserves universe complement",
          ks_vo["status"] == "ok" and ks_vo["count"] + ks_vo_not["count"] == ks_vo["of"])
    # object_page() and export_model()
    page_ok = sl.object_page(conn, "flag:marks_women", audience="internal")
    check("object_page() renders approved flag with scoped marts and decision provenance",
          "Selected Heronwood women" in page_ok and "Marts scoped by it:" in page_ok and "approved by dec-marks-women" in page_ok)
    # NB63 round 3: a listed mart passes its own page's gate; while the flag is stale the mart's scope doesn't evaluate,
    # so its page is closed and the flag page doesn't name it either
    mart_open = "not readable" not in sl.object_page(conn, "mart:marks_women", audience="internal")
    check("object_page() lists a scoped mart exactly when the mart's own page is readable",
          ("mart:marks_women" in page_ok) == mart_open)
    check("export_model() documents flag(name) in keyset_grammar",
          "flag(name)" in sl.export_model(conn, "2026-01-06T00:00:00Z")["keyset_grammar"])


def t78_filter_names_must_resolve_to_distinct_fields():
    conn, _ = fresh()
    key = "service_year"
    label = sl.field(conn, key)["label"]

    def ask(filters):
        return sl.plan(conn, dict(measures=["paid_amount"], dimensions=[key], filters=filters))

    invalid = {"op": ">", "value": "invalid"}
    for value in ("2024", "2025", invalid):
        pair = [(key, value), (label, "2025")]
        for names in (pair, pair[::-1]):
            r = ask(dict(names))
            first = r["steps"][0]
            check("duplicate filter held before answering %r" % names,
                  r["status"] == "held: duplicate filter" and "rows" not in r
                  and first["joint"] == "Q1 resolve" and key in first["detail"] and label in first["detail"])
    check("one label still matches its field", ask({label: "2025"})["rows"] ==
          ask({key: "2025"})["rows"] == [{key: "2025", "paid_amount": 107325.1}])
    check("invalid bound alone still refused", ask({key: invalid})["status"] == "refused: invalid answer filter")
    check("distinct fields still intersect", ask({key: "2024", "service_month": "2025-01"})["rows"] == [])


def t36_c78_f8_stitch_caveats_roleplay():
    """C78 F8: stitch() collects ratio & part caveats and resolves role-playing dimensions before checking mart_fields."""
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    sl.admit_rows(conn, "f8-cav", [
        ("note:pmpm_cav", "subject", "field:pmpm"), ("note:pmpm_cav", "note_kind", "caveat"),
        ("note:pmpm_cav", "note_text", "PMPM_CAVEAT_MUST_SHOW"),
        ("mart:pmpm_mo", "mart_subject", "PMPM monthly"),
        ("mart:pmpm_mo", "mart_fields", "pmpm|paid_amount|member_months|service_month|coverage_month|plan_code"),
        ("mart:pmpm_mo", "mart_surfaces", "surface:tall|surface:star|surface:timeseries_member"),
        ("mart:pmpm_partial", "mart_subject", "PMPM missing coverage_month"),
        ("mart:pmpm_partial", "mart_fields", "pmpm|paid_amount|member_months|service_month|plan_code"),
        ("mart:pmpm_partial", "mart_surfaces", "surface:tall|surface:star|surface:timeseries_member"),
    ], at)
    # F8a: stitched answer carries field:pmpm caveats and part caveats
    r_cav = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"]}, record=False)
    cav_texts = [c["text"] for c in r_cav.get("caveats", [])]
    check("C78 F8a: stitch() populates out['caveats'] with ratio and part caveats",
          r_cav["status"] == "answered" and "PMPM_CAVEAT_MUST_SHOW" in cav_texts)

    # F8b: stitched ratio in mart with role-playing 'month' conforms to service_month & coverage_month and answers
    r_mo = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month"], "mart": "pmpm_mo"}, record=False)
    r_mo_all = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month"]}, record=False)
    check("C78 F8b: stitch() in mart conforms role-playing 'month' before checking mart_fields",
          r_mo["status"] == "answered" and r_mo["rows"] == r_mo_all["rows"])

    # Control: if a mart omits one of the conformed target fields (coverage_month), 'month' is still refused outside the mart
    r_bad_mart = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month"], "mart": "pmpm_partial"}, record=False)
    check("C78 F8b control: mart missing one conformed month target still refuses outside the mart",
          r_bad_mart["status"] == "refused: outside the mart")


def t36_c78_f7_measure_role_gate():
    """C78 F7: Q2 refuses role=measure in dimensions; rollups step aside when a measure appears in filters (never crashing SQLite)."""
    conn, _ = fresh()
    # F7a: measure in filters must never crash SQLite on a rollup; rollup steps aside and answer matches S0
    r_s0 = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"],
                          "filters": {"paid_amount": "100"}, "force_surface": "surface:tall"}, record=False)
    try:
        r_mf = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"],
                              "filters": {"paid_amount": "100"}}, record=False)
        rollup_alt = [a for a in r_mf.get("alternatives", []) if a["form"] == "rollup"]
        ok_mf = (r_mf["status"] == "answered"
                 and r_mf["served_by"]["form"] != "rollup"
                 and r_mf["rows"] == r_s0["rows"]
                 and bool(rollup_alt) and all(not a["eligible"] for a in rollup_alt))
    except Exception:
        ok_mf = False
    check("C78 F7a: measure in filters steps rollups aside and matches S0 (never crashes SQLite)", ok_mf)

    # F7b: measure in dimensions must refuse at Q2 instead of diverging rollup (2 rows) vs S0 (42 rows)
    r_dm = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form", "paid_amount"]}, record=False)
    check("C78 F7b: measure in dimensions refused at Q2 (never diverges rollup vs S0)",
          r_dm["status"] == "refused: measure cannot be a dimension")

    # Control: typed fact-row measure filter (M3 negative facts) and ordinary dimension filter still answer
    r_neg = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"],
                           "filters": {"paid_amount": {"op": "<", "value": 0}}}, record=False)
    check("C78 F7 control: M3 typed measure filter on S0 still answers",
          r_neg["status"] == "answered" and len(r_neg["rows"]) > 0)


def t36_c78_f6_explanation_audience_time():
    """C78 F6: object_page gates note:/dimval:/proposal:/mart: by audience; trace(known_at) masks future supersession, releases and links."""
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    # F6a: object_page audience gating on note:, dimval:, proposal:, mart:
    sl.admit_rows(conn, "f6-meta", [
        ("note:sec_note", "subject", "field:birth_year"), ("note:sec_note", "note_kind", "caveat"),
        ("note:sec_note", "note_text", "SECRET_RESTRICTED_CAVEAT"),
        ("dimval:sec_dv", "dim_field", "birth_year"), ("dimval:sec_dv", "dim_value", "1959"),
        ("dimval:sec_dv", "value_meaning", "SECRET_YEAR_MEANING"),
        ("mart:sec_mart", "mart_subject", "Secret"), ("mart:sec_mart", "mart_fields", "claim_count|birth_year"),
        ("mart:sec_mart", "mart_surfaces", "surface:tall"), ("mart:sec_mart", "mart_scope_kind", "member"),
        ("mart:sec_mart", "mart_scope", "birth_date = 1959-08-19"),
        ("mart:sec_scope_only", "mart_subject", "ScopedSecret"), ("mart:sec_scope_only", "mart_fields", "claim_count"),
        ("mart:sec_scope_only", "mart_surfaces", "surface:tall"), ("mart:sec_scope_only", "mart_scope_kind", "member"),
        ("mart:sec_scope_only", "mart_scope", "birth_date = 1959-08-19"),
    ], at)
    pid = sl.propose(conn, "field:birth_year", "label", "SECRET_PROPOSED_LABEL", "alice", "2099-01-02T00:00:00Z")
    check("C78 F6a: public object_page hides restricted note:, dimval:, proposal:, mart:",
          "SECRET_RESTRICTED_CAVEAT" not in sl.object_page(conn, "note:sec_note", audience="public")
          and "SECRET_YEAR_MEANING" not in sl.object_page(conn, "dimval:sec_dv", audience="public")
          and "SECRET_PROPOSED_LABEL" not in sl.object_page(conn, pid, audience="public")
          and "1959-08-19" not in sl.object_page(conn, "mart:sec_mart", audience="public")
          and "1959-08-19" not in sl.object_page(conn, "mart:sec_scope_only", audience="public"))
    check("C78 F6a control: restricted audience can still read all 4 object pages",
          "SECRET_RESTRICTED_CAVEAT" in sl.object_page(conn, "note:sec_note", audience="restricted")
          and "SECRET_YEAR_MEANING" in sl.object_page(conn, "dimval:sec_dv", audience="restricted")
          and "SECRET_PROPOSED_LABEL" in sl.object_page(conn, pid, audience="restricted")
          and "1959-08-19" in sl.object_page(conn, "mart:sec_mart", audience="restricted"))

    # F6b: trace(known_at=...) masks future superseded_at, released_at/released_by, and post-cutoff links
    cur_row = conn.execute("SELECT value, valid_from, valid_to FROM current WHERE entity='member:P008' AND attr='plan_code' LIMIT 1").fetchone()
    k.stage(conn, "f6-hold", [])
    k.admit(conn, "f6-hold", "2099-02-01T00:00:00Z", engine_holds=[
        {"source_row": "h1", "entity": "member:P008", "attr": "plan_code", "value": "BAD",
         "code": "H1", "reason": "bad", "source": "x", "origin": "observed"}
    ])
    hid = conn.execute("SELECT hold_id FROM holds WHERE entity='member:P008' AND code='H1'").fetchone()[0]
    sl.admit_rows(conn, "f6-sup", [("member:P008", "plan_code", "SUPERSEDED-PLAN", cur_row[1], cur_row[2])],
                  "2099-05-01T00:00:00Z", origin="observed")
    conn.execute("UPDATE holds SET released_at='2099-06-01T00:00:00Z', released_by='FUTURE_STEWARD' WHERE hold_id=?", (hid,))
    sl.admit_rows(conn, "f6-link", [
        ("edge:future-p008", "from", "member:P008"), ("edge:future-p008", "kind", "local.sem.related"),
        ("edge:future-p008", "to", "member:P009"), ("edge:future-p008", "rule", "FUTURE_LINK_2099"),
    ], "2099-07-01T00:00:00Z")
    cutoff = "2099-03-01T00:00:00Z"
    tr_past = sl.trace(conn, "member:P008", "plan_code", known_at=cutoff)
    tr_now = sl.trace(conn, "member:P008", "plan_code")
    check("C78 F6b: trace(known_at) masks future superseded_at, released_at/by, and post-cutoff links",
          not any(v["superseded_at"] and v["superseded_at"] > cutoff for v in tr_past["versions"])
          and not any(h["released_at"] and h["released_at"] > cutoff for h in tr_past["holds"])
          and not any(h["released_by"] == "FUTURE_STEWARD" for h in tr_past["holds"])
          and not any(l["rule"] == "FUTURE_LINK_2099" for l in tr_past["links"]))
    check("C78 F6b control: trace() at latest cutoff still sees supersession, release and link",
          any(v["superseded_at"] == "2099-05-01T00:00:00Z" for v in tr_now["versions"])
          and any(h["released_by"] == "FUTURE_STEWARD" for h in tr_now["holds"])
          and any(l["rule"] == "FUTURE_LINK_2099" for l in tr_now["links"]))

    # F6c: _links_as_of applies authoritative selection (approval, valid_from, stmt_id) before pivoting, matching k.why()
    sl.admit_rows(conn, "f6-auth-link", [
        ("edge:datecheck", "from", "member:P008"), ("edge:datecheck", "kind", "local.sem.related"),
        ("edge:datecheck", "to", "member:P009"),
        ("edge:datecheck", "rule", "Z-old", "2020-01-01", "2020-12-31"),
        ("edge:datecheck", "rule", "A-new", "2021-01-01", "2021-12-31"),
    ], "2099-08-01T00:00:00Z")
    why_links = [dict(zip(("edge", "from", "kind", "to", "rule", "approval", "origin"), r))
                 for r in k.why(conn, "member:P008")]
    tr_latest = sl.trace(conn, "member:P008", "plan_code")
    tr_before = sl.trace(conn, "member:P008", "plan_code", known_at="2099-07-15T00:00:00Z")
    dc_why = [l for l in why_links if l["edge"] == "edge:datecheck"]
    dc_tr = [l for l in tr_latest["links"] if l["edge"] == "edge:datecheck"]
    check("C78 F6c: trace() latest links match k.why() authoritative selection (A-new over Z-old)",
          tr_latest["links"] == why_links and len(dc_why) == 1 and dc_tr[0]["rule"] == "A-new")
    check("C78 F6c control: earlier cutoff still excludes post-cutoff edge:datecheck",
          not any(l["edge"] == "edge:datecheck" for l in tr_before["links"]))


def t36_c78_f5_locality_dated_dim():
    """C78 F5: M10 locality anchors downstream Type-2 dated dimensions to the joined intermediate kind's date."""
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    sl.admit_rows(conn, "f5-model", [
        ("term:member_age", "meaning", "age"), ("term:member_age", "type", "integer"),
        ("term:member_age", "unit", "years"), ("term:member_age", "owner", "c78"),
        ("term:avg_age_loc", "meaning", "avg age"), ("term:avg_age_loc", "type", "decimal"),
        ("term:avg_age_loc", "unit", "years"), ("term:avg_age_loc", "grain", "member"),
        ("term:avg_age_loc", "period_anchor", "member_age"), ("term:avg_age_loc", "owner", "c78"),
        ("edge:join-member-hwclm", "from", "kind:member"), ("edge:join-member-hwclm", "kind", sl.P + "joins"),
        ("edge:join-member-hwclm", "to", "kind:hwclm"), ("edge:join-member-hwclm", "rule", "1:N"),
        ("edge:join-member-hwclm", "join_from", "member_key"), ("edge:join-member-hwclm", "cardinality", "one_to_many"),
        ("field:avg_age_loc", "label", "AL"), ("field:avg_age_loc", "role", "measure"),
        ("field:avg_age_loc", "entity_kind", "member"), ("field:avg_age_loc", "source_attr", "member_age"),
        ("field:avg_age_loc", "transform", "none"), ("field:avg_age_loc", "aggregation", "avg"),
        ("field:avg_age_loc", "locality", "member"), ("field:avg_age_loc", "additivity", "non_additive"),
        ("field:avg_age_loc", "sensitivity", "internal"),
        ("term:posted_on", "meaning", "posting date"), ("term:posted_on", "type", "date"), ("term:posted_on", "owner", "c78"),
        ("term:posting_year", "meaning", "posting year"), ("term:posting_year", "type", "text"), ("term:posting_year", "owner", "c78"),
        ("field:posting_year", "label", "Posting year"), ("field:posting_year", "role", "dimension"),
        ("field:posting_year", "entity_kind", "hwclm"), ("field:posting_year", "source_attr", "posted_on"),
        ("field:posting_year", "transform", "year"), ("field:posting_year", "sensitivity", "internal"),
    ], at)
    sl.admit_rows(conn, "f5-data", [
        ("member:L4A", "member_age", "70"),
        ("provider:PR_DATED", "specialty", "Cardiology", "2045-01-01", "2045-06-30"),
        ("provider:PR_DATED", "specialty", "Surgery", "2045-07-01", "2045-12-31"),
        ("hwclm:L4C1#1", "hw_claim_id", "L4C1"), ("hwclm:L4C1#1", "member_key", "member:L4A"),
        ("hwclm:L4C1#1", "provider_key", "provider:PR_DATED"), ("hwclm:L4C1#1", "service_from", "2045-02-01"),
        ("hwclm:L4C1#1", "paid_date", "2045-08-10"), ("hwclm:L4C1#1", "posted_on", "2045-10-01"),
        ("hwclm:L4C1#1", "claim_form", "PROF"),
        ("hwclm:L4C2#1", "hw_claim_id", "L4C2"), ("hwclm:L4C2#1", "member_key", "member:L4A"),
        ("hwclm:L4C2#1", "provider_key", "provider:PR_DATED"), ("hwclm:L4C2#1", "service_from", "2045-08-01"),
        ("hwclm:L4C2#1", "paid_date", "2045-09-01"), ("hwclm:L4C2#1", "posted_on", "2045-10-01"),
        ("hwclm:L4C2#1", "claim_form", "PROF"),
    ], "2099-01-02T00:00:00Z", origin="observed")
    # Equivalent filters selecting L4C1 must all keep Cardiology (never shift to Surgery via paid_month)
    for flt in ({"service_month": "2045-02"}, {"paid_month": "2045-08"},
                {"service_month": "2045-02", "paid_month": "2045-08"}):
        r_one = sl.plan(conn, {"measures": ["avg_age_loc"], "dimensions": ["specialty"], "filters": flt}, record=False)
        check("C78 F5: filter %s resolves L4C1 specialty as Cardiology" % (flt,),
              r_one["status"] == "answered" and r_one["rows"] == [{"specialty": "Cardiology", "avg_age_loc": 70.0}])
    # Equivalent filters selecting both 2045 claims must all split Cardiology and Surgery (never collapse via posting_year)
    expected_both = [{"specialty": "Cardiology", "avg_age_loc": 70.0}, {"specialty": "Surgery", "avg_age_loc": 70.0}]
    for flt in ({"service_year": "2045"}, {"posting_year": "2045"},
                {"service_year": "2045", "posting_year": "2045"}):
        r_both = sl.plan(conn, {"measures": ["avg_age_loc"], "dimensions": ["specialty"], "filters": flt}, record=False)
        check("C78 F5: filter %s splits 2045 into Cardiology and Surgery" % (flt,),
              r_both["status"] == "answered" and r_both["rows"] == expected_both)
    # Ambiguous model anchors on the intermediate kind must refuse unless an explicit anchor is chosen
    sl.admit_rows(conn, "f5-ambig-anchor", [
        ("term:paid_by_paydate", "meaning", "paid by payment date"), ("term:paid_by_paydate", "type", "decimal"),
        ("term:paid_by_paydate", "unit", "USD"), ("term:paid_by_paydate", "grain", "claim version"),
        ("term:paid_by_paydate", "period_anchor", "paid_date"), ("term:paid_by_paydate", "owner", "c78"),
        ("field:paid_by_paydate", "label", "Paid by pay date"), ("field:paid_by_paydate", "role", "measure"),
        ("field:paid_by_paydate", "entity_kind", "hwclm"), ("field:paid_by_paydate", "source_attr", "paid_delta"),
        ("field:paid_by_paydate", "transform", "none"), ("field:paid_by_paydate", "aggregation", "sum"),
        ("field:paid_by_paydate", "additivity", "additive"), ("field:paid_by_paydate", "sensitivity", "internal"),
    ], "2099-01-03T00:00:00Z")
    r_ambig = sl.plan(conn, {"measures": ["avg_age_loc"], "dimensions": ["specialty"],
                             "filters": {"service_month": "2045-02"}}, record=False)
    check("C78 F5: multiple model date anchors on intermediate kind refuse without explicit anchor",
          r_ambig["status"] == "refused: ambiguous date anchor")
    r_exp_svc = sl.plan(conn, {"measures": ["avg_age_loc"], "dimensions": ["specialty"],
                               "filters": {"service_month": "2045-02"}, "anchor": "service_from"}, record=False)
    check("C78 F5: explicit anchor=service_from resolves Cardiology",
          r_exp_svc["status"] == "answered" and r_exp_svc["rows"] == [{"specialty": "Cardiology", "avg_age_loc": 70.0}])
    r_exp_paid = sl.plan(conn, {"measures": ["avg_age_loc"], "dimensions": ["specialty"],
                                "filters": {"service_month": "2045-02"}, "anchor": "paid_date"}, record=False)
    check("C78 F5: explicit anchor=paid_date resolves Surgery",
          r_exp_paid["status"] == "answered" and r_exp_paid["rows"] == [{"specialty": "Surgery", "avg_age_loc": 70.0}])
    r_no_hop = sl.plan(conn, {"measures": ["avg_age_loc"], "dimensions": ["claim_form"],
                              "filters": {"service_month": "2045-02"}}, record=False)
    check("C78 F5: no downstream hop past intermediate kind still answers without anchor",
          r_no_hop["status"] == "answered" and r_no_hop["rows"] == [{"claim_form": "PROF", "avg_age_loc": 70.0}])


def t36_c78_f4_nested_window():
    """C78 F4: M9 nested + M6 window refuses at Q8 nested instead of running the window inside the inner grain."""
    conn, _ = fresh()
    facts = []
    for i, (mo, fm, amt) in enumerate([("01", "PROF", "10"), ("03", "PROF", "20"),
                                       ("01", "INST", "30"), ("02", "INST", "40"), ("03", "INST", "50")]):
        e = "hwclm:NW%d#1" % i
        facts += [(e, "service_from", "2047-" + mo + "-01"), (e, "paid_delta", amt),
                  (e, "hw_claim_id", "NW%d" % i), (e, "claim_form", fm)]
    sl.admit_rows(conn, "f4-data", facts, "2099-01-02T00:00:00Z", origin="observed")
    r_ctrl = sl.plan(conn, {
        "measures": ["paid_amount"], "dimensions": ["service_month"],
        "filters": {"service_year": "2047"},
        "nested": {"grain": ["claim_form"], "aggregation": "avg"},
    }, record=False)
    check("C78 F4 control: plain nested avg without window still answers",
          r_ctrl["status"] == "answered" and [x["paid_amount"] for x in r_ctrl["rows"]] == [20.0, 40.0, 35.0])
    r_nw = sl.plan(conn, {
        "measures": ["paid_amount"], "dimensions": ["service_month"],
        "filters": {"service_year": "2047"},
        "nested": {"grain": ["claim_form"], "aggregation": "avg"},
        "window": {"order": "service_month", "partition": ["claim_form"], "frame": "running"},
    }, record=False)
    check("C78 F4: nested + window is refused by name instead of averaging inner running totals",
          r_nw["status"] == "refused: nested with window is not supported yet")


def t36_c78_f3_timeseries_inclusive_end():
    """C78 F3: build_timeseries uses inclusive valid_to >= month_start matching covers_month()."""
    conn, _ = fresh()
    sl.admit_rows(conn, "f3-day1", [
        ("member:DAY1", "plan_code", "HMO-ADV", "2024-01-01", "2024-03-01"),
    ], "2099-01-02T00:00:00Z", origin="observed")
    sl.build_timeseries(conn, "member", "2099-01-03T00:00:00Z")
    q_ts = {"measures": ["member_months"], "dimensions": ["coverage_month"], "filters": {"coverage_month": "2024-03"}}
    r_s0 = sl.plan(conn, dict(q_ts, force_surface="surface:tall"), record=False)
    r_ts = sl.plan(conn, dict(q_ts, force_surface="surface:timeseries_member"), record=False, _witness=True)
    check("C78 F3: 1st-of-month valid_to counted identically on S0 and timeseries_member",
          r_s0["status"] == "answered" and r_ts["status"] == "answered" and r_s0["rows"] == r_ts["rows"])
    # Control: 2024-04 must NOT count a member ending 2024-03-01 on either surface.
    q_apr = {"measures": ["member_months"], "dimensions": ["coverage_month"], "filters": {"coverage_month": "2024-04"}}
    r_s0_apr = sl.plan(conn, dict(q_apr, force_surface="surface:tall"), record=False)
    r_ts_apr = sl.plan(conn, dict(q_apr, force_surface="surface:timeseries_member"), record=False, _witness=True)
    check("C78 F3 control: following month matches S0 and excludes ended span",
          r_s0_apr["rows"] == r_ts_apr["rows"])


def t36_c78_f1_cross_kind_measures():
    """C78 F1: measures in one plan() call must share one entity_kind; cross-kind measures refuse at Q2."""
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    sl.admit_rows(conn, "f1-dict", [
        ("term:member_age", "meaning", "member age"), ("term:member_age", "type", "integer"),
        ("term:member_age", "unit", "years"), ("term:member_age", "owner", "c78"),
        ("term:sum_member_age", "meaning", "sum of member ages"), ("term:sum_member_age", "type", "integer"),
        ("term:sum_member_age", "unit", "years"), ("term:sum_member_age", "grain", "member"),
        ("term:sum_member_age", "period_anchor", "member_age"), ("term:sum_member_age", "owner", "c78"),
    ], at)
    sl.admit_rows(conn, "f1-field", [
        ("field:sum_member_age", "label", "Sum member age"), ("field:sum_member_age", "role", "measure"),
        ("field:sum_member_age", "entity_kind", "member"), ("field:sum_member_age", "source_attr", "member_age"),
        ("field:sum_member_age", "transform", "none"), ("field:sum_member_age", "aggregation", "sum"),
        ("field:sum_member_age", "additivity", "additive"), ("field:sum_member_age", "sensitivity", "internal"),
    ], at)
    sl.admit_rows(conn, "f1-data", [
        ("member:C78M1", "member_age", "50"), ("member:C78M1", "plan_code", "C78PLAN"),
        ("hwclm:C78C1#1", "hw_claim_id", "C78C1"), ("hwclm:C78C1#1", "member_key", "member:C78M1"),
        ("hwclm:C78C1#1", "paid_delta", "10"), ("hwclm:C78C1#1", "service_from", "2048-01-01"), ("hwclm:C78C1#1", "claim_form", "PROF"),
        ("hwclm:C78C2#1", "hw_claim_id", "C78C2"), ("hwclm:C78C2#1", "member_key", "member:C78M1"),
        ("hwclm:C78C2#1", "paid_delta", "20"), ("hwclm:C78C2#1", "service_from", "2048-01-02"), ("hwclm:C78C2#1", "claim_form", "PROF"),
        ("hwclm:C78C3#1", "hw_claim_id", "C78C3"), ("hwclm:C78C3#1", "member_key", "member:C78M1"),
        ("hwclm:C78C3#1", "paid_delta", "30"), ("hwclm:C78C3#1", "service_from", "2048-01-03"), ("hwclm:C78C3#1", "claim_form", "PROF"),
        ("hwclm:C78C4#1", "hw_claim_id", "C78C4"), ("hwclm:C78C4#1", "member_key", "member:C78M1"),
        ("hwclm:C78C4#1", "paid_delta", "40"), ("hwclm:C78C4#1", "service_from", "2048-01-04"), ("hwclm:C78C4#1", "claim_form", "PROF"),
    ], "2099-01-02T00:00:00Z", origin="observed")
    r_alone = sl.plan(conn, {"measures": ["sum_member_age"], "dimensions": ["plan_code"],
                             "filters": {"plan_code": "C78PLAN"}}, record=False)
    check("C78 F1 control: single-kind sum_member_age answers 50.0",
          r_alone["status"] == "answered" and r_alone["rows"] == [{"plan_code": "C78PLAN", "sum_member_age": 50.0}])
    r_same = sl.plan(conn, {"measures": ["paid_amount", "claim_count"], "dimensions": ["plan_code"],
                            "filters": {"plan_code": "C78PLAN"}}, record=False)
    check("C78 F1 control: two hwclm measures answer together",
          r_same["status"] == "answered" and r_same["rows"] == [{"plan_code": "C78PLAN", "paid_amount": 100.0, "claim_count": 4}])
    for order in (["paid_amount", "sum_member_age"], ["sum_member_age", "paid_amount"]):
        r_cross = sl.plan(conn, {"measures": order, "dimensions": ["plan_code"],
                                 "filters": {"plan_code": "C78PLAN"}}, record=False)
        q2_detail = " ".join(s.get("detail", "") for s in r_cross["steps"] if s.get("joint") == "Q2 admit")
        check("C78 F1: cross-kind measures %s refused at Q2 instead of 4x fan-out" % (order,),
              r_cross["status"] == "refused: measures span multiple entity kinds"
              and "ask separately for each kind, or use stitch() for a ratio" in q2_detail)
    # Missing entity_kind on a measure must refuse cleanly as incomplete measure (no TypeError in sort), both orders.
    sl.admit_rows(conn, "f1-no-kind", [
        ("term:sum_member_age_nokind", "meaning", "sum of member ages without entity_kind"),
        ("term:sum_member_age_nokind", "type", "integer"), ("term:sum_member_age_nokind", "unit", "years"),
        ("term:sum_member_age_nokind", "grain", "member"), ("term:sum_member_age_nokind", "period_anchor", "member_age"),
        ("term:sum_member_age_nokind", "owner", "c78"),
        ("field:sum_member_age_nokind", "label", "Sum member age no kind"),
        ("field:sum_member_age_nokind", "role", "measure"), ("field:sum_member_age_nokind", "source_attr", "member_age"),
        ("field:sum_member_age_nokind", "transform", "none"), ("field:sum_member_age_nokind", "aggregation", "sum"),
        ("field:sum_member_age_nokind", "additivity", "additive"), ("field:sum_member_age_nokind", "sensitivity", "internal"),
    ], "2099-01-03T00:00:00Z")
    for order in (["paid_amount", "sum_member_age_nokind"], ["sum_member_age_nokind", "paid_amount"]):
        r_nk = sl.plan(conn, {"measures": order}, record=False)
        q2_nk = " ".join(s.get("detail", "") for s in r_nk["steps"] if s.get("joint") == "Q2 admit")
        check("C78 F1: missing entity_kind %s refuses cleanly at Q2 as incomplete measure" % (order,),
              r_nk["status"] == "refused: incomplete measure" and "entity kind" in q2_nk)


def t36_empty_distinct():
    fields = {"ids": {"aggregation": "count_distinct", "additivity": "non_additive"},
              "amount": {"aggregation": "sum", "additivity": "additive"}}
    for items in ([], [{"ids": None, "amount": None, "_loc_key": "A"}]):
        for compute in (sl._compute_semi_additive, sl._compute_locality, sl._compute_percentiles):
            for order in (["ids", "amount"], ["amount", "ids"]):
                check("no observations %s %s" % (compute.__name__, order),
                      compute(items, [], order, fields) == [{"ids": 0, "amount": None}])


def t36_c08_mart_audience_boundary_hardening():
    """C08 / PR 950 second-round boundary hardening (antigravity-derpy):
      1A. Kind-scoped _mart_attrs: publishing hwclm.status_flag must not allow filtering unpublished member.status_flag.
      1B. Unpublished join_from isolation: a mart publishing only claim_count|plan_code refuses direct provider_key
          and via(~member_key/provider_key), while still allowing legitimate via() traversals between published kinds.
      2.  Historical anyattr(): resolves attributes as of known_at/valid_on using approved terms only, closing audience
          and mart bypasses on superseded/retracted restricted attributes.
      3A. Proposed-field gate: an unapproved proposed field must never grant keyset, trace, object_page or document
          read access to raw store values; approving the field unlocks it cleanly.
      3B. Mixed sensitivity (public/internal + None): keyset() and _readable() enforce None-is-deny-by-default just
          like _attr_readable().
      4.  stitch() in a mart with role-playing dimensions: 'month' answers when service_month and coverage_month are
          both published, and refuses outside the mart when either is omitted."""
    # --- 1A: cross-kind attribute-name collision ---
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    sl.admit_rows(conn, "c08-1a-dict", [
        ("term:status_flag", "meaning", "shared status attr across kinds"),
        ("term:status_flag", "type", "text"), ("term:status_flag", "owner", "test"),
        ("term:claim_status", "meaning", "claim status"), ("term:claim_status", "type", "text"), ("term:claim_status", "owner", "test"),
        ("term:member_status", "meaning", "member status"), ("term:member_status", "type", "text"), ("term:member_status", "owner", "test"),
    ], at)
    sl.admit_rows(conn, "c08-1a-fields", [
        ("field:claim_status", "label", "Claim status"), ("field:claim_status", "role", "dimension"),
        ("field:claim_status", "entity_kind", "hwclm"), ("field:claim_status", "source_attr", "status_flag"),
        ("field:claim_status", "transform", "none"), ("field:claim_status", "sensitivity", "internal"),
        ("field:member_status", "label", "Member status"), ("field:member_status", "role", "dimension"),
        ("field:member_status", "entity_kind", "member"), ("field:member_status", "source_attr", "status_flag"),
        ("field:member_status", "transform", "none"), ("field:member_status", "sensitivity", "internal"),
    ], at)
    sl.admit_rows(conn, "c08-1a-data", [
        ("member:P008", "status_flag", "VIP"),
        ("hwclm:HW-0502323#1", "status_flag", "OPEN"),
    ], "2099-01-02T00:00:00Z", origin="observed")
    sl.admit_rows(conn, "c08-1a-mart", [("mart:m_claim_status", a, v) for a, v in (
        ("mart_subject", "claims with claim_status only, not member_status"),
        ("mart_fields", "claim_count|claim_status|plan_code"),
        ("mart_surfaces", "surface:tall"),
    )], "2099-01-02T00:00:00Z")
    r_1a_bad = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_claim_status",
                              "keyset": {"kind": "member", "expr": "status_flag = VIP"}}, record=False)
    check("1A: unpublished member.status_flag refused even when hwclm.status_flag is published",
          r_1a_bad["status"] == "refused: outside the mart")
    r_1a_ok = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_claim_status",
                             "keyset": {"kind": "member", "expr": "via(~member_key/status_flag) = OPEN"}}, record=False)
    check("1A positive: via(~member_key/status_flag) reading published hwclm.status_flag is allowed",
          r_1a_ok["status"] == "answered" and bool(r_1a_ok["rows"]))

    # --- 1B: unpublished join_from isolation ---
    conn, _ = fresh()
    sl.admit_rows(conn, "c08-1b-mart", [("mart:m_claims_plans", a, v) for a, v in (
        ("mart_subject", "claims and member plans only; no provider or practice fields"),
        ("mart_fields", "claim_count|plan_code|claim_form"),
        ("mart_surfaces", "surface:tall"),
    )], demo.SURFACES_AT)
    r_1b_direct = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_claims_plans",
                                 "keyset": {"kind": "hwclm", "expr": "provider_key = provider:9000104037"}}, record=False)
    check("1B: direct unpublished join_from (provider_key) refused outside the mart",
          r_1b_direct["status"] == "refused: outside the mart")
    r_1b_via = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_claims_plans",
                              "keyset": {"kind": "member", "expr": "via(~member_key/provider_key)"}}, record=False)
    check("1B: leaf-less via() crossing to unpublished provider kind refused outside the mart",
          r_1b_via["status"] == "refused: outside the mart")
    r_1b_ok_leaf = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_claims_plans",
                                  "keyset": {"kind": "member", "expr": "via(~member_key/claim_form) = PROF"}}, record=False)
    check("1B positive: via(~member_key/claim_form) across published kinds is allowed",
          r_1b_ok_leaf["status"] == "answered" and bool(r_1b_ok_leaf["rows"]))
    r_1b_ok_bare = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_claims_plans",
                                  "keyset": {"kind": "member", "expr": "via(~member_key)"}}, record=False)
    check("1B positive: leaf-less via(~member_key) ending at published kind hwclm is allowed",
          r_1b_ok_bare["status"] == "answered" and bool(r_1b_ok_bare["rows"]))

    # --- 2: historical/superseded anyattr() audience & mart gate ---
    conn, _ = fresh()
    sl.admit_rows(conn, "c08-2-dict", [
        ("term:secret_dt", "meaning", "restricted secret date"), ("term:secret_dt", "type", "text"),
        ("term:secret_dt", "unit", "SECRET_TAG"), ("term:secret_dt", "owner", "test"),
        ("term:secret_field", "meaning", "restricted secret field"), ("term:secret_field", "type", "text"), ("term:secret_field", "owner", "test"),
    ], "2099-01-01T00:00:00Z")
    sl.admit_rows(conn, "c08-2-field", [
        ("field:secret_field", "label", "Secret"), ("field:secret_field", "role", "dimension"),
        ("field:secret_field", "entity_kind", "member"), ("field:secret_field", "source_attr", "secret_dt"),
        ("field:secret_field", "transform", "none"), ("field:secret_field", "sensitivity", "restricted"),
    ], "2099-01-01T00:00:00Z")
    sl.admit_rows(conn, "c08-2-data", [("member:P008", "secret_dt", "2024-01-01")], "2099-02-01T00:00:00Z", origin="observed")
    # The mart must already exist at the February audience check.
    sl.admit_rows(conn, "c08-2-marts", [
        ("mart:m_hist_unpub", "mart_subject", "no secret field"),
        ("mart:m_hist_unpub", "mart_fields", "claim_count|plan_code|sex"),
        ("mart:m_hist_unpub", "mart_surfaces", "surface:tall"),
        ("mart:m_hist_unpub", "mart_scope_kind", "member"), ("mart:m_hist_unpub", "mart_scope", "sex = M"),
        ("mart:m_hist_pub", "mart_subject", "publishes secret_field"),
        ("mart:m_hist_pub", "mart_fields", "claim_count|plan_code|sex|secret_field"),
        ("mart:m_hist_pub", "mart_surfaces", "surface:tall"),
        ("mart:m_hist_pub", "mart_scope_kind", "member"), ("mart:m_hist_pub", "mart_scope", "sex = M"),
    ], "2099-02-02T00:00:00Z")
    # Retract/supersede secret_dt at 2099-03-01 so it disappears from current while remaining in store at 2099-02-15
    conn.execute("UPDATE store SET superseded_at = '2099-03-01T00:00:00Z' WHERE entity = 'member:P008' AND attr = 'secret_dt'")
    ks_hist_int = sl.keyset(conn, "sex = M and anyattr(unit=SECRET_TAG)", "member",
                            known_at="2099-02-15T00:00:00Z", audience="internal")
    check("2: historical anyattr() refuses retracted restricted attr for internal audience",
          ks_hist_int["status"] != "ok" and "restricted" in ks_hist_int["status"])
    r_2_int = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_hist_unpub",
                             "known_at": "2099-02-15T00:00:00Z", "audience": "internal",
                             "keyset": {"kind": "member", "expr": "anyattr(unit=SECRET_TAG)"}}, record=False)
    check("2: mart Q1c fails closed on historical restricted anyattr() for internal audience",
          r_2_int["status"].startswith("refused: key set") and "restricted" in r_2_int["status"])
    r_2_res_unpub = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_hist_unpub",
                                   "known_at": "2099-02-15T00:00:00Z", "audience": "restricted",
                                   "keyset": {"kind": "member", "expr": "anyattr(unit=SECRET_TAG)"}}, record=False)
    check("2: mart Q1c refuses historical unpublished anyattr() even for restricted audience",
          r_2_res_unpub["status"] == "refused: outside the mart")
    r_2_res_pub = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_hist_pub",
                                 "known_at": "2099-02-15T00:00:00Z", "audience": "restricted",
                                 "keyset": {"kind": "member", "expr": "anyattr(unit=SECRET_TAG)"}}, record=False)
    check("2 positive: restricted audience in mart publishing secret_field answers historical anyattr()",
          r_2_res_pub["status"] == "answered" and bool(r_2_res_pub["rows"]))

    # --- 2B: historical anyattr() with later dictionary edits (fact constant, term edited or proposed) ---
    conn, _ = fresh()
    def _unit_counts(known_at=None, valid_on=None, units=("OLD", "NEW")):
        return tuple(sl.keyset(conn, "has(sex) and anyattr(unit=%s)" % u, "member",
                               known_at=known_at, valid_on=valid_on, audience="restricted")["count"] for u in units)
    sl.admit_rows(conn, "c08-2b-unit-1", [("term:sex", "unit", "OLD")], "2099-01-01T00:00:00Z")
    check("2B: February and current anyattr() both see (51, 0) before March dictionary edit",
          _unit_counts("2099-02-01T00:00:00Z") == (51, 0) and _unit_counts(None) == (51, 0))
    sl.admit_rows(conn, "c08-2b-unit-2", [("term:sex", "unit", "NEW")], "2099-03-01T00:00:00Z")
    check("2B: March dictionary edit leaves February anyattr() unchanged at (51, 0) while current becomes (0, 51)",
          _unit_counts("2099-02-01T00:00:00Z") == (51, 0) and _unit_counts(None) == (0, 51))
    n_vo = sl.keyset(conn, "has(sex)", "member", valid_on="2024-03-15", audience="restricted")["count"]
    check("2B: valid_on + historical known_at keeps February at (%d, 0) and current at (0, %d)" % (n_vo, n_vo),
          n_vo > 0 and _unit_counts("2099-02-01T00:00:00Z", valid_on="2024-03-15") == (n_vo, 0)
          and _unit_counts(None, valid_on="2024-03-15") == (0, n_vo))
    # Proposed dictionary edit waiting beside approved term row must stay invisible until approved
    sl.admit_rows(conn, "c08-2b-unit-prop", [("term:sex", "unit", "PROP")], "2099-03-15T00:00:00Z",
                  origin="inferred", policy={"name": "prop-only", "auto_approve": ()})
    check("2B: proposed dictionary edit does not match anyattr() before approval",
          _unit_counts(None, units=("OLD", "NEW", "PROP")) == (0, 51, 0)
          and _unit_counts("2099-02-01T00:00:00Z", units=("OLD", "NEW", "PROP")) == (51, 0, 0))
    k.approve(conn, "term:sex", "steward", "dec-2b-unit-prop", "2099-04-01T00:00:00Z", attr="unit")
    check("2B: approving proposed edit updates current to (0, 0, 51) while keeping Feb and Mar snapshots intact",
          _unit_counts("2099-02-01T00:00:00Z", units=("OLD", "NEW", "PROP")) == (51, 0, 0)
          and _unit_counts("2099-03-20T00:00:00Z", units=("OLD", "NEW", "PROP")) == (0, 51, 0)
          and _unit_counts(None, units=("OLD", "NEW", "PROP")) == (0, 0, 51))

    # --- 2C: dictionary edit on a restricted attribute (fact constant) enforces audience & mart at known_at ---
    conn, _ = fresh()
    sl.admit_rows(conn, "c08-2c-dict", [
        ("term:secret_dt", "meaning", "restricted secret date"), ("term:secret_dt", "type", "text"),
        ("term:secret_dt", "unit", "HIST_TAG"), ("term:secret_dt", "owner", "test"),
        ("term:secret_field", "meaning", "restricted secret field"), ("term:secret_field", "type", "text"), ("term:secret_field", "owner", "test"),
    ], "2099-01-01T00:00:00Z")
    sl.admit_rows(conn, "c08-2c-field", [
        ("field:secret_field", "label", "Secret"), ("field:secret_field", "role", "dimension"),
        ("field:secret_field", "entity_kind", "member"), ("field:secret_field", "source_attr", "secret_dt"),
        ("field:secret_field", "transform", "none"), ("field:secret_field", "sensitivity", "restricted"),
    ], "2099-01-01T00:00:00Z")
    sl.admit_rows(conn, "c08-2c-data", [("member:P008", "secret_dt", "2024-01-01")], "2099-02-01T00:00:00Z", origin="observed")
    # The mart must already exist at the February audience check.
    sl.admit_rows(conn, "c08-2c-marts", [
        ("mart:m_2c_unpub", "mart_subject", "no secret field"),
        ("mart:m_2c_unpub", "mart_fields", "claim_count|plan_code|sex"),
        ("mart:m_2c_unpub", "mart_surfaces", "surface:tall"),
        ("mart:m_2c_unpub", "mart_scope_kind", "member"), ("mart:m_2c_unpub", "mart_scope", "sex = M"),
        ("mart:m_2c_pub", "mart_subject", "publishes secret_field"),
        ("mart:m_2c_pub", "mart_fields", "claim_count|plan_code|sex|secret_field"),
        ("mart:m_2c_pub", "mart_surfaces", "surface:tall"),
        ("mart:m_2c_pub", "mart_scope_kind", "member"), ("mart:m_2c_pub", "mart_scope", "sex = M"),
    ], "2099-02-02T00:00:00Z")
    sl.admit_rows(conn, "c08-2c-edit", [("term:secret_dt", "unit", "CUR_TAG")], "2099-03-01T00:00:00Z")
    ks_2c_feb_old = sl.keyset(conn, "sex = M and anyattr(unit=HIST_TAG)", "member",
                              known_at="2099-02-15T00:00:00Z", audience="internal")
    check("2C: historical anyattr(HIST_TAG) refuses restricted attr for internal even after March edit to CUR_TAG",
          ks_2c_feb_old["status"] != "ok" and "restricted" in ks_2c_feb_old["status"])
    ks_2c_feb_new = sl.keyset(conn, "sex = M and anyattr(unit=CUR_TAG)", "member",
                              known_at="2099-02-15T00:00:00Z", audience="internal")
    check("2C: historical anyattr(CUR_TAG) does not see March edit in February (0 matches, not restricted)",
          ks_2c_feb_new["status"] == "ok" and ks_2c_feb_new["count"] == 0)
    r_2c_unpub = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_2c_unpub",
                                "known_at": "2099-02-15T00:00:00Z", "audience": "restricted",
                                "keyset": {"kind": "member", "expr": "anyattr(unit=HIST_TAG)"}}, record=False)
    check("2C: historical mart Q1c refuses unpublished attr matched by superseded HIST_TAG",
          r_2c_unpub["status"] == "refused: outside the mart")
    r_2c_pub = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_2c_pub",
                              "known_at": "2099-02-15T00:00:00Z", "audience": "restricted",
                              "keyset": {"kind": "member", "expr": "anyattr(unit=HIST_TAG)"}}, record=False)
    check("2C positive: historical mart publishing secret_field answers anyattr(HIST_TAG) for restricted audience",
          r_2c_pub["status"] == "answered" and bool(r_2c_pub["rows"]))
    ks_2c_cur_new = sl.keyset(conn, "sex = M and anyattr(unit=CUR_TAG)", "member", audience="internal")
    ks_2c_cur_old = sl.keyset(conn, "sex = M and anyattr(unit=HIST_TAG)", "member", audience="internal")
    check("2C: current anyattr(CUR_TAG) refuses restricted attr while current anyattr(HIST_TAG) matches 0",
          ks_2c_cur_new["status"] != "ok" and "restricted" in ks_2c_cur_new["status"]
          and ks_2c_cur_old["status"] == "ok" and ks_2c_cur_old["count"] == 0)

    # --- 3A: unapproved proposed field never unlocks raw data values ---
    conn, _ = fresh()
    sl.admit_rows(conn, "c08-3a-dict", [
        ("term:raw_ssn", "meaning", "raw ssn"), ("term:raw_ssn", "type", "text"), ("term:raw_ssn", "owner", "test"),
    ], "2099-01-01T00:00:00Z")
    sl.admit_rows(conn, "c08-3a-data", [("member:P008", "raw_ssn", "123-45-6789")], "2099-01-01T00:00:00Z", origin="observed")
    sl.admit_rows(conn, "c08-3a-prop", [
        ("term:pub_ssn", "meaning", "proposed public ssn"), ("term:pub_ssn", "type", "text"), ("term:pub_ssn", "owner", "ai"),
        ("field:pub_ssn", "label", "SSN"), ("field:pub_ssn", "role", "dimension"),
        ("field:pub_ssn", "entity_kind", "member"), ("field:pub_ssn", "source_attr", "raw_ssn"),
        ("field:pub_ssn", "transform", "none"), ("field:pub_ssn", "sensitivity", "public"),
    ], "2099-01-02T00:00:00Z", origin="inferred", policy={"name": "prop-only", "auto_approve": ()})
    check("3A: proposed public field does not unlock keyset()",
          "deny by default" in sl.keyset(conn, "raw_ssn = 123-45-6789", "member", audience="public")["status"])
    check("3A: proposed public field does not unlock trace()",
          sl.trace(conn, "member:P008", "raw_ssn", audience="public")["status"] == "refused: audience")
    check("3A: proposed public field does not leak value in object_page()",
          "123-45-6789" not in sl.object_page(conn, "member:P008", audience="public"))
    check("3A: proposed public field does not unlock _readable() / document()",
          not sl._readable(conn, "raw_ssn", "member", "public"))
    k.approve(conn, "term:pub_ssn", "steward", "dec-3a-t", "2099-01-03T00:00:00Z")
    k.approve(conn, "field:pub_ssn", "steward", "dec-3a-f", "2099-01-03T00:00:00Z")
    check("3A positive: approving the field unlocks keyset, trace and object_page",
          sl.keyset(conn, "raw_ssn = 123-45-6789", "member", audience="public")["count"] == 1
          and sl.trace(conn, "member:P008", "raw_ssn", audience="public")["found"]
          and "123-45-6789" in sl.object_page(conn, "member:P008", audience="public"))

    # --- 3B: mixed sensitivity (internal + None) denies by default consistently ---
    conn, _ = fresh()
    sl.admit_rows(conn, "c08-3b-nosens", [
        ("term:zip3_nosens", "meaning", "zip3 unclassified"), ("term:zip3_nosens", "type", "text"), ("term:zip3_nosens", "owner", "test"),
        ("field:zip3_nosens", "label", "Zip3 Unclassified"), ("field:zip3_nosens", "role", "dimension"),
        ("field:zip3_nosens", "entity_kind", "member"), ("field:zip3_nosens", "source_attr", "zip3"),
        ("field:zip3_nosens", "transform", "none"),
    ], "2099-01-01T00:00:00Z")
    check("3B: None sensitivity on a second approved field denies keyset() by default",
          "deny by default" in sl.keyset(conn, "zip3 = 022", "member", audience="internal")["status"])
    check("3B: None sensitivity denies _readable() and trace() consistently",
          not sl._readable(conn, "zip3", "member", "internal")
          and sl.trace(conn, "member:P008", "zip3", audience="internal")["status"] == "refused: audience")

    # --- 4: stitch() in a mart with role-playing dimension 'month' ---
    conn, _ = fresh()
    sl.admit_rows(conn, "c08-4-marts", [
        ("mart:pmpm_mo", "mart_subject", "PMPM by month, women only"),
        ("mart:pmpm_mo", "mart_fields", "pmpm|paid_amount|member_months|service_month|coverage_month|plan_code"),
        ("mart:pmpm_mo", "mart_surfaces", "surface:star|surface:obt|surface:timeseries_member|surface:tall"),
        ("mart:pmpm_mo", "mart_scope_kind", "member"), ("mart:pmpm_mo", "mart_scope", "sex = F"),
        ("mart:pmpm_nomo", "mart_subject", "PMPM without month fields"),
        ("mart:pmpm_nomo", "mart_fields", "pmpm|paid_amount|member_months|plan_code"),
        ("mart:pmpm_nomo", "mart_surfaces", "surface:star|surface:obt|surface:timeseries_member|surface:tall"),
        ("mart:pmpm_nomo", "mart_scope_kind", "member"), ("mart:pmpm_nomo", "mart_scope", "sex = F"),
    ], demo.SURFACES_AT)
    r_4_ok = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month", "plan_code"], "mart": "pmpm_mo"}, record=False)
    r_4_ref = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month", "plan_code"],
                             "keyset": {"kind": "member", "expr": "sex = F"}}, record=False)
    check("4: stitch() in a mart resolves role-playing 'month' when both parts' month fields are published",
          r_4_ok["status"] == "answered" and bool(r_4_ok["rows"]) and r_4_ok["rows"] == r_4_ref["rows"])
    r_4_flt = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"],
                             "filters": {"month": "2024-03"}, "mart": "pmpm_mo"}, record=False)
    r_4_flt_ref = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"],
                                 "filters": {"month": "2024-03"},
                                 "keyset": {"kind": "member", "expr": "sex = F"}}, record=False)
    check("4: stitch() in a mart resolves role-playing 'month' in filters too",
          r_4_flt["status"] == "answered" and r_4_flt["rows"] == r_4_flt_ref["rows"])
    r_4_bad = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month", "plan_code"], "mart": "pmpm_nomo"}, record=False)
    check("4: stitch() in a mart refuses role-playing 'month' when month fields are not published",
          r_4_bad["status"] == "refused: outside the mart")
    r_4_unreadable = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["birth_year"], "mart": "pmpm_mo",
                                    "audience": "internal"}, record=False)
    r_4_unknown = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["no_such_dim"], "mart": "pmpm_mo",
                                 "audience": "internal"}, record=False)
    check("4: stitch() in a mart does not leak restricted field existence vs unknown name",
          r_4_unreadable["status"] == r_4_unknown["status"] and r_4_unreadable["status"].startswith("refused"))


def t78_units():
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    rows = []
    for i, value in enumerate(("0.001201", "0.001301", "0.001401")):
        e = "hwclm:FTE%d#1" % i
        rows.extend([(e, "service_from", "2040-01-01"), (e, "paid_delta", value), (e, "claim_form", "PROF")])
    sl.admit_rows(conn, "fte-facts", rows, at, origin="observed")
    q = dict(measures=["paid_amount"], filters={"service_month": "2040-01"}, dimensions=["claim_form", "bill_kind"])
    check("currency rounds at output", sl.plan(conn, q)["rows"][0]["paid_amount"] == 0)
    sl.admit_rows(conn, "fte-unit", [("term:paid_amount", "unit", "FTE")], at)
    r = sl.plan(conn, dict(q, shape="tree"))
    check("fractional sum", r["rows"][0]["paid_amount"] == 0.003903)
    check("fractional graph", [n["weight"] for n in r["graph"]["nodes"]] == [0.003903] * 2)
    for op in ("avg", "percentile"):
        changes = [("field:paid_amount", "aggregation", op), ("field:paid_amount", "additivity", "non_additive")]
        if op == "percentile":
            changes.append(("field:paid_amount", "percentile_of", "50"))
        sl.admit_rows(conn, "fte-" + op, changes, at)
        check("fractional " + op, sl.plan(conn, q)["rows"][0]["paid_amount"] == 0.001301)


def t78_states():
    """CL-C78-STATES: literal '(ungrouped)', '(conflict)', and '(held)' stay data (escaped once at the API edge),
    typed state blobs pass through every transform untouched, and two approved dimval parents produce '(conflict)'."""
    import sqlite3
    base, _ = fresh()
    base.commit()
    at = "2099-01-01T00:00:00Z"

    # Helper: add a left3 field on specialty and date-level fields on a dated provider attr for P5
    c = k.connect(real_clock=False)
    base.backup(c)
    sl.admit_rows(c, "st-model", [
        ("term:eff_date", "meaning", "Effective date"), ("term:eff_date", "type", "date"),
        ("term:eff_date", "owner", "test"),
        ("term:specialty_left3", "meaning", "Specialty 3-char prefix"), ("term:specialty_left3", "type", "text"),
        ("term:specialty_left3", "owner", "test"),
        ("field:specialty_left3", "label", "Specialty left3"), ("field:specialty_left3", "role", "dimension"),
        ("field:specialty_left3", "entity_kind", "provider"), ("field:specialty_left3", "source_attr", "specialty"),
        ("field:specialty_left3", "transform", "left3"), ("field:specialty_left3", "sensitivity", "internal"),
    ] + [
        row for lv in ("day", "week", "month", "quarter", "year") for row in (
            ("term:eff_" + lv, "meaning", "Effective " + lv), ("term:eff_" + lv, "type", "text"),
            ("term:eff_" + lv, "owner", "test"),
            ("field:eff_" + lv, "label", "Effective " + lv), ("field:eff_" + lv, "role", "dimension"),
            ("field:eff_" + lv, "entity_kind", "provider"), ("field:eff_" + lv, "source_attr", "eff_date"),
            ("field:eff_" + lv, "transform", lv), ("field:eff_" + lv, "sensitivity", "internal"),
        )
    ], at)

    # P1/P2/P8: literal '(ungrouped)' mapped to 'Named group' beside unmapped leaf 'Dermatology' and 'Cardiology'
    sl.admit_rows(c, "st-ungrouped", [
        ("dimval:specialty/literal-spec", "dim_field", "specialty"),
        ("dimval:specialty/literal-spec", "dim_value", "LiteralSpec"),
        ("dimval:specialty/literal-spec", "parent_value", "(ungrouped)"),
        ("dimval:specialty_subgroup/literal-ungrouped", "dim_field", "specialty_subgroup"),
        ("dimval:specialty_subgroup/literal-ungrouped", "dim_value", "(ungrouped)"),
        ("dimval:specialty_subgroup/literal-ungrouped", "parent_value", "Named group"),
        ("provider:P_LIT", "specialty", "LiteralSpec"),
        ("provider:P_UNM", "specialty", "Dermatology"),
        ("provider:P_CRD", "specialty", "Cardiology"),
        ("hwclm:ST1#1", "service_from", "2040-01-15"), ("hwclm:ST1#1", "paid_delta", "3"), ("hwclm:ST1#1", "provider_key", "provider:P_LIT"),
        ("hwclm:ST2#1", "service_from", "2040-01-15"), ("hwclm:ST2#1", "paid_delta", "17"), ("hwclm:ST2#1", "provider_key", "provider:P_UNM"),
        ("hwclm:ST3#1", "service_from", "2040-01-15"), ("hwclm:ST3#1", "paid_delta", "5"), ("hwclm:ST3#1", "provider_key", "provider:P_CRD"),
    ], at, origin="observed")
    f_jan = {"service_month": "2040-01"}
    r_sub = sl.plan(c, dict(measures=["paid_amount"], dimensions=["specialty_subgroup"], filters=f_jan), record=False)
    by_sub = {r["specialty_subgroup"]: r["paid_amount"] for r in r_sub["rows"]}
    check("P2: 1-hop literal '(ungrouped)' stays separate from unmapped state",
          by_sub == {"\\(ungrouped)": 3.0, "(ungrouped)": 17.0, "Medical specialties": 5.0})
    r_sub_lit = sl.plan(c, dict(measures=["paid_amount"], dimensions=[],
                                filters={**f_jan, "specialty_subgroup": "\\(ungrouped)"}), record=False)
    r_sub_st = sl.plan(c, dict(measures=["paid_amount"], dimensions=[],
                               filters={**f_jan, "specialty_subgroup": "(ungrouped)"}), record=False)
    check("P2: escaped filter selects literal '(ungrouped)' ($3) and state filter selects unmapped ($17)",
          r_sub_lit["rows"] == [{"paid_amount": 3.0}] and r_sub_st["rows"] == [{"paid_amount": 17.0}])

    r_grp = sl.plan(c, dict(measures=["paid_amount"], dimensions=["specialty_group"], filters=f_jan), record=False)
    by_grp = {r["specialty_group"]: r["paid_amount"] for r in r_grp["rows"]}
    check("P1: unmapped leaf never inherits literal '(ungrouped)' grandparent",
          by_grp == {"Named group": 3.0, "(ungrouped)": 17.0, "Clinicians": 5.0})
    r_tree = sl.plan(c, dict(measures=["paid_amount"], dimensions=["specialty_group", "specialty_subgroup"],
                             filters=f_jan, shape="tree"), record=False)
    check("P8: shape='tree' has no spurious conflict between literal and state '(ungrouped)'",
          r_tree["status"] == "answered" and not r_tree.get("graph", {}).get("conflicts"))

    # P5 & P7: overlapping-span '(conflict)' untouched by every transform, and literal '(conflict)' stays data
    at = _admit_layered(c, "st-conflict", [
        ("provider:P_CONF", "specialty", "Cardiology", "2040-01-01", "2040-12-31"),
        ("provider:P_CONF", "specialty", "Dermatology", "2040-02-01", "2040-12-31"),
        ("provider:P_CONF", "eff_date", "2040-02-10", "2040-01-01", "2040-12-31"),
        ("provider:P_CONF", "eff_date", "2040-02-20", "2040-02-01", "2040-12-31"),
        ("provider:P_LITCONF", "specialty", "(conflict)"),
        ("hwclm:ST4#1", "service_from", "2040-02-15"), ("hwclm:ST4#1", "paid_delta", "13"), ("hwclm:ST4#1", "provider_key", "provider:P_CONF"),
        ("hwclm:ST5#1", "service_from", "2040-02-15"), ("hwclm:ST5#1", "paid_delta", "7"), ("hwclm:ST5#1", "provider_key", "provider:P_LITCONF"),
    ], at, origin="observed")   # overlapping spans arrive in successive batches (kernel v0.3.7, break 7)
    f_feb = {"service_month": "2040-02"}
    r_c7 = sl.plan(c, dict(measures=["paid_amount"], dimensions=["specialty"], filters=f_feb), record=False)
    check("P7: literal '(conflict)' ($7) stays distinct from overlapping-span '(conflict)' ($13)",
          {r["specialty"]: r["paid_amount"] for r in r_c7["rows"]} == {"\\(conflict)": 7.0, "(conflict)": 13.0})
    r_c7_lit = sl.plan(c, dict(measures=["paid_amount"], dimensions=[], filters={**f_feb, "specialty": "\\(conflict)"}), record=False)
    r_c7_st = sl.plan(c, dict(measures=["paid_amount"], dimensions=[], filters={**f_feb, "specialty": "(conflict)"}), record=False)
    check("P7: escaped filter selects literal '(conflict)' ($7) and state filter selects conflict ($13)",
          r_c7_lit["rows"] == [{"paid_amount": 7.0}] and r_c7_st["rows"] == [{"paid_amount": 13.0}])
    r_l3 = sl.plan(c, dict(measures=["paid_amount"], dimensions=["specialty_left3"], filters=f_feb), record=False)
    check("P5: left3 transforms literal '(conflict)' to '(co' ($7) while genuine conflict stays '(conflict)' ($13)",
          {r["specialty_left3"]: r["paid_amount"] for r in r_l3["rows"]} == {"(co": 7.0, "(conflict)": 13.0})
    for dim in ("specialty_subgroup", "specialty_group"):
        r_p = sl.plan(c, dict(measures=["paid_amount"], dimensions=[dim],
                              filters={**f_feb, dim: "(conflict)"}), record=False)
        check("P5: parent transform %s preserves '(conflict)' ($13)" % dim,
              r_p["rows"] == [{dim: "(conflict)", "paid_amount": 13.0}])
    for lv in ("day", "week", "month", "quarter", "year"):
        dim = "eff_" + lv
        r_d = sl.plan(c, dict(measures=["paid_amount"], dimensions=[dim],
                              filters={**f_feb, dim: "(conflict)"}), record=False)
        check("P5: calendar transform %s preserves '(conflict)' ($13)" % dim,
              r_d["rows"] == [{dim: "(conflict)", "paid_amount": 13.0}])

    # P6: two approved dimval parents for one (dim_field, dim_value) produce '(conflict)', never a silent pick
    sl.admit_rows(c, "st-dup-parent", [
        ("dimval:specialty/dual-a", "dim_field", "specialty"),
        ("dimval:specialty/dual-a", "dim_value", "DualCode"),
        ("dimval:specialty/dual-a", "parent_value", "Primary care"),
        ("dimval:specialty/dual-b", "dim_field", "specialty"),
        ("dimval:specialty/dual-b", "dim_value", "DualCode"),
        ("dimval:specialty/dual-b", "parent_value", "Surgical specialties"),
        ("provider:P_DUAL", "specialty", "DualCode"),
        ("hwclm:ST6#1", "service_from", "2040-03-15"), ("hwclm:ST6#1", "paid_delta", "50"), ("hwclm:ST6#1", "provider_key", "provider:P_DUAL"),
    ], at, origin="observed")
    f_mar = {"service_month": "2040-03"}
    for dim in ("specialty_subgroup", "specialty_group"):
        r_dup = sl.plan(c, dict(measures=["paid_amount"], dimensions=[dim], filters=f_mar), record=False)
        check("P6: two approved dimval parents yield '(conflict)' on " + dim,
              r_dup["rows"] == [{dim: "(conflict)", "paid_amount": 50.0}])

    # Literal '(held)' stays data and transforms normally while genuinely held stays '(held)'
    sl.admit_rows(c, "st-held-lit", [
        ("provider:P_LITHELD", "specialty", "(held)"),
        ("hwclm:ST7#1", "service_from", "2040-04-15"), ("hwclm:ST7#1", "paid_delta", "11"), ("hwclm:ST7#1", "provider_key", "provider:P_LITHELD"),
        ("hwclm:ST8#1", "service_from", "2040-04-15"), ("hwclm:ST8#1", "paid_delta", "19"), ("hwclm:ST8#1", "provider_key", "provider:P_REALHELD"),
    ], at, origin="observed")
    c.execute("INSERT INTO holds (batch_id, source_row, entity, attr, value, code, reason, held_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
              ("st-held-lit", "r1", "provider:P_REALHELD", "specialty", "Cardiology", "C4", "test hold", at))
    f_apr = {"service_month": "2040-04"}
    r_h = sl.plan(c, dict(measures=["paid_amount"], dimensions=["specialty"], filters=f_apr), record=False)
    check("literal '(held)' ($11) stays separate from held state ($19)",
          {r["specialty"]: r["paid_amount"] for r in r_h["rows"]} == {"\\(held)": 11.0, "(held)": 19.0})
    r_hl3 = sl.plan(c, dict(measures=["paid_amount"], dimensions=["specialty_left3"], filters=f_apr), record=False)
    check("left3 transforms literal '(held)' to '(he' ($11) while held state stays '(held)' ($19)",
          {r["specialty_left3"]: r["paid_amount"] for r in r_hl3["rows"]} == {"(he": 11.0, "(held)": 19.0})

    # Literal backslash-prefixed value escapes once on output and unescapes once on filter
    sl.admit_rows(c, "st-bs", [
        ("provider:P_BS", "specialty", "\\(ungrouped)"),
        ("hwclm:ST9#1", "service_from", "2040-05-15"), ("hwclm:ST9#1", "paid_delta", "23"), ("hwclm:ST9#1", "provider_key", "provider:P_BS"),
    ], at, origin="observed")
    f_may = {"service_month": "2040-05"}
    r_bs = sl.plan(c, dict(measures=["paid_amount"], dimensions=["specialty"], filters=f_may), record=False)
    check("literal '\\(ungrouped)' escapes once on output",
          r_bs["rows"] == [{"specialty": "\\\\(ungrouped)", "paid_amount": 23.0}])
    r_bsf = sl.plan(c, dict(measures=["paid_amount"], dimensions=[], filters={**f_may, "specialty": "\\\\(ungrouped)"}), record=False)
    check("escaped filter selects literal '\\(ungrouped)'", r_bsf["rows"] == [{"paid_amount": 23.0}])

    # OBT agrees with S0 on overlapping-span '(conflict)' vs literal '(conflict)' across transforms
    sl.build_obt(c, "hwclm", demo.OBT_COLUMNS, "service_from", "2099-01-02T00:00:00Z")
    r_obt_s = sl.plan(c, dict(measures=["paid_amount"], dimensions=["specialty"], filters=f_feb, force_surface="surface:obt"),
                      record=False, _witness=True)
    r_obt_l3 = sl.plan(c, dict(measures=["paid_amount"], dimensions=["specialty_left3"], filters=f_feb, force_surface="surface:obt"),
                       record=False, _witness=True)
    check("OBT keeps literal '(conflict)' separate from conflict state on specialty and left3",
          {r["specialty"]: r["paid_amount"] for r in r_obt_s["rows"]} == {"\\(conflict)": 7.0, "(conflict)": 13.0}
          and {r["specialty_left3"]: r["paid_amount"] for r in r_obt_l3["rows"]} == {"(co": 7.0, "(conflict)": 13.0})

    # profile() decodes blob states cleanly without leaking raw bytes
    prof = sl.profile(c)
    for fname in ("specialty_subgroup", "specialty_group"):
        vals = [v["value"] for v in prof["fields"][fname]["values"]]
        check("profile %s emits string labels only (no bytes)" % fname, all(isinstance(v, str) for v in vals))


def t78_labels():
    """CL-C78-LABELS: synthetic_preview, window.order/partition, and offset.field all resolve labels through Q1,
    enforcing the same ambiguity, approval, and audience rules."""
    import sqlite3
    base, _ = fresh()
    base.commit()
    at = "2099-01-01T00:00:00Z"

    # 1. RD-L6: window.order and window.partition resolve display labels and preserve caller's request dict
    c = k.connect(real_clock=False)
    base.backup(c)
    sm_lbl = sl.field(c, "service_month")["label"]
    cf_lbl = sl.field(c, "claim_form")["label"]
    pa_lbl = sl.field(c, "paid_amount")["label"]
    win_canon = dict(measures=["paid_amount"], dimensions=["claim_form", "service_month"],
                     filters={"service_year": "2024"},
                     window={"order": "service_month", "partition": ["claim_form"], "frame": "running"})
    win_lbl_req = dict(measures=[pa_lbl], dimensions=[cf_lbl, sm_lbl],
                       filters={"service_year": "2024"},
                       window={"order": sm_lbl, "partition": [cf_lbl], "frame": "running"})
    win_snap = json.dumps(win_lbl_req, sort_keys=True)
    r_wc = sl.plan(c, win_canon, record=False)
    r_wl = sl.plan(c, win_lbl_req, record=False)
    check("L6 window: display labels match canonical rows",
          r_wl["status"] == "answered" and r_wl["rows"] == r_wc["rows"] and len(r_wl["rows"]) > 0)
    check("L6 window: caller request dict is not mutated",
          json.dumps(win_lbl_req, sort_keys=True) == win_snap)

    # 2. RD-L6: offset.field resolves display labels and preserves caller's request dict
    off_canon = dict(measures=["paid_amount"], dimensions=["claim_form"],
                     filters={"service_month": "2024-03"},
                     offset={"field": "service_month", "lag_months": 1})
    off_lbl_req = dict(measures=[pa_lbl], dimensions=[cf_lbl],
                       filters={sm_lbl: "2024-03"},
                       offset={"field": sm_lbl, "lag_months": 1})
    off_snap = json.dumps(off_lbl_req, sort_keys=True)
    r_oc = sl.plan(c, off_canon, record=False)
    r_ol = sl.plan(c, off_lbl_req, record=False)
    check("L6 offset: display label matches canonical rows and prior",
          r_ol["status"] == "answered" and r_ol["rows"] == r_oc["rows"]
          and r_ol.get("prior_period") == "2024-02")
    check("L6 offset: caller request dict is not mutated",
          json.dumps(off_lbl_req, sort_keys=True) == off_snap)

    # 3. RD-L6: Q1 audience and ambiguity rules apply to window.order/partition and offset.field
    # Restricted field (birth_year) referenced in window.order, window.partition, and offset.field by internal audience
    # (where paid_amount, claim_form, and service_month ARE readable, so only window/offset triggers audience refusal)
    by_lbl = sl.field(c, "birth_year")["label"]
    r_wa = sl.plan(c, dict(measures=["paid_amount"], dimensions=["service_month"], audience="internal",
                           window={"order": by_lbl, "frame": "running"}), record=False)
    r_wp = sl.plan(c, dict(measures=["paid_amount"], dimensions=["service_month"], audience="internal",
                           window={"order": sm_lbl, "partition": [by_lbl], "frame": "running"}), record=False)
    r_oa = sl.plan(c, dict(measures=["paid_amount"], dimensions=[], audience="internal",
                           filters={"service_month": "2024-03"},
                           offset={"field": by_lbl, "lag_months": 1}), record=False)
    check("L6 audience: restricted window.order refused at Q1 audience", r_wa["status"] == "refused: audience")
    check("L6 audience: restricted window.partition refused at Q1 audience", r_wp["status"] == "refused: audience")
    check("L6 audience: restricted offset.field refused at Q1 audience", r_oa["status"] == "refused: audience")

    # Ambiguous label shared by two approved public fields in window.order, window.partition, and offset.field
    sl.admit_rows(c, "l6-ambig", [
        ("term:dup_month", "meaning", "Duplicate month label"), ("term:dup_month", "type", "date"), ("term:dup_month", "owner", "test"),
        ("field:dup_month", "label", sm_lbl), ("field:dup_month", "role", "dimension"),
        ("field:dup_month", "entity_kind", "hwclm"), ("field:dup_month", "source_attr", "service_from"),
        ("field:dup_month", "transform", "month"), ("field:dup_month", "sensitivity", "public"),
        ("term:dup_form", "meaning", "Duplicate form label"), ("term:dup_form", "type", "text"), ("term:dup_form", "owner", "test"),
        ("field:dup_form", "label", cf_lbl), ("field:dup_form", "role", "dimension"),
        ("field:dup_form", "entity_kind", "hwclm"), ("field:dup_form", "source_attr", "claim_form"),
        ("field:dup_form", "transform", "none"), ("field:dup_form", "sensitivity", "public"),
    ], at)
    r_wamb_o = sl.plan(c, dict(measures=["paid_amount"], dimensions=["field:service_month"],
                               window={"order": sm_lbl, "frame": "running"}), record=False)
    r_wamb_p = sl.plan(c, dict(measures=["paid_amount"], dimensions=["field:service_month", "field:claim_form"],
                               window={"order": "field:service_month", "partition": [cf_lbl], "frame": "running"}), record=False)
    r_oamb = sl.plan(c, dict(measures=["paid_amount"], dimensions=[], filters={"field:service_month": "2024-03"},
                             offset={"field": sm_lbl, "lag_months": 1}), record=False)
    check("L6 ambiguity: window.order holds with choices",
          r_wamb_o["status"] == "held: ambiguous name" and set(r_wamb_o.get("choices", [])) == {"dup_month", "service_month"})
    check("L6 ambiguity: window.partition holds with choices",
          r_wamb_p["status"] == "held: ambiguous name" and set(r_wamb_p.get("choices", [])) == {"claim_form", "dup_form"})
    check("L6 ambiguity: offset.field holds with choices",
          r_oamb["status"] == "held: ambiguous name" and set(r_oamb.get("choices", [])) == {"dup_month", "service_month"})

    # Explicit field: IDs still disambiguate window and offset cleanly
    r_wexp = sl.plan(c, dict(measures=["paid_amount"], dimensions=["field:claim_form", "field:service_month"],
                             filters={"service_year": "2024"},
                             window={"order": "field:service_month", "partition": ["field:claim_form"], "frame": "running"}), record=False)
    r_oexp = sl.plan(c, dict(measures=["paid_amount"], dimensions=["field:claim_form"],
                             filters={"field:service_month": "2024-03"},
                             offset={"field": "field:service_month", "lag_months": 1}), record=False)
    check("L6 explicit field: IDs disambiguate window and offset",
          r_wexp["status"] == "answered" and r_wexp["rows"] == r_wc["rows"]
          and r_oexp["status"] == "answered" and r_oexp["rows"] == r_oc["rows"])

    # 4. RD-L5b: synthetic_preview resolves measure and dimension display labels through Q1 (not collapsing to 1)
    c2 = k.connect(real_clock=False)
    base.backup(c2)
    sp = sl.synthetic_preview(c2, {"measures": [pa_lbl], "dimensions": [cf_lbl], "audience": "internal"})
    check("L5b preview: resolves measure and dimension labels with scaled amounts (> 100, not 1)",
          sp["status"] == "synthetic preview"
          and sp["built_from"]["fields"] == ["claim_form", "paid_amount"]
          and len(sp["rows"]) > 0
          and all("paid_amount" in row and row["paid_amount"] > 100 for row in sp["rows"]))
    sp_win_aud = sl.synthetic_preview(c2, {"measures": [pa_lbl], "dimensions": [sm_lbl], "audience": "internal",
                                           "window": {"order": by_lbl, "frame": "running"}})
    check("L5b/L6 preview: restricted window.order refused at Q1 audience without leaking field id",
          sp_win_aud["status"].startswith("synthetic preview refused:")
          and "not readable by 'internal'" in sp_win_aud["status"]
          and sp_win_aud["rows"] == [] and "birth_year" not in sp_win_aud["status"])


def t78_calendar():
    import sqlite3
    source, _ = fresh()
    e = "flag:calendar"
    spans = [(e, "flag_keys", "member:P008", "2025-01-01", "2025-06-01"),
             (e, "flag_keys", "member:P012", "2025-07-01", "2026-01-01")]
    may = []
    for order in (spans, spans[::-1]):
        conn = k.connect(real_clock=False)
        source.backup(conn)
        for i, span in enumerate(order):
            base = [] if i else [(e, "flag_kind", "member"), (e, "flag_sensitivity", "internal")]
            sl.admit_rows(conn, "calendar%d" % i, base + [span], "2099-01-0%dT00:00:00Z" % (i + 1))
        for day, amount in (("2025-05-15", 45002.87), ("2025-06-01", 45002.87), ("2025-07-01", 558.40)):
            q = dict(measures=["paid_amount"], dimensions=[], force_surface="surface:tall",
                     keyset=dict(kind="member", expr="flag(calendar)", valid_on=day))
            r = sl.plan(conn, q)
            check("dated total " + day, r.get("rows") == [{"paid_amount": amount}])
            if day == "2025-05-15":
                may.append(k.receipts(conn, r["receipt"]))
                check("version in receipt", "2025-06-01" in str(may[-1]) and day in str(may[-1]))
        for day in ("2025-06-15", None):
            check("no unique list " + str(day), sl.keyset(conn, "flag(calendar)", "member", valid_on=day)["status"] != "ok")
    check("same May receipt", may[0] == may[1])

    for i, (month, value) in enumerate((("07", 60), ("07", -60), ("10", 80), ("11", -80)), 1):
        ent = "hwclm:NET%d#1" % i
        sl.admit_rows(source, "net%d" % i, [(ent, "service_from", "2025-" + month + "-15"),
                      (ent, "paid_delta", str(value)), (ent, "member_key", "member:P008")],
                      "2026-01-0%dT00:00:00Z" % i, origin="observed")
    for at, gross in ((None, (80, -80, 2)), ("2026-01-02T12:00:00Z", (0, 0, 0))):
        r = sl.plan(source, dict(measures=["pmpm"], dimensions=[], known_at=at,
                    filters={"month": {"op": ">=", "value": "2025-07"}}))
        info = r.get("coverage", {}).get("month", {})
        check("gross unmatched months " + str(at), tuple(info.get("uncovered_numerator_" + key)
              for key in ("positive", "negative", "groups")) == gross)
        check("same governed result", r["rows"] == [{"paid_amount": 0, "member_months": 150, "pmpm": 0}])
        if not at:
            check("gross receipt", "+80" in str(k.receipts(source, r["receipt"])) and "-80" in str(k.receipts(source, r["receipt"])))


def t78_holdfilters():
    conn, _ = fresh()
    rows = []
    for i, day in enumerate(("2046-05-31", "2046-06-01", "2046-06-30", "2046-07-01")):
        e = "hwclm:BOUNDARY%d#1" % i
        rows.extend([(e, "service_from", day), (e, "paid_delta", str(2 ** i)),
                     (e, "bill_kind", "TELE", "2046-06-01", "2046-06-30")])
    sl.admit_rows(conn, "boundaries", rows, "2099-01-01T00:00:00Z", origin="observed")
    for label, expected in (("(held)", 6), ("(not recorded)", 9)):
        q = dict(measures=["paid_amount"], dimensions=[],
                 filters={"service_year": "2046", "bill_kind": label})
        check("filter partitions hold dates " + label, sl.plan(conn, q)["rows"] == [{"paid_amount": expected}])


def t78_history():
    conn, _ = fresh()
    e = "hwclm:EXPIRE#1"
    sl.admit_rows(conn, "expire", [(e, "hw_claim_id", "EXPIRE"),
                  (e, "paid_delta", "42.00", "2040-01-01", "2040-01-31")],
                  "2098-01-01T00:00:00Z", origin="observed")
    for day, value in (("2040-01-31", 42), ("2040-02-01", None)):
        q = dict(measures=["paid_amount"], dimensions=[],
                 keyset=dict(kind="hwclm", expr="hw_claim_id = EXPIRE", valid_on=day))
        r = sl.plan(conn, q)
        check("same key, fact valid on " + day, r["keyset"]["count"] == 1 and r["rows"] == [{"paid_amount": value}])
    m = "mart:history"
    at = "2099-01-01T00:00:00Z"
    sl.admit_rows(conn, "scope", [(m, "mart_fields", "paid_amount|member_months|pmpm|service_month|coverage_month"),
                  (m, "mart_surfaces", "surface:tall"),
                  (m, "mart_scope_kind", "member"), (m, "mart_scope", "sex = F")], at)
    sl.admit_rows(conn, "edit", [(m, "mart_scope", "sex = M")], "2099-02-01T00:00:00Z")
    for measure, month, expected in (("paid_amount", "service_month", 25960.20), ("pmpm", "month", 1180.01)):
        q = dict(measures=[measure], dimensions=[], filters={month: "2025-01"}, mart=m)
        old = sl.plan(conn, dict(q, known_at=at))
        check("historical " + measure, old["rows"][0][measure] == expected and old["mart"]["scope"] == "sex = F")
        check("latest " + measure, sl.plan(conn, q)["mart"]["scope"] == "sex = M")
        check("before mart " + measure, sl.plan(conn, dict(q, known_at=demo.SURFACES_AT))["status"].startswith("refused"))


def t36_c78_fields():
    """CL-C78-FIELDS: unapproved and no-sensitivity fields never resolve in governed queries, never leak names in
    choices or previews or receipts, and never leak ratio existence before the audience check."""
    def _term(name, typ="text", unit=None, grain=None, anchor=None):
        rows = [("term:" + name, "meaning", name), ("term:" + name, "type", typ), ("term:" + name, "owner", "test")]
        if unit:
            rows.append(("term:" + name, "unit", unit))
        if grain:
            rows.append(("term:" + name, "grain", grain))
        if anchor:
            rows.append(("term:" + name, "period_anchor", anchor))
        return rows

    # 1. Proposed field sharing label 'Specialty' must not hijack governed queries or leak in choices (L1a)
    conn, _ = fresh()
    sl.admit_rows(conn, "c78-f-prop-spec", [
        ("field:draft_spec", "label", "Specialty"), ("field:draft_spec", "role", "dimension"),
        ("field:draft_spec", "entity_kind", "provider"), ("field:draft_spec", "source_attr", "specialty"),
        ("field:draft_spec", "transform", "none"), ("field:draft_spec", "sensitivity", "internal"),
    ], "2099-01-01T00:00:00Z", origin="inferred", policy={"name": "prop", "auto_approve": ()})
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["Specialty"]}, record=False)
    check("proposed field sharing label does not hijack governed query",
          r["status"] == "answered" and len(r["rows"]) > 0 and "draft_spec" not in str(r.get("choices", "")))

    # 2. Proposed no-sensitivity and approved no-sensitivity fields must not hijack public queries or leak (L1b, L2)
    sl.admit_rows(conn, "c78-f-pub-paid", _term("paid_pub", "decimal", "USD", "claim", "service_from")
                  + _term("unclassified_form") + [
        ("field:paid_pub", "label", "Public Paid"), ("field:paid_pub", "role", "measure"),
        ("field:paid_pub", "entity_kind", "hwclm"), ("field:paid_pub", "source_attr", "paid_delta"),
        ("field:paid_pub", "aggregation", "sum"), ("field:paid_pub", "additivity", "additive"),
        ("field:paid_pub", "sensitivity", "public"),
        ("field:claim_form", "sensitivity", "public"),
        ("field:unclassified_form", "label", "Claim form"), ("field:unclassified_form", "role", "dimension"),
        ("field:unclassified_form", "entity_kind", "hwclm"), ("field:unclassified_form", "source_attr", "claim_form"),
        ("field:unclassified_form", "transform", "none"),
    ], "2099-01-02T00:00:00Z")
    sl.admit_rows(conn, "c78-f-prop-nosens", [
        ("field:secret_draft_form", "label", "Claim form"), ("field:secret_draft_form", "role", "dimension"),
        ("field:secret_draft_form", "entity_kind", "hwclm"), ("field:secret_draft_form", "source_attr", "claim_form"),
        ("field:secret_draft_form", "transform", "none"),
    ], "2099-01-03T00:00:00Z", origin="inferred", policy={"name": "prop", "auto_approve": ()})
    r_pub = sl.plan(conn, {"measures": ["paid_pub"], "dimensions": ["Claim form"], "audience": "public"}, record=False)
    check("no-sensitivity approved and proposed fields do not hijack public query or leak in choices",
          r_pub["status"] == "answered" and len(r_pub["rows"]) == 2
          and "unclassified_form" not in str(r_pub) and "secret_draft_form" not in str(r_pub))
    r_uncl = sl.plan(conn, {"measures": ["paid_pub"], "dimensions": ["unclassified_form"], "audience": "public"}, record=False)
    check("direct query on approved no-sensitivity field refuses deny-by-default without choices leak",
          r_uncl["status"] == "refused: unresolved sensitivity" and not r_uncl.get("choices"))
    r_prop_ns = sl.plan(conn, {"measures": ["paid_pub"], "dimensions": ["secret_draft_form"], "audience": "public"}, record=False)
    check("direct query on proposed no-sensitivity field refuses deny-by-default without choices leak",
          r_prop_ns["status"] in ("refused: unresolved sensitivity", "refused: audience") and not r_prop_ns.get("choices"))

    # 3. Ambiguous label holds ONLY approved readable fields in choices (zero leaks of restricted/no-sens/proposed)
    sl.admit_rows(conn, "c78-f-ambig", _term("pub_a") + _term("pub_b") + _term("sec_c") + _term("nosens_d") + [
        ("field:pub_a", "label", "Shared Dim"), ("field:pub_a", "role", "dimension"),
        ("field:pub_a", "entity_kind", "hwclm"), ("field:pub_a", "source_attr", "claim_form"),
        ("field:pub_a", "transform", "none"), ("field:pub_a", "sensitivity", "public"),
        ("field:pub_b", "label", "Shared Dim"), ("field:pub_b", "role", "dimension"),
        ("field:pub_b", "entity_kind", "hwclm"), ("field:pub_b", "source_attr", "bill_kind"),
        ("field:pub_b", "transform", "none"), ("field:pub_b", "sensitivity", "public"),
        ("field:sec_c", "label", "Shared Dim"), ("field:sec_c", "role", "dimension"),
        ("field:sec_c", "entity_kind", "hwclm"), ("field:sec_c", "source_attr", "claim_form"),
        ("field:sec_c", "transform", "none"), ("field:sec_c", "sensitivity", "restricted"),
        ("field:nosens_d", "label", "Shared Dim"), ("field:nosens_d", "role", "dimension"),
        ("field:nosens_d", "entity_kind", "hwclm"), ("field:nosens_d", "source_attr", "claim_form"),
        ("field:nosens_d", "transform", "none"),
    ], "2099-01-04T00:00:00Z")
    sl.admit_rows(conn, "c78-f-ambig-prop", [
        ("field:prop_e", "label", "Shared Dim"), ("field:prop_e", "role", "dimension"),
        ("field:prop_e", "entity_kind", "hwclm"), ("field:prop_e", "source_attr", "claim_form"),
        ("field:prop_e", "transform", "none"), ("field:prop_e", "sensitivity", "public"),
        ("field:prop_sec", "label", "Prop Secret"), ("field:prop_sec", "role", "dimension"),
        ("field:prop_sec", "entity_kind", "hwclm"), ("field:prop_sec", "source_attr", "claim_form"),
        ("field:prop_sec", "transform", "none"), ("field:prop_sec", "sensitivity", "restricted"),
        ("field:pub_id_collide", "label", "Hidden ID"), ("field:pub_id_collide", "role", "dimension"),
        ("field:pub_id_collide", "entity_kind", "hwclm"), ("field:pub_id_collide", "source_attr", "claim_form"),
        ("field:pub_id_collide", "transform", "none"), ("field:pub_id_collide", "sensitivity", "restricted"),
    ], "2099-01-05T00:00:00Z", origin="inferred", policy={"name": "prop", "auto_approve": ()})
    sl.admit_rows(conn, "c78-f-id-lbl", _term("pub_lbl_ok") + [
        ("field:pub_lbl_ok", "label", "pub_id_collide"), ("field:pub_lbl_ok", "role", "dimension"),
        ("field:pub_lbl_ok", "entity_kind", "hwclm"), ("field:pub_lbl_ok", "source_attr", "claim_form"),
        ("field:pub_lbl_ok", "transform", "none"), ("field:pub_lbl_ok", "sensitivity", "public"),
    ], "2099-01-06T00:00:00Z")
    r_amb = sl.plan(conn, {"measures": ["paid_pub"], "dimensions": ["Shared Dim"], "audience": "public"}, record=False)
    check("ambiguous choices list only approved readable fields",
          r_amb["status"] == "held: ambiguous name" and sorted(r_amb.get("choices", [])) == ["pub_a", "pub_b"]
          and all(x not in str(r_amb["steps"]) for x in ("sec_c", "nosens_d", "prop_e")))
    r_psec = sl.plan(conn, {"measures": ["paid_pub"], "dimensions": ["Prop Secret"], "audience": "public"}, record=False)
    check("proposed restricted field asked by public refuses audience before unapproved definition",
          r_psec["status"] == "refused: audience")
    r_idcol = sl.plan(conn, {"measures": ["paid_pub"], "dimensions": ["pub_id_collide"], "audience": "public"}, record=False)
    check("proposed/restricted exact field ID does not shadow approved public label match",
          r_idcol["status"] == "answered" and r_idcol["fields"] == ["paid_pub", "pub_lbl_ok"])

    # 4. Pre-Q1 ratio dispatch: restricted non-ratio sharing label with public ratio + no ratio existence leak (L3a, L3b)
    conn2, _ = fresh()
    sl.admit_rows(conn2, "c78-f-ratio-lbl", _term("secret_cost", "decimal", "USD", "claim", "service_from")
                  + _term("pmpm_sec", "decimal", "USD per member-month", "month", "service_from") + [
        ("field:pmpm", "sensitivity", "public"), ("field:pmpm", "label", "Health Cost"),
        ("field:paid_amount", "sensitivity", "public"), ("field:member_months", "sensitivity", "public"),
        ("field:secret_cost", "label", "Health Cost"), ("field:secret_cost", "role", "measure"),
        ("field:secret_cost", "entity_kind", "hwclm"), ("field:secret_cost", "source_attr", "paid_delta"),
        ("field:secret_cost", "aggregation", "sum"), ("field:secret_cost", "additivity", "additive"),
        ("field:secret_cost", "sensitivity", "restricted"),
        ("field:pmpm_sec", "label", "Secret PMPM"), ("field:pmpm_sec", "role", "measure"),
        ("field:pmpm_sec", "aggregation", "ratio"), ("field:pmpm_sec", "ratio_of", "paid_amount|member_months"),
        ("field:pmpm_sec", "additivity", "non_additive"), ("field:pmpm_sec", "sensitivity", "restricted"),
    ], "2099-01-01T00:00:00Z")
    r_l3a = sl.plan(conn2, {"measures": ["Health Cost"], "dimensions": [], "audience": "public"}, record=False)
    check("restricted non-ratio sharing label with public ratio still stitches public ratio",
          r_l3a["status"] == "answered" and r_l3a["rows"] and r_l3a["rows"][0]["pmpm"] == 312.94)
    r_l3b_win = sl.plan(conn2, {"measures": ["pmpm_sec"], "dimensions": ["month"], "audience": "public",
                                "window": {"order": "month", "op": "running_sum"}}, record=False)
    r_l3b_two = sl.plan(conn2, {"measures": ["pmpm_sec", "paid_amount"], "dimensions": [], "audience": "public"}, record=False)
    r_l3b_two2 = sl.plan(conn2, {"measures": ["paid_amount", "pmpm_sec"], "dimensions": [], "audience": "public"}, record=False)
    check("restricted ratio refuses audience before window or multi-measure ratio checks",
          r_l3b_win["status"] == "refused: audience"
          and r_l3b_two["status"] == "refused: audience"
          and r_l3b_two2["status"] == "refused: audience")

    # 5. stitch(): restricted/proposed field:month must not brick role_play='month' (L4a); hidden ratio parts never leak in Q1 (P18)
    conn3, _ = fresh()
    sl.admit_rows(conn3, "c78-f-stitch", _term("month")
                  + _term("secret_mm", "integer", "member-month", "member-month", "coverage_month")
                  + _term("pub_ratio_sec", "decimal", "USD per member-month", "month", "service_from") + [
        ("field:month", "label", "Secret Month"), ("field:month", "role", "dimension"),
        ("field:month", "entity_kind", "hwclm"), ("field:month", "source_attr", "service_from"),
        ("field:month", "transform", "month"), ("field:month", "sensitivity", "restricted"),
        ("field:secret_mm", "label", "Secret MM"), ("field:secret_mm", "role", "measure"),
        ("field:secret_mm", "entity_kind", "member"), ("field:secret_mm", "source_attr", "@month"),
        ("field:secret_mm", "aggregation", "count"), ("field:secret_mm", "additivity", "semi_additive"),
        ("field:secret_mm", "sensitivity", "restricted"),
        ("field:pub_ratio_sec", "label", "Public Ratio Over Secret"), ("field:pub_ratio_sec", "role", "measure"),
        ("field:pub_ratio_sec", "aggregation", "ratio"), ("field:pub_ratio_sec", "ratio_of", "paid_amount|secret_mm"),
        ("field:pub_ratio_sec", "additivity", "non_additive"), ("field:pub_ratio_sec", "sensitivity", "public"),
        ("field:paid_amount", "sensitivity", "public"),
    ], "2099-01-01T00:00:00Z")
    r_l4a = sl.plan(conn3, {"measures": ["pmpm"], "dimensions": ["month"], "audience": "internal"}, record=False)
    check("restricted field:month does not brick pmpm by role_play 'month' for internal",
          r_l4a["status"] == "answered" and len(r_l4a["rows"]) > 0)
    r_p18 = sl.plan(conn3, {"measures": ["pub_ratio_sec"], "dimensions": [], "audience": "public"})
    rcpt_p18 = list(k.receipts(conn3, r_p18["receipt"])) if r_p18.get("receipt") else []
    check("public ratio over restricted part refuses before leaking component names in Q1 or receipts",
          r_p18["status"] == "refused: audience"
          and "secret_mm" not in str(r_p18["steps"]) and "secret_mm" not in str(rcpt_p18))

    # 6. synthetic_preview() resolves audience-filtered dimensions and measure labels without leaks (L5a, L5b)
    conn4, _ = fresh()
    sl.admit_rows(conn4, "c78-f-prev", _term("a_secret_form") + [
        ("field:claim_form", "sensitivity", "public"), ("field:claim_form", "label", "Form Shared"),
        ("field:paid_amount", "sensitivity", "public"),
        ("field:a_secret_form", "label", "Form Shared"), ("field:a_secret_form", "role", "dimension"),
        ("field:a_secret_form", "entity_kind", "hwclm"), ("field:a_secret_form", "source_attr", "claim_form"),
        ("field:a_secret_form", "transform", "none"), ("field:a_secret_form", "sensitivity", "restricted"),
    ], "2099-01-01T00:00:00Z")
    sp = sl.synthetic_preview(conn4, {"measures": ["Paid amount (settled)"], "dimensions": ["Form Shared"], "audience": "public"})
    check("synthetic_preview does not leak restricted field name and resolves measure label",
          sp["status"] == "synthetic preview" and len(sp["rows"]) > 0
          and "a_secret_form" not in str(sp) and "claim_form" in sp["built_from"]["fields"])

    # 7. keyset() flag: vis_attrs ignores unapproved proposed sem_fields (P20)
    conn5, _ = fresh()
    sl.admit_rows(conn5, "c78-f-flag-setup", [
        ("kind:widget", "label", "Widget"),
        ("term:w_int", "meaning", "internal tag"), ("term:w_int", "type", "text"), ("term:w_int", "owner", "test"),
        ("term:w_pub", "meaning", "public tag"), ("term:w_pub", "type", "text"), ("term:w_pub", "owner", "test"),
        ("field:w_int", "label", "W Int"), ("field:w_int", "role", "dimension"),
        ("field:w_int", "entity_kind", "widget"), ("field:w_int", "source_attr", "w_int"),
        ("field:w_int", "transform", "none"), ("field:w_int", "sensitivity", "internal"),
        ("widget:1", "w_int", "alpha"), ("widget:1", "w_pub", "beta"),
        ("flag:w1", "flag_label", "W1"), ("flag:w1", "flag_kind", "widget"),
        ("flag:w1", "flag_sensitivity", "public"), ("flag:w1", "flag_keys", "widget:1"),
    ], "2099-01-01T00:00:00Z")
    sl.admit_rows(conn5, "c78-f-flag-prop", [
        ("field:w_pub_prop", "label", "W Pub"), ("field:w_pub_prop", "role", "dimension"),
        ("field:w_pub_prop", "entity_kind", "widget"), ("field:w_pub_prop", "source_attr", "w_pub"),
        ("field:w_pub_prop", "transform", "none"), ("field:w_pub_prop", "sensitivity", "public"),
    ], "2099-01-02T00:00:00Z", origin="inferred", policy={"name": "prop", "auto_approve": ()})
    r_p20 = sl.keyset(conn5, "flag(w1)", "widget", audience="public")
    check("flag visibility validation ignores unapproved proposed sem_fields",
          r_p20["status"] != "ok")

    # 8. Q1c mart never leaks restricted mart_scope expression in out['mart'] or receipts before refusal (P30)
    conn6, _ = fresh()
    sl.admit_rows(conn6, "c78-f-mart-scope", [
        ("field:paid_amount", "sensitivity", "public"), ("field:member_months", "sensitivity", "public"),
        ("field:pmpm", "sensitivity", "public"),
        ("mart:pub_scoped", "mart_subject", "Public view"),
        ("mart:pub_scoped", "mart_fields", "paid_amount|member_months|pmpm"),
        ("mart:pub_scoped", "mart_surfaces", "surface:tall|surface:timeseries_member"),
        ("mart:pub_scoped", "mart_scope_kind", "member"),
        ("mart:pub_scoped", "mart_scope", "birth_date < 1960-01-01"),
    ], "2099-01-01T00:00:00Z")
    r_m_plan = sl.plan(conn6, {"measures": ["paid_amount"], "dimensions": [], "mart": "pub_scoped", "audience": "public"})
    rcpt_m_plan = list(k.receipts(conn6, r_m_plan["receipt"])) if r_m_plan.get("receipt") else []
    r_m_stitch = sl.plan(conn6, {"measures": ["pmpm"], "dimensions": [], "mart": "pub_scoped", "audience": "public"})
    rcpt_m_stitch = list(k.receipts(conn6, r_m_stitch["receipt"])) if r_m_stitch.get("receipt") else []
    check("Q1c mart refuses before leaking restricted mart_scope in plan() and stitch()",
          r_m_plan["status"].startswith("refused") and "birth_date" not in str(r_m_plan.get("mart", ""))
          and "birth_date" not in str(r_m_plan["steps"]) and "birth_date" not in str(rcpt_m_plan)
          and r_m_stitch["status"].startswith("refused") and "birth_date" not in str(r_m_stitch.get("mart", ""))
          and "birth_date" not in str(r_m_stitch["steps"]) and "birth_date" not in str(rcpt_m_stitch))


def _admit_layered(conn, batch, rows, learned_at, origin="supplied"):
    """Admit rows whose dated values overlap on purpose. Since kernel v0.3.7 one batch holds overlapping periods with
    different values as a conflict (cold read, break 7), so the overlaps these tests probe arrive the way they do in
    practice: in successive batches, one second apart. Each batch keeps every row that doesn't overlap another of
    its own; the semantic layer's own conflict checks see the same store as before."""
    layers = []
    for r in rows:
        ent, attr, value = r[0], r[1], r[2]
        a_from, a_to = (r[3] if len(r) > 3 else None) or "", (r[4] if len(r) > 4 else None) or "9999-12-31"
        for layer in layers:
            if not any(o[0] == ent and o[1] == attr and o[2] != value
                       and (o[3] if len(o) > 3 and o[3] else "") <= a_to
                       and a_from <= ((o[4] if len(o) > 4 else None) or "9999-12-31") for o in layer):
                layer.append(r)
                break
        else:
            layers.append([r])
    base = learned_at[:-3]
    for i, layer in enumerate(layers):
        sl.admit_rows(conn, batch if i == 0 else "%s-layer%d" % (batch, i), layer, "%s%02dZ" % (base, int(learned_at[-3:-1]) + i),
                      origin=origin)
    return "%s%02dZ" % (base, int(learned_at[-3:-1]) + len(layers) - 1)   # the last batch's time


def t78_keyset_followup():
    conn, _ = fresh()
    sl.admit_rows(conn, "numeric-control", [("hwclm:decimal", "paid_delta", "64.00")],
                  "2099-01-01T00:00:00Z")
    for expr in ("paid_delta in (64)", "paid_delta = 64", "not not paid_delta in (64)"):
        r = sl.key_filter(conn, "hwclm", expr)
        check("decimal spelling matches " + expr, "hwclm:decimal" in r["keys"])
    for value in ("abc", ["64", "abc"], {"cmp": "<", "value": "abc"}):
        r = sl.key_filter(conn, "hwclm", [{"attribute": "paid_delta", "value": value}])
        check("form refuses nonnumeric literal", "numeric" in r["status"] and "count" not in r)


def t78_fields_followup():
    conn, _ = fresh()
    q = dict(measures=["pmpm"], dimensions=["month"])
    baseline = sl.plan(conn, q)["rows"]
    sl.admit_rows(conn, "hidden-month", [("field:month", "sensitivity", "restricted"),
                  ("field:month", "role", "dimension"), ("field:month", "label", "month")],
                  "2099-01-01T00:00:00Z")
    check("hidden month leaves ratio unchanged", sl.plan(conn, q).get("rows") == baseline)
    sl.admit_rows(conn, "hidden-ratio", [("field:pmpm", "sensitivity", "restricted")],
                  "2099-01-02T00:00:00Z")
    for extra in ({"window": {"frame": "running"}}, {"measures": ["pmpm", "paid_amount"]}):
        req = dict(q, **extra)
        r = sl.plan(conn, req)
        check("ratio denied before shape diagnostic", r["status"] == "refused: audience"
              and "ratio" not in str(r["steps"]).lower())


def t36_c78_ratios():
    """CL-C78-RATIOS: truthful blank/zero-denominator stitched ratio receipts, non-currency precision/reciprocal,
    stock PMPM uncovered mass coverage diagnostics, stitch hardening (11 defects), and dated forward/reverse links."""
    def _term(name, typ="decimal", unit=None, grain=None, anchor=None):
        rows = [("term:" + name, "meaning", name), ("term:" + name, "type", typ), ("term:" + name, "owner", "test")]
        if unit:
            rows.append(("term:" + name, "unit", unit))
        if grain:
            rows.append(("term:" + name, "grain", grain))
        if anchor:
            rows.append(("term:" + name, "period_anchor", anchor))
        return rows

    # 1. Missing-ratio receipts (CPMM + non-sum numerator), zero denominator, overlap, grouped vs ungrouped CPMM
    conn, _ = fresh()
    sl.admit_rows(conn, "c78-r-defs",
                  _term("cpmm", "decimal", "claims per member-month", "month", "service_from")
                  + _term("avg_paid_m", "decimal", "USD", "claim", "service_from")
                  + _term("avg_paid_pm", "decimal", "USD per member-month", "month", "service_from")
                  + _term("allowed_amt", "decimal", "USD", "claim", "service_from")
                  + _term("allowed_sum", "decimal", "USD", "claim", "service_from")
                  + _term("paid_to_allowed", "decimal", "ratio", "claim", "service_from")
                  + _term("mm_per_usd", "decimal", "member months per USD", "month", "service_from")
                  + _term("missing_part_ratio", "decimal", "ratio", "month", "service_from")
                  + _term("nested_ratio", "decimal", "ratio", "month", "service_from")
                  + _term("ratio_non_at", "decimal", "ratio", "claim", "service_from")
                  + _term("secret_mm", "integer", "member-month", "member-month", "coverage_month")
                  + _term("pub_ratio_sec", "decimal", "USD per member-month", "month", "service_from")
                  + [
        ("field:cpmm", "label", "Claims per member-month"), ("field:cpmm", "role", "measure"),
        ("field:cpmm", "aggregation", "ratio"), ("field:cpmm", "ratio_of", "claim_count|member_months"),
        ("field:cpmm", "additivity", "non_additive"), ("field:cpmm", "sensitivity", "internal"),
        ("field:avg_paid_m", "label", "Avg paid"), ("field:avg_paid_m", "role", "measure"),
        ("field:avg_paid_m", "entity_kind", "hwclm"), ("field:avg_paid_m", "source_attr", "paid_delta"),
        ("field:avg_paid_m", "aggregation", "avg"), ("field:avg_paid_m", "additivity", "non_additive"),
        ("field:avg_paid_m", "sensitivity", "internal"),
        ("field:avg_paid_pm", "label", "Avg paid per MM"), ("field:avg_paid_pm", "role", "measure"),
        ("field:avg_paid_pm", "aggregation", "ratio"), ("field:avg_paid_pm", "ratio_of", "avg_paid_m|member_months"),
        ("field:avg_paid_pm", "additivity", "non_additive"), ("field:avg_paid_pm", "sensitivity", "internal"),
        ("field:allowed_sum", "label", "Allowed sum"), ("field:allowed_sum", "role", "measure"),
        ("field:allowed_sum", "entity_kind", "hwclm"), ("field:allowed_sum", "source_attr", "allowed_amt"),
        ("field:allowed_sum", "aggregation", "sum"), ("field:allowed_sum", "additivity", "additive"),
        ("field:allowed_sum", "sensitivity", "internal"),
        ("field:paid_to_allowed", "label", "Paid to allowed"), ("field:paid_to_allowed", "role", "measure"),
        ("field:paid_to_allowed", "aggregation", "ratio"), ("field:paid_to_allowed", "ratio_of", "paid_amount|allowed_sum"),
        ("field:paid_to_allowed", "additivity", "non_additive"), ("field:paid_to_allowed", "sensitivity", "internal"),
        ("field:mm_per_usd", "label", "Member months per USD"), ("field:mm_per_usd", "role", "measure"),
        ("field:mm_per_usd", "aggregation", "ratio"), ("field:mm_per_usd", "ratio_of", "member_months|paid_amount"),
        ("field:mm_per_usd", "additivity", "non_additive"), ("field:mm_per_usd", "sensitivity", "internal"),
        ("field:missing_part_ratio", "label", "Missing part ratio"), ("field:missing_part_ratio", "role", "measure"),
        ("field:missing_part_ratio", "aggregation", "ratio"), ("field:missing_part_ratio", "ratio_of", "no_such_num|member_months"),
        ("field:missing_part_ratio", "additivity", "non_additive"), ("field:missing_part_ratio", "sensitivity", "internal"),
        ("field:nested_ratio", "label", "Nested ratio"), ("field:nested_ratio", "role", "measure"),
        ("field:nested_ratio", "aggregation", "ratio"), ("field:nested_ratio", "ratio_of", "pmpm|member_months"),
        ("field:nested_ratio", "additivity", "non_additive"), ("field:nested_ratio", "sensitivity", "internal"),
        ("field:ratio_non_at", "label", "Ratio non at"), ("field:ratio_non_at", "role", "measure"),
        ("field:ratio_non_at", "entity_kind", "hwclm"), ("field:ratio_non_at", "source_attr", "paid_delta"),
        ("field:ratio_non_at", "aggregation", "ratio"), ("field:ratio_non_at", "ratio_of", "paid_amount|allowed_sum"),
        ("field:ratio_non_at", "additivity", "non_additive"), ("field:ratio_non_at", "sensitivity", "internal"),
        ("field:secret_mm", "label", "Secret MM"), ("field:secret_mm", "role", "measure"),
        ("field:secret_mm", "entity_kind", "member"), ("field:secret_mm", "source_attr", "@month"),
        ("field:secret_mm", "aggregation", "count"), ("field:secret_mm", "additivity", "semi_additive"),
        ("field:secret_mm", "sensitivity", "restricted"),
        ("field:pub_ratio_sec", "label", "Public over secret"), ("field:pub_ratio_sec", "role", "measure"),
        ("field:pub_ratio_sec", "aggregation", "ratio"), ("field:pub_ratio_sec", "ratio_of", "paid_amount|secret_mm"),
        ("field:pub_ratio_sec", "additivity", "non_additive"), ("field:pub_ratio_sec", "sensitivity", "public"),
        ("field:paid_amount", "sensitivity", "public"),
        # Zero-denominator claim (2035-01) and null-numerator + zero-denominator claim (2035-02)
        ("hwclm:ZDEN1#1", "hw_claim_id", "ZDEN1"), ("hwclm:ZDEN1#1", "service_from", "2035-01-15"),
        ("hwclm:ZDEN1#1", "paid_delta", "100.00"), ("hwclm:ZDEN1#1", "allowed_amt", "0.00"),
        ("hwclm:ZDEN2#1", "hw_claim_id", "ZDEN2"), ("hwclm:ZDEN2#1", "service_from", "2035-02-15"),
        ("hwclm:ZDEN2#1", "allowed_amt", "0.00"),
    ], "2099-01-01T00:00:00Z")

    # Missing-ratio: CPMM in 2025-08 (0 claims, 50 MM) must blame claim_count, not member_months
    r_cpmm_aug = sl.plan(conn, {"measures": ["cpmm"], "dimensions": ["month"], "filters": {"month": "2025-08"}})
    s3_cpmm = [s["detail"] for s in r_cpmm_aug["steps"] if s["joint"] == "S3 stitch"][0]
    rcpt_cpmm = [r[4] for r in k.receipts(conn, r_cpmm_aug["receipt"]) if r[1] == "S3 stitch"][0]
    check("CPMM Aug 2025 blames claim_count, not member_months, in steps and persisted receipt",
          r_cpmm_aug["rows"] == [{"month": "2025-08", "claim_count": None, "member_months": 50, "cpmm": None}]
          and "1 with no claim_count" in s3_cpmm and "0 with no member_months" in s3_cpmm and s3_cpmm == rcpt_cpmm)

    # P08: non-sum numerator (avg) also blames numerator, not denominator
    r_avg_aug = sl.plan(conn, {"measures": ["avg_paid_pm"], "dimensions": ["month"], "filters": {"month": "2025-08"}})
    s3_avg = [s["detail"] for s in r_avg_aug["steps"] if s["joint"] == "S3 stitch"][0]
    check("non-sum numerator (avg) blames numerator, not denominator",
          "1 with no avg_paid_m" in s3_avg and "0 with no member_months" in s3_avg)

    # P09 & P10: zero denominator returns "undefined (denominator 0)", never blank, and preserves numerator gap
    r_zden = sl.plan(conn, {"measures": ["paid_to_allowed"], "dimensions": ["service_month"],
                            "filters": {"service_month": "2035-01"}})
    s3_zden = [s["detail"] for s in r_zden["steps"] if s["joint"] == "S3 stitch"][0]
    check("zero denominator returns 'undefined (denominator 0)' instead of blank",
          r_zden["rows"] and r_zden["rows"][0]["paid_to_allowed"] == "undefined (denominator 0)"
          and "1 undefined (denominator 0)" in s3_zden and "0 with no allowed_sum" in s3_zden)

    r_zboth = sl.plan(conn, {"measures": ["paid_to_allowed"], "dimensions": ["service_month"],
                             "filters": {"service_month": "2035-02"}})
    s3_zboth = [s["detail"] for s in r_zboth["steps"] if s["joint"] == "S3 stitch"][0]
    check("null numerator + zero denominator preserves both causes in S3",
          r_zboth["rows"] and r_zboth["rows"][0]["paid_to_allowed"] == "undefined (denominator 0)"
          and "1 with no paid_amount" in s3_zboth and "1 undefined (denominator 0)" in s3_zboth)

    # P11: grouped vs ungrouped count_distinct ratio consistency on empty claim slice (2025-08)
    r_cpmm_u = sl.plan(conn, {"measures": ["cpmm"], "dimensions": [], "filters": {"month": "2025-08"}}, record=False)
    check("ungrouped CPMM on empty claim slice matches grouped blank semantics",
          r_cpmm_u["rows"] and r_cpmm_u["rows"][0]["cpmm"] is None)

    # Reciprocal & P12: non-currency ratios preserve precision while USD PMPM stays 2dp cents
    r_inv = sl.plan(conn, {"measures": ["mm_per_usd"], "dimensions": ["month"]}, record=False)
    r_pmpm_mo = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month"]}, record=False)
    inv_2501 = [x for x in r_inv["rows"] if x["month"] == "2025-01"][0]["mm_per_usd"]
    pmpm_2501 = [x for x in r_pmpm_mo["rows"] if x["month"] == "2025-01"][0]["pmpm"]
    from decimal import Decimal
    nonzero_inv = sum(1 for x in r_inv["rows"] if isinstance(x["mm_per_usd"], (int, float, Decimal)) and x["mm_per_usd"] > 0)
    check("reciprocal mm_per_usd preserves all 18 positive rates and scales Jan 2025 to 1.26 while PMPM stays 790.90",
          nonzero_inv == 18 and inv_2501 is not None and round(Decimal(str(inv_2501)) * 1000, 2) == Decimal("1.26") and pmpm_2501 == 790.90)

    # Stock PMPM coverage beside rate (150 uncovered MM + $108 uncovered paid) vs 3 explicit $0 claims control
    conn_tot, _ = fresh()
    r_tot = sl.plan(conn_tot, {"measures": ["pmpm"], "dimensions": []})
    rcpt_tot = [r[4] for r in k.receipts(conn_tot, r_tot["receipt"]) if r[1] == "S3 stitch"][0]
    cov = r_tot.get("coverage") or {}
    check("stock ungrouped PMPM keeps 312.94 and reports 150 uncovered member-months and $108 uncovered paid",
          r_tot["rows"] and r_tot["rows"][0]["pmpm"] == 312.94
          and cov.get("month", {}).get("uncovered_denominator") == 150
          and cov.get("plan_code", {}).get("uncovered_numerator") == 108.0
          and "150" in rcpt_tot and "108.0" in rcpt_tot)

    # Control: 3 explicit $0 claims in Jul-Sep 2025 turn month uncovered MM from 150 -> 0 and change S3 receipt
    conn_z, _ = fresh()
    sl.admit_rows(conn_z, "c78-r-zero-claims", [
        (f"hwclm:Z{i}#1", a, v) for i, dt in [(7, "2025-07-01"), (8, "2025-08-01"), (9, "2025-09-01")]
        for a, v in [("hw_claim_id", f"Z{i}"), ("service_from", dt), ("paid_delta", "0.00"), ("claim_form", "PROF")]
    ], "2099-01-01T00:00:00Z")
    r_tot_z = sl.plan(conn_z, {"measures": ["pmpm"], "dimensions": []})
    rcpt_tot_z = [r[4] for r in k.receipts(conn_z, r_tot_z["receipt"]) if r[1] == "S3 stitch"][0]
    check("3 explicit $0 claims reduce month uncovered member-months to 0 and distinguish persisted S3 receipt",
          r_tot_z["rows"][0]["pmpm"] == 312.94
          and (r_tot_z.get("coverage") or {}).get("month", {}).get("uncovered_denominator") == 0
          and rcpt_tot_z != rcpt_tot)

    # Alias and qualified-ID dimension spellings preserve PMPM coverage diagnostics
    plan_res = {d: sl.plan(conn_tot, {"measures": ["pmpm"], "dimensions": [d]}, record=False)
                for d in ("plan_code", "field:plan_code", "Plan")}
    plan_vals = {d: [(row[d], row["paid_amount"], row["member_months"], row["pmpm"]) for row in r["rows"]]
                 for d, r in plan_res.items()}
    base_plan_cov = plan_res["plan_code"].get("coverage") or {}
    check("PMPM coverage matches across plan_code, field:plan_code, and Plan spellings",
          all(r["status"] == "answered" for r in plan_res.values())
          and plan_vals["field:plan_code"] == plan_vals["plan_code"]
          and plan_vals["Plan"] == plan_vals["plan_code"]
          and "plan_code" not in base_plan_cov
          and base_plan_cov.get("month_x_plan_code", {}).get("status") == "checked"
          and base_plan_cov.get("month_x_plan_code", {}).get("uncovered_denominator") == 150
          and base_plan_cov.get("month_x_plan_code", {}).get("uncovered_numerator") == 108.0
          and plan_res["field:plan_code"].get("coverage") == base_plan_cov
          and plan_res["Plan"].get("coverage") == base_plan_cov)

    month_res = {d: sl.plan(conn_tot, {"measures": ["pmpm"], "dimensions": [d]}, record=False)
                 for d in ("month", "Month")}
    month_vals = {d: [(row[d], row["paid_amount"], row["member_months"], row["pmpm"]) for row in r["rows"]]
                  for d, r in month_res.items()}
    base_month_cov = month_res["month"].get("coverage") or {}
    check("PMPM coverage matches across month and Month role-play spellings",
          all(r["status"] == "answered" for r in month_res.values())
          and month_vals["Month"] == month_vals["month"]
          and "month" not in base_month_cov
          and base_month_cov.get("month_x_plan_code", {}).get("status") == "checked"
          and base_month_cov.get("month_x_plan_code", {}).get("uncovered_denominator") == 150
          and base_month_cov.get("month_x_plan_code", {}).get("uncovered_numerator") == 108.0
          and month_res["Month"].get("coverage") == base_month_cov)

    # P15, P16b, P17, P18, P19: stitch hardening
    check("direct stitch refuses window and offset",
          sl.stitch(conn, {"measures": ["pmpm"], "dimensions": ["month"],
                           "window": {"order": "month", "op": "running_sum"}}, record=False)["status"].startswith("refused")
          and sl.stitch(conn, {"measures": ["pmpm"], "dimensions": ["month"],
                               "offset": {"field": "month", "lag_months": 1}}, record=False)["status"].startswith("refused"))
    check("ratio at measures[1] routes to stitch refusal instead of bogus COUNT(DISTINCT)",
          sl.plan(conn, {"measures": ["paid_amount", "ratio_non_at"], "dimensions": ["service_month"],
                         "filters": {"service_month": "2024-01"}}, record=False)["status"] == "refused: a ratio is asked on its own")
    check("missing field in ratio_of refuses cleanly instead of TypeError",
          sl.plan(conn, {"measures": ["missing_part_ratio"], "dimensions": []}, record=False)["status"] == "refused: incomplete measure")
    r_p18 = sl.plan(conn, {"measures": ["pub_ratio_sec"], "dimensions": [], "audience": "public"})
    rcpt_p18 = list(k.receipts(conn, r_p18["receipt"])) if r_p18.get("receipt") else []
    check("public ratio over restricted part refuses before leaking component names",
          r_p18["status"] == "refused: audience" and "secret_mm" not in str(r_p18["steps"]) and "secret_mm" not in str(rcpt_p18))
    check("ungrouped ratio-of-ratio refuses cleanly",
          sl.plan(conn, {"measures": ["nested_ratio"], "dimensions": []}, record=False)["status"].startswith("refused"))

    # Sentinel-bucket cross-join guard: unrelated members in '(conflict)' never emit a governed ratio
    conn_s, _ = fresh()
    _admit_layered(conn_s, "c78-r-sentinel", [
        ("member:S1", "sex", "F", "2025-06-01", "2025-06-30"),
        ("member:S1", "sex", "M", "2025-06-02", "2025-06-30"),
        ("member:S2", "sex", "F", "2025-06-01", "2025-06-30"),
        ("member:S2", "sex", "M", "2025-06-02", "2025-06-30"),
        ("member:S2", "plan_code", "HMO-ADV", "2025-06-01", "2025-06-30"),
        ("hwclm:SC1#1", "hw_claim_id", "SC1"), ("hwclm:SC1#1", "member_key", "member:S1"),
        ("hwclm:SC1#1", "service_from", "2025-06-15"), ("hwclm:SC1#1", "paid_delta", "900.00"),
    ], "2099-01-01T00:00:00Z")
    r_sent = sl.plan(conn_s, {"measures": ["pmpm"], "dimensions": ["sex"], "filters": {"month": "2025-06"},
                              "force_surface": "surface:tall"}, record=False)
    conf_rows = [x for x in r_sent["rows"] if x.get("sex") == "(conflict)"]
    check("sentinel '(conflict)' bucket does not silently compute a ratio across unrelated members",
          bool(conf_rows) and conf_rows[0]["paid_amount"] == 900.0 and conf_rows[0]["member_months"] == 1
          and conf_rows[0]["pmpm"] is None)

    # 2. Dated links (reverse 1:N, forward N:1 first hop, downstream N:1 after 1:N, N:1->1:N KeyError, overlap & anchor)
    conn_d, _ = fresh()
    _admit_layered(conn_d, "c78-r-dated-setup",
                  _term("member_age", "integer", "years", "member", "service_from")
                  + _term("avg_age_loc", "decimal", "years", "member", "service_from")
                  + _term("sum_age_loc", "decimal", "years", "member", "service_from")
                  + _term("paid_by_pay_date", "decimal", "USD", "claim", "paid_date") + [
        ("edge:join-member-hwclm", "from", "kind:member"), ("edge:join-member-hwclm", "kind", sl.P + "joins"),
        ("edge:join-member-hwclm", "to", "kind:hwclm"), ("edge:join-member-hwclm", "rule", "one member has many claims"),
        ("edge:join-member-hwclm", "join_from", "member_key"), ("edge:join-member-hwclm", "cardinality", "one_to_many"),
        ("field:paid_by_pay_date", "label", "Paid by pay date"), ("field:paid_by_pay_date", "role", "measure"),
        ("field:paid_by_pay_date", "entity_kind", "hwclm"), ("field:paid_by_pay_date", "source_attr", "paid_delta"),
        ("field:paid_by_pay_date", "aggregation", "sum"), ("field:paid_by_pay_date", "additivity", "additive"),
        ("field:paid_by_pay_date", "sensitivity", "internal"),
        ("field:avg_age_loc", "label", "Avg age at locality"), ("field:avg_age_loc", "role", "measure"),
        ("field:avg_age_loc", "entity_kind", "member"), ("field:avg_age_loc", "source_attr", "member_age"),
        ("field:avg_age_loc", "aggregation", "avg"), ("field:avg_age_loc", "additivity", "non_additive"),
        ("field:avg_age_loc", "locality", "member"), ("field:avg_age_loc", "sensitivity", "internal"),
        ("field:sum_age_loc", "label", "Sum age at locality"), ("field:sum_age_loc", "role", "measure"),
        ("field:sum_age_loc", "entity_kind", "member"), ("field:sum_age_loc", "source_attr", "member_age"),
        ("field:sum_age_loc", "aggregation", "sum"), ("field:sum_age_loc", "additivity", "non_additive"),
        ("field:sum_age_loc", "locality", "member"), ("field:sum_age_loc", "sensitivity", "internal"),
        ("member:LOC1", "member_age", "70"), ("member:LOC2", "member_age", "30"), ("member:LOC3", "member_age", "50"),
        ("provider:P_CARD", "specialty", "Cardiology"), ("provider:P_SURG", "specialty", "Surgery"),
        # Reverse dated links (D0 / D5c / D5d)
        ("hwclm:DL1#1", "hw_claim_id", "DL1"), ("hwclm:DL1#1", "service_from", "2046-06-30"),
        ("hwclm:DL1#1", "paid_date", "2046-07-05"), ("hwclm:DL1#1", "paid_delta", "100.00"),
        ("hwclm:DL1#1", "member_key", "member:LOC1", "2046-01-01", "2046-06-30"),
        ("hwclm:DL1#1", "member_key", "member:LOC2", "2046-07-01", "2046-12-31"),
        ("hwclm:DL2#1", "hw_claim_id", "DL2"), ("hwclm:DL2#1", "service_from", "2046-07-01"),
        ("hwclm:DL2#1", "paid_delta", "100.00"),
        ("hwclm:DL2#1", "member_key", "member:LOC1", "2046-01-01", "2046-06-30"),
        ("hwclm:DL2#1", "member_key", "member:LOC2", "2046-07-01", "2046-12-31"),
        ("hwclm:DL3#1", "hw_claim_id", "DL3"), ("hwclm:DL3#1", "service_from", "2046-08-01"),
        ("hwclm:DL3#1", "paid_delta", "100.00"), ("hwclm:DL3#1", "member_key", "member:LOC1"),
        ("hwclm:DL4#1", "hw_claim_id", "DL4"), ("hwclm:DL4#1", "service_from", "2046-09-01"),
        ("hwclm:DL4#1", "paid_delta", "100.00"), ("hwclm:DL4#1", "member_key", "member:LOC2"),
        ("hwclm:DL5#1", "hw_claim_id", "DL5"), ("hwclm:DL5#1", "service_from", "2046-10-01"),
        ("hwclm:DL5#1", "paid_delta", "100.00"),
        ("hwclm:DL5#1", "member_key", "member:LOC1", "2046-01-01", "2046-09-30"),
        # Forward N:1 first hop & downstream N:1 after 1:N (D1a, D1b, D1c, D2a, D2b)
        ("hwclm:DL2#1", "provider_key", "provider:P_CARD", "2046-01-01", "2046-06-30"),
        ("hwclm:DL2#1", "provider_key", "provider:P_SURG", "2046-07-01", "2046-12-31"),
        ("hwclm:DL5#1", "provider_key", "provider:P_CARD", "2046-01-01", "2046-09-30"),
        ("hwclm:DL6#1", "hw_claim_id", "DL6"), ("hwclm:DL6#1", "service_from", "2046-11-01"),
        ("hwclm:DL6#1", "paid_delta", "300.00"),
        ("hwclm:DL6#1", "provider_key", "provider:P_CARD", "2046-01-01", "2046-12-31"),
        ("hwclm:DL6#1", "provider_key", "provider:P_SURG", "2046-06-01", "2046-12-31"),
    ], "2099-01-01T00:00:00Z")

    r_dl = sl.plan(conn_d, {"measures": ["avg_age_loc", "sum_age_loc"], "dimensions": ["service_month"],
                            "filters": {"service_month": {"op": ">=", "value": "2046-06"}},
                            "anchor": "service_from", "force_surface": "surface:tall"}, record=False)
    by_mo = {x["service_month"]: (x["avg_age_loc"], x["sum_age_loc"]) for x in r_dl["rows"]}
    check("dated reverse 1:N links match all 5 months (Jun=70, Jul=30, Aug=70, Sep=30, Oct absent)",
          by_mo.get("2046-06") == (70.0, 70.0) and by_mo.get("2046-07") == (30.0, 30.0)
          and by_mo.get("2046-08") == (70.0, 70.0) and by_mo.get("2046-09") == (30.0, 30.0)
          and "2046-10" not in by_mo)

    # Anchor switch on DL1 (service_from=06-30 -> 70 vs paid_date=07-05 -> 30) and ambiguous anchor refusal
    r_pay = sl.plan(conn_d, {"measures": ["avg_age_loc"], "dimensions": ["paid_month"],
                             "filters": {"paid_month": "2046-07"}, "anchor": "paid_date",
                             "force_surface": "surface:tall"}, record=False)
    r_amb_a = sl.plan(conn_d, {"measures": ["avg_age_loc"], "dimensions": ["service_month"],
                               "filters": {"service_month": "2046-06"},
                               "force_surface": "surface:tall"}, record=False)
    check("dated reverse link switches owner by anchor and refuses ambiguous anchor without anchor=",
          r_pay["status"] == "answered" and r_pay["rows"] == [{"paid_month": "2046-07", "avg_age_loc": 30.0}]
          and r_amb_a["status"] == "refused: ambiguous date anchor")

    # Forward N:1 first hop (D1a disjoint -> Surgery, D1b expired -> not Cardiology, D1c overlap -> conflict)
    r_f_dis = sl.plan(conn_d, {"measures": ["paid_amount"], "dimensions": ["specialty"],
                               "filters": {"service_month": "2046-07"}, "force_surface": "surface:tall"}, record=False)
    r_f_exp = sl.plan(conn_d, {"measures": ["paid_amount"], "dimensions": ["specialty"],
                               "filters": {"service_month": "2046-10"}, "force_surface": "surface:tall"}, record=False)
    r_f_ovl = sl.plan(conn_d, {"measures": ["paid_amount"], "dimensions": ["specialty"],
                               "filters": {"service_month": "2046-11"}, "force_surface": "surface:tall"}, record=False)
    check("forward N:1 first hop enforces covers_day on disjoint, expired, and overlapping links",
          r_f_dis["rows"] == [{"specialty": "Surgery", "paid_amount": 100.0}]
          and all(x["specialty"] != "Cardiology" for x in r_f_exp["rows"])
          and r_f_ovl["rows"] == [{"specialty": "(conflict)", "paid_amount": 300.0}])

    # Downstream N:1 after 1:N (D2a disjoint -> Surgery)
    r_dn = sl.plan(conn_d, {"measures": ["avg_age_loc"], "dimensions": ["specialty"],
                            "filters": {"service_month": "2046-07"}, "anchor": "service_from",
                            "force_surface": "surface:tall"}, record=False)
    check("downstream N:1 after 1:N enforces covers_day on dated provider_key",
          r_dn["status"] == "answered" and r_dn["rows"] == [{"specialty": "Surgery", "avg_age_loc": 30.0}])

    # D5a: overlapping single-owner reverse links refuse
    _admit_layered(conn_d, "c78-r-ovl-rev", [
        ("hwclm:DL7#1", "hw_claim_id", "DL7"), ("hwclm:DL7#1", "service_from", "2046-12-15"),
        ("hwclm:DL7#1", "paid_delta", "100.00"),
        ("hwclm:DL7#1", "member_key", "member:LOC1", "2046-11-01", "2046-12-31"),
        ("hwclm:DL7#1", "member_key", "member:LOC2", "2046-12-01", "2046-12-31"),
    ], "2099-01-02T00:00:00Z")
    r_ovl_rev = sl.plan(conn_d, {"measures": ["avg_age_loc"], "dimensions": ["service_month"],
                                 "filters": {"service_month": "2046-12"}, "anchor": "service_from",
                                 "force_surface": "surface:tall"}, record=False)
    r_ovl_other_month = sl.plan(conn_d, {"measures": ["avg_age_loc"], "dimensions": ["service_month"],
                                         "filters": {"service_month": "2046-07"}, "anchor": "service_from",
                                         "force_surface": "surface:tall"}, record=False)
    check("overlapping single-owner reverse links refuse selected conflicting month without blocking clean months",
          r_ovl_rev["status"] == "refused: conflicting single-owner reverse link"
          and r_ovl_other_month["status"] == "answered"
          and r_ovl_other_month["rows"] == [{"service_month": "2046-07", "avg_age_loc": 30.0}])

    # D3: many_to_one -> one_to_many locality path (control + dated forward hops before 1:N expansion)
    _d3_template, _ = fresh()

    def _d3_base(extra_facts, tag):
        cm = k.connect(real_clock=False)   # a copy of the demo store: its simulated 2099 clock comes too
        _d3_template.backup(cm)
        _admit_layered(cm, "c78-r-m2o-o2m-" + tag, _term("site_code", "text") + _term("site_key", "text") + [
            ("kind:site", "label", "Site"),
            ("edge:join-practice-site", "from", "kind:practice"), ("edge:join-practice-site", "kind", sl.P + "joins"),
            ("edge:join-practice-site", "to", "kind:site"), ("edge:join-practice-site", "rule", "one practice has many sites"),
            ("edge:join-practice-site", "join_from", "site_key"), ("edge:join-practice-site", "cardinality", "one_to_many"),
            ("field:site_code", "label", "Site code"), ("field:site_code", "role", "dimension"),
            ("field:site_code", "entity_kind", "site"), ("field:site_code", "source_attr", "site_code"),
            ("field:site_code", "transform", "none"), ("field:site_code", "sensitivity", "internal"),
            ("field:paid_loc_m2o", "label", "Paid loc"), ("field:paid_loc_m2o", "role", "measure"),
            ("field:paid_loc_m2o", "entity_kind", "hwclm"), ("field:paid_loc_m2o", "source_attr", "paid_delta"),
            ("field:paid_loc_m2o", "aggregation", "sum"), ("field:paid_loc_m2o", "additivity", "non_additive"),
            ("field:paid_loc_m2o", "locality", "hwclm"), ("field:paid_loc_m2o", "sensitivity", "internal"),
            ("hwclm:M2O1#1", "hw_claim_id", "M2O1"), ("hwclm:M2O1#1", "service_from", "2047-01-15"),
            ("hwclm:M2O1#1", "paid_delta", "50.00"),
        ] + _term("paid_loc_m2o", "decimal", "USD", "claim", "service_from") + extra_facts, "2099-01-01T00:00:00Z")
        return cm

    d3_req = {"measures": ["paid_loc_m2o"], "dimensions": ["site_code"],
              "filters": {"service_month": "2047-01"}, "force_surface": "surface:tall"}

    # Control: one practice with two sites fans out legitimately to NORTH and SOUTH
    conn_m = _d3_base([
        ("site:S1", "site_key", "practice:PR1"), ("site:S1", "site_code", "NORTH"),
        ("site:S2", "site_key", "practice:PR1"), ("site:S2", "site_code", "SOUTH"),
        ("provider:PRV1", "practice_key", "practice:PR1"),
        ("hwclm:M2O1#1", "provider_key", "provider:PRV1"),
    ], "ctrl")
    r_d3 = sl.plan(conn_m, d3_req, record=False)
    check("many_to_one -> one_to_many locality path preserves legitimate two-site fanout",
          r_d3["status"] == "answered"
          and r_d3["rows"] == [{"site_code": "NORTH", "paid_loc_m2o": 50.0},
                               {"site_code": "SOUTH", "paid_loc_m2o": 50.0}])

    # D3a: disjoint dated provider_key before 1:N reaches only PRV1's site NORTH, never future PRV2's SOUTH
    conn_d3a = _d3_base([
        ("site:S1", "site_key", "practice:PR1"), ("site:S1", "site_code", "NORTH"),
        ("site:S2", "site_key", "practice:PR2"), ("site:S2", "site_code", "SOUTH"),
        ("provider:PRV1", "practice_key", "practice:PR1"),
        ("provider:PRV2", "practice_key", "practice:PR2"),
        ("hwclm:M2O1#1", "provider_key", "provider:PRV1", "2047-01-01", "2047-01-31"),
        ("hwclm:M2O1#1", "provider_key", "provider:PRV2", "2047-02-01", "2047-12-31"),
    ], "prov-disjoint")
    r_d3a = sl.plan(conn_d3a, d3_req, record=False)
    check("dated provider_key before 1:N selects only active provider site (NORTH, never future SOUTH)",
          r_d3a["status"] == "answered" and r_d3a["rows"] == [{"site_code": "NORTH", "paid_loc_m2o": 50.0}])

    # D3b: gap on provider_key (PRV1 ends Jan 14, PRV2 starts Feb 1) reaches neither named site
    conn_d3b = _d3_base([
        ("site:S1", "site_key", "practice:PR1"), ("site:S1", "site_code", "NORTH"),
        ("site:S2", "site_key", "practice:PR2"), ("site:S2", "site_code", "SOUTH"),
        ("provider:PRV1", "practice_key", "practice:PR1"),
        ("provider:PRV2", "practice_key", "practice:PR2"),
        ("hwclm:M2O1#1", "provider_key", "provider:PRV1", "2047-01-01", "2047-01-14"),
        ("hwclm:M2O1#1", "provider_key", "provider:PRV2", "2047-02-01", "2047-12-31"),
    ], "prov-gap")
    r_d3b = sl.plan(conn_d3b, d3_req, record=False)
    check("gap on dated provider_key before 1:N reaches neither named site and labels none on anchor date",
          r_d3b["status"] == "answered"
          and r_d3b["rows"] == [{"site_code": "(none on anchor date)", "paid_loc_m2o": 50.0}])

    # D3c: overlapping owners on provider_key do not silently fan out; they report '(conflict)'
    conn_d3c = _d3_base([
        ("site:S1", "site_key", "practice:PR1"), ("site:S1", "site_code", "NORTH"),
        ("site:S2", "site_key", "practice:PR2"), ("site:S2", "site_code", "SOUTH"),
        ("provider:PRV1", "practice_key", "practice:PR1"),
        ("provider:PRV2", "practice_key", "practice:PR2"),
        ("hwclm:M2O1#1", "provider_key", "provider:PRV1", "2047-01-01", "2047-01-31"),
        ("hwclm:M2O1#1", "provider_key", "provider:PRV2", "2047-01-10", "2047-12-31"),
    ], "prov-ovl")
    r_d3c = sl.plan(conn_d3c, d3_req, record=False)
    check("overlapping dated provider_key before 1:N reports '(conflict)' instead of fanning out",
          r_d3c["status"] == "answered" and r_d3c["rows"] == [{"site_code": "(conflict)", "paid_loc_m2o": 50.0}])

    # D3d: intermediate practice_key dated (disjoint -> NORTH, gap -> none on anchor date, overlap -> conflict)
    conn_d3d_dis = _d3_base([
        ("site:S1", "site_key", "practice:PR1"), ("site:S1", "site_code", "NORTH"),
        ("site:S2", "site_key", "practice:PR2"), ("site:S2", "site_code", "SOUTH"),
        ("provider:PRV1", "specialty", "Cardiology"),
        ("provider:PRV1", "practice_key", "practice:PR1", "2047-01-01", "2047-01-31"),
        ("provider:PRV1", "practice_key", "practice:PR2", "2047-02-01", "2047-12-31"),
        ("hwclm:M2O1#1", "provider_key", "provider:PRV1"),
    ], "prac-disjoint")
    r_d3d_dis = sl.plan(conn_d3d_dis, d3_req, record=False)
    conn_d3d_gap = _d3_base([
        ("site:S1", "site_key", "practice:PR1"), ("site:S1", "site_code", "NORTH"),
        ("site:S2", "site_key", "practice:PR2"), ("site:S2", "site_code", "SOUTH"),
        ("provider:PRV1", "specialty", "Cardiology"),
        ("provider:PRV1", "practice_key", "practice:PR1", "2047-01-01", "2047-01-14"),
        ("provider:PRV1", "practice_key", "practice:PR2", "2047-02-01", "2047-12-31"),
        ("hwclm:M2O1#1", "provider_key", "provider:PRV1"),
    ], "prac-gap")
    r_d3d_gap = sl.plan(conn_d3d_gap, {"measures": ["paid_loc_m2o"], "dimensions": ["specialty", "site_code"],
                                       "filters": {"service_month": "2047-01"}, "force_surface": "surface:tall"}, record=False)
    conn_d3d_ovl = _d3_base([
        ("site:S1", "site_key", "practice:PR1"), ("site:S1", "site_code", "NORTH"),
        ("site:S2", "site_key", "practice:PR2"), ("site:S2", "site_code", "SOUTH"),
        ("provider:PRV1", "specialty", "Cardiology"),
        ("provider:PRV1", "practice_key", "practice:PR1", "2047-01-01", "2047-01-31"),
        ("provider:PRV1", "practice_key", "practice:PR2", "2047-01-10", "2047-12-31"),
        ("hwclm:M2O1#1", "provider_key", "provider:PRV1"),
    ], "prac-ovl")
    r_d3d_ovl = sl.plan(conn_d3d_ovl, {"measures": ["paid_loc_m2o"], "dimensions": ["specialty", "site_code"],
                                       "filters": {"service_month": "2047-01"}, "force_surface": "surface:tall"}, record=False)
    check("dated intermediate practice_key before 1:N enforces covers_day on disjoint, gap, and overlap",
          r_d3d_dis["status"] == "answered" and r_d3d_dis["rows"] == [{"site_code": "NORTH", "paid_loc_m2o": 50.0}]
          and r_d3d_gap["status"] == "answered"
          and r_d3d_gap["rows"] == [{"specialty": "Cardiology", "site_code": "(none on anchor date)", "paid_loc_m2o": 50.0}]
          and r_d3d_ovl["status"] == "answered"
          and r_d3d_ovl["rows"] == [{"specialty": "Cardiology", "site_code": "(conflict)", "paid_loc_m2o": 50.0}])

    # D3e: dated reverse link on site_key uses upstream claim service_from anchor when site has no anchor of its own
    conn_d3e = _d3_base([
        ("site:S1", "site_key", "practice:PR1", "2047-01-01", "2047-01-31"), ("site:S1", "site_code", "NORTH"),
        ("site:S2", "site_key", "practice:PR1", "2047-02-01", "2047-12-31"), ("site:S2", "site_code", "SOUTH"),
        ("provider:PRV1", "practice_key", "practice:PR1"),
        ("hwclm:M2O1#1", "provider_key", "provider:PRV1"),
    ], "site-dated")
    r_d3e = sl.plan(conn_d3e, d3_req, record=False)
    check("dated downstream 1:N site_key falls back to upstream claim anchor date",
          r_d3e["status"] == "answered" and r_d3e["rows"] == [{"site_code": "NORTH", "paid_loc_m2o": 50.0}])

    # D3e-scope: reverse-link conflict detection is scoped to reachable sites and selected upstream anchor dates
    d3e_results = []
    for tag, end_d, start_d in [
        ("disjoint", "2047-01-31", "2047-02-01"),
        ("feb-only-ovl", "2047-02-28", "2047-02-01"),
        ("jan15-ovl", "2047-02-28", "2047-01-15"),
    ]:
        conn_sc = _d3_base([
            ("site:S1", "site_key", "practice:PR1", "2047-01-01", end_d),
            ("site:S1", "site_key", "practice:PR2", start_d, "2047-12-31"),
            ("site:S1", "site_code", "NORTH"),
            ("site:S2", "site_key", "practice:PR2"), ("site:S2", "site_code", "SOUTH"),
            ("provider:PRV1", "practice_key", "practice:PR1"),
            ("provider:PRV2", "practice_key", "practice:PR2"),
            ("hwclm:M2O1#1", "provider_key", "provider:PRV1", "2047-01-01", "2047-01-31"),
            ("hwclm:M2O1#1", "provider_key", "provider:PRV2", "2047-02-01", "2047-12-31"),
        ], "site-scope-" + tag)
        d3e_results.append(sl.plan(conn_sc, d3_req, record=False))
    check("upstream-anchor reverse-link conflict check allows disjoint and Feb-only overlap on Jan 15, refuses Jan 15 overlap",
          d3e_results[0]["status"] == "answered"
          and d3e_results[0]["rows"] == [{"site_code": "NORTH", "paid_loc_m2o": 50.0}]
          and d3e_results[1]["status"] == "answered"
          and d3e_results[1]["rows"] == [{"site_code": "NORTH", "paid_loc_m2o": 50.0}]
          and d3e_results[2]["status"] == "refused: conflicting single-owner reverse link")

    # D3e-scope2: selected February claim hits the Feb overlap while filtered January stays clean,
    # and an unreachable site's same-day Jan 15 conflict does not block the reachable NORTH site.
    conn_sc2 = _d3_base([
        ("site:S1", "site_key", "practice:PR1", "2047-01-01", "2047-02-28"),
        ("site:S1", "site_key", "practice:PR2", "2047-02-01", "2047-12-31"),
        ("site:S1", "site_code", "NORTH"),
        ("site:S9", "site_key", "practice:PR2", "2047-01-01", "2047-02-28"),
        ("site:S9", "site_key", "practice:PR3", "2047-01-15", "2047-12-31"),
        ("site:S9", "site_code", "WEST"),
        ("provider:PRV1", "practice_key", "practice:PR1"),
        ("provider:PRV2", "practice_key", "practice:PR2"),
        ("hwclm:M2O1#1", "provider_key", "provider:PRV1", "2047-01-01", "2047-01-31"),
        ("hwclm:M2O2#1", "hw_claim_id", "M2O2"), ("hwclm:M2O2#1", "service_from", "2047-02-15"),
        ("hwclm:M2O2#1", "provider_key", "provider:PRV2"), ("hwclm:M2O2#1", "paid_delta", "75.00"),
    ], "site-scope-reach")
    r_sc2_jan = sl.plan(conn_sc2, d3_req, record=False)
    r_sc2_feb = sl.plan(conn_sc2, {"measures": ["paid_loc_m2o"], "dimensions": ["site_code"],
                                   "filters": {"service_month": "2047-02"}, "force_surface": "surface:tall"}, record=False)
    check("reverse-link conflict check ignores unreachable sites and unselected dates, refuses selected overlapping date",
          r_sc2_jan["status"] == "answered"
          and r_sc2_jan["rows"] == [{"site_code": "NORTH", "paid_loc_m2o": 50.0}]
          and r_sc2_feb["status"] == "refused: conflicting single-owner reverse link")


def t79_nb62_unapproved_cardinality():
    """NB62 (lens R2): edge attributes the planner reads (join_from, cardinality) come from approved rows; a pending
    AI row on an approved edge shows as a proposal and never steers the fan-out check."""
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    T = lambda a, m: [("term:" + a, "meaning", m), ("term:" + a, "type", "integer"), ("term:" + a, "unit", "years"),
                      ("term:" + a, "owner", "t"), ("term:" + a, "grain", "member"), ("term:" + a, "period_anchor", "member_age")]
    sl.admit_rows(conn, "d", T("member_age", "member age") + T("sum_age", "sum of member ages"), at)
    E, F = "edge:join-member-hwclm", "field:sum_age"
    sl.admit_rows(conn, "m", [(E, "from", "kind:member"), (E, "kind", sl.P + "joins"), (E, "to", "kind:hwclm"), (E, "rule", "1:N"),
        (E, "join_from", "member_key"), (E, "cardinality", "one_to_many"),
        (F, "label", "Sum age"), (F, "role", "measure"), (F, "entity_kind", "member"), (F, "source_attr", "member_age"),
        (F, "transform", "none"), (F, "aggregation", "sum"), (F, "additivity", "additive"), (F, "sensitivity", "internal")], at)
    syn = [("member:LOC1", "member_age", "70"), ("member:LOC2", "member_age", "30")]
    for i in range(4):
        e = "hwclm:LOCA%d#1" % i
        syn += [(e, "hw_claim_id", "LOCA%d" % i), (e, "member_key", "member:LOC1"), (e, "claim_form", "PROF"),
                (e, "service_from", "2045-01-0%d" % (i + 1))]
    sl.admit_rows(conn, "data", syn, "2099-01-02T00:00:00Z", origin="observed")
    req = {"measures": ["sum_age"], "dimensions": ["claim_form"], "filters": {"service_year": "2045"}}
    check("NB62: approved one_to_many refuses fan-out", sl.plan(conn, req, record=False)["status"] == "refused: fan-out")
    sl.admit_rows(conn, "ai-card", [(E, "cardinality", "one_to_one")], "2099-01-03T00:00:00Z", origin="inferred", source="ai")
    check("NB62: the AI row is pending beside the approved one",
          sorted(conn.execute("SELECT value, approval FROM current WHERE entity=? AND attr=?", (E, sl.P + "cardinality")).fetchall())
          == [("one_to_many", "approved"), ("one_to_one", "proposed")])
    check("NB62: sem_edges reads the approved cardinality",
          conn.execute("SELECT cardinality FROM sem_edges WHERE edge=?", (E,)).fetchone()[0] == "one_to_many")
    check("NB62: a pending one_to_one never lifts the fan-out refusal",
          sl.plan(conn, req, record=False)["status"] == "refused: fan-out")
    # and the reverse: a pending row never refuses an approved many_to_one (MAX picked the alphabetical larger value)
    E2 = "edge:join-hwclm-member"
    sl.admit_rows(conn, "m2", [(E2, "from", "kind:hwclm"), (E2, "kind", sl.P + "joins"), (E2, "to", "kind:member"), (E2, "rule", "N:1"),
                               (E2, "join_from", "member_key"), (E2, "cardinality", "many_to_one")], "2099-01-04T00:00:00Z")
    sl.admit_rows(conn, "ai-card2", [(E2, "cardinality", "one_to_many"), (E2, "join_from", "zzz_key")], "2099-01-05T00:00:00Z",
                  origin="inferred", source="ai")
    hop = sl.join_paths(conn, "hwclm", "member")
    check("NB62: join_paths reads approved join_from and cardinality",
          [[(h["join_from"], h["cardinality"]) for h in p] for p in hop] == [[("member_key", "many_to_one")]])
    # a pending attribute with no approved row on an approved edge reads as missing (refused), never as the pending value
    E3 = "edge:join-member-plan"
    sl.admit_rows(conn, "m3", [(E3, "from", "kind:member"), (E3, "kind", sl.P + "joins"), (E3, "to", "kind:plan"), (E3, "rule", "N:1"),
                               (E3, "join_from", "plan_key")], "2099-01-06T00:00:00Z")
    sl.admit_rows(conn, "ai-card3", [(E3, "cardinality", "many_to_one")], "2099-01-07T00:00:00Z", origin="inferred", source="ai")
    check("NB62: a pending-only cardinality on an approved edge isn't read",
          conn.execute("SELECT cardinality FROM sem_edges WHERE edge=?", (E3,)).fetchone()[0] is None)


def t79_nb63_gates_read_approved_rows():
    """NB63 (lens R2): object_page's audience gate reads approved rows only (one helper); pending rows may show on a
    page the gate already opened, labelled proposed, but never open one."""
    conn, _ = fresh()
    AI = dict(origin="inferred", source="ai")
    M = "mart:demo"
    sl.admit_rows(conn, "mart", [(M, "mart_subject", "members"), (M, "mart_fields", "birth_year|plan_code"),
                                 (M, "mart_surfaces", "surface:tall")], "2099-01-02T00:00:00Z")
    check("NB63: restricted mart page closed to internal", "not readable" in sl.object_page(conn, M, "internal"))
    sl.admit_rows(conn, "ai-mart", [(M, "mart_fields", "plan_code")], "2099-01-03T00:00:00Z", **AI)
    check("NB63: a pending mart_fields row doesn't open the mart page", "not readable" in sl.object_page(conn, M, "internal"))
    check("NB63: the restricted audience still sees the pending row, labelled proposed",
          any("plan_code" in l and "proposed" in l for l in sl.object_page(conn, M, "restricted").splitlines()))
    N = "note:birth_year-8"
    check("NB63: restricted note closed to internal", "not readable" in sl.object_page(conn, N, "internal"))
    sl.admit_rows(conn, "ai-note", [(N, "subject", "field:plan_code")], "2099-01-04T00:00:00Z", **AI)
    check("NB63: a pending subject doesn't open the note", "not readable" in sl.object_page(conn, N, "internal"))
    # a note about the restricted mart: the gate re-reads the mart's approved rows, not its pending ones
    N2 = "note:about-mart"
    sl.admit_rows(conn, "note2", [(N2, "subject", M), (N2, "note_kind", "caveat"), (N2, "note_text", "mart caveat")], "2099-01-05T00:00:00Z")
    check("NB63: a note on a restricted mart stays closed despite the mart's pending row",
          "not readable" in sl.object_page(conn, N2, "internal"))
    # dimval: a pending dim_field never re-points a restricted value page
    D = "dimval:nb63-by"
    sl.admit_rows(conn, "dv", [(D, "dim_field", "birth_year"), (D, "dim_value", "1950"), (D, "value_meaning", "born 1950")],
                  "2099-01-06T00:00:00Z")
    check("NB63: restricted dimval closed to internal", "not readable" in sl.object_page(conn, D, "internal"))
    sl.admit_rows(conn, "ai-dv", [(D, "dim_field", "plan_code")], "2099-01-07T00:00:00Z", **AI)
    check("NB63: a pending dim_field doesn't open the dimval page", "not readable" in sl.object_page(conn, D, "internal"))
    # the reverse: a pending row never closes an approved, readable page
    M2 = "mart:open"
    sl.admit_rows(conn, "mart2", [(M2, "mart_subject", "plans"), (M2, "mart_fields", "plan_code"), (M2, "mart_surfaces", "surface:tall")],
                  "2099-01-08T00:00:00Z")
    sl.admit_rows(conn, "ai-mart2", [(M2, "mart_fields", "plan_code|birth_year")], "2099-01-09T00:00:00Z", **AI)
    pg = sl.object_page(conn, M2, "internal")
    check("NB63: an internal mart stays open; its pending row naming a restricted field is withheld (NB63 round 2)",
          "# mart:open" in pg and "plan_code" in pg and "birth_year" not in pg and "1 row not readable by 'internal'" in pg)
    check("NB63: ... and the restricted audience sees the pending row, labelled proposed",
          any("birth_year" in l and "proposed" in l for l in sl.object_page(conn, M2, "restricted").splitlines()))


def t79_nb64_kind_matching_is_exact():
    """NB64 (lens R2): an entity kind matches exactly (case-sensitive, '_' is no wildcard), so kind hw_x never reads
    hwax: or HW_X: rows or holds."""
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    sl.admit_rows(conn, "dict", [("term:amt", "meaning", "amount"), ("term:amt", "type", "decimal"), ("term:amt", "unit", "USD"),
        ("term:amt", "owner", "t"), ("term:amt", "grain", "row"), ("term:amt", "period_anchor", "amt")] +
        [("term:" + f, a, v) for f in ("hw_x_amt", "hwax_amt", "HW_X_amt") for a, v in (("meaning", "amount on " + f), ("type", "decimal"),
         ("unit", "USD"), ("owner", "t"), ("grain", "row"), ("period_anchor", "amt"))], at)

    def fld(name, kind, sens):
        e = "field:" + name
        return [(e, "label", name), (e, "role", "measure"), (e, "entity_kind", kind), (e, "source_attr", "amt"), (e, "transform", "none"),
                (e, "aggregation", "sum"), (e, "additivity", "additive"), (e, "sensitivity", sens)]
    sl.admit_rows(conn, "model", fld("hw_x_amt", "hw_x", "internal") + fld("hwax_amt", "hwax", "restricted")
                  + fld("HW_X_amt", "HW_X", "restricted"), at)
    sl.admit_rows(conn, "data", [("hw_x:1", "amt", "1"), ("hwax:1", "amt", "1000"), ("HW_X:1", "amt", "50000"),
                                 ("hwax:1", "claim_form", "ZZZ"), ("hwax:2", "claim_form", "PROF")], "2099-01-02T00:00:00Z",
                  origin="observed")
    r = sl.plan(conn, {"measures": ["hw_x_amt"], "audience": "internal"}, record=False)
    check("NB64: kind hw_x sums only hw_x rows", r.get("rows") == [{"hw_x_amt": 1.0}])
    check("NB64: hold_counts for hw_x doesn't count hwax's hold", sl.hold_counts(conn, "9999-12-31T23:59:59Z", kinds=["hw_x"]) == [])
    ks = sl.keyset(conn, "amt > 0", "hw_x", audience="internal")
    check("NB64: keyset on hw_x holds hw_x keys only", ks.get("status") == "ok" and ks.get("count") == 1 and ks.get("sample") == ["hw_x:1"])
    check("NB64: kind attributes are exact", sl._kind_attrs(conn, "hw_x") == ["amt"])
    # data_revision: a Note:/SURFACE: row is data (case-exact), so it moves the revision like any other row
    before = sl.data_revision(conn)
    sl.admit_rows(conn, "upper", [("Surface:x", "amt", "2")], "2099-01-03T00:00:00Z", origin="observed")
    check("NB64: NON_DATA prefixes match case-exactly", sl.data_revision(conn) > before)
    # and the rule can't come back: no LIKE for kind matching anywhere in semantic_layer.py
    # (nor in the modules that read kinds off the same store: Ossie's bridge and Cedar Valley's layer loader)
    import inspect
    import os
    import re as _re
    root = os.path.join(os.path.dirname(os.path.abspath(sl.__file__)), "..")
    for name, src in [("semantic_layer.py", inspect.getsource(sl))] + [
            (rel, open(os.path.join(root, rel), encoding="utf-8").read())
            for rel in ("modules/ossie/ossie_bridge.py", "data/examples/cedar-valley/layer/load.py")]:
        bad = [ln.strip() for ln in src.splitlines() if _re.search(r"\bLIKE\b", ln) and "NOT LIKE '(%%'" not in ln]
        bad += [ln.strip() for ln in src.splitlines() if '":%"' in ln or ":%%'" in ln]
        check("NB64: %s matches kinds with kind_glob, never LIKE (%s)" % (name, bad[:2]), not bad)


def t79_nb63b_trace_gates_metadata_entities():
    """NB63 follow-up (lens R2): trace() on a note, mart, dimval or proposal passes the same approved-rows entity gate
    as object_page(); a restricted note's text never reaches the public audience through trace."""
    conn, _ = fresh()
    N, A = "note:birth_year-8", sl.P + "note_text"
    for aud in ("public", "internal"):
        r = sl.trace(conn, N, A, audience=aud)
        check("NB63b: restricted note text hidden from %s via trace" % aud,
              r["status"] == "refused: audience" and not r["versions"] and not r["found"])
    r = sl.trace(conn, N, A, audience="restricted")
    check("NB63b: the restricted audience still traces it", r["status"] == "ok" and r["found"])
    r = sl.trace(conn, "note:paid_amount-0", A, audience="internal")
    check("NB63b: a readable note is still traceable", r["status"] == "ok" and r["found"] and r["versions"])
    D, M = "dimval:nb63b-by", "mart:nb63b"
    sl.admit_rows(conn, "dv", [(D, "dim_field", "birth_year"), (D, "dim_value", "1950"), (D, "value_meaning", "born 1950"),
                               (M, "mart_subject", "members"), (M, "mart_fields", "birth_year|plan_code"),
                               (M, "mart_surfaces", "surface:tall")], "2099-01-06T00:00:00Z")
    check("NB63b: restricted dimval refused in trace", sl.trace(conn, D, sl.P + "value_meaning", audience="internal")["status"] == "refused: audience")
    check("NB63b: restricted mart refused in trace", sl.trace(conn, M, sl.P + "mart_fields", audience="internal")["status"] == "refused: audience")


def t79_nb69_proposal_acceptance_is_bound():
    """NB69 (lens R2): accepting a proposal accepts what was proposed and reviewed (a later write onto its payload
    refuses), applies and approves as one unit (a refused or held change leaves it pending, with no decision), and the
    applied row names the decision in approved_by."""
    conn, _ = fresh()
    pid = sl.propose(conn, "field:paid_amount", "label", "Paid (net)", "ui:alice", "2099-01-01T00:00:00Z")
    sl.admit_rows(conn, "ai-overwrite", [(pid, "subject", "field:birth_year"), (pid, "proposed_attr", "sensitivity"),
                                         (pid, "proposed_value", "public")], "2099-01-02T00:00:00Z", origin="inferred", source="ai")
    try:
        sl.accept_proposal(conn, pid, "alice", "2099-01-03T00:00:00Z")
        refused = False
    except k.Refusal:
        refused = True
    check("NB69a: accepting a proposal whose payload was rewritten after it was proposed is refused", refused)
    check("NB69a: birth_year stays restricted", sl.field(conn, "birth_year")["sensitivity"] == "restricted")
    check("NB69a: the rewritten proposal stays pending with no decision",
          sl._rows(conn, "SELECT approval FROM sem_proposals WHERE entity=?", (pid,))[0]["approval"] == "proposed"
          and not conn.execute("SELECT 1 FROM decisions WHERE subject=?", (pid,)).fetchone())
    # a dated payload row (different valid_from) doesn't supersede, yet it would win authoritative: refused too
    pid2 = sl.propose(conn, "field:paid_amount", "label", "Paid (net)", "ui:alice", "2099-01-04T00:00:00Z")
    sl.admit_rows(conn, "ai-dated", [(pid2, "proposed_value", "x", "2000-01-01")], "2099-01-05T00:00:00Z", origin="inferred", source="ai")
    try:
        sl.accept_proposal(conn, pid2, "alice", "2099-01-06T00:00:00Z")
        refused = False
    except k.Refusal:
        refused = True
    check("NB69a: a payload row added from another batch refuses acceptance", refused)
    # content hash: the desk shows it; accept with a stale hash refuses, with the shown hash applies
    pid4 = sl.propose(conn, "field:paid_amount", "label", "Paid (gross)", "ui:alice", "2099-01-07T00:00:00Z")
    desk = [p for p in sl.export_model(conn, "9999-12-31T23:59:59Z")["proposals"] if p["entity"] == pid4][0]
    try:
        sl.accept_proposal(conn, pid4, "alice", "2099-01-08T00:00:00Z", expected="0" * 16)
        refused = False
    except k.Refusal:
        refused = True
    check("NB69a: a stale expected content hash refuses", refused and desk.get("content_hash"))
    d = sl.accept_proposal(conn, pid4, "alice", "2099-01-09T00:00:00Z", expected=desk["content_hash"])
    row = conn.execute("SELECT value, approved_by, source FROM current WHERE entity='field:paid_amount' AND attr=?", (sl.P + "label",)).fetchall()
    check("NB69a: the reviewed proposal applies", sl.field(conn, "paid_amount")["label"] == "Paid (gross)")
    check("NB69c: the applied row's approved_by names the decision", row == [("Paid (gross)", d, d)])
    check("NB69c: the decision approved the proposal",
          conn.execute("SELECT choice, decided_by FROM decisions WHERE decision_id=?", (d,)).fetchone() == ("approve", "alice"))
    # (b) refused change: proposal stays pending, no decision
    pid3 = "proposal:manual"
    sl.admit_rows(conn, "p3", [(pid3, "subject", "field:paid_amount"), (pid3, "proposed_attr", "no_such_attr"), (pid3, "proposed_value", "x"),
                               (pid3, "proposed_by", "ui:bob")], "2099-01-10T00:00:00Z", policy={"name": "proposals-v1", "auto_approve": ()})
    try:
        sl.accept_proposal(conn, pid3, "carol", "2099-01-11T00:00:00Z")
        refused = False
    except k.Refusal:
        refused = True
    check("NB69b: a refused change refuses the acceptance", refused)
    check("NB69b: ... and leaves the proposal pending with no decision",
          sl._rows(conn, "SELECT approval FROM sem_proposals WHERE entity=?", (pid3,))[0]["approval"] == "proposed"
          and not conn.execute("SELECT 1 FROM decisions WHERE subject=?", (pid3,)).fetchone() and not conn.in_transaction)
    # (b) held change (a code outside its domain): proposal stays pending, no decision, no hold left behind
    pid5 = sl.propose(conn, "field:paid_amount", "aggregation", "median", "ui:bob", "2099-01-12T00:00:00Z")
    holds0 = conn.execute("SELECT COUNT(*) FROM holds").fetchone()[0]
    try:
        sl.accept_proposal(conn, pid5, "carol", "2099-01-13T00:00:00Z")
        refused = False
    except k.Refusal:
        refused = True
    check("NB69b: a held change refuses the acceptance, leaving it pending with no decision and no hold",
          refused and sl.field(conn, "paid_amount")["aggregation"] == "sum"
          and sl._rows(conn, "SELECT approval FROM sem_proposals WHERE entity=?", (pid5,))[0]["approval"] == "proposed"
          and not conn.execute("SELECT 1 FROM decisions WHERE subject=?", (pid5,)).fetchone()
          and conn.execute("SELECT COUNT(*) FROM holds").fetchone()[0] == holds0)


def t80_nb63r2_no_approved_rows_reads_every_candidate():
    """NB63 round 2 (Antigravity, PR 1206): with no approved rows the gate reads the most restrictive of every candidate
    row, never the latest proposed value alone. An AI rewriting a pending proposal's subject, or downgrading a never-approved
    field's sensitivity, opens nothing."""
    conn, _ = fresh()
    AI = dict(origin="inferred", source="ai")
    pid = sl.propose(conn, "field:birth_year", "value_meaning", "SECRET-1950", "ui:steward", "2099-01-01T00:00:00Z")
    check("NB63r2: a proposal on a restricted field is closed to internal", "SECRET" not in sl.object_page(conn, pid, "internal"))
    sl.admit_rows(conn, "ai-subj", [(pid, "subject", "field:plan_code")], "2099-01-02T00:00:00Z", **AI)
    check("NB63r2: an AI rewriting a pending proposal's subject doesn't open it",
          "SECRET" not in sl.object_page(conn, pid, "internal") and "SECRET" not in sl.object_page(conn, pid, "public"))
    check("NB63r2: ... nor its trace", sl.trace(conn, pid, sl.P + "proposed_value", audience="internal")["status"] == "refused: audience")
    check("NB63r2: the restricted audience still sees the proposal", "SECRET" in sl.object_page(conn, pid, "restricted"))
    pid2 = sl.propose(conn, "field:plan_code", "label", "Plan (code)", "ui:steward", "2099-01-03T00:00:00Z")
    check("NB63r2: a proposal on an internal field stays readable by internal", "Plan (code)" in sl.object_page(conn, pid2, "internal"))
    F = "field:nb63r2"
    sl.admit_rows(conn, "t", [("term:nb63r2", "meaning", "x"), ("term:nb63r2", "type", "text"), ("term:nb63r2", "owner", "t")],
                  "2099-01-04T00:00:00Z")
    sl.admit_rows(conn, "f", [(F, "label", "SECRETLABEL"), (F, "role", "dimension"), (F, "entity_kind", "member"),
                              (F, "source_attr", "nb63r2"), (F, "sensitivity", "restricted")], "2099-01-04T00:00:00Z",
                  policy={"name": "pending", "auto_approve": ()})
    check("NB63r2: a never-approved restricted field is closed to public", "SECRETLABEL" not in sl.field_page(conn, "nb63r2", "public"))
    sl.admit_rows(conn, "ai-sens", [(F, "sensitivity", "public")], "2099-01-05T00:00:00Z", **AI)
    check("NB63r2: an AI downgrade to public on a never-approved field doesn't open its page",
          "SECRETLABEL" not in sl.field_page(conn, "nb63r2", "public") and "SECRETLABEL" not in sl.field_page(conn, "nb63r2", "internal"))
    check("NB63r2: the restricted audience still reads the pending field", "SECRETLABEL" in sl.field_page(conn, "nb63r2", "restricted"))


def t80_nb63r2_unknown_targets_deny():
    """NB63 round 2 (Antigravity, PR 1206): a note or proposal about a restricted flag:, a restricted dimval:, or another
    restricted note (a chain) is as closed as its target; a target kind the gate doesn't know denies."""
    conn, _ = fresh()
    at = "2099-01-02T00:00:00Z"
    sl.admit_rows(conn, "flag", [("flag:nb63r2", "flag_label", "Restricted cohort"), ("flag:nb63r2", "flag_kind", "member"),
                                 ("flag:nb63r2", "flag_sensitivity", "restricted"), ("flag:nb63r2", "flag_keys", "member:LOC1")], at)
    D = "dimval:nb63r2"
    sl.admit_rows(conn, "dv", [(D, "dim_field", "birth_year"), (D, "dim_value", "1950"), (D, "value_meaning", "born 1950")], at)
    for subj, tag in (("flag:nb63r2", "flag"), (D, "dimval"), ("note:birth_year-8", "note"), ("zzz:1", "unknown kind")):
        N = "note:nb63r2-" + tag.replace(" ", "-")
        sl.admit_rows(conn, "n-" + tag, [(N, "subject", subj), (N, "note_kind", "caveat"), (N, "note_text", "SECRET-" + tag)], at)
        check("NB63r2: a note about a restricted %s is closed to internal" % tag, "SECRET" not in sl.object_page(conn, N, "internal"))
        if tag != "unknown kind":
            check("NB63r2: ... and open to restricted (%s)" % tag, "SECRET" in sl.object_page(conn, N, "restricted"))
        pid = sl.propose(conn, subj, "note_text", "SECRET-P-" + tag, "ui:steward", at)
        check("NB63r2: a proposal about a restricted %s is closed to internal" % tag, "SECRET" not in sl.object_page(conn, pid, "internal"))
    # a chain that loops never opens
    sl.admit_rows(conn, "loop", [("note:nb63r2-a", "subject", "note:nb63r2-b"), ("note:nb63r2-a", "note_text", "SECRET-loop"),
                                 ("note:nb63r2-b", "subject", "note:nb63r2-a")], at)
    check("NB63r2: a looping note chain is closed", "SECRET" not in sl.object_page(conn, "note:nb63r2-a", "restricted"))
    # model rows carry no data value: a note about a surface stays readable
    sl.admit_rows(conn, "ns", [("note:nb63r2-surface", "subject", "surface:tall"), ("note:nb63r2-surface", "note_text", "tall is slow")], at)
    check("NB63r2: a note about a surface stays readable", "tall is slow" in sl.object_page(conn, "note:nb63r2-surface", "public"))


def t80_nb63r2_partial_approval_gates_pending_rows():
    """NB63 round 2 (Antigravity, PR 1206): on a partially approved mart: or note:, a gate attribute with no approved row
    reads as missing and as every pending candidate (fail closed), and each pending row shown on an open page must pass the
    gate as its own reading."""
    conn, _ = fresh()
    AI = dict(origin="inferred", source="ai")
    M = "mart:nb63r2"
    sl.admit_rows(conn, "mart", [(M, "mart_subject", "members"), (M, "mart_surfaces", "surface:tall")], "2099-01-02T00:00:00Z")
    sl.admit_rows(conn, "ai-mf", [(M, "mart_fields", "birth_year|plan_code")], "2099-01-03T00:00:00Z", **AI)
    check("NB63r2: a pending-only restricted mart_fields row isn't listed for internal",
          "birth_year" not in sl.object_page(conn, M, "internal"))
    M2 = "mart:nb63r2-scope"
    sl.admit_rows(conn, "mart2", [(M2, "mart_subject", "members"), (M2, "mart_fields", "plan_code"), (M2, "mart_surfaces", "surface:tall")],
                  "2099-01-04T00:00:00Z")
    sl.admit_rows(conn, "ai-ms", [(M2, "mart_scope_kind", "member"), (M2, "mart_scope", "birth_date < 1950-01-01")], "2099-01-05T00:00:00Z", **AI)
    pg = sl.object_page(conn, M2, "internal")
    check("NB63r2: a pending restricted mart_scope isn't listed for internal", "1950" not in pg)
    check("NB63r2: the restricted audience sees the pending scope", "1950" in sl.object_page(conn, M2, "restricted"))
    N = "note:nb63r2-partial"
    sl.admit_rows(conn, "note", [(N, "note_kind", "caveat"), (N, "note_text", "SECRET-partial")], "2099-01-06T00:00:00Z")
    sl.admit_rows(conn, "ai-ns", [(N, "subject", "field:birth_year")], "2099-01-07T00:00:00Z", **AI)
    check("NB63r2: a note whose only subject is pending and restricted is closed to internal",
          "SECRET" not in sl.object_page(conn, N, "internal")
          and sl.trace(conn, N, sl.P + "note_text", audience="internal")["status"] == "refused: audience")
    sl.admit_rows(conn, "steward-ns", [(N, "subject", "field:birth_year")], "2099-01-08T00:00:00Z")
    check("NB63r2: once its subject is approved the restricted audience reads it", "SECRET" in sl.object_page(conn, N, "restricted"))


def t81_nb63r3_field_page_lists_gated_rows():
    """NB63 round 3 (Antigravity, PR 1206, N1 and N2): field_page lists only notes and dimension values that pass their own
    entity gate. A pending restricted note: or dimval: that an AI re-points at an internal field stays closed there."""
    conn, _ = fresh()
    AI = dict(origin="inferred", source="ai")
    PEND = {"policy": {"name": "p", "auto_approve": ()}}
    N = "note:n_rewritten"
    sl.admit_rows(conn, "n1", [(N, "subject", "field:birth_year"), (N, "note_kind", "caveat"), (N, "note_text", "SECRET-BOARD-CAVEAT-999")],
                  "2099-01-02T00:00:00Z", **PEND)
    sl.admit_rows(conn, "ai-n1", [(N, "subject", "field:plan_code")], "2099-01-03T00:00:00Z", **AI)
    check("NB63r3 N1: object_page keeps the rewritten note closed", "SECRET" not in sl.object_page(conn, N, "internal"))
    check("NB63r3 N1: field_page doesn't list the rewritten pending restricted note", "SECRET" not in sl.field_page(conn, "plan_code", "internal"))
    check("NB63r3 N1: ... and the restricted audience still sees it, labelled proposed",
          any("SECRET-BOARD" in l and "proposed" in l for l in sl.field_page(conn, "plan_code", "restricted").splitlines()))
    D = "dimval:dv_rewritten"
    sl.admit_rows(conn, "dv", [(D, "dim_field", "birth_year"), (D, "dim_value", "EXEC-99"), (D, "value_meaning", "CONFIDENTIAL-CEO-CODE")],
                  "2099-01-04T00:00:00Z", **PEND)
    sl.admit_rows(conn, "ai-dv", [(D, "dim_field", "plan_code")], "2099-01-05T00:00:00Z", **AI)
    pg = sl.field_page(conn, "plan_code", "internal")
    check("NB63r3 N2: field_page doesn't list the rewritten pending restricted dimval", "CONFIDENTIAL" not in pg and "EXEC-99" not in pg)
    check("NB63r3 N2: ... the restricted audience still sees it", "CONFIDENTIAL" in sl.field_page(conn, "plan_code", "restricted"))
    check("NB63r3: an approved internal note on plan_code is still listed for internal",
          all(n["text"] in pg for n in sl._rows(conn, "SELECT text FROM sem_context WHERE subject = 'field:plan_code' AND approval = 'approved'")))


def t81_nb63r3_flag_fields_read_the_field_gate():
    """NB63 round 3 (Antigravity, PR 1206, N3): a flag's declared fields are read through _readable_field, the fail-closed field
    gate, never straight from sem_fields.sensitivity. An AI downgrade on a never-approved restricted field opens no flag."""
    conn, _ = fresh()
    AI = dict(origin="inferred", source="ai")
    F = "field:new_sec"
    sl.admit_rows(conn, "t", [("term:new_sec", "meaning", "x"), ("term:new_sec", "type", "text"), ("term:new_sec", "owner", "t")],
                  "2099-01-02T00:00:00Z")
    sl.admit_rows(conn, "f", [(F, "label", "New sec"), (F, "role", "dimension"), (F, "entity_kind", "member"),
                              (F, "source_attr", "new_sec"), (F, "sensitivity", "restricted")], "2099-01-02T00:00:00Z",
                  policy={"name": "pending", "auto_approve": ()})
    sl.admit_rows(conn, "ai-sens", [(F, "sensitivity", "public")], "2099-01-03T00:00:00Z", **AI)
    check("NB63r3 N3: the field gate keeps the downgraded field closed", not sl._readable_field(conn, "new_sec", "internal"))
    G = "flag:f_downgraded"
    sl.admit_rows(conn, "flag", [(G, "flag_label", "Downgraded"), (G, "flag_kind", "member"), (G, "flag_sensitivity", "public"),
                                 (G, "flag_fields", "new_sec"), (G, "flag_keys", "member:SECRET-KEY-77")], "2099-01-04T00:00:00Z")
    check("NB63r3 N3: the flag declaring the downgraded field is closed", not sl._attr_readable(conn, G, None, "internal"))
    check("NB63r3 N3: object_page of the flag doesn't show its keys", "SECRET-KEY-77" not in sl.object_page(conn, G, "internal"))
    check("NB63r3 N3: ... the restricted audience reads it", "SECRET-KEY-77" in sl.object_page(conn, G, "restricted"))
    G2 = "flag:f_by_attr"
    sl.admit_rows(conn, "flag2", [(G2, "flag_label", "By attr"), (G2, "flag_kind", "member"), (G2, "flag_sensitivity", "public"),
                                  (G2, "flag_fields", "new_sec_attr"), (G2, "flag_keys", "member:SECRET-KEY-78")], "2099-01-05T00:00:00Z")
    F2 = "field:new_sec2"
    sl.admit_rows(conn, "f2", [(F2, "label", "New sec 2"), (F2, "role", "dimension"), (F2, "entity_kind", "member"),
                               (F2, "source_attr", "new_sec_attr"), (F2, "sensitivity", "restricted")], "2099-01-05T00:00:00Z",
                  policy={"name": "pending", "auto_approve": ()})
    sl.admit_rows(conn, "ai-sens2", [(F2, "sensitivity", "public")], "2099-01-06T00:00:00Z", **AI)
    check("NB63r3 N3: a flag naming a source_attr read by a downgraded field is closed",
          "SECRET-KEY-78" not in sl.object_page(conn, G2, "internal"))


def t81_nb63r3_every_listing_passes_the_gate():
    """NB63 round 3 (closing the class): every audience-taking listing passes the same fail-closed gate as the page of what
    it lists: trace of a field or its term, links on a folder page, export_model and model_graph for an audience, and a key
    set on a flag whose declared field was downgraded by an AI on a never-approved row."""
    conn, _ = fresh()
    AI = dict(origin="inferred", source="ai")
    PEND = {"policy": {"name": "p", "auto_approve": ()}}
    check("NB63r3: trace of a restricted field's row is refused for internal",
          sl.trace(conn, "field:birth_year", sl.P + "label", audience="internal")["status"] == "refused: audience"
          and sl.trace(conn, "field:birth_year", sl.P + "label", audience="restricted")["status"] == "ok")
    check("NB63r3: trace of a restricted field's dictionary term is refused for internal",
          sl.trace(conn, "term:birth_year", "meaning", audience="internal")["status"] == "refused: audience"
          and "not readable" in sl.object_page(conn, "term:birth_year", "internal"))
    check("NB63r3: an internal field's term stays readable", sl.trace(conn, "term:plan_code", "meaning", audience="internal")["status"] == "ok")
    folders = {r["path"] for r in sl._rows(conn, "SELECT path FROM sem_display_paths WHERE field = 'birth_year'")}
    for path in sorted(folders)[:1]:
        sl.admit_rows(conn, "folder", [("folder:" + path, "label", "a folder")], "2099-01-01T00:00:00Z")
        pg = sl.object_page(conn, "folder:" + path, "internal")
        check("NB63r3: a folder page doesn't link a restricted field for internal", "field:birth_year" not in pg)
        check("NB63r3: ... and does for restricted", "field:birth_year" in sl.object_page(conn, "folder:" + path, "restricted"))
    N, D = "note:n_rw", "dimval:dv_rw"
    sl.admit_rows(conn, "n", [(N, "subject", "field:birth_year"), (N, "note_kind", "caveat"), (N, "note_text", "SECRET-N")], "2099-01-02T00:00:00Z", **PEND)
    sl.admit_rows(conn, "d", [(D, "dim_field", "birth_year"), (D, "dim_value", "X1"), (D, "value_meaning", "SECRET-D")], "2099-01-02T00:00:00Z", **PEND)
    pid = sl.propose(conn, "field:birth_year", "label", "SECRET-P", "ui:steward", "2099-01-02T00:00:00Z")
    sl.admit_rows(conn, "ai", [(N, "subject", "field:plan_code"), (D, "dim_field", "plan_code"), (pid, "subject", "field:plan_code")],
                  "2099-01-03T00:00:00Z", **AI)
    m = json.dumps(sl.export_model(conn, "9999-12-31T23:59:59Z", audience="internal"), default=str)
    check("NB63r3: export_model for internal lists no rewritten restricted note, value or proposal", "SECRET" not in m)
    check("NB63r3: export_model for internal lists no restricted field", '"field": "birth_year"' not in m)
    full = json.dumps(sl.export_model(conn, "9999-12-31T23:59:59Z"), default=str)
    check("NB63r3: the default (widest) export_model still lists them", all(x in full for x in ("SECRET-N", "SECRET-D", "SECRET-P")))
    check("NB63r3: model_graph for internal leaves the restricted field out",
          "field:birth_year" not in {n["id"] for n in sl.model_graph(conn, "internal")["nodes"]}
          and "field:birth_year" in {n["id"] for n in sl.model_graph(conn)["nodes"]})
    F = "field:new_sec3"
    sl.admit_rows(conn, "t", [("term:new_sec3", "meaning", "x"), ("term:new_sec3", "type", "text"), ("term:new_sec3", "owner", "t")],
                  "2099-01-04T00:00:00Z")
    sl.admit_rows(conn, "f", [(F, "label", "s"), (F, "role", "dimension"), (F, "entity_kind", "member"), (F, "source_attr", "new_sec3"),
                              (F, "sensitivity", "restricted")], "2099-01-04T00:00:00Z", **PEND)
    sl.admit_rows(conn, "ai-s", [(F, "sensitivity", "public")], "2099-01-05T00:00:00Z", **AI)
    keys = sl._rows(conn, "SELECT entity FROM current WHERE entity GLOB 'member:*' LIMIT 1")[0]["entity"]
    sl.admit_rows(conn, "flag", [("flag:f_ks", "flag_kind", "member"), ("flag:f_ks", "flag_sensitivity", "public"),
                                 ("flag:f_ks", "flag_fields", "new_sec3"), ("flag:f_ks", "flag_keys", keys)], "2099-01-06T00:00:00Z")
    check("NB63r3: a key set on a flag declaring a downgraded field is refused for internal",
          sl.keyset(conn, "flag:f_ks", "member", audience="internal")["status"] != "ok")


GATED_VIEWS = ("sem_context", "sem_notes", "sem_dimvals", "sem_proposals")


def _audience_gate_bypasses():
    """Every place an audience-taking function of semantic_layer.py reads metadata past the gate: a sem_context, sem_notes,
    sem_dimvals or sem_proposals query that isn't the SQL argument of _gated() (round 4: the one audience reader; it was
    _listed()), or a read of a field's stored sensitivity (the bare key "sensitivity", or a sem_fields query naming it)
    anywhere but _gate_reading, the one place a gate reading is judged, and _gate_field, which writes that reading over
    the pivot's. A function takes an audience when it has an `audience` parameter or reads req["audience"]."""
    import ast
    import re
    path = sl.__file__
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src)
    sens_sql = re.compile(r"(?<![\w.])sensitivity(?!\w)")
    out = []
    for fn in tree.body:
        if not isinstance(fn, ast.FunctionDef) or fn.name in ("_gate_reading", "_gate_field"):
            continue
        args = [a.arg for a in fn.args.args + fn.args.kwonlyargs]
        body = ast.get_source_segment(src, fn)
        if "audience" not in args and not re.search(r"req(?:\[|\.get\()[\"']audience", body):
            continue
        listed, docs = set(), set()
        for node in ast.walk(fn):   # docstrings say what the gate is; they read nothing
            if isinstance(node, ast.FunctionDef) and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
                docs.add(id(node.body[0].value))
        for node in ast.walk(fn):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "_gated" and len(node.args) > 3:
                listed |= {id(n) for a in node.args[1:4] for n in ast.walk(a)}   # the source it names and its SQL
        for node in ast.walk(fn):
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)) or id(node) in docs:
                continue
            v = node.value
            if any(view in v for view in GATED_VIEWS) and id(node) not in listed:
                out.append("%s (line %d) reads %s outside _gated()" % (fn.name, node.lineno, next(x for x in GATED_VIEWS if x in v)))
            if v == "sensitivity" or ("sem_fields" in v and sens_sql.search(v)):
                out.append("%s (line %d) reads a stored sensitivity outside the gate" % (fn.name, node.lineno))
    return out


def t81_nb63r3_audience_functions_go_through_the_gate():
    """NB63 round 3 (structural): three review rounds found the same leak class: an audience-taking function listing
    notes, dimension values or proposals, or judging a field by sem_fields.sensitivity, without the fail-closed gate
    (_listed/_listable, _entity_readable, _readable_field). This test reads semantic_layer.py and fails on any such read."""
    bad = _audience_gate_bypasses()
    for b in bad:
        print("  gate bypass:", b)
    check("NB63r3: no audience-taking function reads metadata past the gate (%d found)" % len(bad), not bad)


def t82_nb63r4_b1_edge_listings_pass_the_edge_gate():
    """NB63 round 4, B1 (Antigravity, PR 1206): every edge listing (pairings, folders, joins, k.why links, model_graph)
    passes the edge's own gate, the gate of every endpoint it ever named, not only its current endpoints. An edge with
    no endpoints fails closed."""
    conn, _ = fresh()
    AI = dict(origin="inferred", source="ai")
    PEND = {"policy": {"name": "p", "auto_approve": ()}}
    at = lambda d: "2099-01-%02dT00:00:00Z" % d
    E1, E2, E3, E4 = "edge:e_pair_sec", "edge:e_fold_sec", "edge:e_join_sec", "edge:e_surf_sec"
    sl.admit_rows(conn, "p", [(E1, "from", "field:birth_year"), (E1, "kind", sl.P + "avoid_with"), (E1, "to", "field:plan_code"),
                              (E1, "rule", "SECRET-PAIR-888"),
                              (E2, "from", "field:birth_year"), (E2, "kind", sl.P + "in_folder"), (E2, "to", "folder:SECRET-BOARD-FOLDER"),
                              (E3, "from", "field:birth_year"), (E3, "kind", sl.P + "joins"), (E3, "to", "kind:member"),
                              (E3, "rule", "SECRET-JOIN-777"),
                              (E4, "from", "field:birth_year"), (E4, "kind", sl.P + "describes"), (E4, "to", "surface:tall"),
                              (E4, "rule", "SECRET-SURF-LINK")], at(2), **PEND)
    m = json.dumps(sl.export_model(conn, "9999-12-31T23:59:59Z", audience="internal"), default=str)
    check("NB63r4 B1: a pending join naming a restricted field isn't listed for internal, before any rewrite", "SECRET-JOIN-777" not in m)
    sl.admit_rows(conn, "ai", [(E1, "from", "field:zip3"), (E2, "from", "field:plan_code"), (E3, "from", "kind:hwclm"),
                               (E4, "from", "kind:member")], at(3), **AI)
    for e in (E1, E2, E3, E4):
        check("NB63r4 B1: the rewritten edge's own page stays closed (%s)" % e, "not readable" in sl.object_page(conn, e, "internal"))
    pg = sl.field_page(conn, "plan_code", "internal")
    check("NB63r4 B1: field_page lists no rewritten pairing or folder", "SECRET" not in pg)
    m = json.dumps(sl.export_model(conn, "9999-12-31T23:59:59Z", audience="internal"), default=str)
    check("NB63r4 B1: export_model lists no rewritten pairing, folder or join", "SECRET" not in m)
    g = json.dumps(sl.model_graph(conn, "internal"), default=str)
    check("NB63r4 B1: model_graph draws no rewritten edge or folder", "SECRET" not in g)
    check("NB63r4 B1: a surface page links no rewritten edge", "SECRET" not in sl.object_page(conn, "surface:tall", "internal"))
    full = json.dumps(sl.export_model(conn, "9999-12-31T23:59:59Z"), default=str)
    check("NB63r4 B1: ... the restricted audience still reads them", all(x in full for x in ("SECRET-PAIR-888", "SECRET-JOIN-777", "SECRET-BOARD")))
    check("NB63r4 B1: approved pairings and folders are still listed for internal",
          "paid_amount" in json.dumps(sl.export_model(conn, "9999-12-31T23:59:59Z", audience="internal")["pairings"])
          and sl.export_model(conn, "9999-12-31T23:59:59Z", audience="internal")["display_paths"])
    O = "edge:e_orphan"
    sl.admit_rows(conn, "o", [(O, "rule", "SECRET-ORPHAN-EDGE"), (O, "kind", sl.P + "avoid_with")], at(4), **PEND)
    check("NB63r4 B1: an edge with no endpoints fails closed", not sl._listable(conn, O, "internal")
          and "SECRET" not in sl.object_page(conn, O, "internal"))


def t82_nb63r4_b2_trace_links_pass_the_gate():
    """NB63 round 4, B2 (Antigravity, PR 1206): trace's links pass the same edge gate as every other listing."""
    conn, _ = fresh()
    E = "edge:e_appr_sec"
    sl.admit_rows(conn, "e", [(E, "from", "field:plan_code"), (E, "kind", sl.P + "avoid_with"), (E, "to", "field:birth_year"),
                              (E, "rule", "SECRET-TRACE-LINK-555")], "2099-01-02T00:00:00Z")
    check("NB63r4 B2: field_page hides the approved pairing with a restricted field", "SECRET" not in sl.field_page(conn, "plan_code", "internal"))
    t = json.dumps(sl.trace(conn, "field:plan_code", sl.P + "label", audience="internal"), default=str)
    check("NB63r4 B2: trace links don't name the restricted pairing", "SECRET" not in t and "birth_year" not in t)
    t = json.dumps(sl.trace(conn, "field:plan_code", sl.P + "label", audience="restricted"), default=str)
    check("NB63r4 B2: ... the restricted audience reads it", "SECRET-TRACE-LINK-555" in t)


def t82_nb63r4_b3_export_holds_caveats_and_sensitivity():
    """NB63 round 4, B3 (Antigravity, PR 1206): export_model's hold counts list only attributes the audience may read
    (an undeclared one denies); a field's caveat_count counts only the notes the audience is shown; its sensitivity is
    the gate's reading, never the pivot's latest value."""
    conn, _ = fresh()
    AI = dict(origin="inferred", source="ai")
    PEND = {"policy": {"name": "p", "auto_approve": ()}}
    m0 = sl._rows(conn, "SELECT entity FROM current WHERE entity GLOB 'member:*' LIMIT 1")[0]["entity"]
    conn.execute("INSERT INTO holds (batch_id, source_row, entity, attr, value, code, reason, held_at) VALUES ('hb', '1', ?, 'birth_date', '1950', 'HOLD-BY', 'x', '2099-01-02T00:00:00Z')", (m0,))
    conn.execute("INSERT INTO holds (batch_id, source_row, entity, attr, value, code, reason, held_at) VALUES ('hb', '1', ?, 'ssn', '123', 'HOLD-SSN', 'x', '2099-01-02T00:00:00Z')", (m0,))
    conn.execute("INSERT INTO holds (batch_id, source_row, entity, attr, value, code, reason, held_at) VALUES ('hb', '1', ?, 'plan_code', 'Z', 'HOLD-PC', 'x', '2099-01-02T00:00:00Z')", (m0,))
    ex = sl.export_model(conn, "9999-12-31T23:59:59Z", audience="internal")
    codes = {h["code"] for h in ex["hold_counts"]}
    check("NB63r4 B3: export hold_counts drop a restricted and an undeclared attribute for internal", not codes & {"HOLD-BY", "HOLD-SSN"})
    check("NB63r4 B3: ... and keep a readable one", "HOLD-PC" in codes)
    check("NB63r4 B3: ... the restricted export keeps the restricted one",
          "HOLD-BY" in {h["code"] for h in sl.export_model(conn, "9999-12-31T23:59:59Z")["hold_counts"]})
    N = "note:n_cc"
    sl.admit_rows(conn, "n", [(N, "subject", "field:birth_year"), (N, "note_kind", "caveat"), (N, "note_text", "SECRET")], "2099-01-03T00:00:00Z", **PEND)
    sl.admit_rows(conn, "ai", [(N, "subject", "field:plan_code")], "2099-01-04T00:00:00Z", **AI)
    ex = sl.export_model(conn, "9999-12-31T23:59:59Z", audience="internal")
    pc = [f for f in ex["fields"] if f["field"] == "plan_code"][0]
    listed = [c for c in ex["context"] if c["subject"] == "field:plan_code" and c["kind"] in ("caveat", "breaks")]
    check("NB63r4 B3: caveat_count counts only the caveats listed (%s vs %d)" % (pc["caveat_count"], len(listed)), pc["caveat_count"] == len(listed))
    F = "field:sec_dg"
    sl.admit_rows(conn, "t", [("term:sec_dg", "meaning", "x"), ("term:sec_dg", "type", "text"), ("term:sec_dg", "owner", "t")], "2099-01-05T00:00:00Z")
    sl.admit_rows(conn, "f", [(F, "label", "s"), (F, "role", "dimension"), (F, "entity_kind", "member"), (F, "source_attr", "sec_dg"),
                              (F, "sensitivity", "internal")], "2099-01-05T00:00:00Z", **PEND)
    sl.admit_rows(conn, "ai-s", [(F, "sensitivity", "public")], "2099-01-06T00:00:00Z", **AI)
    ex = sl.export_model(conn, "9999-12-31T23:59:59Z", audience="internal")
    f = [x for x in ex["fields"] if x["field"] == "sec_dg"]
    check("NB63r4 B3: export sensitivity is the gate's reading, not the AI's public", f and f[0]["sensitivity"] == "internal")


def t82_nb63r4_b4_flag_gate_is_current_and_terms_follow_source_attr():
    """NB63 round 4, B4 (Antigravity, PR 1206): a restriction applies retroactively, so a flag read as of an earlier time
    passes today's gate too; a term is gated by every field that reads its attribute, not only the field of its name."""
    conn, _ = fresh()
    G = "flag:f_retro"
    sl.admit_rows(conn, "f1", [(G, "flag_label", "Retro"), (G, "flag_kind", "member"), (G, "flag_sensitivity", "internal"),
                               (G, "flag_fields", "plan_code"), (G, "flag_keys", "member:SECRET-RETRO-88")], "2099-01-02T00:00:00Z")
    sl.admit_rows(conn, "f2", [(G, "flag_sensitivity", "restricted")], "2099-01-03T00:00:00Z")
    check("NB63r4 B4: the restricted flag's page is closed to internal", "SECRET" not in sl.object_page(conn, G, "internal"))
    t = sl.trace(conn, G, sl.P + "flag_keys", known_at="2099-01-02T12:00:00Z", audience="internal")
    check("NB63r4 B4: trace as of before the restriction is refused too", t["status"] == "refused: audience" and "SECRET" not in json.dumps(t))
    check("NB63r4 B4: ... the restricted audience reads the history",
          "SECRET" in json.dumps(sl.trace(conn, G, sl.P + "flag_keys", known_at="2099-01-02T12:00:00Z", audience="restricted")))
    check("NB63r4 B4: term:birth_date (read by restricted birth_year) is closed to internal",
          "not readable" in sl.object_page(conn, "term:birth_date", "internal")
          and sl.trace(conn, "term:birth_date", "meaning", audience="internal")["status"] == "refused: audience")
    F = "field:patient_dob"
    sl.admit_rows(conn, "t", [("term:secret_dob", "meaning", "SECRET-HIPAA-DOB-MEANING"), ("term:secret_dob", "type", "text"),
                              ("term:secret_dob", "owner", "privacy")], "2099-01-04T00:00:00Z")
    sl.admit_rows(conn, "f", [(F, "label", "DOB"), (F, "role", "dimension"), (F, "entity_kind", "member"), (F, "source_attr", "secret_dob"),
                              (F, "sensitivity", "restricted")], "2099-01-04T00:00:00Z")
    check("NB63r4 B4: a term read by a restricted field of another name is closed to public",
          "SECRET" not in sl.object_page(conn, "term:secret_dob", "public")
          and sl.trace(conn, "term:secret_dob", "meaning", audience="public")["status"] == "refused: audience")
    check("NB63r4 B4: ... and open to restricted", "SECRET" in sl.object_page(conn, "term:secret_dob", "restricted"))
    check("NB63r4 B4: an internal field's term stays open to internal", "not readable" not in sl.object_page(conn, "term:plan_code", "internal"))


def t82_nb63r4_export_samples_plan_at_the_export_audience():
    """NB63 round 4 (Codex BEAST): export_model's sample plans are planned at the export's audience, never wider: a public
    export lists no fields, so its samples answer nothing either."""
    conn, _ = fresh()
    ex = sl.export_model(conn, "9999-12-31T23:59:59Z", sample_requests=[dict(Q)], audience="public")
    check("NB63r4: a public export lists no fields", ex["fields"] == [])
    check("NB63r4: ... and its sample is refused at public, as direct planning is",
          ex["sample_plans"][0]["status"] == sl.plan(conn, dict(Q, audience="public"), record=False)["status"] != "answered")
    ex = sl.export_model(conn, "9999-12-31T23:59:59Z", sample_requests=[dict(Q, audience="restricted")], audience="internal")
    check("NB63r4: a sample never plans wider than its export (Codex r4: the nested request's own audience)",
          ex["sample_plans"][0]["request"]["audience"] == "internal" and ex["sample_plans"][0]["status"] == "answered")


def t82_nb63r4_unapproved_payload_on_approved_pages():
    """NB63 round 4 (Antigravity note P3a/P3c): an unapproved display row on an approved flag or note page passes the
    entity's gate read over every gate value it ever held (pending ones included): a pending batch that names a stricter
    gate and a new payload never shows the payload. Approved rows stay readable."""
    conn, _ = fresh()
    AI = dict(origin="inferred", source="ai")
    G = "flag:f_pend"
    sl.admit_rows(conn, "f1", [(G, "flag_label", "Pend"), (G, "flag_kind", "member"), (G, "flag_sensitivity", "internal"),
                               (G, "flag_fields", "plan_code"), (G, "flag_keys", "member:OPEN-KEY-1")], "2099-01-02T00:00:00Z")
    sl.admit_rows(conn, "ai", [(G, "flag_sensitivity", "restricted"), (G, "flag_keys", "member:SECRET-PEND-KEY")], "2099-01-03T00:00:00Z", **AI)
    pg = sl.object_page(conn, G, "internal")
    check("NB63r4 P3a: the approved flag page stays open with its approved keys", "OPEN-KEY-1" in pg)
    check("NB63r4 P3a: ... but never shows the pending payload beside a pending stricter gate", "SECRET" not in pg)
    t = json.dumps(sl.trace(conn, G, sl.P + "flag_keys", audience="internal"), default=str)
    check("NB63r4 P3a: trace shows no pending payload either", "SECRET" not in t and "OPEN-KEY-1" in t)
    N = "note:n_pend"
    sl.admit_rows(conn, "n", [(N, "subject", "field:plan_code"), (N, "note_kind", "caveat"), (N, "note_text", "open text")], "2099-01-04T00:00:00Z")
    sl.admit_rows(conn, "ai-n", [(N, "subject", "field:birth_year"), (N, "note_text", "SECRET-PENDING-NOTE-TEXT")], "2099-01-05T00:00:00Z", **AI)
    pg = sl.object_page(conn, N, "internal")
    check("NB63r4 P3c: the approved note page stays open", "open text" in pg)
    check("NB63r4 P3c: ... without the pending payload", "SECRET" not in pg)
    t = json.dumps(sl.trace(conn, N, sl.P + "note_text", audience="internal"), default=str)
    check("NB63r4 P3c: trace shows no pending payload", "SECRET" not in t and "open text" in t)
    check("NB63r4 P3c: ... the restricted audience reads it", "SECRET" in sl.object_page(conn, N, "restricted"))


def t82_nb63r4_ossie_layer_rows_pass_the_gate():
    """NB63 round 4 (Antigravity note P7): Ossie's layer_rows reads the semantic rows through the audience gate, never
    straight from current rows and a field's stored sensitivity."""
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sl.__file__)), "..", "modules", "ossie"))
    try:
        import ossie_bridge as ob
    except ImportError as exc:   # PyYAML is optional for the bridge's JSON path; say so rather than skip silently
        check("NB63r4 P7: ossie_bridge imports (%s)" % exc, False)
        return
    conn, _ = fresh()
    AI = dict(origin="inferred", source="ai")
    PEND = {"policy": {"name": "p", "auto_approve": ()}}
    F = "field:sec_h1b"
    sl.admit_rows(conn, "t", [("term:sec_h1b", "meaning", "SECRET-TERM"), ("term:sec_h1b", "type", "text"), ("term:sec_h1b", "owner", "t")],
                  "2099-01-02T00:00:00Z")
    sl.admit_rows(conn, "f", [(F, "label", "SECRET-H1B"), (F, "role", "dimension"), (F, "entity_kind", "member"), (F, "source_attr", "sec_h1b"),
                              (F, "sensitivity", "restricted")], "2099-01-02T00:00:00Z", **PEND)
    sl.admit_rows(conn, "ai-s", [(F, "sensitivity", "public")], "2099-01-03T00:00:00Z", **AI)
    N, D = "note:n_os", "dimval:dv_os"
    sl.admit_rows(conn, "n", [(N, "subject", "field:birth_year"), (N, "note_kind", "caveat"), (N, "note_text", "SECRET-N1")], "2099-01-03T00:00:00Z", **PEND)
    sl.admit_rows(conn, "d", [(D, "dim_field", "birth_year"), (D, "dim_value", "X1"), (D, "value_meaning", "SECRET-N2")], "2099-01-03T00:00:00Z", **PEND)
    pid = sl.propose(conn, "field:birth_year", "label", "SECRET-H1A", "ui:steward", "2099-01-03T00:00:00Z")
    sl.admit_rows(conn, "ai", [(N, "subject", "field:plan_code"), (D, "dim_field", "plan_code"), (pid, "subject", "field:plan_code")],
                  "2099-01-04T00:00:00Z", **AI)
    rows, kept, withheld, readable = ob.layer_rows(conn, "internal")
    text = json.dumps([list(r) for r in rows], default=str)
    check("NB63r4 P7: Ossie layer_rows for internal carries no downgraded field, rewritten note, value or proposal",
          not [x for x in ("SECRET-H1B", "SECRET-N1", "SECRET-N2", "SECRET-H1A", "SECRET-TERM") if x in text])
    check("NB63r4 P7: ... the downgraded field is withheld", "sec_h1b" in withheld and "sec_h1b" not in kept)
    check("NB63r4 P7: ... and an internal field is kept", "plan_code" in kept)


# ---------------------------------------------------------------- NB63 round 5 (PR 1206): Antigravity R4 blockers and known gaps

AT5 = lambda d: "2099-01-%02dT00:00:00Z" % d
PEND5 = {"policy": {"name": "p", "auto_approve": ()}}
AI5 = dict(origin="inferred", source="ai")


def t83_nb63r5_b1_one_flag_rule_at_every_entry_point():
    """NB63 round 5, R4-B1 (Antigravity, PR 1206): a flag restricted later is restricted as of every earlier known_at, at
    every entry point: trace, keyset, key_filter and plan alike (one rule, _flag_readable)."""
    conn, _ = fresh()
    G = "flag:f_retro_ks"
    sl.admit_rows(conn, "f1", [(G, "flag_label", "Retro"), (G, "flag_kind", "member"), (G, "flag_sensitivity", "internal"),
                               (G, "flag_fields", "plan_code"), (G, "flag_keys", "member:P008")], AT5(2))
    sl.admit_rows(conn, "f2", [(G, "flag_sensitivity", "restricted")], AT5(3))
    T = "2099-01-02T12:00:00Z"
    check("NB63r5 B1: trace as of before the restriction is refused (round 4)",
          sl.trace(conn, G, sl.P + "flag_keys", known_at=T, audience="internal")["status"] == "refused: audience")
    ks = sl.keyset(conn, "flag(f_retro_ks)", "member", known_at=T, audience="internal")
    sl._drop_keyset(conn, ks)
    check("NB63r5 B1: keyset as of before the restriction is refused (%s)" % ks["status"], ks["status"] != "ok" and "P008" not in json.dumps(ks, default=str))
    kf = sl.key_filter(conn, "member", "flag(f_retro_ks)", cutoff=T, audience="internal", record=False)
    check("NB63r5 B1: key_filter too (%s)" % kf.get("status"), kf.get("status") != "ok" and "P008" not in json.dumps(kf, default=str))
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"], "known_at": T, "audience": "internal",
                       "keyset": {"kind": "member", "expr": "flag(f_retro_ks)"}}, record=False)
    check("NB63r5 B1: plan too (%s)" % r["status"], r["status"] != "answered" and not r.get("rows"))
    ks = sl.keyset(conn, "flag(f_retro_ks)", "member", known_at=T, audience="restricted")
    sl._drop_keyset(conn, ks)
    check("NB63r5 B1: ... the restricted audience still evaluates it", ks["status"] == "ok" and ks["count"] == 1)
    F = "flag:f_retro_ff"
    sl.admit_rows(conn, "f3", [(F, "flag_label", "RetroFF"), (F, "flag_kind", "member"), (F, "flag_sensitivity", "internal"),
                               (F, "flag_fields", "plan_code"), (F, "flag_keys", "member:P008")], AT5(4))
    sl.admit_rows(conn, "f4", [(F, "flag_fields", "plan_code|birth_year")], AT5(5))
    ks = sl.keyset(conn, "flag(f_retro_ff)", "member", known_at="2099-01-04T12:00:00Z", audience="internal")
    sl._drop_keyset(conn, ks)
    check("NB63r5 B1: a flag field restricted later applies retroactively to keyset (%s)" % ks["status"], ks["status"] != "ok")
    ks = sl.keyset(conn, "flag(f_retro_ff)", "member", known_at="2099-01-04T12:00:00Z", audience="restricted")
    sl._drop_keyset(conn, ks)
    check("NB63r5 B1: ... and stays open to restricted", ks["status"] == "ok")


def t83_nb63r5_b2_stitch_mart_refusals_name_through_the_gate():
    """NB63 round 5, R4-B2 (Antigravity, PR 1206): stitch's Q1c refusals after conformance name only the mart fields the
    audience may list (every message goes through _named)."""
    conn, _ = fresh()
    M = "mart:m_stitch_sec"
    sl.admit_rows(conn, "m", [(M, "mart_subject", "Finance"), (M, "mart_fields", "pmpm|paid_amount|member_months|birth_year")], AT5(2))
    r = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month"], "mart": M, "audience": "internal"}, record=False)
    text = json.dumps(r, default=str)
    check("NB63r5 B2: the stitch refusal names no restricted mart field (%s)" % r["status"], r["status"] != "answered" and "birth_year" not in text)
    r = sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month"], "mart": M, "audience": "restricted"}, record=False)
    check("NB63r5 B2: ... the restricted audience reads them", "birth_year" in json.dumps(r, default=str))


def t83_nb63r5_b3_needs_pairing_text_passes_the_edge_gate():
    """NB63 round 5, R4-B3 (Antigravity, PR 1206): a needs pairing still refuses, but its rule text and the field it needs
    are shown only where the pairing edge itself is listable, as for avoid_with."""
    conn, _ = fresh()
    E = "edge:e_needs_sec"
    sl.admit_rows(conn, "e", [(E, "from", "field:paid_amount"), (E, "kind", sl.P + "needs"), (E, "to", "field:plan_code"),
                              (E, "rule", "SECRET-NEEDS-REASON-999")], AT5(2))
    sl.admit_rows(conn, "ai", [(E, "to", "field:birth_year")], AT5(3), **AI5)
    check("NB63r5 B3: the pairing edge isn't listable by internal", not sl._listable(conn, E, "internal"))
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": [], "audience": "internal"}, record=False)
    check("NB63r5 B3: the needs rule still refuses (%s)" % r["status"], r["status"] == "refused: pairing")
    check("NB63r5 B3: ... without its text", "SECRET" not in json.dumps(r, default=str))
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": [], "audience": "restricted"}, record=False)
    check("NB63r5 B3: ... the restricted audience reads it", "SECRET-NEEDS-REASON-999" in json.dumps(r, default=str))


def t83_nb63r5_b4_edges_gate_on_join_attributes_and_data_endpoints():
    """NB63 round 5, R4-B4 (Antigravity, PR 1206): an edge is listable only when every join attribute it ever named passes
    the attribute gate on its from-kind (Ossie layer_rows' rule), and a data entity is listable only when the audience may
    read some attribute of its kind; so a join on a restricted key and a link between two members are closed to an
    audience that can't read them."""
    conn, _ = fresh()
    sl.admit_rows(conn, "t", [("term:secret_ssn_key", "meaning", "x"), ("term:secret_ssn_key", "type", "text"),
                              ("term:secret_ssn_key", "owner", "t"),
                              ("field:secret_ssn_key", "label", "SSN key"), ("field:secret_ssn_key", "role", "dimension"),
                              ("field:secret_ssn_key", "entity_kind", "hwclm"), ("field:secret_ssn_key", "source_attr", "secret_ssn_key"),
                              ("field:secret_ssn_key", "sensitivity", "restricted")], AT5(2))
    J = "edge:join-secret-ssn"
    sl.admit_rows(conn, "j", [(J, "from", "kind:hwclm"), (J, "kind", sl.P + "joins"), (J, "to", "kind:provider"),
                              (J, "join_from", "secret_ssn_key"), (J, "cardinality", "many_to_one"), (J, "rule", "SECRET-SSN-JOIN-RULE")], AT5(2))
    outs = {"export_model": sl.export_model(conn, "9999-12-31T23:59:59Z", audience="internal")["relationships"],
            "model_graph": sl.model_graph(conn, "internal"), "object_page": sl.object_page(conn, J, "internal"),
            "trace": sl.trace(conn, J, "rule", audience="internal"), "kind page": sl.object_page(conn, "kind:hwclm", "internal")}
    for name, o in outs.items():
        t = json.dumps(o, default=str)
        check("NB63r5 B4: %s doesn't show a join on a restricted key" % name, "SECRET-SSN" not in t and "secret_ssn_key" not in t)
    check("NB63r5 B4: ... the restricted audience reads it", "SECRET-SSN-JOIN-RULE" in sl.object_page(conn, J, "restricted"))
    check("NB63r5 B4: an approved join on a readable key is still listed",
          "join-hwclm-member" in json.dumps(sl.export_model(conn, "9999-12-31T23:59:59Z", audience="internal")["relationships"]))
    L = "edge:fam-link"
    sl.admit_rows(conn, "l", [(L, "from", "member:P008"), (L, "kind", sl.P + "related"), (L, "to", "member:P001"),
                              (L, "rule", "SECRET-PATIENT-FAMILY-LINK")], AT5(3))
    for name, o in (("member page", sl.object_page(conn, "member:P008", "public")), ("edge page", sl.object_page(conn, L, "public")),
                    ("model_graph", sl.model_graph(conn, "public"))):
        t = json.dumps(o, default=str)
        check("NB63r5 B4: public %s shows no link between members it can't read" % name, "SECRET" not in t and "P001" not in t)
    check("NB63r5 B4: ... internal (which reads member attributes) does", "SECRET-PATIENT-FAMILY-LINK" in sl.object_page(conn, "member:P008", "internal"))


def t83_nb63r5_b5_field_counts_are_the_gates_counts():
    """NB63 round 5, R4-B5 (Antigravity, PR 1206): a field's hold_count counts the open holds on its own (kind, attribute)
    that the audience may read, never holds on another kind or an undeclared attribute; hierarchy_capable counts only
    fields the audience may list."""
    conn, _ = fresh()
    ex = lambda: {f["field"]: f for f in sl.export_model(conn, "9999-12-31T23:59:59Z", audience="internal")["fields"]}
    before = ex()["plan_code"]
    page0 = sl.field_page(conn, "plan_code", "internal")
    c1 = sl._rows(conn, "SELECT entity FROM current WHERE entity GLOB 'hwclm:*' LIMIT 1")[0]["entity"]
    conn.execute("INSERT INTO holds (batch_id, source_row, entity, attr, value, code, reason, held_at) VALUES"
                 " ('hx', '1', ?, 'plan_code', 'Z', 'HOLD-X', 'x', ?)", (c1, AT5(2)))
    after = ex()["plan_code"]
    check("NB63r5 B5: a hold on another kind doesn't count on the field (%s -> %s)" % (before["hold_count"], after["hold_count"]),
          after["hold_count"] == before["hold_count"])
    check("NB63r5 B5: ... nor on its page", sl.field_page(conn, "plan_code", "internal") == page0)
    sl.admit_rows(conn, "h", [("field:sec_rollup", "label", "SECRET"), ("field:sec_rollup", "role", "dimension"),
                              ("field:sec_rollup", "entity_kind", "member"), ("field:sec_rollup", "source_attr", "zip3"),
                              ("field:sec_rollup", "hierarchy_parent", "plan_code"), ("field:sec_rollup", "sensitivity", "restricted")], AT5(3))
    check("NB63r5 B5: a restricted field's hierarchy_parent doesn't flip hierarchy_capable for internal",
          ex()["plan_code"]["hierarchy_capable"] == before["hierarchy_capable"])
    full = {f["field"]: f for f in sl.export_model(conn, "9999-12-31T23:59:59Z")["fields"]}
    check("NB63r5 B5: ... the restricted audience sees it", full["plan_code"]["hierarchy_capable"] == 1)


def t83_nb63r5_gap_wiki_pages_pass_the_gate():
    """NB63 round 5 (Antigravity known gap): the kernel's wiki_pages has no audience (its docstring says so); the semantic
    layer's wiki_pages builds the same pages through the dictionary and relationship gates."""
    conn, _ = fresh()
    pages = sl.wiki_pages(conn, "internal")
    check("NB63r5 wiki: internal gets no page for a restricted field's terms", "birth_date.md" not in pages and "birth_year.md" not in pages)
    check("NB63r5 wiki: ... and keeps an internal one", "plan_code.md" in pages and "birth_date" not in pages["index.md"])
    check("NB63r5 wiki: restricted gets them", "birth_date.md" in sl.wiki_pages(conn, "restricted"))


def t83_nb63r5_gap_object_page_is_no_existence_oracle():
    """NB63 round 5 (Antigravity known gap): object_page asks the gate before it counts rows, so an entity the audience
    can't list reads the same whether it exists or not, and a data entity of a kind the audience can't read shows no
    count of hidden rows."""
    conn, _ = fresh()
    S = "flag:secret_exists"
    sl.admit_rows(conn, "f", [(S, "flag_label", "x"), (S, "flag_kind", "member"), (S, "flag_sensitivity", "restricted"),
                              (S, "flag_keys", "member:P008")], AT5(2))
    a = sl.object_page(conn, S, "internal").replace(S, "X")
    b = sl.object_page(conn, "flag:secret_missing", "internal").replace("flag:secret_missing", "X")
    check("NB63r5 _recorded: a missing and an unreadable flag read the same (%r, %r)" % (a, b), a == b)
    pg = sl.object_page(conn, "member:P008", "public")
    check("NB63r5 _recorded: a member page at public counts no hidden rows", not any(ch.isdigit() for ch in pg.replace("P008", "")))


def t83_nb63r5_gap_proposal_hash_is_gated():
    """NB63 round 5 (Antigravity known gap): a proposal's content hash covers every row on it, so it is shown only where
    every one of those rows passes the row gate; a pending row an audience can't read never changes the hash it sees."""
    conn, _ = fresh()
    pid = sl.propose(conn, "field:plan_code", "label", "Plan", "ui:steward", AT5(2))
    sl.accept_proposal(conn, pid, "alice", AT5(2))
    h = lambda aud: [p for p in sl.export_model(conn, "9999-12-31T23:59:59Z", audience=aud)["proposals"] if p["entity"] == pid]
    before = h("internal")
    check("NB63r5 hash: the proposal and its hash are listed for internal", before and before[0]["content_hash"])
    sl.admit_rows(conn, "ai", [(pid, "subject", "field:birth_year")], AT5(3), **AI5)
    after = h("internal")
    check("NB63r5 hash: a pending restricted row never shows as a new hash to internal (%s)" % after,
          not after or after[0]["content_hash"] in (None, before[0]["content_hash"]))
    full = h("restricted")
    check("NB63r5 hash: ... restricted sees the new hash", full and full[0]["content_hash"] == sl.proposal_hash(conn, pid))


def t83_nb63r5_gap_batch_gate_reads_engine_holds():
    """NB63 round 5 (Antigravity known gap): a batch is readable only when every row it delivered and every hold the engine
    wrote for it passes the gate."""
    conn, _ = fresh()
    m0 = "member:P008"
    sl.admit_rows(conn, "eh-batch", [(m0, "plan_code", "HMO-ADV")], AT5(2))
    check("NB63r5 batch: a batch of readable rows is readable", sl._batch_readable(conn, "eh-batch", "internal"))
    conn.execute("INSERT INTO holds (batch_id, source_row, entity, attr, value, code, reason, held_at) VALUES"
                 " ('eh-batch', '9', ?, 'birth_date', '1950-01-01', 'HOLD-EH', 'x', ?)", (m0, AT5(2)))
    check("NB63r5 batch: ... not once the engine held a restricted row in it", not sl._batch_readable(conn, "eh-batch", "internal"))
    check("NB63r5 batch: ... restricted still reads it", sl._batch_readable(conn, "eh-batch", "restricted"))


def t83_nb63r5_gap_source_attr_divergence_is_a_documented_contract():
    """NB63 round 5 (Antigravity P7, source_attr divergence): two approved fields on one attribute at different
    sensitivities. The contract, written as a row in kernel/rows/audience-gaps.csv: a field's answers follow its own
    gate (CL-C78, t36: a restricted field beside an open one never bricks it), and a read of the attribute outside any
    field follows the strictest field reading it. This test pins both halves and the row, so changing one is a decision."""
    import csv
    import os
    conn, _ = fresh()
    sl.admit_rows(conn, "t", [("term:dob_open", "meaning", "x"), ("term:dob_open", "type", "text"), ("term:dob_open", "owner", "t"),
                              ("field:dob_open", "label", "DOB"), ("field:dob_open", "role", "dimension"),
                              ("field:dob_open", "entity_kind", "member"), ("field:dob_open", "source_attr", "birth_date"),
                              ("field:dob_open", "transform", "none"), ("field:dob_open", "sensitivity", "internal")], AT5(2))
    check("NB63r5 P7: the open field follows its own gate (C78)", sl._readable_field(conn, "dob_open", "internal"))
    check("NB63r5 P7: the attribute follows the strictest field reading it",
          not sl._readable(conn, "birth_date", "member", "internal")
          and sl.trace(conn, "member:P008", "birth_date", audience="internal")["status"] == "refused: audience")
    with open(os.path.join(os.path.dirname(os.path.abspath(sl.__file__)), "rows", "audience-gaps.csv"), encoding="utf-8") as f:
        gaps = {r["gap"]: r for r in csv.DictReader(f)}
    check("NB63r5 P7: ... and the contract is a row with a why", gaps.get("source_attr divergence", {}).get("status") == "by design"
          and "t36" in gaps["source_attr divergence"]["why"])


def t83_nb63r5_gap_ossie_export_imported_passes_the_gate():
    """NB63 round 5 (Antigravity known gap): Ossie's export_imported with an audience emits only the objects that audience
    may list; with none it is the import round trip of the file as it came in (its row in audience-sources.csv says why)."""
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sl.__file__)), "..", "modules", "ossie"))
    import ossie_bridge as ob
    doc = {"version": ob.OSSIE_VERSION, "name": "pairs", "datasets": [
        {"name": "lines", "source": "s.lines", "primary_key": ["line_id"], "fields": [
            {"name": "line_id", "expression": {"sql": "line_id"}}, {"name": "ssn", "expression": {"sql": "ssn"}}]}]}
    rows, rec = ob.import_doc(doc)
    c = k.connect(real_clock=False)
    sl.install(c, "2025-01-01T00:00:00Z")
    ob.install(c, "2025-01-01T00:00:00Z")
    ob.admit(c, rows, "in", "2025-12-01T00:00:00Z")
    fe = [r[0] for r in rows if r[0].startswith("field:") and r[0].endswith("ssn")][0]
    sl.admit_rows(c, "steward", [(fe, "label", "SECRET-SSN"), (fe, "sensitivity", "restricted")], "2025-12-02T00:00:00Z")
    check("NB63r5 ossie: export_imported for internal carries no restricted field",
          "SECRET-SSN" not in json.dumps(ob.export_imported(c, audience="internal")))
    check("NB63r5 ossie: ... restricted does", "SECRET-SSN" in json.dumps(ob.export_imported(c, audience="restricted")))


def t83_nb63r5_messages_name_through_the_gate():
    """NB63 round 5 (structural): a refusal or status message is an audience output too. The structural reader reports a
    name-bearing value (a key kernel/rows/audience-names.csv lists) formatted into a message outside _named()/_names();
    checked here by injecting one."""
    import ast
    src = ("def f(conn, req):\n    a = req['audience']\n    step('Q', 'refused', ', '.join(mart_rows['fields']))\n"
           "    step('Q', 'refused', ', '.join(_names(conn, 'field:', mart_rows['fields'], a)))\n")
    bad = _message_names(ast.parse(src), src, "t")
    check("NB63r5: an injected raw mart field list in a message is reported, the gated one isn't (%s)" % bad,
          len(bad) == 1 and "line 3" in bad[0])


def _message_names(tree, src, prefix):
    """NB63 round 5: refusal and status messages are audience outputs. In every audience-taking function, the messages it
    builds (a step's detail, a stop or finish status, the value of a status, detail, reason or refusal_reason key, in a
    dict or an assignment) are read for a name-bearing value: a subscript or .get() whose key kernel/rows/audience-names.csv
    lists (a mart's fields, a pairing's to_field or rule, a join's join_from, an endpoint). Each one must sit inside a
    _named() or _names() call, the gate for a name in text, which shows a neutral placeholder where the entity isn't
    listable. Returns the ones that don't."""
    import ast
    import csv
    import os
    import re
    here = os.path.dirname(os.path.abspath(sl.__file__))
    with open(os.path.join(here, "rows", "audience-names.csv"), encoding="utf-8") as f:
        keys = {r["key"] for r in csv.DictReader(f)}
    msg_keys = {"status", "detail", "reason", "refusal_reason"}
    out = []
    for fn in tree.body:
        if not isinstance(fn, ast.FunctionDef):
            continue
        args = [a.arg for a in fn.args.args + fn.args.kwonlyargs]
        body = ast.get_source_segment(src, fn)
        if "audience" not in args and not re.search(r"req(?:\[|\.get\()[\"']audience", body):
            continue
        msgs = []
        for node in ast.walk(fn):
            if isinstance(node, ast.Call):
                name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
                at = {"step": 2, "stop": 0, "finish": 1}.get(name)
                if at is not None and len(node.args) > at:
                    msgs.append(node.args[at])
            elif isinstance(node, ast.Dict):
                msgs += [v for kk, v in zip(node.keys, node.values) if isinstance(kk, ast.Constant) and kk.value in msg_keys]
            elif isinstance(node, ast.Assign):
                msgs += [node.value for t in node.targets if isinstance(t, ast.Subscript)
                         and isinstance(t.slice, ast.Constant) and t.slice.value in msg_keys]
        for m in msgs:
            gated = {id(x) for n in ast.walk(m) if isinstance(n, ast.Call) and getattr(n.func, "id", None) in ("_named", "_names")
                     for x in ast.walk(n)}
            gated |= {id(x) for n in ast.walk(m) for c in ([n.test] if isinstance(n, ast.IfExp) else n.ifs if isinstance(n, ast.comprehension)
                                                         else []) for x in ast.walk(c)}   # a condition decides; it isn't shown
            for n in ast.walk(m):
                key = None
                if isinstance(n, ast.Subscript):
                    key = n.slice
                elif isinstance(n, ast.Call) and getattr(n.func, "attr", None) == "get" and n.args:
                    key = n.args[0]
                if isinstance(key, ast.BinOp) and isinstance(key.right, ast.Constant):   # P + "flag_fields"
                    key = key.right
                if isinstance(key, ast.Constant) and key.value in keys and id(n) not in gated:
                    out.append("%s%s (line %d) puts %s in a message outside _named()" % (prefix, fn.name, n.lineno, key.value))
    return out


def _audience_source_reads():
    """Both directions of the one audience gate (NB63 round 4), read from the code: every read an audience-taking function
    of semantic_layer.py or ossie_bridge.py makes of a store table, a sem_* view, a k.* read helper or a listed semantic
    layer helper. Returns problems: a source that kernel/rows/audience-sources.csv doesn't classify (a new view or path
    fails here until someone writes its row), and a listed source read past _gated() by a function its row's raw_in
    doesn't name. A function takes an audience when it has an `audience` parameter or reads req["audience"]."""
    import ast
    import csv
    import os
    import re
    here = os.path.dirname(os.path.abspath(sl.__file__))
    with open(os.path.join(here, "rows", "audience-sources.csv"), encoding="utf-8") as f:
        rows = {r["source"]: r for r in csv.DictReader(f)}
    raw_in = {s: {x for x in (r["raw_in"] or "").split("|") if x} for s, r in rows.items()}
    c = k.connect(real_clock=False)
    sl.install(c, "2099-01-01T00:00:00Z")
    tables = {n for (n,) in c.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")}
    out = ["%s (a store table or view) has no row in audience-sources.csv" % t for t in sorted(tables - set(rows))]
    out += ["%s: unknown gate %r" % (s, r["gate"]) for s, r in rows.items() if r["gate"] not in sl.SOURCE_GATES]
    out += ["%s: a helper row with no reader in _SOURCE_READERS" % s for s, r in rows.items()
            if r["kind"] == "helper" and s not in sl._SOURCE_READERS]
    helpers = {s for s, r in rows.items() if r["kind"] in ("helper", "plan")}
    read_re = re.compile(r"\b(?:FROM|JOIN)\s+([A-Za-z_]\w*)")
    for path, prefix in ((sl.__file__, ""), (os.path.join(here, "..", "modules", "ossie", "ossie_bridge.py"), "ossie_bridge.")):
        src = open(path, encoding="utf-8").read()
        out += _message_names(ast.parse(src), src, prefix)   # NB63 round 5: messages are audience outputs too
        for fn in ast.parse(src).body:
            if not isinstance(fn, ast.FunctionDef) or fn.name == "_gated":
                continue
            args = [a.arg for a in fn.args.args + fn.args.kwonlyargs]
            body = ast.get_source_segment(src, fn)
            if "audience" not in args and not re.search(r"req(?:\[|\.get\()[\"']audience", body):
                continue
            name = prefix + fn.name
            docs, gated = set(), {}
            for node in ast.walk(fn):
                if isinstance(node, (ast.FunctionDef, ast.Lambda)) and isinstance(getattr(node, "body", None), list) \
                        and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
                    docs.add(id(node.body[0].value))
            for node in ast.walk(fn):
                f = node.func if isinstance(node, ast.Call) else None
                if f is not None and (getattr(f, "id", None) == "_gated" or getattr(f, "attr", None) == "_gated"):
                    s = node.args[1].value if len(node.args) > 1 and isinstance(node.args[1], ast.Constant) else None
                    if s not in rows:
                        out.append("%s (line %d) calls _gated on %r, which has no row" % (name, node.lineno, s))
                    for a in node.args[2:] + [kw.value for kw in node.keywords]:
                        gated.update({id(n): s for n in ast.walk(a)})
            for node in ast.walk(fn):
                found = []
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
                    found = [t for t in read_re.findall(node.value) if t in tables or t in rows or t.startswith("sem_")]
                elif isinstance(node, ast.Call):
                    f = node.func
                    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "k" and not f.attr[:1].isupper():
                        found = ["k." + f.attr]
                    elif isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "sl" and f.attr in helpers:
                        found = [f.attr]
                    elif isinstance(f, ast.Name) and f.id in helpers:
                        found = [f.id]
                for s in found:
                    if s not in rows:
                        out.append("%s (line %d) reads %s, which has no row in audience-sources.csv" % (name, node.lineno, s))
                    elif gated.get(id(node)) != s and name not in raw_in[s]:
                        out.append("%s (line %d) reads %s past _gated()" % (name, node.lineno, s))
    return out


def t82_nb63r4_one_audience_gate_as_rows():
    """NB63 round 4 (structural, both directions): every audience-facing source is a row in kernel/rows/audience-sources.csv
    (the column holding the entities to gate, and the gate rule), and every audience-taking function reads a listed source
    only through _gated(), the one reader those rows drive, unless the source's row names the function in raw_in (a read
    that decides and is never listed, with the reason in the row). A new view, table or k.* read helper fails here until
    someone classifies it."""
    bad = _audience_source_reads()
    for b in bad:
        print("  audience source:", b)
    check("NB63r4: every audience source is classified and read through the gate (%d found)" % len(bad), not bad)


if __name__ == "__main__":
    tests = [v for kk, v in sorted(globals().items()) if kk.startswith("t") and kk[1:2].isdigit() and callable(v)]
    for t in tests:
        t()
    print("%d tests, %d checks, %d failed" % (len(tests), CHECKS["n"], len(CHECKS["failed"])))
    sys.exit(1 if CHECKS["failed"] or CHECKS["n"] == 0 else 0)
