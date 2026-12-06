# SPDX-License-Identifier: Apache-2.0
"""Sample data only (not part of the app): an invented warehouse's catalog, seeded. Plants four bad changes."""
import csv
import random

rnd = random.Random(23)
rows = []


def add(b, at, ent, attr, value, source, origin="observed"):
    rows.append([b, at, ent, attr, value, source, origin, ""])


def edge(b, at, eid, frm, kind, to, source):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(b, at, eid, a, v, source)


b0, t0 = "01-scan", "2026-11-23T06:00"
TERMS = {"member_id": ("Member ID", "The plan's identifier for one covered person", "PHI"),
         "paid_amount": ("Paid amount", "What the plan paid on a claim line after adjustments", "Confidential"),
         "service_date": ("Service date", "The date care was delivered", "Internal"),
         "region": ("Sales region", "The sales territory an account belongs to", "Internal"),
         "region_ops": ("Operations region", "The fulfilment region that ships an order", "Internal"),
         "amount": ("Contract value", "Expected or booked contract value", "Confidential")}
for k2, (n, d, s) in TERMS.items():
    for a, v in (("kind", "term"), ("name", n), ("description", d), ("sensitivity", s)):
        add(b0, t0, "term:" + k2 if False else "glossary:" + k2, a, v, "business glossary", "supplied")
for dm in ("Claims", "Sales", "Operations"):
    add(b0, t0, "domain:" + dm.lower(), "kind", "domain", "governance charter", "supplied")
    add(b0, t0, "domain:" + dm.lower(), "name", dm, "governance charter", "supplied")
DS = [("raw_claims", "Claims", "Lake", None, ["member_id", "paid_amount", "service_date", "claim_no", "payer"]),
      ("stg_claims", "Claims", "Warehouse", "raw_claims", ["member_id", "paid_amount", "service_date", "claim_no"]),
      ("fct_claims", "Claims", "Warehouse", "stg_claims", ["member_id", "paid_amount", "service_date", "pmpm"]),
      ("raw_accounts", "Sales", "CRM", None, ["account_id", "region", "owner", "amount"]),
      ("dim_account", "Sales", "Warehouse", "raw_accounts", ["account_id", "region", "segment"]),
      ("raw_orders", "Operations", "Billing", None, ["order_id", "region", "ship_date", "total"]),
      ("fct_orders", "Operations", "Warehouse", "raw_orders", ["order_id", "region", "ship_date", "total"])]
MEANS = {"member_id": "member_id", "paid_amount": "paid_amount", "service_date": "service_date", "amount": "amount"}
for name, dom, sysname, src, cols in DS:
    did = "dataset:" + name
    for a, v in (("kind", "dataset"), ("name", name), ("system", sysname), ("cert", "Draft"), ("owner", ""),
                 ("description", ""), ("sensitivity", ""), ("refreshed", "2026-11-%02d" % rnd.randint(20, 23))):
        add(b0, t0, did, a, v, "warehouse scanner")
    edge(b0, t0, "edge:%s:dom" % did, did, "in_domain", "domain:" + dom.lower(), "warehouse scanner")
    if src:
        edge(b0, t0, "edge:%s:src" % did, did, "fed_by", "dataset:" + src, "dbt manifest")
    for c in cols:
        cid = "column:%s.%s" % (name, c)
        typ = "decimal" if c in ("paid_amount", "amount", "total", "pmpm") else "date" if "date" in c else "text"
        for a, v in (("kind", "column"), ("name", c), ("data_type", typ), ("description", ""), ("sensitivity", "")):
            add(b0, t0, cid, a, v, "warehouse scanner")
        edge(b0, t0, "edge:%s:ds" % cid, cid, "column_of", did, "warehouse scanner")
        t = MEANS.get(c) or ("region" if c == "region" and dom == "Sales" else "region_ops" if c == "region" else None)
        if t:
            edge(b0, t0, "edge:%s:term" % cid, cid, "means", "glossary:" + t, "data steward")
