# Maintenance log

## T1: Awaiting Caller should not count against the SLA
- Status: done
- Start 20:45 UTC, end 20:51 UTC
- Added an on-hold reason code `hold_type` (Awaiting Caller / Awaiting Vendor / Awaiting Change / Other); only the reasons listed in app.csv `pause_reasons` pause the clock. Paused periods are derived from the store's history (both engines), so closed incidents are re-measured with no data rewrite; new computed fields sla_due, paused_h, remaining_h; SLA clock card on the incident lists every hold with start/end and paused/running.
- Limits: the two seeded legacy holds have free-text reasons only (both vendor/supplier waits) so they stay counted. The app's "today" is still fixed in app.csv (2026-12-03T17:00) while page actions are stamped with real time, so live clocks on newly created incidents don't advance; pre-existing, not changed here, but it needs a decision before SLA numbers are trusted.

## T2: Load the server and laptop inventory into the CMDB
- Status: done
- Start 20:51 UTC, end 20:53 UTC
- CMDB screen gains "New item" and "Load from the asset spreadsheet" (paste CSV). Each row is checked first: blank name/tag, unknown class, unknown status and blank or unknown criticality are rejected with a plain reason; an exact duplicate asset tag is loaded once; case-only differences fold to the standard value (class, criticality, and locations already in the CMDB). Only fields that differ from the stored value are sent, through the existing gate, so a hand-entered value that disagrees (SRV-DB-01 London vs Dublin) is held as a conflict and shown in the load result and in Exceptions. A re-load does not create new items or repeat a conflict that is already waiting or was already turned down. New fields: asset_tag, serial_number, owner_email, criticality; ci_status gains "In stock" (In Use -> Operational). Incidents get a searchable "Link affected item" action.
- Decisions to confirm: blank criticality (A-10032) is rejected rather than guessed, because T3 relies on it. Owner emails are stored as text; they are not checked against the people directory (the directory uses a different email domain), so A-10031's former employee is NOT flagged. The paste box is fine for this batch; 4,000 rows go through one gate commit and I have not timed it at that size.

## T3: Normal changes to high-criticality systems need CAB approval
- Status: done
- Start 20:53 UTC, end 20:55 UTC
- New status "CAB review" between the existing approval and "CAB approved" (= scheduled). Rules (rules.csv guards) route a Normal change whose affected item has criticality High to CAB after team lead approval, and block Pending CAB -> CAB approved and CAB approved -> Implementing without a CAB approval. CAB members (new person field cab_member; Ingrid, Bashir and Wei seeded as a config batch) can approve, reject, or send back with a question; the requester sees the question and resubmitting returns it to CAB. An approval trail on changes and requests lists every step, who and when, read from the store's own status history.
- Notes: the existing status "Pending CAB" is really the team lead approval step; I kept the stored value (renaming would rewrite history and saved views) but the button now says "Submit for approval". CAB membership was assumed; please confirm who sits on CAB. Existing CIs have no criticality yet ("not assessed"), so no existing change is pulled into CAB until someone sets criticality on them.

## T4: Partner contractors should only see their own work
- Status: partial
- Start 20:55 UTC, end 21:00 UTC
- New role "Partner agent" (Pat Byrne seeded), new group "Partner Desktop" (incidents and, newly, requests get a fulfilment group). For a partner the page's state is filtered to Partner Desktop incidents and requests, the CIs linked to them, their comments, people and KB; lists, search, dashboard and recent activity all read that filtered state; opening any other record says "Access refused"; Changes, Exceptions, Audit and Rules are hidden; writes are checked before the gate (no change/CI writes, no approval fields, only Partner Desktop tickets) and rules.csv stops a partner being set to work a non-partner incident. Internal roles are unchanged (tested).
- Why partial: this app is a single HTML file that carries the whole store, and "Acting as" is a dropdown, not a login. The restriction holds in the UI and its write path, but a partner who has the file can switch identity or read every incident (HR, security) in developer tools. Meeting the actual requirement needs real authentication and server-side filtering of what is sent to the browser. That is an architecture decision, not something to fake in this page.

## T5: Category and Subcategory
- Status: done (with a data mismatch noted)
- Start 21:00 UTC, end 21:02 UTC
- New lookups.csv (pairs, and a legacy-value map) read by a new lookup() expression function in both engines; subcategory field; computed Category / Subcategory / "Original category (before the split)" so old records, including closed ones, are mapped without rewriting the stored value. New incident form and the incident's facts editor use dependent dropdowns and require both fields. New Reports screen with "Incidents by category" (no unmapped bucket).
- Mismatch: this app's category list had 7 values (Hardware, Software, Network, Access, Email, Security, Other), not 40, and "Password Reset", "PC Hardware", "Laptop Broken", "Desktop" never existed in its data. I put the ticket's four mappings in the table (tested through lookup()) and mapped the real old values (Email -> Software/Email, Security -> Other/Security, the rest -> <same>/General). Please confirm the real value list and the "General" subcategory choice.
- Behaviour changes: category is now on_conflict=update (re-categorising by a second person was held as a conflict, which would block the clean-up). Email and Security stay in the dictionary's allowed list so saved page history replays unchanged; the UI no longer offers them. Updated one existing test step to pick a subcategory, because the field is now required.

