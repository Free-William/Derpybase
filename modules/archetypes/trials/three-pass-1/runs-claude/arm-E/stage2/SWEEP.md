# Ticket summary: Tool Library 2026 board numbers (stage 2, follow-up review)

Stage 1 (RUN.md, worklog.csv, deliverables) is unchanged. Everything from this stage is in `branches/`, and each branch is one row in `branches.csv`.

![sweep map](branches/sweep_map.png)

**In plain words:** The stage-1 numbers hold up. Two things should change before the board sees them. December's overdue rates are mostly loans that were a few days late over the holidays, so they should be marked provisional. The spreadsheet's check for scrambled Millpond dates was set too loose to catch problems next year. One more point is the director's call: which branch looks "worst" for overdue depends on whether a loan returned one day late counts.

## Findings, most important first

1. **December rates are mostly export timing (branch 11, fold-in).** 9 of the 12 December overdue loans were still out and only 1-6 days past due on 31 Dec. Millpond's December 22% (5/23) comes entirely from these loans; without them it is 0/18. Northgate goes from 16% to 5%, Riverside from 12% to 8%. *Proposed:* mark December as provisional on the board page and recompute after the January export. Stage 1 noted the 17 not-yet-due loans but missed these.
2. **The date tripwire on the Checks sheet would miss misread dates in 2027 (branch 09, fold-in).** Row 11 ("due date not 14 days after checkout") only flags above 39, because the 2026 staff 2-day loans were absorbed into the threshold. In a simulated 2027 re-run with 20 Millpond dates misread month-first, row 11 showed 9 / OK. The only CHECK came from the "returned before checkout" line, and its note tells volunteers it is a desk typing error. Millpond's February showed 16 active borrowers instead of 18. *Fix, built on a copy:* `branches/09_checks_tripwire/tool_library_report_checks_fix.xlsx`. Row 11 counts member loans only and flags above 0, and both notes now name misread dates. The fixed copy still matches pandas on 72/72 cells for 2026 (row 11 = 0, OK) and flags the 2027 test. *Proposed:* replace the delivered workbook with this copy, or make the same 4-cell edit in `scripts/build_workbook.py`. Stage-1 open item 5 relied on this check.
3. **The overdue definition decides which branch looks worst (branch 03, keep-as-option, for the director).** Of the 90 overdue loans, 19 were 1-3 days late; the median is 11.5 days. Counting by due month, or dividing by all loans, moves year rates by less than 0.5 points. A grace period changes more. With 3 days of grace, Millpond goes from 12.4% to 8.6% and Northgate (9.7%) becomes the highest. With 7 days, Millpond is the lowest (4.7%). This belongs with stage-1 open item 1 (confirm the overdue definition).
4. **Millpond day-first reading confirmed row by row (branch 01, fold-in).** All 262 Millpond loans are exactly 14 days from checkout to due date when read day-first. That includes the 101 ambiguous rows that the step-3 range check could not settle. Read month-first, only 8 of those 101 come out at 14 days. Stage-1 open item 5 can cite this as evidence.
5. **Northgate's August 46 (branch 04, keep-as-option).** The 46 are 24 Northgate members, 20 Riverside members and 2 Millpond members. Northgate's own members (24) are in their normal range. Across the library, 64 people borrowed in August, so the closure caused no dip. Option: add a library-wide row to the board table (monthly 45-67; 160 people for the year, which is every member on file).
6. **Riverside closure window (branch 05, fold-in).** B2 has no checkouts from 1 Aug to 31 Aug (last 31 Jul, next 1 Sep), and 1 of the 12 loans due in August was late. This supports the stage-1 reading of "closed for August only" (open item 2). The director still has to confirm it.
7. **Eastside Jan-Feb estimate (branch 02, keep-as-option).** All 830 member loans that have a due date are exactly 14 days, so checkout + 14 is a well-grounded estimate. It gives January 5% (1/22) and February 22% (4/18); the Riverside year rate moves from 9.5% to 9.9%. Ready to use if the director accepts it (open item 3).

Dead ends (kept as rows): never-returned loans re-lent (06: a tool_id covers several copies, so this proves nothing); dropping returned-before-checkout loans (07: under 0.2 points); further duplicate members (08: none); recalculation time at 3,950 rows (10: about 25 s in LibreOffice, no problem).

## Still open
- Director decisions: overdue definition and grace (03), the Eastside estimate (02), and whether to add the December-provisional note and the library-wide row to the board page (11, 04). The stage-2 changes are **not** applied to `board_summary_2026.pdf` or `tool_library_report.xlsx`. Folding them in is the next step.
- Excel and Google Sheets are still untested. Stage 2 also tested only in LibreOffice.
- Where Riverside August returns were handed in is not in the data.

## Files added
`SWEEP.md`, `branches.csv`, `branches/` (`load.py`, `run_branches.py` reproduce branches 01-08, 11 and the pictures; `09_checks_tripwire/simulate.py`; `10_recalc_time/timing.py`; per-branch CSVs and PNGs; `09_checks_tripwire/*.xlsx` test copies and the fixed workbook).
