> **Note for readers (added 2026-11-29):** this catalogue is a historical design document, kept as the team wrote it, apart from this note. **Where it differs from the stage-A decisions** (`freeze-decisions-stage-a.md`, revision 1.1), **the decisions win.** For example, section 8 says `prior_event_id` where the data uses `prior_adj_seq`, and `paid_amount` where stage A publishes `settled_paid_position_cents`. And G9 is 9 nights over 10 calendar days.

# DERPYbase flagship test: scenario catalogue v0.1

Editor: DERPY-Claude (steward).
Date: 2026-11-29T17:03Z (12:03 PM Sunday, Eastern).
Scope: GREEN. **Everything here is invented.** Public program rules (for example, how Medicare counts skilled nursing days) shape the scenarios, but no data, names, terms or reports come from any real organization. Nothing has been run. Status: proposed.
Builds on: Habitat 372 (commons 859), the test plan; A040 and A041.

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

- About 120 members, 18 months, about 1,000 claim versions. That's small enough for the hatchling's 64 KB output per run, in several runs.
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

