# Change log

## T1: Phone number disappears when I convert a lead
- Status: done
- Started: 20:44:57Z
- Ended: 20:50:04Z
- The app had no Lead object at all (only Account, Contact, Opportunity, Case), so there was nothing to convert. I added Leads (name, company, title, email, phone, mobile, source, country, revenue, notes, status) and a Convert action that creates the account (or adds to a chosen existing one), contact and opportunity. The contact gets email, title, phone, mobile, country, notes and lead source (Contact gained phone, mobile, country, notes fields). Anything without a contact home (company revenue etc.) is shown in a 'Converted from lead' panel on the contact and the opportunity. Also introduced a 'system' source kind that overwrites without raising a conflict (used for machine-set fields such as conversion links and migrations). Tests added for both acceptance paths. Note: the tickets file header says T1 to T12 but contains 13 tickets; all 13 are in scope.

## T2: Import leads from the Retail Expo attendee list
- Status: done
- Started: 20:50:04Z
- Ended: 20:51:21Z
- Added a lead import (Import & feeds page) with a real quoted-field CSV parser (the old parser broke on '4,200,000'), email matching case-insensitively against leads and contacts, source/country aliases (EXPO-RETAIL to Retail Expo, UK to United Kingdom, España to Spain), revenue and UK phone normalisation, team assignment by country (EMEA/APAC/North America), and a per-run report of loaded, duplicate, review and rejected rows (also kept in the log). Added a one-time migration that creates Globex Ltd and contact Grace Lee (the setup the ticket asked for); this changes an existing test: the seed test now expects 6 accounts instead of 5 because of Globex Ltd. Limits: 'n/a' phone is loaded blank with a warning; leads from countries with no team mapping load unassigned.

## T3: Quote discounts over 15% need sales manager approval
- Status: done
- Started: 20:51:21Z
- Ended: 20:53:10Z
- The app had no quotes and no users or roles, so I added both. Quote object (account, owner rep, deal size, overall discount %, reason, status); a people directory with roles and managers (header user picker; defaults to Alex Morgan, Sales Operations, so existing behaviour is unchanged); an Approvals queue showing discount, deal size and rep's reason with Approve/Reject (reject requires a comment); approval decisions recorded with approver, role, comment and date. Sending, Accepting or generating the customer document is refused until approved. Any change to discount or amount starts a new price version, so earlier approvals stop counting, and a sent quote is pulled back to Draft. Also added a 'Today' date override in the header (forward-only) used for date-dependent policy later. Limits: the directory is in the page code, not editable in the app, and sign-in is still picking/typing a name (no authentication).

