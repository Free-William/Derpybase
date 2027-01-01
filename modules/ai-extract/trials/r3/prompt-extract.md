You answer questions about a health plan's data. Use ONLY the context given. The values are in DuckDB views; you cannot run SQL yourself, so write the SQL that computes the answer and we run it.
For EACH question reply with exactly one JSON object on its own line, no other text:
{"q": "Q01", "sql": "one DuckDB SELECT that returns the answer in its first column of its first row (or empty)", "answer": "your answer in plain words or a number (or empty)", "cites": ["ids or names from the context you relied on"], "refuse": "if the data cannot answer it, say why here (otherwise empty)"}
If the context does not record what is asked, put the reason in refuse and leave sql and answer empty. Do not guess.

==================== CONTEXT ====================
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
gw-year.pmpm | measure | USD | mean | That year's paid divided by its member months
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

==================== QUESTIONS (answer each from the context just above) ====================
G01: What was the total cost including Part D drugs (in USD, rounded to 2 decimal places) across all Full dual member months in 2026?
G02: What was the paid per member month (PMPM, in USD rounded to 2 decimal places, excluding Part D drugs) for covered months in 2025 in the 'Long-stay nursing facility residents' segment?
G03: How much did the plan pay (in USD rounded to 2 decimal places, excluding Part D drugs) in 2023 for covered months when members were in the 'Long-stay nursing facility residents' rate cell?
G04: Among Cuyahoga county members with a 2024 coverage year, what was their mean 2024 CMS-HCC risk score (rounded to 4 decimal places)?
G05: What was total plan paid (in USD) for December 2026 (month 2026-12) across all members?

==================== CONTEXT ====================
# AI extract: Who: members picked by conditions, risk factors or relatives, and what they cost
Recipe cohorts: Who: members picked by conditions, risk factors or relatives, and what they cost. Built from the rows of the Gearwell lite complete semantic layer. ALL DATA IS SYNTHETIC (robot members of an invented health plan).
Values live in DuckDB views named below; write SQL over them. Ids in this extract (gw-month.paid, R03, flag:gw-chf-now, HOLD-DATES, S8) are what you cite.
Fits its byte budget | left out to fit: S3 long form (where each field came from), S5 Joins, S9 Values

## S2 Tables
gw-member = SQL view gw_member | grain: one row per member | key: member | The dimension every other table meets on: segment, county, status, newest risk, everything paid 2022 to 2026
gw-month = SQL view gw_month | grain: one row per member and covered month | key: member|month | The star's fact: what the plan paid each covered month, split by setting. Months 2022-01 to 2026-11
gw-year = SQL view gw_year | grain: one row per member and year | key: member|year | Risk score, frailty, chronic conditions and use per member and year: its own grain
gw-facts = SQL view gw_facts | grain: one row per member and fact | key: member|kind|fact | The tall side: chronic conditions, risk factors (HCCs), care events, risk tiers, frailty, with years seen
gw-family = SQL view gw_family | grain: one row per member and relative (each pair listed both ways) | key: member|relative | Relatives who are also members: a network
gw-care = SQL view gw_care | grain: one row per member and care-team role | key: member|role | Each member's primary care doctor, home hospital and nursing home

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
gw-year.pmpm | measure | USD | mean | That year's paid divided by its member months
gw-year.member_months | measure | months | sum | Months covered that year
gw-year.risk_tier | dim | Tier by risk score that year
gw-year.frailty | dim | Hospital Frailty Risk Score band
gw-year.charlson | measure | points | mean | Charlson comorbidity index
gw-year.chronic_conditions | measure | conditions | mean | CMS chronic condition count
gw-year.admissions | measure | stays | sum | Hospital admissions that year
gw-year.ed_visits | measure | visits | sum | Emergency visits that year
gw-year.nursing_stays | measure | stays | sum | Skilled nursing stays that year
gw-facts.member | dim | The robot (meets gw-member)
gw-facts.kind | dim | Chronic condition, risk factor, care event, risk tier or frailty
gw-facts.fact | dim | What is known
gw-facts.first_seen | time | First year the fact was seen
gw-facts.last_seen | time | Latest year the fact was seen
gw-facts.years | measure | years | sum | In how many years it was seen
gw-facts.recency | dim | Current (seen 2025 or later) or earlier
gw-facts.facts | measure | facts | sum | One per fact (add up to count members with it)
gw-family.member | dim | One end (meets gw-member)
gw-family.relative | dim | The relative, also a member (meets gw-member in a second role)
gw-family.relationship | dim | Sibling, cousin or former spouse
gw-family.state | dim | Active, or the day it ended
gw-family.relative_hospital | dim | Whether the relative ever had a hospital stay
gw-family.relative_segment | dim | The relative's latest segment
gw-family.links | measure | links | sum | One per member and relative (each pair is listed both ways)
gw-care.member | dim | The robot (meets gw-member)
gw-care.care_team | dim | The doctor, hospital or nursing home
gw-care.role | dim | Primary care doctor, home hospital or nursing home
gw-care.county | dim | The member's county
gw-care.links | measure | links | sum | One per member and role

