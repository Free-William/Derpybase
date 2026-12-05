# Bastion GRC

An offline governance, risk and compliance app in the style of RSA Archer, built on DERPYBase. The sample company is invented: Calloway Ridge Financial Group, a lender and insurer, with 9 staff, 5 business units, 16 risks, 16 controls, 14 control tests, 6 issues, 6 policies, 4 policy exceptions and 13 requirements from four invented frameworks.

## What it does

- **Dashboard:** KPIs (risks above appetite, open and overdue issues, % of controls effective, % of requirements covered), a 5x5 residual/inherent heat map you can click to drill into, a "needs attention" feed, issues by severity, risks by category, and recent activity.
- **Risk register:** saved views (from views.csv), search, sorting, a "New risk" form, and a record drawer with likelihood/impact scoring, treatment, acceptance, linked controls and issues.
- **Controls & testing:** the control library linked to risks and requirements. You can plan tests and run them through Planned, In progress and Completed. A result other than Pass raises an issue and updates the control's effectiveness in the same change.
- **Issues & findings:** action plan, then closure evidence, then independent validation. Overdue issues are flagged.
- **Policies & exceptions:** policy approval lifecycle, and time-limited exceptions that need a compensating control.
- **Compliance:** coverage of each framework's requirements by the controls tested effective.
- **Gate holds, audit trail, rules & dictionary:** every refused or held change with its reason; every stored value with its source, origin and recorded time; and the rules themselves.
- **Built-in features:** an "acting as" person switcher, a "what we knew on" slider (time travel, read-only), dark mode, persistence in localStorage (page changes are replayed through the gate on load), CSV export of page changes, reset, and suggestions from an AI scoring assistant. Those suggestions stay *proposed* until a person accepts them.

## How DERPYBase is used

I didn't write a separate data or rules layer. The engine in `engine/` is copied unchanged from `derpybase/finance-close/engine` (kernel, rowapp.py, rowcore.js, expr.js). The GRC behaviour is in the pack (`pack/*.csv`):

- `dictionary.csv`: 42 fields, their types, the allowed codes and what a blank means.
- `rules.csv`: 76 workflow paths and guards. Examples:
  - Segregation of duties: a control owner can't test their own control; an issue owner can't validate their own fix; a requester can't approve their own exception.
  - Role checks: only a Chief risk officer (CRO) can accept a risk with residual score of 15 or more.
  - Consistency checks: a risk can't be marked mitigated while it relies on an ineffective control; a failed test must raise an issue; a control is rated Effective only after a passing test; a policy can't retire while an exception is active.
- `computed.csv`: inherent and residual scores and ratings, appetite flags, overdue flags, control and issue counts, requirement coverage.
- `app.csv`: tunables (risk appetite 12, CRO limit 15, maximum exception term 180 days, and so on).
- `make_sample.py` makes `rows.csv`: 1161 rows in 8 dated batches, including 8 planted bad changes that the gate holds at build time.

The app code is `src/app.js` (screens and wiring) and `src/page.html` (layout and CSS). Logic that lives only in code: which fields each button stamps (approver, validator), allocating ids, and making a page action atomic across records. If any record's part of a change would be held, only the held record's rows go to the gate, so the hold is still recorded with its reason. This is the one place DERPYBase got in the way: its unit is one entity, and without this a failed test's new issue could be stored while the test itself was held.

## Run it

```
cd app
python3 build.py        # writes out/grc.html (one self-contained offline page) and out/computed.json
open out/grc.html       # or any browser; no network needed
node test.js            # rebuilds, then runs 74 Playwright checks
```

The tests cover:
- every view renders, with no console errors;
- the Python kernel and the browser agree on all computed values;
- the 8 build-time holds;
- saved views, search and sorting;
- risk acceptance under the CRO limit;
- logging and assessing a new risk;
- control testing with segregation of duties and an issue raised automatically;
- issue validation by an independent person;
- refusal of bad types, codes and fields;
- exception approval and the policy-retire guard;
- accepting proposed values, comments, history and the audit trail;
- persistence across reload, time travel (read-only), reset, and a phone-width layout.

Result: **74 passed, 0 failed.**

## Time

About 15 minutes of wall-clock time, including reading DERPYBase and its example app.

## What I'd add next

- Assessments and questionnaires (risk and control self-assessment campaigns) and third-party (vendor) risk records.
- Key risk indicators with thresholds and trend charts over recorded time.
- Bulk import of controls and requirements from CSV through the same gate, plus a link editor (map control to risk or requirement) in the UI.
- Expiry handling based on the batch date rather than the fixed "today" (the gate's `today()` is the app.csv date), so exceptions lapse automatically.
- Notifications and approval queues for each role, and audience filtering (the kernel has no access control).
