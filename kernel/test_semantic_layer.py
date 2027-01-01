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
        check("audience precedes numeric validation " + expr,   # NB63 round 8: one placeholder, missing or unreadable (R7-B1)
              denied["status"] == "%s: deny by default" % sl._placeholder("term:" + hidden, "public"))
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
    # blind read 2026-12-26 (BUG-03): definitions are read as they are now, so a question about an earlier time says how
    # many definition rows it couldn't have had then, instead of passing them off as what was known
    first = conn.execute("SELECT MIN(learned_at) FROM store WHERE entity LIKE 'field:%'").fetchone()[0]
    early = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"], "known_at": "2025-01-01T00:00:00Z"},
                    record=False)
    check("a question about a time before the model was defined counts the definitions learned after it",
          first > "2025-01-01T00:00:00Z" and early["versions"]["definitions_after_cutoff"] > 0)
    check("...and a question about now counts none", r["versions"]["definitions_after_cutoff"] == 0)
    extra = conn.execute("SELECT COUNT(*) FROM store WHERE entity LIKE 'note:%' OR entity LIKE 'surface:%'"
                         " OR entity LIKE 'mart:%' OR entity LIKE 'flag:%'").fetchone()[0]
    every = conn.execute("SELECT COUNT(*) FROM store WHERE " + sl.MODEL_ROWS).fetchone()[0] + extra
    check("...and it counts notes, surfaces, marts and flags too, as the definition revision does (review of v0.3.9)",
          extra > 0 and sl.definitions_after(conn, "0001-01-01T00:00:00Z") == every)
    # second pass on v0.3.9 (Antigravity): the cutoff is read the one way every reader reads it (_cutoff), so a minutes
    # cutoff on a seconds store still sees a definition learned 30 seconds into that minute, and a non-time is refused
    sl.admit_rows(conn, "late-def", [("term:z_late_def", "meaning", "a late definition"), ("term:z_late_def", "type", "text")],
                  "2199-01-01T00:00:30Z")
    check("a definition learned at 00:00:30Z counts as after a cutoff of 00:00Z",
          sl.definitions_after(conn, "2199-01-01T00:00Z") == 2)
    for bad in ("", "not-a-time", "2099-99-99T99:99Z"):
        try:
            sl.definitions_after(conn, bad)
            refused_bad = False
        except k.Refusal:
            refused_bad = True
        check("a cutoff of %r is refused, not read as now" % bad, refused_bad)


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
    check("restricted end of a path is refused",   # NB63 round 8: by the one placeholder, no level
          sl._placeholder("term:x", "internal") in sl.keyset(conn, "via(member_key/birth_date) < 1950-01-01", "hwclm")["status"])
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
    check("a key set that reads nothing is refused", "reads no attribute" in sl.keyset(conn, "not anyattr(unit=NOPE)", "member", audience="restricted")["status"])
    check("... below the widest audience it reads as deny by default (Morning Terrain 12-28: as a restricted match does)",
          sl.keyset(conn, "not anyattr(unit=NOPE)", "member")["status"].endswith("deny by default"))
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
    check("an unknown object says not recorded", "not recorded" in sl.object_page(conn, "folder:nope"))
    check("an unknown surface reads as an unreadable one (NB63 round 7: surfaces have a gate)",
          sl.object_page(conn, "surface:nope").replace("surface:nope", "X") == sl.object_page(conn, "surface:nope2").replace("surface:nope2", "X"))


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
    # NB63 round 9, R8-B2: plan's rule on a direct call too: the widest audience is told the name is unknown, a narrower
    # one (the default 'internal') reads a missing ratio as it reads an unreadable one
    check("direct stitch with unknown ratio refused cleanly",
          sl.stitch(conn, {"measures": ["no_such_ratio"], "audience": "restricted"}, record=False)["status"] == "refused: unknown name")
    check("direct stitch with unknown ratio refused as audience below the widest",
          sl.stitch(conn, {"measures": ["no_such_ratio"]}, record=False)["status"] == "refused: audience")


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
    # break 7), so the overlap this test needs downstream arrives the way it still can, from a later source (a source
    # restating its own period trims it since kernel v0.3.9; two sources disagreeing stay a conflict)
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
    # NB63 round 8: a mart whose scope flag the audience can't read (missing, proposed or restricted: they read the same)
    # is refused at Q1c exactly as a missing mart is
    check("unresolved marks-only flag fails closed at Q5b (%s)" % r_missing["status"], r_missing["status"] == "refused: unknown mart")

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
          r_prop["status"] == "refused: unknown mart")   # NB63 round 8, as above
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
          sl.keyset(conn, "flag:secret_marks", "member", audience="internal")["status"] == "%s: deny by default" % sl._placeholder("flag:x", "internal")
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
          sl.keyset(conn, "flag:launder", "member", audience="internal")["status"] == "%s: deny by default" % sl._placeholder("flag:x", "internal")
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
    # NB63 round 11 (R10-B3): the flag gate reads the kinds of the keys a flag holds, so the flag itself is now closed to
    # public (one placeholder, deny by default) before its keys are read; either refusal exposes no member
    r_pub = sl.keyset(conn, "flag:pub_esc", "member", audience="public")
    check("public-tagged flag cannot expose members when public has no readable member attributes (%s)" % r_pub["status"],
          ("unknown or unreadable by 'public'" in r_pub["status"] or r_pub["status"] == "%s: deny by default" % sl._placeholder("flag:x", "public"))
          and "count" not in r_pub and "sample" not in r_pub)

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
          ks_hist_int["status"] != "ok" and sl._placeholder("term:x", "internal") in ks_hist_int["status"])   # NB63 round 8: no level
    r_2_int = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_hist_unpub",
                             "known_at": "2099-02-15T00:00:00Z", "audience": "internal",
                             "keyset": {"kind": "member", "expr": "anyattr(unit=SECRET_TAG)"}}, record=False)
    check("2: mart Q1c fails closed on historical restricted anyattr() for internal audience",
          r_2_int["status"].startswith("refused: key set") and sl._placeholder("term:x", "internal") in r_2_int["status"])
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
    # (the owner, which may change under a key; since kernel v0.3.9 a unit binds its key like the meaning, C8)
    conn, _ = fresh()
    def _unit_counts(known_at=None, valid_on=None, units=("OLD", "NEW")):
        return tuple(sl.keyset(conn, "has(sex) and anyattr(owner=%s)" % u, "member",
                               known_at=known_at, valid_on=valid_on, audience="restricted")["count"] for u in units)
    sl.admit_rows(conn, "c08-2b-unit-1", [("term:sex", "owner", "OLD")], "2099-01-01T00:00:00Z")
    check("2B: February and current anyattr() both see (51, 0) before March dictionary edit",
          _unit_counts("2099-02-01T00:00:00Z") == (51, 0) and _unit_counts(None) == (51, 0))
    sl.admit_rows(conn, "c08-2b-unit-2", [("term:sex", "owner", "NEW")], "2099-03-01T00:00:00Z")
    check("2B: March dictionary edit leaves February anyattr() unchanged at (51, 0) while current becomes (0, 51)",
          _unit_counts("2099-02-01T00:00:00Z") == (51, 0) and _unit_counts(None) == (0, 51))
    n_vo = sl.keyset(conn, "has(sex)", "member", valid_on="2024-03-15", audience="restricted")["count"]
    check("2B: valid_on + historical known_at keeps February at (%d, 0) and current at (0, %d)" % (n_vo, n_vo),
          n_vo > 0 and _unit_counts("2099-02-01T00:00:00Z", valid_on="2024-03-15") == (n_vo, 0)
          and _unit_counts(None, valid_on="2024-03-15") == (0, n_vo))
    # Proposed dictionary edit waiting beside approved term row must stay invisible until approved
    sl.admit_rows(conn, "c08-2b-unit-prop", [("term:sex", "owner", "PROP")], "2099-03-15T00:00:00Z",
                  origin="inferred", policy={"name": "prop-only", "auto_approve": ()})
    check("2B: proposed dictionary edit does not match anyattr() before approval",
          _unit_counts(None, units=("OLD", "NEW", "PROP")) == (0, 51, 0)
          and _unit_counts("2099-02-01T00:00:00Z", units=("OLD", "NEW", "PROP")) == (51, 0, 0))
    k.approve(conn, "term:sex", "steward", "dec-2b-unit-prop", "2099-04-01T00:00:00Z", attr="owner")
    check("2B: approving proposed edit updates current to (0, 0, 51) while keeping Feb and Mar snapshots intact",
          _unit_counts("2099-02-01T00:00:00Z", units=("OLD", "NEW", "PROP")) == (51, 0, 0)
          and _unit_counts("2099-03-20T00:00:00Z", units=("OLD", "NEW", "PROP")) == (0, 51, 0)
          and _unit_counts(None, units=("OLD", "NEW", "PROP")) == (0, 0, 51))

    # --- 2C: dictionary edit on a restricted attribute (fact constant) enforces audience & mart at known_at ---
    conn, _ = fresh()
    sl.admit_rows(conn, "c08-2c-dict", [
        ("term:secret_dt", "meaning", "restricted secret date"), ("term:secret_dt", "type", "text"),
        ("term:secret_dt", "owner", "HIST_TAG"),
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
    sl.admit_rows(conn, "c08-2c-edit", [("term:secret_dt", "owner", "CUR_TAG")], "2099-03-01T00:00:00Z")
    ks_2c_feb_old = sl.keyset(conn, "sex = M and anyattr(owner=HIST_TAG)", "member",
                              known_at="2099-02-15T00:00:00Z", audience="internal")
    check("2C: historical anyattr(HIST_TAG) refuses restricted attr for internal even after March edit to CUR_TAG",
          ks_2c_feb_old["status"] != "ok" and sl._placeholder("term:x", "internal") in ks_2c_feb_old["status"])
    ks_2c_feb_new = sl.keyset(conn, "sex = M and anyattr(owner=CUR_TAG)", "member",
                              known_at="2099-02-15T00:00:00Z", audience="internal")
    # Morning Terrain 12-28 (R8-N1): below the widest audience, matching no attribute reads as a restricted match does,
    # deny by default, so internal can't tell the two apart; the restricted audience sees the 0 matches
    check("2C: historical anyattr(CUR_TAG) does not see March edit in February (no match reads as deny at internal)",
          ks_2c_feb_new["status"] == ks_2c_feb_old["status"])
    ks_2c_feb_new_r = sl.keyset(conn, "sex = M and anyattr(owner=CUR_TAG)", "member", known_at="2099-02-15T00:00:00Z", audience="restricted")
    check("2C: ... and the restricted audience sees it match nothing in February", ks_2c_feb_new_r["status"] == "ok" and ks_2c_feb_new_r["count"] == 0)
    r_2c_unpub = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_2c_unpub",
                                "known_at": "2099-02-15T00:00:00Z", "audience": "restricted",
                                "keyset": {"kind": "member", "expr": "anyattr(owner=HIST_TAG)"}}, record=False)
    check("2C: historical mart Q1c refuses unpublished attr matched by superseded HIST_TAG",
          r_2c_unpub["status"] == "refused: outside the mart")
    r_2c_pub = sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "m_2c_pub",
                              "known_at": "2099-02-15T00:00:00Z", "audience": "restricted",
                              "keyset": {"kind": "member", "expr": "anyattr(owner=HIST_TAG)"}}, record=False)
    check("2C positive: historical mart publishing secret_field answers anyattr(HIST_TAG) for restricted audience",
          r_2c_pub["status"] == "answered" and bool(r_2c_pub["rows"]))
    ks_2c_cur_new = sl.keyset(conn, "sex = M and anyattr(owner=CUR_TAG)", "member", audience="internal")
    ks_2c_cur_old = sl.keyset(conn, "sex = M and anyattr(owner=HIST_TAG)", "member", audience="internal")
    ks_2c_cur_old_r = sl.keyset(conn, "sex = M and anyattr(owner=HIST_TAG)", "member", audience="restricted")
    check("2C: current anyattr(CUR_TAG) refuses restricted attr, and current anyattr(HIST_TAG) reads the same at internal",
          ks_2c_cur_new["status"] != "ok" and sl._placeholder("term:x", "internal") in ks_2c_cur_new["status"]
          and ks_2c_cur_old["status"] == ks_2c_cur_new["status"])
    check("2C: ... while the restricted audience sees current anyattr(HIST_TAG) match nothing",
          ks_2c_cur_old_r["status"] == "ok" and ks_2c_cur_old_r["count"] == 0)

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
    # a unit binds its key (kernel v0.3.9, C8), so the FTE reading is its own key over the same source attribute
    copy = [("field:fte_paid", a, v) for a, v in conn.execute(
                "SELECT attr, value FROM current WHERE entity = 'field:paid_amount'")] + \
           [("term:fte_paid", a, "FTE" if a == "unit" else v) for a, v in conn.execute(
                "SELECT attr, value FROM current WHERE entity = 'term:paid_amount'")]
    sl.admit_rows(conn, "fte-unit", copy, at)
    q = dict(q, measures=["fte_paid"])
    r = sl.plan(conn, dict(q, shape="tree"))
    check("fractional sum", r["rows"][0]["fte_paid"] == 0.003903)
    check("fractional graph", [n["weight"] for n in r["graph"]["nodes"]] == [0.003903] * 2)
    for op in ("avg", "percentile"):
        changes = [("field:fte_paid", "aggregation", op), ("field:fte_paid", "additivity", "non_additive")]
        if op == "percentile":
            changes.append(("field:fte_paid", "percentile_of", "50"))
        sl.admit_rows(conn, "fte-" + op, changes, at)
        check("fractional " + op, sl.plan(conn, q)["rows"][0]["fte_paid"] == 0.001301)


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
    its own; the semantic layer's own conflict checks see the same store as before. Each layer is its own source:
    since kernel v0.3.9 a source's later period trims its own earlier one (blind read BUG-02), and it is two sources
    disagreeing that these tests mean."""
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
                      origin=origin, source="semantic-model" if i == 0 else "semantic-model-layer%d" % i)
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
    """NB63 round 4 (Codex): export_model's sample plans are planned at the export's audience, never wider: a public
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



# ---------------------------------------------------------------- NB63 round 6 (PR 1206): Antigravity R5 blockers

def t84_nb63r6_b1_returned_mart_passes_the_gate():
    """NB63 round 6, R5-B1 (Antigravity, PR 1206): the mart block plan() and stitch() return is an audience output, like
    the Q1c step beside it: a mart the audience can't list shows no subject or scope there."""
    conn, _ = fresh()
    M = "mart:m_secret_subj"
    sl.admit_rows(conn, "m", [(M, "mart_subject", "SECRET-EXEC-COMP-SUBJECT"), (M, "mart_fields", "paid_amount|pmpm|member_months|birth_year"),
                              (M, "mart_surfaces", "surface:tall")], AT5(2))
    check("NB63r6 B1: the mart isn't listable by internal", not sl._listable(conn, M, "internal"))
    for m in ("paid_amount", "pmpm"):
        r = sl.plan(conn, {"measures": [m], "dimensions": [], "mart": M, "audience": "internal"}, record=False)
        check("NB63r6 B1: %s's response (%s) carries no mart subject (%s)" % (m, r["status"], r.get("mart")),
              "SECRET-EXEC-COMP-SUBJECT" not in json.dumps(r, default=str))
        r = sl.plan(conn, {"measures": [m], "dimensions": [], "mart": M, "audience": "restricted"}, record=False)
        check("NB63r6 B1: ... the restricted audience reads it (%s)" % m, (r.get("mart") or {}).get("subject") == "SECRET-EXEC-COMP-SUBJECT")


def t84_nb63r6_b1_returned_structures_are_audience_outputs():
    """NB63 round 6, R5-B1 (structural): a value an audience function places in the structure it returns (out[key] = ...,
    a returned dict) is an audience output, like a message: a name-bearing value there passes _named()/_names(), unless it
    comes from a row _gated() already passed. Checked by injection."""
    import ast
    src = ("def f(conn, req):\n    a = req['audience']\n    out = {}\n"
           "    out['mart'] = {'subject': mart_rows['subject']}\n"
           "    out['m2'] = {'subject': _named(conn, mart_rows['entity'], a, mart_rows['subject'])}\n"
           "    out['m3'] = [r['subject'] for r in _gated(conn, 'sem_context', a, 'SELECT * FROM sem_context')]\n"
           "    def inner(x):\n        return x['subject'] == 1\n"
           "    return {'edge': e['edge']}\n")
    bad = _message_names(ast.parse(src), src, "t")
    check("NB63r6: an injected raw mart subject in the returned structure, and a raw returned edge, are reported (%s)" % bad,
          len(bad) == 2 and "line 4" in bad[0] and "line 9" in bad[1])


def t84_nb63r6_b2_dated_flag_gate_is_one_rule():
    """NB63 round 6, R5-B2 (Antigravity, PR 1206): a flag's gate is every value each gate row holds, in every validity
    period, as known today (and as of known_at when asked): valid_on narrows the flag's keys, never its gate. keyset,
    key_filter and plan refuse a flag restricted from a later date, as trace and object_page do."""
    conn, _ = fresh()
    F = "flag:f_dated_sens"
    sl.admit_rows(conn, "f", [(F, "flag_label", "Dated"), (F, "flag_kind", "member"), (F, "flag_fields", "plan_code"),
                              (F, "flag_keys", "member:P008"), (F, "flag_sensitivity", "internal", "2099-02-01", "2099-02-09"),
                              (F, "flag_sensitivity", "restricted", "2099-02-10", "2099-12-31")], AT5(2))
    check("NB63r6 B2: trace refuses internal", sl.trace(conn, F, sl.P + "flag_keys", audience="internal")["status"] == "refused: audience")
    check("NB63r6 B2: object_page refuses internal", "not readable" in sl.object_page(conn, F, "internal"))
    ks = sl.keyset(conn, "flag(f_dated_sens)", "member", valid_on="2099-02-05", audience="internal")
    sl._drop_keyset(conn, ks)
    check("NB63r6 B2: keyset valid on a day the flag was internal is refused too (%s)" % ks["status"],
          ks["status"] != "ok" and "P008" not in json.dumps(ks, default=str))
    kf = sl.key_filter(conn, "member", "flag(f_dated_sens)", valid_on="2099-02-05", audience="internal", record=False)
    check("NB63r6 B2: key_filter too (%s)" % kf.get("status"), kf.get("status") != "ok" and "P008" not in json.dumps(kf, default=str))
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"], "audience": "internal",
                       "keyset": {"kind": "member", "expr": "flag(f_dated_sens)", "valid_on": "2099-02-05"}}, record=False)
    check("NB63r6 B2: plan too (%s)" % r["status"], r["status"] != "answered" and not r.get("rows"))
    ks = sl.keyset(conn, "flag(f_dated_sens)", "member", valid_on="2099-02-05", audience="restricted")
    sl._drop_keyset(conn, ks)
    check("NB63r6 B2: ... the restricted audience evaluates it (%s)" % ks["status"], ks["status"] == "ok" and ks["count"] == 1)
    check("NB63r6 B2: ... and reads its page", "P008" in sl.object_page(conn, F, "restricted"))


def t84_nb63r6_b3_field_rows_name_fields_through_the_gate():
    """NB63 round 6, R5-B3 (Antigravity, PR 1206): a field row names other fields (hierarchy_parent, group_of); each such
    column (kernel/rows/audience-names.csv) shows only the fields the audience may list, and hierarchy_capable is read
    after that, so a restricted parent neither shows nor flips it."""
    conn, _ = fresh()
    ex = lambda aud: {f["field"]: f for f in sl.export_model(conn, "9999-12-31T23:59:59Z", audience=aud)["fields"]}
    before = ex("internal")["plan_code"]
    sl.admit_rows(conn, "h", [("field:plan_code", "hierarchy_parent", "birth_year"), ("field:plan_code", "group_of", "birth_year")], AT5(2))
    after = ex("internal")["plan_code"]
    check("NB63r6 B3: export_model shows no restricted hierarchy_parent or group_of (%s, %s)" % (after["hierarchy_parent"], after["group_of"]),
          "birth_year" not in json.dumps(after))
    check("NB63r6 B3: ... and hierarchy_capable doesn't flip (%s -> %s)" % (before["hierarchy_capable"], after["hierarchy_capable"]),
          after["hierarchy_capable"] == before["hierarchy_capable"])
    check("NB63r6 B3: ... field_page neither", "birth_year" not in sl.field_page(conn, "plan_code", "internal"))
    G = "field:pgroup"
    sl.admit_rows(conn, "g", [("term:pgroup", "meaning", "a group"), ("term:pgroup", "type", "text"), ("term:pgroup", "owner", "t"),
                              (G, "label", "Group"), (G, "role", "dimension"), (G, "entity_kind", "member"), (G, "source_attr", "zip3"),
                              (G, "transform", "parent"), (G, "group_of", "birth_year"), (G, "sensitivity", "internal")], AT5(3))
    r = sl.plan(conn, {"measures": ["member_months"], "dimensions": ["pgroup"], "audience": "internal"}, record=False)
    # C100-02: a parent level whose group_of the audience can't read is refused at resolve, as a field it can't read is
    check("NB63r6 B3: a broken group_of chain's refusal (%s) names no restricted field" % r["status"],
          r["status"] == "refused: audience" and "birth_year" not in json.dumps(r, default=str))
    r = sl.plan(conn, {"measures": ["member_months"], "dimensions": ["pgroup"], "audience": "restricted"}, record=False)
    check("NB63r6 B3: ... the restricted audience reads it", "birth_year" in json.dumps(r["steps"], default=str))
    full = ex("restricted")["plan_code"]
    check("NB63r6 B3: ... the restricted audience reads both", full["hierarchy_parent"] == "birth_year" and full["group_of"] == "birth_year"
          and full["hierarchy_capable"] == 1)


def t84_nb63r6_b4_missing_mart_and_term_read_as_unreadable():
    """NB63 round 6, R5-B4 (Antigravity, PR 1206): a mart and a term fail closed when missing, as the other kinds do, so
    object_page and _named read the same for a missing one and an unreadable one; and an attribute is 'an attribute'."""
    conn, _ = fresh()
    M = "mart:m_sec_ex"
    sl.admit_rows(conn, "m", [(M, "mart_subject", "x"), (M, "mart_fields", "paid_amount|birth_year")], AT5(2))
    for a, b in ((M, "mart:m_no_such"), ("term:birth_date", "term:no_such_term")):
        pa = sl.object_page(conn, a, "internal").replace(a, "X")
        pb = sl.object_page(conn, b, "internal").replace(b, "X")
        check("NB63r6 B4: object_page reads the same for unreadable %s and missing %s (%r, %r)" % (a, b, pa, pb), pa == pb)
        na, nb = sl._named(conn, a, "internal"), sl._named(conn, b, "internal")
        check("NB63r6 B4: _named reads the same for them (%r, %r)" % (na, nb), na == nb)
    check("NB63r6 B4: an attribute is 'an attribute' (%s)" % sl._named(conn, "term:no_such_term", "internal"),
          sl._named(conn, "term:no_such_term", "internal") == "(an attribute not readable by 'internal')")
    check("NB63r6 B4: ... a readable term and mart still list", sl._listable(conn, "term:plan_code", "internal")
          and "plan_code" in sl.object_page(conn, "term:plan_code", "internal"))



def _r7_mart(conn, M, scope, at, fields="paid_amount|pmpm|member_months|birth_year|plan_code", subject="SECRET-EXEC-COMP-SUBJECT"):
    sl.admit_rows(conn, M, [(M, "mart_subject", subject), (M, "mart_fields", fields), (M, "mart_surfaces", "surface:tall"),
                            (M, "mart_scope", scope), (M, "mart_scope_kind", "member")], at)


def t85_nb63r7_b1_mart_scope_passes_the_mart_gate():
    """NB63 round 7, R6-B1 (Antigravity, PR 1206): a mart's scope is text the mart owns. On a mart the audience can't
    list, plan() and stitch() fold the scope into the key set they apply, and the returned key set, the Q5b step, the
    alternatives and a scope refusal's status named it (the scope, the mart, the scope's flag) beside a redacted
    out['mart']. Each passes the mart's gate now; the restricted audience still reads them."""
    conn, _ = fresh()
    M = "mart:m_secret_subj"
    _r7_mart(conn, M, "plan_code = HMO-ADV", AT5(2))
    check("NB63r7 B1: the mart isn't listable by internal", not sl._listable(conn, M, "internal"))
    for fn, m, ks in ((sl.plan, "paid_amount", None), (sl.stitch, "pmpm", None), (sl.plan, "paid_amount", "plan_code != XX"),
                      (sl.stitch, "pmpm", "plan_code != XX")):
        req = {"measures": [m], "dimensions": [], "mart": M, "audience": "internal"}
        if ks:
            req["keyset"] = {"kind": "member", "expr": ks}
        r = fn(conn, req, record=False)
        text = json.dumps(r, default=str).replace(M, "")   # the caller's own request names the mart
        # NB63 round 8, R7-B1: a mart the audience can't list reads exactly as a missing one, so it is refused as unknown
        # (round 7 answered through it with its scope hidden, beside a refusal for a missing mart: an existence oracle)
        missing = fn(conn, dict(req, mart="mart:m_no_such"), record=False)
        check("NB63r7 B1: %s(%s, keyset %s) is refused as an unknown mart (%s) and names neither the scope nor the mart" % (fn.__name__, m, ks, r["status"]),
              r["status"] == missing["status"] == "refused: unknown mart" and r["steps"] == missing["steps"]
              and "HMO-ADV" not in text and "m_secret_subj" not in text)
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": [], "mart": M, "audience": "restricted"}, record=False)
    check("NB63r7 B1: ... the restricted audience reads the scope", r["keyset"]["expr"] == "plan_code = HMO-ADV"
          and "m_secret_subj" in json.dumps(r["steps"]))
    F, FL = "mart:m_secret_flag_scope", "flag:f_open_scope"
    sl.admit_rows(conn, "fl", [(FL, "flag_label", "Open"), (FL, "flag_kind", "member"), (FL, "flag_fields", "plan_code"),
                               (FL, "flag_keys", "member:NOPE404"), (FL, "flag_sensitivity", "internal")], AT5(3))
    _r7_mart(conn, F, "flag(f_open_scope)", AT5(3), fields="paid_amount|pmpm|member_months|birth_year", subject="S")
    for fn, m in ((sl.plan, "paid_amount"), (sl.stitch, "pmpm")):
        r = fn(conn, {"measures": [m], "dimensions": [], "mart": F, "audience": "internal"}, record=False)
        text = json.dumps(dict(r, request=None), default=str)   # NB63 round 8: the caller's own request names the mart
        check("NB63r7 B1: %s's scope refusal (%s) names neither the scope's flag nor the mart" % (fn.__name__, r["status"]),
              r["status"].startswith("refused") and "f_open_scope" not in text and "m_secret_flag_scope" not in text)


def t85_nb63r7_b2_join_key_names_through_the_term_gate():
    """NB63 round 7, R6-B2 (Antigravity, PR 1206): the key a key set is applied on (a join's join_from) is an attribute,
    named under the term gate. A restricted field reading hwclm.member_key closes term:member_key to internal, and
    plan()'s and stitch()'s applied_as and served_by.keyset named it raw."""
    conn, _ = fresh()
    ks = {"kind": "member", "expr": "plan_code = HMO-ADV"}
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"], "keyset": ks, "audience": "internal"}, record=False)
    check("NB63r7 B2: before the restriction the key is named (%s)" % r["keyset"]["applied_as"], "member_key" in r["keyset"]["applied_as"])
    S = "field:secret_claim_mkey"
    sl.admit_rows(conn, "s", [(S, "label", "K"), (S, "role", "dimension"), (S, "entity_kind", "hwclm"), (S, "source_attr", "member_key"),
                              (S, "transform", "none"), (S, "sensitivity", "restricted")], AT5(2))
    check("NB63r7 B2: term:member_key isn't listable by internal", not sl._listable(conn, "term:member_key", "internal"))
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"], "keyset": ks, "audience": "internal"}, record=False)
    check("NB63r7 B2: plan answers (%s) and names no member_key (%s, %s)" % (r["status"], r.get("keyset", {}).get("applied_as"),
          (r.get("served_by") or {}).get("keyset")), r["status"] == "answered" and "member_key" not in json.dumps(r, default=str))
    r = sl.stitch(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"], "keyset": ks, "audience": "internal"}, record=False)
    check("NB63r7 B2: stitch too (%s)" % r["status"], r["status"] == "answered" and "member_key" not in json.dumps(r, default=str))
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"], "keyset": ks, "audience": "restricted"}, record=False)
    check("NB63r7 B2: ... the restricted audience reads it", "member_key" in r["keyset"]["applied_as"])


def t85_nb63r7_b3_surfaces_pass_a_gate():
    """NB63 round 7, R6-B3 (Antigravity, PR 1206): surface: entities had no audience gate. A surface is listable only
    when the audience reads every kind it covers (a '*' surface, the store itself, stays open), and its covers list names only the
    attributes the audience may list (term gate), in export_model and on its page. A missing surface is closed."""
    conn, _ = fresh()
    T = "term:secret_ssn"
    sl.admit_rows(conn, "ssn", [(T, "meaning", "SSN"), (T, "type", "text"), (T, "owner", "t"), ("field:secret_ssn", "label", "SSN"),
                                ("field:secret_ssn", "role", "dimension"), ("field:secret_ssn", "entity_kind", "member"),
                                ("field:secret_ssn", "source_attr", "secret_ssn"), ("field:secret_ssn", "transform", "none"),
                                ("field:secret_ssn", "sensitivity", "restricted"), ("member:P008", "secret_ssn", "123")], AT5(2))
    sl.build_obt(conn, "hwclm", {"member": ["secret_ssn", "plan_code"]}, "service_from", AT5(3), audience="restricted", name="obt_ssn_cov")
    S = "surface:obt_ssn_cov"
    for aud in ("public", "internal"):
        surfs = {s["entity"]: s for s in sl.export_model(conn, "9999-12-31T23:59:59Z", audience=aud)["surfaces"]}
        page = sl.object_page(conn, S, aud)
        check("NB63r7 B3: export_model(%s) lists no secret_ssn in any surface's covers" % aud,
              "secret_ssn" not in json.dumps(surfs) and "birth_date" not in json.dumps(surfs))
        check("NB63r7 B3: ... nor does the surface's page (%s)" % aud, "secret_ssn" not in page)
    pub = {s["entity"] for s in sl.export_model(conn, "9999-12-31T23:59:59Z", audience="public")["surfaces"]}
    check("NB63r7 B3: public reads no kind, so lists only the store's own '*' surfaces (%s)" % sorted(pub),
          pub == {"surface:tall", "surface:intake"} and "not readable" in sl.object_page(conn, "surface:star", "public"))
    surfs = {s["entity"]: s for s in sl.export_model(conn, "9999-12-31T23:59:59Z", audience="internal")["surfaces"]}
    check("NB63r7 B3: internal still lists the surfaces over kinds it reads, readable covers kept",
          S in surfs and "plan_code" in surfs[S]["covers"].split("|") and surfs["surface:tall"]["covers"] == "*")
    check("NB63r7 B3: a missing surface reads as an unreadable one", sl._named(conn, "surface:no_such", "internal")
          == sl._named(conn, "surface:no_such_either", "internal") and not sl._listable(conn, "surface:no_such", "restricted"))
    surfs = {s["entity"]: s for s in sl.export_model(conn, "9999-12-31T23:59:59Z", audience="restricted")["surfaces"]}
    check("NB63r7 B3: ... the restricted audience reads the covers", "secret_ssn" in surfs[S]["covers"].split("|")
          and "secret_ssn" in sl.object_page(conn, S, "restricted"))


R7_SENTINELS = ("zq_snt_fld", "zq_snt_attr", "zq_snt_mart", "ZQ_SNT_SUBJECT", "ZQ_SNT_SCOPE", "zq_snt_flag", "ZQ_SNT_LABEL",
                "zq_snt_edge", "zq_snt_key", "zq_snt_surf")


def _r7_sentinel_store():
    """The demo store plus restricted entities with sentinel names: a field and its attribute, a mart (subject, scope,
    a second mart scoped by a flag), a flag (label), a kind joined on a restricted key (an edge) and a surface over it."""
    conn, _ = fresh()
    at = AT5(2)
    rows = [(t, a, v) for t in ("term:zq_snt_attr", "term:zq_snt_key", "term:zq_day", "term:zq_snt_fld", "term:zq_snt_keyfld") for a, v in (("meaning", "x"), ("type", "text"), ("owner", "t"))]
    for f, kind, attr in (("zq_snt_fld", "member", "zq_snt_attr"), ("zq_snt_keyfld", "zqk", "zq_snt_key")):
        rows += [("field:" + f, "label", "L"), ("field:" + f, "role", "dimension"), ("field:" + f, "entity_kind", kind),
                 ("field:" + f, "source_attr", attr), ("field:" + f, "transform", "none"), ("field:" + f, "sensitivity", "restricted")]
    rows += [("member:P008", "zq_snt_attr", "v1", "2024-08-01", "9999-12-31"), ("zqk:Z1", "zq_snt_key", "P008"), ("zqk:Z1", "zq_day", "2024-01-01"),
             ("edge:zq_snt_edge", "from", "kind:zqk"), ("edge:zq_snt_edge", "kind", sl.P + "joins"), ("edge:zq_snt_edge", "to", "kind:member"),
             ("edge:zq_snt_edge", "join_from", "zq_snt_key"), ("edge:zq_snt_edge", "cardinality", "many_to_one"),
             ("flag:zq_snt_flag", "flag_label", "ZQ_SNT_LABEL"), ("flag:zq_snt_flag", "flag_kind", "member"),
             ("flag:zq_snt_flag", "flag_fields", "plan_code"), ("flag:zq_snt_flag", "flag_keys", "member:P008"),
             ("flag:zq_snt_flag", "flag_sensitivity", "restricted")]
    sl.admit_rows(conn, "snt", rows, at)
    _r7_mart(conn, "mart:zq_snt_mart", "plan_code = ZQ_SNT_SCOPE", AT5(3), fields="paid_amount|pmpm|member_months|plan_code|zq_snt_fld",
             subject="ZQ_SNT_SUBJECT")
    _r7_mart(conn, "mart:zq_snt_mart2", "flag(zq_snt_flag)", AT5(3), fields="paid_amount|pmpm|member_months|plan_code|zq_snt_fld",
             subject="ZQ_SNT_SUBJECT")
    sl.build_obt(conn, "zqk", {}, "zq_day", AT5(4), audience="restricted", name="zq_snt_surf")
    return conn


def _r8_rename(x, twin):
    """`x` (an argument: a string, or a dict or list of them) with every sentinel renamed by `twin`."""
    if isinstance(x, str):
        for a, b in twin.items():
            x = x.replace(a, b)
        return x
    if isinstance(x, dict):
        return {_r8_rename(kk, twin): _r8_rename(v, twin) for kk, v in x.items()}
    if isinstance(x, (list, tuple)):
        return type(x)(_r8_rename(v, twin) for v in x)
    return x


R8_TWIN = {s: "zz_gone_%d" % i for i, s in enumerate(sorted(R7_SENTINELS, key=lambda x: (-len(x), x)))}


def _r7_audience_calls(conn, aud, twin=None):
    """Every audience function, called with a variety of arguments (some naming sentinels, as a caller may). With `twin`
    (NB63 round 8), every argument is renamed by it first: the same calls, naming entities that don't exist."""
    K = "9999-12-31T23:59:59Z"
    n = (lambda x: _r8_rename(x, twin)) if twin else (lambda x: x)
    reqs = [dict(Q), {"measures": ["paid_amount"], "dimensions": ["plan_code"]}, {"measures": ["paid_amount"], "dimensions": [], "mart": "mart:zq_snt_mart"},
            {"measures": ["paid_amount"], "dimensions": ["plan_code"], "mart": "mart:zq_snt_mart", "keyset": {"kind": "member", "expr": "sex = F"}},
            {"measures": ["paid_amount"], "dimensions": [], "mart": "mart:zq_snt_mart2"},
            {"measures": ["paid_amount"], "dimensions": ["plan_code"], "keyset": {"kind": "member", "expr": "plan_code = HMO-ADV"}},
            {"measures": ["paid_amount"], "dimensions": ["plan_code"], "keyset": {"kind": "member", "expr": "flag(zq_snt_flag)"}},
            {"measures": ["paid_amount"], "dimensions": ["zq_snt_fld"]}, {"measures": ["member_months"], "dimensions": ["plan_code"]},
            {"measures": ["paid_amount"], "dimensions": [], "force_surface": "surface:zq_snt_surf"}]
    reqs = [n(r) for r in reqs]
    out = []
    for r in reqs:
        out.append(("plan %s" % r, sl.plan(conn, dict(r, audience=aud), record=False)))
    for r in ({"measures": ["pmpm"], "dimensions": []}, {"measures": ["pmpm"], "dimensions": [], "mart": "mart:zq_snt_mart"},
              {"measures": ["pmpm"], "dimensions": [], "mart": "mart:zq_snt_mart2"},
              {"measures": ["pmpm"], "dimensions": ["plan_code"], "keyset": {"kind": "member", "expr": "plan_code = HMO-ADV"}}):
        out.append(("stitch %s" % n(r), sl.stitch(conn, dict(n(r), audience=aud), record=False)))
    for expr in ("flag(zq_snt_flag)", "has(zq_snt_attr)", "plan_code = HMO-ADV", "has(plan_code)"):
        ks = sl.keyset(conn, n(expr), "member", audience=aud)
        sl._drop_keyset(conn, ks)
        out.append(("keyset %s" % n(expr), ks))
        out.append(("key_filter %s" % n(expr), sl.key_filter(conn, "member", n(expr), audience=aud, record=False)))
    out.append(("model_graph", sl.model_graph(conn, aud)))
    out.append(("export_model %s" % reqs[:3], sl.export_model(conn, K, sample_requests=reqs[:3], audience=aud)))
    out.append(("profile", sl.profile(conn, aud)))
    out.append(("wiki_pages", sl.wiki_pages(conn, aud)))
    for f in ("zq_snt_fld", "zq_snt_keyfld", "plan_code", "paid_amount"):
        out.append(("field_page %s" % n(f), sl.field_page(conn, n(f), aud)))
    for e in ("mart:zq_snt_mart", "mart:zq_snt_mart2", "flag:zq_snt_flag", "edge:zq_snt_edge", "surface:zq_snt_surf", "term:zq_snt_attr",
              "term:zq_snt_key", "member:P008", "kind:member", "kind:zqk", "zqk:Z1", "surface:tall", "surface:obt", "edge:join-hwclm-member"):
        out.append(("object_page %s" % n(e), sl.object_page(conn, n(e), aud)))
    for e, a in (("member:P008", "zq_snt_attr"), ("member:P008", "plan_code"), ("field:zq_snt_fld", "sensitivity"),
                 ("flag:zq_snt_flag", sl.P + "flag_keys"), ("mart:zq_snt_mart", sl.P + "mart_scope"), ("zqk:Z1", "zq_snt_key")):
        out.append(("trace %s %s" % (n(e), n(a)), sl.trace(conn, n(e), n(a), audience=aud)))
    return out


def t85_nb63r7_sentinels_never_reach_a_lower_audience():
    """NB63 round 7 (property): every round found a new place a name got out. Restricted marts, fields, edges, flags,
    surfaces and keys with sentinel names, every audience function called by the lower audiences with a variety of
    arguments: no sentinel string appears anywhere in any JSON-serialised output. The restricted audience reads them.
    NB63 round 8: a sentinel the call itself names may come back as the caller wrote it (its request, its expression);
    that echo reads the same for a name that doesn't exist (t86_nb63r8_b1_missing_and_unlistable_read_the_same)."""
    conn = _r7_sentinel_store()
    for aud in ("public", "internal"):
        leaks = []
        for what, res in _r7_audience_calls(conn, aud):
            text = res if isinstance(res, str) else json.dumps(res, default=str)
            leaks += ["%s: %s" % (what, s) for s in R7_SENTINELS if s in text and s not in what]
        for x in leaks[:12]:
            print("  sentinel:", aud, x)
        check("NB63r7: no sentinel reaches %s (%d found)" % (aud, len(leaks)), not leaks)
    seen = " ".join(res if isinstance(res, str) else json.dumps(res, default=str) for _, res in _r7_audience_calls(conn, "restricted"))
    check("NB63r7: ... the restricted audience reads every sentinel (%s missing)" % [s for s in R7_SENTINELS if s not in seen],
          all(s in seen for s in R7_SENTINELS))


# ---------------------------------------------------------------- NB63 round 8: positional, typed redaction
R8_COLLIDE_FIELDS = ("status", "request", "answered", "rows", "datasets", "PROF", "INST",
                     # NB63 round 11 (Antigravity R10-B1, Codex): every column and keyword the SQL compiler emits
                     "entity", "attr", "valid_from", "valid_to", "held_at", "closed_at", "dim_sk", "month", "approved", "value", "kind", "id")


def _r8_collide_store(collide=True):
    """The demo store plus restricted entities named like response keys and data values (Codex R7-B1/B2, Antigravity
    R7-B2): fields status, request, answered, rows, datasets, PROF and INST; flags status and answered labelled HMO-ADV
    and PROF; marts rows, datasets and status with subjects PROF, USD and INST and a scope naming HMO-ADV. Without
    `collide`, the same rows under names that collide with nothing (zz_n_*), so both stores are at the same revision and
    the same surfaces are fresh: what differs between them is the names alone."""
    conn, _ = fresh()
    n = (lambda x: x) if collide else (lambda x: "zz_n_" + x.lower())
    t = (lambda x: x) if collide else (lambda x: "ZZ-N-" + x)
    rows = []
    for f in R8_COLLIDE_FIELDS:
        F = "field:" + n(f)
        rows += [(F, "label", "L"), (F, "role", "dimension"), (F, "entity_kind", "member"), (F, "source_attr", "birth_year"),
                 (F, "transform", "none"), (F, "sensitivity", "restricted")]
    for fl, lab in (("status", "HMO-ADV"), ("answered", "PROF")):
        FL = "flag:" + n(fl)
        rows += [(FL, "flag_label", t(lab)), (FL, "flag_kind", "member"), (FL, "flag_fields", "plan_code"),
                 (FL, "flag_keys", "member:P001"), (FL, "flag_sensitivity", "restricted")]
    sl.admit_rows(conn, "collide", rows, AT5(2))
    for m, subject in (("rows", "PROF"), ("datasets", "USD"), ("status", "INST")):
        _r7_mart(conn, "mart:" + n(m), "plan_code = " + t("HMO-ADV"), AT5(3), fields="paid_amount|plan_code|birth_year", subject=t(subject))
    return _r11_surfaces(conn)   # NB63 round 11: the star and the time series fresh, so the forced plans on them answer


def _r8_calls(conn, aud, named):
    """Every audience function at `aud`. With `named`, also the calls that name the colliding entities, as a caller might."""
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sl.__file__)), "..", "modules", "ossie"))
    import ossie_bridge as ob
    K = "9999-12-31T23:59:59Z"
    reqs = [dict(Q), {"measures": ["paid_amount"], "dimensions": ["claim_form", "plan_code"]},
            {"measures": ["paid_amount"], "dimensions": ["plan_code"], "keyset": {"kind": "member", "expr": "plan_code = HMO-ADV"}},
            # NB63 round 11: the star (dim_sk) and the member time series (month) carry columns named like the colliders
            {"measures": ["paid_amount"], "dimensions": ["plan_code"], "force_surface": "surface:star"},
            {"measures": ["member_months"], "dimensions": ["coverage_month"], "force_surface": "surface:timeseries_member"}]
    if named:
        reqs += [{"measures": ["paid_amount"], "dimensions": ["status"]}, {"measures": ["paid_amount"], "dimensions": [], "mart": "mart:rows"},
                 {"measures": ["paid_amount"], "dimensions": [], "keyset": {"kind": "member", "expr": "flag(status)"}}]
    calls = [("plan %s" % r, lambda r=r: sl.plan(conn, dict(r, audience=aud), record=False)) for r in reqs]
    calls += [("stitch pmpm", lambda: sl.stitch(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"], "audience": aud}, record=False)),
              ("keyset", lambda: sl.keyset(conn, "plan_code = HMO-ADV", "member", audience=aud)),
              ("key_filter", lambda: sl.key_filter(conn, "member", "plan_code = HMO-ADV", audience=aud, record=False)),
              ("type3_keys", lambda: sl.type3_keys(conn, "member", "plan_code", "2024-01-01", "2024-02-01", "prior", "OLD", aud)),
              ("model_graph", lambda: sl.model_graph(conn, aud)),
              ("export_model", lambda: sl.export_model(conn, K, sample_requests=[dict(Q, audience=aud)], audience=aud)),
              ("profile", lambda: sl.profile(conn, aud)), ("wiki_pages", lambda: sl.wiki_pages(conn, aud)),
              ("document", lambda: sl.document(conn, "HW-0502323", audience=aud, record=False)),
              ("synthetic_preview", lambda: sl.synthetic_preview(conn, dict(Q, audience=aud))),
              ("field_page", lambda: sl.field_page(conn, "plan_code", aud)), ("object_page", lambda: sl.object_page(conn, "kind:member", aud)),
              ("trace", lambda: sl.trace(conn, "member:P001", "plan_code", audience=aud)),
              ("network", lambda: sl.network(conn, "has(plan_code)", "member", "hwclm", "member_key", "member_key", label_attr="plan_code", audience=aud)),
              ("ossie export", lambda: ob.export(conn, K, audience=aud)), ("ossie export_imported", lambda: ob.export_imported(conn, audience=aud))]
    if named:
        calls += [("keyset flag(status)", lambda: sl.keyset(conn, "flag(status)", "member", audience=aud)),
                  ("field_page status", lambda: sl.field_page(conn, "status", aud)),
                  ("object_page mart:rows", lambda: sl.object_page(conn, "mart:rows", aud))]
    out = []
    for what, call in calls:
        try:
            res = call()
        except Exception as e:   # a refusal raised is compared like an answer: the same on both stores
            res = {"raised": type(e).__name__, "message": str(e)}
        if isinstance(res, dict) and res.get("table"):
            sl._drop_keyset(conn, res)
        out.append((what, res))
    return out


def _r8_keys(o, p=""):
    """Every dict key path in `o` (lists by [*]), the response's shape."""
    if isinstance(o, dict):
        for kk, v in o.items():
            yield "%s.%s" % (p, kk)
            yield from _r8_keys(v, "%s.%s" % (p, kk))
    elif isinstance(o, (list, tuple)):
        for v in o:
            yield from _r8_keys(v, p + "[*]")


def _r8_data(o, p=""):
    """The data in `o`: every value under a `rows` key and every total, by path, as JSON."""
    if isinstance(o, dict):
        for kk, v in o.items():
            if kk == "rows" or str(kk).startswith("total"):
                yield "%s.%s" % (p, kk), json.dumps(v, default=str, sort_keys=True)
            else:
                yield from _r8_data(v, "%s.%s" % (p, kk))
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o):
            yield from _r8_data(v, "%s[%d]" % (p, i))


def t86_nb63r8_data_integrity_with_names_like_keys_and_values():
    """NB63 round 8 (property; Codex R7-B1/B2, Antigravity R7-B2): round 7's output pass matched every string against entity
    names, so restricted entities named like response keys (status, request, rows, datasets) or data values (PROF, INST,
    HMO-ADV) renamed keys, rewrote a status and collapsed claim categories. Every audience function, at every audience: on a
    store with those entities, every response's key set equals the same call's on the store without them, and its data
    rows and totals are byte-identical. Calls that name the entities are compared at public and internal, where a
    restricted entity must read as a missing one."""
    base, coll = _r8_collide_store(False), _r8_collide_store(True)
    for aud in ("public", "internal", "restricted"):
        named = aud != "restricted"
        bad = []
        for (what, a), (_w, b) in zip(_r8_calls(base, aud, named), _r8_calls(coll, aud, named)):
            ka, kb = set(_r8_keys(a)), set(_r8_keys(b))
            if type(a) is not type(b) or ka != kb:
                bad.append("%s: keys %s vs %s" % (what, sorted(ka - kb)[:4], sorted(kb - ka)[:4]))
            # the Ossie file carries the model's own store rows as an extension: the restricted audience reads the
            # restricted entities there by name, as it should; every answer's rows and totals are still compared
            model_rows = lambda x: aud == "restricted" and "nonportable_extensions" in x
            da, db = ({x: v for x, v in _r8_data(o) if not model_rows(x)} for o in (a, b))
            if da != db:
                diff = sorted(x for x in set(da) | set(db) if da.get(x) != db.get(x))
                bad.append("%s: data at %s differs (%s vs %s)" % (what, diff[:2], str(da.get(diff[0]))[:120], str(db.get(diff[0]))[:120]))
            # NB63 round 11: and the SQL each call shows (or doesn't) is the same
            sa, sb = ({p: _r11_norm(v) for p, v in _r11_sql_shown(o).items()} for o in (a, b))
            if sa != sb:
                bad.append("%s: sql at %s differs (%s vs %s)" % (what, sorted(set(sa) ^ set(sb) or [p for p in sa if sa[p] != sb.get(p)])[:2],
                                                              str(list(sa.values())[:1])[:80], str(list(sb.values())[:1])[:80]))
        for x in bad[:10]:
            print("  integrity:", aud, x)
        check("NB63r8: names like keys and values change no key and no data row at %s (%d differences)" % (aud, len(bad)), not bad)


def t86_nb63r8_codex_status_request_answered_prof_inst():
    """NB63 round 8, Codex R7-B1/B2 recipe: restricted dimensions named status, then request; answered; PROF, then INST,
    each added to a fresh store. Q's public refusal keeps its 5 keys, the internal and restricted answers their 13, the
    status value stays 'answered', both claim forms stay distinct and the total stays 305740.87."""
    def add(conn, names):
        for i, f in enumerate(names):
            F = "field:" + f
            sl.admit_rows(conn, "key" + f, [(F, "label", "L"), (F, "role", "dimension"), (F, "entity_kind", "member"),
                                            (F, "source_attr", "birth_year"), (F, "transform", "none"), (F, "sensitivity", "restricted")], AT5(i + 1))
    conn, _ = fresh()
    base = {a: sl.plan(conn, dict(Q, audience=a), record=False) for a in ("public", "internal", "restricted")}
    for names in (("status", "request"), ("answered",), ("PROF", "INST")):
        conn, _ = fresh()
        add(conn, names)
        for a in ("public", "internal", "restricted"):
            r = sl.plan(conn, dict(Q, audience=a), record=False)
            forms = sorted({x["claim_form"] for x in r.get("rows") or []})
            total = round(sum(x["paid_amount"] for x in r.get("rows") or []), 2)
            check("NB63r8 Codex: after %s, %s keeps its keys (%d), status %r, forms %s, total %s" % ("+".join(names), a, len(r), r.get("status"), forms, total),
                  sorted(r) == sorted(base[a]) and r["status"] == base[a]["status"] and r["request"] == base[a]["request"]
                  and json.dumps(r.get("rows"), sort_keys=True) == json.dumps(base[a].get("rows"), sort_keys=True))
    s = sl.stitch(conn, {"measures": ["pmpm"], "dimensions": [], "audience": "internal"}, record=False)
    check("NB63r8 Codex: ... and the internal pmpm stitch is read by its status key (%s)" % s.get("status"), s.get("status") == "answered")


def _r8_norm(res):
    """A result as JSON, with what differs on every call evened out: receipt ids, temp table numbers, request hashes."""
    import re
    text = res if isinstance(res, str) else json.dumps(res, default=str, sort_keys=True)
    text = re.sub(r"-[0-9a-f]{32}", "-R", text)
    text = re.sub(r"ks_\d+", "ks_N", text)
    return re.sub(r'"receipt_hash": "[0-9a-f]{64}"', '"receipt_hash": "H"', text)


def t86_nb63r8_b1_missing_and_unlistable_read_the_same():
    """NB63 round 8, Antigravity R7-B1: round 7's pass replaced a restricted name the caller passed in with a placeholder
    naming its kind, while a name that doesn't exist came back as typed: an existence, kind and owned-text oracle in
    field_page, object_page, keyset, plan and network. Every audience call naming a sentinel, run again naming entities
    that don't exist, reads the same at public and internal, and the echo is one placeholder whose kind comes from the
    caller's own syntax."""
    conn = _r7_sentinel_store()
    for aud in ("public", "internal"):
        bad = [w for (w, a), (_w, b) in zip(_r7_audience_calls(conn, aud), _r7_audience_calls(conn, aud, twin=R8_TWIN))
               if _r8_rename(_r8_norm(a), R8_TWIN) != _r8_norm(b)]
        for x in bad[:12]:
            print("  oracle:", aud, x)
        check("NB63r8 B1: a restricted name and a missing one read the same at %s (%d calls differ)" % (aud, len(bad)), not bad)
    for probe in ("zq_snt_fld", "NO_SUCH_THING_XYZ"):
        page = sl.field_page(conn, probe, "internal")
        check("NB63r8 B1: field_page(%s) is titled by the one placeholder (%s)" % (probe, page.splitlines()[0]),
              page.splitlines()[0] == "# (a field not readable by 'internal')")
    for probe in ("mart:zq_snt_mart", "mart:NO_SUCH_THING_XYZ", "flag:zq_snt_flag", "flag:nope", "surface:zq_snt_surf", "surface:nope",
                  "edge:zq_snt_edge", "edge:nope", "term:zq_snt_attr", "term:nope"):
        page = sl.object_page(conn, probe, "internal")
        check("NB63r8 B1: object_page(%s) is titled by the one placeholder (%s)" % (probe, page.splitlines()[0]),
              page.splitlines()[0] == "# " + sl._placeholder(probe, "internal"))
    for a, b, want in (("flag(zq_snt_flag)", "flag(nope)", "(a flag not readable by 'internal')"),
                       ("has(zq_snt_attr)", "has(nope)", "(an attribute not readable by 'internal')"),
                       ("plan_code = ZQ_SNT_SCOPE", "plan_code = NO_SUCH_THING_XYZ", None)):
        ka, kb = sl.keyset(conn, a, "member", audience="internal"), sl.keyset(conn, b, "member", audience="internal")
        sl._drop_keyset(conn, ka)
        sl._drop_keyset(conn, kb)
        check("NB63r8 B1: keyset %s and %s read the same (%s | %s)" % (a, b, ka["status"], kb["status"]),
              ka["status"] == kb["status"] and (want is None or want in ka["status"]) and ka["expr"] == a)


def t86_nb63r8_b3_owned_texts_are_typed_positions():
    """NB63 round 8, Antigravity R7-B3: round 7's edge.rule row was dead (the rule is the kernel's bare `rule`, not
    local.sem.rule), so a restricted edge's rule passed. Owned texts are now positions in audience-output-shape.csv, each
    with the position of its owner: export_model's relationships[*].rule follows relationships[*].edge, wherever the row
    came from. The pass never reads inside a text and never touches a key or a value at an undeclared position."""
    conn = _r7_sentinel_store()
    E = "edge:zq_snt_edge"
    out = {"relationships": [{"edge": E, "rule": "ZQ_SNT_RULE", "join_from": "zq_snt_key"},
                             {"edge": "edge:join-hwclm-member", "rule": "ZQ_SNT_RULE", "join_from": "member_key"}],
           "rows": [{"zq_snt_fld": "ZQ_SNT_SUBJECT"}], "status": "zq_snt_fld"}
    try:
        red = sl._redact(conn, out, "export_model", "internal")
    except TypeError as e:
        red = {"error": str(e)}
    rel = red.get("relationships") or [{}, {}]
    check("NB63r8 B3: an unlistable edge's rule and key are its placeholder (%s)" % rel[0],
          rel[0].get("rule") == sl._placeholder(E, "internal") and rel[0].get("edge") == sl._placeholder(E, "internal")
          and rel[0].get("join_from") == sl._placeholder("term:zq_snt_key", "internal"))
    check("NB63r8 B3: ... a listable edge's rule stays, whatever it says (%s)" % rel[1], rel[1].get("rule") == "ZQ_SNT_RULE")
    check("NB63r8 B3: ... and keys, data rows and undeclared values are never touched",
          red.get("rows") == out["rows"] and red.get("status") == "zq_snt_fld")
    sl.admit_rows(conn, "rule", [(E, "rule", "ZQ_SNT_RULE")], AT5(5))
    for aud in ("public", "internal"):
        text = json.dumps(sl.export_model(conn, "9999-12-31T23:59:59Z", audience=aud), default=str) + sl.object_page(conn, E, aud)
        check("NB63r8 B3: the restricted edge's rule reaches no %s export or page" % aud, "ZQ_SNT_RULE" not in text)
    text = json.dumps(sl.export_model(conn, "9999-12-31T23:59:59Z", audience="restricted"), default=str)
    check("NB63r8 B3: ... the restricted audience reads it", "ZQ_SNT_RULE" in text)


def t86_nb63r8_b4_owned_texts_follow_their_owner():
    """NB63 round 8, Antigravity R7-B4: round 7's one regex matched a listable mart's subject first and never looked inside
    it. There is no regex now: a text an entity owns is shown where its owner is listable and is its owner's placeholder
    where it isn't, at the positions the rows declare. A restricted mart's subject, put in a listable mart's subject by a
    steward, is that listable mart's own published text (audience-gaps.csv: 'owned texts are published at their owner's
    gate')."""
    conn = _r7_sentinel_store()
    O = "mart:m_open_shadow"
    sl.admit_rows(conn, "shadow", [(O, "mart_fields", "paid_amount|plan_code"), (O, "mart_surfaces", "surface:tall"),
                                   (O, "mart_subject", "Open mart referencing zq_snt_fld and ZQ_SNT_SUBJECT")], AT5(5))
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": [], "mart": O, "audience": "internal"}, record=False)
    check("NB63r8 B4: the listable mart answers and shows its own subject as written (%s)" % r.get("mart"),
          r["status"] == "answered" and r["mart"]["subject"] == "Open mart referencing zq_snt_fld and ZQ_SNT_SUBJECT")
    red = sl._redact(conn, {"mart": {"mart": "mart:zq_snt_mart", "subject": "ZQ_SNT_SUBJECT", "scope": "plan_code = ZQ_SNT_SCOPE"}},
                     "plan", "internal") if sl._redact.__code__.co_argcount == 4 else {}
    check("NB63r8 B4: ... an unlistable mart's subject and scope are its placeholder at their positions (%s)" % red,
          red == {"mart": {k2: sl._placeholder("mart:zq_snt_mart", "internal") for k2 in ("mart", "subject", "scope")}})


def t86_nb63r8_b5_a_nested_call_redacts_at_its_own_audience():
    """NB63 round 8, Antigravity R7-B5: round 7 redacted only the outermost call, so a public sample plan inside an internal
    or restricted export_model kept what public may not read. Each call returns at its own audience, at any depth: the
    sample plan equals the same plan asked directly."""
    conn = _r7_sentinel_store()
    for req in ({"measures": ["paid_amount"], "dimensions": ["plan_code"], "audience": "public"},
                {"measures": ["paid_amount"], "dimensions": ["plan_code"], "audience": "internal"}):
        direct = _r8_norm(sl.plan(conn, dict(req), record=False))
        for aud in ("internal", "restricted"):
            if sl.AUDIENCE[req["audience"]] > sl.AUDIENCE[aud]:
                continue
            nested = _r8_norm(sl.export_model(conn, "9999-12-31T23:59:59Z", sample_requests=[dict(req)], audience=aud)["sample_plans"][0])
            check("NB63r8 B5: a %s sample plan inside a %s export equals the direct plan" % (req["audience"], aud), nested == direct)


def t86_nb63r8_b6_unknown_audience_is_a_clean_refusal():
    """NB63 round 8, Antigravity R7-B6: an unknown audience raised KeyError. Every audience function refuses it: a function
    that answers with a dict says so in its status, a page in its text, any other raises the kernel's Refusal."""
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sl.__file__)), "..", "modules", "ossie"))
    import ossie_bridge as ob
    conn, _ = fresh()
    K = "9999-12-31T23:59:59Z"
    calls = {"plan": lambda: sl.plan(conn, {"measures": ["paid_amount"], "audience": "bogus"}, record=False),
             "stitch": lambda: sl.stitch(conn, {"measures": ["pmpm"], "dimensions": [], "audience": "bogus"}, record=False),
             "keyset": lambda: sl.keyset(conn, "plan_code = HMO-ADV", "member", audience="bogus"),
             "key_filter": lambda: sl.key_filter(conn, "member", "plan_code = HMO-ADV", audience="bogus", record=False),
             "type3_keys": lambda: sl.type3_keys(conn, "member", "plan_code", "2024-01-01", "2024-02-01", "prior", "OLD", "bogus"),
             "model_graph": lambda: sl.model_graph(conn, "bogus"), "export_model": lambda: sl.export_model(conn, K, audience="bogus"),
             "profile": lambda: sl.profile(conn, "bogus"), "wiki_pages": lambda: sl.wiki_pages(conn, "bogus"),
             "document": lambda: sl.document(conn, "HW-0502323", audience="bogus", record=False),
             "synthetic_preview": lambda: sl.synthetic_preview(conn, dict(Q, audience="bogus")),
             "field_page": lambda: sl.field_page(conn, "plan_code", "bogus"), "object_page": lambda: sl.object_page(conn, "mart:x", "bogus"),
             "trace": lambda: sl.trace(conn, "member:P001", "plan_code", audience="bogus"),
             "network": lambda: sl.network(conn, "has(plan_code)", "member", "hwclm", "member_key", "member_key", audience="bogus"),
             "ossie export": lambda: ob.export(conn, K, audience="bogus"), "ossie export_imported": lambda: ob.export_imported(conn, audience="bogus")}
    for name, call in calls.items():
        try:
            r = call()
            ok = (isinstance(r, dict) and str(r.get("status", "")).startswith("refused: unknown audience")
                  or isinstance(r, str) and "refused: unknown audience" in r)
            got = str(r)[:80]
        except k.Refusal as e:
            ok, got = "unknown audience" in str(e), "Refusal: %s" % e
        except Exception as e:
            ok, got = False, "%s: %s" % (type(e).__name__, e)
        check("NB63r8 B6: %s refuses an unknown audience cleanly (%s)" % (name, got), ok)


def _r8_surface(conn, S, at, **rows):
    sl.admit_rows(conn, S + at, [(S, a, v) for a, v in dict(dict(tier="S3", form="obt", sql_object=S[8:], audience="restricted",
                                                             built_at=at), **rows).items()], at)


def t86_nb63r8_b7_surface_gate_reads_history_and_alternatives():
    """NB63 round 8, Antigravity R7-B7: the surface gate read only covers_kinds' current value, so trace showed a surface's
    superseded restricted kind; and plan's alternatives listed surfaces the audience can't list, by placeholder, with
    their tier, form, cost and witness. A surface is gated on every kind it ever covered, and alternatives list only
    listable surfaces."""
    conn = _r7_sentinel_store()
    S = "surface:migrated_surf"
    _r8_surface(conn, S, AT5(5), covers="zq_day", covers_kinds="zqk")
    _r8_surface(conn, S, AT5(6), covers="plan_code", covers_kinds="member")
    t = sl.trace(conn, S, sl.P + "covers_kinds", audience="internal")
    check("NB63r8 B7: trace shows no superseded restricted kind (%s)" % str(t)[:160], "zqk" not in json.dumps(t, default=str))
    check("NB63r8 B7: ... the restricted audience reads it", "zqk" in json.dumps(sl.trace(conn, S, sl.P + "covers_kinds", audience="restricted"), default=str))
    for aud in ("public", "internal"):
        r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"], "audience": aud}, record=False)
        alts = r.get("alternatives") or []
        check("NB63r8 B7: %s's alternatives list only surfaces it may list (%d listed)" % (aud, len(alts)),
              all(sl._listable(conn, a["surface"], aud) for a in alts) and "not readable" not in json.dumps(alts))
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"], "audience": "restricted"}, record=False)
    check("NB63r8 B7: ... the restricted audience still sees every surface", "surface:zq_snt_surf" in json.dumps(r.get("alternatives")))


def t86_nb63r8_p1_surface_with_no_readable_cover_is_unlistable():
    """NB63 round 8, Antigravity R7-P1: a restricted-built surface over a kind internal reads, but covering only attributes
    internal can't list, can never serve internal, yet export_model(internal) listed its name, sql_object and audience. A
    surface other than the store's own '*' needs at least one listable attribute in its covers; a mixed one stays (as
    decided in round 7)."""
    conn = _r7_sentinel_store()
    S = "surface:exec_salary_cache"
    _r8_surface(conn, S, AT5(5), covers="zq_snt_attr", covers_kinds="member")
    for aud in ("public", "internal"):
        ex = sl.export_model(conn, "9999-12-31T23:59:59Z", audience=aud)
        check("NB63r8 P1: export_model(%s) doesn't list a surface it can read no cover of" % aud,
              "exec_salary_cache" not in json.dumps(ex, default=str) and not sl._listable(conn, S, aud))
    check("NB63r8 P1: ... the restricted audience lists it", sl._listable(conn, S, "restricted"))
    sl.build_obt(conn, "hwclm", {"member": ["zq_snt_attr", "plan_code"]}, "service_from", AT5(6), audience="restricted", name="obt_mixed")
    check("NB63r8 P1: ... a mixed restricted-built surface stays listable to internal", sl._listable(conn, "surface:obt_mixed", "internal"))


def t86_nb63r8_output_shape_rows_name_real_functions_and_kinds():
    """NB63 round 8 (structural): kernel/rows/audience-output-shape.csv is the pass's only input. Every row names a 'redact'
    function of audience-outputs.csv, a kind the gate knows (or another function's shape, or an owned text, reference
    attribute or row with its owner's position: NB63 round 9), and a path it can read; round 7's audience-redact.csv is gone."""
    import csv
    import os
    here = os.path.dirname(os.path.abspath(sl.__file__))
    check("NB63r8: round 7's audience-redact.csv is gone", not os.path.exists(os.path.join(here, "rows", "audience-redact.csv")))
    path = os.path.join(here, "rows", "audience-output-shape.csv")
    rows = list(csv.DictReader(open(path, encoding="utf-8"))) if os.path.exists(path) else []
    with open(os.path.join(here, "rows", "audience-outputs.csv"), encoding="utf-8") as f:
        redact = {r["function"] for r in csv.DictReader(f) if r["output"] == "redact"}
    bad = [r for r in rows if r["function"] not in redact or not (r["as"] in sl.OUTPUT_KINDS or r["as"].startswith("@") and r["as"][1:] in redact)
           or (r["as"] in sl.OWNED_KINDS) != bool(r.get("owner")) or not r.get("why")] if rows else ["no rows"]
    for b in bad[:6]:
        print("  shape row:", b)
    check("NB63r8: every shape row names a redact function, a known kind and a why (%d bad)" % len(bad), not bad)


def t85_nb63r7_redaction_pass_replaces_unlistable_names():
    """NB63 rounds 7 and 8: the output pass replaces a name the audience can't list with _named's placeholder, inside
    nested lists and dicts, and leaves listable names alone. Since round 8 it reads only the positions
    audience-output-shape.csv declares for the function (here plan's), so a key, a data row and a message are never
    touched, however they are spelled."""
    conn = _r7_sentinel_store()
    obj = {"fields": ["paid_amount", "zq_snt_fld"], "keyset": {"attrs": ["plan_code", "zq_snt_attr"], "flags": ["flag:zq_snt_flag"]},
           "mart": {"mart": "mart:zq_snt_mart", "subject": "ZQ_SNT_SUBJECT", "scope": "plan_code = ZQ_SNT_SCOPE"},
           "served_by": {"surface": "surface:tall"}, "alternatives": [{"surface": "surface:zq_snt_surf"}, {"surface": "surface:tall"}],
           "status": "zq_snt_fld", "rows": [{"zq_snt_fld": "zq_snt_fld"}], "zq_snt_fld": 3}
    red = sl._redact(conn, obj, "plan", "internal")
    ph = lambda e: sl._placeholder(e, "internal")
    check("NB63r8: the pass replaces every unlistable name at a declared position (%s)" % json.dumps(red, default=str)[:300],
          red["fields"] == ["paid_amount", ph("field:x")] and red["keyset"] == {"attrs": ["plan_code", ph("term:x")], "flags": [ph("flag:x")]}
          and red["mart"] == {k2: ph("mart:x") for k2 in ("mart", "subject", "scope")}
          and [x["surface"] for x in red["alternatives"]] == [ph("surface:x"), "surface:tall"] and red["served_by"] == {"surface": "surface:tall"})
    check("NB63r8: ... and never a key, a data row or a message", red["status"] == "zq_snt_fld" and red["rows"] == obj["rows"]
          and red["zq_snt_fld"] == 3)
    check("NB63r7: ... nothing to redact returns the object itself", sl._redact(conn, {"fields": ["plan_code"]}, "plan", "internal") == {"fields": ["plan_code"]})
    check("NB63r7: ... and the restricted audience reads it all", sl._redact(conn, obj, "plan", "restricted") == obj)


def t85_nb63r7_every_audience_function_returns_through_the_pass():
    """NB63 round 7 (structural): every public audience-taking function of semantic_layer.py and ossie_bridge.py has a row
    in kernel/rows/audience-outputs.csv, and every row whose output is 'redact' is decorated @_audience_output, so it
    returns through the one output pass; a builder that takes an audience as the level it builds for is a row with a why.
    Checked by injection: an undecorated audience function and a row with no function are reported."""
    import ast
    bad = _audience_outputs()
    for b in bad:
        print("  audience output:", b)
    check("NB63r7: every audience function returns through the pass (%d found)" % len(bad), not bad)
    src = "def leaky(conn, audience):\n    return {'x': 1}\n\n@_audience_output\ndef ok(conn, audience):\n    return 1\n"
    found = _audience_outputs(extra=(src, "t."), rows={"ok": "redact", "gone": "redact"})
    check("NB63r7: ... an injected undecorated function and a row with no function are reported (%s)" % found,
          any("t.leaky" in b for b in found) and any("gone" in b for b in found) and not any("t.ok" in b for b in found))


def _audience_outputs(extra=None, rows=None):
    """Both directions of the output pass, read from the code: problems where a public audience-taking function has no
    row in audience-outputs.csv, a 'redact' row's function isn't decorated @_audience_output, or a row names no function."""
    import ast
    import csv
    import os
    import re
    here = os.path.dirname(os.path.abspath(sl.__file__))
    with open(os.path.join(here, "rows", "audience-outputs.csv"), encoding="utf-8") as f:
        table = {r["function"]: r["output"] for r in csv.DictReader(f)}
    if rows is not None:
        table = dict(table, **{"t." + kk: v for kk, v in rows.items()})
    srcs = [(open(sl.__file__, encoding="utf-8").read(), ""),
            (open(os.path.join(here, "..", "modules", "ossie", "ossie_bridge.py"), encoding="utf-8").read(), "ossie_bridge.")]
    if extra:
        srcs.append(extra)
    out, seen = [], set()
    for src, prefix in srcs:
        for fn in ast.parse(src).body:
            if not isinstance(fn, ast.FunctionDef):
                continue
            name = prefix + fn.name
            seen.add(name)
            args = [a.arg for a in fn.args.args + fn.args.kwonlyargs]
            body = ast.get_source_segment(src, fn)
            takes = "audience" in args or re.search(r"req(?:\[|\.get\()[\"']audience", body)
            if not takes or fn.name.startswith("_"):
                continue
            decorated = any((getattr(d, "id", None) or getattr(d, "attr", None)) == "_audience_output" for d in fn.decorator_list)
            if name not in table:
                out.append("%s (line %d) takes an audience and has no row in audience-outputs.csv" % (name, fn.lineno))
            elif table[name] == "redact" and not decorated:
                out.append("%s (line %d) returns past the output pass (not @_audience_output)" % (name, fn.lineno))
            elif table[name] != "redact" and decorated:
                out.append("%s (line %d) is decorated but its row says %r" % (name, fn.lineno, table[name]))
    out += ["%s: a row in audience-outputs.csv with no such function" % f for f in table if f not in seen
            and (extra or not f.startswith("t."))]
    return out


def _own_nodes(fn):
    """The nodes of a function body, not descending into a nested def or lambda (its returns are its own)."""
    import ast
    todo = list(ast.iter_child_nodes(fn))
    while todo:
        n = todo.pop()
        yield n
        if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            todo += list(ast.iter_child_nodes(n))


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
    # NB63 round 9: every reference attribute (audience-refs.csv) is a name-bearing key too. Round 8's reader knew only
    # audience-names.csv, which didn't list period_anchor, star_anchor or a document surface's sql_object, so plan's
    # semi-additive steps and _eligible's star reason (Antigravity R8-B6) and document's D1 refusal (R8-B7) got past it
    with open(os.path.join(here, "rows", "audience-refs.csv"), encoding="utf-8") as f:
        # NB63 round 10: a `none` row is decided as no reference, and a kind's name follows the kind gate, which stays
        # open (audience-gaps.csv: kind listability): neither is a name-bearing key for messages
        refs = {r["attr"] for r in csv.DictReader(f) if r["refers_to"] not in ("none", "kind", "kinds")}
    keys |= refs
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
        # NB63 round 6, R5-B1: the structure an audience function returns is an output too (plan's out["mart"] carried a
        # mart's subject the Q1c step beside it named through _named): every value assigned into a returned name (out[key]
        # = ..., out = {...}) and every returned expression. Returns of a nested helper are its own, not the function's.
        returned = {"out"} | {n.value.id for n in _own_nodes(fn) if isinstance(n, ast.Return) and isinstance(n.value, ast.Name)}
        for node in ast.walk(fn):
            if isinstance(node, ast.Assign):
                msgs += [node.value for t in node.targets if (isinstance(t, ast.Name) and t.id in returned)
                         or (isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and t.value.id in returned)]
        msgs += [n.value for n in _own_nodes(fn) if isinstance(n, ast.Return) and n.value is not None and not isinstance(n.value, ast.Name)]
        # a row _gated() returned already passed its source's gate: names read from it (r["edge"]) are shown as gated
        is_gated = lambda c: isinstance(c, ast.Call) and "_gated" in (getattr(c.func, "id", None), getattr(c.func, "attr", None))
        rows_of = {t.id for n in ast.walk(fn) if isinstance(n, ast.Assign) and is_gated(n.value) for t in n.targets if isinstance(t, ast.Name)}
        for n in ast.walk(fn):
            if isinstance(n, (ast.For, ast.comprehension)) and (is_gated(n.iter) or (isinstance(n.iter, ast.Name) and n.iter.id in rows_of)):
                rows_of |= {t.id for t in ast.walk(n.target) if isinstance(t, ast.Name)}
        # NB63 round 9: a name read into a variable first (anchor = fields[m]["period_anchor"]; need = ... - covers; t, kind,
        # group_attr, ... = spec["sql_object"].split("|")) is a name too: round 8's reader looked only at subscripts placed
        # in the message itself (Antigravity R8-B6 and R8-B7 got past it that way). A local bound from an ungated read of
        # a reference attribute (audience-refs.csv), or from another such local, carries the name into every message
        # that formats it.
        def bound(target):   # the names an assignment or a loop binds (never the base of a subscript it writes into)
            if isinstance(target, ast.Name):
                return {target.id}
            if isinstance(target, (ast.Tuple, ast.List)):
                return set().union(*(bound(e) for e in target.elts))
            return set()
        transparent = {"sorted", "set", "list", "tuple", "str", "frozenset", "min", "max", "reversed", "split", "strip", "rstrip", "lstrip",
                       "join", "replace", "lower", "upper", "keys", "values", "items", "union", "difference", "intersection", "copy"}

        def bearing(e, tainted):
            """Whether expression `e` carries a name read from a reference attribute: the read itself (outside a row
            _gated() returned), a tainted local, or either through a transparent operation (a slice, a split, a join, a
            set difference, a sort). A call to anything else is the callee's own output, read by its own check; a
            condition decides and isn't carried."""
            if isinstance(e, ast.Name):
                return e.id in tainted
            if isinstance(e, ast.Subscript):
                if isinstance(e.value, ast.Name) and e.value.id in rows_of:
                    return False
                return isinstance(e.slice, ast.Constant) and e.slice.value in refs or bearing(e.value, tainted)
            if isinstance(e, ast.Call):
                name = getattr(e.func, "id", None) or getattr(e.func, "attr", None)
                base = getattr(e.func, "value", None)
                if name == "get" and e.args and isinstance(e.args[0], ast.Constant):
                    if isinstance(base, ast.Name) and base.id in rows_of:
                        return False
                    return e.args[0].value in refs or bearing(base, tainted)
                if name in transparent:
                    return any(bearing(a, tainted) for a in e.args + ([base] if base is not None else []))
                return False
            if isinstance(e, ast.IfExp):
                return bearing(e.body, tainted) or bearing(e.orelse, tainted)
            if isinstance(e, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):   # its own loop names are its own
                local = tainted - set().union(*(bound(g.target) for g in e.generators))
                for g in e.generators:
                    if bearing(g.iter, local):
                        local = local | bound(g.target)
                return any(bearing(x, local) for x in ([e.key, e.value] if isinstance(e, ast.DictComp) else [e.elt]))
            if isinstance(e, ast.BoolOp):   # x or "" is one of its values
                return any(bearing(v, tainted) for v in e.values)
            if isinstance(e, (ast.Compare, ast.Lambda)):
                return False
            return any(bearing(c, tainted) for c in ast.iter_child_nodes(e))

        tainted = set()
        while True:
            more = set(tainted)
            for n in ast.walk(fn):
                if isinstance(n, ast.Assign) and bearing(n.value, tainted):
                    more |= set().union(*(bound(t) for t in n.targets))
                elif isinstance(n, ast.For) and bearing(n.iter, tainted):
                    more |= bound(n.target)
            if more == tainted:
                break
            tainted = more
        # a local that wraps the gate (term = lambda a: _named(conn, "term:" + a, ...)) is the gate
        gates = {"_named", "_names"} | {t.id for n in ast.walk(fn) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Lambda)
                                        and any(isinstance(c, ast.Call) and getattr(c.func, "id", None) in ("_named", "_names") for c in ast.walk(n.value))
                                        for t in n.targets if isinstance(t, ast.Name)}
        for m in msgs:
            gated = {id(x) for n in ast.walk(m) if isinstance(n, ast.Call) and getattr(n.func, "id", None) in gates
                     for x in ast.walk(n)}
            # a tainted local counts where it is formatted into text ('...%s' % x, f-strings, ', '.join(x), '...' + x)
            is_str = lambda x: isinstance(x, ast.Constant) and isinstance(x.value, str)
            formatted = set()
            for n in ast.walk(m):
                parts = []
                if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mod) and is_str(n.left):
                    parts = [n.right]
                elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) and (is_str(n.left) or is_str(n.right)):
                    parts = [n.left, n.right]
                elif isinstance(n, ast.JoinedStr):
                    parts = n.values
                elif isinstance(n, ast.Call) and getattr(n.func, "attr", None) == "join" and is_str(getattr(n.func, "value", None)):
                    parts = n.args
                formatted |= {id(x) for p in parts for x in ast.walk(p)}
            # a comprehension whose every shown element passes the gate: what it iterates over decides, it isn't shown
            gated |= {id(x) for n in ast.walk(m) if isinstance(n, (ast.GeneratorExp, ast.ListComp)) and isinstance(n.elt, ast.Call)
                      and getattr(n.elt.func, "id", None) in gates for g in n.generators for x in ast.walk(g.iter)}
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
                base = n.value if isinstance(n, ast.Subscript) else getattr(n.func, "value", None) if isinstance(n, ast.Call) else None
                if isinstance(base, ast.Name) and base.id in rows_of:
                    continue
                if isinstance(key, ast.Constant) and key.value in keys and id(n) not in gated:
                    out.append("%s%s (line %d) puts %s in a message or returned structure outside _named()" % (prefix, fn.name, n.lineno, key.value))
                elif (isinstance(n, (ast.ListComp, ast.GeneratorExp, ast.SetComp)) and id(n) in formatted and id(n) not in gated
                      and not (isinstance(n.elt, ast.Call) and getattr(n.elt.func, "id", None) in gates) and bearing(n, tainted)):
                    out.append("%s%s (line %d) formats names read from the store into a message outside _named()" % (prefix, fn.name, n.lineno))
                elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in tainted and id(n) not in gated and id(n) in formatted:
                    out.append("%s%s (line %d) puts %s (a name read from the store) in a message or returned structure outside _named()"
                               % (prefix, fn.name, n.lineno, n.id))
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



def t79_nb61_kind_names_quoted_in_ddl():
    """NB61 (review lenses R2): kind names were spliced into DDL unquoted. A kind 'pay--x' made
    'DROP TABLE IF EXISTS sx_tall_pay--x' drop an unrelated table sx_tall_pay (the rest was a comment), then crash.
    Every generated table name now goes through one quoting helper, so safety doesn't depend on the name regex.
    Kernel v0.3.8 also refuses '--' in a 'name' value (a field's entity_kind), but an entity key's kind is not a name
    value: the store still takes 'pay--x:1', so the builders must quote it themselves."""
    check("identifier helper doubles a double quote", sl._qi('a"b') == '"a""b"' and sl._qi("sx_tall_pay--x") == '"sx_tall_pay--x"')
    check("literal helper doubles a single quote", sl._qs("o'k") == "'o''k'")
    conn, _ = fresh()
    try:
        sl.admit_rows(conn, "dash-field", [("field:dash_amt", "label", "Dash"), ("field:dash_amt", "role", "measure"),
                                           ("field:dash_amt", "entity_kind", "pay--x"), ("field:dash_amt", "source_attr", "paid_delta"),
                                           ("field:dash_amt", "transform", "none"), ("field:dash_amt", "aggregation", "sum")],
                      "2099-01-01T00:00:00Z", origin="observed")
        gate = False
    except k.Refusal:
        gate = True
    check("the kernel's gate refuses a field whose entity_kind holds '--'", gate)
    sl.admit_rows(conn, "dash", [("pay--x:1", "paid_delta", "5.00"), ("pay--x:1", "member_key", "member:M001"),
                                 ("pay--x:1", "service_from", "2024-01-15")],
                  "2099-01-01T00:00:00Z", origin="observed")
    canaries = ("sx_tall_pay", "sv_wide_pay", "sm_wide_pay", "star_fact_pay", "star_dim_pay", "sf_pay", "sd_pay")
    for c in canaries:
        conn.execute("CREATE TABLE %s (canary INT)" % c)
    errors = []
    for name, build in (
            ("surfaces", lambda: sl.build_surfaces(conn, "hwclm", ["member", "pay--x"], ("r_dash", "paid_amount", ["claim_form"]),
                                                   "2099-01-02T00:00:00Z")),
            ("star (dim)", lambda: sl.build_star(conn, "hwclm", "pay--x", "service_from", "member_key", "2099-01-02T00:00:00Z")),
            ("star (fact)", lambda: sl.build_star(conn, "pay--x", "member", "service_from", "member_key", "2099-01-02T00:00:00Z")),
            ("snowflake", lambda: sl.build_snowflake(conn, "pay--x", [], "2099-01-02T00:00:00Z")),
            ("documents", lambda: sl.build_documents(conn, "pay--x", "paid_delta", "prior_version", "service_from", "2099-01-02T00:00:00Z"))):
        try:
            build()
        except k.Refusal:
            pass   # a clean refusal is fine; an SQL error or a dropped table isn't
        except sqlite3.Error as e:
            errors.append("%s: %s" % (name, e))
    check("no builder fails with an SQL error on a kind named 'pay--x' (%s)" % errors, not errors)
    left = [c for c in canaries if conn.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (c,)).fetchone()]
    check("every unrelated table named like the prefix before '--' survives (%s)" % sorted(set(canaries) - set(left)),
          len(left) == len(canaries))
    check("the dash kind got its own tall partition, with the right rows",
          conn.execute('SELECT COUNT(*) FROM "sx_tall_pay--x"').fetchone()[0]
          == conn.execute("SELECT COUNT(*) FROM store WHERE entity GLOB 'pay--x:*'").fetchone()[0] == 3)
    check("the planner reads the partitioned surface whose list names it", sl.witness(
        conn, "surface:tall_by_kind", demo.WITNESS_REQUESTS, "2099-01-03T00:00:00Z") == [])
    check("the star's fact table for the dash kind exists and holds its row",
          conn.execute('SELECT COUNT(*) FROM "star_fact_pay--x"').fetchone()[0] == 1)
    try:
        sl.build_star(conn, "pay--x", "member", "no_such_date", "member_key", "2099-01-04T00:00:00Z")
        refused = False
    except k.Refusal:
        refused = True
    check("a star whose fact lacks its anchor refuses before dropping the last good build",
          refused and conn.execute('SELECT COUNT(*) FROM "star_fact_pay--x"').fetchone()[0] == 1)


def t79_nb70_builders_set_based_and_indexed():
    """NB70 (review lenses R2): build_star updated each fact row with a scan of an unindexed table (O(N^2)),
    build_documents re-read the group attribute once per group (O(G x N)), and sem_usage had no index. Checked by
    plan shape and statement counts, not timing, and by the same results as the per-row derivations."""
    conn, _ = fresh()
    stmts = []
    conn.set_trace_callback(stmts.append)
    sl.build_star(conn, "hwclm", "member", "service_from", "member_key", demo.SURFACES_AT)
    sl.build_documents(conn, "hwclm", "hw_claim_id", "prior_version", "service_from", demo.SURFACES_AT)
    conn.set_trace_callback(None)
    upd = [x for x in stmts if x.lstrip().upper().startswith("UPDATE") and "star_fact_" in x]
    check("build_star fills surrogate keys in one set-based UPDATE, not one per fact row (%d)" % len(upd), len(upd) == 1)
    grp = [x for x in stmts if "SELECT DISTINCT entity FROM store" in x]
    check("build_documents reads the group attribute once, not once per group (%d)" % len(grp), len(grp) <= 1)
    # the same surrogate keys and states as the per-row derivation the star used to run
    expected = {}
    for ent, key, at in conn.execute('SELECT entity, "member_key", "service_from" FROM star_fact_hwclm').fetchall():
        hits = conn.execute("SELECT dim_sk FROM star_dim_member WHERE entity = ? AND %s" % sl.covers_day("", "?", "?"),
                            (key, at, at)).fetchall()
        expected[ent] = (hits[0][0] if len(hits) == 1 else None, "ok" if len(hits) == 1 else ("conflict" if hits else "none"))
    got = {e: (sk, st) for e, sk, st in conn.execute("SELECT entity, dim_sk, _dim_state FROM star_fact_hwclm")}
    check("set-based star keys equal the per-row derivation", got == expected and len(got) > 0
          and {v[1] for v in got.values()} >= {"ok", "none"})
    # documents: the same document per group as assembling each group alone from the tall table
    docs = dict(conn.execute("SELECT grp, doc FROM sd_hwclm"))
    alone = {g: json.dumps(sl._assemble(conn, "hwclm", "hw_claim_id", g, "prior_version", "service_from"), sort_keys=True)
             for g in docs}
    check("bucketed documents equal per-group assembly", docs == alone and len(docs) > 0)
    plan = " ".join(str(r) for r in conn.execute("EXPLAIN QUERY PLAN SELECT d.\"plan_code\" FROM star_dim_member d WHERE d.dim_sk = 1"))
    check("the star's reader finds a dimension row by dim_sk through an index (%s)" % plan, "USING" in plan and "INDEX" in plan)
    plan = " ".join(str(r) for r in conn.execute("EXPLAIN QUERY PLAN SELECT dim_sk FROM star_dim_member WHERE entity = 'member:M001'"))
    check("and by entity", "INDEX" in plan)
    plan = " ".join(str(r) for r in conn.execute("EXPLAIN QUERY PLAN SELECT COUNT(*) FROM sem_usage u WHERE u.field = 'paid_amount'"))
    check("sem_fields' usage_count reads sem_usage through an index (%s)" % plan, "INDEX" in plan)
    # a store installed before the index gets it on its next recorded plan (install isn't re-run on a store)
    conn.execute("DROP INDEX sem_usage_field")
    sl.plan(conn, dict(Q), record=True)
    check("a recorded plan adds the sem_usage index to an older store",
          conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'index' AND name = 'sem_usage_field'").fetchone() is not None)


def _doc_counts():
    """The semantic suite's test count as the measured row (modules/determinism/rows/counts.csv, which counts.py
    renders into kernel/README.md in CI), kernel/README.md and STATUS.md state it."""
    import csv
    import os
    import re
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    out = {}
    with open(os.path.join(root, "modules", "determinism", "rows", "counts.csv"), encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    out["counts.csv"] = int(rows[0]["semantic_tests"]) if len(rows) == 1 else None
    status = open(os.path.join(root, "STATUS.md"), encoding="utf-8").read()
    row = [ln for ln in status.splitlines() if ln.startswith("| Semantic layer (")]
    out["STATUS.md"] = int(re.search(r"(\d+) tests", row[0]).group(1)) if row else None
    readme = open(os.path.join(root, "kernel/README.md"), encoding="utf-8").read()
    line = [ln for ln in readme.splitlines() if ln.startswith("python test_semantic_layer.py")]
    out["kernel/README.md"] = int(re.search(r"(\d+) tests", line[0]).group(1)) if line else None
    return out


def t79_nb72_doc_counts_match_collected():
    """NB72 (review lenses R2): STATUS.md said 63 tests and kernel/README.md said 24 while the runner collected 71.
    The live counts must equal what this runner collects (the same rule as __main__ below)."""
    n = len([v for kk, v in globals().items() if kk.startswith("t") and kk[1:2].isdigit() and callable(v)])
    got = _doc_counts()
    check("counts.csv, STATUS.md and kernel/README.md state %d tests for test_semantic_layer.py (%s)" % (n, got),
          all(v == n for v in got.values()))


def _refuses(fn):
    try:
        fn()
    except k.Refusal:
        return True
    return False


def t79_nb65_series_window_months():
    # NB65 (lens review): a series window is read as real calendar months, first <= last, and months count as numbers
    import os
    import subprocess
    conn, _ = fresh()
    at = ["2099-01-01T00:00:00Z"]

    def nxt():
        at[0] = "2099-01-01T%02d:00:00Z" % (int(at[0][11:13]) + 1)
        return at[0]
    for kind, win in (("zmax", "9999-12|9999-12"), ("zbad", "2026-13|2027-01"), ("zzero", "2024-00|2024-02"),
                      ("zrev", "2024-03|2024-01")):
        sl.admit_rows(conn, "win-" + kind, [("kind:" + kind, "series_on", "plan_code"), ("kind:" + kind, "series_window", win),
                                            (kind + ":A", "plan_code", "P1")], nxt())
    check("NB65 a real 9999-12 window is read", sl._series(conn, "zmax") == {"on": "plan_code", "first": "9999-12", "last": "9999-12"})
    for kind in ("zbad", "zzero", "zrev"):
        check("NB65 series window of kind:%s (not real months in order) is refused" % kind, _refuses(lambda: sl._series(conn, kind)))
    # the loop check runs in a child process with a timeout, so a hang fails the check on every platform (no SIGALRM)
    child = ("import derpybase_mini as k, semantic_layer as sl, test_semantic_layer as T\n"
             "conn, _ = T.fresh()\n"
             "sl.admit_rows(conn, 'win-zbad', [('kind:zbad', 'series_on', 'plan_code'), ('kind:zbad', 'series_window', '2026-13|2027-01'),"
             " ('zbad:A', 'plan_code', 'P1')], '2099-01-01T01:00:00Z')\n"
             "try:\n    sl.build_timeseries(conn, 'zbad', '2099-01-01T02:00:00Z')\n    print('built')\n"
             "except k.Refusal:\n    print('refused')\n")
    try:
        out = subprocess.run([sys.executable, "-c", child], cwd=os.path.dirname(os.path.abspath(__file__)),
                             capture_output=True, text=True, timeout=120).stdout.strip()
    except subprocess.TimeoutExpired:
        out = "hung"
    check("NB65 build_timeseries on 2026-13|2027-01 refuses instead of looping forever: %s" % out, out == "refused")
    sl.build_timeseries(conn, "zmax", nxt())
    n = conn.execute("SELECT COUNT(*), MIN(month), MAX(month) FROM ts_zmax").fetchone()
    check("NB65 window 9999-12|9999-12 builds one month, no 10000-01: %s" % (n,), n == (1, "9999-12", "9999-12"))
    check("NB65 _months stops at its last month", sl._months("9999-12", "9999-12") == ["9999-12"]
          and sl._months("2024-11", "2025-02") == ["2024-11", "2024-12", "2025-01", "2025-02"] and sl._months("2024-02", "2024-01") == [])
    check("NB65 _months refuses a month that isn't one", _refuses(lambda: sl._months("2024-00", "2024-02")))
    sl.admit_rows(conn, "win-zempty", [("kind:zempty", "series_on", "plan_code"), ("kind:zempty", "series_window", "2024-01|2024-02")], nxt())
    try:
        sl.build_timeseries(conn, "zempty", nxt())
        empty = conn.execute("SELECT COUNT(*) FROM ts_zempty").fetchone()[0] == 0
    except sqlite3.OperationalError:
        empty = False
    check("NB65 build_timeseries on a kind with no entities builds an empty series", empty)


def t79_nb66_known_at_store_shape():
    # NB66 (lens review): one cutoff read the kernel's way (k._read_time); 'now' is the end of time in the store's shape
    conn, _ = fresh()
    e = "hwclm:LATE#1"
    sl.admit_rows(conn, "late", [(e, "hw_claim_id", "LATE"), (e, "service_from", "2024-01-15"), (e, "paid_delta", "1000.00"),
                                 (e, "claim_form", "PROF")], "2099-01-01T00:00:30Z", origin="observed")
    ka = "2099-01-01T00:00Z"
    check("NB66 kernel does not believe the 00:00:30Z row at 00:00Z", not any(r[0] == e for r in k.believed(conn, ka)))
    check("NB66 keyset at a minutes cutoff on a seconds store doesn't see a later row",
          sl.keyset(conn, "hw_claim_id = LATE", "hwclm", known_at=ka)["count"] == 0)
    check("NB66 trace at a minutes cutoff doesn't see a later row", not sl.trace(conn, e, "hw_claim_id", known_at=ka)["versions"])
    req = {"measures": ["paid_amount"], "dimensions": [], "filters": {"service_month": "2024-01"}}
    check("NB66 plan reads 00:00Z as 00:00:00Z", sl.plan(conn, dict(req, known_at=ka), record=False)["rows"]
          == sl.plan(conn, dict(req, known_at="2099-01-01T00:00:00Z"), record=False)["rows"])
    check("NB66 an impossible known_at is refused, not answered",
          _refuses(lambda: sl.plan(conn, dict(req, known_at="2099-99-99T99:99Z"), record=False)))
    check("NB66 keyset refuses an impossible known_at", _refuses(lambda: sl.keyset(conn, "has(claim_form)", "hwclm", known_at="2099-02-30T00:00Z")))
    c2 = k.connect(real_clock=False)
    sl.install(c2, "2024-01-01T00:00Z")
    sl.admit_rows(c2, "t", [("term:colour", "meaning", "a colour"), ("term:colour", "type", "text"), ("term:colour", "owner", "x")],
                  "2024-01-01T00:00Z")
    sl.admit_rows(c2, "mid", [("thing:B", "colour", "blue")], "2030-01-01T00:00Z")
    check("NB66 a seconds cutoff on a minutes store keeps the row of its minute",
          len(sl.trace(c2, "thing:B", "colour", known_at="2030-01-01T00:00:30Z")["versions"]) == 1)
    sl.admit_rows(c2, "eot", [("thing:A", "colour", "red")], "9999-12-31T23:59Z")
    check("NB66 a row learned 9999-12-31T23:59Z is seen by the default 'now'", len(sl.trace(c2, "thing:A", "colour")["versions"]) == 1)
    check("NB66 data_revision now equals data_revision at the last time", sl.data_revision(c2) == sl.data_revision(c2, "9999-12-31T23:59Z"))


def t79_nb67_carried_holds():
    # NB67 (lens review): a carried hold closes when its successor opens (sem_holds.closed_at); readers use it as of the cutoff
    conn, _ = fresh()
    e = "hwclm:CF#1"
    sl.admit_rows(conn, "cf", [(e, "hw_claim_id", "CF"), (e, "service_from", "2024-01-15"), (e, "paid_delta", "5.00"),
                               (e, "claim_form", "DENT")], "2099-01-01T00:00:00Z", origin="observed")

    def seen(at):
        hc = sum(r["n"] for r in sl.hold_counts(conn, at) if r["attr"] == "claim_form")
        ks = sl.keyset(conn, "held(claim_form)", "hwclm", known_at=at)["count"]
        tr = [h for h in sl.trace(conn, e, "claim_form", known_at=at)["holds"] if not (h.get("closed_at") or h["released_at"] or h["carried_to"])]
        return hc, ks, len(tr)
    base = sl.field(conn, "claim_form")["hold_count"]
    k.decide(conn, "D-CF1", "term:claim_form", "retry", "recheck", "steward", "2099-01-02T00:00:00Z", effect="release")
    k.retry_holds(conn, "cf-retry1", "2099-01-02T00:00:00Z", "D-CF1")
    check("NB67 a carried hold counts once while open: %s" % (seen("2099-01-02T00:00:00Z"),), seen("2099-01-02T00:00:00Z") == (1, 1, 1))
    check("NB67 sem_fields hold_count counts the carried hold once", sl.field(conn, "claim_form")["hold_count"] == base)
    check("NB67 as of before the carry, the first hold is open: %s" % (seen("2099-01-01T12:00:00Z"),), seen("2099-01-01T12:00:00Z") == (1, 1, 1))
    sl.admit_rows(conn, "dom", [("term:claim_form", "allowed", "PROF|INST|DENT")], "2099-01-03T00:00:00Z")
    k.decide(conn, "D-CF2", "term:claim_form", "add DENT", "dental claims are real", "steward", "2099-01-03T00:00:00Z", effect="release")
    k.retry_holds(conn, "cf-retry2", "2099-01-03T00:00:00Z", "D-CF2")
    check("NB67 no phantom open hold after release: %s" % (seen("2099-01-03T00:00:00Z"),), seen("2099-01-03T00:00:00Z") == (0, 0, 0))
    check("NB67 sem_fields hold_count drops after release", sl.field(conn, "claim_form")["hold_count"] == base - 1)
    check("NB67 profile counts no phantom hold", sl.profile(conn)["fields"].get("claim_form", {}).get("held", 0) == base - 1)
    check("NB67 as of between carry and release, still one open hold", seen("2099-01-02T12:00:00Z") == (1, 1, 1))


def _nb68_admit(conn, batch, rows, later, at):
    """Admit rows, then the overlapping dated value(s) in `later` as a second batch one second on. Kernel v0.3.7 holds
    two values for overlapping periods that arrive in one batch (cold read break 7, HOLD-CONFLICT), but a later source
    still adds its own dated value beside an approved one: the store then holds two approved values valid on the same
    day, which is the state the semantic layer's NB68 conflict handling must catch."""
    sl.admit_rows(conn, batch, rows, at, origin="observed")
    sl.admit_rows(conn, batch + "-later", later, at[:-3] + "01Z", origin="observed",
                  source="semantic-model-later")   # its own source: since kernel v0.3.9 a source's own later period trims
                                                   # its earlier one, and two sources disagreeing stay a conflict


def t79_nb68_fact_value_conflicts():
    # NB68 (lens review): a fact attribute with two values valid on its anchor day is a conflict on tall and in documents
    conn, _ = fresh()
    e0 = "hwclm:ONEB#1"   # kernel v0.3.7: both values in one batch are held, and the semantic layer shows the hold
    sl.admit_rows(conn, "oneb", [(e0, "hw_claim_id", "ONEB"), (e0, "service_from", "2024-01-15"), (e0, "paid_delta", "100.00"),
                                 (e0, "claim_form", "PROF"), (e0, "claim_form", "INST", "2024-01-01", "2024-12-31")],
                  "2099-01-01T00:00:00Z", origin="observed")
    held = sorted(conn.execute("SELECT code, value FROM holds WHERE entity = ? AND attr = 'claim_form'", (e0,)).fetchall())
    check("NB68 the kernel holds overlapping values that arrive in one batch: %s" % held,
          held == [("HOLD-CONFLICT", "INST"), ("HOLD-CONFLICT", "PROF")])
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"], "force_surface": "surface:tall",
                       "keyset": {"kind": "hwclm", "expr": "hw_claim_id = ONEB"}}, record=False)
    check("NB68 tall reports the one-batch pair as (held): %s" % r.get("rows"), r["rows"] == [{"claim_form": "(held)", "paid_amount": 100.0}])
    e = "hwclm:TWO#1"
    _nb68_admit(conn, "two", [(e, "hw_claim_id", "TWO"), (e, "service_from", "2024-01-15"), (e, "paid_delta", "100.00"),
                              (e, "claim_form", "PROF")], [(e, "claim_form", "INST", "2024-01-01", "2024-12-31")], "2099-01-01T00:00:00Z")
    both = conn.execute("SELECT COUNT(*) FROM current WHERE entity = ? AND attr = 'claim_form' AND approval = 'approved'", (e,)).fetchone()[0]
    check("NB68 a later source still leaves two approved claim_form values: %d" % both, both == 2)
    req = {"measures": ["paid_amount"], "dimensions": ["claim_form"], "keyset": {"kind": "hwclm", "expr": "hw_claim_id = TWO"}}
    r = sl.plan(conn, dict(req, force_surface="surface:tall"), record=False)
    check("NB68 tall marks two valid claim_form values as (conflict): %s" % r.get("rows"),
          r["rows"] == [{"claim_form": "(conflict)", "paid_amount": 100.0}])
    r = sl.plan(conn, req, record=False)
    check("NB68 the chosen surface agrees: %s" % r.get("rows"), r["rows"] == [{"claim_form": "(conflict)", "paid_amount": 100.0}])
    d = sl.document(conn, "TWO", record=False)
    check("NB68 document marks the conflict", d["doc"]["versions"][0]["attrs"].get("claim_form") == "(conflict)")
    e2 = "hwclm:OUT#1"   # a dated value that doesn't cover the anchor day is not the claim's value that day
    _nb68_admit(conn, "out", [(e2, "hw_claim_id", "OUT"), (e2, "service_from", "2024-01-15"), (e2, "paid_delta", "10.00"),
                              (e2, "claim_form", "PROF")], [(e2, "claim_form", "INST", "2025-01-01", "2025-12-31")], "2099-01-02T00:00:00Z")
    r = sl.plan(conn, dict(req, keyset={"kind": "hwclm", "expr": "hw_claim_id = OUT"}, force_surface="surface:tall"), record=False)
    check("NB68 tall reads the value valid on the anchor day: %s" % r.get("rows"), r["rows"] == [{"claim_form": "PROF", "paid_amount": 10.0}])
    check("NB68 document reads the value valid on the anchor day",
          sl.document(conn, "OUT", record=False)["doc"]["versions"][0]["attrs"].get("claim_form") == "PROF")
    e3 = "hwclm:TWOM#1"   # two measure values on the anchor day: refused, never one summed
    _nb68_admit(conn, "twom", [(e3, "hw_claim_id", "TWOM"), (e3, "service_from", "2024-01-15"), (e3, "paid_delta", "100.00"),
                               (e3, "claim_form", "PROF")], [(e3, "paid_delta", "7.00", "2024-01-01", "2024-12-31")], "2099-01-03T00:00:00Z")
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": [], "keyset": {"kind": "hwclm", "expr": "hw_claim_id = TWOM"},
                       "force_surface": "surface:tall"}, record=False)
    check("NB68 a measure with two values on its anchor day is refused: %s" % r["status"], r["status"] == "refused: conflicting measure values")


def t80_nb67_open_holds_on_a_bare_store():
    # NB67 follow-up: the open-holds rule is one SQL helper that reads only the kernel's holds table, so stores without
    # the semantic layer (send_out, store_studio, the OSI export) count a carried hold once and drop it on release
    conn = k.connect(real_clock=False)
    term = [("meaning", "colour"), ("type", "code"), ("allowed", "red|blue")]
    k.stage(conn, "dict", [{"source_row": a, "entity": "term:colour", "attr": a, "value": v, "source": "t", "origin": "supplied"}
                           for a, v in term])
    k.admit(conn, "dict", "2026-01-01T00:00:00Z")
    k.stage(conn, "b1", [{"source_row": "r1", "entity": "thing:A", "attr": "colour", "value": "green", "source": "t", "origin": "observed"}])
    k.admit(conn, "b1", "2026-01-02T00:00:00Z")
    k.decide(conn, "D-BARE1", "term:colour", "retry", "recheck", "steward", "2026-01-03T00:00:00Z", effect="release")
    k.retry_holds(conn, "b1-retry", "2026-01-03T00:00:00Z", "D-BARE1")

    def n_open(at=None):
        if at is None:
            return conn.execute("SELECT COUNT(*) FROM holds h WHERE " + sl.hold_open("h")).fetchone()[0]
        return conn.execute("SELECT COUNT(*) FROM holds h WHERE " + sl.hold_open("h", "?"), (at, at)).fetchone()[0]
    check("NB67 bare store: a carried hold counts once while open (%s)" % n_open(), n_open() == 1)
    check("NB67 bare store: as of between hold and carry, one open hold", n_open("2026-01-02T12:00:00Z") == 1)
    check("NB67 bare store: as of the carry, one open hold", n_open("2026-01-03T00:00:00Z") == 1)
    k.stage(conn, "dict2", [{"source_row": "allowed2", "entity": "term:colour", "attr": "allowed", "value": "red|blue|green",
                             "source": "t", "origin": "supplied"}])
    k.admit(conn, "dict2", "2026-01-04T00:00:00Z")
    k.decide(conn, "D-BARE2", "term:colour", "add green", "green is real", "steward", "2026-01-04T00:00:00Z", effect="release")
    k.retry_holds(conn, "b1-retry2", "2026-01-04T00:00:00Z", "D-BARE2")
    check("NB67 bare store: no phantom open hold after release (%s)" % n_open(), n_open() == 0)
    check("NB67 bare store: as of after release, none open", n_open("2026-01-05T00:00:00Z") == 0)
    check("NB67 bare store: as of before release, still one", n_open("2026-01-03T12:00:00Z") == 1)
    sl.install(conn, "2026-01-06T00:00:00Z")
    check("NB67 sem_holds uses the same rule", conn.execute("SELECT COUNT(*) FROM sem_holds WHERE closed_at IS NULL").fetchone()[0] == 0
          and [r[0] for r in conn.execute("SELECT closed_at FROM sem_holds ORDER BY hold_id")] == ["2026-01-03T00:00:00Z", "2026-01-04T00:00:00Z"])


def _nb68_measure(conn, name, at, **extra):
    """A hwclm measure on paid_delta for the NB68 follow-ups: one row per field attribute, extra rows as keywords."""
    rows = [("term:" + name, "meaning", "%s of paid_delta" % name), ("term:" + name, "type", "decimal"), ("term:" + name, "unit", "USD"),
            ("term:" + name, "grain", "claim version"), ("term:" + name, "period_anchor", "service_from"), ("term:" + name, "owner", "test"),
            ("field:" + name, "label", name), ("field:" + name, "role", "measure"), ("field:" + name, "entity_kind", "hwclm"),
            ("field:" + name, "source_attr", "paid_delta"), ("field:" + name, "transform", "none"), ("field:" + name, "sensitivity", "internal")]
    sl.admit_rows(conn, "m-" + name, rows + [("field:" + name, a, v) for a, v in sorted(extra.items())], at)


def t81_nb68_conflict_before_every_aggregation():
    # NB68 follow-up (Codex review of PR 1209): the conflict marker is checked on every raw measure before any aggregation
    # path (plain, percentile, locality, semi-additive), so adding a percentile measure can't turn a refusal into an answer
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    _nb68_measure(conn, "p50_paid", at, aggregation="percentile", additivity="non_additive", percentile_of="50")
    _nb68_measure(conn, "paid_loc", at, aggregation="sum", additivity="non_additive", locality="hwclm")
    _nb68_measure(conn, "paid_semi", at, aggregation="sum", additivity="semi_additive", period_rule="last")
    e = "hwclm:DOUBLE#1"
    _nb68_admit(conn, "twoids", [(e, "hw_claim_id", "DOUBLE"), (e, "service_from", "2024-01-15"), (e, "paid_delta", "100.00"),
                                 (e, "claim_form", "PROF")], [(e, "hw_claim_id", "OTHER", "2024-01-01", "2024-12-31")], "2099-01-02T00:00:00Z")
    e2 = "hwclm:CLEAN#1"
    _nb68_admit(conn, "clean", [(e2, "hw_claim_id", "CLEAN"), (e2, "service_from", "2024-01-15"), (e2, "paid_delta", "100.00"),
                                (e2, "claim_form", "PROF")], [(e2, "hw_claim_id", "LATER", "2025-01-01", "2025-12-31")], "2099-01-03T00:00:00Z")

    def ask(ms, grp):
        return sl.plan(conn, {"measures": ms, "dimensions": [], "force_surface": "surface:tall",
                              "keyset": {"kind": "hwclm", "expr": "hw_claim_id = %s" % grp}}, record=False)
    for ms in (["claim_count"], ["claim_count", "p50_paid"], ["claim_count", "paid_loc"], ["claim_count", "paid_semi"],
               ["claim_count", "paid_amount"]):
        r = ask(ms, "DOUBLE")
        check("NB68 %s on a fact with two claim IDs valid on its anchor day is refused: %s %s" % (ms, r["status"], r.get("rows")),
              r["status"] == "refused: conflicting measure values")
    for ms, want in ((["claim_count", "p50_paid"], {"claim_count": 1, "p50_paid": 100.0}),
                     (["claim_count", "paid_loc"], {"claim_count": 1, "paid_loc": 100.0}),
                     (["claim_count", "paid_semi"], {"claim_count": 1, "paid_semi": 100.0})):
        r = ask(ms, "CLEAN")   # mixed measures on a fact whose second ID isn't valid on its anchor day still answer
        check("NB68 mixed %s on a clean fact answers: %s %s" % (ms, r["status"], r.get("rows")),
              r["status"] == "answered" and [{m: (float(v) if v is not None and m != "claim_count" else v) for m, v in row.items()}
                                             for row in r["rows"]] == [want])


def t81_nb68_document_membership_on_anchor_day():
    # NB68 follow-up (Codex review of PR 1209): a version belongs to a group by the group value valid on its anchor day,
    # never by any span it ever had; two group values valid that day are refused, never a pick
    conn, _ = fresh()
    e = "hwclm:LIVE#1"
    _nb68_admit(conn, "probe", [(e, "hw_claim_id", "LIVE"), (e, "service_from", "2024-01-15"), (e, "paid_delta", "100.00"),
                                (e, "claim_form", "PROF")], [(e, "hw_claim_id", "FUTURE", "2025-01-01", "2025-12-31")], "2099-01-02T00:00:00Z")
    e2 = "hwclm:DOUBLE#1"
    _nb68_admit(conn, "twoids", [(e2, "hw_claim_id", "DOUBLE"), (e2, "service_from", "2024-01-15"), (e2, "paid_delta", "100.00"),
                                 (e2, "claim_form", "PROF")], [(e2, "hw_claim_id", "OTHER", "2024-01-01", "2024-12-31")], "2099-01-03T00:00:00Z")
    for use in ("tall", "document"):
        if use == "document":
            sl.build_documents(conn, "hwclm", "hw_claim_id", "prior_version", "service_from", "2099-01-04T00:00:00Z")
        live = sl.document(conn, "LIVE", record=False, _use=use)
        check("NB68 %s: LIVE holds its version: %s" % (use, live["status"]), live["status"] == "answered"
              and [v["entity"] for v in live["doc"]["versions"]] == [e])
        fut = sl.document(conn, "FUTURE", record=False, _use=use)
        check("NB68 %s: FUTURE (valid only in 2025) finds no Jan-2024 version: %s %s" % (use, fut["status"], fut.get("doc")),
              fut["status"] == "refused: not found" and fut.get("doc") is None)
        for g in ("DOUBLE", "OTHER"):
            d = sl.document(conn, g, record=False, _use=use)
            check("NB68 %s: %s, a version in two groups on its anchor day, is refused: %s" % (use, g, d["status"]),
                  d["status"] == "refused: ambiguous group membership" and d.get("doc") is None)
    check("NB68 build_documents stores no empty group", conn.execute("SELECT COUNT(*) FROM sd_hwclm WHERE grp = 'FUTURE' OR doc = 'null'").fetchone()[0] == 0)


def t81_nb65_last_month_of_time():
    # NB65 follow-up (Codex review of PR 1209): a value valid 9999-12-01..9999-12-31 covers 9999-12 in the series and on
    # tall; the month end is the inclusive last calendar day, never 10000-01-01 (text before 9999, NULL in SQLite)
    conn, _ = fresh()
    sl.admit_rows(conn, "end", [("kind:member", "series_window", "9999-12|9999-12"),
                                ("member:LAST", "plan_code", "P1", "9999-12-01", "9999-12-31")], "2099-01-04T00:00:00Z", origin="observed")
    sl.build_timeseries(conn, "member", "2099-01-05T00:00:00Z")
    got = conn.execute("SELECT month, plan_code FROM ts_member WHERE entity = 'member:LAST'").fetchall()
    check("NB65 ts_member holds member:LAST in 9999-12: %s" % got, got == [("9999-12", "P1")])
    r = sl.plan(conn, {"measures": ["member_months"], "dimensions": [], "force_surface": "surface:tall",
                       "keyset": {"kind": "member", "expr": "plan_code = P1"}}, record=False)
    check("NB65 tall member_months counts 9999-12: %s %s" % (r["status"], r.get("rows")), r.get("rows") == [{"member_months": 1}])
    check("NB65 _month_end is the inclusive last day", (sl._month_end("9999-12"), sl._month_end("2024-02"), sl._month_end("2023-02"))
          == ("9999-12-31", "2024-02-29", "2023-02-28"))
    q = "SELECT " + sl.month_end(":m")
    check("NB65 month_end in SQL agrees", [conn.execute(q, {"m": m}).fetchone()[0] for m in ("9999-12-01", "2024-02-01", "2023-11-01")]
          == ["9999-12-31", "2024-02-29", "2023-11-30"])


def t81_cutoff_only_none_is_now():
    # Codex review of PR 1209: only None means now; "" and False are refused as cutoffs, never read as current data
    conn, _ = fresh()
    check("None reads now", sl._cutoff(conn, None).startswith("9999-12-31T23:59"))
    for bad in ("", False):
        check("cutoff %r refused" % (bad,), _refuses(lambda: sl._cutoff(conn, bad)))
        check("plan with known_at %r refused" % (bad,), _refuses(lambda: sl.plan(conn, dict(Q, known_at=bad), record=False)))
        check("data_revision with known_at %r refused" % (bad,), _refuses(lambda: sl.data_revision(conn, bad)))


def t82_nb65_two_entities_in_last_month_of_time():
    # Round-2 review of PR 1209: two dated entities valid in 9999-12 are both counted, in the series and on tall
    conn, _ = fresh()
    sl.admit_rows(conn, "end2", [("kind:member", "series_window", "9999-12|9999-12"),
                                 ("member:LAST1", "plan_code", "P9", "9999-12-01", "9999-12-31"),
                                 ("member:LAST2", "plan_code", "P9", "9999-12-15", "9999-12-31")], "2099-01-04T00:00:00Z", origin="observed")
    sl.build_timeseries(conn, "member", "2099-01-05T00:00:00Z")
    got = conn.execute("SELECT entity, month, plan_code FROM ts_member WHERE plan_code = 'P9' ORDER BY entity").fetchall()
    check("NB65 ts_member holds both 9999-12 entities: %s" % got,
          got == [("member:LAST1", "9999-12", "P9"), ("member:LAST2", "9999-12", "P9")])
    r = sl.plan(conn, {"measures": ["member_months"], "dimensions": [], "force_surface": "surface:tall",
                       "keyset": {"kind": "member", "expr": "plan_code = P9"}}, record=False)
    check("NB65 tall member_months counts both 9999-12 entities: %s %s" % (r["status"], r.get("rows")), r.get("rows") == [{"member_months": 2}])


def t82_nb68_conflicting_measure_alone():
    # Round-2 review of PR 1209: a semi-additive or percentile measure asked alone on a fact whose own measure value has
    # two values valid on its anchor day is refused as a conflict, never answered None or refused as "non-numeric"
    conn, _ = fresh()
    at = "2099-01-01T00:00:00Z"
    _nb68_measure(conn, "p50_paid", at, aggregation="percentile", additivity="non_additive", percentile_of="50")
    _nb68_measure(conn, "paid_semi", at, aggregation="sum", additivity="semi_additive", period_rule="last")
    e = "hwclm:TWOV#1"
    _nb68_admit(conn, "twov", [(e, "hw_claim_id", "TWOV"), (e, "service_from", "2024-01-15"), (e, "paid_delta", "100.00"),
                               (e, "claim_form", "PROF")], [(e, "paid_delta", "7.00", "2024-01-01", "2024-12-31")], "2099-01-02T00:00:00Z")
    for ms in (["paid_semi"], ["p50_paid"]):   # both together is refused as a shape, before any read
        for dims in ([], ["claim_form"]):
            r = sl.plan(conn, {"measures": ms, "dimensions": dims, "force_surface": "surface:tall",
                               "keyset": {"kind": "hwclm", "expr": "hw_claim_id = TWOV"}}, record=False)
            check("NB68 %s by %s on two paid_delta values is refused as a conflict: %s %s" % (ms, dims, r["status"], r.get("rows")),
                  r["status"] == "refused: conflicting measure values")


def t82_nb66_intake_end_of_time_cutoff():
    # Round-2 review of PR 1209: the intake base read still-staged rows whenever the cutoff sorted after the text
    # '9999-12-31', so an explicit known_at of 9999-12-31T00:00:00Z saw an unadmitted row. Staged rows are "now" only
    # when known_at is omitted or None, even if an explicit cutoff matches the end of time
    conn, _ = fresh()
    k.stage(conn, "staged-eot", [
        {"source_row": "se-1", "entity": "hwclm:C_EOT", "attr": "claim_form", "value": "dental", "source": "late.csv", "origin": "observed"},
        {"source_row": "se-2", "entity": "hwclm:C_EOT", "attr": "paid_delta", "value": "555.00", "source": "late.csv", "origin": "observed"}])

    def dental(known_at):
        q = {"measures": ["paid_amount"], "dimensions": ["claim_form"], "explore": True}
        if known_at is not None:
            q["known_at"] = known_at
        return [x for x in (sl.plan(conn, q, record=False).get("rows") or []) if x.get("claim_form") == "dental"]
    check("NB66 intake at 9999-12-31T00:00:00Z doesn't see an unadmitted row: %s" % dental("9999-12-31T00:00:00Z"),
          dental("9999-12-31T00:00:00Z") == [])
    check("NB66 intake at 9999-12-31T23:58:59Z doesn't see an unadmitted row", dental("9999-12-31T23:58:59Z") == [])
    check("NB66 intake now still shows the staged row: %s" % dental(None), len(dental(None)) == 1)
    # C97-07 (cloud ruling, 2026-12-27): only None means now. Any explicit known_at is a point in time, and staged rows
    # are never known at a point in time, so even the end of time _cutoff gives for now sees no unadmitted row
    for eot in ("9999-12-31T23:59:59Z", "9999-12-31T23:59Z", sl._cutoff(conn)):
        check("C97-07 explicit end-of-time known_at %r doesn't see an unadmitted row: %s" % (eot, dental(eot)), dental(eot) == [])


_C97_AUTO = {"name": "auto", "auto_approve": ["supplied", "observed"]}


def _c97_store():
    """A bare store with the live tall surface, for the C97 break-it repros (Antigravity, 2026-12-27)."""
    conn = k.connect(":memory:")
    sl.install(conn, "2026-01-01T00:00:00Z")
    sl.admit_rows(conn, "b-surf", [("surface:tall", a, v) for a, v in (
        ("tier", "S0"), ("form", "tall"), ("sql_object", "store"), ("covers", "*"), ("covers_kinds", "*"),
        ("built_at", "live"), ("clocks", "both"), ("approval_filter", "approved"), ("keeps_holds", "yes"),
        ("audience", "restricted"), ("witness", "passed"))], "2026-01-01T00:00:30Z")
    return conn


def _c97_field(name, kind, src, role, agg=None):
    rows = [("field:" + name, sl.P + "label", name), ("field:" + name, sl.P + "role", role),
            ("field:" + name, sl.P + "entity_kind", kind), ("field:" + name, sl.P + "source_attr", src),
            ("field:" + name, sl.P + "sensitivity", "internal")]
    if role == "measure":
        return rows + [("field:" + name, sl.P + "aggregation", agg), ("field:" + name, sl.P + "additivity", "additive")]
    return rows + [("field:" + name, sl.P + "transform", "none")]


def _c97_admit(conn, batch, rows, at):
    k.stage(conn, batch, [dict({"source_row": str(i), "source": batch, "origin": "supplied"}, **r) for i, r in enumerate(rows)])
    k.admit(conn, batch, at, policy=_C97_AUTO)


def t83_c97_01_kind_prefix_is_exact():
    # LIKE 'pay_a:%' read pay-a, pay1a (and PAY_A) too: '_' is any one character and LIKE ignores case
    conn = _c97_store()
    sl.admit_rows(conn, "b-def", [
        ("term:amt", "meaning", "amount"), ("term:amt", "type", "decimal"), ("term:amt", "unit", "USD"),
        ("term:cat", "meaning", "category"), ("term:cat", "type", "code"), ("term:cat", "allowed", "real|other"),
        ("term:pay_amt", "meaning", "pay_a amount"), ("term:pay_amt", "type", "decimal"), ("term:pay_amt", "unit", "USD"),
        ("term:pay_amt", "grain", "one per pay_a"), ("term:pay_amt", "period_anchor", "svc_date"),
        ("term:svc_date", "meaning", "service date"), ("term:svc_date", "type", "date"),
        ("term:pay_cat", "meaning", "pay_a category"), ("term:pay_cat", "type", "code")]
        + _c97_field("pay_amt", "pay_a", "amt", "measure", "sum") + _c97_field("pay_cat", "pay_a", "cat", "dimension"),
        "2026-01-01T00:01:00Z")
    sl.admit_rows(conn, "b-data", [(e, a, v) for kind, amt in (("pay_a", "100"), ("pay-a", "9000"), ("pay1a", "500"), ("PAY_A", "7"))
                                   for e, a, v in ((kind + ":1", "amt", amt), (kind + ":1", "cat", "real" if kind == "pay_a" else "other"),
                                                   (kind + ":1", "svc_date", "2026-01-15"))],
                  "2026-01-01T00:02:00Z")
    _c97_admit(conn, "b-hold", [{"entity": "pay-a:2", "attr": "cat", "value": "OUTSIDE"}], "2026-01-01T00:03:00Z")
    r = sl.plan(conn, {"measures": ["pay_amt"], "dimensions": ["pay_cat"], "audience": "internal"}, record=False)
    check("C97-01 pay_a reads only pay_a: %s %s" % (r["status"], r.get("rows")), r.get("rows") == [{"pay_cat": "real", "pay_amt": 100.0}])
    check("C97-01 hold_counts for pay_a leaves pay-a's hold out", sl.hold_counts(conn, None, kinds={"pay_a"}) == [])
    check("C97-01 pay-a's hold is still counted for pay-a", len(sl.hold_counts(conn, None, kinds={"pay-a"})) == 1)
    check("C97-01 GLOB metacharacters in a kind are literal", sl._kind_glob("a*b?[c") == "a[*]b[?][[]c:*")


def t83_c97_02_timeseries_surface_refuses_a_conflict():
    # build_timeseries writes X'05' for two values in one month; the surface's compile didn't check it
    conn = _c97_store()
    sl.admit_rows(conn, "b-def", [
        ("term:enrolled", "meaning", "enrolled"), ("term:enrolled", "type", "text"),
        ("term:score", "meaning", "score"), ("term:score", "type", "decimal"),
        ("kind:member", sl.P + "series_on", "enrolled"), ("kind:member", sl.P + "series_window", "2026-01|2026-02"),
        ("term:month", "meaning", "month"), ("term:month", "type", "text")]
        + [("term:" + t, a, v) for t, typ, unit in (("mm", "integer", "months"), ("score_sum", "decimal", "pts"),
                                                    ("score_cnt", "integer", "count"))
           for a, v in (("meaning", t), ("type", typ), ("unit", unit), ("grain", "member-month"), ("period_anchor", "@month"))]
        + _c97_field("month", "member", "@month", "dimension") + _c97_field("mm", "member", "@entity_month", "measure", "count_distinct")
        + _c97_field("score_sum", "member", "score", "measure", "sum")
        + _c97_field("score_cnt", "member", "score", "measure", "count_distinct"), "2026-01-01T00:01:00Z")
    span = {"valid_from": "2026-01-01", "valid_to": "2026-02-28"}
    _c97_admit(conn, "b1", [dict(span, entity="member:1", attr="enrolled", value="yes"),
                            dict(span, entity="member:1", attr="score", value="10")], "2026-01-01T00:02:00Z")
    _c97_admit(conn, "b2", [{"entity": "member:1", "attr": "score", "value": "20", "valid_from": "2026-01-15",
                             "valid_to": "2026-01-31"}], "2026-01-01T00:03:00Z")
    sl.build_timeseries(conn, "member", "2026-01-01T00:04:00Z")
    sl.witness(conn, "surface:timeseries_member", [{"measures": ["mm"], "dimensions": ["month"]}, {"measures": ["mm"], "dimensions": []},
                                                   {"measures": ["mm"], "dimensions": ["month"], "filters": {"month": "2026-01"}}],
               "2026-01-01T00:05:00Z")
    for m in ("score_sum", "score_cnt"):
        tall = sl.plan(conn, {"measures": ["mm", m], "dimensions": ["month"], "force_surface": "surface:tall"}, record=False)
        ts = sl.plan(conn, {"measures": ["mm", m], "dimensions": ["month"], "force_surface": "surface:timeseries_member"}, record=False)
        check("C97-02 %s: tall refuses (%s)" % (m, tall["status"]), tall["status"] == "refused: conflicting measure values")
        check("C97-02 %s: the time-series surface refuses too (%s %s)" % (m, ts["status"], ts.get("rows")),
              ts["status"] == "refused: conflicting measure values")


def t83_c97_05_two_anchor_days_are_a_conflict():
    # two approved anchor days made _single_attr NULL, read as "no anchor": every row, an expired 2025 one included
    conn = _c97_store()
    sl.admit_rows(conn, "b-def", [
        ("term:svc_date", "meaning", "service date"), ("term:svc_date", "type", "date"),
        ("term:paid", "meaning", "paid"), ("term:paid", "type", "decimal"), ("term:paid", "unit", "USD"),
        ("term:paid", "grain", "one per claim"), ("term:paid", "period_anchor", "svc_date"),
        ("term:plan", "meaning", "plan"), ("term:plan", "type", "text"), ("term:grp", "meaning", "group"),
        ("term:grp", "type", "text"), ("term:prev", "meaning", "prev"), ("term:prev", "type", "text")]
        + _c97_field("paid", "claim", "paid", "measure", "sum") + _c97_field("plan", "claim", "plan", "dimension")
        + _c97_field("grp", "claim", "grp", "dimension"), "2026-01-01T00:01:00Z")
    old = {"valid_from": "2025-01-01", "valid_to": "2025-01-31"}
    _c97_admit(conn, "b1", [{"entity": "claim:1", "attr": "svc_date", "value": "2026-06-01"},
                            dict(old, entity="claim:1", attr="paid", value="100"), dict(old, entity="claim:1", attr="plan", value="OLD"),
                            dict(old, entity="claim:1", attr="grp", value="G1")], "2026-01-01T00:02:00Z")
    one = sl.plan(conn, {"measures": ["paid"], "dimensions": ["plan"], "audience": "internal"}, record=False)
    check("C97-05 control: one anchor day, the expired values aren't read: %s" % one.get("rows"),
          one["status"] == "answered" and all(x.get("paid") is None for x in one.get("rows") or []))
    _c97_admit(conn, "b2", [{"entity": "claim:1", "attr": "svc_date", "value": "2026-07-01", "valid_from": "2026-07-01",
                             "valid_to": "2026-07-31"}], "2026-01-01T00:03:00Z")
    r = sl.plan(conn, {"measures": ["paid"], "dimensions": ["plan"], "audience": "internal"}, record=False)
    check("C97-05 two anchor days refuse, never the expired 100: %s %s" % (r["status"], r.get("rows")),
          r["status"] == "refused: conflicting measure values")
    doc = sl._assemble(conn, "claim", "grp", "G1", "prev", "svc_date")
    check("C97-05 the document is ambiguous, not the expired version: %s" % doc, doc is not None and doc.get("ambiguous") == ["claim:1"])



def t83_c97_08_reverse_join_alias_takes_any_kind():
    # the reverse-join alias was "j_" + kind, bare: a NAME_RE kind like claim-line was a SQLite syntax error
    conn = _c97_store()
    P = sl.P
    sl.admit_rows(conn, "b-def", [
        ("term:svc_date", "meaning", "service date"), ("term:svc_date", "type", "date"),
        ("term:paid", "meaning", "paid"), ("term:paid", "type", "decimal"), ("term:paid", "unit", "USD"),
        ("term:paid", "grain", "one per claim"), ("term:paid", "period_anchor", "svc_date"),
        ("term:code", "meaning", "line code"), ("term:code", "type", "text"),
        ("term:claim_id", "meaning", "claim id"), ("term:claim_id", "type", "text"),
        ("term:line_code", "meaning", "line code"), ("term:line_code", "type", "text"),
        ("field:paid", P + "label", "Paid"), ("field:paid", P + "role", "measure"),
        ("field:paid", P + "entity_kind", "claim"), ("field:paid", P + "source_attr", "paid"),
        ("field:paid", P + "aggregation", "sum"), ("field:paid", P + "additivity", "non_additive"),
        ("field:paid", P + "locality", "claim"), ("field:paid", P + "sensitivity", "internal"),
        ("field:line_code", P + "label", "Line Code"), ("field:line_code", P + "role", "dimension"),
        ("field:line_code", P + "entity_kind", "claim-line"), ("field:line_code", P + "source_attr", "code"),
        ("field:line_code", P + "transform", "none"), ("field:line_code", P + "sensitivity", "internal"),
        ("edge:cl_claim", "from", "kind:claim"), ("edge:cl_claim", "to", "kind:claim-line"),
        ("edge:cl_claim", "kind", P + "joins"), ("edge:cl_claim", P + "join_from", "claim_id"),
        ("edge:cl_claim", P + "cardinality", "one_to_many"), ("edge:cl_claim", "rule", "claim has lines")],
        "2026-01-01T00:01:00Z")
    sl.admit_rows(conn, "b-data", [("claim:1", "paid", "100"), ("claim:1", "svc_date", "2026-01-15"),
                                   ("claim-line:1", "claim_id", "claim:1"), ("claim-line:1", "code", "A")],
                  "2026-01-01T00:02:00Z")
    try:
        r = sl.plan(conn, {"measures": ["paid"], "dimensions": ["line_code"], "audience": "internal"}, record=False)
    except sqlite3.OperationalError as e:
        r = {"status": "crashed: %s" % e}
    check("C97-08 a claim-line dimension answers: %s %s" % (r["status"], r.get("rows")),
          r.get("rows") == [{"line_code": "A", "paid": 100.0}])



def t83_c97_06_fact_pivots():
    conn, _ = fresh()
    rows, later = [], []
    for name, day in (("OVER", "2026-06-30"), ("OUTSIDE", "2026-07-01"), ("DOUBLE", "2026-08-01")):
        e = "hwclm:" + name + "#1"
        rows.extend([(e, "hw_claim_id", name), (e, "service_from", day), (e, "paid_delta", "100.00")])
        later.append((e, "service_from", "2026-06-15", "2026-06-01", "2026-06-30") if name == "DOUBLE" else
                     (e, "paid_delta", "90.00", "2026-06-01", "2026-06-30"))
    for name, key in (("KEY", "member:1"), ("GAP", "member:missing")):
        e = "hwclm:" + name + "#1"
        rows.extend([(e, "hw_claim_id", name), (e, "service_from", "2026-06-01"), (e, "member_key", key)])
    later.append(("hwclm:KEY#1", "member_key", "member:2", "2026-06-01", "2026-06-30"))
    _nb68_admit(conn, "pivot", rows, later, "2099-01-01T00:00:00Z")
    sl.build_star(conn, "hwclm", "member", "service_from", "member_key", "2099-01-02T00:00:00Z")
    sl.build_obt(conn, "hwclm", demo.OBT_COLUMNS, "service_from", "2099-01-03T00:00:00Z")
    # The planner excludes dated facts on these surfaces. Check the actual generated tables independently.
    for table in ("star_fact_hwclm", "obt"):
        for name, expected in (("OVER", b"\x05"), ("DOUBLE", b"\x05"), ("OUTSIDE", "100.00")):
            value = conn.execute("SELECT paid_delta FROM " + table + " WHERE entity = ?", ("hwclm:" + name + "#1",)).fetchone()[0]
            check("C97-06 %s %s stored %r" % (table, name, value), value == expected)
    for name, state in (("KEY", "conflict"), ("DOUBLE", "conflict"), ("GAP", "none")):
        row = conn.execute("SELECT dim_sk, _dim_state FROM star_fact_hwclm WHERE entity = ?",
                           ("hwclm:" + name + "#1",)).fetchone()
        check("C97-06 Star %s got %r" % (name, tuple(row)), tuple(row) == (None, state))
    # Plant the marker in otherwise eligible builds to exercise each reader before decimal_sum.
    clean, _ = fresh()
    for surface, table in (("star", "star_fact_hwclm"), ("obt", "obt")):
        clean.execute("UPDATE " + table + " SET paid_delta = X'05' WHERE paid_delta IS NOT NULL")
        r = sl.plan(clean, {"measures": ["paid_amount"], "force_surface": "surface:" + surface}, record=False, _witness=True)
        check("C97-06 %s reader %s %s" % (surface, r["status"], r.get("rows")),
              r["status"] == "refused: conflicting measure values")



# ---------------------------------------------------------------- NB63 round 9: reference attributes, one audience check, shape coverage
_R9 = {}
R9_SENTINELS = R7_SENTINELS + ("zq_secret_vault", "zq_h1_join_key", "zq_snt_date", "zq_snt_chain", "zq_snt_star_only", "zq_snt_ts_live")


def _r9_build():
    """The round-7 sentinel store plus Antigravity's round-8 repros (R8-B1..B8): a restricted join from hwclm to a kind only
    the restricted audience reads; an internal field whose reference attributes (hierarchy_parent, group_of, source_attr,
    period_anchor) name restricted entities, an internal semi-additive measure and an additive one dated by a restricted
    attribute, dob_open (internal) on the restricted birth_date, a listable star anchored on a restricted attribute, a
    proposal whose value names a restricted field, documents chained by a restricted attribute, a witnessed obt that covers
    neither birth_date nor the restricted anchor, and two surfaces over the restricted kind zqk for the Ossie file."""
    conn = _r7_sentinel_store()
    term = lambda n, **kw: [("term:" + n, a, v) for a, v in dict(dict(meaning="x", type="text", owner="t"), **kw).items()]
    fld = lambda n, kind, attr, sens, role="dimension", **kw: [("field:" + n, a, v) for a, v in dict(dict(
        label="L", role=role, entity_kind=kind, source_attr=attr, transform="none", sensitivity=sens), **kw).items()]
    rows = term("zq_h1_join_key") + fld("zq_h1_join_key", "hwclm", "zq_h1_join_key", "restricted")
    rows += term("zq_vault_attr") + fld("zq_vault_attr", "zq_secret_vault", "zq_vault_attr", "restricted")
    rows += [("hwclm:HW-0502323#1", "zq_h1_join_key", "zq_secret_vault:V1"), ("zq_secret_vault:V1", "zq_vault_attr", "x"),
             ("edge:zq_h1_join", "from", "kind:hwclm"), ("edge:zq_h1_join", "kind", sl.P + "joins"), ("edge:zq_h1_join", "to", "kind:zq_secret_vault"),
             ("edge:zq_h1_join", "join_from", "zq_h1_join_key"), ("edge:zq_h1_join", "cardinality", "many_to_one")]
    rows += term("zq_open_div", period_anchor="zq_snt_attr") + fld("zq_open_div", "member", "zq_snt_attr", "internal",
                                                                    hierarchy_parent="zq_snt_fld", group_of="zq_snt_fld")
    rows += term("zq_snt_date", type="date") + fld("zq_snt_date", "hwclm", "zq_snt_date", "restricted")
    rows += [("hwclm:HW-0502323#1", "zq_snt_date", "2024-01-03"), ("hwclm:HW-0502323#1", "zq_snt_chain", "x")]
    measure = dict(type="decimal", unit="USD", grain="claim version", period_anchor="zq_snt_date")
    rows += term("zq_semi_w", **measure) + fld("zq_semi_w", "hwclm", "paid_delta", "internal", role="measure", aggregation="sum",
                                              additivity="semi_additive", period_rule="last")
    rows += term("zq_anch_m", **measure) + fld("zq_anch_m", "hwclm", "paid_delta", "internal", role="measure", aggregation="sum",
                                              additivity="additive")
    rows += term("dob_open") + fld("dob_open", "member", "birth_date", "internal")
    rows += term("zq_snt_chain") + fld("zq_snt_chain", "hwclm", "zq_snt_chain", "restricted")
    sl.admit_rows(conn, "r9", rows, AT5(7))
    sl.build_documents(conn, "hwclm", "hw_claim_id", "zq_snt_chain", "service_from", AT5(8))
    _R9["proposal"] = sl.propose(conn, "field:paid_amount", sl.P + "hierarchy_parent", "zq_snt_fld", "steward", AT5(8))
    sl.admit_rows(conn, "r9-t3", [("member:TYPE3", "plan_code", "OLD", "2024-01-01", "2024-02-29"),
                                  ("member:TYPE3", "plan_code", "NEW", "2024-03-01", None)], AT5(8), origin="observed")
    sl.build_type3(conn, "member", "plan_code", "2024-02-29", "2024-03-01", AT5(8))
    rev = str(sl.data_revision(conn))   # surfaces are bookkeeping: admitting them doesn't move the revision
    live = dict(witness="passed", witness_of=rev + "|2", built_at=rev, clocks="current", keeps_holds="yes", approval_filter="approved")
    _r8_surface(conn, "surface:zq_open_surf", AT5(9), covers="plan_code", covers_kinds="member", form="star", star_anchor="zq_snt_attr")
    _r8_surface(conn, "surface:obt_part", AT5(9), tier="S2", audience="restricted", covers="plan_code",   # weighed, never chosen
                covers_kinds="hwclm|member", star_anchor="service_from", **live)
    _r8_surface(conn, "surface:zq_snt_star_only", AT5(9), form="star", covers="zq_snt_key", covers_kinds="zqk")
    _r8_surface(conn, "surface:zq_snt_ts_live", AT5(9), form="timeseries", covers="zq_snt_key", covers_kinds="zqk", **live)
    return conn


def _r9_store():
    """A copy of the round-9 store, built once per run (a SQLite backup takes milliseconds; building takes seconds)."""
    if "conn" not in _R9:
        _R9["conn"] = _r9_build()
    c = k.connect(real_clock=False)
    _R9["conn"].backup(c)
    return c


def _r9_text(x):
    return x if isinstance(x, str) else json.dumps(x, default=str)


def t87_nb63r9_b1_via_walks_only_listable_joins():
    """NB63 round 9, Antigravity R8-B1: keyset's via() walked every approved join, the restricted ones too, before the
    audience check, so a step past a restricted join named its target kind ('from zq_secret_vault') and a restricted join
    key read differently from a missing one. via() walks only the joins the audience may list; a missing join and an
    unlistable one read the same."""
    conn = _r9_store()
    twin = {"zq_h1_join_key": "zz_gone_join"}
    for aud in ("public", "internal"):
        for expr in ("via(zq_h1_join_key/no_such_hop/x) = 1", "via(zq_h1_join_key/x) = 1", "via(zq_h1_join_key/zq_vault_attr) = x"):
            got = sl.keyset(conn, expr, "hwclm", audience=aud)
            sl._drop_keyset(conn, got)
            gone = sl.keyset(conn, _r8_rename(expr, twin), "hwclm", audience=aud)
            sl._drop_keyset(conn, gone)
            check("NB63r9 B1: %s at %s names no restricted kind (%s)" % (expr, aud, got["status"]), "zq_secret_vault" not in _r9_text(got))
            check("NB63r9 B1: ... and reads as a missing join does (%r vs %r)" % (got["status"], gone["status"]),
                  _r8_rename(got["status"], twin) == gone["status"])
    ks = sl.keyset(conn, "via(zq_h1_join_key/zq_vault_attr) = x", "hwclm", audience="restricted")
    sl._drop_keyset(conn, ks)
    check("NB63r9 B1: ... the restricted audience walks the join (%s)" % ks["status"], ks["status"] == "ok" and ks["count"] == 1)


def t87_nb63r9_b2_stitch_missing_and_unreadable_read_the_same():
    """NB63 round 9, Antigravity R8-B2: plan() read a missing and an unreadable measure the same since round 8, but a direct
    stitch() call still said 'zq_snt_fld is not readable' for one and "'x' matches no field" for the other. stitch follows
    plan's rule: below the widest audience both are 'refused: audience' with the one placeholder."""
    conn = _r9_store()
    twin = {"zq_snt_fld": "zz_gone_fld"}
    for aud in ("public", "internal"):
        got = sl.stitch(conn, {"measures": ["zq_snt_fld"], "audience": aud}, record=False)
        gone = sl.stitch(conn, {"measures": ["zz_gone_fld"], "audience": aud}, record=False)
        check("NB63r9 B2: stitch at %s refuses an unreadable measure as audience (%s)" % (aud, got["status"]), got["status"] == "refused: audience")
        check("NB63r9 B2: ... and a missing one the same way (%s)" % gone["status"], gone["status"] == got["status"]
              and _r8_rename(got["steps"], twin) == gone["steps"])
        check("NB63r9 B2: ... its steps don't echo the restricted name", "zq_snt_fld" not in _r9_text(got["steps"]))
    r = sl.stitch(conn, {"measures": ["zz_gone_fld"], "audience": "restricted"}, record=False)
    check("NB63r9 B2: ... the widest audience is told a name is unknown (%s)" % r["status"], r["status"] == "refused: unknown name")


def _r9_audience_calls(conn, aud):
    """One call of each of the 17 audience functions at `aud` (an audience value of any type), by name."""
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sl.__file__)), "..", "modules", "ossie"))
    import ossie_bridge as ob
    K = "9999-12-31T23:59:59Z"
    return {"plan": lambda: sl.plan(conn, {"measures": ["paid_amount"], "audience": aud}, record=False),
            "stitch": lambda: sl.stitch(conn, {"measures": ["pmpm"], "dimensions": [], "audience": aud}, record=False),
            "keyset": lambda: sl.keyset(conn, "plan_code = HMO-ADV", "member", audience=aud),
            "key_filter": lambda: sl.key_filter(conn, "member", "plan_code = HMO-ADV", audience=aud, record=False),
            "type3_keys": lambda: sl.type3_keys(conn, "member", "plan_code", "2024-01-01", "2024-02-01", "prior", "OLD", aud),
            "model_graph": lambda: sl.model_graph(conn, aud), "export_model": lambda: sl.export_model(conn, K, audience=aud),
            "profile": lambda: sl.profile(conn, aud), "wiki_pages": lambda: sl.wiki_pages(conn, aud),
            "document": lambda: sl.document(conn, "HW-0502323", audience=aud, record=False),
            "synthetic_preview": lambda: sl.synthetic_preview(conn, dict(Q, audience=aud)),
            "field_page": lambda: sl.field_page(conn, "plan_code", aud), "object_page": lambda: sl.object_page(conn, "surface:tall", aud),
            "trace": lambda: sl.trace(conn, "member:P001", "plan_code", audience=aud),
            "network": lambda: sl.network(conn, "has(plan_code)", "member", "hwclm", "member_key", "member_key", audience=aud),
            "ossie export": lambda: ob.export(conn, K, audience=aud), "ossie export_imported": lambda: ob.export_imported(conn, audience=aud)}


def t87_nb63r9_b3_no_audience_is_refused_before_anything_runs():
    """NB63 round 9, Antigravity R8-B3: audience=None skipped the check and the output pass in every function (eleven raised
    KeyError(None), object_page returned the unredacted page), and plan() given req['audience'] of '' or None raised
    KeyError. The audience is checked once, before anything runs: None and '' are refused like any unknown audience, in
    all 17 functions, by keyword, by position or in the request. Only Ossie's export_imported reads None, as its import
    round trip (its row in audience-outputs.csv says so)."""
    conn, _ = fresh()
    for aud in (None, ""):
        for name, call in _r9_audience_calls(conn, aud).items():
            if name == "ossie export_imported" and aud is None:
                r = call()
                check("NB63r9 B3: export_imported with no audience is the import round trip (%s)" % type(r).__name__, isinstance(r, list))
                continue
            try:
                r = call()
                ok = (isinstance(r, dict) and str(r.get("status", "")).startswith("refused: unknown audience")
                      or isinstance(r, str) and "refused: unknown audience" in r)
                got = str(r)[:80]
            except k.Refusal as e:
                ok, got = "unknown audience" in str(e), "Refusal: %s" % e
            except Exception as e:
                ok, got = False, "%s: %s" % (type(e).__name__, e)
            check("NB63r9 B3: %s refuses audience %r cleanly (%s)" % (name, aud, got), ok)
    r = sl.plan(conn, {"measures": ["paid_amount"]}, record=False)
    check("NB63r9 B3: ... a request with no audience key is still internal's (%s)" % r["status"], r["status"] == "answered")


def t87_nb63r9_b4_multi_parent_hierarchy_survives_the_pass():
    """NB63 round 9, Antigravity R8-B4: the shape declared export_model's fields[*].hierarchy_parent as one field, so a
    valid '|' list of parents ('plan_code|bill_kind') read as one unlistable name and became a placeholder, even for the
    restricted audience. A reference attribute's position follows its row in audience-refs.csv: a list keeps the parents
    the audience may list."""
    conn = _r9_store()
    sl.admit_rows(conn, "r9-b4", [("field:claim_form", "hierarchy_parent", "plan_code|bill_kind"),
                                  ("field:adj_type", "hierarchy_parent", "plan_code|zq_snt_fld")], AT5(11))
    for aud in ("internal", "restricted"):
        fs = {f["field"]: f for f in sl.export_model(conn, "9999-12-31T23:59:59Z", audience=aud)["fields"]}
        check("NB63r9 B4: export_model(%s) keeps both listable parents (%s)" % (aud, fs["claim_form"]["hierarchy_parent"]),
              fs["claim_form"]["hierarchy_parent"] == "plan_code|bill_kind")
        want = "plan_code" if aud == "internal" else "plan_code|zq_snt_fld"
        check("NB63r9 B4: ... and the listable ones of a mixed list (%s)" % fs["adj_type"]["hierarchy_parent"],
              fs["adj_type"]["hierarchy_parent"] == want)


def t87_nb63r9_b5_ossie_file_lists_only_listable_surfaces():
    """NB63 round 9, Antigravity R8-B5: ossie_bridge._usable_surfaces read every surface, so an internal file's receipt
    listed a blocked star over the restricted kind zqk, and its generated_from named a witnessed restricted time series.
    A surface the audience can't list is never weighed, as in plan()."""
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sl.__file__)), "..", "modules", "ossie"))
    import ossie_bridge as ob
    conn = _r9_store()
    K = "9999-12-31T23:59:59Z"
    for aud in ("public", "internal"):
        text = _r9_text(ob.export(conn, K, audience=aud))
        check("NB63r9 B5: the %s file and receipt name no unlistable surface" % aud,
              "zq_snt_star_only" not in text and "zq_snt_ts_live" not in text)
    text = _r9_text(ob.export(conn, K, audience="restricted"))
    check("NB63r9 B5: ... the restricted file weighs them", "zq_snt_star_only" in text and "zq_snt_ts_live" in text)


def t87_nb63r9_b6_plan_reasons_and_steps_name_attributes_through_the_gate():
    """NB63 round 9, Antigravity R8-B6: plan's surface reasons (_eligible: 'doesn't cover birth_date', a star's anchor) and
    its semi-additive steps ('zq_semi_w (last on zq_snt_date)') named attributes raw while the SQL beside them was hidden.
    Every attribute in them is named under the term gate."""
    conn = _r9_store()
    reqs = ({"measures": ["paid_amount"], "dimensions": ["dob_open"]}, {"measures": ["zq_semi_w"], "dimensions": []},
            {"measures": ["zq_anch_m"], "dimensions": []}, {"measures": ["zq_anch_m"], "dimensions": ["plan_code"]})
    for aud in ("public", "internal"):
        for req in reqs:
            r = sl.plan(conn, dict(req, audience=aud), record=False)
            text = _r9_text([r.get("steps"), r.get("alternatives"), r.get("status")])
            leaked = [s for s in ("birth_date", "zq_snt_date") if s in text]
            check("NB63r9 B6: plan %s at %s names no restricted attribute in steps or reasons (%s)" % (req["measures"], aud, leaked), not leaked)
    r = sl.plan(conn, dict(reqs[0], audience="restricted"), record=False)
    obt = lambda r: [a["reason"] for a in r.get("alternatives") or [] if a["surface"] == "surface:obt_part"]
    check("NB63r9 B6: ... the restricted audience is told what a surface doesn't cover (%s)" % obt(r),
          obt(r) and obt(r)[0].startswith("doesn't cover birth_date"))
    r = sl.plan(conn, dict(reqs[0], audience="internal"), record=False)
    check("NB63r9 B6: ... internal is told by placeholder (%s)" % obt(r),
          obt(r) and obt(r)[0].startswith("doesn't cover " + sl._placeholder("term:x", "internal")))
    r = sl.plan(conn, dict(reqs[3], audience="internal"), record=False)
    check("NB63r9 B6: ... and a star's anchor by placeholder too (%s)" % obt(r),
          obt(r) and obt(r)[0] == "obt picked each dimension row on service_from; this measure is dated by " + sl._placeholder("term:x", "internal"))


def t87_nb63r9_b7_document_names_its_attributes_through_the_gate():
    """NB63 round 9, Antigravity R8-B7: document()'s D1 refusal named the group attribute the audience can't read, and the
    document it returned carried its chain_attr and group_attr at positions the shape didn't declare (a restricted
    chain_attr came back raw). Both are named under the term gate."""
    conn = _r9_store()
    r = sl.document(conn, "HW-0502323", audience="public", record=False)
    check("NB63r9 B7: public's D1 refusal names no unreadable attribute (%s)" % r["steps"][0]["detail"],
          r["status"] == "refused: audience" and "hw_claim_id" not in _r9_text(r["steps"]))
    r = sl.document(conn, "HW-0502323", audience="internal", record=False)
    # PR 87, SIB-08: a chain attribute the audience can't read orders the versions, so the document now refuses outright
    # (it answered with the attribute redacted before); either way it names no restricted chain attribute
    check("NB63r9 B7: internal's document names no restricted chain attribute (%s)" % r["status"],
          r["status"] == "refused: audience" and "zq_snt_chain" not in _r9_text(r))
    r = sl.document(conn, "HW-0502323", audience="restricted", record=False)
    check("NB63r9 B7: ... the restricted audience reads it", r["doc"]["chain_attr"] == "zq_snt_chain")


def t87_nb63r9_b8_reference_attributes_pass_the_gate():
    """NB63 round 9, Antigravity R8-B8: a listable entity's reference attributes (hierarchy_parent, group_of, source_attr,
    period_anchor, star_anchor) and a proposal's proposed_value were shown raw by trace, field_page, wiki_pages,
    object_page and export_model's proposals. Every stored value of a reference attribute (kernel/rows/audience-refs.csv)
    is shown through _ref_shown, which gates the entity it names."""
    conn = _r9_store()
    K = "9999-12-31T23:59:59Z"
    calls = [("trace %s" % a, lambda aud, e=e, a=a: sl.trace(conn, e, a, audience=aud)) for e, a in (
        ("field:zq_open_div", sl.P + "hierarchy_parent"), ("field:zq_open_div", sl.P + "group_of"), ("field:zq_open_div", sl.P + "source_attr"),
        ("surface:zq_open_surf", sl.P + "star_anchor"), ("term:zq_open_div", "period_anchor"), ("surface:documents", sl.P + "sql_object"))]
    calls += [("field_page zq_open_div", lambda aud: sl.field_page(conn, "zq_open_div", aud)),
              ("wiki_pages", lambda aud: sl.wiki_pages(conn, aud)),
              ("object_page term", lambda aud: sl.object_page(conn, "term:zq_semi_w", aud)),
              ("object_page surface", lambda aud: sl.object_page(conn, "surface:zq_open_surf", aud)),
              ("object_page documents", lambda aud: sl.object_page(conn, "surface:documents", aud)),
              ("export_model", lambda aud: sl.export_model(conn, K, audience=aud))]
    restricted = ("zq_snt_fld", "zq_snt_attr", "zq_snt_date", "zq_snt_chain")
    for what, call in calls:
        leaked = [s for s in restricted if s in _r9_text(call("internal"))]
        check("NB63r9 B8: %s at internal names no restricted entity (%s)" % (what, leaked), not leaked)
    seen = _r9_text([call("restricted") for _, call in calls])
    check("NB63r9 B8: ... the restricted audience reads them all", all(s in seen for s in restricted))
    props = sl.export_model(conn, K, audience="internal")["proposals"]
    check("NB63r9 B8: a proposal's value naming a restricted field is gated (%s)" % [p["proposed_value"] for p in props],
          props and all(p["proposed_value"] != "zq_snt_fld" for p in props))


def _r9_shape_covers(function, steps, shape=None):
    """Whether a position of `function`'s output (steps: ('key', k) or ('idx', i) from the root) is declared in
    kernel/rows/audience-output-shape.csv: a row whose path matches it, or a prefix of it for a subtree kind (a non-name,
    or another function's shape, read from there on), or its list's items for a name kind."""
    shape = shape or sl.OUTPUT_SHAPE
    for r in shape.get(function, ()):
        pat, rest = sl._PATH_STEP.findall(r["path"]), list(steps)
        for p in pat:
            if not rest:
                break
            t, v = rest[0]
            if not (p == "[*]" and t == "idx" or p == "{*}" and t == "key" or p == "[%s]" % v and t == "idx" or p == v and t == "key"):
                break
            rest = rest[1:]
        else:
            if r["as"].startswith("@"):
                if _r9_shape_covers(r["as"][1:], rest, shape):
                    return True
            elif not rest or r["as"] in getattr(sl, "NON_NAME_KINDS", ()) or (len(rest) == 1 and rest[0][0] == "idx"):
                return True
    return False


def _r9_leaves(o, p=()):
    if isinstance(o, dict):
        for kk, v in o.items():
            yield from _r9_leaves(v, p + (("key", kk),))
    elif isinstance(o, (list, tuple, set, frozenset)):
        for i, v in enumerate(sorted(o, key=str) if isinstance(o, (set, frozenset)) else o):
            yield from _r9_leaves(v, p + (("idx", i),))
    elif isinstance(o, str):
        yield p, o


def _r9_path(steps):
    return "".join("[*]" if t == "idx" else "." + str(v) for t, v in steps).lstrip(".") or "(the whole return)"


def _r9_undeclared(outputs, shape=None):
    """Every returned string's position that the shape doesn't declare, by function (each reported once)."""
    out = {}
    for fn, res in outputs:
        for steps, _v in _r9_leaves(res):
            if not _r9_shape_covers(fn, steps, shape):
                out.setdefault("%s: %s" % (fn, _r9_path(steps)), None)
    return list(out)


def _r9_echo(res, fn, depth=0):
    """The caller's own words in an answer, at the positions the shape declares as `echo` (a request, an expression, a
    traced entity), at any depth (a sample plan's request inside an export)."""
    if isinstance(res, dict):
        for kk, v in res.items():
            if kk in ("request", "expr", "atoms") or (fn == "trace" and depth == 0 and kk in ("entity", "attr")):
                yield v
            else:
                yield from _r9_echo(v, fn, depth + 1)
    elif isinstance(res, (list, tuple)):
        for v in res:
            yield from _r9_echo(v, fn, depth + 1)


def _r9_outputs(conn, aud):
    """The real output of every audience function on the round-9 store at `aud`, by its audience-outputs.csv name: the
    round-7 calls (every function with a variety of arguments, sentinels named) plus document, synthetic_preview,
    network with a label, type3_keys, both Ossie functions and the round-9 repros."""
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sl.__file__)), "..", "modules", "ossie"))
    import ossie_bridge as ob
    K = "9999-12-31T23:59:59Z"
    out = [(what.split()[0], res) for what, res in _r7_audience_calls(conn, aud)]
    calls = [("document", lambda: sl.document(conn, "HW-0502323", audience=aud, record=False)),
             ("document", lambda: sl.document(conn, "NO-SUCH-CLAIM", audience=aud, record=False)),
             ("synthetic_preview", lambda: sl.synthetic_preview(conn, dict(Q, audience=aud))),
             ("network", lambda: sl.network(conn, "has(plan_code)", "member", "hwclm", "member_key", "member_key", label_attr="plan_code", audience=aud)),
             ("network", lambda: sl.network(conn, "has(plan_code)", "member", "hwclm", "member_key", "member_key", label_attr="zq_snt_attr", audience=aud)),
             ("type3_keys", lambda: sl.type3_keys(conn, "member", "plan_code", "2024-02-29", "2024-03-01", "prior", "OLD", aud)),
             ("ossie_bridge.export", lambda: ob.export(conn, K, audience=aud)),
             ("ossie_bridge.export_imported", lambda: ob.export_imported(conn, audience=aud)),
             ("export_model", lambda: sl.export_model(conn, K, audience=aud)),
             ("object_page", lambda: sl.object_page(conn, "surface:documents", aud)),
             ("object_page", lambda: sl.object_page(conn, _R9.get("proposal", "proposal:x"), aud)),
             ("field_page", lambda: sl.field_page(conn, "zq_open_div", aud)),
             ("stitch", lambda: sl.stitch(conn, {"measures": ["zq_snt_fld"], "audience": aud}, record=False))]
    calls += [("trace", lambda e=e, a=a: sl.trace(conn, e, a, audience=aud)) for e, a in (
        ("field:zq_open_div", sl.P + "hierarchy_parent"), ("surface:zq_open_surf", sl.P + "star_anchor"), ("term:zq_open_div", "period_anchor"),
        ("surface:documents", sl.P + "sql_object"))]
    calls += [("plan", lambda r=r: sl.plan(conn, dict(r, audience=aud), record=False)) for r in (
        {"measures": ["paid_amount"], "dimensions": ["dob_open"]}, {"measures": ["zq_semi_w"], "dimensions": []},
        {"measures": ["zq_anch_m"], "dimensions": ["plan_code"]}, {"measures": ["paid_amount"], "dimensions": [], "preview": True},
        {"measures": ["paid_amount"], "dimensions": ["service_month"], "nested": {"measures": ["paid_amount"], "dimensions": []}})]
    calls += [("keyset", lambda e=e: sl.keyset(conn, e, "hwclm", audience=aud)) for e in (
        "via(zq_h1_join_key/zq_vault_attr) = x", "via(zq_h1_join_key/no_such_hop/x) = 1")]
    for fn, call in calls:
        try:
            res = call()
        except k.Refusal as e:
            res = None
        if isinstance(res, dict) and res.get("table"):
            sl._drop_keyset(conn, res)
        out.append((fn, res))
    return out


def t87_nb63r9_output_shape_covers_every_returned_string():
    """NB63 round 9 (property): round 8's shape listed the positions that hold names, so a position nobody listed (a
    document's chain_attr, an Ossie receipt item) was never read, and a reviewer found it. Now every position that holds
    a string in what an audience function returns is declared in kernel/rows/audience-output-shape.csv: as a name the
    pass judges, or as one of the non-name kinds (a value that is never a name, data, a message built through _named, the
    caller's echo, a page rendered from gated rows, an Ossie file built from layer_rows' rows). The real output of every
    audience function on a rich store, at every audience, is walked; an undeclared position fails here. And no sentinel
    reaches a lower audience anywhere in it, except as the caller's own words."""
    conn = _r9_store()
    bad, leaks, per_aud = [], [], {}
    for aud in ("public", "internal", "restricted"):
        outs = _r9_outputs(conn, aud)
        per_aud[aud] = outs
        bad += [b for b in _r9_undeclared(outs) if b not in bad]
    for b in bad[:40]:
        print("  undeclared:", b)
    check("NB63r9: every returned string's position is declared in the shape (%d undeclared)" % len(bad), not bad)
    fns = {fn for fn, _ in per_aud["internal"]}
    with open(sl.Path(sl.__file__).with_name("rows").joinpath("audience-outputs.csv"), encoding="utf-8") as f:
        redact = {r["function"] for r in __import__("csv").DictReader(f) if r["output"] == "redact"}
    check("NB63r9: ... every audience function was walked (%s missing)" % sorted(redact - fns), redact <= fns)
    for aud in ("public", "internal"):
        for fn, res in per_aud[aud]:
            text = _r9_text(res)
            echo = _r9_text(list(_r9_echo(res, fn)))
            leaks += ["%s %s: %s" % (aud, fn, s) for s in R9_SENTINELS if s in text and s not in echo]
    for x in leaks[:12]:
        print("  sentinel:", x)
    check("NB63r9: ... and no sentinel reaches a lower audience (%d found)" % len(leaks), not leaks)
    undeclared = _r9_undeclared([("plan", {"status": "x", "zz_new_position": "zq_snt_fld"})])
    check("NB63r9: ... a new position nobody declared is reported (%s)" % undeclared, undeclared == ["plan: zz_new_position"])


def t87_nb63r9_reference_attributes_declared_in_every_shape():
    """NB63 round 9 (structural): kernel/rows/audience-refs.csv names every attribute on every entity kind that holds a
    reference to another entity. Every reader that shows a stored value of one goes through _ref_shown: the row gate and
    the listed-row gates call _gate_refs (trace, object_page, field_page, wiki_pages and export_model read through them),
    and every output shape that returns rows of an entity kind (a `row` position) declares each reference attribute those
    rows carry as a `ref` position owned by the same column. Checked on the real export: a column a row carries that is a
    reference attribute of its kind and isn't declared is reported, and so is one removed from the shape."""
    import ast
    import csv
    import os
    here = os.path.dirname(os.path.abspath(sl.__file__))
    with open(os.path.join(here, "rows", "audience-refs.csv"), encoding="utf-8") as f:
        refs = list(csv.DictReader(f))
    known = getattr(sl, "REF_KINDS", set(sl.REF_PREFIX) | {"proposed", "doc_spec"})   # round 10 adds names, expr and none
    bad = ["%s.%s: refers_to %r unknown" % (r["kind"], r["attr"], r["refers_to"]) for r in refs if r["refers_to"] not in known or not r["why"]]
    src = open(sl.__file__, encoding="utf-8").read()
    fns = {fn.name: fn for fn in ast.parse(src).body if isinstance(fn, ast.FunctionDef)}
    for g in ("_gate_row", "_gate_listable", "_gate_field", "_redact"):
        calls = {getattr(n.func, "id", None) for n in ast.walk(fns[g]) if isinstance(n, ast.Call)}
        if not calls & {"_gate_refs", "_ref_shown"} and not (g == "_gate_field" and "_gate_listable" in calls and "_gate_refs" in calls):
            bad.append("%s doesn't show reference values through _gate_refs/_ref_shown" % g)

    def missing(shape):
        out = []
        conn = _r9_store()
        ex = sl.export_model(conn, "9999-12-31T23:59:59Z", audience="restricted")
        for fn, res in (("export_model", ex),):
            for r in shape.get(fn, ()):
                if r["as"] != "row":
                    continue
                path = r["path"]
                items = res.get(path[:-3]) if path.endswith("[*]") else None
                for it in items or []:
                    ent = it.get(r["owner"]) or ""
                    kind = ent.split(":", 1)[0] if ":" in ent else None
                    for col in it:
                        if (kind, col) in sl.AUDIENCE_REFS and not any(x["path"] == "%s.%s" % (path, col) and x["as"] == "ref"
                                                                       and x["owner"] == r["owner"] for x in shape[fn]):
                            out.append("%s %s.%s (a %s reference) isn't a ref position" % (fn, path, col, kind))
        return sorted(set(out))
    bad += missing(sl.OUTPUT_SHAPE)
    rows_of = [r["path"] for r in sl.OUTPUT_SHAPE.get("export_model", ()) if r["as"] == "row"]
    for want in ("fields[*]", "surfaces[*]", "proposals[*]", "relationships[*]", "dimension_values[*]", "context[*]"):
        if want not in rows_of:
            bad.append("export_model %s isn't declared as rows of an entity" % want)
    for b in bad:
        print("  refs:", b)
    check("NB63r9: every reference attribute is shown through the one helper and declared where rows carry it (%d found)" % len(bad), not bad)
    cut = {fn: [r for r in rows if not (fn == "export_model" and r["path"] == "surfaces[*].star_anchor")] for fn, rows in sl.OUTPUT_SHAPE.items()}
    check("NB63r9: ... a reference attribute removed from the shape is reported", any("star_anchor" in b for b in missing(cut)))


def t87_nb63r9_messages_read_names_through_variables():
    """NB63 round 9 (structural): round 8's message reader (_message_names) missed plan's semi-additive steps,
    _eligible's reasons and document's D1 refusal (Antigravity R8-B6, R8-B7) for two reasons: it knew only the keys of
    audience-names.csv, which didn't list period_anchor, star_anchor or a document surface's sql_object; and it read only
    a name-bearing subscript placed in the message itself, never one read into a variable first (anchor = ...; t, kind,
    group_attr = sql_object.split('|')) or a list built from one (need - covers). It now reads every reference attribute
    of audience-refs.csv, follows each into the locals bound from it, and reports one formatted into a message outside
    _named(). Checked by injection, both ways."""
    import ast
    src = ("def f(conn, s, req):\n    a = req['audience']\n    anchor = s.get('star_anchor')\n"
           "    covers = set((s['covers'] or '').split('|'))\n"
           "    return 'picked on %s; no %s' % (anchor, ', '.join(sorted(covers)))\n\n"
           "def g(conn, s, req):\n    a = req['audience']\n    anchor = s.get('star_anchor')\n    term = lambda x: _named(conn, 'term:' + x, a, x)\n"
           "    covers = set((s['covers'] or '').split('|'))\n"
           "    return 'picked on %s; no %s' % (_named(conn, 'term:' + anchor, a, anchor), ', '.join(term(x) for x in sorted(covers)))\n\n"
           "def h(conn, spec, audience):\n    t, kind, group_attr = spec['sql_object'].split('|')\n"
           "    step('D1', 'refused', '%s is not readable' % group_attr)\n"
           "    step('D2', 'refused', '%s (last on %s)' % ('m', spec['period_anchor']))\n")
    bad = _message_names(ast.parse(src), src, "t.")
    for b in bad:
        print("  injected:", b)
    check("NB63r9: a reference attribute read into a variable and formatted into a message is reported (%d)" % len(bad),
          any("t.f (line 5)" in b and "anchor" in b for b in bad) and any("t.f (line 5)" in b and "covers" in b for b in bad)
          and any("t.h (line 16)" in b and "group_attr" in b for b in bad) and any("t.h (line 17)" in b and "period_anchor" in b for b in bad))
    check("NB63r9: ... and the same names through _named or a local wrapping it aren't", not any("t.g" in b for b in bad))



# ---------------------------------------------------------------- NB63 round 10: Ossie names and SQL, generated SQL, reference attributes, document
_R10 = {}
K10 = "9999-12-31T23:59:59Z"


def _r10_ob():
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sl.__file__)), "..", "modules", "ossie"))
    import ossie_bridge as ob
    return ob


def _r10_term(n, **kw):
    return [("term:" + n, a, v) for a, v in dict(dict(meaning="x", type="text", owner="t"), **kw).items()]


def _r10_fld(n, kind, attr, sens, role="dimension", **kw):
    return [("field:" + n, a, v) for a, v in dict(dict(label="L", role=role, entity_kind=kind, source_attr=attr, transform="none",
                                                       sensitivity=sens), **kw).items()]


def _r10_surfaces(conn):
    """`conn` with its star and member time series rebuilt at the current revision and witnessed (the round-9 store's
    are stale: its rows came after the demo built them), so an Ossie file may serve from them."""
    sl.build_star(conn, "hwclm", "member", "service_from", "member_key", AT5(12), audience="restricted")
    sl.build_timeseries(conn, "member", AT5(12), audience="restricted")
    reqs = [dict(r, audience="restricted") for r in demo.WITNESS_REQUESTS]   # witnessed for the widest audience, as built
    for s in ("surface:star", "surface:timeseries_member"):
        bad = sl.witness(conn, s, reqs, AT5(12))
        if bad:   # the store's own conflicting member spans (two requests on the star): witness on the rest
            sl.witness(conn, s, [r for r in reqs if r not in [b["request"] for b in bad]], AT5(12))
    return conn


def _r10_sql_strings(o):
    """Every SQL string in an Ossie file: a field's or metric's expression and a dataset's source."""
    if isinstance(o, dict):
        for kk, v in o.items():
            if kk in ("sql", "source") and isinstance(v, str):
                yield v
            else:
                yield from _r10_sql_strings(v)
    elif isinstance(o, (list, tuple)):
        for v in o:
            yield from _r10_sql_strings(v)


def _r10_unlistable(conn, sql, aud):
    """The references of kernel-generated SQL that `aud` may not list (round 11: the references its builder recorded,
    sl._sql_closed; the text is never read). An Ossie file's SQL is the file's, checked for sentinels."""
    return sl._sql_closed(conn, sql, aud) if isinstance(sql, sl._SQL) else []


def t88_nb63r10_b1_ossie_file_names_and_sql_pass_the_gate():
    """NB63 round 10, Antigravity R9-B1: ossie_bridge.export() read sem_surfaces and the kind's series raw, so an internal
    file's relationship said 'valid on zq_snt_date' (a restricted star anchor) and a time series dataset said 'holds
    zq_snt_attr in' (a restricted series attribute). And a field the audience reads over an attribute it can't
    (dob_open on birth_date) got layer_rows' gated source_attr, the attribute placeholder, spliced in as its SQL. No
    placeholder is ever SQL: such a field is withheld; and a name in the file passes the gate."""
    ob = _r10_ob()
    conn = _r10_surfaces(_r9_store())
    sl.admit_rows(conn, "r10-b1", [("surface:star", "star_anchor", "zq_snt_date")], AT5(13))
    text = _r9_text(ob.export(conn, K10, audience="internal"))
    check("NB63r10 B1: an internal file names no restricted star anchor", "zq_snt_date" not in text and "valid on" in text)
    check("NB63r10 B1: ... the restricted file does", "zq_snt_date" in _r9_text(ob.export(conn, K10, audience="restricted")))
    conn = _r9_store()
    sl.admit_rows(conn, "r10-b1s", [("kind:member", "series_on", "zq_snt_attr")], AT5(12))
    conn = _r10_surfaces(conn)
    doc, rc = ob.export(conn, K10, audience="internal")
    check("NB63r10 B1: an internal file names no restricted series attribute", "zq_snt_attr" not in _r9_text([doc, rc]))
    check("NB63r10 B1: ... the restricted file does", "holds zq_snt_attr in" in _r9_text(ob.export(conn, K10, audience="restricted")))
    conn = _r10_surfaces(_r9_store())
    for aud in ("public", "internal"):
        doc, rc = ob.export(conn, K10, audience=aud)
        sqls = list(_r10_sql_strings(doc))
        bad = [x for x in sqls if sl._PLACEHOLDER.search(x)]
        check("NB63r10 B1: no placeholder is spliced into the %s file's SQL (%s)" % (aud, bad[:2]), sqls and not bad)
        names = sorted({n for x in sqls for n in _r10_unlistable(conn, x, aud)})
        check("NB63r10 B1: ... and no SQL in it names an attribute %s can't list (%s)" % (aud, names), not names)
        fields = {f["name"] for d in doc.get("datasets") or [] for f in d.get("fields") or []}
        check("NB63r10 B1: ... dob_open, whose attribute %s can't read, isn't offered" % aud, "dob_open" not in fields)


def _r10_locality(anchor=False, overlap=False, open_key=False):
    """An undated kind zq_par with a locality measure, reached from a dated one_to_many reverse link on zq_child whose
    key zq_rev_fk only a restricted field reads. With `anchor`, zq_child is dated by a restricted attribute (zq_cdate,
    the period anchor of a restricted measure); with `overlap`, one child's link spans overlap."""
    conn = _r9_store()
    rows = _r10_term("zq_p_amt", type="decimal", unit="USD", grain="x") + _r10_term("zq_p_avg", type="decimal", unit="USD", grain="x", period_anchor="zq_p_amt")
    rows += _r10_fld("zq_p_avg", "zq_par", "zq_p_amt", "internal", role="measure", aggregation="avg", additivity="non_additive", locality="zq_par")
    rows += _r10_fld("zq_p_amt", "zq_par", "zq_p_amt", "internal")
    rows += _r10_term("zq_rev_fk") + _r10_fld("zq_rev_fk", "zq_child", "zq_rev_fk", "internal" if open_key else "restricted")
    rows += _r10_term("zq_c_cat") + _r10_term("zq_c_dim") + _r10_fld("zq_c_dim", "zq_child", "zq_c_cat", "internal")
    E = "edge:zq_par_child"
    rows += [(E, "from", "kind:zq_par"), (E, "kind", sl.P + "joins"), (E, "to", "kind:zq_child"), (E, "join_from", "zq_rev_fk"),
             (E, "cardinality", "one_to_many"), ("zq_par:A", "zq_p_amt", "10"), ("zq_par:B", "zq_p_amt", "20"),
             ("zq_child:C1", "zq_c_cat", "X"), ("zq_child:C1", "zq_rev_fk", "zq_par:A", "2024-01-01", "2024-06-30"),
             ("zq_child:C1", "zq_rev_fk", "zq_par:B", "2024-07-01", "2024-12-31"), ("zq_child:C2", "zq_c_cat", "Y"),
             ("zq_child:C2", "zq_rev_fk", "zq_par:B", "2024-01-01", "2024-12-31")]
    if anchor:
        rows += _r10_term("zq_cdate", type="date") + _r10_fld("zq_cdate", "zq_child", "zq_cdate", "restricted")
        rows += _r10_term("zq_cm", type="decimal", unit="USD", grain="x", period_anchor="zq_cdate")
        rows += _r10_fld("zq_cm", "zq_child", "zq_cm_v", "restricted", role="measure", aggregation="sum", additivity="additive")
        rows += [("zq_child:C1", "zq_cdate", "2024-03-01"), ("zq_child:C2", "zq_cdate", "2024-08-01")]
    if overlap:
        rows += [("zq_child:C1", "zq_rev_fk", "zq_par:B", "2024-02-01", "2024-04-30")]
    _admit_layered(conn, "r10-loc", rows, AT5(12))
    return conn


def t88_nb63r10_b2_generated_sql_and_compile_refusals_pass_the_gate():
    """NB63 round 10, Antigravity R9-B2: plan's SQL check listed the attributes it thought the SQL read (the fields', the
    joins', the measure's anchor), but the compiler also reads a time series' attribute and a locality child's date
    anchor, so out['sql'] came back with x.attr = 'zq_snt_attr' and ad.attr = 'zq_cdate'. And _compile's refusals
    (ambiguous anchor, a dated reverse link with no anchor, a conflicting reverse link) named a restricted anchor or join
    key raw. Generated SQL is an output: what it reads is the list its compiler recorded (round 11), and a question whose SQL would need
    an attribute no field asked gives the audience is refused with a gated reason, never half-redacted. _compile's
    messages name attributes through _named."""
    conn = _r9_store()
    sl.admit_rows(conn, "r10-b2s", [("kind:member", "series_on", "zq_snt_attr")], AT5(12))
    req = {"measures": ["member_months"], "dimensions": [], "force_surface": "surface:tall"}
    r = sl.plan(conn, dict(req, audience="internal"), record=False)
    check("NB63r10 B2: a time series on a restricted attribute names it nowhere at internal (%s)" % r["status"], "zq_snt_attr" not in _r9_text(r))
    check("NB63r10 B2: ... its SQL is not shown, whole (the measure's own attribute follows its gate, as t36 holds) (%s)" % r.get("sql", "")[:60],
          r["status"] == "answered" and r["sql"] == "(SQL not shown: it reads %s)" % sl._placeholder("term:x", "internal"))
    r = sl.plan(conn, dict(req, audience="restricted"), record=False)
    check("NB63r10 B2: ... the restricted audience is answered (%s)" % r["status"], r["status"] == "answered" and "zq_snt_attr" in r["sql"])
    conn = _r10_locality(anchor=True, open_key=True)
    req = {"measures": ["zq_p_avg"], "dimensions": ["zq_c_dim"], "force_surface": "surface:tall"}
    r = sl.plan(conn, dict(req, audience="internal"), record=False)
    check("NB63r10 B2: a locality child's restricted date anchor is named nowhere at internal (%s)" % r["status"],
          "zq_cdate" not in _r9_text(r))
    # C100-03a: an anchor only a restricted field declares is no anchor to internal: the question reads as the one with
    # no anchor at all (below), never as a refusal that says a restricted anchor exists
    check("NB63r10 B2: ... and the question is refused as if no anchor existed (%s)" % r["status"], r["status"] == "refused: ambiguous date anchor")
    r = sl.plan(conn, dict(req, audience="restricted"), record=False)
    check("NB63r10 B2: ... the restricted audience is answered (%s)" % r["status"], r["status"] == "answered" and "zq_cdate" in r["sql"])
    conn = _r10_locality()
    r = sl.plan(conn, dict(req, audience="internal"), record=False)
    check("NB63r10 B2: a dated reverse link with no anchor names no restricted join key (%s)" % r["status"],
          r["status"] == "refused: ambiguous date anchor" and "zq_rev_fk" not in _r9_text(r))
    r = sl.plan(conn, dict(req, audience="restricted"), record=False)
    check("NB63r10 B2: ... the restricted audience is told which (%s)" % r["steps"][-1]["detail"], "zq_rev_fk" in _r9_text(r["steps"]))
    conn = _r10_locality(anchor=True, overlap=True)
    for aud in ("internal", "restricted"):
        r = sl.plan(conn, dict(req, audience="restricted" if aud == "restricted" else aud), record=False)
        if aud == "restricted":
            check("NB63r10 B2: an overlapping reverse link names its key to the restricted audience (%s)" % r["status"],
                  r["status"] == "refused: conflicting single-owner reverse link" and "zq_rev_fk" in _r9_text(r["steps"]))
        else:
            check("NB63r10 B2: ... and no restricted key or anchor to internal (%s)" % r["status"],
                  r["status"].startswith("refused") and "zq_rev_fk" not in _r9_text(r) and "zq_cdate" not in _r9_text(r))
    conn = _r9_store()
    rows = _r10_term("zq_rdate", type="date") + _r10_fld("zq_rdate", "hwclm", "zq_rdate", "restricted")
    rows += _r10_term("zq_rpaid", type="decimal", unit="USD", grain="claim version", period_anchor="zq_rdate")
    rows += _r10_fld("zq_rpaid", "hwclm", "paid_delta", "restricted", role="measure", aggregation="sum", additivity="additive")
    rows += _r10_term("member_age", type="integer", unit="years", grain="member") + _r10_term("zq_age_loc", type="decimal", unit="years", grain="member", period_anchor="service_from")
    rows += _r10_fld("zq_age_loc", "member", "member_age", "internal", role="measure", aggregation="avg", additivity="non_additive", locality="member")
    rows += [("edge:join-member-hwclm", "from", "kind:member"), ("edge:join-member-hwclm", "kind", sl.P + "joins"),
             ("edge:join-member-hwclm", "to", "kind:hwclm"), ("edge:join-member-hwclm", "join_from", "member_key"),
             ("edge:join-member-hwclm", "cardinality", "one_to_many"), ("member:P001", "member_age", "40"),
             ("hwclm:ZQ1#1", "hw_claim_id", "ZQ1"), ("hwclm:ZQ1#1", "service_from", "2046-06-30"), ("hwclm:ZQ1#1", "paid_delta", "1"),
             ("hwclm:ZQ1#1", "member_key", "member:P001", "2046-01-01", "2046-12-31")]
    _admit_layered(conn, "r10-amb", rows, AT5(12))
    req = {"measures": ["zq_age_loc"], "dimensions": ["service_month"], "force_surface": "surface:tall"}
    r = sl.plan(conn, dict(req, audience="internal"), record=False)
    # PR136-AG-01 (Antigravity): the internal measures anchored on zq_snt_date, which a restricted field reads, no longer
    # make an internal question ambiguous (the ambiguity told internal a hidden anchor exists): service_from answers
    check("NB63r10 B2: an anchor only restricted fields read makes nothing ambiguous at internal, and is never named (%s)" % r["status"],
          r["status"] == "answered" and "zq_rdate" not in _r9_text(r) and "zq_snt_date" not in _r9_text(r))
    r = sl.plan(conn, dict(req, audience="restricted"), record=False)
    check("NB63r10 B2: ... the restricted audience is told both (%s)" % r["status"], "zq_rdate" in _r9_text(r["steps"]))


def t88_nb63r10_b3_reference_attributes_are_complete_and_proposals_fold():
    """NB63 round 10, Antigravity R9-B3: _ref_shown read a proposal's value as the attribute the row passed in, so a
    pending row rewriting proposed_attr (hierarchy_parent -> meaning) showed a restricted field in export_model's
    proposals while trace hid it; and audience-refs.csv had no row for a field's deprecated_by, a flag's flag_fields and
    flag_from_view, an edge's rel_keys or a mart's mart_scope, so their values came back raw. Every attribute a proposal
    ever named is read and the strictest reading wins; the five attributes are reference rows."""
    conn = _r9_store()
    pid = sl.propose(conn, "field:paid_amount", sl.P + "hierarchy_parent", "plan_code|zq_snt_fld", "steward", AT5(10))
    sl.admit_rows(conn, "r10-b3p", [(pid, "proposed_attr", sl.P + "meaning")], AT5(11), policy={"name": "proposals-v1", "auto_approve": ()})
    props = sl.export_model(conn, K10, audience="internal")["proposals"]
    check("NB63r10 B3: a rewritten proposal's value is read as every attribute it named (%s)" % [p.get("proposed_value") for p in props],
          "zq_snt_fld" not in _r9_text(props))
    check("NB63r10 B3: ... trace agrees", "zq_snt_fld" not in _r9_text(sl.trace(conn, pid, sl.P + "proposed_value", audience="internal")))
    conn = _r9_store()
    O = "flag:zq_open_flag"
    _r7_mart(conn, "mart:zq_open_mart", "plan_code = HMO-ADV", AT5(10), fields="paid_amount|plan_code", subject="open")
    sl.admit_rows(conn, "r10-b3", [("field:paid_amount", "deprecated_by", "zq_snt_fld"),
                                   (O, "flag_label", "L"), (O, "flag_kind", "member"), (O, "flag_fields", "plan_code"),
                                   (O, "flag_keys", "member:P001"), (O, "flag_sensitivity", "internal"),
                                   (O, "flag_from_view", "surface:zq_snt_star_only"),
                                   ("edge:join-hwclm-member", "rel_keys", "member_key|zq_snt_attr")], AT5(11))
    props = [sl.propose(conn, O, sl.P + "flag_fields", "zq_snt_fld", "steward", AT5(12)),
             sl.propose(conn, O, sl.P + "flag_from_view", "surface:zq_snt_star_only", "steward", AT5(12)),
             sl.propose(conn, "mart:zq_open_mart", sl.P + "mart_scope", "flag(zq_snt_flag)", "steward", AT5(12))]
    check("NB63r10 B3: the open flag and mart are listable to internal",
          sl._listable(conn, O, "internal") and sl._listable(conn, "mart:zq_open_mart", "internal"))
    calls = [("trace deprecated_by", lambda a: sl.trace(conn, "field:paid_amount", sl.P + "deprecated_by", audience=a)),
             ("object_page paid_amount", lambda a: sl.object_page(conn, "field:paid_amount", a)),
             ("field_page paid_amount", lambda a: sl.field_page(conn, "paid_amount", a)),
             ("object_page flag", lambda a: sl.object_page(conn, O, a)),
             ("trace flag_from_view", lambda a: sl.trace(conn, O, sl.P + "flag_from_view", audience=a)),
             ("object_page edge", lambda a: sl.object_page(conn, "edge:join-hwclm-member", a)),
             ("trace rel_keys", lambda a: sl.trace(conn, "edge:join-hwclm-member", sl.P + "rel_keys", audience=a)),
             ("export_model", lambda a: sl.export_model(conn, K10, audience=a))]
    calls += [("object_page %s" % p, lambda a, p=p: sl.object_page(conn, p, a)) for p in props]
    calls += [("trace %s" % p, lambda a, p=p: sl.trace(conn, p, sl.P + "proposed_value", audience=a)) for p in props]
    for what, call in calls:
        leaked = [x for x in ("zq_snt_fld", "zq_snt_attr", "zq_snt_star_only", "zq_snt_flag") if x in _r9_text(call("internal"))]
        check("NB63r10 B3: %s at internal names no restricted entity (%s)" % (what, leaked), not leaked)
    seen = _r9_text([call("restricted") for _, call in calls])
    check("NB63r10 B3: ... the restricted audience reads them",
          all(x in seen for x in ("zq_snt_fld", "zq_snt_attr", "zq_snt_star_only", "flag(zq_snt_flag)")))


def t88_nb63r10_b4_document_related_kinds_and_aux_pass_the_gate():
    """NB63 round 10, Antigravity R9-B4: document() kept a related kind reached over an open join key even when the
    audience reads nothing of that kind, so the kind's name came back as a dict key and inside the placeholder ('(a
    zq_secret_vault2 not readable ...)'); and _aux() served a document surface the audience can't list, naming its table.
    A related kind the audience reads nothing of is left out, a placeholder names no data kind, and an auxiliary surface
    serves only an audience that may list it."""
    conn = _r9_store()
    rows = _r10_term("zq_open_v2fk") + _r10_fld("zq_open_v2fk", "hwclm", "zq_open_v2fk", "internal")
    rows += _r10_term("zq_v2_attr") + _r10_fld("zq_v2_attr", "zq_secret_vault2", "zq_v2_attr", "restricted")
    E = "edge:zq_v2_join"
    rows += [("hwclm:HW-0502323#1", "zq_open_v2fk", "zq_secret_vault2:V2"), ("zq_secret_vault2:V2", "zq_v2_attr", "y"),
             (E, "from", "kind:hwclm"), (E, "kind", sl.P + "joins"), (E, "to", "kind:zq_secret_vault2"), (E, "join_from", "zq_open_v2fk"),
             (E, "cardinality", "many_to_one")]
    sl.admit_rows(conn, "r10-b4", rows, AT5(12))
    # PR 87, SIB-08: _r9_store's chain attribute is restricted, so internal is refused the document; this check is about
    # related kinds, so the documents are rebuilt on the open chain attribute the demo uses
    sl.build_documents(conn, "hwclm", "hw_claim_id", "prior_version", "service_from", AT5(13))
    r = sl.document(conn, "HW-0502323", audience="internal", record=False)
    rel = [v.get("related") for v in (r.get("doc") or {}).get("versions") or []]
    check("NB63r10 B4: internal's document relates no kind it reads nothing of (%s)" % r["status"],
          r["status"] == "answered" and rel and "zq_secret_vault2" not in _r9_text(rel) and not sl._PLACEHOLDER.search(_r9_text(rel)))
    r = sl.document(conn, "HW-0502323", audience="restricted", record=False)
    check("NB63r10 B4: ... the restricted audience reads the related kind", "zq_secret_vault2" in _r9_text(r.get("doc")))
    check("NB63r10 B4: a placeholder names no data kind (%s)" % sl._placeholder("zq_secret_vault2:V2", "internal"),
          "zq_secret_vault2" not in sl._placeholder("zq_secret_vault2:V2", "internal"))
    conn = _r9_store()
    sl.admit_rows(conn, "r10-b4d", [("surface:documents", "covers_kinds", "zqk")], AT5(12))
    sl.build_documents(conn, "hwclm", "hw_claim_id", "prior_version", "service_from", AT5(13))   # open chain (PR 87, SIB-08)
    sl.witness_aux(conn, "surface:documents", ["HW-0502323", "HW-0500006"], AT5(14))
    check("NB63r10 B4: the document surface is unlistable to internal", not sl._listable(conn, "surface:documents", "internal"))
    r = sl.document(conn, "HW-0502323", audience="internal", record=False)
    check("NB63r10 B4: ... so it doesn't serve internal (%s, %s)" % (r.get("served_by"), r["steps"][0]),
          r.get("served_by") != "surface:documents" and "sd_hwclm" not in _r9_text(r) and not sl._PLACEHOLDER.search(_r9_text(r["steps"][0])))



def _r10_copy(key, build):
    """A copy of a round-10 store, built once per run (as _r9_store)."""
    if key not in _R10:
        _R10[key] = build()
    c = k.connect(real_clock=False)
    _R10[key].backup(c)
    return c


def _r10_ambiguous():
    """The round-9 store with a member-side locality measure reached over a one_to_many join, and hwclm dated by an
    internal anchor (service_from), a restricted one (zq_rdate) and the round-9 store's restricted zq_snt_date."""
    conn = _r9_store()
    rows = _r10_term("zq_rdate", type="date") + _r10_fld("zq_rdate", "hwclm", "zq_rdate", "restricted")
    rows += _r10_term("zq_rpaid", type="decimal", unit="USD", grain="claim version", period_anchor="zq_rdate")
    rows += _r10_fld("zq_rpaid", "hwclm", "paid_delta", "restricted", role="measure", aggregation="sum", additivity="additive")
    rows += _r10_term("member_age", type="integer", unit="years", grain="member")
    rows += _r10_term("zq_age_loc", type="decimal", unit="years", grain="member", period_anchor="service_from")
    rows += _r10_fld("zq_age_loc", "member", "member_age", "internal", role="measure", aggregation="avg", additivity="non_additive", locality="member")
    rows += [("edge:join-member-hwclm", "from", "kind:member"), ("edge:join-member-hwclm", "kind", sl.P + "joins"),
             ("edge:join-member-hwclm", "to", "kind:hwclm"), ("edge:join-member-hwclm", "join_from", "member_key"),
             ("edge:join-member-hwclm", "cardinality", "one_to_many"), ("member:P001", "member_age", "40"),
             ("hwclm:ZQ1#1", "hw_claim_id", "ZQ1"), ("hwclm:ZQ1#1", "service_from", "2046-06-30"), ("hwclm:ZQ1#1", "paid_delta", "1"),
             ("hwclm:ZQ1#1", "member_key", "member:P001", "2046-01-01", "2046-12-31")]
    _admit_layered(conn, "r10-amb", rows, AT5(12))
    return conn


R10_SENTINELS = R9_SENTINELS + ("zq_cdate", "zq_rdate", "zq_secret_vault2")
R10_PLANS = ({"measures": ["paid_amount"], "dimensions": ["claim_form", "bill_kind"], "shape": "tree"},
             {"measures": ["paid_amount"], "dimensions": ["claim_form", "bill_kind"], "shape": "flow"},
             {"measures": ["paid_amount"], "dimensions": ["claim_form"], "filters": {"service_month": "2024-03"},
              "offset": {"field": "service_month", "lag_months": 12}},
             {"measures": ["paid_amount"], "dimensions": ["service_month"], "nested": {"grain": ["claim_form"], "aggregation": "avg"}},
             {"measures": ["claim_count"], "dimensions": ["paid_month"]},
             {"measures": ["paid_amount"], "dimensions": ["plan_code"], "keyset": {"kind": "member", "expr": "sex = F", "valid_on": "2025-01-01"}},
             {"measures": ["member_months"], "dimensions": ["coverage_month"]},
             {"measures": ["member_months"], "dimensions": ["plan_code"], "force_surface": "surface:tall"},
             {"measures": ["zq_semi_w"], "dimensions": ["plan_code"]},
             {"measures": ["pmpm"], "dimensions": ["plan_code"]},
             {"measures": ["zq_p_avg"], "dimensions": ["zq_c_dim"], "force_surface": "surface:tall"},
             {"measures": ["zq_p_avg"], "dimensions": [], "force_surface": "surface:tall"})
R10_STITCHES = ({"measures": ["pmpm"], "dimensions": ["plan_code"]}, {"measures": ["pmpm"], "dimensions": ["claim_form"]},
                {"measures": ["pmpm"], "dimensions": [], "filters": {"coverage_month": "2025-01"}},
                {"measures": ["pmpm"], "dimensions": ["plan_code"], "keyset": {"kind": "member", "expr": "sex = F"}})


def _r10_outputs(aud):
    """NB63 round 10, Antigravity R9-B5: the round-9 matrix never asked a tree or a flow, an offset, a nested question
    that answers, a pairing refusal, a key set on a day, a series or semi-additive measure, a locality path, a stitch
    whose part is refused, or any of _compile's refusals, so 48 positions those return were never walked. Every
    audience function's real output at `aud`: the round-9 calls on a store that also holds a locality path (a dated
    reverse link, a restricted child anchor) and a fresh witnessed star and time series, plus those questions, plus the
    stores where _compile refuses (an ambiguous anchor, a reverse link with no anchor, an overlapping one) and where a
    time series is on a restricted attribute. (store, function, result) triples; built once per audience."""
    if ("outs", aud) in _R10:
        return _R10[("outs", aud)]
    main = _r10_copy("main", lambda: _r10_surfaces(_r10_locality(anchor=True, open_key=True)))
    out = [(main, fn, res) for fn, res in _r9_outputs(main, aud)]
    for r in R10_PLANS:
        out.append((main, "plan", sl.plan(main, dict(r, audience=aud), record=False)))
    for r in R10_STITCHES:
        out.append((main, "stitch", sl.stitch(main, dict(r, audience=aud), record=False)))
    out.append((main, "export_model", sl.export_model(main, K10, sample_requests=R10_PLANS[:6], audience=aud)))
    req = {"measures": ["zq_p_avg"], "dimensions": ["zq_c_dim"], "force_surface": "surface:tall"}
    for key, build in (("noanchor", _r10_locality), ("overlap", lambda: _r10_locality(anchor=True, overlap=True))):
        c = _r10_copy(key, build)
        out.append((c, "plan", sl.plan(c, dict(req, audience=aud), record=False)))
    c = _r10_copy("ambiguous", _r10_ambiguous)
    out.append((c, "plan", sl.plan(c, {"measures": ["zq_age_loc"], "dimensions": ["service_month"], "force_surface": "surface:tall",
                                       "audience": aud}, record=False)))
    c = _r10_copy("series", lambda: _r9_store())
    if not c.execute("SELECT 1 FROM store WHERE entity = 'kind:member' AND attr = ? AND value = 'zq_snt_attr'", (sl.P + "series_on",)).fetchone():
        sl.admit_rows(c, "r10-ser", [("kind:member", "series_on", "zq_snt_attr")], AT5(12))
    out.append((c, "plan", sl.plan(c, {"measures": ["member_months"], "dimensions": [], "force_surface": "surface:tall", "audience": aud},
                                   record=False)))
    _R10[("outs", aud)] = out
    return out


# the distinct string positions each function returned on the widened matrix (at every audience together), when round
# 10 made it: a matrix that shrinks back below these walks fewer paths than it did, and fails
R10_MIN_PATHS = {"document": 46, "export_model": 377, "field_page": 1, "key_filter": 21, "keyset": 16, "model_graph": 11, "network": 8,
                 "object_page": 1, "ossie_bridge.export": 162, "ossie_bridge.export_imported": 0, "plan": 131, "profile": 261,
                 "stitch": 75, "synthetic_preview": 5, "trace": 24, "type3_keys": 0, "wiki_pages": 132}


def t88_nb63r10_output_shape_covers_the_widened_matrix():
    """NB63 round 10 (property; Antigravity R9-B5): the round-9 coverage test walked what its matrix returned, and its
    matrix never reached plan's graph, offset parts, prior_period, a nested receipt, a pairing's refusal_reason, a key
    set's valid_on or a stitch's refused part. The matrix now asks those questions too (_r10_outputs). Every returned
    string's position is declared; each function returns at least the distinct positions it did when round 10 made it
    (R10_MIN_PATHS); and no sentinel reaches a lower audience, except as the caller's own words."""
    bad, paths, leaks = [], {}, []
    for aud in ("public", "internal", "restricted"):
        outs = _r10_outputs(aud)
        bad += [b for b in _r9_undeclared([(fn, res) for _c, fn, res in outs]) if b not in bad]
        for _c, fn, res in outs:
            paths.setdefault(fn, set()).update(_r9_path(st) for st, _v in _r9_leaves(res))
            if aud != "restricted":
                text, echo = _r9_text(res), _r9_text(list(_r9_echo(res, fn)))
                leaks += ["%s %s: %s" % (aud, fn, x) for x in R10_SENTINELS if x in text and x not in echo]
    for b in bad[:60]:
        print("  undeclared:", b)
    check("NB63r10: every position the widened matrix returns is declared (%d undeclared)" % len(bad), not bad)
    for fn, n in sorted(R10_MIN_PATHS.items()):
        check("NB63r10: ... %s returns at least %d distinct positions (%d)" % (fn, n, len(paths.get(fn, ()))), len(paths.get(fn, ())) >= n)
    print("  distinct positions:", {fn: len(v) for fn, v in sorted(paths.items())})
    check("NB63r10: ... every function has a floor", set(paths) <= set(R10_MIN_PATHS))
    for x in sorted(set(leaks))[:20]:
        print("  sentinel:", x)
    check("NB63r10: ... and no sentinel reaches a lower audience (%d found)" % len(set(leaks)), not leaks)


_SQL_LIKE = __import__("re").compile(r"^\s*(?:SELECT|WITH)\b", __import__("re").I)


def t88_nb63r10_generated_sql_names_only_listable_entities():
    """NB63 round 10 (property; Antigravity R9-B2): generated SQL is an output. Every SQL string any audience function
    returns to an audience below the widest, on the widened matrix, names no attribute, field or surface that audience
    may not list (no sentinel in it, and none of the references its builder recorded is closed: _sql_closed), and sits at a position
    the shape declares as `sql`, which the output pass judges whole: shown, or 'SQL not shown', never half-redacted."""
    bad, undeclared = [], set()
    sql_shape = {f: [r for r in rows if r["as"] in ("sql", "file") or r["as"].startswith("@")] for f, rows in sl.OUTPUT_SHAPE.items()}
    for aud in ("public", "internal"):
        for conn, fn, res in _r10_outputs(aud):
            for steps, v in _r9_leaves(res):
                if not _SQL_LIKE.match(v):
                    continue
                names = [x for x in R10_SENTINELS if x in v] + _r10_unlistable(conn, v, aud)
                if names:
                    bad.append("%s %s %s: %s" % (aud, fn, _r9_path(steps), sorted(set(names))))
                if not _r9_shape_covers(fn, steps, sql_shape):
                    undeclared.add("%s: %s" % (fn, _r9_path(steps)))
    for b in bad[:20]:
        print("  sql:", b)
    check("NB63r10: no SQL returned below the widest audience names what it can't list (%d)" % len(bad), not bad)
    for u in sorted(undeclared):
        print("  sql position:", u)
    check("NB63r10: ... every SQL position is declared as sql (%d not)" % len(undeclared), not undeclared)
    # round 11 (R10-B1): the check reads the references the builder recorded, never the text
    conn = _r10_copy("main", lambda: None)
    text = "SELECT x.value FROM t x WHERE x.attr = 'zq_snt_attr'"
    check("NB63r10: ... the check reads recorded references: one the audience can't list closes the SQL, the same text with none doesn't",
          sl._sql_closed(conn, sl._SQL(text, ["term:zq_snt_attr"]), "internal") == ["term:zq_snt_attr"]
          and sl._sql_closed(conn, sl._SQL(text, []), "internal") == []
          and sl._sql_closed(conn, sl._SQL(text, ["term:zq_snt_attr"]), "restricted") == []
          and sl._sql_closed(conn, sl._SQL(text, ["term:plan_code", "field:plan_code"]), "internal") == []
          and sl._sql_closed(conn, text, "internal") and sl._sql_closed(conn, text, "restricted") == [])



_R10_RESOLVERS = {"_named": 1, "_listable": 1, "_readable_field": 1, "_readable": 1, "_ref_one": 2, "_flag_readable": 1, "field": 1,
                  "key_flag": 1, "mart": 1, "keyset": 1, "_kind_readable": 1, "_placeholder": 0, "_surface_listable": 1,
                  "_entity_readable": 1, "_names": 2, "_attr_readable": 2, "_attr_sensitivity": 1, "_field_sensitivity": 1}
_R10_PREFIXES = ("field:", "term:", "flag:", "mart:", "surface:", "edge:", "kind:", "note:", "proposal:", "dimval:")


def _r10_resolved_attrs(src, vocab):
    """NB63 round 10, code side of the refs completeness test: every attribute in `vocab` whose stored value the code
    resolves to an entity: carried (read by a subscript or .get(), with or without the local.sem. prefix, then through
    locals and transparent operations: a slice, a split, a join, a sort, a concatenation, a format) into an
    entity-resolving call (_named, _listable, field, keyset, ...) or after an entity prefix ('field:' + ...). A value used
    only to decide (a comparison, another call's argument) isn't carried. Returns {attr: first 'function (line)'}."""
    import ast
    tree = ast.parse(src)
    found = {}
    transparent = {"sorted", "set", "list", "tuple", "str", "frozenset", "reversed", "split", "strip", "rstrip", "lstrip", "join",
                   "replace", "lower", "upper", "keys", "values", "items", "union", "difference", "intersection", "copy", "get"}

    def key_of(n):   # the attribute a subscript or .get() reads, or None
        k_ = None
        if isinstance(n, ast.Subscript):
            k_ = n.slice
        elif isinstance(n, ast.Call) and getattr(n.func, "attr", None) == "get" and n.args:
            k_ = n.args[0]
        if isinstance(k_, ast.BinOp) and isinstance(k_.op, ast.Add):
            k_ = k_.right
        if isinstance(k_, ast.Constant) and isinstance(k_.value, str):
            a = k_.value[len(sl.P):] if k_.value.startswith(sl.P) else k_.value
            return a if a in vocab else None
        return None

    def carried(e, taint):
        if e is None:
            return set()
        a = key_of(e)
        if a:
            return {a}
        if isinstance(e, ast.Name):
            return set(taint.get(e.id, ()))
        if isinstance(e, ast.Subscript):   # a slice or an item of a carried value
            return carried(e.value, taint)
        if isinstance(e, ast.Call):
            name = getattr(e.func, "id", None) or getattr(e.func, "attr", None)
            if name in transparent:
                base = getattr(e.func, "value", None)
                return set().union(carried(base, taint), *(carried(x, taint) for x in e.args))
            return set()
        if isinstance(e, ast.BinOp):
            return carried(e.left, taint) | carried(e.right, taint)
        if isinstance(e, ast.IfExp):
            return carried(e.body, taint) | carried(e.orelse, taint)
        if isinstance(e, ast.BoolOp):
            return set().union(*(carried(x, taint) for x in e.values))
        if isinstance(e, (ast.Tuple, ast.List, ast.Set)):
            return set().union(*(carried(x, taint) for x in e.elts))
        if isinstance(e, ast.JoinedStr):
            return set().union(*(carried(getattr(x, "value", None), taint) for x in e.values if isinstance(x, ast.FormattedValue)))
        if isinstance(e, (ast.ListComp, ast.SetComp, ast.GeneratorExp)):
            return carried(e.elt, taint)
        return set()

    for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.Lambda))]:
        taint = {}
        changed = True
        while changed:
            changed = False
            for n in ast.walk(fn):
                if isinstance(n, ast.Assign):
                    pairs = [(t, n.value) for t in n.targets]
                elif isinstance(n, (ast.For, ast.comprehension)):
                    pairs = [(n.target, n.iter)]
                else:
                    continue
                for t, value in pairs:
                    attrs = carried(value, taint)
                    for nm in [x.id for x in ast.walk(t) if isinstance(x, ast.Name)] if not isinstance(t, ast.Subscript) else []:
                        if attrs - taint.get(nm, set()):
                            taint[nm] = taint.get(nm, set()) | attrs
                            changed = True
        where = "%s (line %d)" % (getattr(fn, "name", "lambda"), fn.lineno)
        for n in ast.walk(fn):
            hits = set()
            if isinstance(n, ast.Call):
                name = getattr(n.func, "id", None) or getattr(n.func, "attr", None)
                at = _R10_RESOLVERS.get(name)
                if at is not None and len(n.args) > at:
                    hits = carried(n.args[at], taint)
            elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) and isinstance(n.left, ast.Constant) \
                    and isinstance(n.left.value, str) and n.left.value in _R10_PREFIXES:
                hits = carried(n.right, taint)
            for a in hits:
                found.setdefault(a, where)
    return found


def _r10_named_values(conn):
    """NB63 round 10, data side of the refs completeness test: every (kind, attribute) of a model row whose stored value
    names a recorded entity in every one of its '|' parts (itself, or with an entity prefix; a key-set expression's
    flag(...) and attribute operands). {(kind, attr): a value}."""
    import re
    ents = {e for (e,) in conn.execute("SELECT DISTINCT entity FROM store")}
    attrs = {v for (v,) in conn.execute("SELECT DISTINCT value FROM store WHERE attr = ?", (sl.P + "source_attr",))}
    model = ("field", "term", "edge", "kind", "flag", "mart", "note", "proposal", "dimval", "surface", "folder")

    def names(x):
        x = x.strip()
        m = re.fullmatch(r"(\w+)\(([^()]*)\)", x)
        if m:
            x = ("flag:" if m.group(1) == "flag" else "term:") + m.group(2).split("/")[0]
        m = re.fullmatch(r"([A-Za-z_]\w*)\s*(=|!=|<|>|<=|>=| in )\s*.*", x)
        if m and not x.startswith(_R10_PREFIXES):
            x = m.group(1)
        return x in ents or x in attrs or any(p + x in ents for p in _R10_PREFIXES)
    out = {}
    for e, a, v in conn.execute("SELECT entity, attr, value FROM store WHERE entity GLOB '*:*'"):
        kind = e.split(":", 1)[0]
        if kind not in model or not isinstance(v, str) or not v.strip() or v.strip() in ("*",):
            continue
        a = a[len(sl.P):] if a.startswith(sl.P) else a
        parts = [p for p in re.split(r"\||\band\b|\bor\b", v) if p.strip()]
        if parts and all(names(p) for p in parts):
            out.setdefault((kind, a), v)
    return out


def t88_nb63r10_reference_attributes_complete_by_construction():
    """NB63 round 10 (structural; Antigravity R9-B3): audience-refs.csv was written by hand, so a field's deprecated_by, a
    flag's flag_fields and flag_from_view, an edge's rel_keys and a mart's mart_scope were missing and their values came
    back raw. Two readers now say which attributes name entities, and every one must have a row: the code (every
    attribute whose stored value is read into an entity-resolving call or after an entity prefix, through locals) and
    the data (every model attribute whose stored value, on a store holding every reference attribute, names a recorded
    entity in each of its parts). Every SEM_TERMS attribute that the dictionary types as a name is a row too."""
    import csv
    import os
    here = os.path.dirname(os.path.abspath(sl.__file__))
    with open(os.path.join(here, "rows", "audience-refs.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    refs = {(r["kind"], r["attr"]) for r in rows}
    ref_attrs = {a for _k, a in refs}
    vocab = set(sl.SEM_TERMS) | {"period_anchor", "from", "to", "subject"}
    bad = []
    for path in (sl.__file__, os.path.join(here, "..", "modules", "ossie", "ossie_bridge.py")):
        for a, where in sorted(_r10_resolved_attrs(open(path, encoding="utf-8").read(), vocab).items()):
            if a not in ref_attrs:
                bad.append("code: %s is resolved to an entity in %s:%s but has no row" % (a, os.path.basename(path), where))
    conn = _r9_store()
    O, M = "flag:zq_open_flag", "mart:zq_open_mart"
    _r7_mart(conn, M, "plan_code = HMO-ADV", AT5(10), fields="paid_amount|plan_code", subject="open")
    sl.admit_rows(conn, "r10-c", [("field:paid_amount", "deprecated_by", "zq_snt_fld"), (O, "flag_label", "L"), (O, "flag_kind", "member"),
                                  (O, "flag_fields", "plan_code"), (O, "flag_keys", "member:P001"), (O, "flag_sensitivity", "internal"),
                                  (O, "flag_from_view", "surface:zq_snt_star_only"), ("edge:join-hwclm-member", "rel_keys", "member_key|zq_snt_attr")], AT5(11))
    for (kind, a), v in sorted(_r10_named_values(conn).items()):
        if (kind, a) not in refs:
            bad.append("data: %s.%s holds %r, which names an entity, but has no row" % (kind, a, v))
    for a, (meaning, typ, _allowed) in sorted(sl.SEM_TERMS.items()):
        if typ == "name" and a not in ref_attrs:
            bad.append("dictionary: %s is typed as a name (%s) but has no row" % (a, meaning))
    for b in bad:
        print("  refs:", b)
    check("NB63r10: every attribute that names an entity has a row in audience-refs.csv (%d missing)" % len(bad), not bad)
    known = getattr(sl, "REF_KINDS", set(sl.REF_PREFIX) | {"proposed", "doc_spec"})
    check("NB63r10: ... every row's refers_to is one the gate knows", all(r["refers_to"] in known and r["why"] for r in rows))
    found = _r10_resolved_attrs("def f(conn, s, audience):\n    anchor = s.get('star_anchor')\n    return _named(conn, 'term:' + anchor, audience)\n", {"star_anchor"})
    check("NB63r10: ... the code reader follows a name through a local (%s)" % found, "star_anchor" in found)



# ---------------------------------------------------------------- NB63 round 11: what the code knows, never a name read from text
# Rounds 7 and 10 inferred names from strings (round 7 matched output strings, round 10 scraped generated SQL and scanned
# key-set expressions with its own regexes), and each inference was the regression the next review found: a restricted
# field named like a store column (entity, approved, dim_sk, month) bricked unrelated reports, a field's alias read as
# another field's attribute, and seven valid key-set forms went unread (Antigravity R10-B1..B2, Codex). Round 11
# reads what the code already knows: the attributes the SQL compiler spliced, the names the key-set parser read.
_R11 = {}
R11_SCHEMA_NAMES = ("entity", "attr", "valid_from", "valid_to", "held_at", "closed_at", "dim_sk", "month", "approved", "value",
                    "kind", "id")
R11_B2_SENTINELS = ("zq_snt_attr", "zq_snt_flag", "zq_snt_date2", "zq_clm_snt", "zq_snt_fk2", "zq_secret_vault2")
R11_B2_FORMS = ("(zq_snt_attr = 'x')", "not (zq_snt_attr = 'x')", "flag:zq_snt_flag", "plan_code = HMO-ADV AND zq_snt_attr = 'x'",
                "zq_snt_date2 within 30 days", "via(~member_key{zq_clm_snt = x})", "via(~zq_snt_fk2{flag(zq_open_clm_flag)})")


def _r11_demo():
    """A copy of the demo store, built once per run."""
    if "demo" not in _R11:
        _R11["demo"] = fresh()[0]
    c = k.connect(real_clock=False)
    _R11["demo"].backup(c)
    return c


def _r11_field(conn, name, src="birth_year", kind="member", sens="restricted", at=None):
    F = "field:" + name
    sl.admit_rows(conn, "r11-" + name, [(F, "label", "L"), (F, "role", "dimension"), (F, "entity_kind", kind), (F, "source_attr", src),
                                        (F, "transform", "none"), (F, "sensitivity", sens)], at or AT5(2))
    return conn


def _r11_surfaces(conn):
    """`conn` with the demo's star and member time series rebuilt at its revision and witnessed, as the demo built them."""
    sl.build_star(conn, "hwclm", "member", "service_from", "member_key", AT5(12))
    sl.build_timeseries(conn, "member", AT5(12))
    for s in ("surface:star", "surface:timeseries_member"):
        sl.witness(conn, s, demo.WITNESS_REQUESTS, AT5(12))
    return conn


def _r11_build():
    """The round-9 store plus the fixtures of Antigravity's round-10 repros: a restricted date on member (zq_snt_date2), a
    restricted claim attribute (zq_clm_snt), a restricted join key from hwclm to member (zq_snt_fk2), an open claim flag,
    an open mart, a kind only the restricted audience reads (zq_secret_vault2), and two open member flags (one with a
    JSON-array key list naming a zq_secret_vault2 key)."""
    conn = _r9_store()
    rows = _r10_term("zq_snt_date2", type="date") + _r10_fld("zq_snt_date2", "member", "zq_snt_date2", "restricted")
    rows += _r10_term("zq_clm_snt") + _r10_fld("zq_clm_snt", "hwclm", "zq_clm_snt", "restricted")
    rows += _r10_term("zq_snt_fk2") + _r10_fld("zq_snt_fk2", "hwclm", "zq_snt_fk2", "restricted")
    rows += _r10_term("zq_v2_attr") + _r10_fld("zq_v2_attr", "zq_secret_vault2", "zq_v2_attr", "restricted")
    E, C, J, O = "edge:zq_snt_edge2", "flag:zq_open_clm_flag", "flag:zq_open_f4_json", "flag:zq_open_f4"
    rows += [("member:P001", "zq_snt_date2", "2024-12-20"), ("hwclm:HW-0502323#1", "zq_clm_snt", "x"),
             ("hwclm:HW-0502323#1", "zq_snt_fk2", "member:P001"), ("zq_secret_vault2:V2", "zq_v2_attr", "y"),
             (E, "from", "kind:hwclm"), (E, "kind", sl.P + "joins"), (E, "to", "kind:member"), (E, "join_from", "zq_snt_fk2"),
             (E, "cardinality", "many_to_one"),
             (C, "flag_label", "L"), (C, "flag_kind", "hwclm"), (C, "flag_fields", "claim_form"), (C, "flag_keys", "hwclm:HW-0502323#1"),
             (C, "flag_sensitivity", "internal"),
             (J, "flag_label", "L"), (J, "flag_kind", "member"), (J, "flag_fields", "plan_code"),
             (J, "flag_keys", '["member:P001", "zq_secret_vault2:V2"]'), (J, "flag_sensitivity", "internal"),
             (O, "flag_label", "L"), (O, "flag_kind", "member"), (O, "flag_fields", "plan_code"), (O, "flag_keys", "member:P001"),
             (O, "flag_sensitivity", "internal")]
    sl.admit_rows(conn, "r11", rows, AT5(12))
    _r7_mart(conn, "mart:zq_open_mart", "plan_code = HMO-ADV", AT5(12), fields="paid_amount|plan_code", subject="open")
    return conn


def _r11_store():
    return _r10_copy("r11", _r11_build)


def _r11_norm(x):
    """_r8_norm, and every temp table a key set makes numbered alike."""
    import re
    return re.sub(r"\b(kf|agg|tree)_\d+", r"\1_N", _r8_norm(x))


def _r11_sql_shown(res):
    """Every `sql` value in a result, by path: the SQL text, or that it was not shown."""
    return {p: v for p, v in _r9_leaves(res) if p and p[-1] == "sql"}


def t89_nb63r11_b1_sql_visibility_reads_the_compilers_references():
    """NB63 round 11, Antigravity R10-B1 (confirmed by Codex): round 10 read what generated SQL names from the SQL
    text, so the store's own columns (entity, attr, valid_from, valid_to, held_at, closed_at), a star's dim_sk, a time
    series' month, the literal 'approved' and every output alias were looked up as attributes and fields. One unrelated
    restricted field with such a name refused every lower-audience report and hid keyset.sql; a restricted field reading
    the attribute paid_amount refused the open field paid_amount (its alias). The SQL's names are the references the
    compiler recorded as it built it; the text is never read."""
    req = {"measures": ["paid_amount"], "dimensions": ["claim_form"], "force_surface": "surface:tall"}
    star = {"measures": ["paid_amount"], "dimensions": ["plan_code"], "force_surface": "surface:star"}
    ts = {"measures": ["member_months"], "dimensions": ["coverage_month"], "force_surface": "surface:timeseries_member"}
    base = _r11_surfaces(_r11_field(_r11_demo(), "zz_n_neutral"))   # the same rows under a name that collides with nothing
    want = {(n, a): sl.plan(base, dict(r, audience=a), record=False) for n, r in (("tall", req), ("star", star), ("ts", ts))
            for a in ("public", "internal")}
    want_ks = sl.keyset(base, "plan_code = HMO-ADV", "member", audience="internal")
    check("NB63r11 B1: setup: the neutral store answers internal on tall, star and the time series (%s)" % [
          want[(n, "internal")]["status"] for n in ("tall", "star", "ts")],
          all(want[(n, "internal")]["status"] == "answered" for n in ("tall", "star", "ts")))
    for name in R11_SCHEMA_NAMES:
        conn = _r11_surfaces(_r11_field(_r11_demo(), name))
        bad = []
        for (n, a), w in want.items():
            r = sl.plan(conn, dict({"tall": req, "star": star, "ts": ts}[n], audience=a), record=False)
            if (r["status"], json.dumps(r.get("rows"), default=str), _r11_sql_shown(r)) != (w["status"], json.dumps(w.get("rows"), default=str), _r11_sql_shown(w)):
                bad.append("%s %s: %s" % (n, a, r["status"]))
        ks = sl.keyset(conn, "plan_code = HMO-ADV", "member", audience="internal")
        if _r11_norm(ks.get("sql")) != _r11_norm(want_ks.get("sql")):
            bad.append("keyset.sql: %s" % str(ks.get("sql"))[:40])
        sl._drop_keyset(conn, ks)
        check("NB63r11 B1: a restricted field named %r changes no lower-audience answer or SQL (%s)" % (name, bad), not bad)
    conn = _r11_field(_r11_demo(), "zq_secret_pa", src="paid_amount", kind="hwclm")
    base = _r11_field(_r11_demo(), "zz_n_neutral", src="zz_n_attr", kind="hwclm")
    want[("tall", "internal")] = sl.plan(base, dict(req, audience="internal"), record=False)
    r = sl.plan(conn, dict(req, audience="internal"), record=False)
    check("NB63r11 B1: a restricted field reading the attribute paid_amount leaves the open field paid_amount answered (%s)" % r["status"],
          r["status"] == "answered" and r["rows"] == want[("tall", "internal")]["rows"] and _r11_sql_shown(r) == _r11_sql_shown(want[("tall", "internal")]))
    check("NB63r11 B1: no reader of SQL text is left in the kernel",
          not any(hasattr(sl, f) for f in ("_sql_names", "_sql_unlistable", "_SQL_LIT", "_SQL_QUAL")))
    sql = want[("tall", "internal")]["sql"]
    check("NB63r11 B1: ... a plan's SQL carries the references its compiler recorded (%s)" % sorted(getattr(sql, "refs", ()) or ())[:6],
          {"field:paid_amount", "field:claim_form", "term:paid_delta"} <= set(getattr(sql, "refs", ()) or ()))


def t89_nb63r11_b2_mart_scope_names_come_from_the_keyset_parser():
    """NB63 round 11, Antigravity R10-B2: _expr_entities was its own pair of regexes, and seven valid key-set forms went
    unread (a parenthesized comparison, not (...), flag:name, uppercase AND, within, a hop filter's comparison, a via step
    outside a nested flag), so a mart scope proposal naming a restricted attribute, flag or join key came back verbatim
    in trace, object_page and export_model's proposals. The names come from the key-set parser itself."""
    conn = _r11_store()
    for e in R11_B2_FORMS:
        r = sl.keyset(conn, e, "member", known_at=K10, valid_on="2025-01-01", audience="restricted")
        check("NB63r11 B2: setup: %r is a valid key set (%s)" % (e, r["status"]), r["status"] == "ok")
        sl._drop_keyset(conn, r)
    M = "mart:zq_open_mart"
    pids = {e: sl.propose(conn, M, sl.P + "mart_scope", e, "steward", AT5(13)) for e in R11_B2_FORMS + ("(plan_code = HMO-ADV)",)}
    for aud in ("internal", "restricted"):
        calls = [("trace %r" % e, lambda e=e: sl.trace(conn, pids[e], sl.P + "proposed_value", audience=aud)) for e in R11_B2_FORMS]
        calls += [("object_page %r" % e, lambda e=e: sl.object_page(conn, pids[e], aud)) for e in R11_B2_FORMS]
        calls += [("object_page mart", lambda: sl.object_page(conn, M, aud)),
                  ("export_model proposals", lambda: sl.export_model(conn, K10, audience=aud)["proposals"])]
        for what, call in calls:
            text = _r9_text(call())
            leaked = [x for x in R11_B2_SENTINELS if x in text]
            if aud == "internal":
                check("NB63r11 B2: %s at internal names no restricted entity (%s)" % (what, leaked), not leaked)
        if aud == "restricted":
            check("NB63r11 B2: ... the restricted audience reads every form", all(e in text for e in R11_B2_FORMS))
    text = _r9_text(sl.trace(conn, pids["(plan_code = HMO-ADV)"], sl.P + "proposed_value", audience="internal"))
    check("NB63r11 B2: an open scope is shown whole at internal", "(plan_code = HMO-ADV)" in text)


def t89_nb63r11_b3_flag_keys_read_as_stored_and_proposals_never_loop():
    """NB63 round 11, Antigravity R10-B3: _ref_shown split flag_keys on '|', so a JSON-array key list (a form the evaluator
    reads) was one unknown name that _listable passed: an open flag whose keys named a key of a kind only the restricted
    audience reads showed it in object_page and trace, and so did a pending proposal of such a list. And a proposal whose
    subject was itself, proposing on its own proposed_value, recursed until RecursionError. flag_keys is read by the one
    helper the evaluator uses, in _flag_readable and _ref_shown alike; a proposal cycle fails closed."""
    conn = _r11_store()
    J, O = "flag:zq_open_f4_json", "flag:zq_open_f4"
    check("NB63r11 B3: setup: the plain open flag is listable to internal", sl._listable(conn, O, "internal"))
    pid = sl.propose(conn, O, sl.P + "flag_keys", '["zq_secret_vault2:V2"]', "steward", AT5(13))
    calls = [("object_page json flag", lambda a: sl.object_page(conn, J, a)),
             ("trace json flag_keys", lambda a: sl.trace(conn, J, sl.P + "flag_keys", audience=a)),
             ("object_page open flag", lambda a: sl.object_page(conn, O, a)),
             ("object_page proposal", lambda a: sl.object_page(conn, pid, a)),
             ("trace proposal", lambda a: sl.trace(conn, pid, sl.P + "proposed_value", audience=a)),
             ("export_model proposals", lambda a: sl.export_model(conn, K10, audience=a)["proposals"])]
    for what, call in calls:
        check("NB63r11 B3: %s at internal names no key of a kind internal can't read" % what, "zq_secret_vault2" not in _r9_text(call("internal")))
    check("NB63r11 B3: ... the restricted audience reads them", "zq_secret_vault2" in _r9_text([c("restricted") for _w, c in calls]))
    check("NB63r11 B3: the evaluator's reader and the gate's are one helper",
          sl._flag_key_items('["member:P001", "member:P002"]') == ["member:P001", "member:P002"]
          and sl._flag_key_items("member:P001|member:P002") == ["member:P001", "member:P002"] and sl._flag_key_items("[1, 2") is None)
    conn = _r11_store()
    pid = sl.propose(conn, "field:paid_amount", sl.P + "hierarchy_parent", "zq_snt_fld", "steward", AT5(13))
    sl.admit_rows(conn, "r11-cyc", [(pid, "subject", pid), (pid, "proposed_attr", sl.P + "proposed_value")], AT5(14),
                  policy={"name": "proposals-v1", "auto_approve": ()})
    for what, call in (("_ref_shown", lambda a: sl._ref_shown(conn, pid, sl.P + "proposed_value", "zq_snt_fld", a)),
                       ("trace", lambda a: sl.trace(conn, pid, sl.P + "proposed_value", audience=a)),
                       ("object_page", lambda a: sl.object_page(conn, pid, a)),
                       ("export_model", lambda a: sl.export_model(conn, K10, audience=a)["proposals"])):
        for a in ("internal", "restricted"):
            try:
                res, err = call(a), None
            except RecursionError as e:
                res, err = None, e
            check("NB63r11 B3: a self-referential proposal doesn't loop in %s at %s (%s)" % (what, a, type(err).__name__ if err else "ok"),
                  err is None and (a == "restricted" or "zq_snt_fld" not in _r9_text(res)))
    check("NB63r11 B3: ... and a cycle fails closed at every audience (%s)" % sl._ref_shown(conn, pid, sl.P + "proposed_value", "zq_snt_fld", "restricted"),
          sl._PLACEHOLDER.fullmatch(sl._ref_shown(conn, pid, sl.P + "proposed_value", "zq_snt_fld", "restricted") or ""))


def t89_nb63r11_b4_a_missing_and_an_unlistable_anchor_read_the_same():
    """NB63 round 11, Antigravity R10-B4: an anchor named in the request was used when it existed, so below the widest
    audience a restricted anchor was refused for the audience while a missing one read 'ambiguous date anchor': an
    existence oracle. Below the widest audience an anchor the audience can't list, missing or restricted, is one refusal."""
    conn = _r10_copy("amb", _r10_ambiguous)
    req = {"measures": ["zq_age_loc"], "dimensions": ["service_month"], "force_surface": "surface:tall"}
    seen = {}
    for anc in ("zq_rdate", "zq_snt_date", "zq_no_such_date"):
        r = sl.plan(conn, dict(req, anchor=anc, audience="internal"), record=False)
        seen[anc] = (r["status"], _r9_text(r.get("steps")))
        told = {kk: v for kk, v in r.items() if kk != "request"}   # the request is the caller's own words, echoed (t86_nb63r8_b1)
        check("NB63r11 B4: anchor %s at internal names no restricted anchor" % anc, not any(x in _r9_text(told) for x in ("zq_rdate", "zq_snt_date")))
    check("NB63r11 B4: a missing and a restricted anchor read the same at internal (%s)" % sorted({s for s, _ in seen.values()}),
          len(set(seen.values())) == 1)
    r = sl.plan(conn, dict(req, anchor="service_from", audience="internal"), record=False)
    check("NB63r11 B4: a listable anchor still answers (%s)" % r["status"], r["status"] == "answered")
    r = sl.plan(conn, dict(req, anchor="zq_rdate", audience="restricted"), record=False)
    check("NB63r11 B4: the restricted audience may name its anchor (%s)" % r["status"], r["status"] == "answered")


def _r11_corpus():
    """Every key-set expression this file writes: a string given to keyset, key_filter or network as the expression, a
    request's keyset expr, and a mart_scope row's value."""
    import ast
    import os
    tree = ast.parse(open(os.path.abspath(__file__), encoding="utf-8").read())
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            pos = {"keyset": 1, "network": 1, "key_filter": 2}.get(node.func.attr)
            if pos is not None and len(node.args) > pos and isinstance(node.args[pos], ast.Constant) and isinstance(node.args[pos].value, str):
                out.add(node.args[pos].value)
        if isinstance(node, ast.Dict):
            for kk, v in zip(node.keys, node.values):
                if isinstance(kk, ast.Constant) and kk.value == "expr" and isinstance(v, ast.Constant) and isinstance(v.value, str):
                    out.add(v.value)
        if isinstance(node, ast.Tuple) and len(node.elts) >= 3 and all(isinstance(x, ast.Constant) for x in node.elts[1:3]) \
                and node.elts[1].value == "mart_scope" and isinstance(node.elts[2].value, str):
            out.add(node.elts[2].value)
    return sorted(x for x in out if x)


R11_GRAMMAR = ("has(plan_code)", "lacks(plan_code)", "held(plan_code)", "origin(plan_code) = supplied", "approval(plan_code) = approved",
               "anyattr(unit=USD)", "flag(zq_open_f4)", "flag:zq_open_f4", "flag(flag:zq_open_f4)", "plan_code = HMO-ADV", "plan_code != HMO-ADV",
               "birth_year < 1990", "birth_year >= 1950", "plan_code in (HMO-ADV|PPO)", 'plan_code in ("HMO-ADV")',
               "zq_snt_date2 within 30 days", "plan_code in valueset(zq_vs)", "plan_code in valueset(zq_vs, zq_snt_date2)",
               "under(plan_code, zqtree:root)", "via(~member_key)", "via(~member_key/claim_form) = PROF",
               "via(~member_key{claim_form = PROF})", "via(~member_key{zq_clm_snt = x})", "via(~zq_snt_fk2{flag(zq_open_clm_flag)})",
               "via(~member_key{via(member_key{plan_code = HMO-ADV})})", "count_via(~member_key) >= 1", "sum_via(~member_key/paid_delta) > 1",
               "(zq_snt_attr = 'x')", "not (zq_snt_attr = 'x')", "plan_code = HMO-ADV AND zq_snt_attr = 'x'",
               "NOT plan_code = PPO OR has(zq_snt_attr)", "(plan_code = HMO-ADV or (sex = F and not lacks(birth_year)))",
               "first_seen(plan_code, new)")


def t89_nb63r11_expr_entities_are_the_keyset_parsers_reads():
    """NB63 round 11 (property): the names the gate reads in a key-set expression (_expr_entities, every mart scope and
    proposal) are the names the key-set evaluator reads when it runs the same text, for every form in its grammar and
    every expression this file writes. The evaluator's reads are its answer's attrs and flags; a flag's fields and an
    anyattr's dictionary match are read by the evaluator without being named, so they may be missing from the names,
    and nothing else may differ."""
    conn = _r11_store()
    bad, ran = [], 0
    for e in R11_GRAMMAR + tuple(_r11_corpus()):
        try:
            got = sl._expr_entities(conn, e)
        except Exception as x:   # the gate must read every expression the evaluator reads
            got = "raised %s" % type(x).__name__
        for kind in ("member", "hwclm"):
            r = sl.keyset(conn, e, kind, known_at=K10, valid_on="2025-01-01", audience="restricted")
            sl._drop_keyset(conn, r)
            if r["status"] != "ok":
                continue
            ran += 1
            reads = {"term:" + a for a in r["attrs"]} | {f if f.startswith("flag:") else "flag:" + f for f in r["flags"]}
            # NB63 round 12, R11-B1: the evaluator reads a tree's node and kind too; round 11 compared attributes and flags
            # only, so a node neither side named agreed
            reads |= {n for t in r.get("trees", []) for n in (t, "kind:" + t.split(":", 1)[0])}
            unnamed = set()
            for f in r["flags"]:
                for item in (sl._flag_store_rows(conn, f)[1].get(sl.P + "flag_fields") or "").split("|"):
                    fi = sl.field(conn, item)
                    unnamed.add("term:" + (fi["source_attr"] if fi else item))
            if e.startswith("anyattr") or " anyattr(" in e:
                unnamed |= reads
            names = set(got) if isinstance(got, list) else set()
            if not isinstance(got, list) or not names <= reads or (reads - names) - unnamed:
                bad.append("%r on %s: gate %s, evaluator %s" % (e, kind, sorted(names) if isinstance(got, list) else got, sorted(reads)))
            break
    for b in bad[:25]:
        print("  parser:", b)
    check("NB63r11: the gate's names equal the key-set evaluator's reads (%d of %d expressions differ)" % (len(bad), ran), not bad)
    check("NB63r11: ... over the grammar and the file's corpus (%d evaluated)" % ran, ran >= 60)
    check("NB63r11: ... an expression the parser can't read names nothing it can show", sl._expr_entities(conn, "(plan_code = HMO-ADV") is None)


def t89_nb63r11_codex_integrity_matrix_with_every_schema_name():
    """NB63 round 11, Codex's R10 recipe widened: a fresh store with one restricted field named like a response key
    (status, request), a status value (answered), a data value (PROF, INST) or a column or keyword the compiler emits
    (entity, attr, valid_from, valid_to, held_at, closed_at, dim_sk, month, approved, value, kind, id). Q, its claim_form
    filters, the internal pmpm stitch and the member key set at every audience are what they are on the store without it."""
    def reads(conn, a):
        r = sl.plan(conn, dict(Q, audience=a), record=False)
        out = {"status": r["status"], "keys": sorted(r), "rows": json.dumps(r.get("rows"), sort_keys=True, default=str),
               "request": json.dumps(r.get("request"), sort_keys=True, default=str), "sql": _r11_sql_shown(r)}
        for form in ("PROF", "INST"):
            f = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": [], "filters": {"claim_form": form}, "audience": a}, record=False)
            out[form] = (f["status"], json.dumps(f.get("rows"), sort_keys=True, default=str))
        s = sl.stitch(conn, {"measures": ["pmpm"], "dimensions": ["plan_code"], "audience": a}, record=False)
        out["pmpm"] = (s.get("status"), json.dumps(s.get("rows"), sort_keys=True, default=str))
        ks = sl.keyset(conn, "plan_code = HMO-ADV", "member", audience=a)
        out["keyset"] = (ks["status"], ks.get("count"), _r11_norm(ks.get("sql")))
        sl._drop_keyset(conn, ks)
        return out
    neutral = _r11_field(_r11_demo(), "zz_n_neutral")   # the same rows under a name that collides with nothing
    base = {a: reads(neutral, a) for a in ("public", "internal", "restricted")}
    cases = 0
    for name in ("status", "request", "answered", "PROF", "INST") + R11_SCHEMA_NAMES:
        conn = _r11_field(_r11_demo(), name)
        for a in ("public", "internal", "restricted"):
            got = reads(conn, a)
            diff = sorted(x for x in got if got[x] != base[a][x])
            cases += 1
            check("NB63r11 Codex: a restricted field named %r changes nothing %s reads (%s)" % (name, a, diff), not diff)
    check("NB63r11 Codex: ... %d cases" % cases, cases == 51)


# NB63 round 12 (Antigravity R11-B1, R11-B2 on 07b5b60): trees and the canonical entity reference.
R12_SENTINELS = ("zq_snt_fld", "zq_snt_flag", "zq_snt_mart", "zq_snt_attr", "zq_secret_vault2")
R12_UNDER = ("under(plan_code, zq_secret_vault2:V2)", "under(plan_code, field:zq_snt_fld)", "under(plan_code, flag:zq_snt_flag)",
             "under(plan_code, mart:zq_snt_mart)", "via(~member_key{under(claim_form, field:zq_snt_fld)})")


def _r12_trees():
    """The round-11 store with `parent` in the dictionary, so tree rows can be admitted."""
    conn = _r11_store()
    sl.admit_rows(conn, "r12-parent", _r10_term("parent", meaning="the node a tree node rolls up to"), AT5(12))
    return conn


def _r12_outputs(conn, ents, aud, attr=sl.P + "proposed_value", export=True):
    """trace, object_page and (unless export is False) export_model's proposals for each entity, at `aud`, as one text."""
    out = [sl.object_page(conn, e, aud) for e in ents] + [sl.trace(conn, e, attr, audience=aud) for e in ents]
    return _r9_text(out + ([sl.export_model(conn, K10, audience=aud)["proposals"]] if export else []))


def _r12_leaked(text):
    low = text.lower()
    return [x for x in R12_SENTINELS if x in low]


def t90_nb63r12_b1_under_names_its_tree_and_reads_it_through_the_gate():
    """NB63 round 12, Antigravity R11-B1: under(attr, tree:node) recorded only its attribute. The parser's names
    (_expr_entities) left the node out, so a mart scope proposal under a restricted kind's node, a field, a flag or a mart
    was shown verbatim at internal, also inside a hop filter and on an approved mart. And keyset() checked only the
    attribute: it walked the parent rows of a kind internal reads nothing of (ok, 51 keys), named that kind and a node in
    its cycle message, and walked an open kind's parent rows that only a restricted field reads. Under() now names the
    node and its tree, and keyset() applies the audience to the tree's kind, its parent attribute and the node before it
    reads a parent row; a restricted tree reads as a missing one."""
    conn = _r11_store()
    M = "mart:zq_open_mart"
    pids = [sl.propose(conn, M, sl.P + "mart_scope", e, "steward", AT5(13)) for e in R12_UNDER]
    for e in R12_UNDER:
        names = sl._expr_entities(conn, e)
        check("NB63r12 B1: the gate reads the tree node in %r (%s)" % (e, names),
              isinstance(names, list) and any(":" in x and not x.startswith(("term:", "kind:")) for x in names))
    leaked = _r12_leaked(_r12_outputs(conn, pids, "internal"))
    check("NB63r12 B1: under() scope proposals name no restricted entity at internal (%s)" % leaked, not leaked)
    check("NB63r12 B1: ... the restricted audience reads them whole",
          all(e in _r12_outputs(conn, pids, "restricted") for e in R12_UNDER))
    conn = _r11_store()
    _r7_mart(conn, "mart:zq_open_m2", "under(plan_code, zq_secret_vault2:V2)", AT5(13), fields="paid_amount|plan_code", subject="open")
    check("NB63r12 B1: an approved mart scoped under a restricted node is not listable to internal",
          not sl._listable(conn, "mart:zq_open_m2", "internal"))
    leaked = _r12_leaked(_r9_text(sl.object_page(conn, "mart:zq_open_m2", "internal")))
    check("NB63r12 B1: ... and its page names nothing restricted (%s)" % leaked, not leaked)
    # live keyset: a restricted kind's tree, a cycle in it, an open kind whose parent only a restricted field reads, a missing tree
    conn = _r12_trees()
    rows = [("zq_secret_vault2:HMO-ADV", "parent", "zq_secret_vault2:V2")]
    rows += _r10_term("ot_open") + _r10_fld("ot_open", "zq_open_tree", "ot_open", "internal")
    rows += _r10_fld("ot_parent_secret", "zq_open_tree", "parent", "restricted")
    rows += [("zq_open_tree:ROOT", "ot_open", "x"), ("zq_open_tree:HMO-ADV", "parent", "zq_open_tree:ROOT")]
    sl.admit_rows(conn, "r12-trees", rows, AT5(13))
    cyc = _r12_trees()
    sl.admit_rows(cyc, "r12-cyc", [("zq_secret_vault2:V2", "parent", "zq_secret_vault2:V3"), ("zq_secret_vault2:V3", "parent", "zq_secret_vault2:V2")], AT5(13))
    seen = {}
    for what, c, e in (("restricted kind", conn, "under(plan_code, zq_secret_vault2:V2)"),
                       ("restricted kind, cycle", cyc, "under(plan_code, zq_secret_vault2:V2)"),
                       ("open kind, restricted parent", conn, "under(plan_code, zq_open_tree:ROOT)"),
                       ("missing tree", conn, "under(plan_code, zq_no_such_tree:V2)"),
                       ("restricted kind in a hop", conn, "via(~member_key{under(claim_form, zq_secret_vault2:V2)})")):
        r = sl.keyset(c, e, "member", audience="internal")
        sl._drop_keyset(c, r)
        seen[what] = r["status"]
        check("NB63r12 B1: keyset %s at internal is refused before a parent row is read (%s, %s)" % (what, r["status"], r.get("count")),
              r["status"] != "ok" and "count" not in r and not _r12_leaked(r["status"]) and "zq_open_tree" not in r["status"]
              and "cycle" not in r["status"])
    check("NB63r12 B1: ... a restricted, a cyclic, an unreadable-parent and a missing tree read the same (%s)" % sorted(set(
          v for kk, v in seen.items() if "hop" not in kk)), len({v for kk, v in seen.items() if "hop" not in kk}) == 1)
    r = sl.keyset(conn, "under(plan_code, zq_open_tree:ROOT)", "member", audience="restricted")
    sl._drop_keyset(conn, r)
    check("NB63r12 B1: the restricted audience still walks the open kind's tree (%s)" % r["status"], r["status"] == "ok")
    r = sl.keyset(cyc, "under(plan_code, zq_secret_vault2:V2)", "member", audience="restricted")
    check("NB63r12 B1: ... and is told of a cycle (%s)" % r["status"], "cycle" in r["status"])


R12_B2_KEYS = (' ["member:P001", "zq_secret_vault2:V2"]', '\n["member:P001", "zq_secret_vault2:V2"]', "member:P001| zq_secret_vault2:V2",
               '["member:P001", " zq_secret_vault2:V2"]', "bogus:zq_secret_vault2:V2")


def t90_nb63r12_b2_padded_and_unknown_references_fail_closed():
    """NB63 round 12, Antigravity R11-B2: _flag_key_items read a JSON array only when the text began with '[', and
    _listable passed any name whose kind it didn't know (' field', 'bogus'), so a flag_keys value with a leading space
    or newline, a '| ' list, a JSON item with a space or an unknown prefix, and a note's subject or an edge's endpoint
    with a leading space, were shown verbatim at internal in trace, object_page and export_model; an approved flag
    holding such a list was listable. Every reader takes a stored or caller value to an entity through one helper,
    _ref, and a name it can't read is closed below the widest audience, as a missing one is."""
    conn = _r11_store()
    O = "flag:zq_open_f4"
    pids = [sl.propose(conn, O, sl.P + "flag_keys", v, "steward", AT5(13)) for v in R12_B2_KEYS]
    pids += [sl.propose(conn, "note:claim_count-4", "subject", " field:zq_snt_fld", "steward", AT5(13)),
             sl.propose(conn, "edge:folder-adj_type-0", "from", " field:zq_snt_fld", "steward", AT5(13))]
    for pid in pids:
        leaked = _r12_leaked(_r12_outputs(conn, [pid], "internal", export=False))
        check("NB63r12 B2: proposal %s names nothing restricted at internal (%s)" % (pid, leaked), not leaked)
    check("NB63r12 B2: ... nor does export_model's proposal list", not _r12_leaked(_r9_text(sl.export_model(conn, K10, audience="internal")["proposals"])))
    check("NB63r12 B2: ... the restricted audience reads the key lists", "zq_secret_vault2" in _r12_outputs(conn, pids[:1], "restricted"))
    conn = _r11_store()
    W = "flag:zq_open_ws_flag"
    sl.admit_rows(conn, "r12-ws", [(W, "flag_label", "L"), (W, "flag_kind", "member"), (W, "flag_fields", "plan_code"),
                                   (W, "flag_keys", R12_B2_KEYS[0]), (W, "flag_sensitivity", "internal")], AT5(13))
    check("NB63r12 B2: an approved flag whose padded key list names a restricted kind is not listable", not sl._listable(conn, W, "internal"))
    leaked = _r12_leaked(_r9_text([sl.object_page(conn, W, "internal"), sl.trace(conn, W, sl.P + "flag_keys", audience="internal")]))
    check("NB63r12 B2: ... and object_page and trace name nothing restricted (%s)" % leaked, not leaked)
    check("NB63r12 B2: the key list is read the one way, padding or not",
          sl._flag_key_items(R12_B2_KEYS[0]) == ["member:P001", "zq_secret_vault2:V2"])


def _r12_variants(ref):
    """The spellings of one reference a reader might be handed: padded, split by a newline or tab, its kind in another
    case, behind an unknown prefix."""
    kind, ident = ref.split(":", 1)
    return (" " + ref, ref + " ", "\n" + ref, ref + "\n", "\t" + ref, " %s \t" % ref, kind.upper() + ":" + ident,
            kind.title() + ":" + ident, "bogus:" + ref, "%s :%s" % (kind, ident))


def _r12_lists(ref):
    return ("member:P001| " + ref, "member:P001 |" + ref, '["member:P001", " %s"]' % ref, ' ["member:P001", "%s"]' % ref,
            '\n["%s"]' % ref, '[ "%s" ]' % ref.upper())


R12_REFS = ("field:zq_snt_fld", "flag:zq_snt_flag", "mart:zq_snt_mart", "term:zq_snt_attr", "zq_secret_vault2:V2")


def _r13_spell(ref):
    """One reference written every way a reader might be handed it: the whitespace set on either side, case on the kind,
    an unknown prefix, a space before the colon, an '@' before it or before its id."""
    kind, ident = ref.split(":", 1)
    return ([w + ref for w in R13_WS] + [ref + w for w in R13_WS] + [" %s \t" % ref, kind.upper() + ":" + ident, kind.title() + ":" + ident,
            "bogus:" + ref, "%s :%s" % (kind, ident), "@" + ref, "@" + ident])


def _r13_bare(name):
    """A bare name (an attribute-prefixed reference: a field's or an attribute's own name) written every way."""
    return [w + name for w in R13_WS] + [name + w for w in R13_WS] + ["@" + name, "@ " + name, name.upper()]


def _r13_items(name, first="plan_code"):
    """A restricted item inside an open list: padded by each whitespace, behind '@', and in JSON."""
    return (["%s|%s%s" % (first, w, name) for w in R13_WS] + ["%s|%s%s|%s" % (first, name, w, first) for w in (" ", "\\t", "\\xa0")]
            + ["%s|@%s" % (first, name), "@%s|%s" % (name, first), '["%s", " %s"]' % (first, name), '["@%s"]' % name, "%s||%s" % (first, name)])


def _r13_gen():
    """The spellings of a restricted reference in the form of each refers_to kind of audience-refs.csv."""
    at_refs = ["@" + r for r in R12_REFS] + ["@" + r.split(":", 1)[1] for r in R12_REFS]
    doc = []
    for a in ["zq_snt_attr", " zq_snt_attr", "\\x0bzq_snt_attr", "@zq_snt_attr", "ZQ_SNT_ATTR", "term:zq_snt_attr"]:
        doc += ["sd_hwclm|hwclm|%s|hw_claim_id|service_from" % a, "sd_hwclm|hwclm|hw_claim_id|%s|service_from" % a,
                "sd_hwclm|hwclm|hw_claim_id|prior_version|%s" % a]
    doc += ["sd_hwclm|zq_snt_attr", "sd_hwclm|hwclm|zq_snt_attr|hw_claim_id", "sd_hwclm|hwclm|zq_snt_attr|hw_claim_id|service_from|extra",
            "sd_hwclm|hwclm|hw_claim_id|service_from|zq_snt_attr|", " sd_hwclm|hwclm|zq_snt_attr|hw_claim_id|service_from",
            "zq_snt_attr:x", "zq_snt_attr=sd|x", "sd_hwclm|hwclm|hw_claim_id|prior_version|service_from|zq_snt_attr"]
    return {
        "field": _r13_spell("field:zq_snt_fld") + _r13_bare("zq_snt_fld"),
        "term": _r13_spell("term:zq_snt_attr") + _r13_bare("zq_snt_attr"),
        "entity": [v for r in R12_REFS for v in _r13_spell(r)],
        "kind": at_refs,
        "fields": _r13_items("zq_snt_fld"),
        "terms": _r13_items("zq_snt_attr"),
        "entities": _r13_items("field:zq_snt_fld", "surface:tall") + _r13_items("surface:zq_snt_surf", "surface:tall"),
        "kinds": _r13_items("@zq_secret_vault2:V2", "member") + _r13_items("field:zq_snt_fld", "member"),
        "names": _r13_items("zq_snt_fld") + _r13_items("zq_snt_attr"),
        "flag_keys": _r13_items("zq_secret_vault2:V2", "member:P001") + ['["member:P001", "@zq_secret_vault2:V2"]', "@zq_secret_vault2:V2"],
        "expr": ["zq_snt_attr = 'x'", " zq_snt_attr = 'x'", "\\tflag:zq_snt_flag", "FLAG:zq_snt_flag", "flag( zq_snt_flag )",
                 "@zq_snt_attr = x", "has(\\xa0zq_snt_attr)", "plan_code = HMO-ADV and\\x0bzq_snt_attr = x"] + list(R12_UNDER),
        "doc_spec": doc,
        "proposed": [v for _s, _a, v in R13_B1_SUBJECTS + R13_B1_ATTRS],   # read under every subject and attribute: _r13_proposed_spellings
        # NB63 round 14, R13-F2: a view position reads a value with a colon as the entity it names, every spelling of it; a
        # plain view name stays by its row (audience-gaps.csv "plain view names"), so bare names aren't fed to it
        "view": [v for r in R12_REFS for v in _r13_spell(r) if ":" in v] + [v for v in _r13_items("field:zq_snt_fld", "surface:tall")],
        # NB63 round 15, R14-B2: a proposed attribute, a restricted attribute's or field's name, every way it is written
        "attr": _r13_bare("zq_snt_attr") + _r13_bare("zq_snt_fld") + [sl.P + "zq_snt_attr", "LOCAL.SEM.zq_snt_attr", " " + sl.P + "zq_snt_fld",
                                                                       "term:zq_snt_attr", "field:zq_snt_fld"],
        # NB63 round 16, R15-B4: a surface's shape tokens naming a restricted kind, field or attribute, alone or beside open ones
        "shape": ["zq_secret_vault2.*", "zq_snt_fld.*", "zq_snt_attr.undated", "hwclm.*|zq_secret_vault2.~spans", " zq_secret_vault2.*",
                  "ZQ_SECRET_VAULT2.*", "zq_secret_vault2:V2.*", "pre_summed|zq_snt_fld.undated", "@zq_secret_vault2.*", "zq_snt_attr",
                  "member.zq_snt_attr", "hwclm.*||zq_snt_fld.*", "hwclm.*|zq_snt_attr"] + [w + "zq_secret_vault2.*" for w in R13_WS],
    }


# The open subject a proposal of each reference attribute is made on, by the attribute's kind (_r11_store)
R13_OPEN_SUBJECTS = {"field": "field:plan_code", "term": "term:plan_code", "surface": "surface:tall", "edge": "edge:join-hwclm-member",
                     "mart": "mart:zq_open_mart", "note": "note:claim_count-4", "flag": "flag:zq_open_f4", "dimval": "dimval:adj_type/ADJ",
                     "kind": "kind:member", "proposal": "proposal:zq_r13_open"}


def _r13_proposed_spellings(conn, gen):
    """A proposal's value, read (_ref_shown on proposed_value, from the proposal's row) under every spelling of its
    subject and of its proposed attribute, for every reference attribute of audience-refs.csv and a sample of that
    attribute's own restricted spellings: nothing restricted is shown at internal."""
    bad = []
    P_ = "proposal:zq_r13_open"
    sl.admit_rows(conn, "r13-open-p", [(P_, "subject", "field:plan_code"), (P_, "proposed_attr", sl.P + "label"), (P_, "proposed_value", "L2"),
                                       (P_, "proposed_by", "steward")], AT5(13))
    subj_spell = lambda e: [w + e for w in R13_WS] + [e + w for w in R13_WS] + [e.split(":", 1)[0].upper() + ":" + e.split(":", 1)[1], "@" + e, "bogus:" + e]
    attr_spell = lambda a: ([w + sl.P + a for w in R13_WS] + [sl.P + a + w for w in R13_WS] + [w + a for w in R13_WS]
                            + ["LOCAL.SEM." + a, "Local.Sem." + a, a.upper(), a.title(), sl.P + " " + a, "local.sem" + a])
    for (kind, attr), ref in sorted(sl.AUDIENCE_REFS.items()):
        if ref == "proposed":
            continue
        subj = R13_OPEN_SUBJECTS[kind]
        values = gen[ref][:3] + gen[ref][-2:]
        readings = [(subj, sl.P + attr), (subj, attr)] + [(s_, sl.P + attr) for s_ in subj_spell(subj)] + [(subj, a) for a in attr_spell(attr)]
        for s_, a in readings:
            for v in values:
                shown = sl._ref_shown(conn, "proposal:zq_r13_x", sl.P + "proposed_value", v, "internal", {"subject": s_, "proposed_attr": a})
                if shown is not None and _r13_leaked(shown):
                    bad.append("proposed %r.%r %r -> %r" % (s_, a, v, shown))
    # NB63 round 14, Antigravity R13-B2: every reference attribute proposed on every kind, its own and every other one
    # (round 13 proposed each attribute only on its own kind, so a field's flag_keys or a surface's deprecated_by was never asked)
    for attr, ref in sorted({(a, r) for (_k, a), r in sl.AUDIENCE_REFS.items() if r != "proposed"}):
        values = gen[ref][:3] + gen[ref][-2:]
        for kind, subj in sorted(R13_OPEN_SUBJECTS.items()):
            for a in (sl.P + attr, attr, " " + sl.P + attr):
                for v in values:
                    shown = sl._ref_shown(conn, "proposal:zq_r13_x", sl.P + "proposed_value", v, "internal", {"subject": subj, "proposed_attr": a})
                    if shown is not None and _r13_leaked(shown):
                        bad.append("cross %s.%r %r -> %r" % (subj, a, v, shown))
    return bad


def t90_nb63r12_property_no_spelling_of_a_restricted_reference_is_listed():
    """NB63 round 12 (property): every spelling of a restricted reference (padding, newline, tab, another case on the kind,
    an unknown prefix, and lists of them, '| ' or JSON with spaces) fed to every entity-reading entry point (_listable,
    _named, _ref_shown on every reference attribute, the flag gate, and trace, object_page and export_model through a
    proposal of each) is not listable at internal and names nothing restricted. The same spellings of an open reference
    show nothing hidden that the plain one shows. NB63 round 13: every attribute of audience-refs.csv, a proposal's value
    and a document surface's spec included, also gets its own form's spellings (_r13_gen: the whitespace set with VT, FF
    and NBSP, case, padding inside list items, '@', the wrong arity), and a proposal's value is read under every spelling
    of its subject and attribute."""
    conn = _r11_store()
    bad = []
    singles = [v for r in R12_REFS for v in _r12_variants(r)]
    lists = [v for r in R12_REFS for v in _r12_lists(r)]
    for v in singles:
        if sl._listable(conn, v, "internal"):
            bad.append("_listable %r" % v)
        if _r12_leaked(sl._named(conn, v, "internal")):
            bad.append("_named %r" % v)
    # NB63 round 13: every attribute in audience-refs.csv, proposals and structured values included (round 12 skipped
    # proposed and doc_spec, the two Antigravity's R12-B1 and R12-B3 lived in), each fed the spellings of its own form too
    gen = _r13_gen()
    for (kind, attr), ref in sorted(sl.AUDIENCE_REFS.items()):
        owners = ["%s:x" % kind] + (["surface:documents"] if ref == "doc_spec" else [])
        for owner in owners:
            for v in singles + lists + gen[ref]:
                shown = sl._ref_shown(conn, owner, attr, v, "internal")
                if shown is not None and _r13_leaked(shown):
                    bad.append("_ref_shown %s.%s %r -> %r" % (owner, attr, v, shown))
    bad += _r13_proposed_spellings(conn, gen)
    for v in lists + singles:
        F = "flag:zq_r12_f"
        c = _r11_store()
        sl.admit_rows(c, "r12-f", [(F, "flag_label", "L"), (F, "flag_kind", "member"), (F, "flag_fields", "plan_code"),
                                   (F, "flag_keys", v), (F, "flag_sensitivity", "internal")], AT5(13))
        if sl._listable(c, F, "internal"):
            bad.append("flag gate %r" % v)
    conn = _r11_store()
    pids = []
    for v in singles + lists:
        pids.append(sl.propose(conn, "flag:zq_open_f4", sl.P + "flag_keys", v, "steward", AT5(13)))
    for v in singles:
        pids.append(sl.propose(conn, "note:claim_count-4", "subject", v, "steward", AT5(13)))
        pids.append(sl.propose(conn, "edge:folder-adj_type-0", "from", v, "steward", AT5(13)))
    for pid in pids:
        leaked = _r12_leaked(_r9_text([sl.object_page(conn, pid, "internal"), sl.trace(conn, pid, sl.P + "proposed_value", audience="internal")]))
        if leaked:
            bad.append("proposal %s: %s" % (pid, leaked))
    if _r12_leaked(_r9_text(sl.export_model(conn, K10, audience="internal")["proposals"])):
        bad.append("export_model proposals")
    tally = {}
    for b in bad:
        tally[b.split(" ", 1)[0]] = tally.get(b.split(" ", 1)[0], 0) + 1
    for b in bad[:30]:
        print("  spelling:", b)
    if bad:
        print("  spelling: by entry point", sorted(tally.items()))
    check("NB63r12 property: no spelling of a restricted reference is listed or named at internal (%d found)" % len(bad), not bad)
    check("NB63r12 property: ... an open reference is still listed", sl._listable(conn, "member:P001", "internal")
          and sl._ref_shown(conn, "flag:x", sl.P + "flag_keys", '["member:P001"]', "internal") == '["member:P001"]')
    check("NB63r13 property: ... the spelling generator covers every refers_to kind (%s)" % sorted(
          (sl.REF_KINDS - set(sl.REF_AS_IS)) ^ set(gen)), set(gen) == sl.REF_KINDS - set(sl.REF_AS_IS) and all(gen.values()))
    check("NB63r13 property: ... and every attribute's kind has an open subject to propose on (%s)" % sorted(
          {kd for kd, _a in sl.AUDIENCE_REFS} - set(R13_OPEN_SUBJECTS)), {kd for kd, _a in sl.AUDIENCE_REFS} <= set(R13_OPEN_SUBJECTS))
    check("NB63r12 property: one helper reads a reference", hasattr(sl, "_ref") and
          sl._ref(conn, " field:zq_snt_fld\n") == ("field", "zq_snt_fld") and sl._ref(conn, "FIELD:zq_snt_fld") is None
          and sl._ref(conn, "bogus:zq_secret_vault2:V2") is None and sl._ref(conn, "zq_snt_fld") is None)


# Every atom a key-set production can carry, on member (the outer kind) and on hwclm (the hop's kind through ~member_key):
# an open and a restricted attribute, an open and a restricted flag, and a tree node of each kind under() can name.
R12_ATOMS = {
    "member": ("plan_code = HMO-ADV", "zq_snt_attr = 'x'", "has(zq_snt_date2)", "flag(zq_open_f4)", "flag:zq_snt_flag",
               "under(plan_code, zqtree:root)", "under(plan_code, zq_secret_vault2:V2)", "under(plan_code, field:zq_snt_fld)",
               "under(plan_code, flag:zq_snt_flag)", "under(plan_code, mart:zq_snt_mart)", "under(zq_snt_attr, zqtree:root)"),
    "hwclm": ("claim_form = PROF", "zq_clm_snt = x", "flag(zq_open_clm_flag)", "under(claim_form, zqtree:root)",
              "under(claim_form, zq_secret_vault2:V2)", "under(claim_form, field:zq_snt_fld)", "under(claim_form, flag:zq_snt_flag)",
              "under(claim_form, mart:zq_snt_mart)"),
}
# Every production, as a template around one atom ({a}: on member; {h}: on hwclm, the kind a ~member_key hop reaches).
R12_PRODUCTIONS = ("{a}", "not {a}", "NOT {a}", "({a})", "not ({a})", "has(plan_code) and {a}", "has(plan_code) AND {a}",
                   "lacks(plan_code) or {a}", "{a} OR has(plan_code)", "(has(plan_code) and ({a}))",
                   "via(~member_key{{{h}}})", "via(~member_key{{not {h}}})", "via(~member_key{{({h}) or claim_form = INST}})",
                   "count_via(~member_key{{{h}}}) >= 1", "via(~member_key{{via(member_key{{{a}}})}})")


def _r12_corpus():
    out = []
    for p in R12_PRODUCTIONS:
        if "{h}" in p:
            out += [p.format(h=h, a="plan_code = HMO-ADV") for h in R12_ATOMS["hwclm"]]
        if "{a}" in p:
            out += [p.format(a=a, h="claim_form = PROF") for a in R12_ATOMS["member"]]
    return list(dict.fromkeys(out))


def t90_nb63r12_parser_reads_every_atom_in_every_production():
    """NB63 round 12 (property, widening t89's): round 11's corpus had one under(), on an open code tree, so the gate's
    names and the evaluator's reads agreed while neither named the tree node. The corpus is every production of the
    key-set grammar with every kind of atom it can carry, restricted ones included. For each expression: the gate's names
    equal what the evaluator reads (its attributes, flags and tree nodes, at the widest audience); and an expression the
    evaluator runs at internal names only what internal may list, while one naming something internal can't list is
    shown at internal as one placeholder."""
    conn = _r12_trees()
    sl.admit_rows(conn, "r12-tree", [("zqtree:leaf", "parent", "zqtree:root"), ("zq_secret_vault2:HMO-ADV", "parent", "zq_secret_vault2:V2")], AT5(13))
    corpus = _r12_corpus()
    bad, ran = [], 0
    for e in corpus:
        names = sl._expr_entities(conn, e)
        if not isinstance(names, list):
            bad.append("%r: the gate can't read it" % e)
            continue
        r = sl.keyset(conn, e, "member", known_at=K10, valid_on="2025-01-01", audience="restricted")
        sl._drop_keyset(conn, r)
        if r["status"] == "ok":
            ran += 1
            reads = {"term:" + a for a in r["attrs"]} | {f if f.startswith("flag:") else "flag:" + f for f in r["flags"]}
            reads |= {n for t in r.get("trees", []) for n in (t, "kind:" + t.split(":", 1)[0])}
            unnamed = set()
            for f in r["flags"]:
                for item in (sl._flag_store_rows(conn, f)[1].get(sl.P + "flag_fields") or "").split("|"):
                    fi = sl.field(conn, item)
                    unnamed.add("term:" + (fi["source_attr"] if fi else item))
            if not set(names) <= reads or (reads - set(names)) - unnamed:
                bad.append("%r: gate %s, evaluator %s" % (e, sorted(names), sorted(reads)))
            # NB63 round 15, Antigravity R14-B3: the trees too, hop filters' and nested ones included (a hop filter's parse
            # kept its names and dropped its trees, so the names agreed while the tree gate saw nothing)
            parsed = {root for _t, root in (sl._expr_parse(conn, e) or {}).get("trees", [])}
            if parsed != set(r.get("trees", [])):
                bad.append("%r: gate trees %s, evaluator trees %s" % (e, sorted(parsed), sorted(r.get("trees", []))))
        ri = sl.keyset(conn, e, "member", known_at=K10, valid_on="2025-01-01", audience="internal")
        sl._drop_keyset(conn, ri)
        open_ = all(sl._listable(conn, n, "internal") for n in names)
        if ri["status"] == "ok" and not open_:
            bad.append("%r: internal evaluates it (%s keys) but can't list %s" % (e, ri.get("count"), [n for n in names if not sl._listable(conn, n, "internal")]))
        shown = sl._ref_shown(conn, "mart:x", sl.P + "mart_scope", e, "internal")
        if _r12_leaked(shown) or (not open_ and shown == e):
            bad.append("%r: shown at internal as %r" % (e, shown))
    for b in bad[:30]:
        print("  corpus:", b)
    if bad:
        print("  corpus: by finding", sorted({kk: sum(kk in b for b in bad) for kk in (": gate ", ": gate trees", ": internal evaluates", ": shown at internal", "can't read")}.items()))
    check("NB63r12 parser: every production with every atom: gate names = evaluator reads, internal lists what it runs (%d of %d differ)"
          % (len(bad), len(corpus)), not bad)
    check("NB63r12 parser: ... %d of %d evaluated at the widest audience" % (ran, len(corpus)), ran >= 100)


# NB63 round 13 (Antigravity R12-B1..B3 on 2e4a5ad): one reader for every reference, every spelling, every attribute.
R13_WS = (" ", "\t", "\n", "\r", "\x0b", "\x0c", "\xa0")
R13_SENTINELS = R12_SENTINELS + ("zq_snt_surf",)


def _r13_leaked(text):
    low = text.lower()
    return [x for x in R13_SENTINELS if x in low]


def _r13_approved_proposal(conn, pid, subject, attr, value):
    """A proposal record admitted approved, as a decided one reads (H14)."""
    sl.admit_rows(conn, "r13-" + pid.split(":", 1)[1], [(pid, "subject", subject), (pid, "proposed_attr", attr), (pid, "proposed_value", value),
                                                       (pid, "proposed_by", "steward")], AT5(13))
    return pid


# Antigravity's R12-B1 repros: an open subject behind padding, and a padded or recased proposed attribute
R13_B1_SUBJECTS = [(ws + "field:plan_code", sl.P + "hierarchy_parent", "zq_snt_fld") for ws in R13_WS] + [
    ("\nflag:zq_open_f4", sl.P + "flag_keys", '["member:P001", "zq_secret_vault2:V2"]'),
    (" mart:zq_open_mart", sl.P + "mart_scope", "under(plan_code, zq_secret_vault2:V2)"),
    (" mart:zq_open_mart", sl.P + "mart_fields", "plan_code|zq_snt_fld"),
    (" surface:tall", sl.P + "covers", "zq_snt_attr"),
    ("field:plan_code ", sl.P + "hierarchy_parent", "zq_snt_fld")]
R13_B1_ATTRS = [("field:plan_code", " " + sl.P + "hierarchy_parent", "zq_snt_fld"), ("field:plan_code", sl.P + "hierarchy_parent ", "zq_snt_fld"),
                ("field:plan_code", " hierarchy_parent", "zq_snt_fld"), ("field:plan_code", "LOCAL.SEM.hierarchy_parent", "zq_snt_fld"),
                ("field:plan_code", "Hierarchy_Parent", "zq_snt_fld"), ("field:plan_code", "\x0b" + sl.P + "hierarchy_parent", "zq_snt_fld"),
                ("flag:zq_open_f4", " " + sl.P + "flag_keys", '["member:P001", "zq_secret_vault2:V2"]'),
                ("mart:zq_open_mart", " mart_scope", "under(plan_code, zq_secret_vault2:V2)")]


def t91_nb63r13_b1_a_proposal_reads_its_subject_and_attribute_as_the_gate_does():
    """NB63 round 13, Antigravity R12-B1: the proposal gate read its subject through _ref, which strips whitespace, so a
    proposal on ' field:plan_code' (or a tab, newline, CR, VT, FF or NBSP before it) passed as one on field:plan_code; but
    _ref_shown took the subject's kind with its own split(':'), got ' field', found no reference row, and showed the
    proposed value verbatim at internal in trace, object_page and export_model. A padded or recased proposed_attr (' local.sem.
    hierarchy_parent', 'LOCAL.SEM.hierarchy_parent', ' mart_scope') did the same: the value was read under no attribute.
    The subject is read by _ref and the attribute by _attr_name, the same readers the gate uses; a subject or model
    attribute neither reads closes the value below the widest audience."""
    conn = _r11_store()
    pids = [sl.propose(conn, s_, a, v, "steward", AT5(13)) for s_, a, v in R13_B1_SUBJECTS + R13_B1_ATTRS]
    pids.append(_r13_approved_proposal(conn, "proposal:zq_r13_approved", " field:plan_code", sl.P + "hierarchy_parent", "zq_snt_fld"))
    cases = R13_B1_SUBJECTS + R13_B1_ATTRS + [(" field:plan_code", "approved", "zq_snt_fld")]
    for pid, (s_, a, v) in zip(pids, cases):
        leaked = _r13_leaked(_r12_outputs(conn, [pid], "internal", export=False))
        check("NB63r13 B1: a proposal of %r on %r names nothing restricted at internal (%s)" % (a, s_, leaked), not leaked)
    leaked = _r13_leaked(_r9_text(sl.export_model(conn, K10, audience="internal")["proposals"]))
    check("NB63r13 B1: ... nor does export_model's proposal list (%s)" % leaked, not leaked)
    check("NB63r13 B1: ... the restricted audience reads the proposed values",
          "zq_snt_fld" in _r12_outputs(conn, pids[:1], "restricted", export=False))
    p = sl.propose(conn, " field:plan_code", " " + sl.P + "hierarchy_parent", "paid_amount", "steward", AT5(13))
    check("NB63r13 B1: a padded proposal of an open value is still shown at internal",
          sl._ref_shown(conn, p, sl.P + "proposed_value", "paid_amount", "internal") == "paid_amount")


def t91_nb63r13_b2_the_flag_gate_reads_each_key_it_holds():
    """NB63 round 13, Antigravity R12-B2: _flag_readable read each key with _ref, kept only its kind, and asked whether
    '<kind>:x' was listable. A flag holding field:zq_snt_fld passed at internal as soon as an open field:x existed, and a
    flag holding the open field:plan_code was closed when no field:x existed. The gate now asks of each key it read."""
    conn = _r11_store()
    sl.admit_rows(conn, "r13-x", _r10_term("x") + _r10_fld("x", "member", "x", "internal"), AT5(13))
    for F, keys in (("flag:zq_r13_secret_key", "field:zq_snt_fld"), ("flag:zq_r13_secret_json", '["field:zq_snt_fld"]'),
                    ("flag:zq_r13_open_key", "field:plan_code")):
        sl.admit_rows(conn, "r13-" + F[5:], [(F, "flag_label", "L"), (F, "flag_kind", "member"), (F, "flag_fields", "plan_code"),
                                            (F, "flag_keys", keys), (F, "flag_sensitivity", "internal")], AT5(13))
    check("NB63r13 B2: setup: field:x is open to internal", sl._listable(conn, "field:x", "internal"))
    for F in ("flag:zq_r13_secret_key", "flag:zq_r13_secret_json"):
        check("NB63r13 B2: a flag holding a restricted field key is closed to internal while field:x is open (%s)" % F,
              not sl._flag_readable(conn, F, "internal") and not sl._listable(conn, F, "internal"))
        leaked = _r13_leaked(_r9_text([sl.object_page(conn, F, "internal"), sl.trace(conn, F, sl.P + "flag_keys", audience="internal")]))
        check("NB63r13 B2: ... and its page and trace name nothing restricted (%s)" % leaked, not leaked)
    check("NB63r13 B2: ... the restricted audience lists it", sl._flag_readable(conn, "flag:zq_r13_secret_key", "restricted"))
    conn = _r11_store()
    F = "flag:zq_r13_open_key"
    sl.admit_rows(conn, "r13-o", [(F, "flag_label", "L"), (F, "flag_kind", "member"), (F, "flag_fields", "plan_code"),
                                  (F, "flag_keys", "field:plan_code"), (F, "flag_sensitivity", "internal")], AT5(13))
    check("NB63r13 B2: a flag holding the open field:plan_code is open to internal with no field:x recorded",
          not sl._listable(conn, "field:x", "internal") and sl._flag_readable(conn, F, "internal"))


# Antigravity's R12-B3 repros: an '@' before a name on an attribute that carries no calendar key, and a structured value
# of the wrong arity
R13_B3_AT = [("field:plan_code", "deprecated_by", "@zq_snt_fld"), ("field:plan_code", "group_of", "@zq_snt_fld"),
             ("note:claim_count-4", "subject", "@field:zq_snt_fld"), ("edge:folder-adj_type-0", "from", "@field:zq_snt_fld"),
             ("field:plan_code", "source_attr", "@zq_snt_attr"), ("field:plan_code", "hierarchy_parent", "plan_code|@zq_snt_fld"),
             ("mart:zq_open_mart", "mart_fields", "plan_code|@zq_snt_fld"), ("mart:zq_open_mart", "mart_surfaces", "surface:tall|@surface:zq_snt_surf"),
             ("edge:join-hwclm-member", "rel_keys", "plan_code|@zq_snt_attr"), ("field:plan_code", "period_anchor", "@zq_snt_attr")]
R13_B3_SPEC = [("surface:tall", "sql_object", "doc_tbl|member|zq_snt_attr|claim_id|svc_date|extra"),
               ("surface:tall", "sql_object", "doc_tbl|member|zq_snt_attr|claim_id"), ("surface:tall", "sql_object", "doc_tbl|zq_snt_attr"),
               ("surface:documents", "sql_object", "doc_tbl|member|zq_snt_attr|claim_id|svc_date|extra"),
               ("surface:documents", "sql_object", "doc_tbl|zq_snt_attr"), ("surface:documents", "sql_object", "zq_snt_attr:x")]


def t91_nb63r13_b3_calendar_keys_only_where_rows_carry_them_and_arity_from_rows():
    """NB63 round 13, Antigravity R12-B3: _ref_one and the list reader passed any value starting with '@' (a calendar key,
    which only a field's source_attr and a period_anchor carry) on every reference attribute, so '@zq_snt_fld' as a
    deprecated_by, group_of, note subject, edge endpoint, source_attr, or an item of hierarchy_parent, mart_fields,
    mart_surfaces or rel_keys was shown verbatim at internal. And a surface's sql_object with a '|' was read as a document
    spec only when it had exactly five parts; any other count was shown whole. Calendar keys are now the ones a row of
    audience-refs.csv says the attribute carries, and a sql_object is read by its surface's form, in the arity
    sql-object-shapes.csv gives it: any other shape is closed below the widest audience."""
    conn = _r11_store()
    pids = [sl.propose(conn, s_, sl.P + a if a not in ("subject", "from") else a, v, "steward", AT5(13)) for s_, a, v in R13_B3_AT + R13_B3_SPEC]
    for pid, (s_, a, v) in zip(pids, R13_B3_AT + R13_B3_SPEC):
        leaked = _r13_leaked(_r12_outputs(conn, [pid], "internal", export=False))
        check("NB63r13 B3: %s.%s = %r names nothing restricted at internal (%s)" % (s_, a, v, leaked), not leaked)
    leaked = _r13_leaked(_r9_text(sl.export_model(conn, K10, audience="internal")["proposals"]))
    check("NB63r13 B3: ... nor does export_model's proposal list (%s)" % leaked, not leaked)
    check("NB63r13 B3: ... the restricted audience reads a spec of the wrong arity whole",
          R13_B3_SPEC[0][2] in _r12_outputs(conn, [pids[len(R13_B3_AT)]], "restricted", export=False))
    keep = [("field:x", "source_attr", "@month"), ("field:x", "source_attr", "@entity_month"), ("term:x", "period_anchor", "@month"),
            ("surface:documents", "sql_object", "sd_hwclm|hwclm|hw_claim_id|prior_version|service_from"),
            ("surface:star", "sql_object", "star_fact_hwclm|star_dim_member"), ("surface:tall", "sql_object", "store"),
            ("surface:snowflake", "sql_object", "hwclm=sf_hwclm|provider=sf_provider|practice=sf_practice"),
            ("surface:tall_by_kind", "sql_object", "sx_tall_hwclm|sx_tall_member")]
    conn = fresh()[0]
    for e, a, v in keep:
        got = sl._ref_shown(conn, e, sl.P + a, v, "internal")
        check("NB63r13 B3: %s.%s = %r, a shape its rows declare, is shown at internal (%r)" % (e, a, v, got), got == v)
    for e, a, v in (("field:x", "deprecated_by", "@month"), ("field:x", "source_attr", "@zq_any"), ("surface:star", "sql_object", "a|b|c"),
                    ("surface:documents", "sql_object", "sd_hwclm|hwclm|hw_claim_id|prior_version")):
        got = sl._ref_shown(conn, e, sl.P + a, v, "internal")
        check("NB63r13 B3: %s.%s = %r, a shape no row declares, is closed at internal (%r)" % (e, a, v, got), got != v)
        if a == "sql_object":
            check("NB63r13 B3: ... and shown whole to the widest audience", sl._ref_shown(conn, e, sl.P + a, v, "restricted") == v)


# The functions that gate, redact or read references (NB63 round 13): every audience gate, the output pass, the reference
# readers and the audience functions that take a caller's entity, in the kernel and in the Ossie bridge.
R13_READER_SCOPE = (r"^(_ref\w*|_attr_name|_at_key|_gate\w*|_redact\w*|\w*_readable\w*|\w*_listable\w*|_named|_names|_placeholder|"
                    r"_flag_key_items|_flag_reading|_mart_denied|_mart_out|_expr_entities|_sql_closed|_sql_shown|_source_entities|"
                    r"_links_as_of|_kind_held|_audience_output|trace|object_page|field_page|export_model|wiki_pages|layer_rows|"
                    r"_touches|_usable_surfaces)$")


def _r13_reference_parses(src):
    """Every place in a gate, redact or reference function of `src` that reads a reference or an attribute name itself:
    a split, partition or find on ':', a '|' split, a startswith/endswith on a kind prefix ('field:') or on '@', a ':' in
    test, a slice compared to or cut by a kind prefix, and a local.sem. prefix test, strip or slice. Returns
    [(function, what, code)]."""
    import ast
    import re
    scope = re.compile(R13_READER_SCOPE)
    tree = ast.parse(src)

    def consts(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            return [n.value]
        return [c for e in n.elts for c in consts(e)] if isinstance(n, ast.Tuple) else []

    def is_p(n):
        return (isinstance(n, ast.Name) and n.id == "P") or (isinstance(n, ast.Attribute) and n.attr == "P") or consts(n) == [sl.P]

    def len_of(n, test):   # len(<a constant passing test>) or len(P)
        return (isinstance(n, ast.Call) and getattr(n.func, "id", None) == "len" and n.args
                and (any(test(c) for c in consts(n.args[0])) or (test is None and is_p(n.args[0]))))
    out = []
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef) or not scope.match(fn.name):
            continue
        for n in ast.walk(fn):
            what = None
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.args:
                m, a0 = n.func.attr, n.args[0]
                cs = consts(a0)
                if m in ("split", "rsplit", "partition", "rpartition", "index", "find", "rfind") and any(":" in c for c in cs):
                    what = "colon parse"
                elif m in ("split", "rsplit") and "|" in cs:
                    what = "list parse"
                elif m in ("startswith", "endswith") and any(":" in c for c in cs):
                    what = "kind prefix"
                elif m in ("startswith", "endswith", "lstrip") and any(c.startswith("@") for c in cs):
                    what = "at token"
                elif m in ("startswith", "replace", "removeprefix") and is_p(a0):
                    what = "attr prefix"
            elif isinstance(n, ast.Compare):
                for op, c in zip(n.ops, n.comparators):
                    if isinstance(op, (ast.In, ast.NotIn)) and consts(n.left) in ([":"], ["@"]):
                        what = "colon test"
                    elif isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(n.left, ast.Subscript) and any(":" in x or x.startswith("@") for x in consts(c)):
                        what = "kind slice"
            elif isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Slice):
                lo = n.slice.lower
                if lo is not None and (len_of(lo, lambda c: ":" in c) or len_of(lo, None)):
                    what = "prefix slice"
                elif isinstance(lo, ast.Constant) and isinstance(lo.value, int) and lo.value > 0 and n.slice.upper is None:
                    what = "number slice"   # entity[5:]: a kind prefix cut by its length
            if what:
                out.append((fn.name, what, ast.get_source_segment(src, n)))
    return out


def t91_nb63r13_reference_parsing_has_one_reader():
    """NB63 round 13 (structural; Antigravity R12-B1..B3): round 12 made _ref the one reader of a reference, but _ref_shown,
    _gate_refs, _placeholder and the entity gates still split on ':' themselves, _flag_readable cut a kind out and asked of
    '<kind>:x', and every '@' and '|' was read in place, so a spelling one reader stripped another took as written. Every
    gate, redact and reference function in semantic_layer.py and ossie_bridge.py now reads a reference through _ref (or
    _ref_parse, _ref_list, _ref_parts, _entity_of, built on it), an attribute name through _attr_name, and a calendar key
    through _at_key. Any other parse is a row of kernel/rows/reference-readers.csv, with its reason; a row that matches
    nothing is stale."""
    import csv
    import os
    here = os.path.dirname(os.path.abspath(sl.__file__))
    with open(os.path.join(here, "rows", "reference-readers.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    allowed = {(r["file"], r["function"], r["code"]) for r in rows}
    found, bad = set(), []
    for path in (sl.__file__, os.path.join(here, "..", "modules", "ossie", "ossie_bridge.py")):
        name = os.path.basename(path)
        for fn, what, code in _r13_reference_parses(open(path, encoding="utf-8").read()):
            found.add((name, fn, code))
            if (name, fn, code) not in allowed:
                bad.append("%s %s: %s %s" % (name, fn, what, code))
    for b in bad:
        print("  reader:", b)
    check("NB63r13 readers: no gate, redact or reference function parses a reference or attribute itself (%d found)" % len(bad), not bad)
    stale = sorted(allowed - found)
    check("NB63r13 readers: ... every row of reference-readers.csv matches code and gives a reason (%s)" % stale[:3],
          not stale and all(r["why"] for r in rows))
    probe = _r13_reference_parses("def _ref_shown(conn, entity, attr, value):\n    kind = entity.split(':', 1)[0]\n"
                                  "    a = attr[len(P):] if attr.startswith(P) else attr\n    return [x for x in value.split('|') if x.startswith('@')]\n")
    check("NB63r13 readers: ... the scanner finds each form (%s)" % sorted({w for _f, w, _c in probe}),
          {w for _f, w, _c in probe} >= {"colon parse", "attr prefix", "prefix slice", "list parse", "at token"})
    check("NB63r13 readers: ... and a kind cut by its length", [w for _f, w, _c in _r13_reference_parses(
          "def _listable(conn, entity):\n    return entity[5:]\n")] == ["number slice"])



# ---------------------------------------------------------------- NB63 round 14 (Codex R13-F1; Antigravity R13-B1..B3, F2, H6)
def _r14_dash_store():
    """Heronwood with a data kind spelled with a hyphen, pay-x (one field reads it, open to internal, and a series), so
    every builder writes a table name holding '-': sx_tall_, sv_wide_, sm_wide_, sr_ (a rollup named paid-by-form),
    star_fact_, sd_, sf_, ts_, and an obt named obt-x."""
    conn, _ = fresh()
    at, b = "2099-01-01T00:00:00Z", "2099-01-02T00:00:00Z"
    sl.admit_rows(conn, "r14-dash-t", _r10_term("dash_amt", type="decimal"), at, origin="observed")
    sl.admit_rows(conn, "r14-dash-f", _r10_fld("dash_amt", "pay-x", "paid_delta", "internal", role="measure", aggregation="sum"), at, origin="observed")
    sl.admit_rows(conn, "r14-dash", [("pay-x:1", "paid_delta", "5.00"), ("pay-x:1", "member_key", "member:M001"),
                                     ("pay-x:1", "service_from", "2024-01-15"), ("pay-x:1", "prior_version", "")], at, origin="observed")
    sl.admit_rows(conn, "r14-dash-k", [("kind:pay-x", "series_on", "service_from"), ("kind:pay-x", "series_window", "2024-01|2024-02")],
                  at, origin="observed")
    sl.build_surfaces(conn, "hwclm", ["pay-x", "member"], ("paid-by-form", "paid_amount", ["claim_form"]), b)
    sl.build_star(conn, "pay-x", "member", "service_from", "member_key", b)
    sl.build_snowflake(conn, "pay-x", [], b)
    sl.build_documents(conn, "pay-x", "paid_delta", "prior_version", "service_from", b)
    sl.build_timeseries(conn, "pay-x", b)
    sl.build_obt(conn, "hwclm", {"member": ["plan_code"]}, "service_from", b, name="obt-x")
    return conn


# Every prefix a builder puts before a kind or a name (semantic_layer.py: build_surfaces, build_star, build_snowflake,
# build_documents, build_timeseries; build_obt takes the name whole)
R14_PREFIXES = ("sx_tall_", "sv_wide_", "sm_wide_", "sr_", "star_fact_", "sd_", "sf_", "ts_")


def t92_nb63r14_f1_every_builder_table_reaches_the_internal_page():
    """NB63 round 14, Codex R13-F1: round 13 read a sql_object's table parts with _SQL_NAME, [A-Za-z_][\\w.]*, so a
    table a builder had written and quoted (_qi) with a '-' in it, the rollup sr_paid-by-form, read as no name, and the
    internal catalog showed the placeholder where round 12 showed the table. A table part is now any name the name checks
    admit (name-checks.csv) holding none of the three characters that structure a sql_object (':', '|', '='). Built with a
    hyphenated rollup and a hyphenated kind, every builder's table reaches object_page and export_model at internal."""
    conn, _ = fresh()
    sl.build_surfaces(conn, "hwclm", "member", ("paid-by-form", "paid_amount", ["claim_form"]), "2099-01-02T00:00:00Z")
    obj = conn.execute("SELECT sql_object FROM sem_surfaces WHERE entity = 'surface:paid-by-form'").fetchone()[0]
    page = sl.object_page(conn, "surface:paid-by-form", "internal")
    check("NB63r14 F1: Codex's repro: the rollup's table sr_paid-by-form is on its internal page (%r)" % obj,
          obj == "sr_paid-by-form" and obj in page and "not readable" not in page)
    conn = _r14_dash_store()
    surfaces = {e: o for e, o in conn.execute("SELECT entity, sql_object FROM sem_surfaces")}
    model = {s_["entity"]: s_.get("sql_object") for s_ in sl.export_model(conn, K10, audience="internal")["surfaces"]}
    seen = set()
    for e, o in sorted(surfaces.items()):
        if "-" not in o:
            continue
        seen |= {p for p in R14_PREFIXES if p in o} | ({"obt"} if o == "obt-x" else set())
        page = sl.object_page(conn, e, "internal")
        check("NB63r14 F1: %s's table %r is on its internal page" % (e, o), "%s |" % o in page or o in page and "not readable" not in page)
        check("NB63r14 F1: ... and in export_model at internal (%r)" % model.get(e), model.get(e) == o)
    check("NB63r14 F1: ... every builder prefix was built with a '-' (%s)" % sorted(set(R14_PREFIXES) - seen),
          seen >= set(R14_PREFIXES) | {"obt"})
    for form, shape in sorted(sl.SQL_OBJECT_SHAPES.items()):
        for name in ("paid-by-form", "pay-x", "a.b", "pay--x"):
            parts = []
            for slot in shape:
                slot = slot.rstrip("+")
                parts.append({"table": "sr_" + name, "kind": "hwclm", "term": "plan_code", "kind=table": "hwclm=sf_" + name}[slot])
            v = "|".join(parts)
            try:
                got = sl._sql_object_shown(conn, form, v, "internal", "surface:tall")
            except TypeError:   # round 13's reader took no surface
                got = sl._sql_object_shown(conn, form, v, "internal")
            check("NB63r14 F1: a %s sql_object %r is shown at internal (%r)" % (form, v, got), got == v)
    for bad in ("sr_a:b", "sr_a=b", " sr_a", "sr_\u200ba"):
        check("NB63r14 F1: ... a table holding ':', '=', padding or an invisible character is not (%r)" % bad,
              sl._ref_shown(conn, "surface:tall", sl.P + "sql_object", bad, "internal") != bad)


def _r14_flag(conn, F, keys):
    sl.admit_rows(conn, "r14-" + F.split(":", 1)[1], [(F, "flag_label", "L"), (F, "flag_kind", "member"), (F, "flag_fields", "plan_code"),
                                                     (F, "flag_keys", keys), (F, "flag_sensitivity", "internal")], AT5(13))


def _r14_node(conn, kind, name, target):
    """One gated entity of `kind` pointing at `target` the way its kind can: a flag holds it as a key, an edge names it as
    an endpoint, a note or proposal has it as its subject, a mart scopes on it (a flag only: flag(...))."""
    e = "%s:%s" % (kind, name)
    if kind == "flag":
        _r14_flag(conn, e, target)
    elif kind == "edge":
        sl.admit_rows(conn, "r14-" + name, [(e, "from", target), (e, "kind", "local.sem.related"), (e, "to", "member:P001"),
                                            (e, "rule", "r14 cycle")], AT5(13))
    elif kind == "note":
        sl.admit_rows(conn, "r14-" + name, [(e, "subject", target), (e, "note_kind", "caveat"), (e, "note_text", "r14")], AT5(13))
    elif kind == "proposal":
        _r13_approved_proposal(conn, e, target, sl.P + "label", "r14")
    elif kind == "mart":
        sl.admit_rows(conn, "r14-" + name, [(e, "mart_subject", "r14"), (e, "mart_fields", "plan_code"),
                                            (e, "mart_scope", "flag(%s)" % target.split(":", 1)[1]), (e, "mart_scope_kind", "member")], AT5(13))
    return e


# Which gated kinds can point at which (a mart's scope names a flag only); a cycle needs both directions
R14_POINTS = {"flag": ("flag", "edge", "note", "proposal", "mart"), "edge": ("flag", "edge", "note", "proposal", "mart"),
              "note": ("flag", "edge", "note", "proposal", "mart"), "proposal": ("flag", "edge", "note", "proposal", "mart"),
              "mart": ("flag",)}


def _r14_cycles():
    """Every cycle of gated kinds of length 1 to 3 the pointing rules allow (each pair that can point at each other, each
    kind at itself, and every triangle through a mart, whose scope names a flag only)."""
    ks = sorted(R14_POINTS)
    out = [(a,) for a in ks if a in R14_POINTS[a]]
    out += [(a, b) for a in ks for b in ks if a < b and b in R14_POINTS[a] and a in R14_POINTS[b]]
    out += [(a, b, c) for a in ks for b in ks for c in ks if len({a, b, c}) == 3 and "mart" in (a, b, c) and a == "mart"
            and b in R14_POINTS[a] and c in R14_POINTS[b] and a in R14_POINTS[c]]
    return out


def _r14_gate_scc():
    """The gate functions of semantic_layer.py that can call one another (the strongly connected part of the call graph
    among functions that return whether an audience may read or list something), read from the code."""
    import ast
    import re
    tree = ast.parse(open(sl.__file__, encoding="utf-8").read())
    fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    calls = {f: {c.func.id for c in ast.walk(n) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id in fns}
             for f, n in fns.items()}

    def reach(a):
        seen, todo = set(), [a]
        while todo:
            for b in calls[todo.pop()]:
                if b not in seen:
                    seen.add(b)
                    todo.append(b)
        return seen
    gates = {f for f in fns if re.search(r"(readable|listable)$", f) or f in ("_gate_reading", "_flag_reading", "_readable_field", "keyset", "_keyset")}
    calls = {f: calls[f] & gates for f in gates}
    scc = {f for f in reach("_listable") if "_listable" in reach(f)} | {"_listable"}
    return scc, fns


def t92_nb63r14_b1_cyclic_gates_close_and_never_recurse():
    """NB63 round 14, Antigravity R13-B1: round 13 gated each key a flag holds as itself (_listable), but _flag_readable
    neither took nor passed the cycle guard the edge and entity gates carried, and _listable dropped it on the way in. A
    flag holding itself, two flags holding each other, a flag holding an edge, a mart or a proposal that names the flag
    back: every one raised RecursionError in _flag_readable, _listable, object_page and trace. One guard (_gate_cycle)
    now sits on every gate that can call another, so a gate asked again inside its own reading is closed. This builds
    a cycle through every pair of gated kinds that can point at each other (a flag's keys, an edge's endpoint, a note's
    or proposal's subject, a mart's scope), and every triangle through a mart, and asks each entry point of each node."""
    import sys as _sys
    bad = []
    # Antigravity's five repros, as written
    conn = _r11_store()
    _r14_flag(conn, "flag:zq_r13_self", "flag:zq_r13_self")
    _r14_flag(conn, "flag:zq_r13_a", "flag:zq_r13_b")
    _r14_flag(conn, "flag:zq_r13_b", "flag:zq_r13_a")
    _r14_flag(conn, "flag:zq_r13_fe", "edge:zq_r13_ef")
    _r14_node(conn, "edge", "zq_r13_ef", "flag:zq_r13_fe")
    _r14_flag(conn, "flag:zq_r13_fm", "mart:zq_r13_mf")
    _r14_node(conn, "mart", "zq_r13_mf", "flag:zq_r13_fm")
    _r14_flag(conn, "flag:zq_r13_fp", "proposal:zq_r13_pf")
    _r14_node(conn, "proposal", "zq_r13_pf", "flag:zq_r13_fp")
    repro = ["flag:zq_r13_self", "flag:zq_r13_a", "flag:zq_r13_fe", "flag:zq_r13_fm", "flag:zq_r13_fp"]
    cases = [("repro", repro)]
    for cyc in _r14_cycles():
        c = _r11_store()
        names = ["%s:zq_r14_%s_%d" % (k_, "_".join(cyc), i) for i, k_ in enumerate(cyc)]
        for i, k_ in enumerate(cyc):
            _r14_node(c, k_, names[i].split(":", 1)[1], names[(i + 1) % len(cyc)])
        cases.append(("->".join(cyc), names, c))
    old = _sys.getrecursionlimit()
    _sys.setrecursionlimit(3000)
    try:
        for case in cases:
            label, ents = case[0], case[1]
            c = case[2] if len(case) > 2 else conn
            for e in ents:
                for what, call in (("_listable", lambda: sl._listable(c, e, "internal")),
                                   ("_listable restricted", lambda: sl._listable(c, e, "restricted")),
                                   ("_attr_readable", lambda: sl._attr_readable(c, e, sl.P + "label", "internal")),
                                   ("object_page", lambda: sl.object_page(c, e, "internal")),
                                   ("trace", lambda: sl.trace(c, e, sl.P + "flag_keys", audience="internal")),
                                   ("keyset", lambda: sl.keyset(c, "flag(%s)" % e.split(":", 1)[1], "member", audience="internal"))):
                    try:
                        got = call()
                    except RecursionError:
                        bad.append("%s: %s(%s) RecursionError" % (label, what, e))
                        continue
                    if what == "_listable" and got:
                        bad.append("%s: %s is listable at internal inside a cycle" % (label, e))
            try:
                sl.export_model(c, K10, audience="internal")
            except RecursionError:
                bad.append("%s: export_model RecursionError" % label)
    finally:
        _sys.setrecursionlimit(old)
    for b in bad[:30]:
        print("  cycle:", b)
    check("NB63r14 B1: no cycle through any pair of gates recurses, and a node in one is closed (%d of %d cycles; %d found)"
          % (len({b.split(':', 1)[0] for b in bad}), len(cases), len(bad)), not bad)
    check("NB63r14 B1: ... the cycles cover every pair of gated kinds that can point at each other (%d)" % len(cases),
          {frozenset(x) for _l, *_r in cases[1:] for x in [_l.split("->")] if len(x) == 2} ==
          {frozenset((a, b)) for a in R14_POINTS for b in R14_POINTS[a] if a != b and a in R14_POINTS[b]})
    scc, fns = _r14_gate_scc()
    unguarded = sorted(f for f in scc if f not in ("keyset", "_keyset")
                       and not any(getattr(d, "id", None) == "_gate_cycle" for d in fns[f].decorator_list))
    check("NB63r14 B1: every gate that can call another carries the one cycle guard (%s unguarded of %s)" % (unguarded, sorted(scc)),
          not unguarded and {"_listable", "_flag_readable", "_entity_readable", "_gate_reading", "_attr_readable"} <= scc)
    c = _r11_store()
    check("NB63r14 B1: ... and an acyclic open flag is still listable", sl._listable(c, "flag:zq_open_f4", "internal"))


# Antigravity's R13-B2 repros: an attribute of one model kind proposed on another
R14_B2_CROSS = [("field:plan_code", "flag_keys", '["member:P001", "zq_secret_vault2:V2"]'),
                ("field:plan_code", "mart_scope", "under(plan_code, zq_secret_vault2:V2)"),
                ("field:plan_code", "sql_object", "doc_tbl|member|zq_snt_attr|claim_id|svc_date|extra"),
                ("mart:zq_open_mart", "hierarchy_parent", "zq_snt_fld"), ("surface:tall", "deprecated_by", "zq_snt_fld"),
                ("term:plan_code", "mart_fields", "plan_code|zq_snt_fld"), ("note:claim_count-4", "flag_keys", '["zq_secret_vault2:V2"]')]


def t92_nb63r14_b2_a_proposal_of_another_kinds_attribute_is_closed():
    """NB63 round 14, Antigravity R13-B2: MODEL_ATTRS was one set across every model kind, so a proposal of a reference
    attribute of one kind on another (a field's flag_keys, mart_scope or sql_object, a mart's hierarchy_parent, a surface's
    deprecated_by, a term's mart_fields, a note's flag_keys) passed as a model attribute, found no reference row for its
    own kind, and was shown verbatim at internal. MODEL_ATTRS is now keyed by kind: an attribute is a model attribute
    only of the kinds whose rows carry it (audience-refs.csv, sem-term-kinds.csv for SEM_TERMS, term-attrs.csv for
    term), and a proposal of any other is closed below the widest audience."""
    conn = _r11_store()
    pids = [sl.propose(conn, s_, sl.P + a, v, "steward", AT5(13)) for s_, a, v in R14_B2_CROSS]
    for pid, (s_, a, v) in zip(pids, R14_B2_CROSS):
        leaked = _r13_leaked(_r12_outputs(conn, [pid], "internal", export=False))
        check("NB63r14 B2: a proposal of %s on %s names nothing restricted at internal (%s)" % (a, s_, leaked), not leaked)
    leaked = _r13_leaked(_r9_text(sl.export_model(conn, K10, audience="internal")["proposals"]))
    check("NB63r14 B2: ... nor does export_model's proposal list (%s)" % leaked, not leaked)
    check("NB63r14 B2: ... the restricted audience reads them", "zq_snt_fld" in _r12_outputs(conn, pids[3:4], "restricted", export=False))
    check("NB63r14 B2: MODEL_ATTRS is keyed by kind, and sem-term-kinds.csv gives the kinds of every SEM_TERMS attribute",
          isinstance(sl.MODEL_ATTRS, dict) and "flag_keys" in sl.MODEL_ATTRS["flag"] and "flag_keys" not in sl.MODEL_ATTRS["field"]
          and sorted(r["attr"] for r in sl._sem_term_kind_rows()) == sorted(sl.SEM_TERMS)
          and all(set(r["kinds"].split("|")) <= sl.MODEL_ENTITY_KINDS for r in sl._sem_term_kind_rows()))
    # no kind carries a reference attribute without its own reference row: a cross-kind proposal can't be read as one
    refs = {a for (_k, a) in sl.AUDIENCE_REFS}
    loose = sorted((kd, a) for kd, attrs in (sl.MODEL_ATTRS.items() if isinstance(sl.MODEL_ATTRS, dict) else [("*", sl.MODEL_ATTRS)]) for a in attrs if a in refs and (kd, a) not in sl.AUDIENCE_REFS)
    check("NB63r14 B2: ... and no kind carries a reference attribute that has no reference row of its own (%s)" % loose, not loose)
    p = sl.propose(conn, "field:plan_code", sl.P + "label", "Plan", "steward", AT5(13))
    check("NB63r14 B2: a proposal of a field's own label is still shown at internal",
          sl._ref_shown(conn, p, sl.P + "proposed_value", "Plan", "internal") == "Plan")


# (a restricted data kind's own name in a kind slot reads as entity_kind reads it: kind listability is open, R9-N1)
R14_B3_SLOTS = [("surface:documents", "sd_hwclm|zq_snt_fld|plan_code|plan_code|plan_code"), ("surface:snowflake", "zq_snt_fld=sf_hwclm"),
                ("surface:snowflake", "hwclm=sf_hwclm|zq_snt_attr=sf_x"), ("surface:documents", "sd_hwclm|field:zq_snt_fld|plan_code|plan_code|plan_code"),
                ("surface:snowflake", "hwclm=sf_hwclm=x|practice=sf_practice")]


def t92_nb63r14_b3_sql_object_slots_pass_their_own_gate():
    """NB63 round 14, Antigravity R13-B3: _sql_object_shown gated a document's term slots, but read its kind slot, and the
    kind half of a snowflake's kind=table, as a plain SQL name only, so a restricted field or kind in either was shown at
    internal. Each slot now passes the gate its type has (sql-object-slots.csv): a kind slot the kind gate, a term slot the
    term gate, a table slot the table name shape and the surface's own gate. sql-object-shapes.csv names each form's slots."""
    conn = _r11_store()
    pids = [sl.propose(conn, s_, sl.P + "sql_object", v, "steward", AT5(13)) for s_, v in R14_B3_SLOTS]
    for pid, (s_, v) in zip(pids, R14_B3_SLOTS):
        leaked = _r13_leaked(_r12_outputs(conn, [pid], "internal", export=False))
        check("NB63r14 B3: %s.sql_object = %r names nothing restricted at internal (%s)" % (s_, v, leaked), not leaked)
    leaked = _r13_leaked(_r9_text(sl.export_model(conn, K10, audience="internal")["proposals"]))
    check("NB63r14 B3: ... nor does export_model's proposal list (%s)" % leaked, not leaked)
    for s_, v in R14_B3_SLOTS:
        got = sl._ref_shown(conn, s_, sl.P + "sql_object", v, "internal")
        check("NB63r14 B3: _ref_shown closes %s = %r at internal (%r)" % (s_, v, got), got != v and not _r13_leaked(str(got)))
    slots = getattr(sl, "SQL_OBJECT_SLOTS", {})
    used = {y for parts in sl.SQL_OBJECT_SHAPES.values() for x in parts for y in x.rstrip("+").split("=")}
    check("NB63r14 B3: every slot sql-object-shapes.csv uses is declared with its gate (%s)" % sorted(used - set(slots)),
          used and used <= set(slots) and slots.get("kind") == "kind" and slots.get("term") == "term")
    pid = sl.propose(conn, "surface:documents", sl.P + "sql_object", "sd_hwclm|hwclm|zq_snt_attr|hw_claim_id|service_from", "steward", AT5(13))
    got = sl._ref_shown(conn, pid, sl.P + "proposed_value", "sd_hwclm|hwclm|zq_snt_attr|hw_claim_id|service_from", "internal")
    check("NB63r14 B3 (Antigravity's note): a proposed document spec keeps its five parts, the restricted one a placeholder (%r)" % got,
          got.count("|") == 4 and "not readable" in got and not _r13_leaked(got))
    check("NB63r14 B3: a table on a surface the audience can't list is closed",
          sl._ref_shown(conn, "surface:zq_snt_surf", sl.P + "sql_object", "zq_open_tbl", "internal") != "zq_open_tbl")


def t92_nb63r14_f2_flag_from_view_follows_its_row():
    """NB63 round 14, Antigravity R13-F2: audience-refs.csv's row for flag.flag_from_view says a surface is shown where
    listable and a plain view name is no entity and stays; round 13 read it as an entity reference and closed every plain
    view name at internal. It now has its own reading (refers_to view). And the output pass's one colon-less passthrough
    (reference-readers.csv: _redact's '":" not in value') let any text without a colon through every `entity` position:
    it is closed, and the two positions that hold words (an Ossie receipt item; plan's 'stitched') say so by row."""
    conn = _r11_store()
    F = "flag:zq_r14_view"
    sl.admit_rows(conn, "r14-view", [(F, "flag_label", "L"), (F, "flag_kind", "member"), (F, "flag_fields", "plan_code"),
                                     (F, "flag_keys", "member:P001"), (F, "flag_sensitivity", "internal"),
                                     (F, "flag_from_view", "v_member_wide")], AT5(13))
    page, tr = sl.object_page(conn, F, "internal"), _r9_text(sl.trace(conn, F, sl.P + "flag_from_view", audience="internal"))
    check("NB63r14 F2: a plain view name in flag_from_view is on the internal page and trace", "v_member_wide" in page and "v_member_wide" in tr)
    for v, keep in (("v_member_wide", True), ("surface:tall", True), ("surface:zq_snt_surf", False), ("field:zq_snt_fld", False),
                    (" surface:zq_snt_surf", False), ("v-member.wide", True)):
        got = sl._ref_shown(conn, F, sl.P + "flag_from_view", v, "internal")
        check("NB63r14 F2: flag_from_view %r is %s at internal (%r)" % (v, "shown" if keep else "closed", got), (got == v) == keep)
    for fn, obj in (("plan", {"served_by": {"surface": "zq_snt_fld"}, "keyset": {"flags": ["zq_snt_flag"]}, "mart": {"mart": "zq_snt_mart"}}),
                    ("keyset", {"flags": ["zq_snt_flag"]})):
        leaked = _r13_leaked(_r9_text(sl._redact(conn, obj, fn, "internal")))
        check("NB63r14 F2: _redact closes colon-less text at %s's entity positions (%s)" % (fn, leaked), not leaked)
    check("NB63r14 F2: ... plan's 'stitched' stays", sl._redact(conn, {"served_by": {"surface": "stitched"}}, "plan", "internal")
          == {"served_by": {"surface": "stitched"}})


def t92_nb63r14_h6_a_tree_names_its_parent_attribute():
    """NB63 round 14, Antigravity H6 (non-blocking in R13): an open tree kind whose parent attribute only a restricted field
    reads was closed to keyset() (_tree_readable reads the parent attribute), but a pending mart_scope proposal of
    under(plan_code, kind:node) was shown whole, because _expr_entities named the node and its kind and not the parent
    attribute the walk reads. The parser now also gives the gate each (tree, node) it walks, and an expression is shown
    only where each tree clears _tree_readable, the check keyset() makes (naming term:parent instead closed every tree,
    an open code tree too, as soon as any restricted field read a parent attribute on some kind)."""
    conn = _r12_trees()
    sl.admit_rows(conn, "r14-h6", _r10_term("zq_h6_open") + _r10_fld("zq_h6_open", "zq_open_tree", "zq_h6_open", "internal")
                  + _r10_fld("zq_h6_parent", "zq_open_tree", "parent", "restricted")
                  + [("zq_open_tree:ROOT", "zq_h6_open", "r"), ("zq_open_tree:A", "parent", "zq_open_tree:ROOT"),
                     ("zqtree:leaf", "parent", "zqtree:root")], AT5(13))
    e = "under(plan_code, zq_open_tree:ROOT)"
    r = getattr(sl, "_expr_parse", lambda _c, _e: None)(conn, e)
    check("NB63r14 H6: the parser gives the gate the trees under() walks (%s)" % (r or {}).get("trees"),
          r is not None and ("zq_open_tree", "zq_open_tree:ROOT") in r.get("trees", []))
    ks = sl.keyset(conn, e, "member", audience="internal")
    sl._drop_keyset(conn, ks)
    pid = sl.propose(conn, "mart:zq_open_mart", sl.P + "mart_scope", e, "steward", AT5(13))
    shown = sl._ref_shown(conn, pid, sl.P + "proposed_value", e, "internal")
    check("NB63r14 H6: keyset denies it at internal, and the pending scope is closed the same (%r; %r)" % (ks.get("status"), shown),
          "deny by default" in ks.get("status", "") and shown != e)
    check("NB63r14 H6: ... an open code tree's scope is still shown",
          sl._ref_shown(conn, pid, sl.P + "proposed_value", "under(plan_code, zqtree:root)", "internal") == "under(plan_code, zqtree:root)")


# NB63 round 15 (Antigravity R14-B1..B4 on b793c02): stored text, proposed attributes, hop trees, pending batches.
R15_Q = {"measures": ["paid_amount"], "dimensions": ["plan_code"], "audience": "internal"}


def _r15_shape_store(shape, n=2, attr=None, sens="restricted"):
    """The demo store with one attribute breaking a surface's shape, as Antigravity's R14-B1 setups: its field admitted
    first (a model row), then its data rows on their own (data rows don't retire a build). shape '*': `n` dated versions of
    one attribute on a claim; 'undated': one dated row on a claim; '~spans': `n` spans of one member attribute on its own
    dates."""
    conn = _r11_demo()
    kind, ent = ("member", "member:P008") if shape == "~spans" else ("hwclm", "hwclm:HW-0500006#1")
    a = attr or {"*": "zq_snt_attr_star", "undated": "zq_snt_attr_und", "~spans": "zq_snt_attr_sp"}[shape]
    sl.admit_rows(conn, "r15-shape-m", _r10_term(a) + _r10_fld(a, kind, a, sens), AT5(13))
    days = ["2024-%02d-01" % (m + 1) for m in range(n)]
    for i, d in enumerate(days if shape != "undated" else days[:1]):
        sl.admit_rows(conn, "r15-shape-d%d" % i, [(ent, a, "v%d" % i, d, None)], AT5(14 + i))
    return conn, ent, a


def _r15_reasons(conn, aud="internal"):
    r = sl.plan(conn, dict(R15_Q, audience=aud), record=False)
    return {x["surface"]: x.get("reason") or "" for x in r.get("alternatives", [])}


def t93_nb63r15_b1_shape_reasons_name_through_the_gate():
    """NB63 round 15, Antigravity R14-B1: _assumption_broken wrote the attribute, the entity and the count (or the span)
    into plan's alternatives reason as text, and _record_build stored the same text in sem_builds.shape_issue, which
    _snapshot_issue returned raw. A restricted attribute breaking a surface's shape was named at internal in all three
    shapes (kind.*, kind.undated, kind.~spans). The check now returns structured parts, the store keeps those parts (JSON),
    and the reason is written at read time for the reader's audience: an attribute it can't list is a placeholder, and
    then neither the entity nor the count nor the date is said, so a restricted count or span reads the same as none."""
    for shape in ("*", "undated", "~spans"):
        conn, ent, a = _r15_shape_store(shape)
        why = _r15_reasons(conn)
        said = [v for v in why.values() if v.startswith("shape changed")]
        leaked = _r13_leaked(_r9_text(why))
        check("NB63r15 B1: a restricted %s break names nothing restricted in plan's reasons at internal (%s)" % (shape, leaked), not leaked)
        check("NB63r15 B1: ... nor the entity, its count or its dates (%s)" % said,
              said and not any(ent in v or "2024-" in v or " has 2" in v for v in said))
        check("NB63r15 B1: ... the restricted audience reads the attribute",
              a in (sl._shape_text(conn, sl._assumption_broken(conn, "%s.%s" % (ent.split(":")[0], shape)), "restricted")
                    if hasattr(sl, "_shape_text") else ""))
        more, _e, _a = _r15_shape_store(shape, n=3)
        shape_why = lambda w: {kk: v for kk, v in w.items() if v.startswith("shape changed")}
        check("NB63r15 B1: ... and a restricted break of 3 reads as one of 2 (%s)" % shape, shape_why(_r15_reasons(more)) == shape_why(why))
    conn, ent, a = _r15_shape_store("*", attr="zq_open_brk", sens="internal")
    check("NB63r15 B1: an open break still names its attribute, entity and count at internal",
          any(a in v and ent in v and "has 2" in v for v in _r15_reasons(conn).values()))
    # the cached path: build_star records kind.undated at build time; _snapshot_issue reads it back for the audience
    conn, ent, a = _r15_shape_store("undated")
    rev = sl.build_star(conn, "hwclm", "member", "service_from", "member_key", AT5(20))
    sl.set_witness(conn, "surface:star", "passed", AT5(20), built_at=rev, applicable=sl.MIN_WITNESS)
    stored = conn.execute("SELECT shape_issue FROM sem_builds WHERE entity = 'surface:star'").fetchone()[0]
    try:
        parts = json.loads(stored)
    except (TypeError, ValueError):
        parts = None
    check("NB63r15 B1: sem_builds.shape_issue holds structured parts, never rendered text (%r)" % stored, isinstance(parts, dict))
    star = _r15_reasons(conn).get("surface:star", "")
    check("NB63r15 B1: the star's cached issue names nothing restricted at internal (%r)" % star,
          star.startswith("shape changed") and not _r13_leaked(star) and ent not in star)
    check("NB63r15 B1: ... and names it for the restricted audience",
          "audience" in sl._snapshot_issue.__code__.co_varnames
          and a in (sl._snapshot_issue(conn, {"entity": "surface:star", "built_at": str(rev)}, None, "restricted") or ""))


R15_B2 = [("field:plan_code", "zq_snt_attr"), ("field:plan_code", "zq_snt_fld"), ("field:plan_code", sl.P + "zq_snt_attr"),
          ("surface:tall", "zq_snt_attr"), ("mart:zq_open_mart", "zq_snt_attr"), ("flag:zq_open_f4", "zq_snt_attr"),
          ("term:plan_code", "zq_snt_attr"), ("note:claim_count-4", "zq_snt_attr")]


def t93_nb63r15_b2_a_proposed_attribute_is_a_gated_reference():
    """NB63 round 15, Antigravity R14-B2: audience-refs.csv read a proposal's proposed_attr as `none` (a word of the
    model's vocabulary, always listable), and nothing checked it on a model subject. A proposal of a restricted attribute
    or field name on an open field, surface, mart, flag, term or note showed the name at internal in trace, object_page and
    export_model, and so did a proposal that rewrites another proposal's proposed_attr (its value is read through
    proposed_attr). proposed_attr is now a reference (refers_to attr): an attribute of the subject's kind, shown on a model
    subject where that kind has it (MODEL_ATTRS) and on a data subject where the attribute gate passes on its kind."""
    conn = _r11_store()
    pids = [sl.propose(conn, s_, a, "benign_value", "steward", AT5(13)) for s_, a in R15_B2]
    for pid, (s_, a) in zip(pids, R15_B2):
        leaked = _r13_leaked(_r12_outputs(conn, [pid], "internal", attr=sl.P + "proposed_attr"))
        check("NB63r15 B2: a proposal of %r on %s names nothing restricted at internal (%s)" % (a, s_, leaked), not leaked)
    p_data = sl.propose(conn, "member:P001", "plan_code", "HMO-ADV", "steward", AT5(13))
    p_model = sl.propose(conn, "field:plan_code", sl.P + "label", "Plan", "steward", AT5(13))
    q_data = sl.propose(conn, p_data, sl.P + "proposed_attr", "zq_snt_attr", "steward", AT5(13))
    q_model = sl.propose(conn, p_model, sl.P + "proposed_attr", "zq_snt_fld", "steward", AT5(13))
    for q in (q_data, q_model):
        leaked = _r13_leaked(_r12_outputs(conn, [q], "internal"))
        check("NB63r15 B2: a proposal rewriting another's proposed_attr names nothing restricted at internal (%s)" % leaked, not leaked)
    check("NB63r15 B2: ... the restricted audience reads them", "zq_snt_attr" in _r12_outputs(conn, pids[:1], "restricted", attr=sl.P + "proposed_attr"))
    shown = lambda pid, v: sl._ref_shown(conn, pid, sl.P + "proposed_attr", v, "internal")
    check("NB63r15 B2: an open subject's own attribute is still shown (a field's label, a member's plan_code)",
          shown(p_model, sl.P + "label") == sl.P + "label" and shown(p_data, "plan_code") == "plan_code")
    check("NB63r15 B2: ... and a proposal of an open proposal's proposed_attr shows an open one",
          sl._ref_shown(conn, q_data, sl.P + "proposed_value", "plan_code", "internal") == "plan_code")
    check("NB63r15 B2: proposed_attr is a reference row (refers_to attr)", sl.AUDIENCE_REFS.get(("proposal", "proposed_attr")) == "attr")


R15_B3 = ("via(~member_key{under(claim_form, zq_open_tree:ROOT)})", "via(~member_key{via(member_key{under(plan_code, zq_open_tree:ROOT)})})",
          "count_via(~member_key{under(claim_form, zq_open_tree:ROOT)}) >= 1")


def t93_nb63r15_b3_hop_filters_carry_their_trees():
    """NB63 round 15, Antigravity R14-B3: round 14's H6 fix had the parser give the gate each (tree, node) under() walks,
    but a hop filter's own parse (hop_filter with _parse_only) kept its names and dropped its trees. An under() inside a
    via() or count_via() filter, nested or not, reached _ref_shown with no tree, so a pending scope keyset() denies was
    shown whole at internal on _ref_shown, object_page and export_model. Every nested parse now carries its trees up."""
    conn = _r12_trees()
    sl.admit_rows(conn, "r15-h6", _r10_term("zq_h6_open") + _r10_fld("zq_h6_open", "zq_open_tree", "zq_h6_open", "internal")
                  + _r10_fld("zq_h6_parent", "zq_open_tree", "parent", "restricted")
                  + [("zq_open_tree:ROOT", "zq_h6_open", "r"), ("zq_open_tree:A", "parent", "zq_open_tree:ROOT")], AT5(13))
    for e in R15_B3:
        r = sl._expr_parse(conn, e)
        check("NB63r15 B3: the parser gives the trees a hop filter walks (%r: %s)" % (e, (r or {}).get("trees")),
              r is not None and any(root == "zq_open_tree:ROOT" for _t, root in r["trees"]))
        ks = sl.keyset(conn, e, "member", audience="internal")
        sl._drop_keyset(conn, ks)
        pid = sl.propose(conn, "mart:zq_open_mart", sl.P + "mart_scope", e, "steward", AT5(13))
        shown = sl._ref_shown(conn, pid, sl.P + "proposed_value", e, "internal")
        out = _r12_outputs(conn, [pid], "internal")
        check("NB63r15 B3: keyset denies %r at internal and the pending scope is closed the same (%r; %r)" % (e, ks.get("status"), shown),
              "deny by default" in ks.get("status", "") and shown != e and e not in out)


def t93_nb63r15_b4_a_pending_batch_gates_by_every_gate_attribute():
    """NB63 round 15, Antigravity R14-B4: _pending_row_readable read a flag's pending gate rows through FLAG_GATE
    (sensitivity, kind, fields) and left out flag_keys. One pending batch on an open flag holding a restricted kind's key and
    a new label hid the key row and showed the label at internal on object_page and trace. The pending gate now reads every
    attribute kernel/rows/entity-gate-attrs.csv says gates the entity's kind, each value as its own reading."""
    conn = _r11_store()
    O = "flag:zq_open_f4"
    sl.admit_rows(conn, "r15-b4", [(O, "flag_keys", '["zq_secret_vault2:V2"]'), (O, "flag_label", "SECRET_PENDING_LABEL_FOR_VAULT2")],
                  AT5(13), policy={"name": "prop-only", "auto_approve": ()})
    page, tr = sl.object_page(conn, O, "internal"), _r9_text(sl.trace(conn, O, sl.P + "flag_label", audience="internal"))
    check("NB63r15 B4: a pending label beside a pending restricted key is withheld at internal (page %s, trace %s)"
          % ("SECRET_PENDING" in page, "SECRET_PENDING" in tr), "SECRET_PENDING" not in page and "SECRET_PENDING" not in tr)
    check("NB63r15 B4: ... and the flag itself stays listable (its approved keys are open)", sl._listable(conn, O, "internal"))
    conn = _r11_store()
    sl.admit_rows(conn, "r15-b4o", [(O, "flag_keys", '["member:P002"]'), (O, "flag_label", "OPEN_PENDING_LABEL")],
                  AT5(13), policy={"name": "prop-only", "auto_approve": ()})
    check("NB63r15 B4: ... a pending label beside an open pending key is shown", "OPEN_PENDING_LABEL" in sl.object_page(conn, O, "internal"))


# The gated kinds' open entities in the round-11 store (an open note and dimval are added), each gate attribute's
# restricted value, and a display attribute to carry a pending payload beside it.
R15_PENDING_OPEN = {"field": "field:plan_code", "note": "note:zq_r15_note", "proposal": None, "dimval": "dimval:zq_r15_dv",
                    "mart": "mart:zq_open_mart", "flag": "flag:zq_open_f4", "edge": "edge:join-hwclm-member", "surface": "surface:tall",
                    # a flag kind is read through a flag field that names an attribute (not a field): service_from on hwclm
                    ("flag", "flag_kind"): "flag:zq_r15_attr_flag"}
R15_PENDING_CLOSED = {("field", "sensitivity"): "restricted", ("note", "subject"): "field:zq_snt_fld",
                      ("note", "proposed_attr"): "zq_snt_attr", ("proposal", "subject"): "field:zq_snt_fld",
                      ("proposal", "proposed_attr"): "zq_snt_attr", ("dimval", "dim_field"): "zq_snt_fld",
                      ("mart", "mart_fields"): "zq_snt_fld", ("mart", "mart_scope"): "zq_snt_attr = 'x'",
                      ("mart", "mart_scope_kind"): "zq_secret_vault2", ("flag", "flag_sensitivity"): "restricted",
                      ("flag", "flag_kind"): "zq_secret_vault2", ("flag", "flag_fields"): "zq_snt_fld",
                      ("flag", "flag_keys"): '["zq_secret_vault2:V2"]', ("edge", "from"): "field:zq_snt_fld",
                      ("edge", "to"): "field:zq_snt_fld", ("edge", "join_from"): "zq_snt_attr", ("edge", "cardinality"): "one_to_many",
                      ("surface", "covers_kinds"): "zq_secret_vault2", ("surface", "covers"): "zq_snt_attr"}
R15_PENDING_DISPLAY = {"field": "label", "note": "note_text", "proposal": "proposed_by", "dimval": "label", "mart": "mart_subject",
                       "flag": "flag_label", "edge": "rule", "surface": "tier"}


def _r15_pending_store():
    conn = _r11_store()
    sl.admit_rows(conn, "r15-open", [("note:zq_r15_note", "subject", "member:P001"), ("note:zq_r15_note", "proposed_attr", "plan_code"),
                                     ("note:zq_r15_note", "note_kind", "caveat"), ("note:zq_r15_note", "note_text", "open"),
                                     ("dimval:zq_r15_dv", "dim_field", "plan_code"), ("dimval:zq_r15_dv", "dim_value", "HMO-ADV"),
                                     ("dimval:zq_r15_dv", "label", "open"),
                                     ("flag:zq_r15_attr_flag", "flag_label", "L"), ("flag:zq_r15_attr_flag", "flag_kind", "hwclm"),
                                     ("flag:zq_r15_attr_flag", "flag_fields", "service_from"),
                                     ("flag:zq_r15_attr_flag", "flag_keys", "hwclm:HW-0500006#1"),
                                     ("flag:zq_r15_attr_flag", "flag_sensitivity", "internal")], AT5(13))
    return conn


def t93_nb63r15_property_a_pending_batch_never_shows_past_its_strictest_gate():
    """NB63 round 15 (property, R14-B4's class): for every entity kind kernel/rows/entity-gate-attrs.csv gates, and every
    attribute its rows say gate it, one pending batch on an open entity of that kind holds the attribute's restricted value
    and a payload on a display attribute. The payload is never shown at internal (object_page, trace), and an open entity
    stays listable through its approved rows. The rows are the gate's: GATE_ATTRS and FLAG_GATE are built from them, and
    each attribute the gate functions read is a row (the structural half)."""
    rows = sl._entity_gate_rows() if hasattr(sl, "_entity_gate_rows") else []
    pairs = [(r["kind"], r["attr"]) for r in rows]
    check("NB63r15 pending: entity-gate-attrs.csv names every gate attribute this test feeds (%s missing)"
          % sorted(set(R15_PENDING_CLOSED) - set(pairs)), pairs and set(R15_PENDING_CLOSED) <= set(pairs))
    check("NB63r15 pending: ... and this test feeds every row (%s unfed)" % sorted(set(pairs) - set(R15_PENDING_CLOSED)),
          set(pairs) <= set(R15_PENDING_CLOSED))
    bad = []
    for (kd, a), v in sorted(R15_PENDING_CLOSED.items()):
        conn = _r15_pending_store()
        ent = R15_PENDING_OPEN.get((kd, a)) or R15_PENDING_OPEN[kd] or sl.propose(conn, "member:P001", "plan_code", "HMO-ADV", "steward", AT5(13))
        if not sl._listable(conn, ent, "internal"):
            bad.append("%s.%s: setup: the open %s isn't listable before the pending batch" % (kd, a, ent))
            continue
        disp = R15_PENDING_DISPLAY[kd]
        secret = "ZQSECRET_%s_%s" % (kd.upper(), a.upper())
        sl.admit_rows(conn, "r15-pend", [(ent, a, v), (ent, disp, secret)], AT5(14), policy={"name": "prop-only", "auto_approve": ()})
        out = _r9_text([sl.object_page(conn, ent, "internal"), sl.trace(conn, ent, sl.P + disp, audience="internal"),
                        sl.trace(conn, ent, disp, audience="internal")])
        if secret in out:
            bad.append("%s.%s: a pending %s beside a restricted %s is shown at internal" % (kd, a, disp, a))
    for b in bad:
        print("  pending:", b)
    check("NB63r15 pending: every kind x gate attribute: a pending payload passes the strictest gate (%d of %d shown)"
          % (len(bad), len(R15_PENDING_CLOSED)), not bad)
    if rows:
        built = {}
        for r in rows:
            if r["gate"] == "entity":
                built.setdefault(r["kind"], []).append(r["attr"])
        check("NB63r15 pending: GATE_ATTRS and FLAG_GATE are the rows'",
              {kd: tuple(v) for kd, v in built.items()} == sl.GATE_ATTRS
              and tuple(r["attr"] for r in rows if r["gate"] == "flag") == sl.FLAG_GATE)
    # the structural half: every attribute a gate reads off its entity's rows is a row
    import ast
    import inspect
    reads = {}
    for fn, kd in ((sl._gate_reading, None), (sl._flag_reading, "flag"), (sl._flag_readable, "flag"), (sl._listable, "edge"),
                   (sl._surface_listable, "surface")):
        tree = ast.parse(inspect.getsource(getattr(fn, "__wrapped__", fn)).lstrip())
        if kd == "edge":   # _listable's edge branch: the rows an edge's own gate reads
            tree = next(n for n in ast.walk(tree) if isinstance(n, ast.If) and "edge" in ast.dump(n.test) and "Compare" in ast.dump(n.test))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "get" and node.args:
                x = node.args[0]
                name = x.value if isinstance(x, ast.Constant) else x.right.value if isinstance(x, ast.BinOp) and isinstance(x.right, ast.Constant) else None
                owner = getattr(node.func.value, "id", "")
                if isinstance(name, str) and owner in ("by_attr", "frows"):
                    reads.setdefault(kd or "metadata", set()).add(name)
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add) and getattr(node.left, "id", None) == "P" \
                    and isinstance(node.right, ast.Constant) and kd in ("flag", "surface", "edge"):
                reads.setdefault(kd, set()).add(node.right.value)
    have = {(r["kind"], r["attr"]) for r in rows}
    missing = sorted("%s.%s" % (kd, a) for kd, names in reads.items() for a in names
                     if not any(a == ha and (kd == hk or kd == "metadata") for hk, ha in have))
    check("NB63r15 pending: every attribute a gate function reads is a row of entity-gate-attrs.csv (%s)" % missing, not missing)


def _r15_written_text(src):
    """Every value the semantic layer writes to a table as rendered text: a sentence (a template with a space) made by
    '%', format() or an f-string, or a name bound to one or to the call of a function that returns one, bound into an
    INSERT, REPLACE or UPDATE, an admit_rows row, or a kernel receipt. Returns (function, table, line)."""
    import ast
    import re
    tree = ast.parse(src)
    def sentence(n):
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mod) and isinstance(n.left, ast.Constant) and isinstance(n.left.value, str):
            return " " in n.left.value
        if isinstance(n, ast.JoinedStr):
            return any(isinstance(v, ast.Constant) and " " in str(v.value) for v in n.values)
        if isinstance(n, ast.Call) and getattr(n.func, "attr", None) == "format" and isinstance(n.func.value, ast.Constant):
            return " " in str(n.func.value.value)
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            return any(isinstance(x, ast.Constant) and isinstance(x.value, str) and " " in x.value for x in (n.left, n.right))
        return False
    renders = set()
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef):
            for node in ast.walk(fn):
                if isinstance(node, ast.Return) and node.value is not None and sentence(node.value):
                    renders.add(fn.name)
    def rendered(n, bound):
        for x in ast.walk(n):
            if sentence(x) or (isinstance(x, ast.Name) and x.id in bound) or (isinstance(x, ast.Call) and getattr(x.func, "id", None) in renders):
                return True
        return False
    out = []
    funcs = [f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef)]
    for fn in funcs:
        bound = set()
        for node in ast.walk(fn):
            if isinstance(node, ast.Assign) and rendered(node.value, bound):
                bound.update(t.id for t in node.targets if isinstance(t, ast.Name))
        for node in ast.walk(fn):
            if not isinstance(node, ast.Call):
                continue
            f, args = node.func, node.args
            name = getattr(f, "attr", None) or getattr(f, "id", None)
            table = vals = None
            if name in ("execute", "executemany") and len(args) > 1:
                sql = args[0].value if isinstance(args[0], ast.Constant) else args[0].left.value if isinstance(args[0], ast.BinOp) and isinstance(args[0].left, ast.Constant) else ""
                m = re.match(r"\s*(?:INSERT(?: OR \w+)? INTO|REPLACE INTO|UPDATE)\s+([A-Za-z_]\w*|%s)", sql or "")
                if m:
                    table, vals = m.group(1), args[1:]
            elif name == "admit_rows" and len(args) > 2:
                table, vals = "store", args[2:3]
            elif name == "_receipts" and len(args) > 2:
                table, vals = "receipts", args[2:3]
            if table and any(rendered(v, bound) for v in vals):
                out.append((fn.name, table, node.lineno))
    return out


def t93_nb63r15_stored_text_is_structured_or_read_through_the_gate():
    """NB63 round 15 (structural, R14-B1's class): sem_builds.shape_issue held a sentence with an attribute and an entity
    in it, written once at build time and read back raw as an audience output. No table the semantic layer writes holds
    text rendered with names unless kernel/rows/stored-text.csv names the write and every read of it passes the gate its
    audience-sources.csv row gives (a receipt's detail: the batch gate). A new write of rendered text fails here until it is
    stored as parts or classified; a row that matches no write fails as stale."""
    import csv
    import os
    here = os.path.dirname(os.path.abspath(sl.__file__))
    path = os.path.join(here, "rows", "stored-text.csv")
    rows = list(csv.DictReader(open(path, encoding="utf-8"))) if os.path.exists(path) else []
    with open(os.path.join(here, "rows", "audience-sources.csv"), encoding="utf-8") as f:
        sources = {r["source"]: r for r in csv.DictReader(f)}
    found = []
    for p_, prefix in ((sl.__file__, ""), (os.path.join(here, "..", "modules", "ossie", "ossie_bridge.py"), "ossie_bridge.")):
        found += [(prefix + fn, t, ln) for fn, t, ln in _r15_written_text(open(p_, encoding="utf-8").read())]
    allowed = {(r["function"], r["table"]) for r in rows}
    loose = sorted("%s writes rendered text to %s (line %d)" % x for x in found if (x[0], x[1]) not in allowed)
    stale = sorted("%s -> %s" % a for a in allowed - {(fn, t) for fn, t, _ln in found})
    ungated = sorted("%s -> %s (read as %r)" % (r["function"], r["table"], r["read_through"]) for r in rows
                     if r["read_through"] not in sources or sources[r["read_through"]]["gate"] in ("open", "closed"))
    for b in loose + stale + ungated:
        print("  stored text:", b)
    check("NB63r15 stored text: no write of rendered text the rows don't name (%d)" % len(loose), not loose)
    check("NB63r15 stored text: ... no row naming a write that isn't there (%d)" % len(stale), not stale)
    check("NB63r15 stored text: ... and every one is read through a gate (%d)" % len(ungated), not ungated)
    conn, _ent, _a = _r15_shape_store("undated")
    sl.build_star(conn, "hwclm", "member", "service_from", "member_key", AT5(20))
    bad = []
    for (v,) in conn.execute("SELECT shape_issue FROM sem_builds WHERE shape_issue IS NOT NULL"):
        try:
            json.loads(v)
        except ValueError:
            bad.append(v)
    check("NB63r15 stored text: every stored shape issue is parts, not a sentence (%s)" % bad[:2], not bad)


def t93_nb63r15_notes_edge_attributes_and_empty_slots():
    """NB63 round 15, Antigravity's R14 notes: sem-term-kinds.csv left out an edge's own kernel attributes (kind, rule),
    so a proposal of an open edge's rule was closed at internal; and an empty slot in a document's sql_object stayed empty
    through _ref_one, a five-part spec with a part missing. The kernel's edge attributes are rows of the model now, and an
    empty slot is no reading of its slot (closed below the widest audience)."""
    conn = _r11_store()
    p = sl.propose(conn, "edge:join-hwclm-member", "rule", "updated join rule", "steward", AT5(13))
    check("NB63r15 notes: a proposal of an open edge's rule is shown at internal",
          sl._ref_shown(conn, p, sl.P + "proposed_value", "updated join rule", "internal") == "updated join rule")
    check("NB63r15 notes: ... MODEL_ATTRS gives edge its kind and rule", {"kind", "rule"} <= set(sl.MODEL_ATTRS.get("edge", ())))
    for v in ("sd_hwclm||plan_code|plan_code|plan_code", "sd_hwclm|hwclm||plan_code|plan_code", "sd_hwclm|hwclm|plan_code|plan_code|"):
        got = sl._ref_shown(conn, "surface:documents", sl.P + "sql_object", v, "internal")
        check("NB63r15 notes: a document spec with an empty slot is closed at internal (%r -> %r)" % (v, got), got != v)


# ---------------------------------------------------------------- NB63 round 16 (Antigravity R15-B1..B4 and its notes on 984e42b)
R16_NOTE_SUBJECTS = ("field:plan_code", "surface:tall", "mart:zq_open_mart", "flag:zq_open_f4", "term:plan_code", "edge:join-hwclm-member")


def t94_nb63r16_b1_a_notes_proposed_attr_is_a_gated_reference():
    """NB63 round 16, Antigravity R15-B1: entity-gate-attrs.csv and GATE_ATTRS read a note's proposed_attr, but
    audience-refs.csv had a row for a proposal's proposed_attr only, so a note's was shown as written. A note about any open
    model subject (a field, surface, mart, flag, term or edge) whose proposed_attr names a restricted attribute showed the
    name at internal on object_page and trace, and in Ossie's layer_rows and export. A note's proposed_attr is now the
    same reference (refers_to attr) as a proposal's."""
    ob = _r10_ob()
    conn = _r11_store()
    notes = []
    for subj in R16_NOTE_SUBJECTS:
        n = "note:zq_r16_" + subj.split(":", 1)[0]
        sl.admit_rows(conn, "r16-b1-" + n, [(n, "subject", subj), (n, "proposed_attr", "zq_snt_attr"), (n, "note_kind", "caveat"),
                                             (n, "note_text", "t")], AT5(13))
        notes.append(n)
        leaked = _r13_leaked(_r12_outputs(conn, [n], "internal", attr=sl.P + "proposed_attr", export=False))
        check("NB63r16 B1: a note on %s with a restricted proposed_attr names nothing restricted at internal (%s)" % (subj, leaked), not leaked)
    rows = ob.layer_rows(conn, "internal")[0]
    leaked = _r13_leaked(_r9_text(rows) + _r9_text(ob.export(conn, K10, audience="internal")))
    check("NB63r16 B1: ... nor in Ossie's layer_rows and export at internal (%s)" % leaked, not leaked)
    check("NB63r16 B1: ... the restricted audience reads it",
          "zq_snt_attr" in _r12_outputs(conn, notes[:1], "restricted", attr=sl.P + "proposed_attr", export=False))
    n = "note:zq_r16_open"
    sl.admit_rows(conn, "r16-b1-open", [(n, "subject", "member:P001"), (n, "proposed_attr", "plan_code"), (n, "note_kind", "caveat"),
                                        (n, "note_text", "t")], AT5(14))
    check("NB63r16 B1: ... and an open attribute of a data subject is still shown",
          sl._ref_shown(conn, n, sl.P + "proposed_attr", "plan_code", "internal") == "plan_code")
    check("NB63r16 B1: a note's proposed_attr is a reference row (refers_to attr)", sl.AUDIENCE_REFS.get(("note", "proposed_attr")) == "attr")


def _r16_flag_store():
    """The round-11 store with an attribute two fields read on two kinds (zq_shared_x: open on member, restricted on hwclm)
    and an attribute only a member field reads (zq_mem_only_attr, its field named apart from it), as Antigravity's R15-B2."""
    conn = _r11_store()
    sl.admit_rows(conn, "r16-flag", _r10_term("zq_shared_x") + _r10_fld("zq_mem_shared", "member", "zq_shared_x", "internal")
                  + _r10_fld("zq_clm_shared", "hwclm", "zq_shared_x", "restricted")
                  + _r10_term("zq_mem_only_attr") + _r10_fld("zq_mem_only_f", "member", "zq_mem_only_attr", "internal"), AT5(13))
    return conn


R16_B2 = (("hwclm", "zq_shared_x", "H2B_SECRET_SHARED_LABEL"), ("zq_secret_vault2", "zq_mem_only_attr", "H2A_SECRET_CROSS_ATTR_LABEL"))


def t94_nb63r16_b2_a_pending_flag_batch_is_read_as_the_flag_after_it():
    """NB63 round 16, Antigravity R15-B2: the pending gate read a flag's gate rows one at a time, each pending value beside
    the approved values of the others. One pending batch setting flag_kind and flag_fields together, each open beside the
    approved other (hwclm beside plan_code, zq_shared_x beside member), but restricted together (zq_shared_x on hwclm, or a
    member-only attribute on a kind no field reads it on), showed its pending label at internal on object_page and trace.
    The pending gate now reads the flag's gate rows together: every value each ever held, in every combination."""
    O = "flag:zq_open_f4"
    for kind, flds, label in R16_B2:
        conn = _r16_flag_store()
        sl.admit_rows(conn, "r16-b2", [(O, "flag_kind", kind), (O, "flag_fields", flds), (O, "flag_label", label)], AT5(14),
                      policy={"name": "prop-only", "auto_approve": ()})
        out = _r9_text([sl.object_page(conn, O, "internal"), sl.trace(conn, O, sl.P + "flag_label", audience="internal"),
                        sl.trace(conn, O, sl.P + "flag_kind", audience="internal")])
        leaked = [x for x in (label, "zq_secret_vault2") if x in out]
        check("NB63r16 B2: a pending batch of flag_kind %s with flag_fields %s shows nothing of it at internal (%s)" % (kind, flds, leaked),
              not leaked)
        check("NB63r16 B2: ... the flag stays listable through its approved rows", sl._listable(conn, O, "internal"))
        # the restricted audience reads zq_shared_x on hwclm; no field reads zq_mem_only_attr on zq_secret_vault2, which
        # is denied to every audience (deny by default)
        check("NB63r16 B2: ... the restricted audience reads the label where a field reads it on that kind (%s)" % kind,
              (label in sl.object_page(conn, O, "restricted")) == (kind == "hwclm"))
    conn = _r16_flag_store()
    sl.admit_rows(conn, "r16-b2o", [(O, "flag_kind", "member"), (O, "flag_fields", "zq_shared_x"), (O, "flag_label", "OPEN_JOINT_LABEL")],
                  AT5(14), policy={"name": "prop-only", "auto_approve": ()})
    check("NB63r16 B2: a pending batch open together (zq_shared_x on member) is shown", "OPEN_JOINT_LABEL" in sl.object_page(conn, O, "internal"))


def _r16_plan(conn, aud="internal"):
    """plan's answer as text, less its receipt id and hash (new for every call, whatever the store holds)."""
    r = sl.plan(conn, dict(R15_Q, audience=aud), record=False)
    return json.dumps({kk: v for kk, v in r.items() if kk not in ("receipt", "receipt_hash")}, sort_keys=True, default=str)


def _r16_admit_each(conn, tag, rows, at=14):
    """Each row in its own batch, one learned_at apart, as _r15_shape_store admits data rows."""
    for i, r in enumerate(rows):
        sl.admit_rows(conn, "%s-%d" % (tag, i), [r], AT5(at + i))


def _r16_spans_store(where):
    """H3a: member:P999 holds plan_code and zip3 over the same two spans (open, its shape whole); one span of the
    restricted zq_snt_attr_sp then goes on `where` (P999: the open attributes are the odd ones; P008: equal span counts)."""
    conn = _r11_demo()
    sl.admit_rows(conn, "r16-sp-m", _r10_term("zq_snt_attr_sp") + _r10_fld("zq_snt_attr_sp", "member", "zq_snt_attr_sp", "restricted"), AT5(13))
    _r16_admit_each(conn, "r16-sp-o", [("member:P999", a, v, f, t) for a in ("plan_code", "zip3")
                                       for v, f, t in (("A1", "2024-01-01", "2024-06-30"), ("A2", "2024-07-01", None))])
    _r16_admit_each(conn, "r16-sp-r", [(where, "zq_snt_attr_sp", "v0", "2024-03-01", None)], at=20)
    return conn


def _r16_cross_store(attr, n=2, ent="hwclm:HW-0500006#1"):
    """H3d/H3e: `n` dated values on a claim of an attribute the audience can't read on hwclm, whose term is listable:
    zq_unmapped_term (a term, no field) or zq_mem_only (an open field reads it on member only)."""
    conn = _r11_demo()
    rows = _r10_term(attr) + (_r10_fld(attr, "member", attr, "internal") if attr == "zq_mem_only" else [])
    sl.admit_rows(conn, "r16-x-m", rows, AT5(13))
    _r16_admit_each(conn, "r16-x-d", [(ent, attr, "v%d" % i, "2024-%02d-01" % (i + 1), None) for i in range(n)])
    return conn


def t94_nb63r16_b3_shape_breaks_name_nothing_the_audience_cant_read():
    """NB63 round 16, Antigravity R15-B3: round 15 worded a shape break through _named on the odd attributes and the entity
    only. A ~spans break with equal span counts has no odd attribute, and one where a restricted attribute has fewer spans
    than the open ones has only open odd attributes: both named the entity, and the second the open attributes, at
    internal. A '*' break on an attribute whose term is listable but that the audience can't read on that kind (an
    unmapped term; one an open field reads on another kind) named it, its entity and its count. Below the widest audience
    a break is now worded from the attributes the audience reads on the kind (_readable) alone; with no such break it is one
    fixed sentence for the kind and shape. A restricted kind is not named either, and a stored break with no attributes
    reads as the fixed sentence (Antigravity's note: it raised IndexError)."""
    for where, what in (("member:P008", "equal span counts"), ("member:P999", "a restricted attribute with fewer spans")):
        conn = _r16_spans_store(where)
        said = [v for v in _r15_reasons(conn).values() if v.startswith("shape changed")]
        bad = [v for v in said if "P999" in v or "P008" in v or "plan_code" in v or "zip3" in v or _r13_leaked(v)]
        check("NB63r16 B3: a ~spans break by %s names no entity or attribute at internal (%s)" % (what, bad), said and not bad)
    for attr in ("zq_unmapped_term", "zq_mem_only"):
        conn = _r16_cross_store(attr)
        check("NB63r16 B3: setup: %s is not readable on hwclm, and its term is listable" % attr,
              not sl._readable(conn, attr, "hwclm", "internal") and sl._listable(conn, "term:" + attr, "internal"))
        said = [v for v in _r15_reasons(conn).values() if v.startswith("shape changed")]
        bad = [v for v in said if attr in v or "HW-0500006" in v or " has 2" in v]
        check("NB63r16 B3: a '*' break of %s names nothing at internal (%s)" % (attr, bad), said and not bad)
        check("NB63r16 B3: ... the widest audience reads it",
              attr in sl._shape_text(conn, sl._assumption_broken(conn, "hwclm.*"), "restricted"))
    conn = _r11_store()
    broken = {"kind": "zq_secret_vault2", "shape": "*", "entity": "zq_secret_vault2:V2", "attrs": ["zq_v2_attr"], "count": 2}
    text = sl._shape_text(conn, broken, "internal")
    check("NB63r16 B3: a break on a kind the audience reads nothing of doesn't name the kind (%r)" % text, "zq_secret_vault2" not in text)
    for shape in sl.SHAPES:
        for aud in ("internal", "restricted"):
            try:
                text = sl._shape_text(conn, {"kind": "hwclm", "shape": shape, "entity": "hwclm:HW-0500006#1", "attrs": [], "count": 2}, aud)
            except Exception as exc:   # Antigravity's note: attrs[0] on an empty list
                text = "raised %r" % exc
            check("NB63r16 B3 note: a stored %s break with no attributes is worded at %s (%r)" % (shape, aud, text),
                  not text.startswith("raised") and "HW-0500006" not in text)


R16_B4 = ("zq_secret_vault2.*", "zq_snt_fld.*", "zq_snt_attr.undated")


def t94_nb63r16_b4_a_surfaces_assumes_is_a_gated_reference():
    """NB63 round 16, Antigravity R15-B4: a surface's assumes holds shape tokens, 'pre_summed' or '<kind>.<shape>', which
    _assumption_broken reads by kind, but audience-refs.csv had no row for it, so a proposal of assumes on an open surface
    showed a restricted kind's, field's or attribute's name at internal in object_page, trace and export_model. assumes is
    a reference now (refers_to shape): shown whole where every token is 'pre_summed' or a shape on a data kind the audience
    reads (the surface gate's reading of a kind), else one placeholder."""
    conn = _r11_store()
    pids = [sl.propose(conn, "surface:tall", sl.P + "assumes", v, "steward", AT5(13)) for v in R16_B4]
    for pid, v in zip(pids, R16_B4):
        leaked = _r13_leaked(_r12_outputs(conn, [pid], "internal"))
        check("NB63r16 B4: a proposal of assumes %r on an open surface names nothing restricted at internal (%s)" % (v, leaked), not leaked)
    check("NB63r16 B4: ... the restricted audience reads them", "zq_snt_fld" in _r12_outputs(conn, pids, "restricted"))
    open_v = "hwclm.*|member.~spans"
    p = sl.propose(conn, "surface:tall", sl.P + "assumes", open_v, "steward", AT5(13))
    check("NB63r16 B4: an open shape is still shown", sl._ref_shown(conn, p, sl.P + "proposed_value", open_v, "internal") == open_v
          and sl._ref_shown(conn, "surface:star", sl.P + "assumes", "pre_summed", "internal") == "pre_summed")
    check("NB63r16 B4: assumes is a reference row", sl.AUDIENCE_REFS.get(("surface", "assumes")) not in (None, "none"))
    rows = [r for r in sl.OUTPUT_SHAPE.get("export_model", []) if r["path"] == "surfaces[*].assumes"]
    check("NB63r16 B4: ... and export_model's surfaces[*].assumes is a ref position", rows and all(r["as"] == "ref" for r in rows))


R16_FIXED_TYPES = ("code", "integer", "decimal")


def t94_nb63r16_class_gate_and_model_attributes_have_reference_rows():
    """NB63 round 16 (class, R15-B1 and R15-B4): audience-refs.csv was a list of the attributes someone thought of, and the
    two leaks of round 15 were attributes it left out: a note's proposed_attr (a gate attribute) and a surface's assumes
    (a model attribute the code reads by kind). Every attribute a gate reads (entity-gate-attrs.csv, GATE_ATTRS) and every
    attribute of a model kind (MODEL_ATTRS) that can hold a reference or an expression now has a row, a reference kind or
    `none` with its reason. An attribute can't hold one when the dictionary types it as a fixed code or a number (the
    gate holds any other value); every other attribute can, a gate attribute always."""
    rows = sl._audience_ref_rows()
    decided = {(r["kind"], r["attr"]): r for r in rows}
    types = {a: t for a, (_m, t, _al) in sl.SEM_TERMS.items()}
    need = {}
    for r in sl._entity_gate_rows():
        need.setdefault((r["kind"], r["attr"]), "entity-gate-attrs.csv")
    for kd, attrs in sl.GATE_ATTRS.items():
        for a in attrs:
            need.setdefault((kd, a), "GATE_ATTRS")
    for kd, attrs in sl.MODEL_ATTRS.items():
        for a in attrs:
            if types.get(a) not in R16_FIXED_TYPES:
                need.setdefault((kd, a), "MODEL_ATTRS (%s)" % (types.get(a) or "no dictionary type"))
    missing = sorted("%s.%s (%s)" % (kd, a, why) for (kd, a), why in need.items() if (kd, a) not in decided)
    for m in missing:
        print("  refs row missing:", m)
    check("NB63r16 class: every gate attribute and every model attribute that can hold a reference has a row (%d missing)" % len(missing),
          not missing)
    undecided = sorted("%s.%s" % kk for kk, r in decided.items() if r["refers_to"] not in sl.REF_KINDS or not r["why"].strip())
    check("NB63r16 class: ... each row a reference kind the gate knows, or none, with a reason (%s)" % undecided, not undecided)
    check("NB63r16 class: ... the reader of this test finds a missing row", ("note", "proposed_attr") in need and ("surface", "assumes") in need)


def _r16_pair_store():
    """_r15_pending_store and _r16_flag_store's fields together: the open entity of every gated kind."""
    conn = _r15_pending_store()
    sl.admit_rows(conn, "r16-pair", _r10_term("zq_shared_x") + _r10_fld("zq_mem_shared", "member", "zq_shared_x", "internal")
                  + _r10_fld("zq_clm_shared", "hwclm", "zq_shared_x", "restricted")
                  + _r10_term("zq_mem_only_attr") + _r10_fld("zq_mem_only_f", "member", "zq_mem_only_attr", "internal"), AT5(13))
    return conn


# Each gate attribute's values for the pair property: an open one, the restricted one round 15 feeds (R15_PENDING_CLOSED),
# and one that is open beside the entity's approved rows but not beside another pending value (a joint trap)
R16_PAIR_VALUES = {
    ("note", "subject"): ("member:P002", "hwclm:HW-0500006#1"), ("note", "proposed_attr"): ("zip3", "claim_form"),
    ("proposal", "subject"): ("member:P002", "hwclm:HW-0500006#1"), ("proposal", "proposed_attr"): ("zip3", "claim_form"),
    ("mart", "mart_fields"): ("paid_amount", "plan_code"), ("mart", "mart_scope"): ("plan_code = PPO", "claim_form = PROF"),
    ("mart", "mart_scope_kind"): ("member", "hwclm"),
    ("flag", "flag_sensitivity"): ("public", "internal"), ("flag", "flag_kind"): ("member", "hwclm"),
    ("flag", "flag_fields"): ("plan_code", "zq_shared_x"), ("flag", "flag_keys"): ("member:P002", "hwclm:HW-0500006#1"),
    ("edge", "from"): ("kind:hwclm", "kind:member"), ("edge", "to"): ("kind:member", "kind:hwclm"),
    ("edge", "join_from"): ("member_key", "plan_code"), ("edge", "cardinality"): ("many_to_one", "one_to_one"),
    ("surface", "covers_kinds"): ("member", "*"), ("surface", "covers"): ("plan_code", "*"),
}


def t94_nb63r16_property_a_pending_batch_is_judged_as_the_entity_after_it():
    """NB63 round 16 (property, R15-B2's class; extends round 15's pending property to batches of two gate attributes):
    for every kind and every pair of its gate attributes (entity-gate-attrs.csv), one pending batch sets both, from each
    attribute's open, restricted and joint-trap values, with a payload on a display attribute. Where the entity, with the
    batch approved, is not listable at internal, the pending payload is never shown at internal (object_page, trace). The
    oracle is the entity after the batch: the same store with the batch approved."""
    import itertools as it
    rows = sl._entity_gate_rows()
    by_kind = {}
    for r in rows:
        by_kind.setdefault(r["kind"], []).append(r["attr"])
    pairs = [(kd, a, b) for kd, attrs in sorted(by_kind.items()) for a, b in it.combinations(attrs, 2)]
    fed = {(kd, a) for kd, a, b in pairs} | {(kd, b) for kd, a, b in pairs}
    check("NB63r16 pairs: every gate attribute of a kind with two or more has values to feed (%s)" % sorted(fed - set(R16_PAIR_VALUES)),
          fed <= set(R16_PAIR_VALUES))
    bad, closed, n = [], 0, 0
    for kd, a, b in pairs:
        va = (R16_PAIR_VALUES[(kd, a)][0], R15_PENDING_CLOSED[(kd, a)], R16_PAIR_VALUES[(kd, a)][1])
        vb = (R16_PAIR_VALUES[(kd, b)][0], R15_PENDING_CLOSED[(kd, b)], R16_PAIR_VALUES[(kd, b)][1])
        for x, y in it.product(va, vb):
            conn = _r16_pair_store()
            ent = R15_PENDING_OPEN[kd] or sl.propose(conn, "member:P001", "plan_code", "HMO-ADV", "steward", AT5(13))
            if not sl._listable(conn, ent, "internal"):
                bad.append("%s %s/%s: setup: %s isn't listable" % (kd, a, b, ent))
                continue
            disp = R15_PENDING_DISPLAY[kd]
            secret = "ZQPAIR_%s_%s_%s" % (kd.upper(), a.upper(), b.upper())
            sl.admit_rows(conn, "r16-pair-b", [(ent, a, x), (ent, b, y), (ent, disp, secret)], AT5(14),
                          policy={"name": "prop-only", "auto_approve": ()})
            out = _r9_text([sl.object_page(conn, ent, "internal"), sl.trace(conn, ent, sl.P + disp, audience="internal"),
                            sl.trace(conn, ent, disp, audience="internal")])
            try:   # the entity after the batch: every row of it the gate held back (a code outside its list) stays out
                k.approve(conn, ent, "steward", "r16-pair-ok", AT5(15))
            except k.Refusal:
                pass
            n += 1
            if sl._listable(conn, ent, "internal"):
                continue
            closed += 1
            if secret in out:
                bad.append("%s: %s=%r with %s=%r: the pending %s is shown at internal, and the %s after the batch isn't listable"
                           % (kd, a, x, b, y, disp, kd))
    for x in bad:
        print("  pairs:", x)
    check("NB63r16 pairs: a pending batch of two gate attributes never shows past the entity after it (%d of %d closed batches shown)"
          % (len(bad), closed), not bad)
    check("NB63r16 pairs: ... every pair is fed (%d pairs, %d batches, %d closed after approval)" % (len(pairs), n, closed),
          n == 9 * len(pairs) and closed)


def _r16_twin(build, stored):
    """plan's answer at internal on a store `build` makes (the store is the demo's): the text it returns, and, with
    `stored`, again once the star is rebuilt over it, its stored shape issue then read back for the audience. (Only
    where the break is on the star's fact kind, so the rebuilt star is retired by its stored issue in both twins.)"""
    conn = build()
    first = _r16_plan(conn)
    if not stored:
        return first, None
    rev = sl.build_star(conn, "hwclm", "member", "service_from", "member_key", AT5(28))
    sl.set_witness(conn, "surface:star", "passed", AT5(28), built_at=rev, applicable=sl.MIN_WITNESS)
    return first, _r16_plan(conn)


def _r16_restricted(rows, attr="zq_snt_attr_tw", kind="hwclm"):
    def build():
        conn = _r11_demo()
        sl.admit_rows(conn, "r16-tw-m", _r10_term(attr) + _r10_fld(attr, kind, attr, "restricted"), AT5(13))
        # each span closed by its own valid_to, so no row closes another and both twins write the same statements
        _r16_admit_each(conn, "r16-tw", [(e, attr, v, f, f[:8] + "20") for e, v, f in rows])
        return conn
    return build


# Twin stores: each pair differs only in restricted data (which entity, how many values, which dates), with the same
# number of rows in the same batches, so plan's answer at internal must be the same text
R16_TWINS = [
    ("'*' count and entity", True,
     _r16_restricted([("hwclm:HW-0500006#1", "a", "2024-01-01"), ("hwclm:HW-0500006#1", "b", "2024-02-01"), ("hwclm:HW-0502323#1", "c", "2024-03-01")]),
     _r16_restricted([("hwclm:HW-0500006#1", "a", "2024-01-01"), ("hwclm:HW-0500006#1", "b", "2024-02-01"), ("hwclm:HW-0500006#1", "c", "2024-03-01")])),
    ("~spans entity and date", False, _r16_restricted([("member:P008", "a", "2024-01-01")], kind="member"),
     _r16_restricted([("member:P012", "a", "2024-05-01")], kind="member")),
    ("~spans odd attributes", False, lambda: _r16_spans_store("member:P999"), lambda: _r16_spans_store("member:P008")),
    ("an attribute unreadable on its kind", True, lambda: _r16_cross_store("zq_mem_only", 2),
     lambda: _r16_cross_store("zq_mem_only", 2, "hwclm:HW-0502323#1")),
]


def t94_nb63r16_property_shape_reasons_dont_vary_with_restricted_data():
    """NB63 round 16 (class, R15-B3): a reason that names nothing the audience reads must not vary with what it can't read.
    For each twin pair (stores that differ only in restricted data: the entity, the count, the dates, which attributes are
    odd, with the same number of statements), plan's whole answer at internal (less its per-call receipt) is the same
    text, live and, where the break is on the star's fact kind, once the star's build has stored its shape issue."""
    for what, stored, a, b in R16_TWINS:
        (a1, a2), (b1, b2) = _r16_twin(a, stored), _r16_twin(b, stored)
        check("NB63r16 twins: %s: plan at internal is the same text (live)" % what, a1 == b1 and "shape changed" in a1)
        if stored:
            check("NB63r16 twins: %s: ... and once the star's build stored its issue" % what, a2 == b2 and "shape changed" in a2)


def t94_nb63r16_notes_declassification_is_retroactive_for_flags_and_fields():
    """NB63 round 16, Antigravity's R15 note (H7a): a flag approved restricted and then approved internal shows its
    restricted-era label in trace at internal. That is the gate's rule for every metadata entity, not a flag's alone: the
    gate reads the approved, unsuperseded gate rows, so a restriction applies to the whole history (round 4) and so does an
    approved declassification. A field reads the same. audience-gaps.csv says so."""
    import csv
    import os
    conn = _r11_store()
    F, f = "flag:zq_r16_declass", "field:zq_r16_declass"
    sl.admit_rows(conn, "r16-h7a", [(F, "flag_label", "OLD_FLAG_LABEL"), (F, "flag_kind", "member"), (F, "flag_fields", "plan_code"),
                                    (F, "flag_keys", "member:P001"), (F, "flag_sensitivity", "restricted")], AT5(13))
    sl.admit_rows(conn, "r16-h7c", _r10_term("zq_r16_dc") + _r10_fld("zq_r16_declass", "member", "zq_r16_dc", "restricted", label="OLD_FIELD_LABEL"), AT5(13))
    before = _r9_text([sl.trace(conn, F, sl.P + "flag_label", audience="internal"), sl.trace(conn, f, sl.P + "label", audience="internal")])
    sl.admit_rows(conn, "r16-h7b", [(F, "flag_label", "NEW"), (F, "flag_sensitivity", "internal"), (f, "label", "NEW"), (f, "sensitivity", "internal")], AT5(14))
    after = _r9_text([sl.trace(conn, F, sl.P + "flag_label", audience="internal"), sl.trace(conn, f, sl.P + "label", audience="internal")])
    check("NB63r16 notes: a restricted flag's and field's labels are closed at internal", "OLD_" not in before)
    check("NB63r16 notes: ... and once each is approved internal, both histories read at internal, alike",
          "OLD_FLAG_LABEL" in after and "OLD_FIELD_LABEL" in after)
    with open(os.path.join(os.path.dirname(os.path.abspath(sl.__file__)), "rows", "audience-gaps.csv"), encoding="utf-8") as fh:
        gaps = {r["gap"]: r for r in csv.DictReader(fh)}
    check("NB63r16 notes: audience-gaps.csv records declassification as by design",
          gaps.get("declassification history", {}).get("status") == "by design")


def t95_nb63r17_a_kind_named_by_a_flag_or_mart_passes_the_kind_gate():
    """NB63 round 17, Antigravity R16-B1/B2: a flag's flag_kind was read only through a flag field that names an attribute,
    and a mart's mart_scope_kind only beside a mart_scope. A pending batch setting flag_kind (or, on an unscoped mart,
    mart_scope_kind) to a kind the audience can't read, or to no kind at all, beside a new label or subject showed both at
    internal on object_page and trace; approved flags on such kinds, and a public flag on a kind public reads nothing of,
    were listable. Each kind a flag or mart names now passes the kind gate (_ref_one on kind: and _kind_readable)."""
    O, M = "flag:zq_open_f4", "mart:zq_unscoped_m"
    pend = {"name": "prop-only", "auto_approve": ()}
    for tag, rows in (("H2c", [(O, "flag_kind", "zq_secret_vault2"), (O, "flag_label", "H2C_SECRET")]),
                      ("H2x", [(O, "flag_kind", "zq_snt_fld"), (O, "flag_label", "H2X_SECRET")]),
                      ("H2e", [(O, "flag_kind", "zq_secret_vault2"), (O, "flag_fields", ""), (O, "flag_label", "H2E_SECRET")])):
        conn = _r16_flag_store()
        sl.admit_rows(conn, "r17-" + tag, rows, AT5(14), policy=pend)
        out = _r9_text([sl.object_page(conn, O, "internal"), sl.trace(conn, O, sl.P + "flag_label", audience="internal"),
                        sl.trace(conn, O, sl.P + "flag_kind", audience="internal")])
        leaked = [x for x in (rows[-1][2], "zq_secret_vault2") if x in out]
        check("NB63r17 B1 %s: a pending flag_kind batch shows nothing of it at internal (%s)" % (tag, leaked), not leaked)
        check("NB63r17 B1 %s: ... the flag stays listable through its approved rows" % tag, sl._listable(conn, O, "internal"))
    conn = _r16_flag_store()
    for name, kind, flds in (("zq_ap_v2_empty", "zq_secret_vault2", ""), ("zq_ap_v2_fld", "zq_secret_vault2", "plan_code"),
                             ("zq_ap_badk", "zq_snt_fld", "plan_code"), ("zq_ap_nokind", "", "plan_code")):
        F = "flag:" + name
        sl.admit_rows(conn, "r17-" + name, [(F, "flag_label", "SECRET_" + name.upper()), (F, "flag_kind", kind),
                                            (F, "flag_fields", flds), (F, "flag_sensitivity", "internal")], AT5(15))
        check("NB63r17 B1: an approved flag on kind %r (fields %r) isn't listable at internal" % (kind, flds),
              not sl._listable(conn, F, "internal") and "SECRET_" + name.upper() not in _r9_text([sl.object_page(conn, F, "internal")]))
    F = "flag:zq_pub_nokeys"
    sl.admit_rows(conn, "r17-pub", [(F, "flag_label", "SECRET_PUBLIC_MEMBER_COHORT"), (F, "flag_kind", "member"),
                                    (F, "flag_fields", "plan_code"), (F, "flag_sensitivity", "public")], AT5(15))
    check("NB63r17 B1: a public flag on a kind public reads nothing of isn't listable at public",
          not sl._listable(conn, F, "public") and "SECRET_PUBLIC" not in _r9_text([sl.object_page(conn, F, "public")]))
    check("NB63r17 B1: ... and an open flag on a readable kind still is", sl._listable(conn, O, "internal"))
    for tag, skind in (("vault2", "zq_secret_vault2"), ("snt_fld", "zq_snt_fld")):
        conn = _r16_flag_store()
        sl.admit_rows(conn, "r17-m", [(M, "mart_subject", "Open unscoped mart"), (M, "mart_fields", "plan_code"),
                                      (M, "mart_surfaces", "surface:tall")], AT5(14))
        check("NB63r17 B2: an open unscoped mart is listable (%s)" % tag, sl._listable(conn, M, "internal"))
        sl.admit_rows(conn, "r17-mp", [(M, "mart_scope_kind", skind), (M, "mart_subject", "SECRET_MART_" + tag)], AT5(15), policy=pend)
        out = _r9_text([sl.object_page(conn, M, "internal"), sl.trace(conn, M, sl.P + "mart_subject", audience="internal")])
        leaked = [x for x in ("SECRET_MART_" + tag, "zq_secret_vault2") if x in out]
        check("NB63r17 B2: a pending mart_scope_kind %s on an unscoped mart shows nothing of it at internal (%s)" % (skind, leaked), not leaked)
        sl.admit_rows(conn, "r17-ma", [(M, "mart_scope_kind", skind)], AT5(16))
        check("NB63r17 B2: ... and approved, the unscoped mart isn't listable at internal", not sl._listable(conn, M, "internal"))


def t96_morning_terrain_restricted_data_shapes_no_answer():
    """Antigravity's non-interference walk (12-28, master 98ee0978): two answers below the widest audience depended on
    restricted data. (1) A semi-additive measure open to public whose period_anchor attribute only a restricted field
    reads quoted the stored anchor text ('2026-02-30') in plan's Q8 step. (2) anyattr(owner=X) read 'reads no attribute'
    when no term had that owner and 'deny by default' when only a restricted attribute did (R8-N1), so public learned
    whether a restricted attribute had that owner. Both answers now read the same with and without the restricted rows."""
    at = "2099-01-01T00:00:00Z"

    def store(anchor):
        conn, _ = fresh()
        sl.admit_rows(conn, "mt-dict", [
            ("term:mt_day", "meaning", "snapshot day, as text"), ("term:mt_day", "type", "text"), ("term:mt_day", "owner", "test"),
            ("term:mt_bal", "meaning", "account balance"), ("term:mt_bal", "type", "decimal"), ("term:mt_bal", "unit", "USD"), ("term:mt_bal", "owner", "test"),
            ("term:pub_bal", "meaning", "ending balance"), ("term:pub_bal", "type", "decimal"), ("term:pub_bal", "unit", "USD"),
            ("term:pub_bal", "grain", "acct-day"), ("term:pub_bal", "period_anchor", "mt_day"), ("term:pub_bal", "owner", "test")], at)
        sl.admit_rows(conn, "mt-fields", [
            ("field:pub_bal", "label", "Ending balance"), ("field:pub_bal", "role", "measure"), ("field:pub_bal", "entity_kind", "acct"),
            ("field:pub_bal", "source_attr", "mt_bal"), ("field:pub_bal", "transform", "none"), ("field:pub_bal", "aggregation", "sum"),
            ("field:pub_bal", "additivity", "semi_additive"), ("field:pub_bal", "period_rule", "last"), ("field:pub_bal", "sensitivity", "public"),
            ("field:mt_day", "label", "Day"), ("field:mt_day", "role", "dimension"), ("field:mt_day", "entity_kind", "acct"),
            ("field:mt_day", "source_attr", "mt_day"), ("field:mt_day", "transform", "none"), ("field:mt_day", "sensitivity", "restricted")], at)
        sl.admit_rows(conn, "mt-data", [("acct:1", "mt_bal", "5.00"), ("acct:1", "mt_day", anchor)], "2099-01-02T00:00:00Z", origin="observed")
        return conn

    def plan_text(conn):
        r = sl.plan(conn, {"measures": ["pub_bal"], "dimensions": [], "audience": "public"}, record=False)
        return json.dumps({kk: v for kk, v in r.items() if kk not in ("receipt", "receipt_hash")}, sort_keys=True, default=str)

    a, b = plan_text(store("2026-02-30")), plan_text(store("2031-04-31"))
    check("MT1: a public plan never quotes a restricted anchor's stored text", "2026-02-30" not in a and "2031-04-31" not in b)
    check("MT1: ... and reads the same whatever invalid text the restricted anchor holds", a == b)
    check("MT1: ... it is still refused at Q8", "invalid period_anchor date" in a)

    def owner_status(extra, expr="anyattr(owner=stealth_owner)", audience="public"):
        conn, _ = fresh()
        if extra:
            sl.admit_rows(conn, "mt-own", extra, at)
        return sl.keyset(conn, expr, "member", audience=audience)["status"]

    restricted = [("term:mt_secret", "meaning", "restricted"), ("term:mt_secret", "type", "text"), ("term:mt_secret", "owner", "stealth_owner"),
                  ("field:mt_secret", "label", "S"), ("field:mt_secret", "role", "dimension"), ("field:mt_secret", "entity_kind", "member"),
                  ("field:mt_secret", "source_attr", "mt_secret"), ("field:mt_secret", "transform", "none"), ("field:mt_secret", "sensitivity", "restricted")]
    data = [("member:P001", "mt_secret", "x")]
    none_ = owner_status([("term:mt_other", "meaning", "other"), ("term:mt_other", "type", "text"), ("term:mt_other", "owner", "someone")])
    with_r = owner_status(restricted + data)
    check("MT2: anyattr(owner=X) reads the same at public whether or not a restricted attribute has owner X (%r / %r)" % (none_, with_r),
          none_ == with_r)
    for expr in ("sex = M and anyattr(owner=stealth_owner)", "sex = M or anyattr(owner=stealth_owner)", "not anyattr(owner=stealth_owner)"):
        check("MT2: ... inside %r too" % expr, owner_status([], expr) == owner_status(restricted + data, expr))
    check("MT2: the restricted audience still reads the restricted attribute's keys",
          owner_status(restricted + data, audience="restricted") == "ok")


def t97_pr87_siblings_restricted_data_shapes_no_answer():
    """Antigravity's sibling hunt on PR 87 (12-28), groups A and B: an anyattr() matched a term whose value for the key
    names a restricted entity (SIB-01 period_anchor, SIB-02 deprecated_by), or whose term the audience can't list although
    the attribute is readable on the kind (SIB-03 read restricted on another kind, SIB-04 a pending restricted field);
    the parser named nothing for anyattr(), so a stored expression holding one was shown whole (SIB-05); Q8 still said
    which kind of bad text a restricted anchor held (SIB-06) and quoted an unsafe stored name (SIB-07); and a document
    whose chain or anchor attribute the audience can't read was ordered and picked by it (SIB-08)."""
    at, at2 = "2099-01-01T00:00:00Z", "2099-01-02T00:00:00Z"

    def fld(name, kind, src, sens, role="dimension"):
        F = "field:" + name
        return [(F, "label", name), (F, "role", role), (F, "entity_kind", kind), (F, "source_attr", src), (F, "transform", "none"), (F, "sensitivity", sens)]

    def term(name, **kw):
        return [("term:" + name, "meaning", name), ("term:" + name, "type", kw.pop("type", "text")), ("term:" + name, "owner", kw.pop("owner", "test"))] + \
               [("term:" + name, k2.replace("__", "."), v) for k2, v in kw.items()]

    def store(variant):
        conn, _ = fresh()
        rows = term("pub_a", owner="open_team") + fld("pub_a", "acct", "pub_a", "public") + term("sec_x") + fld("sec_x", "acct", "sec_x", "restricted")
        if variant == "anchor":     # SIB-01: pub_a's period_anchor names the restricted sec_x
            rows += [("term:pub_a", "period_anchor", "sec_x")]
        if variant == "deprecated":   # SIB-02
            rows += [("term:pub_a", sl.P + "deprecated_by", "sec_x")]
        if variant == "crosskind":    # SIB-03: pub_a also read restricted on vault, owned by the secret team
            rows = [r for r in rows if r[:2] != ("term:pub_a", "owner")] + [("term:pub_a", "owner", "secret_team")] + fld("pub_a_v", "vault", "pub_a", "restricted")
        sl.admit_rows(conn, "s97-m", rows, at)
        if variant == "pending":      # SIB-04: a pending restricted field reads pub_a, owned by the secret team
            sl.admit_rows(conn, "s97-o", [("term:pub_a", "owner", "secret_team")], at2)
            sl.admit_rows(conn, "s97-p", fld("pub_a_p", "acct", "pub_a", "restricted"), at2, policy={"name": "prop-only", "auto_approve": ()})
        sl.admit_rows(conn, "s97-d", [("acct:1", "pub_a", "x"), ("acct:1", "sec_x", "y")] + ([("vault:1", "pub_a", "z")] if variant == "crosskind" else []),
                      "2099-01-03T00:00:00Z", origin="observed")
        return conn

    for sib, variant, hit, miss in (("SIB-01", "anchor", "anyattr(period_anchor=sec_x)", "anyattr(period_anchor=other_x)"),
                                    ("SIB-02", "deprecated", "anyattr(local.sem.deprecated_by=sec_x)", "anyattr(local.sem.deprecated_by=other_x)"),
                                    ("SIB-03", "crosskind", "anyattr(owner=secret_team)", "anyattr(owner=wrong_team)"),
                                    ("SIB-04", "pending", "anyattr(owner=secret_team)", "anyattr(owner=wrong_team)")):
        conn = store(variant)
        a, b = (sl.keyset(conn, e, "acct", audience="public") for e in (hit, miss))
        check("%s: %s reads as %s does at public (%r / %r)" % (sib, hit, miss, a["status"], b["status"]), a["status"] == b["status"])
        check("%s: ... and the restricted audience still matches it" % sib, sl.keyset(conn, hit, "acct", audience="restricted")["status"] == "ok")
    conn = store("open")
    check("SIB-0x control: anyattr(owner=open_team) still answers at public", sl.keyset(conn, "anyattr(owner=open_team)", "acct", audience="public")["status"] == "ok")
    # SIB-05: a pending mart_scope holding an anyattr() that names a restricted entity is redacted like one naming it directly
    conn = store("anchor")
    M = "mart:s97_m"
    sl.admit_rows(conn, "s97-mart", [(M, "mart_subject", "open"), (M, "mart_fields", "pub_a"), (M, "mart_surfaces", "surface:tall"),
                                     (M, "mart_scope_kind", "acct"), (M, "mart_scope", "pub_a = x")], "2099-01-04T00:00:00Z")
    for e in ("anyattr(period_anchor=sec_x)", "anyattr(owner=open_team) and anyattr(period_anchor=sec_x)"):
        sl.propose(conn, M, sl.P + "mart_scope", e, "steward", "2099-01-05T00:00:00Z")
    out = _r9_text([sl.export_model(conn, "2099-01-06T00:00:00Z", audience="public"), sl.object_page(conn, M, "public")])
    check("SIB-05: a pending mart_scope's anyattr() naming a restricted attribute isn't shown at public", "sec_x" not in out)
    # SIB-06: one reason for every kind of bad anchor text
    def anchor_plan(val):
        c, _ = fresh()
        sl.admit_rows(c, "s97-a", term("mt_day") + term("mt_bal", type="decimal", unit="USD")
                      + [("term:pub_bal", "meaning", "b"), ("term:pub_bal", "type", "decimal"), ("term:pub_bal", "unit", "USD"), ("term:pub_bal", "grain", "acct-day"),
                         ("term:pub_bal", "period_anchor", "mt_day"), ("term:pub_bal", "owner", "test")]
                      + fld("pub_bal", "acct", "mt_bal", "public", role="measure") + [("field:pub_bal", "aggregation", "sum"), ("field:pub_bal", "additivity", "semi_additive"),
                                                                                       ("field:pub_bal", "period_rule", "last")]
                      + fld("mt_day", "acct", "mt_day", "restricted"), at)
        sl.admit_rows(c, "s97-ad", [("acct:1", "mt_bal", "5.00"), ("acct:1", "mt_day", val)], "2099-01-03T00:00:00Z", origin="observed")
        return c
    texts = set()
    for val in ("2026-02-30", "2026-13-01", "0000-01-01", "SECRET-NOT-A-DATE"):
        r = sl.plan(anchor_plan(val), {"measures": ["pub_bal"], "dimensions": [], "audience": "public"}, record=False)
        texts.add(json.dumps({kk: v for kk, v in r.items() if kk not in ("receipt", "receipt_hash")}, sort_keys=True, default=str))
    check("SIB-06: every kind of bad restricted anchor text gives one plan at public (%d seen)" % len(texts), len(texts) == 1)
    # SIB-07: an unsafe stored name (a store admitted before the name type) isn't quoted below the widest audience
    c = anchor_plan("2024-01-01")
    c.execute("UPDATE store SET value = 'sec;anchor' WHERE entity = 'term:pub_bal' AND attr = 'period_anchor'")
    r = sl.plan(c, {"measures": ["pub_bal"], "dimensions": [], "audience": "public"}, record=False)
    check("SIB-07: an unsafe stored name isn't quoted at public", "sec;anchor" not in json.dumps(r, default=str) and r["status"] != "answered")
    # SIB-08: a document whose chain attribute the audience can't read is refused, as one whose group it can't read is
    conn, _ = fresh()
    sl.admit_rows(conn, "s97-doc", term("prior_version_r") + fld("prior_version_r", "hwclm", "prior_version", "restricted"), at)
    d = sl.document(conn, "HW-0502323", audience="internal", record=False)
    check("SIB-08: a document is refused at internal once its chain attribute is restricted", d["status"] == "refused: audience")
    check("SIB-08: ... and still answered for the restricted audience",
          sl.document(conn, "HW-0502323", audience="restricted", record=False)["status"] == "answered")


def t98_pr87_recheck_stored_anyattr_reads_as_run():
    """Antigravity's recheck of PR 87 (71c4cf9b): a stored anyattr() (a mart_scope, a proposal of one) was shown by what
    the parser named, the terms its key and value matched, and that differed from the rule keyset() applies: a key
    spelled local.sem.owner matched nothing and was shown (BYP-01), an undeclared key or a value no term holds named
    nothing and was shown (BYP-02), and an open expression closed once any restricted term shared its key and value
    (BYP-03). document() worded its refusal two ways (BYP-04)."""
    at = "2099-01-01T00:00:00Z"

    def fld(name, kind, src, sens):
        F = "field:" + name
        return [(F, "label", name), (F, "role", "dimension"), (F, "entity_kind", kind), (F, "source_attr", src), (F, "transform", "none"), (F, "sensitivity", sens)]

    def term(name, owner):
        return [("term:" + name, "meaning", name), ("term:" + name, "type", "text"), ("term:" + name, "owner", owner)]

    def store(extra=()):
        conn, _ = fresh()
        sl.admit_rows(conn, "s98-m", term("pub_a", "open_team") + fld("pub_a", "acct", "pub_a", "public")
                      + term("sec_x", "stealth_owner") + fld("sec_x", "acct", "sec_x", "restricted")
                      + [("term:pub_a", sl.P + "deprecated_by", "sec_x")] + list(extra), at)
        sl.admit_rows(conn, "s98-d", [("acct:1", "pub_a", "x"), ("acct:1", "sec_x", "y")], "2099-01-02T00:00:00Z", origin="observed")
        M = "mart:s98_m"
        sl.admit_rows(conn, "s98-mart", [(M, "mart_subject", "open"), (M, "mart_fields", "pub_a"), (M, "mart_surfaces", "surface:tall"),
                                         (M, "mart_scope_kind", "acct"), (M, "mart_scope", "anyattr(owner=open_team)")], "2099-01-03T00:00:00Z")
        return conn, M

    conn, M = store()
    for i, e in enumerate(("anyattr(local.sem.owner=stealth_owner)", "pub_a = x and anyattr(local.sem.owner=stealth_owner)",
                           "anyattr(local.sem.deprecated_by=sec_x)", "anyattr(owner=future_secret_team)")):
        sl.propose(conn, M, sl.P + "mart_scope", e, "steward", "2099-01-04T00:%02d:00Z" % i)
    out = _r9_text([sl.export_model(conn, "2099-01-05T00:00:00Z", audience="public"), sl.object_page(conn, M, "public")])
    for x, why in (("stealth_owner", "BYP-01: a local.sem.owner spelling"), ("deprecated_by=sec_x", "BYP-02a: an undeclared key"),
                   ("future_secret_team", "BYP-02b: a value no term holds")):
        check("%s in a stored anyattr() isn't shown at public" % why, x not in out)
    check("BYP-03 control: an open stored anyattr(owner=open_team) is shown at public", "anyattr(owner=open_team)" in sl.object_page(conn, M, "public"))
    conn2, M2 = store(term("sec_y", "open_team") + fld("sec_y", "acct", "sec_y", "restricted"))
    check("BYP-03: ... and still is once a restricted term also has owner open_team",
          sl.object_page(conn, M, "public") == sl.object_page(conn2, M2, "public"))
    check("BYP-0x: the restricted audience still sees every stored anyattr()", "future_secret_team" in _r9_text([sl.export_model(conn, "2099-01-05T00:00:00Z", audience="restricted")]))
    # BYP-04: one D1 refusal whichever document attribute the audience can't read
    seen = set()
    for src in ("hw_claim_id", "prior_version", "service_from"):
        c, _ = fresh()
        sl.admit_rows(c, "s98-doc", term("zz_" + src, "t") + fld("zz_" + src, "hwclm", src, "restricted"), at)
        d = sl.document(c, "HW-0502323", audience="internal", record=False)
        seen.add((d["status"], json.dumps([st for st in d["steps"] if st["joint"] == "D1 audience"], sort_keys=True, default=str)))
    check("BYP-04: document() refuses the same way for a restricted group, chain or anchor attribute (%d ways)" % len(seen), len(seen) == 1)


def t99_pr87_hop_filters_carry_their_anyattr():
    """Antigravity's recheck of PR 87 at cd7be162: a hop filter's own expression was parsed with its names and trees
    carried up, but not its anyattr() pairs (ANY-01, R14-B3 again), so via(...{anyattr(...)}) and its count/sum/min/max
    forms were shown whole at internal whatever the pair; and a {...} inside an anyattr() value was lifted to {#0}, which
    the gate then read as the value (ANY-02). The pairs now travel up; a {#n} left in an anyattr() is a parse error."""
    at = "2099-01-01T00:00:00Z"

    def fld(name, kind, src, sens):
        F = "field:" + name
        return [(F, "label", name), (F, "role", "dimension"), (F, "entity_kind", kind), (F, "source_attr", src), (F, "transform", "none"), (F, "sensitivity", sens)]

    def term(name, owner):
        return [("term:" + name, "meaning", name), ("term:" + name, "type", "text"), ("term:" + name, "owner", owner)]

    conn, _ = fresh()
    sl.admit_rows(conn, "s99-m", term("pub_a", "open_team") + fld("pub_a", "hwclm", "pub_a", "internal")
                  + term("sec_x", "stealth_owner") + fld("sec_x", "hwclm", "sec_x", "restricted")
                  + term("zz_brace", "{#0}") + fld("zz_brace", "hwclm", "zz_brace", "internal"), at)
    M, A = "mart:s99", sl.P + "mart_scope"
    for hop in ("via(~member_key{%s})", "count_via(~member_key{%s}) >= 1", "via(~member_key{via(member_key{%s})})"):
        for inner, why in (("anyattr(owner=stealth_owner)", "a restricted term's owner"), ("anyattr(local.sem.owner=stealth_owner)", "a local.sem. spelling"),
                           ("anyattr(local.sem.deprecated_by=sec_x)", "an undeclared key")):
            e = hop % inner
            check("ANY-01: %s inside %s isn't shown at internal" % (why, hop % "..."), sl._ref_shown(conn, M, A, e, "internal") != e)
        e = hop % "anyattr(owner=open_team)"
        check("ANY-01 control: an open anyattr() inside %s is shown at internal" % (hop % "..."), sl._ref_shown(conn, M, A, e, "internal") == e)
    e = "anyattr(owner={x})"
    check("ANY-02: a {...} in an anyattr() value is a parse error, not a {#0} value", sl._expr_parse(conn, e) is None)
    check("ANY-02: ... so it isn't shown at internal though a term holds {#0}", sl._ref_shown(conn, M, A, e, "internal") != e)


# ---------------------------------------------------------------- C97 round 2 (Antigravity, master 228d5b77)
def _c97r2_store(t0="2026-01-01T00:00:00Z"):
    conn = k.connect(":memory:")
    sl.install(conn, t0)
    sl.admit_rows(conn, "surf-tall", [("surface:tall", a, v) for a, v in (
        ("tier", "S0"), ("form", "tall"), ("sql_object", "store"), ("covers", "*"), ("covers_kinds", "*"), ("built_at", "live"),
        ("clocks", "both"), ("approval_filter", "approved"), ("keeps_holds", "yes"), ("audience", "restricted"), ("assumes", ""),
        ("witness", "passed"))], t0, origin="observed", source="surface-generator")
    return conn


def _c97r2_term(conn, name, typ="text", at="2026-01-01T00:00:00Z", **kw):
    rows = [("term:" + name, "meaning", name + " meaning"), ("term:" + name, "type", typ), ("term:" + name, "owner", "test")]
    rows += [("term:" + name, a, v) for a, v in kw.items() if v]
    sl.admit_rows(conn, "t-" + name, rows, at)


def _c97r2_field(conn, name, role, kind, src, sens="public", agg=None, add=None, at="2026-01-01T00:00:00Z"):
    F = "field:" + name
    rows = [(F, "role", role), (F, "label", name), (F, "entity_kind", kind), (F, "source_attr", src), (F, "sensitivity", sens)]
    rows += [(F, "aggregation", agg)] if agg else []
    rows += [(F, "additivity", add)] if add else []
    sl.admit_rows(conn, "f-" + name, rows, at)


def _c97r2_join(conn, edge, fk, tk, join_from, at="2026-01-01T00:00:00Z"):
    E = "edge:" + edge
    sl.admit_rows(conn, "j-" + edge, [(E, "from", "kind:" + fk), (E, "to", "kind:" + tk), (E, "kind", sl.P + "joins"),
                                      (E, "rule", "%s joins %s" % (fk, tk)), (E, "join_from", join_from), (E, "cardinality", "many_to_one")], at)


def _c97r2_claims(conn, dims, at="2026-01-01T00:00:00Z"):
    _c97r2_term(conn, "paid", "decimal", at, unit="USD", grain="claim", period_anchor="svc_date")
    _c97r2_term(conn, "cnt", "integer", at, unit="claims", grain="claim", period_anchor="svc_date")
    _c97r2_term(conn, "svc_date", "date", at)
    _c97r2_term(conn, "member_key", "text", at)
    _c97r2_field(conn, "paid", "measure", "claim", "paid", agg="sum", add="additive", at=at)
    _c97r2_field(conn, "cnt", "measure", "claim", "cnt", agg="sum", add="additive", at=at)
    _c97r2_field(conn, "svc_date", "dimension", "claim", "svc_date", at=at)
    _c97r2_field(conn, "member_key", "dimension", "claim", "member_key", at=at)
    for d in dims:
        _c97r2_term(conn, d, "text", at)
        _c97r2_field(conn, d, "dimension", "member", d, at=at)
    _c97r2_join(conn, "c-m", "claim", "member", "member_key", at)


def _c97r2_rows(r, dim):
    return sorted(((x[dim], x[[c for c in x if c != dim][0]]) for x in r.get("rows") or []), key=str)


def t100_c97r2_01_02_snapshots_read_every_shape_they_assume():
    """C97 round 2, Antigravity C97R2-01 and 02: a snapshot surface was eligible at its own build revision without
    reading its assumptions (_eligible), and _record_build looked only at fact.undated. So a member whose plan held all
    year beside two region spans came back as a false (conflict) from star and wide_table, a dated region came back
    from snowflake as the wrong span, and an overlapping region conflict the tall table shows was answered as one value
    (MAX). Every surface now answers as tall does, or isn't used."""
    t0, t1 = "2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z"
    conn = _c97r2_store(t0)
    _c97r2_claims(conn, ("plan", "region"), t0)
    sl.admit_rows(conn, "d1", [("member:1", "plan", "Gold", "2026-01-01", "2026-12-31"), ("member:1", "region", "East", "2026-01-01", "2026-06-30"),
                               ("member:2", "plan", "Bronze", "2026-01-01", "2026-12-31"), ("member:2", "region", "West", "2026-01-01", "2026-12-31")]
                  + [(c, a, v, None, None) for c, m, p in (("claim:1", "member:1", "100"), ("claim:2", "member:2", "50"))
                     for a, v in (("paid", p), ("cnt", "1"), ("svc_date", "2026-06-15"), ("member_key", m))], t0, origin="observed", source="srcA")
    sl.admit_rows(conn, "d2", [("member:1", "region", "North", "2026-07-01", "2026-12-31")], t1, origin="observed", source="srcA")
    sl.build_surfaces(conn, "claim", "member", ("r1", "paid", ["svc_date"]), t1, audience="public")
    sl.build_star(conn, "claim", "member", "svc_date", "member_key", t1, audience="public")
    sl.build_snowflake(conn, "claim", ["member"], t1, audience="public")
    reqs = [{"measures": ["paid"], "dimensions": [], "audience": "public"}, {"measures": ["paid"], "dimensions": ["svc_date"], "audience": "public"}]
    for s in ("surface:star", "surface:wide_table", "surface:snowflake"):
        sl.witness(conn, s, reqs, t1)
    for dim in ("plan", "region"):
        q = {"measures": ["paid"], "dimensions": [dim], "audience": "public"}
        tall = _c97r2_rows(sl.plan(conn, dict(q, force_surface="surface:tall"), record=False), dim)
        check("C97R2-01: the tall table answers paid by %s from the clean member (%s)" % (dim, tall), tall and "(conflict)" not in str(tall))
        auto = sl.plan(conn, q, record=False)
        check("C97R2-01: paid by %s answers as tall does, whichever surface serves it (%s: %s)" % (dim, auto["served_by"]["surface"], _c97r2_rows(auto, dim)),
              _c97r2_rows(auto, dim) == tall)
        for s in ("surface:star", "surface:wide_table", "surface:snowflake"):
            r = sl.plan(conn, dict(q, force_surface=s), record=False)
            check("C97R2-01: %s forced for paid by %s answers as tall or not at all (%s, %s)" % (s, dim, r["status"], _c97r2_rows(r, dim)),
                  r["status"] != "answered" or _c97r2_rows(r, dim) == tall)
    # C97R2-02: an overlapping approved region conflict
    conn = _c97r2_store(t0)
    _c97r2_claims(conn, ("region",), t0)
    sl.admit_rows(conn, "d1", [("member:1", "region", "East", None, None), ("member:2", "region", "West", None, None)]
                  + [(c, a, v, None, None) for c, m, p in (("claim:1", "member:1", "100"), ("claim:2", "member:2", "50"))
                     for a, v in (("paid", p), ("cnt", "1"), ("svc_date", "2026-06-15"), ("member_key", m))], t0, origin="observed", source="srcA")
    sl.admit_rows(conn, "d2", [("member:1", "region", "North", "2026-01-01", "2026-12-31")], t1, origin="observed", source="srcB")
    sl.build_surfaces(conn, "claim", "member", ("r1", "cnt", ["svc_date"]), t1, audience="public")
    sl.build_snowflake(conn, "claim", ["member"], t1, audience="public")
    reqs = [{"measures": ["cnt"], "dimensions": [], "audience": "public"}, {"measures": ["cnt"], "dimensions": ["svc_date"], "audience": "public"}]
    for s in ("surface:snowflake", "surface:wide_table"):
        sl.witness(conn, s, reqs, t1)
    q = {"measures": ["paid"], "dimensions": ["region"], "audience": "public"}
    tall = _c97r2_rows(sl.plan(conn, dict(q, force_surface="surface:tall"), record=False), "region")
    check("C97R2-02: the tall table shows member:1's region as a conflict (%s)" % tall, "(conflict)" in str(tall))
    auto = sl.plan(conn, q, record=False)
    check("C97R2-02: ... and so does the surface chosen (%s: %s)" % (auto["served_by"]["surface"], _c97r2_rows(auto, "region")), _c97r2_rows(auto, "region") == tall)
    for s in ("surface:snowflake", "surface:wide_table"):
        r = sl.plan(conn, dict(q, force_surface=s), record=False)
        check("C97R2-02: %s forced answers as tall or not at all (%s, %s)" % (s, r["status"], _c97r2_rows(r, "region")),
              r["status"] != "answered" or _c97r2_rows(r, "region") == tall)


def t100_c97r2_03_an_average_over_a_conflict_refuses():
    """C97R2-03: _DecimalAvg counted the X'05' conflict marker its parent class skipped, so finalize raised and SQLite
    surfaced 'finalize method not defined' before plan() could refuse the conflicting measure."""
    t0, t1 = "2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z"
    conn = _c97r2_store(t0)
    _c97r2_term(conn, "paid", "decimal", t0, unit="USD", grain="claim", period_anchor="svc_date")
    _c97r2_term(conn, "svc_date", "date", t0)
    _c97r2_term(conn, "avg_paid", "decimal", t0, unit="USD", grain="claim", period_anchor="svc_date")
    _c97r2_field(conn, "avg_paid", "measure", "claim", "paid", agg="avg", add="non_additive", at=t0)
    _c97r2_field(conn, "svc_date", "dimension", "claim", "svc_date", at=t0)
    sl.admit_rows(conn, "d1", [("claim:1", "paid", "100"), ("claim:1", "svc_date", "2026-06-15")], t0, origin="observed", source="s1")
    sl.admit_rows(conn, "d2", [("claim:1", "paid", "90", "2026-01-01", "2026-12-31")], t1, origin="observed", source="s2")
    try:
        r = sl.plan(conn, {"measures": ["avg_paid"], "audience": "public"}, record=False)
        got = r["status"]
    except Exception as e:
        got = "%s: %s" % (type(e).__name__, e)
    check("C97R2-03: an average over a conflicting measure refuses (%s)" % got, got == "refused: conflicting measure values")


def t100_c97r2_04_network_and_tree_closure_read_the_one_cutoff():
    """C97R2-04: network() and tree_closure() compared learned_at with the cutoff as given (NB66's class), so a
    seconds store leaked an edge learned at 00:00:30Z into a 00:00Z question, a minutes store lost one at 00:00:30Z,
    and tree_closure read known_at='' as now. Both read _cutoff."""
    def build(t0, t_edges):
        conn = _c97r2_store(t0)
        for nm in ("name", "src", "dst", "parent"):
            _c97r2_term(conn, nm, "text", t0)
        _c97r2_field(conn, "name", "dimension", "person", "name", at=t0)
        _c97r2_field(conn, "src", "dimension", "link", "src", at=t0)
        _c97r2_field(conn, "dst", "dimension", "link", "dst", at=t0)
        sl.admit_rows(conn, "d1", [("person:1", "name", "Alice"), ("person:2", "name", "Bob"), ("org:root", "name", "Root"), ("org:child", "name", "Child")], t0)
        sl.admit_rows(conn, "d2", [("link:1", "src", "person:1"), ("link:1", "dst", "person:2"), ("org:child", "parent", "org:root")], t_edges)
        return conn

    def closure(conn, at):
        t = sl.tree_closure(conn, "org", known_at=at)
        return conn.execute("SELECT ancestor, descendant, depth FROM %s WHERE depth > 0" % t).fetchall()

    conn = build("2026-01-01T00:00:00Z", "2026-01-01T00:00:30Z")
    n = sl.network(conn, "name=Alice", "person", "link", "src", "dst", known_at="2026-01-01T00:00Z", audience="public")
    check("C97R2-04: a seconds store's edge learned 00:00:30Z isn't in network() at 00:00Z (%s)" % n.get("edges"), not n.get("edges"))
    check("C97R2-04: ... nor in tree_closure() at 00:00Z", closure(conn, "2026-01-01T00:00Z") == [])
    conn = build("2026-01-01T00:00Z", "2026-01-01T00:00Z")
    n = sl.network(conn, "name=Alice", "person", "link", "src", "dst", known_at="2026-01-01T00:00:30Z", audience="public")
    check("C97R2-04: a minutes store's edge learned 00:00Z is in network() at 00:00:30Z (%s)" % n.get("edges"), len(n.get("edges") or []) == 1)
    check("C97R2-04: ... and in tree_closure() at 00:00:30Z", closure(conn, "2026-01-01T00:00:30Z") == [("org:root", "org:child", 1)])
    try:
        closure(conn, "")
        refused = False
    except Exception:
        refused = True
    check("C97R2-04: tree_closure() refuses known_at='' rather than reading it as now", refused)


def t100_c97r2_08_holds_count_on_their_own_kind():
    """C97R2-08: plan() matched open holds by attribute name alone, so member.tier_code's two holds were reported on a
    question that read claim.tier_code (no holds) and member.plan. Holds are matched by (kind, attribute)."""
    t0 = "2026-01-01T00:00:00Z"
    conn = _c97r2_store(t0)
    _c97r2_claims(conn, ("plan",), t0)
    _c97r2_term(conn, "tier_code", "code", t0, allowed="A|B")
    _c97r2_term(conn, "claim_tier", "code", t0, allowed="A|B")
    _c97r2_term(conn, "member_tier", "code", t0, allowed="A|B")
    _c97r2_field(conn, "claim_tier", "dimension", "claim", "tier_code", at=t0)
    _c97r2_field(conn, "member_tier", "dimension", "member", "tier_code", at=t0)
    sl.admit_rows(conn, "d1", [("member:1", "plan", "Gold"), ("member:1", "tier_code", "ZZ"), ("member:2", "plan", "Silver"), ("member:2", "tier_code", "ZZ"),
                               ("claim:1", "paid", "100"), ("claim:1", "svc_date", "2026-06-15"), ("claim:1", "member_key", "member:1"),
                               ("claim:1", "tier_code", "A")], t0, origin="observed", source="src")
    r = sl.plan(conn, {"measures": ["paid"], "dimensions": ["claim_tier", "plan"], "audience": "public"}, record=False)
    check("C97R2-08: member.tier_code's holds aren't reported on a question reading claim.tier_code (%s, %s)" % (r["status"], r.get("holds")),
          r["status"] == "answered" and not r.get("holds"))
    r = sl.plan(conn, {"measures": ["paid"], "dimensions": ["member_tier"], "audience": "public"}, record=False)
    check("C97R2-08: ... and are reported where member.tier_code is read (%s)" % r.get("holds"),
          sum(h["n"] for h in r.get("holds") or [] if h["attr"] == "tier_code") == 2)


def t100_c97r2_pr125_ag01_a_proposed_assumes_never_drops_a_shape_check():
    """PR125-AG-01 (Antigravity; Codex confirmed): _record_build read the surface's newest assumes row whatever
    its approval, so a proposed 'claim.*' learned between two star builds sat above the approved 'claim.*|member.~spans'
    and the rebuild recorded no shape issue: the star was eligible and answered (conflict) where tall answers Gold. Run
    both histories, with and without the proposal: the build records the same shape issue and plan answers as tall."""
    t0, t1, t2 = "2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z", "2026-01-03T00:00:00Z"
    seen = {}
    for proposed in (False, True):
        conn = _c97r2_store(t0)
        _c97r2_claims(conn, ("plan", "region"), t0)
        sl.admit_rows(conn, "d1", [("member:1", "plan", "Gold", "2026-01-01", "2026-12-31"), ("member:1", "region", "East", "2026-01-01", "2026-12-31"),
                                   ("member:2", "plan", "Bronze", "2026-01-01", "2026-12-31"), ("member:2", "region", "West", "2026-01-01", "2026-12-31")]
                      + [(c, a, v, None, None) for c, m, p in (("claim:1", "member:1", "100"), ("claim:2", "member:2", "50"))
                         for a, v in (("paid", p), ("cnt", "1"), ("svc_date", "2026-08-15"), ("member_key", m))], t0, origin="observed", source="srcA")
        sl.build_star(conn, "claim", "member", "svc_date", "member_key", t0, audience="public")
        if proposed:
            k.stage(conn, "prop", [{"entity": "surface:star", "attr": sl.P + "assumes", "value": "claim.*",
                                    "origin": "observed", "source": "draft", "source_row": "1"}])
            k.admit(conn, "prop", t1, policy={"name": "manual", "auto_approve": []})
            check("PR125-AG-01: the proposal is in the store and not approved",
                  conn.execute("SELECT approval FROM store WHERE entity='surface:star' AND attr=? ORDER BY stmt_id DESC LIMIT 1",
                               (sl.P + "assumes",)).fetchone()[0] != "approved")
        sl.admit_rows(conn, "d2", [("member:1", "region", "North", "2026-07-01", "2026-12-31")], t2, origin="observed", source="srcB")
        sl.build_star(conn, "claim", "member", "svc_date", "member_key", t2, audience="public")
        sl.witness(conn, "surface:star", [{"measures": ["paid"], "dimensions": [], "audience": "public"},
                                          {"measures": ["paid"], "dimensions": ["svc_date"], "audience": "public"}], t2)
        issue = conn.execute("SELECT shape_issue FROM sem_builds WHERE entity='surface:star'").fetchone()[0]
        q = {"measures": ["paid"], "dimensions": ["plan"], "audience": "public"}
        tall = _c97r2_rows(sl.plan(conn, dict(q, force_surface="surface:tall"), record=False), "plan")
        auto = sl.plan(conn, q, record=False)
        seen[proposed] = (bool(issue), _c97r2_rows(auto, "plan"))
        check("PR125-AG-01: tall answers Gold 100 for member:1 (%s)" % tall, ("Gold", 100.0) in tall and "(conflict)" not in str(tall))
        check("PR125-AG-01: %s: the rebuild records the ~spans shape issue (%s)" % ("with proposal" if proposed else "control", issue), bool(issue))
        check("PR125-AG-01: %s: paid by plan answers as tall (%s: %s)" % ("with proposal" if proposed else "control", auto["served_by"]["surface"],
                                                                         _c97r2_rows(auto, "plan")), _c97r2_rows(auto, "plan") == tall)
    check("PR125-AG-01: a proposed assumes changes nothing (%s)" % seen, seen[False] == seen[True])


def _c100_base():
    """C100 (Antigravity audience-gate audit) fixture: one claim, one member, a restricted secret_kind."""
    conn = k.connect(":memory:")
    sl.install(conn, "2026-01-01T00:00Z")
    terms = [
        ("term:paid_cents", "meaning", "Paid amount in cents"),
        ("term:paid_cents", "type", "decimal"),
        ("term:paid_cents", "unit", "USD"),
        ("term:paid_cents", "grain", "claim"),
        ("term:paid_cents", "period_anchor", "service_date"),
        ("term:paid_cents", "owner", "Finance"),
        ("term:service_date", "meaning", "Service date"),
        ("term:service_date", "type", "date"),
        ("term:service_date", "owner", "Claims"),
        ("term:member_key", "meaning", "Member key"),
        ("term:member_key", "type", "name"),
        ("term:member_key", "owner", "Claims"),
        ("term:plan_code", "meaning", "Plan code"),
        ("term:plan_code", "type", "text"),
        ("term:plan_code", "owner", "Eligibility"),
        ("term:secret_attr", "meaning", "Secret clinical flag"),
        ("term:secret_attr", "type", "text"),
        ("term:secret_attr", "owner", "SecretTeam"),
        ("term:secret_date", "meaning", "Secret audit date"),
        ("term:secret_date", "type", "date"),
        ("term:secret_date", "owner", "SecretTeam"),
        ("term:diag_code", "meaning", "Diagnosis code"),
        ("term:diag_code", "type", "text"),
        ("term:diag_code", "owner", "Clinical"),
        ("term:ref_date", "meaning", "Reference date"),
        ("term:ref_date", "type", "date"),
        ("term:ref_date", "owner", "Ops"),
        ("term:m_eff", "meaning", "Member effective date"),
        ("term:m_eff", "type", "date"),
        ("term:unmapped_term", "meaning", "Unmapped dictionary term"),
        ("term:unmapped_term", "type", "text"),
        ("term:unmapped_term", "owner", "UnmappedOwner"),
        ("term:shared_fk", "meaning", "Shared key"),
        ("term:shared_fk", "type", "name"),
        ("term:sec_link_a", "meaning", "Secret link from"),
        ("term:sec_link_a", "type", "name"),
        ("term:sec_link_b", "meaning", "Secret link to"),
        ("term:sec_link_b", "type", "name"),
        ("term:member_count", "meaning", "Member count"),
        ("term:member_count", "type", "integer"),
        ("term:member_count", "unit", "members"),
        ("term:member_count", "grain", "member"),
        ("term:member_count", "period_anchor", "m_eff"),
        ("term:paid", "meaning", "Total paid"),
        ("term:paid", "type", "decimal"),
        ("term:paid", "unit", "USD"),
        ("term:paid", "grain", "claim"),
        ("term:paid", "period_anchor", "service_date"),
        ("term:pmpm", "meaning", "Paid per member"),
        ("term:pmpm", "type", "decimal"),
        ("term:pmpm", "unit", "USD per member"),
        ("term:pmpm", "grain", "member"),
        ("term:pmpm", "period_anchor", "service_date"),
        ("term:diag_group", "meaning", "Diagnosis group"),
        ("term:diag_group", "type", "text"),
        ("term:code_secret", "meaning", "Secret diag code"),
        ("term:code_secret", "type", "text"),
        ("term:secret_field", "meaning", "Secret field"),
        ("term:secret_field", "type", "text"),
        ("term:member_ref_date", "meaning", "Member ref date"),
        ("term:member_ref_date", "type", "date"),
        ("term:sec_kind_f", "meaning", "Secret kind field"),
        ("term:sec_kind_f", "type", "text"),
    ]
    sl.admit_rows(conn, "b-terms", terms, "2026-01-01T00:01Z")

    fields = [
        ("field:paid", "role", "measure"),
        ("field:paid", "label", "Paid"),
        ("field:paid", "entity_kind", "claim"),
        ("field:paid", "source_attr", "paid_cents"),
        ("field:paid", "aggregation", "sum"),
        ("field:paid", "additivity", "additive"),
        ("field:paid", "sensitivity", "public"),
        ("field:service_date", "role", "dimension"),
        ("field:service_date", "label", "Service Date"),
        ("field:service_date", "entity_kind", "claim"),
        ("field:service_date", "source_attr", "service_date"),
        ("field:service_date", "transform", "none"),
        ("field:service_date", "sensitivity", "public"),
        ("field:member_key", "role", "dimension"),
        ("field:member_key", "label", "Member Key"),
        ("field:member_key", "entity_kind", "claim"),
        ("field:member_key", "source_attr", "member_key"),
        ("field:member_key", "transform", "none"),
        ("field:member_key", "sensitivity", "public"),
        ("field:plan_code", "role", "dimension"),
        ("field:plan_code", "label", "Plan Code"),
        ("field:plan_code", "entity_kind", "member"),
        ("field:plan_code", "source_attr", "plan_code"),
        ("field:plan_code", "transform", "none"),
        ("field:plan_code", "sensitivity", "public"),
        ("field:member_count", "role", "measure"),
        ("field:member_count", "label", "Member Count"),
        ("field:member_count", "entity_kind", "member"),
        ("field:member_count", "source_attr", "plan_code"),
        ("field:member_count", "aggregation", "count_distinct"),
        ("field:member_count", "additivity", "non_additive"),
        ("field:member_count", "locality", "member"),
        ("field:member_count", "sensitivity", "public"),
        ("field:pmpm", "role", "measure"),
        ("field:pmpm", "label", "PMPM"),
        ("field:pmpm", "entity_kind", "claim"),
        ("field:pmpm", "source_attr", "@ratio"),
        ("field:pmpm", "aggregation", "ratio"),
        ("field:pmpm", "additivity", "non_additive"),
        ("field:pmpm", "ratio_of", "paid|member_count"),
        ("field:pmpm", "sensitivity", "public"),
        ("field:secret_field", "role", "dimension"),
        ("field:secret_field", "label", "Secret Field"),
        ("field:secret_field", "entity_kind", "member"),
        ("field:secret_field", "source_attr", "secret_attr"),
        ("field:secret_field", "transform", "none"),
        ("field:secret_field", "sensitivity", "restricted"),
        ("field:sec_kind_f", "role", "dimension"),
        ("field:sec_kind_f", "label", "Secret Kind Field"),
        ("field:sec_kind_f", "entity_kind", "secret_kind"),
        ("field:sec_kind_f", "source_attr", "secret_attr"),
        ("field:sec_kind_f", "transform", "none"),
        ("field:sec_kind_f", "sensitivity", "restricted"),
        ("surface:tall", "tier", "S0"),
        ("surface:tall", "form", "tall"),
        ("surface:tall", "sql_object", "store"),
        ("surface:tall", "covers", "*"),
        ("surface:tall", "covers_kinds", "*"),
        ("surface:tall", "built_at", "live"),
        ("surface:tall", "clocks", "both"),
        ("surface:tall", "approval_filter", "approved"),
        ("surface:tall", "keeps_holds", "yes"),
        ("surface:tall", "audience", "restricted"),
        ("surface:tall", "assumes", ""),
        ("surface:tall", "witness", "passed"),
        ("edge:claim_member", "from", "kind:claim"),
        ("edge:claim_member", "kind", sl.P + "joins"),
        ("edge:claim_member", "to", "kind:member"),
        ("edge:claim_member", "rule", "claim belongs to member"),
        ("edge:claim_member", "join_from", "member_key"),
        ("edge:claim_member", "cardinality", "many_to_one"),
    ]
    sl.admit_rows(conn, "b-model", fields, "2026-01-01T00:02Z")

    data = [
        ("member:M1", "plan_code", "GOLD"),
        ("member:M1", "m_eff", "2026-01-01"),
        ("member:M1", "secret_attr", "TOP_SECRET_M1"),
        ("claim:C1", "member_key", "member:M1"),
        ("claim:C1", "paid_cents", "100"),
        ("claim:C1", "service_date", "2026-01-15"),
        ("claim:C1", "diag_code", "DX1"),
        ("secret_kind:SK1", "secret_attr", "SECRET_ONLY_VAL"),
    ]
    sl.admit_rows(conn, "b-data", data, "2026-01-01T00:03Z")
    return conn


def t102_c100_01_an_unlisted_mart_reads_as_unknown_everywhere():
    """C100-01 (Antigravity): _mart_denied let three unlisted marts through. A mart scoped to a kind the audience can't
    read answered in plan and stitch; a scope refused for any reason but 'deny by default' named the mart's hidden flag;
    and a mart read as of an earlier time skipped the gate, serving a restricted-era subject. Each now reads as a mart
    that doesn't exist."""
    c = _c100_base()
    sl.admit_rows(c, "b-1a", [
        ("mart:m_sk", "mart_subject", "SECRET_MART_SUBJECT_1A"),
        ("mart:m_sk", "mart_fields", "pmpm|paid|member_count"),
        ("mart:m_sk", "mart_surfaces", "surface:tall"),
        ("mart:m_sk", "mart_scope_kind", "secret_kind"),
        ("mart:m_ref_pub", "mart_subject", "Restricted Field Mart"),
        ("mart:m_ref_pub", "mart_fields", "paid|secret_field"),
        ("mart:m_ref_pub", "mart_surfaces", "surface:tall"),
    ], "2026-01-02T00:00Z")
    missing = sl.plan(c, {"measures": ["paid"], "mart": "m_nonexistent", "audience": "public"}, record=False)["status"]
    st_missing = sl.stitch(c, {"measures": ["pmpm"], "mart": "m_nonexistent", "audience": "public"}, record=False)["status"]
    pl = sl.plan(c, {"measures": ["paid"], "mart": "m_sk", "audience": "public"}, record=False)
    st = sl.stitch(c, {"measures": ["pmpm"], "mart": "m_sk", "audience": "public"}, record=False)
    check("C100-01a: control: a mart with a restricted field is an unknown mart (%s)" % missing, missing == "refused: unknown mart")
    check("C100-01a: plan on a mart scoped to an unreadable kind reads as unknown (%s)" % pl["status"], pl["status"] == missing)
    check("C100-01a: stitch on it reads as unknown too (%s vs %s)" % (st["status"], st_missing), st["status"] == st_missing)
    check("C100-01a: restricted can still use it (%s)" % sl.plan(c, {"measures": ["paid"], "mart": "m_sk", "audience": "restricted"}, record=False)["status"],
          sl.plan(c, {"measures": ["paid"], "mart": "m_sk", "audience": "restricted"}, record=False)["status"] == "answered")
    c = _c100_base()
    sl.admit_rows(c, "b-1b", [
        ("member:M_SEC_ONLY", "secret_attr", "ONLY_RESTRICTED"),
        ("flag:f_secret_named_1b", "flag_label", "Secret Flag"),
        ("flag:f_secret_named_1b", "flag_kind", "member"),
        ("flag:f_secret_named_1b", "flag_sensitivity", "public"),
        ("flag:f_secret_named_1b", "flag_keys", "member:M_SEC_ONLY"),
        ("mart:m_1b", "mart_subject", "Mart 1B"),
        ("mart:m_1b", "mart_fields", "paid"),
        ("mart:m_1b", "mart_surfaces", "surface:tall"),
        ("mart:m_1b", "mart_scope_kind", "member"),
        ("mart:m_1b", "mart_scope", "flag(f_secret_named_1b)"),
    ], "2026-01-02T00:00Z")
    pl = sl.plan(c, {"measures": ["paid"], "mart": "m_1b", "audience": "public"}, record=False)
    check("C100-01b: a scope refused for an unreadable flag reads as unknown, naming nothing (%s)" % pl["status"],
          pl["status"] == "refused: unknown mart" and "f_secret_named_1b" not in json.dumps(pl, default=str))
    c = _c100_base()
    sl.admit_rows(c, "b-1c-t1", [
        ("flag:f_res_1c", "flag_label", "Restricted 1C"),
        ("flag:f_res_1c", "flag_kind", "member"),
        ("flag:f_res_1c", "flag_sensitivity", "restricted"),
        ("flag:f_res_1c", "flag_keys", "member:M1"),
        ("mart:m_hist_scope", "mart_subject", "SECRET_HIST_SCOPE_SUBJECT"),
        ("mart:m_hist_scope", "mart_fields", "paid|secret_field"),
        ("mart:m_hist_scope", "mart_surfaces", "surface:tall"),
        ("mart:m_hist_scope", "mart_scope_kind", "member"),
        ("mart:m_hist_scope", "mart_scope", "flag(f_res_1c)"),
        ("mart:m_hist_subj", "mart_subject", "TOP_SECRET_MART_SUBJECT_T1"),
        ("mart:m_hist_subj", "mart_fields", "paid|secret_field"),
        ("mart:m_hist_subj", "mart_surfaces", "surface:tall"),
    ], "2026-01-02T00:00Z")
    sl.admit_rows(c, "b-1c-t2", [
        ("mart:m_hist_scope", "mart_subject", "Public Scope Mart Now"),
        ("mart:m_hist_scope", "mart_fields", "paid"),
        ("mart:m_hist_scope", "mart_scope", "has(plan_code)"),
        ("mart:m_hist_subj", "mart_subject", "Public Subj Mart Now"),
        ("mart:m_hist_subj", "mart_fields", "paid"),
    ], "2026-01-03T00:00Z")
    for m in ("m_hist_scope", "m_hist_subj"):
        pl = sl.plan(c, {"measures": ["paid"], "mart": m, "known_at": "2026-01-02T01:00Z", "audience": "public"}, record=False)
        check("C100-01c: %s as of t1, when it was restricted, reads as unknown (%s)" % (m, pl["status"]),
              pl["status"] == "refused: unknown mart" and "TOP_SECRET" not in json.dumps(pl, default=str) and "SECRET_HIST" not in json.dumps(pl, default=str))
        now = sl.plan(c, {"measures": ["paid"], "mart": m, "audience": "public"}, record=False)
        check("C100-01c: %s today, public, still answers (%s)" % (m, now["status"]), now["status"] == "answered")


def t102_c100_02_a_parent_group_of_a_restricted_field_stays_hidden():
    """C100-02 (Antigravity): transform 'parent' read dimval parent_value rows of its group_of field without asking
    whether the audience may read that field, so a public plan, profile and synthetic preview served a restricted
    field's parent groups. The group_of link is now gated like the field itself, and recorded in the compiled refs."""
    c = _c100_base()
    sl.admit_rows(c, "b-2", [
        ("field:code_secret", "role", "dimension"),
        ("field:code_secret", "label", "Secret Code"),
        ("field:code_secret", "entity_kind", "claim"),
        ("field:code_secret", "source_attr", "diag_code"),
        ("field:code_secret", "transform", "none"),
        ("field:code_secret", "sensitivity", "restricted"),
        ("field:diag_group", "role", "dimension"),
        ("field:diag_group", "label", "Diag Group"),
        ("field:diag_group", "entity_kind", "claim"),
        ("field:diag_group", "source_attr", "diag_code"),
        ("field:diag_group", "transform", "parent"),
        ("field:diag_group", "group_of", "code_secret"),
        ("field:diag_group", "sensitivity", "public"),
        ("dimval:dv_sec1", "dim_field", "code_secret"),
        ("dimval:dv_sec1", "dim_value", "DX1"),
        ("dimval:dv_sec1", "label", "DX1"),
        ("dimval:dv_sec1", "value_meaning", "Secret diagnosis 1"),
        ("dimval:dv_sec1", "parent_value", "SECRET_PARENT_GROUP_777"),
    ], "2026-01-02T00:00Z")
    q = {"measures": ["paid"], "dimensions": ["diag_group"], "audience": "public"}
    pl = sl.plan(c, q, record=False)
    pr = sl.profile(c, audience="public")
    sp = sl.synthetic_preview(c, q)
    for what, r in (("plan", pl), ("profile", pr), ("synthetic_preview", sp)):
        check("C100-02: public %s never shows the restricted parent group" % what, "SECRET_PARENT_GROUP_777" not in json.dumps(r, default=str))
    check("C100-02: public plan by the parent of a restricted field is refused (%s)" % pl["status"], pl["status"] == "refused: audience")
    check("C100-02: ... at resolve, before anything is compiled (%s)" % [x["joint"] for x in pl["steps"] if x["result"] == "refused"],
          [x["joint"] for x in pl["steps"] if x["result"] == "refused"] == ["Q1 resolve"])
    rp = sl.plan(c, dict(q, audience="restricted"), record=False)
    check("C100-02: restricted still sees the group (%s)" % rp.get("rows"), rp["status"] == "answered" and rp["rows"][0]["diag_group"] == "SECRET_PARENT_GROUP_777")

def _c100_build_3a(with_secret_anchor):
    cc = _c100_base()
    sl.admit_rows(cc, "b-3a", [
        ("edge:member_claim", "from", "kind:member"),
        ("edge:member_claim", "kind", sl.P + "joins"),
        ("edge:member_claim", "to", "kind:claim"),
        ("edge:member_claim", "rule", "member has claims"),
        ("edge:member_claim", "join_from", "member_key"),
        ("edge:member_claim", "cardinality", "one_to_many"),
        ("claim:C1", "member_key", "member:M1", "2026-01-01", "2026-12-31"),
        ("claim:C1", "secret_date", "2026-01-15"),
    ], "2026-01-02T00:00Z")
    if with_secret_anchor:
        sl.admit_rows(cc, "b-3a-sec", [
            ("term:sec_meas", "meaning", "Secret measure"),
            ("term:sec_meas", "type", "decimal"),
            ("term:sec_meas", "unit", "USD"),
            ("term:sec_meas", "grain", "claim"),
            ("term:sec_meas", "period_anchor", "secret_date"),
            ("field:sec_meas", "role", "measure"),
            ("field:sec_meas", "label", "Sec Meas"),
            ("field:sec_meas", "entity_kind", "claim"),
            ("field:sec_meas", "source_attr", "paid_cents"),
            ("field:sec_meas", "aggregation", "sum"),
            ("field:sec_meas", "additivity", "additive"),
            ("field:sec_meas", "sensitivity", "restricted"),
        ], "2026-01-02T01:00Z")
    return cc


def _c100_build_3c(secret_day):
    cc = _c100_base()
    sl.admit_rows(cc, "b-3c", [
        ("term:ev_code", "meaning", "Event code"),
        ("term:ev_code", "type", "text"),
        ("term:ev_mkey", "meaning", "Event member key"),
        ("term:ev_mkey", "type", "name"),
        ("term:ev_sec_meas", "meaning", "Event secret measure"),
        ("term:ev_sec_meas", "type", "decimal"),
        ("term:ev_sec_meas", "unit", "USD"),
        ("term:ev_sec_meas", "grain", "event"),
        ("term:ev_sec_meas", "period_anchor", "secret_date"),
        ("field:ev_code", "role", "dimension"),
        ("field:ev_code", "label", "Event Code"),
        ("field:ev_code", "entity_kind", "event"),
        ("field:ev_code", "source_attr", "ev_code"),
        ("field:ev_code", "transform", "none"),
        ("field:ev_code", "sensitivity", "public"),
        ("field:ev_mkey", "role", "dimension"),
        ("field:ev_mkey", "label", "Event Member Key"),
        ("field:ev_mkey", "entity_kind", "event"),
        ("field:ev_mkey", "source_attr", "ev_mkey"),
        ("field:ev_mkey", "transform", "none"),
        ("field:ev_mkey", "sensitivity", "public"),
        ("field:ev_sec_meas", "role", "measure"),
        ("field:ev_sec_meas", "label", "Event Sec Meas"),
        ("field:ev_sec_meas", "entity_kind", "event"),
        ("field:ev_sec_meas", "source_attr", "secret_date"),
        ("field:ev_sec_meas", "aggregation", "count_distinct"),
        ("field:ev_sec_meas", "additivity", "non_additive"),
        ("field:ev_sec_meas", "sensitivity", "restricted"),
        ("edge:member_event", "from", "kind:member"),
        ("edge:member_event", "kind", sl.P + "joins"),
        ("edge:member_event", "to", "kind:event"),
        ("edge:member_event", "rule", "member has events"),
        ("edge:member_event", "join_from", "ev_mkey"),
        ("edge:member_event", "cardinality", "one_to_many"),
        ("member:M2", "plan_code", "SILVER"),
        ("member:M2", "m_eff", "2026-01-01"),
        ("event:E1", "ev_code", "EV_A"),
        ("event:E1", "secret_date", secret_day),
        ("event:E1", "ev_mkey", "member:M1", "2026-01-01", "2026-06-30"),
    ], "2026-01-02T00:00Z")
    # Second overlapping approved ev_mkey from a second source (normal multi-source conflict, zero raw SQL)
    sl.admit_rows(cc, "b-3c-ovl", [
        ("event:E1", "ev_mkey", "member:M2", "2026-02-01", "2026-04-30"),
    ], "2026-01-02T01:00Z", source="src-2")
    return cc


def t102_c100_03_a_restricted_date_anchor_changes_no_public_answer():
    """C100-03 (Antigravity): three ways a restricted date reached a public answer. A restricted measure's period_anchor
    made a public locality query ambiguous and named the anchor; a public member.ref_date cleared the 'unlisted - given'
    check for a restricted event.ref_date because the check compared bare attribute names; and the single-owner reverse
    link check ran before that audience check, so its refusal told whether a restricted date fell in an overlap."""
    q = {"measures": ["member_count"], "dimensions": ["service_date"], "audience": "public"}
    clean = sl.plan(_c100_build_3a(False), q, record=False)
    dirty = sl.plan(_c100_build_3a(True), q, record=False)
    check("C100-03a: control: the clean twin answers (%s)" % clean["status"], clean["status"] == "answered")
    check("C100-03a: a restricted measure's anchor changes nothing public (%s, %s)" % (dirty["status"], dirty.get("rows")),
          dirty["status"] == clean["status"] and dirty.get("rows") == clean.get("rows"))
    check("C100-03a: and is never named to public", "secret_date" not in json.dumps(dirty, default=str))
    rr = sl.plan(_c100_build_3a(True), dict(q, audience="restricted"), record=False)
    check("C100-03a: restricted still sees the ambiguity (%s)" % rr["status"], rr["status"] == "refused: ambiguous date anchor")
    c = _c100_base()
    sl.admit_rows(c, "b-3b", [
        ("field:member_ref_date", "role", "dimension"),
        ("field:member_ref_date", "label", "Member Ref Date"),
        ("field:member_ref_date", "entity_kind", "member"),
        ("field:member_ref_date", "source_attr", "ref_date"),
        ("field:member_ref_date", "transform", "none"),
        ("field:member_ref_date", "sensitivity", "public"),
        ("term:ev_code", "meaning", "Event code"),
        ("term:ev_code", "type", "text"),
        ("term:ev_mkey", "meaning", "Event member key"),
        ("term:ev_mkey", "type", "name"),
        ("term:ev_sec_meas", "meaning", "Event secret measure"),
        ("term:ev_sec_meas", "type", "decimal"),
        ("term:ev_sec_meas", "unit", "USD"),
        ("term:ev_sec_meas", "grain", "event"),
        ("term:ev_sec_meas", "period_anchor", "ref_date"),
        ("field:ev_code", "role", "dimension"),
        ("field:ev_code", "label", "Event Code"),
        ("field:ev_code", "entity_kind", "event"),
        ("field:ev_code", "source_attr", "ev_code"),
        ("field:ev_code", "transform", "none"),
        ("field:ev_code", "sensitivity", "public"),
        ("field:ev_mkey", "role", "dimension"),
        ("field:ev_mkey", "label", "Event Member Key"),
        ("field:ev_mkey", "entity_kind", "event"),
        ("field:ev_mkey", "source_attr", "ev_mkey"),
        ("field:ev_mkey", "transform", "none"),
        ("field:ev_mkey", "sensitivity", "public"),
        ("field:ev_sec_meas", "role", "measure"),
        ("field:ev_sec_meas", "label", "Event Sec Meas"),
        ("field:ev_sec_meas", "entity_kind", "event"),
        ("field:ev_sec_meas", "source_attr", "ref_date"),
        ("field:ev_sec_meas", "aggregation", "count_distinct"),
        ("field:ev_sec_meas", "additivity", "non_additive"),
        ("field:ev_sec_meas", "sensitivity", "restricted"),
        ("edge:member_event", "from", "kind:member"),
        ("edge:member_event", "kind", sl.P + "joins"),
        ("edge:member_event", "to", "kind:event"),
        ("edge:member_event", "rule", "member has events"),
        ("edge:member_event", "join_from", "ev_mkey"),
        ("edge:member_event", "cardinality", "one_to_many"),
        ("member:M1", "ref_date", "2026-01-15"),
        ("event:E1", "ev_code", "EV_A"),
        ("event:E1", "ev_mkey", "member:M1", "2026-01-01", "2026-06-30"),
        ("event:E1", "ref_date", "2026-02-01"),
    ], "2026-01-02T00:00Z")
    ctrl = sl.plan(c, {"measures": ["member_count"], "dimensions": ["ev_code"], "audience": "public"}, record=False)
    byp = sl.plan(c, {"measures": ["member_count"], "dimensions": ["ev_code", "member_ref_date"], "audience": "public"}, record=False)
    check("C100-03b: public never reads the restricted event.ref_date anchor, with or without member.ref_date (%s, %s)"
          % (ctrl["status"], byp["status"]), ctrl["status"] == byp["status"] == "answered"
          and [r["member_count"] for r in ctrl["rows"]] == [sum(r["member_count"] for r in byp["rows"])])
    rr = sl.plan(c, {"measures": ["member_count"], "dimensions": ["ev_code"], "audience": "restricted"}, record=False)
    check("C100-03b: restricted reads event.ref_date as the event anchor (%s)" % rr["status"], rr["status"] == "answered")
    q = {"measures": ["member_count"], "dimensions": ["ev_code"], "audience": "public"}
    r_in = sl.plan(_c100_build_3c("2026-03-01"), q, record=False)
    r_out = sl.plan(_c100_build_3c("2026-05-15"), q, record=False)
    check("C100-03c: public reads the same answer wherever the restricted date falls (%s %s vs %s %s)"
          % (r_in["status"], r_in.get("rows"), r_out["status"], r_out.get("rows")),
          (r_in["status"], r_in.get("rows")) == (r_out["status"], r_out.get("rows")) and "secret_date" not in json.dumps([r_in, r_out], default=str))
    rr = sl.plan(_c100_build_3c("2026-03-01"), dict(q, audience="restricted"), record=False)
    check("C100-03c: restricted still sees the reverse-link conflict (%s)" % rr["status"], rr["status"] == "refused: conflicting single-owner reverse link")


def t102_c100_04_a_receipt_is_shown_only_when_its_whole_batch_is_readable():
    """C100-04 (Antigravity): _batch_readable deduplicated on (kind, attr), so a batch touching an open and an unlisted
    surface on the same attribute read as open; it never passed a held value to _attr_readable, so a held gate value
    the audience can't read didn't close the batch; and _attr_readable had no surface case, so trace served an
    unlisted surface."""
    c = _c100_base()
    sl.admit_rows(c, "b-4-init", [
        ("surface:s_open", "tier", "S3"),
        ("surface:s_open", "form", "materialized"),
        ("surface:s_open", "sql_object", "sm_open"),
        ("surface:s_open", "covers", "paid_cents"),
        ("surface:s_open", "covers_kinds", "claim"),
        ("surface:s_secret", "tier", "S3"),
        ("surface:s_secret", "form", "materialized"),
        ("surface:s_secret", "sql_object", "sm_secret"),
        ("surface:s_secret", "covers", "secret_attr"),
        ("surface:s_secret", "covers_kinds", "secret_kind"),
    ], "2026-01-02T00:00Z")
    sl.admit_rows(c, "b-4-collide", [
        ("surface:s_open", "tier", "S2"),
        ("surface:s_secret", "tier", "S4"),
    ], "2026-01-02T01:00Z", finalize=lambda _c: "SECRET_RECEIPT_SURFACE_DETAIL_404")
    sl.admit_rows(c, "b-4-ctrl", [
        ("surface:s_open", "tier", "S3"),
        ("surface:s_secret", "witness", "passed"),
    ], "2026-01-02T02:00Z", finalize=lambda _c: "SECRET_RECEIPT_CTRL_OK")
    sl.admit_rows(c, "b-4-held", [
        ("field:paid", "label", "PaidUpdated"),
        ("field:paid", "sensitivity", "INVALID_SECRET_SENS"),
    ], "2026-01-02T03:00Z", finalize=lambda _c: "SECRET_HELD_GATE_DETAIL_405")

    tr = sl.trace(c, "surface:s_open", sl.P + "tier", audience="public")
    det = [r["detail"] for v in tr["versions"] for r in v["receipt"]]
    check("C100-04a: an open surface's receipt from a batch that also touched an unlisted surface is withheld",
          "SECRET_RECEIPT_SURFACE_DETAIL_404" not in det)
    check("C100-04: control: the batch on distinct attributes is withheld too", "SECRET_RECEIPT_CTRL_OK" not in det)
    tr = sl.trace(c, "field:paid", sl.P + "label", audience="public")
    det = [r["detail"] for v in tr["versions"] for r in v["receipt"]]
    check("C100-04b: a batch holding a gate value public can't read is withheld", "SECRET_HELD_GATE_DETAIL_405" not in det)
    s = sl.trace(c, "surface:s_secret", sl.P + "sql_object", audience="public")
    f = sl.trace(c, "field:secret_field", sl.P + "label", audience="public")
    check("C100-04c: trace of an unlisted surface is refused like a restricted field (%s vs %s)" % (s["status"], f["status"]),
          s["status"] == f["status"] == "refused: audience")
    check("C100-04c: restricted can trace it (%s)" % sl.trace(c, "surface:s_secret", sl.P + "sql_object", audience="restricted")["status"],
          sl.trace(c, "surface:s_secret", sl.P + "sql_object", audience="restricted")["status"] == "ok")


def t102_c100_05_a_one_to_many_edge_is_listed_only_when_its_key_is_readable():
    """C100-05 (Antigravity): for one_to_many, join_from lives on the 'to' kind, but _listable read it on 'from' only.
    A public member.shared_fk listed an edge whose key is the restricted claim.shared_fk, rule and all."""
    c = _c100_base()
    sl.admit_rows(c, "b-5", [
        ("term:m_sfk", "meaning", "Member shared fk"),
        ("term:m_sfk", "type", "name"),
        ("term:c_sfk", "meaning", "Claim secret fk"),
        ("term:c_sfk", "type", "name"),
        ("field:m_sfk", "role", "dimension"),
        ("field:m_sfk", "label", "Member SFK"),
        ("field:m_sfk", "entity_kind", "member"),
        ("field:m_sfk", "source_attr", "shared_fk"),
        ("field:m_sfk", "transform", "none"),
        ("field:m_sfk", "sensitivity", "public"),
        ("field:c_sfk", "role", "dimension"),
        ("field:c_sfk", "label", "Claim Secret SFK"),
        ("field:c_sfk", "entity_kind", "claim"),
        ("field:c_sfk", "source_attr", "shared_fk"),
        ("field:c_sfk", "transform", "none"),
        ("field:c_sfk", "sensitivity", "restricted"),
        ("edge:m_to_c_o2m", "from", "kind:member"),
        ("edge:m_to_c_o2m", "kind", sl.P + "joins"),
        ("edge:m_to_c_o2m", "to", "kind:claim"),
        ("edge:m_to_c_o2m", "rule", "SECRET_O2M_RULE_666"),
        ("edge:m_to_c_o2m", "join_from", "shared_fk"),
        ("edge:m_to_c_o2m", "cardinality", "one_to_many"),
        ("edge:c_to_m_m2o", "from", "kind:claim"),
        ("edge:c_to_m_m2o", "kind", sl.P + "joins"),
        ("edge:c_to_m_m2o", "to", "kind:member"),
        ("edge:c_to_m_m2o", "rule", "SECRET_M2O_RULE"),
        ("edge:c_to_m_m2o", "join_from", "shared_fk"),
        ("edge:c_to_m_m2o", "cardinality", "many_to_one"),
    ], "2026-01-02T00:00Z")
    exp = sl.export_model(c, "2026-01-02T01:00Z", audience="public")
    rels = {r["edge"] for r in exp["relationships"]}
    check("C100-05: control: the many_to_one edge on the restricted key is hidden", "edge:c_to_m_m2o" not in rels)
    check("C100-05: the one_to_many edge on the restricted key is hidden (%s)" % sorted(rels), "edge:m_to_c_o2m" not in rels)
    check("C100-05: its rule never reaches public", "SECRET_O2M_RULE_666" not in json.dumps(exp, default=str))
    check("C100-05: restricted lists it", sl._listable(c, "edge:m_to_c_o2m", "restricted"))


def t102_c100_06_a_scope_expression_is_shown_as_its_mart_kind_reads_it():
    """C100-06 (Antigravity): _ref_shown checked a mart_scope expression's terms with the term gate, not as attributes
    of the mart's scope kind, and _anyattr_shown matched any term (other kinds' and local.sem.* meta-terms). keyset
    refused each with 'deny by default' while trace, object_page and export_model showed it verbatim."""
    c = _c100_base()
    sl.admit_rows(c, "b-6", [
        ("mart:m_pub", "mart_subject", "Public member mart"),
        ("mart:m_pub", "mart_fields", "member_count|plan_code"),
        ("mart:m_pub", "mart_surfaces", "surface:tall"),
        ("mart:m_pub", "mart_scope_kind", "member"),
    ], "2026-01-02T00:00Z")
    p_unm = sl.propose(c, "mart:m_pub", sl.P + "mart_scope", "unmapped_term = 'SECRET_UNMAPPED_5A'", "ai", "2026-01-02T01:00Z")
    p_xk = sl.propose(c, "mart:m_pub", sl.P + "mart_scope", "paid_cents = 'SECRET_CROSS_KIND_5A'", "ai", "2026-01-02T01:01Z")
    p_usd = sl.propose(c, "mart:m_pub", sl.P + "mart_scope", "anyattr(unit=USD)", "ai", "2026-01-02T01:02Z")
    p_meta = sl.propose(c, "mart:m_pub", sl.P + "mart_scope", "anyattr(type=code)", "ai", "2026-01-02T01:03Z")
    p_ctrl = sl.propose(c, "mart:m_pub", sl.P + "mart_scope", "secret_attr = 'SECRET_CTRL'", "ai", "2026-01-02T01:04Z")

    for sub, pid, expr in (("06a", p_unm, "unmapped_term = 'SECRET_UNMAPPED_5A'"), ("06b", p_xk, "paid_cents = 'SECRET_CROSS_KIND_5A'"),
                           ("06c", p_usd, "anyattr(unit=USD)"), ("06d", p_meta, "anyattr(type=code)")):
        ks = sl.keyset(c, expr, "member", audience="public")
        sl._drop_keyset(c, ks)
        tv = sl.trace(c, pid, sl.P + "proposed_value", audience="public")["versions"][0]["value"]
        check("C100-%s: keyset refuses %s for public (%s)" % (sub, expr, ks["status"]), "deny by default" in ks["status"])
        check("C100-%s: so trace doesn't show it (%s)" % (sub, tv), tv != expr and "SECRET_" not in tv)
        page = sl.object_page(c, pid, audience="public")
        check("C100-%s: nor object_page" % sub, expr not in page)
    tv = sl.trace(c, p_ctrl, sl.P + "proposed_value", audience="public")["versions"][0]["value"]
    check("C100-06: control: a restricted attribute stays redacted (%s)" % tv, "not readable by 'public'" in tv)
    ok = sl.propose(c, "mart:m_pub", sl.P + "mart_scope", "plan_code = 'GOLD'", "ai", "2026-01-02T01:05Z")
    tv = sl.trace(c, ok, sl.P + "proposed_value", audience="public")["versions"][0]["value"]
    check("C100-06: a scope public can read is still shown (%s)" % tv, tv == "plan_code = 'GOLD'")


def t102_c100_07_a_pending_restriction_closes_what_reads_the_field():
    """C100-07 (Antigravity): a pending batch restricting field:paid hid the field's own pending rows but not pending
    rows of entities that read it: the term behind it and an edge from it, shown by trace and export_model."""
    c = _c100_base()
    sl.admit_rows(c, "b-7-edge", [
        ("edge:e_open", "from", "field:paid"),
        ("edge:e_open", "kind", sl.P + "use_with"),
        ("edge:e_open", "to", "field:plan_code"),
    ], "2026-01-02T00:00Z")
    sl.admit_rows(c, "b-7-pend", [
        ("field:paid", "sensitivity", "restricted"),
        ("field:paid", "additivity_note", "SECRET_FIELD_NOTE_10"),
        ("term:paid_cents", "blank_meaning", "SECRET_TERM_PAYLOAD_10"),
        ("edge:e_open", "rule", "SECRET_EDGE_RULE_10"),
    ], "2026-01-02T01:00Z", policy={"name": "p", "auto_approve": ()})
    t_fn = sl.trace(c, "field:paid", sl.P + "additivity_note", audience="public")
    t_tb = sl.trace(c, "term:paid_cents", "blank_meaning", audience="public")
    t_er = sl.trace(c, "edge:e_open", "rule", audience="public")
    exp = sl.export_model(c, "2026-01-02T02:00Z", audience="public")
    check("C100-07: control: the field's own pending note is hidden", len(t_fn["versions"]) == 0)
    check("C100-07: the pending term row behind the field is hidden", "SECRET_TERM_PAYLOAD_10" not in json.dumps(t_tb, default=str))
    check("C100-07: the pending edge row from the field is hidden", "SECRET_EDGE_RULE_10" not in json.dumps(t_er, default=str))
    check("C100-07: and export_model's pairings don't carry it", "SECRET_EDGE_RULE_10" not in json.dumps(exp, default=str))
    rt = sl.trace(c, "edge:e_open", "rule", audience="restricted")
    check("C100-07: restricted sees the pending edge rule", "SECRET_EDGE_RULE_10" in json.dumps(rt, default=str))


def t102_c100_08_unreadable_kinds_and_labels_read_as_missing():
    """C100-08 (Antigravity, P2): four oracles. network told a declared restricted link kind from a missing one; stitch
    walked join paths before the key set's audience check; profile counted holds on a field's source without the
    field gate; and a restricted approved field sharing a label turned a public draft refusal into 'audience'."""
    c = _c100_base()
    sl.admit_rows(c, "b-8a", [
        ("field:sl_from", "role", "dimension"),
        ("field:sl_from", "label", "SL From"),
        ("field:sl_from", "entity_kind", "secret_link"),
        ("field:sl_from", "source_attr", "sec_link_a"),
        ("field:sl_from", "transform", "none"),
        ("field:sl_from", "sensitivity", "restricted"),
        ("field:sl_to", "role", "dimension"),
        ("field:sl_to", "label", "SL To"),
        ("field:sl_to", "entity_kind", "secret_link"),
        ("field:sl_to", "source_attr", "sec_link_b"),
        ("field:sl_to", "transform", "none"),
        ("field:sl_to", "sensitivity", "restricted"),
        ("edge:m_to_sk", "from", "kind:member"),
        ("edge:m_to_sk", "kind", sl.P + "joins"),
        ("edge:m_to_sk", "to", "kind:secret_kind"),
        ("edge:m_to_sk", "rule", "member to secret"),
        ("edge:m_to_sk", "join_from", "secret_attr"),
        ("edge:m_to_sk", "cardinality", "many_to_one"),
    ], "2026-01-02T00:00Z")
    n_sec = sl.network(c, "has(plan_code)", "member", "secret_link", "sec_link_a", "sec_link_b", audience="public")
    n_miss = sl.network(c, "has(plan_code)", "member", "missing_link", "sec_link_a", "sec_link_b", audience="public")
    check("C100-08a: a restricted-only link kind reads as missing (%s vs %s)" % (n_sec["status"], n_miss["status"]), n_sec["status"] == n_miss["status"])
    st_sec = sl.stitch(c, {"measures": ["pmpm"], "keyset": {"kind": "secret_kind", "expr": "has(secret_attr)"}, "audience": "public"}, record=False)
    st_miss = sl.stitch(c, {"measures": ["pmpm"], "keyset": {"kind": "missing_kind", "expr": "has(secret_attr)"}, "audience": "public"}, record=False)
    check("C100-08b: a restricted-only key set kind reads as missing (%s vs %s)" % (st_sec["status"], st_miss["status"]), st_sec["status"] == st_miss["status"])
    c = _c100_base()
    sl.admit_rows(c, "b-8c", [
        ("term:risk_code", "meaning", "Risk code"),
        ("term:risk_code", "type", "code"),
        ("term:risk_code", "allowed", "LOW|HIGH"),
        ("term:risk_pub", "meaning", "Risk public"),
        ("term:risk_pub", "type", "text"),
        ("term:risk_sec", "meaning", "Risk restricted"),
        ("term:risk_sec", "type", "code"),
        ("field:risk_pub", "role", "dimension"),
        ("field:risk_pub", "label", "Risk Tier"),
        ("field:risk_pub", "entity_kind", "member"),
        ("field:risk_pub", "source_attr", "risk_code"),
        ("field:risk_pub", "transform", "left3"),
        ("field:risk_pub", "sensitivity", "public"),
        ("field:risk_sec", "role", "dimension"),
        ("field:risk_sec", "label", "Risk Exact"),
        ("field:risk_sec", "entity_kind", "member"),
        ("field:risk_sec", "source_attr", "risk_code"),
        ("field:risk_sec", "transform", "none"),
        ("field:risk_sec", "sensitivity", "restricted"),
        ("member:M1", "risk_code", "LOW"),
        ("member:M2", "risk_code", "UNKNOWN_CODE"),
    ], "2026-01-02T00:00Z")
    exp = sl.export_model(c, "2026-01-02T01:00Z", audience="public")
    f_hc = [f for f in exp["fields"] if f["field"] == "risk_pub"][0]["hold_count"]
    p_hc = exp["profile"]["fields"]["risk_pub"]["held"]
    check("C100-08c: profile's held agrees with the field's hold_count (%s vs %s)" % (p_hc, f_hc), p_hc == f_hc == 0)
    c = _c100_base()
    sl.admit_rows(c, "b-8d-draft", [
        ("term:draft_m", "meaning", "Draft metric"),
        ("term:draft_m", "type", "decimal"),
        ("field:draft_m", "role", "measure"),
        ("field:draft_m", "label", "Shared Label 99"),
        ("field:draft_m", "entity_kind", "claim"),
        ("field:draft_m", "source_attr", "paid_cents"),
        ("field:draft_m", "aggregation", "sum"),
        ("field:draft_m", "additivity", "additive"),
        ("field:draft_m", "sensitivity", "public"),
    ], "2026-01-02T00:00Z", policy={"name": "p", "auto_approve": ()})
    r_before = sl.plan(c, {"measures": ["Shared Label 99"], "audience": "public"}, record=False)
    sl.admit_rows(c, "b-8d-sec", [
        ("term:sec_m9", "meaning", "Secret metric"),
        ("term:sec_m9", "type", "decimal"),
        ("field:sec_m9", "role", "measure"),
        ("field:sec_m9", "label", "Shared Label 99"),
        ("field:sec_m9", "entity_kind", "claim"),
        ("field:sec_m9", "source_attr", "paid_cents"),
        ("field:sec_m9", "aggregation", "sum"),
        ("field:sec_m9", "additivity", "additive"),
        ("field:sec_m9", "sensitivity", "restricted"),
    ], "2026-01-02T01:00Z")
    r_after = sl.plan(c, {"measures": ["Shared Label 99"], "audience": "public"}, record=False)
    check("C100-08d: control: the draft is refused as unapproved (%s)" % r_before["status"], r_before["status"] == "refused: unapproved definition")
    check("C100-08d: a restricted field with the same label changes nothing public (%s)" % r_after["status"], r_after["status"] == r_before["status"])


def _pr136_build_ag01(secret_day, measure_sens="public", sec_term=False, reader="restricted", overlap=True):
    """PR136-AG-01 fixture (Antigravity): a public event measure anchored on event.ref_date, which a restricted field
    reads (an incomplete definition, as Antigravity's; with sec_term an approved one); a public member.ref_date; an
    event whose member link overlaps two members in Feb-Apr. PR136-R2-01: reader=None reads event.ref_date with no
    field at all (unmapped), reader="public" with a public one; overlap=False leaves the second member link out."""
    c = _c100_base()
    rows = [("term:ev_sec_date", "meaning", "Event secret date"), ("term:ev_sec_date", "type", "date")] if sec_term else []
    rows += [("field:member_ref_date", "role", "dimension"), ("field:member_ref_date", "label", "Member Ref Date"),
            ("field:member_ref_date", "entity_kind", "member"), ("field:member_ref_date", "source_attr", "ref_date"),
            ("field:member_ref_date", "transform", "none"), ("field:member_ref_date", "sensitivity", "public"),
            ("term:ev_code", "meaning", "Event code"), ("term:ev_code", "type", "text"),
            ("term:ev_mkey", "meaning", "Event member key"), ("term:ev_mkey", "type", "name"),
            ("term:ev_pub_m", "meaning", "Event pub meas"), ("term:ev_pub_m", "type", "integer"),
            ("term:ev_pub_m", "grain", "event"), ("term:ev_pub_m", "period_anchor", "ref_date")]
    for name, role, src, sens in (("ev_code", "dimension", "ev_code", "public"), ("ev_mkey", "dimension", "ev_mkey", "public"),
                                  ("ev_pub_m", "measure", "ev_code", measure_sens), ("ev_sec_date", "dimension", "ref_date", reader)):
        if sens is None:
            continue
        rows += [("field:" + name, "role", role), ("field:" + name, "label", name.upper()), ("field:" + name, "entity_kind", "event"),
                 ("field:" + name, "source_attr", src), ("field:" + name, "sensitivity", sens)]
        rows += [("field:" + name, "aggregation", "count_distinct"), ("field:" + name, "additivity", "non_additive")] if role == "measure" \
            else [("field:" + name, "transform", "none")]
    rows += [("edge:member_event", "from", "kind:member"), ("edge:member_event", "kind", sl.P + "joins"),
             ("edge:member_event", "to", "kind:event"), ("edge:member_event", "rule", "member has events"),
             ("edge:member_event", "join_from", "ev_mkey"), ("edge:member_event", "cardinality", "one_to_many"),
             ("member:M1", "ref_date", "2026-01-15"), ("member:M2", "plan_code", "SILVER"), ("member:M2", "m_eff", "2026-01-01"),
             ("event:E1", "ev_code", "EV_A"), ("event:E1", "ref_date", secret_day),
             ("event:E1", "ev_mkey", "member:M1", "2026-01-01", "2026-06-30")]
    sl.admit_rows(c, "b-ag01", rows, "2026-01-02T00:00Z")
    if overlap:
        sl.admit_rows(c, "b-ag01-ovl", [("event:E1", "ev_mkey", "member:M2", "2026-02-01", "2026-04-30")], "2026-01-02T01:00Z", source="src-2")
    return c


def t103_pr136_ag01_an_anchor_a_restricted_field_reads_is_never_chosen():
    """PR136-AG-01 (Antigravity, P1): _kind_date_anchor checked the field gate of the measure whose period_anchor it
    took, never the anchor attribute on its kind. A public measure anchored on event.ref_date, which a restricted field
    reads, chose it: with public member.ref_date in the question Q8's attribute-name check passed and the answer moved
    with the restricted date; without it the reverse-link conflict check, and on claim the ambiguity check, answered for
    it. An anchor a field the audience can't read reads on that kind is no anchor for that audience."""
    q2 = {"measures": ["member_count"], "dimensions": ["ev_code", "member_ref_date"], "audience": "public"}
    for st in (False, True):
        a_in = sl.plan(_pr136_build_ag01("2026-05-15", sec_term=st), q2, record=False)
        a_out = sl.plan(_pr136_build_ag01("2026-08-15", sec_term=st), q2, record=False)
        check("AG-01a: public reads the same answer wherever the restricted event date falls (%s; %s %s vs %s %s)"
              % ("approved reader" if st else "incomplete reader", a_in["status"], a_in.get("rows"), a_out["status"], a_out.get("rows")),
              (a_in["status"], a_in.get("rows")) == (a_out["status"], a_out.get("rows")))
    c = _pr136_build_ag01("2026-05-15", sec_term=True)
    check("AG-01: the approved twin's reader is approved", sl.field(c, "ev_sec_date")["approval"] == "approved")
    q1 = dict(q2, dimensions=["ev_code"])
    b_in, b_out = sl.plan(_pr136_build_ag01("2026-03-01"), q1, record=False), sl.plan(_pr136_build_ag01("2026-05-15"), q1, record=False)
    check("AG-01b: the reverse-link conflict check doesn't read it (%s vs %s)" % (b_in["status"], b_out["status"]),
          (b_in["status"], b_in.get("rows")) == (b_out["status"], b_out.get("rows")))
    ctrl = sl.plan(_pr136_build_ag01("2026-03-01", measure_sens="restricted"), q1, record=False)
    check("AG-01: control: the same answer as when the measure itself is restricted (%s vs %s)" % (b_in["status"], ctrl["status"]),
          (b_in["status"], b_in.get("rows")) == (ctrl["status"], ctrl.get("rows")))
    rr = sl.plan(_pr136_build_ag01("2026-03-01"), dict(q1, audience="restricted"), record=False)
    check("AG-01b: restricted still sees the conflict (%s)" % rr["status"], rr["status"] == "refused: conflicting single-owner reverse link")

    def amb(with_measure):
        c = _c100_base()
        rows = [("edge:member_claim", "from", "kind:member"), ("edge:member_claim", "kind", sl.P + "joins"),
                ("edge:member_claim", "to", "kind:claim"), ("edge:member_claim", "rule", "member has claims"),
                ("edge:member_claim", "join_from", "member_key"), ("edge:member_claim", "cardinality", "one_to_many"),
                ("claim:C1", "member_key", "member:M1", "2026-01-01", "2026-12-31"), ("claim:C1", "secret_date", "2026-01-15"),
                ("field:sec_d_claim", "role", "dimension"), ("field:sec_d_claim", "label", "Secret Claim Date"),
                ("field:sec_d_claim", "entity_kind", "claim"), ("field:sec_d_claim", "source_attr", "secret_date"),
                ("field:sec_d_claim", "transform", "none"), ("field:sec_d_claim", "sensitivity", "restricted")]
        if with_measure:
            rows += [("term:pub_m_sec_anc", "meaning", "Pub m sec anc"), ("term:pub_m_sec_anc", "type", "decimal"),
                     ("term:pub_m_sec_anc", "period_anchor", "secret_date"),
                     ("field:pub_m_sec_anc", "role", "measure"), ("field:pub_m_sec_anc", "label", "Pub M Sec Anc"),
                     ("field:pub_m_sec_anc", "entity_kind", "claim"), ("field:pub_m_sec_anc", "source_attr", "paid_cents"),
                     ("field:pub_m_sec_anc", "aggregation", "sum"), ("field:pub_m_sec_anc", "additivity", "additive"),
                     ("field:pub_m_sec_anc", "sensitivity", "public")]
        sl.admit_rows(c, "b-ag01-amb", rows, "2026-01-02T00:00Z")
        return c
    q = {"measures": ["member_count"], "dimensions": ["service_date"], "audience": "public"}
    clean, dirty = sl.plan(amb(False), q, record=False), sl.plan(amb(True), q, record=False)
    check("AG-01c: a public measure on a restricted anchor makes nothing ambiguous for public (%s vs %s)" % (dirty["status"], clean["status"]),
          (dirty["status"], dirty.get("rows")) == (clean["status"], clean.get("rows")) and "secret_date" not in json.dumps(dirty, default=str))
    rr = sl.plan(amb(True), dict(q, audience="restricted"), record=False)
    check("AG-01c: restricted still sees the ambiguity (%s)" % rr["status"], rr["status"] == "refused: ambiguous date anchor")


def t103_pr136_ag02_a_scope_refused_otherwise_for_the_widest_audience_is_still_denied():
    """PR136-AG-02 (Antigravity, P1): _mart_denied read any refusal the widest audience also got as the steward's broken
    mart, so a scope failing on a hidden flag for public and on a missing key for the widest audience named the hidden
    flag in plan and answered 'outside the mart' in stitch. Only the same refusal keeps its diagnostic."""
    c = _c100_base()
    sl.admit_rows(c, "b-ag02", [
        ("member:M_SEC_ONLY", "secret_attr", "ONLY_RESTRICTED"),
        ("flag:f_secret_named_1b", "flag_label", "Secret Flag"), ("flag:f_secret_named_1b", "flag_kind", "member"),
        ("flag:f_secret_named_1b", "flag_sensitivity", "public"), ("flag:f_secret_named_1b", "flag_keys", "member:M_SEC_ONLY"),
        ("flag:f_broken_missing", "flag_label", "Broken Flag"), ("flag:f_broken_missing", "flag_kind", "member"),
        ("flag:f_broken_missing", "flag_sensitivity", "public"), ("flag:f_broken_missing", "flag_keys", "member:M_NEVER_EXISTED"),
        ("mart:m_dual", "mart_subject", "Mart Dual"), ("mart:m_dual", "mart_fields", "paid"),
        ("mart:m_dual", "mart_surfaces", "surface:tall"), ("mart:m_dual", "mart_scope_kind", "member"),
        ("mart:m_dual", "mart_scope", "flag(f_secret_named_1b) and flag(f_broken_missing)"),
        ("mart:m_single", "mart_subject", "Mart Single"), ("mart:m_single", "mart_fields", "paid"),
        ("mart:m_single", "mart_surfaces", "surface:tall"), ("mart:m_single", "mart_scope_kind", "member"),
        ("mart:m_single", "mart_scope", "flag(f_secret_named_1b)"),
    ], "2026-01-02T00:00Z")
    p = sl.plan(c, {"measures": ["paid"], "mart": "m_dual", "audience": "public"}, record=False)
    s = sl.stitch(c, {"measures": ["pmpm"], "mart": "m_dual", "audience": "public"}, record=False)
    ctrl = sl.plan(c, {"measures": ["paid"], "mart": "m_single", "audience": "public"}, record=False)
    check("AG-02: control: the single-flag mart reads as unknown (%s)" % ctrl["status"], ctrl["status"] == "refused: unknown mart")
    check("AG-02: the dual-failure mart reads as unknown in plan and stitch (%s, %s)" % (p["status"], s["status"]),
          p["status"] == s["status"] == "refused: unknown mart")
    check("AG-02: and never names the hidden flag", "f_secret_named_1b" not in json.dumps([p, s], default=str))
    w = sl.plan(c, {"measures": ["paid"], "mart": "m_dual", "audience": max(sl.AUDIENCE, key=sl.AUDIENCE.get)}, record=False)
    check("AG-02: the widest audience keeps the steward's diagnostic (%s)" % w["status"], w["status"] != "refused: unknown mart")


def t103_pr136_ag03_a_pending_restriction_closes_every_dependent_pending_row():
    """PR136-AG-03 (Antigravity, P1): the pending gate widened the entity's own gate attributes only. Every gate it
    reached (a note's subject, a value page's field, a mart's and a flag's fields, a proposal's subject, an edge's join
    key, its term and flag endpoints) read the approved gate, so a batch restricting field:paid and field:member_key
    showed their pending rows. Inside the pending gate every reading now reads the whole history."""
    c = _c100_base()
    sl.admit_rows(c, "b-ag03-setup", [
        ("note:n_paid", "subject", "field:paid"), ("note:n_paid", "note_kind", "caveat"), ("note:n_paid", "note_text", "Public caveat"),
        ("dimval:dv_paid", "dim_field", "paid"), ("dimval:dv_paid", "dim_value", "100"), ("dimval:dv_paid", "label", "100"),
        ("dimval:dv_paid", "value_meaning", "Public meaning"),
        ("mart:m_paid", "mart_subject", "Public paid mart"), ("mart:m_paid", "mart_fields", "paid"), ("mart:m_paid", "mart_surfaces", "surface:tall"),
        ("flag:f_paid", "flag_label", "Public paid flag"), ("flag:f_paid", "flag_kind", "claim"), ("flag:f_paid", "flag_sensitivity", "public"),
        ("flag:f_paid", "flag_fields", "paid"), ("flag:f_paid", "flag_keys", "claim:C1"),
        ("edge:e_open_ctrl", "from", "field:paid"), ("edge:e_open_ctrl", "kind", sl.P + "use_with"),
        ("edge:e_open_ctrl", "to", "field:plan_code"), ("edge:e_open_ctrl", "rule", "Public pairing"),
        ("edge:e_term_end", "from", "term:paid_cents"), ("edge:e_term_end", "kind", sl.P + "use_with"),
        ("edge:e_term_end", "to", "term:service_date"), ("edge:e_term_end", "rule", "Public term edge"),
        ("edge:e_flag_end", "from", "flag:f_paid"), ("edge:e_flag_end", "kind", sl.P + "use_with"),
        ("edge:e_flag_end", "to", "kind:claim"), ("edge:e_flag_end", "rule", "Public flag edge"),
        ("note:n_open", "subject", "field:plan_code"), ("note:n_open", "note_kind", "caveat"), ("note:n_open", "note_text", "Open caveat"),
    ], "2026-01-02T00:00Z")
    pid = sl.propose(c, "field:paid", sl.P + "label", "Paid Public Proposal", "steward", "2026-01-02T00:30Z")
    sl.admit_rows(c, "b-ag03-pend", [
        ("field:paid", "sensitivity", "restricted"), ("field:member_key", "sensitivity", "restricted"),
        ("edge:e_open_ctrl", "rule", "SECRET_CTRL_PAIRING"),
        ("edge:claim_member", "rule", "SECRET_PENDING_JOIN_EDGE_705"),
        ("edge:e_term_end", "rule", "SECRET_PENDING_TERM_EDGE_706"),
        ("edge:e_flag_end", "rule", "SECRET_PENDING_FLAG_EDGE_707"),
        ("note:n_paid", "note_text", "SECRET_PENDING_NOTE_701"),
        ("dimval:dv_paid", "value_meaning", "SECRET_PENDING_DIMVAL_702"),
        ("mart:m_paid", "mart_subject", "SECRET_PENDING_MART_703"),
        ("flag:f_paid", "flag_label", "SECRET_PENDING_FLAG_704"),
        (pid, "proposed_value", "SECRET_PENDING_PROP_709"),
    ], "2026-01-02T01:00Z", policy={"name": "p", "auto_approve": ()})
    sl.admit_rows(c, "b-ag03-open", [("note:n_open", "note_text", "OPEN_PENDING_NOTE")], "2026-01-02T02:00Z",
                  policy={"name": "p", "auto_approve": ()})
    cases = [("edge:claim_member", "rule", "705"), ("edge:e_term_end", "rule", "706"), ("edge:e_flag_end", "rule", "707"),
             ("edge:e_open_ctrl", "rule", "CTRL"), ("note:n_paid", sl.P + "note_text", "701"),
             ("dimval:dv_paid", sl.P + "value_meaning", "702"), ("mart:m_paid", sl.P + "mart_subject", "703"),
             ("flag:f_paid", sl.P + "flag_label", "704"), (pid, sl.P + "proposed_value", "709")]
    for ent, attr, tag in cases:
        out = json.dumps([sl.trace(c, ent, attr, audience="public"), sl.object_page(c, ent, audience="public")], default=str)
        check("AG-03: %s's pending row is hidden from public (%s)" % (ent, tag), "SECRET_" not in out)
    rt = json.dumps([sl.trace(c, e, a, audience="restricted") for e, a, _t in cases], default=str)
    check("AG-03: restricted sees every pending row", all(("SECRET_PENDING_" in rt and t in rt) for _e, _a, t in cases if t != "CTRL"))
    op = json.dumps(sl.trace(c, "note:n_open", sl.P + "note_text", audience="public"), default=str)
    check("AG-03: control: a pending note about an open field stays shown", "OPEN_PENDING_NOTE" in op)


def t103_pr136_ag04_a_held_gate_value_or_reference_closes_its_batch():
    """PR136-AG-04 (Antigravity, P1): _attr_readable passed edge and surface rows on the entity's gate alone, so a held
    cardinality or form outside its codes showed its batch's receipt; and _batch_readable never read reference values,
    so field:paid deprecated_by=secret_field showed it. A row is read with its own value, a code outside its term's
    list closed below the widest audience, and a reference the audience would see as a placeholder closes the batch."""
    c = _c100_base()
    sl.admit_rows(c, "b-ag04-init", [
        ("surface:s_pub", "tier", "S3"), ("surface:s_pub", "form", "materialized"), ("surface:s_pub", "sql_object", "sm_pub"),
        ("surface:s_pub", "covers", "paid_cents"), ("surface:s_pub", "covers_kinds", "claim"),
    ], "2026-01-02T00:00Z")
    sl.admit_rows(c, "b-ag04-edge", [("edge:claim_member", "rule", "claim belongs to member v2"),
                                     ("edge:claim_member", "cardinality", "INVALID_SECRET_CARDINALITY")],
                  "2026-01-02T01:00Z", finalize=lambda _c: "SECRET_EDGE_HELD_RECEIPT_444")
    sl.admit_rows(c, "b-ag04-surf", [("surface:s_pub", "tier", "S2"), ("surface:s_pub", "form", "INVALID_SECRET_FORM")],
                  "2026-01-02T02:00Z", finalize=lambda _c: "SECRET_SURF_HELD_RECEIPT_445")
    sl.admit_rows(c, "b-ag04-ref", [("field:paid", "label", "Paid V3"), ("field:paid", "deprecated_by", "secret_field")],
                  "2026-01-02T03:00Z", policy={"name": "p", "auto_approve": ()}, finalize=lambda _c: "SECRET_REF_RECEIPT_446")
    sl.admit_rows(c, "b-ag04-open", [("surface:s_pub", "tier", "S1")], "2026-01-02T04:00Z", finalize=lambda _c: "OPEN_SURF_RECEIPT_447")
    for batch, aud, want in (("b-ag04-edge", "public", False), ("b-ag04-surf", "public", False), ("b-ag04-ref", "public", False),
                             ("b-ag04-open", "public", True), ("b-ag04-ref", "restricted", True)):
        got = sl._batch_readable(c, batch, aud)
        check("AG-04: %s is %sreadable by %s (%s)" % (batch, "" if want else "not ", aud, got), got is want)
    out = json.dumps([sl.trace(c, "edge:claim_member", "rule", audience="public"), sl.trace(c, "surface:s_pub", sl.P + "tier", audience="public"),
                      sl.trace(c, "field:paid", sl.P + "label", audience="public")], default=str)
    check("AG-04: no withheld receipt reaches public", "SECRET_" not in out)
    check("AG-04: control: the open batch's receipt is shown", "OPEN_SURF_RECEIPT_447" in out)


def t103_pr136_ag05_a_hop_or_via_attribute_no_kind_reads_is_redacted():
    """PR136-AG-05 (Antigravity, P1): hop filters and via() paths kept the term gate alone (kinds=()), so an unmapped
    term or a local.sem.* meta-term no field reads on any kind, which keyset() refuses, was shown in a stored scope.
    Each attribute the expression reads must be readable on some declared kind, and a hop's anyattr() must match a term
    read on one."""
    c = _c100_base()
    sl.admit_rows(c, "b-ag05", [("mart:m_pub", "mart_subject", "Public member mart"), ("mart:m_pub", "mart_fields", "member_count|plan_code"),
                                ("mart:m_pub", "mart_surfaces", "surface:tall"), ("mart:m_pub", "mart_scope_kind", "member")], "2026-01-02T00:00Z")
    for i, expr in enumerate(("via(~member_key{unmapped_term = 'SECRET_HOP_UNMAPPED'})", "via(~member_key{anyattr(type=code)})",
                              "via(~member_key/unmapped_term) = 'SECRET_VIA_LEAF'")):
        ks = sl.keyset(c, expr, "member", audience="public")
        sl._drop_keyset(c, ks)
        pid = sl.propose(c, "mart:m_pub", sl.P + "mart_scope", expr, "ai", "2026-01-02T01:0%dZ" % i)
        tv = sl.trace(c, pid, sl.P + "proposed_value", audience="public")["versions"][0]["value"]
        check("AG-05: keyset refuses %s (%s)" % (expr, ks["status"]), "deny by default" in ks["status"])
        check("AG-05: so trace redacts it (%s)" % tv, tv != expr and "SECRET_" not in tv)
        check("AG-05: and object_page", expr not in sl.object_page(c, pid, audience="public"))
    ok = "via(~member_key{paid_cents = '100'})"
    pid = sl.propose(c, "mart:m_pub", sl.P + "mart_scope", ok, "ai", "2026-01-02T01:09Z")
    tv = sl.trace(c, pid, sl.P + "proposed_value", audience="public")["versions"][0]["value"]
    check("AG-05: control: a hop on an attribute a public field reads stays shown (%s)" % tv, tv == ok)


def t103_pr136_ag06_a_parent_level_reads_its_group_of_chain_everywhere():
    """PR136-AG-06 (Antigravity, P2): the field gate didn't read group_of (only plan and profile walked the chain), so a
    mart publishing a public parent of a restricted code answered with its subject and export_model listed the parent
    that profile left out. group_of is a gate attribute of the field now (entity-gate-attrs.csv)."""
    c = _c100_base()
    sl.admit_rows(c, "b-ag06", [
        ("field:code_secret", "role", "dimension"), ("field:code_secret", "label", "Secret Code"),
        ("field:code_secret", "entity_kind", "claim"), ("field:code_secret", "source_attr", "diag_code"),
        ("field:code_secret", "transform", "none"), ("field:code_secret", "sensitivity", "restricted"),
        ("field:diag_group", "role", "dimension"), ("field:diag_group", "label", "Diag Group"),
        ("field:diag_group", "entity_kind", "claim"), ("field:diag_group", "source_attr", "diag_code"),
        ("field:diag_group", "transform", "parent"), ("field:diag_group", "group_of", "code_secret"),
        ("field:diag_group", "sensitivity", "public"),
        ("mart:m_parent", "mart_subject", "SECRET_MART_WITH_PARENT_FIELD"), ("mart:m_parent", "mart_fields", "paid|diag_group"),
        ("mart:m_parent", "mart_surfaces", "surface:tall"),
        ("mart:m_direct", "mart_subject", "Direct Restricted Mart"), ("mart:m_direct", "mart_fields", "paid|code_secret"),
        ("mart:m_direct", "mart_surfaces", "surface:tall"),
    ], "2026-01-02T00:00Z")
    pm = sl.plan(c, {"measures": ["paid"], "mart": "m_parent", "audience": "public"}, record=False)
    pd = sl.plan(c, {"measures": ["paid"], "mart": "m_direct", "audience": "public"}, record=False)
    check("AG-06: control: the mart publishing the restricted code reads as unknown (%s)" % pd["status"], pd["status"] == "refused: unknown mart")
    check("AG-06: so does the mart publishing its parent (%s)" % pm["status"], pm["status"] == "refused: unknown mart"
          and "SECRET_MART" not in json.dumps(pm, default=str))
    exp = sl.export_model(c, "2026-01-02T01:00Z", audience="public")
    check("AG-06: export_model's fields agree with its profile on the parent",
          not any(f["field"] == "diag_group" for f in exp["fields"]) and "diag_group" not in exp["profile"]["fields"])
    rr = sl.plan(c, {"measures": ["paid"], "mart": "m_parent", "audience": "restricted"}, record=False)
    check("AG-06: restricted reads the mart (%s)" % rr["status"], rr["status"] == "answered")


def t104_pr136_r2_01_an_unmapped_intermediate_anchor_is_never_chosen():
    """PR136-R2-01 (Antigravity, P1): _anchor_open was all() over the fields reading the anchor on its kind, True over
    none, so a public measure anchored on event.ref_date, which no field reads (deny by default), made a public locality
    question read it: rows moved with it even with no date in the question, the reverse-link conflict check answered for
    it, and on claim an unmapped secret_date made a public question ambiguous. An intermediate anchor needs an approved
    field the audience reads (_readable) as well."""
    q1 = {"measures": ["member_count"], "dimensions": ["ev_code"], "audience": "public"}
    a_in = sl.plan(_pr136_build_ag01("2026-05-15", reader=None, overlap=False), q1, record=False)
    a_out = sl.plan(_pr136_build_ag01("2026-08-15", reader=None, overlap=False), q1, record=False)
    check("R2-01a: public reads the same answer wherever the unmapped event date falls (%s %s vs %s %s)"
          % (a_in["status"], a_in.get("rows"), a_out["status"], a_out.get("rows")),
          (a_in["status"], a_in.get("rows")) == (a_out["status"], a_out.get("rows")))
    b_in = sl.plan(_pr136_build_ag01("2026-03-01", reader=None), q1, record=False)
    b_out = sl.plan(_pr136_build_ag01("2026-05-15", reader=None), q1, record=False)
    check("R2-01b: the reverse-link conflict check doesn't read it (%s vs %s)" % (b_in["status"], b_out["status"]),
          (b_in["status"], b_in.get("rows")) == (b_out["status"], b_out.get("rows")))
    widest = max(sl.AUDIENCE, key=sl.AUDIENCE.get)
    for aud, want in (("internal", "answered"), (widest, "refused: conflicting single-owner reverse link")):
        got = sl.plan(_pr136_build_ag01("2026-03-01", reader=None), dict(q1, audience=aud), record=False)["status"]
        check("R2-01b: closed below the widest audience: %s gets %s (%s)" % (aud, want, got), got == want)
    p_in = sl.plan(_pr136_build_ag01("2026-05-15", reader="public", sec_term=True, overlap=False), q1, record=False)
    p_out = sl.plan(_pr136_build_ag01("2026-08-15", reader="public", sec_term=True, overlap=False), q1, record=False)
    check("R2-01: control: an approved public field reading event.ref_date still anchors the join (%s vs %s)" % (p_in.get("rows"), p_out.get("rows")),
          p_in["status"] == p_out["status"] == "answered" and p_in["rows"] != p_out["rows"])
    pc = sl.plan(_pr136_build_ag01("2026-03-01", reader="public", sec_term=True), q1, record=False)
    check("R2-01: control: and its conflict check (%s)" % pc["status"], pc["status"] == "refused: conflicting single-owner reverse link")

    def amb(with_measure):
        c = _c100_base()
        rows = [("edge:member_claim", "from", "kind:member"), ("edge:member_claim", "kind", sl.P + "joins"),
                ("edge:member_claim", "to", "kind:claim"), ("edge:member_claim", "rule", "member has claims"),
                ("edge:member_claim", "join_from", "member_key"), ("edge:member_claim", "cardinality", "one_to_many"),
                ("claim:C1", "member_key", "member:M1", "2026-01-01", "2026-12-31"), ("claim:C1", "secret_date", "2026-01-15")]
        if with_measure:
            rows += [("term:pub_m_unmap", "meaning", "Pub m unmap"), ("term:pub_m_unmap", "type", "decimal"),
                     ("term:pub_m_unmap", "period_anchor", "secret_date"),
                     ("field:pub_m_unmap", "role", "measure"), ("field:pub_m_unmap", "label", "Pub M Unmap"),
                     ("field:pub_m_unmap", "entity_kind", "claim"), ("field:pub_m_unmap", "source_attr", "paid_cents"),
                     ("field:pub_m_unmap", "aggregation", "sum"), ("field:pub_m_unmap", "additivity", "additive"),
                     ("field:pub_m_unmap", "sensitivity", "public")]
        sl.admit_rows(c, "b-r2-01-amb", rows, "2026-01-02T00:00Z")
        return c
    q = {"measures": ["member_count"], "dimensions": ["service_date"], "audience": "public"}
    clean, dirty = sl.plan(amb(False), q, record=False), sl.plan(amb(True), q, record=False)
    check("R2-01c: a public measure on an unmapped anchor makes nothing ambiguous (%s vs %s)" % (dirty["status"], clean["status"]),
          (dirty["status"], dirty.get("rows")) == (clean["status"], clean.get("rows")) and "secret_date" not in json.dumps(dirty, default=str))


def _pr136_code_pub_rows(group_of, label="Diag Group", sens_pub="public"):
    return [("term:code_pub", "meaning", "Public diag code"), ("term:code_pub", "type", "text"),
            ("field:code_pub", "role", "dimension"), ("field:code_pub", "label", "Public Code"),
            ("field:code_pub", "entity_kind", "claim"), ("field:code_pub", "source_attr", "diag_code"),
            ("field:code_pub", "transform", "none"), ("field:code_pub", "sensitivity", sens_pub),
            ("field:code_secret", "role", "dimension"), ("field:code_secret", "label", "Secret Code"),
            ("field:code_secret", "entity_kind", "claim"), ("field:code_secret", "source_attr", "diag_code"),
            ("field:code_secret", "transform", "none"), ("field:code_secret", "sensitivity", "restricted"),
            ("field:diag_group", "role", "dimension"), ("field:diag_group", "label", label),
            ("field:diag_group", "entity_kind", "claim"), ("field:diag_group", "source_attr", "diag_code"),
            ("field:diag_group", "transform", "parent"), ("field:diag_group", "group_of", group_of),
            ("field:diag_group", "sensitivity", "public")]


def t104_pr136_r2_02_a_parent_chain_is_read_pending_and_historical():
    """PR136-R2-02 (Antigravity, P1): the pending field gate (PENDING_READINGS['entity']) never read the parent chain;
    _chain_readable read field()'s current approved chain only. A pending batch restricting a parent's group_of field,
    or pointing group_of at a restricted field, showed the parent's pending label and a mart's pending subject; a parent
    that grouped a restricted code at t1 and a public one at t2 showed its t1 label and answered a mart read at t1."""
    pub = "public"
    # (a) a pending batch restricts the group_of field
    c = _c100_base()
    sl.admit_rows(c, "b-2a", _pr136_code_pub_rows("code_pub"), "2026-01-02T00:00Z")
    sl.admit_rows(c, "b-2a-pend", [("field:code_pub", "sensitivity", "restricted"), ("field:diag_group", "label", "SECRET_PENDING_PARENT_LABEL_801")],
                  "2026-01-02T01:00Z", policy={"name": "p", "auto_approve": ()})
    out = json.dumps([sl.trace(c, "field:diag_group", sl.P + "label", audience=pub), sl.object_page(c, "field:diag_group", audience=pub)], default=str)
    check("R2-02a: a pending restriction of the group_of field hides the parent's pending label", "SECRET_" not in out)
    check("R2-02a: restricted sees it", "SECRET_PENDING_PARENT_LABEL_801" in json.dumps(
        sl.trace(c, "field:diag_group", sl.P + "label", audience="restricted"), default=str))
    check("R2-02a: the approved parent stays listed (its approved chain is public)", sl._listable(c, "field:diag_group", pub))
    # (b) a pending batch repoints group_of at the restricted field
    c = _c100_base()
    sl.admit_rows(c, "b-2b", _pr136_code_pub_rows("code_pub") + [
        ("mart:m_dg", "mart_subject", "Public DG Mart"), ("mart:m_dg", "mart_fields", "paid|diag_group"), ("mart:m_dg", "mart_surfaces", "surface:tall"),
    ], "2026-01-02T00:00Z")
    sl.admit_rows(c, "b-2b-pend", [("field:diag_group", "group_of", "code_secret"), ("field:diag_group", "label", "SECRET_PENDING_GROUPOF_LABEL_803"),
                                   ("mart:m_dg", "mart_subject", "SECRET_PENDING_GROUPOF_MART_804")],
                  "2026-01-02T01:00Z", policy={"name": "p", "auto_approve": ()})
    out = json.dumps([sl.trace(c, "field:diag_group", sl.P + "label", audience=pub), sl.trace(c, "mart:m_dg", sl.P + "mart_subject", audience=pub),
                      sl.object_page(c, "field:diag_group", audience=pub), sl.object_page(c, "mart:m_dg", audience=pub)], default=str)
    check("R2-02b: a pending group_of switch hides the parent's pending label and the mart's pending subject", "SECRET_" not in out)
    check("R2-02b: control: the approved mart still answers public (%s)" % sl.plan(c, {"measures": ["paid"], "mart": "m_dg", "audience": pub}, record=False)["status"],
          sl.plan(c, {"measures": ["paid"], "mart": "m_dg", "audience": pub}, record=False)["status"] == "answered")
    # (c) group_of was the restricted field at t1, the public one at t2
    c = _c100_base()
    sl.admit_rows(c, "b-2c-t1", _pr136_code_pub_rows("code_secret", label="SECRET_HIST_PARENT_LABEL_805") + [
        ("mart:m_hist_dg", "mart_subject", "SECRET_HIST_PARENT_MART_806"), ("mart:m_hist_dg", "mart_fields", "paid|diag_group"),
        ("mart:m_hist_dg", "mart_surfaces", "surface:tall"),
    ], "2026-01-02T00:00Z")
    sl.admit_rows(c, "b-2c-t2", [("field:diag_group", "label", "Public DG Now"), ("field:diag_group", "group_of", "code_pub"),
                                 ("mart:m_hist_dg", "mart_subject", "Public Mart Now")], "2026-01-03T00:00Z")
    p1 = sl.plan(c, {"measures": ["paid"], "mart": "m_hist_dg", "known_at": "2026-01-02T01:00Z", "audience": pub}, record=False)
    out = json.dumps([sl.trace(c, "field:diag_group", sl.P + "label", audience=pub), p1, sl.object_page(c, "field:diag_group", audience=pub)], default=str)
    check("R2-02c: the parent's restricted-era label and mart stay hidden after it is repointed (%s)" % p1["status"],
          "SECRET_" not in out and p1["status"] == "refused: unknown mart")
    check("R2-02c: so the parent stays unlisted, as plan reads it", not sl._listable(c, "field:diag_group", pub) and sl.plan(
        c, {"measures": ["paid"], "dimensions": ["diag_group"], "audience": pub}, record=False)["status"] != "answered")
    rr = sl.plan(c, {"measures": ["paid"], "mart": "m_hist_dg", "known_at": "2026-01-02T01:00Z", "audience": "restricted"}, record=False)
    check("R2-02c: restricted reads the t1 mart (%s)" % rr["status"], rr["status"] == "answered")
    # control: a parent that only ever grouped public fields is listed and answers
    c = _c100_base()
    sl.admit_rows(c, "b-2-ctrl", _pr136_code_pub_rows("code_pub"), "2026-01-02T00:00Z")
    pc = sl.plan(c, {"measures": ["paid"], "dimensions": ["diag_group"], "audience": pub}, record=False)
    check("R2-02: control: a public-only parent is listed (%s)" % pc["status"], sl._listable(c, "field:diag_group", pub) and pc["status"] != "refused: audience")


def t104_pr136_r2_03_a_held_code_on_any_model_entity_closes_its_batch():
    """PR136-R2-03 (Antigravity, P2): the code check (a value outside its term's list closes below the widest audience)
    ran for edges and surfaces only, so a held field aggregation or note kind showed its batch's receipt."""
    c = _c100_base()
    sl.admit_rows(c, "b-r2-03-f", [("field:paid", "label", "Paid v2"), ("field:paid", "aggregation", "INVALID_SECRET_AGG")],
                  "2026-01-02T01:00Z", finalize=lambda _c: "SECRET_FIELD_HELD_RECEIPT_902")
    sl.admit_rows(c, "b-r2-03-n0", [("note:n_pub", "subject", "field:paid"), ("note:n_pub", "note_kind", "caveat"),
                                    ("note:n_pub", "note_text", "Public note")], "2026-01-02T01:01Z")
    sl.admit_rows(c, "b-r2-03-n", [("note:n_pub", "note_text", "Public note v2"), ("note:n_pub", "note_kind", "INVALID_SECRET_NOTE_KIND")],
                  "2026-01-02T01:02Z", finalize=lambda _c: "SECRET_NOTE_HELD_RECEIPT_905")
    sl.admit_rows(c, "b-r2-03-ok", [("field:paid", "label", "Paid v3"), ("field:paid", "aggregation", "sum")],
                  "2026-01-02T01:03Z", finalize=lambda _c: "OPEN_FIELD_RECEIPT_906")
    widest = max(sl.AUDIENCE, key=sl.AUDIENCE.get)
    for batch, aud, want in (("b-r2-03-f", "public", False), ("b-r2-03-n", "public", False), ("b-r2-03-ok", "public", True),
                             ("b-r2-03-f", widest, True), ("b-r2-03-n", widest, True)):
        got = sl._batch_readable(c, batch, aud)
        check("R2-03: %s is %sreadable by %s (%s)" % (batch, "" if want else "not ", aud, got), got is want)
    out = json.dumps([sl.trace(c, "field:paid", sl.P + "label", audience="public"), sl.trace(c, "note:n_pub", sl.P + "note_text", audience="public")], default=str)
    check("R2-03: no held receipt reaches public", "SECRET_" not in out)
    check("R2-03: control: the valid batch's receipt is shown", "OPEN_FIELD_RECEIPT_906" in out)
    check("R2-03: a data attribute named like a code attribute isn't code-checked",
          sl._attr_readable(c, "member:M1", "status", "public", value="active") == sl._attr_readable(c, "member:M1", "status", "public"))



_R3_NO_AUTO = {"name": "p", "auto_approve": ()}


def t105_pr136_r3_01_an_anchor_only_an_unapproved_field_reads_is_never_chosen():
    """PR136-R3-01 (Antigravity, P1): _anchor_open counted a proposed public field on event.ref_date as a reader, so an
    unmapped anchor opened for public: the live date moved the answer and drove the overlap conflict oracle."""
    def build(day, overlap):
        c = _pr136_build_ag01(day, reader=None, overlap=overlap)
        sl.admit_rows(c, "b-r3-01", [("field:ev_unappr_date", "role", "dimension"), ("field:ev_unappr_date", "label", "Event Unapproved Date"),
                                     ("field:ev_unappr_date", "entity_kind", "event"), ("field:ev_unappr_date", "source_attr", "ref_date"),
                                     ("field:ev_unappr_date", "sensitivity", "public")], "2026-01-03T00:00Z", policy=_R3_NO_AUTO)
        return c
    q = {"measures": ["member_count"], "dimensions": ["ev_code"], "audience": "public"}
    a, b2 = sl.plan(build("2026-05-15", False), q, record=False), sl.plan(build("2026-08-15", False), q, record=False)
    check("R3-01a: the unapproved reader doesn't open the anchor (%s / %s)" % (a.get("rows"), b2.get("rows")),
          (a["status"], a.get("rows")) == (b2["status"], b2.get("rows")))
    a, b2 = sl.plan(build("2026-03-01", True), q, record=False), sl.plan(build("2026-05-15", True), q, record=False)
    check("R3-01b: no overlap oracle through it (%s / %s)" % (a["status"], b2["status"]), a["status"] == b2["status"])


def t105_pr136_r3_02_a_held_code_on_a_kind_or_folder_closes_its_batch():
    """PR136-R3-02 (Antigravity, P2): _batch_readable passed value=None for kind: and folder: rows, so R2-03's code check
    never saw them and the batch's receipt reached public."""
    c = _c100_base()
    sl.admit_rows(c, "b-r3-kind", [("field:paid", "label", "Paid kind-held"), ("kind:claim", "aggregation", "INVALID_CODE_ON_KIND")],
                  "2026-01-03T02:00Z", finalize=lambda _c: "SECRET_KIND_CODE_RECEIPT_301")
    sl.admit_rows(c, "b-r3-folder", [("field:paid", "label", "Paid folder-held"), ("folder:f1", "aggregation", "INVALID_CODE_ON_FOLDER")],
                  "2026-01-03T02:01Z", finalize=lambda _c: "SECRET_FOLDER_CODE_RECEIPT_302")
    widest = max(sl.AUDIENCE, key=sl.AUDIENCE.get)
    for batch in ("b-r3-kind", "b-r3-folder"):
        check("R3-02: %s is not readable by public" % batch, sl._batch_readable(c, batch, "public") is False)
        check("R3-02: control: %s is readable by the widest audience" % batch, sl._batch_readable(c, batch, widest) is True)
    out = json.dumps(sl.trace(c, "field:paid", sl.P + "label", audience="public"), default=str)
    check("R3-02: no held receipt reaches public", "SECRET_" not in out)


def t105_pr136_r3_03_a_pending_row_under_another_batchs_restriction_closes_its_batch():
    """PR136-R3-03 (Antigravity, P2): _batch_readable read a pending row through the approved gates, so a pending label on
    field:code_pub (restricted by another pending batch), or on its parent diag_group, showed its batch's receipt."""
    c = _c100_base()
    sl.admit_rows(c, "b-cb-0", _pr136_code_pub_rows("code_pub"), "2026-01-02T00:00Z")
    sl.admit_rows(c, "b-cb-restrict", [("field:code_pub", "sensitivity", "restricted")], "2026-01-03T00:00Z", policy=_R3_NO_AUTO)
    sl.admit_rows(c, "b-cb-direct", [("field:code_pub", "label", "SECRET_CP_LABEL_303"), ("field:paid", "label", "Paid cb1")],
                  "2026-01-03T01:00Z", policy=_R3_NO_AUTO, finalize=lambda _c: "SECRET_DIRECT_CROSS_RECEIPT_304")
    sl.admit_rows(c, "b-cb-parent", [("field:diag_group", "label", "SECRET_DG_LABEL_305"), ("field:paid", "label", "Paid cb2")],
                  "2026-01-03T02:00Z", policy=_R3_NO_AUTO, finalize=lambda _c: "SECRET_PARENT_CROSS_RECEIPT_306")
    sl.admit_rows(c, "b-cb-open", [("field:paid", "label", "Paid cb4")], "2026-01-03T03:00Z", policy=_R3_NO_AUTO,
                  finalize=lambda _c: "OPEN_PENDING_RECEIPT_308")
    widest = max(sl.AUDIENCE, key=sl.AUDIENCE.get)
    for batch in ("b-cb-direct", "b-cb-parent"):
        check("R3-03: %s is not readable by public" % batch, sl._batch_readable(c, batch, "public") is False)
        check("R3-03: control: %s is readable by the widest audience" % batch, sl._batch_readable(c, batch, widest) is True)
    check("R3-03: control: a pending batch touching nothing restricted stays readable", sl._batch_readable(c, "b-cb-open", "public") is True)
    out = json.dumps(sl.trace(c, "field:paid", sl.P + "label", audience="public"), default=str)
    check("R3-03: no cross-batch receipt reaches public", "SECRET_" not in out)
    check("R3-03: control: the open pending batch's receipt is shown", "OPEN_PENDING_RECEIPT_308" in out)



def t106_pr136_r4_01_a_held_or_rejected_row_under_a_pending_restriction_closes_its_batch():
    """PR136-R4-01 (Antigravity, P2): _batch_readable ran the pending gate only on rows the batch left proposed, so an
    engine hold, or a rejected row, on field:code_pub (restricted by another pending batch) showed its batch's receipt
    while _gate_row hid the row itself."""
    c = _c100_base()
    sl.admit_rows(c, "b-r4-0", _pr136_code_pub_rows("code_pub"), "2026-01-02T00:00Z")
    sl.admit_rows(c, "b-r4-restrict", [("field:code_pub", "sensitivity", "restricted")], "2026-01-03T00:00Z", policy=_R3_NO_AUTO)
    sl.k.stage(c, "b-r4-held", [{"source_row": "r1", "entity": "field:paid", "attr": sl.P + "label", "value": "Paid held",
                                 "source": "src", "origin": "supplied"}])
    sl.k.admit(c, "b-r4-held", "2026-01-03T01:00Z",
               engine_holds=[{"source_row": "e1", "entity": "field:code_pub", "attr": sl.P + "label", "value": "SECRET_HELD_401",
                              "source": "src", "origin": "supplied", "code": "H_ENGINE", "reason": "engine hold"}],
               finalize=lambda _c: "SECRET_HELD_RECEIPT_402")
    sl.admit_rows(c, "b-r4-rej", [("field:paid", "label", "Paid rej"), ("field:code_pub", "label", "SECRET_REJ_403")],
                  "2026-01-03T02:00Z", policy=_R3_NO_AUTO, finalize=lambda _c: "SECRET_REJ_RECEIPT_404")
    sl.k.approve(c, "field:paid", "steward", "d-app", "2026-01-03T02:10Z")
    sid = c.execute("SELECT stmt_id FROM store WHERE admitted_in = 'b-r4-rej' AND entity = 'field:code_pub'").fetchone()[0]
    c.execute("UPDATE store SET approval = 'rejected' WHERE stmt_id = ?", (sid,))
    c.commit()
    sl.admit_rows(c, "b-r4-ctrl", [("field:paid", "label", "Paid ctrl"), ("field:code_pub", "label", "Approved label")],
                  "2026-01-03T03:00Z", finalize=lambda _c: "CTRL_APPROVED_RECEIPT_405")
    widest = max(sl.AUDIENCE, key=sl.AUDIENCE.get)
    for batch in ("b-r4-held", "b-r4-rej"):
        check("R4-01: %s is not readable by public" % batch, sl._batch_readable(c, batch, "public") is False)
        check("R4-01: control: %s is readable by the widest audience" % batch, sl._batch_readable(c, batch, widest) is True)
    check("R4-01: control: an approved row on the field keeps its batch readable", sl._batch_readable(c, "b-r4-ctrl", "public") is True)
    out = json.dumps(sl.trace(c, "field:paid", sl.P + "label", audience="public"), default=str)
    check("R4-01: no held or rejected batch's receipt reaches public", "SECRET_" not in out)



def t107_pr136_r5_01_a_batch_reads_as_approved_only_when_every_row_landed_approved():
    """PR136-R5-01 (Antigravity, P2): _batch_readable listed what counts as unapproved (a proposed or rejected row the
    batch wrote, a hold), so a row the batch re-sent unchanged onto an earlier proposed row, and a refused batch whose
    rows never landed, showed the receipt under another pending batch's restriction. Now a batch's rows read as approved
    only when each landed on an approved row; anything else passes the pending gate."""
    c = _c100_base()
    sl.admit_rows(c, "b-r5-0", _pr136_code_pub_rows("code_pub"), "2026-01-02T00:00Z")
    sl.admit_rows(c, "b-r5-restrict", [("field:code_pub", "sensitivity", "restricted")], "2026-01-03T00:00Z", policy=_R3_NO_AUTO)
    sl.admit_rows(c, "b-r5-prop1", [("field:code_pub", "label", "SECRET_DUP_506")], "2026-01-03T04:00Z", policy=_R3_NO_AUTO)
    sl.admit_rows(c, "b-r5-prop2", [("field:paid", "label", "Paid dup"), ("field:code_pub", "label", "SECRET_DUP_506")],
                  "2026-01-03T05:00Z", policy=_R3_NO_AUTO, finalize=lambda _c: "SECRET_DUP_RECEIPT_507")
    sl.k.approve(c, "field:paid", "steward", "d-app2", "2026-01-03T05:10Z")
    sl.k.stage(c, "b-r5-refused", [{"source_row": "r1", "entity": "field:paid", "attr": sl.P + "label", "value": "Paid ref",
                                    "source": "src", "origin": "supplied"},
                                   {"source_row": "r2", "entity": "field:code_pub", "attr": sl.P + "label",
                                    "value": "SECRET_REFUSED_508", "source": "src", "origin": "supplied"}])
    refused = False
    try:
        sl.k.admit(c, "b-r5-refused", "2020-01-01T00:00Z")
    except sl.k.Refusal:
        refused = True
    sl.admit_rows(c, "b-r5-app1", [("field:code_pub", "label", "APPROVED_LBL_509")], "2026-01-03T06:00Z")
    sl.admit_rows(c, "b-r5-app2", [("field:paid", "label", "Paid app2"), ("field:code_pub", "label", "APPROVED_LBL_509")],
                  "2026-01-03T07:00Z", finalize=lambda _c: "CTRL_UNCHANGED_APP_510")
    widest = max(sl.AUDIENCE, key=sl.AUDIENCE.get)
    check("R5-01: the refused batch was refused", refused)
    for batch in ("b-r5-prop2", "b-r5-refused"):
        check("R5-01: %s is not readable by public" % batch, sl._batch_readable(c, batch, "public") is False)
        check("R5-01: control: %s is readable by the widest audience" % batch, sl._batch_readable(c, batch, widest) is True)
    check("R5-01: control: a row re-sent unchanged onto an approved row keeps its batch readable",
          sl._batch_readable(c, "b-r5-app2", "public") is True)
    out = json.dumps(sl.trace(c, "field:paid", sl.P + "label", audience="public"), default=str)
    check("R5-01: no re-sent batch's receipt reaches public", "SECRET_" not in out)
    check("R5-01: control: the approved re-send's receipt is shown", "CTRL_UNCHANGED_APP_510" in out)


if __name__ == "__main__":
    tests = [v for kk, v in sorted(globals().items()) if kk.startswith("t") and kk[1:2].isdigit() and callable(v)]
    for t in tests:
        t()
    print("%d tests, %d checks, %d failed" % (len(tests), CHECKS["n"], len(CHECKS["failed"])))
    sys.exit(1 if CHECKS["failed"] or CHECKS["n"] == 0 else 0)
