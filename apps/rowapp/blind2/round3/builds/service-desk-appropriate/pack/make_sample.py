"""Sample data only (not app code): an invented IT service desk for an invented company, Quillbridge Logistics.
Every person and system is made up. Plants bad changes (PLANTED) that the gate must hold. Run: python3 make_sample.py"""
import csv, os, random
R = random.Random(7)
rows = []
SLOTS = ["2026-11-18T08:00", "2026-11-24T09:00", "2026-11-30T08:30", "2026-12-01T09:00", "2026-12-02T09:00",
         "2026-12-02T15:00", "2026-12-03T09:00", "2026-12-03T15:00", "2026-12-04T08:30", "2026-12-04T10:30"]
def add(slot, ent, attr, value, source, origin="observed"):
    rows.append(["b%02d" % slot, SLOTS[slot], ent, attr, value, source, origin, ""])
def ent(slot, eid, source, **kv):
    for a, v in kv.items(): add(slot, eid, a, v, source)
def edge(slot, eid, frm, kind, to, source):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)): add(slot, eid, a, v, source)

HR, CMDB, DESK, CON = "HR directory", "CMDB discovery", "Service desk intake", "Agent console"
PEOPLE = [("priya", "Priya Raman", "Service desk agent", "Service Desk"), ("owen", "Owen Hargreaves", "Service desk agent", "Service Desk"),
 ("lena", "Lena Fischer", "Resolver", "Network Ops"), ("tobias", "Tobias Nkemelu", "Resolver", "Server Ops"),
 ("mei", "Mei-Ling Sato", "Resolver", "Applications"), ("rafael", "Rafael Duarte", "Resolver", "Database Team"),
 ("grace", "Grace Odhiambo", "Change Manager", "IT Operations"), ("henrik", "Henrik Voss", "Manager", "IT Operations"),
 ("alma", "Alma Costa", "Requester", "Finance"), ("bruno", "Bruno Keller", "Requester", "Warehouse"),
 ("chloe", "Chloe Armitage", "Requester", "Sales"), ("dev", "Dev Malhotra", "Requester", "Dispatch"),
 ("elif", "Elif Yilmaz", "Requester", "HR"), ("finn", "Finn Larkin", "Requester", "Customer Care"),
 ("gita", "Gita Banerjee", "Requester", "Procurement"), ("hugo", "Hugo Mercier", "Requester", "Fleet")]
for pid, n, r, d in PEOPLE:
    ent(0, "person:" + pid, HR, kind="person", name=n, role=r, dept=d, email=pid + "@quillbridge.example")
GROUPS = [("servicedesk", "Service Desk"), ("netops", "Network Ops"), ("serverops", "Server Ops"), ("apps", "Applications"), ("dba", "Database Team")]
for g, n in GROUPS: ent(0, "group:" + g, HR, kind="group", name=n)
CIS = [("ci:dispatch-app", "Dispatch Planner", "Application", "Production", "mei"), ("ci:wms", "Warehouse Management System", "Application", "Production", "mei"),
 ("ci:payroll", "Payroll Portal", "Application", "Production", "mei"), ("ci:mail", "Mail Gateway", "Server", "Production", "tobias"),
 ("ci:file01", "File Server FS-01", "Server", "Production", "tobias"), ("ci:vpn", "VPN Concentrator", "Network", "Production", "lena"),
 ("ci:core-sw", "Core Switch HQ", "Network", "Production", "lena"), ("ci:wifi-wh", "Warehouse Wi-Fi", "Network", "Production", "lena"),
 ("ci:orders-db", "Orders Database", "Database", "Production", "rafael"), ("ci:crm", "Customer Care CRM", "Application", "Production", "mei"),
 ("ci:print", "Print Server", "Server", "Office", "tobias"), ("ci:fleet-gps", "Fleet Tracking Service", "Application", "Production", "mei"),
 ("ci:lt-0412", "Laptop LT-0412", "Laptop", "Office", "priya"), ("ci:lt-0533", "Laptop LT-0533", "Laptop", "Office", "priya"),
 ("ci:lt-0640", "Laptop LT-0640", "Laptop", "Office", "owen"), ("ci:stage-orders", "Orders Staging DB", "Database", "Staging", "rafael")]
