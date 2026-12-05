"""Writes rows.csv: invented sample CRM data (no real people or companies) in batches, one learned_at per batch.
Run: python3 make_sample.py   (rewrites rows.csv next to this file)."""
import csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = []

def add(batch, at, entity, attr, value, source, origin="observed"):
    ROWS.append([batch, at, entity, attr, value, source, origin, ""])

def edge(batch, at, eid, frm, kind, to, source, origin="observed"):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(batch, at, "edge:" + eid, a, v, source, origin)

def rec(batch, at, entity, source, origin="observed", **kv):
    for a, v in kv.items():
        add(batch, at, entity, a, v, source, origin)

CRM = "CRM export"
REP = "Rep update"

# b00: people and accounts
B0, T0 = "b00", "2026-11-20T08:00"
rec(B0, T0, "person:mina", "HR roster", kind="person", name="Mina Okafor", role="Account executive", email="mina@kestrel.example")
rec(B0, T0, "person:leo", "HR roster", kind="person", name="Leo Marsh", role="Sales rep", email="leo@kestrel.example")
rec(B0, T0, "person:priya", "HR roster", kind="person", name="Priya Raman", role="Account executive", email="priya@kestrel.example")
rec(B0, T0, "person:jun", "HR roster", kind="person", name="Jun Park", role="Sales manager", email="jun@kestrel.example")
ACCOUNTS = [
    ("harlow", "Harlow Freight Systems", "Logistics", "Customer", "North America", "84000000", "620", "harlowfreight.example"),
    ("brightwater", "Brightwater Clinics", "Healthcare", "Prospect", "EMEA", "41000000", "310", "brightwaterclinics.example"),
    ("pinecrest", "Pinecrest Software", "Software", "Customer", "North America", "26000000", "180", "pinecrest.example"),
    ("bramble", "Bramble & Co. Retail", "Retail", "Prospect", "APAC", "12000000", "95", "bramble.example"),
    ("oriel", "Oriel Forge Manufacturing", "Manufacturing", "Customer", "EMEA", "210000000", "1400", "orielforge.example"),
    ("vantage", "Vantage Pier Financial", "Financial services", "Partner", "North America", "58000000", "440", "vantagepier.example"),
]
for k, name, ind, typ, reg, rev, emp, web in ACCOUNTS:
    rec(B0, T0, "account:" + k, CRM, kind="account", name=name, industry=ind, type=typ, region=reg,
        annual_revenue=rev, employees=emp, website=web)

# b01: contacts and leads
B1, T1 = "b01", "2026-11-23T09:00"
CONTACTS = [
    ("dana", "Dana Whitlock", "Head of Operations", "harlow", "dana@harlowfreight.example"),
    ("tomas", "Tomas Reyes", "CFO", "harlow", "tomas@harlowfreight.example"),
    ("ines", "Ines Carvalho", "Clinical director", "brightwater", "ines@brightwaterclinics.example"),
    ("felix", "Felix Adair", "Procurement lead", "pinecrest", "felix@pinecrest.example"),
    ("hana", "Hana Sato", "CTO", "pinecrest", "hana@pinecrest.example"),
    ("ravi", "Ravi Mehta", "Buyer", "bramble", "ravi@bramble.example"),
    ("greta", "Greta Holm", "COO", "oriel", "greta@orielforge.example"),
    ("samir", "Samir Vale", "Partner manager", "vantage", "samir@vantagepier.example"),
]
for k, name, title, acct, mail in CONTACTS:
    rec(B1, T1, "contact:" + k, CRM, kind="contact", name=name, title=title, email=mail)
    edge(B1, T1, "works_at:" + k, "contact:" + k, "works_at", "account:" + acct, CRM)
LEADS = [
    ("nordic", "Lena Brandt (Nordic Parcel)", "Web", "lena@nordicparcel.example"),
    ("quarry", "Owen Tate (Quarry Lane Labs)", "Trade show", "owen@quarrylane.example"),
    ("cobalt", "Mei Lin (Cobalt Dental)", "Referral", ""),
    ("meridian", "Jonas Pike (Meridian Parts)", "Outbound", "jonas@meridianparts.example"),
]
for k, name, src, mail in LEADS:
    rec(B1, T1, "lead:" + k, REP, kind="lead", name=name, lead_source=src, status="New", owner="person:mina")
    if mail:
        rec(B1, T1, "lead:" + k, REP, email=mail)

