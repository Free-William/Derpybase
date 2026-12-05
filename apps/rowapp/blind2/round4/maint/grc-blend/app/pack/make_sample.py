"""Sample data only (not app code): an invented GRC programme for an invented insurer, Fenwick Harbor Mutual.
Every person and company is made up. Sources say what they are: person:<id>, import:<name> or automation:<name>.
PLANTED rows are bad or disputed changes that the gate must hold, each for its own reason."""
import csv
import os

rows = []
SLOTS = ["2026-11-02T09:00", "2026-11-09T10:00", "2026-11-16T10:00", "2026-11-20T15:00", "2026-11-24T11:00",
         "2026-11-26T14:00", "2026-11-30T09:30", "2026-12-01T16:00", "2026-12-02T10:00", "2026-12-02T17:00"]


def add(slot, ent, attr, value, source, origin=None):
    if origin is None:
        origin = "supplied" if source.startswith("person:") else "observed"
    rows.append(["b%02d" % slot, SLOTS[slot], ent, attr, value, source, origin, ""])


def ent(slot, eid, source, **kv):
    for a, v in kv.items():
        add(slot, eid, a, v, source)


def edge(slot, eid, frm, kind, to, source):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "linked by " + source)):
        add(slot, eid, a, v, source)


HR = "import:HR roster"
LIB = "import:Control library v4"
PEOPLE = [("helena", "Helena Marsh", "CRO", "Operations"), ("omar", "Omar Lindqvist", "Compliance officer", "Legal"),
          ("priya", "Priya Natarajan", "Risk analyst", "Operations"), ("jonah", "Jonah Abernathy", "Control owner", "IT"),
          ("mei", "Mei Tanaka", "Control owner", "Finance"), ("bruno", "Bruno Castellan", "Control owner", "Claims"),
          ("rafael", "Rafael Ortiz", "Internal auditor", "Finance"), ("greta", "Greta Vos", "Internal auditor", "IT")]
for pid, n, r, d in PEOPLE:
    ent(0, "person:" + pid, HR, kind="person", name=n, role=r, department=d, email=pid + "@fenwickharbor.example")
P = lambda x: "person:" + x

# ---- controls (from the control library import)
CONTROLS = [  # id, ref, name, owner, type, freq, nature, description
    ("c01", "CTL-001", "Quarterly user access review", "jonah", "Detective", "Quarterly", "Manual",
     "Application owners recertify privileged and standard access to core policy admin systems"),
    ("c02", "CTL-002", "MFA on remote access", "jonah", "Preventive", "Continuous", "Automated",
     "VPN and webmail require a second factor for every login"),
    ("c03", "CTL-003", "Nightly backup with restore test", "jonah", "Corrective", "Daily", "Automated",
     "Policy and claims databases back up nightly; one restore is tested each month"),
    ("c04", "CTL-004", "Change approval board", "jonah", "Preventive", "Weekly", "Manual",
     "Production changes need CAB approval and a rollback plan"),
    ("c05", "CTL-005", "Claims payment dual authorisation", "bruno", "Preventive", "Continuous", "Automated",
     "Claim payments over the authority limit need a second approver in the claims system"),
    ("c06", "CTL-006", "Monthly bank reconciliation review", "mei", "Detective", "Monthly", "Manual",
     "Finance manager reviews and signs the operating account reconciliations"),
    ("c07", "CTL-007", "Vendor security due diligence", "mei", "Preventive", "Annual", "Manual",
     "Critical vendors complete a security questionnaire before contract and at renewal"),
    ("c08", "CTL-008", "Sanctions screening of payees", "bruno", "Preventive", "Daily", "Automated",
     "New payees and claimants are screened against sanctions lists before payment"),
    ("c09", "CTL-009", "Reserve adequacy sign-off", "mei", "Detective", "Quarterly", "Manual",
     "Appointed actuary and CFO review reserve movements each quarter"),
    ("c10", "CTL-010", "Endpoint malware protection", "jonah", "Preventive", "Continuous", "Automated",
     "Managed EDR on all laptops and servers with central alerting"),
    ("c11", "CTL-011", "Privacy request log review", "bruno", "Detective", "Monthly", "Manual",
     "Data subject requests are logged and checked against the 30-day deadline"),
    ("c12", "CTL-012", "Segregation of duties in GL", "mei", "Preventive", "Continuous", "Automated",
     "Journal preparers cannot post their own entries"),
]
for cid, ref, n, own, typ, fr, nat, desc in CONTROLS:
    ent(0, "control:" + cid, LIB, kind="control", control_ref=ref, name=n, owner=P(own), control_type=typ,
        frequency=fr, nature=nat, description=desc, status="Design", retire_reason="")
    add(1, "control:" + cid, "status", "Operating", P(own))

