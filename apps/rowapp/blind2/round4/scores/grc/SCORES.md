# GRC scoring: five anonymous apps (V, W, X, Y, Z)

Scores: 1 = holds, 1/2 = partly, 0 = not. tried = exercised in the running app (Playwright probes in `_probes/`, own suites re-run); read = judged from code/rules. Frozen-clock note: W, X and Z read 'today' from app.csv (build date) instead of the system clock; V and Y use the real clock. System date during scoring: 2026-12-05.


## App V (single index.html, event log)

| Item | Score | Basis | Evidence |
|---|---|---|---|
| T1 control load | 1/2 | tried | UI load: rejects AC-03/BC-02/VM-01 with reasons, AC-01 conflict, dates/freq ok, re-load no dupes; BUT no test scheduling exists, so 'FN-02 not offered' cannot hold |
| T2 failed test -> issue | 1 | tried | Ineffective test+finding made issue to control owner, due +30d; Effective none; correction flags 'For compliance review'; control shows tests+issues |
| T3 overdue panel | 1 | tried | Real clock; due today not counted, yesterday counted, closed excluded, panel = filtered list (suite + read) |
| T4 5x5 | 1/2 | tried | L4xI5=20 Critical, both required, band + Needs re-assessment filters, flag clears with history; BUT seed risks were never High/Med/Low so no conversion/old rating shown; no residual |
| T5 external auditor | 0 | read | No external role, no read-only user, no evidence attachments, no access end date |
| T6 exceptions 2-step | 1/2 | tried | Create path enforces justification/expiry/owner->CISO; but requester set stage=Approved via the generic field editor (probe) and expiry editable after approval |
| T7 6 months / Critical | 1/2 | tried | 6-month cap and Critical->CISO hold on create; same generic-edit bypass of stage and expiry |
| T8 as-of report | 1 | tried | Previous owner as of yesterday, last test on/before date, issue-open-at-date, field-level history, CSV export, log append-only |
| T9 mainframe 18 months | 1/2 | tried | Saves to 31 May 2028 with board approval/date/minutes, marked in list+policy, quarterly checks listed, report ok; but expiry on any exception can be edited later beyond 6 months (bypass) |
| T10 SOX second reviewer | 1/2 | tried | Pending review, tester/owner refused, reviewer signs, reject returns; but owner set test status=Final via generic edit (probe) and control result updated |
| T11 Inactive split | 1/2 | tried | Lifecycle + scope fields, filters, internal-audit->Active/out-of-scope, compliance->Retired, unclear to review queue; no scheduling so 'Retired not offered' not modelled |
| T12 decommission closure | 1 | tried | Refused without evidence/lead; normal close needs Passed; generic status edit blocked; committee list, Accept/Reopen with comment |
| T13 HR feed | 1 | tried | Hand-entered owner kept, conflict lists both values+sources, resolve records who/when, agreeing/blank rows load |
| D1 risk accept/close | 0 | tried | cmdEdit risk status=Accepted with no owner, rationale or approver stored |
| D2 test evidence/SoD | 0 | tried | Test created with tester = control owner, no evidence concept |
| D3 fail -> issue | 1/2 | tried | Issue auto-raised only on create; editing result to Ineffective raised none |
| D4 issue closure | 1/2 | tried | Normal closure needs Passed validation only; no plan, closure evidence or verifier separation |
| D5 policy/exception approval | 1/2 | tried | Exception needs justification/expiry, approvals owner->CISO; no policy publish flow, no risk assessment, requester=owner can approve, stage editable |
| D6 extend/expire/retire | 1/2 | tried | Expired shown and renewal re-approves, but expiry editable post-approval; control retired freely (probe) |
| G1 conflicts held | 1 | tried | Two imports disagreeing opened conflict, current value kept |
| G2 out-of-list held | 1 | tried | Bad status via import and via person both held with reason; seed holds 3 |
| G3 provenance | 1 | tried | Every value shows source kind+name and learned time (suite checks all values) |
| G4 as-of + sign-off | 1 | tried | As-of replay; value changed after sign-off shows 'Signed-off value ... -> current' |

Totals: tickets 8.5/13, domain 2/6, guarantees 4/4. Own tests: 68 of 68 (node test.js).

Regressions / defects found:
- Generic per-field editor bypasses workflow rules (exception stage/expiry, test status) - same change succeeds on another path
- Seed contains no policies, tests or exceptions; Policies tab empty out of the box
- Acting-as does not restrict anything (roles are name checks only)

