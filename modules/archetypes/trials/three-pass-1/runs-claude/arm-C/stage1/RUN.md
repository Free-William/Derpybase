# Ticket summary: Tool Library 2026 board numbers (stage 1, worked by [reviewer])

## Deliverables (in this folder)
| File | What it is |
|---|---|
| `board_summary_2026.pdf` | One-page board summary (req 1, 2, 3, 5) |
| `tool_library_report.xlsx` | Re-runnable workbook for volunteers (req 4). First sheet "How to update" has the monthly steps; "Summary" has the tables; "Checks" says OK/CHECK |
| `reference_results.csv` | Independent pandas figures per branch and month (loans, active borrowers, overdue, judged, not yet due, no due date) |
| `scripts/reference.py`, `scripts/build_workbook.py`, `scripts/verify.py`, `scripts/board_page.py` | How the figures and files were produced and checked (for staff, not volunteers) |
| `worklog.csv` | 18 step rows: action, decision, alternatives, data used, open items |

## Headline figures (members only, 2026)
- Active borrowers, distinct people per branch for the year: Northgate 95, Riverside (Eastside) 77, Millpond 70.
- Overdue rate for the year: Northgate 11% (36/322), Riverside 9% (22/232), Millpond 12% (32/259).
- Top categories by loans: Garden 232, Power Tools 203, Hand Tools 172, Kitchen 152, Ladders 111 (only 5 categories exist).
- Monthly tables are on the board page and the Summary sheet.

## How the numbers were checked
- The spreadsheet formulas were recalculated in LibreOffice and compared cell by cell with the pandas calculation: 72/72 monthly cells match.
- Hand re-count from the raw CSV: Northgate Feb = 19 member loans, 5 overdue, 15 people. Matches.
- A simulated January 2027 re-run on a copy updated correctly and flagged an unknown tool.

## Rules applied (also on the workbook's first sheet)
- Staff and test accounts excluded (43 loans). People counted by email (5 people have two records).
- Millpond checkout dates are DD/MM/YYYY and are read that way.
- Overdue = returned after due date, or still out past the due date as of 31 Dec 2026. Loans not yet due (17, all December) are left out. Month = month of checkout.
- Eastside Jan-Feb have no due dates, so the rate is n/a (not estimated). Riverside closed in August.

## Left open for the next person / the director
1. Confirm the overdue definition (step 7) and that the 40 staff loans on 16 May at Northgate are desk operations (step 4).
2. policy.md says Riverside "was closed in August"; data shows loans again from September. I read it as closed for August only (step 8).
3. Eastside Jan-Feb overdue rate: n/a. A 14-day estimate is possible if the director accepts it (step 6).
4. Data fixes for desks: 7 loans returned before checkout, 5 duplicate member records, "Power tools" spelling, 11 loans not returned since before December (loan ids in worklog steps 9, 5, 10, 17).
5. Millpond's DD/MM dates are the main re-run risk: if a spreadsheet opens the CSV and guesses, 05/07 can become 7 May. The instructions say to import date columns as Text, and the Checks sheet watches the 14-day loan period to catch it. Better fix: have Millpond export ISO dates.
6. Monthly rates rest on 12-52 judged loans per cell, so one or two late returns move a rate by 5-8 points. The board should read month-to-month changes with that in mind.
7. Workbook tested only in LibreOffice, not in Excel or Google Sheets. Formulas cover 4000 loan rows (about 4 years at the 2026 rate).
