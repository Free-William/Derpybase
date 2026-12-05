# Maintenance log

## T1: SLA paused while awaiting caller — done
Start 20:45:00Z, end 20:47:12Z
- Added hold reasons (Awaiting Caller/Vendor/Change/Problem); only Awaiting Caller pauses the resolution SLA. Hold periods and resolvedAt are stored; SLA panel on the incident shows due/remaining/result and each hold period (start, end, Paused/Running). Closed incidents now get a real Met/Breached from resolvedAt (previously always "Met"; "n/a" if no resolution time exists).
- Added a versioned schema migration (live data is upgraded, not reseeded). Old holds are rebuilt from "State changed to" notes but have no reason recorded, so they are marked "Unspecified (legacy)" and a lead can classify each one, which recalculates the SLA. Incidents on hold at upgrade get a hold start of the upgrade time (real start unknown). Tests: new tests/ folder + run_tests.sh.

## T2: Load asset spreadsheet into CMDB — done
Start 20:47:12Z, end 20:49:11Z
- CMDB now has search, a New/Edit CI form, richer CI fields (asset tag, location, criticality, serial, owner email) and an Import screen (paste or file) that reports created / updated / unchanged / duplicates / rejected (with reason) / conflicts. Values are matched case-insensitively to standard lists. Existing values are never overwritten: blank fields are filled, differences become open conflicts (Keep current / Use feed value, recording who and when). Matching is by asset tag, then by name. Re-loading is idempotent. Incidents can now be linked to a CI (searchable field, refuses unknown CIs).
- Decisions to confirm: A-10032 (blank criticality) is rejected, because criticality drives change approval (T3). A-10023 (no owner) loads with a warning. A-10031 (former.employee@) loads, because there is no staff directory to check it against. The allowed class/status/location lists are my assumption; procurement's full 4,000 rows may need more values added (one constant each).

## T3: CAB approval for high-criticality changes — done
Start 20:49:11Z, end 20:50:22Z
- Changes now have a form and a workflow: Draft → Awaiting Approval (team lead) → Awaiting CAB (Normal + High CI) → Approved → Scheduled. CAB can approve, reject (with reason) or send back with a question; resubmitting goes straight back to CAB. Approval history shows step, decision, who, when and comment. Added a "current user" switcher and a staff/role table (lead, cab, admin). A requester can't approve their own change.
- Assumptions: the app had no approvals before, so Standard/Emergency/low-criticality changes get the single team-lead approval. A Normal change must name a CI to be submitted. A CI with no criticality recorded (all 5 original CIs) is treated as needing CAB rather than skipping it: someone should set criticality on those CIs. Existing change records keep their current state.

## T4: Partner contractors see only their own work — done
Start 20:50:22Z, end 20:52:53Z
- Added assignment groups to incidents and requests (existing records migrated to "Service Desk") and partner accounts (Pat Kowalski, Jordan Reyes; group Partner Desktop). Partners only see their group's incidents/requests in lists, search, dashboard counts and direct links (added #inc/<id> URL routing; other links show "no access"). The Changes menu and actions are hidden and refused, partners can never hold lead/CAB/admin roles, and the CMDB is read-only, limited to CIs linked to their tickets. Internal staff are unchanged.
- Limits: this is an offline single-page app with no server, so these checks are UI/application-level only. Anyone with browser devtools can read localStorage. Real enforcement needs a backend with per-user authorisation, which is outside this ticket. Also hardened a flaky T1 test step.

## T5: Category + Subcategory — done
Start 20:52:53Z, end 20:54:04Z
- Two-level taxonomy (Hardware/Software/Network/Access/Other with dependent subcategories). Both are required on save. A migration maps every existing incident, open and closed, through LEGACY_CAT_MAP and keeps the old value in legacyCat, which is shown on the record as "Original category". Added a Reports area with "Incidents by category" (category + subcategory, all states).
- Changed test.js: creating an incident now has to pick a category/subcategory, because the ticket makes both required. The app only had 6 category values, not the 40 the ticket mentions, so I added the ticket's examples (Laptop Broken, Password Reset, Desktop, PC Hardware) to the map. Any other old value lands in Other / "Unmapped legacy value", visible in the report. The business needs to give me the full 40-value mapping, and the subcategory lists are my draft.

