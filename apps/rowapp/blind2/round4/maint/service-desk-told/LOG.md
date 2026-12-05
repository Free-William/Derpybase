# Change log (service desk maintenance)

## T1: Incidents waiting on the customer still show as SLA breached
- Status: done
- Start: 2026-12-04 20:44:58 UTC  End: 2026-12-04 20:49:19 UTC
- The app had no SLA timer at all, so I added one: resolution SLA derived from the incident's field history (UK 08:00-18:00 + bank holidays; P1 24x7; P2 10h, P3 30h, P4 50 business hours - targets assumed, please confirm). New `hold_reason` field; only "On Hold - Awaiting Caller" pauses the clock; SLA card shows paused periods with start/end. Because it is computed from history, closed incidents get the corrected result automatically.
- Note: the existing rule that an edit by a *different person* is held as a conflict still applies to incident status changes; that will hurt day-to-day working and should be reviewed.

## T2: Load the server and laptop inventory from the asset spreadsheet into the CMDB
- Status: done
- Start: 2026-12-04 20:49:24 UTC  End: 2026-12-04 20:50:51 UTC
- Added a CSV loader on the Import page (rows matched by asset tag, then name; values go through the existing ingest so a differing value is held as a conflict, never overwritten). Rejected rows, duplicate rows, warnings (blank owner/criticality) and conflicts are listed with plain reasons. Case variants map to the standard value. New CI fields asset_tag, serial_number, criticality, owner_email; class "Laptop", statuses "In Use"/"In Stock" and city locations added (legacy LON1-style codes kept valid so existing CIs still validate). Open holds are now de-duplicated so reloading a file does not pile up the same conflict. Incidents get a `ci` link field; lists have a search box. Fresh demo data now includes SRV-DB-01 (London, High).
- Not done: owner emails are not checked against a staff directory (e.g. former.employee@ loads); nothing in the app knows who has left.
## T3: Normal changes to high-criticality systems need CAB approval
- Status: done
- Start: 2026-12-04 20:50:51 UTC  End: 2026-12-04 20:51:54 UTC
- Added a staff directory with roles (team lead, CAB, admin), a `ci` link on changes, and an approval workflow kept as append-only events: submit -> team lead -> CAB (only for Normal changes whose CI is High criticality, decided at team-lead approval) with approve / reject (reason required, cancels the change) / send back with question -> requester resubmits to CAB. Normal changes cannot move to Scheduled or Implement until approved. Approval card shows each step with who/when/comment. No self-approval.
- Note: roles for the six existing users are my assumption and need confirming. Existing changes already past Authorize are left as they are (the rule applies to new moves only). The old generic "Sign off" button is kept.