# ---- risks (risk workshop, entered by the risk analyst)
RISKS = [  # id, name, cat, owner, L, I, treat, controls, plan, residual
    ("r01", "Ransomware outage of policy admin system", "Cyber", "jonah", "4", "5", "Mitigate", ["c02", "c03", "c10"], "monitor", ("2", "4")),
    ("r02", "Unauthorised access to policyholder data", "Cyber", "jonah", "3", "5", "Mitigate", ["c01", "c02"], "monitor", ("2", "4")),
    ("r03", "Fraudulent claim payments", "Financial", "bruno", "3", "4", "Mitigate", ["c05", "c08"], "monitor", ("2", "3")),
    ("r04", "Paying a sanctioned party", "Compliance", "bruno", "2", "5", "Mitigate", ["c08"], "treat", None),
    ("r05", "Legacy broker portal end-of-life", "Strategic", "jonah", "3", "3", "Accept", [], "accept", None),
    ("r06", "Critical vendor data breach", "Third party", "mei", "3", "4", "Mitigate", ["c07"], "treat", None),
    ("r07", "Under-reserving on long-tail liability", "Financial", "mei", "2", "5", "Mitigate", ["c09"], "monitor", ("2", "3")),
    ("r08", "Failed production change disrupts quoting", "Operational", "jonah", "3", "3", "Mitigate", ["c04"], "assess", None),
    ("r09", "Missed privacy request deadline", "Compliance", "bruno", "3", "2", "", ["c11"], "assess", None),
    ("r10", "Misstated GL through self-posted journals", "Financial", "mei", "2", "4", "Mitigate", ["c12", "c06"], "monitor", ("1", "3")),
    ("r11", "Catastrophe reinsurance counterparty default", "Financial", "helena", "2", "5", "Transfer", [], "identify", None),
    ("r12", "Key-person dependency in actuarial team", "Operational", "mei", "4", "4", "Accept", [], "accept-high", None),
]
for rid, n, cat, own, L, I, tr, ctl, plan, res in RISKS:
    e = "risk:" + rid
    ent(0, e, P("priya"), kind="risk", name=n, category=cat, owner=P(own) if plan != "identify" else "", likelihood=L,
        impact=I, treatment="", residual_likelihood="", residual_impact="", acceptance_rationale="", approver="",
        description="", status="Identified")
    for c in ctl:
        edge(1, "edge:%s:%s" % (c, rid), "control:" + c, "mitigates", e, P("priya"))
    if plan == "identify":
        continue
    add(2, e, "status", "Assessed", P("priya"))
    if tr:
        add(2, e, "treatment", tr, P("priya"))
    if plan in ("treat", "monitor"):
        add(3, e, "status", "Treatment planned", P("priya"))
    if plan == "monitor":
        ent(5, e, P("priya"), residual_likelihood=res[0], residual_impact=res[1], status="Monitored")
    if plan == "accept":
        ent(3, e, P("priya"), acceptance_rationale="Portal is replaced by the broker API in Q2 2027; compensating monitoring in place")
        ent(3, e, P("omar"), approver=P("omar"), status="Accepted")

