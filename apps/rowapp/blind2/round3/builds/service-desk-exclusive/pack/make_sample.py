"""Generate rows.csv: invented sample data for Northgate Service Desk (Meridian Freight Co-op, all made up).
Every row goes through the gate at build time; the PLANTED rows at the end are meant to be held."""
import csv, os, random, datetime as dt
R = random.Random(41)
HERE = os.path.dirname(os.path.abspath(__file__))
EV = []  # (time, seq, source, origin, [(entity, attr, value)])
def T(d, h=0, m=0): return (dt.datetime(2026, 11, 1) + dt.timedelta(days=d, hours=h, minutes=m)).strftime("%Y-%m-%dT%H:%M")
def ev(t, source, rows, origin="supplied"): EV.append((t, len(EV), source, origin, rows))
def fact(e, **kw): return [(e, k, v) for k, v in kw.items()]
def edge(eid, frm, kind, to): return fact(eid, **{"from": frm, "kind": kind, "to": to, "rule": "set by service desk"})

groups = {"g:desk": "Service Desk", "g:network": "Network Operations", "g:apps": "Business Applications", "g:db": "Database Team", "g:endpoint": "Endpoint Support", "g:change": "Change Advisory"}
for g, n in groups.items(): ev(T(0, 8), "directory", fact(g, kind="group", name=n), "observed")
people = [  # id, name, role, group, dept
 ("lena", "Lena Hoffmann", "Service desk manager", "g:desk", "IT"), ("omar", "Omar Haddad", "Group lead", "g:network", "IT"),
 ("priya", "Priya Raman", "Agent", "g:network", "IT"), ("jonas", "Jonas Berg", "Agent", "g:apps", "IT"),
 ("mei", "Mei Tanaka", "Group lead", "g:apps", "IT"), ("carlos", "Carlos Duarte", "Agent", "g:db", "IT"),
 ("nadia", "Nadia Petrova", "Agent", "g:endpoint", "IT"), ("tobias", "Tobias Lindqvist", "Agent", "g:endpoint", "IT"),
 ("ines", "Ines Okoro", "Agent", "g:desk", "IT"), ("sam", "Sam Whitfield", "Agent", "g:desk", "IT"),
 ("grace", "Grace Mbeki", "Change manager", "g:change", "IT"), ("viktor", "Viktor Salo", "Manager", "", "Operations"),
 ("hana", "Hana Sorensen", "Manager", "", "Finance"),
]
reqs = [("ava", "Ava Lindgren", "Finance"), ("ben", "Ben Okafor", "Warehouse"), ("cleo", "Cleo Martins", "Dispatch"), ("dev", "Dev Kapoor", "Sales"),
        ("elin", "Elin Aasen", "Finance"), ("farid", "Farid Nasser", "Warehouse"), ("gita", "Gita Rao", "HR"), ("hugo", "Hugo Verbeek", "Dispatch"),
        ("iris", "Iris Calder", "Sales"), ("joel", "Joel Brandt", "Operations"), ("kira", "Kira Yamada", "Customer care"), ("leo", "Leo Marchetti", "Customer care")]
for pid, n, role, g, d in people:
    ev(T(0, 8, 5), "directory", fact("person:" + pid, kind="person", name=n, role=role, group=g, department=d, email=pid + "@meridian-freight.example"), "observed")
for pid, n, d in reqs:
    ev(T(0, 8, 6), "directory", fact("person:" + pid, kind="person", name=n, role="Requester", department=d, email=pid + "@meridian-freight.example"), "observed")
cis = [("ci:erp-app", "ERP application", "Application", "Production", "High", "g:apps"), ("ci:erp-db", "ERP database cluster", "Database", "Production", "High", "g:db"),
       ("ci:wh-sw", "Warehouse core switch", "Network", "Production", "High", "g:network"), ("ci:vpn", "Remote access VPN", "Network", "Production", "Medium", "g:network"),
       ("ci:mail", "Mail gateway", "Server", "Production", "High", "g:apps"), ("ci:tms", "Dispatch routing app", "Application", "Production", "High", "g:apps"),
       ("ci:fs01", "File server FS01", "Server", "Production", "Medium", "g:endpoint"), ("ci:prn-hq", "HQ floor 2 printer", "Printer", "Office", "Low", "g:endpoint"),
       ("ci:lt-pool", "Loaner laptop pool", "Laptop", "Office", "Low", "g:endpoint"), ("ci:crm-stg", "Customer portal (staging)", "Application", "Staging", "Low", "g:apps"),
       ("ci:wifi", "Depot Wi-Fi controllers", "Network", "Production", "Medium", "g:network"), ("ci:rpt-db", "Reporting database", "Database", "Production", "Medium", "g:db")]
