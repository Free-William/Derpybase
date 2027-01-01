# Route review (stage 3 of 3): [reviewer], [reviewer]

**Question:** can volunteers build, test and maintain this simply? Was there a better way to get here?
**Read:** TICKET.md, REQUIREMENTS.md, `data/`, and the deliverables (`tool_library_report.xlsx`, `board_summary_2026.pdf`, `reference_results.csv`, `branches/` outputs). I did not read work logs or branch tickets.
**Log rows:** `routes.csv` (13 rows). **Trial files:** `route_review/`.

## Bottom line

1. **The 2026 numbers are right. I ran them myself.** I recalculated the delivered workbook from the raw `loans.csv` in LibreOffice and compared it with a separate pandas count. All 36 active-borrower cells, all 36 overdue-rate cells and the top 5 match exactly. Picture: `route_review/figures/endpoint_break_matrix.png`.
2. **Requirement 4 (volunteers re-run it monthly) is the weak spot.** I broke a copy of the workbook 10 ways. In three of them the numbers came out wrong with no new warning:
   - **Millpond dates read month-first in a 2027 file.** Checks shows the same "7 returned before checkout, CHECK" line people saw all of 2026, and the 14-day check passes because its threshold is fixed at 39.
   - **"Data as of" not updated.** Overdue rates are understated (Northgate Jan 2027 shows 12.5% instead of 41.7%).
   - **A desk export pasted twice.** The top-5 counts are inflated and every check still says OK.
   
   Also, the clean 2026 run already shows two CHECK lines, so volunteers learn to ignore CHECK.
3. **A better route branches off the first steps.** Let the workbook handle what the volunteer currently has to remember. I worked this as `route_review/tool_library_report_HARDENED_trial.xlsx`, a copy; the delivered file is untouched. It does three things:
   - It swaps Millpond day/month back when that restores the 14-day loan, so the "set columns to TEXT" import step goes away.
   - It works out "Data as of" from the newest date in the exports.
   - Its Checks show all OK on a clean run, and it adds checks for duplicate loans, an as-of date in the future, and how many dates it corrected.
   
   With the hardened copy, all three silent failures either give the right numbers or show CHECK. Animation: `route_review/figures/route_change_old_vs_new.gif`.
4. **The review found a definition problem that changes the board page's December numbers.** The exports actually run to **9 Jan 2027**. The delivered workbook uses a 31 Dec cut-off for loans still out, but uses January returns for loans already back. So December loans that came back on time are counted, and December loans still out are dropped, which pulls December down.
   - With the export date as the cut-off: Northgate Dec **16% → 30%**, Riverside **12% → 24%**, Millpond **22% → 25%**. Full year: 11.2/9.5/12.4% → 12.5/11.0/12.7%.
   - A consistent year-end snapshot gives 24/15/31%.
   - Workbook and pandas agree on these numbers (`route_review/asof_variants.csv`, chart `route_review/figures/headline_december_rate_by_asof.png`).
   
   **The director needs to choose a reading before the board meets.** I recommend the export date, with the newest month marked "provisional".

## Break tests (smallest bad inputs a volunteer could plausibly produce)

| Case | Delivered workbook | Hardened trial copy |
|---|---|---|
| Same data again | right numbers | right numbers (Dec uses export date) |
| Millpond month-first read, 2026 file | CHECK (52 / 87 rows) | right numbers, 93 dates corrected |
| Millpond month-first read, Jan 2027 file | **wrong, warning looks like 2026's** (Millpond Jan active 17 instead of 22, overdue 0% instead of 4%) | right numbers |
| Jan 2027, Data as of left at 31 Dec 2026 | **wrong, no warning** | right numbers (as-of fills itself) |
| One desk pasted twice | **wrong top 5, no warning** | CHECK (duplicate loan IDs) |
| Correct day-first read (UK-locale laptop) | right numbers | right numbers, no false swaps |
| Header row pasted too | #VALUE! visible | not rerun |
| Empty paste / >4,000 rows / lower-case member IDs | CHECK | not rerun |
| ISO dates with a time added | right numbers | not rerun |

The 2027 cases use synthetic January 2027 loans: the January 2026 rows with the year shifted. Because of that copy, Eastside's January 2026 no-due-date rows reappear, so the "no due date" CHECK in those runs is expected. Full results: `route_review/breaktests.json` (delivered) and `route_review/breaktests_H.json` (hardened). To re-run: `python3 route_review/scripts/breaktests.py [--src=<workbook> --tag=X_] [case ...]`.

## Routes proposed (off which step, which requirement)

| Off step | Route | Serves | Tried | Verdict |
|---|---|---|---|---|
| S1 CSV import | B: workbook fixes month-first Millpond dates (vs A: volunteer import setting) | 4 | yes | recommend |
| S1 CSV import | C: Millpond desk exports YYYY-MM-DD | 4 | no (needs a person) | open: one question |
| S2 Data as of | work it out from the exports | 2, 4 | yes | adopt once the director agrees the December definition |
| S2 overdue definition | one consistent cut-off; latest month "provisional" | 2 | computed 3 readings | needs the director's decision |
| S3 Checks | clean run is all OK; baselines only for 2026; staff/test out of the data checks | 4 | yes | adopt |
| S3 Checks | duplicate loan-ID check | 3, 4 | yes | adopt |
| S3 Checks | fixed "paste 2026, expect these numbers" test sheet | 4 | no | propose |
| S4 formula grid | PivotTable instead | 4 | reasoned | reject: needs a manual refresh, no distinct counts in LibreOffice |
| S4 Loans flag column | remove the #VALUE! shown on 40 rows | 4 | yes | fixed in trial |
| S5 board page | print Summary as the board page (add "closed", footnotes, provisional) | 5, 4 | no | propose: the PDF has hand edits volunteers can't repeat |
| S6 monthly refresh | append only the new month | 4 | reasoned | reject: late returns change old months |

## Still open (for the next person / the director)

- **December definition (decision):** export date (recommended) or year-end snapshot. Then update the board page's December and Year overdue figures. I have not edited `board_summary_2026.pdf`.
- **Adopt the hardened copy or not.** If adopted, it replaces the delivered workbook. Its "How to update" steps 3 and 6 are already reworded.
- **"Data as of" shows CHECK in my runs only because this sandbox's clock reads 31 Dec 2026** while the exports run to 9 Jan 2027. On the real laptop in January it should say OK. I have not verified that on a real laptop.
- **Not tested:** Excel itself. Everything was run in LibreOffice 24.2 (headless), and the formulas use only COUNTIFS, SUMPRODUCT, DATE, MAX and IF. Also not tested: the laptop's real locale, and the hardened copy on the header, empty, >4,000-row, member-ID-case and timestamp cases.
- Ask the Millpond desk whether it can export ISO dates (route C).
- `rows/human-side.csv`, which the ticket names, is not in this folder. I used the step kinds as listed in TICKET.md and put the kind in brackets at the start of each `route` cell.

## Files

- `routes.csv`: log rows (off_step, route, serves, tried, verdict, human_side, visual)
- `route_review/tool_library_report_HARDENED_trial.xlsx`: worked route (recalculated, cached values present)
- `route_review/scripts/`: `harness.py` (paste, recalc, read, plus pandas reference), `breaktests.py`, `harden.py`, `asof_variants.py`, `figures.py`, `show.py`
- `route_review/figures/`: endpoint matrix, fork options, date-trap before/after, December headline chart, old-vs-new route GIF