## T4: Reps should only see accounts in their own territory
- Status: done
- Started: 20:53:10Z
- Ended: 20:55:11Z
- Added Territory (North America, EMEA, APAC) on accounts (migration assigns the existing five from their city; accounts it can't place, e.g. Globex Ltd, are left unassigned and listed on Home for Sales Ops) and Team on leads. Contacts, opportunities, quotes and cases follow their account. Every view is built from a per-user filtered projection, so lists, new global search, home counts/pipeline, review queue, history and related blocks only show what the person may see; #Type/id direct links to hidden records show 'Access refused'. Reps/managers/VPs: own territory, can edit; Sales Ops: all, edit all and the only role that can move a record between territories; CRO: see all, no edit; Finance: Closed Won opportunities only, read-only; Legal reviewer: Public Sector opportunities only (used in T10). Records created by a rep default into their territory. Behaviour change worth noting: a person's own edit now applies directly instead of raising a conflict against an imported value (reps could not otherwise edit imported accounts); feeds/imports that disagree with a person are still held. Limits: access is by the name/role picked in the header (no real authentication), cases are scoped too (the ticket didn't mention them), and there is no 'manager of several territories' concept.

## T5: Change opportunity stages from 5 to 7
- Status: done
- Started: 20:55:11Z
- Ended: 20:57:51Z
- Mismatch with the ticket: the app already had 7 stages (Prospecting, Qualification, Needs Analysis, Proposal, Negotiation, Closed Won, Closed Lost), not the five described, and no probability field. I mapped by meaning: Qualification (and Qualify) to Discovery, Needs Analysis (and Develop) to Solution Design, Propose to Proposal; Prospecting, Proposal, Negotiation and the closed stages keep their names. New stage list, default probabilities 10/20/40/60/80/100/0, and a Win probability override field (new; displayed value is the override if set, else the stage default; overrides are kept across stage changes). A one-time migration re-states existing opportunities with a note; old stage events are untouched and the opportunity page has a Stage history table that flags old names. Closed opportunities and close dates are not touched. Pipeline overview groups old names under the new ones and says how many were recorded under the old name. Old names are still accepted by CSV import (mapped). Limits: no 'clear override' action. Added fixtures/day1.html (the Day-1 build) so tests can load a genuine pre-change database.

## T6: Closed Won needs a PO number and a signed quote; Closed Lost needs a reason
- Status: done
- Started: 20:57:51Z
- Ended: 20:59:05Z
- New opportunity fields: PO number, loss reason (Price, Competitor, No Decision, Product Gap, Timing), competitor. Closed Won is refused unless there is a PO number and a quote linked to the opportunity with status Accepted ('signed' is modelled as the quote reaching Accepted, which itself requires Sent and any needed approval); the message lists what is missing. Closed Lost is refused without a reason, or with Competitor and no competitor name. Any change away from a closed stage is refused for everyone but Sales Operations, and a recorded reopen (who, role, when, from/to) shows on the opportunity. Rules only fire when the stage is being changed, so deals closed earlier open, view and edit normally. One existing test changed in spirit: the T4 Finance test used to create a Closed Won opportunity directly, which the ticket now forbids, so it loads a pre-existing closed deal from a legacy-database fixture instead. Limit: closed-to-closed changes (Won to Lost) also count as reopening.

## T7: Discount approval threshold lowered to 10%, VP above 25%
- Status: done
- Started: 20:59:05Z
- Ended: 21:00:41Z
- Policy is now dated: before the effective date manager approval above 15%; from it, manager above 10% and Regional VP above 25% after the manager. The ticket gives only '1 April', so the default effective date is 2027-04-01 (the next 1 April); Sales Ops can change it on the new Policy page, and the header 'Today' box lets anyone test either side of it. So today (Dec 2026) the old 15% rule is correctly still in force. Quotes approved under the old rule stay approved until their discount or amount is edited; a never-approved draft is held to the new rule once it applies. Because a 12% quote needs no approval under the old rule, the rep's manager may record an optional approval so it can be 'approved before 1 April'. Nobody can approve their own quote; a manager's own quote goes to their manager (the VP), and the VP step needs the Regional VP for the quote's territory or the CRO, who must be a different person from the earlier approver. Limits: VP is assigned by territory from the in-page directory.

## T8: Show the pipeline exactly as it stood at quarter-end
- Status: done
- Started: 21:00:41Z
- Ended: 21:03:53Z
- New Pipeline report page: choose an as-of date (end of that day, UTC) and it replays the event log to that moment, then groups open opportunities by territory (the account's territory at that date) and stage with count and total, lists every opportunity included (totals equal their sum), optionally includes closed deals, and offers a comparison date (or 'Compare with today') that lists opportunities whose close date left its quarter or whose amount fell. Opportunities created after the date are absent; old stage names are grouped under their new names with a note. Respects each reader's access. Limits: 'pipeline' means open stages unless the closed box is ticked; the comparison covers only the two conditions in the ticket (not, for example, deals lost since). Event times are when changes were recorded in the app, so changes made before this release have their original timestamps and the history is only as good as the log.

## T9: Allow Northwind Grocers a 40% pilot discount without VP approval until 30 June
- Status: done
- Started: 21:03:53Z
- Ended: 21:06:48Z
- Rather than hard-coding Northwind, I added a Pricing exception record (account, maximum discount, valid from, last day, authorised by, basis) that only Sales Operations can create. A quote priced within its dates, with a discount above the normal VP threshold (25%) and up to the limit, skips the VP step (manager approval still applies); above the limit, after expiry, or for another account the normal chain applies. The quote shows the special arrangement, who authorised it and when it expires. A Pricing exceptions register (Sales Ops, CRO, Finance) lists Active/Expired/Not yet active exceptions with account, limit, authoriser, dates, basis and the quotes that used them. The Northwind record itself is not pre-loaded: Sales Ops has to enter it (account Northwind Grocers, limit 40, expires 2027-06-30, authoriser CRO) because the ticket gives no year and the CRO's name/reference; I read 30 June as 2027. Limits: the exception is judged on the date the quote was last priced, and the register shows quotes by their current state.

## T10: Public Sector deals follow a different closing process
- Status: done
- Started: 21:06:48Z
- Ended: 21:08:13Z
- Opportunities have a Business unit (Commercial or Public Sector; blank is treated as Commercial) and a Contract award reference. For Public Sector: Closed Won needs the award reference instead of a PO (the accepted-quote rule still applies), and moving to Proposal, Negotiation or Closed Won is refused until a legal reviewer has recorded approval (new Legal Reviewer role, sees Public Sector opportunities only, records approve/reject with comment on the opportunity; the latest decision counts). Commercial rules are unchanged. Rules are checked when the stage changes, so switching a deal's unit applies the new rules from then on and never blocks viewing or editing history. Limits: legal approval is not invalidated by later edits; I treated 'before Proposal' as also covering Negotiation and Closed Won so the gate cannot be skipped; the ticket says nothing on Closed Lost, which stays unrestricted.

## T11: The opportunity Region field has been used for two different things
- Status: done
- Started: 21:08:13Z
- Ended: 21:10:57Z
- Mismatch: this app never had an opportunity Region field, so there is no real Region data in the sample database. I added Region as a read-only legacy field (so a database that does hold Region events is handled) plus Booking Entity (editable by Finance and Sales Ops only) and Sales Territory (follows the account's territory). A one-time migration looks at who last set Region: Finance goes to Booking Entity, Sales Operations to Sales Territory; anything else, an unrecognised territory, or a Sales Ops value that disagrees with the account's territory is flagged on a Region review list (Sales Ops and Finance, with 'Mark reviewed'). The original Region value and its change history stay on the opportunity. New Commission and revenue page groups Closed Won by Sales Territory and by Booking Entity separately. Tested against hand-built legacy Region history. This changes a T4 test: Finance still cannot edit anything on a Closed Won opportunity except Booking Entity, so its edit form now has that single field. Limits: Finance only reaches opportunities T4 lets it see (Closed Won), so it cannot set Booking Entity on open deals; the review list shows Finance all flagged names but links only to those it may open.

## T12: Quarter-end fast-track: CRO can approve discounts in one step
- Status: done
- Started: 21:10:57Z
- Ended: 21:13:24Z
- On the last two business days of a quarter (Mon to Fri, no holiday calendar) the CRO gets a 'Fast-track approve' action (Approvals page and on the quote) that approves every outstanding step at once. The quote then shows 'Quarter-end fast-track' with the CRO's name and the time, and can be sent. Outside those days the button does not exist and the CRO can only act on the VP step after the manager, so nothing is skipped. Each fast-track is listed on a Fast-track review page (Finance, Sales Ops, CRO) with a due date 10 business days after quarter-end (e.g. 30 June 2027 gives 14 July 2027); Finance records Accepted or Queried (Queried needs a comment), and overdue items show as Overdue. The same page has a per-quarter report: quote, discount, amount, CRO approval date and review outcome. The CRO cannot fast-track their own quote or a rejected one. Limits: public holidays are not excluded from business days; a fast-track approval stops counting if the quote's price is later edited, but stays in the report. Test-suite note: some tests that reload the page straight after writing intermittently saw old data (Chromium file:// localStorage flush timing, not seen with a normal pause); the legacy-database fixtures now install their data before page scripts run and the reload test waits 200 ms. All 36 tests pass on repeated runs.

## T13: The marketing enrichment feed keeps undoing reps' corrections
- Status: done
- Started: 21:18:56Z
- Ended: 21:21:40Z
- Two causes fixed. (1) A person's own edit used to be raised as a conflict against an imported value, so the rep's correction never took effect and the old value stayed; people's edits now apply directly (done in T4, relied on here). (2) New contact enrichment feed on Import & feeds (Sales Ops): matches contacts by email (or name), fills empty fields, records agreement, and when the feed disagrees with a stored value it keeps the stored value and lists the disagreement (both values and where each came from) in Review and on the contact; the report shows loaded, agreed, held, already-listed and unmatched rows. Resolving records who decided and when, and the contact shows the chosen value and a Decisions table. The same disagreement is not re-listed while open or after a person kept the current value; a different feed value is a new disagreement. Also: only Sales Operations can run imports and feeds (they bypassed territory checks), and deciding a disagreement needs edit access to the record. Limits: the feed handles contact fields title, phone, mobile, country, notes and lead source; there is no per-field 'trust the feed' override.
