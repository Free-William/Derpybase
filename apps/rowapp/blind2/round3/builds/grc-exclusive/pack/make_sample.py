"""Sample data only (not app code): an invented GRC programme for an invented insurer, Calloway Mutual.
Every person and company is made up. Some later batches plant bad changes (PLANTED) that the gate must hold."""
import csv
import os

rows = []
SLOTS = ["2026-10-01T09:00", "2026-10-06T10:00", "2026-10-13T10:00", "2026-10-20T10:00", "2026-10-27T14:00",
         "2026-11-03T10:00", "2026-11-10T15:00", "2026-11-17T10:00", "2026-11-24T10:00", "2026-12-01T09:00",
         "2026-12-03T16:00"]


def add(slot, ent, attr, value, source, origin="observed"):
    rows.append(["b%02d" % slot, SLOTS[slot], ent, attr, value, source, origin, ""])


def ent(slot, eid, source, origin="observed", **kv):
    for a, v in kv.items():
        add(slot, eid, a, v, source, origin)


def edge(slot, frm, kind, to, source):
    eid = "edge:%s:%s:%s" % (frm, kind, to)
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(slot, eid, a, v, source)


HR, RR, CL, AU, PO, CO = "HR roster", "Risk register", "Control library", "Internal audit", "Policy office", "Compliance"
PEOPLE = [("rhea", "Rhea Vandermolen", "Chief Risk Officer"), ("priya", "Priya Castellano", "Compliance Officer"),
          ("jonah", "Jonah Mbeki", "Internal Auditor"), ("lena", "Lena Fairbanks", "Internal Auditor"),
          ("theo", "Theo Marchetti", "Risk Manager"), ("grace", "Grace Okonkwo", "Control Owner"),
          ("wes", "Wes Halvorsen", "Control Owner"), ("mina", "Mina Sato", "Control Owner"),
          ("darius", "Darius Kell", "Business Manager")]
for pid, n, r in PEOPLE:
    ent(0, "person:" + pid, HR, kind="person", name=n, role=r, email=pid + "@calloway.example")

# ---- frameworks / requirements
REQS = [("iso-a5.15", "ISO 27001", "A.5.15", "Access control"), ("iso-a8.13", "ISO 27001", "A.8.13", "Information backup"),
        ("iso-a5.24", "ISO 27001", "A.5.24", "Incident management planning"), ("iso-a8.8", "ISO 27001", "A.8.8", "Management of technical vulnerabilities"),
        ("iso-a5.19", "ISO 27001", "A.5.19", "Information security in supplier relationships"),
        ("soc2-cc6.1", "SOC 2", "CC6.1", "Logical access security"), ("soc2-cc7.2", "SOC 2", "CC7.2", "System monitoring for anomalies"),
        ("soc2-cc8.1", "SOC 2", "CC8.1", "Change management"),
        ("naic-4d", "NAIC Model Law", "Sec. 4D", "Risk assessment of nonpublic information"),
        ("naic-6", "NAIC Model Law", "Sec. 6", "Notification of a cybersecurity event"),
        ("gdpr-32", "GDPR", "Art. 32", "Security of processing"), ("gdpr-33", "GDPR", "Art. 33", "Breach notification within 72 hours"),
        ("sox-404-rev", "SOX", "404 ITGC", "Revenue and premium recognition controls"),
        ("sox-404-cls", "SOX", "404 FC", "Claims reserve estimation controls")]
for rid, fw, cl, nm in REQS:
    ent(0, "req:" + rid, CO, kind="requirement", name=nm, framework=fw, clause=cl, ref=cl, status="Active")

# ---- policies: id, name, owner, author, plan (approve | review | draft), effective, next_review
POLS = [("pol:infosec", "Information Security Policy", "priya", "theo", "approve", "2026-11-01", "2027-10-31", "v4.0"),
        ("pol:access", "Access Management Standard", "grace", "grace", "approve", "2026-11-01", "2027-10-31", "v2.1"),
        ("pol:vendor", "Third-Party Risk Policy", "theo", "theo", "approve", "2025-11-15", "2026-11-15", "v1.3"),
        ("pol:claims", "Claims Handling Authority Policy", "mina", "mina", "review", "", "", "v3.0"),
        ("pol:privacy", "Privacy and Data Protection Policy", "priya", "priya", "approve", "2026-07-01", "2027-06-30", "v2.0"),
        ("pol:bcm", "Business Continuity Policy", "darius", "darius", "draft", "", "", "v0.9")]
