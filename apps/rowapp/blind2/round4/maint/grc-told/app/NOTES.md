# Bastion GRC — notes

## What it is
A single offline page (`index.html`, no network, no dependencies) for governance, risk and compliance work, loosely modeled on RSA Archer:

- **Risk register**: category, status, likelihood/impact, owner, treatment, plus a 5x5 heat map on the dashboard.
- **Control library**: framework code (ISO 27001 / SOX ITGC / NIST / PCI), type, frequency, status, effectiveness. There is also a "ControlMonitor" automation button.
- **Findings**: severity, status, related control, due date.
- **Review queue**: conflicts between sources, and values that were held because they failed validation.
- **CSV import** with a named source, **sign-off / approval** per record, an **audit trail**, and a **"view as of"** time picker.
- All sample data is invented. The seed data deliberately includes three invalid values, one disagreement between two sources, and one value changed after it was signed off.

## How the four guarantees are met
Everything is an append-only event log kept in localStorage. Current state is computed by replaying the log, and seed data goes through the same path.

1. **Conflicts are held.** A new value that differs from the current one opens a conflict when it comes from a different source. It also opens one when it comes from a person who was looking at an older version (a stale edit). The current value stays in place until a person picks a candidate in the Review queue. Two cases update a value directly: a non-person source updating its own earlier value, and a person editing the version they can see.
2. **Declared lists are enforced.** Every enumerated field has a declared list. A value outside the list goes to the Review queue with a reason and is not stored, whether it came from a person, an import, automation or the seed data. Unknown fields and malformed dates are handled the same way. A person can correct a held value to an allowed one, or dismiss it.
3. **Provenance.** Each value carries its source (`person` / `import` / `automation` plus a name) and the time it was learned. Corroborating sources, earlier values, and who resolved a conflict are shown too.
4. **History and sign-off.** "View as of" replays the log up to the chosen minute in a read-only mode. A sign-off saves a snapshot of the record's values. Any field that changes afterwards shows "Signed-off value X → current Y" on the record, gets a badge in lists, and is counted on the dashboard.

## Run
Open `index.html` in a browser. To start again from the seed data, clear the site's localStorage, or run `grc.reset()` in the console.

## Test
`node test.js` runs 15 Playwright checks in headless Chromium, and all 15 pass. They cover every guarantee through the UI, plus record creation, persistence across a reload, and a check for page errors.

## Time
About 4 minutes from reading the brief to green tests and these notes. That is well under the 30–45 minute budget.

## Next
- Links between records (risk ↔ control ↔ finding) with roll-up scoring, and residual vs inherent risk.
- Roles and permissions (for example, only Compliance can sign off), and a policy / attestation module.
- Workflow states with due-date reminders, and exports (CSV or PDF) for audit evidence.
- Letting a person enter a custom value (not just pick a candidate) when resolving a conflict, and bulk resolution.
- A Python backend so several users share one log.
