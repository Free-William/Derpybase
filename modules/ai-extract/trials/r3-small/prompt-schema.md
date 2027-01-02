You answer questions about a health plan's data. Use ONLY the context given. The values are in DuckDB views; you cannot run SQL yourself, so write the SQL that computes the answer and we run it.
For EACH question reply with exactly one JSON object on its own line, no other text:
{"q": "Q01", "sql": "one DuckDB SELECT that returns the answer in its first column of its first row (or empty)", "answer": "your answer in plain words or a number (or empty)", "cites": ["ids or names from the context you relied on"], "refuse": "if the data cannot answer it, say why here (otherwise empty)"}
If the context does not record what is asked, put the reason in refuse and leave sql and answer empty. Do not guess.

==================== CONTEXT ====================
# Tables
ALL DATA IS SYNTHETIC. Values live in DuckDB views; write SQL over them.

## gw_member (member VARCHAR, member_id VARCHAR, sex VARCHAR, age_band VARCHAR, county VARCHAR, segment VARCHAR, first_segment VARCHAR, status VARCHAR, death_year BIGINT, pcp VARCHAR, home_hospital VARCHAR, nursing_facility VARCHAR, conditions BIGINT, risk_tier VARCHAR, risk_score DOUBLE, frailty VARCHAR, member_months BIGINT, paid DOUBLE, relatives BIGINT)
  Ada Alloyson (GM-971) | GW007218 | Male | 20s | Franklin | Disabled robots under 65 in the community | Disabled robots under 65 in the community | Living |  | Widget Cathode, PA | Copperbrook General Repair Hospital |  | 3 | 3 next 15% | 2.692 | low | 19 | 69475.21 | 1
  Ada Bellweather (XR-830) | GW007342 | Female | 100s | Hamilton | Long-stay nursing facility residents | Aged robots living in the community | Died | 2026 | Axle Nickelby, NP | Ratchet Bend General Repair Hospital | Ironwood Oil and Ease Care Home | 2 | 1 lower half | 0.664 | low | 13 | 76471.79 | 1
  Ada Circuitson (TB-709) | GW004726 | Female | 70s | Franklin | Long-stay nursing facility residents | Aged robots living in the community | Died | 2026 | Kilo Alloyson, MD | Wireford General Repair Hospital | Circuit Creek Oil and Ease Care Home | 4 | 2 middle 30% | 1.581 | low | 49 | 91584.81 | 1

## gw_month (member VARCHAR, month VARCHAR, year BIGINT, segment VARCHAR, living VARCHAR, dual VARCHAR, member_month BIGINT, inpatient DOUBLE, nursing_home DOUBLE, emergency DOUBLE, outpatient BIGINT, doctors DOUBLE, long_term_care DOUBLE, other DOUBLE, paid DOUBLE, drugs DOUBLE)
  Ada Alloyson (GM-971) | 2025-05 | 2025 | Disabled robots under 65 in the community | At home | Dual 08 | 1 | 0.0 | 0.0 | 0.0 | 0 | 73.42 | 0.0 | 38.42 | 111.84 | 417.06
  Ada Alloyson (GM-971) | 2025-06 | 2025 | Disabled robots under 65 in the community | At home | Dual 08 | 1 | 0.0 | 0.0 | 930.22 | 0 | 288.92 | 0.0 | 0.0 | 1219.14 | 435.89
  Ada Alloyson (GM-971) | 2025-07 | 2025 | Disabled robots under 65 in the community | At home | Dual 08 | 1 | 0.0 | 0.0 | 0.0 | 0 | 68.54 | 85.4 | 34.85 | 188.79 | 441.41

## gw_year (member VARCHAR, year BIGINT, member_months BIGINT, risk_score DOUBLE, risk_tier VARCHAR, frailty VARCHAR, charlson BIGINT, chronic_conditions BIGINT, admissions BIGINT, ed_visits BIGINT, nursing_stays BIGINT, pmpm DOUBLE)
  Ada Alloyson (GM-971) | 2025 | 8 | 0.651 | 1 lower half | low | 5 | 6 | 1 | 3 | 0 | 2210.82
  Ada Alloyson (GM-971) | 2026 | 11 | 2.692 | 3 next 15% | low | 6 | 9 | 2 | 3 | 2 | 4708.06
  Ada Bellweather (XR-830) | 2025 | 5 | 0.937 | 1 lower half | low | 2 | 2 | 0 | 2 | 0 | 552.18

