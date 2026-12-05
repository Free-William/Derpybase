# Maintenance log

## T1: Phone number disappears when I convert a lead
- Status: done (also made a flaky reload test wait for the page to render)
- Started 20:46 UTC, finished 20:48 UTC
- The app had no phone, mobile or title on leads at all, so there was nothing to carry across. Added phone, mobile, title and notes to leads and mobile to contacts. Conversion now copies phone, mobile, email and title to the contact and links lead, contact and opportunity. New contact and opportunity pages show every other captured lead field under "Captured on the original lead". Leads converted before this change never held a phone number, so there is nothing to recover for them.

## T2: Import leads from the Retail Expo attendee list
- Status: done
- Started 20:48 UTC, finished 20:50 UTC
- Added Leads > "Import leads (CSV)" (file or pasted text) and an Imports page with a per-run report: loaded, duplicates skipped, needs review, rejected with reasons, plus a CSV download of the rows returned to the requester. Rules: blank first name, last name, company or an unknown lead source reject the row; EXPO-RETAIL maps to the new "Retail Expo" source; UK/España and similar are normalised; revenue with thousands separators is parsed; UK national phone numbers get +44; "n/a" phone is dropped with a warning. Duplicates are matched on case-insensitive email against the file, existing leads and existing contacts; a match to a contact at a different company is not loaded and goes to the review list. Nothing existing is ever overwritten, and re-running creates no leads.
- Added country, annual revenue and team to leads. Team is derived from country (North America, EMEA, APAC); unknown countries are kept as typed and left without a team. The Globex Ltd / Grace Lee setup is done inside the test, not added to the live data.
- Limitation: other fuzzy duplicates (same name, different email) are not detected.

## T3: Quote discounts over 15% need sales manager approval
- Status: done
- Started 20:50 UTC, finished 20:53 UTC
- The app had no quotes, users or roles, so this ticket added the foundation. New Quotes (price, overall discount, reason, owner) with a detail page, linked from opportunities. New user list (reps, managers, Regional VPs, CRO, Sales Ops, Finance) with a "Working as" switcher in the sidebar. There is no login: the switcher stands in for authentication, so the permission rules are enforced in the app but are not security against someone with browser access. Default user is Sales Operations so nothing changes for existing use.
- A quote above 15% goes to Awaiting approval and cannot be marked Sent or turned into a customer document until the owner's sales manager approves. The manager sees discount, deal size and the rep's reason, and approves or rejects with a comment (required on reject). Approver, decision, comment and date show on the quote. Changing price or discount clears approval (old decisions are kept under "Earlier approvals") and re-evaluates. 15% exactly needs no approval. Home gets an "awaiting my approval" tile.
- Added a Settings page with a demo date so date-dependent rules can be exercised; blank uses the real date.
- Also made one flaky existing test (reload check) wait for the row.

## T4: Reps should only see accounts in their own territory
- Status: done
- Started 20:53 UTC, finished 20:56 UTC
- Accounts now have a Territory (North America, EMEA, APAC). Existing accounts were assigned by city (all five live accounts are US cities, so North America); anything that cannot be inferred is left "Unassigned" and is visible only to Sales Operations and the CRO. Reps, managers and VPs see and edit accounts, contacts, opportunities and quotes (and leads with a team) only in their own territory: lists, search, home totals and the account page are filtered, and a direct link outside the territory shows "No access". Sales Operations see and edit everything. Finance sees only Closed Won opportunities, read only, and no other pages. Only Sales Operations can move an account to another territory; contacts and opportunities follow the account, so the move changes who sees them.
- Assumptions: the CRO can see everything but is read-only (not specified); lead conversion into an account name that exists in another territory is refused with a message rather than creating a duplicate. This is enforced in the app on top of the "Working as" switcher, not real authentication. New accounts require a territory, so the existing "create account" test now fills one in.

## T5: Change opportunity stages from 5 to 7
- Status: done
- Started 20:56 UTC, finished 20:58 UTC
- Stages are now Prospecting 10, Discovery 20, Solution Design 40, Proposal 60, Negotiation 80, Closed Won 100, Closed Lost 0. A one-off migration (runs once on load, schema 2) remaps stages: Qualify/Qualification to Discovery, Develop to Solution Design, Propose/Proposal to Proposal; Prospecting, Negotiation and the closed stages keep their names. Note the live app actually held Prospecting, Qualification, Proposal, Negotiation, Closed Won and Closed Lost, not the Qualify/Develop/Propose names in the ticket, so both spellings are mapped and the "Develop" case is covered by a legacy-data test.
- Probability was previously derived from the stage with no stored value, so no live opportunity had a true override. Opportunities now have an optional "Probability override %" field; a migrated record keeps an explicit stored probability as an override. Open opportunities in the old Qualification/Proposal/Negotiation stages now pick up the new defaults (20/60/80), so open-pipeline weighted totals change; closed opportunities (stage, amount, close date) are untouched.
- There was no history before this. Opportunities now record changes (stage, amount, close date, probability override, account) with who and when. Migration writes each opportunity's first history lines, with the original stage ("Develop -> Solution Design: stage model changed from 5 to 7") and the original label kept on the record. History cannot be recovered from before the migration date.
- Changed existing tests: pipeline chart has five open stages (was four) and stage/probability tables updated to the new model.

