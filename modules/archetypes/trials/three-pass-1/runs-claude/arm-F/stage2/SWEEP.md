# Ticket stage 2: follow-up sweep ([reviewer], [reviewer])

The stage-1 work ([reviewer]) is left untouched: `board_summary_2026.pdf`, `tool_library_report.xlsx`, `reference_results.csv`, `scripts/`, `worklog.csv`, `RUN.md`. Everything from this stage is in `branches.csv` (one row per branch ticket, 10 rows) and `branches/`.

## What I would bring to the director first
1. **Add a note: 160 different members borrowed in 2026, and that's every registered member** (B01, fold-in). The branch totals add up to 242 because 67 people borrowed at two or more branches. A board member who adds them up gets the wrong answer. The note is drafted in `branches/board_addendum_2026_DRAFT.pdf`.
2. **The August jump at Northgate is explained** (B08, fold-in). 20 of Northgate's 46 August borrowers were Riverside members (in other months it's 0-2). Riverside's last loan was on 31 Jul and its next on 1 Sep. That supports the stage-1 reading that it was "closed for August only". The director still needs to confirm the policy wording. This is note 2 of the draft addendum.
3. **The re-run trap is caught, but the warning is easy to miss** (B12, keep-as-option). I made a copy of the workbook and had it read Millpond's ambiguous dates month-first, then recalculated. The Checks sheet does flag it (87 loans not 14 days long against a limit of 39). However:
   - the Summary changes without any warning on it (for example Millpond March goes from 11 to 22 borrowers);
   - the year total stays at 70, so the numbers still look plausible;
   - Checks already shows CHECK on two rows for the normal 2026 data, so volunteers will get used to seeing CHECK.

   Cheap fix, not yet applied: give those two rows 2026 baselines, as row 11 already has, and put an "all OK / look at Checks" line on the Summary sheet.
4. **The overdue definition matters for single months, not for the year** (B07, keep-as-option). Here is how the year rates move under the alternatives [reviewer] noted:
   - counting not-yet-due loans as on time: 10.9 / 9.2 / 12.2%;
   - a 2-day grace period: 10.2 / 8.6 / 10.0%;
   - the definition used: 11.2 / 9.5 / 12.4%.

   Assigning loans to the month they were due instead of the month they went out moves single months a lot (Northgate Oct 18%→4%, Nov 4%→20%). This supports [reviewer]'s caution about month-to-month changes.
5. **Eastside Jan-Feb with the policy 14-day period: 5% (1/22) and 22% (4/18)** (B06, keep-as-option). The result is the same with 15 days. With 13 days February becomes 5/18. The director's call.
6. **The 16 May staff loans look like a Saturday garden event** (B04, keep-as-option). All 40 are Garden tools, mostly returned on Monday 18 May. Counting them would change Garden from 232 to 272, but the category order stays the same. This is a rival reading for the director to confirm. It does not change any figure.
7. **Top 5 tools as an alternative to "top 5 of 5 categories"** (B18, keep-as-option): level 68, hedge trimmer 68, wheelbarrow 60, stand mixer 59, 6ft ladder 59.

Confirmed or closed:
- **B03 (fold-in):** a second, row-level test backs the Millpond day-first reading. Read day-first, 262 of 262 loans come out at exactly 14 days; read month-first, only 8 do.
- **B05 (dead-end):** there are no more duplicate people to find. Email is the only identity key.
- **B09 (dead-end):** correcting the 7 returned-before-checkout rows cannot change any figure.

## Rival readings I can't settle from the data
- **Request 1, active borrowers "per branch":** this could mean by the branch where the loan was made (used) or by the member's home branch. Under the home-branch reading, Northgate August would be 24, not 46. `branches/alt_overdue_rates.csv` has the column `of_whom_home_branch_elsewhere`.
- **Request 2, "share of loans that were overdue":** this could also mean a snapshot of loans out and late right now, rather than a rate by checkout month. Not computed. Ask the director whether that is what the board wants.

## Still open (adds to RUN.md's list; does not replace it)
- None of the fold-ins have been applied to the stage-1 deliverables. The addendum is a draft for the director to approve. The board page and workbook are unchanged.
- B12 workbook fix (Check baselines and a banner on Summary) has not been built.
- Excel and Google Sheets are still untested; no Excel or Sheets is available here. The date-trap test ran only in LibreOffice.
- Questions for the director: overdue definition (B07), Eastside estimate (B06), and whether the staff loans were an event (B04).

## Files added
| File | What |
|---|---|
| `branches.csv` | Branch log: from_step, branch, tried, found, verdict, human_side, visual |
| `branches/board_addendum_2026_DRAFT.pdf` | One-page draft addendum (B01, B08) |
| `branches/alt_overdue_rates.csv` | Per branch and month: the stage-1 rate, each alternative definition, the Eastside estimate, and borrowers from other home branches |
| `branches/library_wide_active.csv` | Distinct people across the library, per month and for the year, compared with the sum of the branch counts |
| `branches/figures/*.png` | The pictures named in `branches.csv` |
| `branches/scripts/` | `load.py` (same rules as `scripts/reference.py`), `alt_rates.py`, `date_trap_test.py` (works on a copy in `branches/work/`), `figures.py`, `addendum.py`, `write_branches.py`. Run them from the ticket folder |
