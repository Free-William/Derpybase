# LOG

## T1: Load control library from the compliance spreadsheet
- Status: done
- Start: 20:44 UTC, End: 20:46 UTC
- Changed: CSV import on Controls view (parser, validation with plain reasons for rejected rows, idempotent by control_id). Conflicts queue (db.conflicts) with Keep stored / Use incoming, used for AC-01 frequency Quarterly vs Annual. AC-01 is ensured at setup with Quarterly. Retired controls show lifecycle and lose the Test action. Dates display as "15 April 2026".
- Judgement calls: "Continuous" is treated as not set up for import, because the ticket rejects it, though the seed data still uses it for existing controls. Framework refs are accepted when the prefix matches a framework in the tool (ISO27001, SOX, GDPR).

## T2: A failed control test should automatically raise an issue
- Status: done
- Start: 20:47 UTC, End: 20:49 UTC
- Changed: db.tests records each test. Ineffective creates an issue (control owner, due test date + 30 days, control and test linked, optional finding text, severity Medium by default). Control rows open a detail view with test history, a Correct action, and the issues raised from tests. Correcting Ineffective to Effective keeps the issue Open with a "Compliance review" flag. Issues with a review flag show the tag in the issues list.
- Fix outside scope: the existing suite was intermittently failing (3 risk tests, also on the original commit). Added waits for the risk dialog to close in the edit and delete tests. Ran 6 times, stable.
- Judgement calls: the tester is recorded as j.analyst, since the app has no user model yet. Severity is Medium by default.

## T3: My overdue issues don't show up on my dashboard
- Status: done
- Start: 20:49 UTC, End: 20:50 UTC
- Changed: the app as built had no My Overdue Issues panel. Added it to the dashboard, with a count and list of open issues owned by the signed-in user and due before today. Added a "Signed in as" selector in the nav (default Grace Whitlow) and an "Only my issues" filter on the issues list. Owner matching ignores case and surrounding spaces.
- Couldn't reproduce the reported miscount, since no such panel existed. The panel was built to the acceptance criteria, and the test covers manual, due-today, closed, and auto-raised issues.

## T4: Move risk ratings from High/Medium/Low to a 5x5 likelihood and impact score
- Status: done
- Start: 20:50 UTC, End: 21:07 UTC
- Changed: the form requires inherent likelihood and impact (no default) and shows the score and band live. Bands are now Low 1-4, Medium 5-9, High 10-16, Critical 20-25. A one-time migration converts legacy risks (High to L4xI4, Medium L3xI3, Low L2xI2) for inherent and residual, stores the previous rating, flags them, and writes a history entry. Saving clears the flag and records the change. The register has band and "Needs re-assessment" filters, and the detail view shows the previous rating and history.
- Judgement calls: legacy Critical (old score 15+) keeps its stored values, so 3x5=15 now reads High under the new bands. Band filter matches a risk if either its inherent or residual band matches. Ticket's "old rating" is taken as the old band computed from the stored score, since the app never stored a label.
- Test changes: heat-map residual expectation moved to 3x3 (5 risks). Added T4 tests.
- Environment flake (fixed in T13, see there): about 1 in 8 suite runs failed the "data persists across reload" test (and the dependent delete/audit tests). The original commit also fails this way (3 of 6 runs). Cause appears to be localStorage reading back empty right after reload in headless Chromium on file:// (I saw the stored value shrink during reload). Not fixed; passed 4 of 4 and 8 of 10 in later runs.

## T5: Give external auditors time-limited, read-only access
- Status: partial
- Start: 21:07 UTC, End: 21:09 UTC
- Done: users with roles (db.users). An External Auditor account with an access end date (default 31 Jan 2027). For that role, nav shows only Controls, with no import, test, correct, or conflict actions. Risk register and risk detail are refused. Test notes can be marked internal and show as "Internal comment withheld". After the end date the user sees "Access ended" and no records. Tests cover all of this.
- Not done: evidence attachments do not exist in the app, so auditors cannot see evidence. Not built, not stubbed.
- Important: the app has no authentication. "Log in as" is the Signed in as selector, so this is access control in the UI, not a security boundary. Anyone can switch user. Real access control needs a backend.

## T6: Policy exceptions need an expiry date and two-step approval
- Status: partial
- Start: 21:09 UTC, End: 21:16 UTC
- Done: Exceptions view with request form (justification, compensating controls, expiry required, max 12 months). Policy owner approves first, then the CISO (new user Dana Reyes, role ciso). Reject needs a reason and ends the exception, and the reason is shown. Expired approved exceptions show as Expired and leave the Active filter. Exceptions expiring within 30 days get a reminder record (shown in list and detail).
- Not done: real reminder delivery. A browser-only app cannot send email, so the "reminder sent" is a record and an audit entry, not a message to the requester or owner.
- Fix found while testing: the expiry input had a native max attribute, which blocked submit silently. Removed it. Our own message shows instead.
- Judgement calls: the cap is 12 months now, as the ticket states. T7 changes it from 1 July 2026, which has already passed, so the 6-month rule applies to all new requests from now on.

## T7: Exceptions limited to 6 months, and only the CISO may approve those against critical policies
- Status: done
- Start: 21:17 UTC, End: 21:22 UTC
- Changed: maximum expiry is 6 months for requests on or after 1 July 2026 (12 months before that, and renewals follow the same rule). Policies have a classification (POL-001 set to Critical, others Standard, shown on the Policies view). Exceptions against Critical policies go straight to Pending CISO, so no other role can approve them. Renew on an approved or expired exception opens the request form, pre-filled. The old exception keeps its expiry. Also tagged new risks with the 5x5 scale, which T4 missed.
- Test change: T6 expectations moved from 12 months to 6 months, since the ticket changes that behaviour.
- Judgement: the 1 July 2026 effective date is already past, so the 6-month cap applies to all new requests today. The ticket's cases still hold.
- Flake: the reload persistence test failed in some runs until the T13 harness fix (see T4 note). Passed 3 of 3 for this commit.

