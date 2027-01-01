# AI extract: Money and use: paid, per member month, admissions, stays
Recipe finance: Money and use: paid, per member month, admissions, stays. Built from the rows of the Gearwell lite complete semantic layer. ALL DATA IS SYNTHETIC (robot members of an invented health plan).
Values live in DuckDB views named below; write SQL over them. Ids in this extract (gw-month.paid, R03, flag:gw-chf-now, HOLD-DATES, S8) are what you cite.
Fits its byte budget | left out to fit: S3 long form (where each field came from)

## S2 Tables
gw-member = SQL view gw_member | grain: one row per member | key: member | The dimension every other table meets on: segment, county, status, newest risk, everything paid 2022 to 2026
gw-month = SQL view gw_month | grain: one row per member and covered month | key: member|month | The star's fact: what the plan paid each covered month, split by setting. Months 2022-01 to 2026-11
gw-year = SQL view gw_year | grain: one row per member and year | key: member|year | Risk score, frailty, chronic conditions and use per member and year: its own grain
gw-stays = SQL view gw_stays | grain: one row per hospital stay | key: member|admitted | Hospital stays with transfers merged: reason, days, way in, back within 30 days

## S3 Fields
gw-member.member | dim | The robot's name and model, the key every other table meets on
gw-member.member_id | label | The plan's own member id
gw-member.sex | dim | From the roster
gw-member.age_band | dim | Age in November 2026 by ten years
gw-member.county | dim | Ohio county (real county codes; places inside are invented)
gw-member.segment | dim | Latest eligibility segment (rate cell)
gw-member.first_segment | dim | Segment when they joined
gw-member.status | dim | Living or died
gw-member.death_year | time | Blank while living
gw-member.pcp | dim | Assigned primary care clinician
gw-member.home_hospital | dim | The hospital they usually use
gw-member.nursing_facility | dim | Blank for robots living at home
gw-member.conditions | measure | conditions | mean | How many chronic conditions they joined with
gw-member.risk_tier | dim | Newest year's tier by risk score
gw-member.risk_score | measure | mean | Newest year's blended CMS-HCC score (1.0 is average)
gw-member.frailty | dim | Newest year's Hospital Frailty Risk Score band
gw-member.member_months | measure | months | sum | Months covered 2022 to 2026
gw-member.paid | measure | USD | sum | Everything paid 2022 to 2026
gw-member.relatives | measure | people | sum | Relatives who are also members
gw-month.member | dim | The robot (meets gw-member)
gw-month.month | time | Month of coverage
gw-month.year | time | Year of the month
gw-month.segment | dim | Rate cell that month
gw-month.living | dim | At home or in a facility that month
gw-month.dual | dim | Medicare-Medicaid dual status that month
gw-month.paid | measure | USD | sum | Everything the plan paid that month (the settings add up to it; drugs are not in it)
gw-month.member_month | measure | months | sum | One per covered month: the denominator of per-member-per-month
gw-month.inpatient | measure | USD | sum | Inpatient paid
gw-month.nursing_home | measure | USD | sum | Skilled nursing paid
gw-month.emergency | measure | USD | sum | ED and observation paid
gw-month.outpatient | measure | USD | sum | Outpatient and dialysis paid
gw-month.doctors | measure | USD | sum | Professional claims paid
gw-month.long_term_care | measure | USD | sum | Medicaid waiver services, custodial nursing home and home health
gw-month.other | measure | USD | sum | Equipment, hospice, crossover and transport
gw-month.drugs | measure | USD | sum | Part D drug cost, paid by the drug plan: shown for context and not part of Paid
gw-year.member | dim | The robot (meets gw-member)
gw-year.year | time | Calendar year
gw-year.risk_score | measure | mean | Blended CMS-HCC score (1.0 is average)
gw-year.pmpm | measure | USD | mean | Each member-year counts equally. For a pooled rate divide total paid by total member months.
gw-year.member_months | measure | months | sum | Months covered that year
gw-year.risk_tier | dim | Tier by risk score that year
gw-year.frailty | dim | Hospital Frailty Risk Score band
gw-year.charlson | measure | points | mean | Charlson comorbidity index
gw-year.chronic_conditions | measure | conditions | mean | CMS chronic condition count
gw-year.admissions | measure | stays | sum | Hospital admissions that year
gw-year.ed_visits | measure | visits | sum | Emergency visits that year
gw-year.nursing_stays | measure | stays | sum | Skilled nursing stays that year
gw-stays.member | dim | The robot (meets gw-member)
gw-stays.admitted | time | Admission date
gw-stays.month | time | Month admitted
gw-stays.hospital | dim | Where the stay began
gw-stays.reason | dim | Why they were admitted
gw-stays.paid | measure | USD | sum | Paid for the stay
gw-stays.days | measure | days | mean | Length of stay
gw-stays.way_in | dim | Through the emergency department or planned
gw-stays.readmitted | dim | Back in hospital within 30 days
gw-stays.lace | measure | points | mean | Readmission risk score at discharge
gw-stays.stays | measure | stays | sum | One per stay

