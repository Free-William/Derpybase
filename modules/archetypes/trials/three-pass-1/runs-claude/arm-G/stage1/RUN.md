# Ticket summary - Tool Library 2026 board numbers (stage 1: worked)

## Deliverables (in this folder)
| File | What it is |
|---|---|
| `tool_library_monthly_report.xlsx` | The volunteer workbook. Formulas only (no macros, no programming). Sheets: How to update, Summary (all three requested tables + loans count), Checks, Settings, Members, Tools, Loans. Loaded with the 2026 data and already calculated. Holds up to 6,000 loans. |
| `board_summary_2026.pdf` / `.html` | The one-page board summary (A4 landscape). |
| `scripts/build_workbook.py` | Rebuilds the workbook from the CSVs (for whoever maintains it; volunteers don't need it). |
| `scripts/build_board_page.py` | Rebuilds the board page from a calculated workbook. |
| `scripts/reference_calc.py` | Independent pandas calculation used to check the workbook. Outputs in `check/ref_*.csv`. |
| `worklog.csv` | Step-by-step work log for the next person on the ticket. |

## Headline 2026 numbers (community members only)
- 870 loans; 160 different people borrowed (Northgate 95, Eastside/Riverside 77, Millpond 70).
- Overdue rate for the year 11.1% (Northgate 11.2%, Eastside/Riverside 9.9%, Millpond 12.4%).
- Categories by loans: Garden 232, Power Tools 203, Hand Tools 172, Kitchen 152, Ladders 111. There are only five categories, so "top 5" is the full list.
- Monthly tables are in the workbook Summary sheet and on the board page.

## Definitions used (decided without waiting on the director, as asked)
- Loans counted by checkout date, at the branch where checked out. Report year = 2026; as-of date 2026-12-31.
- Active borrower = person with >=1 loan at that branch in the month. "All branches" row counts each person once.
- Staff (M0166, 40 loans on 16 May at Northgate, 2-day loans) and test (M0167, 3 loans) accounts excluded.
- Member IDs sharing an email (5 pairs, B1/B3) treated as one person (lowest ID).
- Overdue = returned after due date, or unreturned with due date before the as-of date. Rate denominator = loans with a known result (17 December loans still out and not yet due are left out).
- Eastside Jan-Feb loans have no due date (paper slips, per policy): due = checkout + 14 days (40 loans).
- Millpond checkout dates are dd/mm/yyyy (old desktop app); everything else is yyyy-mm-dd. Workbook parses both.
- Category spelling tidied ("Power tools" -> "Power Tools").

## Verification
- Workbook recalculated in LibreOffice; every Summary cell (active borrowers, overdue rates) matches the pandas reference exactly; categories match.
- Robustness tested: real-date cells, an invalid text date (flagged on Checks), and a simulated day/month swap (flagged by the "due != checkout + 14" check).

## Left open (for the director / next stage)
1. **Riverside closure vs data.** Policy says Riverside (B2) "was closed in August 2026 after the flood; its members borrowed at Northgate". Data: B2 has zero loans in August but 117 loans Sep-Dec. Reported as recorded; the board page says Riverside shows loans again from September. Need confirmation it reopened (vs. loans keyed to B2 while happening elsewhere).
2. **Branch attribution choice.** Counted where the loan happened. Alternative: by member's home branch (would move ~26 August Northgate loans to Riverside). Not built; noted for follow-up.
3. **Date import risk.** If a volunteer double-clicks the CSV, a non-UK-locale spreadsheet can silently swap Millpond day/month. Mitigated by instructions + a Check line, not eliminated. Best fix: ask the Millpond desk app to export yyyy-mm-dd.
4. **Data quality for desks:** 7 loans returned 1-5 days before checkout (kept, none overdue); 5 duplicate member records to merge.
5. Workbook not opened in real Microsoft Excel (only LibreOffice); formulas avoid Excel-365-only functions, but a quick open-and-check on the shared laptop is advised.
6. Overdue rate for December may still move as the 17 outstanding loans resolve.
