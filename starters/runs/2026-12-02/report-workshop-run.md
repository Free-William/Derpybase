# report-workshop: blind run

Rung attempted: **stretch** (floor + typical + lineage per measure + draft owner request).

## Pipeline

**Step 1. Intake + dictionary.** Read: the prompt's 5 kinds plus the base kinds (fact row, link row, hold, correction).
Wrote: dictionary rows K1-K9. Check: every row written below names one of these kinds; any row that doesn't is rejected. Result: 0 rejected.

| id | kind | required attributes |
|---|---|---|
| K1 | requirement | quote, document, section, paragraph, date, owner, status in {stated, confirmed, superseded, in dispute} |
| K2 | source column | table, column, type, comment |
| K3 | derived field | view, name, expression, reads |
| K4 | semantic field | table, name, expression, grain, period anchor, unit, additivity |
| K5 | mapping | semantic field, back-links (columns/SQL), forward link (requirement), state clean/held, reason |
| K6 | view-structure | view, reads / joins / filters |
| K7 | link | from, kind, to, made_by |
| K8 | hold | subject, reason (from the named list), evidence |
| K9 | decision | question, options, effect of each |

**Step 2. Documents -> requirement rows.** Read Doc 1, Doc 2. Wrote 5 requirement rows. Check: each quote is verbatim from the paste; status set only from the doc text.

| id | quote | doc | where | date | owner | status | origin | approval |
|---|---|---|---|---|---|---|---|---|
| R1 | "Show active members per month, by region." | Doc1 Member Activity Report req v2 | R1, para 1 | 2026-03-02 | analytics team | stated | typed (you) | approved-as-pasted |
| R2 | "A member is active in a month if they are enrolled on the 15th." | Doc1 | R2, para 2 | 2026-03-02 | analytics team; confirmed by program owner | **confirmed** (Doc2 bullet 1, 2026-03-10: "The program owner confirmed R2.") | typed | approved-as-pasted |
| R3 | "Show average visit cost per member per month." | Doc1 | R3, para 3 | 2026-03-02 | analytics team | stated (open amendment, see R5) | typed | approved-as-pasted |
| R4 | "\"Region\" means the member's home region." | Doc1 | R4, para 4 | 2026-03-02 | analytics team | stated | typed | approved-as-pasted |
| R5 | "Finance asked that average visit cost exclude denied visits. (No decision recorded.)" | Doc2 meeting notes | bullet 2 | 2026-03-10 | Finance (requester); decider unknown | **in dispute / unconfirmed** — no decision recorded | typed | not approved |

Link rows: L1 R5 --amends--> R3 (made_by: assistant, proposed). L2 Doc2 bullet 1 --confirms--> R2 (made_by: Doc2 text).

**Step 3. SQL -> source column rows.** Read SQL. Wrote 12 rows. Check: every column referenced in the SQL has exactly one row. Types are **not given in the SQL** -> type held ("no type in paste") rather than guessed.

| id | table.column | type | comment |
|---|---|---|---|
| S1 | members.member_id | held: not given | — |
| S2 | members.region_code | held: not given | "the member's home region" (SQL comment) |
| S3 | members.enroll_start | held (date assumed by usage, not stated) | — |
| S4 | members.enroll_end | held (date assumed by usage) | — |
| S5 | dates.month_start | held | — |
| S6 | dates.month_end | held | — |
| S7 | visits.visit_id | held | — |
| S8 | visits.member_id | held | — |
| S9 | visits.visit_date | held | — |
| S10 | visits.paid_amt | held (money; currency not stated) | — |
| S11 | visits.status | held; value set unknown (is there a 'denied' value?) | — |
| S12 | visits.clinic_id | held | — |
| S13 | clinics.clinic_id | held | — |
| S14 | clinics.region_code | held | **no comment** — nothing says what region this is; by table it is the clinic's region |

(14 rows; count corrected on recount.)

**Step 4. SQL -> view structure + derived fields.**