## S4 Rules
R01 [gw-month.paid] Paid is everything the plan paid that month. Drug cost (gw-month.drugs) is NOT in it; total cost with drugs = paid + drugs (why: Part D drugs are paid by the drug plan, so the layer keeps them beside paid for context, not inside it)
R02 [gw-year.risk_score|gw-member.risk_score] Risk score is averaged, never added up (why: A score of 1.0 means average; a sum of scores means nothing)
R03 [gw-year.pmpm] Paid per member month for a group = sum(paid) / sum(member_month) from gw-month. Never average gw-year.pmpm across members or years (why: A mean of per-member rates weights a 1-month member like a 12-month member)
R04 [gw-month|gw-year|gw-stays] Two facts at their own grains meet the member first: add each up to member (or to the group) in its own subquery, then combine. Never join gw_month to gw_year or gw_stays row by row before adding (why: Joining months to years or stays repeats each row once per partner row (a chasm trap), so sums grow)
R05 [gw-facts|gw-family|gw-care] Tall and network tables filter members through the member key as a key set: WHERE member IN (SELECT member FROM ...). Never join them into a sum (why: A member with three facts or two relatives would be counted three or two times (a fan trap))
R06 [gw-family] Each relative pair is listed twice (A to B and B to A). Count pairs as rows / 2, or where member < relative (why: The network table is symmetric on purpose so either end can filter)
R07 [gw-month] Coverage months run 2022-01 to 2026-11. Anything outside that range is not recorded: say so, don't estimate (why: December 2026 is still in run-out; no month row exists for it)
R09 [gw-member.member|gw-member.member_id] member is the robot's display name (name and model); member_id (GW......) is the plan's id. gw-trail and gw-suspects carry member_id; join to gw_member on member_id (why: Two names for one key; the trail keys on the plan's id)
R10 [(any)] If the layer does not record something (income, race, diagnoses outside gw-facts, forecasts), answer that it is not recorded; never guess a value (why: A confident made-up answer is worse than a refusal the person can act on)
R12 [gw-member.status] status is 'Living' or 'Died'; death_year is blank while living (why: Labels, not flags)
R13 [(any)] Dimension values are exact labels (S9 lists the short lists). Match them with =, not LIKE: similar labels are different things (a LIKE on a word also catches longer labels that contain it) (why: r1: models matched 'Pneumonia' with ILIKE and pulled in 'Aspiration pneumonia')

## S6 Key flags
flag:gw-chf-now "Heart failure (current)": member IN (SELECT member FROM gw_facts WHERE kind = 'Chronic condition' AND fact = 'Heart Failure and Non-Ischemic Heart Disease' AND recency = 'Current') | A chronic condition seen in 2025 or 2026 on the tall side
flag:gw-hcc-2026 "Any risk factor (HCC) in payment year 2026": member IN (SELECT member FROM gw_facts WHERE kind = 'Risk factor (HCC)' AND last_seen >= 2026) | Members with at least one HCC counted for 2026
flag:gw-relative-hosp "A relative in the plan was in hospital": member IN (SELECT member FROM gw_family WHERE relative_hospital = 'Was in hospital' AND state = 'Active') | From the network: the multi-hop question (my relative's stay) answered as a key set on me
flag:gw-frail-high "High frailty in any year": member IN (SELECT member FROM gw_facts WHERE kind = 'Frailty' AND fact = 'high') | From the tall side's frailty rows
flag:gw-flu "Flu shot on record": member IN (SELECT member FROM gw_facts WHERE kind = 'Care event' AND fact = 'Flu shot') | Members with a flu shot in the registry or claims, from the tall side

==================== QUESTIONS (answer each from the context just above) ====================
G06: How many hospital stays had the admission reason 'Fall injury'?
G07: How many distinct active relative pairs exist in the plan's family network?
G08: What is the 30-day hospital readmission rate (stays back within 30 days divided by all stays, expressed as a percentage from 0 to 100 rounded to 2 decimal places) for stays admitted 'Through the ED'?
G09: How many distinct members have current heart failure (seen in 2025 or later) and also have a flu shot on record?
G10: How many Living members had high frailty in any year?

==================== CONTEXT ====================
# AI extract: Where values came from, what changed and what was held
Recipe lineage: Where values came from, what changed and what was held. Built from the rows of the Gearwell lite complete semantic layer. ALL DATA IS SYNTHETIC (robot members of an invented health plan).
Values live in DuckDB views named below; write SQL over them. Ids in this extract (gw-month.paid, R03, flag:gw-chf-now, HOLD-DATES, S8) are what you cite.
Fits its byte budget

## S2 Tables
gw-member = SQL view gw_member | grain: one row per member | key: member | The dimension every other table meets on: segment, county, status, newest risk, everything paid 2022 to 2026
gw-trail = SQL view gw_trail | grain: one row per event in a member's data history | key: member_id|learned|ref | Lineage receipts: where every value came from (feed, file, line), what changed after the fact, what the gate held and why
gw-suspects = SQL view gw_suspects | grain: one row per member worth a closer look | key: member_id | Counts of reality flags, gate holds, after-the-fact changes and planted tests per member

## S3 Fields
gw-member.member | dim | The robot's name and model, the key every other table meets on | from members.first_name + last_name + model
gw-member.member_id | label | The plan's own member id | from members.member_id
gw-member.sex | dim | From the roster | from members.sex
gw-member.age_band | dim | Age in November 2026 by ten years | from members.dob
gw-member.county | dim | Ohio county (real county codes; places inside are invented) | from members.county_fips
gw-member.segment | dim | Latest eligibility segment (rate cell) | from members.segment_last
gw-member.first_segment | dim | Segment when they joined | from members.segment_first
gw-member.status | dim | Living or died | from members.death_date
gw-member.death_year | time | Blank while living | from members.death_date
gw-member.pcp | dim | Assigned primary care clinician | from members.pcp_clinician
gw-member.home_hospital | dim | The hospital they usually use | from members.home_hospital
gw-member.nursing_facility | dim | Blank for robots living at home | from members.nursing_facility
gw-member.conditions | measure | unit conditions | adds up by mean | How many chronic conditions they joined with | from members.conditions
gw-member.risk_tier | dim | Newest year's tier by risk score | from member_year.risk_tier
gw-member.risk_score | measure | adds up by mean | Newest year's blended CMS-HCC score (1.0 is average) | from member_year.risk_score
gw-member.frailty | dim | Newest year's Hospital Frailty Risk Score band | from member_year.hfrs_band
gw-member.member_months | measure | unit months | adds up by sum | Months covered 2022 to 2026 | from member_year.member_months
gw-member.paid | measure | unit USD | adds up by sum | Everything paid 2022 to 2026 | from member_year.total_paid
gw-member.relatives | measure | unit people | adds up by sum | Relatives who are also members | from relationships
gw-trail.member | dim | The robot (name and model) | from members
gw-trail.member_id | label | The plan's member id (meets gw-member.member_id) | from members.member_id
gw-trail.learned | time | Month of the data drop that told us | from (drop)
gw-trail.day | time | The day the event is about (blank when not dated) | from (varies)
gw-trail.stage | dim | stage (file arrived), conform, admit, gate, analytic, risk, reality, layer, planted | from (built)
gw-trail.kind | dim | What happened: arrived, claim arrived, claim cancelled, claim replaced, believed then (an older value superseded), held, flagged, merged id, risk differs, ... | from (built)
gw-trail.what | dim | The event in plain words | from (built)
gw-trail.feed | dim | The feed it came in on (MCD_ROSTER, CCLF1, CCLF7, ...) | from (staging)
gw-trail.file | dim | The exact file name | from (staging)
gw-trail.line | dim | The line in that file | from (staging)
gw-trail.before | dim | Value before the change | from (admit)
gw-trail.after | dim | Value after the change | from (admit)
gw-trail.status | dim | kept, superseded, cancelled, hold (out of every number), note, open, merged, planted | from (built)
gw-trail.ref | dim | The claim key, the hold rule (HOLD-DATES, HOLD-NEGATIVE-PAID) or the planted case | from (built)
gw-trail.events | measure | unit events | adds up by sum | One per event | from (built)
gw-suspects.member_id | label | The plan's member id | from members.member_id
gw-suspects.gate_holds | measure | unit lines | adds up by sum | Every gate event for this member: lines held (status hold) AND notes the gate wrote (NOTE-MSP, NOTE-OFF-ROSTER, NOTE-AGED-UNDER-65, status note). For held lines only, count gw_trail status = hold | from gw-trail
gw-suspects.changed_after_the_fact | measure | unit values | adds up by sum | Values that a later drop changed | from gw-trail
gw-suspects.why | dim | Plain-words reasons | from (built)

## S4 Rules
R02 [gw-year.risk_score|gw-member.risk_score] Risk score is averaged, never added up (why: A score of 1.0 means average; a sum of scores means nothing)
R08 [gw-trail] Lines the gate held (gw-trail stage = gate, kind = held, status = hold) are out of every number. Their reason is in 'what' and the rule id in 'ref' (why: Held is not dropped and not guessed: it is visible with its reason and kept out of totals)
R09 [gw-member.member|gw-member.member_id] member is the robot's display name (name and model); member_id (GW......) is the plan's id. gw-trail and gw-suspects carry member_id; join to gw_member on member_id (why: Two names for one key; the trail keys on the plan's id)
R10 [(any)] If the layer does not record something (income, race, diagnoses outside gw-facts, forecasts), answer that it is not recorded; never guess a value (why: A confident made-up answer is worse than a refusal the person can act on)
R12 [gw-member.status] status is 'Living' or 'Died'; death_year is blank while living (why: Labels, not flags)
R13 [(any)] Dimension values are exact labels (S9 lists the short lists). Match them with =, not LIKE: similar labels are different things (a LIKE on a word also catches longer labels that contain it) (why: r1: models matched 'Pneumonia' with ILIKE and pulled in 'Aspiration pneumonia')

## S5 Joins
gw_trail_member: gw_trail -> gw_member on member_id=member_id (many to one) | Every trail event belongs to one member (on the plan's id)
gw_suspects_member: gw_suspects -> gw_member on member_id=member_id (one to one) | One summary row per member worth a look

## S7 Holds
HOLD-DATES: 30 lines held out of every number | reason: through date is before from date | rule R08
HOLD-NEGATIVE-PAID: 78 lines held out of every number | reason: an original claim can't pay a negative amount | rule R08

## S8 Receipts
Every value can be followed back: gw_trail holds one row per event in a member's data history, keyed by member_id (GW......).
To trace a member: SELECT learned, stage, kind, what, feed, file, line, before, after, status, ref FROM gw_trail WHERE member_id = '...' ORDER BY learned.
stage = 'stage' and kind = 'arrived' is the roster file that first listed the member (feed MCD_ROSTER, file and line given).
kind = 'believed then' (status superseded) is a value a later drop changed: before and after are both kept, so a past answer can be replayed.
kind = 'claim cancelled' / 'claim replaced' are claim versions; only the newest version counts in paid.
Example: member GW007218 arrived on file GWIC_834_FULL_202505.csv line 241 (2025-05); claim D|3Q71MA0AH20|... was believed 49.95 until the 2025-09 drop changed it to 38.42.
gw_suspects sums these per member (gate_holds, changed_after_the_fact, ...): a quick way to count, the trail is the receipt.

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
gw-trail.stage values: admit; analytic; conform; gate; layer; planted; reality; risk; stage
gw-trail.kind values: arrived; believed then; claim arrived; claim cancelled; claim replaced; coverage ended; flagged; held; in Studio; merged id; noted; planted test; risk differs; roster changed; stay built
gw-trail.feed values: CCLF; CCLF1; CCLF2; CCLF5; CCLF6; CCLF7; CCLF8; CCLF9; CMS_RISK; MCD_CLAIMS; MCD_ROSTER; gw-member
gw-trail.status values: cancelled; hold; kept; merged; note; open; planted; superseded
gw-suspects.why values: changed after the fact; held at the gate; held at the gate, changed after the fact; held at the gate, risk score disagrees with CMS, changed after the fact; impossible together; impossible together, changed after the fact; impossible together, held at the gate, changed after the fact; impossible together, held at the gate, risk score disagrees with CMS, changed after the fact; impossible together, risk score disagrees with CMS; risk score disagrees with CMS; risk score disagrees with CMS, changed after the fact; two Medicaid ids, held at the gate, changed after the fact; two Medicaid ids, risk score disagrees with CMS, changed after the fact

==================== QUESTIONS (answer each from the context just above) ====================
G11: How many distinct members had at least one claim line actually held out of every number by the gate (excluding gate notes)?
G12: How many distinct members had at least one line held out of every number under rule HOLD-NEGATIVE-PAID?
G13: What exact file line number on feed MCD_ROSTER first listed member GW005558 when they arrived?
G14: For member GW004121 and claim ref 'claim:B|070629372498|2025-09-19|2025-09-19|1017548771|GWEM222|', what paid amount (in USD rounded to 2 decimal places) did the store believe BEFORE the 2026-01 drop superseded it?
G15: What is the combined 2022 to 2026 total plan paid (in USD rounded to 2 decimal places, excluding Part D drugs) for members who had a merged Medicaid ID in gw_trail?

==================== CONTEXT ====================
# AI extract: Everything (no task scoping)
Recipe full: Everything (no task scoping). Built from the rows of the Gearwell lite complete semantic layer. ALL DATA IS SYNTHETIC (robot members of an invented health plan).
Values live in DuckDB views named below; write SQL over them. Ids in this extract (gw-month.paid, R03, flag:gw-chf-now, HOLD-DATES, S8) are what you cite.
Fits its byte budget

## S2 Tables
gw-member = SQL view gw_member | grain: one row per member | key: member | The dimension every other table meets on: segment, county, status, newest risk, everything paid 2022 to 2026
gw-month = SQL view gw_month | grain: one row per member and covered month | key: member|month | The star's fact: what the plan paid each covered month, split by setting. Months 2022-01 to 2026-11
gw-year = SQL view gw_year | grain: one row per member and year | key: member|year | Risk score, frailty, chronic conditions and use per member and year: its own grain
gw-stays = SQL view gw_stays | grain: one row per hospital stay | key: member|admitted | Hospital stays with transfers merged: reason, days, way in, back within 30 days
gw-facts = SQL view gw_facts | grain: one row per member and fact | key: member|kind|fact | The tall side: chronic conditions, risk factors (HCCs), care events, risk tiers, frailty, with years seen
gw-family = SQL view gw_family | grain: one row per member and relative (each pair listed both ways) | key: member|relative | Relatives who are also members: a network
gw-care = SQL view gw_care | grain: one row per member and care-team role | key: member|role | Each member's primary care doctor, home hospital and nursing home
gw-trail = SQL view gw_trail | grain: one row per event in a member's data history | key: member_id|learned|ref | Lineage receipts: where every value came from (feed, file, line), what changed after the fact, what the gate held and why
gw-suspects = SQL view gw_suspects | grain: one row per member worth a closer look | key: member_id | Counts of reality flags, gate holds, after-the-fact changes and planted tests per member

## S3 Fields
gw-member.member | dim | The robot's name and model, the key every other table meets on | from members.first_name + last_name + model
gw-member.member_id | label | The plan's own member id | from members.member_id
gw-member.sex | dim | From the roster | from members.sex
gw-member.age_band | dim | Age in November 2026 by ten years | from members.dob
gw-member.county | dim | Ohio county (real county codes; places inside are invented) | from members.county_fips
gw-member.segment | dim | Latest eligibility segment (rate cell) | from members.segment_last
gw-member.first_segment | dim | Segment when they joined | from members.segment_first
gw-member.status | dim | Living or died | from members.death_date
gw-member.death_year | time | Blank while living | from members.death_date
gw-member.pcp | dim | Assigned primary care clinician | from members.pcp_clinician
gw-member.home_hospital | dim | The hospital they usually use | from members.home_hospital
gw-member.nursing_facility | dim | Blank for robots living at home | from members.nursing_facility
gw-member.conditions | measure | unit conditions | adds up by mean | How many chronic conditions they joined with | from members.conditions
gw-member.risk_tier | dim | Newest year's tier by risk score | from member_year.risk_tier
gw-member.risk_score | measure | adds up by mean | Newest year's blended CMS-HCC score (1.0 is average) | from member_year.risk_score
gw-member.frailty | dim | Newest year's Hospital Frailty Risk Score band | from member_year.hfrs_band
gw-member.member_months | measure | unit months | adds up by sum | Months covered 2022 to 2026 | from member_year.member_months
gw-member.paid | measure | unit USD | adds up by sum | Everything paid 2022 to 2026 | from member_year.total_paid
gw-member.relatives | measure | unit people | adds up by sum | Relatives who are also members | from relationships
gw-month.member | dim | The robot (meets gw-member) | from members
gw-month.month | time | Month of coverage | from member_month.month
gw-month.year | time | Year of the month | from member_month.month
gw-month.segment | dim | Rate cell that month | from member_month.segment
gw-month.living | dim | At home or in a facility that month | from member_month.institutional
gw-month.dual | dim | Medicare-Medicaid dual status that month | from member_month.dual_status
gw-month.paid | measure | unit USD | adds up by sum | Everything the plan paid that month (the settings add up to it; drugs are not in it) | from member_month.total_paid
gw-month.member_month | measure | unit months | adds up by sum | One per covered month: the denominator of per-member-per-month | from (built)
gw-month.inpatient | measure | unit USD | adds up by sum | Inpatient paid | from member_month.inpatient
gw-month.nursing_home | measure | unit USD | adds up by sum | Skilled nursing paid | from member_month.snf
gw-month.emergency | measure | unit USD | adds up by sum | ED and observation paid | from member_month.ed_obs
gw-month.outpatient | measure | unit USD | adds up by sum | Outpatient and dialysis paid | from member_month.outpatient + dialysis
gw-month.doctors | measure | unit USD | adds up by sum | Professional claims paid | from member_month.professional
gw-month.long_term_care | measure | unit USD | adds up by sum | Medicaid waiver services, custodial nursing home and home health | from member_month.medicaid_ltss + medicaid_nf + home_health
gw-month.other | measure | unit USD | adds up by sum | Equipment, hospice, crossover and transport | from member_month.dme + hospice + medicaid_crossover + medicaid_transport
gw-month.drugs | measure | unit USD | adds up by sum | Part D drug cost, paid by the drug plan: shown for context and not part of Paid | from member_month.part_d
gw-year.member | dim | The robot (meets gw-member) | from members
gw-year.year | time | Calendar year | from member_year.year
gw-year.risk_score | measure | adds up by mean | Blended CMS-HCC score (1.0 is average) | from member_year.risk_score
gw-year.pmpm | measure | unit USD | adds up by mean | That year's paid divided by its member months | from member_year.pmpm
gw-year.member_months | measure | unit months | adds up by sum | Months covered that year | from member_year.member_months
gw-year.risk_tier | dim | Tier by risk score that year | from member_year.risk_tier
gw-year.frailty | dim | Hospital Frailty Risk Score band | from member_year.hfrs_band
gw-year.charlson | measure | unit points | adds up by mean | Charlson comorbidity index | from member_year.charlson
gw-year.chronic_conditions | measure | unit conditions | adds up by mean | CMS chronic condition count | from member_year.ccw_count
gw-year.admissions | measure | unit stays | adds up by sum | Hospital admissions that year | from member_year.ip_admits
gw-year.ed_visits | measure | unit visits | adds up by sum | Emergency visits that year | from member_year.ed_visits
gw-year.nursing_stays | measure | unit stays | adds up by sum | Skilled nursing stays that year | from member_year.snf_stays
gw-stays.member | dim | The robot (meets gw-member) | from members
gw-stays.admitted | time | Admission date | from discharges.admit_date
gw-stays.month | time | Month admitted | from discharges.admit_date
gw-stays.hospital | dim | Where the stay began | from discharges.facilities
gw-stays.reason | dim | Why they were admitted | from discharges.reason
gw-stays.paid | measure | unit USD | adds up by sum | Paid for the stay | from discharges.paid
gw-stays.days | measure | unit days | adds up by mean | Length of stay | from discharges.los_days
gw-stays.way_in | dim | Through the emergency department or planned | from discharges.via_ed
gw-stays.readmitted | dim | Back in hospital within 30 days | from discharges.readmit_30d
gw-stays.lace | measure | unit points | adds up by mean | Readmission risk score at discharge | from discharges.lace
gw-stays.stays | measure | unit stays | adds up by sum | One per stay | from (built)
gw-facts.member | dim | The robot (meets gw-member) | from members
gw-facts.kind | dim | Chronic condition, risk factor, care event, risk tier or frailty | from (built)
gw-facts.fact | dim | What is known | from ccw.label, hcc_detail.label, measure_events.event, member_year
gw-facts.first_seen | time | First year the fact was seen | from (built)
gw-facts.last_seen | time | Latest year the fact was seen | from (built)
gw-facts.years | measure | unit years | adds up by sum | In how many years it was seen | from (built)
gw-facts.recency | dim | Current (seen 2025 or later) or earlier | from (built)
gw-facts.facts | measure | unit facts | adds up by sum | One per fact (add up to count members with it) | from (built)
gw-family.member | dim | One end (meets gw-member) | from members
gw-family.relative | dim | The relative, also a member (meets gw-member in a second role) | from relatives + households
gw-family.relationship | dim | Sibling, cousin or former spouse | from relatives.relationship
gw-family.state | dim | Active, or the day it ended | from relatives.valid_to
gw-family.relative_hospital | dim | Whether the relative ever had a hospital stay | from discharges
gw-family.relative_segment | dim | The relative's latest segment | from members.segment_last
gw-family.links | measure | unit links | adds up by sum | One per member and relative (each pair is listed both ways) | from (built)
gw-care.member | dim | The robot (meets gw-member) | from members
gw-care.care_team | dim | The doctor, hospital or nursing home | from members.pcp_clinician / home_hospital / nursing_facility
gw-care.role | dim | Primary care doctor, home hospital or nursing home | from (built)
gw-care.county | dim | The member's county | from members.county_fips
gw-care.links | measure | unit links | adds up by sum | One per member and role | from (built)
gw-trail.member | dim | The robot (name and model) | from members
gw-trail.member_id | label | The plan's member id (meets gw-member.member_id) | from members.member_id
gw-trail.learned | time | Month of the data drop that told us | from (drop)
gw-trail.day | time | The day the event is about (blank when not dated) | from (varies)
gw-trail.stage | dim | stage (file arrived), conform, admit, gate, analytic, risk, reality, layer, planted | from (built)
gw-trail.kind | dim | What happened: arrived, claim arrived, claim cancelled, claim replaced, believed then (an older value superseded), held, flagged, merged id, risk differs, ... | from (built)
gw-trail.what | dim | The event in plain words | from (built)
gw-trail.feed | dim | The feed it came in on (MCD_ROSTER, CCLF1, CCLF7, ...) | from (staging)
gw-trail.file | dim | The exact file name | from (staging)
gw-trail.line | dim | The line in that file | from (staging)
gw-trail.before | dim | Value before the change | from (admit)
gw-trail.after | dim | Value after the change | from (admit)
gw-trail.status | dim | kept, superseded, cancelled, hold (out of every number), note, open, merged, planted | from (built)
gw-trail.ref | dim | The claim key, the hold rule (HOLD-DATES, HOLD-NEGATIVE-PAID) or the planted case | from (built)
gw-trail.events | measure | unit events | adds up by sum | One per event | from (built)
gw-suspects.member_id | label | The plan's member id | from members.member_id
gw-suspects.gate_holds | measure | unit lines | adds up by sum | Every gate event for this member: lines held (status hold) AND notes the gate wrote (NOTE-MSP, NOTE-OFF-ROSTER, NOTE-AGED-UNDER-65, status note). For held lines only, count gw_trail status = hold | from gw-trail
gw-suspects.changed_after_the_fact | measure | unit values | adds up by sum | Values that a later drop changed | from gw-trail
gw-suspects.why | dim | Plain-words reasons | from (built)

## S4 Rules
R01 [gw-month.paid] Paid is everything the plan paid that month. Drug cost (gw-month.drugs) is NOT in it; total cost with drugs = paid + drugs (why: Part D drugs are paid by the drug plan, so the layer keeps them beside paid for context, not inside it)
R02 [gw-year.risk_score|gw-member.risk_score] Risk score is averaged, never added up (why: A score of 1.0 means average; a sum of scores means nothing)
R03 [gw-year.pmpm] Paid per member month for a group = sum(paid) / sum(member_month) from gw-month. Never average gw-year.pmpm across members or years (why: A mean of per-member rates weights a 1-month member like a 12-month member)
R04 [gw-month|gw-year|gw-stays] Two facts at their own grains meet the member first: add each up to member (or to the group) in its own subquery, then combine. Never join gw_month to gw_year or gw_stays row by row before adding (why: Joining months to years or stays repeats each row once per partner row (a chasm trap), so sums grow)
R05 [gw-facts|gw-family|gw-care] Tall and network tables filter members through the member key as a key set: WHERE member IN (SELECT member FROM ...). Never join them into a sum (why: A member with three facts or two relatives would be counted three or two times (a fan trap))
R06 [gw-family] Each relative pair is listed twice (A to B and B to A). Count pairs as rows / 2, or where member < relative (why: The network table is symmetric on purpose so either end can filter)
R07 [gw-month] Coverage months run 2022-01 to 2026-11. Anything outside that range is not recorded: say so, don't estimate (why: December 2026 is still in run-out; no month row exists for it)
R08 [gw-trail] Lines the gate held (gw-trail stage = gate, kind = held, status = hold) are out of every number. Their reason is in 'what' and the rule id in 'ref' (why: Held is not dropped and not guessed: it is visible with its reason and kept out of totals)
R09 [gw-member.member|gw-member.member_id] member is the robot's display name (name and model); member_id (GW......) is the plan's id. gw-trail and gw-suspects carry member_id; join to gw_member on member_id (why: Two names for one key; the trail keys on the plan's id)
R10 [(any)] If the layer does not record something (income, race, diagnoses outside gw-facts, forecasts), answer that it is not recorded; never guess a value (why: A confident made-up answer is worse than a refusal the person can act on)
R11 [gw-stays.readmitted] readmitted holds the text 'Back within 30 days' or 'Not back'; a readmission rate = stays back / all stays (why: Values are labels, not 0/1)
R12 [gw-member.status] status is 'Living' or 'Died'; death_year is blank while living (why: Labels, not flags)
R13 [(any)] Dimension values are exact labels (S9 lists the short lists). Match them with =, not LIKE: similar labels are different things (a LIKE on a word also catches longer labels that contain it) (why: r1: models matched 'Pneumonia' with ILIKE and pulled in 'Aspiration pneumonia')

## S5 Joins
gw_month_member: gw_month -> gw_member on member=member (many to one) | Every member month belongs to one member (the star's main arm)
gw_year_member: gw_year -> gw_member on member=member (many to one) | Member years meet the same key at their own grain: risk is never added up across months
gw_stays_member: gw_stays -> gw_member on member=member (many to one) | Each stay belongs to one member
gw_facts_member: gw_facts -> gw_member on member=member (many to one) | The tall side hangs off the member key, so any fact (heart failure since 2023, a flu shot) filters the star
gw_family_member: gw_family -> gw_member on member=member (many to one) | The link's own end
gw_family_relative: gw_family -> gw_member on relative=member (many to one) | The relative's end: the same members in a second role, the edge of the network
gw_care_member: gw_care -> gw_member on member=member (many to one) | Each care-team link belongs to one member
gw_trail_member: gw_trail -> gw_member on member_id=member_id (many to one) | Every trail event belongs to one member (on the plan's id)
gw_suspects_member: gw_suspects -> gw_member on member_id=member_id (one to one) | One summary row per member worth a look

## S6 Key flags
flag:gw-chf-now "Heart failure (current)": member IN (SELECT member FROM gw_facts WHERE kind = 'Chronic condition' AND fact = 'Heart Failure and Non-Ischemic Heart Disease' AND recency = 'Current') | A chronic condition seen in 2025 or 2026 on the tall side
flag:gw-hcc-2026 "Any risk factor (HCC) in payment year 2026": member IN (SELECT member FROM gw_facts WHERE kind = 'Risk factor (HCC)' AND last_seen >= 2026) | Members with at least one HCC counted for 2026
flag:gw-relative-hosp "A relative in the plan was in hospital": member IN (SELECT member FROM gw_family WHERE relative_hospital = 'Was in hospital' AND state = 'Active') | From the network: the multi-hop question (my relative's stay) answered as a key set on me
flag:gw-readmit "Readmitted within 30 days at least once": member IN (SELECT member FROM gw_stays WHERE readmitted = 'Back within 30 days') | From the stays fact: any stay that came back
flag:gw-frail-high "High frailty in any year": member IN (SELECT member FROM gw_facts WHERE kind = 'Frailty' AND fact = 'high') | From the tall side's frailty rows
flag:gw-flu "Flu shot on record": member IN (SELECT member FROM gw_facts WHERE kind = 'Care event' AND fact = 'Flu shot') | Members with a flu shot in the registry or claims, from the tall side

## S7 Holds
HOLD-DATES: 30 lines held out of every number | reason: through date is before from date | rule R08
HOLD-NEGATIVE-PAID: 78 lines held out of every number | reason: an original claim can't pay a negative amount | rule R08

## S8 Receipts
Every value can be followed back: gw_trail holds one row per event in a member's data history, keyed by member_id (GW......).
To trace a member: SELECT learned, stage, kind, what, feed, file, line, before, after, status, ref FROM gw_trail WHERE member_id = '...' ORDER BY learned.
stage = 'stage' and kind = 'arrived' is the roster file that first listed the member (feed MCD_ROSTER, file and line given).
kind = 'believed then' (status superseded) is a value a later drop changed: before and after are both kept, so a past answer can be replayed.
kind = 'claim cancelled' / 'claim replaced' are claim versions; only the newest version counts in paid.
Example: member GW007218 arrived on file GWIC_834_FULL_202505.csv line 241 (2025-05); claim D|3Q71MA0AH20|... was believed 49.95 until the 2025-09 drop changed it to 38.42.
gw_suspects sums these per member (gate_holds, changed_after_the_fact, ...): a quick way to count, the trail is the receipt.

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
gw-facts.kind values: Care event; Chronic condition; Frailty; Risk factor (HCC); Risk tier
gw-facts.recency values: Current; Earlier
gw-family.relationship values: cousin; former spouse; sibling
gw-family.state values: Active; Ended 2026-10-01
gw-family.relative_hospital values: No hospital stay; Was in hospital
gw-family.relative_segment values: Aged robots living in the community; Aged robots on a home and community waiver; Blind or low-vision robots; Disabled robots under 65 in the community; Long-stay nursing facility residents
gw-care.role values: Home hospital; Nursing home; Primary care doctor
gw-care.county values: Butler; Cuyahoga; Franklin; Greene; Hamilton; Licking; Lorain; Lucas; Mahoning; Montgomery; Stark; Summit
gw-trail.stage values: admit; analytic; conform; gate; layer; planted; reality; risk; stage
gw-trail.kind values: arrived; believed then; claim arrived; claim cancelled; claim replaced; coverage ended; flagged; held; in Studio; merged id; noted; planted test; risk differs; roster changed; stay built
gw-trail.feed values: CCLF; CCLF1; CCLF2; CCLF5; CCLF6; CCLF7; CCLF8; CCLF9; CMS_RISK; MCD_CLAIMS; MCD_ROSTER; gw-member
gw-trail.status values: cancelled; hold; kept; merged; note; open; planted; superseded
gw-suspects.why values: changed after the fact; held at the gate; held at the gate, changed after the fact; held at the gate, risk score disagrees with CMS, changed after the fact; impossible together; impossible together, changed after the fact; impossible together, held at the gate, changed after the fact; impossible together, held at the gate, risk score disagrees with CMS, changed after the fact; impossible together, risk score disagrees with CMS; risk score disagrees with CMS; risk score disagrees with CMS, changed after the fact; two Medicaid ids, held at the gate, changed after the fact; two Medicaid ids, risk score disagrees with CMS, changed after the fact

==================== QUESTIONS (answer each from the context just above) ====================
G16: What was the total 2025 plan paid (in USD rounded to 2 decimal places, excluding Part D drugs) for members with at least one risk factor (HCC) counted for payment year 2026?
G17: Among Franklin county members who had at least one hospital stay in 2025, what was their combined 2025 total plan paid (excluding Part D drugs) divided by their combined 2025 hospital stay count (in USD per stay, rounded to 2 decimal places)?
G18: What was the overall 2022 to 2026 paid per member month (PMPM, in USD rounded to 2 decimal places, excluding Part D drugs) for members who have an active relative in the plan who ever had a hospital stay?
G19: What was the total 2022 to 2026 plan paid (in USD rounded to 2 decimal places, excluding Part D drugs) for members who were readmitted within 30 days at least once and also had at least one line actually held by the gate (excluding gate notes)?
G20: What is the average annual household income (in USD) of members living in Hamilton county?
