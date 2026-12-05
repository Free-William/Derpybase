# Larkspur Sales: a Sales Cloud-style CRM on the row engine

An offline, single-page CRM for an invented company, Larkspur Outdoor Supply Co. Accounts, contacts, deals (opportunities),
tasks and notes; a manager sign-off on closed-won deals; holds and conflicts for a person to resolve; an audit trail;
and a time slider that replays the pipeline as it was known at any recorded moment. All sample people, companies and
contacts are invented.

## How it is built

- `pack/` holds the business rules as rows: `dictionary.csv` (what each field means, its type and allowed list, and
  whether sources may disagree about it), `rules.csv` (legal stage and task moves, and guards such as "a deal over the
  approval limit needs a sales manager"), `computed.csv` (account totals, restated and overdue flags), `views.csv`
  (saved deal views), `app.csv` (title, approval limit, today's date).
- `pack/make_sample.py` writes `pack/rows.csv`: about 390 rows in 14 dated batches from several sources (HR roster,
  CRM export, web form, enrichment bot, partner portal, page users), with planted bad changes.
- `engine/` is the row engine from the finance template, with the changes listed in `CHANGES.txt`.
- `app/app.js` draws the screens. Every change goes through `core.commit()`.
- `build.py` runs the engine and writes one offline file, `out/app.html` (no CDN, no network).

## The four guarantees, and where each is enforced

1. Conflicts are held, not overwritten. A fact marked `disagree=hold` in the dictionary (amounts, dates, revenue, headcount,
   contact details, region, industry, lead source) cannot be replaced by a different source. The new value is held as
   HOLD-CONFLICT with both sources named. A person resolves it on the Holds page or on the deal or account: "Use held value" or
   "Keep current value". The resolution is a new row with the resolver's name as its source. Within one batch, the
   kernel's existing rule holds both values. Seeded examples: Kestrel revenue (CRM vs enrichment bot), Pinecrest headcount,
   Cobalt headcount, Helen Ruiz's phone (CRM vs web form), and two amounts for one deal in one late file.
2. Values outside a declared list are held with a reason. The kernel checks every code against its `allowed` list, for
   imported and seeded rows alike. Seeded examples: region "Antarctica", stage "Verbal commit", and a blank name (no declared
   blank meaning). Stage and status moves that break `rules.csv` are held too, with the rule's message.
3. Every value records its source, origin and time learned. Each stored row has these; the record page shows "from <source>" beside each
   field, and the audit trail lists every value, including the ones it replaced.
4. Signed-off values stay visible. Closed-won deals stamp `signed_amount`, `signed_by` and `approver` at sign-off. If the
   amount later changes, the deal is flagged "Restated" and shows the signed value beside the current one. Fernhill
   (signed at $130,000, now $146,000) is the seeded example. The time slider shows the earlier, unrestated state.

## How to run it

    cd app
    python3 build.py          # writes out/app.html
    open out/app.html         # or any browser; works from file://

Choose "Acting as" in the top bar to switch users. Sales managers (Dana Whitlock) can sign off large deals; a rep cannot
sign off a deal they own, or one over the approval limit.

## How to test it

    cd app
    node test.js             # rebuilds, then runs 46 Playwright checks (uses the `playwright` package already installed)

The checks cover the four guarantees, the sign-off and approval rules, creating a deal and a task, reload persistence (the
store is replayed from the browser's local storage), search and saved views, and parity between the Python engine and the
browser's computed fields (113 values). Last run: 46 passed, 0 failed.

## Time

About 8 minutes of wall-clock time (19:43 to 19:50 UTC), including reading the template, the engine changes, the pack, the screens and the tests.

## What I'd add next

- A proper "keep both" resolution (record a second, labelled value instead of choosing one) and bulk resolution.
- Approval queues for proposed (inferred) values, with the bot's suggestions shown beside the stored value.
- Leads and conversion, activity timelines per contact, and email/calendar capture as sources.
- Access control by role (reps see their own accounts), which the engine does not yet enforce.
- Converting the page's local store to a server-backed file store (the kernel supports it) with a single writer.
- A longer time test: replay every batch and check that the pipeline totals match the recorded totals at each step.

## Maintenance phase (tickets T1 to T13)

What was added after go-live, and where it lives:

- app/domain.js: business logic added after go-live (lead conversion and import, quote approval chain, territory access, closing rules, Public Sector rules, Sales Territory / Booking Entity, pipeline as of a date, quarter-end fast-track, enrichment feed). Checks run inside the store's gate through the `check` hook in engine/rowcore.js, so page edits, imports and replays all pass the same door.
- pack/: policy.csv (approval thresholds by effective date), stages.csv (stage order and default probability), migrations.csv (retired stage names), aliases.csv (import cleaning and country to team), retail_expo.csv and enrichment.csv (sample files). New record kinds: lead, quote, approval, exception, fasttrack.
- Users now have a manager and a territory list (pack/make_sample.py). Access control is a view and edit control inside a single offline page, not security: every browser holds all the data.
- Tests: `node test.js` runs the original checks and then `node test_maint.js` (one block per ticket; `node test_maint.js T7` runs one).
- The app date (app.csv `today`) is a demo clock; tests move it with window.crm.setToday(). Approval policy and pricing exceptions are judged on the date a quote's price was last set.