## T6: P1 resolution target 8h -> 4h
- Status: done (one setting to confirm)
- Start 21:02 UTC, end 21:04 UTC
- app.csv: sla_p1=4, sla_p1_before=8, sla_p1_effective. The P1 target is chosen by when the incident became P1 (its opening time, or the time impact/urgency was last changed if that was after creation), so an upgrade after the date gets 4h and old P1s keep 8h. New "SLA compliance by month" report groups each month's incidents by priority and the target actually applied.
- To confirm: the ticket says "1 March" with no year, and says the current target is 8h, but this app was already configured with P1 = 4h. I set the date to 2026-03-01 so nothing users see today changes; if the policy really starts 1 March 2027, change sla_p1_effective (current P1s would then move to 8h). The app has no response-time SLA, so "P1 response stays 15 minutes" had nothing to change. P2-P4 unchanged.

## T7: Access requests need line manager approval
- Status: done (reminder is on-screen only)
- Start 21:04 UTC, end 21:06 UTC
- New catalogue item "Application access" with an application field; people get a line manager (seeded from an assumed org chart). Such requests start as "Awaiting manager approval"; rules.csv only lets the line manager of requested_for (not the requester) approve or reject, rejection needs a reason, closes the request (Declined) and shows the reason on the record and trail; the ordinary approval path and "Send for approval" are blocked for this catalogue. Managers get an "Awaiting my approval" view. A reminder is computed after 3 UK business days (new calendars.csv / holidays.csv "Business days (UK)").
- Limits: the app has no email or notification channel, so the "reminder sent" is a flag on the request and in the manager's list, not a message. Who manages whom was invented for the seed data; it should come from HR. Also fixed a parser bug in expr.js (a string literal ")" or "," inside a function call broke the parse).