for i, (rn, tool, ds) in enumerate([("PMPM by payer", "Tableau", "fct_claims"), ("Claims lag", "Power BI", "fct_claims"),
                                    ("Pipeline by region", "Tableau", "dim_account"), ("Shipments", "Sheets", "fct_orders")]):
    rid = "report:R%d" % (i + 1)
    for a, v in (("kind", "report"), ("name", rn), ("tool", tool), ("owner", rnd.choice(["Ana", "Bo", "Chen"]))):
        add(b0, t0, rid, a, v, "BI inventory")
    edge(b0, t0, "edge:%s:uses" % rid, rid, "uses", "dataset:" + ds, "BI inventory")
days = ["2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27", "2026-11-30"]
for di, day in enumerate(days, start=2):
    b, at, s = "%02d-%s" % (di, day), day + "T16:00", "steward session " + day
    for name, dom, *_ in DS:
        add(b, at, "dataset:" + name, "refreshed", day if name != "raw_orders" else "2026-11-23", "warehouse scanner")
    step = di - 2
    if step == 0:
        for name, owner, desc, sens in (("fct_claims", "Priya", "One row per settled claim line, ready for PMPM", "PHI"),
                                        ("dim_account", "Marco", "One row per customer account", "Internal")):
            for a, v in (("owner", owner), ("description", desc), ("sensitivity", sens)):
                add(b, at, "dataset:" + name, a, v, s)
            add(b, at, "dataset:" + name, "cert", "Proposed", s)
        add(b, at, "dataset:stg_claims", "description", "Claims after de-duplication and void folding", s)
        add(b, at, "dataset:stg_claims", "cert", "Proposed", s)
    if step == 1:
        add(b, at, "dataset:fct_claims", "cert", "Certified", "governance council")
        add(b, at, "dataset:stg_claims", "cert", "Certified", "governance council")   # planted: no owner or class
        for c in ("member_id", "paid_amount", "service_date"):   # an AI drafts column descriptions: inferred, proposed
            add(b, at, "column:fct_claims.%s" % c, "description", TERMS[c][1] + " (drafted from the glossary)",
                "doc-assistant v0", "inferred")
    if step == 2:
        add(b, at, "dataset:raw_orders", "cert", "Certified", "spreadsheet upload")   # planted: Draft straight to Certified
        add(b, at, "column:fct_orders.total", "sensitivity", "Secret", "spreadsheet upload")   # planted: outside domain
    if step == 3:   # planted: two scanners disagree about a column's type in the same load
        add(b, at, "column:fct_orders.ship_date", "data_type", "date", "warehouse scanner")
        add(b, at, "column:fct_orders.ship_date", "data_type", "text", "lake scanner")
        add(b, at, "dataset:dim_account", "cert", "Certified", "governance council")
        add(b, at, "dataset:fct_orders", "owner", "Lin", s)

# ---- Synthetic depth (added 2026-12-05). Invented, plausible, not accurate: four more domains, 32 more datasets in
# raw -> staging -> core -> mart layers, about 200 columns, more glossary terms and reports, and new fields (layer,
# row count, quality score, null share, report views), so lineage, certification and gaps have enough to explore.
# A separate seed, appended after the rows above, so every original row (and every planted bad change) is unchanged.
# Every synthetic move follows rules.csv.
syn = random.Random(1205)
for name, layer, nrows in (("raw_claims", "Raw", 4_812_330), ("stg_claims", "Staging", 4_790_118), ("fct_claims", "Core", 4_402_907),
                           ("raw_accounts", "Raw", 18_204), ("dim_account", "Core", 17_960), ("raw_orders", "Raw", 1_220_455),
                           ("fct_orders", "Core", 1_198_032)):
    add(b0, t0, "dataset:" + name, "layer", layer, "warehouse scanner")
    add(b0, t0, "dataset:" + name, "row_count", str(nrows), "warehouse scanner")
    add(b0, t0, "dataset:" + name, "quality", str(syn.choice([74, 86, 93, 97])), "warehouse scanner")
