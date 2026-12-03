"""Sample data only (not app code): an invented UM department at an invented health plan, Bayview Community
Health Plan. Every person, member, provider, code and criterion is made up (criteria are placeholders, not real
clinical criteria). Plants bad changes (PLANTED) that the gate must hold."""
import csv
import os
from collections import defaultdict

EV = defaultdict(list)   # learned_at -> rows


def add(t, ent, attr, value, source, origin="observed"):
    EV[t].append([ent, attr, value, source, origin])


def ent(t, eid, source, origin="observed", **kv):
    for a, v in kv.items():
        add(t, eid, a, v, source, origin)


def edge(t, eid, frm, kind, to, source):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(t, eid, a, v, source)


T0 = "2026-11-16T08:00"
STAFF = [("rosa", "Rosa Lindqvist", "Intake coordinator", ""), ("devon", "Devon Achebe", "Intake coordinator", ""),
         ("mara", "Mara Quill, RN", "UM nurse", "RN-55120"), ("jonah", "Jonah Petrakis, RN", "UM nurse", "RN-55871"),
         ("kelsey", "Kelsey Oduya, RN", "UM nurse", "RN-56004"),
         ("sato", "Dr. Imani Sato", "Physician reviewer", "MD-30117"),
         ("fellows", "Dr. Owen Fellows", "Physician reviewer", "MD-30542"),
         ("lena", "Lena Marsh", "UM manager", "")]
for pid, n, r, lic in STAFF:
    ent(T0, "person:" + pid, "staff roster", kind="person", name=n, role=r, email=pid + "@bayview.example",
        license=lic)

MEMBERS = [("m01", "Ada Whitfield", "Medicare Advantage", "1948-03-12"), ("m02", "Ben Okoro", "Commercial", "1979-07-30"),
           ("m03", "Carmen Duval", "Medicaid", "1991-11-02"), ("m04", "Dmitri Hale", "Commercial", "1965-01-19"),
           ("m05", "Elena Brisco", "Medicare Advantage", "1952-09-08"), ("m06", "Farid Nasser", "Medicaid", "1984-04-25"),
           ("m07", "Grace Lindell", "Commercial", "1970-12-14"), ("m08", "Hiro Tanabe", "Medicare Advantage", "1945-06-01"),
           ("m09", "Isla Moreau", "Commercial", "2001-02-17"), ("m10", "Jamal Pierce", "Medicaid", "1996-08-09"),
           ("m11", "Kira Voss", "Commercial", "1988-05-23"), ("m12", "Luis Ortega", "Medicare Advantage", "1950-10-30"),
           ("m13", "Mina Castell", "Commercial", "1975-03-03"), ("m14", "Noah Brandt", "Medicaid", "2010-07-07")]
for i, (mid, n, plan, dob) in enumerate(MEMBERS):
    ent(T0, "member:" + mid, "eligibility file", kind="member", name=n, plan=plan, dob=dob,
        member_no="BV%07d" % (4410023 + i * 7919), eligibility="Termed" if mid == "m09" else "Active")

PROVIDERS = [("p1", "Harborview Orthopedics", "Orthopedic surgery", "In network"),
             ("p2", "Northgate Imaging Center", "Radiology", "In network"),
             ("p3", "Lakeside Sleep Clinic", "Sleep medicine", "In network"),
             ("p4", "Summit Rheumatology", "Rheumatology", "In network"),
             ("p5", "Cedar Ridge Rehab Hospital", "Physical medicine", "In network"),
             ("p6", "Bright Path Home Health", "Home health", "In network"),
             ("p7", "Meridian Specialty Surgeons", "General surgery", "Out of network"),
             ("p8", "Willow Family Practice", "Family medicine", "In network")]
for i, (pid, n, sp, net) in enumerate(PROVIDERS):
    ent(T0, "provider:" + pid, "provider directory", kind="provider", name=n, specialty=sp, network=net,
        npi="NPX-%05d" % (20417 + i * 311))

CRIT = {"Imaging": ["Symptoms persist beyond the set's minimum duration", "Prior conservative care documented",
                    "No equivalent study in the last 12 months"],
        "Surgery": ["Functional limitation documented", "Conservative therapy tried for the minimum period",
                    "Pre-operative risk assessment on file"],
        "DME": ["Qualifying test result on file", "Face-to-face visit within the window", "Home setting suitable"],
        "Specialty drug": ["Diagnosis matches an indication in the set", "First-line agents tried (step therapy)",
                           "Baseline labs documented"],
        "Therapy": ["Measurable functional goals", "Progress shown at re-evaluation", "Skilled service required"],
        "Inpatient": ["Medically stable for intensive therapy", "Can tolerate required therapy hours",
                      "Lower level of care not appropriate"],
        "Genetic testing": ["History meets the set's thresholds", "Result would change management",
                            "Pre-test counselling documented"],
        "Home health": ["Homebound status documented", "Skilled nursing need", "Signed plan of care"]}
