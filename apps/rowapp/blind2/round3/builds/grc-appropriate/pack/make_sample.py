"""Sample data only (not app code): an invented GRC programme for an invented insurer, Northwind Larch Mutual.
Every person and company is made up. Plants bad changes (PLANTED) that the gate must hold."""
import csv
import os

rows = []
SLOTS = ["2026-11-02T09:00", "2026-11-09T09:00", "2026-11-16T09:00", "2026-11-23T09:00", "2026-11-30T09:00",
         "2026-12-01T10:00", "2026-12-02T10:00", "2026-12-03T10:00", "2026-12-04T08:00"]


def add(slot, ent, attr, value, source, origin="observed"):
    rows.append(["s%02d" % slot, SLOTS[slot], ent, attr, value, source, origin, ""])


def ent(slot, eid, source, **kv):
    for a, v in kv.items():
        add(slot, eid, a, v, source)


def edge(slot, frm, kind, to, source):
    eid = "edge:%s:%s:%s" % (frm, kind, to)
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(slot, eid, a, v, source)


def walk(eid, path, source, start=1):
    """Advance status one step per slot (the transition rules allow only one step at a time)."""
    for i, s in enumerate(path):
        add(start + i, eid, "status", s, source)


PEOPLE = [("odile", "Odile Marchetti", "Chief risk officer"), ("hollis", "Hollis Brandvold", "Internal auditor"),
          ("wren", "Wren Takahashi", "Internal auditor"), ("femi", "Femi Adeyemi-Clarke", "Compliance officer"),
          ("jonas", "Jonas Whitcombe", "Risk owner"), ("deepak", "Deepak Ravel", "Risk owner"),
          ("marisol", "Marisol Ferreira", "Control owner"), ("lena", "Lena Okonkwo", "Control owner")]
for pid, n, r in PEOPLE:
    ent(0, "person:" + pid, "HR directory", kind="person", name=n, role=r, email=pid + "@northwindlarch.example")
UNITS = [("it", "Information Technology"), ("claims", "Claims"), ("fin", "Finance"), ("uw", "Underwriting"),
         ("hr", "People & HR")]
for uid, n in UNITS:
    ent(0, "unit:" + uid, "org chart", kind="unit", name=n)

# risks: id, name, category, unit, owner, L, I, rL, rI, treatment, path after Identified
RISKS = [
    ("R-001", "Ransomware encrypts policy administration system", "Cyber", "it", "jonas", 4, 5, 2, 4, "Mitigate", ["Assessed", "Treated"]),
    ("R-002", "Privileged access not revoked for leavers", "Cyber", "it", "jonas", 3, 4, 2, 3, "Mitigate", ["Assessed", "Treated"]),
    ("R-003", "Claims paid to fraudulent bank accounts", "Financial", "claims", "deepak", 3, 5, 2, 4, "Mitigate", ["Assessed", "Treated"]),
    ("R-004", "Customer data retained beyond GDPR limits", "Compliance", "claims", "deepak", 3, 4, 3, 4, "Mitigate", ["Assessed"]),
    ("R-005", "Reserving model error misstates liabilities", "Financial", "fin", "marisol", 2, 5, 2, 3, "Mitigate", ["Assessed", "Treated"]),
    ("R-006", "Cloud hosting provider outage over 24 hours", "Third party", "it", "jonas", 3, 4, 3, 4, "Transfer", ["Assessed", "Treated"]),
    ("R-007", "Underwriting outside delegated authority", "Operational", "uw", "deepak", 3, 3, 2, 2, "Mitigate", ["Assessed", "Treated"]),
    ("R-008", "Key-person dependency in actuarial team", "Strategic", "fin", "marisol", 3, 3, 3, 2, "Accept", ["Assessed"]),
    ("R-009", "Phishing compromise of staff mailboxes", "Cyber", "it", "jonas", 4, 3, 3, 3, "Mitigate", ["Assessed", "Treated"]),
    ("R-010", "Late regulatory solvency reporting", "Compliance", "fin", "marisol", 2, 4, 1, 4, "Mitigate", ["Assessed", "Treated"]),
    ("R-011", "Payroll changes made without approval", "Financial", "hr", "lena", 2, 3, 1, 3, "Mitigate", ["Assessed", "Treated"]),
    ("R-012", "Broker portal vulnerable to injection attacks", "Cyber", "it", "jonas", 3, 4, "", "", "", []),
    ("R-013", "Inadequate business continuity testing", "Operational", "it", "lena", 3, 3, "", "", "", []),
    ("R-014", "Vendor due diligence skipped for new suppliers", "Third party", "fin", "deepak", 3, 3, 2, 3, "Accept", ["Assessed", "Accepted"]),
]
for rid, n, cat, u, o, l, i, rl, ri, tr, path in RISKS:
    e = "risk:" + rid
    kv = dict(kind="risk", ref=rid, name=n, category=cat, unit="unit:" + u, owner="person:" + o, status="Identified",
              likelihood=str(l), impact=str(i))
    if rl != "":
        kv.update(res_likelihood=str(rl), res_impact=str(ri))
    if tr:
        kv["treatment"] = tr
    if tr == "Accept":
        kv["accepted_by"] = "person:odile"
    ent(0, e, "risk workshop Q4", **kv)
    walk(e, path, "risk workshop Q4")