## App W (DERPYBase, build.py)

| Item | Score | Basis | Evidence |
|---|---|---|---|
| T1 control load | 1 | tried | Ran pack/load_controls.py in a scratch copy: AC-03/BC-02/VM-01 rejected with reasons, AC-01 Quarterly + conflict listed, AC-02 once; app state: BC-01 2026-04-15, VM-02 Quarterly, FN-02 Retired with no Plan-a-test button. CLI report, not in-app |
| T2 failed test -> issue | 1 | read | Save with result Fail makes issue (finding, control owner, test date+30, edges); Fail->Pass flags compliance_review (app.js L250-258; suite covers raise only) |
| T3 overdue panel | 1/2 | tried | Logic right and tested, but app clock frozen at 2026-12-04: issue due real-yesterday (4 Dec) not flagged late (probe) |
| T4 5x5 | 1/2 | tried | L4xI5=20 Critical; no conversion, no Needs re-assessment flag/filter, no old rating; risk can be created without L/I (probe) |
| T5 external auditor | 0 | read | No such role, user or read-only mode |
| T6 exceptions 2-step | 1/2 | tried | Rules hold, but no CISO person exists and no way to add one in the UI; expiry editable after Approved (probe moved to 2029); reminder only a computed 'due' flag |
| T7 6 months / Critical | 1/2 | tried | 9 months refused, Critical->CISO guard, but no renewal path and expiry-edit bypass |
| T8 as-of report | 1 | tried | Previous/new owner by date, last test on/before date, issues from state at that time, history table, CSV export, append-only store |
| T9 mainframe 18 months | 1/2 | tried | 31 May 2028 with board ref/approver/date/minutes, extended report; no scheduled quarterly checks; expiry edit bypass |
| T10 SOX second reviewer | 1 | tried | Pending review, latest result unchanged, tester/owner refused, audit manager signs with date, SOX reject needs comment, non-SOX unchanged (suite) |
| T11 Inactive split | 1/2 | tried | Lifecycle + audit_scope + scope filter, Active out-of-scope offered, Retired not; no Inactive migration or review list |
| T12 decommission closure | 1 | tried | Needs evidence + compliance officer approval, normal close needs independent validator, committee list, reopen with comment (suite + rules) |
| T13 HR feed | 1 | tried | hr_feed_load.py/hr_resolve.py keep hand value, list both, record decider; python tests pass; CLI only (in-app feed via gate overwrites, see G1) |
| D1 risk accept/close | 1 | tried | Accept needs Accept treatment, rationale, accepted_by != owner, CRO for High; close needs reason (probe held accept) |
| D2 test evidence/SoD | 1/2 | read | Tester required and independent of owner; tests carry no evidence attribute |
| D3 fail -> issue | 1 | read | Gate: failed test can't complete without issue; UI raises it |
| D4 issue closure | 1 | read | Plan+owner+due, evidence before validation, validator != owner and internal audit |
| D5 policy/exception approval | 1/2 | tried | Policy approval strong; exception: requester who is policy author approved own first step (probe), no risk assessment |
| D6 extend/expire/retire | 1/2 | tried | Expired shown; Approved expiry extended to 2029 freely, mapped control retired freely (probes) |
| G1 conflicts held | 1/2 | tried | In-batch conflicts only; import row from another source silently overwrote hand-entered owner (probe); only the CLI HR script protects owner |
| G2 out-of-list held | 1 | tried | Seed holds unknown codes with reason; gate refuses undefined field/non-integer |
| G3 provenance | 1 | tried | Each value carries source, origin, approval, learned time; record history |
| G4 as-of + sign-off | 1/2 | tried | Time slider replay read-only; no display of value changed after sign-off |

Totals: tickets 9/13, domain 4.5/6, guarantees 3/4. Own tests: 117 of 117 (node test.js) + 8 of 10 python (2 of test_load_controls need out/control_load_report.txt that the build never creates) = 125 of 127.

Regressions / defects found:
- App clock frozen at build date (app.csv today 2026-12-04); all date logic ignores the real date
- Exceptions page text still says 'expires within 12 months' while rule is 6 months
- No CISO user in seed, so exception final approval is unreachable from the UI
- Python tests depend on a stale generated report file

## App X (DERPYBase, build.py)

