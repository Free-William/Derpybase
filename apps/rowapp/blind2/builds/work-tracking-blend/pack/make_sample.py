"""Sample data only (not app code): an invented team at an invented company, Lumenfield Labs, building an invented
product, Tidewater. Every person and company is made up. Plants bad changes (PLANTED) the gate must hold."""
import csv
import datetime as dt
import os

rows, cur = [], {}
clock = [dt.datetime(2026, 11, 9, 9, 0)]
n = [0]


def batch(source, origin, triples, at=None, nobase=False):
    """One batch = one source's change at one recorded moment. Person rows name the value they replace (base)."""
    if at:
        clock[0] = max(clock[0] + dt.timedelta(minutes=1), dt.datetime.fromisoformat(at))
    else:
        clock[0] += dt.timedelta(minutes=37)
    n[0] += 1
    t = clock[0].strftime("%Y-%m-%dT%H:%M")
    for ent, attr, val in triples:
        base = "" if nobase or (ent, attr) not in cur else (cur[(ent, attr)] or "(blank)")
        rows.append(["b%03d" % n[0], t, ent, attr, val, source, origin, "", base])
        if not nobase:
            cur[(ent, attr)] = val


def edge(frm, kind, to):
    eid = "edge:%s:%s" % (frm.split(":")[1], kind)
    return [(eid, "from", frm), (eid, "kind", kind), (eid, "to", to), (eid, "rule", kind)]


PEOPLE = [("rosa", "Rosa Lindqvist", "Product owner"), ("kofi", "Kofi Mensah", "Engineering manager"),
          ("priya", "Priya Raman", "Engineer"), ("jonah", "Jonah Wexler", "Engineer"),
          ("mei", "Mei Tanaka", "Engineer"), ("lucas", "Lucas Ferreira", "QA engineer"),
          ("ana", "Ana Sokolova", "Designer")]
NAME = {p: nm for p, nm, _ in PEOPLE}
src = lambda p: "%s (web)" % NAME[p]
batch("HR directory", "observed", [t for p, nm, r in PEOPLE for t in (
    ("person:" + p, "kind", "person"), ("person:" + p, "name", nm), ("person:" + p, "role", r),
    ("person:" + p, "email", p + "@lumenfield.example"))], at="2026-11-09T08:00")
batch(src("kofi"), "supplied", [("project:TWR", "kind", "project"), ("project:TWR", "name", "Tidewater"),
                                ("project:TWR", "key", "TWR"), ("project:TWR", "lead", "person:kofi")])
SPRINTS = [("s22", "TWR Sprint 22", "2026-11-09", "2026-11-20", "Offline drafts for field notes"),
           ("s23", "TWR Sprint 23", "2026-11-23", "2026-12-04", "Invoices v2 and faster sync"),
           ("s24", "TWR Sprint 24", "2026-12-07", "2026-12-18", "Team workspaces beta")]
for sid, nm, a, b, g in SPRINTS:
    e = "sprint:" + sid
    batch(src("rosa"), "supplied", [(e, "kind", "sprint"), (e, "name", nm), (e, "status", "Planned"), (e, "start", a),
                                    (e, "end", b), (e, "goal", g)] + edge(e, "sprint_of", "project:TWR"))

