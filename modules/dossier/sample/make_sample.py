# SPDX-License-Identifier: Apache-2.0
"""Sample data only (not part of the module): Tamsin Okoro, an invented person, and her invented job hunt.
Every employer, school and number here is made up. Plants six changes the gate must hold (see PLANTED).
Run from this folder: python make_sample.py"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
rows = []
ME, LI, AI = "typed by me", "linkedin-export-2026-09-12.csv", "AI helper (draft)"


def add(b, at, ent, attr, value, source=ME, origin=None):
    rows.append([b, at, ent, attr, value, source, origin or ("supplied" if source == ME else "observed"), ""])


def thing(b, at, ent, source=ME, origin=None, **attrs):
    for a, v in dict(kind=ent.split(":")[0], **attrs).items():
        add(b, at, ent, a.rstrip("_"), v, source, origin)


def link(b, at, frm, kind, to, source=ME, origin=None):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(b, at, "edge:%s:%s:%s" % (frm, kind, to), a, v, source, origin)


# ---- day 0: what DERPYBase ships (the examples an idea can be modelled on)
b, at = "00-examples", "2026-09-12T09:00"
with open(os.path.join(HERE, "..", "pack", "catalog.csv"), newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        add(b, at, r["entity"], r["attr"], r["value"], "DERPYBase examples", "supplied")

# ---- day 1: the profile. Work history comes from a LinkedIn export, the rest she typed.
b, at = "01-profile", "2026-09-12T10:00"
thing(b, at, "person:me", name="Tamsin Okoro", location="Duluth, Minnesota", email="tamsin@okoro.example", pay_floor="68000",
      summary="I've spent eight years in hospital labs making slow things faster by finding where the time goes. "
              "I'm looking for an analyst role where the data is messy and the answer matters to someone.")
ROLES = [("lab-assistant", "Lab assistant", "Harbor Regional Lab", "2018-06-04", "2020-08-28"),
         ("coordinator", "Specimen logistics coordinator", "Harbor Regional Lab", "2020-08-31", "2023-02-28"),
         ("analyst", "Lab operations analyst", "Pinecrest Health", "2023-03-13", "")]
for rid, title, org, start, end in ROLES:
    thing(b, at, "role:" + rid, LI, title=title, org=org, start=start, **({"end": end} if end else {}))
thing(b, at, "education:bs", LI, name="BS Biology", org="Lakehead State University", start="2014-09-02", end="2018-05-12")
thing(b, at, "education:cert", LI, name="Certificate in Data Analytics", org="Northshore Community College",
      start="2024-01-16", end="2024-12-13")
for pid, name, start, end in (("routes", "Courier route audit", "2021-04-05", "2021-10-22"),
                              ("dashboard", "Turnaround dashboard", "2023-09-11", "2024-03-29"),
                              ("seeds", "Seed library catalog", "2025-02-08", "")):
    thing(b, at, "project:" + pid, name=name, start=start, **({"end": end} if end else {}))
for iid, name, start, end, share, text in (
        ("gm", "Running a tabletop campaign", "2016-01-10", "", "yes",
         "I run a monthly tabletop campaign for six players, with three years of session notes kept consistent."),
        ("bouldering", "Bouldering", "2019-06-01", "", "no", "Indoor in winter, the north shore in summer."),
        ("sourdough", "Sourdough", "2020-04-01", "2021-12-01", "no", "A starter named Gerald. He didn't make it."),
        ("seedlib", "Community seed library", "2022-04-02", "", "yes",
         "I help run a community seed library: 380 varieties catalogued and lent out each spring.")):
    thing(b, at, "interest:" + iid, name=name, start=start, share=share, text=text, **({"end": end} if end else {}))
for pid, name, weight, text in (
        ("remote", "Remote or hybrid", "Must have", "Two days on site at most; the lab years were enough commuting."),
        ("oncall", "No on-call weekends", "Must have", "Did four years of them."),
        ("mission", "Health or public good", "Nice to have", "I do better work when I can picture who it helps."),
        ("docs", "A team that writes things down", "Nice to have", "Ask in interviews how decisions get recorded."),
        ("crunch", "Quarter-end crunch culture", "Avoid", "Listen for 'we work hard and play hard'.")):
    thing(b, at, "preference:" + pid, name=name, weight=weight, text=text)
SKILLS = {"sql": ("SQL", "Data", "Strong"), "cleaning": ("Data cleaning", "Data", "Strong"),
          "stats": ("Statistics", "Data", "Working"), "dashboards": ("Dashboards", "Data", "Strong"),
          "excel": ("Excel", "Tools", "Strong"), "tableau": ("Tableau", "Tools", "Working"),
          "python": ("Python", "Tools", "Working"), "powerbi": ("Power BI", "Tools", "Learning"),
          "dbt": ("dbt", "Tools", "Learning"), "r": ("R", "Tools", "Learning"),
          "labops": ("Lab operations", "Domain", "Strong"), "healthdata": ("Healthcare data", "Domain", "Working"),
          "process": ("Process improvement", "Domain", "Strong"), "audits": ("Quality audits", "Domain", "Working"),
          "experiments": ("Experiment design", "Domain", "Learning"),
          "training": ("Training others", "People", "Strong"), "stakeholders": ("Working with stakeholders", "People", "Working"),
          "facilitation": ("Facilitation", "People", "Working")}
for sid, (name, cat, level) in SKILLS.items():
    thing(b, at, "skill:" + sid, name=name, category=cat, level=level)
BULLETS = [
    ("turnaround", "role:analyst", "sql process labops healthdata",
     "Cut median specimen turnaround from 41 to 29 hours by tracing delays across courier, accessioning and bench steps"),
    ("dupes", "role:analyst", "sql cleaning audits",
     "Wrote the SQL checks that catch duplicate accession numbers before month-end reporting"),
    ("backlog", "role:analyst", "python cleaning",
     "Automated the weekly backlog report in Python, replacing a three-hour manual task"),
    ("dash", "project:dashboard", "tableau dashboards stakeholders",
     "Built the lab's turnaround dashboard in Tableau, used by 14 supervisors in the weekly operations review"),
    ("catalog", "role:coordinator", "cleaning excel healthdata",
     "Reconciled three clinics' test catalogs into one list of 412 orderable tests"),
    ("trained", "role:coordinator", "training labops",
     "Trained nine new coordinators on the specimen tracking system and wrote its quick-start guide"),
    ("routes", "project:routes", "excel process stats",
     "Audited six months of courier routes and rebalanced two, saving 11 driver-hours a week"),
    ("bench", "role:lab-assistant", "labops audits",
     "Handled more than 120 specimens a shift with no mislabel incidents in two years"),
    ("capstone", "education:cert", "stats python",
     "Capstone: modelled no-show risk for a clinic schedule with logistic regression (AUC 0.71)"),
    ("seeds", "project:seeds", "cleaning excel facilitation",
     "Catalogued 380 seed varieties with donor, year and germination notes so borrowers can search by season"),
    ("campaign", "interest:gm", "facilitation stakeholders",
     "Kept six players and three years of campaign notes consistent, one session a month"),
]
for aid, where, shows, text in BULLETS:
    thing(b, at, "achievement:" + aid, text=text)
    link(b, at, "achievement:" + aid, "at", where)
    for s in shows.split():
        link(b, at, "achievement:" + aid, "shows", "skill:" + s)
for iid, name, stage, frm, has, text in (
        ("seed-desk", "Seed library lending desk", "Spark", "interest:seedlib", "states links dates history",
         "Who borrowed which seeds, what came back at harvest, and which varieties are running low."),
        ("courier", "Courier exceptions log", "Spark", "role:analyst", "states sources dates history",
         "Late and missing specimen pickups, with the courier's account and the lab's side by side."),
        ("climbs", "Climbing project log", "Spark", "interest:bouldering", "dates amounts states",
         "Every problem I'm working on, attempts per session, and the day it finally goes.")):
    thing(b, at, "idea:" + iid, name=name, stage=stage, text=text)
    link(b, at, "idea:" + iid, "from", frm)
    for t in has.split():
        link(b, at, "idea:" + iid, "has", "trait:" + t)

# ---- day 2, PLANTED: she loads two old files together and they disagree about her last day as coordinator.
#      Both are held, and the date she already had stays.
add("02-old-files", "2026-09-13T09:00", "role:coordinator", "end", "2023-03-15", "resume-2023.docx", "observed")
add("02-old-files", "2026-09-13T09:00", "role:coordinator", "end", "2023-02-24", "hr-letter-scan.pdf", "observed")

# ---- the hunt. One line per posting: id, title, org, via, where, posted pay, must-haves, nice-to-haves, then its story.
#      A story step is (date, status) with optional extra facts; one batch per day, because a batch is one moment.
APPS = [
    ("tidewater", "Clinical data analyst", "Tidewater Health Analytics", "Referral", "Remote", "76000", "sql healthdata dashboards r", "python",
     [("09-14", "Saved"), ("09-15", "Applied"), ("09-22", "Screen"), ("09-30", "Interview"), ("10-09", "Rejected")]),
    ("larkspur", "Lab informatics analyst", "Larkspur Labs", "Company site", "Hybrid", "72000", "labops sql healthdata", "audits",
     [("09-14", "Saved"), ("09-16", "Applied"), ("09-24", "Screen"), ("10-02", "Interview"), ("10-16", "Offer"), ("11-25", "Withdrawn")]),
    ("quillfeather", "Claims data analyst", "Quillfeather Insurance", "Job board", "Remote", "81000", "sql stats dbt", "python",
     [("09-15", "Saved"), ("09-16", "Applied"), ("10-01", "No reply")]),
    ("bramble", "Supply chain analyst", "Bramble & Finch Grocers", "Job board", "On site", "64000", "excel process sql", "powerbi",
     [("09-15", "Saved"), ("09-17", "Applied"), ("09-29", "Rejected")]),
    ("northgate", "Operations analyst", "Northgate Transit", "Company site", "Hybrid", "", "sql dashboards process powerbi", "stakeholders",
     [("09-17", "Saved"), ("09-18", "Applied"), ("09-28", "Screen"), ("10-06", "Rejected")]),
    ("calder", "Quality data analyst", "Calder Diagnostics", "Recruiter", "Hybrid", "78000", "audits sql labops experiments", "tableau",
     [("09-21", "Saved"), ("09-22", "Applied"), ("09-29", "Screen"), ("10-08", "Interview"), ("10-27", "Rejected")]),
    ("juniper", "Product analyst", "Juniper Row Software", "Job board", "Remote", "92000", "sql experiments python", "dbt",
     [("09-21", "Saved"), ("09-23", "Applied"), ("10-08", "No reply")]),
    ("stonebridge", "Clinic operations analyst", "Stonebridge Clinics", "Referral", "Hybrid", "", "sql process healthdata dashboards", "training",
     [("09-28", "Saved"), ("09-29", "Applied"), ("10-07", "Screen"), ("10-20", "Interview"), ("11-10", "Offer"), ("11-24", "Accepted")]),
    ("wren", "Logistics analyst", "Wren Logistics", "Job board", "On site", "66000", "excel process stats", "sql",
     [("09-28", "Saved"), ("09-30", "Applied"), ("10-15", "No reply"), ("10-29", "Screen"), ("11-05", "Rejected")]),
    ("fennel", "Research data coordinator", "Fennel Biotech", "Company site", "Hybrid", "70000", "cleaning labops r", "stats",
     [("10-05", "Saved"), ("10-06", "Applied"), ("10-14", "Rejected")]),
    ("marlow", "Public health data analyst", "Marlow County Public Health", "Company site", "Hybrid", "69500", "sql stats healthdata", "tableau",
     [("10-05", "Saved"), ("10-07", "Applied"), ("10-21", "Screen"), ("11-04", "Interview")]),
    ("osprey", "Business intelligence analyst", "Osprey Energy Co-op", "Job board", "Remote", "83000", "powerbi sql dashboards", "dbt",
     [("10-12", "Saved"), ("10-13", "Applied"), ("10-28", "No reply")]),
    ("halcyon", "Scheduling analyst", "Halcyon Pediatrics", "Referral", "Hybrid", "71000", "excel stats healthdata powerbi", "python",
     [("10-12", "Saved"), ("10-14", "Applied"), ("10-22", "Screen"), ("11-03", "Interview"), ("11-17", "Rejected")]),
    ("copperline", "Fleet data analyst", "Copperline Freight", "Recruiter", "On site", "74000", "sql python dashboards", "process",
     [("10-19", "Saved"), ("10-20", "Withdrawn")]),
    ("saffron", "Audience insights analyst", "Saffron Street Media", "Job board", "Remote", "79000", "sql experiments tableau", "r",
     [("10-19", "Saved"), ("10-21", "Applied"), ("11-05", "No reply")]),
    ("brightwater", "Practice analytics lead", "Brightwater Dental Group", "Recruiter", "Hybrid", "88000", "sql dashboards stakeholders training", "powerbi",
     [("11-02", "Saved"), ("11-03", "Applied"), ("11-12", "Screen")]),
    ("alder", "Healthcare analytics consultant", "Alder & Ash Consulting", "Company site", "Remote", "", "sql healthdata stakeholders dbt", "tableau",
     [("11-09", "Saved"), ("11-10", "Applied")]),
    ("thistledown", "Inventory analyst", "Thistledown Outfitters", "Job board", "Hybrid", "67000", "excel sql process", "",
     [("11-16", "Saved"), ("11-18", "Applied")]),
    ("pinecrest", "Senior lab operations analyst", "Pinecrest Health", "Referral", "Hybrid", "", "sql labops process training", "tableau",
     [("11-19", "Saved")]),
]
NOTES = {"larkspur-10-02": "Panel of three. They asked how the turnaround number was measured; bring the dashboard.",
         "marlow-11-04": "Take-home on vaccination data, due in a week. They write everything down: good sign.",
         "stonebridge-11-10": "Offer call. 77,000, hybrid, start in January. Asked for a week to think.",
         "brightwater-11-12": "Recruiter screen. The role is half people management; ask what the team looks like."}
days = {}
for aid, title, org, via, where, pay, must, nice, story in APPS:
    ent = "application:" + aid
    for i, (d, status) in enumerate(story):
        ev = days.setdefault(d, [])
        if i == 0:
            ev.append(("thing", ent, dict(title=title, org=org, via=via, remote=where, status=status, **({"pay": pay} if pay else {}))))
            ev += [("link", ent, k, "skill:" + s) for k, ss in (("must", must), ("nice", nice)) for s in ss.split()]
        else:
            if status == "Applied":
                ev.append(("fact", ent, "applied_on", "2026-" + d))
            ev.append(("fact", ent, "status", status))
            if status in ("Screen", "Interview", "Offer"):
                eid = "event:%s-%s" % (aid, d)
                ev.append(("thing", eid, dict(event_type={"Screen": "Screen call", "Interview": "Interview", "Offer": "Offer call"}[status],
                                              when="2026-" + d, note=NOTES.get(eid[6:], "%s with %s" % (status, org)))))
                ev.append(("link", eid, "about", ent))
# offers arrive with their pay; she accepts Stonebridge once it's on record
days["10-16"].append(("fact", "application:larkspur", "pay", "70500"))
days["11-10"].append(("fact", "application:stonebridge", "pay", "77000"))
PLANTED = {   # day -> rows the gate must hold
    "11-20": [("application:pinecrest", "status", "Interview", "tracker-import.xlsx")],          # skips a step: no rule allows it
    "10-22": [("application:saffron", "status", "Phone screen", "jobboard-export.csv")],         # not a status this dossier knows
    "11-21": [("application:pinecrest", "status", "Applied", ME)],                               # applied, but no date recorded
    "11-23": [("application:thistledown", "status", "No reply", ME)],                            # five days in is too soon
    "11-12": [("application:stonebridge", "status", "Accepted", "tracker-import.xlsx"),          # a stale import clears the pay,
              ("application:stonebridge", "pay", "", "tracker-import.xlsx")],                     # so accepting has nothing to stand on
}
for d, extra in PLANTED.items():
    days.setdefault(d, [])
for n, d in enumerate(sorted(days), start=3):
    b, at = "%02d-%s" % (n, d), "2026-%sT18:00" % d
    for ev in days[d]:
        if ev[0] == "thing":
            thing(b, at, ev[1], **ev[2])
        elif ev[0] == "link":
            link(b, at, *ev[1:])
        else:
            add(b, at, *ev[1:])
    for ent, attr, value, source in PLANTED.get(d, []):
        add(b, at, ent, attr, value, source)

# ---- the optional layer: an AI helper read the dossier and drafted. Everything it wrote is inferred, so it stays proposed.
b, at = "90-ai", "2026-11-26T20:00"
add(b, at, "person:me", "summary", "Results-driven analytics professional with a passion for leveraging data to drive synergy.", AI, "inferred")
thing(b, at, "achievement:ai-oncall", AI, "inferred", text="Led cross-functional data initiatives across the enterprise")
link(b, at, "achievement:ai-oncall", "at", "role:analyst", AI, "inferred")
link(b, at, "achievement:ai-oncall", "shows", "skill:powerbi", AI, "inferred")
thing(b, at, "idea:ledger", AI, "inferred", name="Campaign session ledger", stage="Spark",
      text="Session notes, who was there, and loose threads, modelled on Campaign Studio.")
link(b, at, "idea:ledger", "from", "interest:gm", AI, "inferred")
for t in ("dates", "links", "history"):
    link(b, at, "idea:ledger", "has", "trait:" + t, AI, "inferred")

with open(os.path.join(HERE, "rows.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
with open(os.path.join(HERE, "app.csv"), "w", newline="", encoding="utf-8") as f:
    f.write("key,value\ntitle,Tamsin Okoro's dossier\nsubtitle,\"An invented person and an invented job hunt, to show what a "
            "dossier holds: every value sourced, every change kept\"\ntoday,2026-11-27\n")
print(len(rows), "rows")
