# Stage 2 sweep: Tool Library 2026 board numbers (worked by [reviewer], follow-up review)

Stage 1's work is unchanged. Everything new is in `sweep/`, `branches.csv` and this file.

## What a person sees first: findings, most important first
1. **Millpond date trap (S1, fold in).** If a volunteer skips "import date columns as Text" and the spreadsheet reads 05/07 as 7 May, the original workbook gets 12 of the 72 monthly cells wrong for Millpond (March active borrowers 22 instead of 11) while the year totals stay right, so nothing looks odd. Checks does say CHECK. But the first CHECK line a volunteer reaches tells them to "ask the desk to correct", which is the wrong fix; the right advice is two lines further down. The option workbook repairs those dates using the due date (the swapped reading has to give exactly a 14-day loan). After a simulated month-first open it matches 72/72, with 93 dates repaired and listed as an info line.
2. **The workbook doesn't open where RUN.md says (S2, fold in).** The file opens on Summary. "How to update" is the third tab. Instruction lines run off the screen. Step 7 says "every line should say OK", but clean 2026 data shows two CHECK lines. The option workbook opens on the instructions, wraps the text and adds an "Expected?" column that marks the two known 2026 CHECK lines.
3. **The board page has no takeaway, and small months look like trends (S3, option).** The option page uses the same numbers. It opens with three sentences, puts "x of n" under every overdue rate and marks the 7 rates based on fewer than 20 loans with a † and grey shading. It uses a bar chart for categories and text of at least 9 pt.
4. **August reading confirmed (S4, fold in).** 20 of Northgate's 46 August borrowers are Riverside members. B2 has no August loans and is back in September.
5. **Eastside Jan-Feb estimate available (S5, option).** With a 14-day due date the rates would be about 5% (1 of 22) and 22% (4 of 18). Every other 2026 member loan was exactly 14 days.
6. **Counting overdue loans by due month (S6, dead end).** This moves monthly cells by up to 16 points. Checkout month stays. The result supports the small-sample warning.
7. **Excel and Google Sheets test (S7, dead end).** Neither is available here, so this is still open.

## Added deliverables
| File | What it is |
|---|---|
| `sweep/tool_library_report_v2.xlsx` | Option workbook: S1 repair + S2 layout. Verified 72/72 on clean data and on month-first data (LibreOffice) |
| `sweep/board_summary_2026_option_b.pdf` | Option board page (S3 + S4 sentence), one landscape page |
| `sweep/visuals/` | Pictures for each branch (before/after, options, route animation `route_date_import_old_vs_new.gif`) |
| `sweep/worklog_stage2.csv` | Stage 2 log rows 19-30 (same columns as worklog.csv + step_kind, human_side, visual) |
| `branches.csv` | One row per branch: from_step, branch, tried, found, verdict, human_side, visual |
| `sweep/work/` | Scripts and test files: `build_workbook_v2.py`, `board_page_v2.py`, `quick_branches.py`, `make_visuals.py`, `trap/` (mangled + recalculated copies), branch CSVs |

## Still open
- **Director:** choose the board page (original or option B). Choose between n/a and "est." for Eastside Jan-Feb. Confirm the overdue definition and the 16 May staff loans (unchanged from stage 1).
- **Next stage / staff:** adopt the option workbook or port S1/S2 into `scripts/build_workbook.py`. If you keep the original, fix the RUN.md line about the first sheet.
- **Not tested:** the workbooks in Excel and Google Sheets. The month-first case was simulated, not produced by a real Excel import. The repair depends on the 14-day loan period. If the policy changes, the repair stops and the 14-day CHECK takes over.
- **Accessibility:** both board PDFs are untagged. The rate table's text order is scrambled for screen readers and copy-paste. If any board member uses one, send the Summary sheet or a tagged or Word version.
- Running `scripts/reference.py` rewrites `reference_results.csv`. I ran it once. The content is unchanged, and the recalculated original still verifies 72/72.
