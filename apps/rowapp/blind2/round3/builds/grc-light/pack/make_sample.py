"""Sample data only (not app code): an invented GRC programme at an invented freight forwarder, Calder & Wren
Freight. Every person and company is made up. Lines marked PLANTED are bad changes the gate must hold."""
import csv
import os

rows = []
SLOTS = ["2026-09-01T09:00", "2026-09-15T10:00", "2026-10-01T09:00", "2026-10-15T14:00", "2026-11-02T09:00",
         "2026-11-16T11:00", "2026-11-25T15:00", "2026-12-01T09:00", "2026-12-02T16:00", "2026-12-03T10:00",
         "2026-12-04T08:30"]


def add(slot, ent, attr, value, source, origin="supplied"):
    rows.append(["b%02d" % slot, SLOTS[slot], ent, attr, value, source, origin, ""])


def ent(slot, eid, source, origin="supplied", **kv):
    for a, v in kv.items():
        add(slot, eid, a, v, source, origin)


def edge(slot, frm, kind, to, source):
    eid = "edge:%s-%s-%s" % (frm.split(":")[1], kind, to.split(":")[1])
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "linked by " + source)):
        add(slot, eid, a, v, source)


PEOPLE = [("nadia", "Nadia Orlov", "Chief risk officer"), ("owen", "Owen Thackeray", "Chief compliance officer"),
          ("priya", "Priya Lindqvist", "Risk manager"), ("felix", "Felix Amadi", "Control owner"),
          ("grace", "Grace Holloway", "Control owner"), ("tariq", "Tariq Benson", "Control owner"),
          ("mira", "Mira Kowalczyk", "Internal auditor"), ("leon", "Leon Hartmann", "Internal auditor"),
          ("ruth", "Ruth Calloway", "Audit manager"), ("jun", "Jun Sato", "Compliance analyst")]
for pid, n, r in PEOPLE:
    ent(0, "person:" + pid, "HR roster", "observed", kind="person", name=n, role=r, email=pid + "@calderwren.example")
UNITS = [("ops", "Warehouse operations"), ("it", "IT and security"), ("fin", "Finance"), ("cust", "Customs brokerage")]
for uid, n in UNITS:
    ent(0, "unit:" + uid, "org chart", "observed", kind="unit", name=n)

REQS = [("sox-ac1", "SOX ITGC", "AC-01", "User access is approved before it is granted"),
        ("sox-ac2", "SOX ITGC", "AC-02", "User access is reviewed periodically"),
        ("sox-cm1", "SOX ITGC", "CM-01", "Changes to financial systems are tested and approved"),
        ("sox-op1", "SOX ITGC", "OP-01", "Backups are taken and restores are tested"),
        ("sox-fr1", "SOX ITGC", "FR-01", "Journal entries are reviewed by a second person"),
        ("dp-01", "Data protection", "DP-01", "Personal data is encrypted at rest"),
        ("dp-02", "Data protection", "DP-02", "Data breaches are reported within 72 hours"),
        ("dp-03", "Data protection", "DP-03", "Processors are bound by data processing terms"),
        ("dp-04", "Data protection", "DP-04", "Retention periods are defined and enforced"),
        ("cu-01", "Customs compliance", "CU-01", "Tariff classifications are reviewed before filing"),
        ("cu-02", "Customs compliance", "CU-02", "Denied-party screening runs on every shipment"),
        ("cu-03", "Customs compliance", "CU-03", "Customs records are kept for five years")]
for rid, fw, ref, n in REQS:
    ent(0, "requirement:" + rid, "compliance library", "observed", kind="requirement", framework=fw, ref=ref, name=n)

