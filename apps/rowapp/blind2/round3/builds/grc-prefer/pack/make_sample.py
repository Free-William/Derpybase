"""Sample data only (not app code): an invented GRC programme for an invented lender and insurer, Calloway Ridge
Financial Group. Every person, company and framework is made up. PLANTED rows are bad changes the gate must hold."""
import csv
import os

rows = []
SLOTS = ["2026-10-01T09:00", "2026-10-15T10:00", "2026-11-03T10:00", "2026-11-17T14:00", "2026-12-01T09:00",
         "2026-12-02T15:00", "2026-12-03T11:00", "2026-12-04T08:30"]


def add(slot, ent, attr, value, source, origin="observed"):
    rows.append(["b%02d" % slot, SLOTS[slot], ent, attr, value, source, origin, ""])


def ent(slot, eid, source, origin="observed", **kv):
    for a, v in kv.items():
        add(slot, eid, a, v, source, origin)


def edge(slot, frm, kind, to, source):
    eid = "edge:%s:%s:%s" % (frm, kind, to)
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(slot, eid, a, v, source)


PEOPLE = [("helena", "Helena Marsh", "Chief risk officer", "Risk"),
          ("owen", "Owen Prentiss", "Risk manager", "Risk"),
          ("priya", "Priya Natarajan", "Compliance officer", "Compliance"),
          ("gideon", "Gideon Okoro", "Internal auditor", "Internal Audit"),
          ("lena", "Lena Fairweather", "Internal auditor", "Internal Audit"),
          ("rafael", "Rafael Quint", "Control owner", "Technology & Operations"),
          ("maya", "Maya Linden", "Control owner", "Finance"),
          ("theo", "Theo Barros", "Business owner", "Retail Lending"),
          ("sofia", "Sofia Adair", "Business owner", "Customer Service")]
for pid, n, r, d in PEOPLE:
    ent(0, "person:" + pid, "HR directory", kind="person", name=n, role=r, department=d, email=pid + "@callowayridge.example")
p = lambda x: "person:" + x

UNITS = [("lending", "Retail Lending"), ("wealth", "Wealth Management"), ("techops", "Technology & Operations"),
         ("finance", "Finance"), ("service", "Customer Service")]
for uid, n in UNITS:
    ent(0, "unit:" + uid, "org chart", kind="unit", name=n)

# requirements: (id, framework, ref, name)
REQS = [("PRV-2.1", "CRF Privacy Standard", "Collect only data needed for a stated purpose"),
        ("PRV-4.3", "CRF Privacy Standard", "Delete customer data at the end of its retention period"),
        ("PRV-6.1", "CRF Privacy Standard", "Report personal data breaches within 72 hours"),
        ("ISB-1.2", "CRF Information Security Baseline", "Review privileged access at least quarterly"),
        ("ISB-3.4", "CRF Information Security Baseline", "Encrypt customer data at rest and in transit"),
        ("ISB-5.1", "CRF Information Security Baseline", "Patch critical vulnerabilities within 14 days"),
        ("ISB-7.2", "CRF Information Security Baseline", "Back up core systems daily and test restores"),
        ("CLC-3.1", "Consumer Lending Conduct Code", "Assess affordability before every credit decision"),
        ("CLC-5.2", "Consumer Lending Conduct Code", "Resolve complaints within 8 weeks"),
        ("CLC-7.4", "Consumer Lending Conduct Code", "Disclose total cost of credit before signing"),
        ("ORR-2.2", "Operational Resilience Rulebook", "Map and test important business services"),
        ("ORR-4.1", "Operational Resilience Rulebook", "Assess critical third parties annually"),
        ("ORR-6.3", "Operational Resilience Rulebook", "Run a cyber incident exercise each year")]
for rid, fw, n in REQS:
    ent(0, "req:" + rid, "compliance library", kind="requirement", ref=rid, framework=fw, name=n)

