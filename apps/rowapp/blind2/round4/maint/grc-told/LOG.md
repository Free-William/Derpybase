# GRC change log (T1 to T13)

Times are from `date -u` stamps taken during the work. Minutes are rounded from those stamps, so they are approximate and may understate time spent between stamps.

## T1: Load control library from the compliance spreadsheet
- Status: partial
- Start 20:44:56 UTC · End 20:50:08 UTC · 5 min
- Commit: 2543c82
- Done: control library loader on the Import view. Required columns are checked. Rejected rows are listed with reasons: AC-03 (blank owner), BC-02 (framework reference NIST-CSF-RC.RP.9 not set up), VM-01 (frequency "Continuous"). Accepted rows go through the normal pipeline, so AC-01 stays Quarterly and the load lists a conflict (Quarterly vs Annual). AC-02 is created once and a re-load creates nothing new. BC-01 shows 15 April 2026 (DD/MM/YYYY accepted). VM-02 "quarterly" maps to Quarterly. FN-02 loads as Retired. A last_tested field was added.
- Not done or judgement calls:
  - The app has no test scheduling, so "FN-02 not offered when scheduling" cannot be shown.
  - The ticket rejects "Continuous", but the seeded controls use it. It stays in the general list and is excluded only from the library load. Please confirm this is the intended rule.
  - Library "Active" is stored as lifecycle "Active" (renamed in T11).
  - The library data uses control_id values such as AC-01, not CTL-nnn ids.

## T2: Ineffective control test raises an issue automatically
- Status: done
- Start 20:50:17 UTC · End 20:51:15 UTC · 1 min (stamps only; see note above)
- Commit: d40bc45
- Done: control tests and issues entities. An Ineffective test creates an issue linked to its control and test, assigned to the control owner, due test date + 30 days. Effective tests create nothing. Changing Ineffective to Effective keeps the issue open and sets "For compliance review". The control record shows test history and the issues raised from each test.
- Judgement calls: the due date uses the test date entered (today if blank). The compliance flag is a separate field, not a new status. The tester is free text.

## T3: My Overdue Issues panel counts overdue open issues
- Status: done
- Start 20:51:15 UTC · End 20:51:43 UTC · 1 min
- Commit: 87918e2
- Done: dashboard panel for the acting user (open, assigned to them, due before today; due today is not overdue; closed excluded). The issues list has a filter (All / Overdue open / My overdue) that uses the same rule, so the counts match.
- Note: the brief describes an existing panel that wrongly shows nothing. The as-built app had no issues panel at all, so this panel is new and the reported fault cannot be reproduced here.
- Later change (T12): a closed issue can no longer be created directly, so the test now closes it through the Close action.

## T4: Move risk ratings to a 5x5 likelihood and impact score
- Status: partial
- Start 20:51:43 UTC · End 20:52:45 UTC · 1 min
- Commit: 24ef451
- Done: score = likelihood x impact, with bands Low 1–4, Medium 5–9, High 10–16, Critical 20–25. Score and band columns and a record view. Both values are required for a new risk. Register filters by band and by "Needs re-assessment". A converted risk carries the flag; a person saving a new likelihood or impact clears it, and the earlier value stays in history.
- Not done: the High/Medium/Low to L x I conversion of existing risks (the as-built app stores no such rating, so there is nothing to convert; the flag can be set by an import, as the test does); keeping the old rating visible on the record; residual ratings (no residual field exists).

## T5: Time-limited, read-only access for external auditors
- Status: declined
- Start 20:52:45 UTC · End 20:53:00 UTC · 0 min
- Commit: none
- Reason: the app is a single offline page that keeps everything in localStorage, with an "Acting as" dropdown and no sign-in. A read-only role that hides buttons and an end date checked in the browser would not stop anyone who opens the stored data, so it would give auditors and the compliance team false assurance. The ticket needs authentication, server-side authorisation and a restricted data view, which the notes already list as "Next: a Python backend". Not started. Please confirm whether to scope the backend work first.

## T6: Policy exceptions need a justification, an expiry date and two-step approval
- Status: done, with caveats
- Start 20:53:00 UTC · End 20:54:53 UTC · 2 min
- Commit: 5325f6f
- Done: Policies and Exceptions entities. Justification and compensating controls are required. Expiry must be in the future and within the cap. Two-step approval (policy owner, then CISO; a "Sofia Lindahl (CISO)" entry was added to the people list). A rejection at either step ends it, with the reason shown. Expired status is computed and drops the exception out of "Active". A reminder event goes to the requester and policy owner for exceptions expiring within 30 days.
- Caveats:
  - Identity is the "Acting as" selector, which is not authentication. Approval rules are enforced in the app logic only (same limit as T5).
  - The reminder job runs when the page loads. There is no scheduler, so a reminder is only sent when someone opens the app.

## T7: Exceptions limited to 6 months; only the CISO approves Critical-policy exceptions
- Status: done, with one assumption
- Start 20:54:53 UTC · End 20:56:24 UTC · 2 min
- Commit: c326ac5
- Assumption: "1 July" means 1 July 2026, the most recent 1 July before today. If the regulator meant another date, change EXC_EFFECTIVE in index.html.
- Done: 6-month cap from the effective date (12 months before it). Exceptions against Critical policies go straight to the CISO, and no one else can approve them. Pre-July exceptions keep their expiry. Renewal creates a new exception under the current rules.
- Test edits (the ticket changes this behaviour): two T6 checks were updated. One expected "at most 12 months away" and now expects "at most 6 months away". The other used a 200-day expiry, now 150 days, to stay inside the cap. No check was weakened.

