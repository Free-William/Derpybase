# Trackline

A Jira-style issue and sprint tracker for an invented team (Lumenfield Labs, product "Tidewater"). It is one
offline HTML page built from a pack of CSV rows by the template's row engine (DERPYBase mini kernel + rowapp).

## What it does
- **Sprint board** for the active sprint (To Do / In Progress / In Review / Done) with type, priority, points,
  assignee, overdue, held-change and sign-off badges.
- **Issues**: saved views (views.csv rows: mine, open bugs, overdue, in review, awaiting sign-off, unestimated),
  search, and a create form.
- **Issue drawer**: workflow buttons read from rules.csv, editable fields, sign-off panel, comments, bot
  suggestions to accept, held changes, and full history with source, origin, approval and learned time.
- **Sprints**: progress, start and close (gated by rules).
- **Holds & conflicts**: every change the gate would not store, with reason and source; a person resolves each one
  (accept, pick a valid value, fill a blank, or keep the stored value). Resolved holds stay listed.
- **Sign-offs**, **Audit trail** (export page changes as rows.csv), **Rules & dictionary**.
- **View as of** slider (read-only replay of any recorded moment) and **Acting as** switcher.

Business rules live in pack rows: workflow paths and guards (assignee before start, stories estimated, reviewer
not the assignee, epics done only when children are, reopen/cancel need a note, one active sprint, no closing a
sprint with open issues, estimate <= app.csv max_points, only a product owner signs off, only done issues).

## The four guarantees
1. **Conflicts held**: a value from a different source than the stored one is held as HOLD-CONFLICT unless the
   writer names the value it replaces (`base`). The page sends the values shown when the drawer opened, so a stale
   save, or an import/automation contradicting a person, waits for a person instead of winning.
2. **Declared lists**: codes outside dictionary.csv lists are held (HOLD-UNKNOWN-CODE) in seeded data, imports and
   page edits alike; the whole record's change waits with it. Unknown attributes are refused.
3. **Provenance**: every stored row has source (person "(web)", "Helpdesk import", "Git sync", "triage-bot"),
   origin (supplied / observed / inferred), approval and learned_at. Bot values stay proposed until accepted.
4. **As of / sign-off**: the slider replays any moment; values changed after a product owner signed off are shown
   beside the signed values (board badge, drawer table, Sign-offs screen) until someone signs again.

## Run
```
cd app
python3 build.py          # writes out/app.html (open it in a browser; no network needed)
node test.js              # regenerates pack/rows.csv, rebuilds, runs 58 Playwright checks
```
Page changes persist in localStorage and are replayed through the gate on load; "Reset demo" on the Audit trail
clears them. Engine changes are listed in CHANGES.txt.

## Time
About 9 minutes by the machine clock, from reading the brief to 58 passing tests. Take that figure with caution: the clock seemed to run slow for the amount of work done.

## Next
- Drag and drop on the board; inline edit in the issues table.
- Resolve holds in bulk, and let a person approve a whole import batch.
- Python-side resolve/sign-off so build-time and page-time share one implementation of those too.
- Burndown chart over recorded time; per-person workload and WIP limits (needs assignee links as edges).
- Field-level permissions by role (the dictionary already names an owner per attribute).
