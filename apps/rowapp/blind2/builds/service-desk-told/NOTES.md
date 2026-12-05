# Fernwick Service Desk (ServiceNow-style ITSM)

Built: single offline page `index.html` with Incidents, Changes, CMDB CIs, a Held queue, Import/Automation feed, Audit log, an as-of time control and per-record sign-off. Invented people and data only.

Run: open `index.html` in a browser (state kept in localStorage; "Reset demo data" on the Import page). Tests: `node test.js` (Playwright, 14 checks, all pass).

How the guarantees work: one append-only event log; all state is a replay of it, and every write goes through `ingest()`.
1. A differing value from a different source becomes a `conflict` hold; the current value stays until a person keeps, accepts or enters a value. The same source may update its own value (kept in history).
2. Values are checked against declared lists, id codes and length limits (seeded and imported data too); failures become `invalid` holds with a reason and are never stored.
3. Each value keeps source (person / import / automation) and learned time; corroborating sources are added.
4. "View as of" replays the log to an earlier moment (read-only). Sign-off snapshots values; later changes show beside the signed value.

Time taken: about 10 minutes.

Next: real user accounts and roles, SLA timers, assignment rules, knowledge base, attachments/comments, CSV import, per-field valid-time, server backend with multi-user sync.