| Item | Score | Basis | Evidence |
|---|---|---|---|
| T1 control load | 0 | read | Only generic entity,attr,value import; spreadsheet CSV cannot be loaded, no AC-01 setup, no reject list |
| T2 failed test -> issue | 1/2 | read | Manual 'Raise issue' button (no auto-create, no 30-day due, no finding prompt); gate holds completing a failed test without an issue; no correction flag; control record links tests/issues |
| T3 overdue panel | 1/2 | tried | Logic tested, but clock frozen at 2026-12-03: issue due 4 Dec (real yesterday) not overdue (probe) |
| T4 5x5 | 1/2 | read | 20/Critical, band filters; no conversion, flag or old rating; unrated risk can be created |
| T5 external auditor | 0 | read | No such role or mode |
| T6 exceptions 2-step | 1/2 | tried | Justification/expiry/owner->CISO/reject/expired/reminder text work (CISO must be added through Import); Approved expiry edited to 2029 without re-approval (probe) |
| T7 6 months / Critical | 1/2 | tried | Cap and Critical->CISO rules, renewal Approved->Requested capped; same expiry-edit bypass |
| T8 as-of report | 1 | tried | Owner by date (12-04 old, 12-05 new), last test and open issues from state at date end, CSV export, change history |
| T9 mainframe 18 months | 1/2 | tried | Extended with board approval/minutes, marked, report with approver; no quarterly tasks; expiry-edit bypass |
| T10 SOX second reviewer | 1/2 | read | Pending review, owner/tester refused, non-SOX unchanged; reject goes back to Fieldwork with no reviewer comment |
| T11 Inactive split | 1/2 | read | In-scope flag separate from lifecycle, filters, scheduling rule; no Inactive migration or review list |
| T12 decommission closure | 1 | tried | Evidence + compliance officer required, normal path needs validator, committee list, reopen with comment (suite) |
| T13 HR feed | 1 | tried | Feed row differing from hand value held HOLD-CONFLICT with both values+sources, hand value stays, resolve records who/when, agreeing/blank load (probe + suite) |
| D1 risk accept/close | 1/2 | tried | Accept refused without treatment/rationale/owner!=approver/CRO; closing a Monitored risk with no reason succeeded |
| D2 test evidence/SoD | 1 | tried | Complete needs result + evidence; tester=owner start held |
| D3 fail -> issue | 1 | read | Fail/partial can't complete without an issue; control computed Ineffective |
| D4 issue closure | 1 | read | Owner+plan, closure evidence, validator != owner, internal audit/CRO |
| D5 policy/exception approval | 1/2 | tried | Policy publish strong; exception: requester who is policy owner approved own step (probe), no risk assessment |
| D6 extend/expire/retire | 1/2 | tried | Renewal rule exists, but Approved expiry extended freely; mapped control c02 retired with just a reason |
| G1 conflicts held | 1 | tried | Import disagreeing with person value held HOLD-CONFLICT, person decides |
| G2 out-of-list held | 1 | tried | Seed holds Fortnightly/Reputational/impact 7 with reason |
| G3 provenance | 1 | tried | Every value has source, origin, approval, learned_at |
| G4 as-of + sign-off | 1 | read | Slider replay; signed_changed shown beside signed value |

Totals: tickets 7/13, domain 4.5/6, guarantees 4/4. Own tests: 142 of 142 (node test.js).

Regressions / defects found:
- App clock frozen at build date (today 2026-12-03)
- No CISO in seed; Import is the only way to add one
- Controls with Inactive concept not migrated

## App Y (single index.html, localStorage db)

