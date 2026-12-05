# Harbor CRM: notes

## What was built

A Salesforce-Sales-Cloud-style CRM as one offline page, `index.html` (HTML, CSS and JavaScript, no CDN, no network, no backend).

- Objects: Accounts, Contacts, Opportunities (with pipeline by stage) and Cases. Each has a declared schema. Enumerated fields (industry, stage, priority, currency code and so on) accept only the listed values.
- Storage: an append-only event log in `localStorage`. Every claim, held value, conflict resolution, dismissal and sign-off is an event. Current state and any earlier state are projections of that log.
- Sample data: invented companies, people and cases (contacts use `example.com` addresses). It is loaded on first run. It includes two values that fail validation (`Tech` as an industry, `Closed-Won` as a stage, and `Urgent` as a case priority), one import (`Software`) that an automation disagrees with (`Retail`), and so one open conflict.

How the four guarantees are met:

1. **Conflicts are held, not overwritten.** When a different source gives a different value for a field, a conflict is recorded. The current value stays. A person picks "Keep current" or "Use incoming" in the record or in Review. Resolving records who decided and the value's origin. The same source updating its own value is an ordinary change. A matching value from another source is recorded as agreement.
2. **Undeclared values are held with a reason.** Validation runs on every write: manual entry, CSV import, single-value feeds and seed data. Failures (values outside a declared list, non-numbers, bad dates, unknown references, missing required fields, undeclared fields) become held items with a reason. Their values are not stored. They can be corrected or dismissed in Review.
3. **Provenance on every value.** Each stored value carries its source (`person`, `import` or `automation`, with a name) and the time it was learned. The detail page shows both. Resolved values also show the origin.
4. **Time travel and sign-off.** "View as of" (a history row or the header box) replays the log up to that moment. The app is read-only while in that view. A sign-off snapshots the record's values. Any later change is kept in the log and shown beside the signed value with a "changed after sign-off" flag.

## How to run

Open `index.html` in any modern browser. No server is needed.

To reset the sample data, use "Reset to sample data" on the Home page. Local data is kept in the browser's `localStorage` under `harbor-crm.events.v1`.

## How to test

```
node test.js
```

This uses the `playwright` package already available to `require`. It launches Chromium with default options. Each test runs in a fresh browser context. The suite has 8 tests covering the seed and held queue, conflict resolution, automation conflicts, declared-list validation (including CSV imports), provenance display, persistence across reload, time travel with read-only enforcement, and sign-off with later changes. Last run: 8 of 8 passed.

## Time taken

About 2 minutes of wall-clock time from the first command to the passing test run. Most of that was writing the app and tests in one pass. This is far inside the 30 to 45 minute budget, and it reflects a fast first build rather than a long hardening pass.

## What I would add next

- **Real persistence and sync.** Move the event log to a small server (for example Python's standard library) with an append-only table. Add per-user sign-in, so "the person" comes from authentication rather than a typed name.
- **Better import.** Proper CSV parsing with quoted fields, column mapping, a dry-run preview that shows held values before commit, and per-row undo.
- **Conflict policy.** Let admins set per-field precedence rules, such as "trust the CRM import over enrichment". Keep the conflict record either way. Today every disagreement goes to a person.
- **Sign-off workflow.** Approval steps, a sign-off that invalidates on change, a diff view between any two moments, and an audit export.
- **Relationships and reporting.** Activities, tasks, a Kanban view of the pipeline, forecast roll-ups, and dashboards.
- **Field clearing and undefined values.** Clearing a field currently does nothing (an empty optional value is skipped). This should become an explicit, recorded "unset".
- **Tests.** Property-based tests on the projection: replaying the log to any moment must give the same state the UI showed at that moment, and held values must never reach the entity fields.

## Known limits and trade-offs

- A person editing a field whose value came from another source raises a conflict rather than applying directly. This follows the rule that the last arrival must not silently win, but it makes manual correction of imported data a two-step action.
- CSV parsing does not handle quoted commas.
- Conflicts are per field. Several open conflicts on one field are listed separately.
- Local storage is per browser profile. Nothing is shared between users or devices.
- The history log is never compacted. It grows with every change.