SERVICES = [("img210", "SVC-IMG-210", "MRI lumbar spine", "Imaging", "Yes", "UMC-IMG-014", "studies", "1"),
            ("img330", "SVC-IMG-330", "PET-CT whole body", "Imaging", "Yes", "UMC-IMG-022", "studies", "1"),
            ("img100", "SVC-IMG-100", "X-ray knee, two views", "Imaging", "No", "", "studies", ""),
            ("srg115", "SVC-SRG-115", "Knee arthroscopy", "Surgery", "Yes", "UMC-SRG-007", "procedures", "1"),
            ("srg402", "SVC-SRG-402", "Bariatric surgery", "Surgery", "Yes", "UMC-SRG-031", "procedures", "1"),
            ("dme050", "SVC-DME-050", "CPAP device rental", "DME", "Yes", "UMC-DME-003", "months", "3"),
            ("dme090", "SVC-DME-090", "Power wheelchair", "DME", "Yes", "UMC-DME-011", "units", "1"),
            ("rx700", "SVC-RX-700", "Biologic infusion (zelvamab, invented)", "Specialty drug", "Yes", "UMC-RX-045", "doses", "6"),
            ("thr020", "SVC-THR-020", "Outpatient physical therapy", "Therapy", "Yes", "UMC-THR-002", "visits", "24"),
            ("inp001", "SVC-INP-001", "Inpatient rehabilitation stay", "Inpatient", "Yes", "UMC-INP-009", "days", "14"),
            ("gen600", "SVC-GEN-600", "Hereditary cancer panel", "Genetic testing", "Yes", "UMC-GEN-004", "tests", "1"),
            ("hh100", "SVC-HH-100", "Skilled home nursing visits", "Home health", "Yes", "UMC-HH-001", "visits", "30")]
SVC = {}
for sid, code, n, cat, pa, cs, ul, mx in SERVICES:
    SVC[sid] = (cat, cs)
    ent(T0, "service:" + sid, "UM policy library", kind="service", code=code, name=n, category=cat, requires_pa=pa,
        criteria_set=cs, unit_label=ul, max_units=mx)
    if cs:   # the criteria set's parts are rows too (template criteria linked to the service); requests copy them
        for i, c in enumerate(CRIT[cat]):
            tid = "crit:tpl-%s-%d" % (sid, i + 1)
            ent(T0, tid, "UM policy library", kind="crit", criterion="%s (%s, part %d)" % (c, cs, i + 1), seq=str(i + 1))
            edge(T0, "edge:tpl-%s-%d" % (sid, i + 1), tid, "template_for", "service:" + sid, "UM policy library")

AI = "Criteria assistant (AI)"


class Req:
    def __init__(self, rid, t, member, provider, service, urgency, channel, units, dx, by="rosa", docs="clinic notes",
                 received_at=""):
        self.id, self.n = "request:" + rid, rid
        cat, cs = SVC[service]
        self.crits = []
        src = "intake: " + channel
        ent(t, self.id, src, kind="request", name=rid.upper(), status="Intake", urgency=urgency, channel=channel,
            units_requested=units, dx_code=dx, service_from="2026-12-%02d" % (8 + len(rid) % 9),
            clinical_docs=docs, intake_by="person:" + by, received_at=received_at)
        edge(t, "edge:%s:member" % rid, self.id, "for_member", "member:" + member, src)
        edge(t, "edge:%s:provider" % rid, self.id, "from_provider", "provider:" + provider, src)
        edge(t, "edge:%s:service" % rid, self.id, "for_service", "service:" + service, src)
        if cs:
            for i, c in enumerate(CRIT[cat]):
                cid = "crit:%s-%d" % (rid, i + 1)
                self.crits.append(cid)
                ent(t, cid, "UM policy library", kind="crit", criterion="%s (%s, part %d)" % (c, cs, i + 1), seq=str(i + 1))
                edge(t, "edge:%s:c%d" % (rid, i + 1), cid, "checks", self.id, "UM policy library")

    def ai(self, t, mets):
        for cid, m in zip(self.crits, mets):
            ent(t, cid, AI, "inferred", met=m, evidence="auto-extracted from " + ("clinic notes" if m != "Unclear" else "incomplete notes"))
        return self

    def confirm(self, t, who, mets=None):
        for cid, m in zip(self.crits, mets or ["Met"] * 3):
            ent(t, cid, staff(who), met=m, confirmed_by="person:" + who)
        return self

    def set(self, t, who, origin="observed", **kv):
        ent(t, self.id, staff(who) if who in SNAME else who, origin, **kv)
        return self

    def note(self, t, who, typ, body):
        nid = "note:%s-%s" % (self.n, t[5:16].replace("-", "").replace(":", "").replace("T", ""))
        ent(t, nid, staff(who), kind="note", body=body, author="person:" + who, note_type=typ)
        edge(t, "edge:" + nid[5:], nid, "on", self.id, staff(who))
        return self