for cid, n, cl, env, ow in CIS: ent(0, cid, CMDB, kind="ci", name=n, ci_class=cl, environment=env, owner="person:" + ow)
KB = [("kb:vpn-reset", "Resetting a VPN token", "Open the VPN portal, choose Reset token, and scan the new QR code. Tokens expire after 90 days."),
 ("kb:printer", "Printer shows offline", "Restart the print spooler on the Print Server, then re-add the queue from the self-service page."),
 ("kb:mfa", "Re-enrolling multi-factor sign-in", "Verify identity with the desk, then clear the enrolment so the user can register a new device."),
 ("kb:wifi-wh", "Warehouse scanners drop off Wi-Fi", "Check the controller channel plan; scanners prefer channel 36. Reboot the access point only after warning shift leads."),
 ("kb:mailbox", "Mailbox is full", "Archive items older than 12 months or request a quota increase through the catalog."),
 ("kb:laptop-slow", "Laptop is slow", "Check disk space, pending updates and startup items before a reimage."),
 ("kb:change-freeze", "Change freeze rule", "No change is implemented on a CI that has an open P1 incident. Wait for resolution or get an emergency exception."),
 ("kb:p1-process", "Running a P1 incident", "Open a bridge, assign a resolver, post an update every 30 minutes, record the root cause before resolving.")]
for k, t, b in KB: ent(0, k, "Knowledge team", kind="kb", title=t, body=b, name=t, category="Software")

nxt = {"inc": 1000, "req": 2000, "chg": 3000}
def pick(l): return R.choice(l)
callers = [p[0] for p in PEOPLE if p[2] == "Requester"]
agents = {"Service Desk": ["priya", "owen"], "Network Ops": ["lena"], "Server Ops": ["tobias"], "Applications": ["mei"], "Database Team": ["rafael"]}
GRP = {"Service Desk": "group:servicedesk", "Network Ops": "group:netops", "Server Ops": "group:serverops", "Applications": "group:apps", "Database Team": "group:dba"}

def incident(slot, desc, cat, ci, impact, urgency, stage, grp, caller=None, day_off=0, num=None, longd=None, notes=None, cause=None, hold=None, hid=None):
    n = num or (nxt["inc"] + 1); nxt["inc"] = max(nxt["inc"], n)
    eid = "inc:%d" % n
    d = SLOTS[slot][:10]; hh = R.randint(6, 11) if slot < 9 else 9
    ent(slot, eid, DESK, kind="incident", number="INC%07d" % n, short_description=desc, description=longd or desc + ". Reported via the service desk.",
        category=cat, impact=impact, urgency=urgency, caller="person:" + (caller or pick(callers)),
        opened_at="%sT%02d:%02d" % (d, hh, R.randint(0, 59)), status="New")
    if ci: edge(slot, "edge:%s-affects" % eid, eid, "affects", ci, DESK)
    path = ["New", "In progress", "On hold", "Resolved", "Closed"]
    s = slot
    order = {"New": 0, "In progress": 1, "On hold": 2, "Resolved": 3, "Closed": 4}[stage]
    if order >= 1 and s < 9:
        s += 1; a = pick(agents[grp])
        ent(s, eid, CON, status="In progress", assignee="person:" + a, group=GRP[grp])
    if stage == "On hold" and s < 9:
        s += 1; ent(s, eid, CON, status="On hold", hold_reason=hold or "Waiting for the user to confirm a time")
    if order >= 3 and s < 9:
        if s < 9 and stage in ("Resolved", "Closed"):
            s += 1
            kv = dict(status="Resolved", resolution_notes=notes or "Fixed and confirmed with the caller")
            if cause: kv["cause"] = cause
            ent(min(s, 9), eid, CON, **kv)
    if order >= 4 and s < 9:
        s += 1; ent(s, eid, CON, status="Closed")
    return eid

TEMPL = [("Cannot connect to VPN from home", "Network", "ci:vpn", "Low", "Medium"), ("Printer on floor 2 offline", "Hardware", "ci:print", "Low", "Low"),
 ("Dispatch Planner very slow", "Software", "ci:dispatch-app", "Medium", "High"), ("Locked out after password change", "Access", None, "Low", "Medium"),
 ("Mailbox full, cannot send", "Email", "ci:mail", "Low", "Medium"), ("Warehouse scanners losing Wi-Fi", "Network", "ci:wifi-wh", "Medium", "High"),
 ("Laptop will not boot", "Hardware", "ci:lt-0412", "Low", "High"), ("Orders database timeouts at night", "Database", "ci:orders-db", "High", "Medium"),
 ("CRM search returns no results", "Software", "ci:crm", "Medium", "Medium"), ("Shared drive missing a folder", "Software", "ci:file01", "Low", "Low"),
 ("Phishing email reported", "Security", "ci:mail", "Medium", "Medium"), ("Payroll portal rejects login", "Access", "ci:payroll", "Medium", "High"),
 ("Fleet map not updating", "Software", "ci:fleet-gps", "Medium", "Medium"), ("Slow laptop after update", "Hardware", "ci:lt-0533", "Low", "Low"),
 ("MFA prompt not arriving", "Access", None, "Low", "Medium"), ("WMS pick list will not print", "Software", "ci:wms", "Medium", "Medium")]

