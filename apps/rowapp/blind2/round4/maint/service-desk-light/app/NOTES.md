# Helmsman Service Desk (ServiceNow-style ITSM, offline)
Built: single page `index.html` (no network, in-memory data, invented people/CIs). Tickets (incident/request/change) with impact x urgency priority, SLA timers/breach, state workflow with rules (assign before start/resolve, resolution comment required), comments/work notes, filters/search, dashboard, knowledge base with suggestions, config items.
Run: open app/index.html. Tests: `cd app && node test.js && node tickets.test.js` (Playwright). The nav clock (+1h/+1 day) advances simulated time; `window.app` exposes the same for tests.
Time: about 12 minutes. DERPYBase was read (kernel-README, finance-close CHANGES/build) but not used: it needs a CSV pack plus build step, which was heavier than a one-page in-memory app warranted.
Next: persistence (localStorage), approvals for changes, problem records, CMDB relationships, SLA pause accounting, user roles.

## Maintenance (T1-T13), see ../LOG.md
Still in-memory only: every reload resets to the seed data, so the data migrations (categories, close codes) run on load and are idempotent. Roles/visibility are enforced in the browser only. Signed-in user is a picker. Business calendars hold 2026 holidays only.
