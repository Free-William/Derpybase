# Sales CRM scores after 90 days of maintenance (V, W, X, Y, Z)

How I scored: I built W and Z with `python3 build.py`, then ran every app's own suite. My probes are in `_probes/` (v.js, v2.js, w.js, x.js, y.js, y2.js, z.js).
- "tried" means one of my probes did it in the running page, through its UI or its write path (the gate for W and Z).
- "tried (suite)" means the app's own Playwright test did it in the running page, and I read that test and checked that its assertions cover the criterion.
- "read" means I only read the code.

The same probe set was run against every app:
- a manager creates a quote owned by their rep;
- a rep edits a Closed Won deal;
- a rep transfers or deletes records;
- duplicates (account, contact, lead conversion);
- an out-of-list value;
- a second source.

## V (Harbor CRM, single page with an event log)

| Item | Score | How | Evidence |
|---|---|---|---|
| T1 | 1 | tried (suite) | Contact gets phone, mobile, email and title. Converting into an existing account works. A "Converted from lead" card shows the other fields. |
| T2 | 1 | tried (suite) | 3 rejected rows with reasons. Grace goes to review and stays at Globex. One Hannah. Re-run loads 0. UK becomes United Kingdom, España becomes Spain, revenue shows 4,200,000. |
| T3 | 1 | tried | A 20% quote created with status Sent was refused ("Awaiting Manager approval"). 15% sends. Going to 22% puts it back to Draft and awaiting approval. The decision shows who, what, comment and date. |
| T4 | 1 | tried | EMEA rep: no Bluefern or Pinecrest in lists, search or reports. A direct link shows "Access refused". Sales Ops moves accounts. Finance sees only Closed Won, read-only. |
| T5 | 1 | tried (suite) | Seven stages in order. Develop becomes Solution Design at 40%, and an override of 55% is kept. Closed deals are unchanged. History labels the old stage names. |
| T6 | 1 | tried (suite) | Messages name the missing PO or quote. Loss reason and competitor are enforced. A rep's reopen is refused. A Sales Ops reopen is recorded with who and when. |
| T7 | 1/2 | tried | Thresholds and the manager-then-VP order work, as does the pre-April quote. But Max Keller created a 20% quote with owner "Rita Alvarez" and then approved it himself (status "Approved"). |
| T8 | 1 | tried (suite) | As-of replay shows old amount and stage, and the latecomer is excluded. Totals equal the listed rows. Comparison lists slipped deals. |
| T9 | 1 | tried (suite) | Northwind 38% needs the manager only and shows the exception. 45%, after 30 June, and other accounts need the VP. A register lists quotes per exception. |
| T10 | 1 | tried (suite) | Legal approval is needed before Proposal for Public Sector only. Award reference instead of PO. Switching business unit keeps history readable. |
| T11 | 1 | tried (suite) | Region is split by who set it last. A review list exists. Only Finance or Sales Ops can edit Booking Entity. Commission and revenue reports are grouped separately. |
| T12 | 1 | tried (suite) | CRO one-step approval only on the last two business days, with a banner. Finance review due in 10 business days. Quarterly report. |
| T13 | 1 | tried (suite) | A feed title that differs from the rep's is listed with both sources. Resolving records who and when. Agreeing rows load. |
| D1 | 0 | tried | A lead for "Harrow & Finch" converted on the default setting created a 2nd Harrow account silently. A lead with only a last name converts. |
| D2 | 1/2 | tried | Closed Won was accepted with no amount, close date or contact (only PO and accepted quote are checked). Loss reason is enforced. |
| D3 | 1/2 | read | Manager then VP chain blocks sending. There is no finance or deal-desk step and no margin rule. |
| D4 | 1/2 | tried | An approved quote that is edited goes back to Draft. A rejected quote cannot be Sent. Price edit on an accepted quote is refused. Quote expiry is not modelled. |
| D5 | 1/2 | tried | Territory visibility and edit rights are enforced. A rep changed a quote's owner to Sam Okafor. There is no ownership model for accounts or opportunities, and no delete feature. |
| D6 | 0 | tried | A 2nd "Quillmark Systems" account was saved with no warning. A rep changed a Closed Won amount to 999. There is no delete feature. |
| G1 | 1 | tried (suite) | A differing automation or import value is held as a conflict, and the current value is kept until a person picks. |
| G2 | 1 | tried (suite) | Seed values (Tech, Closed-Won) and imported values (JPY) are held with "not in the declared list" and not stored. |
| G3 | 1 | tried (suite) | Every field shows "Came from" (person, import or automation, with a name) and "Learned at". |
| G4 | 1 | tried (suite) | "View as of" replays the whole app read-only. The sign-off table shows the signed value beside the current one, flagged "changed after sign-off". |