## T8: Show auditors a control's state as of a past date
- Status: done
- Start: 21:22 UTC, End: 21:24 UTC
- Changed: control change history (db.history, frozen entries, shown per control with field, old, new, user, time). Owner can be changed on the control record, which is what makes the history matter. As-of Report view takes a date and lists owner, lifecycle, frequency, last test on or before that date, and issues open on that date; exports CSV. Issues now record createdAt and closedAt.
- Limits: history starts from this change, so seed owners and frequencies have no earlier history. Seed closed issues have no close date, so they are never counted as open on a past date. Seed controls have no test records, so the report shows "none recorded" for them.
- Flake: reload persistence test failed in one of three runs (same known issue as T4, fixed in T13).

## T9: Allow an 18-month exception for the legacy mainframe until decommission
- Status: done
- Start: 21:23 UTC, End: 21:27 UTC
- Changed: POL-007 Encryption at Rest Standard (Critical) added to the seed; the policies test count moved from 6 to 7 for it. Extended exceptions: only for the Legacy mainframe, need board approval date and minutes reference, cap 31 May 2028, stored as approved by the Board Risk Committee. Marked EXTENDED in the list and on the policy row. Six quarterly tasks created. The Exceptions view has an "Extended and overridden" report (approver, minutes, conditions, expiry) and the scheduled tasks list.
- Judgement calls: the board approval skips the policy-owner and CISO steps, since the ticket says the board approved it. "Overridden" is treated as the same set as extended, since nothing else is overridden in the app. Tasks are shown in-app only; there are no reminders outside the app.

## T10: SOX controls in the US business unit need a second reviewer before a test counts
- Status: done
- Start: 21:27 UTC, End: 21:31 UTC
- Changed: controls have a business unit (default Global) and a SOX tag, edited under Scope on the control record. Tests on US SOX controls are saved as Pending review, and the control's result and any issue are applied only when a reviewer signs off (finalizeTest). Reviewer role added (Sam Okafor). Sign-off records name and time; reject needs a comment and returns the test to the tester, shown on the control record. Tester and control owner are blocked from signing off. Tests now record the signed-in user as tester (was a hard-coded j.analyst).
- Judgement calls: reject returns the test with status Returned. The tester is not given a resubmit button, so they re-record a new test. An Ineffective test raises its issue on sign-off, not on save.

## T11: Control "Status = Inactive" has meant two different things
- Status: done
- Start: 21:31 UTC, End: 21:35 UTC
- Changed: lifecycle (Draft/Active/Retired) and In audit scope this year are separate fields, both filterable on the controls list. Migration on load for any control with status Inactive: last changed by a Compliance user becomes Retired; by Internal Audit becomes Active; both go out of scope, and each change is in the history with old value Inactive. Otherwise it goes to a review list (Draft, needsDecision) with buttons to decide. Team is set per user (TEAMS map, Compliance or Internal Audit). recordChange now records lastChangedBy.
- Not in the data: the seed has no Inactive controls, so the migration is tested by injecting them. No screen can set Inactive any more.
- Judgement calls: controls awaiting a decision are not offered for tests. Team assignments are my assumption, since the app had no teams. The compliance lead role is not modelled, so any internal user can decide the review list.

## T12: Close issues on decommissioned systems without a validation test, with review
- Status: partial
- Start: 21:36 UTC, End: 21:44 UTC
- Done: Close opens a form. Normal closure needs a passed validation test (recorded on the issue). Asset Decommissioned closure needs an evidence reference, and the signed-in user must have the compliance lead role (Olu Adeyemi, new). Closed issues list shows them in a committee review panel with evidence, approver and closure date. The committee role (Risk Committee Chair, new) can Accept, or Reopen with a comment, which returns it to Open and writes the comment to the issue's history. Tests cover all of this.
- Not done: evidence is a text reference, not an attachment, since the app has no file storage. Reopen uses a browser prompt, not a proper form. The committee's "quarterly" cycle is just a list, with no schedule or reminder. The validation test is a result field on the issue, not a separate test record.
- Changed behaviour: the existing test that closed ISS-001 and ISS-003-style issues now records a passed validation first, since a normal close now requires one.

## T13: The HR feed keeps undoing control owner corrections
- Status: done
- Start: 21:44 UTC, End: 21:47 UTC
- Changed: HR feed panel on the Controls view (control_id, owner_email). Owner set by hand is marked manual (who and when). A feed row that agrees, or fills a blank owner, or updates a feed-sourced owner, loads normally. A row that disagrees with a manual owner is not applied; it is queued in the conflicts panel showing stored value with "set by hand by X on date" and incoming value with "HR feed". Keep stored / Use incoming records who decided and when, and owner changes go into the history.
- Judgement calls: a second feed row for the same disagreement is not queued twice. After a Keep decision, the next feed run that still disagrees queues it again, so the question keeps coming back until the feed or the record is fixed.
- Harness fix (see T4 note): the flaky reload test was caused by the suite clearing localStorage and reloading at start. Removed that sequence (fresh context has empty storage). Suite now passes 10 of 10 runs. Amended into this commit.