# ---- control tests (internal audit, Q4 plan)
TESTS = [  # id, control, name, tester, plan, result, reviewer
    ("t01", "c01", "Q4 access review walkthrough", "greta", "review", "Pass", "rafael"),
    ("t02", "c02", "MFA configuration sample", "greta", "review", "Pass", "rafael"),
    ("t03", "c03", "Restore test reperformance", "rafael", "review", "Fail", "greta"),
    ("t04", "c05", "Dual authorisation sample of 25 payments", "rafael", "review", "Pass", "greta"),
    ("t05", "c06", "Bank reconciliation sign-off check", "rafael", "complete", "Pass", None),
    ("t06", "c08", "Sanctions screening sample", "greta", "fieldwork", "", None),
    ("t07", "c12", "GL posting rights review", "greta", "review", "Pass", "rafael"),
    ("t08", "c04", "CAB minutes sample", "rafael", "complete", "Partial", None),
    ("t09", "c09", "Reserve sign-off evidence", "greta", "planned", "", None),
    ("t10", "c11", "Privacy request deadline sample", "rafael", "planned", "", None),
    ("t11", "c10", "EDR coverage check", "greta", "fieldwork", "", None),
]
for tid, c, n, tester, plan, res, rev in TESTS:
    e = "test:" + tid
    ent(1, e, P(tester), kind="test", name=n, test_period="2026-Q4", tester=P(tester) if plan != "planned" else "",
        result="", evidence="", reviewer="", status="Planned")
    edge(1, "edge:%s" % tid, e, "tests", "control:" + c, P(tester))
    if plan == "planned":
        continue
    add(2, e, "status", "Fieldwork", P(tester))
    if plan == "fieldwork":
        continue
    if res != "Pass":   # failed or partial tests raise an issue first
        iid = "issue:i-" + tid
        ent(3, iid, P(tester), kind="issue", name="%s: %s" % ("Restore test failed" if res == "Fail" else "CAB evidence gaps", n),
            severity="High" if res == "Fail" else "Medium", raised_on=SLOTS[3][:10],
            owner=P(dict(CONTROLS_OWN := {x[0]: x[3] for x in CONTROLS})[c]), action_plan="", due="2026-12-20" if res == "Fail" else "2026-11-28",
            closure_evidence="", validator="", status="Open", description="")
        edge(3, "edge:%s:test" % iid, iid, "found_in", e, P(tester))
        edge(3, "edge:%s:ctl" % iid, iid, "concerns", "control:" + c, P(tester))
    ent(4, e, P(tester), result=res, evidence="%s_workpaper.xlsx; %s_samples.pdf" % (tid.upper(), tid.upper()), status="Completed")
    if plan == "review":
        ent(6, e, P(rev), reviewer=P(rev), status="Reviewed")

# ---- other issues
ent(2, "issue:i01", P("rafael"), kind="issue", name="Terminated users still active in claims system", severity="High",
    raised_on=SLOTS[2][:10], owner=P("jonah"), action_plan="", due="2026-11-30", closure_evidence="", validator="",
    status="Open", description="Three leavers kept access for over 30 days")
edge(2, "edge:issue:i01:ctl", "issue:i01", "concerns", "control:c01", P("rafael"))
ent(3, "issue:i01", P("jonah"), action_plan="Automate leaver feed from HR to identity platform", status="Remediating")
ent(6, "issue:i01", P("jonah"), closure_evidence="IAM-ticket-4471 leaver automation live; Nov leaver list clean", status="Ready for validation")
ent(7, "issue:i01", P("greta"), validator=P("greta"), status="Closed")
ent(2, "issue:i02", P("greta"), kind="issue", name="Sanctions list update lagged two days", severity="Medium",
    raised_on=SLOTS[2][:10], owner=P("bruno"), action_plan="", due="2026-12-15", closure_evidence="", validator="",
    status="Open", description="Vendor list feed failed silently on 12-13 Nov")
ent(4, "issue:i02", P("bruno"), action_plan="Add feed-freshness alert to screening job", status="Remediating")
ent(3, "issue:i03", P("omar"), kind="issue", name="Privacy notice out of date on broker portal", severity="Low",
    raised_on=SLOTS[3][:10], owner=P("bruno"), action_plan="", due="2026-11-25", closure_evidence="", validator="",
    status="Open", description="")
edge(3, "edge:issue:i03:ctl", "issue:i03", "concerns", "control:c11", P("omar"))

