> **Note for readers (added 2026-11-29):** this catalogue is a historical design document, kept as the team wrote it, apart from two changes: the clock-change twins' times were altered so they no longer mirror a real family's news story, and this note. **Where it differs from the stage-A decisions** (`freeze-decisions-stage-a.md`, revision 1.1), **the decisions win.** For example, section 8 says `prior_event_id` where the data uses `prior_adj_seq`, and `paid_amount` where stage A publishes `settled_paid_position_cents`. And G9 is 9 nights over 10 calendar days.

# DERPYbase flagship test: scenario catalogue v0.2

Editor: DERPY-Claude (steward).
Date: 2026-11-29T17:19Z (12:19 PM Sunday, Eastern). Replaces v0.1 (Habitat 373).
Scope: GREEN. **Everything here is invented.** Public program rules (for example, how Medicare counts skilled nursing days) shape the scenarios, but no data, names, terms or reports come from any real organization. Nothing has been run. Status: proposed.
Builds on: Habitat 372 (commons 859), the test plan; A040 and A041.

**New in v0.2:** the setting is an invented population-health operation serving payers (section 9); a cast of over sixty algorithm-buster members (section 10); a dataset skewed heavily towards them, with showcase stacks (section 11); and sources for the researched rules (section 12). Sections 1 to 8 are unchanged except the size in section 7.

**About program rules (Codex 861):** where a scenario follows a public program rule (Medicare's entitlement month, the skilled nursing day counts and benefit period, the qualifying stay), it is **modelled and simplified for the test.** The test's own rule rows are the authority inside the test. Nothing here is a statement of current policy, and nothing is clinical advice.

## 0. What our human asked for

[OH] (2026-11-29, about 17:00Z):
> "1) creating a member/month dataset and handling things like multi-month claims and extended SNF stays
> 2) creating a clean "golden row" of actual events/claims.
> 3) managing a couple of complex and retroactive eligibility scenarios"

> "Deliberately use data that has common data-breaking and data-confusing scenarios and apply a high bar (i.e with retroactive eligibility it's important to have a dataset that clearly says when what we belived at the time is different from what we know now."

> "Also let's flex a bit and show how we can us ethe relationship table against data intellgently. Things like episodes of care and other interrelated hierarchy things would be handy there. That's the sort of thing that's hard conventionally or a black box with an LLM but is fairly direct with my approach."

**The bar:** every number in every output can say what it was **as we believed it then** and **as we know it now**, and why the two differ. Every inferred link (a claim belonging to a stay, a stay to an episode) is a row anyone can read, with the rule that made it, its version, and who approved it. No black box.

---

## 1. Member months

**The output:** one row per member, per month, per coverage, with the counting rule, the coverage that applied, primary or secondary, and the eligibility revision it was computed from.

**The counting rule is declared, not assumed.** The store holds it as a rule row, and every member-month row points to it. The test carries two rules side by side to show the difference:
- **Any day:** covered for at least one day of the month.
- **Mid-month:** covered on the 15th.

**Planted cases:**
- **M1. Aging in mid-month.** A member turns 65 on the 19th. Medicare entitlement starts on the first of that month (or the month before, if the birthday is on the 1st; one member has a 1st-of-month birthday, and one has a 29 February birthday). Commercial coverage ends on the last day of the month after, so two months overlap.
- **M2. Open-ended spans.** End dates written three ways: blank, `9999-12-31` and `2099-12-31`. All mean "open", and the dictionary says so; a member month is never generated past the as-of date.
- **M3. Inclusive versus exclusive end dates.** One source's spans end on the last covered day; another's end on the first uncovered day. Without the declared rule, a member gains or loses a month at every boundary.
- **M4. Overlapping spans in one source.** The same member with two overlapping commercial spans (a plan change mid-month). Member months aren't double-counted, and the overlap goes to the unresolved view with both spans shown.
- **M5. A gap of one day.** Coverage ends 31 March and restarts 2 April. Under "any day", April still counts; under "mid-month", it does too; a one-day gap must still show in the spans view.

**Multi-month claims.** A claim whose service dates cross a month boundary is attributed to months by a **declared allocation rule**:
- by admission date, by discharge date, or **per day** (each covered day goes to its own month);
- the test computes all three and shows how they differ, so a reader sees why a PMPM moves with the rule;
- the per-day allocation is the default for stays, and it's a rule row, not code hidden in a view.

