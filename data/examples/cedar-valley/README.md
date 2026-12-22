# Cedar Valley Health Plan (invented)

An invented health plan for population health examples: members, month-by-month eligibility, medical claims,
pharmacy fills and chronic conditions, 2024-2025. **Every person, place, provider and dollar is made up** ([how we make synthetic data](../../../docs/33-how-we-make-synthetic-data.md)). Cedar
Valley, its seven counties and its practices don't exist. The codes are real public code sets (ICD-10-CM
diagnoses, CMS place of service, revenue codes) so the data reads like the real thing. There are no procedure
codes, no drug names and nothing about prior authorization, on purpose.

Healthcare examples belong to DERPYBase Enterprise (But still free!); this set is the Studio-sized stand-in.

## How it is made

Everything about the plan is a row in `spec/`: products (Commercial, Medicare Advantage, Medicaid: share, churn,
re-enrollment, paid ratio, ED use), counties (deprivation, cost index, an invented map), age bands, conditions
(ICD-10 code, prevalence by age band, how each lifts visits, ED use and admissions, medicine class, test, 30-day
readmission risk), services, a diagnosis pool, drug classes (cost, adherence), providers per 10,000 members,
the pop health view's columns (`member_year.csv`), quality measure definitions and plants (bad values put in on
purpose). `../claims_synth.py` and `memberyear.py` only interpret those rows. Same rows and member count, same
output, byte for byte.

A second pass, `enrich.py`, adds what only some members have, from its own rows: 22 rare and less-common
conditions (`spec/rare_conditions.csv`: cystic fibrosis, sickle cell, hemophilia A, ALS, MS with the FY2026
G35 to G35.A code split in `code_changes.csv`, ESRD, HIV...), life situations (`situations.csv`: pregnancy,
homelessness, food insecurity, transplant, wheelchair...), complex eligibility episodes (`eligibility.csv`:
retroactive coverage, newborn added back to birth, full and partial duals, COB, COBRA, long-term care, hospice,
ESRD, grace period, renewal, presumptive) and biomarker readings (`biomarkers.csv`, some restricted). It has its
own random stream, so the base tables stay the same. Retro months get claims that are first denied, then paid
after the plan learns of the coverage.

    python build.py                                  # committed sample: 1,500 members (spec settings)
    python build.py --members 120000 --out DIR       # the big set: ~2.3M member-months, ~2.2M claims

The big set (120,000 members) is in the team's project files under `cedar-valley/`, gzipped, not in git.

## Tables

| table | one row per |
|---|---|
| dim_member, dim_provider, dim_county, dim_product, dim_condition, dim_service, dim_dx | member, practice, county, product, condition, service, diagnosis code |
| fact_eligibility | member-month (product, county, practice, age band that month) |
| fact_claim | claim line: dates, service month, diagnoses, allowed/paid/member paid, status paid/denied/reversed, length of stay, adjustments (reverse then replace) |
| fact_rx | pharmacy fill (medicine class, days supply, allowed, paid) |
| fact_member_condition | member with a chronic, less-common or rare condition (dim_condition.tier) |
| fact_member_situation | member in a life situation (pregnancy, housing, food, transplant...) |
| fact_eligibility_status | status episode: retro, dual, COB, hospice..., with the day the plan learned of it |
| fact_biomarker | lab or vital reading (HbA1c, eGFR, LDL, BMI, BP, PHQ-9, viral load, CD4, FEV1, Hgb, factor VIII, BRCA) |
| dim_biomarker, dim_situation, dim_eligibility_status | biomarker, situation, status |
| fact_member_year | pop health view: member-year with months, cost, visits, ED, stays, readmissions, care gaps, adherence (PDC) |

`semantic/measures.csv` names the pop health measures (PMPM, ED and admissions per 1,000, readmission rate,
HbA1c care gap, PDC 80% adherence, preventive visits). A ratio's `per` column names its denominator measure and
`scale` its multiplier.

## The semantic layer

`layer/` is a full DERPYBase semantic layer over these tables, all rows: kinds and attributes, explicit fields and
derived fields (lag days, avoidable ED, 30-day readmits, rising cost, polypharmacy, last HbA1c, eGFR stage...),
22 key flags (complex eligibility, in a retro period, rare condition, never measured, social need...) and 18
questions. `layer/load.py` runs them through the kernel; see `layer/README.md`.

## Holds (planted on purpose)

Claims in a month the member wasn't enrolled (member left blank), negative allowed amounts on original claims,
a diagnosis code that isn't in the code list, paid before the service date, duplicate claims under a new number,
birth years that would make a member over 110, and HbA1c readings sent in mmol/mol instead of percent. Each is in `holds.csv` with its reason; the held value is blank
in the table.