# controls: id, name, type, automation, freq, owner, risks, path
CONTROLS = [
    ("C-101", "Daily immutable backups of policy admin system", "Corrective", "Automated", "Daily", "marisol", ["R-001", "R-006"]),
    ("C-102", "Endpoint detection and response on all laptops", "Detective", "Automated", "Continuous", "jonas", ["R-001", "R-009"]),
    ("C-103", "Quarterly privileged access recertification", "Detective", "Manual", "Quarterly", "lena", ["R-002"]),
    ("C-104", "Leaver access removed within 24 hours", "Preventive", "IT-dependent manual", "Daily", "lena", ["R-002"]),
    ("C-105", "Bank detail changes verified by call-back", "Preventive", "Manual", "Daily", "marisol", ["R-003"]),
    ("C-106", "Claims payment dual authorisation over 10k", "Preventive", "IT-dependent manual", "Daily", "marisol", ["R-003"]),
    ("C-107", "Automated data retention purge job", "Corrective", "Automated", "Monthly", "jonas", ["R-004"]),
    ("C-108", "Independent reserving model validation", "Detective", "Manual", "Annual", "deepak", ["R-005"]),
    ("C-109", "Cyber insurance policy with outage cover", "Corrective", "Manual", "Annual", "marisol", ["R-006"]),
    ("C-110", "Authority limits enforced in rating engine", "Preventive", "Automated", "Continuous", "lena", ["R-007"]),
    ("C-111", "Monthly phishing simulation and training", "Preventive", "Manual", "Monthly", "lena", ["R-009"]),
    ("C-112", "Regulatory reporting calendar with sign-off", "Preventive", "Manual", "Quarterly", "deepak", ["R-010"]),
    ("C-113", "Payroll change four-eyes review", "Preventive", "Manual", "Monthly", "marisol", ["R-011"]),
    ("C-114", "Multi-factor authentication for remote access", "Preventive", "Automated", "Continuous", "jonas", ["R-009", "R-002"]),
    ("C-115", "Web application firewall on broker portal", "Preventive", "Automated", "Continuous", "jonas", []),
]
for cid, n, t, a, f, o, rs in CONTROLS:
    e = "control:" + cid
    ent(0, e, "control library", kind="control", ref=cid, name=n, control_type=t, automation=a, frequency=f,
        owner="person:" + o, status="Draft")
    for r in rs:
        edge(0, e, "mitigates", "risk:" + r, "control library")
    if cid != "C-115":
        add(1, e, "status", "Active", "control library")   # all live except the new WAF control

# compliance requirements and their mapped controls
REQS = [
    ("ISO 27001", "A.5.15", "Access control policy and rules", ["C-103", "C-104"]),
    ("ISO 27001", "A.5.18", "Access rights provisioned and removed", ["C-104"]),
    ("ISO 27001", "A.8.7", "Protection against malware", ["C-102"]),
    ("ISO 27001", "A.8.13", "Information backup", ["C-101"]),
    ("ISO 27001", "A.6.3", "Information security awareness and training", ["C-111"]),
    ("SOC 2", "CC6.1", "Logical access security measures", ["C-114", "C-103"]),
    ("SOC 2", "CC6.2", "User registration and deregistration", ["C-104"]),
    ("SOC 2", "CC7.2", "Monitoring for anomalies", ["C-102"]),
    ("SOC 2", "A1.2", "Backup and recovery infrastructure", ["C-101"]),
    ("NIST CSF", "PR.AA-01", "Identities and credentials managed", ["C-114"]),
    ("NIST CSF", "RC.RP-01", "Recovery plan executed", []),
    ("GDPR", "Art. 5(1)(e)", "Storage limitation", ["C-107"]),
    ("GDPR", "Art. 32", "Security of processing", ["C-114", "C-102"]),
    ("Solvency II", "Art. 44", "Risk management system", ["C-108"]),
    ("Solvency II", "Art. 35", "Supervisory reporting", ["C-112"]),
    ("Solvency II", "Art. 41", "Governance and four-eyes principle", ["C-106", "C-113"]),
]
for fw, ref, n, cs in REQS:
    e = "requirement:%s:%s" % (fw.replace(" ", ""), ref.replace(" ", ""))
    ent(0, e, "regulatory library", kind="requirement", framework=fw, ref=ref, name=n, status="Active")
    for c in cs:
        edge(0, "control:" + c, "satisfies", e, "regulatory library")

