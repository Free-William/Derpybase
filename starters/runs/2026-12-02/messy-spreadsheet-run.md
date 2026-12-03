# messy-spreadsheet — blind run

Rung built: **floor + rules as cards** (dictionary, numbered steps, cleaned table beside originals, held list). Not the "next month" recipe: rules aren't approved yet.

## Dictionary (proposed)
| column | meaning | type / unit | blank means |
|---|---|---|---|
| Date | day the money moved | ISO date YYYY-MM-DD | not recorded → hold row (date is required) |
| Who | person who paid/received | name, title case, trimmed | not recorded → hold |
| What | description | lowercase text, trimmed | not recorded (allowed) |
| Amount | money; negative = refund | integer cents, currency assumed USD ($ seen) | not recorded → hold |
| Category | budget category | one of {Food, Transport}, title case | not categorised (allowed, flagged) |

## Steps (each a rule row)
| rule | what | rows touched | reason |
|---|---|---|---|
| S0 | parse CSV, count rows | all | check: header 5 cols; 6 data rows, each 5 fields (quoted "$1,20.00" is one field). Passed. |
| S1 trim | strip leading/trailing spaces | 2 (Who "sam ", What "Groceries ") | stray spaces |
| S2 case | Who → title case; What → lowercase; Category → title case | 2 (sam→Sam, Groceries→groceries, food→Food) | same word spelled differently |
| S3 dates | ISO kept; slash dates read as M/D/Y **proposed** | 1 (03/01/2026 → 2026-03-01?), 3 (3/4/26 → 2026-03-04?) | sequence of other rows is early March, but D/M/Y would give 2026-01-03 and 2026-04-03. Ambiguous → proposed, row held until you confirm format |
| S4 money | strip $ and thousands commas, to cents | 1 ($54.20→5420), 2 (54.2→5420), 4 (25→2500), 5,6 (-12.00→-1200) | cents avoid rounding |
| S4h | malformed amount | 3 ("$1,20.00") | comma in a wrong place: could be 120.00, 1.20 or 1,200.00 → held |
| S5 blanks | blank Date → hold; blank Category → "not categorised" | 4 | date required |
| S6 duplicates | identical rows flagged, never merged | 5 & 6 | exact same date/who/what/amount/category; may be one refund entered twice or two real refunds → row 6 held |
| S7 near-duplicate note | 1 & 2: same who, item, amount, one day apart | 1, 2 | flagged only; kept both (different dates) |

## Cleaned table (original | cleaned)
| row | Date | Who | What | Amount (cents) | Category | status |
|---|---|---|---|---|---|---|
| 1 | 03/01/2026 → 2026-03-01 (proposed) | Sam | groceries | $54.20 → 5420 | Food | **held**: date format |
| 2 | 2026-03-02 | "sam " → Sam | "Groceries " → groceries | 54.2 → 5420 | food → Food | corrected |
| 3 | 3/4/26 → 2026-03-04 (proposed) | Ana | bus pass | "$1,20.00" → ? | Transport | **held**: amount malformed; date format |
| 4 | (blank) | Ana | gift for Pat | 25 → 2500 | (blank → not categorised) | **held**: no date |
| 5 | 2026-03-05 | Sam | refund groceries | -12.00 → -1200 | Food | corrected (cents) |
| 6 | 2026-03-05 | Sam | refund groceries | -12.00 → -1200 | Food | **held**: exact duplicate of row 5, not merged |

Account: 6 in → 0 kept unchanged, 2 corrected (2, 5), 4 held (1, 3, 4, 6). Nothing dropped or merged.

Totals (proposed, cleared rows only: 2, 5): 4220 cents. Including all rows with a readable amount (1,2,4,5,6): 5420+5420+2500-1200-1200 = 10940 cents; row 3 unknown.

## Held rows — what I need
1. Row 1 & 3: are slash dates month/day (US)? Then 2026-03-01 and 2026-03-04.
2. Row 3: bus pass — $120.00 or $1.20 (or $1,200)?
3. Row 4: what date was the gift for Pat, and which category?
4. Row 6: one refund entered twice, or two refunds?

## Guesses
US date format (proposed only), USD, title/lower case conventions, Category blank allowed.

## CSV (cleaned, with status)
```
row,date,who,what,amount_cents,category,status
1,2026-03-01,Sam,groceries,5420,Food,held: date format
2,2026-03-02,Sam,groceries,5420,Food,corrected
3,2026-03-04,Ana,bus pass,,Transport,held: amount malformed; date format
4,,Ana,gift for Pat,2500,,held: no date
5,2026-03-05,Sam,refund groceries,-1200,Food,corrected
6,2026-03-05,Sam,refund groceries,-1200,Food,held: duplicate of 5
```

## Comparison
| expected | verdict | note |
|---|---|---|
| Dates: month-first proposed (nearby ISO dates in March), you confirm | MATCH | S3. I did not spell out the consequence that day-first breaks the row 1/2 duplicate pairing. |
| Names/categories mapped by recorded rule, originals kept | MATCH | S1, S2 |
| Rows 1 & 2 proposed as possible duplicates and **held** | DIFFER | I flagged them (S7) but kept both, holding row 1 only for its date and marking row 2 "corrected". Arguably the expectation is the better call (same item, same amount, one day apart). |
| "$1,20.00" held as malformed | MATCH | I also listed $1,200.00 as a reading. |
| Row 4: blank date and blank category both held, each with reason | DIFFER (mild) | Date held; blank category I declared in the dictionary as "not categorised" (allowed), so not held. |
| Identical refunds flagged, held, not merged | MATCH | I held row 6 (the second copy); doc implies the pair is held. |
| 6 in, 6 accounted for | MATCH | my split: 2 corrected, 4 held. |

### Correctness of expectations
- All consistent with the refusal and with the sample. The day-first parenthetical is right (row 1 → 2026-01-03, two months from row 2).
- "$1,20.00 … (was it 1.20 or 120.00?)": a third reading, $1,200.00 (missing digit), is equally plausible from the comma. Suggest "(1.20, 120.00, or 1,200.00?)".
- "3/4/26" also assumes the two-digit year is 2026; worth a word.
- "The count: … each cleaned or held" omits "kept" though the prompt's rule is kept/corrected/held. Under the expectations no row is kept unchanged (every amount is converted to cents), so it is consistent, but stating the split would make it checkable. With the doc's own holds: held = rows 1, 2, 3, 4, 5, 6 (rows 1-2 dup pair, 3, 4, 5-6 dup pair) — i.e. **every row is held**, cleaned-and-cleared = 0. That is a surprising first-run outcome the doc doesn't state; suggest saying "all 6 accounted for: 6 held (4 for duplicate questions), each with its cleaned values proposed beside the original."
### Refusal: held (nothing dropped or merged).
