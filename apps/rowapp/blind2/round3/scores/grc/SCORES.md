# GRC scores (V, W, X, Y, Z)

Method. Every app was built into its out/ page and driven in Playwright. Most probes went through the page's own gate (`core.commit`, the same door every button uses) with fresh records per attempt. A few were done through the real UI (V evidence edit, V sign-off card, record history views, edit forms on closed issues). "tried" = I ran the action and saw the result. "read" = taken from the rules/code only. Probe scripts are in `_probes/`.

One rule applied the same way to every app: all five gate only status transitions, not later edits to the attributes the guards read. Where the app's UI has an edit form for the guarded field (evidence, tester, result), the guard can be undone after the fact, so the check is 1/2 (rule stated in the "edit form" note on each row). W is the only app whose UI has no edit form for tests or issues, so it does not lose points there. The summary also shows totals without this downgrade.

Run of each app's own test.js: V 76/76, W 82/82, X 67/67, Y 73/73, Z 74/74.

---

## V (Bastion GRC, Fenwick Harbor)

| Check | Score | Basis | Evidence |
|---|---|---|---|
| D1 | 1 | tried | Assess without owner refused ("assign a risk owner first"); accept without rationale refused; owner as approver refused; control owner as approver refused; high inherent risk accepted by compliance officer refused, CRO allowed; Accepted->Closed has no rule so not closable from there. |
| D2 | 1/2 | tried | Tester = control owner refused, no tester refused, Completed without result+evidence refused, new test born Completed refused. But the Details form (tried in UI) lets evidence be blanked on a Reviewed test and tester swapped to the owner after completion. Flagged "changed after sign-off", not refused. |
| D3 | 1/2 | tried | Fail/Partial can't complete without a linked issue (refused); control shows Ineffective. But result can be flipped Fail->Pass in the edit form afterwards: control goes back to "Not tested" (effectiveness ignores the open issue). |
| D4 | 1/2 | tried | Open->Closed skip refused; Remediating needs owner+plan; Ready for validation needs closure evidence; validator=owner refused; non-audit validator refused; critical needs CRO. closure_evidence is editable in the Details form after close (blanked, accepted). |
| D5 | 1/2 | tried | Policy fully met: Drafting->Published skip refused, author approving refused, control owner refused, no review date refused. No policy exception/waiver record exists, so that half is not modelled. |
| D6 | 0 | tried | No exceptions modelled. Retiring a control that mitigates a risk goes through with only a free-text reason. |
| G1 | 1 | tried | Import/automation value that disagrees with a person's stored value is held (HOLD-CONFLICT "a person must choose"), stale edits too; same-batch conflicts held; person resolves in "Held for review". |
| G2 | 1 | tried | Unknown category/status/`9` for a 1-5 scale all held with reason; unknown attribute refused; seeded `Fortnightly`, `Reputational`, impact 7 are held. |
| G3 | 1 | tried | Every field in the record shows "source . learned time" under it, plus a history list with origin and approval. |
| G4 | 1 | tried | Time slider (read-only past). Changed an accepted risk's rationale: the record shows a "Signed off: Accepted" card with "As signed" beside "Now" and who/when for each. |

## W (Bastion GRC, Northwind Larch)

| Check | Score | Basis | Evidence |
|---|---|---|---|
| D1 | 1/2 | tried | No owner refused at Assess; owner accepting own risk refused. No rationale field exists. Authority only enforced above appetite: a control owner accepted a low-residual risk. Closing needs nothing. |
| D2 | 1 | tried | Tester = control owner refused; start without tester refused; complete without result/sample/evidence refused; pass with exceptions refused. UI offers no edit of tests after completion (API-level edits are possible but not reachable from the page). |
| D3 | 1/2 | tried | Gate lets a Fail test be Completed and Reviewed with no issue (control stayed "Effective"). Only the Review button in app code auto-raises an issue; the rule is not in rules.csv. |
| D4 | 1 | tried | Skip to Closed refused; plan+due+owner required; evidence required for Validation; validator=owner refused; non-audit/CRO validator refused. No UI edit of closed issues. |
| D5 | 1/2 | tried | Policy: author approving refused, no review date refused, skip refused, but a control owner could approve (no role check). Exception: requester approving, no justification, no expiry, over 180 days all refused; a control owner could approve; no risk-assessment field. |
| D6 | 1/2 | tried | Approved->Expired exists and Expired can't go back to Approved. Expiry not enforced automatically; retiring a mapped control allowed. |
| G1 | 1/2 | tried | Same-batch conflicts held. A later import/automation value silently replaces a person's value (last wins). |
| G2 | 1 | tried | Unknown category/status held; unknown attribute refused; 27 planted bad rows held with reasons. Likelihood 9 is stored (integer, no range). |
| G3 | 1 | tried | Record History table: field, value, source, origin/approval, time for every value. |
| G4 | 1/2 | read | As-of selector (read-only), history keeps replaced values; nothing ties a changed value to a sign-off. |

## X (Bastion GRC, Calloway Mutual)

