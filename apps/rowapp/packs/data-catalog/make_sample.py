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

with open("rows.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print(len(rows), "rows")
