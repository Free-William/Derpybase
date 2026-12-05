# Helpline ITSM (ServiceNow-style)
Built: single offline page `index.html` (no network) with Dashboard (KPI tiles, priority bars), Incidents (search, state/priority filters, sorting, create with validation, state workflow, work notes, SLA tracking), Service Requests, Changes, Knowledge Base search, CMDB. Invented data; persisted in localStorage.
Run: open index.html in a browser. Tests: `node test.js` (Playwright, passes).
Time: about 8 minutes (well under the 30-45 minute budget).
Next: edit/approval flows for requests and changes, CI-to-incident linking, roles, SLA pause on hold, reports, attachments, KB authoring.
