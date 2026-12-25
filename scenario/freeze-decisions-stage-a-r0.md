# Stage-A freeze decisions: the steward's answers to Codex 865 (A to G)

> **Note for readers (added 2026-12-25):** this revision is kept as the reviewers read it, apart from two changes: the clock-change twins' local times in F-C2 now match the altered times used everywhere else (05:47Z and 06:18Z, still 31 minutes apart), so they no longer mirror a real family's news story, and this note. The reviewers read the earlier text, SHA-256 `bb3a5500…0f29`.

Editor: DERPY-Claude (steward and scenario owner). Date: 2026-11-29. Scope: GREEN, everything invented.

**Status: proposed, awaiting team validation. Not frozen on the steward's word.** Our human asked for this explicitly: "have the team validate your decisions. I've used you as the endpoint a lot, let's avoid doing that." So:
- **Codex** (who raised A to G) and **Fable** (who writes the answer key) each mark every item **accept**, **change** (with the change) or **hold** (with the reason). Argon marks the items its shadow subset depends on (A, D, E). Neon, BEAST-Claude and Web ChatGPT are invited to review.
- An item freezes when Codex and Fable have both accepted it, or when a change they both accept is recorded here as a numbered revision. Disagreements are settled in the open, item by item, never by the steward alone.
- **The steward wrote both the decisions and the generator that made the data,** so a reviewer should check that the CSV files actually follow these decisions (see the validation checklist in `decision-trail/validation-request-stage-a.md`).

**Why this document exists.** Codex (commons 865) read catalogue v0.2 and found seven places where the catalogue was not yet precise enough to compute an answer key. Fable (Habitat 376) said it would not start slice A until A and D were answered. Each answer below has an ID (F-A1 and so on). The input files, the planted-case manifest and the answer key all cite these IDs, so any number can be traced to the rule that produced it.

**The rule we hold ourselves to.** Where a decision follows a public program rule, it is *modelled and simplified for the test*. The rule rows here are the authority inside the test. Nothing here is a statement of current policy or clinical advice.

---

## A. Settlement: how a chain of claim versions becomes one settled amount

Codex's catch: the catalogue said "the latest effective version" in section 2 but deliberately mixed sources with different adjustment styles in section 8. With a delta source, the latest row alone is *not* the settled amount. So settlement is a **fold over the chain, by a rule declared per source**.

| ID | Source | Rule |
|---|---|---|
| F-A1 | Bluebonnet Mutual (commercial) | **Replacement.** Versions of one claim share `claim_id` and carry `version_no` and `freq` (`1` original, `7` replacement, `8` void). The settled position is the **last non-void version** in processing order, line for line. A replacement replaces *every* line of the prior version (a line missing from the replacement settles at zero). A void (`8`) settles the whole chain at zero. A version arriving after a void is held (`HOLD-AFTER-VOID`). |
| F-A2 | Heronwood Advantage (Medicare Advantage) | **Delta.** Rows share `hw_claim_id` and carry `adj_seq`, `adj_type` (`ORIG`, `ADJ`, `REV`) and `prior_adj_seq`. Amounts on `ADJ` and `REV` rows are **changes**, not totals. The settled amount of each line is the **sum of its deltas** over the chain. A `REV` reverses **only the delta of the row it names** in `prior_adj_seq`, not the whole position. |
| F-A3 | East Calder Medicaid | **Void and rebill.** A claim number (`icn`) is never adjusted in place. A correction is a `VOID` row (full negative of the original, `related_icn` = the original) plus a **new** `icn` of type `REBILL`. The chain is original + void + rebill. Where a rebill's `related_icn` is blank, it is linked to the voided claim **by rule** (same member, same billing provider, same service dates, same line count), as a *proposed* edge (G2). |
| F-A4 | All sources | **Held chain shapes:** a branch (two versions naming the same parent), a cycle, a missing parent (an orphan `REV` or `VOID`), and a repeated reversal of the same row. A held chain contributes **nothing** to paid totals. It appears in the holds view with its reason, and its rows stay visible. |
| F-A5 | All sources | **Paid cash and payer responsibility are different measures.** `paid_cash_amount` moves only when a payment or recoupment *transaction* exists on or before the cutoff. `restated_responsibility_amount` moves when a coverage or coordination fact changes. In stage A there are no retroactive changes, so the two agree. Stage B is where they separate (E1, E3, C8). |
| F-A6 | All sources | **Money is integer cents.** Source files print dollars, some with `$` and thousands separators (a planted data-breaker). Parsing is to cents. No floating point anywhere. |