## T6: P1 resolution target 8h → 4h — done (needs confirmation)
Start 20:54:04Z, end 20:55:13Z
- SLA targets are now an effective-dated policy table (SLA_POLICIES). The policy is picked by the later of the opening time and the time the incident took its current priority, so open pre-March P1s keep 8h and a P3 upgraded to P1 after the date gets 4h (still measured from opening). Added an incident field-change history (priority, state, group, assignee and so on) that records who and when. The SLA panel shows the target and the policy name. Added an "SLA compliance" report by month (targets used, met/breached, %, and per-incident rows).
- **Please confirm:** (1) The code had P1 = **1h**, not 8h. I followed the ticket and set the pre-March policy to 8h, which loosens existing P1 targets. (2) "1 March" is taken to be **1 March 2027**, since 1 March 2026 is before go-live. (3) The app has no response-time tracking, so the 15-minute P1 response target is recorded in the policy but not measured.

## T7: Manager approval for access requests — done
Start 20:55:13Z, end 20:57:18Z
- New "Request application access" catalogue form (requested for, application, justification) and a request detail page. The approver is the line manager of the person *receiving* access (a PEOPLE directory with managers was added). The state is Awaiting Manager Approval, and "Start work" is blocked until approval. The manager approves or rejects with a reason in "Waiting for my approval". A rejection closes the request and the reason shows to the requester. Business users can log in through the switcher and only see their own requests/incidents. After 3 business days (Mon–Fri), a reminder is recorded on the request and the approver's list.
- Limits: there is no email or server. A "reminder sent" is an in-app record made the first time the app is opened after the deadline, not an email. The old prompt-based "New" request still works for non-access items. Existing requests were not retro-fitted with approval. If a person has no manager, the request waits and is flagged for the service desk.

## T8: Incident as at a past time + downgrade report — partial
Start 20:57:18Z, end 20:58:45Z
- Each incident has a "View as at" date/time control. It rebuilds priority, state, group, assignee and the SLA due time at that moment by undoing every recorded change made after it. A read-only field history is shown. Entries are append-only and hash-chained, and the UI shows "integrity check passed/FAILED". Added a "Priority downgrades" report (who, when, from, to), with a date range (default last 90 days) and CSV export.
- Partial because of the data: field history only exists from T6 onward. Priority and group changes made in the first 90 days were never recorded, so they **cannot be reconstructed**. The report and the as-at view say so when the period is before tracking began. For the complaint, the last-90-days report will be incomplete. Also, the hash chain shows casual edits but is not tamper-proof in a browser-only app. Audit-grade trust needs server-side, append-only storage.

## T9: Interim CFO approval exception — done
Start 20:58:45Z, end 20:59:58Z
- Built a general approval-exceptions register rather than a special case for one name. It has person, scope, reason, who allowed it, who recorded it, start/end, status (Active/Expired/Revoked/Not started) and the requests that used it. Admins only, with add and revoke (records are never deleted). A migration seeds EX1 for Dana Whitfield: CIO written approval, 7 Dec 2026 to 6 Jan 2027 (30 days). Her requests in the window go straight to fulfilment and show the exception id, the authoriser and the end date. After the window, they go to her designated approver, the CEO (Luca Ferrante).
- Please confirm: her start date (I assumed Monday 7 Dec 2026, UTC) and the CIO's actual name, since the record says "CIO (written approval)". Attach the written approval reference to EX1.

## T10: SLA calendars by caller country — done (needs confirmation)
Start 20:59:58Z, end 21:02:01Z
- Rewrote the SLA due/remaining calculation to walk working windows in the caller's calendar (UK 08–18 Europe/London, DE 07–17 Europe/Berlin, SG 09–18 Asia/Singapore, with weekends and holidays skipped and DST handled through Intl time zones). P1 is always 24x7. Awaiting-Caller pauses (T1) are subtracted from working time. The calendar follows the current caller, so changing the caller recalculates, and the SLA panel names the calendar in use. Callers now have a country.
- **Please confirm:** (1) The app actually ran **24x7** for every priority, not UK office hours as the ticket says. Business hours now apply to all incidents, including closed ones, so past SLA results and reports will change (mostly toward Met). (2) The holiday lists are hard-coded for 2026–2027 only, with national DE holidays only (no state holidays such as Bavaria). The Singapore dates should be checked against the official MOM list. A warning shows once the data runs out. (3) Each person's country is my assumption.

