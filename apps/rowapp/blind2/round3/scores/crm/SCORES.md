# SCORES: sales CRM, five anonymous apps (V, W, X, Y, Z)

Scale: 1 = refused or held with a reason, 1/2 = warns or partial, 0 = not modelled. "tried" = I did it in the running app (Playwright; Z through its HTTP API and a scratch store); "read" = from code, rules or the seeded data. Probe scripts are in `_probes/`. No app was changed.

Common to V, X, Y: none has quotes, a margin rule, deletion, record visibility by role or territory, ownership-transfer control, or duplicate detection. The "Acting as" switch in V, X and Y is a demo switch. Rep views show the same rows. Owner and approver can be changed by anyone. D3, D4 and D5 are therefore 0 for most apps.

## V (Anchorpoint Sales Cloud, DERPYBase rows, in-page gate)

| Check | Score | Tried/Read | Evidence |
|---|---|---|---|
| D1 | 1/2 | tried | A lead without an email can't be set to Qualified (held: "a qualified lead needs an email address"). But Convert on a lead whose company equals an existing account created a third "Kestrel Analytics" account silently. |
| D2 | 1/2 | tried | Closed Won held without a signed contract, and with a blank amount (HOLD-BLANK). Closed Lost held without a loss reason. Close date, contact role and product lines are not required at Won. |
| D3 | 1/2 | tried | A 20% discount over the 10% limit is held at Closed Won ("needs a sales manager who is not the owner"). No quote object, no margin rule, nothing about sending to the customer. |
| D4 | 0 | read | No quotes or orders in pack/dictionary.csv. |
| D5 | 0 | tried | As Sam I reassigned the owner of Oakline pilot and saved it. All users see all rows. No delete exists. |
| D6 | 0 | tried | Created a duplicate account (same name) and a duplicate lead (same email) with no warning. Edited a Closed Won amount to $1 and saved. No delete path. |
| G1 | 1/2 | tried | Two amounts in one seeded batch are held as HOLD-CONFLICT (Held changes screen, 9 held). A later edit from the page silently replaced the Closed Won amount. No resolve action. |
| G2 | 1 | tried | commit of industry "Mining" returned HOLD-UNKNOWN-CODE. The seeded "Aerospace" is held. |
| G3 | 1 | tried | The History screen and each record panel list source, origin and recorded time for every value. |
| G4 | 1/2 | tried | No as-of view. The History screen keeps archived values (34 archived), but a changed value is not shown beside a signed one. |

## W (Tidewater CRM, standalone localStorage page, no DERPYBase)

| Check | Score | Tried/Read | Evidence |
|---|---|---|---|
| D1 | 1/2 | read | Convert auto-links to an existing account on a case-insensitive name match and says so ("Will link to existing account"). Tried: converting Jonah linked to Bramblewood. There is no explicit choice or merge, no required-field gate at convert, and a contact is always created without a duplicate check. |
| D2 | 0 | tried | Prospecting went straight to Closed Won with amount $0. Closed Lost saved with no reason. |
| D3 | 0 | read | No discount, margin or approval. |
| D4 | 0 | read | No quotes. |
| D5 | 0 | read | Single user, no roles. Anyone can edit or delete. |
| D6 | 1/2 | tried | Deleting Bramblewood (contacts and opportunities) refused with a reason. A duplicate account (same name) was saved, and a Closed Won amount edited to $1 was saved. |
| G1 | 0 | read | Last write wins. No sources. |
| G2 | 1/2 | read | Stage, status and priority come from dropdowns. validate() doesn't check list membership and there is no import path. |
| G3 | 0 | read | No source or timestamp on values. |
| G4 | 0 | read | No history. |

## X (Derpy CRM, DERPYBase rows, in-page gate)

| Check | Score | Tried/Read | Evidence |
|---|---|---|---|
| D1 | 1/2 | tried | Qualified needs an email and Converted needs an owner (rules.csv). Convert is only a status change. It creates no account or contact and has no duplicate check. |
| D2 | 1/2 | tried | A deal with no amount can't be Closed won (held: "needs an amount and an owner"). Closed lost needs a loss reason (read). No close date, contact or product check. |
| D3 | 0 | tried | The approval is amount-based (50,000 limit, a manager as approver) and on Closed won only. There is no discount, margin or quote. A $60,000 deal was held without a manager approver. |
| D4 | 0 | read | No quotes. |
| D5 | 0 | tried | A rep sees all 9 deal rows. Owner and approver can be changed by anyone. I set owner = approver (a manager) and it closed. |
| D6 | 0 | tried | A duplicate lead (same email) was saved. Editing a Closed won amount to $1 was saved. No account, contact or lead delete. |
| G1 | 1/2 | read | The seeded two-source revenue disagreement is held (both held, stored kept). Across batches the engine replaces and archives (its own note). No resolve UI. |
| G2 | 1 | read | Seeded unknown industry code held, shown in Exceptions and holds (6). |
| G3 | 1 | tried | The drawer history shows source and learned time. The audit trail lists every value. |
| G4 | 1/2 | read | "Believed on" slider gives an as-of view, read-only. Nothing shows a post-sign-off change beside the signed value. |

