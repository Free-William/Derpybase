"""Sample data only (not app code): an invented service desk for an invented company, Quillfeather Logistics.
Every person, host and company is made up. It plants bad changes (PLANTED) that the gate must hold: codes outside
a declared list, blanks without a meaning, sources that disagree, and workflow steps that break a rule."""
import csv
import os

SLOTS = ["2026-11-24T09:00", "2026-11-27T09:30", "2026-11-28T14:00", "2026-11-30T08:30", "2026-12-01T08:00",
         "2026-12-01T11:00", "2026-12-01T15:30", "2026-12-02T09:00", "2026-12-02T13:00", "2026-12-02T17:00",
         "2026-12-03T08:30", "2026-12-03T11:00", "2026-12-03T14:30", "2026-12-03T16:30",
         "2026-12-03T16:45"]   # 14: configuration added by maintenance tickets (T3 onwards)
rows = []
PEOPLE = {
    "priya": ("Priya Raman", "Employee", "Finance"), "tobias": ("Tobias Lindqvist", "Employee", "Sales"),
    "hana": ("Hana Okoye", "Employee", "People"), "marco": ("Marco Delgado", "Employee", "Warehouse"),
    "elsa": ("Elsa Brandt", "Employee", "Legal"), "jun": ("Jun Park", "Employee", "Operations"),
    "omar": ("Omar Haddad", "Employee", "Transport"), "nia": ("Nia Castellan", "Service agent", "IT"),
    "felix": ("Felix Ward", "Service agent", "IT"), "ravi": ("Ravi Sethi", "Engineer", "IT Network"),
    "lena": ("Lena Fischer", "Engineer", "IT Infrastructure"), "dmitri": ("Dmitri Volkov", "Engineer", "IT Applications"),
    "camille": ("Camille Durand", "Service desk lead", "IT"), "ingrid": ("Ingrid Solheim", "Change manager", "IT"),
    "bashir": ("Bashir Tan", "Change manager", "IT"), "gloria": ("Gloria Mensah", "Manager", "Finance"),
    "wei": ("Wei Lang", "Manager", "IT")}


def page(p):
    return "Beacon page (%s)" % PEOPLE[p][0]


def add(slot, ent, attr, value, source, origin):
    rows.append((slot, ["b%02d" % slot, SLOTS[slot], ent, attr, value, source, origin, ""]))


def ent(slot, eid, source, origin="observed", **kv):
    for a, v in kv.items():
        add(slot, eid, a, v, source, origin)


def edge(slot, eid, kind, to, source, origin="observed"):
    ent(slot, "edge:%s-%s" % (eid.split(":")[1], kind), source, origin, **{"from": eid, "kind": kind, "to": to, "rule": "set by " + source})


def upd(slot, eid, who, **kv):
    ent(slot, eid, page(who), "supplied", **kv)


def pid(p):
    return "person:" + p


for p, (n, role, dept) in PEOPLE.items():
    ent(0, pid(p), "HR roster", kind="person", name=n, role=role, department=dept, email=p + "@quillfeather.example")

