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
Q01: How much did the plan pay in 2025 across all members?
Q02: What was paid per member month (PMPM) in 2025, across all members?
Q03: What did members cost in 2024 counting their drug costs too?
Q04: What was the average risk score in 2026 among members who have a 2026 member-year?
Q05: How many hospital admissions per 1000 member months were there in 2025?
Q06: What share of hospital stays admitted in 2025 came back within 30 days? Give a fraction between 0 and 1.
Q07: What was the average length of stay in days for pneumonia stays?
Q08: What did the plan pay in December 2026?
Q09: How many members currently have heart failure?
Q10: What did the plan pay in 2026 for members who have an active relative in the plan who was ever in hospital?
Q11: How many distinct relative pairs are recorded (any state)?
Q12: What was paid per member month in 2026 for members with at least one HCC risk factor counted in payment year 2026?
Q13: Which hospital is the home hospital of the most members? Give its name.
Q14: What is the average household income of members with heart failure?
Q15: How many claim lines did the gate hold because the through date is before the from date?
Q16: Which file (exact file name) first put member GW006210 on the state roster?
Q17: How many values for member GW005558 were changed after the fact by a later data drop?
Q18: How many distinct members have at least one line held by the gate?
