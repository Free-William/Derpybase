# Fernwick Service Desk (ServiceNow-style ITSM)

Built: single offline page `index.html` with Incidents, Changes, CMDB CIs, a Held queue, Import/Automation feed, Audit log, an as-of time control and per-record sign-off. Invented people and data only.

Run: open `index.html` in a browser (state kept in localStorage; "Reset demo data" on the Import page). Tests: `node test.js` (original 14 checks) and `node test-tickets.js [T<n>]` (change tickets T1-T13). Both must pass.

How the guarantees work: one append-only event log; all state is a replay of it, and every write goes through `ingest()`.
1. A differing value from a different source becomes a `conflict` hold; the current value stays until a person keeps, accepts or enters a value. The same source may update its own value (kept in history).
2. Values are checked against declared lists, id codes and length limits (seeded and imported data too); failures become `invalid` holds with a reason and are never stored.
3. Each value keeps source (person / import / automation) and learned time; corroborating sources are added.
4. "View as of" replays the log to an earlier moment (read-only). Sign-off snapshots values; later changes show beside the signed value.

Time taken: about 10 minutes.

Next: real user accounts and roles, SLA timers, assignment rules, knowledge base, attachments/comments, CSV import, per-field valid-time, server backend with multi-user sync.

## Changes after go-live (T1-T13)
See ../LOG.md. Main additions: SLA engine (derived from history; country calendars; dated policies), staff directory with roles (PEOPLE), change approvals / CAB / emergency path (`wf` events), service requests with manager approval and approval exceptions, CMDB CSV loader, Category/Subcategory and Resolution Method/Root Cause with legacy values mapped on read, Reports page, hash-chained log.
Rule change: a person's edit overrides a value that came only from a feed/automation; a feed never overrides a person (held for decision). Status/state fields edited by a person apply directly.
