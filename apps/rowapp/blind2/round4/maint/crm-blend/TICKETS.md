# Sales CRM: change tickets T1 to T12

### T1: Phone number disappears when I convert a lead
**Request:** When I convert a qualified lead into an account, contact and opportunity, the phone number I captured on the lead isn't on the new contact. I've had to go back to the old lead and copy it across by hand. It happened at least five times this week, and two of my reps have stopped converting leads because of it. The email address comes across fine. Please make sure nothing I entered on the lead gets lost.

**Acceptance criteria:**
- Create a lead with phone, mobile, email, title and company, then convert it. The new contact shows the same phone, mobile, email and title.
- Converting a lead into an existing account adds the contact to that account with all the lead's details.
- Any lead fields that have no matching contact field are still viewable from the converted contact or the opportunity.

### T2: Import leads from the Retail Expo attendee list
**Request:** We collected badge scans at the Retail Expo, and marketing has exported them below. Please get these into the CRM as leads, assigned to the right team, so reps can follow up this week. The list is messy because people typed their own details. Some of these people may already be in the CRM. I don't want duplicates, and I don't want to overwrite good data we already hold. Anything that can't be loaded should come back to me with a reason.

```csv
first_name,last_name,company,email,phone,lead_source,country,annual_revenue_usd,notes
Hannah,Brooks,Northwind Grocers,hannah.brooks@northwind.example,+44 20 7946 0011,EXPO-RETAIL,United Kingdom,12000000,Wants demo in Q1
Omar,Haddad,Bluewater Retail,omar.h@bluewater.example,020 7946 0012,EXPO-RETAIL,UK,8500000,
Lucia,Ferrari,Casa Moda SpA,l.ferrari@casamoda.example,+39 02 1234 5678,EXPO-RETAIL,Italy,"4,200,000",Italian speaking rep please
Peter,,Greenleaf Stores,peter@greenleaf.example,+44 161 555 0100,EXPO-RETAIL,United Kingdom,3000000,
Aisha,Khan,,aisha.khan@gmail.example,07700 900123,EXPO-RETAIL,United Kingdom,,Student
Daniel,Weber,Kaufhaus Weber GmbH,d.weber@kaufhaus-weber.example,+49 30 901820,EVT-NRF,Germany,22000000,
Hannah,Brooks,Northwind Grocers,HANNAH.BROOKS@northwind.example,+44 20 7946 0011,EXPO-RETAIL,United Kingdom,12000000,Scanned twice
Grace,Lee,Acme Corporation,grace.lee@acme.example,+1 415 555 0199,EXPO-RETAIL,United States,50000000,Says she is VP Ops now
Tom,O'Neill,Shamrock Foods,tom.oneill@shamrock.example,+353 1 555 0144,EXPO-RETAIL,Ireland,9000000,
Mei,Chen,Lotus Home,mei.chen@lotushome.example,+65 6555 0101,EXPO-RETAIL,Singapore,15000000,
Carlos,Ruiz,Mercado Sol,carlos@mercadosol.example,+34 91 555 0177,EXPO-RETAIL,España,6000000,
Ben,Taylor,Taylor & Sons,ben@taylorandsons.example,n/a,EXPO-RETAIL,United Kingdom,1500000,
```

**Acceptance criteria:**
- Setup: if it doesn't already exist, create account "Globex Ltd" with a contact Grace Lee, grace.lee@acme.example. After the import, the existing contact is unchanged (still at Globex Ltd). Grace Lee's row is reported as matching an existing contact at a different company, for a person to review.
- The row with a blank last name, the row with a blank company, and the row with the unknown lead source "EVT-NRF" are not loaded. Each appears in a rejected-rows list with its reason.
- Hannah Brooks appears as one lead only, even though her email appears twice with different letter case. Re-running the import creates no new leads.
- Loaded leads show lead source Retail Expo, "UK" and "España" show as United Kingdom and Spain, and Lucia Ferrari's annual revenue shows as 4,200,000.

### T3: Quote discounts over 15% need sales manager approval
**Request:** Reps have been giving away big discounts to close deals at quarter-end. From now on, any quote with an overall discount above 15% must be approved by the rep's sales manager before it can be sent to the customer. The manager should see the discount, the deal size and the rep's reason, and be able to approve or reject with a comment. Once a quote is approved, changing the price or discount should need approval again. Quotes at or below 15% go through as they do today.

**Acceptance criteria:**
- Create a quote with a 20% discount. It cannot be marked Sent or generated as a customer document until the rep's manager approves it.
- A quote at exactly 15% can be sent without approval.
- After approval, change the discount from 20% to 22%. The quote goes back to awaiting approval.
- The quote shows the approver, the decision, the comment and the date.