# risks: ref, name, category, unit, owner, L, I, resL, resI, treatment, target, review_due, description
RISKS = [
    ("R-001", "Ransomware disrupts core lending platform", "Technology", "techops", "rafael", 4, 5, 2, 4, "Mitigate", "Mitigated", "2027-02-15",
     "Encryption of servers by malware halts loan origination and servicing."),
    ("R-002", "Unauthorised privileged access to customer data", "Technology", "techops", "rafael", 3, 5, 2, 3, "Mitigate", "Treatment", "2027-01-20",
     "Excess admin rights let staff or attackers read or export customer records."),
    ("R-003", "Lending without adequate affordability checks", "Compliance", "lending", "theo", 3, 4, 2, 3, "Mitigate", "Mitigated", "2027-03-01",
     "Credit decisions made on stale income data breach the conduct code."),
    ("R-004", "Complaints not resolved within 8 weeks", "Compliance", "service", "sofia", 4, 3, 3, 3, "Mitigate", "Treatment", "2026-11-30",
     "Backlog in the complaints team pushes cases past the regulatory deadline."),
    ("R-005", "Critical vendor outage at card processor", "Third party", "techops", "rafael", 3, 4, 3, 4, "Accept", "Treatment", "2027-01-10",
     "The single card processing vendor has no tested failover."),
    ("R-006", "Material misstatement in loan loss provisions", "Financial", "finance", "maya", 2, 5, 1, 4, "Mitigate", "Mitigated", "2027-04-01",
     "Model or data errors understate expected credit losses."),
    ("R-007", "Customer data retained beyond policy", "Compliance", "service", "sofia", 4, 3, 2, 2, "Mitigate", "Treatment", "2027-02-01",
     "Legacy CRM archives keep closed-account data for over ten years."),
    ("R-008", "Key-person dependency in treasury", "Operational", "finance", "maya", 3, 3, 3, 3, "Accept", "Accepted", "2027-05-01",
     "One analyst runs daily liquidity reporting with no trained backup."),
    ("R-009", "Mis-selling of wealth products to vulnerable clients", "Compliance", "wealth", "theo", 2, 4, None, None, "", "Assessed", "2027-01-31",
     "Advisers recommend high-risk funds without a suitability review."),
    ("R-010", "Phishing compromise of staff mailboxes", "Technology", "techops", "rafael", 5, 3, 3, 2, "Mitigate", "Mitigated", "2027-02-28",
     "Credential theft through email leads to fraud or data loss."),
    ("R-011", "Interest rate shock compresses net interest margin", "Financial", "finance", "maya", 3, 4, None, None, "", "Assessed", "2027-03-15",
     "Rapid rate moves reprice deposits faster than the loan book."),
    ("R-012", "New regulatory reporting regime missed", "Strategic", "finance", "maya", None, None, None, None, "", "Identified", "",
     "Upcoming liquidity reporting rules may need a new data warehouse."),
    ("R-013", "Data centre power failure", "Operational", "techops", "rafael", 2, 4, 1, 3, "Transfer", "Mitigated", "2026-11-20",
     "Loss of utility power beyond generator capacity at the primary site."),
    ("R-014", "Inaccurate cost-of-credit disclosures", "Compliance", "lending", "theo", 2, 3, None, None, "", "Identified", "",
     "Template errors misstate APR on loan agreements."),
    ("R-015", "Payment fraud via account takeover", "Financial", "service", "sofia", 4, 4, 4, 4, "Accept", "Treatment", "2027-01-15",
     "Fraudsters reset credentials through the call centre and move funds."),
    ("R-016", "Failure to report a data breach on time", "Compliance", "techops", "priya", 2, 5, 1, 4, "Mitigate", "Mitigated", "2027-02-10",
     "Unclear escalation delays notification past 72 hours."),
]
ORDER = ["Identified", "Assessed", "Treatment", "Mitigated"]

