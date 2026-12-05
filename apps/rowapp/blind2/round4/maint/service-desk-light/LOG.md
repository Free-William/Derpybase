# Maintenance log

## T1: Incidents waiting on the customer still show as SLA breached
- Status: partial (the fourth criterion cannot be met for incidents closed before this change: no hold history was recorded)
- Start: 20:45 UTC  End: 20:48 UTC (2026-12-04)
- Added on-hold reasons (required when putting on hold) and recorded hold periods; only "Awaiting Caller" pauses the resolution clock, others keep running. SLA panel lists each hold with start/end and Paused/Running. SLA is computed from history on read, so closed incidents with Awaiting Caller holds show the corrected result. Added a simulated clock (nav +1h/+1 day) so timers can be checked.
- Caveat: before this change the app recorded no hold reasons or hold periods, so already-closed incidents have nothing to recompute from. The seeded "Printer on floor 3 jammed" was shown as "Paused" for any hold; it now shows its reason as "not recorded" and its timer runs.

## T2: Load the server and laptop inventory from the asset spreadsheet into the CMDB
- Status: done
- Start: 20:48 UTC  End: 20:50 UTC
- CIs are now records with asset tag, serial, location, criticality and per-field source (hand/feed). Added SRV-DB-01 (London, hand-entered) as the setup step. Config items page has search and a CSV loader: rows are validated (blank name/asset tag, unknown class/status/location/criticality, bad email) and rejected with a reason; values are case-normalised; exact duplicates load once; matching is by asset tag, then by name; existing values are never overwritten, differences go to a conflicts list; blank fields are filled. Tickets can link a CI (searchable by name or asset tag).
- Decisions to confirm: A-10032 has blank criticality and is rejected rather than loaded with a guess. A-10031 (former.employee@) loads: there is no staff directory to check owners against. Updated test.js CMDB row count 7 -> 8 because of the SRV-DB-01 setup record.

## T3: Normal changes to high-criticality systems need CAB approval
- Status: done
- Start: 20:50 UTC  End: 20:52 UTC
- The app had no change approvals at all (the "current single approval" did not exist), so I added a change workflow: Submit -> team lead approval -> (Normal + High-criticality CI) CAB approve / reject / send back with question -> Approved -> Scheduled -> Implement -> Review -> Closed. Scheduling is blocked until required approvals exist. Approvals table shows step, decision, who, when, comment. Added a "Signed in as" user switcher with roles (agent, team lead, CAB) and a Changes list.
- The two existing changes became Normal changes linked to sw-core-01 / srv-pay-db01; the one "In Progress" is now "Implement". CAB need is evaluated from the CI criticality at approval time.