### T4: Reps should only see accounts in their own territory
**Request:** We've reorganised into North America, EMEA and APAC territories, and reps are complaining that colleagues in other regions are poaching their accounts. Each rep should only see and edit accounts, contacts and opportunities in their own territory. Sales managers should see everything in their territory. Sales Operations need to see and edit everything in all territories. Finance needs read-only access to Closed Won opportunities in all territories, and nothing else.

**Acceptance criteria:**
- Log in as an EMEA rep. Accounts in North America and APAC do not appear in lists, search or reports, and opening a direct link to one is refused.
- Log in as Sales Operations. You can open and edit an account in any territory.
- Log in as Finance. You can open a Closed Won opportunity in any territory but cannot edit it. Open opportunities are not visible.
- Moving an account from EMEA to APAC removes it from the EMEA rep's view and adds it to the APAC rep's view.

### T5: Change opportunity stages from 5 to 7 to match our new sales process
**Request:** The new sales methodology has seven stages: Prospecting, Discovery, Solution Design, Proposal, Negotiation, Closed Won, Closed Lost. Today we have five: Qualify, Develop, Propose, Closed Won, Closed Lost. Existing opportunities need to move as follows: Qualify becomes Discovery, Develop becomes Solution Design, and Propose becomes Proposal. Each stage should have a default win probability (10, 20, 40, 60, 80, 100, 0). Last quarter's pipeline reports must still make sense after the change.

**Acceptance criteria:**
- A new opportunity offers only the seven new stages, in order.
- An existing opportunity that was at "Develop" now shows "Solution Design" with probability 40%, unless a rep had overridden the probability, in which case the override is kept.
- Closed opportunities keep their Closed Won or Closed Lost status and close dates unchanged.
- The opportunity history shows the original stage changes, labelled clearly enough that a manager can follow what happened.

### T6: Closed Won needs a PO number and a signed quote, and Closed Lost needs a reason
**Request:** Finance keeps finding "won" deals with no purchase order, and we have no idea why we lose deals. From now on, an opportunity can't be marked Closed Won unless it has a customer PO number and an accepted quote attached. It also can't be marked Closed Lost without a loss reason from a set list: Price, Competitor, No Decision, Product Gap, Timing. When the reason is Competitor, the rep must say which competitor. Sales Operations should be able to reopen a closed opportunity if a mistake was made.

**Acceptance criteria:**
- Try to mark an opportunity Closed Won with no PO number or no accepted quote. It is refused with a message saying what's missing.
- Try to mark one Closed Lost with no reason, or with reason Competitor but no competitor named. It is refused.
- A rep cannot reopen a closed opportunity. A Sales Operations user can, and the reopen is recorded with who did it and when.
- Opportunities that were already closed before this change can still be opened and viewed without errors.

### T7: Discount approval threshold lowered to 10%, and VP approval above 25%
**Request:** The CFO has issued a new pricing policy effective 1 April. Any quote discount above 10% (was 15%) now needs sales manager approval. Any discount above 25% additionally needs Regional VP approval after the manager. Quotes already approved under the old rule before 1 April stay approved, unless they're edited. A manager must never be able to approve their own quote.

**Acceptance criteria:**
- A quote with a 12% discount created after the effective date requires manager approval.
- A quote with a 30% discount needs manager approval and then Regional VP approval, in that order, before it can be sent.
- A 12% quote approved before the effective date stays approved and can be sent. If its discount is then edited, it needs approval under the new rule.
- A sales manager who owns a quote with a 20% discount cannot approve it. The approval goes to their own manager instead.

### T8: Show the pipeline exactly as it stood at quarter-end
**Request:** The board pack needs the Q3 pipeline as it was at close of business on 30 September, not as it looks today. Opportunities have since moved stages, changed amounts or closed, and we need the figures we'd have seen on that date. Please give me a report by territory and stage showing count and total amount as of any date I choose. I also want to compare it with today's pipeline to see what slipped.

**Acceptance criteria:**
- Change an opportunity's amount and stage today. A pipeline report run "as of" yesterday shows the old amount and stage, and one run for today shows the new values.
- The report groups by territory and stage, can be run for any past date, and its totals match the sum of the individual opportunities listed for that date.
- A comparison view lists opportunities whose close date moved out of the quarter, or whose amount dropped, between the two dates.
- An opportunity created after the chosen date does not appear in the "as of" report.

