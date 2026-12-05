# GRC: change tickets T1 to T12

### T1: Load our control library from the compliance spreadsheet
**Request:** Our controls have lived in a spreadsheet maintained by the compliance team, and we need them in the tool before the audit cycle starts. The first batch is below. Some rows are incomplete or use codes we haven't set up. AC-01 was already entered by hand at go-live, and the spreadsheet says something different about how often it's tested. I need to know which rows didn't load and why, so the team can fix them at source.

```csv
control_id,control_name,framework_ref,owner_email,frequency,control_type,status,last_tested
AC-01,User access review,ISO27001-A.5.18,it-security@corp.example,Annual,Detective,Active,2026-03-15
AC-02,Joiner/mover/leaver process,ISO27001-A.5.16,hr-ops@corp.example,Quarterly,Preventive,Active,2026-06-30
AC-03,Privileged access approval,ISO27001-A.8.2,,Quarterly,Preventive,Active,2026-05-01
CM-01,Change approval before deployment,ISO27001-A.8.32,change-mgr@corp.example,Monthly,Preventive,Active,2026-07-31
CM-02,Emergency change retrospective review,ISO27001-A.8.32,change-mgr@corp.example,Monthly,Detective,Active,
BC-01,Backup restoration test,ISO27001-A.8.13,infra@corp.example,Semi-annual,Detective,Active,15/04/2026
BC-02,DR plan exercise,NIST-CSF-RC.RP.9,infra@corp.example,Annual,Corrective,Active,2025-11-20
FN-01,Three-way invoice match,SOX-FIN-04,ap-lead@corp.example,Monthly,Preventive,Active,2026-08-31
FN-02,Journal entry review,SOX-FIN-07,controller@corp.example,Monthly,Detective,Retired,2026-01-31
AC-02,Joiner/mover/leaver process,ISO27001-A.5.16,hr-ops@corp.example,Quarterly,Preventive,Active,2026-06-30
VM-01,Critical patch within 14 days,ISO27001-A.8.8,secops@corp.example,Continuous,Preventive,Active,2026-09-01
VM-02,Quarterly external pen test,ISO27001-A.8.8,secops@corp.example,quarterly,Detective,Active,2026-07-10
DP-01,Data retention schedule applied,GDPR-ART5-1E,dpo@corp.example,Annual,Preventive,Draft,2026-02-28
```

**Acceptance criteria:**
- Setup: if AC-01 is not already in the tool, create it with frequency Quarterly before loading. After the load, AC-01 still shows Quarterly, and the load result lists it as a conflict (Quarterly vs Annual) for a person to decide.
- AC-03 (blank owner), BC-02 (unknown framework reference NIST-CSF-RC.RP.9), and VM-01 (unknown frequency "Continuous") are not loaded. Each appears in a rejected-rows list with a plain reason.
- AC-02 is created only once. Loading the same file again creates no new controls.
- BC-01's last-tested date shows as 15 April 2026, VM-02 shows frequency Quarterly, and FN-02 is loaded as Retired and is not offered when scheduling new tests.

### T2: A failed control test should automatically raise an issue
**Request:** When a tester records a control test as "Ineffective", we rely on them remembering to raise an issue, and half the time they don't. From now on, an Ineffective result should automatically create an issue linked to that control and test, assigned to the control owner, with a due date 30 days out. The tester should be able to add the finding description before saving. If the test is later corrected to Effective, the issue shouldn't just vanish. It should be flagged for the compliance team to close or keep.

**Acceptance criteria:**
- Record a test as Ineffective with a finding description. An issue is created, linked to the control and the test, assigned to the control owner, and due 30 days from the test date.
- Record a test as Effective. No issue is created.
- Change an Ineffective test to Effective. The linked issue stays open and is marked for compliance review. It is not deleted.
- From the control record, a user can see its test history and the issues raised from each test.

### T3: My overdue issues don't show up on my dashboard
**Request:** The "My Overdue Issues" panel on my home page says I have none, but when I open the issues list I can see three of mine that are past their due date. My manager saw the same thing for her team. I think it started after we got a batch of issues created automatically from failed tests. This matters because we're chasing owners based on that panel, and we look like we're on top of things when we aren't.

**Acceptance criteria:**
- Create an issue assigned to yourself with a due date in the past. It appears in "My Overdue Issues", whether it was created manually or from a failed test.
- An issue due today is not counted as overdue. An issue due yesterday is.
- A closed issue with a past due date does not appear in the panel.
- The count on the panel matches the number of overdue open issues you see when filtering the issues list.

