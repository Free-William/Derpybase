# Tidewater CRM: notes

## What I built

A single offline web page, `index.html` (HTML, CSS and vanilla JavaScript, no CDN, no network), in the spirit of Salesforce Sales Cloud. It uses invented sample data only (fictional companies, people and `.example` email addresses).

- **Home**: KPI tiles (open pipeline, weighted pipeline, closed won, overdue tasks, open leads), a pipeline-by-stage bar chart, and the next open tasks.
- **Accounts**: list with search, create, edit and delete. Deleting an account that still has contacts or opportunities is refused with a message that says why. Clicking an account opens a detail page with its facts, open pipeline, contacts, opportunities and tasks, plus "New contact" and "New opportunity" buttons that prefill the account.
- **Contacts**: list with search, create, edit and delete. Email is validated.
- **Leads**: list with search and a status filter. Each open lead has a Convert action. Conversion links to an existing account when the company name matches (case-insensitive), or creates a new account. It always creates a contact, optionally creates an opportunity, marks the lead Converted, and opens the account. A converted lead cannot be set to Converted by editing it.
- **Opportunities**: list with search and a stage filter. Stages are Prospecting (10%), Qualification (25%), Proposal (50%), Negotiation (75%), Closed Won (100%) and Closed Lost (0%). Probability follows the stage. Amounts must be zero or more.
- **Tasks**: list with search and a status filter. Checking the box marks a task Done. Open tasks past their due date are highlighted as overdue.
- **Persistence**: all data is kept in `localStorage` under `tidewater-crm-v1`. "Reset sample data" in the sidebar restores the seed data.

Routing is hash-based (`#/home`, `#/accounts`, `#/accounts/<id>`, `#/opps`, and so on). Every user-supplied string is HTML-escaped before it is rendered.

## How to run

Open `index.html` in any modern browser (double-click it, or `file://` path). No build step and no server.

## How to test

From this folder, with Playwright already available to Node:

```
node test.js
```

The script drives the real page in headless Chromium through `require('playwright')`, calls `chromium.launch()` with no options, and installs nothing. It starts from an empty browser profile, so it always begins from the seed data. It prints one line per check and exits non-zero on any failure.

Last run: **49 passed, 0 failed**. The checks cover:

- every view renders;
- home KPIs match values recomputed from the stored data;
- search and filters;
- validation (required fields, negative amounts, malformed email, unknown references);
- create, edit and delete, including the blocked delete;
- prefilled child records;
- lead conversion to an existing and to a new account, with and without an opportunity;
- task completion moving the overdue KPI;
- persistence across reload;
- reset;
- no network requests (every request is a `file:` URL);
- no page or console errors.

## DERPYBase

I read `derpybase/kernel-README.md` and looked at the `finance-close` example's file layout, but I did not build on DERPYBase. Its kernel is a row-admission and governance model (gated writes, holds, approvals, time-travel). That suits a data-governance product more than a CRM's create/edit/delete screens and pipeline views. Using it would have meant adapting the kernel's model to CRM records before any CRM feature worked, so I wrote a small standalone app instead. The brief allowed either route.

## Time

About 4 minutes wall-clock (started 20:08:54 UTC, last test run 20:12 UTC on 2026-12-04). That is well under the 30 to 45 minute budget, because the app is one file with no framework and the test script is a single pass.

## What I'd add next

- **Kanban pipeline view** with drag-and-drop between stages, instead of the stage dropdown.
- **Activity timeline** on accounts, contacts and opportunities (calls, emails, meetings), with logged dates.
- **Sort and paginate** on every list. Right now lists are in insertion order and show everything.
- **Field-level validation hints** on blur, and proper confirm dialogs for deletes instead of immediate removal with a flash message.
- **Reporting**: a win/loss report by owner and quarter, and a forecast view that uses the weighted pipeline by close month.
- **Owners and sharing**: a user model and record ownership, so that reports and tasks can be filtered by "mine".
- **Import and export** as CSV for each object, with duplicate detection on accounts and contacts.
- **Storage**: move from `localStorage` to a small Python standard-library backend with a SQLite file, so that several people can use the same data.
- **Audit history** of field changes, so that stage moves and amount changes can be traced.
