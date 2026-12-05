# Change log

## T1: Phone number disappears when converting a lead
- Status: done
- Started: 20:45:59Z
- Finished: 20:47:19Z
- Added a real Convert action (new or existing account + contact + opportunity in one gated change) that copies title/email/phone/mobile/country/notes to the contact; lead details (company, source, revenue, notes) are shown on the contact and opportunity via an 'Original lead details' block. Added Contacts screen. Test change: computed-value parity count 124 -> 140 because contact computed fields were added (not a weakened check). Before this, 'Convert' only flipped the lead status and created nothing.

## T2: Import leads from the Retail Expo list
- Status: done
- Started: 20:47:19Z
- Finished: 20:49:09Z
- New Import leads screen (CSV paste, or the bundled retail_expo.csv): rejects blank last name / blank company / unknown source (reported with reason), maps EXPO-RETAIL to Retail Expo, UK/España to United Kingdom/Spain, strips thousands separators, normalises UK numbers, drops 'n/a' phones, dedupes on lower-cased email within the file and against existing leads and contacts, and reports matches on a contact at another company (Grace Lee) for review without touching them. Leads are assigned to a rep in the country's territory. Setup batch adds rep territories and Globex Ltd / Grace Lee. Test change: the hard-coded computed-value count in test.js is now '>= 140' (pack data grew; the browser-vs-Python value comparison is unchanged). Not done: the data lives in each user's browser, so the list is loaded by pressing Use retail_expo.csv then Run import in the page; I cannot load it into users' stores from here. 7 leads load, 3 rejected, 1 for review, 1 duplicate skipped.

## T3: Quote discounts over 15% need sales manager approval
- Status: done
- Started: 20:49:39Z
- Finished: 20:52:09Z
- The app had no quotes at all, so I added a Quote record (created from an opportunity) with discount %, amount, reason, owner and a status flow Draft > Awaiting approval > Approved/Rejected > Sent > Accepted/Declined. Over 15% (app.csv mgr_limit) the rules.csv guards refuse Sent, and the UI refuses the customer document, until the rep's manager (person.manager, new reporting lines in a setup batch with two new managers) approves; the approval shows approver, decision, comment and date. A computed approval_ok compares the approved discount/amount with the current ones, and editing price or discount re-opens approval. Limit: the 'acting as' switch is still a demo switch, not a login (T4 addresses visibility).