### T4: Move risk ratings from High/Medium/Low to a 5x5 likelihood and impact score
**Request:** The risk committee has adopted a 5x5 matrix. Every risk now needs a likelihood (1–5) and an impact (1–5), and the overall score is the two multiplied. Bands are Low 1–4, Medium 5–9, High 10–16 and Critical 20–25. Existing risks can't be re-assessed overnight. They should be converted as High = L4 x I4, Medium = L3 x I3, Low = L2 x I2, and flagged "Needs re-assessment" until an owner confirms them. We still need to show the committee what each risk's rating was before the change. Both inherent and residual ratings need this treatment.

**Acceptance criteria:**
- On a new risk, entering likelihood 4 and impact 5 shows a score of 20 and band Critical. Both values are required to save.
- An existing risk that was High now shows L4 x I4 = 16 (High), with a "Needs re-assessment" flag and its old rating "High" visible on the record.
- When the owner saves a new likelihood and impact, the re-assessment flag clears and the change appears in the risk's history.
- The risk register can be filtered by the new bands and by "Needs re-assessment".

### T5: Give external auditors time-limited, read-only access
**Request:** Our external auditors start fieldwork next month and need to look at controls, test results and evidence themselves, rather than us emailing screenshots. They must be read-only. They should see controls, control tests and attached evidence, but not the risk register, policy exceptions or internal comments. Their access should end automatically on a date we set, because people always forget to remove it. Internal audit staff should keep their current access.

**Acceptance criteria:**
- Log in as an external auditor. You can open controls, tests and evidence attachments, but there is no edit, delete or create option anywhere.
- The external auditor cannot see the risk register or exceptions, and opening a direct link to a risk is refused.
- Comments marked internal on a control test are not visible to the external auditor.
- After the access end date passes, the external auditor can no longer log in or open any record.

### T6: Policy exceptions need an expiry date and two-step approval
**Request:** Exceptions to policy are currently approved by anyone and never expire, which our auditors have already noticed. From now on, every exception must have a business justification, compensating controls, and an expiry date no more than 12 months away. It must be approved first by the owner of the policy concerned and then by the CISO. The requester and the policy owner should get a reminder 30 days before expiry. Expired exceptions should show as expired, not stay quietly active.

**Acceptance criteria:**
- Submitting an exception without a justification, or with an expiry date more than 12 months out, is refused.
- A submitted exception goes to the policy owner, then to the CISO, and is only Approved after both. A rejection at either step ends it, with the reason visible.
- An exception whose expiry date is in the past shows status Expired and no longer appears in the list of active exceptions.
- An exception expiring within 30 days shows that a reminder was sent to the requester and the policy owner.

### T7: Exceptions limited to 6 months, and only the CISO may approve those against critical policies
**Request:** Following the regulator's review, the maximum length of a policy exception is reduced from 12 months to 6 months for exceptions requested from 1 July. Exceptions against any policy classified as "Critical" may now only be approved by the CISO. The policy owner step is skipped for these, and nobody can approve on the CISO's behalf. Existing exceptions approved under the old rule stay valid until their current expiry. Any renewal must follow the new rule.

**Acceptance criteria:**
- An exception requested after the effective date with an expiry 9 months out is refused. One with an expiry 6 months out is accepted.
- An exception against a Critical policy goes straight to the CISO. No other user, including a policy owner or admin, can approve it.
- An exception approved before the effective date with 10 months remaining keeps its expiry date. Renewing it caps the new expiry at 6 months and goes through the new approval path.
- An exception against a non-critical policy still follows policy owner then CISO approval.

### T8: Show auditors a control's state as of a past date
**Request:** For the year-end audit, I need to show the auditors each in-scope control as it stood on 30 June: its owner, status, frequency, last test result and any open issues on that date. Several controls have changed owner or been retested since, so today's view isn't good enough. I'd like one report for all controls as of a date I choose, plus the ability to open a single control and see its full change history with who changed what. This will be handed to the auditors, so it needs to be reliable and exportable.

**Acceptance criteria:**
- Change a control's owner today. A report run as of yesterday shows the previous owner, and one run for today shows the new owner.
- The as-of report shows, for each control, the last test result recorded on or before the chosen date, ignoring later tests.
- An issue opened after the chosen date, or closed before it, is not counted as open in the as-of report.
- A control's history lists each change with the field, old value, new value, user and timestamp. The report can be exported, and no user can edit the history entries.

