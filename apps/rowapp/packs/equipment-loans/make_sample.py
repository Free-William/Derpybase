# SPDX-License-Identifier: Apache-2.0
"""Sample data only (not part of the app): invented equipment loans at a lending desk for laptops, cameras and
tools, seeded. Every name, item and email address is invented. Plants four bad changes (PLANTED)."""
import csv
import datetime as dt
import random

rnd = random.Random(19)
rows = []


def add(b, at, ent, attr, value, source, origin="observed"):
    rows.append([b, at, ent, attr, value, source, origin, ""])


def edge(b, at, eid, frm, kind, to, source):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(b, at, eid, a, v, source)


b0, t0 = "01-reference", "2026-11-09T07:00"
STEW = [("s1", "Wren Abbott", "Desk lead"), ("s2", "Milo Fairweather", "Desk assistant"),
        ("s3", "Tess Okafor", "Desk assistant"), ("s4", "June Halloran", "Desk lead")]
for s, n, r in STEW:
    for a, v in (("kind", "steward"), ("name", n), ("role", r)):
        add(b0, t0, "steward:" + s, a, v, "desk roster")
ITEMS = [("Laptop 14-inch A", "LT01", "Laptop", 1400), ("Laptop 14-inch B", "LT02", "Laptop", 1400),
         ("Laptop 16-inch", "LT03", "Laptop", 2100), ("Mirrorless camera kit", "CM01", "Camera", 1650),
         ("Action camera", "CM02", "Camera", 380), ("Cordless drill", "PT01", "Power tool", 220),
         ("Circular saw", "PT02", "Power tool", 310), ("Socket set", "HT01", "Hand tool", 90),
         ("Laser level", "HT02", "Hand tool", 160), ("Portable projector", "AV01", "AV", 640),
         ("Field recorder", "AV02", "AV", 420)]
for name, code, cat, value in ITEMS:
    iid = "item:" + code
    for a, v in (("kind", "item"), ("name", name), ("category", cat), ("value", str(value))):
        add(b0, t0, iid, a, v, "inventory list")
FIRST = ["Arlo", "Bea", "Cyrus", "Dot", "Edie", "Fen", "Gus", "Hattie", "Iggy", "Juno", "Kit", "Lark"]
for i, f in enumerate(FIRST):
    bid = "borrower:B%03d" % (i + 1)
    for a, v in (("kind", "borrower"), ("name", f + " Tinker"), ("email", "%s.tinker@example.org" % f.lower()),
                 ("team", rnd.choice(["Studio", "Workshop", "Field", "Office"]))):
        add(b0, t0, bid, a, v, "staff directory")