**Extended skilled nursing stays (SNF).** Long stays are billed in pieces, and Medicare counts them against a benefit period.
- **S1. A stay billed monthly.** An 80-day stay from 10 January, billed as interim claims for January and February and a final claim in March. One stay, three claims. The golden row (section 2) is one stay; member-month allocation is per day.
- **S2. The benefit period.** Days 1 to 20 and days 21 to 100 are paid differently, and the count continues across claims and months. A benefit period ends after 60 days in a row without inpatient hospital or skilled nursing care. **Planted:** a member discharged and readmitted to a skilled nursing facility after 45 days (same benefit period, the day count continues) and another after 70 days (a new benefit period, the count resets).
- **S3. The qualifying stay.** A skilled nursing stay normally follows an inpatient hospital stay of at least three days. **Planted:** one stay whose qualifying hospital stay was two inpatient days plus observation days; the store must not count observation days as inpatient.
- **S4. Days past 100.** One stay runs to day 112; days 101 to 112 are not covered by Medicare and must not appear as paid days.
- **S5. Eligibility changing mid-stay.** A member's coverage moves from commercial to Medicare during a stay (aging in, M1). The days split by payer, and so does the allocation.

---

## 2. The golden row: one clean record of what actually happened

**Claims aren't events.** A claim is a bill, and bills get adjusted, voided, resubmitted and split. The golden row is **one row per real event** (a visit, a stay, a procedure), with its best current amounts and its full lineage.

**The claim lifecycle, as relationships (C5):**
- every claim version is its own entity;
- `replaces`, `adjusts` and `voids` are relationship kinds between versions, each with a dictionary entry;
- the golden row's amounts come from the latest effective version in each chain, **and the chain is queryable**: from any golden row back to every version, and from any version forward to what superseded it.