### T9: Allow Northwind Grocers a 40% pilot discount without VP approval until 30 June
**Request:** We've won a strategic pilot with Northwind Grocers. The CRO has agreed a 40% discount on their quotes until 30 June to get them live. Under the normal rule, anything above 25% needs Regional VP approval, but the CRO has already signed off this deal. Their quotes up to 40% should only need the sales manager's approval during that period. From 1 July, or above 40%, the normal rules apply again. Finance must be able to see that these quotes went through under a special arrangement.

**Acceptance criteria:**
- A Northwind Grocers quote at 38% discount, created before 30 June, needs only sales manager approval, and the quote shows the exception, who authorised it and when it expires.
- A Northwind Grocers quote at 45%, or one created after 30 June, follows the normal manager-then-VP approval.
- A 38% quote for any other account still needs VP approval.
- A list of active and expired pricing exceptions shows the account, the limit, the authoriser, the dates and the quotes that used it.

### T10: Public Sector deals follow a different closing process
**Request:** Our Public Sector business unit can't work to the same rules as commercial sales. Government customers don't issue a PO at contract signature. Instead they issue a contract award reference. Public Sector opportunities must also go through a legal review before they reach the Proposal stage, because tender terms are binding. Everything else about the sales process is the same as for commercial deals. Commercial deals must keep their current rules.

**Acceptance criteria:**
- A Public Sector opportunity can be marked Closed Won with a contract award reference and no PO number. A commercial opportunity still requires a PO number.
- A Public Sector opportunity cannot move to Proposal until a legal reviewer has recorded approval. A commercial opportunity can move to Proposal without it.
- Changing an opportunity's business unit from Commercial to Public Sector applies the Public Sector rules from that point, without blocking views of its earlier history.

### T11: The opportunity "Region" field has been used for two different things
**Request:** Sales Ops has been filling in "Region" on opportunities with the sales territory of the rep who owns the deal. Finance has been overwriting it with the country of the legal entity that will book the revenue. On cross-border deals, the two are often different, and each team keeps changing the other's value back. We need two separate fields, "Sales Territory" and "Booking Entity", so commission and revenue reports stop fighting. Existing opportunities should be sorted out as best as possible, with anything unclear flagged. The history of what the field said and who changed it must stay available.

**Acceptance criteria:**
- Opportunities have separate Sales Territory and Booking Entity fields, and Sales Territory follows the account's territory. Finance can edit Booking Entity, and reps cannot.
- An existing opportunity whose Region was last set by Finance shows that value as its Booking Entity. One last set by Sales Ops shows it as its Sales Territory. The record keeps the original Region value and its change history.
- Opportunities where the old value can't be assigned with confidence appear in a review list for Sales Ops and Finance.
- The commission report groups by Sales Territory, and the revenue report groups by Booking Entity, and an opportunity can appear under different values in each.

### T12: Quarter-end fast-track: CRO can approve discounts in one step, reviewed afterwards
**Request:** On the last two business days of each quarter, managers and VPs are often travelling and deals slip waiting for approvals. During those two days only, the CRO may approve any discounted quote in a single step on behalf of the whole approval chain. Each fast-tracked quote must say so clearly. Within 10 business days after quarter-end, Finance must review every fast-tracked quote and mark it as accepted or queried. Outside those two days, the normal chain applies.

**Acceptance criteria:**
- On one of the last two business days of the quarter, the CRO can approve a 30% quote in one step, and the quote shows "Quarter-end fast-track" with the CRO's name and the time.
- On any other day, the CRO's approval of a 30% quote does not skip the manager and VP steps.
- Each fast-tracked quote appears in a Finance review list with a due date 10 business days after quarter-end, and Finance can record Accepted or Queried with a comment.
- A report shows, per quarter, every fast-tracked quote with its discount, amount, CRO approval date and Finance review outcome.

### T13: The marketing enrichment feed keeps undoing reps' corrections
**Request:** Reps correct a contact's job title or phone when they learn it on a call, and the next weekly enrichment file from marketing puts the old value back. Grace Lee's title has been reset twice after a rep fixed it. When the feed disagrees with something a rep entered, a person should decide; the feed shouldn't silently win, and it shouldn't be thrown away either.

**Acceptance criteria:**
- Set a contact's title by hand, then load an enrichment row for the same contact with a different title. The rep's value stays, and the disagreement is listed for a person to resolve, showing both values and where each came from.
- Resolving it either way records who decided and when, and the contact shows the chosen value.
- An enrichment row that agrees with the stored value, or fills a field nobody has entered by hand, loads normally.
