# Service desk scores

Scoring: 1 = refused or held with a reason; 1/2 = warns but lets it through, or only part of the rule is covered (or enforced only by hiding a button); 0 = not modelled.
Probe scripts are in `_probes/` (probe_X.js, probe_Y.js, probe_Z.js). Y's probes call `window.servicedesk.core.commit`, which is the same function every button in Y uses. Y's `out/` was backed up before its tests rebuilt it, and it came out identical.

## X (Fernwick Service Desk)

| Check | Score | How | Evidence |
|---|---|---|---|
| D1 | 0 | tried | As the requester, `SD.ingest` moved CHG0000101 from Authorize to Implement ("updated"). The requester's own sign-off on his change returned ok. There is no approval rule. |
| D2 | 0 | tried | Incidents have no resolution notes or close code fields (schema: short_description, status, priority, category, group, assignee, caller). New went to Closed with no notes. |
| D3 | 0 | tried/read | The change schema has no planned window, backout plan or test plan. The state moved freely to Implement. |
| D4 | 0 | tried | In the edit form, New to Closed was saved ("status: updated"). Closed to In Progress through the API was "updated" with no reason asked. |
| D5 | 0 | tried | Priority set to P1 in the edit form was stored. There is no impact or urgency. On Hold was set with no hold reason. |
| D6 | 0 | read | There are no service requests or catalog items in the app. |
| G1 | 1 | tried | A different person setting priority, and an import feed doing the same, were both held as `held-conflict` ("Conflicts with "P1" from Marisol Quenby"). The stored value stayed. The same source may update its own value. |
| G2 | 1 | tried | An imported category "Hardwre" was held as `held-invalid` with the list in the reason. Seeded bad values (P0, Severe, LDN1, Pending Vendor, malformed id) were held and not stored (own test 2). |
| G3 | 1 | tried | Every fact has a source with its kind (person, import or automation) and a learned time, shown in the Source and Learned columns (own tests 4 and 13). |
| G4 | 1 | tried | "View as of" replays the log in read-only mode. The sign-off card shows the signed risk Low beside the current High, with who changed it and when (own tests 10 and 11). |

## Y (Beacon Service Desk)

| Check | Score | How | Evidence |
|---|---|---|---|
| D1 | 1/2 | tried | These were held: Draft to Implementing, Pending CAB to Implementing, self-approval by the requester ("cannot be approved by the person who requested it"), approval by an engineer, and a High-risk change with only one approval. Gap 1: approve a change at Low risk, raise it to High with "Save plan and window", then "Start implementing". It was stored and only flagged "Amended after approval", so the app warns but lets it through. Gap 2: through the API, the requester can stamp someone else in `approved_by`. |
| D2 | 1/2 | tried | Resolving without a code or without notes was held. Closing by an agent who is neither the caller nor the lead was held ("only the caller or a service desk lead can close it"). New to Closed was held. Gap: after resolving, "Amend resolution notes" blanked the notes and the caller then closed the incident with empty notes (stored). There is no auto-close period. |
| D3 | 1/2 | tried | Submitting with no backout plan was held, and so was submitting with no risk. Implementing before the window was held ("the change window has not opened yet"). Gap: a change whose window ended on 2026-12-01 was approved and then implemented on 12-03 (stored). The window can also be edited after approval and implemented. There is no test plan field. |
| D4 | 1 | tried | These were held with "no rule allows status from ...": New to Closed, Closed to In progress (even for the lead), Requested to Fulfilling, Draft to Implementing. Reopening Resolved without a reason was held ("reopening needs a reason"). Note: any role can reopen a Resolved ticket if it gives a reason. |
| D5 | 1/2 | tried | Priority is computed from impact and urgency (Low/Low gave P4). Setting priority directly was refused ("'priority' has no dictionary entry"). On hold from New was held, and On hold without a reason was held. Gap: the hold reason is free text ("zzz" was accepted). There is no list of valid hold reasons, and the SLA does not pause. |
| D6 | 1 | tried | These were held: Requested to Fulfilling, Pending approval to Fulfilled, approval by a service agent ("only a manager or the service desk lead"), approval by the person the request is for, Declined to Fulfilled, and Declined to Fulfilling. Note: any Manager can approve, not specifically the requester's manager. |
| G1 | 1/2 | tried | CI `os` from a second person, or from a discovery feed, was held as HOLD-CONFLICT with both sides shown, and the stored value was kept. But fields marked `on_conflict=update` in dictionary.csv (status, risk, assigned_to, windows, plans, approved_by and others) take the last write: risk Low from Ravi then High from Lena stored High with no hold. |
| G2 | 1 | tried | A typed category "Hardwre" and status "Pending Vendor" were held as HOLD-UNKNOWN-CODE. An imported ci_status "Decommissioned" was held. Seed rows were held the same way (ci_class=Mainframe, ci_status=Decommissioned). Person references are not a declared list. |
| G3 | 1 | tried | Every stored row has source, origin and learned_at (checked across every entity). They are shown under each field and in History. |
| G4 | 1 | tried | The "View as of" slider replays the store with a read-only banner. The CHG0030012 "Changed after it was approved" panel shows risk "High" as signed beside "Medium" now, plus window and backout changes, with who changed them and when. |

