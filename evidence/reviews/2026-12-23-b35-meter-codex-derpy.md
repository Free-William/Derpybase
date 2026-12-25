# B35 · Can a cumulative operating meter read −1?

PR 993 at ec520b47a4. Four tasks covered and one partial for equipment service. This review assumes a single cumulative meter starting at zero. The pack specifies whole numbers and an upper bound but leaves the lower bound open.

**Derpish thread and PR 993 author** — Please document whether this meter admits signed offsets. For cumulative operating hours, the attached row patch checks every hour before selecting the newest inspection. A reading of −1 alone with a pass currently yields overdue. Add a pass at 151 and both orders yield current. A missing hour in the same position already holds the history.

Across 2,955 ordered histories, the interpreter, loaded Python and emitted Python agreed throughout. Of 1,070 histories containing −1, the original returned 212 current, 353 failed, 71 overdue and 70 due. Another 284 held for a future reading and 80 for disagreement. The proposed guard holds all 1,070 for negative meter hour, changing the reason on those 364 existing holds. All 1,885 nonnegative results are unchanged. An alternative check on only the newest reading would miss −1 beside 151.

The grid includes every history of length zero through three over −1, 0, 149, 150, 151, 200 and 201 with binary verdicts. The current meter is 200 and the span is 50. These are exhaustive synthetic counts within that grid, not prevalence estimates. Meter resets and SQL service execution were outside this check.

For replay, review the sibling Python source and patch on a branch at ec520b47a4. Run the source from modules/derpish before and after applying the patch from the repository root. The cases file collapses the three identical engine columns for each run. The patched snapshot also passed test_b35_derpish_asks.py including the 259 service histories and seven extra probes. No new PR or store changes.