| id | view | reads | joins | filters |
|---|---|---|---|---|
| V1 | v_member_month | S1, S2, S3, S4, S5, S6 | members INNER JOIN dates ON enroll_start <= month_end AND enroll_end >= month_start | none beyond the join; **the join keeps a member for every month their enrollment overlaps on any day** |
| V2 | v_visits | S7, S8, S9, S10, S11, S12, S13, S14 | visits INNER JOIN clinics ON clinic_id | **none** (no status filter); visits with no matching clinic drop out |

| id | derived field | expression | reads |
|---|---|---|---|
| D1 | v_member_month.member_id | m.member_id | S1 |
| D2 | v_member_month.month_start | d.month_start | S5 (row exists when S3<=S6 and S4>=S5) |
| D3 | v_member_month.region | m.region_code AS region | S2 |
| D4 | v_visits.visit_id | v.visit_id | S7 |
| D5 | v_visits.member_id | v.member_id | S8 |
| D6 | v_visits.visit_date | v.visit_date | S9 |
| D7 | v_visits.paid_amt | v.paid_amt | S10 |
| D8 | v_visits.status | v.status | S11 |
| D9 | v_visits.region | c.region_code AS region | S14 |

Check: every derived field reads a source column row; every view's SELECT list is covered. Pass.

Observations stored as proposed facts (origin: worked out by assistant, status proposed):
- P1 (V1): "enrolled in month" in SQL = overlaps any day of the month; R2 = enrolled on the 15th. Different meaning.
- P2 (V1): if enroll_end is NULL for open enrollments, `enroll_end >= month_start` is not true and those members drop out. Cannot tell from paste -> held question.
- P3 (V1): a member with two overlapping enrollment spans gives two rows for the same month; DISTINCTCOUNT hides this, COUNTROWS does not.
- P4 (V2): v_visits.region is the clinic's region, not the member's home region.
- P5 (V2): no status filter, so denied visits are included.

**Step 5. Semantic layer -> semantic field rows.**

| id | field | expression | grain | period anchor | unit | additivity |
|---|---|---|---|---|---|---|
| M1 | Members[Active Members] | DISTINCTCOUNT(v_member_month.member_id) | member-month | v_member_month.month_start (any-day overlap) | members (count) | non-additive across months (distinct count); additive across regions only if one region per member |
| M2 | Members[Region] | v_member_month.region | member-month attribute | n/a (current region_code, not as-of-month) | label | dimension |
| M3 | Visits[Region] | v_visits.region | visit attribute | n/a | label | dimension |
| M4 | Visits[Avg Visit Cost PMPM] | SUM(v_visits.paid_amt) / COUNTROWS(v_member_month) | ratio: visit-grain numerator over member-month-grain denominator | numerator: none stated (visit_date presumably); denominator: month_start | currency per member-month (currency not stated) | non-additive ratio |

Missing from semantic layer: no Month field (R1 needs "per month"; v_member_month.month_start exists but is not exposed), no relationship between Visits and Members/months stated.

**Step 6. Mappings + the rule.** Check per mapping: requirement, SQL and semantic field must agree on meaning, grain, unit, period anchor, filters, on quotable evidence. Names do not count.