STERMS = {"customer_id": ("Customer ID", "The identifier for one paying customer across systems", "Internal"),
          "employee_id": ("Employee ID", "The HR identifier for one person on payroll", "Confidential"),
          "salary": ("Base salary", "Yearly base pay before bonus and benefits", "Confidential"),
          "campaign_id": ("Campaign ID", "One marketing campaign as the marketing platform names it", "Internal"),
          "spend": ("Media spend", "What a campaign cost in the period, after credits", "Confidential"),
          "session_id": ("Session ID", "One visit to the product, from first event to 30 minutes idle", "Internal"),
          "revenue": ("Recognized revenue", "Revenue recognized in the period under the revenue policy", "Confidential"),
          "invoice_no": ("Invoice number", "The billing system's number for one invoice", "Internal"),
          "hire_date": ("Hire date", "The first day a person was on payroll", "Confidential"),
          "churn_flag": ("Churned", "A customer with no active subscription 30 days after their last one ended", "Internal"),
          "diagnosis_code": ("Diagnosis code", "The ICD-10 code on a claim line", "PHI")}
for k2, (n, d, sv) in STERMS.items():
    for a, v in (("kind", "term"), ("name", n), ("description", d), ("sensitivity", sv)):
        add(b0, t0, "glossary:" + k2, a, v, "business glossary", "supplied")
for dm in ("Finance", "Marketing", "Product", "People"):
    add(b0, t0, "domain:" + dm.lower(), "kind", "domain", "governance charter", "supplied")
    add(b0, t0, "domain:" + dm.lower(), "name", dm, "governance charter", "supplied")
# (dataset, domain, system, layer, fed by, columns)
SDS = [("raw_claim_lines", "Claims", "Lake", "Raw", None, ["claim_no", "line_no", "diagnosis_code", "procedure_code", "billed_amount"]),
       ("stg_claim_lines", "Claims", "Warehouse", "Staging", "raw_claim_lines", ["claim_no", "line_no", "diagnosis_code", "procedure_code", "billed_amount"]),
       ("fct_claim_lines", "Claims", "Warehouse", "Core", "stg_claim_lines", ["claim_no", "line_no", "diagnosis_code", "allowed_amount", "paid_amount"]),
       ("mart_pmpm_monthly", "Claims", "Warehouse", "Mart", "fct_claims", ["month", "payer", "member_months", "paid_amount", "pmpm"]),
       ("mart_dx_trends", "Claims", "Warehouse", "Mart", "fct_claim_lines", ["month", "diagnosis_code", "claim_count", "paid_amount"]),
       ("raw_opportunities", "Sales", "CRM", "Raw", None, ["opportunity_id", "customer_id", "stage", "amount", "close_date"]),
       ("stg_opportunities", "Sales", "Warehouse", "Staging", "raw_opportunities", ["opportunity_id", "customer_id", "stage", "amount", "close_date"]),
       ("fct_pipeline", "Sales", "Warehouse", "Core", "stg_opportunities", ["opportunity_id", "customer_id", "stage", "amount", "weighted_amount"]),
       ("mart_pipeline_weekly", "Sales", "Warehouse", "Mart", "fct_pipeline", ["week", "region", "stage", "amount", "weighted_amount"]),
       ("raw_shipments", "Operations", "Billing", "Raw", None, ["shipment_id", "order_id", "carrier", "ship_date", "delivered_date"]),
       ("fct_shipments", "Operations", "Warehouse", "Core", "raw_shipments", ["shipment_id", "order_id", "carrier", "ship_date", "days_in_transit"]),
       ("mart_on_time", "Operations", "Warehouse", "Mart", "fct_shipments", ["week", "carrier", "shipments", "on_time_pct"]),
       ("raw_invoices", "Finance", "Billing", "Raw", None, ["invoice_no", "customer_id", "invoice_date", "total", "currency"]),
       ("stg_invoices", "Finance", "Warehouse", "Staging", "raw_invoices", ["invoice_no", "customer_id", "invoice_date", "total", "currency"]),
       ("fct_revenue", "Finance", "Warehouse", "Core", "stg_invoices", ["invoice_no", "customer_id", "month", "revenue", "deferred"]),
       ("dim_customer", "Finance", "Warehouse", "Core", "raw_accounts", ["customer_id", "segment", "region", "start_date", "churn_flag"]),
       ("mart_arr", "Finance", "Warehouse", "Mart", "fct_revenue", ["month", "segment", "arr", "net_new_arr", "churned_arr"]),
       ("mart_churn", "Finance", "Warehouse", "Mart", "dim_customer", ["month", "segment", "customers", "churned", "churn_rate"]),
       ("raw_campaigns", "Marketing", "Marketing platform", "Raw", None, ["campaign_id", "channel", "start_date", "spend", "clicks"]),
       ("stg_campaigns", "Marketing", "Warehouse", "Staging", "raw_campaigns", ["campaign_id", "channel", "start_date", "spend", "clicks"]),
       ("raw_leads", "Marketing", "Marketing platform", "Raw", None, ["lead_id", "campaign_id", "created_date", "email", "score"]),
       ("fct_leads", "Marketing", "Warehouse", "Core", "raw_leads", ["lead_id", "campaign_id", "created_date", "score", "converted"]),
       ("mart_campaign_roi", "Marketing", "Warehouse", "Mart", "stg_campaigns", ["campaign_id", "channel", "spend", "leads", "cost_per_lead"]),
       ("raw_events", "Product", "Product events", "Raw", None, ["event_id", "session_id", "customer_id", "event_name", "event_time"]),
       ("stg_sessions", "Product", "Lake", "Staging", "raw_events", ["session_id", "customer_id", "started_at", "events", "duration_sec"]),
       ("fct_feature_use", "Product", "Warehouse", "Core", "stg_sessions", ["customer_id", "feature", "week", "uses", "users"]),
       ("mart_active_users", "Product", "Warehouse", "Mart", "fct_feature_use", ["week", "segment", "weekly_active", "monthly_active"]),
       ("raw_employees", "People", "HRIS", "Raw", None, ["employee_id", "department", "hire_date", "salary", "manager_id"]),
       ("stg_employees", "People", "Warehouse", "Staging", "raw_employees", ["employee_id", "department", "hire_date", "salary", "manager_id"]),
       ("dim_employee", "People", "Warehouse", "Core", "stg_employees", ["employee_id", "department", "hire_date", "level", "location"]),
       ("mart_headcount", "People", "Warehouse", "Mart", "dim_employee", ["month", "department", "headcount", "hires", "exits"]),
       ("mart_attrition", "People", "Warehouse", "Mart", "dim_employee", ["quarter", "department", "attrition_rate", "regretted"])]
