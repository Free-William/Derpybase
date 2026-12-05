"""Sample data only (not app code): an invented CRM book for Lumen Harbor Systems (an invented company).
Every person and company here is made up. Writes rows.csv: every fact, link and change, in the order it was learned.
The PLANTED changes at the end are bad on purpose: the gate must hold each one, for the reason noted."""
import csv
import datetime as dt
import os

rows = []
clock = {"n": 0}
T0 = dt.datetime(2026, 11, 2, 9, 0)


def batch():
    """One batch = one recorded moment. Batches are issued in order, ten minutes apart."""
    clock["n"] += 1
    t = T0 + dt.timedelta(minutes=10 * clock["n"])
    return "b%03d" % clock["n"], t.strftime("%Y-%m-%dT%H:%M")


def put(b, ent, attr, value, source="CRM import", origin="observed"):
    rows.append([b[0], b[1], ent, attr, value, source, origin, ""])


def put_all(b, ent, source="CRM import", origin="observed", **kv):
    for a, v in kv.items():
        put(b, ent, a, v, source, origin)


def link(b, frm, kind, to, source="CRM import"):
    eid = "edge:%s:%s" % (kind, frm)   # one link of each kind from each record
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        put(b, eid, a, v, source)


# ---- people (users of the CRM)
b = batch()
for uid, name, role in [("rhea", "Rhea Mistry", "Account executive"), ("dev", "Dev Calloway", "Account executive"),
                        ("noor", "Noor Haddad", "Sales manager"), ("sam", "Sam Okafor", "Support agent")]:
    put_all(b, "user:" + uid, "HR roster", kind="user", name=name, role=role)

# ---- accounts
ACCOUNTS = [
    ("bramble", "Bramble & Fox Hardware", "Retail", "Strategic", "Kettle Ridge", "rhea"),
    ("quill", "Quillhaven Logistics", "Logistics", "Growth", "Port Alder", "dev"),
    ("saltmarsh", "Saltmarsh Dental Group", "Healthcare", "Growth", "Lower Fenwick", "rhea"),
    ("kestrel", "Kestrel Analytics", "Software", "Strategic", "Northbridge", "dev"),
    ("oakline", "Oakline Credit Partners", "Finance", "SMB", "Millbrook Vale", "rhea"),
    ("ferro", "Ferro Lantern Works", "Manufacturing", "Growth", "Eastmarch", "dev"),
]
for aid, name, ind, tier, city, own in ACCOUNTS:
    b = batch()
    put_all(b, "account:" + aid, "CRM import", kind="account", name=name, industry=ind, tier=tier, city=city,
            owner="user:" + own, lifecycle="Prospect")

# ---- contacts (who works at which account)
CONTACTS = [
    ("mae", "Mae Thornton", "Head of Merchandising", "mae.thornton@bramble-fox.example", "bramble"),
    ("omar", "Omar Lindqvist", "VP Operations", "omar.lindqvist@quillhaven.example", "quill"),
    ("priya", "Priya Natarajan", "Practice Administrator", "priya.natarajan@saltmarsh.example", "saltmarsh"),
    ("jonah", "Jonah Pierce", "CTO", "jonah.pierce@kestrel.example", "kestrel"),
    ("lena", "Lena Varga", "Procurement Lead", "lena.varga@oakline.example", "oakline"),
    ("tobias", "Tobias Weiss", "Plant Manager", "tobias.weiss@ferro.example", "ferro"),
]
for cid, name, title, email, acct in CONTACTS:
    b = batch()
    put_all(b, "contact:" + cid, "CRM import", kind="contact", name=name, title=title, email=email)
    link(b, "contact:" + cid, "works_at", "account:" + acct)

# ---- leads
b = batch()
put_all(b, "lead:hanna", "Trade show scan", "supplied", kind="lead", name="Hanna Roe", company="Tidewater Supply Co",
        lead_source="Trade show", owner="user:rhea", status="New", email="hanna.roe@tidewater.example")
b = batch()
put(b, "lead:hanna", "status", "Working", "Rhea", "supplied")
b = batch()
put(b, "lead:hanna", "status", "Qualified", "Rhea", "supplied")

put_all(b, "lead:devin", "Web form", "supplied", kind="lead", name="Devin Ross", company="Lark Pines Clinic",
        lead_source="Web", owner="user:rhea", status="New")