# controls: ref, name, type, automation, frequency, owner, mitigates [risk refs], satisfies [req ids], test plan
#   test plan: (tester, result, sample, exceptions) or None; "Fail"/"Pass with exceptions" raise issues
CONTROLS = [
    ("C-01", "Endpoint detection and response on all servers", "Detective", "Automated", "Continuous", "rafael", ["R-001", "R-010"], ["ISB-5.1"], ("gideon", "Pass", 25, 0)),
    ("C-02", "Immutable offsite backups with monthly restore test", "Corrective", "Automated", "Daily", "rafael", ["R-001", "R-013"], ["ISB-7.2", "ORR-2.2"], ("gideon", "Pass", 12, 0)),
    ("C-03", "Quarterly privileged access review", "Detective", "Manual", "Quarterly", "rafael", ["R-002"], ["ISB-1.2"], ("lena", "Fail", 40, 6)),
    ("C-04", "Customer data encryption at rest", "Preventive", "Automated", "Continuous", "rafael", ["R-002", "R-007"], ["ISB-3.4"], ("gideon", "Pass", 15, 0)),
    ("C-05", "Automated affordability check in loan workflow", "Preventive", "Automated", "Continuous", "theo", ["R-003"], ["CLC-3.1"], ("lena", "Pass", 60, 0)),
    ("C-06", "Weekly complaints ageing report and escalation", "Detective", "IT-dependent manual", "Weekly", "sofia", ["R-004"], ["CLC-5.2"], ("priya", "Pass with exceptions", 30, 3)),
    ("C-07", "Card processor SLA monitoring", "Detective", "IT-dependent manual", "Monthly", "rafael", ["R-005"], ["ORR-4.1"], None),
    ("C-08", "Independent review of provision model outputs", "Detective", "Manual", "Quarterly", "maya", ["R-006"], [], ("gideon", "Pass", 4, 0)),
    ("C-09", "Retention schedule purge job", "Preventive", "Automated", "Monthly", "rafael", ["R-007"], ["PRV-4.3"], ("priya", "Fail", 20, 9)),
    ("C-10", "Phishing simulation and training", "Preventive", "Manual", "Quarterly", "rafael", ["R-010"], ["ORR-6.3"], ("lena", "Pass", 200, 0)),
    ("C-11", "Generator and UPS load testing", "Preventive", "Manual", "Quarterly", "rafael", ["R-013"], ["ORR-2.2"], ("gideon", "Pass", 4, 0)),
    ("C-12", "APR disclosure template sign-off", "Preventive", "Manual", "Monthly", "theo", ["R-014"], ["CLC-7.4"], None),
    ("C-13", "Call centre step-up authentication", "Preventive", "Automated", "Continuous", "sofia", ["R-015"], [], ("lena", "Pass with exceptions", 50, 2)),
    ("C-14", "Breach escalation runbook and 24h triage", "Corrective", "Manual", "Continuous", "priya", ["R-016"], ["PRV-6.1"], ("gideon", "Pass", 6, 0)),
    ("C-15", "Data minimisation review of new forms", "Preventive", "Manual", "Monthly", "priya", [], ["PRV-2.1"], None),
    ("C-16", "Annual critical vendor assessment", "Detective", "Manual", "Annual", "priya", ["R-005"], ["ORR-4.1"], ("lena", "Pass", 5, 0)),
]

POLICIES = [("POL-01", "Information Security Policy", "rafael", "v4.1", "helena", "2027-06-30", "Approved"),
            ("POL-02", "Data Retention and Disposal Policy", "priya", "v2.0", "helena", "2026-11-15", "Approved"),
            ("POL-03", "Responsible Lending Policy", "theo", "v3.2", "priya", "2027-09-30", "Approved"),
            ("POL-04", "Third-Party Risk Management Policy", "owen", "v1.4", "priya", "2027-03-31", "Approved"),
            ("POL-05", "Acceptable Use Policy", "rafael", "v5.0", "", "", "In review"),
            ("POL-06", "Complaints Handling Policy", "sofia", "v1.0", "", "", "Draft")]

# ---- slot 0: library set up ----
for ref, n, cat, unit, own, L, I, rl, ri, tr, tgt, rev, desc in RISKS:
    rid = "risk:" + ref
    kv = dict(kind="risk", ref=ref, name=n, category=cat, owner=p(own), status="Identified", description=desc)
    if rev:
        kv["review_due"] = rev
    ent(0, rid, "risk workshop Oct 2026", **kv)
    edge(0, rid, "in_unit", "unit:" + unit, "risk workshop Oct 2026")
for ref, n, ty, au, fr, own, mit, sat, plan in CONTROLS:
    cid = "control:" + ref
    ent(0, cid, "control library", kind="control", ref=ref, name=n, control_type=ty, automation=au, frequency=fr,
        owner=p(own), status="Draft", effectiveness="Not tested")
    for r in mit:
        edge(0, cid, "mitigates", "risk:" + r, "control library")
    for q in sat:
        edge(0, cid, "satisfies", "req:" + q, "control library")
for ref, n, own, ver, appr, nxt, tgt in POLICIES:
    ent(0, "policy:" + ref, "policy register", kind="policy", ref=ref, name=n, owner=p(own), version=ver, status="Draft")

# ---- slot 1: assessments, controls go live, policies to review, test plan ----
for ref, n, cat, unit, own, L, I, rl, ri, tr, tgt, rev, desc in RISKS:
    if L is not None:
        ent(1, "risk:" + ref, "risk workshop Oct 2026", likelihood=L, impact=I)
    if ORDER.index(tgt if tgt in ORDER else "Mitigated") >= 1:
        add(1, "risk:" + ref, "status", "Assessed", "risk workshop Oct 2026")