# ---------------------------------------------------------------- configuration items
CIS = [
    ("srv-erp-01", "Server", "Operational", "Production", "Ubuntu 22.04 LTS", "10.20.1.11", "Applications", "DC1 rack 4"),
    ("srv-db-02", "Server", "Operational", "Production", "Ubuntu 22.04 LTS", "10.20.1.12", "Infrastructure", "DC1 rack 4"),
    ("srv-file-03", "Server", "Operational", "Production", "Windows Server 2022", "10.20.1.13", "Infrastructure", "DC1 rack 5"),
    ("srv-web-04", "Server", "Operational", "Production", "Ubuntu 22.04 LTS", "10.20.1.14", "Applications", "DC2 rack 1"),
    ("db-orders", "Database", "Degraded", "Production", "PostgreSQL 15", "10.20.1.12", "Applications", "DC1 rack 4"),
    ("sw-core-01", "Network device", "Operational", "Production", "SwitchOS 9.3", "10.20.0.2", "Network", "DC1 rack 1"),
    ("fw-edge-01", "Network device", "Degraded", "Production", "EdgeGuard 7.1", "10.20.0.1", "Network", "DC1 rack 1"),
    ("ap-hq-12", "Network device", "Operational", "Production", "AirOS 4.2", "10.20.8.12", "Network", "HQ floor 2"),
    ("app-ledgerbook", "Application", "Operational", "Production", "Ledgerbook ERP 8.4", "", "Applications", "srv-erp-01"),
    ("app-hris", "Application", "Operational", "Production", "PeopleDesk 5.2", "", "Applications", "SaaS"),
    ("app-dispatch", "Application", "Operational", "Production", "Dispatch Portal 3.1", "", "Applications", "srv-web-04"),
    ("app-mail", "Application", "Operational", "Production", "Mailflow 2026.2", "", "Infrastructure", "SaaS"),
    ("lt-fin-0231", "Laptop", "Operational", "Production", "Windows 11 23H2", "", "Service Desk", "HQ finance"),
    ("lt-sal-0117", "Laptop", "Maintenance", "Production", "Windows 11 23H2", "", "Service Desk", "HQ sales"),
    ("pr-hq-2f", "Printer", "Operational", "Production", "", "10.20.8.40", "Service Desk", "HQ floor 2"),
]
for c, cls, st, env, os_, ip, grp, loc in CIS:
    ent(0, "ci:" + c, "Asset import 2026-11-24", kind="ci", name=c, ci_class=cls, ci_status=st, environment=env, os=os_,
        ip_address=ip, support_group=grp, location=loc)

KB = [("KB0001", "Reset your VPN profile", "Network", "Open the VPN client, choose Profiles, remove the old profile and sign in again.", "Published"),
      ("KB0002", "Outlook asks for a password repeatedly", "Email", "Clear stored credentials in Credential Manager and restart Outlook.", "Published"),
      ("KB0003", "Request access to a shared drive", "Access", "Raise a Shared drive access request; the drive owner approves.", "Published"),
      ("KB0004", "Printer jam clearing guide", "Hardware", "Open the rear door, remove the fuser cover and clear the paper path.", "Published"),
      ("KB0005", "Reporting a phishing email", "Security", "Use the Report button; do not forward the message.", "Published"),
      ("KB0006", "Laptop imaging checklist (draft)", "Hardware", "Draft: boot from the imaging stick, choose the Quillfeather profile.", "Draft")]
for kid, t, cat, body, st in KB:
    upd(1, "kb:" + kid, "camille", kind="kb", name=t, category=cat, body=body, kb_status=st)

