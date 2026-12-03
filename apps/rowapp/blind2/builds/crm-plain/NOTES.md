# Pelican CRM: notes

## What I built

A Salesforce Sales Cloud style CRM as one offline page: `index.html` (HTML, CSS and JavaScript in one file, no CDN, no network calls).

- **Dashboard**: KPI tiles (open pipeline, closed won, win rate, open tasks, overdue tasks, accounts), pipeline by stage with bars, and upcoming open tasks.
- **Accounts, Contacts, Opportunities, Leads, Tasks**: each has a searchable table, New / Edit / Delete, and a form with validation.
  - Accounts: names must be unique (case-insensitive). Deleting an account also deletes its contacts and opportunities, after a confirm that says so.
  - Contacts: email format is checked. Each contact can link to an account.
  - Opportunities: amount must be 0 or more. The stage can be changed inline in the table. The page header shows the open pipeline total.
  - Leads: "Convert" creates an account (reusing one with the same company name if it exists) and a contact, then marks the lead Converted.
  - Tasks: the done checkbox toggles inline. Overdue tasks are highlighted.
- **Persistence**: data is saved in `localStorage` under `pelican-crm-v1`. "Reset sample data" in the header restores the invented sample set.
- **Sample data**: invented companies and people. Emails use the reserved `.example` domain.

## How to run

Open `index.html` in any modern browser (double-click or `file://`). No server or install is needed.

## How to test

Requires Node and the `playwright` package already available to `require`. Nothing is installed.

```
node test.js
```

`test.js` launches Chromium, runs 13 end-to-end tests in isolated browser contexts, and exits non-zero on failure. Each test also fails if the page throws, logs a console error, or makes any request other than `file:` or `data:`, which checks the offline requirement.

Last run: 13 of 13 passed (run twice, both green).

## Time taken

About 4 minutes of wall-clock time (started 19:43 UTC, tests green by 19:46 UTC), well inside the 30 to 45 minute budget. This was a fast single-file build with little polish.

## What I would add next

- Real server-side storage (a small Python standard-library backend with JSON files or SQLite) so several users share one dataset.
- Kanban board view for opportunities with drag and drop between stages.
- Activity timeline per account and contact (calls, emails, notes), and task creation from a record.
- Sorting by column, pagination for large lists, and CSV import and export.
- Roles and ownership: record owner, simple permissions, and an audit log.
- Replacing `window.confirm` with an in-page dialog, and adding keyboard shortcuts.
- Accessibility pass: focus trapping in the modal, and full keyboard and screen-reader testing.
- Unit tests for the validation and pipeline calculations, separate from the browser tests.