for ref, *_rest in CONTROLS:
    add(1, "control:" + ref, "status", "Active", "control library")
for ref, n, own, ver, appr, nxt, tgt in POLICIES:
    if tgt != "Draft":
        add(1, "policy:" + ref, "status", "In review", "policy register")
tests = []
for k, (ref, n, ty, au, fr, own, mit, sat, plan) in enumerate(CONTROLS):
    if plan:
        tid = "test:T-%02d" % (k + 1)
        tests.append((tid, ref, plan))
        ent(1, tid, "2026 audit plan", kind="test", name="Q4 test of " + ref, tester=p(plan[0]), due="2026-11-28", status="Planned")
        edge(1, tid, "tests", "control:" + ref, "2026 audit plan")
# a test planned for the uncovered APR control, still to start (late)
ent(1, "test:T-12", "2026 audit plan", kind="test", name="Q4 test of C-12", tester=p("gideon"), due="2026-11-30", status="Planned")
edge(1, "test:T-12", "tests", "control:C-12", "2026 audit plan")

# ---- slot 2: treatment decided, fieldwork begins, policies approved ----
for ref, n, cat, unit, own, L, I, rl, ri, tr, tgt, rev, desc in RISKS:
    if tr:
        ent(2, "risk:" + ref, "risk committee", treatment=tr, status="Treatment")
for tid, ref, plan in tests:
    add(2, tid, "status", "In progress", "audit fieldwork")
for ref, n, own, ver, appr, nxt, tgt in POLICIES:
    if tgt == "Approved":
        ent(2, "policy:" + ref, "policy committee", approver=p(appr), next_review=nxt, status="Approved")

# ---- slot 3: tests concluded; failures raise issues in the same change ----
ISSUES = {"C-03": ("ISS-01", "Six leavers kept admin rights after exit", "High", "rafael", "2026-12-15"),
          "C-06": ("ISS-02", "Three complaints escalated after week 8", "Medium", "sofia", "2026-11-25"),
          "C-09": ("ISS-03", "Purge job skipped archive database since July", "Critical", "rafael", "2026-12-20"),
          "C-13": ("ISS-04", "Step-up bypassed for two legacy IVR paths", "High", "sofia", "2027-01-31")}
mit_of = {c[0]: c[6] for c in CONTROLS}
for tid, ref, (tester, res, n, ex) in tests:
    src = "audit fieldwork"
    ent(3, tid, src, result=res, sample_size=n, exceptions_found=ex, status="Completed",
        notes="Sampled %d items from the Q4 population." % n)
    eff = {"Pass": "Effective", "Pass with exceptions": "Partially effective", "Fail": "Ineffective"}[res]
    add(3, "control:" + ref, "effectiveness", eff, src)
    if ref in ISSUES:
        iref, nm, sev, own, due = ISSUES[ref]
        iid = "issue:" + iref
        ent(3, iid, src, kind="issue", ref=iref, name=nm, severity=sev, owner=p(own), due=due, status="Open",
            source_type="Control test", created_by=p(tester))
        edge(3, iid, "raised_from", tid, src)
        for r in mit_of[ref][:1]:
            edge(3, iid, "concerns", "risk:" + r, src)
ent(3, "issue:ISS-05", "internal audit report IA-26-07", kind="issue", ref="ISS-05", name="Provision model change log incomplete",
    severity="Low", owner=p("maya"), due="2026-11-10", status="Open", source_type="Internal audit", created_by=p("lena"))
edge(3, "issue:ISS-05", "concerns", "risk:R-006", "internal audit report IA-26-07")
ent(3, "issue:ISS-06", "regulator letter", kind="issue", ref="ISS-06", name="Affordability evidence missing on 4 files",
    severity="Medium", owner=p("theo"), due="2026-12-31", status="Open", source_type="Regulator", created_by=p("priya"))
edge(3, "issue:ISS-06", "concerns", "risk:R-003", "regulator letter")
# policy exceptions requested
WAIVERS = [("EX-01", "POL-02", "Keep 2019 loan files for litigation hold", "Legal hold register reviewed monthly", "2027-03-31", "theo", "priya", "Approved"),
           ("EX-02", "POL-01", "Legacy IVR cannot enforce MFA until migration", "Call-back verification on payments over 500", "2027-02-28", "sofia", "helena", "Approved"),
           ("EX-03", "POL-04", "Onboard analytics vendor before assessment completes", "No customer data shared until assessed", "2026-12-20", "maya", "priya", "Approved"),
           ("EX-04", "POL-03", "Pilot instant decisions for existing customers", "Daily sample review by credit risk", "2027-01-31", "theo", "", "Requested")]
