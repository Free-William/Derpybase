# Route review (stage 3 of 3) - [reviewer], data architect lens

Question asked: was there a better way to get from the request to what was delivered? I compared the request, REQUIREMENTS.md, the data and the deliverables (board_summary_2026.pdf, tool_library_report.xlsx, reference_results.csv, and the sweep pass: option B page, v2 workbook, visuals). I did not read the work logs.

![Route map](route/visuals/route_map_branch_tickets.png)

## Verdict in one line
The route was sound and the numbers check out. The word that does not survive the handoff is **"overdue rate" over time**: a month's rate keeps changing until the following month ends, and nothing in the workbook or on the board page says so. That matters most for requirement 4 (volunteers re-running every month in 2027). I worked that branch (R1) and built a small fix.

## Points, most important first

1. **R1 - "Overdue rate for month X" means different things depending on when you read it (worked).**
   I replayed 2026 as a volunteer would have seen it: each month's rate read at the end of that month, then at the end of the next month.
   - Read at the end of its own month: only 70% of the loans can be judged yet (519 of 740). The rate was off from the final rate by **4.5 points on average, up to 13**, and too low 22 times out of 30 (mean -3.6 points).
   - Read at the end of the next month: **identical to final in every cell.** Every 14-day loan is due by then.
   - So the board page's **December 2026 column is provisional** (17 loans not yet due), and in 2027 every newest month will be too. Also, when a volunteer switches Report year to 2027 in January, the final December 2026 rate is never produced.
   - Fix built: `route/tool_library_report_v3_rate_status.xlsx` (a copy of the sweep's v2). It adds a **"Rate status" row** on Summary (row 16: final / provisional for each month and the year, based on Settings "Data as of"), and two rules on How to update: report provisional months as such, and do one extra re-run in February for the old year's December. I recalculated it in LibreOffice. As of 31 Dec it marks Jan-Nov final and Dec provisional. As of 30 Jun it marks Jan-May final, Jun provisional and later months blank. The 2026 figures are unchanged.
   - Evidence: `route/asof_drift.py` → `route/asof_drift.csv`; chart `route/visuals/overdue_provisional_vs_final.png`; old vs new `route/visuals/route_rate_status_old_vs_new.gif`.
   - Still open: the director decides whether provisional months are printed with a marker or left off. Before the January meeting, the December rates on the PDF (Northgate 16%, Riverside 12%, Millpond 22%) should be marked provisional.

   ![Provisional vs final](route/visuals/overdue_provisional_vs_final.png)

2. **R2 - "member" vs "person" (checked, keep).** The work counts people by email, so 5 member records are folded into the people they duplicate. I checked that this is a re-registration and not a shared household email. The pairs never borrow on the same day at two branches, and each second record was made at Millpond. Counting by member_id instead changes 1 of 36 monthly cells (Millpond May, +1) and the year total from 160 to 165. Keep the rule. One wording fix: option B's headline says "160 different **members**". It should say **people**, because "member" on the export means a registration record.

3. **R4 - fix dates at the source (proposed, not tried).** The route repairs Millpond's DD/MM dates downstream every month (a TEXT-import step, plus the v2 auto-repair). A one-page export agreement with the three desks would remove the trap at the source: ISO dates, due date always filled, member_type filled, categories from a fixed list. This needs the Millpond desk, whose old app may not support it. Keep the repair as a safety net either way.

4. **R3 - "per branch" (proposed, question for director).** The delivered work counts a loan at the branch where it happened. The other reading is the member's home branch, and the sweep's August picture already shows the difference. Ask the director one line. Default: keep the current definition.

5. **R5 - one "Words we use" sheet (proposed).** The definitions are consistent today, but they're spread across How to update, the Checks notes and the PDF small print. One sheet would keep them from drifting in 2027 rewrites. It should name person, active borrower, judged, overdue, provisional, and B2 = Eastside until 30 Jun / Riverside from 1 Jul.

6. **R6 - lighter rebuild (looked at, not worth it now).** The per-row formulas (4000-row cap, ~1 MB) recalculate in about 22 s headless including LibreOffice start-up. At ~900 loans a year the cap lasts about 4 years. Revisit later.

## Requirement map
| Req | Served by |
|---|---|
| 1 Active borrowers | R2 (checked), R3 (question) |
| 2 Overdue rate | R1 (worked) |
| 3 Top 5 categories | no new route. Only 5 categories exist; the case-insensitive merge of "Power tools" is stated in the rules |
| 4 Volunteer re-runs | R1 (worked), R4, R5, R6 |
| 5 One page | R1 (provisional December marker), R2 (wording) |

## Files from this stage
- `routes.csv` - one row per route (off_step, route, serves, tried, verdict, human_side, visual)
- `route/tool_library_report_v3_rate_status.xlsx` - v2 plus the Rate status row and two update rules
- `route/asof_drift.py`, `route/asof_drift.csv` - the replay behind R1
- `route/build_v3.py` - how v3 was made from v2 (re-runnable)
- `route/make_visuals.py`, `route/visuals/` - route map, provisional vs final chart, old vs new GIF

Not done here: I did not regenerate the board PDF with the provisional marker or the "people" wording, because that's a director decision (see R1, R2).