DESCR = {"pol:infosec": "Sets the security objectives, roles and minimum safeguards for all Calloway systems.",
         "pol:access": "Joiner-mover-leaver process, privileged access and quarterly access reviews.",
         "pol:vendor": "Due diligence, contract clauses and ongoing monitoring for third parties handling policyholder data.",
         "pol:claims": "Payment authority limits and dual approval for claim settlements.",
         "pol:privacy": "Lawful processing, retention and data-subject requests for policyholder data.",
         "pol:bcm": "Recovery objectives and annual exercising for critical business services."}
for pid, nm, own, au, plan, eff, nr, ver in POLS:
    ent(0, pid, PO, kind="policy", name=nm, ref=pid.split(":")[1].upper(), owner="person:" + own,
        author="person:" + au, version=ver, status="Draft", description=DESCR[pid])
    if plan in ("approve", "review"):
        ent(3, pid, PO, status="In review")
    if plan == "approve":
        apr = "person:rhea" if au == "priya" else "person:priya"
        ent(4, pid, PO, status="Approved", approver=apr, effective=eff, next_review=nr)

# ---- controls: id, name, owner, type, automation, freq, key, policy, requirements, risks
CTRLS = [("C-01", "Quarterly user access review", "grace", "Detective", "Manual", "Quarterly", "yes", "pol:access", ["iso-a5.15", "soc2-cc6.1", "sox-404-rev"]),
         ("C-02", "Multi-factor authentication for remote access", "grace", "Preventive", "Automated", "Continuous", "yes", "pol:access", ["iso-a5.15", "soc2-cc6.1", "gdpr-32"]),
         ("C-03", "Privileged account vaulting", "grace", "Preventive", "Automated", "Continuous", "yes", "pol:access", ["soc2-cc6.1"]),
         ("C-04", "Nightly backup with weekly restore test", "grace", "Corrective", "IT-dependent manual", "Weekly", "yes", "pol:infosec", ["iso-a8.13"]),
         ("C-05", "Monthly vulnerability scanning and patch SLA", "grace", "Detective", "Automated", "Monthly", "yes", "pol:infosec", ["iso-a8.8", "gdpr-32"]),
         ("C-06", "Security event monitoring (SIEM) triage", "grace", "Detective", "IT-dependent manual", "Daily", "yes", "pol:infosec", ["soc2-cc7.2", "naic-4d"]),
         ("C-07", "Incident response plan and 72-hour notification", "priya", "Corrective", "Manual", "Annual", "yes", "pol:privacy", ["iso-a5.24", "naic-6", "gdpr-33"]),
         ("C-08", "Change approval board for production releases", "grace", "Preventive", "IT-dependent manual", "Weekly", "yes", "pol:infosec", ["soc2-cc8.1"]),
         ("C-09", "Vendor security due diligence before onboarding", "theo", "Preventive", "Manual", "Continuous", "no", "pol:vendor", ["iso-a5.19"]),
         ("C-10", "Dual approval for claim payments over $50,000", "mina", "Preventive", "IT-dependent manual", "Continuous", "yes", "pol:claims", ["sox-404-cls"]),
         ("C-11", "Monthly claims reserve review by actuarial", "wes", "Detective", "Manual", "Monthly", "yes", "", ["sox-404-cls"]),
         ("C-12", "Premium billing reconciliation", "wes", "Detective", "IT-dependent manual", "Monthly", "yes", "", ["sox-404-rev"]),
         ("C-13", "Data loss prevention on outbound email", "grace", "Preventive", "Automated", "Continuous", "no", "pol:privacy", ["gdpr-32"]),
         ("C-14", "Annual business continuity exercise", "darius", "Corrective", "Manual", "Annual", "no", "", []),
         ("C-15", "Underwriting authority limits in policy system", "darius", "Preventive", "Automated", "Continuous", "yes", "", [])]
for cid, nm, own, typ, aut, fr, key, pol, reqs in CTRLS:
    c = "control:" + cid
    ent(0, c, CL, kind="control", ref=cid, name=nm, owner="person:" + own, control_type=typ, automation=aut,
        frequency=fr, key_control=key, status="Active")
    if pol:
        edge(0, c, "implements", pol, CL)
    for r in reqs:
        edge(0, c, "satisfies", "req:" + r, CL)