# key, summary, type, priority, component, points, assignee, reporter, sprint, epic, due, labels, plan
I = [
    (100, "Offline and sync", "Epic", "High", "Mobile app", "", "kofi", "rosa", "", "", "", "roadmap", "todo"),
    (101, "Invoices v2", "Epic", "High", "Billing", "", "kofi", "rosa", "", "", "", "roadmap", "todo"),
    (102, "Save field note drafts while offline", "Story", "High", "Mobile app", "8", "priya", "rosa", "s22", 100, "2026-11-20", "offline", "done-signed"),
    (103, "Conflict banner when a draft changed on another device", "Story", "Medium", "Mobile app", "5", "mei", "rosa", "s22", 100, "2026-11-20", "offline", "done-signed"),
    (104, "Retry queue drops items after app restart", "Bug", "Highest", "Mobile app", "3", "jonah", "lucas", "s22", 100, "2026-11-18", "offline;crash", "done-signed"),
    (105, "Empty-state illustration for drafts", "Task", "Low", "Design system", "2", "ana", "rosa", "s22", "", "2026-11-19", "", "done"),
    (106, "Sync endpoint returns 500 on empty batch", "Bug", "High", "API", "2", "jonah", "lucas", "s22", 100, "2026-11-17", "sync", "done-signed"),
    (107, "Measure sync payload sizes", "Task", "Medium", "Infrastructure", "1", "priya", "kofi", "s22", 100, "", "", "done"),
    (110, "Line items editor for invoices", "Story", "High", "Billing", "8", "priya", "rosa", "s23", 101, "2026-12-03", "invoices", "done-signed"),
    (111, "Tax rounding is off by one cent on some totals", "Bug", "Highest", "Billing", "3", "jonah", "lucas", "s23", 101, "2026-12-02", "invoices;money", "done-changed"),
    (112, "PDF export of an invoice", "Story", "Medium", "Billing", "5", "mei", "rosa", "s23", 101, "2026-12-04", "invoices", "review"),
    (113, "Delta sync: only send changed fields", "Story", "High", "API", "8", "jonah", "kofi", "s23", 100, "2026-12-04", "sync;perf", "review"),
    (114, "Invoice status badge colours", "Task", "Low", "Design system", "1", "ana", "rosa", "s23", 101, "2026-12-01", "", "done"),
    (115, "Background sync on Android 15", "Story", "Medium", "Mobile app", "5", "mei", "kofi", "s23", 100, "2026-12-03", "android", "progress"),
    (116, "Currency picker loses selection on rotate", "Bug", "Medium", "Mobile app", "2", "priya", "lucas", "s23", 101, "2026-12-02", "android", "progress"),
    (117, "Rate-limit the sync endpoint per device", "Task", "Medium", "Infrastructure", "3", "jonah", "kofi", "s23", 100, "2026-12-04", "sync", "progress"),
    (118, "Email an invoice to the customer", "Story", "High", "Billing", "5", "", "rosa", "s23", 101, "2026-12-04", "invoices", "todo"),
    (119, "Audit log entry for invoice edits", "Story", "Medium", "API", "", "", "rosa", "s23", 101, "", "invoices", "todo"),
    (120, "Reviewer can approve their own invoice draft", "Bug", "High", "Billing", "2", "mei", "lucas", "s23", 101, "2026-12-03", "permissions", "review"),
    (130, "Workspace switcher in the header", "Story", "High", "Web app", "5", "", "rosa", "s24", "", "2026-12-16", "workspaces", "todo"),
    (131, "Invite teammates by email", "Story", "High", "Web app", "8", "", "rosa", "s24", "", "2026-12-18", "workspaces", "todo"),
    (132, "Workspace data model and migration", "Task", "High", "API", "5", "jonah", "kofi", "s24", "", "2026-12-11", "workspaces", "todo"),
    (133, "Workspace icon set", "Task", "Low", "Design system", "2", "ana", "rosa", "s24", "", "", "workspaces", "todo"),
    (140, "Dark mode for the web app", "Story", "Low", "Web app", "", "", "ana", "", "", "", "theme", "todo"),
    (141, "Upgrade database driver", "Task", "Medium", "Infrastructure", "3", "", "kofi", "", "", "", "tech-debt", "todo"),
    (142, "Search across invoices and notes", "Story", "Medium", "Web app", "", "", "rosa", "", "", "", "", "todo"),
]
DESC = "Acceptance: works on the latest two app versions; covered by tests; copy reviewed by design."
REVIEWER = {"priya": "jonah", "jonah": "mei", "mei": "priya", "ana": "lucas", "kofi": "jonah"}
def create(first):
  for k_, s, ty, pr, comp, pts, asg, rep, sp, ep, due, lab, plan in I:
    if (sp == "s22" or ty == "Epic") != first:
        continue
    e = "issue:TWR-%d" % k_
    t = [(e, "kind", "issue"), (e, "key", "TWR-%d" % k_), (e, "name", s), (e, "issue_type", ty), (e, "status", "To Do"),
         (e, "priority", pr), (e, "component", comp), (e, "points", pts), (e, "reporter", "person:" + rep),
         (e, "assignee", "person:" + asg if asg else ""), (e, "description", DESC if ty != "Epic" else "Theme for the quarter."),
         (e, "labels", lab), (e, "due", due), (e, "reviewer", ""), (e, "signed_off_by", ""), (e, "resolution_note", "")] + edge(e, "in_project", "project:TWR")
    if sp:
        t += edge(e, "in_sprint", "sprint:" + sp)
    if ep:
        t += [("edge:TWR-%d:child_of" % k_, "from", e), ("edge:TWR-%d:child_of" % k_, "kind", "child_of"),
              ("edge:TWR-%d:child_of" % k_, "to", "issue:TWR-%d" % ep), ("edge:TWR-%d:child_of" % k_, "rule", "child_of")]
    batch(src(rep), "supplied", t, at="2026-11-09T10:00" if sp == "s22" or ty == "Epic" else "2026-11-19T10:00")


def move(k_, to, who, extra=(), at=None):
    e = "issue:TWR-%d" % k_
    batch(src(who), "supplied", [(e, a, v) for a, v in extra] + [(e, "status", to)], at=at)


def work(k_, asg, plan, day):
    if plan == "todo":
        return
    move(k_, "In Progress", asg, at=day + "T09:30")
    if plan == "progress":
        return
    move(k_, "In Review", asg, [("reviewer", "person:" + REVIEWER[asg])])
    if plan == "review":
        return
    move(k_, "Done", REVIEWER[asg])