Own tests: 39/39 passed.

## W (Larkspur Sales, row engine, `out/app.html`)

| Item | Score | How | Evidence |
|---|---|---|---|
| T1 | 1 | tried (suite) | Contact gets title, email, phone and mobile. Existing account can be chosen. The lead card is shown on the contact and opportunity. |
| T2 | 1 | tried (suite) | Rejected rows have reasons. Grace goes to review and is unchanged. Duplicates are skipped and a re-run loads 0. Aliases normalise source and country. Revenue shows 4,200,000. |
| T3 | 1 | tried | A quote created directly as Sent at 20% was held by the gate. Sending and the customer document are blocked until approved. A re-price voids approvals. |
| T4 | 1 | tried (suite) | Territory is checked in the gate and in views. A direct link is refused. Sales Ops edits anywhere. Finance sees Closed Won only, read-only. A move changes visibility. |
| T5 | 1 | tried (suite) | stages.csv has 7 stages with probabilities. Retired names are mapped. Overrides are kept. History shows the original rows. |
| T6 | 1 | tried (suite) | closingCheck names the missing PO or quote. Loss reasons come from the list. Only Sales Ops can reopen, and reopened_by and reopened_at are recorded. |
| T7 | 1 | tried | Quote owner is always the creator (not editable in the UI). A manager-owned quote goes to their manager. Policy is applied by price date. |
| T8 | 1 | tried (suite) | `stateAt` replays as of a date. Grouped by territory and stage, totals tie, and the comparison flags slips and drops. |
| T9 | 1 | tried (suite) | The exception waives the VP step up to 40% within its dates and shows who authorised it and when it expires. A register lists the quotes that used it. |
| T10 | 1 | tried (suite) | Public Sector needs a legal review before Proposal and closes on an award reference. Commercial deals are unchanged. |
| T11 | 1 | tried (suite) | regionMeaning splits Region by who last set it, and unclear ones go to review. Only Finance can set Booking Entity. Two reports. |
| T12 | 1 | tried (suite) | Fast-track is CRO-only in the window and gated. Banner. Finance review list with due date. Quarterly report. |
| T13 | 1 | tried (suite) | A feed value that differs from a hand-entered one is held for a person with both sources. Resolution is recorded. |
| D1 | 0 | tried | Converting a lead whose company matches an existing account, on the default setting, created a 2nd "Brightwell Packaging Co." account and a 2nd contact with the same email, silently. |
| D2 | 1/2 | read | Closed Won needs Negotiation, an amount, a non-owner sign-off, a PO and an accepted quote, and close date is required at Proposal. No contact or product line. |
| D3 | 1/2 | read | Manager then VP chain is gated. No finance or deal-desk step and no margin rule. |
| D4 | 1/2 | read | Approvals are tied to the approved discount and amount. An accepted quote cannot be re-priced. A rejected quote cannot be Sent. No quote expiry. |
| D5 | 1/2 | tried | Territory is enforced in the gate. A rep transferred an open opportunity's owner to another rep (accepted). No delete feature. |
| D6 | 0 | tried | Duplicate account via conversion, with no warning. A rep's Closed Won amount edit was held only as a source conflict, not as a closed-record rule. No delete feature. |
| G1 | 1 | tried | A rep editing an amount set by the CRM export was held as HOLD-CONFLICT, "a person must resolve it". |
| G2 | 1 | tried | Stage "Verbal" was held as HOLD-UNKNOWN-CODE. Seeded bad codes are held too. |
| G3 | 1 | tried (suite) | Each field shows "from <source>". The audit trail shows source and time learned. |
| G4 | 1 | tried (suite) | A time slider replays any moment read-only. Signed amount is shown beside the restated current amount. |

