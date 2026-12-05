# Helmsman Service Desk (ServiceNow-style ITSM, offline)
Built: single page `index.html` (no network, in-memory data, invented people/CIs). Tickets (incident/request/change) with impact x urgency priority, SLA timers/breach, state workflow with rules (assign before start/resolve, resolution comment required), comments/work notes, filters/search, dashboard, knowledge base with suggestions, config items.
Run: open app/index.html. Tests: `cd app && node test.js` (Playwright, 10 checks).
Time: about 12 minutes. DERPYBase was read (kernel-README, finance-close CHANGES/build) but not used: it needs a CSV pack plus build step, which was heavier than a one-page in-memory app warranted.
Next: persistence (localStorage), approvals for changes, problem records, CMDB relationships, SLA pause accounting, user roles.
