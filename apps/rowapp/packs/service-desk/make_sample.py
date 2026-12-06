# SPDX-License-Identifier: Apache-2.0
"""Sample data only (not part of the app): an invented IT service desk, seeded. On 2026-11-16 the SLA policy
tightens P2 from 48 to 24 hours; the as-of clock shows breaches under the policy as it was known then.
Plants five bad changes (PLANTED)."""
import csv
import datetime as dt
import random

rnd = random.Random(5)
rows = []


def add(b, at, ent, attr, value, source, origin="observed"):
    rows.append([b, at, ent, attr, value, source, origin, ""])


def edge(b, at, eid, frm, kind, to, source):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(b, at, eid, a, v, source)


b0, t0 = "01-setup", "2026-11-02T07:00"
for p, h in (("P1", 8), ("P2", 48), ("P3", 96), ("P4", 160)):
    add(b0, t0, "sla:" + p, "kind", "sla", "SLA policy v1", "supplied")
    add(b0, t0, "sla:" + p, "name", p, "SLA policy v1", "supplied")
    add(b0, t0, "sla:" + p, "target_hours", str(h), "SLA policy v1", "supplied")
AG = [("rui", "Rui Costa"), ("sol", "Sol Amari"), ("tom", "Tomasz Nowak"), ("uma", "Uma Bose")]
for a, n in AG:
    for k2, v in (("kind", "agent"), ("name", n), ("team", "Service desk")):
        add(b0, t0, "agent:" + a, k2, v, "HR roster")
SV = ["Email", "VPN", "Laptops", "Payroll app", "Wi-Fi"]
for s in SV:
    sid = "service:" + s.lower().replace(" ", "-")
    add(b0, t0, sid, "kind", "service", "service catalogue")
    add(b0, t0, sid, "name", s, "service catalogue")
TOPIC = {"Email": ("Software", ["Mailbox full", "Can't send to external", "Calendar not syncing"]),
         "VPN": ("Network", ["VPN drops every hour", "VPN won't connect from home", "Slow VPN"]),
         "Laptops": ("Hardware", ["Battery swelling", "Screen flicker", "Keyboard keys stuck", "New laptop request"]),
         "Payroll app": ("Access", ["Locked out of payroll", "Need payroll approver role", "Payslip missing"]),
         "Wi-Fi": ("Network", ["Office Wi-Fi drops", "Guest Wi-Fi password", "Wi-Fi slow on floor 3"])}