# ---- policies
POL = [("p01", "Information Security Policy", "ISO 27001", "omar", "4.2", "2027-06-30", "helena", "publish"),
       ("p02", "Claims Authority Policy", "Internal", "omar", "2.0", "2026-11-15", "helena", "publish"),
       ("p03", "Third-Party Risk Policy", "SOC 2", "omar", "1.3", "2027-03-31", "helena", "publish-then-edit"),
       ("p04", "Data Retention Standard", "GDPR", "omar", "0.9", "", None, "review"),
       ("p05", "Model Audit Rule Compliance Manual", "NAIC Model Audit Rule", "helena", "1.0", "2027-09-30", None, "draft")]
for pid, n, fw, au, ver, nr, appr, plan in POL:
    e = "policy:" + pid
    ent(0, e, P(au), kind="policy", name=n, framework=fw, author=P(au), version=ver, next_review=nr, approver="",
        description="", status="Drafting")
    if plan == "draft":
        continue
    add(2, e, "status", "In review", P(au))
    if plan.startswith("publish"):
        ent(3 if pid != "p03" else 4, e, P(appr), approver=P(appr), status="Published")

for k, (slot, on, by, body) in enumerate([
        (4, "test:t03", "rafael", "Restore of the claims DB took 31 hours against a 12-hour RTO."),
        (5, "risk:r01", "priya", "Residual stays at 8 until the restore issue is fixed."),
        (7, "issue:i01", "greta", "Re-ran the leaver report for November: no exceptions."),
        (8, "policy:p03", "omar", "Updated the review date after the vendor tiering change."),
]):
    cid = "comment:%03d" % (k + 1)
    ent(slot, cid, P(by), kind="comment", body=body, created_by=P(by))
    edge(slot, "edge:" + cid, cid, "on", on, P(by))

# ---- PLANTED: each must be held for its own reason
add(4, "control:c13", "kind", "control", "import:Control library v4.1")            # HOLD-UNKNOWN-CODE frequency
ent(4, "control:c13", "import:Control library v4.1", control_ref="CTL-013", name="Fraud analytics on new claims",
    owner=P("bruno"), control_type="Detective", frequency="Fortnightly", nature="Automated", status="Design",
    description="Rules engine scores new claims for fraud indicators", retire_reason="")
ent(4, "risk:r13", "import:Risk workshop sheet", kind="risk", name="Negative press after claims delay",
    category="Reputational", owner=P("priya"), likelihood="3", impact="7", status="Identified")  # two unknown codes
add(5, "control:c06", "owner", P("mei"), "import:CMDB sync")                         # in-batch conflict...
add(5, "control:c06", "owner", P("rafael"), "import:Finance org chart")              # ...two sources disagree
add(6, "control:c07", "frequency", "Quarterly", "import:Control library v5")         # cross-batch conflict with v4
add(7, "test:t02", "result", "Fail", "automation:ControlPulse monitor")             # automation disputes the tester
add(5, "control:c04", "owner", P("bruno"), "import:HR roster")                       # HR import vs library owner
ent(5, "test:t09", P("mei"), tester=P("mei"), status="Fieldwork")                    # control owner tests own control
ent(7, "test:t05", P("rafael"), reviewer=P("rafael"), status="Reviewed")             # tester reviews own test
ent(7, "risk:r12", P("priya"), acceptance_rationale="Succession plan in 2027 budget")
ent(7, "risk:r12", P("omar"), approver=P("omar"), status="Accepted")                 # high risk, not CRO
ent(5, "policy:p04", P("omar"), approver=P("omar"), status="Published")              # author approves own policy
add(8, "issue:i02", "status", "Closed", P("bruno"))                                   # skips validation
# an assistant suggests a treatment: inferred, so it stays proposed until a person accepts it
add(6, "risk:r09", "treatment", "Mitigate", "automation:Risk-assist model", "inferred")
# after sign-off: changes that must stay visible beside what was signed
ent(8, "policy:p03", P("omar"), next_review="2027-01-31", version="1.4")             # edited after publication
add(9, "risk:r05", "impact", "4", P("priya"))                                         # re-rated after acceptance
add(9, "test:t01", "evidence", "T01_workpaper.xlsx; T01_samples.pdf; T01_addendum.pdf", P("greta"))  # after review

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rows.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(sorted(rows, key=lambda r: r[0]))
print(len(rows), "rows")
