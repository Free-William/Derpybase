# Stage-A static checks 1-8 on inputs r6 (independent checker)
Generated 2026-12-02T17:19:58Z by static_checks.py, standard library only. Read-only against the repository. Everything in the data is invented.
Legend: PASS = no exceptions; PASS (only the expected planted exceptions) = exceptions found are exactly the ones the request says to expect; FAIL = an unexpected exception, or an expected one not found.

## 0. Digest verification (data/stage-a/SHA256SUMS)
- 56 entries; 56 match; mismatched: none; missing: none
- input CSVs present: 55; present but unlisted: none; listed but absent: none
- Result: **PASS**
- r5 -> r6 changed files: ['inputs/payer_precedence.csv', 'inputs/rules.csv', 'inputs/status_domains.csv'] (claim: only rules.csv, payer_precedence.csv, status_domains.csv)
- decisions file freeze-decisions-stage-a.md SHA-256 e706a9c0a7a02eb085b8840ee266126d38f616e54f46b0f0c4953ec571b43655 (header says revision 1.2)

## 1. Settlement shapes

#### 1a: Every Bluebonnet chain has version_no 1..n with no gaps (after F-D5 exact-duplicate removal)
- Result: **PASS**; rows/items checked: 293; exceptions: 0
  - note: exact duplicate header removed before sequencing (F-D5 step 1): bb_claims_header_2025Q1.csv line 10 BB002400841 v1 source_row_id BBH-000186 (planted OCC-039); without removal it would be a duplicate version_no
  - note: 293 chains, 3 with more than one version; 0 exceptions are expected (none named in the request)

#### 1b: Heronwood REV rows name an adj_seq that exists (same hw_claim_id)
- Result: **PASS (only the expected planted exceptions)**; rows/items checked: 4; exceptions: 1
  - EXCEPTION hw_claims_header_2024Q4.csv | HW-0501006-X adj_seq 2 | REV names prior_adj_seq 7, which does not exist in this hw_claim_id [expected: OCC-035 (matched: 'where' names HW-0501006-X; what_breaks 'An orphan reversal')]
  - note: repeated reversal detected separately: HW-0500996 has 2 REV rows naming adj_seq 1 (target exists, so it is not an existence exception); matches planted ['OCC-034']
  - note: F-A2 line-by-line negation of every REV whose target exists was also checked; mismatches (if any) are listed above

#### 1c: East Calder VOID rows carry the original's negative amounts (header and every line)
- Result: **PASS**; rows/items checked: 3; exceptions: 0
  - note: 3 VOID headers found; originals matched on same icn with icn_type ORIG (F-A3); compared header billed and paid_amt, and line billed/allowed/paid by line_no. No exceptions are named in the request

## 2. Dates are physically possible

#### 2a: Dates physically possible: line/header end not before start; discharge not before admission
- Result: **PASS (only the expected planted exceptions)**; rows/items checked: 1865; exceptions: 1
  - EXCEPTION bb_claims_lines_2024Q2.csv | BB002400930 line 1 | service_to 2024-03-05 before service_from 2024-03-06 [expected: OCC-049 (matched: where 'BB002400930 line 1', what_breaks 'Service end before start')]

#### 2b: Dates physically possible: no service date after the claim's processed date
- Result: **PASS (only the expected planted exceptions)**; rows/items checked: 1060; exceptions: 1
  - EXCEPTION hw_claims_lines_2024Q1.csv | HW-0501027 line 1 | from_dt 2026-01-07 after processed 2024-02-02 [expected: OCC-050 (matched: where 'HW-0501027 line 1', what_breaks 'A service date in the future')]
  - note: Interpretation: 'future date' = a line service date after its own header's processed date (HOLD-FUTURE-DATE in status_domains: 'a service date after the claim's processing date')

