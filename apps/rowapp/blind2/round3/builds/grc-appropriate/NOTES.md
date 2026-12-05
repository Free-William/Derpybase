# Bastion GRC

A governance, risk and compliance app in the spirit of RSA Archer, for an invented insurer, Northwind Larch Mutual. All people, companies and data are made up. It is one offline HTML page with no CDN and no network calls, built on DERPYBase.

## What it does

- **Dashboard**: KPIs (open risks, risks over appetite, % of controls effective, open and overdue issues, % of requirements compliant, changes held at the gate), a 5x5 residual or inherent risk heat map (click a cell to drill into the register), open issues by severity, compliance by framework, and tables of risks over appetite and overdue issues.
- **Risk register**: 14 risks with inherent and residual scores (likelihood x impact), a rating, an appetite flag, saved views (all, over appetite, I own, not yet treated), search and sortable columns. You can register a risk, score it, link mitigating controls, and take it through Identified, Assessed, then Treated or Accepted, then Closed.
- **Controls**: 15 controls. Effectiveness is derived from reviewed tests and open issues. From a control you can plan a test or raise an issue.
- **Control testing**: tests go Planned, In progress, Completed, Reviewed. Reviewing a failed test raises an issue against the control automatically.
- **Issues**: Open, Remediation (needs a plan, an owner and a due date), Validation (needs evidence), Closed. Overdue issues and issue age are flagged.
- **Compliance**: 16 requirements from ISO 27001, SOC 2, NIST CSF, GDPR and Solvency II, mapped to controls. Each shows Compliant, Partial or Gap, and you can map more controls.
- **Policies and policy exceptions**: the policy lifecycle, and time-boxed exceptions against a policy.
- **Data quality**: every held change with its code and reason, plus values a bot suggested ("proposed") waiting for a person to accept them.
- **Audit trail**: batches, and every value ever recorded with its source, origin and approval. You can export the risk register, or this browser's changes, as CSV.
- **Acting as**: a person switcher, so segregation of duties can be shown. **As of**: time travel to any earlier recorded moment, read-only. Changes persist in localStorage, and **Reset demo** forgets them.

### Rules the gate enforces (pack/rules.csv, not app code)
- The risk owner can't accept their own risk. Above the appetite (residual score over 9), only the chief risk officer can accept.
- A mitigated risk needs a linked control and residual scores before it counts as treated.
- Testing must be independent: the tester can't own the control, and the reviewer can't be the tester. A test with exceptions can't pass.
- The issue owner can't validate their own fix. Only internal audit or the CRO can close an issue.
- A policy author can't approve their own policy. The requester can't approve their own exception, and an exception must expire within 180 days.

## How DERPYBase is used

- `engine/` holds copies of the kernel (`derpybase_mini.py`) and of the finance-close example's engine files (`rowapp.py`, `rowcore.js`, `expr.js`), all unchanged.
- `pack/` is the GRC domain, written as data: `dictionary.csv` (the gate), `rules.csv` (workflow and segregation-of-duties guards), `computed.csv` (scores, ratings, effectiveness, compliance), `views.csv` (saved filters), `app.csv` (title, appetite, maximum exception length) and `rows.csv`, which `make_sample.py` generates.
- `build.py` runs every sample batch through the kernel's gate and rowapp's transition gate in Python, then inlines the store into `out/grc.html`. The sample data plants bad rows on purpose: an unknown category, a blank severity, two sources that conflict, a skipped workflow step, an owner accepting their own risk, and a test that passes with exceptions. All of them end up held, 27 held rows in all. It also adds two bot-inferred root causes, which stay "proposed".
- In the page, every button goes through `core.commit()`, the same gate ported to the browser. Changes are replace-and-archive: an old value is archived, never overwritten, and every value carries its source, origin and approval.
- App-only code (`web/app.js`) covers the screens, which person a button records (accepted_by, approver, reviewer or validator is the acting person), id allocation, and auto-raising an issue when a failed test is reviewed. That last one is dry-run through the gate first, so a review that gets held raises nothing.

## Run it

```
cd app
python3 build.py          # writes out/grc.html (standard library only)
open out/grc.html         # any browser, offline
node test.js              # rebuilds, then runs the Playwright checks
```

The latest run of `node test.js` gave **82 passed, 0 failed**. The checks cover every screen, Python/browser agreement on all 331 computed values, the planted holds, views, search and heat-map drill-down, the full risk, test, issue, policy and exception workflows (each segregation-of-duties rule held, then passed by the right person), compliance mapping, refusals of unknown attributes and wrong types, time travel, persistence across a reload, reset, and no console errors.

## Time taken

About 11 minutes by the machine's clock (`date`), from reading the brief to the passing tests and these notes.

## What I'd add next

- An edit form for every field (today only the main workflow fields can be edited), plus attachments for evidence.
- Periodic control self-assessments and risk reviews on a schedule, with reminders and an overdue queue per person.
- Vendor / third-party risk questionnaires, and incident and loss-event records linked to risks.
- Key risk indicators with thresholds and trend charts. A risk score history chart built from the archive rows.
- Roles that limit who can see and do what. Today "Acting as" is a demo switcher with no sign-in.
- Releasing held rows from the Data quality screen through a recorded decision. The kernel has `retry_holds()`, but the page doesn't expose it yet.
- A small Python server so that several users share one store file. The kernel already supports a file store.
