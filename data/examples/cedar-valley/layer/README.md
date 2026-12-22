# Cedar Valley's full semantic layer (invented health plan)

A whole DERPYBase semantic layer for the invented Cedar Valley Health Plan, written as rows. The tall side holds every
fact once; **key flags** (named key sets, spec 19.1) pick members there, and the planner semi-joins those keys into a
**generated star** (claim lines keyed to the member segment valid on the day of service, spec 19.2-19.3). Every other
shape (tall partitions, wide view and table, a rollup, member-month time series, a key graph, a value index) is
generated from the same store and witnessed against it before it may answer.

Everything here is invented: members, places, providers, dollars, results. The codes are real public code sets
(ICD-10-CM, CMS place of service, revenue codes). Rare conditions are far more common here than in life, so they show
up in a 1,500-member sample: never read prevalence from this. Healthcare belongs to DERPYBase Enterprise; this is its
worked example, not one of Studio's default sets.

## The shape

```
 tall store (one row per fact, both clocks, holds kept)            generated star (witnessed against the tall store)
 ─────────────────────────────────────────────────────            ──────────────────────────────────────────────────
 member segments  ─┐                                               star_dim_member: one row per coverage segment
 claim lines       │   key flags: Boolean key sets over any         star_fact_claim: each line carries the segment
 fills             │   attribute, its metadata, holds or a path      valid on its first day of service
 conditions        ├─► (complex eligibility, rare condition,  ─────► semi-join on the member key, then answer
 situations        │   HbA1c over 9, never measured, top 5%...)
 eligibility       │
 biomarker results │
 member-years     ─┘
```

