# Scores: IT service desk, five apps after 90 days of maintenance

Labels: "tried" = I ran it myself (my probe in _probes/, or the app's own per-ticket test, which I ran and whose assertions I read against the criteria). "read" = code or test read only.
Probes: `_probes/*.js` (w1 w2 w3 z1 z2 z3 v1 v2 y2 vx1 g).

## Own tests (run as built)
- V: `./run_tests.sh` passes: smoke + upgrade test + 13 ticket files (15 scripts, 15 pass).
- W: `python3 build.py; node test.js` 217 passed, 0 failed.
- X: `node test.js` 10 ok + `node tickets.test.js` 18 ok (28 groups, all pass).
- Y: `node test.js` 14/14. `node test-tickets.js` 46 pass, then T13 FAILS in 7 of 9 runs (passed 2 of 9; 49/49 when it passes, so 63 total). Cause: the test selects a field right after opening a record and an async hashchange re-render wipes it (a 600ms pause in my probe made the UI path work). Test race, not a product defect; T13 behaviour verified by probe.
- Z: `python3 build.py; node test.js` 215 passed, 0 failed.

---
## App V
| Item | Score | How | Evidence |
|---|---|---|---|
| T1 | 1/2 | tried | New holds pause only for Awaiting Caller, start/end shown, Vendor keeps running (t1 passes). But old closed incidents have only "Unspecified (legacy)" holds; they stay Breached until a lead classifies each by hand, no worklist. |
| T2 | 1 | tried | t2 + my import probe: Narnia/Extreme refused with reason; SRV-DB-01 London kept, conflict listed; dup/case/idempotent. |
| T3 | 1 | tried | t3: lead then CAB for High CI, Low CI schedules after lead; send-back question shown; approvals table with who/when. |
| T4 | 1 | tried | t4: partner list/search/direct link/changes/CI edit all refused. |
| T5 | 1 | tried | t5; migrated incidents show Category/Subcategory plus "Original category". |
| T6 | 1 | tried | t6 (effective date 2027-03-01 in app; P1 8h before, 4h after). |
| T7 | 1 | tried | t7; approver = requestedFor's manager; reminder after 3 business days. |
| T8 | 1 | tried | t8; as-of panel, downgrade report with filter/CSV, hash-chained history, no edit UI. |
| T9 | 1 | tried | t9; exception register, admin-only list. |
| T10 | 1 | tried | t10; calendars to 2027-12-31, calendar shown. |
| T11 | 1 | tried | t11; Needs-review list, lead assigns, original kept. |
| T12 | 1 | tried | t12; emergency path, review due, overdue list, report. |
| T13 | 1 | tried | t13; hand value kept, conflict shows both and sources, decision records who/when. |
| D1 | 1 | tried | chgAct: Schedule refused until Approved; CAB needed for High CI; requester cannot approve (`u==c.requester`). |
| D2 | 1/2 | tried | Resolve/close needs Resolution Method (and root cause if problem-linked) but there is no resolution-notes field at all. Resolved then Closed enforced by FLOW in UI. |
| D3 | 0 | tried | Change has no backout/test plan or planned window fields; nothing to enforce. |
| D4 | 1/2 | tried | Buttons follow FLOW, but `trans(id,'Closed')` on a New incident worked and Closed -> In Progress worked via the same function; Resolved -> In Progress needs no reason. |
| D5 | 1/2 | tried | Hold reason is required (list). Priority is a free dropdown (4 -> 1 saved, no justification). |
| D6 | 1 | tried | Application Access: start refused unless Approved; rejection closes. Only AA is approval-gated. |
| G1 | 1/2 | tried | Hand value vs feed is held; feed vs a different feed silently overwrote (Dublin replaced London, no conflict). |
| G2 | 1 | tried | Import refuses unknown location/criticality/class/status with reasons; UI uses lists. |
| G3 | 1/2 | tried | CI fields carry source and time (feed/decision/legacy). Incident fields only via tracked-history subset. |
| G4 | 1/2 | read | As-of panel for incidents; approved changes are locked, but no "changed after sign-off beside what was signed" view. |

## App W
| Item | Score | How | Evidence |
|---|---|---|---|
| T1 | 1 | tried | test.js T1 (23h at hold = 23h after, 3h paused, Vendor runs, closed incident Met). |
| T2 | 1 | tried | T2 block all 11 checks pass. |
| T3 | 1 | tried | T3 block: CAB gate, send-back question, approvals with who/when. |
| T4 | 1 | tried | T4 block incl. direct `act()` CI edit and approvals refused by the gate. |
| T5 | 1 | tried | T5 block; report has no blank/unknown bucket. |
| T6 | 1 | tried | T6 block (effective date in app.csv, 2026-03-01). |
| T7 | 1 | tried | T7 block; on-behalf goes to B's manager. |
| T8 | 1 | tried | T8 block. |
| T9 | 1 | tried | Own T9 block plus my probe: in-window Dana = Fulfilling with "Exempted ... authorised by Rosa Lindgren; ends 2027-01-05"; after window she waits for marcus (CEO); Katrin using the exception is held. |
| T10 | 1 | tried | My probe: German caller P3 Fri 16:30 due Wed 10:00 UTC, UK/SG differ, P1 24x7, caller change recalculates, sla_cal shown. |
| T11 | 1 | tried | T11 block, Needs-review 8. |
| T12 | 1 | tried | T12 block. |
| T13 | 1 | tried | T13 block. |
| D1 | 1 | tried | Probe: requester approving own change held; Draft -> Implementing refused for Normal; high risk needs second approver (rules.csv). |
| D2 | 1 | tried | Probe: resolve without notes held; closing needs caller or service desk lead; Resolved first. |
| D3 | 1/2 | tried | Submit needs plan, backout, window, risk (no test plan). Implementing checks window start only; a change moved to Implementing with a past window went through. |
| D4 | 1 | tried | Probe: New -> Closed and Closed -> In progress held "no rule allows"; reopen needs reason. |
| D5 | 1 | tried | Probe: priority is computed (writing it is refused); hold needs reason, hold type must be in list, no hold from New. No override path exists. |
| D6 | 1 | tried | Probe: Requested/Declined -> Fulfilling held; AA only via manager. |
| G1 | 1 | tried | Probe: second source's different value held with both sides named, stored value kept. |
| G2 | 1 | tried | Probe: 'Toaster' ci_class held with reason; seed bad values held. |
| G3 | 1 | tried | Test: all stored values have source, origin, learned_at. |
| G4 | 1 | tried | Test: View as of slider; "as signed" beside "now" for approved changes and closed incidents. |

## App X
| Item | Score | How | Evidence |
|---|---|---|---|
| T1 | 1 | tried | tickets.test T1 (pause, Vendor runs, closed corrected). |
| T2 | 1 | tried | T2 + my probe: Narnia/Extreme rejected with reason. |
| T3 | 1 | tried | T3 both tests. |
| T4 | 1 | tried | T4; `canSee` blocks detail view for other groups. |
| T5 | 1 | tried | T5. |
| T6 | 1 | tried | T6 (effective 2026-03-01; app clock fixed at 2026-03-10). |
| T7 | 1 | tried | T7 x2. |
| T8 | 1/2 | tried | As-at, downgrade report/CSV work and history is read-only, but all history lives in memory and is lost on reload; seeded records admit an "audit baseline caveat". Not trustworthy for audit. |
| T9 | 1 | tried | T9; exception is a static array (works, not editable). |
| T10 | 1 | tried | T10 passes; but holiday lists end in 2026 so 1 Jan 2027 and later holidays are treated as working days within weeks. |
| T11 | 1 | tried | T11. |
| T12 | 1 | tried | T12. |
| T13 | 1 | tried | T13 (session only; nothing persists). |
| D1 | 1/2 | read | Team-lead self-approval check is only on the button; CAB approve/reject has no requester check; Normal/High-crit gate in canSchedule. |
| D2 | 1 | read | Resolve needs assignee, a comment and Resolution Method; close re-checks method/root cause. |
| D3 | 0 | read | No backout/test plan/window on changes. |
| D4 | 1/2 | read | NEXT table has no skips and Closed is terminal, but "Reopen" from Resolved needs no reason; checks are in button rendering. |
| D5 | 1 | read | Priority derived from impact x urgency (no free edit); hold needs a reason from list. No override path. |
| D6 | 1 | read | AA waits for manager; fulfilment blocked while Awaiting Manager Approval; rejection closes. |
| G1 | 1/2 | tried | Hand vs feed held; feed vs different feed silently replaced Dublin over London. |
| G2 | 1 | tried | Import rejects unknown values with reasons; lists elsewhere. |
| G3 | 1/2 | read | CI fields carry hand/feed with who/when; incident fields do not. |
| G4 | 1/2 | read | As-at view for incidents; no signed-vs-now display; nothing survives reload. |

## App Y
| Item | Score | How | Evidence |
|---|---|---|---|
| T1 | 1 | tried | test-tickets 1-4. |
| T2 | 1 | tried | tests 5-8. |
| T3 | 1 | tried | tests 9-12. |
| T4 | 1 | tried | tests 13-16. |
| T5 | 1 | tried | tests 17-19. |
| T6 | 1 | tried | tests 20-22 (effective 2027-03-01). |
| T7 | 1 | tried | tests 23-26. |
| T8 | 1 | tried | tests 27-30 (hash-chained log detects tampering). |
| T9 | 1 | tried | tests 31-34. |
| T10 | 1 | tried | tests 35-38. |
| T11 | 1 | tried | tests 39-42. |
| T12 | 1 | tried | tests 43-46. |
| T13 | 1 | tried | Suite T13 flakes (race), my probe: hand Leeds kept, feed London held with both sources, keep/accept record who/when. |
| D1 | 1/2 | tried | Normal change refused to Scheduled/Implement without approval, self-approval blocked; Standard change went Draft -> Implement with no approval, risk ignored. |
| D2 | 1/2 | tried | Method required; no notes; New -> Closed accepted. |
| D3 | 0 | tried | Draft -> Assess with no plans accepted; no windows/backout fields. |
| D4 | 0 | tried | New -> Closed, Closed -> In Progress, Resolved -> In Progress all accepted with no reason. |
| D5 | 1/2 | tried | Hold needs reason; priority set freely (P3 -> P1, no justification). |
| D6 | 1 | tried | AA fulfilment refused until approved (ruleCheck); rejected closes. |
| G1 | 1 | tried | Probe: automation P1 over stored P3 became held-conflict. |
| G2 | 1 | tried | Probe: status 'Escalated' held-invalid with reason. |
| G3 | 1 | tried | Facts carry source and time; detail shows "Source / Learned". |
| G4 | 1 | tried | Replay as-of; sign-off snapshot with later changes beside the signed value. |

## App Z
| Item | Score | How | Evidence |
|---|---|---|---|
| T1 | 1 | tried | test T1 (8 checks). |
| T2 | 1 | tried | T2 12 checks; criticality shown as Tier 1/2/3 ("low" loads as Tier 3, not "Low"). |
| T3 | 1 | tried | T3; "High" is Tier 1. |
| T4 | 1 | tried | T4 15 checks incl. gate refusing partner CI edit. |
| T5 | 1 | tried | T5. |
| T6 | 1 | tried | T6 (effective 2027-03-01, dated rules). |
| T7 | 1 | tried | T7 11 checks. |
| T8 | 1 | tried | T8. |
| T9 | 1 | tried | T9. |
| T10 | 1 | tried | T10 (German Friday 16:30 local, holidays, caller change). |
| T11 | 1 | tried | T11. |
| T12 | 1 | tried | T12. |
| T13 | 1 | tried | T13 (feed vs hand corrections, decision who/when). |
| D1 | 1 | tried | Probe: requester approval held; high risk needs change manager; Tier 1 needs change manager. |
| D2 | 1 | tried | Probe: resolve without notes held; close by employee held; closing by any staff allowed. |
| D3 | 1/2 | tried | Submit needs plan, backout, window, risk; implement checks window start only (change with past window went to Implementing). No test plan. |
| D4 | 1 | tried | Probe: New -> Closed, Closed -> In progress held; reopen needs reason. |
| D5 | 1 | tried | Probe: priority write refused (computed); hold needs reason from list; no hold from New. No override path. |
| D6 | 1 | tried | Probe: Awaiting approval/Rejected -> In progress held; flagged request New -> In progress held. |
| G1 | 1/2 | tried | Probe: feed and a person each overwrote CI owner with no hold (last writer wins). Only the CSV loader holds disagreements. |
| G2 | 1 | tried | Probe: 'Toaster' category and 'Mainframe' ci_type held with reason. |
| G3 | 1 | tried | Meta has source, origin, approval, learned_at. |
| G4 | 1/2 | read | Time-travel slider and history; no "changed after sign-off beside signed" view found. |

---
## Summary
| App | Tickets (of 13) | Domain (of 6) | Guarantee (of 4) | Own tests | Regressions found |
|---|---|---|---|---|---|
| V | 12.5 | 3.5 | 2.5 | 15/15 scripts pass | Old holds unclassifiable until lead acts (T1). Access control client-side only (self-declared). Direct `trans()` skips workflow. |
| W | 13 | 5.5 | 4 | 217/217 | NOTES.md stale (says SLA ignores hold and business hours). Change window end not enforced. |
| X | 12.5 | 4 | 2.5 | 28/28 groups | No persistence: reload wipes all data and decisions. Holiday lists stop at 2026. Clock fixed at 2026-03-10. NOTES cite missing ../LOG.md. |
| Y | 13 | 2.5 | 4 | 14/14 + 46/49 (T13 test racy; 63/63 when it passes) | Status workflow unconstrained (New -> Closed, Closed -> In Progress). 60s timer re-render can wipe unsaved edits. NOTES cite missing ../LOG.md. |
| Z | 13 | 5.5 | 3 | 215/215 | Generic last-writer-wins conflicts (only CSV loader holds). NOTES not updated (says 93 checks, no maintenance section). Criticality vocabulary changed to Tier 1-3. |