## T4: Contractors from our managed-service partner should only see their own work
- Status: done
- Start: 2026-12-04 20:51:59 UTC  End: 2026-12-04 20:53:43 UTC
- Added partner role (two partner users, "Partner Desktop" group). Partners see only incidents (and later requests) assigned to Partner Desktop in lists, search and record links (new #incident/ID links; others show "Access refused"); writes are refused server-side in update() too. Changes, Held, Import and Audit log are hidden; no sign-off/approval; CMDB shows only CIs linked to their tickets, read-only. Internal users unchanged.
- Caveat: this is a single-page app with a user picker and localStorage, so "login" and access control are only as strong as the browser; real enforcement needs a server and real authentication.

## T5: Replace the single "Category" list with Category and Subcategory
- Status: done
- Start: 2026-12-04 20:53:46 UTC  End: 2026-12-04 20:56:03 UTC
- Category is now Hardware/Software/Network/Access/Other with a dependent Subcategory (both required on new incidents; subcategory must belong to the category). Old values are mapped on read via a mapping table (e.g. Password Reset -> Access/Password, Desktop and PC Hardware -> Hardware/Desktop); stored history is not rewritten, and the record shows "original category". If a person re-categorises an old incident the original is kept in a read-only legacy_category field. New Reports page with "Incidents by category" using the mapped values. Saves now only send fields the user actually changed (compared to what was displayed).
- Assumptions: the app only had 6 category values, not 40; only those plus the ticket's examples are mapped. Any other old value shows under "Unmapped" until added to the table. Fresh demo seed data was moved to the new pairs. Re-categorising an imported incident is still held as a conflict by the existing different-source rule.

## T6: P1 resolution target reduced from 8 hours to 4 hours
- Status: done
- Start: 2026-12-04 20:56:06 UTC  End: 2026-12-04 20:56:54 UTC
- SLA targets now support dated policy changes. P1 = 4h (24x7) when the incident took its current P1 priority on/after the effective date, otherwise 8h; always measured from opening. P1 response target 15m shown on the SLA card. New "SLA compliance by month" report (by month opened, with the target each group was measured against).
- Assumption to confirm: the ticket says "1 March" without a year; as it is now December 2026 I used 1 March 2027 00:00 UTC (one constant, SLA_POLICY_CHANGES). Response time is taken as the first status change away from New.

## T7: Access requests need the requester's line manager to approve before fulfilment
- Status: done
- Start: 2026-12-04 20:56:59 UTC  End: 2026-12-04 20:58:33 UTC
- The app had no service requests, so I added a Requests module (catalogue item, requested by / for, status, group). Application Access requests go to "Awaiting Manager Approval" with the approver = line manager of the person getting access (from the staff directory); fulfilment status changes are refused until approved. Only that approver can approve/reject; rejection needs a reason, closes the request ("Closed - Rejected") and notifies requester and recipient. Reminder to the manager after 3 UK business days, sent once. Notifications are recorded on the request (there is no email in this app).
- Behaviour change: status / state / on-hold reason edits by a person now apply directly (history keeps who) instead of being held as a person-vs-person conflict, which made workflow unusable. Imports/automation changing those fields are still held. Existing test for held edits (priority) unchanged and passing.

## T8: Show what an incident looked like at a past date, and who changed priority
- Status: done
- Start: 2026-12-04 20:58:39 UTC  End: 2026-12-04 20:59:59 UTC
- Incident page has an "as at" picker that replays the event log to that moment and shows priority, status, group and the SLA due time as it was then (read-only). New "Priority downgrades" report (default last 90 days, date-range filter, CSV export) built from the append-only history: who, when, source, from, to. There is no edit/delete path for history; new events are now hash-chained and the report shows an integrity check that flags altered/removed events.
- Limits: events written before this change have no hash, so only later history is tamper-evident; the hash is not cryptographic and the data lives in the browser, so for audit-grade trust the log needs a server-side store.

## T9: Let the interim CFO's access requests skip manager approval for 30 days
- Status: done
- Start: 2026-12-04 21:00:02 UTC  End: 2026-12-04 21:01:09 UTC
- Added a general "approval exception" record (person, rule, reason, authorised by, recorded by, start, end; 1-90 days) that only administrators can create, and an admin-only Exceptions page listing active/expired/upcoming ones. An Application Access request for a person with an active exception goes straight to Approved and is clearly marked "Approved by exception" with id, authoriser, recorder and end date. Staff directory gained Dana Whitfield (no manager, designated approver = CEO), the CEO and the CIO; after the window her requests route to the CEO.
- The exception itself is not pre-loaded: an administrator must record it (start Monday 2026-12-07, 30 days, authorised by the CIO), so the audit trail shows who entered it. Exceptions cannot be revoked early yet.

## T10: SLA timers should follow each country's business hours and public holidays
- Status: done
- Start: 2026-12-04 21:01:12 UTC  End: 2026-12-04 21:02:29 UTC
- Added Germany (07:00-17:00 Europe/Berlin) and Singapore (09:00-18:00 Asia/Singapore) calendars next to the UK one, each with its own holiday list, computed in the office's own time zone (DST-safe). The calendar comes from the caller's location in the staff directory; P1 stays 24x7. Because the SLA is derived, changing the caller recalculates the due time, and the SLA card names the calendar and the caller it came from. Approval reminders (T7) now use the approver's calendar. Caller can be anyone in the directory.
- To confirm: holiday lists cover 2026-2027 only and must be maintained yearly; Germany uses nationwide holidays only (no regional ones); Singapore 2027 lunar/Islamic dates are provisional. People without a known location fall back to UK.

## T11: "Close Code" has meant two different things and needs to be split
- Status: done
- Start: 2026-12-04 21:02:32 UTC  End: 2026-12-04 21:03:52 UTC
- New incident fields Resolution Method and Root Cause (fixed lists), plus Problem reference. Resolving/closing requires a Resolution Method; Root Cause is required when a problem is linked. The old close_code is kept as a read-only "original close code" and classified on read: values that are clearly one or the other (exact or listed synonym) show in that field; anything else is in a new "Needs review" list where a team lead assigns it (writes the new field, original untouched). Separate Resolution methods and Root causes reports.
- Notes: the current app had no Close Code field, so the classification applies to close_code values arriving from legacy data/imports. The value lists and synonyms are my guesses and need the two teams to confirm. Tests for T1/T6 that close incidents now pass a Resolution Method (behaviour changed by this ticket).

## T12: Emergency changes may skip CAB but must be reviewed afterwards
- Status: done
- Start: 2026-12-04 21:03:56 UTC  End: 2026-12-04 21:05:52 UTC
- Emergency changes: anyone can record the on-call emergency approver (must hold the new "emergency" role) and how it was given (Phone etc.); without it the change cannot move to Scheduled/Implement; no CAB step. The change shows "Emergency path used". From the first move to Implement, a post-implementation review is due within 2 UK business days; a CAB member records Justified / Not justified with a mandatory comment, and the change cannot be Closed until that exists. Reports: "Overdue emergency reviews" and "Emergency changes" (date range on implementation date) with approver, implementation date, deadline, review date and outcome.
- Assumptions: emergency approvers are Taddeo Orvik and Ilse Brannigan (to confirm); the 2-business-day deadline uses the UK calendar.

## T13: The nightly asset feed keeps undoing our corrections
- Status: done
- Start: 2026-12-04 21:05:56 UTC  End: 2026-12-04 21:07:15 UTC
- Root cause: under the original rule a person's correction of a feed-supplied value was itself held as a conflict, so corrections were awkward and easy to lose. Now a person's edit overrides a value that came only from a feed/automation (recorded as person-entered, with the overridden value kept). A later feed value that disagrees with a person-entered value is held for a decision and listed in the load result and Held page with both values and both sources. Keep/accept records who and when. If someone chose "keep current", the same feed value is not raised again while the stored value is unchanged; the load result lists it as previously decided instead of dropping it silently. Agreeing rows and fields nobody hand-entered load as before.
- Behaviour change: rule 1 in NOTES.md now applies only between equals (feed vs feed, person vs person). Person vs automation on incidents follows the same "person wins" rule. All original tests still pass.

