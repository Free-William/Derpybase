"""Sample data only (not app code): an invented sales pipeline for Larkspur Outdoor Supply Co. (an invented company).
Every person, account and contact is made up. Plants bad changes (PLANTED) that the gate must hold.
Run: python3 make_sample.py  (writes rows.csv beside this file)."""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BATCHES = [  # batch id, recorded time (UTC)
    ("b01", "2026-10-05T09:00"), ("b02", "2026-10-06T10:00"), ("b03", "2026-10-12T09:00"),
    ("b04", "2026-10-20T09:00"), ("b05", "2026-11-03T09:00"), ("b06", "2026-11-12T09:00"),
    ("b07", "2026-11-16T09:00"), ("b08", "2026-11-18T10:00"), ("b09", "2026-11-20T09:00"),
    ("b10", "2026-11-25T09:00"), ("b11", "2026-11-26T09:00"), ("b12", "2026-11-30T09:00"),
    ("b13", "2026-12-01T09:00"), ("b14", "2026-12-02T09:00"), ("b15", "2026-12-03T10:00"),
]
TIME = dict(BATCHES)
rows = []

CRM, HR, WEB, BOT, PARTNER, LATE = ("CRM export", "HR roster", "Web form", "Enrichment bot", "Partner portal",
                                    "CRM export (late file)")


def add(batch, ent, attr, value, source, origin="observed"):
    rows.append([batch, TIME[batch], ent, attr, value, source, origin, ""])


def fields(batch, ent, source, origin="observed", **kv):
    for a, v in kv.items():
        add(batch, ent, a, v, source, origin)


def link(batch, eid, frm, kind, to, source):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(batch, eid, a, v, source)


# ---- people (users) -------------------------------------------------------------------------------------------
USERS = [("dana", "Dana Whitlock", "Sales manager"), ("marcus", "Marcus Bell", "Sales rep"),
         ("ines", "Ines Carvalho", "Sales rep"), ("tomas", "Tomas Reyes", "Sales rep"),
         ("aiko", "Aiko Brandt", "Sales ops"), ("lucas", "Lucas Meyer", "Sales manager"),
         ("vera", "Vera Holt", "Regional VP"), ("carl", "Carl Ames", "CRO"), ("fiona", "Fiona Grant", "Finance"),
         ("lena", "Lena Ortiz", "Legal reviewer")]
ALL = "North America|EMEA|APAC|LATAM"
REPORTS_TO = {"marcus": "dana", "tomas": "dana", "ines": "lucas", "dana": "vera", "lucas": "vera", "vera": "carl"}
TERRITORIES = {"marcus": "North America", "tomas": "APAC", "ines": "EMEA", "dana": "North America|APAC",
               "lucas": "EMEA", "vera": ALL, "carl": ALL, "aiko": ALL, "fiona": ALL, "lena": ALL}
for uid, nm, role in USERS:
    fields("b01", "person:" + uid, HR, kind="user", name=nm, role=role, email=uid + "@larkspur.example",
           territories=TERRITORIES[uid])
    if uid in REPORTS_TO:
        add("b01", "person:" + uid, "manager", "person:" + REPORTS_TO[uid], HR)

