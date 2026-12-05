# Bastion GRC (built on DERPYBase)

A governance, risk and compliance app in the style of RSA Archer, for an invented insurer (Calloway Mutual).
It is one offline HTML page (`out/app.html`) built from a DERPYBase pack. It has no network calls and no CDN.

## What it does
- **Dashboard**: KPIs (risks over appetite, open and overdue issues, % of controls effective, % of requirements compliant),
  a 5x5 inherent/residual heat map, compliance bars by framework, issues by severity, and a needs-attention list.
- **Risk register**: inherent and residual scores, ratings, treatment, linked controls, saved views (from `views.csv`), search
  and new risks. Workflow: Identified -> Assessed -> Monitored -> Closed.
- **Control library**: effectiveness is computed from test results and open issues. Requirements and risks roll up from it.
- **Control testing**: plan, start, pass, fail. Failing a test raises a linked issue in the same change.
- **Issues and findings**: remediation, independent validation, and risk acceptance by the CRO.
- **Policies** (draft, review, approve, retire) and **policy exceptions** (request, grant, deny, expire).
- **Compliance**: requirements from ISO 27001, SOC 2, NAIC Model Law, GDPR and SOX are mapped to controls. Each requirement's
  status (Compliant, Partial, Deficient or Gap) is derived from its controls.
- **Gate holds**, the **audit trail**, per-record history and held changes, comments, an "acting as" switcher, and
  **time travel** ("what we knew on" slider; changes are disabled in the past).

## How it uses DERPYBase
Everything lives in the pack (`pack/`):
- `dictionary.csv`: the gate.
- `rules.csv`: 62 workflow paths and guards (segregation of duties, role checks, evidence and sample size, appetite,
  review cycles, exception length).
- `computed.csv`: scores, ratings, effectiveness, compliance, overdue flags.
- `views.csv`, `app.csv` (tunables: appetite, thresholds, minimum sample, maximum days).
- `rows.csv`: every fact and link, with its source and recorded time.

`build.py` runs the rows through the reference kernel and rowapp's transition gate. The engine is copied unchanged from
`derpybase/finance-close/engine/`. 20 planted bad imports are held.

In the page, every button is one `core.commit()` through rowcore's port of the same gate. Page changes persist in
localStorage as staged rows and are replayed through the gate on load. The app code (`web/app.js`) only does layout. It
also chooses which field a button stamps with the acting person (validator, approver, acceptor), allocates ids, and
builds the issue that a failed test raises. It holds no business rules or data of its own.

## Run
```
cd app
python3 build.py          # -> out/app.html (open it in a browser)
node test.js              # rebuilds, then runs 67 Playwright checks
python3 pack/make_sample.py   # regenerate the invented sample rows
```
Test result: **67 passed, 0 failed**. The checks cover:
- Python/JS parity on 387 computed values.
- Every workflow's holds.
- Segregation of duties.
- Dictionary refusal.
- History.
- Time travel.
- Persistence after a reload.

## Time
About 10 minutes of wall-clock time (measured with `date` at start and finish).

## What I'd add next
- Questionnaire-based risk and vendor assessments.
- Scheduled control test cycles and recurring attestations.
- Per-role access rules (who may see or edit what).
- A server-side store using the kernel's SQLite file instead of localStorage.
- Approval of AI-"inferred" rows.
- Exports and reports (board risk report, SOX evidence pack).
- Risk-to-requirement trace diagrams.
