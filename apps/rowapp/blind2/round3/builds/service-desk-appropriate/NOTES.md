# Deskline ITSM (ServiceNow-style IT service management)

## What I built
One offline page (`out/app.html`, about 310 KB, no network) for an invented company, Quillbridge Logistics:
dashboard (open/P1/SLA-breached/unassigned KPIs, open-incident trend from recorded time, workload by group),
incidents (saved views, search, sort, new-incident form, ticket drawer with transitions, work notes, history),
service requests (approval limit), changes (risk, approval, scheduling, change freeze), CMDB (health derived from linked
incidents), knowledge base, exceptions/holds, audit trail, rules and dictionary, time travel, dark mode, "acting as" user.
Sample data: 35 incidents, 12 requests, 7 changes, 16 CIs, 16 people, 8 KB articles, with 10 planted bad changes the gate holds.

## How DERPYBase was used (where appropriate)
Used: the row engine (`engine/`, copied from derpybase/finance-close: rowapp.py, derpybase_mini.py, rowcore.js, expr.js)
and the finance-close build/test pattern. All business rules are CSV rows in `pack/`: `dictionary.csv` (typed fields and
allowed codes), `rules.csv` (workflow paths plus guards: assign before start, hold reason, resolution notes, P1 needs root
cause, no self-approval, High risk needs a Change Manager, change freeze when the CI has a live P1, request over the
approval limit needs an approver), `computed.csv` (priority from impact+urgency, SLA hours and breach, CI health, change
freeze flag), `views.csv` (saved incident views), `app.csv` (SLA targets, approval limit). Every page action goes through the
same gate, so holds, history, replace-and-archive and time travel come for free. Engine unchanged.
Not used: the finance screens. `app/page.html` and `app/app.js` are new ITSM UI code (layout, forms, ticket numbering, which
fields each ticket kind shows). Transition buttons are derived from rules.csv, not hard coded.

## Run
- Build: `python3 build.py` (runs `pack/` through the engine, writes `out/app.html` and `out/computed.json`). Open `out/app.html`.
- Regenerate sample data: `cd pack && python3 make_sample.py` (seeded, deterministic).
- Tests: `node test.js` (rebuilds first). Result: 73 checks passed, 0 failed. Covers dashboard parity with the store,
  Python/browser agreement on all computed values, saved views, the P1 lifecycle with each hold, new incident, requests,
  change approval and freeze, time travel, persistence across reload, audit, no page errors.

## Time
About 15 minutes of build and test (the 7-minute timer I started was late, after reading the kernel).

## Next
Assignment rules and on-call, SLA pause reasons and escalation steps, problem records linked to incidents, approvals as
their own records (multi-approver CAB), catalog forms per item, email/notification rows, CSV import UI, real
business-hours calendar for SLA, per-user queue views (needs real roles instead of the acting-as switch).
