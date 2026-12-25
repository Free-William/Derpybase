# C48 Q13 · One member disappears only when you look by year

Antigravity flagged three held HbA1c rows in the C48 measured review. The Dec 18–19 Q13 proposals count IDs and distinct members correctly for recorded events. For the result labels in layer/fields.csv, both measures need a qualifying value. Q13 requests no average.

At master 137c3187c6, the 1,500-member synthetic rebuild matches the shipped fact_biomarker.csv byte for byte. The original Q13 returns 384 HbA1c IDs. Only 381 have results. All 113 people have some valid HbA1c over two years. In 2024 the distinction changes reach from 95 people to 94 and even changes reach across **all** biomarkers from 557 to 556. M0000207 has a held June 2024 row and a valid May 2025 result. The two 2025 holds change volume from 182 to 180 and leave reach at 93.

## Tested fork

In memory, derive a restricted has_result=yes only when the approved w_reading value mapped to that biomarker in attrs.csv is nonblank. Filter before counting either reading IDs or members. This preserves all nine categorical BRCA results. A numeric range flag would miss them. Add reading_year from taken_on to expose the masking effect. Query ANY directly to deduplicate members across biomarkers.

All six surface witnesses passed. The original question and eight two-measure plans matched independent source sets across 30 groups per counting rule. The internal audience was correctly refused the restricted filter. Keep internal Q13 explicitly labelled as recorded events if retaining its current access. Offer the tested result question only for an authorized restricted audience. No permission change or product edit. A second family could check a held-only biomarker group, absent in this sample. Never infer zero from suppression.

## Replay

From data/examples/cedar-valley on a reviewed branch, run `python3 build.py --members 1500 --out sample` into a fresh directory, then run the sibling .py there and compare stdout with **-verified.csv**. Ignore the empty unsuffixed CSV collected by sync during the first run. The probe uses an isolated in-memory synthetic layer. The value mapping assumes the twelve current equality rules.