# ---------------------------------------------------------------- incidents
SRC = {"Portal": "Self-service portal", "Email": "Email-to-ticket gateway", "Monitoring": "Monitoring (Pulse)"}
INC = [
    # n, slot, opened, description, category, impact, urgency, caller, channel, ci, steps
    (401, 1, "2026-11-27T09:10", "Cannot connect to VPN from home", "Network", "Medium", "Medium", "priya", "Phone", "fw-edge-01",
     [("assign", 2, "nia", "ravi", "Network"), ("resolve", 3, "ravi", "Fixed", "Reset VPN profile and re-issued the certificate", ""), ("close", 4, "priya")]),
    (402, 1, "2026-11-27T10:20", "Printer on 2nd floor jams on duplex", "Hardware", "Low", "Low", "jun", "Walk-up", "pr-hq-2f",
     [("assign", 2, "felix", "felix", "Service Desk"), ("resolve", 3, "felix", "Fixed", "Replaced the fuser roller", ""), ("close", 4, "jun")]),
    (403, 2, "2026-11-28T11:00", "Outlook keeps asking for a password", "Email", "Medium", "Medium", "hana", "Portal", "app-mail",
     [("assign", 3, "nia", "nia", "Service Desk"), ("resolve", 4, "nia", "Fixed", "Cleared stored credentials", ""), ("close", 5, "camille")]),
    (404, 2, "2026-11-28T13:40", "File server srv-file-03 out of disk space", "Hardware", "High", "High", None, "Monitoring", "srv-file-03",
     [("assign", 3, "camille", "lena", "Infrastructure"), ("resolve", 4, "lena", "Fixed", "Expanded the volume by 500 GB", "Backup snapshots filled the volume"), ("close", 7, "camille")]),
    (405, 3, "2026-11-30T08:05", "Laptop will not boot after update", "Hardware", "Medium", "Medium", "tobias", "Phone", "lt-sal-0117",
     [("assign", 4, "felix", "felix", "Service Desk"), ("resolve", 5, "felix", "Workaround", "Booted from recovery and rolled back the update", ""), ("close", 6, "tobias")]),
    (406, 3, "2026-11-30T08:50", "Account locked out", "Access", "Low", "High", "marco", "Phone", None,
     [("assign", 4, "nia", "nia", "Service Desk"), ("resolve", 5, "nia", "User error", "Caller typed the old password", ""), ("close", 7, "camille")]),
    (407, 5, "2026-12-01T11:15", "Dispatch Portal slow in the afternoon", "Software", "Medium", "Medium", "omar", "Portal", "app-dispatch",
     [("assign", 6, "camille", "dmitri", "Applications"), ("resolve", 9, "dmitri", "Fixed", "Increased the connection pool size", "")]),
    (408, 6, "2026-12-01T15:40", "No sound in Teams calls", "Software", "Low", "Medium", "elsa", "Chat", None,
     [("assign", 7, "felix", "felix", "Service Desk"), ("resolve", 9, "felix", "Workaround", "Reinstalled the audio driver", "")]),
    (409, 7, "2026-12-02T09:20", "Cannot print from the ERP", "Software", "Medium", "High", "priya", "Phone", "app-ledgerbook",
     [("assign", 8, "nia", "nia", "Service Desk"), ("resolve", 10, "nia", "Fixed", "Re-mapped the default printer in Ledgerbook", "")]),
    (410, 8, "2026-12-02T13:10", "Slow Wi-Fi in the warehouse annex", "Network", "Medium", "Low", "marco", "Email", "ap-hq-12",
     [("assign", 9, "camille", "ravi", "Network")]),
    (411, 8, "2026-12-02T13:45", "Orders database query timeouts", "Software", "Medium", "High", "dmitri", "Portal", "db-orders",
     [("assign", 9, "camille", "dmitri", "Applications")]),
    (412, 9, "2026-12-03T07:30", "ERP application unreachable", "Software", "High", "High", None, "Monitoring", "app-ledgerbook",
     [("assign", 10, "camille", "lena", "Infrastructure")]),
    (413, 10, "2026-12-03T08:10", "Packet loss on the edge firewall", "Network", "High", "Medium", None, "Monitoring", "fw-edge-01",
     [("assign", 11, "camille", "ravi", "Network")]),
    (414, 10, "2026-12-03T09:00", "Cannot open the People shared folder", "Access", "Low", "Medium", "hana", "Chat", None,
     [("assign", 11, "felix", "felix", "Service Desk")]),
    (415, 11, "2026-12-03T10:30", "New starter laptop imaging fails", "Hardware", "Medium", "Medium", "hana", "Walk-up", "lt-fin-0231",
     [("assign", 12, "camille", "nia", "Service Desk")]),
    (416, 11, "2026-12-03T10:55", "Phishing email reported", "Security", "Medium", "High", "priya", "Email", None,
     [("assign", 12, "camille", "dmitri", "Security")]),
    (417, 6, "2026-12-01T15:55", "Replacement monitor needed", "Hardware", "Low", "Low", "elsa", "Portal", None,
     [("assign", 7, "felix", "felix", "Service Desk"), ("hold", 8, "felix", "Waiting for monitor delivery")]),
    (418, 7, "2026-12-02T10:05", "Barcode scanner firmware update", "Hardware", "Low", "Low", "marco", "Phone", None,
     [("assign", 8, "nia", "nia", "Service Desk"), ("hold", 9, "nia", "Vendor patch due next week")]),
    (419, 10, "2026-12-03T08:40", "Outlook calendar not syncing on phone", "Email", "Low", "Low", "tobias", "Portal", "app-mail", []),
    (420, 11, "2026-12-03T10:15", "Guest Wi-Fi password expired", "Network", "Low", "Medium", "elsa", "Email", "ap-hq-12", []),
    (421, 12, "2026-12-03T11:40", "VPN drops every 20 minutes", "Network", "Medium", "High", "jun", "Portal", "fw-edge-01", []),
    (422, 12, "2026-12-03T12:20", "Mouse not working", "Hardware", "Low", "Low", "omar", "Walk-up", None, []),
    (423, 13, "2026-12-03T16:20", "Request admin rights on a test laptop", "Security", "Low", "Low", "marco", "Portal", None, []),
    (424, 12, "2026-12-03T13:00", "Printer cartridge empty", "Printer", "Low", "Low", "hana", "Email", "pr-hq-2f", []),      # PLANTED: category outside the list
    (425, 12, "2026-12-03T13:10", "", "Hardware", "Low", "Low", "jun", "Email", None, []),                                  # PLANTED: blank summary
    (426, 12, "2026-12-03T13:20", "Server room temperature alert", "Hardware", "Critical", "High", None, "Monitoring", "srv-db-02", []),  # PLANTED: impact outside the list
]
RES_AT = {}
for n, slot, opened, desc, cat, imp, urg, caller, chan, ci, steps in INC:
    eid = "incident:INC%07d" % (10000 + n)
    src = SRC.get(chan)
    if src:
        origin, w = "observed", lambda **kv: ent(slot, eid, src, "observed", **kv)
    else:
        a = "nia" if n % 2 else "felix"
        src, origin, w = page(a), "supplied", lambda **kv: ent(slot, eid, page("nia" if n % 2 else "felix"), "supplied", **kv)
    kv = dict(kind="incident", name="INC%07d" % (10000 + n), short_description=desc, category=cat, impact=imp, urgency=urg,
              channel=chan, opened_at=opened, status="New")
    if caller:
        kv["caller"] = pid(caller)
    w(**kv)
    if ci:
        edge(slot, eid, "affects", "ci:" + ci, src, origin)
    for st in steps:
        k, sl = st[0], st[1]
        sl_i = int(sl)
        if k == "assign":
            upd(sl_i, eid, st[2], assigned_to=pid(st[3]), assignment_group=st[4], status="In progress")
        elif k == "hold":
            upd(sl_i, eid, st[2], hold_reason=st[3], status="On hold")
        elif k == "resolve":
            at = SLOTS[sl_i][:16]
            kw = dict(resolution_code=st[3], resolution_notes=st[4], resolved_by=pid(st[2]), resolved_at=at, status="Resolved")
            if st[5]:
                kw["cause"] = st[5]
            upd(sl_i, eid, st[2], **kw)
        elif k == "close":
            upd(sl_i, eid, st[2], closed_by=pid(st[2]), status="Closed")