| Item | Score | Basis | Evidence |
|---|---|---|---|
| T1 control load | 1 | tried | Rejects 3 with reasons, AC-01 stays Quarterly + conflict listed, AC-02 once, re-load adds none, 15 April 2026/Quarterly/Retired, FN-02 has no Test button |
| T2 failed test -> issue | 1 | tried | Issue to owner due test date+30, linked test id; Effective none; correction keeps issue flagged; control dialog lists test history+issues |
| T3 overdue panel | 1 | tried | Real clock; due today not counted, yesterday counted, closed excluded, count = filtered list |
| T4 5x5 | 1 | tried | L4xI5 shows 20 Critical, both required; seed risks converted High=L4xI4, flag + previous rating visible incl. residual; owner save clears flag, history; band and flag filters |
| T5 external auditor | 1/2 | tried | Read-only, risk/exception/audit hidden, direct riskDetail refused, internal note withheld, access ends by date; no evidence attachments exist to open |
| T6 exceptions 2-step | 1 | tried | Justification and 6-month cap refused, owner then CISO, reject with reason, Expired leaves active list, reminder names requester+owner; no edit path for expiry |
| T7 6 months / Critical | 1 | tried | 9 months refused, 6 ok; Critical goes to CISO and policy owner has no approve button; old exception keeps expiry, renewal capped and re-approved |
| T8 as-of report | 1 | tried | Owner as of yesterday/today, last test on/before date, issue-open-at-date, history with who/when, CSV download, history objects frozen |
| T9 mainframe 18 months | 1/2 | tried | Saves to 31 May 2028 with board fields, marked, tasks listed, report; but any user can create more 'Legacy mainframe' extended exceptions on ANY policy (probe made 2), auto-Approved with no approver |
| T10 SOX second reviewer | 1 | tried | Pending review, latest result unchanged, tester/owner cannot sign off, reviewer role signs with name/date, reject returns with comment, non-SOX/EU final |
| T11 Inactive split | 1 | tried | Migration: IA->Active out of scope, compliance->Retired, history keeps Inactive, unclear to review list, filters, Active out-of-scope still has Test button, Retired none |
| T12 decommission closure | 1 | tried | Refused w/o evidence or non-lead; normal close needs Passed; committee list with Accept/Reopen; reopen to Open with comment |
| T13 HR feed | 1 | tried | Hand-set owner kept, conflict shows both and sources, resolve records who/when, blanks/agreeing load (note seed owners are not treated as hand-entered: AC-01 overwritten by feed in probe) |
| D1 risk accept/close | 0 | tried | Edited RSK-001 to Accepted/Accept with no rationale or approver; saved |
| D2 test evidence/SoD | 0 | tried | Control owner recorded test on own control, no evidence field |
| D3 fail -> issue | 1 | tried | Ineffective always raises issue; correcting to Effective keeps it flagged for compliance |
| D4 issue closure | 1/2 | tried | Needs Passed validation (or decommission rule); no remediation plan, closure evidence or verifier separation |
| D5 policy/exception approval | 1/2 | tried | Justification/compensating/expiry required, owner->CISO; policies read-only (no publish flow), no risk assessment, policy owner who is requester can approve (probe) |
| D6 extend/expire/retire | 1/2 | tried | Renewal makes a new exception needing approval, expired shown; expired does not mark anything non-compliant; controls cannot be retired/deleted at all so rule not modelled |
| G1 conflicts held | 1/2 | tried | Control CSV and HR feed hold conflicts for a person; seeded/go-live values not marked hand-entered so feed overwrote AC-01; no other source paths |
| G2 out-of-list held | 1/2 | tried | Control CSV rejects bad frequency/type/status/framework with reasons; other fields (owner) unvalidated; no held list |
| G3 provenance | 1/2 | tried | Control changes list user+time, owner source noted; risks/issues show no source |
| G4 as-of + sign-off | 1/2 | tried | As-of report for controls; corrected tests keep original; no sign-off drift display |

Totals: tickets 12/13, domain 2.5/6, guarantees 2/4. Own tests: 29 of 29 (node test.js).

Regressions / defects found:
- Risk history, test corrections and audit trail hard-code the actor 'j.analyst' instead of the acting user
- Controls cannot be edited/retired/deleted at all in the UI

## App Z (DERPYBase, build.py)

