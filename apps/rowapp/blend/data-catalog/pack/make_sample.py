"""Sample data only (not app code): an invented catalog for an invented insurer, Quarry Lane Insurance.
Every person and system is made up. Bad changes marked PLANTED must be held by the gate."""
import csv
import os

rows = []
SLOTS = ["2026-11-02T09:00", "2026-11-03T08:00", "2026-11-05T10:00", "2026-11-09T10:00", "2026-11-12T15:00",
         "2026-11-18T09:00", "2026-11-20T11:00", "2026-11-24T10:00", "2026-12-01T07:00", "2026-12-02T09:00",
         "2026-12-02T14:00"]


def add(slot, ent, attr, value, source, origin="observed"):
    rows.append(["b%02d" % slot, SLOTS[slot], ent, attr, value, source, origin, ""])


def ent(slot, eid, source, origin="observed", **kv):
    for a, v in kv.items():
        add(slot, eid, a, v, source, origin)


def edge(slot, frm, kind, to, source):
    eid = "edge:%s>%s>%s" % (frm.split(":", 1)[1], kind, to.split(":", 1)[1])
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(slot, eid, a, v, source)


GOV = "governance office"
PEOPLE = [("nadia", "Nadia Ferro", "Governance lead"), ("owen", "Owen Haldane", "Data owner"),
          ("priya", "Priya Lindqvist", "Data owner"), ("grace", "Grace Albescu", "Data owner"),
          ("leo", "Leo Marchetti", "Data steward"), ("hana", "Hana Okonjo", "Data steward"),
          ("ravi", "Ravi Delacroix", "Data engineer"), ("mia", "Mia Sorensen", "Analyst")]
for pid, n, r in PEOPLE:
    ent(0, "person:" + pid, "HR roster", kind="person", name=n, role=r, email=pid + "@quarrylane.example")
DOMAINS = [("customer", "Customer", "priya"), ("claims", "Claims", "owen"), ("finance", "Finance", "grace"),
           ("marketing", "Marketing", "priya")]
for d, n, lead in DOMAINS:
    ent(0, "domain:" + d, GOV, origin="supplied", kind="domain", name=n, lead="person:" + lead)