# handcrafted scenario tickets the tests lean on
incident(8, "Dispatch Planner is down for all depots", "Software", "ci:dispatch-app", "High", "High", "New", "Applications", caller="dev", num=1001,
         longd="No dispatcher can plan routes since 08:10. Trucks are waiting.")
incident(3, "Core switch HQ flapping on port 24", "Network", "ci:core-sw", "Medium", "High", "In progress", "Network Ops", caller="alma", num=1002)
incident(3, "Orders database replication lag", "Database", "ci:orders-db", "High", "High", "In progress", "Database Team", caller="finn", num=1003)
incident(6, "Cannot print shipping labels", "Hardware", "ci:print", "Low", "Medium", "In progress", "Service Desk", caller="bruno", num=1004)
incident(4, "VPN token expired", "Access", "ci:vpn", "Low", "Low", "On hold", "Service Desk", caller="chloe", num=1005, hold="Waiting for the user to come to the desk")
incident(2, "Mail gateway rejecting external mail", "Email", "ci:mail", "High", "High", "Closed", "Server Ops", caller="gita", num=1006,
         notes="Replaced expired TLS certificate", cause="Certificate expired")
incident(5, "Laptop LT-0640 battery swelling", "Hardware", "ci:lt-0640", "Low", "High", "Resolved", "Service Desk", caller="hugo", num=1007, notes="Battery replaced")
for i in range(28):
    t = pick(TEMPL); slot = R.choice([1, 2, 2, 3, 3, 4, 4, 5, 6, 6, 7, 8])
    stage = R.choice(["New", "In progress", "In progress", "On hold", "Resolved", "Closed", "Closed"])
    if slot >= 8 and stage in ("Closed", "Resolved"): stage = "In progress"
    grp = {"Network": "Network Ops", "Database": "Database Team", "Software": "Applications", "Email": "Server Ops"}.get(t[1], "Service Desk")
    incident(slot, t[0], t[1], t[2], t[3], t[4], stage, grp, cause="Investigated, see notes" if t[3] != "Low" and stage in ("Resolved", "Closed") else None)

# requests
ITEMS = [("New laptop", 1450), ("Monitor 27 inch", 280), ("Software licence: diagram tool", 120), ("Shared mailbox", 0), ("Phone handset", 340),
         ("Workstation dock", 190), ("Server VM (4 vCPU)", 2600), ("Standing desk controller", 95)]
def request(slot, item, cost, stage, caller, num=None, approver=None):
    n = num or (nxt["req"] + 1); nxt["req"] = max(nxt["req"], n); eid = "req:%d" % n
    d = SLOTS[slot][:10]
    ent(slot, eid, DESK, kind="request", number="REQ%07d" % n, short_description="Request: " + item, item=item, cost=str(cost),
        caller="person:" + caller, opened_at="%sT09:%02d" % (d, R.randint(0, 59)), status="New")
    s = slot
    if stage != "New" and s < 9:
        s += 1; kv = dict(status="In progress", assignee="person:" + pick(["priya", "owen"]), group="group:servicedesk")
        if approver: kv["approver"] = "person:" + approver
        ent(s, eid, CON, **kv)
    if stage in ("Fulfilled", "Closed") and s < 9:
        s += 1; ent(s, eid, CON, status="Fulfilled", resolution_notes="Delivered and handed over")
    if stage == "Closed" and s < 9:
        s += 1; ent(s, eid, CON, status="Closed")
request(8, "Server VM (4 vCPU)", 2600, "New", "gita", num=2001)
request(7, "New laptop", 1450, "In progress", "elif", num=2002)
request(3, "Phone handset", 340, "Closed", "dev", num=2003)
for i in range(9):
    it = pick(ITEMS); request(R.choice([2, 3, 4, 5, 6, 7]), it[0], it[1], pick(["New", "In progress", "Fulfilled", "Closed"]), pick(callers), approver="henrik" if it[1] > 2000 else None)