# ---- risks: id, name, cat, bu, owner, L, I, rL, rI, treatment, controls, plan
RISKS = [("R-01", "Ransomware disrupts claims systems", "Cyber", "IT", "grace", 4, 5, 2, 4, "Mitigate", ["C-02", "C-04", "C-05", "C-06"], "monitor"),
         ("R-02", "Unauthorised access to policyholder data", "Cyber", "IT", "grace", 4, 5, 3, 4, "Mitigate", ["C-01", "C-02", "C-03", "C-13"], "monitor"),
         ("R-03", "Breach not notified to regulators in time", "Compliance", "Legal", "priya", 3, 5, 2, 4, "Mitigate", ["C-07"], "monitor"),
         ("R-04", "Fraudulent or duplicate claim payments", "Operational", "Claims", "mina", 3, 4, 2, 3, "Mitigate", ["C-10"], "monitor"),
         ("R-05", "Claims reserves materially misstated", "Financial", "Finance", "wes", 3, 5, 2, 4, "Mitigate", ["C-11"], "monitor"),
         ("R-06", "Premium revenue recognised in the wrong period", "Financial", "Finance", "wes", 2, 4, 2, 2, "Mitigate", ["C-12"], "monitor"),
         ("R-07", "Critical vendor suffers a data breach", "Third party", "Operations", "theo", 3, 4, 3, 4, "Mitigate", ["C-09"], "monitor"),
         ("R-08", "Unapproved changes break the policy system", "Operational", "IT", "grace", 3, 3, 2, 2, "Mitigate", ["C-08"], "monitor"),
         ("R-09", "Underwriters bind risks above authority", "Operational", "Underwriting", "darius", 3, 4, 2, 3, "Mitigate", ["C-15"], "monitor"),
         ("R-10", "Head office unavailable for more than five days", "Strategic", "Operations", "darius", 2, 5, 2, 4, "Accept", ["C-14"], "monitor"),
         ("R-11", "Legacy mainframe skills shortage", "Strategic", "IT", "darius", 4, 4, 4, 4, "", [], "assess"),
         ("R-12", "Key-person dependency in actuarial team", "Operational", "Finance", "wes", 3, 3, "", "", "", [], "identify"),
         ("R-13", "Outdated claims-handling authority matrix", "Compliance", "Claims", "mina", 3, 3, 2, 2, "Avoid", [], "closed")]
for rid, nm, cat, bu, own, L, I, rL, rI, tr, ctr, plan in RISKS:
    r = "risk:" + rid
    ent(1, r, RR, kind="risk", ref=rid, name=nm, category=cat, business_unit=bu, owner="person:" + own, status="Identified")
    for c in ctr:
        edge(1, "control:" + c, "mitigates", r, RR)
    if plan == "identify":
        continue
    ent(2, r, RR, likelihood=str(L), impact=str(I), res_likelihood=str(rL), res_impact=str(rI), status="Assessed")
    if plan == "assess":
        continue
    kv = {"treatment": tr, "status": "Monitored"}
    if tr == "Accept":
        kv.update(acceptor="person:rhea", accept_until="2027-03-31")
    ent(4, r, RR, **kv)
    if plan == "closed":
        ent(7, r, RR, status="Closed")

# ---- control tests (2026-Q4): control, tester, outcome, sample, exceptions, evidence, conclusion
TESTS = [("T-01", "C-01", "jonah", "pass", 25, 0), ("T-02", "C-02", "jonah", "pass", 25, 0), ("T-03", "C-03", "lena", "fail", 15, 2),
         ("T-04", "C-04", "lena", "pass", 12, 0), ("T-05", "C-05", "jonah", "fail", 20, 4), ("T-06", "C-06", "lena", "pass", 30, 0),
         ("T-07", "C-07", "jonah", "pass", 10, 0), ("T-08", "C-08", "lena", "pass", 25, 0), ("T-09", "C-09", "jonah", "fail", 12, 3),
         ("T-10", "C-10", "lena", "fail", 40, 1), ("T-11", "C-11", "jonah", "pass", 12, 0), ("T-12", "C-12", "lena", "pass", 12, 0),
         ("T-13", "C-13", "jonah", "inprog", 20, None), ("T-14", "C-14", "lena", "planned", None, None),
         ("T-15", "C-15", "jonah", "planned", None, None)]
ISSUES = {"T-03": ("I-01", "Two shared admin accounts found outside the vault", "High", "grace", "2026-12-15", "remediating"),
          "T-05": ("I-02", "Critical patches applied after the 30-day SLA on 4 servers", "Critical", "grace", "2026-11-30", "remediating"),
          "T-09": ("I-03", "Three vendors onboarded without a security questionnaire", "Medium", "theo", "2026-12-31", "accepted"),
          "T-10": ("I-04", "One $72,400 claim paid on a single approval", "High", "mina", "2026-11-28", "closed")}