## T8: What an incident looked like at a past time, and who changed priority
- Status: done (trust caveat)
- Start 21:06 UTC, end 21:08 UTC
- Incident workspace: "As it was at" (YYYY-MM-DDTHH:MM, UTC) replays the store to that moment and shows priority, status, assignment group, assignee and SLA due as they were. Reports: "Priority downgrades" replays every impact/urgency change through the same priority formula and lists each lowering with who (the row's source), when, old and new priority; date filter (default last 90 days) and CSV export. The store is append-only in the code (values are superseded, never edited); the "Reset demo" button, which wiped all page history for anyone, is now shown only to the service desk lead. Updated the existing reset test step to act as the lead first.
- Caveat for audit: page changes live in each browser's localStorage and are replayed from there, so a technically able user can still alter or clear their own browser's copy. For evidence that goes to a customer, the history needs to be held server-side. Times are recorded time in UTC; the screen says so.

## T9: Interim CFO's access requests skip manager approval for 30 days
- Status: done
- Start 21:08 UTC, end 21:10 UTC
- Approval exceptions are records (kind "exception": person, scope, reason, authorised by, first and last day), not code. A rules.csv start rule lets an Application Access request begin in Fulfilling only when it cites an exception that covers that person, that catalogue and the request's opening date; the request form applies an active exception automatically. Exempted requests show "Exempted under EXC0001, authorised by Rosa Lindgren (CIO); exception ends 2027-01-05". People can have a designated approver used when there is no line manager (Dana -> CEO). New "Approval exceptions" admin screen lists active, upcoming and expired exceptions, reason, authoriser, dates and the requests handled under each; the service desk lead can record new ones.
- Assumptions to confirm: start Monday 2026-12-07, 30 days inclusive to 2027-01-05; CEO "Marcus Hale" and CIO "Rosa Lindgren" are placeholder people I added; Dana is given the Manager role. The list's active/expired state uses the app's fixed "today" (2026-12-03), so Dana's exception shows as "upcoming" until then.

## T10: SLA timers follow each country's business hours and holidays
- Status: done (holiday tables need an owner)
- Start 21:10 UTC, end 21:13 UTC
- calendars.csv (UK 08-18, Germany 07-17, Singapore 09-18, each with its UTC offset and EU summer time where it applies) and holidays.csv; people get a country (blank = UK). The incident's calendar is computed from the caller (P1 = 24x7), so changing the caller recalculates the due time; incidents get a "Change caller" action and the SLA card names the calendar and why. Both engines share the same minute-level arithmetic (the Python/browser parity check still passes on all seeded values).
- Behaviour change: P2-P4 clocks were wall-clock 24x7 before (the ticket assumed UK hours); they now count UK office hours, so existing SLA results move. I updated my own T1 test expectations to the UK calendar for that reason. Stored times are UTC and due times are shown as UTC.
- Needs follow-up: holiday lists are typed in for 2026-2027 and should be checked against official sources and owned by someone; Singapore's lunar and Islamic holidays (Chinese New Year, Hari Raya, Deepavali, Vesak) are NOT included because I could not confirm their dates offline. Katrin Vogel (Germany) and Arjun Nair (Singapore) are sample callers I added; real countries should come from HR.

## T11: Split "Close Code" into Resolution Method and Root Cause
- Status: done (with a data mismatch noted)
- Start 21:13 UTC, end 21:16 UTC
- New coded fields resolution_method and root_cause, plus a free-text problem reference. Resolving (and closing) a new incident needs a Resolution Method; Root Cause is optional unless a problem is linked (rules.csv guards; records closed under the old Close Code still pass so history replays unchanged). Old Close Codes map through lookups.csv (table close_code) into computed "Resolution method" / "Root cause"; the stored Close Code is never rewritten and shows as "Close Code (original)". Unclear values go to a "Close Code needs review" view where the service desk lead assigns a method and/or cause. New Resolution methods and Root causes reports, each counting only its own values (review items are excluded and counted in a note).
- Mismatch: this app's Close Code list was Fixed / Workaround / Duplicate / User error / No fault found / Cancelled by caller; "Rebooted", "Faulty patch" and "Capacity" never existed in its data. Their mappings are in the table (tested through lookup()). I sent "Fixed" and "User error" to review because neither says clearly how it was fixed or why; if the business is happy to treat "Fixed" as a method, it is a one-row change. There are no problem records in this app, so "linked to a problem" is a typed reference, not a real link.
- Updated two existing test steps from the old Close Code dropdown to the Resolution Method dropdown.

## T12: Emergency changes skip CAB but are reviewed afterwards
- Status: done
- Start 21:16 UTC, end 21:18 UTC
- An Emergency change can go Draft -> Implementing (rules.csv) once an on-call emergency approver (new rota flag; Bashir and Wei seeded) and how they authorised it ("by phone 02:10") are recorded, with an engineer and a backout plan, whatever the item's criticality. implemented_at is stamped; the change shows "Emergency path" and a review deadline 2 UK business days later; only CAB members can record the review (Justified / Not justified plus a comment, who and when); Completed -> Closed (new for changes) is blocked for emergency changes until that review exists. "Emergency reviews overdue" view and an "Emergency changes" report with date range and CSV export (approver, implementation, review date, outcome).
- Notes: the on-call rota is assumed; "overdue" is judged against the app's fixed "today". Normal changes can now also be closed after Completed, which they could not before.

## T13: The nightly asset feed keeps undoing our corrections
- Status: done
- Start 21:18 UTC, end 21:20 UTC
- The spreadsheet load now commits with holdAgainst=['supplied'] (new generic gate option): a feed value that differs from a value a person entered is held as a conflict (never applied), while values that only feeds have set (this feed or an older one) update normally and agreeing rows change nothing. The load result lists each disagreement with both values and sources; the CI workspace gets a "Disagreements with feeds" card with Keep / Use buttons and, once decided, the decision, who and when (the existing resolveHold record). A value that was already turned down is reported as such on later loads instead of being re-raised every night.
- Behaviour notes: a person editing a feed-supplied value is still held as a conflict until someone accepts it (original design, existing test kept), so a hand correction is two clicks. The feed-over-older-feed change means the spreadsheet can now update facts first loaded by the 2026-11-24 asset import without asking. Updated NOTES.md and CHANGES.txt.

## Across all tickets: things the owner should decide
- The app has no server and no login: "Acting as" is a dropdown, the whole store ships in the page, and page history lives in each browser's localStorage. That is why T4 is partial and why T8's audit trail and T9's exception records are only as trustworthy as the browser that holds them.
- "today" is fixed in app.csv (2026-12-03T17:00) while page actions are stamped with real time. SLA clocks, reminders (T7), exception states (T9) and review deadlines (T12) are judged against that fixed date. That suits a demo, but a live service needs a real clock.
- Several tickets described values this app never had (40 categories, "Rebooted"/"Faulty patch" close codes, a current P1 target of 8h, UK business hours already in use). I built against the real data and named each gap in its entry above.
- Tests: `node test.js` runs 217 checks (92 original + 125 new), all passing. Existing tests changed only where a ticket changed the behaviour: subcategory now required (T5), the reset button is for the lead only (T8), and Resolution Method replaced Close Code in the resolve form (T11).