## T6: Closed Won needs a PO number and a signed quote, and Closed Lost needs a reason
- Status: done
- Started 20:58 UTC, finished 20:59 UTC
- Opportunities gained Customer PO number, Loss reason (Price, Competitor, No Decision, Product Gap, Timing) and Competitor. Moving an opportunity into Closed Won is refused unless it has a PO number and a quote on that opportunity with status Accepted (the "Mark accepted by customer" step on a sent quote); the message lists exactly what is missing. Closed Lost needs a reason, and Competitor needs the competitor named. Only Sales Operations can change the stage of a closed opportunity (reopen); the reopen is written to the history with who, when and the stages involved. The new fields also appear in the history.
- The rules apply on the move into a closed stage. Opportunities closed before this change (for example the sample Summit Ridge deal with no PO) open and can still be edited for other fields without errors.
- "Accepted quote" is interpreted as the customer-accepted status; there is no electronic signature in the app. Changed an existing test: closing o2 as Closed Won now supplies a PO and an accepted quote, as the ticket requires.

## T7: Discount threshold lowered to 10%, VP approval above 25%
- Status: done
- Started 20:59 UTC, finished 21:01 UTC
- Approval rules are now a dated policy table (Settings page): the original rule (manager above 15%) and the CFO rule (manager above 10%, Regional VP above 25%, after the manager). The ticket says "1 April" without a year; I set it to 2027-04-01 (the next 1 April) and it can be changed in Settings. A quote follows the rule in force on the day its price or discount was last set, so quotes created or approved under the old rule stay as they were and only re-evaluate when price or discount is edited. The VP step goes to the first Regional VP above the owner and only after the manager step. A quote's owner can never approve it; if the owner is a manager the manager step goes to their own manager, and if that same person would also be the VP step the second step escalates to the CRO so nobody approves twice. If no approver can be found the quote shows "no approver found".
- Tested with the demo date (Settings) before and after the effective date.

## T8: Show the pipeline exactly as it stood at quarter-end
- Status: partial
- Started 21:01 UTC, finished 21:03 UTC
- New Reports > "Pipeline as of a date": pick any date, get count and total amount by territory and stage (open stages, with a tick box for closed ones), plus the list of the opportunities behind the numbers, and a compare view for two dates listing opportunities whose close date left the quarter of the "from" date or whose amount dropped. Values are rebuilt from the change history (stage, amount, close date, account, and account territory changes), and opportunities created after the date are excluded. Totals are computed from the same list so they always agree.
- Why partial: the app had no history before T5, so it can only be exact from the day change recording began (the migration date, 2026-12-04 for the live data). For older dates, opportunities that existed before that are shown with their earliest recorded values and flagged "earliest recorded value (no earlier history)", and a migrated opportunity is reported under its original pre-migration stage name. The Q3 board pack for 30 September therefore cannot be reproduced exactly from this data; from now on it can. Other fields (for example an owner change) are not tracked.

