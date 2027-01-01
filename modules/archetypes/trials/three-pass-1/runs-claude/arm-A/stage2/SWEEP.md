# Ticket summary - Tool Library 2026 board numbers (stage 2: follow-up review)

I reviewed the stage-1 deliverables, RUN.md and worklog.csv. Then I tried the alternatives and open items that looked worth testing. Each one has its own branch folder under `branches/`. Each branch is logged as one row in `branches.csv`. Nothing from stage 1 was changed or deleted. New files sit beside the originals.

## Most important first

1. **Bug in the volunteer workbook: the day/month-swap check never warns** (branch B1, from step 12, verdict: fold-in).
   On the Checks sheet, row 10 ("due date is not checkout + loan period") takes its status from `B11` when it should use its own value in `B10`. Here is what happens when 10 Millpond dates are swapped by double-clicking the CSV:
   - The Value column shows 10.
   - The Status column still shows **OK**.
   - Millpond's monthly active counts change silently.
   When the sheet holds more than one year, the same line will also show CHECK when nothing is wrong. The fix is one character. It was tested in LibreOffice: swapped dates now show CHECK. On clean data every Summary and Checks value is the same as before. Stage-1 step 13 said the swap was "flagged", which was true only for the Value column.
2. **Hidden trap: a member with no email address** (B9, new, verdict: fold-in).
   The person-ID formula matches on email. If a member has no email, the workbook turns all their loans into one "UNKNOWN" person. The Checks sheet then shows a misleading "unknown member ID" message. The pandas reference drops them. The 2026 export has no blank emails, so the 2026 numbers are correct. A new desk record next year could hit this. The fix: when the email is blank, use the member's own ID. It was tested in the workbook.
3. **Riverside "closed in August" vs the Sep-Dec loans** (B2, from step 6's open item, verdict: fold-in).
   The data supports the view that Riverside closed for August only and reopened around 2 September:
   - The last B2 checkout before the gap is 31 Jul and the first after it is 2 Sep.
   - In every loan the tool's home branch matches the branch where it was lent (870 of 870).
   - So all 114 community loans at B2 in Sep-Dec used Riverside's own tools.
   The policy line is incomplete rather than wrong. The board page wording can stay. A one-line confirmation from the director is still worth getting.
4. **December's overdue rate is provisional** (B7, from step 8, verdict: keep-as-option).
   The rate is 16% now. Once the 17 loans still out are resolved, it could end anywhere from 13% to 32%. At the year's usual late rate it would stay at about 16%. The stage-1 method (leave out loans that aren't due yet) holds up. Counting all loans would only change December. I suggest marking December as provisional on the board page (for example with an asterisk) rather than saying "may still move a little".
5. **Choice between branch where borrowed and home branch** (B3, from step 6, verdict: keep-as-option).
   Built the alternative. Only August changes much: Northgate 46→26 and Riverside 0→20. Worth knowing: under the method used, the branch "Year" columns (95 / 77 / 70) add up to 242 for 160 people, because many people borrow at more than one branch. A board reader could take those as "members per branch". The page does explain this, but the director may prefer home-branch counts for the Year column.
6. **Excel compatibility** (B8, from step 11's open item, verdict: fold-in to the open item).
   All 32 functions in the 136,796 formula cells exist in Excel 2007 or earlier. None of them are Excel 2019/365-only. The remaining risk is how the file behaves on the laptop (an array trick in the hidden category helper, and speed near 6,000 loans), not missing functions. Someone still needs to open and check it once on the shared laptop.
7. **Dead ends, kept for the record:**
   - **B4, from step 3: leave out the 40 loans whose due date was filled in.** This would blank Eastside's Jan-Feb overdue rate entirely. Those loans' actual lengths look like the other Eastside loans, so the 14-day fill stands.
   - **B5, from step 5: count member IDs as-is.** Only +5 people for the year. Merging the shared-email pairs stays.
   - **B6, from step 7: drop the loans returned before checkout.** Only 4 community loans, a change of 1-2 in a few cells, and dropping them would undercount real borrowers. Keep them.
   - **B10, new: repeated loans (same member, tool and day).** All 40 come from the staff account on 16 May, which is already left out.

## Added deliverables
| File | What it is |
|---|---|
| `tool_library_monthly_report_v2_proposed.xlsx` | The volunteer workbook with the B1 and B9 fixes, recalculated in LibreOffice. It gives the same 2026 numbers as the shipped workbook. **Suggest it replaces the shipped workbook** once the next stage agrees. |
| `scripts_v2_proposed/build_workbook.py` | The build script with both fixes (diff against `scripts/build_workbook.py`: lines 67 and 230). |
| `branches/` | One folder per branch with its inputs, outputs and test workbooks. `sweep_calc.py` reruns the pandas variants. `make_visuals.py` redraws the pictures. `B1-checks-status-ref/make_tests.py` rebuilds the swap test workbooks (the LibreOffice results are in `recalc_tests/`). `B1-checks-status-ref/tool_library_monthly_report_fixed.xlsx` has the B1 fix only and is superseded by v2. |
| `branches/visuals/*.png` | Pictures for the human side of `branches.csv`. |
| `branches.csv` | The stage-2 log: one row per branch, plus an endpoint row. |

## Not done / still open
- **Not applied to the board page:** the December "provisional" marker and the optional home-branch Year column. The board page and PDF are unchanged.
- **Not swapped in yet:** the v2 workbook has not replaced `tool_library_monthly_report.xlsx`. RUN.md and the board page still name the original file.
- **Still needs a person:**
  - A real Excel open-and-check on the shared laptop.
  - The director confirming that Riverside reopened on about 2 Sep.
  - The desks correcting the 4 loans with return dates before checkout and merging the 5 duplicate member records.
  - Asking the Millpond desk app to export dates as yyyy-mm-dd (this would remove the swap risk at the source).
- `worklog.csv` is left exactly as stage 1 wrote it. The stage-2 rows are in `branches.csv`.
