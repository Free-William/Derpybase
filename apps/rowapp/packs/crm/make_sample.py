# SPDX-License-Identifier: Apache-2.0
"""Sample data only (not part of the app): an invented sales team, seeded. Plants five bad changes (PLANTED)."""
import csv
import datetime as dt
import random

rnd = random.Random(11)
rows = []


def add(b, at, ent, attr, value, source, origin="observed"):
    rows.append([b, at, ent, attr, value, source, origin, ""])


def edge(b, at, eid, frm, kind, to, source):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(b, at, eid, a, v, source)


REPS = [("maya", "Maya Ortiz"), ("jon", "Jon Park"), ("ines", "Ines Duarte")]
ACCTS = ["Northwind Clinics", "Bluefin Retail", "Kestrel Fabrication", "Orchard Health", "Pylon Logistics",
         "Quill Software", "Redwood Outfitters", "Saltmarsh Foods", "Tamarind Labs", "Umbra Freight",
         "Vantage Dental", "Willow Systems"]
IND = ["Healthcare", "Retail", "Manufacturing", "Healthcare", "Logistics", "Software", "Retail", "Manufacturing",
       "Software", "Logistics", "Healthcare", "Software"]
FIRST = ["Ava", "Ben", "Cleo", "Dev", "Esme", "Finn", "Gia", "Hugo", "Ivy", "Jude", "Kai", "Lena", "Milo", "Nia",
         "Omar", "Pia", "Quin", "Rosa", "Sam", "Tess"]
LAST = ["Abara", "Brooks", "Castillo", "Dunn", "Eze", "Fischer", "Grant", "Hale", "Iqbal", "Jansen"]
STAGES = ["Prospecting", "Qualified", "Proposal", "Negotiation", "Closed Won", "Closed Lost"]
PROB = [10, 25, 50, 70, 100, 0]
b0, t0, src = "01-import", "2026-10-26T08:00", "crm-export-2026-10-26.csv"
for (rid, nm) in REPS:
    add(b0, t0, "rep:" + rid, "kind", "rep", src)
    add(b0, t0, "rep:" + rid, "name", nm, src)
for s, p in zip(STAGES, PROB):
    add(b0, t0, "stage:" + s, "kind", "stage", "sales playbook v3", "supplied")
    add(b0, t0, "stage:" + s, "name", s, "sales playbook v3", "supplied")
    add(b0, t0, "stage:" + s, "probability", str(p), "sales playbook v3", "supplied")
opps = {}
for i, (a, ind) in enumerate(zip(ACCTS, IND)):
    aid = "account:A%02d" % (i + 1)
    owner = "rep:" + REPS[i % 3][0]
    add(b0, t0, aid, "kind", "account", src)
    add(b0, t0, aid, "name", a, src)
    add(b0, t0, aid, "industry", ind if i % 4 else "", src)
    add(b0, t0, aid, "region", rnd.choice(["NA", "NA", "EMEA", "APAC"]), src)
    add(b0, t0, aid, "owner", owner, src)
    for j in range(rnd.choice([1, 2, 2])):
        cid = "contact:C%02d%d" % (i + 1, j)
        fn, ln = rnd.choice(FIRST), rnd.choice(LAST)
        dom = a.split()[0].lower() + ".example"
        for at, v in (("kind", "contact"), ("name", fn + " " + ln), ("email", "%s.%s@%s" % (fn, ln, dom)),
                      ("phone", "+1 555 01%02d" % rnd.randint(0, 99)), ("consent", rnd.choice(["yes", "unknown", "no"])),
                      ("owner", owner)):
            add(b0, t0, cid, at, v.lower() if at == "email" else v, src)
        edge(b0, t0, "edge:%s:account" % cid, cid, "works_at", aid, src)
    for j in range(rnd.choice([1, 1, 2])):
        oid = "opportunity:O%02d%d" % (i + 1, j)
        st = rnd.choice(["Prospecting", "Prospecting", "Qualified", "Proposal"])
        amt = "" if st == "Prospecting" and rnd.random() < .5 else str(rnd.choice([12, 18, 24, 40, 60, 95]) * 1000)
        opps[oid] = {"stage": st, "amount": amt, "owner": owner}
        for at, v in (("kind", "opportunity"), ("title", a.split()[0] + [" platform", " renewal", " expansion"][j % 3]),
                      ("stage", st), ("amount", amt), ("owner", owner), ("close_date", ""), ("loss_reason", ""),
                      ("next_step", "")):
            add(b0, t0, oid, at, v, src)
        edge(b0, t0, "edge:%s:account" % oid, oid, "for_account", aid, src)

