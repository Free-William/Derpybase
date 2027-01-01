# Route review: stage 3 of 3 ([reviewer]: [reviewer], QA/SRE lens)

**Question:** Can volunteers build, test and maintain this simply? Was there a better way to get here?
**Read:** TICKET.md, REQUIREMENTS.md, data/, check/, the deliverables (both workbooks, board summary, visuals, branch outputs). I did not read work logs or branch tickets.
**Rows:** `routes.csv` (9 rows). **Evidence:** `route_tests/` (scripts, results, proposed workbook, visuals).

## Bottom line
The delivered route is sound. A spreadsheet that volunteers paste into is the right choice for R4. I ran it end to end and its numbers are right. The route's weak spot is the Checks sheet. It catches bad dates, but it does not check that the loan counts add up. **Three ordinary mistakes change the board numbers while every check still says OK.** Two small checks fix that and change no number (RT1). One print setting makes the Summary sheet the one-page board report (RT5). Both changes are built in `route_tests/tool_library_monthly_report_v3_proposed.xlsx` and I tested them.

## Points, most important first

1. **I ran it (RT0).** I pasted data/*.csv into v2 and recalculated it headless in LibreOffice. The Active table equals `check/ref_active.csv`, and the overdue rates and Top 5 equal the board page. All 12 Checks show OK or info.

2. **Silent failures (RT1, data trap).** I ran the smallest bad inputs through the real workbook (`route_tests/break_tests.csv`):
   | Input | What happens | v2 Checks | v3 Checks |
   |---|---|---|---|
   | New export pasted *below* the old one | Loans 870→1740, Top 5 doubled. Active and overdue % unchanged, so it looks plausible | all OK | CHECK: 913 repeated IDs |
   | 25 loans coded `B4` (new branch) | They drop out of the branch rows, but the All-branches rows still include them, so the rows stop adding up | all OK | CHECK: 25 missing |
   | Desk writes `B1 ` with a trailing space | 29 Northgate loans vanish (330→301) | all OK | CHECK: 29 missing |
   | Nothing pasted, or a header row pasted | caught | CHECK | CHECK |
   | New category ` bikes`, year 2027, 5,990 loans | handled correctly | OK | OK |

   The fix: `Checks!B15 = loans counted − Summary!N24` and `Checks!B16 = repeated loan IDs` (helper column `Loans!AD`). With the real data the v3 Summary matches v2 cell for cell.

3. **The board page should come out of the monthly refresh (RT5).** `board_summary_2026.html` was built once by the analyst. Volunteers can't regenerate it. v2's Summary sheet prints on 2 pages, with Jan–Jun on one and Jul–Year on the other. With print area A1:N33, landscape and fit-to-1-page, it prints on **1 page** (checked by PDF export). Keep the 2026 HTML as this year's narrative.

4. **Scale is fine, so no rebuild (RT3 rejected).** At 5,990 loans (the workbook's limit, about 6× today's volume) the headless recalc takes about 9 s for v2 and about 11.5 s for v3, including LibreOffice start-up. These timings are noisy. Rebuilding on pivot tables isn't worth the churn. Recalc while editing on the shared laptop is untested.

5. **Open, not built:**
   - RT4: the Summary branch rows are hardcoded to B1–B3 even though Settings says "add a row".
   - RT4b: the All-branches rows don't sum the branch rows.
   - RT2: ask Millpond to export ISO dates, which would remove the riskiest manual step (text import).

   RT1's check (a) guards against RT4 and RT4b until a real branch change comes.

## Next owner
- Decide whether v3_proposed replaces v2 as the volunteer workbook. If yes, update the "How to update" sheet's step 6 to mention the two new checks. I did not change the instructions text.
- RT2 needs the director or the Millpond desk. RT4 is needed only if a branch opens in 2027.
- Re-run the tests after any formula edit with `python3 -I route_tests/scripts/run_v3.py`, after editing its scenario list (it uses `harness.py` and `run_breaks.py`). I deleted the intermediate xlsx files to save space. Only the two baseline recalc outputs are kept in `route_tests/runs/`.