I = lambda n: "incident:INC%07d" % (10000 + n)
# PLANTED conflicts and bad steps on incidents
ent(11, I(410), page("nia"), "supplied", impact="High")                                    # gateway said Medium; an agent says High: held for a person
ent(10, I(411), "Monitoring (Pulse)", "observed", impact="High")                           # portal said Medium; monitoring says High: held
ent(11, I(411), "Monitoring (Pulse)", "observed", status="Escalated")                      # status outside the list
ent(12, I(414), "Monitoring (Pulse)", "observed", status="Resolved")                       # auto-resolve with no resolution code: held by the rules
ent(10, I(408), "Auto-resolve bot", "observed", resolution_code="Fixed itself")            # resolution code outside the list
upd(11, I(409), "nia", closed_by=pid("nia"), status="Closed")                              # agent closing for the caller: held by the rules
upd(11, I(404), "camille", resolution_notes="Expanded the volume by 500 GB and enabled snapshot pruning")   # changed after it was closed

# ---------------------------------------------------------------- requests
REQ = [
    (101, 2, "New laptop", "tobias", "1450.00", "2026-11-28T10:00"), (102, 3, "VPN access", "hana", "", "2026-11-30T09:30"),
    (103, 5, "Software install", "marco", "240.00", "2026-12-01T10:40"), (104, 4, "Shared drive access", "elsa", "", "2026-12-01T08:20"),
    (105, 3, "Headset", "jun", "85.00", "2026-11-30T14:00"), (106, 7, "Onboarding bundle", "omar", "2400.00", "2026-12-02T09:10"),
    (107, 6, "Mailbox access", "priya", "", "2026-12-01T16:00"), (108, 9, "New laptop", "gloria", "1600.00", "2026-12-02T17:10"),
    (109, 10, "Standing desk", "jun", "520.00", "2026-12-03T08:50"),                                  # PLANTED: item outside the catalog
]
R = lambda n: "request:REQ%07d" % (20000 + n)
for n, slot, item, who, cost, opened in REQ:
    eid = R(n)
    ent(slot, eid, "Self-service portal", "observed", kind="request", name="REQ%07d" % (20000 + n), short_description=item + " for " + PEOPLE[who][0],
        item=item, requested_for=pid(who), cost=cost, opened_at=opened, caller=pid(who), category="Access" if "access" in item.lower() else "Hardware" if item in ("New laptop", "Headset") else "Software", status="Requested")