# tests: id, control, tester, reviewer, result, sample, exceptions, path
TESTS = [
    ("T-201", "C-101", "hollis", "wren", "Pass", 25, 0, ["In progress", "Completed", "Reviewed"]),
    ("T-202", "C-102", "wren", "hollis", "Pass", 40, 0, ["In progress", "Completed", "Reviewed"]),
    ("T-203", "C-103", "hollis", "wren", "Fail", 30, 3, ["In progress", "Completed", "Reviewed"]),
    ("T-204", "C-104", "wren", "hollis", "Pass", 25, 0, ["In progress", "Completed", "Reviewed"]),
    ("T-205", "C-105", "hollis", "wren", "Fail", 25, 2, ["In progress", "Completed", "Reviewed"]),
    ("T-206", "C-106", "wren", "hollis", "Pass", 25, 0, ["In progress", "Completed", "Reviewed"]),
    ("T-207", "C-107", "hollis", "wren", "Pass", 12, 0, ["In progress", "Completed", "Reviewed"]),
    ("T-208", "C-110", "wren", "hollis", "Pass", 60, 0, ["In progress", "Completed", "Reviewed"]),
    ("T-209", "C-112", "hollis", "wren", "Pass", 4, 0, ["In progress", "Completed", "Reviewed"]),
    ("T-210", "C-113", "wren", "hollis", "Pass", 12, 0, ["In progress", "Completed", "Reviewed"]),
    ("T-211", "C-114", "hollis", "wren", "Pass", 40, 0, ["In progress", "Completed", "Reviewed"]),
    ("T-212", "C-111", "wren", "", "", "", "", ["In progress"]),
    ("T-213", "C-108", "hollis", "", "", "", "", []),
    ("T-214", "C-109", "", "", "", "", "", []),
]
for tid, c, te, rv, res, ss, ex, path in TESTS:
    e = "test:" + tid
    kv = dict(kind="test", ref=tid, name="Q4 operating effectiveness test of " + c, status="Planned",
              planned_for="2026-11-1%d" % (int(tid[-1]) % 9 + 0))
    if te:
        kv["tester"] = "person:" + te
    if rv:
        kv["reviewer"] = "person:" + rv
    if res:
        kv.update(result=res, sample_size=str(ss), exceptions_found=str(ex), evidence="WP-%s sample sheet.xlsx" % tid)
    ent(0, e, "audit plan 2026", **kv)
    edge(0, e, "tests", "control:" + c, "audit plan 2026")
    walk(e, path, "audit plan 2026")

# issues: id, name, control, severity, owner, opened, due, plan, evidence, validator, path
ISSUES = [
    ("I-301", "Three privileged accounts missed in Q3 recertification", "C-103", "High", "lena", "2026-11-17", "2026-12-15",
     "Add service accounts to the recertification scope and re-run", "", "", ["Remediation"]),
    ("I-302", "Bank detail call-backs not logged for two claims", "C-105", "Critical", "marisol", "2026-11-17", "2026-11-30",
     "Make the call-back field mandatory in the claims system", "", "", ["Remediation"]),
    ("I-303", "Backup restore test evidence incomplete", "C-101", "Medium", "marisol", "2026-10-12", "2026-11-14",
     "Store restore test screenshots in the evidence vault", "Restore test RT-0926.pdf", "hollis",
     ["Remediation", "Validation", "Closed"]),
    ("I-304", "Retention purge job skipped archived mailboxes", "C-107", "Medium", "jonas", "2026-11-03", "2026-12-20",
     "Extend purge job to the archive tier", "", "", ["Remediation"]),
    ("I-305", "Payroll change log lacks reviewer timestamp", "C-113", "Low", "marisol", "2026-11-05", "2026-11-28",
     "Add reviewer timestamp column to the change log", "Change log v3.xlsx", "", ["Remediation", "Validation"]),
    ("I-306", "Phishing training completion below 90 percent", "C-111", "Medium", "lena", "2026-11-20", "", "", "", "", []),
]
for iid, n, c, sev, o, op, due, plan, evid, val, path in ISSUES:
    e = "issue:" + iid
    kv = dict(kind="issue", ref=iid, name=n, severity=sev, owner="person:" + o, opened=op, status="Open")
    for a, v in (("due", due), ("plan", plan), ("evidence", evid), ("validator", "person:" + val if val else "")):
        if v:
            kv[a] = v
    ent(0, e, "audit findings log", **kv)
    edge(0, e, "affects", "control:" + c, "audit findings log")
    walk(e, path, "audit findings log", start=2)