for tid, cid, tester, out, n, x in TESTS:
    t = "test:" + tid
    ent(3, t, AU, kind="test", ref=tid, name="2026-Q4 test of " + cid, period="2026-Q4", tester="person:" + tester, status="Planned")
    edge(3, t, "tests", "control:" + cid, AU)
    if out == "planned":
        continue
    ent(5, t, AU, status="In progress")
    if out == "inprog":
        continue
    ev = "%s-sample.xlsx;%s-walkthrough.pdf" % (tid, tid)
    if out == "pass":
        ent(6, t, AU, sample_size=str(n), exceptions_found="0", evidence=ev, status="Passed",
            conclusion="Control operated effectively for all %d samples." % n)
    else:
        iid, inm, sev, own, due, plan = ISSUES[tid]
        i = "issue:" + iid
        ent(6, t, AU, sample_size=str(n), exceptions_found=str(x), evidence=ev, status="Failed",
            conclusion="%d of %d samples failed; see %s." % (x, n, iid))
        ent(6, i, AU, kind="issue", ref=iid, name=inm, severity=sev, owner="person:" + own, status="Open")
        edge(6, i, "raised_by", t, AU)
        edge(6, i, "affects", "control:" + cid, AU)
        ent(7, i, AU, plan="Owner to remediate and evidence by due date: " + inm.lower() + ".", due=due, status="In remediation")
        if plan == "accepted":
            ent(9, i, CO, acceptor="person:rhea", status="Risk accepted")
        if plan == "closed":
            ent(8, i, AU, remediation_note="Payment system now enforces second approver above $50,000; config change CHG-5521.",
                status="Pending validation")
            ent(9, i, AU, validator="person:lena", status="Closed")
# an issue from a self-assessment, not a test
ent(7, "issue:I-05", RR, kind="issue", ref="I-05", name="BCM plan not updated since office move", severity="Medium",
    owner="person:darius", status="Open")
edge(7, "issue:I-05", "affects", "control:C-14", RR)

# ---- policy exceptions
ent(7, "exception:E-01", CO, kind="exception", ref="E-01", name="Legacy rating engine cannot enforce MFA",
    requester="person:darius", justification="Vendor upgrade scheduled for Q1 2027; compensating IP allow-list in place.",
    status="Requested")
edge(7, "exception:E-01", "against", "pol:access", CO)
ent(8, "exception:E-01", CO, approver="person:priya", expires="2027-03-31", status="Granted")
ent(7, "exception:E-02", CO, kind="exception", ref="E-02", name="Share claims extract with reinsurer by SFTP without DLP",
    requester="person:mina", justification="Quarterly bordereau; encrypted channel.", status="Requested")
edge(7, "exception:E-02", "against", "pol:privacy", CO)
ent(8, "exception:E-03", CO, kind="exception", ref="E-03", name="Retain vendor questionnaire backlog past onboarding",
    requester="person:theo", justification="Backlog cleared by year end.", status="Requested")
edge(8, "exception:E-03", "against", "pol:vendor", CO)

# ---- comments
ent(8, "comment:1", AU, kind="comment", body="Restore test evidence for week 46 is missing a sign-off; please re-upload.",
    author_of="person:lena")
edge(8, "comment:1", "on", "control:C-04", AU)
ent(9, "comment:2", RR, kind="comment", body="Vendor tiering refresh will feed the next assessment of R-07.",
    author_of="person:theo")
edge(9, "comment:2", "on", "risk:R-07", RR)

# ---- a reassessment that history must keep
ent(9, "risk:R-07", RR, status="Assessed")
ent(10, "risk:R-07", RR, impact="5", res_likelihood="3", res_impact="5")   # vendor breach in the news: residual raised

# ---- PLANTED: bad changes the gate must hold
ent(10, "risk:R-14", "Spreadsheet import", kind="risk", ref="R-14", name="Negative press after claim denial goes viral",
    category="Reputational", business_unit="Claims", owner="person:mina", status="Identified")            # unknown code
ent(10, "test:T-14", "Spreadsheet import", tester="person:darius", status="In progress")             # tester owns the control
ent(10, "issue:I-02", "Spreadsheet import", acceptor="person:rhea", status="Risk accepted")          # critical issue accepted
ent(10, "exception:E-02", "Spreadsheet import", approver="person:mina", expires="2027-01-31", status="Granted")  # self-approval
ent(10, "issue:I-05", "Spreadsheet import", severity="", status="Open")                                    # blank severity
ent(10, "risk:R-11", "Spreadsheet import", treatment="Accept", acceptor="person:theo", accept_until="2027-06-30",
    status="Monitored")                                                                                    # above appetite, not CRO

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "rows.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(sorted(rows, key=lambda r: r[0]))
print("rows.csv: %d rows" % len(rows))