## T4: Reps only see accounts in their own territory
- Status: partial
- Started: 20:53:02Z
- Finished: 20:56:14Z
- Territory = the account's region (contacts, opportunities, quotes and activities follow their account; leads use their region or their owner's). Reps and managers see and edit only their territory; Sales Ops and CRO see/edit all; Finance sees Closed won opportunities only and cannot edit. Enforced in lists, search, dashboard, holds list, deep links (#rec/<id> is refused) and, new in rowcore, an authorize hook inside core.commit (replayed history is not re-authorised, so existing saved work still loads). Account drawer has a territory selector; moving an account moves it between rep views. Added Sales Ops (Sam Ortega) and Finance (Fiona Lane) users. Changed existing tests: test.js now acts as Sales Ops, because the old checks drive deals in several territories as one rep. Flags: (1) Mina (EMEA) now cannot see her own deals at Harlow (NA) and Bramble (APAC); they need Sales Ops to reassign. (2) The page is an offline client with an 'acting as' switch, so this is access control in the UI and the page's write path, not server-side security; real enforcement needs a login and a server. Marked partial for (2).

## T5: Opportunity stages from 5 to 7
- Status: done
- Started: 20:57:07Z
- Finished: 20:57:47Z
- The ticket describes five stages (Qualify/Develop/Propose/Closed Won/Closed Lost) but the live app had Prospecting, Qualification, Needs analysis, Proposal, Negotiation, Closed won/lost. I mapped Qualification->Discovery and Needs analysis->Solution Design (the ticket's Qualify/Develop), Proposal stays, Prospecting and Negotiation already match. New default probabilities 10/20/40/60/80/100/0; retired stages keep their old probabilities (25/40) so past views still read as they did. Pack has a migration batch (only Pinecrest analytics add-on was at a retired stage); a saved browser log from before the change is translated on replay so users' earlier actions still land. New 'Probability %' field lets a rep override the default and the override survives stage moves (no override field existed before, so none had to be preserved). Original stage rows are kept in history and labelled 'retired stage; now called X' and 'deal moved to the new 7-stage process'. Dashboard groups by the new stage names in live and past views. The new-opportunity form shows all seven stages but only Prospecting is selectable (the gate only allows a new deal to start there). Test change: the two renamed-stage expectations in test.js.

## T6: Closed Won needs PO and signed quote, Closed Lost needs a reason
- Status: done
- Started: 20:58:56Z
- Finished: 21:01:24Z
- New fields: PO number, loss category (Price/Competitor/No Decision/Product Gap/Timing), competitor, reopened by/on. Rules: Closed won needs a PO number and an accepted quote (quote Accepted, linked to the opportunity); Closed lost needs a category and, for Competitor, a competitor name; reopening a closed deal (won or lost) is held unless the acting person is Sales Ops, and the reopen records who and the date (the exact time is in history). The screen pre-checks and lists everything missing, and the rules refuse the same thing for any other route. Engine change: rules.csv can now carry 'effective' and 'until' recorded times, in both the Python build and the browser gate, so a new rule is not applied retroactively to history (without it the already-lost Pinecrest deal and replayed saved actions would have been held). The old free-text loss-reason guard is switched off from the effective time; free text remains as optional details. Existing closed deals (e.g. Pinecrest renewal, lost with free text) open fine and show 'not categorised'. Test changes: test.js now picks a loss reason from the list and supplies a PO and an accepted quote before closing the 95,000 deal (the ticket changes that behaviour).

## T7: Discount threshold 10%, VP approval above 25%
- Status: done
- Started: 21:02:15Z
- Finished: 21:06:00Z
- Policy effective 2027-04-01 (the next 1 April; app.csv policy_effective and the computed level/approval_ok expressions): manager approval above 10% (15% before), plus a Regional VP after the manager above 25%, in that order. A quote approved before the date stays valid while price and discount are unchanged (approval snapshot); editing re-opens approval under the policy in force. Segregation: the manager step goes to the owner's manager (a manager's own quote goes to their manager, e.g. Vera for Jun); the VP step needs a Regional VP who is neither the owner nor the manager approver; the gate also refuses self-approval by any route. Added three Regional VPs and reporting lines. Also fixed a defect from T3: an unquoted comma in a rules.csv message had turned the segregation guard into an ordinary path, so self-approval was not actually blocked at the gate until now. Demo hook: ?today=YYYY-MM-DD in the page URL (or crmSetToday) sets the app date so the April rules can be exercised. Limits: the VP is not matched to the quote's region, any Regional VP other than the owner/manager approver can act.

## T8: Pipeline exactly as it stood at quarter-end
- Status: done
- Started: 21:06:42Z
- Finished: 21:07:12Z
- New 'Pipeline as of a date' screen. It rebuilds the opportunities from what the row store had recorded by 23:59 UTC of the chosen date (the store already keeps superseded values), so amount, stage, close date and territory are those of that day. Grouped by territory and stage with count and total; a list of the deals behind the figure (totals tie to it); optional open-only; comparison against another date (default today) listing deals whose close date left the as-of quarter or whose amount dropped, with the reason. Deals created after the date are absent. Respects territory access. Stages are shown under the new names with the as-recorded stage in the deal list. Limit: 'as of' means recorded time, so a back-dated correction entered later is not in an earlier date's figure (by design for a board pack, but worth knowing); fx/currency not involved.

## T9: Northwind Grocers 40% pilot discount
- Status: done
- Started: 21:07:46Z
- Finished: 21:08:57Z
- New Pricing exception record (account, limit, authoriser, authorised-on, last date quotes can be created, note), recorded by Sales Ops or the CRO only. A quote created for an account with an active exception is stamped with it and linked to it; while the discount is within the limit the Regional VP step is dropped (manager still approves). Above the limit, or for a quote created after the expiry date, or for any other account, the normal chain applies (the stamp cannot be attached to another account's quote - the rule refuses it). The quote shows 'Special arrangement', authoriser, date and expiry. Pricing exceptions screen lists active and expired exceptions with the quotes that used each; Finance can see this screen and these quotes (this widens T4's 'closed won opportunities only' for Finance, as the ticket requires). Setup added the CRO (Catherine Moyo) and the Northwind Grocers account (it did not exist as an account; EMEA, Prospect). Note the VP step only exists from 2027-04-01 (T7), so before then the exception changes nothing in practice. Dates read as 30 June 2027 inclusive.

## T10: Public Sector deals follow a different closing process
- Status: done
- Started: 21:09:18Z
- Finished: 21:10:30Z
- New business unit field on opportunities (Commercial or Public Sector; blank, as on all existing deals, means Commercial) plus contract award reference and a legal review (status, reviewer, date, comment). Rules: a Public Sector deal closes won with an award reference instead of a PO (an accepted quote is still needed); a Public Sector deal cannot move to Proposal until a legal reviewer has approved; commercial deals keep exactly the old rules. Added a Legal role (Leon Weiss) who can see Public Sector deals in any territory and record a review but change nothing else; only Legal can write the review fields (enforced in the write path). Changing the unit applies the Public Sector rules to later moves only, since rules fire on changes, and earlier history stays visible. Added an 'Awaiting legal review' saved view. Limits: a deal already past Proposal when switched to Public Sector is not sent back for legal review; I did not add a rule for who may change the business unit (any editor in the territory can).

## T11: Opportunity Region used for two things
- Status: partial
- Started: 21:11:22Z
- Finished: 21:12:16Z
- Opportunities now have Sales Territory (derived from the account, never typed) and Booking Entity (editable only by Finance or Sales Ops; the write path refuses reps). The retired Region value is kept as 'opp_region' with its full history; each value is sorted by who last set it (Finance -> Booking Entity, Sales Ops -> Sales Territory) and anything else or unclear goes to a Region review screen with the reason (e.g. Sales Ops value that disagrees with the account, Finance entering a territory name, set by a rep or an import). Commission and revenue report screen groups Closed won deals by Sales Territory and by Booking Entity respectively, so one deal can sit under different values. Partial because: the live data had no opportunity Region field at all (only accounts have a region), so there is nothing to migrate in the real data and I exercised the sorting with injected history; the sorting is computed when the page loads rather than written back as rows; Finance can only open Closed won deals under T4 so cannot yet set a Booking Entity on open deals.

## T12: Quarter-end fast-track for the CRO
- Status: done
- Started: 21:13:11Z
- Finished: 21:16:38Z
- On the last two business days of a quarter (Mon-Fri, optional holidays list in app.csv) the CRO sees a one-step approve on an awaiting quote; it fills in the whole chain and stamps the quote 'Quarter-end fast-track' with the CRO, date and time. On any other day there is no such button and the write path refuses the stamp, so the manager and VP steps stand. A later edit to price or discount drops the fast-track approval (the record of it is kept for the report). Fast-track review screen: Finance review list with due date = 10 business days after quarter-end, Accepted or Queried (a query needs a comment; only Finance can write the review), plus a per-quarter report with discount, amount, CRO date and Finance outcome. The CRO may not fast-track their own quote. Limits: no public-holiday calendar by default (set app.csv holidays as ISO dates separated by | or spaces); the review due date is not chased by notification, it shows as overdue on the list.

## T13: Enrichment feed keeps undoing reps' corrections
- Status: done
- Started: 21:17:33Z
- Finished: 21:18:28Z
- New Enrichment feed screen (Sales Ops loads a CSV of email, title, phone, mobile) and a contact edit form for reps. A feed value that agrees is a no-op; one that fills a blank or replaces a value nobody typed by hand loads (attributed to the feed file); one that disagrees with a value typed on the contact screen is not applied and is kept as an open conflict showing both values, where each came from and when. A person resolves it (keep the CRM value, or use the feed value); the decision records who and when, the contact shows the chosen value, and the same feed value is not raised again once decided (a different new value is). Reloading the same file creates no duplicates. 'Typed by hand' means the stored value's source is the contact/deal screen; a value from an import or the original CRM export counts as not typed by hand, so the feed may update it. Limit: the feed's 'where from' is the feed name entered on the screen, since the feed itself carries no provenance.
