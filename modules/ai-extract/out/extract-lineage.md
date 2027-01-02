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