b = batch()
put(b, "lead:devin", "status", "Working", "Rhea", "supplied")
put_all(b, "lead:ines", "Referral note", "supplied", kind="lead", name="Ines Soler", company="Whitcombe Foods",
        lead_source="Referral", owner="user:dev", status="New", email="ines.soler@whitcombe.example")
b = batch()
put_all(b, "lead:gareth", "Outbound list", "supplied", kind="lead", name="Gareth Platt", company="Mosswell Builders",
        lead_source="Outbound", owner="user:dev", status="New")
b = batch()
put(b, "lead:gareth", "status", "Disqualified", "Dev", "supplied")

# ---- opportunities: each one created at Prospecting, then moved stage by stage (one batch per move)
OPPS = [
    dict(id="bramble-fixtures", name="Bramble & Fox fixture refresh", acct="bramble", owner="rhea", amount="84000.00",
         close="2026-12-18", disc="5", moves=[("Qualification", {}), ("Proposal", {"next_step": "Send revised proposal"})]),
    dict(id="quill-fleet", name="Quillhaven fleet routing", acct="quill", owner="dev", amount="212000.00",
         close="2026-12-15", disc="12", approved="noor",
         moves=[("Qualification", {}), ("Proposal", {"next_step": "Agree routing pilot"}),
                ("Negotiation", {"next_step": "Redline MSA"})]),
    dict(id="saltmarsh-rollout", name="Saltmarsh patient portal", acct="saltmarsh", owner="rhea", amount="48000.00",
         close="2026-12-30", disc="", moves=[("Qualification", {})]),
    dict(id="kestrel-seats", name="Kestrel analytics seats", acct="kestrel", owner="dev", amount="130000.00",
         close="2026-11-28", disc="", moves=[("Qualification", {}), ("Proposal", {"next_step": "Security questionnaire"}),
                                             ("Negotiation", {"next_step": "Legal review"})]),
    dict(id="oakline-pilot", name="Oakline credit pilot", acct="oakline", owner="rhea", amount="26000.00",
         close="2027-01-31", disc="", moves=[]),
    dict(id="ferro-line2", name="Ferro Lantern line 2 retrofit", acct="ferro", owner="dev", amount="390000.00",
         close="2026-11-20", disc="4",
         moves=[("Qualification", {}), ("Proposal", {"next_step": "Line 2 site visit"}),
                ("Negotiation", {"next_step": "Sign-off meeting"}),
                ("Closed Won", {"contract_signed": "Yes"})]),
    dict(id="kestrel-pilot", name="Kestrel analytics pilot", acct="kestrel", owner="dev", amount="40000.00",
         close="2026-06-30", disc="", moves=[("Qualification", {}), ("Proposal", {"next_step": "Pilot scope"}),
                                             ("Negotiation", {"next_step": "Pilot paperwork"}),
                                             ("Closed Won", {"contract_signed": "Yes"})]),
    dict(id="bramble-signage", name="Bramble & Fox signage", acct="bramble", owner="rhea", amount="9000.00",
         close="2026-10-10", disc="", moves=[("Qualification", {}), ("Closed Lost", {"loss_reason": "Price"})]),
]
for o in OPPS:
    oid = "opportunity:" + o["id"]
    b = batch()
    kv = dict(kind="opportunity", name=o["name"], stage="Prospecting", amount=o["amount"], close_date=o["close"],
              owner="user:" + o["owner"])
    if o["disc"]:
        kv["discount_pct"] = o["disc"]
    if o.get("approved"):
        kv["approved_by"] = "user:" + o["approved"]
    put_all(b, oid, "Rhea" if o["owner"] == "rhea" else "Dev", "supplied", **kv)
    link(b, oid, "opp_of", "account:" + o["acct"])
    for stage, extra in o["moves"]:
        b = batch()
        put(b, oid, "stage", stage, "Dev" if o["owner"] == "dev" else "Rhea", "supplied")
        for a, v in extra.items():
            put(b, oid, a, v, "Dev" if o["owner"] == "dev" else "Rhea", "supplied")

# a customer account: Ferro and Kestrel have a won deal, so their lifecycle may move to Customer
for acct in ("ferro", "kestrel"):
    b = batch()
    put(b, "account:" + acct, "lifecycle", "Customer", "Account team", "supplied")