# b02: opportunities are created at Prospecting; one has no amount, so that value is held
B2, T2 = "b02", "2026-11-27T10:00"
OPPS = [
    ("o1", "Harlow fleet telematics", "harlow", "180000", "2026-12-18", "person:leo", "Send telematics demo deck"),
    ("o2", "Brightwater scheduling pilot", "brightwater", "42000", "2027-01-30", "person:mina", "Scope pilot with clinical team"),
    ("o3", "Pinecrest seats renewal", "pinecrest", "36000", "2026-11-20", "person:leo", "Confirm renewal terms"),
    ("o4", "Bramble POS rollout", "bramble", "73000", "2026-12-15", "person:mina", "Pilot in two stores"),
    ("o5", "Oriel line sensors", "oriel", "390000", "2027-02-26", "person:priya", "Technical sign-off"),
    ("o6", "Vantage partner bundle", "vantage", "", "2026-12-31", "person:leo", "Agree partner margin"),
    ("o7", "Harlow expansion EU", "harlow", "95000", "2027-03-15", "person:mina", "Map EU depots"),
    ("o8", "Pinecrest analytics add-on", "pinecrest", "22000", "2026-11-30", "person:leo", "Share analytics sample"),
]
for k, name, acct, amt, close, owner, nxt in OPPS:
    rec(B2, T2, "opp:" + k, REP, kind="opp", name=name, status="Prospecting", close_date=close, owner=owner, next_step=nxt)
    if amt:
        rec(B2, T2, "opp:" + k, REP, amount=amt)
    edge(B2, T2, "at:" + k, "opp:" + k, "at", "account:" + acct, REP)

# b03: stage moves. o4 jumps Prospecting -> Closed won (no such rule: held). Pinecrest revenue disagrees
# between two sources in one batch (held, both rows).
B3, T3 = "b03", "2026-12-01T09:00"
for k in ("o1", "o3", "o5", "o8"):
    rec(B3, T3, "opp:" + k, REP, status="Qualification")
rec(B3, T3, "opp:o4", REP, status="Closed won")
rec(B3, T3, "account:pinecrest", CRM, annual_revenue="26000000")
rec(B3, T3, "account:pinecrest", REP, annual_revenue="28500000")

# b04: more stage moves, a lost deal (with its reason), and activities
B4, T4 = "b04", "2026-12-02T10:00"
rec(B4, T4, "opp:o1", REP, status="Needs analysis", next_step="Security review with Tomas")
rec(B4, T4, "opp:o5", REP, status="Needs analysis", next_step="Sensor pilot sign-off")
rec(B4, T4, "opp:o8", REP, status="Needs analysis")
rec(B4, T4, "opp:o3", REP, status="Closed lost", loss_reason="Budget frozen until FY27")
rec(B4, T4, "account:bramble", REP, industry="Hospitality")   # not in the industry list: held (HOLD-UNKNOWN-CODE)
ACTS = [
    ("act1", "Discovery call on fleet telematics", "Call", "2026-11-28", "person:leo", "o1", "Done"),
    ("act2", "Demo for Oriel sensor team", "Demo", "2026-12-02", "person:priya", "o5", "Done"),
    ("act3", "Send pricing to Pinecrest", "Email", "2026-11-25", "person:leo", "o3", "Planned"),
    ("act4", "Brightwater pilot scoping", "Meeting", "2026-12-09", "person:mina", "o2", "Planned"),
    ("act5", "Vantage partner call", "Call", "2026-12-05", "person:leo", "o6", "Planned"),
    ("act6", "Follow up with Bramble buyer", "Task", "2026-12-02", "person:mina", "o4", "Planned"),
]
for k, subj, typ, when, owner, opp, st in ACTS:
    rec(B4, T4, "activity:" + k, REP, kind="activity", subject=subj, activity_type=typ, activity_date=when,
        status="Planned", owner=owner)
    edge(B4, T4, "about:" + k, "activity:" + k, "about", "opp:" + opp, REP)

# b05: progress: two activities done, two lead steps, o5 to Proposal then Negotiation
B5, T5 = "b05", "2026-12-03T09:00"
rec(B5, T5, "opp:o1", REP, status="Proposal")
rec(B5, T5, "opp:o5", REP, status="Proposal")
rec(B5, T5, "activity:act1", REP, status="Done")
rec(B5, T5, "activity:act2", REP, status="Done")
rec(B5, T5, "lead:nordic", REP, status="Working")
rec(B5, T5, "lead:quarry", REP, status="Working")
rec(B5, T5, "lead:cobalt", REP, status="Working")