TERM_DAYS = {"Day": 1, "Week": 7, "Month": 28}
loans, n, PLANTED, BIG, FOLLOW = {}, 0, set(), [], {}
days = [dt.date(2026, 11, 9) + dt.timedelta(d) for d in range(12)]
days = [d for d in days if d.weekday() < 5]
for di, day in enumerate(days, start=2):
    ib, iat = "%02d-requests-%s" % (di, day), "%sT12:00" % day
    for _ in range(rnd.randint(3, 5)):
        n += 1
        lid = "loan:EL-%04d" % n
        item = rnd.choice(ITEMS)
        term = rnd.choice(["Day", "Week", "Week", "Month"])
        loans[lid] = {"status": "Requested", "term": term, "value": item[3]}
        for a, v in (("kind", "loan"), ("status", "Requested"), ("loan_term", term),
                     ("requested_at", "%sT%02d:%02d" % (day, rnd.randint(8, 11), rnd.randint(0, 59))),
                     ("approved_at", ""), ("approved_by", ""), ("out_on", ""), ("due_on", ""), ("returned_on", ""),
                     ("condition", ""), ("decline_reason", "")):
            add(ib, iat, lid, a, v, "request form")
        edge(ib, iat, "edge:%s:b" % lid, lid, "for_borrower", "borrower:B%03d" % rnd.randint(1, 12), "request form")
        edge(ib, iat, "edge:%s:i" % lid, lid, "for_item", "item:" + item[1], "request form")
    b, at = "%02d-desk-%s" % (di, day), "%sT17:30" % day
    step = di - 2
    big = [x for x, r in loans.items() if r["status"] == "Requested" and r["value"] > 1000]
    out = [x for x, r in loans.items() if r["status"] == "Out"]
    plant_big = big[-1] if step >= 1 and big and not BIG else None
    BIG.extend([plant_big] if plant_big else [])
    plant_ret = out[0] if step == 3 and out else None
    PLANTED.update(x for x in (plant_big, plant_ret) if x)
    touched = set()
    for x, (st, facts) in FOLLOW.pop(step, {}).items():   # the desk takes up yesterday's held changes properly
        loans[x]["status"] = st
        touched.add(x)
        for a, v in facts + [("status", st)]:
            add(b, at, x, a, v, "desk log %s" % day)
    for lid, r in loans.items():
        if r["status"] in ("Returned", "Declined", "Cancelled") or lid in PLANTED or rnd.random() < .3:
            continue
        s = "desk log %s" % day
        when = "%sT%02d:%02d" % (day, rnd.randint(13, 17), rnd.randint(0, 59))
        if r["status"] == "Requested":
            roll = rnd.random()
            if roll < .75:
                r["status"] = "Approved"
                lead = r["value"] > 1000 or rnd.random() < .4
                st = rnd.choice(["s1", "s4"]) if lead else rnd.choice(["s2", "s3"])
                for a, v in (("approved_by", "steward:" + st), ("approved_at", when)):
                    add(b, at, lid, a, v, s)
            elif roll < .85:
                r["status"] = "Declined"
                add(b, at, lid, "decline_reason", rnd.choice(["Not available", "Over the borrower's limit"]), s)
            elif roll < .9:
                r["status"] = "Cancelled"
            else:
                continue
        elif r["status"] == "Approved":
            r["status"] = "Out"
            r["due"] = day + dt.timedelta(TERM_DAYS[r["term"]])
            for a, v in (("out_on", str(day)), ("due_on", str(r["due"]))):
                add(b, at, lid, a, v, s)
        elif r["status"] in ("Out", "Overdue"):
            if rnd.random() < .5 and day <= r["due"] + dt.timedelta(2):
                r["status"] = "Returned"
                for a, v in (("returned_on", str(day)),
                             ("condition", rnd.choice(["Good", "Good", "Good", "Worn", "Damaged", "Missing parts"]))):
                    add(b, at, lid, a, v, s)
            elif r["status"] == "Out" and day > r["due"]:
                r["status"] = "Overdue"
                s = "nightly overdue check %s" % day
            else:
                continue
        touched.add(lid)
        add(b, at, lid, "status", r["status"], s)
    if plant_big:   # planted: a desk assistant approves an item worth over 1000; only a desk lead may
        for a, v in (("approved_by", "steward:s2"), ("approved_at", "%sT15:10" % day), ("status", "Approved")):
            add(b, at, plant_big, a, v, "desk log %s" % day)
        FOLLOW.setdefault(step + 1, {})[plant_big] = ("Declined", [("decline_reason", "Over the borrower's limit")])
    if plant_ret:   # planted: a return with no condition recorded
        for a, v in (("returned_on", str(day)), ("status", "Returned")):
            add(b, at, plant_ret, a, v, "desk log %s" % day)
        FOLLOW.setdefault(step + 1, {})[plant_ret] = ("Returned", [("returned_on", str(day)), ("condition", "Worn")])
    if step == 4:   # planted: the staff directory and the request form disagree about an email in the same load
        add(b, at, "borrower:B004", "email", "dot.tinker@example.org", "staff directory (weekly)")
        add(b, at, "borrower:B004", "email", "dot.t@example.org", "request form")
        add(b, at, "loan:EL-0003", "loan_term", "Fortnight", "paper slip")   # planted: outside the domain
    if step in (2, 5):   # a reminder bot suggests due dates: inferred, so they stay proposed; it never decides
        for x in [x for x, r in loans.items() if r["status"] == "Approved" and x not in touched][:3]:
            add(b, at, x, "due_on", str(day + dt.timedelta(TERM_DAYS[loans[x]["term"]])), "reminder-bot v0", "inferred")

with open("rows.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print(len(rows), "rows")