## gw_stays (member VARCHAR, admitted DATE, month VARCHAR, hospital VARCHAR, reason VARCHAR, days BIGINT, way_in VARCHAR, readmitted VARCHAR, lace BIGINT, paid DOUBLE, stays BIGINT)
  Ada Alloyson (GM-971) | 2025-08-11 | 2025-08 | Saint Babbage Medical Works | Pneumonia | 4 | Through the ED | Not back | 13 | 8332.3 | 1
  Ada Alloyson (GM-971) | 2026-06-18 | 2026-06 | Copperbrook General Repair Hospital | Stroke | 3 | Through the ED | Back within 30 days | 11 | 12587.41 | 1
  Ada Alloyson (GM-971) | 2026-06-23 | 2026-06 | Saint Turing Medical Works | Sepsis | 3 | Through the ED | Not back | 11 | 13541.09 | 1

## gw_facts (member VARCHAR, kind VARCHAR, fact VARCHAR, first_seen BIGINT, last_seen BIGINT, years BIGINT, recency VARCHAR, facts BIGINT)
  Ada Alloyson (GM-971) | Chronic condition | Chronic Kidney Disease | 2025 | 2026 | 2 | Current | 1
  Ada Alloyson (GM-971) | Chronic condition | Chronic Obstructive Pulmonary Disease | 2025 | 2026 | 2 | Current | 1
  Ada Alloyson (GM-971) | Chronic condition | Diabetes | 2025 | 2026 | 2 | Current | 1

## gw_family (member VARCHAR, relative VARCHAR, relationship VARCHAR, state VARCHAR, relative_hospital VARCHAR, relative_segment VARCHAR, links BIGINT)
  Ada Alloyson (GM-971) | Gadget Gyrowitz (K5-402) | sibling | Active | Was in hospital | Disabled robots under 65 in the community | 1
  Ada Bellweather (XR-830) | Clank Springfield-Coil (NE-88) | sibling | Active | Was in hospital | Disabled robots under 65 in the community | 1
  Ada Circuitson (TB-709) | Piston Ironsides (Z8-447) | sibling | Active | Was in hospital | Disabled robots under 65 in the community | 1

## gw_care (member VARCHAR, care_team VARCHAR, role VARCHAR, county VARCHAR, links BIGINT)
  Ada Alloyson (GM-971) | Copperbrook General Repair Hospital | Home hospital | Franklin | 1
  Ada Alloyson (GM-971) | Widget Cathode, PA | Primary care doctor | Franklin | 1
  Ada Bellweather (XR-830) | Ratchet Bend General Repair Hospital | Home hospital | Hamilton | 1

## gw_trail (member VARCHAR, member_id VARCHAR, learned VARCHAR, day DATE, stage VARCHAR, kind VARCHAR, what VARCHAR, feed VARCHAR, file VARCHAR, line BIGINT, before VARCHAR, after VARCHAR, status VARCHAR, ref VARCHAR, events BIGINT)
  Ada Alloyson (GM-971) | GW007218 | 2025-05 | 2025-05-01 | stage | arrived | First seen on the state roster (834): rate cell EBD-DIS-COMM, eligible from 2025-05-01 | MCD_ROSTER | GWIC_834_FULL_202505.csv | 241 |  |  | kept |  | 1
  Ada Alloyson (GM-971) | GW007218 | 2025-06 | 2025-05-01 | conform | claim arrived | Claim D|3Q71MA0AH20|2025-05-01|2025-05-01|1789895855|E1130 arrived (service 2025-05-01, paid 49.95); later versions change it | CCLF7 |  |  |  | 49.95 | kept | D|3Q71MA0AH20|2025-05-01|2025-05-01|1789895855|E1130 | 1
  Ada Alloyson (GM-971) | GW007218 | 2025-09 |  | admit | believed then | Until 2025-09-08 the store said paid was 49.95. The 2025-09 drop changed it to 38.42, and the old value stays readable as of any earlier day |  |  |  | 49.95 | 38.42 | superseded | claim:D|3Q71MA0AH20|2025-05-01|2025-05-01|1789895855|E1130 | 1