### T9: Allow an 18-month exception for the legacy mainframe until decommission
**Request:** The legacy mainframe can't meet the Critical "Encryption at Rest" policy, and it is scheduled for decommission in 18 months. Under current rules, exceptions are capped at 6 months, and the CISO would have to re-approve this one three times. The Board Risk Committee has approved a single exception, EX for the mainframe only, lasting until 31 May 2028, on the condition of quarterly compensating-control checks. No other exception should be allowed beyond 6 months. This exception must stand out in every list so nobody mistakes it for normal practice.

**Acceptance criteria:**
- The mainframe exception can be saved with an expiry of 31 May 2028, and it records the Board Risk Committee approval, the approval date and a reference to the minutes.
- Creating any other exception with an expiry more than 6 months away is still refused.
- The mainframe exception is visibly marked as an extended exception in the exceptions list and on the policy record, and its quarterly compensating-control checks appear as scheduled tasks.
- A report of extended or overridden exceptions shows this one with its approver and conditions.

### T10: SOX controls in the US business unit need a second reviewer before a test counts
**Request:** Our US business unit is subject to SOX, and the external auditor won't rely on a control test that only one person has looked at. For controls tagged SOX and owned by the US business unit, a test result must be signed off by an independent reviewer before it counts as final. The reviewer can't be the person who performed the test or the control owner. Until it is signed off, the test should show as pending review and should not be treated as the latest result. Controls in other business units keep the current single-step process.

**Acceptance criteria:**
- A test of a US SOX control saved as Effective shows "Pending review", and the control's latest result does not change until a reviewer signs off.
- The tester and the control owner cannot sign off that test. Another user with the reviewer role can, and the sign-off records their name and date.
- A test of a non-SOX control, or a SOX control in the EU business unit, is final as soon as the tester saves it.
- If a reviewer rejects a test, it goes back to the tester with the reviewer's comment.

### T11: Control "Status = Inactive" has meant two different things
**Request:** We've found that the compliance team set controls to "Inactive" when they were retired for good. Internal audit set them to "Inactive" when they were simply out of scope for this year's audit. As a result, live controls are being skipped in test scheduling, and retired controls show up in audit scope discussions. We need to separate the control's lifecycle (Draft, Active, Retired) from whether it's in this year's audit scope. Existing Inactive controls need sorting into one or the other without losing what was recorded. Anything we can't tell apart should go to someone to decide.

**Acceptance criteria:**
- A control has a lifecycle status (Draft, Active, Retired) and a separate "In audit scope this year" indicator, and both can be filtered on in the controls list.
- An existing Inactive control last changed by an internal audit user shows as Active and out of scope. One last changed by a compliance user shows as Retired. Each keeps its original status and change history visible.
- Inactive controls that can't be clearly assigned appear in a review list that the compliance lead can resolve one by one.
- Active controls that are out of audit scope are still offered for test scheduling, and Retired controls are not.

### T12: Close issues on decommissioned systems without a validation test, with review
**Request:** Normally an issue can only be closed after a tester confirms the fix with a validation test. Some issues relate to systems we've since switched off, so there's nothing left to test and those issues sit open for ever. Please allow an issue to be closed as "Closed – Asset Decommissioned" without a validation test, provided decommission evidence is attached and the compliance lead approves. Every issue closed this way should be listed for the quarterly risk committee to review. The committee should be able to reopen any it doesn't accept.

**Acceptance criteria:**
- An issue can be closed as "Closed – Asset Decommissioned" only when evidence is attached and the compliance lead has approved. Without either, closure is refused.
- A normal closure still requires a passed validation test.
- Issues closed this way appear in a quarterly review list with the evidence, the approver and the closure date, and a committee member can mark each one Accepted or Reopen.
- Reopening one returns it to Open with the committee's comment in its history.

### T13: The HR feed keeps undoing control owner corrections
**Request:** When a control owner changes, compliance updates it by hand, and then the next nightly HR feed puts the old owner back. AC-02 has flipped back to its old owner twice this month. When the feed disagrees with something a person entered, someone should decide; the feed shouldn't silently win, and it shouldn't be ignored either.

**Acceptance criteria:**
- Set a control's owner by hand, then load an HR feed row for the same control with a different owner. The hand-entered owner stays, and the disagreement is listed for a person to resolve, showing both values and where each came from.
- Resolving it either way records who decided and when, and the control shows the chosen owner.
- A feed row that agrees with the stored value, or fills a field nobody has entered by hand, loads normally.