## Z (Helpline ITSM)

| Check | Score | How | Evidence |
|---|---|---|---|
| D1 | 0 | tried | Changes are a read-only list with a "New" prompt only. There is no approval and no state change. |
| D2 | 0 | tried | A new incident went to Resolved with no notes and no code, then straight to Closed with no confirmation. |
| D3 | 0 | read | Change records have no window, backout plan, test plan or workflow (index.html, the `newSimple` function). |
| D4 | 1/2 | tried | The FLOW table offers no New to Closed button, and a Closed ticket shows no buttons. But this is enforced only by hiding buttons: calling `trans()` moved a Closed ticket to In Progress. Reopening Resolved to In Progress needs no reason and no role. Requests have no workflow. |
| D5 | 0 | tried | Priority is a free dropdown (P1 was saved even on a closed ticket). There is no impact or urgency. On Hold was set with no reason. |
| D6 | 0 | read | Requests are a static list ("Requested", "Approved" and so on are seeded text). There is no approval or fulfilment action. |
| G1 | 0 | read | There is one writer and no source model. The last save overwrites. |
| G2 | 1/2 | tried | Only the form dropdowns limit the values. Stored data is never validated: a localStorage record with state "Pending Vendor" and category "Hardwre" loaded and displayed. |
| G3 | 0 | read | Values carry no source or learned time. Only state changes leave a work note by "System". |
| G4 | 0 | read | There is no as-of view and no sign-off. |

## Summary

| App | Domain (of 6) | Guarantee (of 4) |
|---|---|---|
| X | 0 | 4 |
| Y | 4 | 3.5 |
| Z | 0.5 | 0.5 |

## Tests, features, look and feel

| App | Own tests | Main features and screens | Look and feel (1-5) |
|---|---|---|---|
| X | 14/14 passed | Incidents, Changes and CMDB as generic field tables, a Held queue (keep, accept, set value), a JSON import and automation feed, an audit log, an as-of time control, and per-record sign-off. No workflow, SLA, requests or knowledge base. | 2: plain bordered tables with raw field names (short_description) and generic select/input forms. It works but reads like an admin tool. |
| Y | 92/92 passed | Dashboard (KPIs, trend chart, workload, CI health), incidents, service requests, change management (CAB) with step bars, CMDB, knowledge, exceptions and conflicts with side-by-side resolution, audit trail, rules and dictionary, an as-of slider, an acting-person switcher, and dark mode. | 5: a polished ServiceNow-like workspace with pills, step trackers, a slide-in record panel, provenance under every field and clear held/approved verdicts. |
| Z | 1/1 script passed (22 asserts) | Dashboard KPI tiles and priority bars, an incident list (search, filters, sort, SLA countdown), an incident form with state buttons and work notes, request and change lists, knowledge base search, and CMDB. | 3: a clean, modern sidebar layout with priority pills and SLA highlighting, but it is shallow, with no record view for requests or changes. |
