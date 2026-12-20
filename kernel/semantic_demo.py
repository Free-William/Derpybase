# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build a semantic-layer demo store from the flagship test's stage-A inputs (Heronwood claims and eligibility, and the
provider reference file), generate every architecture from it (section 20 of docs/12),
then print a few plans and, optionally, write the model as JSON for an interface.

Run:  python semantic_demo.py                 # prints plans and the shape-change story
      python semantic_demo.py --json out.json  # also writes the generated model

Scope, stated plainly: Heronwood (HW) only, because its claims are deltas (decision F-A2), so summing paid_delta over
every version gives the settled amount. Bluebonnet and East Calder need their own folds and aren't loaded. Header
paid_delta is used as given; R-HDR-LINE (header and line totals must agree) is not applied. This is a teaching build
of the semantic layer, not the flagship build, and its numbers are not the answer key's.
The "later" batch in later_batch() is INVENTED for the demonstration and isn't part of the frozen inputs.
"""
import csv
import glob
import os
import re
import sys

import derpybase_mini as k
import semantic_layer as sl

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(HERE, "..", "data", "stage-a", "inputs")
T0 = "2024-01-01T00:00:00Z"
MODEL_AT = "2025-10-06T00:00:00Z"
SURFACES_AT = "2025-10-06T01:00:00Z"
LATER_AT = "2025-11-01T00:00:00Z"


def exclusive_end_to_last_day(end):
    """Heronwood ships span ends as the first day NOT covered (span_end_exclusive). The store keeps the last covered
    day (spec 18.6: the final valid day is inclusive), so the end moves back one calendar day here, once, at import.
    The rule is this function; the raw value stays in hw_eligibility.csv. A blank end stays open (PV-5)."""
    import datetime
    if not end:
        return None
    if end == "9999-12-31":   # the open sentinel stays open (PV-5)
        return end
    return (datetime.date.fromisoformat(end) - datetime.timedelta(days=1)).isoformat()


def _csv(name):
    with open(os.path.join(INPUTS, name), newline="") as f:
        return list(csv.DictReader(f))


def _domain(source, fld):
    return [r for r in _csv("status_domains.csv") if r["source"] in (source, "ALL") and r["field"] == fld]


DATA_TERMS = [
    # attr, meaning, type, unit, allowed, extra
    ("hw_claim_id", "Heronwood's claim number, shared by every version of one claim", "text", None, None, {}),
    ("adj_type", "Heronwood version type: original, delta adjustment or reversal", "code", None, "ORIG|ADJ|REV", {}),
    ("member_key", "the member this claim version is for (member: entity)", "text", None, None, {}),
    ("claim_form", "professional or facility (institutional) claim", "code", None, "PROF|INST", {}),
    ("bill_kind", "kind of bill: office, ED, outpatient, inpatient, nursing and so on", "code", None,
     "|".join(r["value"] for r in _domain("ALL", "bill_kind")), {}),
    ("encounter_flag", "fee for service, or capitated encounter paid $0 by design", "code", None, "FFS|CAP", {}),
    ("service_from", "first date of service on the claim version", "date", None, None, {}),
    ("paid_date", "date Heronwood paid this version", "date", None, None, {}),
    ("paid_delta", "signed change in paid amount this version makes (Heronwood sends deltas, F-A2)", "decimal", "USD", None, {}),
    ("plan_code", "Heronwood plan the member is enrolled in", "text", None, None, {}),
    ("sex", "sex as recorded by the payer", "code", None, "M|F", {}),
    ("zip", "member's ZIP code as recorded by the payer", "text", None, None, {}),
    ("zip3", "first three digits of the member's ZIP code", "text", None, None, {}),
    ("birth_date", "member's date of birth", "date", None, None, {}),
    ("provider_key", "the billing provider of this claim version (provider: entity, keyed by NPI)", "text", None, None, {}),
    ("prior_version", "the claim version this version adjusts or reverses (hwclm: entity); originals have none", "text", None, None, {}),
    ("npi", "provider's National Provider Identifier (synthetic in the frozen inputs)", "text", None, None, {}),
    ("tin", "provider's taxpayer identification number (synthetic)", "text", None, None, {}),
    ("provider_name", "provider's name as listed in the provider reference file", "text", None, None, {}),
    ("provider_kind", "kind of provider: primary care, specialist, hospital, lab, therapy, skilled nursing", "code", None,
     "PCP|SPEC|HOSP|LAB|PT|SNF", {}),
    ("specialty", "provider's specialty as listed in the provider reference file", "text", None, None, {}),
    ("practice_key", "the practice a provider belongs to (practice: entity)", "text", None, None, {}),
    ("practice_name", "practice name as listed in the provider reference file", "text", None, None, {}),
    ("member_months", "Member months: distinct member and calendar month pairs in which the member holds a plan (eligibility spans)",
     "integer", "member months", None, {"grain": "member-month", "period_anchor": "@month"}),
    ("coverage_month", "calendar month a member holds a plan in, from eligibility spans", "text", None, None, {"grain": "member-month"}),
    ("pmpm", "Paid per member per month: settled paid amount over member months, joined on month and any other shared dimension",
     "decimal", "USD per member month", None, {"grain": "per member month, on conformed dimensions",
                                                "period_anchor": "month: service month for paid amount, coverage month for members"}),
    # semantic fields that aren't stored attributes: measures and derived dimensions
    ("paid_amount", "Settled paid amount: the signed sum of paid_delta over every version of a claim (Heronwood's delta fold, F-A2)",
     "decimal", "USD", None, {"grain": "claim version (sums to the settled claim)", "period_anchor": "service_from"}),
    ("claim_count", "number of distinct Heronwood claims with at least one version", "integer", "claims", None,
     {"grain": "claim", "period_anchor": "service_from"}),
    ("claimant_count", "number of distinct members with at least one claim version", "integer", "members", None,
     {"grain": "member", "period_anchor": "service_from"}),
    ("service_month", "calendar month of the claim version's first service date", "text", None, None, {"grain": "claim version"}),
    ("paid_month", "calendar month Heronwood paid the claim version", "text", None, None, {"grain": "claim version"}),
    ("birth_year", "member's year of birth", "text", None, None, {"grain": "member"}),
    # the date dimension's other levels on the service date, and the specialty code's two group levels
    ("service_day", "calendar day of the claim version's first service date", "text", None, None, {"grain": "claim version"}),
    ("service_week", "week (starting Monday) of the claim version's first service date", "text", None, None, {"grain": "claim version"}),
    ("service_quarter", "calendar quarter of the claim version's first service date", "text", None, None, {"grain": "claim version"}),
    ("service_year", "calendar year of the claim version's first service date", "text", None, None, {"grain": "claim version"}),
    ("specialty_subgroup", "specialty subgroup (primary care, medical, surgical, hospital, ancillary...) a specialty rolls up to",
     "text", None, None, {"grain": "provider"}),
    ("specialty_group", "specialty group (clinician, facility, ancillary) a specialty subgroup rolls up to", "text", None, None,
     {"grain": "provider"}),
]

# Multi-level dimensions are rows: which level each field is (transform), how levels nest (hierarchy_parent, pipe-separated
# when a level rolls up two ways) and, for codes, each code's parent value (dimval: parent_value rows).
HIERARCHY = {"service_day": "service_week|service_month", "service_month": "service_quarter", "service_quarter": "service_year",
             "bill_kind": "claim_form", "specialty": "specialty_subgroup", "specialty_subgroup": "specialty_group"}
GROUP_OF = {"specialty_subgroup": "specialty", "specialty_group": "specialty_subgroup"}
SPECIALTY_SUBGROUP = {"Family medicine": "Primary care", "Emergency medicine": "Hospital-based medicine",
                      "Hospitalist": "Hospital-based medicine", "Neonatology": "Hospital-based medicine",
                      "Cardiology": "Medical specialties", "Nephrology": "Medical specialties", "Oncology": "Medical specialties",
                      "Psychiatry": "Behavioral health", "Obstetrics": "Surgical specialties", "Orthopedics": "Surgical specialties",
                      "Acute care hospital": "Inpatient facilities", "Skilled nursing facility": "Inpatient facilities",
                      "Outpatient dialysis": "Outpatient facilities", "Clinical laboratory": "Ancillary services",
                      "Physical therapy": "Ancillary services"}
SUBGROUP_GROUP = {"Primary care": "Clinicians", "Hospital-based medicine": "Clinicians", "Medical specialties": "Clinicians",
                  "Behavioral health": "Clinicians", "Surgical specialties": "Clinicians", "Inpatient facilities": "Facilities",
                  "Outpatient facilities": "Facilities", "Ancillary services": "Ancillary"}

FIELDS = [
    # field, label, role, kind, source_attr, transform, aggregation, additivity, role_play, sensitivity, folders
    ("paid_amount", "Paid amount (settled)", "measure", "hwclm", "paid_delta", "none", "sum", "additive", None, "internal",
     ["Claims/Measures", "Finance/Cash view"]),
    ("claim_count", "Claims", "measure", "hwclm", "hw_claim_id", "none", "count_distinct", "non_additive", None, "internal", ["Claims/Measures"]),
    ("claimant_count", "Members with a claim", "measure", "hwclm", "member_key", "none", "count_distinct", "non_additive", None,
     "internal", ["Claims/Measures", "Members/Measures"]),
    ("service_month", "Service month", "dimension", "hwclm", "service_from", "month", None, None, "month", "internal", ["Claims/Dates"]),
    ("paid_month", "Paid month", "dimension", "hwclm", "paid_date", "month", None, None, "month", "internal",
     ["Claims/Dates", "Finance/Cash view"]),
    ("claim_form", "Claim form", "dimension", "hwclm", "claim_form", "none", None, None, None, "internal", ["Claims/Claim type"]),
    ("bill_kind", "Bill kind", "dimension", "hwclm", "bill_kind", "none", None, None, None, "internal", ["Claims/Claim type"]),
    ("encounter_flag", "Encounter type", "dimension", "hwclm", "encounter_flag", "none", None, None, None, "internal", ["Claims/Claim type"]),
    ("adj_type", "Version type", "attribute", "hwclm", "adj_type", "none", None, None, None, "internal", ["Claims/Claim type/Versions"]),
    ("plan_code", "Plan", "dimension", "member", "plan_code", "none", None, None, None, "internal", ["Members/Coverage"]),
    ("sex", "Sex (as recorded by the payer)", "dimension", "member", "sex", "none", None, None, None, "internal", ["Members/Demographics"]),
    ("zip3", "ZIP3 region", "dimension", "member", "zip3", "none", None, None, None, "internal", ["Members/Geography"]),
    ("service_day", "Service day", "dimension", "hwclm", "service_from", "day", None, None, None, "internal", ["Claims/Dates"]),
    ("service_week", "Service week", "dimension", "hwclm", "service_from", "week", None, None, None, "internal", ["Claims/Dates"]),
    ("service_quarter", "Service quarter", "dimension", "hwclm", "service_from", "quarter", None, None, None, "internal", ["Claims/Dates"]),
    ("service_year", "Service year", "dimension", "hwclm", "service_from", "year", None, None, None, "internal", ["Claims/Dates"]),
    ("specialty_subgroup", "Specialty subgroup", "dimension", "provider", "specialty", "parent", None, None, None, "internal", ["Providers"]),
    ("specialty_group", "Specialty group", "dimension", "provider", "specialty", "parent", None, None, None, "internal", ["Providers"]),
    ("birth_year", "Birth year", "dimension", "member", "birth_date", "year", None, None, None, "restricted",
     ["Members/Demographics/Restricted"]),
    ("provider_key", "Billing provider (key)", "attribute", "hwclm", "provider_key", "none", None, None, None, "internal",
     ["Claims/Providers"]),
    ("prior_version", "Adjusts version", "attribute", "hwclm", "prior_version", "none", None, None, None, "internal",
     ["Claims/Claim type/Versions"]),
    ("provider_name", "Provider", "dimension", "provider", "provider_name", "none", None, None, None, "internal", ["Providers"]),
    ("provider_kind", "Provider kind", "dimension", "provider", "provider_kind", "none", None, None, None, "internal", ["Providers"]),
    ("specialty", "Specialty", "dimension", "provider", "specialty", "none", None, None, None, "internal", ["Providers"]),
    ("practice_name", "Practice", "dimension", "practice", "practice_name", "none", None, None, None, "internal", ["Providers/Practices"]),
    ("practice_key", "Practice (key)", "attribute", "provider", "practice_key", "none", None, None, None, "internal", ["Providers/Practices"]),
    ("member_months", "Member months", "measure", "member", "@entity_month", "none", "count_distinct", "additive", None, "internal",
     ["Members/Measures", "Finance/Membership"]),
    ("coverage_month", "Coverage month", "dimension", "member", "@month", "none", None, None, "month", "internal",
     ["Members/Coverage", "Finance/Membership"]),
    ("pmpm", "Paid PMPM", "measure", "hwclm", "@ratio", "none", "ratio", "non_additive", None, "internal",
     ["Finance/Membership", "Claims/Measures"]),
]
RATIOS = {"pmpm": "paid_amount|member_months"}

NOTES = [
    ("paid_amount", "how_to_use", "Use for cost by service month (its period anchor). For cash by the month it was paid, group by "
     "Paid month and title the report as a cash view.", None),
    ("paid_amount", "breaks", "Summing paid_delta is right for Heronwood only, because it sends deltas (F-A2). Bluebonnet replaces "
     "versions (F-A1) and East Calder voids and rebills (F-A3); the same sum would double count there. This demo loads Heronwood only.",
     "../scenario/freeze-decisions-stage-a.md"),
    ("paid_amount", "breaks", "This demo uses the header's paid_delta and doesn't apply R-HDR-LINE (header and line totals must agree). "
     "The flagship store holds versions where they differ.", "../data/stage-a/inputs/rules.csv"),
    ("paid_amount", "caveat", "Capitated encounters (Encounter type CAP) are $0 paid by design. Keep them in visit counts; leave them "
     "out of cost-per-visit denominators.", None),
    ("claim_count", "caveat", "Don't split by Paid month: a claim's versions can be paid in different months, so the months add up to "
     "more than the distinct count.", None),
    ("service_month", "demo", "Paid amount by service month, served by the rollup: python semantic_demo.py", "semantic_demo.py"),
    ("pmpm", "how_to_use", "Ask by month (or plan, or both): paid amount is answered by service month on the claims side, member "
     "months by coverage month on the eligibility side, each on its own surface, then joined on the shared values.", None),
    ("member_months", "how_to_use", "Counts a member once in each calendar month any eligibility span overlaps. A member with two "
     "overlapping plans in one month shows Plan as (conflict) for that month.", None),
    ("birth_year", "caveat", "Restricted: readable only by the restricted audience. Hiding the column isn't access control; the "
     "planner refuses it before compiling.", None),
]

PAIRINGS = [
    ("claim_count", "avoid_with", "paid_month", "A claim's versions can be paid in different months, so counting claims by paid "
     "month counts a claim once in each month it had a payment."),
    ("paid_amount", "use_with", "service_month", "Service month is paid_amount's period anchor."),
]


def build(conn=None):
    conn = conn or k.connect()
    sl.install(conn, T0)
    rows = []
    for attr, meaning, typ, unit, allowed, extra in DATA_TERMS:
        rows += [("term:" + attr, "meaning", meaning), ("term:" + attr, "type", typ),
                 ("term:" + attr, "owner", "claims analytics (invented)")]
        if unit:
            rows.append(("term:" + attr, "unit", unit))
        if allowed:
            rows.append(("term:" + attr, "allowed", allowed))
        rows += [("term:" + attr, kk, v) for kk, v in extra.items()]
    sl.admit_rows(conn, "dict-hw", rows, T0)
    # Members, from Heronwood eligibility and the member crosswalk (both learned 2024-01-01 per load_manifest.csv).
    xw = {r["payer_member_id"]: r["member_key"] for r in _csv("member_crosswalk.csv") if r["source"] == "HW"}
    elig = []
    for r in _csv("hw_eligibility.csv"):
        m = "member:" + xw[r["hw_member_id"]]
        span = (r["span_start"], exclusive_end_to_last_day(r["span_end_exclusive"]))
        elig += [(m, "plan_code", r["plan_code"]) + span, (m, "sex", r["sex"]) + span, (m, "zip", r["zip"]) + span,
                 (m, "birth_date", r["dob"]) + span]
    sl.admit_rows(conn, "ELIG-A-HW", elig, T0, origin="observed", source="hw_eligibility.csv")
    # Providers and practices, from the provider reference file (learned 2024-01-01 per load_manifest.csv): undated.
    prov = []
    for r in _csv("providers.csv"):
        e = "provider:" + r["npi"]
        prac = "practice:" + re.sub(r"[^a-z0-9]+", "-", r["practice"].lower()).strip("-")
        prov += [(e, "npi", r["npi"]), (e, "tin", r["tin"]), (e, "provider_name", r["name"]), (e, "provider_kind", r["kind"]),
                 (e, "specialty", r["specialty"]), (e, "practice_key", prac), (prac, "practice_name", r["practice"])]
    sl.admit_rows(conn, "REF-A-PROVIDERS", list(dict.fromkeys(prov)), T0, origin="observed", source="providers.csv")
    zip3 = [(m, "zip3", z[:3], vf, vt) for (m, a, z, vf, vt) in elig if a == "zip"]
    sl.admit_rows(conn, "DERIVE-ZIP3", zip3, T0, origin="inferred", source="derive: left3(zip)")
    for m in sorted({r[0] for r in zip3}):   # inferred rows stay proposed until a decision approves them
        k.approve(conn, m, "steward (demo)", "D-ZIP3-" + m, T0, attr="zip3")
    # Claims, one admission unit per quarterly load, at its recorded time.
    manifest = {r["batch_id"]: r["learned_at_utc"] for r in _csv("load_manifest.csv")}
    for path in sorted(glob.glob(os.path.join(INPUTS, "hw_claims_header_*.csv"))):
        hdr = _csv(os.path.basename(path))
        batch = hdr[0]["batch_id"]
        out = []
        for r in hdr:
            e = "hwclm:%s#%s" % (r["hw_claim_id"], r["adj_seq"])
            out += [(e, "hw_claim_id", r["hw_claim_id"]), (e, "adj_type", r["adj_type"]),
                    (e, "member_key", "member:" + xw[r["hw_member_id"]]), (e, "claim_form", r["claim_form"]),
                    (e, "bill_kind", r["bill_kind"]), (e, "encounter_flag", r["encounter_flag"]),
                    (e, "service_from", r["from_dt"]), (e, "paid_date", r["paid_dt"]), (e, "paid_delta", r["paid_delta"]),
                    (e, "provider_key", "provider:" + r["billing_npi"])]
            if r["prior_adj_seq"]:
                out.append((e, "prior_version", "hwclm:%s#%s" % (r["hw_claim_id"], r["prior_adj_seq"])))
        sl.admit_rows(conn, batch, out, manifest[batch], origin="observed", source=os.path.basename(path))
    # The semantic model: fields, folders, joins, pairings, notes, dimension values.
    sem = []
    for (f, label, role, kind, src, tr, agg, add, rp, sens, folders) in FIELDS:
        e = "field:" + f
        sem += [(e, "label", label), (e, "role", role), (e, "entity_kind", kind), (e, "source_attr", src), (e, "transform", tr),
                (e, "sensitivity", sens), (e, "source_family", "Heronwood (HW)")]
        sem += [(e, kk, v) for kk, v in (("aggregation", agg), ("additivity", add), ("role_play", rp)) if v]
        if f in RATIOS:
            sem.append((e, "ratio_of", RATIOS[f]))
        if f in HIERARCHY:
            sem.append((e, "hierarchy_parent", HIERARCHY[f]))   # e.g. every bill kind belongs to one claim form
        if f in GROUP_OF:
            sem.append((e, "group_of", GROUP_OF[f]))
        for i, path in enumerate(folders):
            edge = "edge:folder-%s-%d" % (f, i)
            sem += [(edge, "from", e), (edge, "kind", sl.P + "in_folder"), (edge, "to", "folder:" + path), (edge, "rule", "display path")]
    sem += [("edge:join-hwclm-member", "from", "kind:hwclm"), ("edge:join-hwclm-member", "kind", sl.P + "joins"),
            ("edge:join-hwclm-member", "to", "kind:member"), ("edge:join-hwclm-member", "rule", "a claim version's member_key names its member"),
            ("edge:join-hwclm-member", "join_from", "member_key"), ("edge:join-hwclm-member", "cardinality", "many_to_one")]
    for name, a, b, key, card, rule in JOINS:
        edge = "edge:join-" + name
        sem += [(edge, "from", "kind:" + a), (edge, "kind", sl.P + "joins"), (edge, "to", "kind:" + b), (edge, "rule", rule),
                (edge, "join_from", key), (edge, "cardinality", card)]
    # The member time series: a member counts in each calendar month a plan_code span overlaps.
    sem += [("kind:member", "series_on", "plan_code"), ("kind:member", "series_window", "2024-01|2025-09")]
    for i, (a, kind, b, reason) in enumerate(PAIRINGS):
        edge = "edge:pair-%d" % i
        sem += [(edge, "from", "field:" + a), (edge, "kind", sl.P + kind), (edge, "to", "field:" + b), (edge, "rule", reason)]
    for i, (f, kind, text, link) in enumerate(NOTES):
        n = "note:%s-%d" % (f, i)
        sem += [(n, "subject", "field:" + f), (n, "note_kind", kind), (n, "note_text", text), (n, "note_link", link or "")]
    for fld in ("claim_form", "bill_kind", "encounter_flag", "adj_type"):
        for r in _domain("HW", fld):
            d = "dimval:%s/%s" % (fld, r["value"])
            sem += [(d, "dim_field", fld), (d, "dim_value", r["value"]), (d, "label", r["meaning"]), (d, "value_meaning", r["meaning"])]
    for fld, parents in (("specialty", SPECIALTY_SUBGROUP), ("specialty_subgroup", SUBGROUP_GROUP)):
        for v, parent in sorted(parents.items()):
            d = "dimval:%s/%s" % (fld, re.sub(r"[^a-z0-9]+", "-", v.lower()).strip("-"))
            sem += [(d, "dim_field", fld), (d, "dim_value", v), (d, "label", v), (d, "parent_value", parent),
                    (d, "value_meaning", "%s; rolls up to %s" % (v, parent))]
    sem.append(("note:dimval-cap", "subject", "dimval:encounter_flag/CAP"))
    sem += [("note:dimval-cap", "note_kind", "caveat"), ("note:dimval-cap", "note_text", "$0 paid by design; not a denial."),
            ("note:dimval-cap", "note_link", "")]
    sl.admit_rows(conn, "semantic-model", sem, MODEL_AT)
    # Surfaces, then their witnesses.
    sl.build_surfaces(conn, "hwclm", ["member", "provider", "practice"],
                      ("paid_by_service_month_form", "paid_amount", ["service_month", "claim_form"]), SURFACES_AT)
    # The hybrid: a star generated from the store (dated member dimension with surrogate keys, fact rows keyed to the
    # member row valid on the service date). Key sets from the tall side semi-join into it like any other surface.
    sl.build_star(conn, "hwclm", "member", "service_from", "member_key", SURFACES_AT)
    # The polyglot set, every one generated from the same tall table: a snowflake for the provider chain, one big table
    # for a dashboard's columns, a member-month time series, a graph of keys, an inverted index and claim documents.
    sl.build_snowflake(conn, "hwclm", ["provider", "practice"], SURFACES_AT)
    sl.build_obt(conn, "hwclm", OBT_COLUMNS, "service_from", SURFACES_AT)
    sl.build_timeseries(conn, "member", SURFACES_AT)
    sl.build_graph(conn, SURFACES_AT)
    sl.build_value_index(conn, ["hwclm", "member", "provider", "practice"], SURFACES_AT)
    sl.build_documents(conn, "hwclm", "hw_claim_id", "prior_version", "service_from", SURFACES_AT)
    results = {}
    for s in ("surface:tall_by_kind", "surface:wide_view", "surface:wide_table", "surface:star", "surface:paid_by_service_month_form",
              "surface:snowflake", "surface:obt", "surface:timeseries_member"):
        results[s] = sl.witness(conn, s, WITNESS_REQUESTS, SURFACES_AT)
    results["surface:graph"] = sl.witness_aux(conn, "surface:graph", GRAPH_CASES, SURFACES_AT)
    results["surface:value_index"] = sl.witness_aux(conn, "surface:value_index", INDEX_CASES, SURFACES_AT)
    results["surface:documents"] = sl.witness_aux(conn, "surface:documents", DOC_CASES, SURFACES_AT)
    return conn, results


JOINS = [
    ("hwclm-provider", "hwclm", "provider", "provider_key", "many_to_one", "a claim version's provider_key names its billing provider"),
    ("provider-practice", "provider", "practice", "practice_key", "many_to_one", "a provider's practice_key names its practice"),
    ("hwclm-prior", "hwclm", "hwclm", "prior_version", "one_to_one", "an adjustment or reversal names the version it changes"),
]
OBT_COLUMNS = {"member": ["plan_code"], "provider": ["specialty"], "practice": ["practice_name"]}
GRAPH_CASES = [
    ("member", "via(~member_key/provider_key/specialty) = Cardiology"),
    ("member", "via(~member_key/provider_key/practice_key/practice_name) = \"Sandpiper Family Practice\""),
    ("hwclm", "via(~prior_version)"),
    ("practice", "via(~practice_key/~provider_key/member_key/zip3) = 022"),
]
INDEX_CASES = [("member", "zip3 = 022 and sex = F"), ("hwclm", "adj_type in (ADJ|REV)"), ("provider", "provider_kind = SPEC")]
DOC_CASES = ["HW-0502323", "HW-0500981", "HW-0500552"]


WITNESS_REQUESTS = [
    {"measures": ["paid_amount"], "dimensions": ["service_month", "claim_form"]},
    {"measures": ["paid_amount"], "dimensions": ["claim_form"], "filters": {"service_month": "2024-03"}},
    {"measures": ["paid_amount"], "dimensions": ["service_month"]},
    {"measures": ["claim_count"], "dimensions": ["plan_code", "zip3"]},
    {"measures": ["claimant_count"], "dimensions": ["claim_form"], "filters": {"zip3": "022"}},
    {"measures": ["paid_amount"], "dimensions": ["plan_code"], "keyset": {"kind": "member", "expr": "zip3 = 022 and sex = F"}},
    {"measures": ["paid_amount"], "dimensions": ["claim_form"], "keyset": {"kind": "hwclm", "expr": "adj_type in (ADJ|REV) or lacks(bill_kind)"}},
    {"measures": ["paid_amount"], "dimensions": ["specialty"]},
    {"measures": ["paid_amount"], "dimensions": ["practice_name", "claim_form"]},
    {"measures": ["claim_count"], "dimensions": ["plan_code", "specialty"]},
    {"measures": ["paid_amount"], "dimensions": ["provider_kind"]},
    {"measures": ["claimant_count"], "dimensions": ["provider_name"], "filters": {"service_month": "2024-06"}},
    {"measures": ["paid_amount"], "dimensions": ["practice_name"], "keyset": {"kind": "provider", "expr": "provider_kind = SPEC"}},
    {"measures": ["member_months"], "dimensions": ["coverage_month"]},
    {"measures": ["member_months"], "dimensions": ["plan_code"], "filters": {"coverage_month": "2025-01"}},
    {"measures": ["member_months"], "dimensions": ["coverage_month", "sex"], "keyset": {"kind": "member", "expr": "zip3 = 022"}},
]

KEYSET_EXAMPLES = [
    ("member", "zip3 = 022 and sex = F"),
    ("member", "has(plan_code) and not zip3 = 022"),
    ("member", "origin(zip3) = inferred and approval(zip3) = approved"),
    ("hwclm", "adj_type in (ADJ|REV)"),
    ("hwclm", "paid_delta < 0"),
    ("hwclm", "anyattr(unit=USD) and not claim_form = INST"),
    ("member", "birth_date < 1960-01-01"),
]


POLYGLOT_QUESTIONS = [
    {"measures": ["paid_amount"], "dimensions": ["service_month", "claim_form"]},
    {"measures": ["claim_count"], "dimensions": ["plan_code", "zip3"]},
    {"measures": ["paid_amount"], "dimensions": ["practice_name", "claim_form"]},
    {"measures": ["claim_count"], "dimensions": ["plan_code", "specialty"]},
    {"measures": ["paid_amount"], "dimensions": ["provider_kind"]},
    {"measures": ["member_months"], "dimensions": ["coverage_month"]},
    {"measures": ["pmpm"], "dimensions": ["month", "plan_code"]},
    {"measures": ["paid_amount"], "dimensions": ["zip3", "provider_kind"]},
    {"measures": ["claimant_count"], "dimensions": ["birth_year"], "audience": "restricted"},
]


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("_q()", "code/fork/kernel/semantic_demo")
def _q(q):
    return "%s by %s" % (q["measures"][0], ", ".join(q["dimensions"]))


def later_batch(conn):
    """INVENTED, for the demonstration only: member P008 moves plan mid-2025, and one new claim arrives with a bill kind
    nobody has defined yet."""
    sl.admit_rows(conn, "DEMO-LATER-ELIG", [("member:P008", "plan_code", "HMO-ADV", "2024-08-01", "2025-09-01"),
                                            ("member:P008", "plan_code", "HMO-ADV-PLUS", "2025-09-01", "9999-12-31")], LATER_AT,
                  origin="observed", source="invented demo batch")
    e = "hwclm:HW-DEMO-1#1"
    sl.admit_rows(conn, "DEMO-LATER-CLM", [(e, "hw_claim_id", "HW-DEMO-1"), (e, "adj_type", "ORIG"), (e, "member_key", "member:P008"),
                                           (e, "claim_form", "PROF"), (e, "bill_kind", "TELE"), (e, "encounter_flag", "FFS"),
                                           (e, "service_from", "2025-09-15"), (e, "paid_date", "2025-10-20"),
                                           (e, "paid_delta", "64.00")], LATER_AT, origin="observed", source="invented demo batch")


def _show(title, res):
    print("\n== %s" % title)
    print("status:", res["status"])
    if res.get("served_by"):
        sb = res["served_by"]
        print("served by: %s (%s, %s), %s" % (sb["surface"], sb["tier"], sb["form"], sb["why"]))
        for a in res["alternatives"]:
            print("   not %s: %s" % (a["surface"], a["reason"]))
    for s in res["steps"]:
        if s["result"] not in ("pass",):
            print("   %s: %s (%s)" % (s["joint"], s["result"], s["detail"]))
    for r in (res.get("rows") or [])[:6]:
        print("  ", r)
    if res.get("holds"):
        print("   holds:", res["holds"])


def main():
    conn, wit = build()
    print("Witnesses:", {s: ("passed" if not bad else "FAILED %d" % len(bad)) for s, bad in wit.items()})
    _show("Paid amount by claim form, Q1 2024 service, known now",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"], "filters": {"service_month": "2024-01"}}))
    _show("Same question, as known on 2024-04-06 (before the reversal arrived)",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"], "filters": {"service_month": "2024-01"},
                         "known_at": "2024-04-06T00:00:00Z"}))
    _show("Claims by plan (joins to members)", sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"]}))
    _show("'Month' is role-played", sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["month"]}))
    _show("Claims by paid month", sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["paid_month"]}))
    _show("Birth year, internal audience", sl.plan(conn, {"measures": ["claimant_count"], "dimensions": ["birth_year"]}))
    print("\n== Key sets (Boolean, tall side)")
    for kind, e in KEYSET_EXAMPLES:
        ks = sl.keyset(conn, e, kind)
        print("   %-7s %-55s %s" % (kind, e, ("%d of %d keys" % (ks["count"], ks["of"])) if ks["status"] == "ok" else ks["status"]))
    _show("Hybrid: paid by plan for women in ZIP3 022 (key set semi-joined into the cheapest surface)",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"],
                         "keyset": {"kind": "member", "expr": "zip3 = 022 and sex = F"}}))
    _show("Hybrid: same key set, by service month and form (the rollup has no keys, so it steps aside)",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month", "claim_form"],
                         "keyset": {"kind": "member", "expr": "zip3 = 022 and sex = F"}}))
    print("\n== Polyglot: one tall table, every architecture generated from it, the planner picks per question")
    for q in POLYGLOT_QUESTIONS:
        r = sl.plan(conn, q, record=False)
        sb = r.get("served_by") or {}
        print("   %-52s -> %s" % (_q(q), sb.get("surface") if sb.get("form") != "stitch" else
                                 "stitched: " + ", ".join("%s on %s" % kv for kv in sb["parts"].items())))
    _show("PMPM by month and plan (paid amount on one surface, member months on the time series, joined on month and plan)",
          sl.plan(conn, {"measures": ["pmpm"], "dimensions": ["month", "plan_code"]}))
    print("\n== Graph paths in key sets (via), and the inverted index")
    for kind, e in GRAPH_CASES + INDEX_CASES:
        ks = sl.keyset(conn, e, kind)
        print("   %-8s %-85s %3d of %3d  (%s)" % (kind, e, ks["count"], ks["of"], ks["served_by"]))
    d = sl.document(conn, "HW-0500981")
    print("\n== Drill: claim HW-0500981 as one document (%s, %d values left out for internal)" % (d["served_by"], d["withheld"]))
    for v in d["doc"]["versions"]:
        print("   %s %s paid_delta %s, provider %s, practice %s" % (v["entity"], v["attrs"].get("adj_type"), v["attrs"].get("paid_delta"),
                                                                  v["related"]["provider"]["attrs"].get("provider_name"),
                                                                  v["related"]["practice"]["attrs"].get("practice_name")))
    later_batch(conn)
    _show("After the later batch: the same hybrid question (the star predates the batch, so the planner falls back to S0)",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["plan_code"],
                         "keyset": {"kind": "member", "expr": "zip3 = 022 and sex = F"}}))
    _show("After the invented later batch: claims by plan", sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"]}))
    _show("After the later batch: paid by bill kind, Sept 2025",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["bill_kind"], "filters": {"service_month": "2025-09"}}))
    _show("After the later batch, asked as known when the surfaces were built",
          sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month", "claim_form"], "known_at": SURFACES_AT}))
    print("\n" + sl.field_page(conn, "paid_amount"))
    if "--json" in sys.argv:
        path = sys.argv[sys.argv.index("--json") + 1]
        reqs = [{"measures": ["paid_amount"], "dimensions": ["service_month", "claim_form"]},
                {"measures": ["claim_count"], "dimensions": ["plan_code"]},
                {"measures": ["paid_amount"], "dimensions": ["month"]},
                {"measures": ["claim_count"], "dimensions": ["paid_month"]},
                {"measures": ["claimant_count"], "dimensions": ["birth_year"]},
                {"measures": ["paid_amount"], "dimensions": ["claim_form", "bill_kind"], "shape": "tree"},
                {"measures": ["paid_amount"], "dimensions": ["claim_form", "encounter_flag"], "shape": "flow"},
                {"measures": ["paid_amount"], "dimensions": ["bill_kind"], "filters": {"service_month": "2025-09"}},
                {"measures": ["paid_amount"], "dimensions": ["plan_code"], "keyset": {"kind": "member", "expr": "zip3 = 022 and sex = F"},
                 "known_at": SURFACES_AT}]

        model = sl.export_model(conn, LATER_AT, reqs)
        model["synthetic_examples"] = [sl.synthetic_preview(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form", "bill_kind"]},
                                                            effort=e) for e in (0, 1, 2)]
        model["keyset_examples"] = [dict(sl.key_filter(conn, kind, e, record=False), keys=None) for kind, e in KEYSET_EXAMPLES]
        model["keyset_examples"].append(dict(sl.key_filter(conn, "member", [
            {"op": "AND", "attribute": "zip3", "value": "022"}, {"op": "AND NOT", "attribute": "sex", "value": "M"},
            {"op": "OR", "attribute": "plan_code", "value": ["HMO-ADV-PLUS"]}], record=False), keys=None))
        model["field_pages"] = {f["field"]: sl.field_page(conn, f["field"]) for f in model["fields"]}
        model["formula_examples"] = [sl.compile_formula(conn, e) for e in (
            "sum(paid_delta)", "ratio(sum(paid_delta), count_distinct(member_key))", "avg(paid_delta)", "sum(bill_kind)")]
        model["polyglot"] = {
            "routing": [{"question": _q(q), "request": q, "served_by": sl.plan(conn, dict(q, known_at=SURFACES_AT), record=False).get("served_by")}
                        for q in POLYGLOT_QUESTIONS],
            "path_keysets": [dict(sl.key_filter(conn, kind, e, cutoff=SURFACES_AT, record=False), keys=None) for kind, e in GRAPH_CASES],
            "document": sl.document(conn, "HW-0500981", known_at=SURFACES_AT, record=False)}
        with open(path, "w") as f:
            f.write(sl.to_json(model))
        print("wrote", path)


if __name__ == "__main__":
    main()