for cid, n, t, env, crit, g in cis:
    ev(T(0, 8, 10), "cmdb discovery", fact(cid, kind="ci", name=n, ci_type=t, env=env, criticality=crit, health="Operational", owner_group=g), "observed")
kbs = [("Reset a forgotten network password", "Use the self-service portal; if locked after 3 tries ask the desk to unlock."),
       ("Connect to the VPN from a depot laptop", "Install the client from the software centre, sign in with your staff id."),
       ("Printer shows offline on floor 2", "Power cycle, then re-add the printer by its queue name."),
       ("ERP slow at month end", "Known: nightly reconcile job overlaps with morning use; retry after 10:00."),
       ("Request a loaner laptop", "Raise a request; pickup from the desk with photo id."),
       ("Mail bounce: mailbox full", "Archive old mail or ask for a quota increase.")]
for i, (t, b) in enumerate(kbs, 1):
    ev(T(1, 9, i), "knowledge team", fact("kb:KB%04d" % i, kind="kb", name=t, body=b, kb_state="Published" if i != 6 else "Draft", author="person:lena"))

TEMPL = [("Network", "Warehouse scanners drop off Wi-Fi", "ci:wifi", "g:network"), ("Network", "VPN disconnects every few minutes", "ci:vpn", "g:network"),
         ("Hardware", "Printer on floor 2 jams on every job", "ci:prn-hq", "g:endpoint"), ("Hardware", "Laptop will not boot after update", "ci:lt-pool", "g:endpoint"),
         ("Software", "ERP screen freezes when posting orders", "ci:erp-app", "g:apps"), ("Software", "Dispatch routing app shows stale routes", "ci:tms", "g:apps"),
         ("Email", "Outbound mail delayed by hours", "ci:mail", "g:apps"), ("Database", "Reporting queries time out", "ci:rpt-db", "g:db"),
         ("Access", "Cannot sign in to file share", "ci:fs01", "g:endpoint"), ("Database", "ERP database failover alarm", "ci:erp-db", "g:db"),
         ("Network", "Warehouse switch port flapping", "ci:wh-sw", "g:network"), ("Software", "Customer portal login loop on staging", "ci:crm-stg", "g:apps")]
members = {}
for pid, n, role, g, d in people:
    if g and role in ("Agent", "Group lead"): members.setdefault(g, []).append(pid)
LV = ["High", "Medium", "Low"]
SOURCES = ["service desk portal", "phone log", "monitoring alert", "email intake"]
incs = []
for n in range(1, 37):
    cat, desc, ci, g = R.choice(TEMPL)
    iid = "incident:INC%07d" % (10000 + n)
    op = T(R.choice(range(14, 33)) , R.randint(7, 17), R.randint(0, 59)) if n < 34 else T(33, R.randint(6, 8), R.randint(0, 59))
    imp, urg = R.choice(LV), R.choice(LV)
    who = R.choice(reqs)[0]
    ch = R.choice(["Phone", "Portal", "Email", "Walk-up"]) if ci not in ("ci:wh-sw",) else "Monitoring"
    stage = R.choices(["new", "prog", "hold", "resolved", "closed", "canceled"], [3, 6, 3, 5, 14, 2])[0] if n < 34 else R.choice(["new", "prog", "prog"])
    incs.append(dict(id=iid, cat=cat, desc=desc, ci=ci, g=g, op=op, imp=imp, urg=urg, who=who, ch=ch, stage=stage, n=n))
