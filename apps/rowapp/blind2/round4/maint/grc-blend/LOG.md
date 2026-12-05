## T1: Load control library from the compliance spreadsheet
- Status: partial (no code committed)
- Start: 2026-12-04 20:44:56 UTC; End: 20:45:50 UTC
- Notes: The app has no control-library loader; the Import screen takes entity/attr rows, not the control CSV. Loading this file needs (a) a CSV-to-rows mapping, (b) new dictionary attributes for framework_ref and last_tested (with a date format check for DD/MM/YYYY), (c) owner e-mails mapped to person records (owner is a person id, not an e-mail), and (d) an enumerated frequency list that includes Semi-annual and rejects Continuous. Setup AC-01 Quarterly conflict would then rely on the existing HOLD-CONFLICT path. Not done within the time box; the rejected-rows list and reasons need the loader first.

## T2: Failed control test automatically raises an issue
- Status: partial (no code committed)
- Start: 2026-12-04 20:45:50 UTC; End: 20:45:54 UTC
- Notes: The rules engine only checks transitions and guards (a failed test must already have an issue before it completes); it has no step that creates linked records. Auto-creating an issue needs a new side-effect in the commit path: an issue entity, an edge to the control and the test, owner from the control, due = test date + 30 days, and a description captured in the test form. Then the Ineffective-to-Effective change must flag the issue for compliance review instead of leaving it open silently. Not done within the time box.

## T3: My overdue issues do not show on my dashboard
- Status: done
- Start: 2026-12-04 20:45:54 UTC; End: 20:46:30 UTC
- Changed: app/app.js adds a "My overdue issues" card to the dashboard (issues owned by the acting user with the existing overdue rule; due today is not overdue, closed issues are excluded). test.js: 5 new checks (81 pass). Commit b2b086f.
- Note: this build had no "My Overdue Issues" panel at all (the dashboard listed overdue issues for everyone under "Needs attention"), so the bug could not be reproduced as described; the panel was added to meet the criteria. Closed-with-past-due is covered by the existing status != Closed rule but not by a separate test.

## T4: Risk ratings to a 5x5 likelihood and impact score
- Status: partial
- Start: 2026-12-04 20:46:30 UTC; End: 20:47:05 UTC
- Changed (commit 900a072): bands moved to Low 1-4, Medium 5-9, High 10-16, Critical 20-25 in app.csv and computed.csv; saved views per band; 7 new tests (88 pass).
- Not done: (a) the "Needs re-assessment" flag and old-rating display, because this pack stores likelihood and impact already, not High/Medium/Low, so there is nothing to convert; (b) "both values required to save" (only the Identified to Assessed guard enforces them); (c) residual ratings are banded but the residual re-assessment flag is not built. The old High threshold (15) moved to 10, so risks scored 10-14 now band High and need CRO acceptance; this is intended by the new bands.

## T5: External auditors get time-limited, read-only access
- Status: declined (no code)
- Start: 2026-12-04 20:47:05 UTC; End: 20:48:30 UTC
- Reason: this build has no user accounts, roles or log-in. The NOTES say "anyone can act as anyone" and the acting-as switcher is a client-side dropdown. The whole store is inside the page, so a read-only view, hidden risk register and internal comments cannot be enforced in the page. An expiry date on a login only means something with server-side authentication and authorisation, which this offline HTML app does not have. Needs a server-side access layer or a separate auditor build; I did not build a UI-only hide, since it would look like access control and not be one.

## T6: Policy exceptions need an expiry date and two-step approval
- Status: done (with caveats below)
- Start: 2026-12-04 20:48:30 UTC; End: 20:51:43 UTC
- Changed (commit b5093a5): new kind "policy exception" (draft, submit, owner approval, CISO approval, reject). Submission refused without justification, compensating controls or expiry, or with expiry beyond exception_max_days (365). Active / pending / expiring views. 15 new checks (98 pass).
- Caveats: (a) no CISO role existed; I added CISO to the role list, so the CISO is any person with that role, and the build has no CISO person (tests create one). (b) "Reminder sent" is shown in-app as "raised ... (in app; no e-mail sent)", because the offline app cannot send e-mail. (c) Rejection is allowed for anyone at either step; the ticket does not say who may reject, so I left it open. (d) Expiry check uses today's build date, not the time of request.

## T7: Exceptions limited to 6 months; Critical policies need the CISO
- Status: done (one assumption, see below)
- Start: 2026-12-04 20:51:43 UTC; End: 20:52:39 UTC
- Changed (commit e7bc909): 183-day cap for requests on or after 2026-07-01 (literal in rules.csv; app.csv exception_max_days_new), renewals capped the same way, classification on policies (Critical|Standard), Critical-policy exceptions go Requested to Approved with CISO-only approval. T6 test data changed to a 5-month expiry, since a 7-month expiry was valid only under the old rule. 6 new checks (104 pass).
- Assumption: "from 1 July" read as 1 July 2026, which has passed, so the 6-month cap applies now. If the regulator means 1 July 2027, change the date in rules.csv (two places) and the test.
- Not tested: "approved before the effective date keeps its expiry". No rule changes an approved expiry, so it holds by design, but a test would need a historical approval, which this build cannot create.