# ---- accounts ---------------------------------------------------------------------------------------------------
ACCOUNTS = [
    ("brightwell", "Brightwell Packaging Co.", "Wholesale", "North America", 420, 4200000, "brightwell-pack.example", "Enterprise", "marcus"),
    ("fernhill", "Fernhill Trail Gear", "Outdoor retail", "North America", 85, 9100000, "fernhill-trail.example", "Mid-market", "ines"),
    ("saltmarsh", "Saltmarsh Marine Supply", "Marine", "EMEA", 210, 6800000, "saltmarsh-marine.example", "Enterprise", "tomas"),
    ("pinecrest", "Pinecrest Freight Ltd", "Wholesale", "EMEA", 640, 21500000, "pinecrest-freight.example", "Strategic", "ines"),
    ("northgate", "Northgate Textiles", "Apparel", "APAC", 980, 33000000, "northgate-textiles.example", "Strategic", "marcus"),
    ("cobalt", "Cobalt Lake Sporting", "Sporting goods", "North America", 55, 2400000, "cobalt-lake.example", "SMB", "tomas"),
    ("lantern", "Lantern Hill Cleaning", "Other", "LATAM", 120, 3100000, "lantern-hill.example", "Mid-market", "ines"),
    ("kestrel", "Kestrel Summit Outfitters", "Outdoor retail", "North America", 310, 12000000, "kestrel-summit.example", "Enterprise", "marcus"),
]
for aid, nm, ind, reg, emp, rev, web, tier, own in ACCOUNTS:
    fields("b01", "account:" + aid, CRM, kind="account", name=nm, industry=ind, region=reg, employees=emp,
           annual_revenue="%.2f" % rev, website=web, tier=tier, owner="person:" + own, created_by="person:aiko")

# ---- contacts (linked to accounts) ------------------------------------------------------------------------------
CONTACTS = [
    ("helen-ruiz", "Helen Ruiz", "Procurement Lead", "brightwell", "+1 555 0142"),
    ("jon-park", "Jon Park", "Operations Director", "brightwell", "+1 555 0177"),
    ("priya-nair", "Priya Nair", "Buyer", "fernhill", "+1 555 0190"),
    ("leo-marsh", "Leo Marsh", "Fleet Manager", "fernhill", "+1 555 0123"),
    ("anna-kowal", "Anna Kowalska", "Head of Logistics", "saltmarsh", "+44 20 5550 0134"),
    ("sven-berg", "Sven Berg", "Purchasing Manager", "pinecrest", "+44 20 5550 0188"),
    ("mei-lin", "Mei Lin Tan", "Store Development Lead", "northgate", "+65 5550 0111"),
    ("dev-patel", "Dev Patel", "Owner", "cobalt", "+1 555 0155"),
    ("rosa-vega", "Rosa Vega", "Facilities Manager", "lantern", "+52 55 5550 0120"),
    ("tom-hale", "Tom Hale", "Store Operations Director", "kestrel", "+1 555 0166"),
]
for cid, nm, title, acc, phone in CONTACTS:
    eid = "contact:" + cid
    fields("b02", eid, CRM, kind="contact", name=nm, title=title, email=cid.replace("-", ".") + "@" + ACCOUNTS[[a[0] for a in ACCOUNTS].index(acc)][6],
           phone=phone)
    link("b02", "edge:%s:works_at" % eid, eid, "works_at", "account:" + acc, CRM)

# ---- opportunities: created in b03 as Prospecting, then moved by later batches --------------------------------
OPPS = [  # id, name, account, owner, amount, close date, lead source
    ("brightwell-reorder", "Brightwell pallet reorder", "brightwell", "marcus", "48000.00", "2026-12-18", "Referral"),
    ("fernhill-fleet", "Fernhill fleet outfitting", "fernhill", "ines", "130000.00", "2026-12-20", "Partner"),
    ("saltmarsh-dock", "Saltmarsh dock kits", "saltmarsh", "tomas", "38000.00", "2026-12-15", "Outbound"),
    ("pinecrest-lanes", "Pinecrest freight lanes", "pinecrest", "ines", "260000.00", "2026-11-30", "Partner"),
    ("northgate-looms", "Northgate loom service", "northgate", "marcus", "74000.00", "2026-12-28", "Web"),
    ("cobalt-racks", "Cobalt Lake display racks", "cobalt", "tomas", "22000.00", "2026-12-31", "Event"),
    ("lantern-contract", "Lantern Hill annual cleaning", "lantern", "ines", "61000.00", "2026-11-28", "Outbound"),
    ("kestrel-fitout", "Kestrel store fit-out", "kestrel", "marcus", "185000.00", "2026-12-22", "Referral"),
    ("brightwell-kiosks", "Brightwell kiosk pilot", "brightwell", "marcus", "12000.00", "2027-01-15", "Web"),
]
for oid, nm, acc, own, amt, cd, lead in OPPS:
    eid = "opportunity:" + oid
    fields("b03", eid, CRM, kind="opportunity", name=nm, stage="Prospecting", owner="person:" + own, amount=amt,
           close_date=cd, lead_source=lead, created_by="person:aiko")
    link("b03", "edge:%s:for_account" % eid, eid, "for_account", "account:" + acc, CRM)