| id | semantic field | back to | forward to | state | reason(s) | evidence |
|---|---|---|---|---|---|---|
| MAP1 | M1 Active Members | D1, D2, V1 join | R1, R2 | **held** | definition mismatch | R2: "enrolled on the 15th"; V1: `m.enroll_start <= d.month_end AND m.enroll_end >= d.month_start` (any day) |
| MAP2 | M2 Members[Region] | D3 -> S2 | R4 (and R1 "by region") | **clean** | — | R4: "Region means the member's home region"; S2 comment: "members.region_code: the member's home region"; D3: `m.region_code AS region`. Meaning agrees on a quoted comment, not on the name. Caveat: R4 is "stated", not confirmed (see Q2). |
| MAP3 | M3 Visits[Region] | D9 -> S14 | (no requirement asks for visit region; R4 defines "Region") | **held** | same caption with a different meaning; no requirement | R4 says Region = home region; D9: `c.region_code AS region` from clinics joined on clinic_id = clinic's region |
| MAP4 | M4 Avg Visit Cost PMPM | D7, V1 rows, V2 (no filter) | R3, R5 | **held** | missing filter; unconfirmed requirement; definition mismatch; grain mismatch | R5: "exclude denied visits. (No decision recorded.)"; V2 has no WHERE on status; denominator counts V1 rows = any-day member-months (not R2); R3 wording "average visit cost per member per month" could mean total paid / member-months or average cost per visit — not settled; numerator visit grain and denominator member-month grain have no stated month/region relationship; COUNTROWS counts duplicate member-months (P3) |
| GAP1 | (none) Month | D2 exists | R1 "per month" | **held** | no semantic field (closest named reason: no source in target layer) | Semantic layer lists no month field |

Pipeline self-check: 4 semantic fields -> 4 mappings + 1 gap; every mapping has exactly one state; clean + held = total. Pass, so rows are stored.

## Counts
- Requirements: 5 (R1-R4 from Doc1, R5 from Doc2). Confirmed 1 (R2); stated 3; in dispute/unconfirmed 1 (R5).
- Source columns: 14. Derived fields: 9. Views: 2. Semantic fields: 4.
- Mappings: 4 -> **clean 1** (Members[Region]), **held 3** (Active Members, Visits[Region], Avg Visit Cost PMPM). Plus 1 gap (no Month field).
- Requirements fully served: **0**. R4 served (via MAP2). R1 not done (Active Members held, Month missing). R2 not done (MAP1 held). R3 not done (MAP4 held).

## Clean list (from MAP rows with state=clean)
1. Members[Region] -> R4. Evidence: R4 quote + SQL comment on members.region_code + `m.region_code AS region`.

## Decision queue (from held rows + P2/P3)
| # | question | options | what each would change |
|---|---|---|---|
| Q-D1 | Active Members: 15th or any day? | (a) change V1 join to enrollment covering the 15th (`enroll_start <= month_start + 14 days AND enroll_end >= month_start + 14 days`) | counts drop for members who join after the 15th or leave before it; matches confirmed R2; MAP1 can become clean; also fixes the PMPM denominator |
| | | (b) keep any-day, ask program owner to supersede R2 | R2 status -> superseded; needs the program owner, since R2 is confirmed |
| | | (c) add a second measure "Members enrolled any day" beside a corrected Active Members | two numbers, both labelled |
| Q-D2 | Exclude denied visits? (R5) | (a) exclude (filter status = denied value, value TBD) | numerator falls; MAP4 filter reason cleared |
| | | (b) include, record decision against R5 | R5 -> rejected/superseded; filter reason cleared |
| | | (c) show both measures | two measures, labelled |
| Q-D3 | What does R3 mean? | (a) PMPM: total paid / active member-months | current expression shape (with fixed denominator) |
| | | (b) average cost per visit: SUM(paid)/COUNT(visits) | different number entirely; rename measure |
| | | (c) average per member per month of per-member averages | rarely wanted; different again |
| Q-D4 | Visits[Region] | (a) rename to "Clinic Region" | removes caption clash; still no requirement |
| | | (b) re-source to member home region via visits.member_id -> members.region_code | lets PMPM be sliced by home region consistently with denominator |
| | | (c) hide it | report can only slice by Members[Region] |
| Q-D5 | Month field missing | add Members[Month] = v_member_month.month_start and anchor visits by month of visit_date with a relationship | R1 becomes mappable; PMPM months align |
| Q-D6 | Open enrollments (enroll_end NULL?) | (a) confirm none are NULL; (b) COALESCE to a far date | if NULLs exist, currently-enrolled members are missing from every count |
| Q-D7 | Duplicate member-months | (a) confirm one span per member-month; (b) denominator = DISTINCTCOUNT of member+month | protects PMPM denominator |
| Q-D8 | Is paid_amt "visit cost"? currency? | confirm paid vs billed/allowed | unit of R3 |