SNAME = {p: n for p, n, _r, _l in STAFF}
staff = lambda p: "UM workstation: " + SNAME[p]
P = lambda p: "person:" + p

# ---- requests (each line of events is one moment; a moment never writes the same value twice)
r = Req("pa-1041", "2026-11-18T09:10", "m01", "p2", "img210", "Standard", "Portal", "1", "DX-L541")
r.ai("2026-11-18T09:12", ["Met", "Met", "Met"])
r.set("2026-11-18T13:00", "lena", nurse=P("mara"), status="Nurse review")
r.confirm("2026-11-19T10:00", "mara")
r.set("2026-11-19T10:30", "mara", status="Approved", decided_by=P("mara"), units_approved="1", auth_from="2026-11-20",
      auth_to="2027-02-17", auth_no="AUTH-260001", decision_rationale="All criteria met on review of clinic notes")
r.set("2026-11-19T15:00", "mara", letter_sent="2026-11-19")

r = Req("pa-1042", "2026-11-18T11:40", "m04", "p1", "srg115", "Standard", "Fax", "1", "DX-M2361", docs="op consult; MRI report")
r.ai("2026-11-18T11:42", ["Met", "Not met", "Met"])
r.set("2026-11-18T13:00", "lena", nurse=P("jonah"), status="Nurse review")
r.confirm("2026-11-20T09:00", "jonah", ["Met", "Not met", "Met"])
r.set("2026-11-20T09:30", "jonah", physician=P("sato"), status="Physician review",
      nurse_summary="Only 3 weeks of physical therapy documented; set requires longer conservative care")
r.set("2026-11-24T14:00", "sato", status="Denied", decided_by=P("sato"), denial_reason="DN-MN",
      decision_rationale="Conservative therapy period not met; may resubmit after completing therapy")
r.note("2026-11-24T14:05", "sato", "Peer-to-peer", "Offered peer-to-peer to the requesting surgeon; office to call back.")
r.set("2026-11-25T09:00", "mara", letter_sent="2026-11-25")
r.set("2026-11-30T10:00", "intake: Portal", appeal_reason="Surgeon submitted additional therapy notes (6 weeks total)",
      status="Appeal", appeal_reviewer=P("sato"))
r.set("2026-12-03T16:00", "sato", status="Upheld")   # PLANTED: same physician decides the appeal -> HOLD-TRANSITION
r.set("2026-12-04T09:15", "lena", appeal_reviewer=P("fellows"))

r = Req("pa-1043", "2026-11-20T08:30", "m05", "p3", "dme050", "Standard", "EDI 278", "3", "DX-G4733")
r.ai("2026-11-20T08:31", ["Met", "Met", "Met"])
r.set("2026-11-20T11:00", "lena", nurse=P("kelsey"), status="Nurse review")
r.set("2026-11-21T09:00", "kelsey", status="Approved", decided_by=P("kelsey"), units_approved="3", auth_from="2026-11-22",
      auth_to="2027-02-20", auth_no="AUTH-260002", decision_rationale="Sleep study qualifies")   # PLANTED: AI not confirmed
r.confirm("2026-11-21T09:20", "kelsey")
r.set("2026-11-21T09:30", "kelsey", status="Approved", decided_by=P("kelsey"), units_approved="3", auth_from="2026-11-22",
      auth_to="2027-02-20", auth_no="AUTH-260002", decision_rationale="Sleep study qualifies")
r.set("2026-11-21T12:00", "kelsey", letter_sent="2026-11-21")

r = Req("pa-1044", "2026-11-23T10:00", "m09", "p8", "thr020", "Standard", "Portal", "12", "DX-S8301")
r.ai("2026-11-23T10:01", ["Met", "Met", "Met"])
r.set("2026-11-23T13:00", "lena", nurse=P("mara"), status="Nurse review")
r.confirm("2026-11-24T09:00", "mara")
r.set("2026-11-24T09:20", "mara", status="Approved", decided_by=P("mara"), units_approved="12", auth_from="2026-11-25",
      auth_to="2027-02-22", auth_no="AUTH-260003", decision_rationale="Goals measurable")   # PLANTED: member termed
