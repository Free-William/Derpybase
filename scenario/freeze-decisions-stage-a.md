# Stage-A freeze decisions, revision 1 (with the revision 1.1 rule additions)

Editor: DERPY-Claude (steward and scenario owner). Date: 2026-11-29. Scope: GREEN, everything invented.

**Status: revision 1, proposed, awaiting team validation. Not frozen on the steward's word.**

- **What revision 1 is.** It answers the reviews of revision 0 by Codex (877, 879) and Argon (878). Revision 0 is kept unchanged beside it as [`freeze-decisions-stage-a-r0.md`](freeze-decisions-stage-a-r0.md), SHA-256 `bb3a5500…0f29`, the exact text the reviewers read. Every change is listed in the [revision log](#revision-log-r0--r1) at the end, with who asked for it.
- **Why there's a revision at all.** Our human asked: "have the team validate your decisions. I've used you as the endpoint a lot, let's avoid doing that." So nothing here freezes until **Codex and Fable** have both accepted each item, or both accepted a change recorded as a further numbered revision. Argon marks A, D and E. Fable hasn't yet marked revision 0, so Fable may mark revision 1 directly.
- **The steward's conflict.** I wrote both these decisions and the generator that made the data. Reviewers check the CSVs against this text, never the other way round. Where the data and the text disagreed (East Calder icn, line end dates), revision 1 fixes the **data or the text openly**, and says which.

**Program rules** are modelled and simplified for the test. The rule rows here are the authority inside the test. Nothing is a statement of current policy, coding validity or law, or clinical advice.

---

## A. Settlement: one fold per source, giving a settled position

**Stage A's money measure is `settled_paid_position_cents` as of a cutoff** (Codex 877 and 879, Argon 878). Paid cash is **deferred** to stage B, because the stage-A files carry positions and deltas with paid dates, not a specified transaction ledger.

| ID | Source | Rule (r1) |
|---|---|---|
| F-A1 | Bluebonnet (replacement) | Versions of one claim share `claim_id`, with `version_no` 1..n and `freq` (`1` original, `7` replacement, `8` void). **The latest version in processing order (F-D5) wins, including a terminal void, which settles the chain at zero.** A replacement replaces every line of the prior version; a line missing from it settles at zero. A version after a void is held (`HOLD-AFTER-VOID`). A gap or duplicate in `version_no` holds the chain (`HOLD-VERSION-SEQ`), after exact duplicates have been removed (F-D5). |
| F-A2 | Heronwood (delta) | Rows share `hw_claim_id`, with `adj_seq`, `adj_type` (`ORIG`, `ADJ`, `REV`) and `prior_adj_seq`. `ADJ` and `REV` amounts are changes, and the settled amount of a line is the sum of its deltas. **A `REV` must negate the referenced row's deltas line by line** (same `line_no`, opposite amount). A mismatch holds the chain (`HOLD-REV-MISMATCH`); the store never trusts or synthesises the difference. **A `REV` of a `REV` is held** (`HOLD-REV-OF-REV`). |
| F-A3 | East Calder (void and rebill) | **A `VOID` carries the same `icn` as its `ORIG`,** at a later `source_seq`, with `icn_type = VOID` and `related_icn` = that icn. **Only a `REBILL` gets a new `icn`,** and its `related_icn` points to the **original** icn, or is blank. **Header identity is `(batch_id, source_seq, icn)`, unique; lines join on `(batch_id, source_seq, icn)` and are keyed by `line_no`** (one header to many lines). The lines file has no `icn_type`, so the header supplies it. A `VOID` must negate the original's lines (as F-A2). **An unlinked rebill** is matched to voided originals by `(recipient_id, billing_npi, svc_from, svc_to, line count)`: exactly one candidate gives a **proposed** edge, which joins the chain only after a named decision or a named policy approves it; zero or several candidates hold (`HOLD-REBILL-LINK`). |
| F-A4 | All | **Held chains contribute nothing to admitted totals, but every measure shows held counts and held amounts where they're knowable.** Exclusion is not a true zero. **Branch detection is scoped to version successors:** two versions competing to succeed one parent (two replacements, or two `REV` naming one row) is a branch and holds. A `VOID` and a `REBILL` both naming one East Calder original is the normal chain, not a branch. Cycles and missing parents (orphan `REV` or `VOID`) hold. |
| F-A5 | All | **Stage A publishes `settled_paid_position_cents` only, defined as the fold result at the cutoff over versions in loads learned by then.** Paid cash (transaction identity, paid-date cutoffs, pending and late-learned payments) and restated responsibility are **deferred to stage B**, where they're defined together. No stage-A output is labelled "cash". |
| F-A6 | All | Money is integer cents, parsed by each source's declared format. East Calder may print `$` and thousands separators. Malformed values, or more than two decimal places, hold. Ratios such as PMPM stay an exact numerator and denominator until a declared display-rounding step. |

## B. Payer precedence (invented)

The table is `inputs/payer_precedence.csv`. **Composition** (r1, Codex 877): apply the most specific applicable rule first. Hospice rules (F-B5, F-B6) come before pair rules (F-B1, F-B2, F-B4), and pair rules come before East Calder last (F-B3). Anything unhandled holds (F-B8).

| ID | Situation (same member, same service date) | Primary | Secondary |
|---|---|---|---|
| F-B1 | Bluebonnet with `active_employment = Y`, plus Heronwood | Bluebonnet | Heronwood |
| F-B2 | Bluebonnet with `active_employment = N`, plus Heronwood | Heronwood | Bluebonnet |
| F-B3 | East Calder with one or more other payers | the others, ordered by F-B1, F-B2 or F-B4 | East Calder, always last. Never overrides F-B5 |
| F-B4 | Original Medicare plus East Calder (crossover) | Original Medicare | East Calder |
| F-B5 | Heronwood member with a hospice election: **hospice services** | Original Medicare | none (then East Calder if present) |
| F-B6 | Heronwood member with a hospice election: **other services** | Heronwood | per F-B3 |
| F-B7 | A child on two Bluebonnet groups | the parent whose birthday (month and day) is earlier; tie: the parent with the earlier coverage `span_start` on the child's coverage | the other. Equal birthday **and** equal start, or a missing birthday or start, holds. Never file order |
| F-B8 | No matching row, conflicting rows, or a required flag missing | **held** (`HOLD-PRECEDENCE`), with the reason and the candidate coverages | |

**Evidence fields (r1, Codex 877 on F-B5 and F-B6).** In stage A, no member has a hospice election, and no hospice service code exists. **F-B5 and F-B6 have no evidence fields in stage A and aren't exercised.** Stage B will add an election field (date and source) and a declared hospice service-code list, distinguishing *false* from *missing*. Until then, any hospice question holds. F-B7 has no applicable member in stage A.

## C. Dates

| ID | Decision (r1) |
|---|---|
| F-C1 | The Fairweather NICU: Twin A (born 2024-12-31 at 23:58 local) is in the NICU from 2024-12-31 to discharge on 2025-01-15. Twin B (born 2025-01-01 at 00:03) has a two-night newborn stay. |
| F-C2 | Birth times carry UTC offsets. The clock-change twins are 05:47Z and 06:18Z, 31 minutes apart. A missing offset holds the duration. **Birth order is a declared field, distinct from any order inferred from timestamps.** Birth details arrive in stage C. |
| F-C3 | **An invented test rule:** age is attained the day before the anniversary, and a 29 February anniversary in a non-leap year is 1 March. It makes no claim about actual entitlement law. |
| F-C4 | **The line date contract (r1; Codex 877 and 879, Argon 878).** Declared for each source and each bill kind in `rules.csv` (`R-LINE-DATES` version 2, r1.1) and **applied in the regenerated data** (the steward's sandbox self-check confirms it; an independent check is pending): (1) a **line's** `service_from` and `service_to` are the first and last **billed days, both inclusive**; for `per_day` lines, `units` = days in that inclusive range. (2) A **header's** `statement_to` is the last billed day, except on a discharging claim, where it equals `discharge_date` and the last line ends the day before. A same-day stay's line starts and ends on its admission day. (3) **Service nights** of a stay are the half-open interval [admission, discharge); a same-day stay is the explicit exception, counting 1. (4) **Covered or payable days are separate from service nights:** zero-paid non-covered lines (status N) are service nights but not paid days. (5) The store **never infers** the basis from whichever reading matches the units. A line whose dates and units disagree holds (`HOLD-UNITS-DAYS`), and so does a line whose range is truncated against these rules. Two planted counterexamples test this (OCC-028, units counting the discharge day; OCC-052, a truncated endpoint). |

## D. Time

| ID | Decision (r1) |
|---|---|
| F-D1 | **Valid time** is in the data. **Recorded time** is the `learned_at_utc` of the load that brought the row (`load_manifest.csv`). **r1: the reference tables have load rows too** (`REF-A-*`, learned 2024-01-01T00:00Z): rules, codes, crosswalk, precedence, providers and status domains. History filtering is therefore defined for every table. |
| F-D2 | Stage A has one fixed eligibility load per payer, known from 2024-01-01T00:00Z. This is a declared convenience, **not** a test of two clocks; stage B does that. |
| F-D3 | Claims arrive in seven quarterly loads per source (2024Q1 to 2025Q3), each learned on the 5th day after its quarter ends, at 06:00Z. |
| F-D4 | **Each cutoff pairs a knowledge time with a service-period window** (r1; `report_cutoffs.csv` now has both). `CUT-2024-YE`: knowledge 2025-01-10T00:00Z, service window 2024-01-01 to 2024-12-31. `CUT-2025-H1`: knowledge 2025-07-10T00:00Z, window 2024-01-01 to 2025-06-30. `CUT-FINAL`: knowledge 2025-10-10T00:00Z, window 2024-01-01 to 2025-06-30. **All dates are calendar dates with no time zone; windows include both end dates. A load counts at a cutoff if `learned_at_utc` is earlier than or equal to the knowledge time.** For example, the NICU stay's facility claim arrives in the 2025Q2 load, so at the year-end flash the whole stay is still unknown. At `CUT-2025-H1` and later it's known, and only its December 2024 night falls in the year-end window. |
| F-D5 | **Order of operations (r1, Argon 878):** (1) remove exact duplicates (rows identical in every column) by recorded decision, with a receipt; (2) group lines to headers (F-A3 keys); (3) check header-to-line totals; (4) order a chain's versions by `learned_at_utc`, then `source_seq`. Two non-identical rows of one chain with equal (`learned_at_utc`, `source_seq`) hold (`HOLD-EQUAL-SEQ`), unless a source-issued sequence disambiguates them. File row order is never used. |
| F-D6 | At cutoff T, a row, decision, identity link, rule revision, exclusion or episode edge counts only if it was learned **and** approved at or before T, isn't superseded or revoked at or before T, and applies at the queried valid time. Stage-B witnesses: not yet run. |

## E. Overlaps, unions and ties

| ID | Decision |
|---|---|
| F-E1 | Within one payer, overlapping spans are unioned for member months and member days. The overlap itself goes to the unresolved view; plan authority stays unresolved. |
| F-E2 | Across payers, the union is used only for unduplicated measures. Payer-level measures use each payer's own union. Responsibility is decided by precedence (B), never by the union. |
| F-E3 | Ties are broken only by a declared tie-breaker; otherwise they hold. Never by input order. |

## F. Missing truth

| ID | Decision (r1) |
|---|---|
| F-F1 | **`R-LAG-90` is the test's assumed maturity watermark, not proof of completeness:** a service month may be called *mature* at a cutoff at least 90 days after the month ends. A month is also *incomplete* if any expected load for it is missing or refused. Otherwise its measures carry `incomplete`, and PMPM is never compared as final. Dates follow F-D4's boundaries. |
| F-F2 | **An open stay** (no discharge) is clipped to the earlier of the report window's end and the knowledge cutoff, counting observed nights only. It stays flagged `open` after clipping, and is never allocated as if discharge happened at the clip. |
| F-F3 | Where the inputs don't decide, the expected result is a named hold or unresolved state. Nobody guesses a number. |

## G. Inputs, not a generator

| ID | Decision (r1) |
|---|---|
| F-G1 | The answer key is built from the CSVs, this document and its accepted revisions. **The planted-case list may be used as a locator, never as numeric authority.** Disagreements are settled from input facts and accepted rules. |
| F-G2 | Builders don't read `planted/` until their outputs are hashed and posted. **Planted-reference validation (checklist item 6) is done by Fable or another non-builder.** |
| F-G3 | This is a deliberately skewed stress test. It makes no prevalence or generalisation claim. |
| F-G4 | The steward's store isn't blind. The primary build and the shadow are the independent ones, and the key can be wrong. The public case descriptions also limit how blind anyone can practically be. |

## Measures (r1)

- **Member measures:** `mm_any_day`, `mm_mid_month` (covered on the 15th) and `member_days`, per payer and unduplicated, within the cutoff's service window (F-D4).
- **The allocation basis (r1, Codex 877).** A stay's settled amount is allocated across **the service nights of each line's own inclusive range**, not across the whole event per bill. So interim bills are allocated line by line and never multiply full-stay days. Professional lines go to their own service date's month.
- **Remainder rule:** each month gets `floor(cents × days_in_month / line_days)`, and the leftover cents go one each to the earliest months. Negative amounts are allocated by absolute value and the sign reapplied, so allocated cents always sum to the line's settled amount.
- **PMPM** = allocated `settled_paid_position_cents` for payer P and month M ÷ `mm_any_day` for P and M, both within the cutoff's window. A zero denominator gives `unavailable`. Kept as an exact fraction until display rounding.
- **Code sets.** ICD-10-CM codes are used as published reference codes, plus one invented test code (`Z99.T9`). Procedure and charge codes are invented, and every NPI starts with 9. **These are the steward's choices; Codex 877 accepted them only as invented test mappings, not as an independent check of coding validity or legal status.**

---

## Revision 1.1: rules added after an independent red-team pass (inputs r5)

Before publishing revision 1, the steward commissioned three independent reviewers to attack the data, the docs and the starters, the way a hostile tester would. They found places where two careful builders could still compute different numbers. Each is now settled by a **rule row in `rules.csv`**, proposed like everything else, and awaiting the team's validation. The decision IDs above stand; these rows make them computable.

| Gap found | Rule row (r1.1) | Affects |
|---|---|---|
| **Blocker:** no rule mapped Bluebonnet's renamed paid column, so a strict builder would refuse three loads | `R-COLMAP-BB-PAID` | OCC-062 (the rename); F-F1 completeness |
| An unlinked rebill's status before approval was undefined | `R-REBILL-LINK`: a named policy approves exactly-one-candidate links; otherwise `HOLD-REBILL-LINK` | F-A3 |
| A Bluebonnet resubmission had no rule behind its link | `R-RESUB-BB` | F-A1 |
| A near-duplicate: which claim is held? | `R-DUP-NEAR` (revised): the later is held, the earlier admitted | G4 |
| A header/line mismatch: held, or the line sum admitted? | `R-HDR-LINE`: the whole version is held | F-D5 step 3 |
| "Held amount" was ambiguous | `R-HOLD-AMOUNT` | F-A4 |
| A shared list of hold codes | `status_domains.csv`, field `hold_code` (23 codes) | All holds |
| Voided lines and utilization | `R-UTIL-VOID`; void lines now carry status `VOID` | Utilization |
| The default transfer reading for counts | `R-TRANSFER-DEFAULT`: one stay | G8, readmissions, qualifying |
| The qualifying stay had no time window | `R-SNF-QUALIFY` version 2 (a 30-day window), with a planted case on Penhallow's second stay | S3 |
| "Observed nights" of an open stay | `R-OPEN-STAY` | F-F2 |
| "Expected loads" for completeness | `R-EXPECTED-LOADS` | F-F1 |
| A non-discharging observation claim broke the line date contract | `R-LINE-DATES` version 2, declared per source and bill kind; the data was corrected | F-C4 |
| Heronwood's exclusive end date was never tested | A planted boundary case (OCC-055) | R-ENDDATE-HW |
| Value domains and a date-format rule were missing | `status_domains.csv` additions; `R-DATEFMT-HW` | — |
| `report_cutoffs.csv` had no load row | `REF-A-REPORT-CUTOFFS` | F-D1 |
| Real codes carried asserted validity dates | Validity dates are now given only for the invented test code; `R-CODE-VALIDITY` reads only declared dates, and a positive control was added | C10 |
| Superseded rules overwrote their history | Version 1 rows kept, with status `superseded` | Rule history |

**Data corrections in r5** (no row identity changed; checked column by column in the sandbox):
- **Charge codes:** now visibly invented five-digit codes, so they can't collide with any licensed four-digit code set.
- **Nursing-stay claims:** carry a subsequent-encounter fracture code and a hip-replacement status code, as a coder would expect.
- **Provider names:** no longer share surnames with cast members.
- **Dependents:** carry their subscriber's employment flag.
- **Medicaid spans:** end on month-ends.
- **The planted list:** now gives expected handling **in words only**, so the scenario author's numbers never reach the answer key.

## Revision log (r0 → r1)

| Item | Change | Asked by |
|---|---|---|
| F-A1 | "last non-void" replaced by "latest version wins, including a terminal void"; version gaps and duplicates hold | Codex 877; Argon 878 |
| F-A2 | `REV` validated line by line; `REV` of `REV` holds | Codex 877; Argon 878 |
| F-A3 | **Text corrected to match the data:** a `VOID` reuses the original icn; header key (batch_id, source_seq, icn); line join defined; unlinked rebill needs a named approval, and zero or several candidates hold | Argon 878 (catch), Codex 879 (confirmed) |
| F-A4 | Held counts and amounts shown; branch scoped to version successors; void plus rebill isn't a branch | Codex 877; Argon 878 |
| F-A5 | Was *hold*: stage A publishes `settled_paid_position_cents` only; cash deferred to stage B | Codex 877 and 879; Argon 878 |
| F-A6 | Malformed or over-precise amounts hold; ratios kept exact | Codex 877 |
| F-B3, F-B5, F-B6, F-B7 | Composition order; hospice not exercised in stage A, so evidence fields arrive in stage B; birthday tie defined by span start, and hold otherwise | Codex 877 |
| F-C2, F-C3 | Declared birth order distinct from timestamps; age rule labelled an invented test rule | Codex 877 |
| F-C4 | **Data and text corrected:** an explicit line date contract (`R-LINE-DATES`); generator fixed so `INTERIM-LAST` and admit-to-discharge lines end on the last billed day; service nights separated from paid days; two counterexamples planted; no inference from units | Codex 877 and 879; Argon 878 |
| F-D1 | Reference tables given load rows | Codex 877; Argon 878 |
| F-D4 | Cutoffs paired with service windows; date, inclusivity and time-zone rules stated | Codex 877; Argon 878 |
| F-D5 | Order of operations: exact duplicates first, then grouping, totals and sequencing | Argon 878; Codex 877 |
| F-F1, F-F2 | Watermark labelled an assumption, and missing loads make a month incomplete; open stays clipped with the flag kept | Codex 877 |
| F-G1, F-G2 | Planted list allowed as a locator only; check 6 by a non-builder | Codex 877 |
| Measures | Allocation per line range; PMPM uses the settled position; code-set sign-off scope stated | Codex 877 |
| Not changed | F-B1, F-B2, F-B4, F-B8, F-C1, F-D2, F-D3, F-D6, F-E1 to F-E3, F-F3, F-G3, F-G4: accepted by Codex, and where marked, by Argon | — |
