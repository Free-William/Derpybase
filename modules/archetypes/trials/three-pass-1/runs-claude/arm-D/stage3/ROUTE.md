# Stage 3: route review ([reviewer], data architect lens)

Question for this stage: does the meaning hold when the work is handed on? The hand-off that matters most here is from the desk exports to a volunteer on the shared laptop, every month in 2027.

Read for this review: REQUIREMENTS.md, `data/`, `check/`, the shipped workbook and the board page. I did not read the work logs or the branch tickets, and I did not use `sweep/`.

## Findings, most important first

1. **R0: the check that should catch swapped dates looks at the wrong cell.** Fix now.
   `Checks!C10` reads `=IF(B11=0,"OK","CHECK")`. Its own count is in B10. B11 is the "outside the report year" line, which is 0 for 2026.
   - I simulated a volunteer opening `loans.csv` by double-click on a laptop that reads dates month-first. The workbook counted 93 mismatched loans in B10, and C10 still said **OK**.
   - In that run, 21 of the 48 active-borrower cells and 20 of the 48 overdue-rate cells were wrong.
   - The fix is one cell: change `B11` to `B10`. I applied it in the R1 copy. The shipped file is unchanged.
   - Picture: `routes/visuals/r0_headline_wrong_cells.png`, `routes/visuals/r1_trap_before_after.png`

2. **R1: a way that doesn't depend on volunteers importing the CSV carefully.** Recommended, and built.
   - **The problem.** Requirement 4 hangs on step 2 of "How to update": import the CSV with the date columns set to Text. That is the step non-programmers are most likely to skip.
   - **Why a repair is possible.** In all three exports, due_date and return_date are always written yyyy-mm-dd. Only Millpond's checkout is dd/mm/yyyy, and 101 of its 262 checkouts are ambiguous. In 2026, due minus checkout was always 14 days for community loans. So the due date can tell which reading of a checkout like 05/07/2026 is correct.
   - **The repair rule.** The typed checkout date stays the date of record. It is replaced only when all three of these hold:
     - it arrived as a real date;
     - due minus checkout is not the loan period;
     - swapping day and month makes it fit the loan period exactly.
   - **Nothing is silently renamed.** The typed value stays in column AD, and every repair is counted on a new Checks line 15.
   - **What I built.** `routes/r1_swap_repair/tool_library_monthly_report_r1.xlsx`. It has new calculated columns AD, AE and AF on Loans, a new H formula, Checks line 15, the C10 fix, and the "How to update" text changed to say a double-click is fine.
   - **Results after a LibreOffice recalculation** (`routes/r1_swap_repair/r1_results.csv`):

     | Run | Active cells off | Overdue cells off | Checks |
     |---|---|---|---|
     | shipped, careful import | 0/48 | 0/48 | all OK |
     | shipped, double-click | 21/48 | 20/48 | all OK (because of R0) |
     | R1, careful import | 0/48 | 0/48 | 0 repaired |
     | R1, double-click | 0/48 | 0/48 | 93 repaired (info) |

     The top-5 categories came out the same in all four runs.
   - **Not tested yet.** I simulated the double-click with openpyxl. I did not test it in real Excel, and I did not test a day-first laptop (which should not swap anything). The repair only works for loans that have a due date and the standard loan period. The 40 Eastside loans with no due date have ISO checkouts, so they aren't at risk.
   - Animation of the old route and the new one: `routes/visuals/r1_route_change.gif`

3. **R4: "February's overdue rate" can mean two things, and one of them keeps changing after it is reported.** This needs a decision from the director.
   - **What shipped.** The workbook counts a loan in its checkout month. Loans from the end of the month aren't due yet when the monthly re-run happens, so the rate rises afterwards.
   - **How much it moves.** I worked this out in pandas, and the year-end numbers match `check/ref_overdue.csv`:
     - With the shipped meaning, the rate went up or down after it was first reported in 11 of 12 months. The average move was 3.2 points, and February went from 10.5% to 18.0%.
     - If a loan is counted in its due month instead, the rate is settled when the month ends: the average move was 0.2 points.
   - **My recommendation.** I didn't switch it. Both are honest meanings, and changing it silently would change what the board compares against. At a minimum, mark the most recent month "provisional" in Summary and on the board page.
   - Data: `routes/r4_overdue_month/overdue_rate_first_vs_final.csv`. Picture: `routes/visuals/r4_overdue_month_options.png`

4. **R3: "person" and "member card" are different words.** Proposed, not tried.
   - The workbook merges member IDs that share an email (5 B1/B3 pairs, and the board page discloses this).
   - A shared household email would merge two real people without anyone seeing it.
   - Proposal: a small "Same person" sheet that the desks confirm. Email matches would only be listed as suggestions on the Checks sheet.

5. **R2: category names go through `PROPER()`.** Proposed, not tried.
   - It gives the right answer today.
   - It would print a new category such as "BBQ & DIY" as "Bbq & Diy", and it can't merge real synonyms.
   - Proposal: a short mapping list (name as typed → name in the report) that volunteers can add to.

6. **R5: B2 in August shows 0, but the branch was closed.** Proposed, not tried.
   - Print "closed", driven by a closure row on the Settings sheet, so that 0 keeps meaning "open, but nobody borrowed".

7. **R6: will the workbook slow down as loans pile up?** Tested, no change needed.
   - A LibreOffice recalculation took 3.5 s at 913 rows, 3.9 s at 1,800 and 8.7 s at 6,000.
   - Small side note: Checks says CHECK at exactly 6,000 loans, because the test is `<6000`.

## What I'd change in the original route, in order

1. Make the R0 one-cell fix to the shipped workbook now.
2. Adopt R1, so that requirement 4 no longer depends on volunteers importing the CSV correctly.
3. Ask the director about R4.
4. Pick up R3, R2 and R5 as small follow-up tickets.

## Still open

- The shipped `tool_library_monthly_report.xlsx` still has the C10 bug. I deliberately didn't change it at this stage.
- R1 hasn't been checked in real Excel, on Windows or Mac.
- The R4 decision is the director's.
- R2, R3 and R5 are only proposals.
- `check/recalc/` was not refreshed.

The scripts for this stage are in `routes/scripts/`: build_r1.py, compare_r1.py, r4_stability.py, r6_scale.py and visuals.py. Each row is also logged in `routes.csv`.