r.note("2026-11-24T09:25", "mara", "Internal", "Eligibility shows termed 31 Oct; asked eligibility team to confirm.")

r = Req("pa-1045", "2026-11-24T15:20", "m07", "p4", "rx700", "Standard", "Fax", "6", "DX-M0579", docs="rheum consult; labs")
r.ai("2026-11-24T15:22", ["Met", "Unclear", "Met"])
r.set("2026-11-25T08:30", "lena", nurse=P("jonah"), status="Nurse review")
r.set("2026-11-25T11:00", "jonah", status="Pended", pend_reason="Pharmacy history for first-line agents", info_due="2026-12-02")
r.note("2026-11-25T11:05", "jonah", "Call log", "Called Summit Rheumatology; fax of pharmacy history promised by Tuesday.")
r.set("2026-12-01T14:00", "intake: Fax", clinical_docs="rheum consult; labs; pharmacy history")
r.set("2026-12-01T16:00", "jonah", status="Nurse review")
r.confirm("2026-12-02T10:00", "jonah", ["Met", "Met", "Met"])
r.set("2026-12-02T10:30", "jonah", status="Denied", decided_by=P("jonah"), denial_reason="DN-MN",
      decision_rationale="trying to deny")   # PLANTED: a nurse can't deny
r.set("2026-12-02T11:00", "jonah", status="Approved", decided_by=P("jonah"), units_approved="8", auth_from="2026-12-03",
      auth_to="2027-06-01", auth_no="AUTH-260004", decision_rationale="All met")   # PLANTED: 8 > 6 requested

r = Req("pa-1046", "2026-11-26T09:00", "m02", "p7", "srg402", "Standard", "Portal", "1", "DX-E6601", docs="bariatric program notes")
r.ai("2026-11-26T09:02", ["Met", "Unclear", "Not met"])
r.set("2026-11-26T13:00", "lena", nurse=P("kelsey"), status="Nurse review")
r.confirm("2026-11-30T10:00", "kelsey", ["Met", "Unclear", "Not met"])
r.set("2026-11-30T10:30", "kelsey", physician=P("fellows"), status="Physician review",
      nurse_summary="Program attendance partly documented; psych evaluation missing; out-of-network surgeon")
r.set("2026-12-02T15:00", "fellows", status="Denied", decided_by=P("fellows"), denial_reason="DN-XX",
      decision_rationale="Psychological evaluation missing")   # PLANTED: unknown reason code -> HOLD-UNKNOWN-CODE
r.note("2026-12-02T15:10", "fellows", "Internal", "Will consider in-network alternative; holding the determination.")

r = Req("pa-1047", "2026-12-01T07:30", "m08", "p5", "inp001", "Expedited", "Phone", "14", "DX-I6340", by="devon",
        docs="hospital discharge summary")
r.ai("2026-12-01T07:31", ["Met", "Met", "Unclear"])
r.set("2026-12-01T08:00", "lena", nurse=P("mara"), status="Nurse review")
r.confirm("2026-12-01T11:00", "mara", ["Met", "Met", "Unclear"])
r.set("2026-12-01T11:30", "mara", physician=P("sato"), status="Physician review",
      nurse_summary="Stroke, stable; tolerates therapy; question whether skilled nursing facility would suffice")

r = Req("pa-1048", "2026-12-02T09:00", "m03", "p6", "hh100", "Standard", "Fax", "20", "DX-L97", docs="plan of care (unsigned)")
r.ai("2026-12-02T09:03", ["Met", "Met", "Not met"])
r.set("2026-12-02T12:00", "lena", nurse=P("kelsey"), status="Nurse review")
r.set("2026-12-02T16:00", "kelsey", status="Pended", pend_reason="Signed plan of care", info_due="2026-12-09")

r = Req("pa-1049", "2026-12-02T14:20", "m12", "p2", "img330", "Expedited", "Portal", "1", "DX-C3490", docs="oncology note; CT report")
r.ai("2026-12-02T14:21", ["Met", "Met", "Met"])
r.set("2026-12-03T08:00", "lena", nurse=P("jonah"), status="Nurse review")

r = Req("pa-1050", "2026-12-03T08:40", "m06", "p1", "img100", "Standard", "Fax", "1", "DX-M2551", by="devon")

