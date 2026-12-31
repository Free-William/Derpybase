# Stage 2 sweep - Tool Library 2026 board numbers (follow-up review, [reviewer])

Read the closed ticket (RUN.md, deliverables, worklog.csv steps 1-15) and opened 11 branches from the logged alternatives and open items, plus a few rival readings. Each branch ran on its own copy. Stage-1 files are unchanged; everything new sits beside them. Row-by-row log: `branches.csv`.

## Most important first

1. **Bug fixed in a copy: the day/month-swap warning never fired (BR1, fold-in).** On the Checks sheet, the status cell for "due date is not checkout + loan period" tested `B11` (loans outside the report year) instead of its own value `B10`. I re-ran the stage-1 swap test in LibreOffice with 5 swapped Millpond dates: the value showed 5, but the status still said **OK**. This was the main safeguard against the open date risk (RUN.md open item 3).
   - New: `tool_library_monthly_report_v2.xlsx`, the same workbook with only `Checks!C10` changed, recalculated in LibreOffice. On the clean 2026 data, every Summary and Checks value matches the shipped copy (0 differences). With the swap, it now shows CHECK.
   - New: `scripts/patch_workbook_v2.py` (makes v2 from the original) and `scripts/build_workbook_v2.py` (the build script with the same one-line fix, so a rebuild won't bring the bug back).
   - **Hand volunteers the v2 workbook, not the original.**
2. **Riverside closed for August only (BR2, fold-in; closes most of open item 1).** The last Riverside-desk loan was on 31 Jul and the next on 2 Sep. From September on, B2 loans are by Riverside-home members (24-28 a month, the same as before the flood) using only B2-home tools. Riverside members made 26 loans at Northgate in August and 0-2 in every other month. That fits the policy wording "closed in August". It doesn't fit the rival reading (loans keyed to B2 while they happened elsewhere), which would need the tools to have moved too. A one-line confirmation from the director is still nice to have, but the risk is low. The board page wording ("shows loans again from September") stands.
3. **Options ready if the director wants them (keep-as-option):**
   - **BR3 home-branch view:** the All-branches row doesn't change. In August, 20 people move from Northgate (46 -> 26) to Riverside (0 -> 20). Other months move by 1-5. Outputs: `branches/BR3_home_branch/`.
   - **BR8 how late "overdue" is:** of 95 overdue loans, 20 were 1-3 days late, 18 were 4-7, 25 were 8-14, 21 were 15-30 and 11 were over 30. **All 11 loans over 30 days are still out, 106-315 days past due, so they are probably lost tools** (list: `branches/BR8_overdue_severity/still_out_overdue.csv`). With a 3-day grace period the year rate would be 9.5% instead of 11.1%. The policy names no grace period, so the shipped rate stands. A separate "probably lost" line for the board and the desks is worth offering.
   - **BR10 top tool types:** "top 5 categories" is the full list of five, so the director may really want the top tools: level 68, hedge trimmer 68, wheelbarrow 60, stand mixer 59, 6ft ladder 59 (tiller 58 is next). There are ties at #1 and at #4-5, so this needs a stated tie rule if used.
4. **Checked and dropped (dead-end, kept as rows):**
   - BR4: leaving out the 40 paper-slip loans would blank Eastside's Jan-Feb rate.
   - BR5: counting raw IDs adds 5 phantom people, and all 5 duplicate pairs used both IDs.
   - BR6: dropping the returned-before-checkout loans changes at most 1.2 points.
   - BR7: an all-loans denominator only flatters December, by about 3 points.
   - BR9: no other desk-like accounts turned up.
   - BR11: the idea that "still out" loans had really been returned because the tool was lent again failed. **A tool_id is a stock line with several copies** (up to 7 out at once), not one physical item. Next stages shouldn't treat it as one item.

## Still open
- Run the v2 workbook in real Microsoft Excel on the shared laptop (stage-1 item 5 still applies). The fix itself is a plain `IF`.
- Director's call on the options: home-branch view (BR3), a "probably lost" line (BR8), top tool types (BR10).
- Desks: chase the 11 long-out loans; merge the 5 duplicate members; correct the 7 return-before-checkout typos (from stage 1).
- Ask the Millpond desk app to export ISO dates. That is still the real fix for the swap risk.
- I didn't regenerate the board page. No reported number changed.

## Files added
| Path | What |
|---|---|
| `tool_library_monthly_report_v2.xlsx` | Volunteer workbook with the Checks fix (recalculated). |
| `scripts/patch_workbook_v2.py`, `scripts/build_workbook_v2.py` | Make or rebuild the fixed workbook. |
| `branches.csv` | Branch log: from_step, branch, tried, found, verdict, human_side, visual. |
| `branches/` | One folder per branch with its outputs. Scripts: `run_branches.py` (BR2-BR10), `br11_ghost_loans.py`, `BR1_checks_status_cell/make_swap_test.py`, `make_visuals.py`. |
| `visuals/` | Pictures for the human side (BR1 before/after PNG + GIF, BR2, BR3, BR8, BR10). |