def stage(batch, oid, to, source=CRM, **extra):
    fields(batch, "opportunity:" + oid, source, stage=to, **extra)

# ---- the pipeline moves on, one legal step at a time ------------------------------------------------------------
for oid in ["brightwell-reorder", "fernhill-fleet", "saltmarsh-dock", "pinecrest-lanes", "northgate-looms", "cobalt-racks",
            "lantern-contract", "kestrel-fitout"]:
    stage("b04", oid, "Qualification")
for oid in ["brightwell-reorder", "fernhill-fleet", "saltmarsh-dock", "pinecrest-lanes", "kestrel-fitout", "lantern-contract"]:
    stage("b05", oid, "Proposal")
for oid in ["brightwell-reorder", "fernhill-fleet", "saltmarsh-dock", "kestrel-fitout"]:
    stage("b06", oid, "Negotiation")

# ---- firmographics from the enrichment bot: inferred, so proposed; two of them disagree with the CRM -----------
fields("b07", "account:kestrel", BOT, "inferred", annual_revenue="14500000.00")      # PLANTED: conflicts with CRM
fields("b07", "account:pinecrest", BOT, "inferred", employees=700)                 # PLANTED: conflicts with CRM
fields("b07", "account:cobalt", BOT, "inferred", employees=58)                     # PLANTED: conflicts with CRM

# ---- web form: a phone number that disagrees with the CRM, and an invented lead ---------------------------------
fields("b08", "contact:helen-ruiz", WEB, phone="+1 555 0199")                       # PLANTED: conflict across batches
fields("b08", "contact:dev-patel", WEB, email="dev.patel@cobalt-lake.example")      # agrees with CRM: nothing new

# ---- partner portal: a deal that won, a rep who tried to sign a manager's deal, and an unknown stage code -------
fields("b09", "opportunity:brightwell-kiosks", PARTNER, "observed", lead_source="Web")  # same as CRM: no change
fields("b10", "opportunity:kestrel-fitout", PARTNER, stage="Closed Won", approver="person:ines", signed_by="person:ines",
       signed_amount="185000.00")                                                   # PLANTED: rep can't sign over limit
fields("b10", "opportunity:saltmarsh-dock", PARTNER, stage="Verbal commit")         # PLANTED: outside the stage list
fields("b10", "account:cobalt", PARTNER, region="Antarctica")                       # PLANTED: outside the region list
fields("b10", "opportunity:northgate-looms", PARTNER, stage="Closed Won")          # PLANTED: skips the path

# ---- Dana signs off Fernhill and Brightwell: sign-off stamps the signed value beside the stage --------------------
fields("b09", "opportunity:fernhill-fleet", "Page: Dana Whitlock", stage="Closed Won", approver="person:dana",
       signed_by="person:dana", signed_amount="130000.00")
fields("b09", "opportunity:brightwell-reorder", "Page: Dana Whitlock", stage="Closed Won", approver="person:dana",
       signed_by="person:dana", signed_amount="48000.00")