tickets, n = {}, 1000
days = [dt.date(2026, 11, 2) + dt.timedelta(d) for d in range(24)]
days = [d for d in days if d.weekday() < 5]
PLANTED = {4: "no_resolution", 7: "bad_priority", 10: "reopen_closed", 13: "conflict"}
for di, day in enumerate(days, start=2):
    b, at = "%02d-updates-%s" % (di, day.isoformat()), day.isoformat() + "T18:00"
    if day == dt.date(2026, 11, 16):
        add("%02d-policy" % di, day.isoformat() + "T07:00", "sla:P2", "target_hours", "24", "SLA policy v2 (approved 2026-11-13)", "supplied")
    ib, iat = "%02d-intake-%s" % (di, day.isoformat()), day.isoformat() + "T17:00"   # arrivals: their own batch
    for _ in range(rnd.randint(3, 6)):
        n += 1
        tid = "ticket:INC-%d" % n
        svc = rnd.choice(SV)
        cat, titles = TOPIC[svc]
        hr = rnd.randint(8, 16)
        tickets[tid] = {"status": "New", "assignee": "", "opened": "%sT%02d:%02d" % (day, hr, rnd.randint(0, 59)),
                        "priority": rnd.choice(["P1", "P2", "P2", "P3", "P3", "P3", "P4"])}
        for k2, v in (("kind", "ticket"), ("title", rnd.choice(titles)), ("status", "New"),
                      ("priority", tickets[tid]["priority"]), ("channel", rnd.choice(["Email", "Portal", "Phone", "Chat"])),
                      ("category", cat if rnd.random() < .6 else ""), ("requester", "staff-%03d" % rnd.randint(1, 400)),
                      ("assignee", ""), ("opened", tickets[tid]["opened"]), ("resolved_at", ""), ("resolution", "")):
            add(ib, iat, tid, k2, v, "intake")
        edge(ib, iat, "edge:%s:svc" % tid, tid, "for_service", "service:" + svc.lower().replace(" ", "-"), "intake")
    touched = set()
    for tid, t in tickets.items():
        if t["status"] in ("Closed",) or rnd.random() < .15:
            continue
        touched.add(tid)
        s = "agent update %s" % day
        if t["status"] == "New":
            t["assignee"] = rnd.choice(AG)[0]
            add(b, at, tid, "assignee", "agent:" + t["assignee"], "dispatcher")
            t["status"] = "Assigned"
        elif t["status"] == "Assigned":
            t["status"] = "In progress"
        elif t["status"] == "In progress":
            if rnd.random() < .2:
                t["status"] = "Waiting on customer"
            else:
                t["status"] = "Resolved"
                h = min(17, int(t["opened"][11:13]) + rnd.randint(1, 6)) if t["opened"][:10] == str(day) else rnd.randint(9, 17)
                add(b, at, tid, "resolved_at", "%sT%02d:%02d" % (day, h, rnd.randint(0, 59)), s)
                add(b, at, tid, "resolution", rnd.choice(["Reset credentials", "Replaced part", "Config fix",
                                                          "Known issue: workaround sent", "Reinstalled client"]), s)
        elif t["status"] == "Waiting on customer":
            t["status"] = "In progress"
        elif t["status"] == "Resolved":
            t["status"] = "Closed"
        add(b, at, tid, "status", t["status"], s)
    k = PLANTED.get(di - 1)
    ip = [x for x, t in tickets.items() if t["status"] == "In progress" and x not in touched]
    if k == "no_resolution" and ip:
        add(b, at, ip[0], "status", "Resolved", "agent update %s" % day)
    elif k == "bad_priority":
        add(b, at, list(tickets)[-1], "priority", "P0", "email from a director")
    elif k == "reopen_closed":
        cl = [x for x, t in tickets.items() if t["status"] == "Closed" and x not in touched]
        add(b, at, cl[0], "status", "In progress", "requester replied to closed ticket")
    elif k == "conflict":
        x = [x for x, t in tickets.items() if t["status"] == "Assigned" and x not in touched][0]
        add(b, at, x, "assignee", "agent:rui", "dispatcher")
        add(b, at, x, "assignee", "agent:uma", "chat bot")
    if di % 3 == 0:
        un = [x for x in tickets if not any(r[2] == x and r[3] == "category" and r[4] for r in rows)]
        for x in un[:2]:
            add(b, at, x, "category", rnd.choice(["Access", "Hardware", "Software", "Network"]), "triage-bot", "inferred")

# ---- Synthetic depth (added 2026-12-05). Invented, plausible, not accurate: second-line teams, more services and
# about three times the tickets, plus new fields (site, requester department, users affected, satisfaction score), so
# the queue, SLA and load views have enough to group and compare. A separate seed, appended after the rows above, so
# every original row (and every planted bad change) is unchanged. Every synthetic move follows rules.csv.
syn = random.Random(1205)
SAG = [("vik", "Vikram Rao", "Network ops"), ("wen", "Wen Li", "Network ops"), ("xan", "Xander Kole", "Endpoint"),
       ("yas", "Yasmin Haddad", "Endpoint"), ("zoe", "Zoe Ferreira", "Apps support"), ("abe", "Abe Morales", "Apps support")]
for a, n2, team in SAG:
    for k2, v in (("kind", "agent"), ("name", n2), ("team", team)):
        add(b0, t0, "agent:" + a, k2, v, "HR roster")
SSV = {"Printers": ("Hardware", ["Printer jam on floor 2", "Can't add printer", "Scan to email broken"], "Endpoint"),
       "Phones": ("Hardware", ["Desk phone no dial tone", "Voicemail PIN reset", "Softphone echo"], "Endpoint"),
       "CRM": ("Software", ["CRM report times out", "Need CRM admin access", "CRM duplicates on import"], "Apps support"),
       "File shares": ("Access", ["Can't open team drive", "Need access to finance share", "Share out of space"], "Apps support"),
       "Video calls": ("Software", ["Camera not detected", "Room system won't join", "Screen share black"], "Endpoint"),
       "Firewall": ("Network", ["Site blocked by mistake", "Port request for vendor", "Firewall rule review"], "Network ops")}