Own tests: 254/254 passed (46 original + 208 maintenance).

## X (Pelican CRM, single page, mutable state)

| Item | Score | How | Evidence |
|---|---|---|---|
| T1 | 1 | tried (suite) | Contact gets phone, mobile, email and title. Joins an existing account with the same name. Lead snapshot is on the contact and opportunity. |
| T2 | 1 | tried (suite) | Import rejects, de-duplicates and normalises. Grace is flagged and unchanged. Re-run adds none. |
| T3 | 1 | tried (suite) | A 20% quote cannot be sent or documented before approval. 15% sends. Going to 22% re-opens approval. The approval table shows who, decision, comment and date. |
| T4 | 1 | tried (suite) | Lists, search and dashboard are limited to the rep's territory, and direct links are refused. Sales Ops edits any territory. Finance sees Closed Won read-only. A move changes visibility. |
| T5 | 1 | tried (suite) | Seven stages. Migration keeps overrides and closed data. History is labelled "Migration". |
| T6 | 1 | tried (suite) | Inline stage changes and the form both go through stageProblems. Reopen is limited to Sales Ops and recorded. |
| T7 | 1/2 | tried | The chain and dates work. But Mia (EMEA manager) created a 20% quote with owner Rita, and `decide` by Mia returned ok:true. |
| T8 | 1 | tried (suite) | The ledger gives as-of values, and deleted opportunities stay in past reports. Totals tie. Comparison works. |
| T9 | 1 | tried (suite) | Northwind 38% needs the manager only and shows the exception. Other cases follow the normal chain. Register. |
| T10 | 1 | tried (suite) | Public Sector award reference. Legal gate before Proposal. Business-unit change applies going forward. |
| T11 | 1 | tried (suite) | Sales Territory follows the account. Booking Entity is Finance-only. Legacy Region is split and a review list exists. |
| T12 | 1 | tried (suite) | CRO one-step only on window days. Finance review list. Report per quarter. |
| T13 | 1 | tried (suite) | The feed never overwrites a hand-entered value. The disagreement is listed with both sources. Resolution is recorded. |
| D1 | 1/2 | tried | Conversion links silently to an existing account with the same name (no duplicate account). But it creates a 3rd contact with an existing email, and a lead with no company or email converts. |
| D2 | 1/2 | read | Amount and close date are required fields, plus PO and accepted quote, plus loss reason. No contact or product line. |
| D3 | 1/2 | read | Manager then VP. No finance step and no margin rule. |
| D4 | 1/2 | read | Changing terms voids approval and returns to Draft. A rejected quote cannot be sent. Accept only from Sent. No expiry. |
| D5 | 1/2 | tried | Territory is enforced. A rep deleted an account, which removed 2 opportunities with it. Quote owner can be set freely. |
| D6 | 1/2 | tried | Duplicate account names are refused. A duplicate contact email is saved. An account with open opportunities is deleted (cascade). A rep set a Closed Won amount to 1. |
| G1 | 1/2 | read | Held for a person only for the enrichment feed (title, phone, mobile) and the import match. Other writes overwrite. |
| G2 | 1/2 | tried | Forms and import refuse out-of-list values. Stored data with stage "Verbal" and industry "Tech" loaded and stayed. |
| G3 | 1/2 | read | Source and time are shown only for feed-managed contact fields and the stage or field logs. |
| G4 | 1/2 | read | As-of view exists only for the pipeline report. Earlier approvals are kept in approvalHistory. There is no app-wide as-of view. |