# Pinecrest deal is still in proposal; its close date has passed
# ---- a late CRM file: two different amounts for one deal in one batch (held), and a blank name (held) -----------
fields("b11", "opportunity:saltmarsh-dock", LATE, amount="38000.00")
fields("b11", "opportunity:saltmarsh-dock", LATE, amount="41000.00")               # PLANTED: same batch disagrees
fields("b11", "account:lantern", LATE, name="")                                    # PLANTED: blank with no meaning
fields("b11", "opportunity:lantern-contract", LATE, stage="Closed Lost", loss_reason="Chose incumbent vendor")

# ---- CRM re-prices Fernhill after sign-off (same source as the original amount, so it replaces and is flagged) --
fields("b12", "opportunity:fernhill-fleet", CRM, amount="146000.00")

# ---- tasks and notes -------------------------------------------------------------------------------------------
TASKS = [("call-helen", "Call Helen Ruiz about the reorder", "2026-12-03", "brightwell-reorder", "marcus"),
         ("kiosk-demo", "Book kiosk demo for Jon Park", "2026-12-10", "brightwell-kiosks", "marcus"),
         ("send-fleet-sow", "Send revised fleet scope of work", "2026-12-06", "fernhill-fleet", "ines"),
         ("lanes-pricing", "Re-price freight lanes", "2026-11-28", "pinecrest-lanes", "ines")]
for tid, subj, due, oid, own in TASKS:
    eid = "task:" + tid
    fields("b13", eid, "Page: Aiko Brandt", kind="task", subject=subj, due=due, task_status="Open",
           owner="person:" + own, created_by="person:aiko")
    link("b13", "edge:%s:about" % eid, eid, "about", "opportunity:" + oid, "Page: Aiko Brandt")
fields("b14", "task:call-helen", "Page: Marcus Bell", task_status="In progress")
fields("b14", "task:send-fleet-sow", "Page: Ines Carvalho", task_status="In progress")
NOTE = ("note:fleet-scope", "Customer wants the 146k scope including the spare trailers; confirm with Dana before quoting.",
        "ines")
fields("b14", "note:fleet-scope", "Page: Ines Carvalho", kind="note", body=NOTE[1], created_by="person:ines")
link("b14", "edge:note:fleet-scope", "note:fleet-scope", "on", "opportunity:fernhill-fleet", "Page: Ines Carvalho")

# ---- T2 setup: an account Globex Ltd whose contact Grace Lee shares an email with a Retail Expo scan -------------
fields("b15", "account:globex", CRM, kind="account", name="Globex Ltd", industry="Wholesale", region="EMEA", tier="Mid-market",
       owner="person:ines", created_by="person:aiko")
fields("b15", "contact:grace-lee", CRM, kind="contact", name="Grace Lee", title="Operations Manager", email="grace.lee@acme.example",
       phone="+44 20 5550 0166")
link("b15", "edge:contact:grace-lee:works_at", "contact:grace-lee", "works_at", "account:globex", CRM)

# ---- T9 setup: Northwind Grocers, its pilot deal, and the CRO's pricing exception ----------------------------------
fields("b15", "account:northwind", CRM, kind="account", name="Northwind Grocers", industry="Other", region="EMEA", tier="Enterprise",
       owner="person:ines", created_by="person:aiko")
fields("b15", "opportunity:northwind-pilot", CRM, kind="opportunity", name="Northwind pilot rollout", stage="Prospecting",
       owner="person:ines", amount="90000.00", close_date="2027-02-28", lead_source="Referral", created_by="person:aiko")
link("b15", "edge:opportunity:northwind-pilot:for_account", "opportunity:northwind-pilot", "for_account", "account:northwind", CRM)
fields("b15", "exception:northwind-pilot", "CRO sign-off", kind="exception", name="Northwind Grocers pilot discount",
       exception_account="account:northwind", limit_pct="40", starts_on="2026-12-01", expires_on="2027-06-30",
       authorised_by="person:carl", authorised_on="2026-12-03", discount_reason="Strategic pilot agreed by the CRO")

out = os.path.join(HERE, "rows.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print("wrote %d rows to %s" % (len(rows), out))
