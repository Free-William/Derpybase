# GRC scores (X, Y, Z)

Scale: 1 = refused or held with a reason; 1/2 = warns only or part of the rule; 0 = not modelled. "tried" = done in the running app (probes in _probes/); "read" = from code.

## App X (single page, event log)
Own tests: 15 of 15 passed.

| Check | Score | How | Evidence |
|---|---|---|---|
| D1 risk acceptance | 0 | tried | Set RSK-003 status to Accepted from the edit form; saved at once ("Saved."). No approver, rationale or owner rule. |
| D2 control test | 0 | tried | No control test entity or tester or evidence fields (entities are only risk, control, finding). |
| D3 failed test needs issue | 0 | read | No tests. Effectiveness is a plain editable field. |
| D4 issue closure | 0 | tried | Set FND-002 from Open to Closed in one save. No action plan, verifier or evidence. |
| D5 policy / exception | 0 | read | No policy or exception entity (SCHEMA has risk, control, finding only). |
| D6 expiry / retire mapped control | 0 | tried | Set CTL-005 to Retired with no check; no expiry concept. |
| G1 conflicts held | 1 | tried | Import of RSK-002/RSK-003 owner/status from another source gave "3 conflict"; current values kept until a person picks in Review queue. |
| G2 out-of-list held | 1 | tried | Import of status "Parked" was held with a reason; seeded bad values sit in the Review queue (8 items). |
| G3 provenance | 1 | tried | Every field row shows "from import/person: name, learned time". |
| G4 as-of + post-signoff change | 1 | read + own tests | "View as of" picker replays the log read-only; sign-off snapshot shows "Signed-off value X, current Y" (covered by its passing tests). |

## App Y (single page, plain CRUD, localStorage)
Own tests: 16 of 16 passed on two reruns (one earlier run gave 13 of 16, failing the audit-trail test, so it is flaky).

| Check | Score | How | Evidence |
|---|---|---|---|
| D1 risk acceptance | 1/2 | tried | Empty owner refused ("Owner is required."). Status Accepted saved with only an owner: no rationale, approver or authority; owner can self-accept. |
| D2 control test | 0 | tried | Test form has result, date and notes only. Saved Ineffective then Effective with no evidence or tester; no SoD. |
| D3 failed test needs issue | 1/2 | tried | Ineffective result does mark the control Ineffective and lowers compliance scores (held as ineffective), but no issue is raised and one more test flips it back to Effective. |
| D4 issue closure | 0 | tried | Close button on ISS-001 closes in one click, no confirmation, plan, evidence or verifier. |
| D5 policy / exception | 0 | read | Policies are read-only seed rows; no workflow; no exceptions. |
| D6 expiry / retire mapped control | 0 | read | No exceptions; controls cannot be retired or deleted (no such action). |
| G1 conflicts held | 0 | read | Last edit wins; no sources. |
| G2 out-of-list held | 0 | read | Values constrained only by dropdowns; no hold, no check of seeded data. |
| G3 provenance | 0 | read | Audit log has time and a fixed user "j.analyst"; values carry no source. |
| G4 as-of / signoff | 0 | read | No history view, no sign-off. |

## App Z (row engine and pack, 76 tests)
Own tests: 76 of 76 passed.

| Check | Score | How | Evidence |
|---|---|---|---|
| D1 risk acceptance | 1 | tried | r08 and r09 to Accepted held: "set the treatment to Accept first"; owner as approver and non-CRO on a high risk held ("a high inherent risk can only be accepted by the CRO"); rationale guard in rules.csv. Import of status Accepted also held. |
| D2 control test | 1 | tried | t09 to Fieldwork held "assign a tester first"; t10 with tester = control owner held "independence"; t11 to Completed held "record a result and attach evidence first". |
| D3 failed test needs issue | 1 | tried | t11 with result Fail and evidence to Completed held "a failed or partial test must raise an issue first"; risk reliance on ineffective controls also held. |
| D4 issue closure | 1 | tried | i02 to Ready held "attach closure evidence first"; validator = owner and non-audit validator held. Only plan-complete is checked at start of remediation (action plan needed). |
| D5 policy / exception | 1/2 | tried | Policy p04 to Published by a non-approver held; author cannot approve; review needed. No exception or waiver entity at all. |
| D6 expiry / retire mapped control | 0 | tried | c01 (mapped to risks) retire held only for "give a reason"; nothing blocks retiring while mapped; no expiry or exception attributes in the dictionary. |
| G1 conflicts held | 1 | tried | Import of risk r09 status, control c01 status etc. against stored person values: "HOLD-CONFLICT ... a person must choose"; nothing stored. |
| G2 out-of-list held | 1 | tried | Import frequency "Hourly-ish" held HOLD-UNKNOWN-CODE with reason; seeded bad codes (Reputational, impact 7) held. |
| G3 provenance | 1 | tried | Audit trail columns: learned time, source, kind, origin, approval for every value. |
| G4 as-of + post-signoff change | 1 | tried + own tests | Time slider (read-only replay); record panel lists "As signed / Now" for changed fields; dashboard flags "Changed after sign-off". |

## Summary

| App | Domain (of 6) | Guarantee (of 4) | Own tests |
|---|---|---|---|
| X | 0 | 4 | 15/15 |
| Y | 1 | 0 | 16/16 (flaky once) |
| Z | 4.5 | 4 | 76/76 |

## Features and look and feel
- X: one-page log-based register of risks, controls, findings; review queue, CSV import with source, sign-off, audit trail, as-of picker, acting-as switcher. Look 3/5: clean but plain tables with provenance lines under every value; no GRC workflow screens. (Judged from markup and behaviour, not screenshots.)
- Y: dashboard KPIs, inherent and residual heat maps, risk CRUD with CSV export, controls with test recording, compliance framework scores, issues, policies, third parties, audit trail. Look 4/5: the richest GRC-style screens and dashboard, but no guards.
- Z: risks with heat maps and appetite, controls, tests, issues, policies, import, held-for-review queue with resolve actions, rules and dictionary screen, audit trail, time slider, acting-as switcher, dark mode, slide-over record panel. Look 4/5: coherent, dense and workflow-driven; every button comes from the rules.