upd(3, R(101), "nia", status="Pending approval"); upd(4, R(101), "gloria", approved_by=pid("gloria"), status="Fulfilling"); upd(6, R(101), "felix", fulfilled_by=pid("felix"), status="Fulfilled")
upd(4, R(102), "nia", status="Pending approval"); upd(5, R(102), "camille", approved_by=pid("camille"), status="Fulfilling")
upd(4, R(105), "felix", status="Pending approval"); upd(5, R(105), "camille", approved_by=pid("camille"), status="Fulfilling"); upd(6, R(105), "felix", fulfilled_by=pid("felix"), status="Fulfilled")
upd(5, R(104), "nia", status="Pending approval")
upd(8, R(106), "nia", status="Pending approval"); upd(9, R(106), "camille", approved_by=pid("camille"), status="Fulfilling")   # PLANTED: over the limit for the lead
upd(10, R(106), "wei", approved_by=pid("wei"), status="Fulfilling")
upd(7, R(107), "nia", status="Pending approval"); upd(8, R(107), "camille", approved_by=pid("camille"), status="Declined")
upd(10, R(108), "nia", status="Pending approval"); upd(11, R(108), "gloria", approved_by=pid("gloria"), status="Fulfilling")      # PLANTED: approving her own request

# ---------------------------------------------------------------- changes
CH = [
    # n, slot, desc, type, risk, requested_by, ci, plan, backout, start, end
    (11, 2, "Patch Ledgerbook ERP to 8.4.2", "Normal", "Medium", "dmitri", "app-ledgerbook", "Stop services, apply patch bundle, run smoke tests", "Restore the pre-patch snapshot",
     "2026-12-02T20:00", "2026-12-02T23:00"),
    (12, 5, "Upgrade core switch firmware", "Normal", "High", "ravi", "sw-core-01", "Stage firmware, reload stack members one at a time", "Boot the previous image from flash",
     "2026-12-05T22:00", "2026-12-06T02:00"),
    (13, 8, "Tighten edge firewall rules after scan", "Emergency", "Medium", "lena", "fw-edge-01", "Push the reviewed rule set from the repo", "Revert to the last saved ruleset",
     "2026-12-03T09:00", "2026-12-03T12:00"),
    (14, 9, "Replace ten sales laptops", "Standard", "Low", "felix", "lt-sal-0117", "Swap and re-image devices", "Return the old devices to users", "2026-12-08T09:00", "2026-12-08T17:00"),
    (15, 11, "Rebuild orders database indexes", "Normal", "Low", "lena", "db-orders", "Run the index rebuild during the quiet window", "Drop and restore the old indexes",
     "2026-12-06T01:00", "2026-12-06T03:00"),
    (16, 9, "Move mail relay to the new subnet", "Normal", "Medium", "lena", "app-mail", "Change relay IP and update SPF", "", "2026-12-07T21:00", "2026-12-07T23:00"),   # PLANTED: no backout plan
    (17, 11, "Decommission the old file server", "Normal", "Medium", "bashir", "srv-file-03", "Archive shares, power off the host", "Power the host back on",
     "2026-12-09T20:00", "2026-12-09T22:00"),
    (18, 6, "Open guest Wi-Fi to partner subnet", "Normal", "High", "ravi", "ap-hq-12", "Add the partner VLAN to the guest SSID", "Remove the VLAN", "2026-12-04T20:00", "2026-12-04T22:00"),
]
C = lambda n: "change:CHG%07d" % (30000 + n)
for n, slot, desc, typ, risk, by, ci, plan, back, st, en in CH:
    upd(slot, C(n), by, kind="change", name="CHG%07d" % (30000 + n), short_description=desc, change_type=typ, risk=risk, requested_by=pid(by),
        implementation_plan=plan, backout_plan=back, window_start=st, window_end=en, status="Draft")
    edge(slot, C(n), "affects", "ci:" + ci, page(by), "supplied")