create(True)
batch(src("rosa"), "supplied", [("sprint:s22", "status", "Active")], at="2026-11-09T11:00")
for k_, s, ty, pr, comp, pts, asg, rep, sp, ep, due, lab, plan in I:
    if sp == "s22":
        work(k_, asg, plan, "2026-11-1%d" % (k_ % 7))
for k_ in (102, 103, 104, 106):
    batch(src("rosa"), "supplied", [("issue:TWR-%d" % k_, "signed_off_by", "person:rosa")], at="2026-11-20T15:00")
batch(src("rosa"), "supplied", [("sprint:s22", "status", "Closed")], at="2026-11-20T17:00")
create(False)
batch(src("rosa"), "supplied", [("sprint:s23", "status", "Active")], at="2026-11-23T09:00")
for k_, s, ty, pr, comp, pts, asg, rep, sp, ep, due, lab, plan in I:
    if sp == "s23":
        work(k_, asg, plan.replace("-signed", "").replace("-changed", ""), "2026-11-%d" % (24 + k_ % 5))
batch(src("rosa"), "supplied", [("issue:TWR-110", "signed_off_by", "person:rosa"),
                                ("issue:TWR-111", "signed_off_by", "person:rosa")], at="2026-12-02T16:00")
# changed after sign-off: the fix for TWR-111 was widened after Rosa accepted it (visible beside what was signed)
batch(src("jonah"), "supplied", [("issue:TWR-111", "points", "5"),
                                 ("issue:TWR-111", "description", DESC + " Also rounds per line, not per invoice.")],
      at="2026-12-03T11:20")
batch(src("kofi"), "supplied", [("issue:TWR-130", "assignee", "person:priya"), ("issue:TWR-131", "assignee", "person:mei")],
      at="2026-12-03T13:00")

# automation: triage-bot suggests (inferred, so proposed until a person accepts)
batch("triage-bot", "inferred", [("issue:TWR-140", "points", "3"), ("issue:TWR-142", "component", "API")],
      at="2026-12-03T14:00")
# imports from the helpdesk: new bugs reported by customers
for k_, s, pr, comp in [(150, "Invoice PDF shows wrong logo for some customers", "High", "Billing"),
                        (151, "App freezes when opening a large note", "Medium", "Mobile app"),
                        (152, "Payment link expired too early", "P1", "Billing"),        # PLANTED: unknown priority
                        (153, "Totals missing on printed invoice", "Medium", "Payments"),  # PLANTED: unknown component
                        (154, "", "Low", "Web app")]:                                    # PLANTED: blank summary
    e = "issue:TWR-%d" % k_
    batch("Helpdesk import", "observed", [(e, "kind", "issue"), (e, "key", "TWR-%d" % k_), (e, "name", s),
                                          (e, "issue_type", "Bug"), (e, "status", "To Do"), (e, "priority", pr),
                                          (e, "component", comp), (e, "reporter", "person:lucas")]
          + edge(e, "in_project", "project:TWR"), at="2026-12-03T15:00")
# PLANTED conflicts: a later source disagrees with what a person set, without having seen it
batch("Helpdesk import", "observed", [("issue:TWR-116", "priority", "Highest")], at="2026-12-04T08:00", nobase=True)
batch("Git sync", "observed", [("issue:TWR-113", "status", "Done")], at="2026-12-04T08:10", nobase=True)
# PLANTED rule breaks by people
move(119, "Done", "mei", at="2026-12-04T08:30")                                         # no path To Do -> Done
batch(src("priya"), "supplied", [("issue:TWR-141", "points", "21")], at="2026-12-04T08:40")  # over max estimate
batch(src("lucas"), "supplied", [("issue:TWR-112", "signed_off_by", "person:lucas")], at="2026-12-04T08:50")  # not PO, not done
# comments
for i, (k_, who, body) in enumerate([(111, "lucas", "Reproduced with a 3-line invoice at 7.25% tax."),
                                     (111, "jonah", "Fixed by rounding each line half-even before summing."),
                                     (113, "mei", "Looks good; one question about the version vector."),
                                     (115, "kofi", "Android 15 changed the job scheduler limits; see the spike notes.")]):
    e = "comment:c%d" % (i + 1)
    batch(src(who), "supplied", [(e, "kind", "comment"), (e, "body", body), (e, "name", NAME[who])]
          + [("edge:c%d:on" % (i + 1), "from", e), ("edge:c%d:on" % (i + 1), "kind", "on"),
             ("edge:c%d:on" % (i + 1), "to", "issue:TWR-%d" % k_), ("edge:c%d:on" % (i + 1), "rule", "on")],
          at="2026-12-0%dT1%d:00" % (2 + i % 2, i))
rows.sort(key=lambda r: (r[1], r[0]))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rows.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from", "base"])
    w.writerows(rows)
print(len(rows), "rows")