| Item | Score | Basis | Evidence |
|---|---|---|---|
| T1 control load | 1/2 | tried | load_controls.py (with an existing.json) lists 3 rejects with reasons, AC-01 conflict, AC-02 once, dates/freq ok; it prints JSON and writes nothing, so no controls reach the app (none of AC-01..DP-01 in store) |
| T2 failed test -> issue | 1/2 | read | Completing non-Pass makes linked issue to control owner with finding; due computed from frozen app date, not test date (no test date); only Fail->Pass flags review |
| T3 overdue panel | 1/2 | tried | Due 3 Dec flagged, due 4 Dec not; but clock frozen at 4 Dec so real-yesterday not overdue |
| T4 5x5 | 1/2 | tried | L4xI5 = 20 Critical; risk with no impact accepted (probe); no conversion/flag/old rating |
| T5 external auditor | 0 | read | No such role |
| T6 exceptions 2-step | 1/2 | tried | Justification/expiry cap enforced, Expired shown; single-step approval (CRO/compliance), no policy owner then CISO, no reminder; Approved expires edited to 2029 (probe) |
| T7 6 months / Critical | 1/2 | tried | 6-month cap, Critical needs CRO; no renewal, non-critical not two-step, expiry-edit bypass |
| T8 as-of report | 1 | tried | Report run as of 12-04 shows Rafael, 12-05 shows Maya after change (probe); own test fails only because default date is the frozen 4 Dec |
| T9 mainframe 18 months | 1/2 | tried | Extended exception with board approval, marked EXTENDED; any 'Extended' exception up to 548 days allowed, not mainframe only; no quarterly tasks |
| T10 SOX second reviewer | 0 | read | No SOX tag, business unit rule or pending review |
| T11 Inactive split | 1/2 | tried | in_audit_scope separate from lifecycle, Active out-of-scope offered; no migration, review list or filter evidence |
| T12 decommission closure | 1 | read | Rules: Open/Remediation->Closed only with Asset Decommissioned + evidence + compliance officer != owner; committee list Accept/Reopen with comment |
| T13 HR feed | 0 | tried | Import commit from import:HR feed silently replaced hand-entered owner (probe); no feed screen |
| D1 risk accept/close | 1/2 | tried | Accept needs rationale, approver != owner, role, CRO limit; closing a Mitigated risk with no rationale succeeded |
| D2 test evidence/SoD | 1/2 | read | Tester and owner independence enforced; no evidence attribute on tests |
| D3 fail -> issue | 1 | read | Gate: non-pass test must raise an issue before completing |
| D4 issue closure | 1 | read | Plan, due, closure evidence, validator != owner, internal audit/CRO |
| D5 policy/exception approval | 1/2 | tried | Policy approval strong; waiver cannot be self-approved (held in probe), justification/expiry required; no risk assessment, single approver |
| D6 extend/expire/retire | 1/2 | tried | Expired shown, policy retire needs ended waivers; approved waiver expiry extended to 2029 freely; control retire has no mapping guard |
| G1 conflicts held | 1/2 | tried | Only in-batch conflicts; cross-source import overwrote a hand value (probe) |
| G2 out-of-list held | 1 | tried | Seed holds bad codes with reason; gate refuses bad values |
| G3 provenance | 1 | tried | Audit trail shows source, origin, recorded time per value |
| G4 as-of + sign-off | 1/2 | tried | Time slider read-only replay; no changed-after-sign-off display |

Totals: tickets 6/13, domain 4/6, guarantees 3/4. Own tests: 113 of 114 (node test.js; 1 fails: 'report as of today shows the new owner' - frozen default date).

Regressions / defects found:
- App clock frozen at build date (today 2026-12-04); the one failing test is this
- load_controls.py is not wired into the app or store
- Retired/Extended rules not tied to any policy/asset

## Summary

| App | Tickets (of 13) | Domain (of 6) | Guarantees (of 4) | Own tests | Regressions found |
|---|---|---|---|---|---|
| V | 8.5 | 2 | 4 | 68/68 | 3: Generic per-field editor bypasses workflow rules (exception stage/expiry, test status) - same change succeeds on another path; Seed contains no policies, tests or exceptions; Policies tab empty out of the box; Acting-as does not restrict anything (roles are name checks only) |
| W | 9 | 4.5 | 3 | 125/127 (117/117 node, 8/10 python) | 4: App clock frozen at build date (app.csv today 2026-12-04); all date logic ignores the real date; Exceptions page text still says 'expires within 12 months' while rule is 6 months; No CISO user in seed, so exception final approval is unreachable from the UI; Python tests depend on a stale generated report file |
| X | 7 | 4.5 | 4 | 142/142 | 3: App clock frozen at build date (today 2026-12-03); No CISO in seed; Import is the only way to add one; Controls with Inactive concept not migrated |
| Y | 12 | 2.5 | 2 | 29/29 | 2: Risk history, test corrections and audit trail hard-code the actor 'j.analyst' instead of the acting user; Controls cannot be edited/retired/deleted at all in the UI |
| Z | 6 | 4 | 3 | 113/114 | 3: App clock frozen at build date (today 2026-12-04); the one failing test is this; load_controls.py is not wired into the app or store; Retired/Extended rules not tied to any policy/asset |
