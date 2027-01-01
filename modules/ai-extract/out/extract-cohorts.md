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
gw-year.pmpm | measure | USD | mean | Each member-year counts equally. For a pooled rate divide total paid by total member months.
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
gw-facts.facts | measure | facts | sum | One per member, kind and fact (filter to one kind and one fact to count members)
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