# id, name, type, system, parent, rows, domain, owner, steward, class, description
A = [
    ("wh", "warehouse", "Database", "warehouse", "", "", "", "nadia", "", "Internal", "Enterprise analytics warehouse."),
    ("lake", "lakehouse", "Database", "lakehouse", "", "", "", "nadia", "", "Internal", "Landing zone for raw source extracts."),
    ("raw", "raw", "Schema", "lakehouse", "lake", "", "", "", "", "", ""),
    ("core", "core", "Schema", "warehouse", "wh", "", "", "", "", "", ""),
    ("mart", "mart", "Schema", "warehouse", "wh", "", "", "", "", "", ""),
    ("raw.crm_contacts", "crm_contacts", "Table", "lakehouse", "raw", "412880", "customer", "priya", "leo", "Confidential",
     "Nightly extract of contacts from the CRM application."),
    ("raw.claims_events", "claims_events", "Table", "lakehouse", "raw", "2210455", "claims", "owen", "hana", "Restricted",
     "Event stream of claim lifecycle changes from the claims application."),
    ("raw.policy_master", "policy_master", "Table", "lakehouse", "raw", "188020", "finance", "grace", "hana", "Internal",
     "Policy administration extract: one row per policy version."),
    ("raw.payments", "payments", "Table", "lakehouse", "raw", "960114", "finance", "grace", "hana", "Confidential",
     "Premium and claim payment transactions."),
    ("core.customer", "customer", "Table", "warehouse", "core", "398112", "customer", "priya", "leo", "Confidential",
     "One row per insured person or business, deduplicated across source systems."),
    ("core.policy", "policy", "Table", "warehouse", "core", "151904", "finance", "grace", "hana", "Internal",
     "Current state of every in-force or lapsed policy."),
    ("core.claim", "claim", "Table", "warehouse", "core", "88231", "claims", "owen", "hana", "Restricted",
     "One row per claim with its latest status, reserve and paid amount."),
    ("core.payment", "payment", "Table", "warehouse", "core", "940002", "finance", "grace", "hana", "Confidential",
     "Cleaned payments joined to policies and claims."),
    ("mart.customer_360", "customer_360", "Data product", "warehouse", "mart", "398112", "customer", "priya", "leo",
     "Confidential", ""),
    ("mart.claims_daily", "claims_daily", "Table", "warehouse", "mart", "1460", "claims", "owen", "hana", "Internal",
     "Daily counts of claims opened, closed and reopened by line of business."),
    ("mart.loss_ratio", "loss_ratio", "Data product", "warehouse", "mart", "540", "finance", "grace", "hana", "Internal",
     "Monthly incurred losses over earned premium by product line."),
    ("mart.legacy_customer", "legacy_customer", "View", "warehouse", "mart", "401220", "marketing", "priya", "leo",
     "Confidential", "Pre-2024 customer view kept for the old churn model."),
    ("rep.exec_kpis", "Executive KPIs", "Dashboard", "bi", "", "", "finance", "grace", "hana", "Internal",
     "Board-level dashboard: loss ratio, retention and growth."),
    ("rep.claims_ops", "Claims operations", "Report", "bi", "", "", "claims", "owen", "hana", "Internal",
     "Daily operational report for claims handling teams."),
    ("rep.churn", "Churn watch", "Dashboard", "bi", "", "", "marketing", "", "", "", ""),
]
COLS = {
    "raw.crm_contacts": [("contact_id", "VARCHAR", "", ""), ("full_name", "VARCHAR", "Yes", "Name"),
                         ("email", "VARCHAR", "Yes", "Email"), ("phone", "VARCHAR", "", "")],
    "raw.claims_events": [("event_id", "BIGINT", "No", ""), ("claim_ref", "VARCHAR", "No", ""), ("loss_amount", "DECIMAL(12,2)", "No", "")],
    "core.customer": [("customer_id", "BIGINT", "No", ""), ("full_name", "VARCHAR", "Yes", "Name"),
                      ("email", "VARCHAR", "Yes", "Email"), ("birth_date", "DATE", "Yes", "Birth date"),
                      ("segment", "VARCHAR", "No", "")],
    "core.policy": [("policy_id", "BIGINT", "No", ""), ("product_line", "VARCHAR", "No", ""), ("earned_premium", "DECIMAL(12,2)", "No", "")],
    "core.claim": [("claim_id", "BIGINT", "No", ""), ("policy_id", "BIGINT", "No", ""),
                   ("claimant_tax_id", "VARCHAR", "Yes", "Government ID"), ("paid_amount", "DECIMAL(12,2)", "No", ""),
                   ("injury_notes", "TEXT", "Yes", "Health")],
    "core.payment": [("payment_id", "BIGINT", "No", ""), ("amount", "DECIMAL(12,2)", "No", "")],
    "mart.customer_360": [("customer_id", "BIGINT", "No", ""), ("email", "VARCHAR", "Yes", "Email"),
                          ("lifetime_value", "DECIMAL(12,2)", "No", ""), ("churn_score", "DOUBLE", "No", "")],
    "mart.loss_ratio": [("month", "DATE", "No", ""), ("product_line", "VARCHAR", "No", ""), ("loss_ratio", "DOUBLE", "No", "")],
}
SCAN = {"warehouse": "warehouse scanner", "lakehouse": "lakehouse scanner", "bi": "bi scanner"}
for aid, n, t, sysm, parent, rc, dom, own, stw, cls, desc in A:
    e = "asset:" + aid
    ent(1, e, SCAN[sysm], kind="asset", name=n, asset_type=t, system=sysm, status="Candidate", owner="", steward="",
        classification="", description="", pii="")
    if rc:
        add(1, e, "row_count", rc, SCAN[sysm])
    if parent:
        edge(1, e, "part_of", "asset:" + parent, SCAN[sysm])
    for c, dt, pii, cat in COLS.get(aid, []):
        ce = e + "." + c
        ent(1, ce, SCAN[sysm], kind="asset", name=c, asset_type="Column", system=sysm, status="Candidate", data_type=dt,
            classification="", pii="", description="")
        edge(1, ce, "part_of", e, SCAN[sysm])
        if pii:
            ent(2, ce, "Leo Marchetti (steward)" if dom in ("customer", "marketing") else "Hana Okonjo (steward)",
                origin="supplied", pii=pii, **({"pii_category": cat} if cat else {}))
    if own:
        add(2, e, "owner", "person:" + own, GOV, "supplied")
    if stw:
        add(2, e, "steward", "person:" + stw, GOV, "supplied")
    if cls:
        add(2, e, "classification", cls, "security classification register", "supplied")
    if desc:
        add(2, e, "description", desc, "Leo Marchetti (steward)" if stw == "leo" else "Hana Okonjo (steward)", "supplied")
    if dom:
        edge(2, e, "in_domain", "domain:" + dom, GOV)

