# Ticket stage 2 - follow-up review ([reviewer]: what can people see, understand and do?)

Stage-1 work is untouched. Everything added is in `sweep/` plus this file and `branches.csv` (one row per branch: from_step, what was tried, what was found, verdict, optional human side + picture).

## Most important first

1. **The monthly refresh instructions break the workbook over time (BR8, fold-in).** How-to step 3 says "Delete the old rows, then paste". Deleting whole rows also deletes formula rows. Tested in LibreOffice on a copy: one refresh shrinks every Summary range from 6,001 to 5,088 rows. In a simulated later month with 500 formula rows left, Summary showed **477 loans instead of 870 and Checks still said OK**. Projected: about May 2027 if each export holds all loans so far.
   Fix, built and tested as `sweep/br8_delete_rows/tool_library_monthly_report_v2.xlsx`:
   - New step 3: type `A2:G6001` in the Name Box, then press Delete.
   - The data sheets are protected with no password. Paste columns stay unlocked, so deleting rows is refused.
   - Calculated headings say "(formula)", so the cue isn't colour-only.
   - New Check line: "Loans pasted below the formula area".
   - How-to text wraps.
   Summary values are identical to stage 1.
   Animation: `sweep/visuals/br8_route_change.gif`.
2. **The board page doesn't show the story at a glance (BR1, fold-in).** It opens with two 13-column tables. The August flood, the year's one big event, only shows if you find a 0 and a 46 in a row. `sweep/br1_board_page/board_summary_2026_v2.pdf` keeps every number and adds:
   - a one-sentence lead
   - a line chart with direct labels
   - overdue counts under each %
   - a language tag, header scopes and alt text
   It's still one tagged A4 page. I looked at the render (`sweep/visuals/br1_board_page_v2-1.png`).
3. **Monthly overdue % per branch is mostly noise (BR2, fold-in, already in the v2 page).** Each cell rests on 12-52 loans and 0-5 overdue loans. Northgate's Feb 26% is 5 of 19. Picture: `sweep/visuals/br2_small_numbers_before_after.png`.
4. **Riverside reopening (BR4, fold-in as evidence, still confirm).** All 278 loans keyed to B2 were Riverside-owned tools, including the 114 from Sep to Dec, and about 90% went to Riverside members, the same as before the flood. In August, Northgate lent only its own tools (26 of its 52 loans went to Riverside members). This fits a September reopening.
5. **Home-branch counting (BR3, keep-as-option).** Only August really changes: Northgate 46 -> 26, Riverside 0 -> 20. Picture of both options: `sweep/visuals/br3_attribution_options.png`. The director chooses. The shipped option answers "how busy was each desk".
6. **Dead ends, kept on record:**
   - BR5: leaving out the 40 filled-in due dates blanks two Eastside cells.
   - BR6: counting IDs as-is double-counts 5 people.
   - BR7: dropping the 4 back-dated returns removes real borrowing.
   Stage-1 choices stand.

## Still open
- **Folding in.** Replacing the shipped workbook and board page with the v2 files is a hand-on decision. I added them beside the originals, not over them.
- **Excel.** v2 was checked only in LibreOffice, and only through its scripting interface, not by clicking. Two things to confirm on the shared laptop's Excel:
  - the protected sheet refuses row deletion
  - Name Box + Delete clears the cells
- **Riverside reopening.** Still needs the director's confirmation (BR4 is evidence, not proof).
- **Branch counting choice.** Director to choose (BR3).
- **Millpond date format (BR9).** Asking the Millpond desk to export ISO dates is still the only fix at the source. Not tried; it needs the desk.
- **Small text error in the stage-1 board page.** It says "volunteer desk account"; the log says staff account. v2 says staff.

## Reproduce
Run these with `python3 -I` from `sweep/`:
- `scripts/data_branches.py` (BR2-BR7 CSVs)
- `scripts/charts.py`, then `scripts/anim_br8.py`
- `scripts/make_build_workbook_v2.py`, then `scripts/build_workbook_v2.py ../data <out>`, then recalculate in LibreOffice
- `scripts/build_board_page_v2.py <recalc.xlsx> visuals/br1_board_active_chart.png <out.html>`, then print it to PDF with headless Chrome
- `scripts/uno_delete_rows_test.py <copy.xlsx> ../data/loans.csv <rows> [clear]`

`scripts/base.py` uses the same rules as `scripts/reference_calc.py`.
