# Ridgeback GRC

An offline governance, risk and compliance app in the style of RSA Archer, built on DERPYBase. The invented company
is Calder & Wren Freight. All people, companies and data are made up.

## What it does
- **Risk register**: likelihood x impact scoring (inherent and residual), ratings and risk appetite set in `pack/app.csv`,
  treatment (Mitigate/Accept/Transfer/Avoid), the workflow Identified > Assessed > Treatment planned > Monitored/Accepted > Closed,
  overdue reviews, saved views from `views.csv`, search, and new risks.
- **Dashboard**: KPIs, a 5x5 heat map (inherent or residual; click a cell to drill into the register), compliance coverage
  by framework, and a "needs attention" feed.
- **Control library**: effectiveness worked out from tests and open issues (Effective / Ineffective / Not tested), links to risks and requirements.
- **Control testing**: Planned > In progress > Completed > Reviewed. The tester must be independent of the control owner, a failed
  test has to raise an issue, a test with exceptions can't pass, and only an audit manager who isn't the tester signs off.
- **Issues & findings**: Open > Remediating > Validation > Closed. Remediation needs an owner, a plan and a due date; validation needs evidence;
  only internal audit, and not the issue owner, can close an issue.
- **Policies**: Draft > In review > Approved (Chief compliance officer only, not the author, and a review date is required) > Retired.
  Revising a policy bumps its version. Staff acknowledge a policy, and each acknowledgement is stored as a link.
- **Compliance**: requirements from three invented-scope frameworks, each mapped to controls. Coverage is Compliant, Untested, Deficient or Gap.
- **Risk acceptance**: needs an Accept treatment and a written rationale. The owner can't accept their own risk, and a High inherent risk needs the CRO.
  A risk can't be Monitored while it relies on an ineffective control, while it has no active control under Mitigate, or while it is above appetite.
- **DERPYBase features**: every change goes through one gate (dictionary types and codes, then rules.csv paths and guards). Changes that fail
  are held, with the reason shown in Exceptions & holds and on the record. Each value carries its source, origin and approval, and each record keeps
  its full history. There is a time-travel slider ("What we knew on"). An AI-drafted value stays "proposed" until a person accepts it. Page changes
  persist in localStorage and are replayed through the gate on load, and they can be exported as rows.csv lines.
  The "Acting as" switcher lets you try the segregation-of-duties rules.

## Layout
- `pack/`: the app as data. `dictionary.csv` holds 41 fields, `rules.csv` 60 workflow and SoD rules, `computed.csv` 26 derived fields,
  `views.csv` and `app.csv`. `make_sample.py` writes `rows.csv`, which includes 9 planted bad changes that the gate holds.
- `engine/`: copied unchanged from `derpybase/finance-close/engine` (kernel, rowapp gate, rowcore.js, expr.js).
- `src/`: `page.html` (layout and CSS, adapted from the example) and `app.js` (the GRC screens).
- `build.py`: runs the pack through the Python kernel and gate, then writes `out/app.html` (one self-contained file, no network) and `out/computed.json`.

## Run
    python3 pack/make_sample.py   # only if you change the sample generator
    python3 build.py              # writes out/app.html; open it in a browser
    node test.js                  # rebuilds, then runs the Playwright tests

## Tests
`test.js` runs 73 checks, and all of them pass. They cover:
- the browser's computed fields matching the Python build for every record
- the seeded holds
- the full risk assessment and acceptance path, including the SoD and role failures
- the residual-above-inherent check and reliance on an ineffective control
- issue validation
- the whole testing workflow, which raises an issue and makes the control, requirement and risk ineffective or deficient
- remediation guards
- policy approval, acknowledgement and revision
- accepting an AI-drafted value
- new records and blank-name holds
- gate spot checks
- search, views and heat-map drill-down
- time travel
- reload replay, CSV export and reset
- no page errors

## Time
About 8 minutes of wall-clock time by the shell clock, from reading the brief to tests passing, plus a few more for these notes.

## Next
- Questionnaires and assessments, such as vendor risk questionnaires with scoring.
- Key risk indicators with thresholds and trends over recorded time.
- Many-to-many editing of control and requirement mappings in the UI, and bulk import from CSV.
- Retesting a remediated control automatically, and an issue exception or extension workflow.
- Reports you can export (PDF or CSV) for the audit committee, plus notifications for due dates.
- A small Python standard-library server, so several users share one store instead of each browser's localStorage.