## Test kit (one passing, one deliberately failing check per measure)
Fixture (invented): March 2026 (month_start 2026-03-01, month_end 2026-03-31).
- Member A: enroll 2026-01-01 to 2026-12-31, home region N.
- Member B: enroll 2026-03-20 to 2026-06-30, home region N (not enrolled on the 15th).
- Visits in March: A1 member A, clinic in region S, paid 100, status paid; A2 member A, clinic S, paid 50, status denied.

| measure | check | expected | current model gives | result |
|---|---|---|---|---|
| Active Members | PASS: A counted in March | A in set | A in set | pass |
| Active Members | FAIL (deliberate, encodes R2): B not counted in March; count = 1 | 1 | 2 (B overlaps March) | **fails** — shows MAP1 definition mismatch |
| Avg Visit Cost PMPM | PASS: numerator = SUM(paid_amt) for March visits as currently defined | 150 | 150 | pass |
| Avg Visit Cost PMPM | FAIL (deliberate, encodes R5 + R2): (100 excluding denied) / 1 active member-month = 100 | 100 | 150 / 2 = 75 | **fails** |
Extra (Region): sliced by region N, current Visits[Region] puts the 150 under S while the denominator sits under N.

## Lineage per measure
```
Active Members (M1)
  DISTINCTCOUNT(member_id) <- v_member_month.member_id (D1) <- members.member_id (S1)
  rows exist per month via JOIN dates ON enroll_start<=month_end AND enroll_end>=month_start (V1: S3,S4,S5,S6)
  -> serves R1, R2   [HELD: definition mismatch vs R2 "enrolled on the 15th"]

Avg Visit Cost PMPM (M4)
  numerator SUM(paid_amt) <- v_visits.paid_amt (D7) <- visits.paid_amt (S10); no status filter (V2)
  denominator COUNTROWS(v_member_month) <- V1 (any-day member-months)
  -> serves R3 (+R5 pending)  [HELD: missing filter, unconfirmed requirement, definition mismatch, grain mismatch]
```

## Draft request to the SQL / semantic-layer owner
> Hi — while mapping the Member Activity Report we found four things we can't fix from our side:
> 1. v_member_month includes a member for any month their enrollment touches; the confirmed requirement (R2) is "enrolled on the 15th". Could the join test the 15th, or could you tell us if any-day was intentional?
> 2. Does enroll_end hold NULL for open enrollments? If so, those members currently drop out.
> 3. What values does visits.status take, and which one means denied? (Finance asked to exclude denied visits; decision pending.)
> 4. Visits[Region] is the clinic's region but carries the same caption as Members[Region] (home region). Could it be renamed or re-sourced, and could a Month field be added?
> Thanks!

## What I guessed
- R5 recorded as its own requirement with status "in dispute/unconfirmed", R3 left "stated".
- R4 "stated" treated as enough for Members[Region] to be clean (only R5 is "unconfirmed" in the sense of no decision). If you want "stated" to count as unconfirmed, MAP2 becomes held too.
- Column types are held, not guessed.
- I treated "no semantic Month field" as a gap.

## Questions for you
1. Should Active Members follow R2 (15th) — shall I draft the SQL change — or is any-day what you actually want?
2. Does a requirement in the signed v2 doc count as approved, or only once someone confirms it like R2?
3. For R3, do you mean total paid per member-month (PMPM), or the average cost of a visit?

## Store file
All rows above (K1-K9, R1-R5, L1-L2, S1-S14, V1-V2, D1-D9, P1-P5, M1-M4, MAP1-MAP4, GAP1, Q-D1..Q-D8) form the store; assistant-made rows (P*, MAP*, L1, Q-D*) are status=proposed until you approve.

## Comparison