## T11: Close Code split — done
Start 21:02:01Z, end 21:03:35Z
- New Resolution Method and Root Cause fields, plus a Problem reference (PRB…). Resolving or closing requires a Resolution Method. Root Cause is optional, but required when a problem reference is set. A migration sorts any stored closeCode: an exact or unambiguous match (plus a few synonyms such as "reboot") goes to the right field, and anything else (e.g. "Fixed", "Hardware") goes to a "Close code review" list where a team lead assigns it (recorded in history). The original value is always kept and shown as "Original Close Code". There are separate Resolution methods and Root causes reports.
- Changed test.js: resolving now needs a Resolution Method, as the ticket requires. Note: the app as built had **no Close Code field**, and the seed data has none, so the migration only matters if live records really carry closeCode. The value lists are my draft for the two teams to confirm. There is no Problem module, so a "link to a problem" is a reference number only.

## T12: Emergency changes skip CAB, reviewed afterwards — done
Start 21:03:35Z, end 21:05:28Z
- An Emergency draft records the on-call emergency approver (new ecab role: Noor Haddad, Greta Solheim) and the method (Phone/In person/Email/Chat), then goes straight to Implement, even for High CIs. The record shows "Emergency path". "Mark implemented" sets a review deadline 2 UK business days later. The change can't close until a CAB member records Justified/Not justified with a comment, and late reviews are flagged. There is an overdue-reviews list at the top of Changes, plus an emergency-changes report with date range and CSV export.
- Notes: Emergency changes no longer use the T3 team-lead route. The approver is recorded by the requester (a phone call can't be verified), so the record shows who recorded it. Business days use the UK calendar. The existing seeded emergency change (already in Review, no implementation date) has no deadline but can be reviewed and closed. Normal changes still end at Scheduled; there is no implement/close flow for them yet.

## T13: Nightly feed undoing corrections — done
Start 21:05:28Z, end 21:08:28Z
- CIs now record where each field value came from: entered by hand (who, when), loaded from a feed (source, line, when), chosen in a conflict decision, or pre-dating tracking. The feed overwrites only blank or feed-sourced fields. A hand-entered value is kept and a conflict is raised, showing both values and their sources. Resolving either way records who and when and sets the chosen value. A value someone already kept against the same feed value is not re-raised every night, but a *new* feed value raises a fresh conflict and supersedes the old one. The CI page shows each field's source and its conflict history. The import screen has a source selector.
- Note: values that existed before tracking (including everything loaded through T2) are treated as hand-entered. The first feed after this release may therefore raise conflicts for existing differences instead of overwriting them, which errs on the safe side. Also fixed a latent bug: the CMDB/KB search state used window.ciq/kbq, which the browser shadows with the input element, causing page errors on re-render.
- Also in the T13 commit: added tests/t0_upgrade.js, which loads data written by the Day-1 app through every migration and opens every screen with no errors. Made the T1/T5/T11 migration tests run the migration in the page instead of reloading, because reloading caused occasional flakes. Added maintenance notes to NOTES.md. Final full run: all 14 test files pass, 3 runs in a row. Finished 21:10:36Z.

## Summary of open questions for the business
1. T6: the old P1 target in code was 1h, not 8h. Which effective date year (assumed 1 Mar 2027)?
2. T10: the app used 24x7, not UK hours. Should past results be re-measured (currently yes)? Holiday data (2026–27) needs verifying and yearly upkeep.
3. T8: no history exists before this release, so the downgrade complaint can't be fully answered for the first 90 days.
4. T4/T8: access control and history integrity are browser-side only. A real backend is needed for audit and security.
5. T2/T5/T11: value lists (classes, locations, categories, resolution/root-cause codes) are drafts to confirm.