SIZE = {"Raw": (200_000, 9_000_000), "Staging": (150_000, 8_000_000), "Core": (20_000, 5_000_000), "Mart": (200, 60_000)}
SMEANS = dict(MEANS, **{k2: k2 for k2 in STERMS})
OWNERS = ["Priya", "Marco", "Lin", "Ana", "Bo", "Chen", "Dara", "Emeka", "Fia", "Gus"]
sds = {}
for name, dom, sysname, layer, src, cols in SDS:
    did = "dataset:" + name
    lo, hi = SIZE[layer]
    for a, v in (("kind", "dataset"), ("name", name), ("system", sysname), ("cert", "Draft"), ("owner", ""), ("description", ""),
                 ("sensitivity", ""), ("refreshed", "2026-11-%02d" % syn.randint(20, 23)), ("layer", layer),
                 ("row_count", str(syn.randint(lo, hi))), ("quality", str(syn.choice([62, 71, 78, 84, 88, 91, 95, 98])))):
        add(b0, t0, did, a, v, "warehouse scanner")
    edge(b0, t0, "edge:%s:dom" % did, did, "in_domain", "domain:" + dom.lower(), "warehouse scanner")
    if src:
        edge(b0, t0, "edge:%s:src" % did, did, "fed_by", "dataset:" + src, "dbt manifest")
    sens = "PHI" if dom == "Claims" else "Confidential" if dom in ("Finance", "People") else "Internal"
    sds[name] = {"cert": "Draft", "dom": dom, "sens": sens, "layer": layer, "pace": syn.choice([.2, .35, .5, .7]), "cols": cols}
    for c in cols:
        cid = "column:%s.%s" % (name, c)
        typ = ("decimal" if any(w in c for w in ("amount", "total", "spend", "revenue", "arr", "salary", "pmpm", "rate", "pct", "lead"))
               else "date" if "date" in c or c in ("month", "week", "quarter", "started_at", "event_time") else
               "integer" if any(w in c for w in ("count", "_no", "clicks", "events", "uses", "users", "score", "headcount", "hires",
                                                 "exits", "shipments", "customers", "churned", "sec", "transit", "months", "active", "leads"))
               else "boolean" if c in ("churn_flag", "converted", "deferred", "regretted") else "text")
        for a, v in (("kind", "column"), ("name", c), ("data_type", typ), ("description", ""), ("sensitivity", ""),
                     ("null_pct", str(syn.choice([0, 0, 0, 0.1, 0.4, 1.2, 3.5, 12.0])))):
            add(b0, t0, cid, a, v, "warehouse scanner")
        edge(b0, t0, "edge:%s:ds" % cid, cid, "column_of", did, "warehouse scanner")
        if c in SMEANS or c == "region":
            edge(b0, t0, "edge:%s:term" % cid, cid, "means", "glossary:" + (SMEANS.get(c) or ("region" if dom == "Sales" else "region_ops")),
                 "data steward")