## T8: Show auditors a control's state as of a past date
- Status: done, with caveats
- Start 20:56:24 UTC · End 20:57:42 UTC · 1 min
- Commit: 70d1188
- Done: "Audit report" tab with a date picker and CSV export. Owner, status, frequency, open issues come from the log replayed to the end of the chosen day. The last test is the latest test dated on or before that day. The control record shows every accepted change (field, old, new, who, when), with no edit controls.
- Caveats:
  - "Recorded on or before" is read as the test's business date, so a test entered today with an earlier date appears in earlier reports. Say if you want the entry time instead.
  - "Issue closed before the date is not counted as open" is covered by the replay logic but has no separate test, because test data cannot be written with past timestamps.
  - Corrections made through the held-value queue are not listed in the control history yet.
  - Export is CSV only.

## T9: Allow an 18-month exception for the legacy mainframe until decommission
- Status: done, with caveats
- Start 20:57:42 UTC · End 21:03:27 UTC · 6 min
- Commit: 62971db
- Done: one board-approved extension: asset "Legacy mainframe", against a Critical policy titled "Encryption at rest", expiry up to 31 May 2028, with Board Risk Committee approval, approval date, minutes reference and conditions recorded. It shows EXTENDED in the exceptions list and on the policy record. The record lists the approver and conditions, and the quarterly compensating-control checks appear as dates. An "Extended / overridden" filter lists it. Any other exception over 6 months is still refused.
- Caveats:
  - The rule is hard-coded to this one case. A future extension needs a code change, which the ticket's "single exception" wording suggests is intended.
  - The quarterly checks are shown as dates. Nothing sends reminders for them and they are not stored as tasks.
  - The CISO still approves (Critical policy). Board approval is recorded as data, not as a workflow step.
  - "Overridden" is not modelled.

## T10: SOX controls in the US business unit need a second reviewer before a test counts
- Status: done, with caveats
- Start 21:03:27 UTC · End 21:06:06 UTC · 3 min
- Commit: 09f338e
- Done: controls have an optional business unit field (US / EU / Other). A test of a SOX control in the US unit is "Pending review" and does not change the latest result. A reviewer signs off (recorded name and date) or returns it with a comment. The tester and the control owner are refused first. Other tests are final on save. A returned test goes back to review when the tester changes the result.
- Found and fixed: the generic create form selected the first option by default, so the new business unit field would have set every new control to "US". Optional fields now start blank.
- Caveats: the reviewer role is a fixed list in the code (Ama Oduya). Identity is the "Acting as" selector (same limit as T5 and T6).

## T11: Control "Status = Inactive" has meant two different things
- Status: partial
- Start 21:06:06 UTC · End 21:07:21 UTC · 1 min
- Commit: 329e592
- Done: lifecycle status is Draft / Active / Retired; "In audit scope this year" is a separate field; both are filterable in the controls list. Inactive set by internal audit maps to Active and Out of scope; set by compliance maps to Retired; set by anyone else is held for a person in the Review queue. Old Design / Operating / Deficient map to Draft / Active / Active. The control history shows the original value.
- Not done: "Active but out of scope is still offered for test scheduling; Retired is not". The app has no test scheduling, so there is nothing to apply it to.
- Notes:
  - The as-built data has no "Inactive" values, so the migration covers values that arrive later (by import or entry) and the held queue, but there was nothing to migrate in this data.
  - "Compliance lead resolves one by one" uses the existing held-value correction, which does not check the user's role yet.
  - One T1 check changed: DP-01 is now Draft, not Design, because this ticket renames the status.

## T12: Close issues on decommissioned systems without a validation test, with review
- Status: done, with caveats
- Start 21:07:21 UTC · End 21:17:18 UTC · 10 min
- Commit: 8567cb6
- Done: issues can close as "Closed – Asset Decommissioned" only with decommission evidence and the compliance lead's approval (acting user). Normal closure still needs a passed validation test. Closure goes through the Close action; the generic status edit and creating a closed issue are refused, so the rules cannot be bypassed. Decommissioned closures appear in a committee review list (Issues filter) with evidence, approver and closure date. A committee member can Accept, or Reopen with a comment, which returns the issue to Open and keeps the comment on the record.
- Test changes: T3 closed an issue by creating it closed, which is no longer possible, so it now closes the issue through the Close action. Seven checks added.
- Caveats: committee and compliance-lead identity is the "Acting as" selector (same limit as T5 and T6).

## T13: The HR feed keeps undoing control owner corrections
- Status: done
- Start 21:17:18 UTC · End 21:17:42 UTC · 0 min (tests only)
- Commit: 89bc2c9
- Done: no application change was needed, because the existing conflict rules already keep a hand-entered value when a feed disagrees, and a feed value that agrees or fills an empty field loads normally. The commit adds three checks that show this: the hand-entered owner stays with both values and sources listed for review; resolving it records who decided and when; agreeing and empty-field feed rows load normally.

## Environment notes
- Several test runs were slowed, and some checks timed out, while other agents' test runs shared this 4-CPU machine. The affected checks passed on re-run. One of them is the reload-persistence check, which failed once in a loaded run and passed in each of the four full runs since. I did not find a cause and have not ruled out a race in the app.
- The Playwright suite is `node test.js` in app/. At the last commit it runs 68 checks, all passing.
