# SPDX-License-Identifier: Apache-2.0
"""Sample data only (not part of the app): writes rows.csv for an invented team, seeded so every run is identical.
Three weeks of daily batches, with four planted changes the gate must hold (see PLANTED below)."""
import csv
import datetime as dt
import random

rnd = random.Random(7)
PEOPLE = [("ana", "Ana Ruiz", "engineer"), ("bo", "Bo Lindqvist", "engineer"), ("chen", "Chen Wei", "engineer"),
          ("dee", "Deepa Nair", "designer"), ("eli", "Eli Okafor", "QA"), ("fran", "Fran Moretti", "product owner")]
EPICS = [("E1", "Self-serve sign-up"), ("E2", "Billing v2"), ("E3", "Faster search")]
WORDS = {"E1": ["Email verification", "Sign-up form validation", "Welcome tour", "Password rules", "SSO button",
                "Invite teammates", "Onboarding checklist", "Rate-limit sign-ups", "Sign-up analytics"],
         "E2": ["Proration on plan change", "Invoice PDF", "Card update flow", "Tax by region", "Dunning emails",
                "Refund endpoint", "Billing history page", "Usage meter", "Coupon codes", "Currency display"],
         "E3": ["Search index rebuild", "Typo tolerance", "Result ranking", "Search filters UI", "Query latency alarm",
                "Recent searches", "Highlight matches", "Search API pagination", "Empty-state copy"]}
TYPES = ["Story", "Story", "Story", "Task", "Bug", "Spike"]
COMP = {"E1": "Web", "E2": "API", "E3": "Data"}
rows = []


def add(batch, at, ent, attr, value, source, origin="observed"):
    rows.append([batch, at, ent, attr, value, source, origin, ""])


def edge(batch, at, eid, frm, kind, to, source):
    for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + source)):
        add(batch, at, eid, a, v, source)


days = [dt.date(2026, 11, 2) + dt.timedelta(d) for d in range(23)]
days = [d for d in days if d.weekday() < 5]
b0, t0 = "01-import", "2026-11-02T08:00"
src = "jira-export-2026-11-02.csv"
for pid, name, role in PEOPLE:
    add(b0, t0, "person:" + pid, "kind", "person", src)
    add(b0, t0, "person:" + pid, "name", name, src)
    add(b0, t0, "person:" + pid, "role", role, src)
for sid, start, end, goal in (("S1", "2026-11-02", "2026-11-13", "Sign-up end to end"),
                              ("S2", "2026-11-16", "2026-11-27", "Billing v2 in beta, search under 200 ms")):
    for a, v in (("kind", "sprint"), ("name", "Sprint " + sid[1]), ("start", start), ("end", end), ("goal", goal)):
        add(b0, t0, "sprint:" + sid, a, v, src)
for eid, title in EPICS:
    for a, v in (("kind", "epic"), ("title", title), ("status", "In progress")):
        add(b0, t0, "epic:" + eid, a, v, src)
issues, n = {}, 100
devs = ["ana", "bo", "chen", "dee", "eli"]
for eid, _ in EPICS:
    for i, title in enumerate(WORDS[eid]):
        n += 1
        key = "issue:LAN-%d" % n
        sprint = "S1" if eid == "E1" or (eid == "E3" and i < 3) else ("S2" if i < 7 else None)
        it = {"status": "To do" if sprint == "S1" else "Backlog", "assignee": "", "reviewer": "", "sprint": sprint,
              "points": rnd.choice([1, 2, 3, 5, 8]), "created": "2026-10-%02d" % rnd.randint(12, 30)}
        issues[key] = it
        for a, v in (("kind", "issue"), ("title", title), ("type", rnd.choice(TYPES)), ("status", it["status"]),
                     ("priority", rnd.choice(["Highest", "High", "Medium", "Medium", "Low"])),
                     ("points", str(it["points"])), ("reporter", "person:" + rnd.choice(["fran", "eli", "dee"])),
                     ("created", it["created"]), ("assignee", ""), ("reviewer", ""), ("started", ""), ("resolved", ""),
                     ("due", "2026-11-%02d" % rnd.randint(12, 27) if sprint else ""),
                     ("component", COMP[eid] if rnd.random() < 0.7 else "")):
            add(b0, t0, key, a, v, src)
        edge(b0, t0, "edge:%s:epic" % key, key, "in_epic", "epic:" + eid, src)
        if sprint:
            edge(b0, t0, "edge:%s:sprint" % key, key, "in_sprint", "sprint:" + sprint, src)

