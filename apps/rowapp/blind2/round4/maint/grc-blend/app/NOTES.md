# Bastion GRC

A governance, risk and compliance app in the spirit of RSA Archer, for an invented insurer (Fenwick Harbor Mutual).
One offline HTML page, built from a pack of CSV rows by the row engine in `engine/`. All people and companies are made up.

## What it does
- **Risk register**: likelihood x impact scoring, inherent and residual heat maps, risk appetite, treatment, formal risk acceptance (CRO only for high risks; owners can't accept their own).
- **Controls and control testing**: control library, tests with independence rules (tester isn't the control owner, reviewer isn't the tester, only internal audit signs off), effectiveness computed from test results, failed tests must raise an issue.
- **Issues**: remediation workflow with validation by someone other than the owner; critical issues closed only by the CRO; overdue tracking.
- **Policies**: drafting, review, publication (not by the author), review dates.
- **Import data**: paste CSV from an import or automation; it goes through the same gate.
- **Held for review**: every held change with its reason and source; a person resolves it (use incoming / keep stored / correct to an allowed value / retry).
- **Audit trail**, **Rules & dictionary** (the pack rows themselves), a time slider ("what we knew at"), acting-as switcher, dark mode.

## The four guarantees
1. **Conflicts are held.** The kernel holds disagreements within a batch; an engine change also holds an import or automation that disagrees with a value stored by another source (HOLD-CONFLICT), and a person's edit made from a stale value. A person decides; the decision records both the person and the original source (`via`).
2. **Out-of-list values are held with a reason**, including in seeded data (`Fortnightly`, `Reputational`, impact `7`) and imports.
3. **Provenance**: every stored row has a source (`person:`, `import:` or `automation:`), origin, approval and learned time; history and audit show them.
4. **Time travel and sign-off**: the slider replays any earlier moment (read-only). For records in a signed-off state (Accepted, Reviewed, Closed, Published, set in app.csv), any value changed after sign-off is flagged and shown beside the value as signed.

## Run
```
cd app
python3 build.py      # writes out/app.html; open it in a browser
node test.js          # rebuilds, then 76 Playwright checks
```
Changes made in the page are kept in localStorage and replayed through the gate on load; "Reset demo" on the Audit trail clears them.

## Time
About 15 minutes by the machine's clock (reading the template took most of the first part).

## What I'd add next
- Edges (links) through the gate too, with conflict holds and cardinality (the kernel's stated limit).
- A conflict view that lists every source's claim for a field, not just stored vs incoming.
- Compliance framework mapping (requirements to controls) with coverage reports; vendor (third-party) risk module.
- Assessment questionnaires and scheduled control tests; email-style notifications for due dates.
- Access control by role (today anyone can act as anyone, which the guard rules then check).