for sname in SSV:
    sid = "service:" + sname.lower().replace(" ", "-")
    add(b0, t0, sid, "kind", "service", "service catalogue")
    add(b0, t0, sid, "name", sname, "service catalogue")
ALLSV = {k2: (v[0], v[1], "Service desk") for k2, v in TOPIC.items()}
ALLSV.update({k2: (v[0], v[1], v[2]) for k2, v in SSV.items()})
TEAM_AG = {}
for a, _, team in SAG:
    TEAM_AG.setdefault(team, []).append(a)
TEAM_AG["Service desk"] = [a for a, _ in AG]
SITES = ["HQ", "HQ", "HQ", "Riverside", "Riverside", "Northgate", "Remote", "Remote"]
DEPTS = ["Finance", "Sales", "Engineering", "Operations", "People", "Legal", "Marketing", "Support"]
stk, sn = {}, 5000
for di, day in enumerate(days, start=2):
    b, at = "%02d-updates-%s" % (di, day.isoformat()), day.isoformat() + "T18:00"
    ib, iat = "%02d-intake-%s" % (di, day.isoformat()), day.isoformat() + "T17:00"
    for _ in range(syn.randint(4, 9)):
        sn += 1
        tid = "ticket:INC-%d" % sn
        svc = syn.choice(list(ALLSV))
        cat, titles, team = ALLSV[svc]
        hr = syn.randint(7, 16)
        pr = syn.choice(["P1", "P2", "P2", "P3", "P3", "P3", "P3", "P4", "P4"])
        stk[tid] = {"status": "New", "assignee": "", "opened": "%sT%02d:%02d" % (day, hr, syn.randint(0, 59)), "team": team,
                    "pace": syn.choice([.9, .95, 1]) if pr in ("P1", "P2") else syn.choice([.7, .8, .9])}
        for k2, v in (("kind", "ticket"), ("title", syn.choice(titles)), ("status", "New"), ("priority", pr),
                      ("channel", syn.choice(["Email", "Portal", "Portal", "Phone", "Chat", "Chat"])),
                      ("category", cat if syn.random() < .75 else ""), ("requester", "staff-%03d" % syn.randint(1, 900)),
                      ("assignee", ""), ("opened", stk[tid]["opened"]), ("resolved_at", ""), ("resolution", ""),
                      ("site", syn.choice(SITES)), ("department", syn.choice(DEPTS)),
                      ("users_affected", str(syn.choice([1, 1, 1, 1, 2, 3, 8, 25, 120]) if pr != "P1" else syn.choice([40, 150, 600])))):
            add(ib, iat, tid, k2, v, "intake")
        edge(ib, iat, "edge:%s:svc" % tid, tid, "for_service", "service:" + svc.lower().replace(" ", "-"), "intake")
    for tid in sorted(stk):
        t = stk[tid]
        if t["status"] == "Closed" or t["opened"][:10] == str(day) and t["status"] != "New" or syn.random() > t["pace"]:
            continue
        s = "agent update %s" % day
        if t["status"] == "New":
            t["assignee"] = syn.choice(TEAM_AG[t["team"]])
            add(b, at, tid, "assignee", "agent:" + t["assignee"], "dispatcher")
            t["status"] = "Assigned"
        elif t["status"] == "Assigned":
            t["status"] = "In progress"
        elif t["status"] == "In progress":
            if syn.random() < .18:
                t["status"] = "Waiting on customer"
            else:
                t["status"] = "Resolved"
                add(b, at, tid, "resolved_at", "%sT%02d:%02d" % (day, syn.randint(9, 17), syn.randint(0, 59)), s)
                add(b, at, tid, "resolution", syn.choice(["Reset credentials", "Replaced part", "Config fix", "Access granted",
                                                          "Known issue: workaround sent", "Reinstalled client", "Escalated to vendor; fixed"]), s)
        elif t["status"] == "Waiting on customer":
            t["status"] = "In progress"
        elif t["status"] == "Resolved":
            t["status"] = "Closed"
            if syn.random() < .45:   # about half of requesters answer the survey
                add(b, at, tid, "csat", str(syn.choice([5, 5, 5, 4, 4, 4, 3, 2, 1])), "satisfaction survey")
        add(b, at, tid, "status", t["status"], s)

rows.sort(key=lambda r: r[1])   # stable: keeps every batch in recorded-time order when synthetic rows open a batch
with open("rows.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print(len(rows), "rows")