POLICIES = [
    ("P-01", "Information Security Policy", "femi", "odile", "4.2", "2027-06-30", ["In review", "Approved"]),
    ("P-02", "Access Control Standard", "femi", "odile", "3.0", "2026-12-20", ["In review", "Approved"]),
    ("P-03", "Data Retention and Disposal Policy", "femi", "odile", "2.1", "2027-03-31", ["In review", "Approved"]),
    ("P-04", "Third-Party Risk Management Policy", "deepak", "femi", "1.4", "2027-09-30", ["In review", "Approved"]),
    ("P-05", "Business Continuity Policy", "lena", "", "0.9", "", ["In review"]),
    ("P-06", "Acceptable Use Policy", "femi", "", "5.0", "", []),
]
for pid, n, au, ap, ver, rb, path in POLICIES:
    e = "policy:" + pid
    kv = dict(kind="policy", ref=pid, name=n, author="person:" + au, owner="person:" + au, version=ver, status="Draft",
              description="%s for Northwind Larch Mutual staff, contractors and systems." % n)
    if ap:
        kv["approver"] = "person:" + ap
    if rb:
        kv["review_by"] = rb
    ent(0, e, "policy library", **kv)
    walk(e, path, "policy library")

EXC = [
    ("E-401", "Legacy claims server cannot run endpoint agent", "P-01", "jonas", "femi", "2027-03-31", ["Approved"]),
    ("E-402", "Shared admin account for mainframe batch jobs", "P-02", "lena", "femi", "2027-01-31", ["Approved"]),
    ("E-403", "Keep litigation-hold claim files past retention", "P-03", "deepak", "", "2027-05-31", []),
]
for xid, n, p, o, ap, exp, path in EXC:
    e = "exception:" + xid
    kv = dict(kind="exception", ref=xid, name=n, owner="person:" + o, expires=exp, status="Requested",
              justification=n + "; compensating controls documented.")
    if ap:
        kv["approver"] = "person:" + ap
    ent(5, e, "exception register", **kv)
    edge(5, e, "against", "policy:" + p, "exception register")
    walk(e, path, "exception register", start=6)

ent(4, "comment:k1", "audit findings log", kind="comment", body="Vendor confirmed the mandatory field ships in release 26.12.")
edge(4, "comment:k1", "on", "issue:I-302", "audit findings log")

# ---- PLANTED: changes the gate must hold
ent(6, "risk:R-015", "vendor risk feed", kind="risk", ref="R-015", name="Sanctions exposure in reinsurance panel",
    category="Geopolitical", unit="unit:uw", owner="person:deepak", status="Identified",
    likelihood="2", impact="4")                                                         # HOLD-UNKNOWN-CODE category
ent(6, "issue:I-307", "spreadsheet upload", kind="issue", ref="I-307", name="Underwriting referrals not evidenced",
    severity="", owner="person:deepak", opened="2026-12-01", status="Open")            # HOLD-BLANK severity
add(7, "risk:R-013", "likelihood", "4", "BCP self-assessment")                         # HOLD-CONFLICT
add(7, "risk:R-013", "likelihood", "2", "IT risk workshop")
add(7, "issue:I-306", "status", "Closed", "spreadsheet upload")                        # HOLD-TRANSITION: Open -> Closed
add(7, "risk:R-008", "status", "Accepted", "risk workshop Q4")                         # admitted: CRO accepted, within appetite
ent(7, "risk:R-004", "risk workshop Q4", treatment="Accept", accepted_by="person:deepak",
    status="Accepted")                                                                  # held: owner accepts own risk
add(8, "test:T-212", "result", "Pass", "audit plan 2026")                              # held: Pass with exceptions
add(8, "test:T-212", "sample_size", "25", "audit plan 2026")
add(8, "test:T-212", "exceptions_found", "2", "audit plan 2026")
add(8, "test:T-212", "evidence", "WP-T-212 training roster.xlsx", "audit plan 2026")
add(8, "test:T-212", "status", "Completed", "audit plan 2026")
# an assistant bot suggests root causes: inferred, so they stay proposed until a person accepts them
add(7, "issue:I-301", "root_cause", "Service accounts were excluded from the recertification extract (bot, 0.78)",
    "risk-assist bot", "inferred")
add(7, "issue:I-302", "root_cause", "Call-back field optional in claims system v26.10 (bot, 0.71)", "risk-assist bot", "inferred")

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rows.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(sorted(rows, key=lambda r: r[0]))
print(len(rows), "rows")