days = [dt.date(2026, 10, 27) + dt.timedelta(d) for d in range(32)]
days = [d for d in days if d.weekday() < 5]
PLANTED = {3: "lost_no_reason", 6: "conflict", 9: "proposal_no_amount", 12: "bad_stage"}
act = 0
for di, day in enumerate(days, start=2):
    b, at, s = "%02d-day-%s" % (di, day.isoformat()), day.isoformat() + "T17:00", "rep update %s" % day.isoformat()
    live = [o for o, x in opps.items() if x["stage"] not in ("Closed Won", "Closed Lost")]
    rnd.shuffle(live)
    for oid in live[:rnd.randint(1, 3)]:
        x = opps[oid]
        i = STAGES.index(x["stage"])
        if x["stage"] == "Negotiation" and rnd.random() < .7:
            x["stage"] = "Closed Won"
            add(b, at, oid, "close_date", day.isoformat(), s)
        elif rnd.random() < .12:
            x["stage"] = "Closed Lost"
            add(b, at, oid, "loss_reason", rnd.choice(["Price", "Timing", "Competitor", "No decision"]), s)
        else:
            x["stage"] = STAGES[min(i + 1, 3)]
            if x["stage"] == "Proposal" and not x["amount"]:
                x["amount"] = str(rnd.choice([15, 30, 45]) * 1000)
                add(b, at, oid, "amount", x["amount"], s)
        add(b, at, oid, "stage", x["stage"], s)
        act += 1
        aid = "activity:V%03d" % act
        for a2, v in (("kind", "activity"), ("activity_type", rnd.choice(["Call", "Email", "Meeting"])),
                      ("when", day.isoformat()), ("note", "Moved to " + x["stage"]), ("owner", x["owner"])):
            add(b, at, aid, a2, v, s)
        edge(b, at, "edge:%s:about" % aid, aid, "about", oid, s)
    k = PLANTED.get(di - 1)
    live = [o for o, x in opps.items() if x["stage"] not in ("Closed Won", "Closed Lost")]
    if k == "lost_no_reason":
        add(b, at, live[0], "stage", "Closed Lost", s)
    elif k == "conflict":   # the web form and the CRM import disagree about one contact's email in the same load
        add(b, at, "contact:C031", "email", "new.address@kestrel.example", "web form")
        add(b, at, "contact:C031", "email", "old.address@kestrel.example", "nightly import")
    elif k == "proposal_no_amount":
        o = next((o for o in live if opps[o]["stage"] == "Qualified" and not opps[o]["amount"]), None)
        if o is None:
            o = next(o for o in live if opps[o]["stage"] == "Qualified")
            add(b, at, o, "amount", "", s)
        add(b, at, o, "stage", "Proposal", s)
    elif k == "bad_stage":
        add(b, at, live[-1], "stage", "Won", "spreadsheet upload")
    if di % 4 == 0:   # an enrichment bot guesses industries: inferred, so it stays proposed until someone approves
        for i in range(12):
            if i % 4 == 0 and not any(r[2] == "account:A%02d" % (i + 1) and r[3] == "industry" and r[4] for r in rows):
                add(b, at, "account:A%02d" % (i + 1), "industry", rnd.choice(["Healthcare", "Retail", "Software"]),
                    "enrichment-bot", "inferred")
                break

with open("rows.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print(len(rows), "rows")