NOW = "2026-12-04T08:30"
def addm(t, h): return (dt.datetime.strptime(t, "%Y-%m-%dT%H:%M") + dt.timedelta(minutes=int(h * 60))).strftime("%Y-%m-%dT%H:%M")
def score(i): return {"High": 1, "Medium": 2, "Low": 3}[i["imp"]] + {"High": 1, "Medium": 2, "Low": 3}[i["urg"]]
for i in incs:
    iid = i["id"]
    ev(i["op"], "service desk portal", fact(iid, kind="incident", short_desc=i["desc"], description=i["desc"] + ". Reported by the user; details in comments.", category=i["cat"],
       channel=i["ch"], impact=i["imp"], urgency=i["urg"], status="New", requester="person:" + i["who"], assignment_group=i["g"], assignee="", opened_at=i["op"]), "supplied")
    ev(i["op"], "service desk portal", edge("edge:%s:ci" % iid.split(":")[1], iid, "affects", i["ci"]))
    if i["stage"] in ("new",): continue
    a = "person:" + R.choice(members[i["g"]]); t = addm(i["op"], R.uniform(0.2, 2))
    if t > NOW: i["stage"] = "new"; continue
    if i["stage"] == "canceled":
        ev(t, "service desk portal", fact(iid, status="Canceled")); continue
    ev(t, "service desk portal", fact(iid, assignee=a, status="In progress"))
    i["a"] = a
    if i["stage"] == "prog":
        if R.random() < .5: ev(addm(t, 1), "agent note", fact("comment:C-%s-1" % iid[-5:], kind="comment", body=R.choice(["Checked logs, nothing obvious yet.", "Asked the user to retry and send a screenshot.", "Vendor ticket opened, waiting for a call back."]), author=a, visibility="Work note") + edge("edge:comment:C-%s-1" % iid[-5:], "comment:C-%s-1" % iid[-5:], "on", iid)); 
        continue
    if i["stage"] == "hold":
        ev(addm(t, 1.5), "service desk portal", fact(iid, status="On hold", hold_reason=R.choice(["Awaiting customer", "Awaiting vendor"]))); continue
    dur = R.choice([0.7, 1.5, 3, 5, 7, 10, 20, 30, 50, 90]) if score(i) > 2 else R.choice([2, 3.5, 5, 7])
    rt = addm(t, max(0.4, dur - 1))
    if rt > NOW: i["stage"] = "prog"; continue
    f = dict(status="Resolved", resolved_at=rt, resolution_code=R.choice(["Fixed", "Fixed", "Workaround", "User error", "No fault found"]),
             resolution_notes=R.choice(["Restarted the service and verified with the user.", "Replaced the faulty part.", "Applied the vendor patch.", "Cleared the cache and re-synced.", "Reset the session and confirmed access."]))
    if score(i) <= 2: f["cause"] = R.choice(["Failed firmware after unattended update.", "Disk saturation on the primary node.", "Misconfigured route after the weekend change."])
    ev(rt, "service desk portal", fact(iid, **f))
    if i["stage"] == "closed":
        ct = addm(rt, R.randint(20, 70))
        if ct > NOW: i["stage"] = "resolved"; continue
        ev(ct, "service desk portal", fact(iid, status="Closed", confirmed="Yes"))
# comments from requesters
for k, i in enumerate(incs[:12]):
    cid = "comment:C-%s-0" % i["id"][-5:]
    ev(addm(i["op"], 0.1), "service desk portal", fact(cid, kind="comment", body=R.choice(["It started this morning and is blocking my work.", "Several people on my floor see the same thing.", "Happened right after the weekend maintenance."]), author="person:" + i["who"], visibility="Public") + edge("edge:" + cid, cid, "on", i["id"]))
# problems
probs = [("PRB0000101", "Warehouse Wi-Fi controller firmware drops clients", "Investigating", "g:network", "priya", "", "Roll clients to the 2.4GHz profile.", [1, 2]),
         ("PRB0000102", "Month-end ERP freeze from overlapping jobs", "Known error", "g:apps", "jonas", "", "Postpone the reconcile job to 10:00.", [5]),
         ("PRB0000103", "Mail relay queue backs up at peak", "Resolved", "g:apps", "mei", "Relay thread pool capped at 20.", "", [7]),
         ("PRB0000104", "Intermittent printer jams on floor 2", "New", "g:endpoint", "", "", "", [3])]