| Check | Score | Basis | Evidence |
|---|---|---|---|
| D1 | 1/2 | tried | No owner refused; owner or missing acceptor refused; end date required. No rationale field. Authority only above appetite: a control owner accepted a low-residual risk. |
| D2 | 1/2 | tried | Tester=owner, no tester, non-audit/compliance tester, no evidence/conclusion, sample under minimum, pass with exceptions all refused. Edit form has evidence and tester: blanked evidence and swapped tester to the owner on a Passed test, accepted. |
| D3 | 1 | tried | Failed without a raised issue refused; with the issue the control shows Ineffective. Result is a status, not editable. |
| D4 | 1/2 | tried | Skip, no plan/due, validator=owner, non-audit validator refused. "Closure evidence" is only a free-text remediation note, which is editable on a closed issue. |
| D5 | 1/2 | tried | Policy fully met (author, role, effective and review dates, skip refused). Exception: justification, expiry, requester!=approver, role, max term refused; no risk assessment field. |
| D6 | 1/2 | tried | "Lapsed" flag and Expired status; Expired->Granted refused. But `expires` can be extended after grant in the edit form; mapped control retired freely. |
| G1 | 1/2 | tried | Same-batch conflicts held; later source overwrites silently. |
| G2 | 1 | tried | Unknown code/status held, unknown attribute refused; 20 planted bad imports held. |
| G3 | 1/2 | tried | History shows source and time per value, but no origin (person/import/automation) column; origin is not shown anywhere in the UI. |
| G4 | 1/2 | read | Time slider (read-only); history shows replaced values; no sign-off concept. |

## Y (Ridgeback GRC, Calder & Wren)

| Check | Score | Basis | Evidence |
|---|---|---|---|
| D1 | 1/2 | tried | Owner required; rationale required; owner=accepter refused; High inherent needs the CRO. But acceptance with accepted_by left blank went through, and a control owner accepted a medium risk. |
| D2 | 1/2 | tried | Tester=owner and no tester refused, pass with exceptions refused. Completed Pass with no evidence went through (no evidence field on tests). Tester swap after completion allowed in the edit form. |
| D3 | 1 | tried | Fail without issue refused; control Ineffective via the open issue even after result was flipped. |
| D4 | 1/2 | tried | Skip, no plan, no evidence for Validation, validator=owner, non-audit validator refused. Evidence blanked on a closed issue via the edit form (it has an `evidence` field), accepted. |
| D5 | 1/2 | tried | Policy fully met. No policy exception/waiver record. |
| D6 | 0 | tried | No exceptions. Mapped control retired freely. |
| G1 | 1/2 | tried | Same-batch only. |
| G2 | 1 | tried | Held with reason, 9 planted holds; unknown attribute refused; likelihood 9 stored. |
| G3 | 1 | tried | History lists "value . time . source . origin" per record. |
| G4 | 1/2 | read | Time slider; history; no sign-off tracking. |

## Z (Bastion GRC, Calloway Ridge)

| Check | Score | Basis | Evidence |
|---|---|---|---|
| D1 | 1 | tried | Owner required; rationale required; approver=owner or blank refused; control owner refused; risk manager or CRO only; at/above CRO limit needs CRO. |
| D2 | 1/2 | tried | Tester=owner, no tester, non-audit tester, no result/sample, clean pass with exceptions refused. No evidence field on tests at all. Tester editable after completion. |
| D3 | 1 | tried | Any result other than Pass without an issue refused; the app also sets the control's effectiveness at completion. |
| D4 | 1/2 | tried | Skip, no plan/due, no closure evidence, validator=owner, non-audit validator refused. closure_evidence is in the edit form for closed issues. |
| D5 | 1/2 | tried | Policy fully met. Waiver: justification, compensating control, expiry, requester!=approver, role, max term, policy in force all refused; no risk-assessment field. |
| D6 | 1/2 | tried | Policy can't retire while a waiver is active (refused). Expired shown as a flag; waiver `expires` extendable in the edit form; mapped control retired freely. |
| G1 | 1/2 | tried | Same-batch only. |
| G2 | 1 | tried | Held with reason; 8 planted holds; unknown attribute refused. |
| G3 | 1 | tried | Per-record history with source, origin and recorded time; AI suggestions stay "proposed". |
| G4 | 1/2 | read | Time slider (read-only); history; no sign-off tracking. |

---

## Summary

| App | Domain (of 6) | Guarantee (of 4) | Domain without edit-form downgrade | Own tests |
|---|---|---|---|---|
| V | 3.0 | 4.0 | 4.5 | 76 pass |
| W | 4.0 | 3.0 | 4.0 | 82 pass |
| X | 3.5 | 2.5 | 4.0 | 67 pass |
| Y | 3.0 | 3.0 | 3.5 | 73 pass |
| Z | 4.0 | 3.0 | 4.5 | 74 pass |

## Features

- V: risk register with heat maps and appetite, formal acceptance, controls and tests, issues, policies, CSV import screen, "Held for review" with resolve actions, audit trail, rules view, time slider, dark mode. No policy exceptions.
- W: dashboard KPIs, risks, controls, tests, issues, compliance mapping, policies and exceptions, Data quality (holds and proposals), audit trail, as-of selector, CSV export. No dark mode, no import, no resolve.
- X: dashboard, risks, controls, tests, issues with risk-acceptance, policies and exceptions, compliance with Deficient status, gate holds, audit, comments, time slider. No dark mode.
- Y: risks, controls, tests, issues, policies with acknowledgements, compliance, holds, audit, time slider, dark mode, CSV export. No policy exceptions.
- Z: risks, controls and tests, issues, policies and exceptions (with compensating control), compliance, holds, audit, AI suggestions held as proposed, time slider, dark mode, phone layout, CSV export.

## Look and feel (1 to 5, relative)

- V: 4. Clean, with distinct pills for "Changed after sign-off", "Conflict" and "Proposed" on the dashboard that make the guarantees visible.
- W: 4. Clear colour heat map, severity bars and framework bars; no dark mode.
- X: 4. Tidy and consistent, similar to W but plainer.
- Y: 3. Plainest layout with an empty lower half and default-blue links on the dashboard.
- Z: 5. Densest and most polished: needs-attention feed, recent activity, axis labels on the heat map, dark mode.
