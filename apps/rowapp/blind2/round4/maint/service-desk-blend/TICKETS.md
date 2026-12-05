# IT service desk: change tickets T1 to T12

### T1: Incidents waiting on the customer still show as SLA breached
**Request:** My team keeps getting flagged for breached incidents that we weren't actually working on. When we ask the user for information and set the incident to "On Hold – Awaiting Caller", the SLA timer looks like it keeps going. Last week three incidents went red overnight while the callers were out of office. Our monthly SLA numbers now look worse than they really are, and my manager is asking questions. Please fix this so time spent waiting on the caller doesn't count against us.

**Acceptance criteria:**
- Create a P3 incident, set it to "On Hold – Awaiting Caller" for a period, then set it back to In Progress. The time remaining on the resolution SLA is the same as when it went on hold.
- The incident's SLA view shows the on-hold period as paused, with its start and end times.
- An incident set to any *other* on-hold reason (for example "Awaiting Vendor") keeps its SLA timer running.
- Incidents that are already closed and were wrongly shown as breached show their corrected SLA result.

### T2: Load the server and laptop inventory from the asset spreadsheet into the CMDB
**Request:** Procurement has kept our hardware inventory in a spreadsheet for years and we want it in the CMDB, so agents can link incidents to the right machine. Below is the first batch exported from their sheet. Some rows are messy, and I'd rather be told about a problem row than have it loaded wrong. SRV-DB-01 is already in the CMDB because we entered it by hand at go-live, and I'm not sure which location is correct. Once this works we'll send the rest, about 4,000 rows.

```csv
asset_tag,name,ci_class,status,owner_email,location,serial_number,criticality
A-10021,SRV-DB-01,Server,In Use,dba-team@corp.example,Dublin,SN-77A1-0091,High
A-10022,SRV-APP-02,Server,In Use,app-support@corp.example,London,SN-77A1-0092,High
A-10023,SRV-APP-03,Server,In Stock,,London,SN-77A1-0093,Medium
A-10024,LAP-0142,Laptop,In Use,j.okafor@corp.example,Manchester,PF2K9QX1,Low
A-10025,LAP-0143,Laptop,In Use,m.silva@corp.example,Manchester,PF2K9QX2,Low
A-10026,,Laptop,In Use,r.patel@corp.example,Leeds,PF2K9QX3,Low
A-10027,FW-EDGE-01,NETAPPL,In Use,network@corp.example,London,FG100F-55120,High
A-10028,LAP-0144,Laptop,RETRD,s.cohen@corp.example,Leeds,PF2K9QX4,Low
A-10029,LAP-0145,Laptop,In Use,t.nguyen@corp.example,london,PF2K9QX5,low
A-10024,LAP-0142,Laptop,In Use,j.okafor@corp.example,Manchester,PF2K9QX1,Low
A-10030,SRV-WEB-01,Server,In Use,web-ops@corp.example,Frankfurt,SN-88B2-0001,Medium
A-10031,LAP-0146,Laptop,In Use,former.employee@corp.example,Leeds,PF2K9QX6,Low
A-10032,SRV-BKP-01,Server,In Use,infra@corp.example,Dublin,SN-88B2-0002,
```

**Acceptance criteria:**
- Setup: if SRV-DB-01 is not already in the CMDB, create it with location London before loading. After the load, SRV-DB-01 still shows London, and the load result lists it as a conflict (London vs Dublin) for someone to decide. It is not silently overwritten.
- Rows with a blank name (A-10026), an unknown class (NETAPPL), or an unknown status (RETRD) are not loaded. Each one appears in a rejected-rows list with a plain reason.
- The duplicate A-10024 row creates only one CI. Loading the same file a second time creates no new CIs.
- Rows that differ only in letter case ("london", "low") load with the standard values London and Low. A user can search for LAP-0145 and link it to an incident.

### T3: Normal changes to high-criticality systems need CAB approval
**Request:** Since go-live, changes to important systems have gone ahead with only the team lead's sign-off. Going forward, any Normal change that affects a configuration item with High criticality must be approved by the Change Advisory Board before it can be scheduled. The CAB should be able to approve, reject, or send it back with questions. Lower-criticality changes keep the current single approval. Standard and Emergency changes are not affected by this.

**Acceptance criteria:**
- Raise a Normal change against a High-criticality CI (for example SRV-DB-01). After team lead approval it goes to CAB, and it cannot be moved to Scheduled until a CAB member approves it.
- A Normal change against a Low-criticality CI can be scheduled after team lead approval alone.
- When a CAB member sends a change back with a question, it returns to the requester with the question visible. Resubmitting it goes back to CAB.
- The change record shows who approved or rejected at each step, and when.