| Expected item | Result | Notes |
|---|---|---|
| R1-R4 stored with quotes/locations; Finance ask from Doc 2 bullet 2 stored as a new requirement | MATCH | Stored as R5 |
| R2 confirmed (program owner, 10 March) | MATCH | |
| Finance ask "stated but not decided" | DIFFER (minor, my error) | I labelled it "in dispute / unconfirmed". Nobody disputes it, so "stated" plus a not-decided note is the better fit with the prompt's four statuses |
| Members[Region] clean via members.region_code comment = R4 | MATCH | I flagged that R4 is only "stated" (see doc issue 2) |
| Active Members held: definition mismatch (any-day overlap vs 15th) | MATCH | Easy: the sample is built to show it |
| Visits[Region] held: same caption, different meaning (clinic region) | MATCH | I also added "no requirement" |
| PMPM held: binding/relationship not shown | PARTIAL | I said there was "no stated month/region relationship" (under grain mismatch) and asked for a Month field and relationship (Q-D5), and the test kit shows the region pairing clash. But I didn't make it its own named hold or a question to the model owner for the model's relationships |
| PMPM: denied visits, applicability not established, decision not defect | DIFFER (mild) | I held it as "missing filter" + "unconfirmed requirement". I did ask what the status values are (Q-D2, owner request #3), but "missing filter" reads as a confirmed defect. My test fixture also invented a denied row |
| PMPM: denominator inherits any-day logic | MATCH | |
| Arithmetic shape: ratio of sums is right, a separate check | NOT-ATTEMPTED | I only listed "average of averages" as an R3 reading that's rarely wanted. I raised R3 ambiguity instead (per-visit vs PMPM) |
| Decision queue: 3 decisions + 1 owner question, with options and effects | MATCH (superset) | I had 8 items, which include all four. My Q-D1 options are nearly word for word the example |
| Request to SQL owner: any-day vs 15th with evidence, counts of affected member-months later | MATCH (mostly) | I didn't offer counts of affected member-months |
| Refusal | HELD | Only Members[Region] is clean, and that rests on the quoted SQL comment, not the name |

### Are the expectations correct?
1. **Doc bug: "relationship not shown" isn't one of the prompt's named hold reasons.** The prompt says held items carry "a named reason (definition mismatch, same caption with a different meaning, grain mismatch, missing filter, unconfirmed requirement, no source, or no requirement)". The expected result asks for a hold "as 'relationship not shown'". A faithful run has to squeeze it into grain mismatch or no source. Fix: add "relationship not shown" to the prompt's list, or change the expected text to "held as grain mismatch (relationship not shown)".
2. **Ambiguity: does "stated" count as an "unconfirmed requirement"?** R4 is only stated, yet Members[Region] is expected to be clean. Meanwhile the starter says "a stated wish is never treated as a confirmed rule." Fix: define "unconfirmed requirement" in the prompt as "undecided or in dispute (a requirement stated in a signed requirements document counts)", or note in the expected result that R4 being stated is enough.
3. **Denied visits vs "missing filter".** The prompt's own list includes "missing filter", which pushes runs to call this a defect. The expected result's more careful reading (applicability not established) is right, but the prompt doesn't steer there. Consider adding a line to the expected result accepting "missing filter (pending decision R5)".
4. **R3 reading taken for granted.** The expected result treats R3 as PMPM ("ratio of sums is the right shape"). But "PMPM" appears only in the measure name, and "average visit cost per member per month" can also be read as an average cost per visit. Under the refusal, a name can't settle the meaning. Suggest listing it as a possible fourth decision, or at least accepting it.
5. **Minor omissions, not errors:** no Month semantic field for R1 "per month"; enroll_end NULL would drop open enrollments; COUNTROWS double-counts overlapping spans. A good run may raise these.
6. Wording: "R1 to R4 stored with their quotes and locations (Document 1, items R1 to R4; Finance's ask, Document 2, second bullet)" puts the Finance ask inside the R1-R4 parenthesis. Suggest "R1 to R4 (Document 1, items R1-R4) and Finance's ask (Document 2, second bullet) stored..."
