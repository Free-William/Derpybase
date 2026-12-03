# Reading the stage-A data

All files are in [`data/stage-a/inputs/`](../data/stage-a/inputs/). They're UTF-8 CSV with a header row and LF line endings, written exactly as each invented payer would send them, **messiness included**. Cleaning is the store's job, by declared rules, never by quietly editing the inputs.

## Before you build: the blind-build rule

[`data/stage-a/planted/planted_cases.csv`](../data/stage-a/planted/planted_cases.csv) lists where every planted case is, with the expected handling in words.

**If you might compare your build with the answer key later** (the key is hash-committed, and its values stay sealed until the first comparison is triaged), record a SHA-256 of your outputs somewhere dated, such as a commit, before you open that file. If you're just exploring, read it first: it's the best map of the data.

## The files

| File(s) | What it is |
|---|---|
| `bb_eligibility.csv`, `hw_eligibility.csv`, `ec_eligibility.csv` | Coverage spans, one file per payer, each with its own date and end-date conventions |
| `bb_claims_header_<quarter>.csv`, `bb_claims_lines_<quarter>.csv` | Bluebonnet claims, one pair per quarterly load (replacement versions) |
| `hw_claims_header_<quarter>.csv`, `hw_claims_lines_<quarter>.csv` | Heronwood claims (delta adjustments and reversals) |
| `ec_claims_header_<quarter>.csv`, `ec_claims_lines_<quarter>.csv` | East Calder claims (void and rebill) |
| `load_manifest.csv` | Every load: its files and its `learned_at_utc` (the recorded-time clock) |
| `report_cutoffs.csv` | The three named cutoffs |
| `member_crosswalk.csv` | Stage A only: which payer IDs belong to which member. Identity is *given* in stage A; stage C takes it away |
| `providers.csv` | Invented providers, practices, hospitals and nursing facilities |
| `codes_dx.csv` | Diagnosis codes used (real ICD-10-CM, plus one marked invented test code) |
| `codes_procedure.csv`, `codes_charge.csv` | Invented procedure and facility charge codes |
| `status_domains.csv` | Every status value per source and what it means, including five kinds of blank |
| `payer_precedence.csv` | Who pays first when coverages overlap (invented) |
| `rules.csv` | The rule rows the decisions refer to (counting, allocation, settlement, events, nursing days, lag, code cleaning) |

## Common columns

- `source_row_id`: the feed's own record ID. An exact duplicate repeats it.
- `batch_id`: the load the row came in. Join it to `load_manifest.csv` for `learned_at_utc`.
- `source_seq`: order within the source. **Use this, never row position** (decision F-D5).

## Traps you will meet (all deliberate)

- **Three end-date conventions and three spellings of "open"** (rules R-ENDDATE-*, R-OPEN-END).
- **Mixed date formats** in one Bluebonnet column, including a two-digit year and one date that reads two ways.
- **Money with `$` and thousands separators** in some East Calder rows. Parse to integer cents.
- **Charge codes with their leading zeros stripped** (`718` for `00718`) in some East Calder rows. Charge codes are an invented five-digit set.
- **A column renamed between loads:** Bluebonnet's `paid_amt` becomes `paid_amount` from 2025Q1.
- **Status words outside the domain:** an unknown `SUSP-RVW`, and East Calder's `Approved` where its domain says `Approve`.
- **Header totals that don't match the lines,** exact duplicates, a near duplicate with trailing spaces in a provider name, an orphan reversal, a repeated reversal.
- **A claim line with a service date in the future, a claim line whose end date is before its start, and an eligibility span whose start is after its end.**
- **Units that count the discharge day** when the rule says nights.

The full list, with where each one is and what's expected, is in `planted_cases.csv`.

## Sizes (stage A)

- 160 members, 173 coverage spans.
- 805 claim-version header rows (Bluebonnet 299, Heronwood 281, East Calder 225) with 1,060 line rows, in 21 quarterly claim loads. The header count includes voids, rebills, one orphan reversal and one planted exact duplicate.
- 64 planted-case occurrences in stage A, touching 36 distinct members. Other cases arrive in later stages.

The full cast plan targets about 1,400 claim versions once stages B and C add their loads.