lin = {}
for k, (pid, t, st, g, ow, rc, wa, ns) in enumerate(probs):
    e = "problem:" + pid; t0 = T(25 + k, 9)
    ev(t0, "problem manager", fact(e, kind="problem", short_desc=t, category="Network", impact="Medium", urgency="Medium", status="New", assignment_group=g, assignee="", requester="person:lena", opened_at=t0))
    for n in ns:
        inc = [x for x in incs if x["n"] == n][0]
        ev(addm(t0, 0.1), "problem manager", edge("edge:%s:inc%d" % (pid, n), inc["id"], "linked_problem", e))
    if st != "New":
        ev(addm(t0, 1), "problem manager", fact(e, assignee="person:" + ow, status="Investigating"))
    if st == "Known error": ev(addm(t0, 30), "problem manager", fact(e, workaround=wa, status="Known error"))
    if st == "Resolved": ev(addm(t0, 40), "problem manager", fact(e, root_cause=rc, status="Resolved"))
# requests
catalog = [("Loaner laptop (2 weeks)", 0), ("Standard monitor", 180), ("New starter bundle (laptop, phone)", 1450), ("Extra ERP licence", 620), ("Shared mailbox", 0), ("Docking station", 95), ("Mobile data pack", 40)]
for n in range(1, 16):
    it, cost = R.choice(catalog); who = R.choice(reqs)[0]; e = "request:REQ%07d" % (20000 + n); op = T(R.randint(20, 33), R.randint(7, 16), R.randint(0, 59))
    ev(op, "service desk portal", fact(e, kind="request", short_desc=it, item=it, category="Hardware" if "licence" not in it and "mailbox" not in it else "Software", cost="%.2f" % cost, status="New", requester="person:" + who, assignment_group="g:desk", assignee="", approver="", opened_at=op))
    st = R.choice(["new", "appr", "done", "prog", "rej"])
    t = addm(op, 1)
    if st == "new" or t > NOW: continue
    if cost > 100:
        ev(t, "service desk portal", fact(e, status="Awaiting approval"))
        if st == "appr": continue
        ap = "person:viktor" if cost > 1000 or R.random() < .5 else "person:hana"
        if st == "rej": ev(addm(t, 5), "approvals", fact(e, approver=ap, status="Rejected")); continue
        ev(addm(t, 5), "approvals", fact(e, approver=ap, status="Approved"))
        ev(addm(t, 6), "service desk portal", fact(e, assignee="person:ines", status="In progress"))
    else:
        ev(t, "service desk portal", fact(e, assignee="person:sam", status="In progress"))
    if st == "done":
        ft = addm(t, 30)
        if ft < NOW:
            ev(ft, "service desk portal", fact(e, fulfilled_at=ft, status="Fulfilled")); ev(addm(ft, 48), "service desk portal", fact(e, status="Closed")) if addm(ft, 48) < NOW else None
# changes
chg = [("CHG0000301", "Patch depot Wi-Fi controller firmware", "Normal", "High", "ci:wifi", "g:network", "omar", "Review", "2026-11-29", "2026-11-29", "Successful"),
       ("CHG0000302", "Upgrade ERP application to 14.2", "Normal", "High", "ci:erp-app", "g:apps", "mei", "Scheduled", "2026-12-12", "2026-12-12", ""),
       ("CHG0000303", "Rotate VPN certificates", "Standard", "Low", "ci:vpn", "g:network", "priya", "Closed", "2026-11-22", "2026-11-22", "Successful"),
       ("CHG0000304", "Add reporting database replica", "Normal", "Medium", "ci:rpt-db", "g:db", "carlos", "Authorize", "2026-12-10", "2026-12-11", ""),
       ("CHG0000305", "Emergency fix: mail relay thread pool", "Emergency", "Medium", "ci:mail", "g:apps", "jonas", "Closed", "2026-12-01", "2026-12-01", "Successful"),
       ("CHG0000306", "Replace floor 2 printer fuser", "Standard", "Low", "ci:prn-hq", "g:endpoint", "nadia", "Assess", "", "", ""),
       ("CHG0000307", "Move depot Wi-Fi to new controllers", "Normal", "Medium", "ci:wifi", "g:network", "omar", "Implement", "2026-12-03", "2026-12-05", "")]