## S4 Rules
R01 [gw-month.paid] Paid is everything the plan paid that month. Drug cost (gw-month.drugs) is NOT in it; total cost with drugs = paid + drugs (why: Part D drugs are paid by the drug plan, so the layer keeps them beside paid for context, not inside it)
R02 [gw-year.risk_score|gw-member.risk_score] Risk score is averaged, never added up (why: A score of 1.0 means average; a sum of scores means nothing)
R03 [gw-year.pmpm] Paid per member month for a group = sum(paid) / sum(member_month) from gw-month. Never average gw-year.pmpm across members or years (why: A mean of per-member rates weights a 1-month member like a 12-month member)
R04 [gw-month|gw-year|gw-stays] Two facts at their own grains meet the member first: add each up to member (or to the group) in its own subquery, then combine. Never join gw_month to gw_year or gw_stays row by row before adding (why: Joining months to years or stays repeats each row once per partner row (a chasm trap), so sums grow)
R07 [gw-month] Coverage months run 2022-01 to 2026-11. Anything outside that range is not recorded: say so, don't estimate (why: December 2026 is still in run-out; no month row exists for it)
R09 [gw-member.member|gw-member.member_id] member is the robot's display name (name and model); member_id (GW......) is the plan's id. gw-trail and gw-suspects carry member_id; join to gw_member on member_id (why: Two names for one key; the trail keys on the plan's id)
R10 [(any)] If the layer does not record something (income, race, diagnoses outside gw-facts, forecasts), answer that it is not recorded; never guess a value (why: A confident made-up answer is worse than a refusal the person can act on)
R11 [gw-stays.readmitted] readmitted holds the text 'Back within 30 days' or 'Not back'; a readmission rate = stays back / all stays (why: Values are labels, not 0/1)
R12 [gw-member.status] status is 'Living' or 'Died'; death_year is blank while living (why: Labels, not flags)
R13 [(any)] Dimension values are exact labels (S9 lists the short lists). Match them with =, not LIKE: similar labels are different things (a LIKE on a word also catches longer labels that contain it) (why: r1: models matched 'Pneumonia' with ILIKE and pulled in 'Aspiration pneumonia')

## S5 Joins
gw_month_member: gw_month -> gw_member on member=member (many to one) | Every member month belongs to one member (the star's main arm)
gw_year_member: gw_year -> gw_member on member=member (many to one) | Member years meet the same key at their own grain: risk is never added up across months
gw_stays_member: gw_stays -> gw_member on member=member (many to one) | Each stay belongs to one member

## S7 Holds
HOLD-DATES: 30 lines held out of every number | reason: through date is before from date | rule R08
HOLD-NEGATIVE-PAID: 78 lines held out of every number | reason: an original claim can't pay a negative amount | rule R08

## S9 Values
gw-member.sex values: Female; Male
gw-member.age_band values: 100s; 20s; 30s; 40s; 50s; 60s; 70s; 80s; 90s
gw-member.county values: Butler; Cuyahoga; Franklin; Greene; Hamilton; Licking; Lorain; Lucas; Mahoning; Montgomery; Stark; Summit
gw-member.segment values: Aged robots living in the community; Aged robots on a home and community waiver; Blind or low-vision robots; Disabled robots under 65 in the community; Long-stay nursing facility residents
gw-member.first_segment values: Aged robots living in the community; Aged robots on a home and community waiver; Blind or low-vision robots; Disabled robots under 65 in the community; Long-stay nursing facility residents
gw-member.status values: Died; Living
gw-member.home_hospital values: Boltwick General Repair Hospital; Brasston Regional Circuit Hospital; Circuit Creek Regional Circuit Hospital; Copperbrook General Repair Hospital; Gaskette General Repair Hospital; Nickel Grove General Repair Hospital; Pulley Hill Regional Circuit Hospital; Ratchet Bend General Repair Hospital; Saint Ada Medical Works; Saint Babbage Medical Works; Saint Hopper Medical Works; Saint Tesla Medical Works; Saint Turing Medical Works; Wireford General Repair Hospital
gw-member.risk_tier values: 1 lower half; 2 middle 30%; 3 next 15%; 4 top 5%
gw-member.frailty values: high; intermediate; low
gw-month.segment values: Aged robots living in the community; Aged robots on a home and community waiver; Blind or low-vision robots; Disabled robots under 65 in the community; Long-stay nursing facility residents
gw-month.living values: At home; In a facility
gw-month.dual values: Dual 03; Dual 08; Full dual
gw-year.risk_tier values: 1 lower half; 2 middle 30%; 3 next 15%; 4 top 5%
gw-year.frailty values: high; intermediate; low
gw-stays.hospital values: Boltwick General Repair Hospital; Brasston Regional Circuit Hospital; Circuit Creek Regional Circuit Hospital; Copperbrook General Repair Hospital; Dynamo Heights Behavioral Firmware Center; Faraway Lakes Repair Hospital; Gaskette General Repair Hospital; Nickel Grove General Repair Hospital; Pulley Hill Regional Circuit Hospital; Ratchet Bend Behavioral Firmware Center; Ratchet Bend General Repair Hospital; Saint Ada Medical Works; Saint Babbage Medical Works; Saint Hopper Medical Works; Saint Tesla Medical Works; Saint Turing Medical Works; Wireford General Repair Hospital
gw-stays.reason values: Acute kidney injury; Aspiration pneumonia; COPD flare; Confusion or delirium; Dehydration; Diabetes crisis; Fall injury; GI bleed; Heart failure flare; Hip fracture after a fall; Pneumonia; Psychiatric crisis; REALITY; Sepsis; Skin or ulcer infection; Stroke; Urinary tract infection
gw-stays.way_in values: Planned or direct; Through the ED
gw-stays.readmitted values: Back within 30 days; Not back