LINEAGE = [("core.customer", "raw.crm_contacts"), ("core.policy", "raw.policy_master"), ("core.claim", "raw.claims_events"),
           ("core.claim", "core.policy"), ("core.payment", "raw.payments"), ("core.payment", "core.policy"),
           ("mart.customer_360", "core.customer"), ("mart.customer_360", "core.policy"), ("mart.customer_360", "core.payment"),
           ("mart.claims_daily", "core.claim"), ("mart.loss_ratio", "core.claim"), ("mart.loss_ratio", "core.policy"),
           ("mart.loss_ratio", "core.payment"), ("mart.legacy_customer", "raw.crm_contacts"),
           ("rep.exec_kpis", "mart.loss_ratio"), ("rep.exec_kpis", "mart.customer_360"), ("rep.claims_ops", "mart.claims_daily"),
           ("rep.churn", "mart.customer_360"), ("rep.churn", "mart.legacy_customer")]
for down, up in LINEAGE:
    edge(1, "asset:" + down, "reads_from", "asset:" + up, "orchestrator lineage")

QS = {"core.customer": 91, "core.policy": 96, "core.claim": 84, "core.payment": 93, "mart.customer_360": 88,
      "mart.claims_daily": 90, "mart.loss_ratio": 94, "raw.payments": 77, "rep.exec_kpis": 97, "rep.claims_ops": 89,
      "raw.crm_contacts": 72, "raw.policy_master": 95, "mart.legacy_customer": 64}
for a, q in QS.items():
    add(2, "asset:" + a, "quality_score", str(q), "dq monitor")

# glossary: id, name, domain, steward, definition, acronym, assets
G = [("customer", "Customer", "customer", "leo", "A person or business that holds, or has held, at least one policy.", "",
      ["core.customer", "mart.customer_360"]),
     ("active_customer", "Active customer", "customer", "leo", "A customer with at least one in-force policy on the reporting date.", "",
      ["mart.customer_360"]),
     ("policy", "Policy", "finance", "hana", "A contract of insurance between Quarry Lane and a customer, versioned on each endorsement.", "",
      ["core.policy", "raw.policy_master"]),
     ("claim", "Claim", "claims", "hana", "A request by a policyholder for payment under the terms of a policy.", "",
      ["core.claim", "mart.claims_daily", "rep.claims_ops"]),
     ("loss_ratio", "Loss ratio", "finance", "hana", "Incurred losses divided by earned premium for the same period.", "LR",
      ["mart.loss_ratio", "rep.exec_kpis"]),
     ("earned_premium", "Earned premium", "finance", "hana", "", "EP", []),
     ("ltv", "Customer lifetime value", "marketing", "leo", "Expected margin from a customer over the remaining relationship.",
      "CLV", ["mart.customer_360"]),
     ("churn", "Churn", "marketing", "leo", "A customer whose last policy lapsed or was cancelled in the period.", "", []),
     ("payment", "Payment", "finance", "hana", "Money received as premium or paid out on a claim.", "", ["core.payment"])]
for gid, n, dom, stw, df, acr, assets in G:
    e = "glossary:" + gid
    ent(2, e, GOV, origin="supplied", kind="glossary", name=n, status="Draft", steward="person:" + stw,
        definition=df, acronym=acr, replaced_by="")
    edge(2, e, "in_domain", "domain:" + dom, GOV)
    for a in assets:
        edge(2, "asset:" + a, "means", e, "Leo Marchetti (steward)" if stw == "leo" else "Hana Okonjo (steward)")

# reviews and certifications
REV = ["core.customer", "core.policy", "core.payment", "mart.loss_ratio", "rep.exec_kpis", "core.claim", "mart.claims_daily",
       "raw.claims_events", "rep.claims_ops", "raw.policy_master"]
for a in REV:
    add(3, "asset:" + a, "status", "Under review", GOV, "supplied")
for gid, n, dom, stw, df, *_ in G:
    if df:
        add(3, "glossary:" + gid, "status", "Under review", "%s (steward)" % ("Leo Marchetti" if stw == "leo" else "Hana Okonjo"), "supplied")
STW = {a[0]: a[8] for a in A}
for a in ["core.customer", "core.policy", "core.payment", "mart.loss_ratio", "rep.exec_kpis", "raw.policy_master"]:
    s = "person:" + STW[a]
    ent(4, "asset:" + a, "certification workflow", origin="supplied", certified_by=s, certified_on="2026-11-12",
        review_due="2027-05-11", status="Certified")