for k, (cid, t, ty, rk, ci, g, rq, st, ps, pe, out) in enumerate(chg):
    e = "change:" + cid; t0 = T(14 + k * 2, 10)
    ev(t0, "change calendar", fact(e, kind="change", short_desc=t, change_type=ty, category="Software" if "ERP" in t else "Network", status="New", requester="person:" + rq, assignment_group="", assignee="", approver="", opened_at=t0))
    ev(t0, "change calendar", edge("edge:%s:ci" % cid, e, "for_ci", ci))
    order = ["Assess", "Authorize", "Scheduled", "Implement", "Review", "Closed"]
    if st == "New": continue
    ev(addm(t0, 2), "change calendar", fact(e, assignment_group=g, status="Assess"))
    if st == "Assess": continue
    ev(addm(t0, 20), "change calendar", fact(e, risk=rk, backout_plan="Restore the saved configuration and roll back the package.", status="Authorize"))
    if st == "Authorize": continue
    ap = "person:grace"
    ev(addm(t0, 30), "change board", fact(e, approver=ap, planned_start=ps, planned_end=pe, status="Scheduled"))
    if st == "Scheduled": continue
    imp_t = (dt.datetime.strptime(ps, "%Y-%m-%d") + dt.timedelta(hours=22)).strftime("%Y-%m-%dT%H:%M")
    ev(imp_t, "change calendar", fact(e, assignee="person:" + rq, status="Implement"))
    if st == "Implement": continue
    ev(addm(imp_t, 3), "change calendar", fact(e, outcome=out or "Successful", status="Review"))
    if st == "Review": continue
    ev(addm(imp_t, 40), "change board", fact(e, status="Closed"))
# PLANTED: each should be held by the gate (comment gives the expected code)
def planted(k, rows, src="service desk portal"): ev(T(33, 8, 40 + k), src, rows)
newinc = [i for i in incs if i["stage"] == "new"][0]
planted(0, fact(newinc["id"], status="Resolved", resolved_at=NOW, resolution_code="Fixed", resolution_notes="Skipped triage"))       # no rule: New to Resolved
p1 = [i for i in incs if i["stage"] == "prog" and score(i) <= 2]
tgt = (p1 or [i for i in incs if i["stage"] == "prog"])[0]
planted(1, fact(tgt["id"], status="Resolved", resolved_at=NOW, resolution_code="Fixed", resolution_notes="Rebooted", cause="") if score(tgt) <= 2 else fact(tgt["id"], status="Resolved", resolved_at=NOW))  # guard: P1 cause / notes
planted(2, fact("request:REQ0029001", kind="request", short_desc="Second monitor for self", item="Standard monitor", cost="180.00", status="Awaiting approval", requester="person:ava", assignment_group="g:desk", assignee="", approver="", opened_at=NOW))   # (new) must start New
planted(3, fact(tgt["id"], assignee="person:carlos"))                                                              # assignee not in group (guard)
planted(4, fact("incident:INC0010999", kind="incident", short_desc="Phones dead in depot office", category="Telephony", impact="High", urgency="High", status="New", requester="person:cleo", assignment_group="g:network", assignee="", opened_at=NOW))  # HOLD-UNKNOWN-CODE
planted(5, fact("incident:INC0010998", kind="incident", short_desc="", category="Network", impact="Low", urgency="Low", status="New", requester="person:gita", assignment_group="g:desk", assignee="", opened_at=NOW))      # HOLD-BLANK
planted(6, fact("problem:PRB0000104", status="Resolved", root_cause="Worn rollers"))                                # no rule New->Resolved
c4 = "change:CHG0000304"
planted(7, fact(c4, approver="person:carlos", planned_start="2026-12-10", planned_end="2026-12-11", status="Scheduled"), "change board")  # approver must be Change manager? medium risk is fine; carlos is not requester
planted(8, fact("change:CHG0000302", assignee="person:mei", status="Implement"), "change calendar")                # before planned start
EV.sort(key=lambda x: (x[0], x[1]))
out = csv.writer(open(os.path.join(HERE, "rows.csv"), "w", newline=""))
out.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
last = None; b = 0
for t, _, src, origin, rows in EV:
    b += 1
    for e, a, v in rows: out.writerow(["b%03d" % b, t, e, a, v, src, origin, ""])
print(b, "batches")