## Y (Larkspur Sales, DERPYBase rows with an extended engine, in-page gate)

| Check | Score | Tried/Read | Evidence |
|---|---|---|---|
| D1 | 0 | read | No leads and no conversion. |
| D2 | 1/2 | tried | Prospecting to Closed Won refused (no rule). Proposal held without amount and close date. Sign-off held for the owner, and for a deal at or over $50,000 without a manager. Closed Lost held without a reason, but the UI has no field to enter one. No contact or product check. |
| D3 | 0 | read | Amount-threshold sign-off only. No discount, margin or quote. |
| D4 | 0 | read | No quotes. |
| D5 | 0 | tried | A rep (Marcus) sees all 10 deal rows. Owner was blanked and saved. No delete. |
| D6 | 0 | read | No duplicate check. No delete. An amount edit after sign-off is held as a conflict, which is G1 rather than a role rule. |
| G1 | 1 | tried | As Dana I changed Saltmarsh's amount: "HOLD-CONFLICT: CRM export says 38000, Page: Dana says 12345; a person must resolve it". Held amount, Use held / Keep current buttons, 14 on the Holds screen. |
| G2 | 1 | read | The seeded region "Antarctica" and stage "Verbal commit" sit in the holds list. Kernel domain check. |
| G3 | 1 | tried | "from <source>" beside each field, plus an audit trail with source, origin, approval and learned time. |
| G4 | 1 | tried | Time slider as-of view. After sign-off, the amount change was held. The seeded Fernhill shows "Restated", signed $130,000 beside the current $146,000. |

## Z (Harbor CRM, Python server with sqlite and the DERPYBase kernel)

| Check | Score | Tried/Read | Evidence |
|---|---|---|---|
| D1 | 0 | read | No leads. |
| D2 | 0 | tried | Prospecting to Closed Won with a blank amount was admitted (its notes say no stage transitions are checked). |
| D3 | 0 | read | None. |
| D4 | 0 | read | None. |
| D5 | 0 | read | No roles. The `by` field is a free string. |
| D6 | 0 | tried | A second account "Tidewell Foods" was created with no warning. No delete. |
| G1 | 1/2 | tried | A=111 then B=222 on one amount: B replaced A silently (A archived). Only an inferred value waits for approval (seeded close date). |
| G2 | 1 | tried | Industry "Mining" returned HOLD-UNKNOWN-CODE, and the rest of the record saved. |
| G3 | 1 | tried | Record history lists source, origin, approval and learned_at for each value, replaced ones included. |
| G4 | 1/2 | read | Replaced values are kept and flagged in the audit. No as-of view. No signed-value display. |

## Summary

| App | Domain (of 6) | Guarantee (of 4) | Own tests |
|---|---|---|---|
| V | 1.5 | 3 | 49 passed |
| W | 1 | 0.5 | 49 passed |
| X | 1 | 3 | 48 passed |
| Y | 0.5 | 4 | 46 passed |
| Z | 0 | 3 | 38 passed |

## Features and look and feel

- **V**: dashboard with six tiles, accounts, leads with conversion that creates an account and contact, opportunities with stage guards and a discount flag, cases, activities, held-changes list, history, rules screen, a side panel for each record, an "acting as" switch. Look 4: a clean, dense, Salesforce-like list-plus-panel layout with status pills.
- **W**: dashboard with a pipeline bar chart, full CRUD on accounts, contacts, leads, opportunities and tasks, convert to account, contact and opportunity, search and filters, reset. Look 3: tidy and simple, modal forms, but plain with no governance screens.
- **X**: dashboard, opportunities with saved views and a stage bar, accounts, leads, activities, exceptions and holds, audit trail, rules and fields, "Believed on" time travel, "acting as". Look 4: polished sidebar, drawer and stage bar. Accounts and contacts can't be created in the UI.
- **Y**: home with attention list, accounts, opportunities with saved views and sign-off, tasks, holds and conflicts with resolve buttons, audit trail, rules and dictionary, time slider, dark mode, "acting as". Look 5: the most finished, with per-field provenance and the restated panel.
- **Z**: dashboard, accounts, contacts, opportunities as a stage board, activities, data-quality screen with approve. Real server and API. Look 3: neat but basic, with a smaller scope (no leads).