#### 2c: Dates physically possible: no eligibility span whose start is after its end
- Result: **PASS (only the expected planted exceptions)**; rows/items checked: 173; exceptions: 1
  - EXCEPTION ec_eligibility.csv | ECE-00010 | span 09/30/2024 .. 09/01/2024 reversed [expected: OCC-011 (matched: member P022's EC span 09/30/2024 to 09/01/2024)]

#### 2d: No claim before the member's birth date
- Result: **PASS**; rows/items checked: 805; exceptions: 0
  - note: Interpretation: compared every header/line date (statement, admit, discharge, line from/to) with the dob on the billing payer's own eligibility row(s) for that payer member id (latest if several)

#### 2e: No routine claim after a date of death
- Result: **PASS**; rows/items checked: 2; exceptions: 0
  - note: dates of death exist only in ec_eligibility.csv: 1 distinct dod(s) covering payer IDs ['EC00021693']; applied to all of that member's payer IDs via member_crosswalk. 'Routine' read as every claim (no claim is exempt); a claim ON the date of death is allowed

#### 2f: The NICU stay starts on 31 December 2024 (F-C1)
- Result: **PASS**; rows/items checked: 1; exceptions: 0
  - note: NICU charge code also on EC 4024000001072 (member P023, not a Fairweather; admit 02/10/2025, discharge 02/10/2025); outside F-C1, not checked by this bullet
  - note: Interpretation: 'the NICU stay' = the claim(s) of a Fairweather member (cast family_name) carrying a charge code whose codes_charge description says 'neonatal intensive'; admit, statement_from and first line must be 2024-12-31 (F-C1), discharge 2025-01-15, member Twin A
  - note: NICU claim EC 4024000000031 member P002: admit 2024-12-31, discharge 2025-01-15, first line 2024-12-31
  - note: Twin B (P003) stay 4024000000058: admit 2025-01-01 discharge 2025-01-03 codes ['00714'] (F-C1: two-night newborn stay)

## 3. Stays (R-LINE-DATES)

#### 3a: Every per_day line's units equal the days in its own inclusive range
- Result: **PASS (only the expected planted exceptions)**; rows/items checked: 45; exceptions: 2
  - EXCEPTION bb_claims_lines_2024Q4.csv | BB002400231 line 1 | 2024-10-07..2024-10-15 = 9 days, units 10 [expected: OCC-028 (named in the request; where 'bb claim BB002400231: admit 2024-10-07, discharge 10-16 (9 n...')]
  - EXCEPTION bb_claims_lines_2025Q3.csv | BB009100001 line 1 | 2024-06-10..2024-06-13 = 4 days, units 5 [expected: OCC-052 (named in the request; where 'bb claim BB009100001 (processed in the final runout load): a...')]
  - note: Interpretation: |units| compared, so a reversal or void line carrying negative units would still match its range (none observed if no note)

#### 3b: Every discharging piece's lines cover [statement_from, discharge) exactly
- Result: **PASS (only the expected planted exceptions)**; rows/items checked: 37; exceptions: 1
  - EXCEPTION bb_claims_header_2025Q3.csv | BB009100001 v1 | lines cover 2024-06-10..2024-06-13; want 2024-06-10..2024-06-14; missing 1 day(s) ['2024-06-14'], extra [] [expected: OCC-052 (truncated endpoint: line ends 06-13, discharge 06-15)]
  - note: Interpretation (R-LINE-DATES v2 (2),(3)): discharging = frequency_kind ADMIT-DISCHARGE or INTERIM-LAST; union of ALL the version's line ranges must equal [statement_from, discharge-1]; a same-day stay (admit = discharge) must equal {admission day}. Also flags statement_to != discharge and overlapping per_day lines. OCC-028 is not expected here: its line range 10-07..10-15 is correct and only its units are wrong (bullet 3a)

#### 3c: Every still-admitted interim line ends on its statement end
- Result: **PASS**; rows/items checked: 6; exceptions: 0
  - note: Interpretation: still-admitted = frequency_kind INTERIM-FIRST or INTERIM-CONT; the latest line end must equal statement_to (the bullet); also checked (stricter, same rule R-LINE-DATES (1)-(2)) that lines cover statement_from..statement_to with no gap and that no discharge date is present

#### 3d: The 80-day and 112-day nursing stays add up: 22+28+30 and 30+31+30+21
- Result: **PASS**; rows/items checked: 2; exceptions: 0
  - note: 80-day (OCC-018): claims ['HW-0500119', 'HW-0500129', 'HW-0500148']; per_day units by claim [22, 28, 30] (sum 80); admit 2025-01-10, discharge 2025-03-31, [admit, discharge) = 80 nights
  - note: OBSERVATION (outside the bullet): diagnosis codes differ between lines of this stay: [('HW-0500340', '1', 'S72.001D', 'Z96.641', 'P'), ('HW-0500356', '1', 'S72.001D', 'Z96.641', 'P'), ('HW-0500368', '1', 'S72.001D', 'Z96.641', 'P'), ('HW-0500383', '1', 'S72.001D', 'Z96.641', 'P'), ('HW-0500383', '2', 'S72.001A', '', 'N')]
  - note: 112-day (OCC-024; claims found by OCC-023's HW-0500340..HW-0500383: same member, facility, admit_dt): claims ['HW-0500340', 'HW-0500356', 'HW-0500368', 'HW-0500383']; per_day units by claim [30, 31, 30, 21] (sum 112); admit 2024-09-01, discharge 2024-12-22, [admit, discharge) = 112 nights

## 4. Loads

#### 4a: Every claim row's batch_id matches its processed date's quarter
- Result: **PASS**; rows/items checked: 1865; exceptions: 0
  - note: Interpretation: processed date = BB processed_date, HW proc_dt, EC adjudicated (header). Lines take the processed date of the header they join to; the file-name quarter must agree too. No exceptions are named in the request

#### 4b: learned_at_utc is the 5th day after the quarter ends, at 06:00Z (claim loads)
- Result: **PASS**; rows/items checked: 21; exceptions: 0
  - note: '5th day after the quarter ends' read as quarter-end date + 5 days (e.g. 2024-03-31 -> 2024-04-05), as F-D3. Also checked: 21 claim loads present, header_rows/line_rows equal the files' row counts, REF/ELIG loads at 2024-01-01T00:00:00Z

## 5. Coverage

#### 5a: Every routine claim's service dates are inside a coverage span for its payer member ID
- Result: **PASS (only the expected planted exceptions)**; rows/items checked: 1060; exceptions: 1
  - EXCEPTION hw_claims_header_2025Q3.csv | HW-9100001 | member HWA0006468: 1 uncovered day(s) 2025-06-01..2025-06-01 on line(s) ['1'] [expected: OCC-055 (matched: expected_handling names HOLD-NO-COVERAGE; where names HW-9100001)]
  - note: Interpretation: every day of every claim line (all versions, voids and reversals included) must fall in a span of the SAME payer for the header's member ID, using R-ENDDATE-BB/HW/EC and R-OPEN-END; EC status S (suspended) confers no coverage; reversed spans confer none (HOLD-REVERSED-SPAN). 'Routine' read as 'not a planted coverage case': the only planted case whose expected handling is HOLD-NO-COVERAGE is treated as expected

#### 5b: Claims during the Penhallow and P016 overlaps went to the primary payer (F-B1/F-B2)
- Result: **PASS**; rows/items checked: 2; exceptions: 0
  - note: P008: payer IDs [('BB', 'BBM001014-01'), ('HW', 'HWA0006039')]; multi-payer coverage on 61 day(s), 2024-08-01..2024-09-30; payers ['BB', 'HW'], BB active_employment Y
  - note: P008: NO claim (any payer) has a service day inside the overlap, so the bullet is vacuous for P008 (nothing to confirm or refute)
  - note: P009: payer IDs [('BB', 'BBM001021-01')]; no day with two or more payers' coverage, nothing to check
  - note: P016: payer IDs [('BB', 'BBM001056-01'), ('HW', 'HWA0006156')]; multi-payer coverage on 59 day(s), 2025-02-01..2025-03-31; payers ['BB', 'HW'], BB active_employment Y
  - note: ok P016 BB BB002400482 v1 dated 2025-03-24: primary by F-B1 = BB; BB other_coverage=Y
  - note: ok P016 BB BB002400475 v1 dated 2025-02-10: primary by F-B1 = BB; BB other_coverage=Y
  - note: Informational cross-check of BB other_coverage against the other payers' spans on statement_from: 0 mismatch(es)
  - note: Interpretation: Penhallow members = cast family_name 'Penhallow' (P008, P009). For every claim of these members with a line day on which two or more payers cover them, the primary is computed from payer_precedence.csv (F-B1/F-B2 by the covering BB span's active_employment; F-B3.x if EC too) and the claim must sit in that payer's files. A claim in the secondary's files would be an exception; there are no COB fields on HW/EC claims to tell a secondary claim apart

## 6. Planted list

#### 6: Every occurrence in planted_cases.csv points to rows that actually exist
- Result: **PASS**; rows/items checked: 64; exceptions: 0
  - note: OCC-001: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-002: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-003: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-004: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-005: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-006: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-007: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-008: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-009: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-010: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-011: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-012: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-024: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-060: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-061: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-062: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-063: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: OCC-064: no explicit row ID in 'where'; verified by source/member presence and fact checks only
  - note: Method: every BB claim_id, HW claim id, EC icn, eligibility source_row_id and payer member ID quoted in 'where' must exist and belong to the occurrence's member_key (via member_crosswalk); a source named without an ID must hold rows for the member; plus targeted fact checks of the quoted facts for OCC-002, 011, 013, 016, 027-052, 055-064 (listed in the code, _occ_facts)

## 7. Leaks

#### 7a: No member (cast) names appear in any data file (full names, name variants, family names)
- Result: **PASS**; rows/items checked: 2469; exceptions: 0
  - note: Searched every cell of all 55 input files, case-insensitive, whole-word, for 206 full names/variants, 102 family names and 159 given names from team/cast/cast-original.csv. Any hit is reported, including given-name hits inside invented provider names (judge each)

#### 7a-ii: Cast GIVEN names alone (a stricter reading of 'member names'); judged separately
- Result: **OBSERVATIONS, not scored (70 given-name hits)**; rows/items checked: 2469; exceptions: 70
  - EXCEPTION bb_claims_header_2024Q1.csv | bb_claims_header_2024Q1.csv line 7 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2024Q1.csv | bb_claims_header_2024Q1.csv line 22 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2024Q2.csv | bb_claims_header_2024Q2.csv line 14 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2024Q2.csv | bb_claims_header_2024Q2.csv line 20 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2024Q2.csv | bb_claims_header_2024Q2.csv line 45 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2024Q3.csv | bb_claims_header_2024Q3.csv line 3 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2024Q3.csv | bb_claims_header_2024Q3.csv line 29 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2024Q3.csv | bb_claims_header_2024Q3.csv line 39 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2024Q4.csv | bb_claims_header_2024Q4.csv line 6 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2024Q4.csv | bb_claims_header_2024Q4.csv line 29 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q1.csv | bb_claims_header_2025Q1.csv line 11 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q1.csv | bb_claims_header_2025Q1.csv line 33 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q1.csv | bb_claims_header_2025Q1.csv line 38 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q1.csv | bb_claims_header_2025Q1.csv line 39 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q1.csv | bb_claims_header_2025Q1.csv line 54 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q2.csv | bb_claims_header_2025Q2.csv line 4 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q2.csv | bb_claims_header_2025Q2.csv line 13 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q2.csv | bb_claims_header_2025Q2.csv line 17 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q2.csv | bb_claims_header_2025Q2.csv line 23 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q2.csv | bb_claims_header_2025Q2.csv line 33 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q2.csv | bb_claims_header_2025Q2.csv line 37 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q2.csv | bb_claims_header_2025Q2.csv line 39 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q2.csv | bb_claims_header_2025Q2.csv line 41 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q2.csv | bb_claims_header_2025Q2.csv line 43 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION bb_claims_header_2025Q3.csv | bb_claims_header_2025Q3.csv line 17 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION ec_claims_header_2024Q2.csv | ec_claims_header_2024Q2.csv line 13 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION ec_claims_header_2024Q2.csv | ec_claims_header_2024Q2.csv line 32 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION ec_claims_header_2024Q3.csv | ec_claims_header_2024Q3.csv line 5 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION ec_claims_header_2024Q4.csv | ec_claims_header_2024Q4.csv line 7 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION ec_claims_header_2025Q1.csv | ec_claims_header_2025Q1.csv line 6 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION ec_claims_header_2025Q2.csv | ec_claims_header_2025Q2.csv line 13 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q1.csv | hw_claims_header_2024Q1.csv line 15 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q1.csv | hw_claims_header_2024Q1.csv line 19 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q2.csv | hw_claims_header_2024Q2.csv line 2 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q2.csv | hw_claims_header_2024Q2.csv line 4 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q2.csv | hw_claims_header_2024Q2.csv line 16 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q2.csv | hw_claims_header_2024Q2.csv line 19 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q2.csv | hw_claims_header_2024Q2.csv line 28 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q2.csv | hw_claims_header_2024Q2.csv line 44 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q3.csv | hw_claims_header_2024Q3.csv line 4 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q3.csv | hw_claims_header_2024Q3.csv line 14 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q3.csv | hw_claims_header_2024Q3.csv line 25 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q4.csv | hw_claims_header_2024Q4.csv line 8 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q4.csv | hw_claims_header_2024Q4.csv line 15 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q4.csv | hw_claims_header_2024Q4.csv line 19 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q4.csv | hw_claims_header_2024Q4.csv line 27 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q4.csv | hw_claims_header_2024Q4.csv line 31 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q4.csv | hw_claims_header_2024Q4.csv line 38 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2024Q4.csv | hw_claims_header_2024Q4.csv line 42 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q1.csv | hw_claims_header_2025Q1.csv line 8 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q1.csv | hw_claims_header_2025Q1.csv line 11 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q1.csv | hw_claims_header_2025Q1.csv line 17 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q1.csv | hw_claims_header_2025Q1.csv line 19 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q1.csv | hw_claims_header_2025Q1.csv line 39 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q1.csv | hw_claims_header_2025Q1.csv line 44 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q1.csv | hw_claims_header_2025Q1.csv line 59 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q1.csv | hw_claims_header_2025Q1.csv line 62 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q2.csv | hw_claims_header_2025Q2.csv line 5 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q2.csv | hw_claims_header_2025Q2.csv line 11 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q2.csv | hw_claims_header_2025Q2.csv line 12 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q2.csv | hw_claims_header_2025Q2.csv line 28 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q2.csv | hw_claims_header_2025Q2.csv line 40 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q2.csv | hw_claims_header_2025Q2.csv line 43 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q3.csv | hw_claims_header_2025Q3.csv line 23 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION hw_claims_header_2025Q3.csv | hw_claims_header_2025Q3.csv line 26 col billing_name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION providers.csv | providers.csv line 3 col name | given name 'Tobias' in 'Dr. Tobias Quillon' [NOT EXPECTED]
  - EXCEPTION providers.csv | providers.csv line 4 col practice | given name 'Hollin' in 'Hollin Street Primary Care' [NOT EXPECTED]
  - EXCEPTION providers.csv | providers.csv line 5 col practice | given name 'Hollin' in 'Hollin Street Primary Care' [NOT EXPECTED]
  - EXCEPTION providers.csv | providers.csv line 25 col name | given name 'Juniper' in 'Juniper Physical Therapy' [NOT EXPECTED]
  - EXCEPTION providers.csv | providers.csv line 25 col practice | given name 'Juniper' in 'Juniper Physical Therapy' [NOT EXPECTED]
  - note: Interpretation: the bullet's parenthesis says invented provider names in billing_name are expected, and data/stage-a/README.md says r5 removed shared SURNAMES only. A given name alone is not a member's name, so these hits are listed as observations; they are not counted against 7a. The reader should judge whether a provider sharing a member's given name matters

#### 7b: No NPI starts with 1 or 2
- Result: **PASS**; rows/items checked: 1634; exceptions: 0
  - note: NPI first digits seen: {'9': 1634}

## 8. Keys and minimal change

#### 8a: East Calder headers unique on (batch_id, source_seq, icn); every line joins to exactly one header
- Result: **PASS**; rows/items checked: 469; exceptions: 0
  - note: 225 EC header keys; headers with no lines: none; line keys (header key + line_no) also unique

#### 8b: Every reference table has a REF-A-* row in load_manifest.csv
- Result: **PASS**; rows/items checked: 9; exceptions: 0
  - note: Reference tables = F-D1's list (rules, codes x3, crosswalk, precedence, providers, status domains) plus report_cutoffs.csv (revision 1.1 table: REF-A-REPORT-CUTOFFS). Also checked every input file is in some load row

#### 8c: report_cutoffs.csv pairs each cutoff with its service window (as F-D4)
- Result: **PASS**; rows/items checked: 3; exceptions: 0
  - note: F-D4 parsed from the decisions file: {'CUT-2024-YE': ('2025-01-10T00:00:00Z', '2024-01-01', '2024-12-31'), 'CUT-2025-H1': ('2025-07-10T00:00:00Z', '2024-01-01', '2025-06-30'), 'CUT-FINAL': ('2025-10-10T00:00:00Z', '2024-01-01', '2025-06-30')}

#### 8d: r3 -> r4 changed only line end dates and added claim BB009100001 (from digests; content not available)
- Result: **PARTIAL: file-level digests consistent with the claim; column-level content COULD NOT DETERMINE**; rows/items checked: 56; exceptions: 0
  - note: changed (reference/manifest/planted, outside the request's wording but declared in data/stage-a/README.md): inputs/load_manifest.csv
  - note: changed (reference/manifest/planted, outside the request's wording but declared in data/stage-a/README.md): inputs/payer_precedence.csv
  - note: changed (reference/manifest/planted, outside the request's wording but declared in data/stage-a/README.md): inputs/report_cutoffs.csv
  - note: changed (reference/manifest/planted, outside the request's wording but declared in data/stage-a/README.md): inputs/rules.csv
  - note: changed (reference/manifest/planted, outside the request's wording but declared in data/stage-a/README.md): planted/planted_cases.csv
  - note: 20 of 56 files differ r3->r4: claim files ['inputs/bb_claims_header_2025Q3.csv', 'inputs/bb_claims_lines_2024Q2.csv', 'inputs/bb_claims_lines_2024Q3.csv', 'inputs/bb_claims_lines_2024Q4.csv', 'inputs/bb_claims_lines_2025Q1.csv', 'inputs/bb_claims_lines_2025Q3.csv', 'inputs/ec_claims_lines_2024Q4.csv', 'inputs/ec_claims_lines_2025Q1.csv', 'inputs/ec_claims_lines_2025Q2.csv', 'inputs/hw_claims_lines_2024Q2.csv', 'inputs/hw_claims_lines_2024Q3.csv', 'inputs/hw_claims_lines_2024Q4.csv', 'inputs/hw_claims_lines_2025Q1.csv', 'inputs/hw_claims_lines_2025Q2.csv', 'inputs/hw_claims_lines_2025Q3.csv']
  - note: unchanged claim header files: ['inputs/bb_claims_header_2024Q1.csv', 'inputs/bb_claims_header_2024Q2.csv', 'inputs/bb_claims_header_2024Q3.csv', 'inputs/bb_claims_header_2024Q4.csv', 'inputs/bb_claims_header_2025Q1.csv', 'inputs/bb_claims_header_2025Q2.csv', 'inputs/ec_claims_header_2024Q1.csv', 'inputs/ec_claims_header_2024Q2.csv', 'inputs/ec_claims_header_2024Q3.csv', 'inputs/ec_claims_header_2024Q4.csv', 'inputs/ec_claims_header_2025Q1.csv', 'inputs/ec_claims_header_2025Q2.csv', 'inputs/ec_claims_header_2025Q3.csv', 'inputs/hw_claims_header_2024Q1.csv', 'inputs/hw_claims_header_2024Q2.csv', 'inputs/hw_claims_header_2024Q3.csv', 'inputs/hw_claims_header_2024Q4.csv', 'inputs/hw_claims_header_2025Q1.csv', 'inputs/hw_claims_header_2025Q2.csv', 'inputs/hw_claims_header_2025Q3.csv']; eligibility files changed: none
  - note: BB009100001 header is in ['bb_claims_header_2025Q3.csv'] (r6); the only header file changed r3->r4 is ['inputs/bb_claims_header_2025Q3.csv']
  - note: git history search for r3/r4 file contents: shallow=true, 27 commits reachable, 65 distinct stage-a blobs, paths with more than one version: ['data/stage-a/README.md']; blobs matching an r3/r4 digest: ['data/stage-a/inputs/codes_procedure.csv', 'data/stage-a/inputs/member_crosswalk.csv', 'data/stage-a/inputs/report_cutoffs.csv'] (files whose content is unchanged since r3/r4; no CHANGED file's r3 or r4 content is recoverable)
  - note: COULD NOT CHECK: that the changed lines files differ only in service end dates (33 per README), that headers other than BB009100001 and all row identities are unchanged, and the column-level contents of the reference changes. That needs the r3/r4 file contents, which are not in this checkout (see git note). The digest evidence is only consistent with the claim: header files other than bb_claims_header_2025Q3 and all eligibility files are unchanged

## Known-bad controls (each must be rejected)
| bullet | control | mutation | rejected? | new exception keys | status under mutation |
|---|---|---|---|---|---|
| c1a_bb_versions | drop a Bluebonnet version_no | removed BB002400830 version_no 2 | YES | BB002400830 | FAIL |
| c1b_hw_rev | point a valid REV at a missing adj_seq | HW-0500954 REV now names adj_seq 9 | YES | HW-0500954 adj_seq 2 | FAIL |
| c1c_ec_void | void amount not the original's negative | VOID line of 4024000001220 paid -108.00 -> -100.00 | YES | 4024000001220 VOID (batch CLM-EC-2024Q3, seq 80) | FAIL |
| c2a_order | end before start | HW-0502323 line 1 thru_dt one day before from_dt | YES | HW-0502323 line 1 | FAIL |
| c2b_future | service date after processing | BB002401761 line 1 service_to after processed 2024-02-02 | YES | BB002401761 line 1 | FAIL |
| c2c_spans | reversed span | HWE-00002 exclusive end before start | YES | HWE-00002 | FAIL |
| c2d_birth | claim before birth | BBM001161-03 dob moved after its 2024-01-21 claim | YES | BB002401761 (BBM001161-03), BB002401777 (BBM001161-03) | FAIL |
| c2e_death | claim after death | EC00021462 given dod 06/01/2024 | YES | 4024000000339 (EC00021462), 4024000000358 (EC00021462), 4024000000365 (EC00021462), 4024000000383 (EC00021462), 4024000000391 (EC00021462) | FAIL |
| c2f_nicu | NICU starts on 1 January | NICU admit moved to 2025-01-01 | YES | 4024000000031 | FAIL |
| c3a_units | units off by one | HW-0500340 line 1 units 30 -> 31 | YES | HW-0500340 line 1 | FAIL |
| c3b_discharge_cover | truncated discharging line | BB002400219 line truncated to 03-08 (units kept consistent at 8) | YES | BB002400219 v1 | FAIL |
| c3c_interim | interim line ends before statement end | HW-0500340 (INTERIM-FIRST) line ends 09-29, statement_to 09-30 | YES | HW-0500340 v1 | FAIL |
| c3d_nursing | nursing part does not add up | HW-0500129 units 28 -> 27 | YES | 80-day | FAIL |
| c4a_batch | batch_id quarter shifted | BB002401761 header batch shifted to 2024Q2 | YES | BB002401761 seq 1 header | FAIL |
| c4b_learned | learned_at on the wrong day | CLM-HW-2024Q3 learned on the 6th | YES | CLM-HW-2024Q3 | FAIL |
| c5a_coverage | claim outside coverage | BBM001161-03 span now starts 2024-02-01 (claim on 2024-01-21) | YES | BB002401761 | FAIL |
| c5b_precedence | precedence flips to the other payer | P016's BB span active_employment Y -> N (F-B2 makes HW primary, so its BB claims in the overlap are misdirected) | YES | BB002400475 v1, BB002400482 v1 | FAIL |
| c6_planted | planted case points to a missing claim | OCC-041 now names BB002499999 | YES | OCC-041 | FAIL |
| c7a_names | cast name leaked | a billing_name set to a cast member's name | YES | bb_claims_header_2024Q1.csv line 2 col billing_name | FAIL |
| c7b_npi | NPI starting with 1 | an NPI starting with 1 | YES | hw_claims_header_2024Q1.csv line 2 col rendering_npi | FAIL |
| c8a_ec_keys | duplicate EC header key | duplicated EC header 4024000000083 | YES | CLM-EC-2024Q1/1/4024000000083, ECL-000001-1 (CLM-EC-2024Q1/1/4024000000083) | FAIL |
| c8b_ref_loads | reference table without a load row | REF-A-RULES row removed | YES | rules.csv | FAIL |
| c8c_cutoffs | cutoff paired with the wrong window | CUT-FINAL window end 2025-06-30 -> 2025-09-30 | YES | CUT-FINAL | FAIL |
| c8d_r3_r4 | a header and an eligibility file changed r3->r4 | pretend r4 digests also changed hw_claims_header_2024Q2.csv and bb_eligibility.csv | YES | inputs/bb_eligibility.csv, inputs/hw_claims_header_2024Q2.csv | FAIL |

## Summary
- 1a Every Bluebonnet chain has version_no 1..n with no gaps (after F-D5 exact-duplicate removal): **PASS** (0 exception(s))
- 1b Heronwood REV rows name an adj_seq that exists (same hw_claim_id): **PASS (only the expected planted exceptions)** (1 exception(s))
- 1c East Calder VOID rows carry the original's negative amounts (header and every line): **PASS** (0 exception(s))
- 2a Dates physically possible: line/header end not before start; discharge not before admission: **PASS (only the expected planted exceptions)** (1 exception(s))
- 2b Dates physically possible: no service date after the claim's processed date: **PASS (only the expected planted exceptions)** (1 exception(s))
- 2c Dates physically possible: no eligibility span whose start is after its end: **PASS (only the expected planted exceptions)** (1 exception(s))
- 2d No claim before the member's birth date: **PASS** (0 exception(s))
- 2e No routine claim after a date of death: **PASS** (0 exception(s))
- 2f The NICU stay starts on 31 December 2024 (F-C1): **PASS** (0 exception(s))
- 3a Every per_day line's units equal the days in its own inclusive range: **PASS (only the expected planted exceptions)** (2 exception(s))
- 3b Every discharging piece's lines cover [statement_from, discharge) exactly: **PASS (only the expected planted exceptions)** (1 exception(s))
- 3c Every still-admitted interim line ends on its statement end: **PASS** (0 exception(s))
- 3d The 80-day and 112-day nursing stays add up: 22+28+30 and 30+31+30+21: **PASS** (0 exception(s))
- 4a Every claim row's batch_id matches its processed date's quarter: **PASS** (0 exception(s))
- 4b learned_at_utc is the 5th day after the quarter ends, at 06:00Z (claim loads): **PASS** (0 exception(s))
- 5a Every routine claim's service dates are inside a coverage span for its payer member ID: **PASS (only the expected planted exceptions)** (1 exception(s))
- 5b Claims during the Penhallow and P016 overlaps went to the primary payer (F-B1/F-B2): **PASS** (0 exception(s))
- 6 Every occurrence in planted_cases.csv points to rows that actually exist: **PASS** (0 exception(s))
- 7a No member (cast) names appear in any data file (full names, name variants, family names): **PASS** (0 exception(s))
- 7a-ii Cast GIVEN names alone (a stricter reading of 'member names'); judged separately: **OBSERVATIONS, not scored (70 given-name hits)** (70 exception(s))
- 7b No NPI starts with 1 or 2: **PASS** (0 exception(s))
- 8a East Calder headers unique on (batch_id, source_seq, icn); every line joins to exactly one header: **PASS** (0 exception(s))
- 8b Every reference table has a REF-A-* row in load_manifest.csv: **PASS** (0 exception(s))
- 8c report_cutoffs.csv pairs each cutoff with its service window (as F-D4): **PASS** (0 exception(s))
- 8d r3 -> r4 changed only line end dates and added claim BB009100001 (from digests; content not available): **PARTIAL: file-level digests consistent with the claim; column-level content COULD NOT DETERMINE** (0 exception(s))
- controls rejected: 24 of 24