# id, name, type, automation, freq, owner, key, status, [risks], [requirements]
CTLS = [
    ("C01", "Access requests approved by line manager in the ticketing tool", "Preventive", "IT-dependent manual", "Per event", "tariq", "Yes", "Active", ["R01"], ["sox-ac1"]),
    ("C02", "Quarterly user access review of the freight ERP", "Detective", "Manual", "Quarterly", "tariq", "Yes", "Active", ["R01"], ["sox-ac2"]),
    ("C03", "Change advisory board approves production releases", "Preventive", "Manual", "Weekly", "tariq", "Yes", "Active", ["R02"], ["sox-cm1"]),
    ("C04", "Nightly backup with monthly restore test", "Corrective", "Automated", "Daily", "tariq", "No", "Active", ["R03"], ["sox-op1"]),
    ("C05", "Second-person review of manual journals", "Preventive", "Manual", "Per event", "grace", "Yes", "Active", ["R04"], ["sox-fr1"]),
    ("C06", "Disk encryption enforced on laptops and servers", "Preventive", "Automated", "Daily", "tariq", "Yes", "Active", ["R05"], ["dp-01"]),
    ("C07", "Breach response runbook and 72-hour clock", "Corrective", "Manual", "Per event", "grace", "No", "Active", ["R05"], ["dp-02"]),
    ("C08", "Vendor due diligence and DPA before onboarding", "Preventive", "Manual", "Per event", "grace", "Yes", "Active", ["R06"], ["dp-03"]),
    ("C09", "Tariff code peer review before customs filing", "Preventive", "Manual", "Per event", "felix", "Yes", "Active", ["R07"], ["cu-01"]),
    ("C10", "Automated denied-party screening in the booking system", "Preventive", "Automated", "Per event", "felix", "Yes", "Active", ["R08"], ["cu-02"]),
    ("C11", "Forklift pre-shift inspection checklist", "Preventive", "Manual", "Daily", "felix", "No", "Active", ["R09"], []),
    ("C12", "Monthly cold-chain temperature log review", "Detective", "Manual", "Monthly", "felix", "No", "Active", ["R10"], []),
    ("C13", "Fuel hedge position reported to treasury committee", "Detective", "Manual", "Monthly", "grace", "No", "Active", ["R11"], []),
    ("C14", "Records retention schedule enforced in archive", "Preventive", "IT-dependent manual", "Quarterly", "grace", "No", "Draft", [], ["dp-04"]),
    ("C15", "Phishing simulation and awareness training", "Preventive", "Manual", "Quarterly", "tariq", "No", "Active", ["R12"], []),
]
# id, name, category, unit, owner, L, I, treatment, rL, rI, status, next_review
RISKS = [
    ("R01", "Unauthorised access to the freight ERP", "Technology", "it", "tariq", 4, 4, "Mitigate", 2, 3, "Monitored", "2027-03-01"),
    ("R02", "Untested changes break billing", "Technology", "it", "tariq", 3, 4, "Mitigate", 2, 3, "Monitored", "2027-02-01"),
    ("R03", "Data loss from ransomware", "Technology", "it", "tariq", 3, 5, "Mitigate", 2, 4, "Monitored", "2026-11-30"),
    ("R04", "Material misstatement from manual journals", "Financial", "fin", "grace", 3, 4, "Mitigate", 2, 2, "Monitored", "2027-01-15"),
    ("R05", "Customer personal data exposed", "Compliance", "it", "grace", 3, 5, "Mitigate", 2, 4, "Monitored", "2027-01-31"),
    ("R06", "Subprocessor mishandles shipper data", "Third party", "cust", "grace", 3, 3, "Mitigate", "", "", "Treatment planned", "2027-02-15"),
    ("R07", "Misclassified goods lead to customs penalties", "Compliance", "cust", "felix", 4, 4, "Mitigate", 3, 3, "Treatment planned", "2026-12-20"),
    ("R08", "Shipment to a sanctioned party", "Compliance", "cust", "felix", 2, 5, "Mitigate", 1, 5, "Monitored", "2027-03-31"),
    ("R09", "Warehouse forklift injury", "Operational", "ops", "felix", 3, 4, "Mitigate", 2, 3, "Monitored", "2027-01-10"),
    ("R10", "Cold-chain excursion spoils pharma cargo", "Operational", "ops", "felix", 3, 4, "Mitigate", "", "", "Assessed", "2026-12-15"),
    ("R11", "Fuel price spike erodes margin", "Financial", "fin", "grace", 4, 3, "Transfer", 3, 3, "Monitored", "2027-02-28"),
    ("R12", "Staff fall for invoice-redirection phishing", "Technology", "fin", "tariq", 4, 3, "Mitigate", "", "", "Treatment planned", "2026-11-20"),
    ("R13", "Loss of key carrier contract", "Strategic", "ops", "priya", 2, 4, "Accept", "", "", "Assessed", "2027-01-31"),
    ("R14", "Single customs broker licence holder", "Operational", "cust", "felix", "", "", "", "", "", "Identified", ""),
]

