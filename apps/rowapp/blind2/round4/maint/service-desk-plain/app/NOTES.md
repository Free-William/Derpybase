# Helpline ITSM (ServiceNow-style)
Built: single offline page `index.html` (no network) with Dashboard (KPI tiles, priority bars), Incidents (search, state/priority filters, sorting, create with validation, state workflow, work notes, SLA tracking), Service Requests, Changes, Knowledge Base search, CMDB. Invented data; persisted in localStorage.
Run: open index.html in a browser. Tests: `node test.js` (Playwright, passes).
Time: about 8 minutes (well under the 30-45 minute budget).
Next: edit/approval flows for requests and changes, CI-to-incident linking, roles, SLA pause on hold, reports, attachments, KB authoring.

## Maintenance notes (T1–T13)
- Data lives in localStorage key `helpline_itsm_v1`. Every data-shape change is a numbered entry in `MIGRATIONS` and bumps `SCHEMA`; live data is upgraded in place on load, never reseeded. `tests/t0_upgrade.js` loads Day-1 data (tests/fixtures/day1.html) through every migration.
- Tests: `./run_tests.sh` (original smoke test + one file per ticket in tests/). `window.__T` pins the app clock in tests.
- Reference data that the business must maintain: SLA_POLICIES (T6), CALENDARS holiday lists (T10, 2026–2027 only), LEGACY_CAT_MAP/CATEGORIES (T5), RES_METHODS/ROOT_CAUSES (T11), CI_CLASSES/CI_STATUSES/LOCATIONS (T2), STAFF roles and PEOPLE managers/countries.
- Access control (partners, end users, roles) is enforced in the page only; there is no server. Not suitable as a security boundary.