for gid, n, dom, stw, df, *_ in G:
    if df and gid != "churn":
        lead = dict((d, l) for d, _, l in DOMAINS)[dom]
        ent(4, "glossary:" + gid, "glossary workflow", origin="supplied", approver="person:" + lead, status="Approved")

# quality issues
ISS = [("dq-101", "Duplicate customer ids after CRM merge", "core.customer", "Major", "2026-11-18"),
       ("dq-102", "Claims daily load missed two days", "mart.claims_daily", "Critical", "2026-11-18"),
       ("dq-103", "Null amounts in refunded payments", "raw.payments", "Minor", "2026-11-18")]
for iid, n, a, sev, op in ISS:
    ent(5, "issue:" + iid, "dq monitor", kind="issue", name=n, severity=sev, status="Open", opened=op, assignee="",
        resolution="")
    edge(5, "issue:" + iid, "about", "asset:" + a, "dq monitor")
ent(5, "asset:mart.claims_daily", "Hana Okonjo (steward)", origin="supplied", steward="person:hana")

# AI drafts stay proposed (origin inferred)
AI = "catalog-assist (AI)"
add(6, "asset:mart.customer_360", "description",
    "Customer-level data product combining profile, policies and payments with lifetime value and churn score.", AI, "inferred")
ent(6, "asset:raw.crm_contacts.phone", AI, origin="inferred", pii="Yes", pii_category="Phone")
add(6, "glossary:earned_premium", "definition", "The portion of written premium for which coverage has already been provided.",
    AI, "inferred")
add(6, "asset:core.claim.injury_notes", "description", "Free-text notes about the claimant's injuries.", AI, "inferred")

# PLANTED bad changes, each must be held
add(7, "asset:raw.claims_events.loss_amount", "data_type", "DECIMAL(14,2)", "lakehouse scanner")      # conflict
add(7, "asset:raw.claims_events.loss_amount", "data_type", "DOUBLE", "warehouse scanner")             # conflict
add(7, "asset:core.claim", "classification", "Secret", "security sync")                              # unknown code
ent(7, "asset:rep.renewals", "bi scanner", kind="asset", name="", asset_type="Report", system="bi", status="Candidate")  # blank name
ent(7, "asset:mart.claims_daily", "Hana Okonjo (steward)", origin="supplied", certified_by="person:hana",
    status="Certified")         # open critical issue
add(7, "asset:core.customer", "classification", "Public", "Priya Lindqvist (owner)", "supplied")      # PII can't be Public
add(7, "asset:rep.churn", "steward", "person:mia", GOV, "supplied")                                  # analyst as steward
add(7, "glossary:churn", "approver", "person:leo", "glossary workflow", "supplied")                   # own steward approves
add(7, "glossary:churn", "status", "Approved", "glossary workflow", "supplied")
ent(7, "asset:raw.crm_contacts", "Priya Lindqvist (owner)", origin="supplied",
    deprecation_reason="CRM is being replaced", status="Deprecated")                                   # has consumers
ent(7, "asset:ext.partner_feed", "orchestrator lineage", kind="asset", name="partner_feed", asset_type="Table",
    system="lakehouse", status="Certified")                                                            # can't start Certified
ent(7, "asset:mart.customer_360", "Leo Marchetti (steward)", origin="supplied", status="Under review")  # fine: goes to review

# later evidence: quality drops after certification
add(8, "asset:mart.loss_ratio", "quality_score", "71", "dq monitor")
add(8, "asset:mart.loss_ratio", "row_count", "552", "warehouse scanner")

# access requests and a comment
REQ = [("r-201", "mia", "mart.customer_360", "Retention campaign targeting for Q1", ""),
       ("r-202", "mia", "core.claim", "", ""),
       ("r-203", "ravi", "rep.claims_ops", "", "")]
for rid, who, a, just, exp in REQ:
    ent(9, "request:" + rid, "access portal", origin="supplied", kind="request", name="Access to " + a.split(".")[-1],
        requester="person:" + who, status="Requested", justification=just, expires=exp, approver="", decision_note="")
    edge(9, "request:" + rid, "for", "asset:" + a, "access portal")
ent(9, "comment:c1", "Leo Marchetti (steward)", origin="supplied", kind="comment", author="person:leo",
    body="Dedup fix is scheduled with the CRM merge; keep certification while dq-101 is Major.")
edge(9, "comment:c1", "on", "asset:core.customer", "Leo Marchetti (steward)")
ent(10, "request:r-202", "access portal", origin="supplied", approver="person:owen", status="Granted")  # PLANTED: no justification

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rows.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print(len(rows), "rows")