**Member coverage segments** are what make the star exact. A segment is a run of months in which product, county,
practice and every eligibility status stay the same. Coverage gaps and status changes start a new one, so every
attribute of a member shares the same spans (the star's `member.~spans` assumption) and each claim finds one row.
`complex_eligibility` is computed on each segment from the `complex` column of `../spec/eligibility.csv`, so it is a
star dimension *and* a key flag; the test checks it equals the rule spelled out status by status.

## The rows

| File | What it holds |
|---|---|
| `kinds.csv` | 10 entity kinds: member segments, claim lines, fills, member conditions, situations, eligibility episodes, biomarker results, member-years, providers, counties. Table, key, grain, home folder |
| `attrs.csv` | 103 attributes, one row per column: type, unit, allowed values (literal or read from a reference table), code set and transform (for `modules/layout`), `key_of`, approval, **level** (`virtual`, `loaded`, `field`, from data-io's `levels.csv`), **use** (`everyday` or `rare`) and sensitivity. A biomarker's value lands on its own attribute (`when` column), so a member never tested simply has no row |
| `fields.csv` | Measures and levels: dollars, counts, PMPM ratios, service month/quarter/year, ICD-10 category and chapter, condition tier, medicine tier. **Default rule:** every attribute at level `field` also gets a plain field (keys and numbers as attributes, the rest as dimensions). `load.py` reports the total field count |
| `derived.csv` | Derived attributes, each one SQL rule over the store, admitted as *inferred* rows under the named policy in `settings.csv` |
| `flags.csv` | 22 key flags, in the key set grammar |
| `joins.csv`, `pairings.csv`, `notes.csv` | relationships, use-with and avoid-with rules, and how-to-use / caveat / breaks notes for the field pages |
| `dimvals.csv`, `icd10_chapters.csv`, `code_lists.csv` | where value pages and parent levels come from (reference tables, ICD-10 chapter ranges, the short ED list) |
| `surfaces.csv`, `questions.csv`, `settings.csv` | which shapes to generate, the witness and showcase questions, times and names |

`load.py` only interprets those rows (dictionary, data, the segment builder, derivation, model, surfaces, flags,
questions); `test_layer.py` checks them.

## Rarely used, but worth having

Marked `use=rare` in `attrs.csv` and `derived.csv`, and filed twice: in their home folder and under
**Rarely used/**. They are the fields most layers leave out:

- **Rare and less common conditions** (`../spec/rare_conditions.csv`, 22 rows): cystic fibrosis, sickle cell disease,
  hemophilia A, ALS, Huntington's, PKU, Gaucher, Duchenne, lupus, MS, type 1 diabetes, ESRD, HIV, Down syndrome, spina
  bifida, opioid use disorder, autism, Crohn's, hepatitis C, PAH, myasthenia gravis, narcolepsy. Each brings its own
  specialist visits, ED use, stays, a service (dialysis, infusion, home health...) and often a specialty medicine. In
  the sample they are 4% of member-years and 31% of total cost.
- **Situations** (`../spec/situations.csv`): pregnancy (prenatal visits, then a delivery stay), homelessness, food
  insecurity, foster care, kidney transplant status, wheelchair and ventilator dependence. Social needs are coded
  rarely; the notes say a blank never means "no need".
- **Biomarkers gathered for only some members** (`../spec/biomarkers.csv`, 12): HbA1c (one per paid test claim, so a
  diabetic who skipped the test has none), eGFR, LDL, BMI (preventive visits only), systolic pressure, PHQ-9
  (restricted), HIV viral load and CD4 (restricted), FEV1, hemoglobin, factor VIII activity, and a BRCA genetic test
  (restricted, categorical).
- **Eligibility statuses** (`../spec/eligibility.csv`, 12): retroactive coverage (Medicaid's up to three months back,
  and newborns added back to birth), full and partial duals, other coverage paying first, COBRA, long-term care
  residents, hospice, ESRD, premium grace periods, Medicaid renewals pending, presumptive eligibility in pregnancy.
- **Claim detail**: second diagnosis, place of service, revenue code, length of stay, the line an adjustment corrects.

## Derived fields

On claim lines: `lag_days`, `avoidable_ed`, `readmit_30d`, `in_retro_period`, `reprocessed_denial`, `out_of_county`.

Q13 uses the restricted `has_result=yes` filter for both counts. Without it, reading IDs and members include recorded events with held values. Group by `reading_year` for annual reach. Restricted reviewers can filter on `has_result=no` to find recorded readings without approved values. A biomarker with no readings has no such row.

On biomarker results: `result_flag` (low, in range, high, watch). On conditions and fills: the tier as a row, so a
flag can ask for "any rare condition" in one atom. On member-years: `total_cost`, `cost_band` (top 1%, 5%, 20%),
`high_cost_year`, `rising_cost`, `frequent_ed`, `rx_classes`, `polypharmacy`, `specialty_rx_allowed`, `rare_conditions`,
`biomarkers_measured`, `a1c_last`, `a1c_control` (diabetics only, with `not_measured` as a value), `egfr_stage`
(KDIGO G1-G5), `bmi_class`, `bp_control`, `continuous_12`, `coverage_segments`, `gap_months`, `returned_after_gap`, `complex_months`,
`retro_months`, `dual_months`, `age`, `social_need`.

Q07 and Q19 both sum 2025 medical allowed dollars by service. Q07 includes members who ranked in the top 5%
in any sample year ($4,005,897.93). Q19 requires that rank in 2025 ($3,813,680.10). Both rank by medical plus
pharmacy allowed dollars. The `high_cost_year` rule returns the year only for a qualifying member-year.
When adapting Q19 to another year, change both the service year and the qualifying year.

## Key flags (1,500-member sample, 2024-2025)

| Flag | Members |
|---|---:|
| Complex eligibility (stored on segments) | 188 |
| Complex eligibility, spelled out status by status | 188 (the same keys) |
| Had retroactive coverage / retro claims reprocessed | 36 / 35 |
| Dual eligible / another plan pays first / hospice / renewal pending | 43 / 56 / 13 / 108 |
| Rare condition / less common condition / rare and complex | 16 / 45 / 3 |
| HbA1c over 9 once / diabetes with no HbA1c result / eGFR under 15 | 20 / 13 / 4 |
| Pregnancy / social need coded | 12 / 89 |
| Top 5% cost / four or more ED visits / cost rising fast / specialty medicine / left and came back | 113 / 6 / 130 / 29 / 111 |
| Pathogenic BRCA variant | refused for the internal audience (restricted) |

December 16 snapshot (before the return rule changed) with each atom's own count: [`results/2026-12-16-sample-flags.csv`](results/2026-12-16-sample-flags.csv).
All six generated surfaces passed their witness: [`results/2026-12-16-sample-witness.csv`](results/2026-12-16-sample-witness.csv).

## What building it found

- **A kernel bug, fixed.** The wide view and wide table read a span's end as exclusive, so a claim on a member's last
  covered day (dialysis on 31 January, the last day of a segment) was filed under "(none on anchor date)" there while
  the tall store filed it correctly. The star's witness caught it the first time the dated dimension had month-end
  segments. `kernel/semantic_layer.py` now uses the one interval contract (`covers_day`) there too, and
  `kernel/test_semantic_layer.py` t24 fails on the old line.
- **A key name shared by seven kinds makes `via(~member_key/...)` ambiguous** (the grammar has no way to say which
  kind's member key). Each kind now has its own: `claim_member`, `fill_member`, `cond_member`, `situation_member`,
  `episode_member`, `reading_member`, `year_member`. That's also truer to C8: "the member on the claim line" and "the
  member this year is about" are different meanings.
- **The pop health view misses reprocessed retro visits.** It counts original lines only, and a retro visit's original
  was denied. `reprocessed_denial` finds them; the note on `retro_status` says so.
- **One condition, two codes.** Multiple sclerosis is G35 until 2025-09-30 and G35.A after (the FY2026 split,
  `../spec/code_changes.csv`). Grouping by `condition` or `dx1_category` keeps one series.
- **`via()` without a comparison walks every part as a step**, so "has any HbA1c result" is written
  `via(~reading_member/hba1c_pct) >= 0`, and `in` isn't available after `via()`, so "top 1% or 5%" is two atoms.

## Run it

```
python ../build.py --out /tmp/cv                         # the sample tables (1,500 members), or use ../tables
python load.py --tables /tmp/cv --store /tmp/cv/layer.db # dictionary, data, model, derived, surfaces, witnesses, flags, questions
python test_layer.py --rows                              # the rows alone, seconds
python test_layer.py                                     # build, load, check: about six minutes
```

`load.py` writes `out/flags.csv`, `out/witness.csv`, `out/questions.json` (19 questions: which surface answered, the
rows) and `out/model.json` (the exported model plus flags and derived rows, for an interface).

## Limits

- The kernel run is the 1,500-member sample (about 800,000 tall rows, four to five minutes on four cores; the star's
  generator looks each claim up one at a time). The 120,000-member tables are built by the same rows (`../build.py
  --members 120000`) and kept in the team's project files; loading them through the kernel hasn't been run.
- Key flags read every span a member ever had unless asked with a day (`valid_on`).
- Derived rows are rebuilt whole; they aren't yet re-derived when one input row changes.
- `age` is derived from the restricted `birth_year` and shared at internal: a choice made here, stated in its note.