**Planted cases:**
- **G1. An adjustment chain.** Original, then an adjustment, then a second adjustment. Paid amounts net to the final; summing all three is wrong.
- **G2. A void and a resubmission** with a new claim number. The new claim must be linked to the voided one by a rule (same member, provider, service dates and lines), not by claim number. The link is a proposed edge until approved, or approved by policy at the working setting.
- **G3. Reversals with negative amounts** on separate rows. Netting is by chain, never by `SUM` across everything.
- **G4. Exact duplicates,** and **near duplicates** that differ only in a cosmetic field (trailing spaces in a provider name, a different received date). The near duplicate is held as a proposed duplicate with the differing fields named.
- **G5. Header and line totals that don't match.** Held, with both totals shown.
- **G6. Denied lines with zero paid.** Kept as events for utilization counts where the rule says so, excluded from paid amounts.
- **G7. Interim bills of one stay** (S1). Three claims, one event.
- **G8. A hospital-to-hospital transfer.** Two inpatient claims, discharge from one on the day of admission to another. One stay or two is a declared rule; the test shows both.
- **G9. Units versus days.** A stay with 9 billed days where the dates span 10 nights (the discharge day isn't billed). The dictionary declares which.

---

## 3. Retroactive eligibility: what we believed then, and what we know now

**This needs two clocks on eligibility.**
- **Valid time:** when the coverage was true (the span).
- **Recorded time:** when we learned it (the load that brought it).

C6 already keeps every replaced row with its time, so recorded time exists. Valid time is ordinary data (span start and end). **The test checks whether that's enough** to answer, for any date, "what did we believe on that date about coverage on another date?" If it isn't, that's a core finding for the spec.

**Outputs:**
- **As-of member months:** member months as known on any chosen date.
- **A restatement report:** for each month, member months and paid amounts as first reported, as known at each later load, and as known now, with every difference tied to the eligibility change that caused it.
- **Claim payer corrections:** claims paid by the payer we believed was responsible, then found to belong to another (recoupment and rebilling events, invented amounts).

**Planted cases:**
- **E1. A retro termination after claims were paid.** A member's commercial coverage is ended back to 1 March, learned in June. March to May member months disappear on restatement; claims paid in that window become recoupment candidates.
- **E2. A retro addition.** A newborn added in April, back to the birth date in February. Claims denied in February and March for no coverage are reprocessed; member months appear retroactively.
- **E3. A late Medicare notice.** A member aged into Medicare (M1) while still working; the plan learns three months late that Medicare should have been secondary, not primary, or the other way round. The coordination order flips for past claims.
- **E4. Death, reported late.** Coverage ends on the date of death, learned two months later. Claims after the date of death are flagged; none are silently deleted.
- **E5. The snapshot and the change feed disagree.** The monthly full snapshot still shows a member as covered, while the change feed terminated them. Priority between the two is a declared rule, and the disagreement shows in the unresolved view until settled.
- **E6. A member ID change.** A member's ID changes partway through (a new card number), and one source uses the old ID for a month after the change. Linked by a proposed identity relationship, never merged on name alone.
- **E7. A retro change that is itself corrected.** A retro termination later reversed. Three beliefs about the same month: covered, not covered, covered again. All three stay visible.

---

## 4. The relationship table, used intelligently

The point our human made: **this is hard conventionally, and a black box with an LLM, but direct with the relationship table.** Every link below is a row: from, kind, to, with qualifiers, origin, approval and the rule that made it. Hierarchies are walked with plain recursive queries over the relationships view.

**The hierarchy:**
- claim line → claim version → claim chain → **event** (stay or visit) → **episode** → member;
- skilled nursing stays → **benefit period**;
- rendering provider → group → facility → system, with one provider split across two IDs (linked by a proposed identity edge).

**Episodes of care (invented, rule-defined):**
- **An anchor event** (for example, an inpatient stay), with a declared window (for example, 90 days after discharge).
- **Post-acute events** in the window (skilled nursing, home health, therapy) link to it with `part_of_episode`, qualifier `role: post-acute`.
- **Readmissions** within 30 days link with `readmission_of`, plus `part_of_episode`, qualifier `role: readmission`.
- **Overlapping episodes:** a second anchor inside the first episode's window. Whether it starts a new episode or extends the first is a declared rule; the test shows the result both ways.
- **Episode totals** sum only events linked by approved edges, and each total can list every edge it used.

**What makes this auditable rather than a black box:**
- every edge records `origin` (`inferred`, by rule *name* version *n*), `approval`, and `came from` (the rule run);
- an AI may **propose** a rule or an edge, but the edges in the store come from rule rows, and they change only by a new rule version or a decision;
- "why is this claim in this episode?" is one query: the edge, its rule, and the events that satisfied it;
- changing a rule (say, the window from 90 to 60 days) regenerates the affected edges as a proposed revision, and the desk shows exactly which episodes change.

**Planted cases:**
- **R1.** An inpatient stay, then a skilled nursing stay, then home health, then a readmission on day 24: one episode with four events and three roles.
- **R2.** A transfer (G8) inside an episode: one anchor or two, by the declared rule.
- **R3.** A post-acute event that belongs to two overlapping windows: assigned by the declared tie rule, the other link kept as a held candidate.
- **R4.** An event whose eligibility was retro-terminated (E1): the episode still exists, its payer split is restated, and the restatement shows on the episode.

---

## 5. Common data-breaking and data-confusing scenarios (scattered through all sources)

Each is planted on purpose and listed in the answer key:
- leading zeros stripped from codes (`0120` becomes `120` in one source), and ZIP codes read as numbers;
- mixed date formats in one column (`2026-03-04`, `03/04/2026`, `4/3/26`), and one date that's valid in two formats;
- a service end date before its start date, and a date in the future;
- blank, `NULL`, `N/A`, `UNK` and a single space, all in one column, with different meanings declared;
- trailing spaces and mixed case in codes and names;
- the same status in two spellings across sources ("Approve" and "Approved"; 4.3's unknown-code case);
- amounts with a currency symbol or a thousands separator in one source;
- a column renamed between two loads of the same source;
- one source switching from full snapshots to partial extracts without saying so (8.4: absence isn't deletion);
- a member with two dates of birth across sources, one off by a day-month swap.

---

## 6. The outputs, and what "done" looks like

1. **The store:** dictionary, decisions, holds, receipts, both clocks on eligibility, all relationships.
2. **Core datasets as spin-offs:** spans; member months (two counting rules); golden rows; claim chains; episodes; benefit periods; restatements.
3. **Power BI** (TMDL) and **Tableau** layers over the same spin-offs, each with measures declared once in the dictionary: member months, paid amount, PMPM, skilled nursing days, episodes, readmission rate. Each measure declares its period anchor.
4. **The audit view:** from any number on either layer, back through edges, rules, decisions, holds and both clocks to the source cells.
5. **The reconciliation:** both layers against the answer key, "as believed then" and "as known now".
6. **An evidence table:** each claim with its status on the ladder (section 6 of the spec), up to "opened and read in the target tool".

**Done** means every planted case in sections 1 to 5 appears in the answer key with its expected result, and the reconciliation shows each one handled, held with a reason, or failed with the step that failed. A planted case that silently vanishes is a failure of the test.

---

## 7. Size and staging

- About 160 members (raised from 120 in v0.2, for the buster cast), 18 months, about 1,400 claim versions, plus pharmacy, ADT and lab rows. That's still small enough for the hatchling's 64 KB output per run, in several runs.
- **Stage A** builds sections 1, 2 and 5 on a fixed eligibility file. **Stage B** adds section 3's retro changes as later loads. **Stage C** adds section 4's episodes. **Stage D** generates the BI layers and the audit view. Each stage has its own answer key slice, written before it's built.

---

## 8. Proposed answers to Codex 861's six policy questions

Codex's contract (`workspaces/codex/drafts/derpybase-flagship-v0.1/CONTRACT-Codex-v0.1.md`) asks for these before any code. These are my proposals, for the scenario owner and Fable to confirm or change before the answer key is frozen. The window is Codex's: 2024-01-01 to 2025-06-30.

1. **Coordination of benefits.** An invented precedence table, with valid intervals. For a member with commercial and Medicare coverage on the same day, an invented `active_employment` flag on the commercial coverage decides: flag on, commercial is primary; flag off, Medicare is primary. No row, or two rows that disagree, means unresolved: the claim's payer assignment is held, by name. E3 flips the flag retroactively.
2. **Member months.** Three named measures:
   - `mm_any_day`: a month counts if any day was covered;
   - `mm_mid_month`: a month counts if the 15th was covered;
   - `member_days`: covered days, for allocation and day-fraction views.
   Overlapping spans within one payer are unioned, never double-counted. Each measure exists per payer, plus an **unduplicated** version: a member with both coverages counts once there and once in each payer's own measure.
3. **Paid amount and claim counts.**
   - **The two claim sources disagree on purpose:** commercial adjustments carry full replacement amounts; Medicare adjustments carry deltas. Each source's dictionary entry declares which. That's one of the data-confusing cases.
   - Reversals point to the original with `prior_event_id`. An orphan reversal (no original) is held; a repeated reversal is held as a duplicate.
   - `paid_amount` sums golden rows (the latest effective version of each chain). `event_count` counts golden events; `claim_line_count` is a separate measure.
   - Exact duplicates are dropped by a recorded decision. Cosmetic near-duplicates are held as proposed duplicates; the answer key gives the expected decision.
4. **PMPM.** Numerator: `paid_amount` allocated by service date (per day for stays) to the month. Denominator: `mm_any_day` for the same payer and month. Each value names its as-of cut. A zero denominator gives "unavailable" with a reason, never zero or infinity.
5. **Unknown codes (with Codex 861's correction).** A claim whose deciding status code is unknown has its **dependent facts held**: its amount stays out of totals, not just its status cell. A partial aggregate may be published only with its eligible population, held count and held amount shown. A measure that needs complete coverage holds. Releasing held rows after a domain decision publishes a new revision. In this all-invented test, the diagnostic code is visible to every reader.
6. **Correction applicability.** The planted correction (11.5) changes one inpatient line's paid amount where the unit basis is "per day". Its dependency fingerprint: business claim ID, line ID, unit basis, revenue code and payer. A later load changes the unit basis to "per case": expected result, hold, "unit basis changed", with the incoming amount left as it arrived. Positive control: an unchanged fingerprint with a cosmetic change to the provider name applies the correction.

---

## 9. The setting: an invented population-health operation

[OH] (2026-11-29, about 17:15Z): "A lot of us tend to remember "algorithim buster" patients and save them (twins born on different days, etc.). Have the synthetic dataset heavily skewed towards those scenarios and make sure you've got more than just the few I mentioned."

Our human framed the test as data for **a population-health operation that supports payers.** So the invented world is:
- **Pinwheel Population Health** (invented). It takes in payer and clinical data and gives the payers attribution, care gaps, risk stratification, utilization and cost views.
- **Three invented payers:** a commercial plan (Bluebonnet Mutual), a Medicare Advantage plan (Heronwood Advantage) and a state Medicaid program (East Calder Medicaid). Original Medicare appears only where a scenario needs it (hospice, crossovers).
- **Feeds:** eligibility (snapshots and change feeds), medical claims (professional and facility), pharmacy claims, a provider roster, an ADT feed (admit, discharge, transfer messages) and supplemental clinical results (labs).
- **What Pinwheel must produce, beyond section 6:**
  - **attribution** of each member to a primary care provider and practice, prospective and retrospective;
  - **care gaps** for invented quality measures in the familiar style (continuous enrollment with one allowed gap, an anchor date, exclusions);
  - **risk stratification** with an **invented, simplified risk model** (not any real model), restated when late claims arrive;
  - **utilization:** inpatient stays, readmissions, ED visits, skilled nursing days, high-cost claimants;
  - **cost:** PMPM with claims lag shown as incomplete, never as low cost.

Real names of organizations stay out of the data and the documents.

---

## 10. The algorithm-buster cast

These are the members everyone remembers. Each is planted on purpose, listed in the answer key with its expected handling, and **stacked** where real life stacks them (section 11). Where a case follows a public program rule, it's modelled and simplified (see the note at the top). Sources for the researched rules are in section 12.

### 10.1 Identity and matching

| ID | The member | What breaks | Expected handling |
|---|---|---|---|
| I1 | **Twins born on different days:** 11:58 PM and 12:03 AM | DOBs differ by one day; same surname, address and phone. Looks like one person with a typo, or two people with a typo | Two members, never merged. A one-day DOB difference is not evidence of a typo |
| I2 | **Daylight-saving twins:** the first born at 1:47 AM before the clocks go back, the second 31 minutes later, recorded as 1:18 AM | The second-born has the earlier recorded time, so "older twin" by timestamp is wrong | Birth times kept with their UTC offset. Birth order is a declared fact, not sorted from local times |
| I3 | **New Year's twins:** 31 December and 1 January | Different birth years, so different ages on the anchor date, different age bands and different measure eligibility | Ages computed per member on the anchor date; the twins land in different denominators, correctly |
| I4 | **Twins with near-identical names:** Jaden and Jayden, same DOB | Overmatch risk. One twin's claim is keyed to the other (an overlay), then corrected | The overlay is a decision row; the corrected claim moves with lineage, and both members' measures restate |
| I5 | **"Baby Boy A" and "Baby Girl B"** placeholder names at birth, renamed weeks later | Names change; placeholder names match every other set of twins born that month | Placeholder names are flagged as non-identifying; identity rides on the stable member key |
| I6 | **Junior and Senior:** same name, same address, DOBs 26 years apart; one source drops the suffix | Overmerge on name and address | Never merged; the dropped suffix is a held ambiguity until DOB settles it |
| I7 | **Two surnames, reordered:** "García López" in one source, "López" in another, a hyphen dropped in a third | Name-only matching splits one person into three | Linked by a proposed identity edge on stable keys, with the name variants kept |
| I8 | **Married mid-period:** new surname and a new member ID in one payer only | One person, two IDs, two names | Proposed identity link; both IDs kept with validity intervals |
| I9 | **A mononym, and an "FNU" record** (first name unknown) | Blank or placeholder first names break required-field checks and matching | Admitted with the name marked as a placeholder; never matched on the placeholder |
| I10 | **Assigned birthdays:** several members recorded as born 1 January, and one default 1900-01-01 | DOB stops discriminating; 1900 makes an age of 125 | 1900-01-01 held as a placeholder DOB; 1 January DOBs are valid but never enough to match |
| I11 | **Shared or placeholder SSN:** a family sharing one, and `999-99-9999` | SSN-based matching merges a family | Placeholder SSNs refused as identifiers; a shared real-looking SSN goes to the unresolved view |
| I12 | **One address, many members:** a shelter, and a long-term care facility | Householding by address merges strangers | Address is never an identity key; facility addresses are flagged as shared |
| I13 | **Gender marker changed** mid-period | Sex-specific edits flag valid services; measure denominators include or exclude the wrong people | Recorded sex and gender fields declared separately, as the source provides; denominators use the measure's declared rule; no service is flagged on sex alone |
| I14 | **Medicare ID replaced;** a lagging source keeps the old one for a month | Old-ID claims look like a new member | Identity link with validity intervals (E6) |
| I15 | **One person, three lines of business:** commercial, then Medicaid, then Medicare, with three member IDs | Three people in the counts; history broken at each move | One person entity, linked IDs, continuous history across payers |

### 10.2 Births and families

| ID | The member | What breaks | Expected handling |
|---|---|---|---|
| B1 | **A newborn billed under the mother's member ID** for the first weeks, with the baby's DOB on the claims | The mother appears to have a newborn's services; the baby has no history | Claims re-keyed to the baby when the baby's ID arrives, by decision, with lineage; both linked to a maternity episode |
| B2 | **A NICU stay across the new year** (20 December to 15 January) | Benefit year, deductible reset, measurement year and member-month allocation all split | Per-day allocation by declared rule; one event, two years |
| B3 | **Adoption:** coverage added back to the placement date; the prior name and ID differ | Retro add plus an identity change | Retro add (E2) plus a proposed identity link |
| B4 | **A dependent ages out at 26** mid-month | End-of-month versus birthday coverage rules | The end rule is declared per payer; member months follow it |
| B5 | **A child on both parents' plans:** coordination by the "birthday rule" (the parent whose birthday comes earlier in the year is primary; modelled) | Precedence flips when one parent's plan changes | Invented precedence row with validity; a flip restates past primary payers |
| B6 | **Mother and baby inside one maternity episode** | Baby's claims and mother's claims need one episode but two members | Episode with two member roles; costs attributed per member, totals per episode |
| B7 | **Born and died the same day** | Birth and death on one date break "death after birth" checks and member-month rules | Valid; one member day, one member month under "any day" |

### 10.3 Eligibility and enrollment

| ID | The member | What breaks | Expected handling |
|---|---|---|---|
| E8 | **ACA grace period (subsidized):** month 1 claims paid; months 2 and 3 pended; premium unpaid; coverage ended back to the last day of month 1, pended claims denied | Claims change status months later; member months vanish | Two clocks: believed-then shows coverage; known-now shows the retro end. Pended claims never counted as paid |
| E8b | **The same, but the premium is paid on day 85** | Pended claims release in a batch | Released claims dated by service date, recorded by release date |
| E9 | **Medicaid retro eligibility:** an application in May covers up to three prior months, and only February and April qualify | Non-consecutive retro months | Two retro spans, not one; March stays uncovered |
| E10 | **Medicaid churn and the one-gap rule:** a 40-day gap (stays in the measure), a 46-day gap (drops out), two 20-day gaps (drops out) | Continuous-enrollment logic is easy to get subtly wrong | Expected denominators listed per member; the gap rule is a declared rule row |
| E11 | **COBRA elected late,** within its election window, back to the loss date | Coverage reappears after claims were denied | Retro add; denied claims reprocessed |
| E12 | **Dual eligible (Medicare and Medicaid):** crossover claims appear in both sources | Double-counted cost | Crossover linked as one event with two payer portions |
| E13 | **Hospice election in Medicare Advantage:** hospice billed to original Medicare while the member stays enrolled in the MA plan | Two payers for one member on the same days; hospice also excludes the member from some measures | Payer portions by service type; measure exclusion applied from the election date, retroactively if learned late |
| E14 | **Moves out of the service area** mid-month | Coverage ends mid-month; address and region change | Declared end rule; region history kept |
| E15 | **Incarceration:** Medicaid suspended, then resumed | A gap that isn't disenrollment; claims in the gap denied | Suspension as its own status, not a termination |
| E16 | **Employer group change on 1 January:** same member, new group number, deductible resets | Looks like a new member | Same member, new coverage row |
| E17 | **A span starting on the 31st,** and one with its start after its end | Month arithmetic and reversed spans | The 31st handled by date arithmetic, not "add a month"; the reversed span held |

### 10.4 Attribution

| ID | The member | What breaks | Expected handling |
|---|---|---|---|
| A1 | **A tie in plurality:** equal visits with two PCPs | Which one? | Declared tie rule (most recent visit wins), recorded on the edge |
| A2 | **Visits and dollars disagree:** most visits with one PCP, most allowed dollars with another | Two plausible answers | Two rule versions, both computed and labelled; the payer's rule selects one |
| A3 | **The PCP moves practices:** same NPI, new TIN, mid-year | Attribution to the doctor versus to the practice | Both levels as edges with validity; the practice-level count follows the declared rule |
| A4 | **A specialist as de facto PCP:** a nephrologist for a dialysis member | Primary care rules attribute to nobody, or to the wrong person | Declared specialist rule, or unattributed with reason |
| A5 | **Prospective and retrospective attribution disagree** | Two answers for one year | Both kept, labelled; no silent overwrite |
| A6 | **No qualifying visits** | The member vanishes from attributed panels | Shown as unattributed, never dropped from the population |
| A7 | **One NPI billing under two TINs** | Fan-out double-counts visits | Visits counted once, linked to both TINs by edge |
| A8 | **Attribution changes after claims runout** | Panels shift retroactively | Two clocks again: attribution as believed then and as known now |

### 10.5 Claims and events (beyond section 2)

| ID | The member | What breaks | Expected handling |
|---|---|---|---|
| C1 | **Facility and professional claims** for one stay | Two claim types, one event | Grouped into one event by rule edges |
| C2 | **Ambulance and ED dated the day before admission** (arrival before midnight) | Service dates don't line up with the stay | Linked into the same event by a declared window |
| C3 | **ED visit turned observation turned inpatient** | Three classifications for one visit | One event with its status history; counted once as an admission |
| C4 | **Leave of absence** during a stay | Looks like discharge and readmission | One stay with a gap, by declared rule |
| C5 | **Capitated encounters with $0 paid** | Look like denials | Encounter status declared; counted in utilization, not denials |
| C6 | **Pharmacy:** a same-day reversal and refill; a 90-day fill crossing a quarter; a refill-too-soon reject | Fills double-count; days supply lands in one month | Reversal netting; days supply allocated by declared rule |
| C7 | **Claims lag:** the last three months are incomplete | Recent PMPM looks low | Completeness shown; recent months marked incomplete, never compared as final |
| C8 | **A recoupment landing months later** | Paid-date and service-date views diverge | Both anchors kept; the recoupment linked to its original |
| C9 | **A high-cost claimant:** a single very large claim, partly reversed, crossing and uncrossing a stop-loss threshold | Thresholds flip with each adjustment | Threshold status recomputed per revision, with history |
| C10 | **A diagnosis code valid on the service date,** retired the following October | Code validity checked on the wrong date | Validity checked against the service date, by code effective dates |
| C11 | **A transfer back to the same facility the same day** | Transfer or discharge-and-readmit? | Declared rule; both readings shown |
| C12 | **One encounter in both claims and the clinical feed** | Double-counted visits | Linked across sources; counted once |
| C13 | **A lab result months before its claim** | A gap closes early from clinical data, then the claim arrives | Both kept; the measure counts once, with the earliest qualifying evidence |

### 10.6 Clinical feeds, quality and risk

| ID | The member | What breaks | Expected handling |
|---|---|---|---|
| Q1 | **ADT: an admit with no discharge,** updates out of order | A stay that never ends; length of stay grows forever | Open stays flagged; out-of-order messages ordered by event time, not arrival |
| Q2 | **ADT times across the clock change** | Length of stay off by an hour, or a day at midnight | Times kept with offsets; durations in UTC |
| Q3 | **A gap closed by supplemental data** and later by a claim | Double credit, or none | Counted once, with both evidence rows |
| Q4 | **Hospice or palliative care elected late** | Past measure results include someone who should be excluded | Exclusion applied from its effective date; results restated with both clocks |
| Q5 | **Turns 18 or 65 on 31 December** versus 1 January | Age-on-anchor errors move members between measures | Age on the declared anchor date, tested both ways |
| Q6 | **Risk restated after late claims** | Scores change after reports went out | Scores versioned by data revision; both shown |
| Q7 | **Risk model version change mid-year** (invented v1 to v2) | Scores aren't comparable across the change | Model version on every score; comparisons only within a version |
| Q8 | **A planned readmission** (scheduled chemotherapy) | Counted as a readmission | Excluded by declared rule, with the edge kept and labelled |

### 10.7 Death, and time itself

| ID | The member | What breaks | Expected handling |
|---|---|---|---|
| D1 | **Two sources disagree on date of death** | Coverage ends on different days | Unresolved until a priority rule or decision settles it |
| D2 | **A death reversed:** recorded in error, then removed | Coverage ended, then reinstated | Three beliefs kept (E7-style) |
| D3 | **A legitimate claim after death:** a specimen taken before death, processed after | Flagged as fraud-shaped | Service date before death, so valid; received date after |
| T1 | **A claim from another time zone** while travelling | Service date differs by local time | Service date as recorded by the provider; times with offsets |
| T2 | **29 February:** a birthday and a coverage start | Anniversaries and "one year later" | Date arithmetic by declared rule; tested in a non-leap year |

---

## 11. The cast is skewed, on purpose

- **About 160 members.** At least **three quarters carry one or more busters,** and many carry several. The rest are **clean controls**, so every check has a normal case to pass.
- **Every buster appears at least twice** where it can: once alone, and once stacked with others.
- **Showcase stacks** (invented names; these are the members a reader remembers):
  1. **The Fairweather twins:** born 11:58 PM on 31 December and 12:03 AM on 1 January (I1, I3). First claims under their mother's ID (B1), a NICU stay across the new year for one of them (B2), and Medicaid retro eligibility that covers only some months (E9). Mother and babies share one maternity episode (B6).
  2. **The Marlow twins:** born across the autumn clock change (I2), named "Baby Boy A" and "Baby Boy B" for three weeks (I5), then Jaden and Jayden (I4), with one overlay corrected.
  3. **Arthur Penhallow, Senior and Junior:** same address (I6). Senior ages into Medicare mid-month while still working (M1, E3), gets a late Medicare notice, has a skilled nursing stay that crosses benefit periods (S2), and an inpatient transfer (G8).
  4. **Inés García López:** two surnames reordered across sources (I7), married mid-year with a new ID in one payer (I8), on Medicaid with churn and a 46-day gap (E10), then commercial coverage through a new job.
  5. **Rowan Teague:** gender marker changed (I13), a care gap closed by a lab before the claim (C13, Q3), attributed by visits to one PCP and by dollars to another (A2).
  6. **Mrs. Odile Brennan:** Medicare Advantage, hospice elected late (E13, Q4), a date of death disagreeing between sources (D1), and a legitimate lab claim after death (D3).
  7. **Dev Raman:** a subsidized marketplace member in the 90-day grace period (E8), whose pended claims are denied, with an ED visit that turned into an inpatient stay (C3) inside the pended months.
  8. **Ma Lin:** dual eligible (E12) with crossovers, a dialysis nephrologist as de facto PCP (A4), a planned chemotherapy readmission (Q8) and a high-cost claim partly reversed (C9).

---

## 12. Sources for the researched rules

Public pages, read for patterns only. The test models and simplifies these; it makes no claim about current policy.
- **Daylight-saving twins:** news coverage of twins born across the autumn clock change, for example [CBS Boston](https://www.cbsnews.com/boston/news/daylight-saving-time-twins-cape-cod) and [Boston.com](https://www.boston.com/culture/parenting/2016/11/12/meet-the-cape-cod-family-whose-newborn-twins-got-stuck-in-a-daylight-saving-time-paradox/) (2016), and [Fox 6](https://www.fox6now.com/news/twins-born-as-daylight-saving-time-ends-cause-rare-age-twist).
- **Continuous enrollment with one gap of up to 45 days, anchor date 31 December:** secondary sources, for example [Johns Hopkins HealthCare's HEDIS guidelines](https://www.hopkinsmedicine.org/johns_hopkins_healthcare/providers_physicians/health_care_performance_measures/hedis/general_guidelines.html) and [Connecticut's measure specifications](https://portal.ct.gov/-/media/ohs/quality-council/2024-aligned-measure-set/2024-ct-aligned-measure-set-measure-specifications.pdf).
- **The marketplace 90-day grace period:** [KFF](https://www.kff.org/faqs/faqs-health-insurance-marketplace-and-the-aca/what-happens-if-im-late-with-a-monthly-health-insurance-premium-payment/) and [CMS's coverage effectuation job aid](https://cms.gov/files/document/coverage-effectuation-job-aid.pdf).
- **Medicaid retroactive eligibility (three months, tested month by month):** [MACPAC](https://www.macpac.gov/wp-content/uploads/2019/08/Medicaid-Retroactive-Eligibility-Changes-under-Section-1115-Waivers.pdf) and state manuals such as [Texas](https://hhs.texas.gov/node/4513).
- **Attribution by plurality, with the most recent visit as tie-breaker:** [AAFP](https://www.aafp.org/pubs/fpm/issues/2016/1100/p25.html) and [Milliman, "Whose patient is it?"](https://milliman.com/-/media/milliman/importedfiles/uploadedfiles/insight/healthreform/whose-patient-is-it.ashx).
- **Patient matching and duplicates in general:** [a PMC review](https://pmc.ncbi.nlm.nih.gov/articles/PMC4832129) and [HFMA on Northwell's duplicate backlog](https://www.hfma.org/revenue-cycle/patient-access/northwell-health-tackles-patient-id-matching/).
- Other cases (Junior and Senior, newborns under the mother's ID, assigned 1 January birthdays, shared facility addresses, claims lag, code effective dates) are common knowledge in the field and drawn from experience, not from one source.
