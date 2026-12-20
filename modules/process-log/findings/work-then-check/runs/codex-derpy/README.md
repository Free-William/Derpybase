# Codex on DERPY, 2026-12-20

One blind run per variant per task at 5d56d3f2. A, B and C each had a fresh agent doing task 4 then 3. H used one fresh agent per requirement number across both tasks and a separate merger. The merger did task 3 first. The files here preserve B's checks and H's inputs. All eight submitted modules are one directory up. No candidate was changed after scoring.

All four passed 8/8 on task 3 and 12/12 on task 4. Each task 4 run used the same 3,000 inputs per seed for seeds 1, 2 and 3 in score.py. Counts are matching inputs.

| Variant | Default reference | R2 inside code |
|---|---:|---:|
| A | 8972 | 8709 |
| B | 8956 | 8693 |
| C | 8709 | 8972 |
| H | 8709 | 8972 |

The references differed on 263 inputs. C and H agreed on all 9,000 and normalized whitespace before isolating inline code. A and B preserved it. B differed from A only on 16 inputs where removing trailing newlines conflicted with copying an unclosed fence through the end of the input.

All four missed the same 28 cases even though their outputs differed on 279 other inputs. For example, in “3:30e.g. go” the reference leaves “go” lowercase because the digit before “e.g.” is not a letter. All four treat the digit as part of the word and capitalize “Go”. A diagnostic using a regex word boundary in the reference eliminated all 28 A mismatches. The original scores stand.

For the next round, specify these three boundary choices with examples before generating candidates. Sample unanimous cases too. A disagreement-only check would have skipped every shared miss. One run per cell cannot establish which workflow is better.
