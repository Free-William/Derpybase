# SPDX-License-Identifier: Apache-2.0
"""Sample data only (not part of the app): invented prior authorization requests, seeded. Names, codes and
provider numbers are invented (provider groups start with 9). The 72-hour expedited and 7-day standard limits
are modelled on the US federal prior authorization timeframes; check current rules before relying on them.
Plants five bad changes (PLANTED)."""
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
REV = [("rn1", "Pat Quinlan, RN", "RN"), ("rn2", "Ola Mensah, RN", "RN"), ("md1", "Dr. Iris Vance", "MD"),
       ("do1", "Dr. Sam Okoro", "DO")]
for r, n, c in REV:
    for a, v in (("kind", "reviewer"), ("name", n), ("credential", c)):
        add(b0, t0, "reviewer:" + r, a, v, "UM roster")
SVC = [("MRI lumbar spine", "ZI101", "Imaging"), ("Knee arthroscopy", "ZS220", "Surgery"),
       ("Physical therapy (12 visits)", "ZT310", "Therapy"), ("Power wheelchair", "ZD415", "DME"),
       ("Skilled nursing stay", "ZN520", "Inpatient"), ("CT chest", "ZI102", "Imaging")]
for name, code, cat in SVC:
    sid = "service:" + code
    for a, v in (("kind", "service"), ("name", name), ("code", code), ("category", cat)):
        add(b0, t0, sid, a, v, "benefit catalogue (invented codes)")
for i in range(1, 9):
    pid = "provider:P%d" % i
    for a, v in (("kind", "provider"), ("name", ["Elm", "Birch", "Cedar", "Alder", "Rowan", "Hazel", "Maple", "Aspen"][i - 1]
                                          + " Medical Group"), ("npi_group", "9%09d" % rnd.randint(0, 10**9 - 1))):
        add(b0, t0, pid, a, v, "provider data")
FIRST = ["Arlo", "Bea", "Cyrus", "Dot", "Edie", "Fen", "Gus", "Hattie", "Iggy", "Juno", "Kit", "Lark"]
for i, f in enumerate(FIRST):
    mid = "member:M%03d" % (i + 1)
    for a, v in (("kind", "member"), ("name", f + " Pinwheel"), ("dob", "19%02d-%02d-%02d" % (rnd.randint(35, 99), rnd.randint(1, 12), rnd.randint(1, 28))),
                 ("plan", rnd.choice(["Bronze", "Silver", "Gold", "Medicare Advantage"]))):
        add(b0, t0, mid, a, v, "enrollment file")
reqs, n, NURSE = {}, 0, []
days = [dt.date(2026, 11, 9) + dt.timedelta(d) for d in range(12)]
days = [d for d in days if d.weekday() < 5]
for di, day in enumerate(days, start=2):
    ib, iat = "%02d-intake-%s" % (di, day), "%sT12:00" % day
    for _ in range(rnd.randint(3, 5)):
        n += 1
        rid = "request:PA-%04d" % n
        svc = rnd.choice(SVC)
        urg = "Expedited" if rnd.random() < .3 else "Standard"
        units = {"Therapy": 12, "Inpatient": rnd.choice([14, 21, 30]), "DME": 1}.get(svc[2], 1)
        reqs[rid] = {"status": "Received", "units": units, "urg": urg}
        for a, v in (("kind", "request"), ("status", "Received"), ("urgency", urg),
                     ("received_at", "%sT%02d:%02d" % (day, rnd.randint(8, 11), rnd.randint(0, 59))),
                     ("requested_units", str(units)), ("approved_units", ""), ("decided_at", ""), ("decided_by", ""),
                     ("denial_reason", ""), ("criteria_met", "")):
            add(ib, iat, rid, a, v, "provider portal")
        edge(ib, iat, "edge:%s:m" % rid, rid, "for_member", "member:M%03d" % rnd.randint(1, 12), "provider portal")
        edge(ib, iat, "edge:%s:s" % rid, rid, "for_service", "service:" + svc[1], "provider portal")
        edge(ib, iat, "edge:%s:p" % rid, rid, "from_provider", "provider:P%d" % rnd.randint(1, 8), "provider portal")
    b, at = "%02d-reviews-%s" % (di, day), "%sT17:30" % day
    touched = set()
    for rid, r in reqs.items():
        if r["status"] in ("Approved", "Denied", "Partially approved", "Withdrawn") or rnd.random() < .3:
            continue
        if r["status"] == "Received" and rid.endswith(tuple("13579")) is False and r["urg"] == "Standard" and rnd.random() < .4:
            continue
        touched.add(rid)
        s = "review notes %s" % day
        if r["status"] == "Received":
            r["status"] = "Clinical review"
        elif r["status"] == "Pended for information":
            r["status"] = "Clinical review"
        elif r["status"] == "Clinical review":
            roll = rnd.random()
            when = "%sT%02d:%02d" % (day, rnd.randint(13, 17), rnd.randint(0, 59))
            if roll < .15:
                r["status"] = "Pended for information"
            elif roll < .7:
                r["status"] = "Approved"
                rv = rnd.choice(["rn1", "rn2", "md1"])
                for a, v in (("approved_units", str(r["units"])), ("decided_by", "reviewer:" + rv), ("decided_at", when), ("criteria_met", "yes")):
                    add(b, at, rid, a, v, s)
            elif roll < .85 and r["units"] > 1:
                r["status"] = "Partially approved"
                for a, v in (("approved_units", str(max(1, r["units"] // 2))), ("denial_reason", "Not medically necessary"),
                             ("decided_by", "reviewer:md1"), ("decided_at", when), ("criteria_met", "partly")):
                    add(b, at, rid, a, v, s)
            else:
                r["status"] = "Denied"
                for a, v in (("denial_reason", rnd.choice(["Not medically necessary", "Not a covered benefit", "Out of network"])),
                             ("decided_by", "reviewer:" + rnd.choice(["md1", "do1"])), ("decided_at", when), ("criteria_met", "no")):
                    add(b, at, rid, a, v, s)
        add(b, at, rid, "status", r["status"], s)
    free = [x for x, r in reqs.items() if r["status"] == "Clinical review" and x not in touched]
    step = di - 2
    if step >= 1 and free and not NURSE:   # planted: a nurse reviewer denies; only a physician may
        x = free.pop(0)
        NURSE.append(x)
        for a, v in (("denial_reason", "Not medically necessary"), ("decided_by", "reviewer:rn2"),
                     ("decided_at", "%sT15:10" % day), ("status", "Denied")):
            add(b, at, x, a, v, "review notes %s" % day)
    if step == 2 and free:   # planted: approval with no units recorded
        x = free.pop(0)
        for a, v in (("decided_by", "reviewer:rn1"), ("decided_at", "%sT14:00" % day), ("status", "Approved")):
            add(b, at, x, a, v, "review notes %s" % day)
    if step == 3:   # planted: enrollment and the portal disagree about a date of birth in the same load
        add(b, at, "member:M004", "dob", "1961-04-09", "enrollment file (monthly)")
        add(b, at, "member:M004", "dob", "1961-09-04", "provider portal")
        add(b, at, "request:PA-0003", "urgency", "Urgent", "fax cover sheet")   # planted: outside the domain
    if step in (2, 5):   # an AI criteria checker suggests outcomes: inferred, so they stay proposed; it never decides
        for x in [x for x in free][:3]:
            add(b, at, x, "criteria_met", rnd.choice(["yes", "partly"]), "criteria-assistant v0", "inferred")

with open("rows.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print(len(rows), "rows")
