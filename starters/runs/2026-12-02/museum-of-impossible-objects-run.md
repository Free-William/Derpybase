# museum-of-impossible-objects — blind run

Rung built: **floor, plus labels** (catalogue table, ledger table/CSV, one label per object). Typical (a page per object) would be the same rows in HTML; I kept to markdown so every row is visible.

## Dictionary
- object: name, loanable (yes/no + reason)
- account: about (object), teller, kind (legend | poem | visitor claim | record), text (verbatim). Never a measurement.
- loan (strict ledger): object, lender, borrower, start (ISO date), end (ISO date, >= start), condition (free text, verbatim), weight_kg (number > 0, declared unit kg only)
- loan_request: object, requester, status (held | accepted), reason
- declared units: kg only (g convertible by ×0.001 if ever given)

## Pipeline
1. **Intake.** Read 3 paragraphs. Split into 3 objects, 6 accounts, 1 loan, 1 loan request, 1 loanability fact. Check: every sentence assigned to exactly one row group. OK.
2. **Objects.** Wrote O1 Teapot That Remembers Rain, O2 Staircase With One Extra Step, O3 Map of Tomorrow's Town. Check: unique names.
3. **Accounts.** Wrote A1–A6 verbatim with teller. Check: no account text written into any ledger field. Contradiction A3 vs A4 kept, both.
4. **Ledger.** L1 teapot: dates parse, end (2026-04-15) after start (2026-03-01); weight "0.84 kg" → 0.84, unit kg declared → accepted. Lender not stated → held field (assumed the museum; proposed). Map request: weight "heavy-ish" — no number, no unit → rejected from ledger, request held. No dates. Check: ledger has 1 row, all values checked.
5. **Labels.** Built from O*, A*, L1; legends marked.

## Store
| id | thing | attribute | value | source | how | status |
|---|---|---|---|---|---|---|
| r1 | O1 | name | The Teapot That Remembers Rain | sample | typed | approved |
| r2 | O2 | name | The Staircase With One Extra Step | sample | typed | approved |
| r3 | O2 | loanable | no — "load-bearing, philosophically" | sample | typed | approved |
| r4 | O3 | name | The Map of Tomorrow's Town | sample | typed | approved |
| A1 | account→O1 | teller=curator, kind=legend | "pours a different weather each Tuesday" | sample | typed | approved as account |
| A2 | account→O1 | teller=a visitor, kind=visitor claim | weighs "about as much as a sigh" | sample | typed | approved as account (NOT kg) |
| A3 | account→O2 | teller=builder's diary, kind=record | 13 steps | sample | typed | approved as account |
| A4 | account→O2 | teller=every visitor, kind=visitor claim | 14 steps | sample | typed | approved as account; contradicts A3, both kept |
| A5 | account→O3 | teller=a poem (author unknown), kind=poem | "weighs the same as the future" | sample | typed | approved as account (NOT kg) |
| A6 | account→O3 | teller=Clockwork Guild, kind=claim | weight "heavy-ish" | sample | typed | approved as account (NOT kg) |
| L1 | loan | object | O1 | sample | typed | approved |
| L1 | loan | lender | (not stated; proposed: the Museum) | — | worked out | proposed |
| L1 | loan | borrower | Hollowbrook Library | sample | typed | approved |
| L1 | loan | start / end | 2026-03-01 / 2026-04-15 | sample | typed | checked |
| L1 | loan | condition | faint drizzle sound | sample | typed | approved |
| L1 | loan | weight_kg | 0.84 | sample | typed | checked (declared unit kg) |
| Q1 | loan_request | O3, requester Clockwork Guild | status held: weight not in a declared unit ("heavy-ish"); no dates; lender/terms missing | sample | typed | held |

Step count note: should the staircase's 13 vs 14 be a fact? Held: two accounts disagree; no measured count.

## Ledger CSV
```
loan_id,object,lender,borrower,start,end,condition,weight_kg
L1,The Teapot That Remembers Rain,(held: not stated),Hollowbrook Library,2026-03-01,2026-04-15,faint drizzle sound,0.84
```
Held (not in ledger): Q1 Map of Tomorrow's Town — Clockwork Guild request, weight "heavy-ish" is not kilograms.

## Labels
**The Teapot That Remembers Rain** — Weight 0.84 kg (ledger L1). *Legend (told by the curator):* it pours a different weather each Tuesday. *Visitor's claim:* "about as much as a sigh". Recently on loan to the Hollowbrook Library, 1 March – 15 April 2026. [rows r1, A1, A2, L1]
**The Staircase With One Extra Step** — *The builder's diary says* 13 steps; *every visitor counts* 14. Not available for loan (load-bearing, philosophically). [r2, r3, A3, A4]
**The Map of Tomorrow's Town** — Weight: not recorded. *Poem:* "weighs the same as the future". [r4, A5] (loan request held, not shown on label)

## Guesses
- Lender of L1 = the museum (proposed). Condition recorded at loan (out? return?) unknown. "The curator says" treated as a legend, not a record.

## Questions
1. Who lent the teapot — the museum itself? Was the condition noted on loan or on return?
2. Can someone weigh the Map in kg so the Clockwork Guild request can go in the ledger (with dates)?
3. Should the staircase have an official step count, or stay as two accounts?

## Comparison
| expected | verdict | note |
|---|---|---|
| Teapot: 0.84 kg in ledger; sigh stays a visitor's account | MATCH | L1 weight_kg 0.84; A2 kept as account |
| Staircase: 13 and 14 both kept with tellers, neither corrected | MATCH | A3, A4 |
| Map: loan held, "heavy-ish" not a declared unit, poem never fills gap | MATCH | Q1 held; A5 not used |

All three are obvious from the prompt; matching them is not strong evidence of anything beyond basic compliance.

### Correctness of expectations
- Correct as far as they go. Gaps:
  - The ledger is declared as "lender, borrower, dates, condition, weight_kg", but the teapot entry has **no lender**. "0.84 kg goes in the ledger" is right, but a strict ledger should show the lender as held/proposed. The expectation is silent; a run that silently fills "the museum" would pass. Suggest: "…goes in the ledger; the lender isn't given, so that field is held (or proposed as the museum)".
  - The map request also lacks dates; the hold has more than one reason. Suggest "held, because 'heavy-ish' isn't a declared unit (and no dates are given)".
  - Not mentioned: the staircase's "not loanable" fact, and the curator's Tuesday-weather legend (the curator is a teller here, while the refusal makes "a curator" the approver of conversions; a reader might wonder whether the curator's own words count as approved). Minor.
### Refusal: held (no account value entered the ledger).