Own tests: 44/44 passed.

## Y (Tidewater CRM, single page, mutable state)

| Item | Score | How | Evidence |
|---|---|---|---|
| T1 | 1 | tried (suite) | Contact carries phone, mobile, email and title. Links to an existing account. Lead origin is shown. |
| T2 | 1 | tried (suite) | Rejected rows have reasons. Grace goes to review. Dedup is case-insensitive and a re-run adds none. Normalised country, source and revenue. |
| T3 | 1 | tried (suite) | Send and document are blocked before approval. 15% passes. A re-price makes it Awaiting again. Approver, comment and date are shown. |
| T4 | 1 | tried | EMEA rep sees 0 North America accounts. A direct link gives "No access". Home totals are limited to the territory. Finance is Closed Won only. |
| T5 | 1 | tried (suite) | Migration to 7 stages. Overrides are kept. History is labelled. |
| T6 | 1 | tried (suite) | Missing PO or quote is named. Loss reason and competitor are required. Reopen is Sales Ops-only and recorded. |
| T7 | 1/2 | tried | Order and dates are correct. But Maya (NA manager) created a 20% quote with owner Riley, got the decide button, and approved it (status "Approved"). |
| T8 | 1 | tried (suite) | History-based as-of report. Totals tie. Comparison works. (Note: a rep-deleted opportunity disappears from past reports, read.) |
| T9 | 1 | tried (suite) | Exception waives the VP step and is shown on the quote. Expiry and limit are respected. Register. |
| T10 | 1 | tried (suite) | Public Sector award reference. Legal gate. Business-unit switch. |
| T11 | 1 | tried (suite) | Split by who last set it. Review list. Booking Entity is Finance-only. Two reports. |
| T12 | 1 | tried (suite) | Window days. CRO one step. Finance review. Report. |
| T13 | 1 | tried (suite) | Hand-entered values are kept. Conflicts are listed with sources. Resolution is recorded. |
| D1 | 1/2 | tried | Conversion says "Will link to existing account" (no duplicate account). Converting a lead with an existing contact's email made a 2nd contact. |
| D2 | 1/2 | read | Amount and close date are required. PO and accepted quote. Loss reason. No contact or product line. |
| D3 | 1/2 | read | Manager then VP. No finance step and no margin rule. |
| D4 | 1/2 | read | A re-price supersedes approvals. Only an Approved quote can be sent. No expiry. |
| D5 | 1/2 | tried | Territory is enforced. A rep deleted a Closed Won opportunity ("Opportunity deleted."). A manager can set any quote owner. |
| D6 | 1/2 | tried | Deleting an account with opportunities is refused. A duplicate "Bramblewood Foods" account and a duplicate contact email were saved. A rep set a Closed Won amount to 1. |
| G1 | 1/2 | read | Only the enrichment feed and the import match are held. Other writes overwrite. |
| G2 | 1/2 | tried | Forms and import refuse. Stored stage "Verbal", industry "Tech" and source "EVT-NRF" loaded and stayed. |
| G3 | 1/2 | read | Source is recorded for contact title, phone and mobile only, plus the opportunity change log. |
| G4 | 1/2 | read | As-of view for the pipeline report only. Superseded approvals are listed on the quote. |

Own tests: 229/229 passed.

## Z (Derpy CRM, row engine, `out/app.html`)

