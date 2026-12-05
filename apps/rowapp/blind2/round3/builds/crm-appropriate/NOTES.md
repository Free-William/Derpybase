# Harbor CRM: notes

A small Sales Cloud-style CRM: accounts, contacts, opportunities (a stage board with a weighted pipeline), activities
(calls, emails, meetings, tasks), a home dashboard, and a data-quality screen. All sample data is invented.

## What I built

- `crm.py`: the data layer. Every write goes through DERPYBase's reference kernel (`derpybase_mini`, the copy in
  `../derpybase/finance-close/engine/`): `stage()` then `admit()`. The kernel is the gate. Attributes need an approved
  dictionary term, codes must be in their list, a blank needs a declared meaning, and a wrong-type value refuses the
  whole save. Each change is kept with its source and origin, and replaced values are archived, not deleted.
- `server.py`: a Python standard-library HTTP server. It serves `index.html` and a small JSON API. A refused write
  returns HTTP 422 with the kernel's reasons and changes nothing.
- `index.html`: one page of plain HTML, CSS and JavaScript. No CDN, no network.
- `seed.py`: loads the invented sample data through the same gate. One opportunity gets an assistant-drafted close
  date with origin "inferred", which stays proposed until someone approves it.
- `test.js`: Playwright tests (38 checks). Starts its own server on a scratch store, so it never touches `crm.sqlite`.

## How to run

```
cd app
python3 server.py                  # http://127.0.0.1:8765, store in app/crm.sqlite, sample data on first run
python3 server.py --port 9000 --store /some/where/else.sqlite
python3 seed.py path/to/store.sqlite   # load sample data into a store file by hand
```

Requires Python 3.9 or later. Nothing to install for the app.

## How to test

```
cd app
node test.js
```

Needs Node and the `playwright` package already available (`require('playwright')`). It does not install anything.
Last run: 38 passed, 0 failed, about 3 seconds.

What the tests cover:
- API and gate: sample totals; a wrong-type amount refused with nothing left behind; an off-list stage held while the
  rest of the record saves; an impossible date refused; a blank with a declared meaning admitted; a blank with no
  meaning held; an assistant draft shown as proposed; approve works once and is refused the second time.
- Screens: dashboard tiles and the banner, account search and detail, adding a contact, moving a deal on the board,
  the form showing a kernel refusal, ticking an activity done, approving from the data-quality screen, no page errors.
- Persistence: a restarted server reads the same file, and the audit trail records the acting user.

## Time taken

About 4 minutes of wall-clock time from the first command to a passing test run. That is well under the 30 to 45
minute budget. The scope is deliberately small.

## Limits and choices to know about

- The reference kernel does not check transitions between stages (the finance-close pack's `rules.csv` does that
  for its own app). Any stage in the list can move to any other.
- Relationships (contact to account, deal to account, activity to record) are plain reference fields holding an
  ID. The kernel's `edge:` entities are not used, and edges skip the gate in the kernel (see its Known limits).
- The UI uses `origin = supplied` for every change a person makes, which the default policy auto-approves. The
  kernel does not record who staged a row separately from its origin, so any caller can claim "supplied".
- The HTTP server is single-threaded and runs one connection. That fits a single-user demo. Concurrent users would
  need the kernel's file-store locking exercised through a threaded server, which I did not test.
- No access control, no audience filtering, no sensitivity zones (the kernel has none).
- The finance-close `rowapp` engine (pack-driven screens) is not used. It is built for finance closes, and turning
  it into a CRM would mean a new pack and a new shell rather than a small change.

## What I'd add next

1. Stage transition rules as data (for example, Closed Won needs an amount and a close date), using the same
   approach as the finance-close `rules.csv`.
2. Real edges for relationships, with cardinality checks, so the gate covers links too.
3. Proper "who staged this" recording, so origin cannot be claimed by the caller.
4. A threaded server and a two-process test of concurrent saves against one file.
5. Import from CSV through `stage()`, with a preview of holds before admitting.
6. Activity timeline and email/call logging from an inbox connector, with drafted notes landing as "inferred".
