# Beacon Service Desk: notes

## What I built
An offline IT service management app (ServiceNow-style) for an invented company, Quillfeather Logistics, on the finance-close row engine.
One generated page (`out/app.html`, no network). Screens: dashboard (KPIs, incident trend over recorded time, workload, CI health), incidents,
service requests, change management (CAB), CMDB, knowledge, exceptions and conflicts, audit trail, rules and dictionary. Sample data: 17 people,
15 configuration items, 26 incidents, 9 requests, 8 changes, 6 articles, 8 comments, in 14 recorded moments, with planted bad input.

Business rules are pack rows, not code: priority matrix and SLA (computed.csv, targets in app.csv), incident, request and change workflows
(rules.csv: start states, paths, guards such as "the resolver cannot close it", "P1 needs a root cause", "nobody approves their own request or
change", "over the limit needs a manager", "high risk needs a second approval", "cannot implement before the window opens"), saved views (views.csv),
allowed lists and blank meanings (dictionary.csv).

## The four guarantees
1. Conflicts: a second source disagreeing with a stored value is held as HOLD-CONFLICT (build and page). Shown with both sides in Exceptions;
   a person keeps or accepts; the decision is recorded. Workflow fields are declared `on_conflict=update` in the dictionary; everything else holds.
2. Lists: values outside a declared list, in seed or typed, are held with a reason (HOLD-UNKNOWN-CODE, HOLD-BLANK) and not stored.
3. Provenance: every row has source, origin and learned_at (shown in each record's details and history).
4. Time: the "View as of" slider replays the store; changes after sign-off (closed incident, approved change) show "as signed" beside "now".

## Run
    cd app
    python3 build.py        # builds out/app.html (open it in a browser)
    node test.js            # builds, then 217 Playwright checks (original 92 + change tickets T1-T13); all pass

## Time
About 40 minutes.

## Known limits and next
- A held record is held whole (its other fields wait), as in the template; a "release after fixing the code" action is not built.
- SLA clocks ignore On hold time and business hours; "today" is fixed in app.csv (2026-12-03T17:00) so the demo is stable.
- Next: problem records and major-incident linking, notifications, catalog forms per item, release of held codes after a dictionary change,
  role-based edit permissions on the page (today the rules govern workflow, not who may open a form), attachment handling, CSV import screen.