for cid, n, ty, au, fq, ow, key, st, rk, rq in CTLS:
    ent(1, "control:" + cid, "control library", kind="control", name=n, description=n + ".", control_type=ty,
        automation=au, frequency=fq, owner="person:" + ow, key_control=key, status="Draft")
    for r in rq:
        edge(1, "control:" + cid, "satisfies", "requirement:" + r, "compliance mapping")
for cid, n, ty, au, fq, ow, key, st, rk, rq in CTLS:
    if st == "Active":
        add(2, "control:" + cid, "status", "Active", "control library")

for rid, n, cat, unit, ow, L, I, tr, rL, rI, st, nr in RISKS:
    ent(1, "risk:" + rid, "risk workshop Sept 2026", kind="risk", name=n, category=cat, owner="person:" + ow,
        description=n + " (raised at the September risk workshop).", status="Identified")
    edge(1, "risk:" + rid, "in_unit", "unit:" + unit, "risk workshop Sept 2026")
for cid, n, ty, au, fq, ow, key, st, rk, rq in CTLS:
    for r in rk:
        edge(2, "control:" + cid, "mitigates", "risk:" + r, "risk and control mapping")

# assessment steps through the workflow, one batch per stage
for rid, n, cat, unit, ow, L, I, tr, rL, rI, st, nr in RISKS:
    e = "risk:" + rid
    if st == "Identified":
        continue
    ent(3, e, "risk assessment Q4", inh_likelihood=str(L), inh_impact=str(I), status="Assessed",
        next_review=nr)
    if st == "Assessed":
        if tr:
            add(4, e, "treatment", tr, "risk assessment Q4")
        continue
    ent(4, e, "treatment workshop", treatment=tr, status="Treatment planned")
    if st == "Monitored":
        ent(5, e, "treatment workshop", res_likelihood=str(rL), res_impact=str(rI), status="Monitored")

# tests: id, control, tester, period, result, status, exceptions, reviewer
TESTS = [
    ("T01", "C01", "mira", "Q3 2026", "Pass", "Reviewed", 0), ("T02", "C02", "mira", "Q3 2026", "Pass", "Reviewed", 0),
    ("T03", "C03", "leon", "Q3 2026", "Fail", "Reviewed", 3), ("T04", "C04", "leon", "Q3 2026", "Pass", "Reviewed", 0),
    ("T05", "C05", "mira", "Q3 2026", "Pass", "Reviewed", 0), ("T06", "C06", "leon", "Q3 2026", "Pass", "Completed", 0),
    ("T07", "C08", "mira", "Q3 2026", "Fail", "Completed", 2), ("T08", "C09", "leon", "Q4 2026", "", "In progress", ""),
    ("T09", "C10", "mira", "Q3 2026", "Pass", "Reviewed", 0), ("T10", "C11", "leon", "Q3 2026", "Pass", "Reviewed", 0),
    ("T11", "C07", "", "Q4 2026", "", "Planned", ""), ("T12", "C12", "", "Q4 2026", "", "Planned", ""),
    ("T13", "C15", "mira", "Q4 2026", "", "Planned", ""),
]
ISSUES = {  # raised by failed tests: id, test, control, title, severity, owner, plan, due, status, evidence
    "T03": ("I-101", "Three releases deployed without CAB approval", "High", "tariq",
            "Block deploy pipeline until CAB ticket is approved", "2026-11-30", "Remediating", ""),
    "T07": ("I-102", "Two vendors onboarded without signed DPA", "Medium", "grace",
            "Collect DPAs from both vendors; add DPA check to onboarding form", "2027-01-15", "Validation",
            "Signed DPAs filed in contract system (refs CW-DPA-0412, CW-DPA-0419)"),
}
for tid, cid, tester, per, res, st, exc in TESTS:
    e = "test:" + tid
    ent(4, e, "audit plan 2026", kind="test", name="Test of " + cid + " (" + per + ")", period=per, status="Planned")
    edge(4, e, "tests", "control:" + cid, "audit plan 2026")
    if tester:
        add(5, e, "tester", "person:" + tester, "audit plan 2026")
    if st == "Planned":
        continue
    add(6, e, "status", "In progress", "audit fieldwork")
    if st == "In progress":
        continue
    if tid in ISSUES:
        iid, title, sev, ow, plan, due, ist, evid = ISSUES[tid]
        ie = "issue:" + iid
        ent(7, ie, "audit fieldwork", kind="issue", name=title, severity=sev, owner="person:" + ow, opened="2026-12-01",
            status="Open")
        edge(7, ie, "raised_by", e, "audit fieldwork")
        edge(7, ie, "on_control", "control:" + cid, "audit fieldwork")
    ent(7, e, "audit fieldwork", result=res, test_date="2026-11-28", sample_size="25", exceptions_found=str(exc),
        status="Completed")
    if st == "Reviewed":
        ent(8, e, "audit review", reviewer="person:ruth", status="Reviewed")
