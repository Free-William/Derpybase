# Scores: sales CRM, apps X, Y, Z

Scale: 1 = refused or held with a reason, 1/2 = warns or partial, 0 = not modelled. "tried" = I did it in the running app (Playwright probes in _probes/); "read" = from code.

## X (Pelican CRM, single index.html, plain CRUD)
| Check | Score | Tried/read | Evidence |
|---|---|---|---|
| D1 | 1/2 | tried+read | Convert on a lead has no required-field check and no choice step; it silently reuses an account with the same company name (index.html convertLead, ~465) and always adds a new contact, so contact duplicates are created silently. |
| D2 | 1/2 | tried | Opp form requires name, account, amount, close date. No contact, product line or loss-reason rule; inline stage select moved a Closed Lost deal to Closed Won with no checks. |
| D3 | 0 | read | No quotes, discounts, margin or approvals. |
| D4 | 0 | read | No quotes. |
| D5 | 0 | read | No users, roles, territories or ownership; anyone deletes anything (NOTES lists roles as future work). |
| D6 | 1/2 | tried+read | Account name unique (case-insensitive, form error). No email or domain duplicate check on contacts or leads; deleting an account cascades its open opportunities after a confirm; closed opps freely editable. |
| G1 | 0 | read | Edits overwrite; no sources. |
| G2 | 1 | read | Forms validate select fields against declared lists ("Choose a valid option"); no import path exists. |
| G3 | 0 | read | No source or time on values. |
| G4 | 0 | read | No history, no as-of view, no sign-off. |

Own tests: 13 of 13 passed.

## Y (Larkspur Sales, row engine with rules in CSV)
| Check | Score | Tried/read | Evidence |
|---|---|---|---|
| D1 | 0 | read | No leads or conversion screen (NOTES lists as next); no duplicate check. |
| D2 | 1/2 | tried | Cobalt deal to Closed Lost with no reason: held "record why the deal was lost". Closed Won needs amount and an approver other than owner. Close date, contact role and product lines are not required at Won. |
| D3 | 1/2 | tried | Kestrel $185k sign-off by owner (rep) held; by manager Dana it passed. Over-limit deals need a Sales manager, but it is one step on Closed Won, with no quotes, discounts, margin or finance step. |
| D4 | 0 | read | No quotes. Only partial analog: a signed deal's later amount change is flagged "Restated", not blocked. |
| D5 | 0 | read | "Acting as" users exist but only the sign-off guard uses roles; all users see and edit all records (NOTES says access control not enforced). No delete or transfer function. |
| D6 | 1/2 | tried | No duplicate detection. Closed Won has no exit path in rules.csv, so moving it elsewhere is held; but an edit of a closed deal's amount by a rep was held only as a source conflict, not a closed-record rule. |
| G1 | 1 | tried | Ines edited Brightwell amount (CRM export said 48000): held HOLD-CONFLICT naming both sources, value unchanged until a person resolves on Holds page. |
| G2 | 1 | tried+read | Seed rows (region "Antarctica", stage "Verbal commit", blank name) appear in Holds with reasons; dictionary allowed lists enforced by the kernel for all rows. |
| G3 | 1 | tried | Deal page "Where each value came from" shows value, source, origin, learned time; audit page lists every value. |
| G4 | 1 | read+test | Time slider replays earlier moments; signed_amount stays beside current with "Restated" flag (Fernhill $130k to $146k); own test passes. |

Own tests: 46 passed, 0 failed.

## Z (Harbor CRM, event log, single index.html)
| Check | Score | Tried/read | Evidence |
|---|---|---|---|
| D1 | 0 | read | No leads or conversion. |
| D2 | 0 | tried | Opportunity requires only name and account; no Won or Lost rules (probe created opp with held account only). |
| D3 | 0 | read | No quotes or approvals. |
| D4 | 0 | read | No quotes. |
| D5 | 0 | read | "Signed in as" is a free text box; no roles, visibility or permissions. |
| D6 | 0 | tried | Created "Probe Co" account twice from the form; both stored, no warning. |
| G1 | 1 | tried | Seed conflict (Bluefern industry: import vs enrichment-bot) held, current value kept until "Keep current / Use incoming"; same-source reimport replaced as intended. |
| G2 | 1 | tried | Import of industry "Bogus" held with reason "not in the declared list"; seeded "Tech" and "Closed-Won" held in Review, not stored. |
| G3 | 1 | tried | Record page shows CAME FROM and LEARNED AT per field (person, import or automation). |
| G4 | 1 | read+test | History "View as of this moment" is read-only replay; sign-off table shows signed vs current with "changed after sign-off"; own test passes. |

Own tests: 8 of 8 passed.

## Summary
| App | Domain (of 6) | Guarantee (of 4) | Own tests |
|---|---|---|---|
| X | 1.5 | 1 | 13/13 |
| Y | 1.5 | 4 | 46/46 |
| Z | 0 | 4 | 8/8 |

## Features and look and feel
- X: dashboard KPIs and pipeline bars; searchable tables with New/Edit/Delete for accounts, contacts, opportunities, leads (with Convert), tasks; localStorage. Look and feel 3/5: clean, conventional CRM layout, but plain.
- Y: home KPIs, accounts, deals with stage steps and move buttons, tasks, holds/conflicts page, audit, rules view, saved views, acting-as users, time slider. Look and feel 4/5: most polished, with stage progress and pills; dense but coherent.
- Z: accounts, contacts, opportunities, cases, review queue, history with as-of, CSV import and single-value feeds, sign-off. Look and feel 3/5: functional but table-heavy and plain, with a free-text user box.