### T4: Contractors from our managed-service partner should only see their own work
**Request:** We've brought in a partner to handle desktop support, and their staff now have logins. Right now they can see every incident in the system, including HR and security tickets, and that isn't acceptable. They should only see and work on tickets assigned to the "Partner Desktop" group. They must not be able to see or approve changes, and they must not be able to edit the CMDB. Our own agents' access should stay as it is.

**Acceptance criteria:**
- Log in as a partner user. Only incidents and requests assigned to Partner Desktop appear in lists and search. Opening the link to any other incident is refused.
- A partner user cannot see the Changes area and cannot approve anything.
- A partner user can view the CIs linked to their tickets but cannot edit or create CIs.
- An internal service desk agent can still see all incidents, including Partner Desktop ones.

### T5: Replace the single "Category" list with Category and Subcategory
**Request:** The single Category dropdown has grown to 40 values and nobody picks the right one, so our reporting is meaningless. We want two levels: a short Category list (Hardware, Software, Network, Access, Other) and a Subcategory list that depends on the Category chosen. Old values need to map to the new pair. For example, "Laptop Broken" becomes Hardware / Laptop and "Password Reset" becomes Access / Password. The old "Desktop" and "PC Hardware" values both become Hardware / Desktop. Existing incidents, including closed ones, must keep making sense in reports.

**Acceptance criteria:**
- On a new incident, choosing Category = Hardware shows only Hardware subcategories. Both fields are required to save.
- An existing incident that had "Password Reset" now shows Access / Password. An incident that had "PC Hardware" shows Hardware / Desktop.
- A closed incident still shows its original category somewhere on the record, for reference.
- The incidents-by-category report groups old and new incidents under the new categories, with no "blank" or "unknown" bucket for mapped values.

### T6: P1 resolution target reduced from 8 hours to 4 hours
**Request:** Following the outage review, the CIO has signed off a new service policy: Priority 1 incidents must be resolved within 4 hours instead of 8. This applies to P1 incidents opened on or after 1 March. Incidents already open before that date keep the 8-hour target, so we're not judged retroactively. The response target for P1 stays at 15 minutes. P2 to P4 targets are unchanged.

**Acceptance criteria:**
- A P1 incident created on or after the effective date shows a resolution due time 4 hours after opening.
- A P1 incident opened before the effective date, and still open, keeps its 8-hour due time.
- An incident raised as P3 and upgraded to P1 after the effective date gets the 4-hour target.
- The SLA compliance report for March shows P1s measured against 4 hours and February P1s against 8 hours.

### T7: Access requests need the requester's line manager to approve before fulfilment
**Request:** Audit found that people were requesting access to finance and HR applications and getting it without anyone checking. From now on, any service request in the "Application Access" catalogue must be approved by the requester's line manager before the fulfilment team can work on it. If the manager rejects it, the request should close and the requester should be told why. If the manager doesn't respond in 3 business days, send a reminder. If the request is raised on someone else's behalf, the manager of the person getting the access approves.

**Acceptance criteria:**
- Submit an Application Access request. It shows as "Awaiting Manager Approval", and the fulfilment group cannot start work on it.
- The line manager can approve or reject it, with a reason. A rejection closes the request, and the requester sees the reason.
- A request raised by A on behalf of B goes to B's manager, not A's.
- A request left unapproved for 3 business days shows that a reminder was sent to the manager.

### T8: Show what an incident looked like at a past date, and who changed priority
**Request:** We've had a complaint from a business unit that we downgraded their incident to make our SLA look better. I need to see exactly what the incident looked like at 9am on a given day: its priority, assignment group, status and SLA due time. I also need a report of every incident whose priority was lowered in the last 90 days, showing who did it, when, and from what to what. This will go to the customer and to internal audit, so it has to be trustworthy.

**Acceptance criteria:**
- On any incident, a user can pick a past date and time and see the priority, status, assignment group and SLA due time as they were at that moment.
- Change an incident's priority from P2 to P3. The downgrade report then lists that incident with the user, the timestamp, old value P2 and new value P3.
- A normal agent cannot edit or delete the history entries shown.
- The report can be filtered by date range and exported.