# b06: o5 Closed won without an approver over the limit (held); l3 Qualified without an email (held)
B6, T6 = "b06", "2026-12-03T15:00"
rec(B6, T6, "opp:o5", REP, status="Negotiation")
rec(B6, T6, "lead:cobalt", REP, status="Qualified")
rec(B6, T6, "lead:nordic", REP, status="Qualified")
B6b, T6b = "b06b", "2026-12-03T18:00"
rec(B6b, T6b, "opp:o5", REP, status="Closed won")   # no approver yet: the amount is at the limit, so held

# b07: the sales manager approves o5 and it closes; the nordic lead converts
B7, T7 = "b07", "2026-12-04T08:00"
rec(B7, T7, "opp:o5", REP, approver="person:jun")
rec(B7, T7, "lead:nordic", REP, status="Converted")
B8, T8 = "b08", "2026-12-04T08:30"
rec(B8, T8, "opp:o5", REP, status="Closed won")

# b09 (T2 setup): sales territories on the reps, and Globex Ltd with its contact Grace Lee (used to test import matching)
B9, T9 = "b09", "2026-12-04T09:00"
for pid, reg in (("leo", "North America"), ("mina", "EMEA"), ("priya", "APAC"), ("jun", "EMEA")):
    rec(B9, T9, "person:" + pid, "Sales Ops roster", region=reg)
rec(B9, T9, "account:globex", "Sales Ops setup", kind="account", name="Globex Ltd", type="Customer", region="EMEA", industry="Manufacturing")
rec(B9, T9, "contact:grace", "Sales Ops setup", kind="contact", name="Grace Lee", title="Operations Manager", email="grace.lee@acme.example")
edge(B9, T9, "works_at:grace", "contact:grace", "works_at", "account:globex", "Sales Ops setup")

# b10 (T3 setup): reporting lines for approvals
B10, T10 = "b10", "2026-12-04T09:30"
rec(B10, T10, "person:nadia", "HR roster", kind="person", name="Nadia Hart", role="Sales manager", email="nadia@kestrel.example", region="North America")
rec(B10, T10, "person:kenji", "HR roster", kind="person", name="Kenji Ito", role="Sales manager", email="kenji@kestrel.example", region="APAC")
for pid, mgr in (("mina", "jun"), ("leo", "nadia"), ("priya", "kenji")):
    rec(B10, T10, "person:" + pid, "HR roster", manager="person:" + mgr)

# b11 (T4 setup): Sales Operations and Finance users
B11, T11 = "b11", "2026-12-04T10:00"
rec(B11, T11, "person:sam", "HR roster", kind="person", name="Sam Ortega", role="Sales ops", email="sam@kestrel.example")
rec(B11, T11, "person:fiona", "HR roster", kind="person", name="Fiona Lane", role="Finance", email="fiona@kestrel.example")

# b12 (T5): the 7-stage process. Deals still at a retired stage are moved: Qualification -> Discovery,
# Needs analysis -> Solution Design (Proposal and Negotiation keep their names). Earlier rows stay as they were.
B12, T12 = "b12", "2026-12-04T10:30"
rec(B12, T12, "opp:o8", "Stage migration (T5)", status="Solution Design")

# b13 (T7 setup): Regional VPs; sales managers report to them
B13, T13 = "b13", "2026-12-04T11:00"
for pid, nm, reg, mgrs in (("vera", "Vera Lindqvist", "EMEA", ("jun",)), ("victor", "Victor Alvarez", "North America", ("nadia",)), ("vikram", "Vikram Rao", "APAC", ("kenji",))):
    rec(B13, T13, "person:" + pid, "HR roster", kind="person", name=nm, role="Regional VP", email=pid + "@kestrel.example", region=reg)
    for m in mgrs:
        rec(B13, T13, "person:" + m, "HR roster", manager="person:" + pid)

# b14 (T9 setup): the CRO, and the Northwind Grocers account (an EMEA prospect met at the Retail Expo)
B14, T14 = "b14", "2026-12-04T11:30"
rec(B14, T14, "person:cathy", "HR roster", kind="person", name="Catherine Moyo", role="CRO", email="cathy@kestrel.example")
rec(B14, T14, "account:northwind", "Sales Ops setup", kind="account", name="Northwind Grocers", type="Prospect", region="EMEA", industry="Retail")

# b15 (T10 setup): a legal reviewer for Public Sector tenders
rec("b15", "2026-12-04T12:15", "person:leon", "HR roster", kind="person", name="Leon Weiss", role="Legal", email="leon@kestrel.example")

os.makedirs(HERE, exist_ok=True)
with open(os.path.join(HERE, "rows.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(ROWS)
print("rows.csv: %d rows" % len(ROWS))
