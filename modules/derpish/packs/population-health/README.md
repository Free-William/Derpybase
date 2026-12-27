# Population health pack (with pharmacy PDC carryover companion)

Load the `population-health` pack in `healthcare/population health` (readmissions, PQI, risk/frailty) or `healthcare/population health/pharmacy` (medication adherence PDC).

## Pharmacy PDC shift-forward carryover (`healthcare/population health/pharmacy`)

* **Core-word freeze note:** Built strictly with the 132 frozen core words (`whole number field`, `field`, `is empty`, `read date`, `is one of`, `not`, `held when`, `days between`, `days after`, `in order of`, `keep`, `each`, `numbered from`, `first n of`, `add up`, `largest of`, `larger of`, `smaller of`, `plus`, `minus`, `times`, `out of`, `less than`, `more than`, `at least`, `is`, `either`).
* **How far existing frozen words reach:** Uncapped CMS/PQA shift-forward early-refill carryover satisfies the max-plus recurrence $e_i = \max(s_i + d_i - 1, e_{i-1} + d_i)$, which has the exact arbitrary-length closed form $e_i = P_i - 1 + \max_{1 \le j \le i}(s_j - P_{j-1})$ where $P_k = \sum_{m=1}^k d_m$. Because shifted intervals are strictly pairwise disjoint, **pdc shifted days**, **pdc shifted ratio**, **pdc shifted adherent**, and **pdc shifted end dates** handle **arbitrary-length `N`-fill histories** (not just fixed 2- or 3-fill unrollings) across all three Python execution paths (interpreter, `load_python`, standalone `to_python`), including pre-window carry-in, post-window spillover clamping, same-day fills, reversed fills, and exact rational thresholds (`72/90 = 4/5` in Q1, `72/91 < 4/5 < 73/91` in Q2).
* **Why `carry over` is recorded on the post-freeze list (`rows/post-freeze-words.csv`):**
  1. Unshifted calendar union under-classifies **62/406 (15.3%)** 2-fill and **62/120 (51.7%)** 3-fill adherent patients, and fixed-3-fill unrolling misses **18/27 (66.7%)** 4-fill cascades (`22/27` missed by union).
  2. The existing-word max-plus closed form is $O(N^2)$, non-obvious for analysts or small models to author/audit, and cannot lower to SQL (`NoSQL` by name).
  3. Bounded/capped carryovers (maximum stockpile caps, multi-day rain-tank storage, battery state-of-charge, reset-on-gap streaks) mix `min` and `max` and cannot be closed-formed at arbitrary $N$ with existing frozen words.
* **Approval gate (R8):** All new pharmacy programs ship as `proposed` (`origin=inferred`, empty `approved_by`) and hold on `data="approved"` or `data="unstated"` until reviewed and approved.

Run the replay with `python3 modules/derpish/test_b35_pdc_carry.py` from the repository root.