## gw_suspects (member VARCHAR, member_id VARCHAR, reality_flags BIGINT, gate_holds BIGINT, changed_after_the_fact BIGINT, cancels_and_replacements BIGINT, planted_tests BIGINT, merged_ids BIGINT, risk_disagreements BIGINT, events BIGINT, look_closer BIGINT, why VARCHAR)
  Rivet Copperfield (NG-239) | GW006210 | 2 | 0 | 3 | 6 | 8 | 0 | 2 | 26 | 115 | impossible together, risk score disagrees with CMS
  Zinc Ångström (M2-211) | GW005558 | 1 | 2 | 27 | 45 | 38 | 0 | 1 | 146 | 93 | impossible together, held at the gate, risk score disagrees with CMS, changed after the fact
  Widget Sprocketti (VT-726) | GW002913 | 1 | 1 | 21 | 42 | 26 | 0 | 2 | 114 | 91 | impossible together, held at the gate, risk score disagrees with CMS, changed after the fact

==================== QUESTIONS (answer each from the context just above) ====================
G01: What was the total cost including Part D drugs (in USD, rounded to 2 decimal places) across all Full dual member months in 2026?
G02: What was the paid per member month (PMPM, in USD rounded to 2 decimal places, excluding Part D drugs) for covered months in 2025 in the 'Long-stay nursing facility residents' segment?
G03: How much did the plan pay (in USD rounded to 2 decimal places, excluding Part D drugs) in 2023 for covered months when members were in the 'Long-stay nursing facility residents' rate cell?
G04: Among Cuyahoga county members with a 2024 coverage year, what was their mean 2024 CMS-HCC risk score (rounded to 4 decimal places)?
G05: What was total plan paid (in USD) for December 2026 (month 2026-12) across all members?
G06: How many hospital stays had the admission reason 'Fall injury'?
G07: How many distinct active relative pairs exist in the plan's family network?
G08: What is the 30-day hospital readmission rate (stays back within 30 days divided by all stays, expressed as a percentage from 0 to 100 rounded to 2 decimal places) for stays admitted 'Through the ED'?
G09: How many distinct members have current heart failure (seen in 2025 or later) and also have a flu shot on record?
G10: How many Living members had high frailty in any year?
G11: How many distinct members had at least one claim line actually held out of every number by the gate (excluding gate notes)?
G12: How many distinct members had at least one line held out of every number under rule HOLD-NEGATIVE-PAID?
G13: What exact file line number on feed MCD_ROSTER first listed member GW005558 when they arrived?
G14: For member GW004121 and claim ref 'claim:B|070629372498|2025-09-19|2025-09-19|1017548771|GWEM222|', what paid amount (in USD rounded to 2 decimal places) did the store believe BEFORE the 2026-01 drop superseded it?
G15: What is the combined 2022 to 2026 total plan paid (in USD rounded to 2 decimal places, excluding Part D drugs) for members who had a merged Medicaid ID in gw_trail?
G16: What was the total 2025 plan paid (in USD rounded to 2 decimal places, excluding Part D drugs) for members with at least one risk factor (HCC) counted for payment year 2026?
G17: Among Franklin county members who had at least one hospital stay in 2025, what was their combined 2025 total plan paid (excluding Part D drugs) divided by their combined 2025 hospital stay count (in USD per stay, rounded to 2 decimal places)?
G18: What was the overall 2022 to 2026 paid per member month (PMPM, in USD rounded to 2 decimal places, excluding Part D drugs) for members who have an active relative in the plan who ever had a hospital stay?
G19: What was the total 2022 to 2026 plan paid (in USD rounded to 2 decimal places, excluding Part D drugs) for members who were readmitted within 30 days at least once and also had at least one line actually held by the gate (excluding gate notes)?
G20: What is the average annual household income (in USD) of members living in Hamilton county?
