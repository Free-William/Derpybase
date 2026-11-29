# The stage-A data, described in words

This file exists because NotebookLM and similar tools read prose better than CSV. The real files are in `data/stage-a/inputs/`. Everything is invented.

## Size

- 160 members, 173 coverage spans across three payers.
- 805 claim-version header rows (Bluebonnet 299, Heronwood 281, East Calder 225) and 1,060 line rows.
- 21 quarterly claim loads, from 2024Q1 to 2025Q3. 2025Q3 is runout only.
- 64 planted-case occurrences in stage A, touching 36 distinct members.

## Eligibility: three payers, three conventions

**Bluebonnet Mutual (commercial)**
- One row per coverage span, with the subscriber, a member suffix, the group, the plan, the product (employer or marketplace), whether the subscriber is actively employed, birth date, sex, ZIP, span start and span end.
- The end date is the last covered day, and a blank end means open.
- Sample row: member `BBM001007-01`, group `G-310`, PPO, actively employed, born 1990-02-11, covered from 2024-01-01 with no end. This is the Marlow father.
- Planted here:
  - a start date written `01/01/2024`, another written `1/1/24`, and one written `03/04/2024`, which Bluebonnet's rules read as 4 March;
  - one open end written `9999-12-31` instead of blank;
  - a member with two overlapping spans after a plan change;
  - a one-day gap;
  - a group change on 1 January;
  - a span starting on the 31st.

**Heronwood Advantage (Medicare Advantage)**
- The end date is exclusive (the first uncovered day), and `9999-12-31` means open.
- Sample row: member `HWA0006039`, born 1959-08-19, covered from 2024-08-01, open. This is Arthur Penhallow Senior, who turned 65 on 19 August 2024, so his entitlement starts on the 1st of that month.

**East Calder Medicaid**
- Every date is written MM/DD/YYYY, end dates are inclusive, and `12/31/2099` means open.
- The aid category sometimes holds one of five different blanks: empty, `NULL`, `N/A`, `UNK` and a single space, each with a declared meaning.
- Some ZIP codes lost their leading zero.
- Sample row: recipient `EC00021154`, aid category `CHIP-NB`, born 12/31/2024, covered from 12/31/2024, open. This is Fairweather Twin A.

## Claims: headers and lines, one pair of files per payer per quarter

Every claim version has a header row (who, where, when, totals) and line rows (service dates, code, units, unit basis, diagnosis codes, billed, allowed and paid amounts, status).

**Bluebonnet: replacements**
- A claim keeps its `claim_id`. Each version has a `version_no` and a frequency: 1 original, 7 replacement, 8 void.
- Sample: claim `BB002401510`, version 1, an office visit on 2024-09-09 with Dr. Oren Blackwood. Code `PX-OV2`, diagnosis F32.A (depression, unspecified), billed 199.50, allowed 95.00, paid 76.00.
- From 2025Q1 on, the lines file renames its paid column from `paid_amt` to `paid_amount`.

**Heronwood: deltas**
- An `ADJ` row carries the change in amount, and a `REV` row reverses the specific row it names.
- Some visits are capitated encounters with $0 paid by design (`encounter_flag` CAP, line status C).
- Sample: the 112-day skilled nursing stay is billed monthly.
  - **September:** 30 days, paid 15,810.00.
  - **December:** two lines. Days 92 to 100 are covered (1 to 9 December, paid 3,694.50). Days 101 to 112 (10 to 21 December) are non-covered, with zero paid.

**East Calder: void and rebill**
- A correction is a `VOID` of the original plus a `REBILL` under a brand-new claim number. Sometimes the rebill's link back (`related_icn`) is blank, and it has to be linked by rule.
- Sample: Fairweather Twin A's NICU stay, claim `4024000000031`, 31 December 2024 to 15 January 2025, 15 days. In this row the charge code is printed `718` (its leading zeros stripped from `00718`) and the amounts carry dollar signs and commas: `$61,500.00` allowed, `$52,275.00` paid.

## Reference files

- **Providers:** invented hospitals (Copperbeech Regional, Thistledown Medical Center), nursing facilities (Halyard Point, Tamarind), practices and doctors. Every provider number starts with 9, which no NPI uses under today's rules.
- **Code tables:**
  - real ICD-10-CM diagnoses, plus one invented test-only code, `Z99.T9`;
  - invented procedure codes (`PX-…`);
  - invented five-digit facility charge codes (`007xx`), a format no licensed code set uses.
- **Status domains:** every status value per payer, with its meaning.
- **Payer precedence:** who pays first when coverages overlap, with "held" wherever the table doesn't decide.
- **Rules:** about thirty rule rows, such as `R-MM-ANY`, `R-ALLOC-DAY`, `R-TRANSFER-ONE`, `R-SNF-BENEFIT-PERIOD` and `R-LAG-90`.
- **Load manifest and report cutoffs:** when each load was learned, and the three named cutoffs.