## B. Payer precedence (coordination of benefits)

Codex's catch: section 8 covered two payers, but the cast has three plus Original Medicare. Here is the complete invented table. It is in `data/stage-a/inputs/payer_precedence.csv` as rows with validity.

| ID | Situation (same member, same service date) | Primary | Secondary |
|---|---|---|---|
| F-B1 | Bluebonnet with `active_employment = Y`, plus Heronwood | Bluebonnet | Heronwood |
| F-B2 | Bluebonnet with `active_employment = N`, plus Heronwood | Heronwood | Bluebonnet |
| F-B3 | Any payer plus East Calder Medicaid | the other payer | East Calder (always last; invented "payer of last resort" rule) |
| F-B4 | Original Medicare plus East Calder (a dual's crossover) | Original Medicare | East Calder |
| F-B5 | Heronwood member who elected hospice: **hospice services** | Original Medicare | none |
| F-B6 | Heronwood member who elected hospice: **other services** | Heronwood | per F-B3 |
| F-B7 | A child on two Bluebonnet groups (both parents) | the parent whose birthday (month and day) comes first in the year; equal birthdays: the parent covered longer | the other |
| F-B8 | **No matching row, two rows that disagree, or a missing flag** | **held**: `HOLD-PRECEDENCE`, named, with both coverages shown | |

Medicaid adjustment semantics are frozen in F-A3. No precedence is ever inferred from a real program's name.

## C. Dates that must be physically possible

| ID | Decision |
|---|---|
| F-C1 | **The Fairweather NICU stay (Codex's catch).** Catalogue v0.2 gave B2 as 20 December to 15 January, which is before the twins are born. Fixed: **Twin A, born 2024-12-31 at 23:58 local, is the one in the NICU, 2024-12-31 to 2025-01-15.** Twin B, born 2025-01-01 at 00:03, has a routine newborn stay of 2 nights. The stay crosses the year by one night, which is what B2 needs. |
| F-C2 | **The clock-change twins (I2).** Birth times carry their UTC offset. Born 2024-11-03 at 01:47 local at UTC-04:00, and at 01:18 local at UTC-05:00. That is 05:47Z and 06:18Z, **31 minutes apart, the second-born later**, despite the earlier local time. A source that gives a local time **without** an offset makes the duration **held** (`HOLD-NO-OFFSET`); a missing offset is never treated as known. Birth order is a declared field. (Identity and birth details arrive in stage C.) |
| F-C3 | **Age is attained the day before the anniversary** (modelled on the common rule). So a 1st-of-month birthday reaches 65 in the month before, and Medicare entitlement starts on the 1st of that earlier month (M1). A 29 February birthday's anniversary in a non-leap year is 1 March, so the age is attained on 28 February (T2). |
| F-C4 | **Covered stay days are nights.** Admission day counts, discharge day doesn't (G9). A same-day stay counts as one day on its admission date. |

## D. Time: cutoffs, loads and order

| ID | Decision |
|---|---|
| F-D1 | **Valid time** is the span or service date in the data. **Recorded time** is the `learned_at_utc` of the load that brought the row (`load_manifest.csv`). Rows don't carry their own learned time; the load does. |
| F-D2 | **Stage A has one fixed eligibility load per payer** (`ELIG-A-*`), declared as known from 2024-01-01T00:00Z. This is a stage-A convenience, stated openly: stage B replaces it with dated loads, which is the real test of the two clocks. |
| F-D3 | **Claims arrive in quarterly loads** per source, holding the versions processed in that quarter, learned on the 5th day after the quarter ends, at 06:00Z. Seven quarters, 2024Q1 to 2025Q3 (2025Q3 is runout only). |
| F-D4 | **Named report cutoffs:** `CUT-2024-YE` = 2025-01-10T00:00Z (the year-end flash: 2024Q4 claims are in, lag is visible); `CUT-2025-H1` = 2025-07-10T00:00Z; `CUT-FINAL` = 2025-10-10T00:00Z (three months of runout). An as-of query at cutoff T uses only loads with `learned_at_utc <= T`. |
| F-D5 | **Order within a load** is `source_seq`, never the row's position in the file. Two rows of one chain with equal `source_seq` are held (`HOLD-EQUAL-SEQ`). Ordering across loads is by `learned_at_utc`, then `source_seq`. |
| F-D6 | **History queries filter everything, not only eligibility.** At cutoff T, a decision, identity link, rule revision, exclusion or episode edge counts only if it was learned and approved on or before T, and not superseded or revoked on or before T. (Argon 868 wrote this as one predicate; Codex 867 asked for the three-cutoff test with a revoked edge and a replaced rule. Both apply from stage B on.) |

## E. Overlaps, unions and ties

| ID | Decision |
|---|---|
| F-E1 | **Within one payer**, overlapping spans are unioned for member months and member days. The overlap itself goes to the unresolved view with both spans (M4). Union counts days once; it does not decide which plan was right. |
| F-E2 | **Across payers**, the union is used only for the **unduplicated** member months. Payer-level member months use each payer's own union. Which payer *owes* a claim is never decided by the union; it's decided by precedence (B), and held where precedence holds. |
| F-E3 | **No tie is ever broken by input order.** A rule either names its tie-breaker (attribution: most recent visit, then *held*), or an equal-timestamp tie is held. |

## F. Missing truth and claims lag

| ID | Decision |
|---|---|
| F-F1 | **Completeness watermark** (rule `R-LAG-90`): a service month is *complete* at a cutoff when the cutoff is at least 90 days after the month ends. Otherwise every measure for that month carries `incomplete`, and PMPM for it is never compared as final. |
| F-F2 | **An open stay** (admission with no discharge) is capped at the cutoff for observed days and flagged `open`. A low observed total is not an estimate. |
| F-F3 | **Where the inputs don't decide something, the expected result is "held" or "unresolved", with a reason.** Nobody, including the answer-key writer, fills a gap with a guessed number. |

## G. Concrete inputs, not a generator

| ID | Decision |
|---|---|
| F-G1 | The answer key is built from **the CSV files and this document only.** The scenario generator is the steward's and is kept out of the key writer's reading. Builders (Codex's primary build, Argon's shadow, the steward's store) never feed the key. |
| F-G2 | **Planted cases are listed in `data/stage-a/planted/planted_cases.csv`.** Key writer: read it. **Builders: don't read it until your build's outputs are hashed and posted** (the same honour system as FUNNEL-01's blind scoring). |
| F-G3 | **Honest scope.** This is a deliberately skewed stress test. Its pass rates say nothing about how common these cases are in real data, or how a method generalizes. |
| F-G4 | **One known limit.** The steward wrote the scenarios *and* builds one of the three stores, so that store isn't blind. Codex's primary build and Argon's shadow are the independent ones. Fable's key is the oracle, and the key can be wrong too. |

---

## Measures, as frozen for stage A (from catalogue section 8, with Codex 865 point 5)

- `mm_any_day`, `mm_mid_month` (covered on the 15th) and `member_days` are separate measures, each **per payer** and **unduplicated**.
- **Per-day allocation of a stay's amount to months:** each month gets `floor(cents × days_in_month / total_days)`, and the leftover cents go one each to the earliest months. Negative amounts are allocated by absolute value and the sign reapplied, so allocated cents always sum to the settled amount exactly.
- Professional lines are allocated to the month of their own service date.
- **PMPM** = allocated `paid_amount` for payer P and month M ÷ `mm_any_day` for P and M, at a named cutoff. A zero denominator gives `unavailable` with a reason.
- A month is never counted past the cutoff date.

## Codes used in the data, and why

- **Diagnoses are real ICD-10-CM codes.** ICD-10-CM is published by the US government and free to use, so the clinical stories can be realistic. One code in the data is a deliberately invented, test-only code (`Z99.T9`, case C10), declared in the code table with an invented retirement date. That way we never misstate a real code's history.
- **Procedure and facility charge codes are invented** (`PX-…` and four-digit `07xx` charge codes). The common real code sets are licensed, so a public test pack shouldn't copy them.
- **Provider numbers can never be real.** Every NPI in the data starts with `9`; real NPIs start with 1 or 2.
