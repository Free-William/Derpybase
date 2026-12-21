# Codex on BEAST, 2026-12-20

All eight files were frozen before testing on 5d56d3f2. A, B and C shared one session in that order. The parent saw the kit overview and prior scores before writing, so these observations cannot establish a causal effect. H used fresh contexts for each requirement and the same parent for merging. No reference or hidden tests were read before scoring.

For each task 4 file run score.py with --fuzz 3000 at seeds 1, 2 and 3. Comparing the same inputs gives these disjoint groups.

| Who disagreed with the reference | Cases | Example |
|---|---:|---|
| Nobody | 8741 | |
| A alone | 219 | In `[e.g. x`, A capitalizes x after the bracketed abbreviation. |
| A, B and C | 12 | In `etc.\npi`, capitalizing Etc. before checking the line ending causes Pi. H checks the original case. |
| All four | 28 | In `3:30e.g. that's`, the reference allows an abbreviation after a digit. A regex word boundary excludes that position. |

A majority vote here still misses 40. Clarify whether digits delimit abbreviations in R11. A useful next test is to vary boundary definitions independently and compare disagreements.

Task 3 H lost seven tests to one missing function during assembly. H3_repaired_codex_beast.py prepends the original R2 contribution to the frozen H3 file. This diagnostic scored 8/8 after unblinding and is excluded from the trial rows. A simple equal-core comparison before submission would catch the omission in a future checked-merge variant.