for wid, pol, just, comp, exp, req, appr, tgt in WAIVERS:
    ent(3, "waiver:" + wid, "exception request form", kind="waiver", ref=wid, name=just, justification=just, compensating=comp,
        expires=exp, requested_by=p(req), status="Requested")
    edge(3, "waiver:" + wid, "against", "policy:" + pol, "exception request form")

# ---- slot 4: residuals rated, risks mitigated or accepted, remediation under way ----
for ref, n, cat, unit, own, L, I, rl, ri, tr, tgt, rev, desc in RISKS:
    rid = "risk:" + ref
    if rl is not None:
        ent(4, rid, "risk committee", res_likelihood=rl, res_impact=ri)
    if tgt == "Mitigated":
        add(4, rid, "status", "Mitigated", "risk committee")
    if tgt == "Accepted":
        ent(4, rid, "risk committee", acceptance_reason="Cost of a second analyst exceeds expected loss; documented runbook in place.",
            approver=p("owen"), status="Accepted")
ent(4, "issue:ISS-01", "remediation tracker", action_plan="Automate leaver deprovisioning from HR feed; re-run review.", status="Remediation")
ent(4, "issue:ISS-02", "remediation tracker", action_plan="Add week-6 escalation and two temporary handlers.", status="Remediation")
ent(4, "issue:ISS-05", "remediation tracker", action_plan="Backfill change log and add sign-off field.", status="Remediation")
for wid, pol, just, comp, exp, req, appr, tgt in WAIVERS:
    if tgt == "Approved":
        ent(4, "waiver:" + wid, "exception approvals", approver=p(appr), status="Approved")

# ---- slot 5: progress, plus PLANTED bad changes ----
ent(5, "issue:ISS-02", "remediation tracker", closure_evidence="Ageing report 1 Dec: zero cases past week 6.", status="Pending validation")
ent(5, "issue:ISS-05", "remediation tracker", closure_evidence="Change log v2 with sign-offs (Nov 28).", status="Pending validation")
# PLANTED: the control owner (Theo) is put down as tester of his own APR control
ent(5, "test:T-12", "audit fieldwork (Rafael)", tester=p("theo"), status="In progress")
# PLANTED: a risk manager accepts a residual 16 risk (CRO limit 15)
ent(5, "risk:R-015", "risk committee (Owen)", acceptance_reason="Fraud losses within budget for 2026.", approver=p("owen"), status="Accepted")
# PLANTED: severity outside the domain
add(5, "issue:ISS-06", "severity", "Severe", "regulator letter triage")
# PLANTED: a status jump with no rule
add(5, "risk:R-014", "status", "Mitigated", "spreadsheet import")
# PLANTED: control rated Effective with no passing test
add(5, "control:C-15", "effectiveness", "Effective", "spreadsheet import")

# ---- slot 6: validation, plus more PLANTED ----
ent(6, "issue:ISS-05", "internal audit validation", validator=p("lena"), status="Closed")
# PLANTED: the issue owner validates her own fix
ent(6, "issue:ISS-02", "remediation tracker (Sofia)", validator=p("sofia"), status="Closed")
# PLANTED: the requester approves her own exception
ent(6, "waiver:EX-04", "exception approvals (Theo)", approver=p("theo"), status="Approved")
# PLANTED: a new risk with a blank category (no declared meaning)
ent(6, "risk:R-017", "intake form", kind="risk", ref="R-017", name="AI chatbot gives incorrect fee information", category="",
    owner=p("sofia"), status="Identified")

# ---- slot 7: an assistant proposes a residual rating (inferred, so it stays proposed) ----
ent(7, "risk:R-009", "scoring assistant", origin="inferred", res_likelihood=2, res_impact=3)
# comments
for k, (on, who, body) in enumerate([("risk:R-005", "owen", "Vendor confirmed failover design review in January."),
                                     ("risk:R-002", "lena", "Residual depends on ISS-01; access review failed in Q4."),
                                     ("issue:ISS-03", "priya", "Archive DB holds ~1.2M closed-account records; prioritise.")]):
    cid = "comment:c%d" % (k + 1)
    ent(7, cid, "comments", kind="comment", body=body, created_by=p(who))
    edge(7, cid, "on", on, "comments")

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rows.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print(len(rows), "rows")