SREP = [("Monthly PMPM pack", "Tableau", "mart_pmpm_monthly"), ("Top diagnoses", "Power BI", "mart_dx_trends"),
        ("Weekly pipeline", "Tableau", "mart_pipeline_weekly"), ("Forecast call", "Sheets", "fct_pipeline"),
        ("Carrier scorecard", "Power BI", "mart_on_time"), ("ARR bridge", "Tableau", "mart_arr"), ("Churn watch", "Power BI", "mart_churn"),
        ("Board revenue", "Sheets", "fct_revenue"), ("Campaign ROI", "Tableau", "mart_campaign_roi"), ("Lead funnel", "Power BI", "fct_leads"),
        ("Active users", "Tableau", "mart_active_users"), ("Feature adoption", "Power BI", "fct_feature_use"),
        ("Headcount plan", "Sheets", "mart_headcount"), ("Attrition review", "Power BI", "mart_attrition"),
        ("Exec dashboard", "Tableau", "mart_arr"), ("Claims lag by line", "Power BI", "fct_claim_lines")]
for i, (rn, tool, ds) in enumerate(SREP):
    rid = "report:S%02d" % (i + 1)
    for a, v in (("kind", "report"), ("name", rn), ("tool", tool), ("owner", syn.choice(OWNERS)),
                 ("views_30d", str(syn.choice([3, 12, 40, 85, 160, 420, 1100])))):
        add(b0, t0, rid, a, v, "BI inventory")
    edge(b0, t0, "edge:%s:uses" % rid, rid, "uses", "dataset:" + ds, "BI inventory")
for i in range(4):
    add(b0, t0, "report:R%d" % (i + 1), "views_30d", str(syn.choice([25, 90, 240, 600])), "BI inventory")
DESC = {"Raw": "Landed as the source sends it, one row per %s", "Staging": "Cleaned and typed, one row per %s",
        "Core": "Conformed, one row per %s, ready to join", "Mart": "Summed for reporting, one row per %s"}
for di, day in enumerate(days, start=2):
    b, at, s = "%02d-%s" % (di, day), day + "T16:00", "steward session " + day
    for name, x in sds.items():
        if not (x["layer"] == "Raw" and name.endswith("events") and di > 4):   # the events feed stops on the 26th
            add(b, at, "dataset:" + name, "refreshed", day, "warehouse scanner")
        if syn.random() > x["pace"]:
            continue
        did = "dataset:" + name
        if x["cert"] == "Draft":
            add(b, at, did, "description", DESC[x["layer"]] % name.split("_", 1)[1].rstrip("s").replace("_", " "), s)
            add(b, at, did, "cert", "Proposed", s)
            x["cert"] = "Proposed"
        elif x["cert"] == "Proposed" and x["layer"] in ("Core", "Mart"):
            add(b, at, did, "owner", syn.choice(OWNERS), s)
            add(b, at, did, "sensitivity", x["sens"], s)
            for c in x["cols"]:   # stewards document most columns before the council signs
                if syn.random() < .8:
                    add(b, at, "column:%s.%s" % (name, c), "description",
                        (STERMS.get(c) or TERMS.get(c) or (None, c.replace("_", " ").capitalize()))[1], s)
            add(b, at, did, "cert", "Certified", "governance council")
            x["cert"] = "Certified"

with open("rows.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print(len(rows), "rows")
