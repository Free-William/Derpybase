## T1: Load control library from the compliance spreadsheet
- Status: partial
- Start: 2026-12-04 20:46:05 UTC. End: 2026-12-04 20:50:24 UTC (about 4 min)
- Changed: added `app/load_controls.py`, which validates the spreadsheet CSV (copied to `app/pack/control_library.csv`). It rejects AC-03 (blank owner), BC-02 (NIST-CSF-RC.RP.9 not set up) and VM-01 (frequency Continuous). It lists AC-01 as a conflict (Quarterly in the tool vs Annual in the file), creates AC-02 once, reads BC-01 as 2026-04-15, reads VM-02 as Quarterly and loads FN-02 as Retired. Re-running creates nothing. Tests in `app/test.js` cover all of this.
- Not done: there is no import screen in the page, so the load result and the rejected-rows list are not visible in the running app. AC-01 is not created in the app. "Semi-annual" (BC-01) is not in the dictionary's frequency list, and "Continuous" is in it even though the ticket treats it as unknown; I did not change the dictionary. The framework list is hard-coded in the loader.

## T2: A failed control test should automatically raise an issue
- Status: done
- Start: 2026-12-04 20:50:24 UTC. End: 2026-12-04 20:58:16 UTC (about 8 min)
- Changed: an Ineffective (Fail) result still raises an issue, now due 30 days after the test date (the app's today), with the tester's finding description (new field on the completion form) stored on the issue, and linked to both the control and the test. Changing that test to Pass (Effective) keeps the issue Open and sets a new `compliance_review` attribute with the text "close or keep this issue". The issue detail shows the control and the review flag; the control record shows "Issues from its tests". New dictionary attributes: `finding`, `compliance_review`. Tests added in `app/test.js`.
- Not done or caveats: "Pass with exceptions" still raises an issue, as before, since the ticket does not change that. The "test date" is the app's today, not a separately recorded date. The "Record Effective, no issue" check is covered only by the Pass completion in the sequence, not on a fresh control.

## T3: My Overdue Issues do not show on my dashboard
- Status: done
- Start: 2026-12-04 20:58:16 UTC. End: 2026-12-04 21:00:05 UTC (about 2 min of work, after reverting an early out-of-order attempt)
- Changed: the home page had no "My overdue issues" panel at all, so I added one. It lists open issues whose owner is the acting person and that are overdue, with the same count as the issues list's Overdue filter. Due today is not overdue; due yesterday is. Closed issues are excluded by the existing `overdue` field. Tests added. Issues from failed tests now get a due date (T2), so they show up here; before T2 they had none and could never be overdue, which is the likely reason for the batch the ticket mentions.
- Note: I had written this change before T1 and T2 by mistake. I reverted it, did T1 and T2 first, then reapplied it, so the commit order matches the ticket order.

## T4: Move risk ratings to a 5x5 likelihood and impact score
- Status: partial
- Start: 2026-12-04 21:00:05 UTC. End: 2026-12-04 21:03:53 UTC (about 4 min)
- Changed: the bands are now Low 1-4, Medium 5-9, High 10-16 and Critical 20-25, for inherent and residual ratings. Thresholds are in app.csv (critical_score 20, high_score 10, medium_score 5). A new risk at 4 x 5 shows 20 and Critical. Test added, and every risk's band is checked against its score.
- Not done: the premise does not match the data. The app's risks already have 1-5 likelihood and impact values, so there is no High/Medium/Low rating to convert, and I did not invent one. Not done: the "Needs re-assessment" flag, keeping the old rating on the record, clearing the flag on owner confirmation, requiring both values to save, and filtering the register by band or flag. The heat-map colour thresholds now follow the new high and medium bands, which is a visual change.

## T5: External auditors get time-limited, read-only access
- Status: declined
- Start: 2026-12-04 21:04:11 UTC. End: 2026-12-04 21:04:30 UTC
- Why: the app is one offline HTML page. Its "acting as" switcher is a convenience, not a login, and the NOTES say the kernel has no access control. A read-only role, hidden risk register and internal comments, and an end date that stops logins cannot be enforced in it, and a client-side hide would not hold. This needs an authenticated back end, which is outside the 90-minute budget. The commit for this ticket is empty and records the decision.

## T6: Policy exceptions need an expiry and two-step approval
- Status: partial
- Start: 2026-12-04 21:04:30 UTC. End: 2026-12-04 21:07:47 UTC (about 3 min of work, with the test run)
- Changed: the maximum term is 365 days (app.csv max_waiver_days), checked at approval, so an exception ending 13 months out is refused. An exception past its expiry shows status Expired (the stored status stays Approved), and expired ones no longer count as active on the policy. Computed rows for exceptions moved above policy rows in computed.csv, because the policy count depends on them. Tests added in `app/test.js`.
- Not done: the two-step approval (policy owner, then CISO). The app has no CISO role, so I did not invent one. Also not done: a reason shown on a rejection, the reminder 30 days before expiry (the app has no notifications), and checks at submission, since there is no submit step.
- Note: this sets the term to 365 days, and T7 lowers it to 6 months.

## T7: Exceptions limited to 6 months; Critical-policy exceptions need the CISO
- Status: partial
- Start: 2026-12-04 21:07:53 UTC. End: 2026-12-04 21:11:32 UTC
- Changed: the maximum term is 182 days (app.csv). A new `criticality` attribute on policies gates approval: an exception to a Critical policy can only be approved by the Chief risk officer, which I treat as the CISO. A compliance officer is refused, and a 9-month term is refused even for the CISO. Tests added. None of the sample policies are classified Critical, since the data does not say which are; the rule is in place, but it does nothing until someone sets the classification.
- Not done: the effective date (the 6-month cap applies to every exception, not only those requested from 1 July), the policy-owner step and the owner-then-CISO flow for other policies (the app has no CISO role), the renewal rule for exceptions approved under the old limit, and a check that old exceptions keep their expiry.

## T8: Show auditors a control's state as of a past date
- Status: partial
- Start: 2026-12-04 21:11:37 UTC. End: 2026-12-04 21:13:59 UTC
- Changed: the controls view has a "Control report as of a date" card. Run report sets the page's time to the last recorded change on or before that date and lists owner, status, frequency, last test result and open issues as they were. Export CSV downloads it. Tests cover owner change visible as of yesterday (old owner) and today (new owner), and the export.
- Not done: the as-of date uses the recorded time, not a business effective date, so a change recorded today but effective earlier is missed. "Last test" is judged by due date because tests have no completion date. The per-change history with who changed what and timestamps, and proof that history entries cannot be edited, are not done. The page's existing History section shows values, sources and recorded times, not the user.

## T9: Allow an 18-month exception for the legacy mainframe until decommission
- Status: partial
- Start: 2026-12-04 21:14:26 UTC. End: 2026-12-04 21:17:59 UTC
- Changed: exceptions have a type (Standard or Extended) and a board approval note. An Extended exception can run up to 548 days (app.csv extended_max_days), which covers 31 May 2028, but only with a Board approval note; without one it is refused. Standard exceptions keep the six-month limit. Extended ones are flagged EXTENDED in the exceptions table and drawer. Tests cover the mainframe saving, refusal without Board approval, the marker, and a standard exception over six months being refused.
- Not done: the quarterly compensating-control checks as scheduled tasks, the report of extended or overridden exceptions, a marker on the policy record, and the mainframe policy's Critical classification. The approval's "approval date" and "minutes reference" are one free-text note, not separate fields.

## T10: SOX controls in the US business unit need a second reviewer
- Status: declined
- Start: 2026-12-04 21:20:08 UTC. End: 2026-12-04 21:20:30 UTC
- Why: the rule needs two classifications the data does not have: which controls are tagged SOX, and which business unit each control belongs to (only risks have a unit). Without them no control would ever take the new path, so I did not build it. A generic reviewer step is possible, but the classification has to come from compliance first. The commit for this ticket is empty.

## T11: Control "Status = Inactive" has meant two different things
- Status: partial
- Start: 2026-12-04 21:18:05 UTC. End: 2026-12-04 21:20:03 UTC
- Changed: controls have a separate `in_audit_scope` attribute (Yes, No, or not set), shown as a column in the controls list and editable on the control. An Active control out of scope is still offered for test scheduling (test added).
- Not done: filtering the controls list by scope or lifecycle; the migration of existing Inactive controls and the review list for ones that cannot be assigned. The data has no control with status Inactive (the lifecycle is Draft, Active and Retired), so the premise does not match what is in the tool. A Retired control is not offered for scheduling, but I did not add a test for that.

## T12: Close issues on decommissioned systems without a validation test, with review
- Status: partial
- Start: 2026-12-04 21:20:14 UTC. End: 2026-12-04 21:22:31 UTC
- Changed: an Open or Remediation issue can be closed with closure reason "Asset Decommissioned" only when closure evidence is attached and the approver is a compliance officer who is not the owner. Each such closure appears in a committee review table (evidence, approver), where the committee records Accepted or Reopen with a comment. Reopen returns the issue to Open, and the comment is stored on it. Normal closure after validation is unchanged. Tests cover the refusals and the Reopen path.
- Not done: the closure date (the issue has no such field, so the table says "see history"), any quarterly schedule, and a test for Accepted. The status stays "Closed" with a closure reason, not a separate "Closed - Asset Decommissioned" status, so open-issue counts stay correct. The committee's comment is in the record's history only as a value, not as a separate history entry.

## T13: The HR feed keeps undoing control owner corrections
- Status: declined
- Start: 2026-12-04 21:22:37 UTC. End: 2026-12-04 21:23:30 UTC
- Why: the app has no HR feed. Nothing imports owners nightly, so there is no feed row to conflict with a hand-entered owner. The fix needs a feed source and an import path through the gate, then a conflict rule that compares the stored value's source with the feed's, which is more than this ticket's budget. The commit for this ticket is empty.