# ---- cases (support)
CASES = [
    ("ferro-line-stop", "Line 2 controller fault", "ferro", "High", "sam", ["Waiting"]),
    ("kestrel-sso", "SSO login loop for one tenant", "kestrel", "Critical", "sam",
     [("Resolved", "Rotated the identity provider signing certificate"), "Closed"]),
    ("bramble-returns", "Return policy question", "bramble", "Low", "sam", []),
]
for cid, subj, acct, prio, own, steps in CASES:
    cc = "case:" + cid
    b = batch()
    put_all(b, cc, "Support desk", "supplied", kind="case", subject=subj, priority=prio, owner="user:" + own,
            status="Open")
    link(b, cc, "case_of", "account:" + acct, "Support desk")
    for st in steps:
        b = batch()
        if isinstance(st, tuple):
            put(b, cc, "resolution", st[1], "Support desk", "supplied")
            put(b, cc, "status", st[0], "Support desk", "supplied")
        else:
            put(b, cc, "status", st, "Support desk", "supplied")

# ---- activities (tasks and calls linked to what they are about)
ACTS = [
    ("call-mae", "Call Mae about fixture timeline", "Call", "2026-12-05", "rhea", "opportunity:bramble-fixtures", "Open"),
    ("mail-omar", "Send MSA redlines to Omar", "Email", "2026-12-03", "dev", "opportunity:quill-fleet", "Open"),
    ("demo-priya", "Demo for the Saltmarsh team", "Meeting", "2026-12-09", "rhea", "opportunity:saltmarsh-rollout", "Open"),
    ("kickoff-ferro", "Kickoff call with Ferro plant", "Meeting", "2026-11-10", "dev", "account:ferro", "Done"),
]
for aid, subj, typ, due, own, about, st in ACTS:
    ac = "activity:" + aid
    b = batch()
    put_all(b, ac, "CRM calendar", "supplied", kind="activity", subject=subj, activity_type=typ, due=due,
            owner="user:" + own, status="Open")
    link(b, ac, "about", about, "CRM calendar")
    if st == "Done":
        b = batch()
        put(b, ac, "status", "Done", "CRM calendar", "supplied")

# ---- conversion: Hanna is Qualified; converting creates her account and contact, and links them, in one batch
b = batch()
put_all(b, "account:tidewater", "Lead conversion", "supplied", kind="account", name="Tidewater Supply Co",
        industry="Logistics", tier="SMB", city="Hollin Point", owner="user:rhea", lifecycle="Prospect")
put_all(b, "contact:hanna-roe", "Lead conversion", "supplied", kind="contact", name="Hanna Roe",
        title="Operations Manager", email="hanna.roe@tidewater.example")
link(b, "contact:hanna-roe", "works_at", "account:tidewater", "Lead conversion")
link(b, "lead:hanna", "converted_to", "account:tidewater", "Lead conversion")
put(b, "lead:hanna", "status", "Converted", "Rhea", "supplied")

# ---- PLANTED: each of these must be held at the gate, for the reason in the comment
b = batch()
put(b, "account:ferro", "industry", "Aerospace", "spreadsheet upload")                 # HOLD-UNKNOWN-CODE
b = batch()
put(b, "opportunity:kestrel-seats", "stage", "Closed Won", "Dev", "supplied")          # HOLD-TRANSITION: no signed contract
b = batch()
put(b, "lead:devin", "status", "Qualified", "Rhea", "supplied")                        # HOLD-TRANSITION: no email yet
b = batch()
put(b, "opportunity:quill-fleet", "amount", "212000.00", "Dev", "supplied")            # HOLD-CONFLICT: two amounts
put(b, "opportunity:quill-fleet", "amount", "218000.00", "Quillhaven portal", "observed")
b = batch()
put(b, "case:bramble-returns", "status", "Resolved", "Sam", "supplied")                # HOLD-TRANSITION: no resolution
b = batch()
put(b, "activity:call-blank", "kind", "activity", "CRM calendar", "supplied")
put(b, "activity:call-blank", "subject", "", "CRM calendar", "supplied")               # HOLD-BLANK: subject
put(b, "activity:call-blank", "status", "Open", "CRM calendar", "supplied")

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rows.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print(len(rows), "rows in", clock["n"], "batches")