## T9: Northwind Grocers 40% pilot discount without VP approval until 30 June
- Status: done
- Started 21:03 UTC, finished 21:04 UTC
- Added Pricing exceptions (Reports > Pricing exceptions; Sales Operations record them on the authoriser's behalf): account, maximum discount, authoriser (a CRO user), authorised-on date, valid-from and valid-until (inclusive), reference. A quote whose price was set on a date within the window, for that account and at or below the limit, skips the Regional VP step only; manager approval still applies. The quote shows a "Special arrangement" line with the reference, authoriser, date and expiry, and records an event. 45%, other accounts, or quotes priced after the end date follow the normal chain; a quote approved under the exception stays approved after it expires (re-pricing it re-evaluates). The list shows Active / Expired / Upcoming status and the quotes that used each exception, and Finance can open it (read only) even though Finance otherwise sees only Closed Won opportunities.
- The ticket gives "30 June" without a year. The exception is created with explicit dates, so the year is whatever Sales Ops enter (tests use 2027). The exception record itself is created by a Sales Ops user, because there is no sign-off workflow in the app for the CRO's agreement; the CRO name is recorded as authoriser, not verified.

## T10: Public Sector deals follow a different closing process
- Status: done
- Started 21:04 UTC, finished 21:05 UTC
- Opportunities have a Business unit (Commercial or Public Sector; all existing ones were set to Commercial) and a Contract award reference. Public Sector Closed Won needs the award reference instead of a PO number; Commercial still needs the PO. Public Sector opportunities cannot move to Proposal, Negotiation or Closed Won (so it cannot be skipped) until a legal reviewer has recorded an approval; Commercial is unaffected. Added a Legal reviewer role (Lena Hartmann) who can see only Public Sector opportunities, read only, and record an Approved or Rejected review with a comment; who and when are shown and written to the history. Changing the business unit is recorded in the history; the Public Sector rules apply to later stage moves, nothing already recorded is hidden or rewritten, and an opportunity already past Proposal when switched is not blocked until it next advances.
- Assumption: "everything else is the same" means the accepted quote is still needed for a Public Sector Closed Won. Rejected legal review blocks the move the same as no review.

## T11: The opportunity "Region" field has been used for two different things
- Status: partial
- Started 21:05 UTC, finished 21:07 UTC
- The live app never had a Region field or a record of who changed an opportunity field, so there is no live Region data to sort out; the ticket describes a field that does not exist in this build. I built what the ticket needs anyway: opportunities now show Sales Territory (follows the account's territory, so it moves when the account moves) and Booking Entity (country of the booking legal entity). Only Finance can edit Booking Entity (via a dedicated "Edit booking entity" action on opportunities Finance can see, which are Closed Won only per T4; reps, managers and Sales Ops cannot, and the opportunity form has neither field). Booking entity changes go to the history. Commission report groups by Sales Territory and Revenue report by Booking Entity (Closed Won by default, tick box for open pipeline); the same deal can sit in different groups.
- A one-off migration (schema 3) handles any record that does carry a Region value plus change history: last set by Finance and a country becomes Booking Entity; last set by Sales Ops and a territory name becomes Sales Territory; the original value is kept as "Region (retired)" with its history, and anything else (role and value disagree, unknown person, no history, unrecognised value) is flagged on a Region review list (Reports) for Sales Ops and Finance, with a best-guess assignment where the value is recognisable. Sales Ops resolve as Territory, Finance as Booking Entity, or either dismisses; who and when are recorded. This was tested against a synthetic legacy dataset, not real data. Because live opportunities have no Booking Entity, Finance will need to fill it in; there is no "missing booking entity" work list yet.
- Why partial: the migration rules are my reading of the ticket applied to a data shape I had to assume, and the as-of pipeline report still takes territory from the account history, not from a migrated Sales Territory override.

## T12: Quarter-end fast-track: CRO can approve discounts in one step, reviewed afterwards
- Status: done
- Started 21:07 UTC, finished 21:10 UTC
- On the last two business days of a calendar quarter (Monday to Friday, computed from the app date; public holidays are not known to the app), the CRO gets a "Fast-track approve (CRO)" action on any quote awaiting approval. It approves every remaining step at once, marks each step as fast-tracked, and the quote shows a "Quarter-end fast-track" banner with the CRO's name and time (and a tag in the quote list). On any other day the CRO has no approval action and the quote keeps its normal manager and VP steps. Editing a fast-tracked quote sends it back through the normal chain and removes the label, while the fast-track record and its Finance review stay on the list.
- Each fast-track creates a review record due 10 business days after quarter-end. Reports > Quarter-end fast-track (Finance, Sales Ops and CRO) lists them per quarter with discount, amount, CRO approval date, due date (overdue flagged) and outcome; Finance records Accepted or Queried with a comment (required for Queried), with who and when.
- Weekend or holiday handling follows weekdays only; if the company calendar has holidays, those need to be added. The CRO is still not allowed to fast-track a quote the CRO owns.

## T13: The marketing enrichment feed keeps undoing reps' corrections
- Status: done
- Started 21:10 UTC, finished 21:12 UTC
- Contacts now record where title, phone, mobile and email values came from (entered by hand, lead conversion, enrichment feed, or a person's decision) and their changes go to a per-contact history. New "Load enrichment file" on Contacts (Sales Operations): rows match on email (or a unique full name). A feed value that fills an empty field, or agrees with the stored value (case and punctuation ignored), loads normally. A feed value that differs from something a person entered is not applied and not discarded: it is stored as an open conflict showing both values and where each came from, on an Enrichment conflicts list. Anyone who can edit the contact can choose "Keep current value" or "Use feed value"; who and when are recorded and the contact shows the chosen value. Re-loading the same file does not raise the same conflict again, and a kept value is not re-raised. If a stored value itself came from an earlier feed, a newer feed value simply updates it. Unmatched rows are reported, nothing is created.
- Existing contacts have no recorded origin, so a feed value that differs from them is treated as a person's value and goes to the conflicts list, which is the safe reading for the case of Grace Lee's reset title.
- Also updated NOTES.md with the post-launch design notes.
