# Service desk scores (V, W, X, Y, Z)

Method: every app was built and run. For V, W, Y and Z (all on the DERPYBase row engine), the bad actions were tried in the running page (Playwright, file://) through the page's own write path `core.commit()`. Each app.js has no other way to write the store: 2 `core.commit` calls and 0 `store.push` calls each. Probe scripts and full logs: `_probes/{V,W,Y,Z}.scen.js` run by `_probes/harness.js`. For X (a plain in-memory page) the actions were tried by clicking through the UI (`_probes/X.ui.js`). "Held" means the gate refused the row and showed a stated reason.

## V

| Check | Score | How | Evidence |
|---|---|---|---|
| D1 | 1 | tried | Draft->Implementing, Draft->CAB approved and Pending CAB->Implementing were held ("no rule allows"). Approval by the requester was held ("cannot be approved by the person who requested it"), approval by a service agent was held ("only a change manager"), and a High-risk change with no second approver was held. Approval by a change manager went through. |
| D2 | 1/2 | tried | Resolving with no code, or with notes but no code, was held ("choose a resolution code first"). Closing is only allowed from Resolved. An agent who is not the caller was held when closing, but the service desk lead closed straight away with no caller confirmation and no auto-close period. |
| D3 | 1/2 | tried | Submitting with no backout plan was held, and so was submitting with no risk. Implementing before the window opened was held. Implementing after the window had closed (11-02) went through. There is no test plan field. |
| D4 | 1 | tried | New->Closed was held, Closed->In progress was held, and reopening Resolved without a reason was held ("reopening needs a reason"). Reopening with a reason went through. |
| D5 | 1/2 | tried | Writing `priority` directly was refused (no dictionary entry, so it is computed only). On hold with no reason was held, and New->On hold was held. But a nonsense hold reason "zzz" was accepted, because hold_reason is free text. |
| D6 | 1 | tried | Requested->Fulfilling and Requested->Fulfilled were held. Approval by the person the request is for was held, and so was approval by an agent. Over the limit, approval by the lead was held ("needs a manager"). Declined->Fulfilling and Declined->Fulfilled were held. |
| G1 | 1 | tried | A second source sent a different impact and a different category. Both were held as HOLD-CONFLICT ("a person must choose") and the stored values stayed the same. Workflow fields are declared on_conflict=update. |
| G2 | 1 | tried | category "Bogus" and status "Frozen" were held as HOLD-UNKNOWN-CODE. Bad seeded values were also held at build (8 unknown-code holds, e.g. ci_class "Mainframe"). |
| G3 | 1 | tried | Every stored row carries source, origin and learned_at (checked on a probe row), and these show in the record history and audit trail (app.js:145). |
| G4 | 1 | tried | The "View as of" slider replays the store (core.stateAt at the earliest moment shows 32 entities, against 95 now). Moving window_end after CAB approval set the "amended after approval" flag, and the record shows the signed value beside the current one (app.js:154). |

## W

| Check | Score | How | Evidence |
|---|---|---|---|
| D1 | 1 | tried | Draft->Implementing, Draft->Scheduled and Awaiting->Implementing were held. Approval by the requester was held. Approval by a resolver or an employee was held. A High-risk change approved by a manager was held ("needs the change manager"). A Medium-risk change approved by a manager went through. |
| D2 | 1/2 | tried | Resolving with no code or with no notes was held ("record a resolution code and resolution notes"). A resolver outside the service desk was held when closing, but a service desk agent closed straight away with no caller confirmation and no auto-close period. |
| D3 | 1/2 | tried | Submitting with no backout plan was held (the guard needs type, risk, plan, backout and window). Implementing before planned_start was held. Implementing after the window had closed went through, and an Emergency change was implemented before its window. There is no test plan field. |
| D4 | 1 | tried | New->Closed, New->Resolved and Closed->In progress were held, and reopening with no reason was held. Reopening with a reason went through. |
| D5 | 1 | tried | Writing priority was refused (computed only). New->On hold was held, a blank hold reason was held, and "zzz" was held as HOLD-UNKNOWN-CODE (the hold reason comes from a list). "Awaiting customer" went through. |
| D6 | 1/2 | tried | With approval_required=yes, New->In progress was held. Approval by the requester was held, approval by a resolver was held, and Rejected->In progress/Resolved were held. Bypass: approval_required is an editable field on the request form. Setting it to "no" went through, and then New->In progress went through with no approval. |
| G1 | 1/2 | tried | Two values in one change were held as HOLD-CONFLICT. A second source with a different impact or category in a later change simply overwrote the value (impact 3->1, category Software->Network). |
| G2 | 1 | tried | category "Bogus" and status "Frozen" were held as HOLD-UNKNOWN-CODE. Bad seeded values were held at build (impact "4", category "Telepathy"). |
| G3 | 1 | tried | Every row has source, origin and learned_at (checked on a probe row). The drawer history and the audit trail show source, origin and time (src/app.js:172, 227). |
| G4 | 1/2 | tried | The "What we knew on" slider works (46 entities at the earliest moment, against 114 now). Moving planned_end after approval was simply stored. The old value is visible only struck through in the history or audit trail; nothing flags it or sets it beside what was signed. |

## X

| Check | Score | How | Evidence |
|---|---|---|---|
| D1 | 0 | tried | A change ticket has the same buttons as an incident. Assigning it moved it New->In Progress, and it can be resolved. There are no approvals (NOTES says "Next: approvals for changes"). |
| D2 | 1/2 | tried | Resolving with no comment was blocked ("Add a resolution comment"). Any comment "x" was enough, and there is no resolution code. Close is only offered from Resolved, but it went through straight away with no confirmation. |
| D3 | 0 | tried | There is no window, backout plan, test plan or risk on changes. |
| D4 | 1/2 | tried | New->Closed is not offered and Closed has no buttons (index.html NEXT map). Resolved->In Progress (reopen) went through with no reason and no role check. |
| D5 | 1/2 | tried | Priority is only computed from impact and urgency (there is no field to type it). Put on hold went through with no reason. |
| D6 | 0 | tried | A Request uses the incident workflow, with no approval step. |
| G1 | 0 | read | Single in-memory source; there is no conflict handling. |
| G2 | 0 | read | Values come from hard-coded arrays and dropdowns. There is no declared-list check on stored or seeded data. |
| G3 | 0 | read | Only free-text activity notes, mostly by "System". Values have no source or time. |
| G4 | 0 | read | There is no history replay and no sign-off record. |

## Y

| Check | Score | How | Evidence |
|---|---|---|---|
| D1 | 1/2 | tried | Draft->Implementing, Draft->Approved and Submitted->Scheduled were held. Approval by the requester was held, and a High-risk change approved by a Manager was held. But a Medium-risk Normal change was approved by a person with the "Requester" role, and then scheduled and implemented. |
| D2 | 1/2 | tried | Resolving with no notes was held. There is no resolution code at all. Closing straight after resolving went through with no confirmation or auto-close. |
| D3 | 1/2 | tried | Submitting with no backout plan or risk was held. Implementing before window_start (12-20) went through, and so did implementing a month after the window. There is no end date and no test plan. |
| D4 | 1/2 | tried | New->Closed, New->Resolved and Closed->In progress were held. Resolved->In progress (reopen) went through with no reason. |
| D5 | 1/2 | tried | Writing priority was refused (computed only), New->On hold was held and a blank reason was held. But "zzz" was accepted as a hold reason (free text). |
| D6 | 1/2 | tried | Over the limit with no approver, start was held, and Rejected->In progress/Fulfilled were held. But the requester named themselves as approver and the request started. A Requester-role approver was accepted. Lowering the cost to 10 on the edit form let the request start with no approval. |
| G1 | 1/2 | tried | Two values in one change were held as HOLD-CONFLICT. A second source in a later change overwrote impact and category. |
| G2 | 1 | tried | category "Bogus" and status "Frozen" were held as HOLD-UNKNOWN-CODE. A bad seeded impact "Critical" was held at build. |
| G3 | 1 | tried | Every row has source, origin and learned_at (checked on a probe row), shown in the history and the audit trail (app/app.js:107, 177). |
| G4 | 1/2 | tried | The time slider works (45 entities at the earliest moment, against 114 now). There is no signed-versus-now view; a value changed after approval is visible only in history. |

## Z

| Check | Score | How | Evidence |
|---|---|---|---|
| D1 | 1/2 | tried | New->Implement, New->Scheduled and Authorize->Implement were held. Approval by the requester was held, and a High-risk change approved by a Manager was held. But a Medium-risk Normal change was approved by a person with the "Requester" role, and then implemented. |
| D2 | 1 | tried | Resolving with no code, or with notes but no code, was held. Closing with no confirmation inside the auto-close period was held ("the requester must confirm, or wait for the auto-close period"). Closing with confirmed=Yes went through, and so did closing after 3 days. |
| D3 | 1/2 | tried | Authorize with no risk or backout plan was held. Scheduling with no window was held, and implementing before planned_start was held. Implementing after planned_end had passed went through. There is no test plan. |
| D4 | 1/2 | tried | New->Closed, New->Resolved and Closed->In progress were held. Resolved->In progress went through with no reason. |
| D5 | 1 | tried | Writing priority was refused (computed only). New->On hold and a blank reason were held, and "zzz" was held as HOLD-UNKNOWN-CODE (the hold reason comes from a list). "Awaiting customer" went through. |
| D6 | 1/2 | tried | Over the auto-approve limit, start was held. Self-approval was held, a 5000 request approved by an agent was held ("needs a Manager"), and Rejected->In progress/Fulfilled were held. But a 500 licence was approved by a Requester-role person. Lowering the cost to 50 on the edit form let the request start with no approval. |
| G1 | 1/2 | tried | Two values in one change were held as HOLD-CONFLICT. A second source in a later change overwrote impact and category. |
| G2 | 1 | tried | category "Bogus" and status "Frozen" were held as HOLD-UNKNOWN-CODE. A bad seeded category "Telephony" was held at build (out/store.json). |
| G3 | 1 | tried | Every row has source, origin and learned_at (checked on a probe row), shown in the history and the audit trail (app/app.js:104, 173). |
| G4 | 1/2 | tried | The time slider works (6 entities at the earliest moment, against 138 now). There is no signed-versus-now view; changes after approval are visible only in history. |

## Summary

| App | Domain (of 6) | Guarantees (of 4) | Own tests |
|---|---|---|---|
| V | 4.5 | 4 | 92 passed, 0 failed |
| W | 4.5 | 3 | 93 passed, 0 failed |
| X | 1.5 | 0 | 10 passed (ALL PASS) |
| Y | 3 | 3 | 73 passed, 0 failed |
| Z | 4 | 3 | 71 passed, 0 failed |

## Features and screens

- **V (Beacon):** dashboard (KPIs, trend over recorded time, needs-attention, workload, CI health), incidents, requests, changes/CAB, CMDB, knowledge, exceptions and conflicts (keep/accept), audit trail, rules and dictionary, view-as-of slider, signed-versus-now, acting-as, dark mode.
- **W (Deskline):** home with KPIs, trend and attention list; incidents, requests, changes, problems, knowledge (second reviewer), CMDB, held changes, audit trail, rules and dictionary, drawer editing, SLA pause, time slider, acting-as, dark mode.
- **X (Helmsman):** dashboard cards, ticket list with filters, ticket detail with state buttons and notes, new ticket form, knowledge base search, config item list. In memory, with no persistence, approvals or history.
- **Y (Deskline ITSM):** dashboard (KPIs, trend, priority bars, workload, attention), incidents, requests, changes (freeze while the CI has a live P1), CMDB health, knowledge, exceptions, audit trail, rules, time slider, acting-as, dark mode.
- **Z (Northgate):** overview (8 KPIs, priority bars, workload, urgent list), a combined tickets list (incidents, requests, changes, problems), new incident, CMDB, knowledge, exceptions, audit trail, rules, time slider, acting-as, dark mode.

## Look and feel (1-5, compared with each other)

- **V: 5.** Polished, dense dashboard with a two-series trend, an attention list with clear pills, and CI health; the most complete-feeling of the five.
- **W: 4.** The same clean template with the broadest module list, but the dashboard leaves large empty areas.
- **Y: 4.** Clean and consistent, and the priority bar chart adds variety, but it has fewer screens and less depth than V or W.
- **Z: 4.** Tidy overview with eight KPI cards and an urgent list; tickets share one list, which feels less organised per type.
- **X: 2.** Plain, sparse admin page: four cards and two tables, an empty-looking dashboard, and no drawer or visual hierarchy.