# changes
def change(slot, desc, ci, ctype, risk, stage, by, num, backout="Roll back to the previous version", window=None, approver=None):
    eid = "chg:%d" % num; d = SLOTS[slot][:10]
    ent(slot, eid, CON, kind="change", number="CHG%07d" % num, short_description=desc, change_type=ctype, risk=risk, requested_by="person:" + by,
        status="Draft", backout_plan=backout, opened_at=d + "T10:00")
    edge(slot, "edge:%s-affects" % eid, eid, "affects", ci, CON)
    order = ["Draft", "Submitted", "Approved", "Scheduled", "Implementing", "Completed"].index(stage)
    s = slot
    for st in range(1, order + 1):
        if s >= 9: break
        s += 1
        name = ["Draft", "Submitted", "Approved", "Scheduled", "Implementing", "Completed"][st]
        kv = {"status": name}
        if name == "Approved": kv["approver"] = "person:" + (approver or "grace")
        if name == "Scheduled": kv["window_start"] = window or "2026-12-06T22:00"
        if name == "Completed": kv["resolution_notes"] = "Implemented without issue"
        ent(s, eid, CON, **kv)
change(2, "Upgrade VPN concentrator firmware", "ci:vpn", "Normal", "Medium", "Completed", "lena", 3001, window="2026-12-01T22:00")
change(3, "Add replica node to Orders DB", "ci:orders-db", "Normal", "High", "Scheduled", "rafael", 3002, window="2026-12-05T22:00")
change(5, "Replace core switch line card", "ci:core-sw", "Normal", "High", "Submitted", "lena", 3003)
change(7, "Patch mail gateway", "ci:mail", "Standard", "Low", "Draft", "tobias", 3004, backout="")
change(4, "Roll out dispatch app v4.2", "ci:dispatch-app", "Normal", "Medium", "Approved", "mei", 3005)
change(6, "Move file server to new storage", "ci:file01", "Normal", "Medium", "Submitted", "tobias", 3006)
change(8, "Re-IP warehouse access points", "ci:wifi-wh", "Normal", "Low", "Draft", "lena", 3007)

# comments
cid = [0]
def comment(slot, ticket, author, body):
    cid[0] += 1; ent(slot, "comment:%d" % cid[0], CON, kind="comment", ticket=ticket, author="person:" + author, body=body)
comment(8, "inc:1001", "priya", "Bridge opened with Applications. Depots 1 to 4 confirmed affected.")
comment(3, "inc:1002", "lena", "Port 24 renegotiating at 100 Mbps; cable swap scheduled.")
comment(3, "inc:1003", "rafael", "Lag is 40 seconds on the replica. Investigating the long-running batch.")
comment(2, "inc:1006", "tobias", "New certificate installed, mail flowing again.")

# PLANTED bad changes: each must be held by the gate, in the final batch so the rest of the data is unaffected
S = 9
ent(S, "inc:1004", CON, status="Resolved")                                    # resolve without notes
ent(S, "inc:1005", CON, status="Closed")                                      # no rule: On hold -> Closed
ent(S, "inc:1003", CON, status="Resolved", resolution_notes="Lag cleared")    # P1 without cause
ent(S, "inc:1002", CON, impact="Critical")                                    # code outside the domain
ent(S, "inc:9001", DESK, kind="incident", number="INC0009001", short_description="Born already resolved", impact="Low", urgency="Low",
    caller="person:alma", opened_at="2026-12-04T10:00", status="Resolved", resolution_notes="n/a")   # cannot start Resolved
ent(S, "chg:3003", CON, status="Approved", approver="person:lena")            # self-approval (requester lena)
ent(S, "chg:3006", CON, status="Approved", approver="person:henrik")          # fine for Medium (should pass)
ent(S, "chg:3004", CON, status="Submitted")                                   # no backout plan
ent(S, "chg:3005", CON, status="Scheduled")                                   # approved -> scheduled needs window
ent(S, "req:2001", CON, status="In progress", assignee="person:priya")        # over approval limit, no approver
rows.sort(key=lambda r: (r[1], r[0]))
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "rows.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"]); w.writerows(rows)
print(len(rows), "rows")
