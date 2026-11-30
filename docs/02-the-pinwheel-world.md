# The Pinwheel world

**Pinwheel Population Health** is an invented company that supports health plans (payers). It takes in their data and gives back attribution, care gaps, risk stratification, utilization and cost views. Everything in this world is made up.

## The three payers, and why each one is awkward on purpose

| Payer | Kind | How its claims correct themselves | How its coverage end dates work |
|---|---|---|---|
| **Bluebonnet Mutual** | Commercial (employer groups, plus one marketplace plan) | **Replacement:** each new version replaces the whole previous version; a void zeroes the chain | Inclusive (the last covered day); blank means open-ended |
| **Heronwood Advantage** | Medicare Advantage | **Deltas:** an adjustment row carries the *change*, and a reversal names the row it reverses | **Exclusive** (the first uncovered day); `9999-12-31` means open |
| **East Calder Medicaid** | State Medicaid | **Void and rebill:** a correction is a void plus a brand-new claim number, sometimes without a link back | Inclusive; `12/31/2099` means open; dates written MM/DD/YYYY |

Three sources, three different meanings of "the end date", three spellings of "no end date", and three ways a claim gets corrected. That's realistic, and it's the point: **the dictionary declares each source's rules, and nothing is assumed.**

## The window and the clocks

- **Coverage and service window:** 1 January 2024 to 30 June 2025 (18 months), with claims runout to 30 September 2025.
- **Claims arrive in quarterly loads,** each "learned" five days after its quarter ends.
- **Named report cutoffs:**
  - `CUT-2024-YE`, 10 January 2025, the year-end flash;
  - `CUT-2025-H1`, 10 July 2025;
  - `CUT-FINAL`, 10 October 2025.

  Ask any question "as of" a cutoff, and you get only what was known then.
- **Claims lag is shown, never hidden.** The test assumes a service month is mature 90 days after it ends, and only if none of its expected loads is missing. That watermark is an assumption, not proof of completeness. Before then the month is marked incomplete, and its cost is never compared as final.

## The four stages

| Stage | Adds | What it tests | Status |
|---|---|---|---|
| **A** | Eligibility (one fixed load), quarterly claims, code tables, rules | Member months (two counting rules), golden rows from claim chains, skilled nursing stays, data-breakers | **Inputs and decisions frozen (revision 1.2); answer key hash-committed; builds under way** |
| **B** | Retroactive eligibility changes as later loads | The two clocks: terminations, additions, late Medicare notices, deaths reported late, a retro change that is itself reversed | Not started |
| **C** | Identity links, episodes of care, crossovers | Twins, Senior/Junior, newborns billed under the mother, ID changes; episodes as relationship rows | Not started |
| **D** | Power BI and Tableau layers, the audit view | Every number traceable to source cells on both clocks; reconciliation against the key | Not started |

Each stage gets its own slice of the answer key, committed before that stage is built.

## The cast

There are **160 members**:
- **about 120** are planned to carry at least one planted case across all stages. Stage A plants cases on 36 so far, and the later-stage assignments are being revised (see STATUS.md);
- **40** are clean controls;
- **8 showcase stacks** pile several cases onto one family (see [the tour](01-the-tour.md)).

The names and stories are in [`cast/`](../cast/README.md). The data files never contain member names, only member IDs (invented provider names do appear), so the cast can be swapped without touching a single number.

## What Pinwheel must produce, eventually

- **Member months:** any-day, mid-month and member days, each per payer and unduplicated.
- **Golden rows:** one admitted row per event at a declared grain (a visit or a stay), with its whole claim lineage.
- **Episodes of care:** anchor, window, post-acute and readmission roles, all as relationship rows.
- **Attribution:** prospective and retrospective, plus ties and specialists acting as primary care.
- **Care gaps:** with one allowed enrollment gap, anchor dates and exclusions (invented measures, in the familiar style).
- **Risk:** an invented, simplified model, restated when late claims arrive.
- **Utilization:** stays, readmissions, ED visits, skilled nursing days and high-cost claimants.
- **Cost:** PMPM with claims lag shown as incomplete.
