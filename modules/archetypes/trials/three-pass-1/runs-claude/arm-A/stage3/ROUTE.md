# Stage 3 - route review

What I read: the request (REQUIREMENTS.md), `data/`, and what has been delivered so far (`board_summary_2026.html/.pdf`, both workbooks, `check/`). I did not read the work logs or the `branches/` tickets.
Log rows: `routes.csv`. Worked material: `route/`.

## Verdict in one line
The numbers are right, and they match `check/ref_*.csv` exactly. The weak spot is the route. Requirement 4 (volunteers re-run it monthly) and requirement 5 (one page for the board) were delivered as two separate things, so next month the volunteers can refresh the numbers but not the board page. Putting the board page inside the workbook (R1) closes that gap. I built R1 and it works.

## Points, most important first

1. **R1: board page inside the workbook (requirements 4 and 5). Built and recommended.**
   The board page that was delivered is a static HTML/PDF. Its notes are hand-written ("17 December loans are still out", "20 of the 46 were Riverside members"), and nothing in the workbook can regenerate it.
   - `route/build_board_page.py` adds a **Board page** sheet to the v2 workbook. It has three tables linked to Summary, a "what to know" block in which every sentence is a formula over Checks and Settings, and a line chart of active borrowers. It also has a "Data checks: all OK / N need a look" line and a yellow box where the director can type their own remarks, such as the flood story, which no formula should try to write. The sheet is set to print as one A4 landscape page.
   - Output: `route/R1/tool_library_monthly_report_v3_boardpage.xlsx`, plus its printout `route/R1/board_page_printout_dec2026.pdf`.
   - Verified by recalculating in LibreOffice: all 48 active-borrower cells and all 48 overdue cells equal the reference CSVs, and the PDF comes out as one page. A mid-year test (as-of 30 Jun, later loans removed, one unknown-member loan added) produced the right notes, left out a false "no loans" note for Aug–Dec, and flagged the data check: `route/R1/board_page_printout_midyear_test.pdf`.
   - Not verified: how it renders in Excel, since there's no Excel here. The chart uses a plain openpyxl LineChart and the formulas are SUMPRODUCT/COUNTIF/TEXT only, with no TEXTJOIN or dynamic arrays.
2. **R1b: hand over exactly one workbook.** The two workbooks differ in only two places. Checks!C10 in v1 tests B11 instead of B10, so the "due date ≠ checkout + 14" alarm looks at the wrong cell. Members!E in v2 also handles blank emails. The board page names **v1** as the file volunteers should use. Rename v2 (or v3) to the plain file name and remove the other copy.
3. **R2: remove the riskiest volunteer step at the source (requirement 4). Proposed, not tried.** How-to step 2 (import dialog, set three columns to Text) is where a non-programmer is most likely to go wrong, and on a double-click a swapped Millpond date can pass silently. First ask whether the Millpond desk app can export yyyy-mm-dd. If it can't, a "paste raw lines" sheet can split each line with text formulas so no date is ever auto-converted.
4. **R3: notes on sheet Checks have this year's counts typed in** ("7 in 2026", "5 in the Dec 2026 export", "None in 2026"). They will be wrong next year while the Value column stays right. R1's board-page notes are all formulas. The Checks notes still need a small edit.
5. **R4: "Top 5 categories" is the full list (requirement 3).** The library has exactly five categories. A more useful board item may be the most-borrowed tools: hedge trimmer 68 and level 68 (tie), wheelbarrow 60, 6ft ladder 59 and stand mixer 59 (tie), tiller 58. These are in `route/R4/top_tools_2026.csv`. Every tool has 3 copies, so loans per copy gives the same order. Ask the director before adding this, and choose a tie rule.
6. **R5: future months show 0 in a year-to-date report** (found in the R1 mid-year test). The chart line drops to zero, which reads like a collapse. Blank out months after the as-of date in Summary.
7. **R6: keep 2026 as a known-answer test.** Store the 2026 exports and `check/ref_*.csv` with the workbook, so anyone who edits it later can paste 2026 back in and confirm the numbers.

Checked and kept as is: replacing the whole loans export each month is the right design. Appending only new loans would miss returns on older loans and make past overdue rates wrong.

## Still open for whoever picks this up
- Decide whether R1 replaces `board_summary_2026.pdf` as the board deliverable. If it does, fold R1b, R3 and R5 into one final workbook.
- Open R1 in real Excel on the shared laptop and check the chart and the one-page print.
- R2: question for the Millpond desk. R4: question for the director.