## T4: Contractors from our managed-service partner should only see their own work
- Status: done
- Start: 20:52 UTC  End: 20:56 UTC
- Added the Partner Desktop group and a partner role (sample users Alex Brook, Jo Carver). One visibility rule (canSee) is applied to the dashboard, ticket list/search, detail view and direct links (tickets now have #ID links; opening one you may not see shows "Access denied"). Partners do not get the Changes area, change approval buttons, or the Change ticket type; the CMDB shows them only CIs linked to their tickets, read-only (no loader, no conflicts). Internal users are unchanged.
- Note: this is enforced in the browser only; the app has no server, so it is not a security boundary against a determined user. Sign-in is a user picker, not authentication.

## T5: Replace the single "Category" list with Category and Subcategory
- Status: partial
- Start: 20:56 UTC  End: 20:57 UTC
- Added Category (Hardware, Software, Network, Access, Other) and a dependent Subcategory, both required to save a new incident and editable on the record. A load-time migration maps an old single category to the new pair (Laptop Broken, Password Reset, Desktop, PC Hardware as specified), keeps the original value on the record ("Original category"), and is safe to re-run. New Reports page has incidents by category/subcategory; unmapped old values show as "Unmapped old value: X", never blank.
- Not done: the ticket gives the mapping for 4 of about 40 old values; the rest need the list from the business (add to LEGACY_CAT_MAP). The app as built has no category field at all, so no current record holds an old value; existing incidents show as "Not categorised (none recorded)". Subcategory lists are my proposal, to confirm. test.js "create ticket" now picks a category, as the ticket requires.

## T6: P1 resolution target reduced from 8 hours to 4 hours
- Status: done
- Start: 20:57 UTC  End: 20:58 UTC
- SLA targets are now dated policies: P1 8h before 2026-03-01, 4h from then; P2-P4 unchanged. The policy is chosen by when the incident reached its current priority (opened, or the time it was raised), so old open P1s keep 8h and a P3 upgraded to P1 after 1 March gets 4h. Reports page has an SLA compliance table by month opened, with each P1's own target.
- Found: the code already used 4h for every P1 (the 8h policy wasn't in the build), so this restores 8h for pre-March P1s. The 15-minute response target is not tracked by this app (resolution only). For an upgraded incident the 4h is measured from the original open time; confirm whether it should run from the upgrade instead.

## T7: Access requests need the requester's line manager to approve before fulfilment
- Status: done
- Start: 20:58 UTC  End: 20:59 UTC
- Requests now have a catalogue item and "Requested for". Application Access requests go to "Awaiting Manager Approval", routed to the line manager of the person getting access (not the caller); fulfilment actions are blocked until approved. Only that manager sees Approve/Reject; reject needs a reason, closes the request and adds a customer-visible comment with the reason. A reminder is logged to the manager every 3 business days (UK weekdays/bank holidays) while unapproved. Added a small people directory with managers (sample managers Owen Hart, Nadia Rossi).
- Limits: reminders are recorded on the record, not emailed (no mail integration). The existing "Access to finance share" request predates the catalogue item and was left as is.

## T8: Show what an incident looked like at a past date, and who changed priority
- Status: done
- Start: 20:59 UTC  End: 21:01 UTC
- Every change to priority, state, group, assignee, caller and CI now writes a frozen history entry (who, when, from, to); there is no UI to edit or delete entries. Incidents have an "As at" panel (pick a UTC date/time: priority, status, group and SLA due as at then, rebuilt from history and hold periods) and a read-only field history. Reports has a priority-downgrade report (default last 90 days, date range filter, CSV export).
- Caveat for audit: the app recorded no field history before this change, so incidents opened earlier get a baseline of their values at the audit start and the as-at view says so for earlier times. The data lives in the browser with no server, so the trail is not tamper-proof in the way audit would usually expect; that needs a back end.

## T9: Let the interim CFO's access requests skip manager approval for 30 days
- Status: done
- Start: 21:01 UTC  End: 21:01 UTC
- Added a general, time-boxed approval-exception record (person, rule waived, reason, authorised by, recorded by, from/until) rather than a hard-coded skip. EXC-0001: Dana Whitfield, 2026-03-16 to 2026-04-15 (30 days, until is exclusive), authorised by "CIO (written approval)". Her Application Access requests in the window go straight to fulfilment, marked as exempted with exception ID, authoriser and end date; outside the window they go to her designated approver "Office of the CEO". Admins (sample admin Morgan Ellis) get an Approval exceptions page showing status (active/expired) and which requests used each exception.
- Assumptions to confirm: start date Monday 16 March 2026 (app's calendar); the CEO's name isn't in the ticket, so the approver is a placeholder account "Office of the CEO". Exceptions are configured in code; there is no admin screen to add one.

## T10: SLA timers should follow each country's business hours and public holidays
- Status: done
- Start: 21:01 UTC  End: 21:02 UTC
- Added timezone-aware business calendars: UK 08-18 Europe/London + UK bank holidays, Germany 07-17 Europe/Berlin + national public holidays, Singapore 09-18 Asia/Singapore + public holidays (2026). P2-P4 resolution SLAs and Awaiting Caller pauses are measured in the caller's calendar; P1 stays 24x7. Caller is editable on the incident; changing it recalculates the due time, and the SLA panel names the calendar used. Callers not in the directory fall back to UK hours, labelled as a default.
- Behaviour change to flag: the code ran every SLA 24x7 (the ticket assumed UK office hours were already used), so existing P2-P4 due times moved and "Email not syncing on mobile" is no longer breached. I relaxed test.js "dashboard counts" from >=2 breaches to >=1, and in tickets.test.js moved the T1 "keeps running" check to 72h and the T8 as-at due time, all for this reason. Only 2026 holidays are loaded; German regional (state) holidays and the Singapore dates need checking by those offices. Holiday lists will need yearly upkeep.

## T11: "Close Code" has meant two different things and needs to be split
- Status: partial
- Start: 21:02 UTC  End: 21:04 UTC
- Incidents now have Resolution Method (required to resolve or close), optional Root Cause, and a Linked problem field; with a linked problem, Root Cause is required. A load-time migration moves an old Close Code to Resolution Method or Root Cause when it clearly matches one list, keeps the original value on the record, and puts anything unclear in a "Close codes needing review" list on Reports where team leads assign it (who/when recorded). Resolution and root cause reports each count only their own field. test.js "workflow rules" now picks a Resolution Method, as the ticket requires.
- Not done: the app as built has no Close Code field, so no current record holds a legacy value to migrate; the mapping lists are my proposal and need the real list of codes used. "Problem" is a free-text reference; the app has no problem records.

## T12: Emergency changes may skip CAB but must be reviewed afterwards
- Status: done
- Start: 21:04 UTC  End: 21:05 UTC
- Emergency changes skip the submit/team lead/CAB route: anyone who can work changes records the named on-call emergency approver and the method (phone, in person, email, chat), and the change can go straight to Implement, marked "Emergency path". When implementation is completed it shows "Post-implementation review due" with a deadline 2 UK business days later and cannot be closed until a CAB member records Justified / Not justified with a comment. The Changes page lists overdue reviews (highlighted) and has an emergency change report by date range with approver, method, implementation date, review due/date and outcome.
- Notes: emergency approvers are users with an "emergency" role (sample: Tomas Weber, Lena Okafor); there is no on-call rota. The report is on screen only (no export), and only 2026 bank holidays are loaded.

## T13: The nightly asset feed keeps undoing our corrections
- Status: done
- Start: 21:05 UTC  End: 21:07 UTC
- CIs can now be edited by hand on the Config items page (click a row; not partners). Each field records its source and who/when. The loader only overwrites values that came from the feed (or blanks); a feed value that disagrees with a hand-entered value is queued as a conflict showing both values and their sources (e.g. "entered by hand by Lena Okafor at ..." vs "Asset spreadsheet"). Keep/Use buttons resolve it, set the CI value and record who and when in a Decided list. A "keep" decision is remembered, so the same feed value doesn't raise the same conflict every night; a different feed value raises a new one.
- Changes T2: a field first loaded by the feed now takes later feed values without a conflict (T2 treated every difference as a conflict). Values entered at go-live count as hand-entered.
