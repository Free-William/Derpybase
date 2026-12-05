# Deskline: an IT service management app (ServiceNow-style) on DERPYBase

## What I built
One offline page (`out/app.html`, no network) for an invented company, Alder & Finch Logistics. Screens: service desk home (KPIs, open-incident trend over recorded time, needs-attention list), Incidents, Service requests, Changes, Problems, Knowledge base, Configuration items (CMDB), Held changes, Audit trail, Rules & dictionary. Each record opens in a drawer with editable fields, workflow buttons, work notes and history. Also: priority computed from impact and urgency, SLA clocks (paused on hold), approvals, change windows, problem-incident links, CI open-ticket counts, saved views, search, sort, new-record forms, acting-as switcher, time-travel slider, dark mode.

## How DERPYBase was used
I used it for the whole data and rules layer and wrote no data layer of my own. The engine files in `engine/` are unmodified copies of the finance-close ones (kernel, rowapp.py, rowcore.js, expr.js), and the pack in `pack/` is the app's logic:
- `dictionary.csv` (45 terms) is the gate: unknown attributes are refused; blank values, codes outside their domain and conflicts are held.
- `rules.csv` (about 75 rows) holds the workflows: paths for legal status moves per record kind, guards for the conditions (assign before starting, resolution code and notes, P1 needs a problem link, approver is a manager and not the requester, Tier 1 changes need the change manager, change window and back-out plan, known errors need a root cause and workaround, a second reviewer for articles, no retiring a CI with open tickets, assignee must be in the group, no employees as assignees).
- `computed.csv` has priority, SLA state, age, open flags, CI and name lookups, linked-incident counts, CI ticket counts. `views.csv` has the 24 saved views. `app.csv` holds SLA hours.
- `make_pack.py` generates all of that plus `rows.csv` (1,773 rows, 13 recorded moments, 26 incidents, 12 requests, 8 changes, 4 problems, 6 articles, 16 CIs, 19 people) including 19 planted bad changes the gate holds (34 held rows with cascades).
- App code (`src/app.js`, `src/page.html`) only draws screens and builds change rows: next-state buttons come from rules.csv, stamps (resolved_at, closed_by, approved_by), record numbering, form wiring.
Where it got in the way: (1) A ruled attribute's first value on an existing record is not gated, so every gated field is written blank at creation. (2) Path rules are matched by attribute, not kind, so shared status names needed a kind condition in every guard. (3) `me()` is blank at build, so rules use stamped fields (closed_by, approved_by) instead. (4) A held change re-rendered the form, wiping typed input, so I keep the drawer on a hold. I did not change the engine.

## Run it
```
cd app
python3 pack/make_pack.py   # regenerate the CSV pack (optional)
python3 build.py            # -> out/app.html (open it in a browser)
node test.js                # rebuilds, then 93 Playwright checks
```
Result of the last run: 93 passed, 0 failed.

## Time
About 11 minutes of shell-clock time from first command to passing tests (reading DERPYBase, pack generation, UI, tests, debugging).

## What I'd add next
Email-style notifications and an inbox, SLA calendars (business hours) and pause rules, a service catalog with request variables, change calendar and conflict detection, incident-to-KB suggestions, problem task lists, CSV import and export of tickets through the gate, role-based visibility (internal notes hidden from callers), reports and dashboards per team, and friendlier names in the history panel.