PLANTED = {  # day index -> (kind of bad change)
    4: "skip",        # To do straight to Done: no rule allows it
    7: "badcode",     # priority 'Urgent!!' is outside the declared domain
    11: "selfreview", # into review with the assignee as reviewer
    13: "noresolved", # Done without a resolved date
}
for di, day in enumerate(days[1:], start=1):
    b, at = "%02d-standup-%s" % (di + 1, day.isoformat()), day.isoformat() + "T09:30"
    s = "standup %s" % day.isoformat()
    if day == dt.date(2026, 11, 16):   # sprint planning, its own batch before standup: S1 carry-over, S2 starts
        pb, pat = "%02d-planning-%s" % (di + 1, day.isoformat()), day.isoformat() + "T08:30"
        for key, it in issues.items():
            if it["sprint"] == "S1" and it["status"] != "Done":
                it["sprint"] = "S2"
                add(pb, pat, "edge:%s:sprint" % key, "to", "sprint:S2", "sprint planning")
            if it["sprint"] == "S2" and it["status"] == "Backlog":
                it["status"] = "To do"
                add(pb, pat, key, "status", "To do", "sprint planning")
    current = "S1" if day < dt.date(2026, 11, 16) else "S2"
    live = [k for k, it in issues.items() if it["sprint"] == current and it["status"] != "Done"]
    rnd.shuffle(live)
    for key in live[:rnd.randint(3, 5)]:
        it = issues[key]
        if it["status"] == "To do":
            if not it["assignee"]:
                it["assignee"] = rnd.choice(devs)
                add(b, at, key, "assignee", "person:" + it["assignee"], s)
            it["status"] = "In progress"
            add(b, at, key, "status", "In progress", s)
            add(b, at, key, "started", day.isoformat(), s)
        elif it["status"] == "In progress":
            it["reviewer"] = rnd.choice([d for d in devs if d != it["assignee"]])
            add(b, at, key, "reviewer", "person:" + it["reviewer"], s)
            it["status"] = "In review"
            add(b, at, key, "status", "In review", s)
        elif it["status"] == "In review":
            it["status"] = "Done"
            add(b, at, key, "status", "Done", s)
            add(b, at, key, "resolved", day.isoformat(), s)
    kind = PLANTED.get(di)
    pool = [k for k, it in issues.items() if it["sprint"] == current]
    if kind == "skip":
        key = next(k for k in pool if issues[k]["status"] == "To do")
        add(b, at, key, "status", "Done", s)
        add(b, at, key, "resolved", day.isoformat(), s)
    elif kind == "badcode":
        add(b, at, pool[0], "priority", "Urgent!!", "email from a customer")
    elif kind == "selfreview":
        key = next(k for k in pool if issues[k]["status"] == "In progress")
        add(b, at, key, "reviewer", "person:" + issues[key]["assignee"], s)
        add(b, at, key, "status", "In review", s)
    elif kind == "noresolved":
        key = next(k for k in pool if issues[k]["status"] == "In review")
        add(b, at, key, "status", "Done", s)
    if di % 3 == 0:   # the triage bot guesses components for untriaged issues: inferred, so it stays proposed
        for key in [k for k in issues if not any(r[2] == k and r[3] == "component" and r[4] for r in rows)][:2]:
            add(b, at, key, "component", rnd.choice(["Web", "API", "Data", "Infra"]), "triage-bot", "inferred")

with open("rows.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
    w.writerows(rows)
print(len(rows), "rows")