upd(3, C(11), "dmitri", status="Pending CAB"); upd(4, C(11), "ingrid", approved_by=pid("ingrid"), status="CAB approved")
upd(6, C(11), "lena", implementer=pid("lena"), status="Implementing"); upd(7, C(11), "lena", outcome="Successful", status="Completed")
upd(6, C(12), "ravi", status="Pending CAB")
upd(7, C(12), "bashir", approved_by=pid("bashir"), status="CAB approved")                                       # PLANTED: high risk with no second approval
upd(8, C(12), "bashir", approved_by=pid("bashir"), cab_secondary=pid("wei"), status="CAB approved")
upd(11, C(12), "ravi", risk="Medium", window_start="2026-12-06T22:00", window_end="2026-12-07T02:00")          # changed after it was approved
upd(12, C(12), "lena", backout_plan="Boot the previous image from flash; if the stack will not form, power-cycle member 2 first")
upd(13, C(12), "ravi", implementer=pid("ravi"), status="Implementing")                                         # PLANTED: window not open yet
upd(9, C(13), "lena", status="Pending CAB"); upd(9, C(13), "ingrid", approved_by=pid("ingrid")); upd(10, C(13), "ingrid", status="CAB approved")
upd(11, C(13), "ravi", implementer=pid("ravi"), status="Implementing"); upd(12, C(13), "ravi", outcome="Successful with issues", status="Completed")
upd(12, C(15), "lena", status="Pending CAB")
upd(12, C(17), "bashir", status="Pending CAB"); upd(13, C(17), "bashir", approved_by=pid("bashir"), status="CAB approved")   # PLANTED: approving his own change
upd(7, C(18), "ravi", status="Pending CAB"); upd(8, C(18), "ingrid", status="Rejected")
upd(10, C(16), "lena", status="Pending CAB")                                                                       # held: no backout plan

# ---------------------------------------------------------------- comments
CM = [("incident", 412, 10, "camille", "Bridge call open. Lena is checking the application pool and the database link."),
      ("incident", 413, 11, "ravi", "Seeing CRC errors on port 3. Swapping the optic after the call."),
      ("incident", 407, 9, "dmitri", "Pool raised from 40 to 80. Watching the afternoon load."),
      ("incident", 417, 8, "felix", "Supplier confirms delivery on the 7th."),
      ("change", 12, 9, "ingrid", "Approved with a second approval from Wei. Window is Saturday night."),
      ("change", 11, 5, "dmitri", "Smoke tests scripted and attached to the plan."),
      ("request", 106, 10, "wei", "Approved: onboarding for the two new drivers."),
      ("incident", 404, 7, "lena", "Pruning job added to the nightly schedule.")]
for i, (k, n, slot, who, body) in enumerate(CM):
    eid = "comment:c%02d" % (i + 1)
    base = {"incident": I(n), "change": C(n), "request": R(n)}[k]
    upd(slot, eid, who, kind="comment", body=body, created_by=pid(who))
    edge(slot, eid, "on", base, page(who), "supplied")

