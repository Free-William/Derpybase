# Stage 3: route review

Scope: I compared the request, the data and the delivered result (`tool_library_report.xlsx`, `board_summary_2026.pdf`, `reference_results.csv`). Per the stage rules I did not read the work logs or `branches/`.

**Delivered result checks out.** I recalculated the workbook in LibreOffice 24.2. It matches `reference_results.csv` and the PDF. The data traps are handled: Millpond DD/MM dates, 43 staff and test loans, 5 people registered twice, Eastside's paper due dates in Jan–Feb, the August closure, December loans not yet due, and "Power tools" written with a lower-case t. My question for this stage was whether a better route would have reached the same place.

## Points, most important first

1. **R1: put the board page inside the workbook (reqs 4 and 5). Tried; recommended.**
   The volunteers can re-run the workbook, but the one-page board report is a separate PDF that they can't rebuild. Step 8 of "How to update" tells them to copy the tables in by hand. So requirements 4 and 5 are met by two separate files that can drift apart.
   Prototype: `route/tool_library_report_with_board_page.xlsx`, built by `route/scripts/add_board_sheet.py`. It adds a first sheet called "Board page" with four headline sentences built by formulas, a chart of active borrowers, a colour-shaded overdue-rate table and the top 5. It fits on one printed page and draws all its numbers from Summary.
   - After recalculation, Summary, Checks and Categories match the delivered workbook exactly (0 rows differ). The Board page exports to exactly 1 page.
   - Re-run test: I loaded the exports as they would have looked on 30 Jun 2026 (`route/scripts/simulate_rerun.py`) and the page rebuilt itself with no hand copying. See `route/visuals/board_page_rerun_jun_vs_dec.png`.
   - Still open:
     - LibreOffice draws `#N/A` and `""` as 0 in charts. Because of that, the overdue rate is a shaded table rather than a line, and in a mid-year run the months after "Data as of" show 0 active borrowers on the chart.
     - The chart title has the 2026 Riverside closure note typed in. Move it into Settings before 2027.
2. **R6: count overdue loans by the month they were due, not the month they were checked out (reqs 2, 4 and 5). Tried as an analysis; needs the director's decision.**
   With the delivered method, a month's rate keeps changing until every loan from that month comes due. I simulated the 11 month-end re-runs of 2026 (`route/scripts/revision_check.py` produces `route/revision_check.csv`):
   - By checkout month: 29 of 30 first-reported branch-month rates changed later, by 4.5 points on average and up to 13.1.
   - By due month: 2 of 31 changed. Both are loans due on the last day of the month (L00313 and L00644). The delivered rule only judges a loan when its due date is strictly before "Data as of", so these were left out. Changing that to "on or before" makes every month final when it ends.
   - Chart: `route/visuals/overdue_revisions_by_basis.png`.
   - Not built into the workbook yet. It needs a small formula change on Loans plus a new label.
3. **R4: find out which spreadsheet program the shared laptop runs (req 4). Ask the director.** If it's Excel, Power Query's "refresh from folder" removes pasting and the date-import risk altogether. If it's LibreOffice or Google Sheets, keep the formula workbook. This also decides what the charts can show (see point 1).
4. **R3: make the import safe whatever the computer's date settings (req 4). Cheap.** Format Loans!A:G as Text before anyone pastes. At the moment the only guard is a step in the import dialog that volunteers have to remember.
5. **R2: fix the quirks in the desk exports at the source (req 4). Follow-up ticket.** That means ISO dates from Millpond's desk app, staff and test accounts flagged in the export, and the 5 duplicate members merged. The evidence: all 262 Millpond loans use DD/MM, and there are 43 staff/test loans and 5 duplicate emails.
6. **R5: show active borrowers by home branch next to the delivered by-desk view (req 1).** Not worked, because a branch about the August surge already exists.
7. **R7: add the top 5 tools (req 3).** There are only 5 categories, so the top 5 categories is just the whole list. Low priority.

## Files
- `routes.csv`: the log rows. Rows with a human side carry a picture or animation.
- `route/tool_library_report_with_board_page.xlsx`: the R1 prototype. The delivered workbook is untouched.
- `route/revision_check.csv`: the R6 numbers.
- `route/scripts/`: `add_board_sheet.py`, `render_board.py`, `simulate_rerun.py`, `revision_check.py`, `make_visuals.py`.
- `route/visuals/`: `route_change_board_page.gif`, `board_page_before_after.png`, `board_page_rerun_jun_vs_dec.png`, `overdue_revisions_by_basis.png`, `route_options.png`.
- `route/work/`: scratch files (renders, the LibreOffice recalc, the 30 Jun simulation, the `#N/A` chart test).

## For the next person
- Decisions for the director: R6 (the overdue month definition) and R4 (which spreadsheet program).
- If R1 is accepted, fold R3 into it, fix the two chart issues above, and swap the delivered workbook for the prototype.