for tid, (iid, title, sev, ow, plan, due, ist, evid) in ISSUES.items():
    ie = "issue:" + iid
    ent(8, ie, "remediation tracker", plan=plan, due=due, status="Remediating")
    if ist == "Validation":
        ent(9, ie, "remediation tracker", evidence=evid, status="Validation")
ent(5, "issue:I-099", "regulator letter", kind="issue", name="Customs records for 2021 incomplete at Dock 4",
    severity="Low", owner="person:felix", opened="2026-11-10", status="Open")
edge(5, "issue:I-099", "on_control", "control:C09", "regulator letter")
ent(6, "issue:I-099", "remediation tracker", plan="Rescan paper files and index in archive", due="2026-11-28",
    status="Remediating")
ent(7, "issue:I-099", "remediation tracker", evidence="Archive index export 2026-11-27", status="Validation")
ent(8, "issue:I-099", "internal audit", validator="person:leon", status="Closed")

POL = [("POL-01", "Information security policy", "jun", "Approved", "3.0", "2027-06-30"),
       ("POL-02", "Data protection and privacy policy", "jun", "Approved", "2.1", "2026-11-01"),
       ("POL-03", "Third-party risk management standard", "priya", "In review", "1.0", ""),
       ("POL-04", "Customs and trade compliance policy", "jun", "Draft", "1.2", ""),
       ("POL-05", "Business continuity policy", "priya", "Approved", "1.4", "2027-04-30")]
for pid, n, au, st, ver, rd in POL:
    e = "policy:" + pid
    ent(2, e, "policy library", kind="policy", name=n, author="person:" + au, version=ver, status="Draft",
        body="Calder & Wren Freight requires all staff and contractors to follow the " + n.lower() + ". "
             "Owners review it at least once a year.")
    if st == "Draft":
        continue
    add(3, e, "status", "In review", "policy library")
    if st == "Approved":
        ent(4, e, "policy committee", approver="person:owen", review_due=rd, status="Approved")
for p in ("felix", "grace", "tariq", "mira", "leon", "ruth", "priya"):
    edge(5, "person:" + p, "acknowledges", "policy:POL-01", "attestation campaign")
for p in ("grace", "tariq", "jun"):
    edge(5, "person:" + p, "acknowledges", "policy:POL-02", "attestation campaign")

# an AI drafting assistant proposes text; it stays "proposed" until a person accepts it
add(9, "risk:R13", "acceptance_reason", "Carrier diversification costs exceed expected loss; reviewed annually.",
    "drafting-assistant", "inferred")

# PLANTED bad changes that the gate must hold
add(9, "risk:R14", "status", "Monitored", "spreadsheet import")                       # skips the workflow
add(9, "risk:R09", "category", "Safety", "spreadsheet import")                         # not a known category
add(9, "test:T06", "reviewer", "person:leon", "audit review")                          # tester reviews own test
add(9, "test:T06", "status", "Reviewed", "audit review")
add(10, "issue:I-102", "validator", "person:grace", "remediation tracker")              # owner validates own fix
add(10, "issue:I-102", "status", "Closed", "remediation tracker")
add(9, "policy:POL-03", "approver", "person:priya", "policy library")                  # author approves own policy
add(9, "policy:POL-03", "status", "Approved", "policy library")
add(9, "risk:R06", "res_likelihood", "2", "vendor workshop")                          # control C08 ineffective
add(9, "risk:R06", "res_impact", "2", "vendor workshop")
add(9, "risk:R06", "status", "Monitored", "vendor workshop")
add(10, "control:C14", "name", "", "control library")                                  # blank name

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "rows.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print("rows.csv: %d rows" % len(rows))