# ---------------------------------------------------------------- CMDB feeds that disagree or are malformed
ent(8, "ci:srv-db-02", "Discovery scan 2026-12-02", "observed", os="Ubuntu 20.04 LTS")                              # disagrees with the asset import: held
upd(9, "ci:fw-edge-01", "lena", support_group="Infrastructure")                                                     # disagrees with the import (Network): held
ent(8, "ci:sw-core-01", "Asset import 2026-12-02", "observed", ip_address="10.20.0.2")
ent(8, "ci:sw-core-01", "Asset import 2026-12-02", "observed", ip_address="10.20.0.20")                             # same file, two values: held
ent(8, "ci:mf-legacy-01", "Asset import 2026-12-02", "observed", kind="ci", name="mf-legacy-01", ci_class="Mainframe", ci_status="Operational",
    environment="Production", support_group="Infrastructure", location="DC1 rack 9")                                 # class outside the list
ent(8, "ci:lt-sal-0117", "Asset import 2026-12-02", "observed", ci_status="Decommissioned")                         # status outside the list
ent(10, "person:hana", "Directory sync", "observed", email="hana.okoye@quillfeather.example")                        # disagrees with the roster: held
ent(10, "person:marco", "Directory sync", "observed", role="Contractor")                                            # role outside the list

# ---------------------------------------------------------------- maintenance: configuration rows added by change tickets
for p_ in ("ingrid", "bashir", "wei"):                                                                              # T3: CAB members
    ent(14, pid(p_), "Change management (CAB membership)", "supplied", cab_member="Yes")

ent(14, pid("pat"), "HR roster", kind="person", name="Pat Byrne", role="Partner agent", department="Partner: desktop support",  # T4
    email="pat.byrne@partner.example")

MANAGERS = {"priya": "gloria", "tobias": "gloria", "elsa": "gloria", "hana": "wei", "marco": "wei", "jun": "wei", "omar": "wei",   # T7
            "nia": "camille", "felix": "camille", "camille": "wei", "ravi": "wei", "lena": "wei", "dmitri": "wei", "ingrid": "wei",
            "bashir": "wei"}
for p_, m_ in MANAGERS.items():
    ent(14, pid(p_), "HR roster", manager=pid(m_))

for p_, (n_, r_, d_) in {"dana": ("Dana Whitfield", "Manager", "Finance (Interim CFO)"), "marcus": ("Marcus Hale", "Manager", "Executive (CEO)"),   # T9
                         "rosa": ("Rosa Lindgren", "Manager", "IT (CIO)")}.items():
    ent(14, pid(p_), "HR roster", kind="person", name=n_, role=r_, department=d_, email=p_ + "@quillfeather.example")
ent(14, pid("dana"), "HR roster", designated_approver=pid("marcus"))
ent(14, "exception:EXC0001", "Approval exception register (CIO written approval)", "supplied", kind="exception", name="EXC0001", exc_person=pid("dana"),
    exc_scope="Application Access", granted_by=pid("rosa"), starts="2026-12-07", ends="2027-01-05",
    exc_reason="Interim CFO reports to the board and has no line manager; CIO approved in writing that her Application Access requests skip manager approval for 30 days from her start date. Afterwards the CEO approves.")

for p_, (n_, d_, c_) in {"katrin": ("Katrin Vogel", "Warehouse (Hamburg)", "Germany"), "arjun": ("Arjun Nair", "Operations (Singapore)", "Singapore")}.items():   # T10
    ent(14, pid(p_), "HR roster", kind="person", name=n_, role="Employee", department=d_, email=p_ + "@quillfeather.example", country=c_, manager=pid("wei"))

for p_ in ("bashir", "wei"):                                                                                         # T12: on-call emergency approvers
    ent(14, pid(p_), "Change management (on-call rota)", "supplied", emergency_approver_rota="Yes")

rows.sort(key=lambda r: r[0])
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "rows.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow("batch,learned_at,entity,attr,value,source,origin,valid_from".split(","))
    w.writerows(r for _, r in rows)
print(len(rows), "rows")