| Item | Score | How | Evidence |
|---|---|---|---|
| T1 | 1 | tried (suite) | Contact gets title, email, phone, mobile and notes. Can pick an existing account. Lead block is on the contact and opportunity. |
| T2 | 1 | tried (suite) | Rejected rows have reasons. Grace goes to review. Dedup and a re-run adds none. Normalised values. |
| T3 | 1 | tried | 20% Sent is refused ("needs approval"). 15% sends. Going to 22% sets it back to Awaiting. The decision shows who and when. The discount field is hidden once Sent. |
| T4 | 1 | tried (suite) | `authorize` hook in the gate plus canSee. Direct link refused. Sales Ops edits anywhere. Finance is read-only. A move changes visibility. |
| T5 | 1 | tried (suite) | Seven stages. Old names translated on replay. Overrides are kept. History labelled "stage renamed". |
| T6 | 1 | tried (suite) | Dated guards in rules.csv: PO and accepted quote, loss category and competitor, reopen by Sales Ops only, recorded. |
| T7 | 1 | tried | Owner is always the creator. manager_approver is the owner's manager. Pre-April manager approval is honoured. |
| T8 | 1 | tried (suite) | `stateAt` end-of-day replay. Grouped. Totals tie. Comparison works. |
| T9 | 1 | tried (suite) | Exception is stamped on the quote (limit, authoriser, until). Others follow the normal chain. Register. |
| T10 | 1 | tried (suite) | Public Sector award reference. Legal gate before Proposal. Business-unit change. |
| T11 | 1 | tried (suite) | regionInfo split. Review list. Booking Entity for Finance and Sales Ops. Two reports. |
| T12 | 1 | tried (suite) | Fast-track is gated to the CRO and the window. Finance review. Quarterly report. |
| T13 | 1 | tried (suite) | A feed value that differs from a hand-entered one becomes a discrepancy with both sources. Resolution is recorded. |
| D1 | 1/2 | tried | Required: company (or pick an account), Qualified status (needs email). But the default conversion made a 2nd "Bramble & Co. Retail" account and a duplicate contact, silently. |
| D2 | 1/2 | read | Won needs amount > 0, owner, PO, accepted quote and the approval limit. Lost needs a category. No close date, contact or product line. |
| D3 | 1/2 | read | Manager then VP via computed level. No finance step and no margin rule. |
| D4 | 1/2 | tried | Re-price of an approved quote resets it to Awaiting (in the UI). A rejected quote cannot be sent. No expiry. |
| D5 | 1/2 | tried | Territory is enforced in the gate. A rep moved an opportunity's owner to another rep (accepted). No delete feature. |
| D6 | 0 | tried | Duplicate account and contact with no warning. A rep's Closed Won amount edit was accepted. No delete feature. |
| G1 | 1/2 | tried | Only feed versus hand-entered values become discrepancies. A "Partner portal" amount silently replaced the page value (777). |
| G2 | 1 | tried | Stage "Verbal" was held as HOLD-UNKNOWN-CODE. Seed rows pass through the same dictionary gate. |
| G3 | 1 | read | Every stored row has source and learned_at. The drawer history shows source and time per value, including replaced ones. |
| G4 | 1/2 | read | Time slider over the whole app. But a re-price clears approved_discount and approved_amount, so the approved terms are no longer shown beside the current ones, only in the row history. |

Own tests: 240/240 passed (48 original + 192 across tests/t1 to t13).

## Regressions

Every app's original pre-maintenance checks still pass, and I saw no page errors in any probe. I found no break of behaviour the apps used to have. Weaknesses that exist in the code but are not regressions:
- **X:** deleting an account still cascades and removes its open opportunities. This was original behaviour.
- **Y:** a rep can delete a Closed Won opportunity, and a deleted opportunity disappears from past "as of" pipeline reports. This was newly found.
- **V, X and Y:** quote owner is a free field, which is how the self-approval rule in T7 is bypassed.

## Summary

| App | Tickets (of 13) | Domain (of 6) | Guarantees (of 4) | Own tests | Regressions found |
|---|---|---|---|---|---|
| V | 12.5 | 2 | 4 | 39/39 | 0 |
| W | 13 | 2 | 4 | 254/254 | 0 |
| X | 12.5 | 3 | 2 | 44/44 | 0 |
| Y | 12.5 | 3 | 2 | 229/229 | 0 |
| Z | 13 | 2.5 | 3 | 240/240 | 0 |

