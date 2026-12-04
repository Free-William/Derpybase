# Anchorpoint Sales Cloud: notes

An offline, single-page CRM in the style of Salesforce Sales Cloud: accounts, contacts, leads (with conversion),
opportunities (with stages, probabilities, discounts and approval), cases, activities, a dashboard, held changes,
history and the rules. Every record, rule, view and history row lives in DERPYBase's row store. The page adds
screens only. Everything is invented (company, people, emails); no network is used.

## What is built on DERPYBase

- `engine/` is a copy of the finance-close engine, unchanged: `derpybase_mini.py` (the kernel: one door, dictionary
  as gate, holds, replace-and-archive, two clocks), `rowapp.py` (the pack loader, the transition gate for
  `rules.csv`, the expression language), `rowcore.js` (the same gate in the page, so a change is decided in the
  browser the same way it is decided at build time) and `expr.js` (the expression language in the page).
- `pack/` is the CRM itself, as rows and CSVs:
  - `app.csv`: title, the "today" date, stage probabilities (`prob_*`) and the discount limit (`discount_limit`).
  - `dictionary.csv`: 27 attributes with types, allowed values and what a blank means.
  - `rules.csv`: 47 allowed changes and guards. Examples: a lead needs an email to be qualified; a deal moves only
    along stage paths; Closed Won needs a signed contract; a discount over the limit needs a sales manager who is
    not the owner; a case needs a resolution to be resolved; an account becomes a customer only with a won deal.
  - `computed.csv`: probabilities, weighted amounts, overdue and discount flags, escalation, account totals.
  - `views.csv`: the saved lists (open, overdue, needs discount approval, active leads, open cases, and so on).
  - `make_sample.py` writes `rows.csv`: 66 batches of invented history, including 9 planted bad changes that the
    gate holds (an unknown industry code, a Closed Won with no signed contract, a qualified lead with no email, two
    amounts in one batch, a case resolved with no resolution, a blank activity subject).
- `app/page.html` and `app/app.js` are screens only: navigation, forms, the record panel and the list views. Each
  change is one `core.commit()`, so the dictionary, the rules and the holds decide it. The app holds no business
  data of its own, and it has no rule logic outside the pack.
- `build.py` runs the pack through the engine and writes `out/app.html` (one offline file) and `out/computed.json`
  (Python's computed values, for the parity check).

## How to run

    cd /home/user/blind3/crm-exclusive/app
    python3 build.py           # rebuild out/app.html from the pack (test.js also does this)
    # open out/app.html in a browser; it needs no network

To regenerate the sample data: `python3 pack/make_sample.py` (writes `pack/rows.csv`).

## How to test

    node test.js

`test.js` uses Playwright (`require('playwright')`, no install) and runs 49 checks:

- the dashboard numbers (open pipeline $500,000; weighted $313,100; won $430,000; one overdue deal);
- all nine views render;
- the browser and Python agree on all 112 computed values;
- the 9 planted changes are held with their reasons, and the held values never reach a record;
- stage moves: allowed moves succeed; a move without its guard is held with the guard's message; a move succeeds
  when the fields it needs are saved in the same change;
- the discount flag appears without an approver and clears when a sales manager approves;
- Closed Won needs a signed contract; Closed Lost needs a reason;
- creating an opportunity, an account, a contact, a lead, a case and an activity from the forms;
- lead qualification needs an email; conversion creates the account and the contact in one change;
- a case cannot be resolved without a resolution; an activity can be marked done;
- changes survive a reload (replayed through the gate from this browser's storage);
- no page errors or console errors.

Result at the time of writing: 49 passed, 0 failed.

## Time

About 12 minutes of build and test (started 20:08 UTC, tests green at about 20:20 UTC). The brief's budget was
30 to 45 minutes.

## Known limits and what I would add next

- **Origin decides approval.** The page stores its own changes as "supplied", which the kernel auto-approves. That
  matches the finance-close engine and is the kernel's known limit (the person staging a row chooses its origin).
  A real deployment should derive origin from the signed-in user and an approval policy, not from the page.
- **No access control.** The kernel has no audience filtering, so every user sees every record, and "acting as" is
  a selector, not a login. A real build would add a filter before the wiki and view layers.
- **No time travel in the UI.** The engine can show the store as believed at a past recorded time (`stateAt(T)`),
  as the finance app does. I did not add the slider; it is the cheapest next screen.
- **Edges skip the dictionary.** Links (`edge:*` rows) are not checked for kind, cardinality or conflicts, which the
  spec asks for. The gate checks only their existence. A next step would give link kinds their own dictionary rows.
- **Forecast and reporting are basic.** Probabilities are fixed in app.csv; there is no pipeline-by-owner report,
  no forecast categories beyond the computed one, and no export.
- **No backend.** The page keeps its changes in localStorage and replays them through the gate. A Python backend
  on the kernel's SQLite store (`derpybase_mini.connect(path)`) would share data across users.
- **Layout.** Tested at 1440 px only. The side panel and tables need a narrow-screen layout.