### T9: Let the interim CFO's access requests skip manager approval for 30 days
**Request:** Our interim CFO, Dana Whitfield, starts on Monday. She reports directly to the board, so she has no line manager in the system. Her access requests to the finance applications keep sitting in "Awaiting Manager Approval" with nobody to approve them. The CIO has approved in writing that, for her only, Application Access requests may go straight to fulfilment for 30 days from her start date. After that, the normal rule applies, with the CEO as her approver. Audit will ask about this, so it must be obvious that her requests were handled as an exception and who allowed it.

**Acceptance criteria:**
- An Application Access request for Dana Whitfield raised during the 30-day window goes straight to fulfilment. The request shows it was exempted, by whom, and the exception end date.
- The same request type for any other user still waits for line manager approval.
- A request for Dana Whitfield raised after the window ends goes to her designated approver for approval.
- An administrator can open a list of all active and expired approval exceptions, showing the person, the reason, the approver and the dates.

### T10: SLA timers should follow each country's business hours and public holidays
**Request:** Our SLA clocks all run on UK office hours, which makes no sense for the other offices. The German office works 07:00 to 17:00 and observes German public holidays. Singapore works 09:00 to 18:00 with Singapore holidays. The UK stays at 08:00 to 18:00 with UK bank holidays. The SLA should follow the caller's location, not the agent's. P1 incidents remain 24x7 everywhere.

**Acceptance criteria:**
- A P3 incident raised by a Germany-based caller at 16:30 on a Friday has its due time calculated using German hours, skipping the weekend and any German public holiday.
- The same incident raised by a UK-based caller on a German public holiday that is a normal UK working day counts that day as working time.
- A P1 incident from any country runs its timer around the clock.
- Changing an open incident's caller to someone in another country recalculates the due time, and the incident shows which calendar it uses.

### T11: "Close Code" has meant two different things and needs to be split
**Request:** We've discovered that the service desk has been using "Close Code" to say how an incident was fixed, such as "Rebooted" or "Reinstalled software". Meanwhile, problem management has been using the same field to record the underlying root cause, such as "Faulty patch" or "Capacity". Our reports mix the two together and are useless for both teams. We need a separate "Resolution Method" and "Root Cause" from now on. Existing incidents need to move to the right field based on what was entered, and anything unclear should be left for someone to review. Nobody should lose the original value that was recorded.

**Acceptance criteria:**
- Closing a new incident requires a Resolution Method. Root Cause is available and optional for the service desk, and required when the incident is linked to a problem.
- An existing incident closed with "Rebooted" shows Resolution Method = Rebooted. One closed with "Faulty patch" shows Root Cause = Faulty patch. Both still show the original Close Code value for reference.
- Existing incidents whose old value can't be clearly assigned to one field appear in a "Needs review" list that a team lead can work through and assign.
- The resolution report and the root cause report each show only their own values.

### T12: Emergency changes may skip CAB but must be reviewed afterwards
**Request:** When production is down, we can't wait for the weekly CAB, even for High-criticality systems. Please add an emergency path. An Emergency change can go ahead as soon as the on-call emergency approver authorises it, which can be by phone, with the approver named on the change. Within 2 business days of implementation, every emergency change must be reviewed by CAB, which records whether the emergency was justified. Changes that miss the review deadline need to stand out. Auditors will ask for the list each quarter.

**Acceptance criteria:**
- An Emergency change against a High-criticality CI can be moved to Implement once an emergency approver is recorded, without CAB approval. The change shows it used the emergency path.
- After implementation, the change shows "Post-implementation review due" with a deadline 2 business days later, and it cannot be closed until CAB records a review outcome (Justified / Not justified) with a comment.
- An emergency change past its review deadline appears in an overdue-reviews list.
- A report for a chosen date range lists all emergency changes, with the emergency approver, implementation date, review date and outcome.

### T13: The nightly asset feed keeps undoing our corrections
**Request:** We correct a configuration item's location or owner by hand when the asset spreadsheet is wrong, and then the next feed from procurement puts the wrong value back. Last week we fixed SRV-APP-02's location to Leeds three times. We don't want the feed to win silently, and we don't want it ignored either: when it disagrees with something a person entered, someone should decide.

**Acceptance criteria:**
- Set a CI's location by hand, then load a feed row for the same CI with a different location. The hand-entered value stays, and the disagreement is listed for a person to resolve, showing both values and where each came from.
- Resolving it either way records who decided and when, and the CI shows the chosen value.
- A feed row that agrees with the stored value, or sets a field nobody has entered by hand, loads normally.
