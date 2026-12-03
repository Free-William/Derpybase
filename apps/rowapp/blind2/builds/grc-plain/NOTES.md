# Bastion GRC

A governance, risk and compliance app in one offline file (`index.html`), loosely modelled on RSA Archer. It uses plain HTML, CSS and JavaScript, with no dependencies and no network calls. Data is saved in `localStorage`. All sample data is made up.

## Modules
- **Dashboard**: KPI cards (open risks, high or critical residual risks, active and overdue issues, controls needing attention, average compliance). It also has inherent and residual 5x5 heat maps, a list of the top residual risks, and a compliance bar for each framework. Clicking a heat-map cell opens the risk register filtered to that cell.
- **Risk Register**: search, filter by category and status, and sortable columns. You can create, edit and delete risks. A risk records inherent and residual likelihood x impact, a treatment, and links to mitigating controls. Validation stops a residual score from being higher than the inherent score. A detail view shows linked controls and issues. The register can be exported to CSV.
- **Controls**: the control library, with its links to risks and requirements. "Test" records a result, which updates the control's effectiveness and the date it was last tested.
- **Compliance**: ISO 27001, SOX and GDPR requirements mapped to controls. Each requirement's status is worked out from the effectiveness of its mapped controls: Compliant, Partial, Non-Compliant, or Gap if no control is mapped. This gives a score for each framework.
- **Issues & Findings**: filters for active, overdue and all issues. You can raise a new issue linked to a risk, and close issues.
- **Policies**: version, status, review date with an overdue flag, and the share of staff who have attested.
- **Third Parties**: vendor tier, data access and risk rating. A vendor is flagged for reassessment after 1 year if it is Critical or High tier, and after 2 years otherwise.
- **Audit Trail**: a log of every change, plus a button that resets the sample data.

## Run
Open `index.html` in a browser. No server is needed.

## Test
`node test.js` runs 16 Playwright end-to-end checks in headless Chromium. They cover the KPIs, heat-map drill-down, filters and sorting, risk create, edit and delete, validation, data surviving a reload, CSV export, compliance scores changing after a control test, the issue workflow, the policy and vendor flags, the audit trail and reset, and that the page throws no JavaScript errors. Last run: 16 passed, 0 failed.

## Time
About 4 minutes of a 30 to 45 minute budget.

## Next
- Users, roles and an approval workflow, for example sign-off on risk acceptance.
- Editing for controls, policies, vendors and framework mappings, which are read-only apart from control tests.
- Vendor assessment questionnaires, and history of risk scores over time with trend charts.
- A Python backend with SQLite so several people can share the data, plus import from CSV or Excel.
- Evidence attachments on control tests, and reminders for overdue items.