r = Req("pa-1051", "2026-12-03T09:30", "m10", "p3", "dme050", "Standard", "Portal", "3", "DX-G4733")
r.ai("2026-12-03T09:31", ["Met", "Unclear", "Met"])

r = Req("pa-1052", "2026-12-03T10:15", "m13", "p4", "rx700", "Expedited", "Phone", "4", "DX-M0579", by="devon")
r.ai("2026-12-03T10:16", ["Met", "Met", "Unclear"])
r.set("2026-12-03T11:00", "lena", nurse=P("mara"), status="Nurse review")
r.set("2026-12-03T15:00", "mara", urgency="Standard", urgency_changed_by=P("mara"),
      downgrade_reason="not urgent")   # PLANTED: a nurse can't downgrade expedited

r = Req("pa-1053", "2026-12-03T13:00", "m11", "p8", "gen600", "Standard", "Portal", "1", "DX-Z803")
add("2026-12-03T13:00", r.id, "urgency", "Expedited", "intake: Fax copy")   # PLANTED: fax and portal disagree -> HOLD-CONFLICT
r.ai("2026-12-03T13:02", ["Unclear", "Met", "Not met"])

r = Req("pa-1054", "2026-12-04T08:05", "m14", "p5", "thr020", "Standard", "EDI 278", "24", "DX-G8094", docs="PT evaluation")
r.ai("2026-12-04T08:06", ["Met", "Met", "Met"])
r.set("2026-12-04T08:30", AI, "inferred", status="Approved")   # PLANTED: the AI assistant can't decide

r = Req("pa-1055", "2026-12-04T09:40", "m01", "p6", "hh100", "Expedited", "Phone", "10", "DX-L97", by="devon",
        docs="hospital discharge summary")
r.ai("2026-12-04T09:41", ["Met", "Met", "Met"])

r = Req("pa-1056", "2026-11-27T10:00", "m05", "p1", "srg115", "Standard", "Portal", "1", "DX-M2361")
r.ai("2026-11-27T10:01", ["Met", "Met", "Met"])
r.set("2026-11-27T13:00", "lena", nurse=P("jonah"), status="Nurse review")
r.set("2026-11-28T09:00", "intake: Portal", withdraw_reason="Member chose to postpone surgery", status="Withdrawn")

r = Req("pa-1057", "2026-11-25T08:00", "m04", "p4", "rx700", "Standard", "Fax", "6", "DX-M0579", docs="rheum consult")
r.ai("2026-11-25T08:01", ["Met", "Met", "Not met"])
r.set("2026-11-25T10:00", "lena", nurse=P("kelsey"), status="Nurse review")
r.confirm("2026-11-26T09:00", "kelsey", ["Met", "Met", "Not met"])
r.set("2026-11-26T09:30", "kelsey", physician=P("fellows"), status="Physician review",
      nurse_summary="Baseline labs older than the set allows")
r.set("2026-12-01T10:00", "fellows", status="Partially approved", decided_by=P("fellows"), units_approved="2",
      auth_from="2026-12-02", auth_to="2027-01-31", auth_no="AUTH-260005", denial_reason="DN-INFO",
      decision_rationale="Two loading doses approved; remaining doses after updated labs")
r.set("2026-12-01T13:00", "kelsey", letter_sent="2026-12-01")

r = Req("pa-1058", "2026-11-19T08:00", "m12", "p8", "dme090", "Standard", "Fax", "1", "DX-G35", docs="mobility evaluation")
r.ai("2026-11-19T08:01", ["Met", "Unclear", "Met"])
r.set("2026-11-19T12:00", "lena", nurse=P("mara"), status="Nurse review")
r.confirm("2026-11-20T09:00", "mara", ["Met", "Unclear", "Met"])
r.set("2026-11-20T09:30", "mara", physician=P("fellows"), status="Physician review",
      nurse_summary="Face-to-face visit date unclear in the record")   # still open: overdue

# eligibility feed later: retro-termination after approval; and a blank date of birth that the gate holds
ent("2026-12-04T07:00", "member:m05", "eligibility file", eligibility="Termed")   # restates an approved request's member
ent("2026-12-04T07:00", "member:m13", "eligibility file", dob="")   # PLANTED: blank dob has no meaning -> HOLD-BLANK

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "rows.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    for i, t in enumerate(sorted(EV)):
        for e, a, v, s, o in EV[t]:
            w.writerow(["b%03d" % i, t, e, a, v, s, o, ""])
print("rows.csv: %d rows in %d batches" % (sum(len(v) for v in EV.values()), len(EV)))
