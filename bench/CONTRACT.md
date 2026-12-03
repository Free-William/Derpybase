# Pinwheel Bench, stage A: the output contract (draft 0.1)

This is the team's stage-A comparison form ([reconciliation format draft 0.2](../scenario/reconciliation-stage-a-format.md), section 3) written as files. A submission is a directory of plain CSV files: UTF-8, LF line endings, a header row, one row per key. Extra columns are ignored. `python pinwheel_bench.py validate <dir>` checks the shape (never the answers).

## Required files

| File | Key columns | Value columns | Notes |
|---|---|---|---|
| `G1.csv` | `file`, `source_row_id` | | Exact duplicates removed (F-D5 step 1). One row per removed copy |
| `G2.csv` | `payer`, `ref`, `code` | | Eligibility exceptions. `ref` is the `source_row_id`, or the `member_key` where the exception is about a member |
| `G3.csv` | `cutoff_id`, `payer`, `month` | `mm_any_day`, `mm_mid_month`, `member_days` | `payer` is `BB`, `HW`, `EC` or `UNDUPLICATED` (unduplicated coverage, never a sum of the payer rows). `month` is `YYYY-MM` |
| `G4.csv` | `cutoff_id`, `payer`, `service_month` | `settled_paid_position_cents` | Integer cents, within the cutoff's service window (F-D4) |
| `G5.csv` | `cutoff_id`, `payer`, `service_month` | `numerator_cents`, `denominator`, `value` | `value` is a reduced fraction such as `12345/67`, or `unavailable` when the denominator is zero |
| `G6.csv` | `cutoff_id`, `service_month` | `monthly_maturity`, `report_completeness` | `mature` or `incomplete`; `complete` or `incomplete`. Two separate fields (F-F1) |
| `G7.csv` | `cutoff_id`, `payer`, `chain_id` | `held_versions`, `held_source_amount_cents`, `hold_codes` | One row per held chain. `hold_codes` from `status_domains.csv`, joined with `\|`. Amount per F-A4, or `unavailable` |

## Optional files

| File | Key columns | Value columns | Why it helps |
|---|---|---|---|
| `I1.csv` | `cutoff_id`, `payer`, `chain_id` | `status` (`admitted` or `held`), `settled_cents` (or `unavailable` when held) | Lets a held chain be told apart from a silently dropped one, and lets a disagreement be traced |
| `I2.csv` | `cutoff_id`, `payer`, `chain_id`, `line_source_row_id`, `service_month` | `allocated_cents` | Traces allocation differences to the line |
| `STOPS.csv` | `step`, `grain`, `scope`, `reason` | | **Named failures.** A step you couldn't complete, the grain it affects, and its scope (`*` for the whole grain, or the key joined with `;`). A named failure is never scored as a vanish |
| `NOTES.md` | | | What you checked, what you guessed, what's open |

## Identifiers

Exactly as in the reconciliation format, section 4: `cutoff_id` and payer codes as in `report_cutoffs.csv`; `member_key` from `member_crosswalk.csv`, or `payer:payer_member_id` with no crosswalk row; `chain_id` is Bluebonnet `claim_id`, Heronwood `hw_claim_id`, or the East Calder `icn` of the chain's ORIG (a linked rebill belongs to its original's chain; an unlinked or orphan row keeps its own icn).

## Three states that are never the same

- **an absent row** (you take part in a grain but have no row for a key);
- **an omitted optional file** (you didn't supply `I1`, `I2` or `STOPS`);
- **an actual zero** (a row whose value is `0`).

A blank cell is refused: write a value, `unavailable`, or a hold.