## T8: Show auditors a control's state as of a past date
- Status: partial
- Start: 2026-12-04 20:52:39 UTC; End: 20:53:55 UTC
- Changed (commit 01b7989): "As-of report" view (date picker, table, Export CSV), reportCsv(); control record gets a Change history card (when, field, old, new, by). 7 new checks (111 pass).
- Caveats: (a) "Today" in the app is the pack date 2026-12-03, but edits are stamped with the build clock (2026-12-04), so the tests use the day the edit was recorded, not the calendar today. (b) The "closed before the date is not open" rule comes from the same as-of state, but I did not add a test for a closed issue. (c) The report shows the control's latest test result by the time the result was recorded; it does not pick the latest test by test period. (d) Not reviewed by an auditor, and no signature on the export.

## T9: Allow an 18-month exception for the legacy mainframe until decommission
- Status: partial
- Start: 2026-12-04 20:53:55 UTC; End: 20:55:49 UTC
- Changed (commit 91cf381): board approval fields on exceptions; the 2028-05-31 expiry is allowed only for extended scope "Legacy mainframe" with board, date and minutes recorded; the EXTENDED mark in lists and records; an "Extended or overridden" view with approver and conditions. 7 new checks (116 pass).
- Not done: (a) quarterly compensating-control checks as scheduled tasks; there is no task entity, and creating tests as reminders would be a guess; (b) the EXTENDED mark on the policy record itself (the policy has no link to its exceptions in this build); (c) the scope check is a text match on "Legacy mainframe", not a link to an asset record; (d) renewals of the extended exception are checked against the normal cap, not the extended rule.

## T10: US SOX controls need a second reviewer before a test counts
- Status: partial
- Start: 2026-12-04 20:55:49 UTC; End: 20:57:09 UTC
- Changed (commit 16b6a51): control attributes sox and business_unit; "Pending review" on tests of US SOX controls; sign-off refused when the reviewer is the control owner for those tests. 6 new checks (123 pass).
- Not done: (a) a pending Fail still makes the control Ineffective at once (effectiveness counts failed tests in any review state), so "latest result does not change until sign-off" holds only for Pass/Partial; (b) rejection with the reviewer's comment back to the tester; (c) the ticket says non-SOX tests are final when saved, but this app already needs internal-audit sign-off for every test, so I kept that; the ticket and the app disagree on the current process.

## T11: Control "Status = Inactive" has meant two different things
- Status: partial
- Start: 2026-12-04 20:57:09 UTC; End: 20:58:00 UTC
- Changed (commit 440a0ea): "In audit scope this year" (in_scope Yes|No) separate from the lifecycle status; In-scope and Out-of-scope views. 5 new checks (128 pass).
- Not done: (a) this build has no Inactive status and no Inactive records, so there is nothing to sort; the migration rule (internal audit gives Active and out of scope; compliance gives Retired) and the review list for unclear records were not built. Imports of "Inactive" are already held as values outside the list, which gives a review list of sorts. (b) The lifecycle names here are Design, Operating and Retired, not Draft, Active and Retired. I did not rename them. (c) The "last changed by" rule cannot run until there is data.

## T12: Close issues on decommissioned systems without a validation test, with review
- Status: partial
- Start: 2026-12-04 20:58:00 UTC; End: 20:59:12 UTC
- Changed (commit f6472c3): closure_type on issues; decommission closure from Open or Remediating, refused without closure evidence or without a Compliance officer approver (not the owner); normal Ready-for-validation closure unchanged; "Decommission closures for committee review" view; committee reopen (Closed to Open) needs a comment, which stays on the record. 9 new checks (134 pass).
- Not done: the closure date is not in the review list (it is in the workspace history); "Accepted" is a plain field set without its own test; critical issues are not limited to the CRO on this path; the "compliance lead" is taken to be the Compliance officer role.

## T13: The HR feed keeps undoing control owner corrections
- Status: done
- Start: 2026-12-04 20:59:12 UTC; End: 20:59:28 UTC
- Changed (commit 20a1846): no change to app code. The existing rule (an import or automation that disagrees with a value stored from another source is held as HOLD-CONFLICT, and a person decides) already covers the owner case. I added 8 checks for this ticket to test.js (142 pass in total).
- Caveat: the hold depends on the stored owner having come from a person or another source. A feed value that agrees is not held, as the ticket asks.
- Caveat: I resolved to the feed value in the test; reject (keep the hand-entered owner) is covered by the existing resolution tests, not repeated for owners.

## Timing note
Start and end times are the `date -u` stamps taken when each ticket began and when its log entry was written (a ticket starts when the previous one is logged). They are wall-clock windows, not measured effort.
