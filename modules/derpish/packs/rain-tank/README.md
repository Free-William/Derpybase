# Rainwater storage example

Load the `rain-tank` pack in the `business/rain tank` scope.

* **Event order (rain before use):** All three single-interval recipes (`water over full`, `water still short`, `water left after use`) assume **rain arrives first**, any excess over tank `capacity` runs off immediately as overflow, and then the household draws `demand` from the remaining water.
* **Worked example:** A full 5 L tank (`capacity=5`, `opening=5`) takes `rain=3` L and the household asks for `demand=4` L. Under **rain before use**, `[water over full, water still short, water left after use] = [3, 0, 1]`. Under **draw first**, the same inputs give `[0, 0, 4]`. Across the 1,344 integer grid (`capacity 0..5`, `opening 0..capacity`, `rain 0..7`, `demand 0..7`), reversing event order changes at least one answer on 945 cases.
* **When event order is unknown:** Ask which event happened first before selecting a recipe.
* **Whole measurement units for exact-zero decisions:** When downstream alerts or checks test exact zero (for example `> 0` for overflow, unmet demand, or remaining water), supply **all four inputs** (`capacity`, `opening`, `rain`, `demand`) in whole measurement units and convert back only for display.
  * When measurements come in tenths of a litre, pass whole **decilitres** for every input and divide by 10 only for display.
  * Preserve the source precision when choosing the whole unit (for example, millilitres for thousandths of a litre); do not coarsen measurements.
  * Avoid a global floating-point cutoff (such as `> 1e-9`) that could silently discard real small volumes.
  * **Exact-zero example:** A 0.4 L tank starting with 0.1 L that receives 0.2 L of rain and supplies 0.3 L reports `5.55e-17` L remaining across all four engines (interpreter, loaded Python, standalone emitted Python, and SQLite), so a downstream `> 0` check falsely reports water left; at 0.3 L capacity the same residue appears as false overflow (`water over full > 0`). In whole decilitres (`capacity=4, opening=1, rain=2, demand=3` and `3, 1, 2, 3`), all four engines return exact `0` (`[0, 0, 0]`). Across the 715 boundary cases (`capacity 1..10` dL, `opening 0..capacity`, `rain 0..10` dL, `demand = min(capacity, opening + rain)`), decimal-litre inputs trigger 40 false `> 0` alerts per engine (4 overflow, 14 unmet demand, 22 remaining water), while whole decilitres pass all 2,145 exact-zero checks per engine.
* **Scope boundary:** Single-interval recipes using core arithmetic words only (`field`, `plus`, `smaller of`, `minus`) with 4-way parity across interpreter, loaded Python, standalone emitted Python, and SQLite. Multi-day carryover and negative/invalid input guards are outside this pack.

Run the replay with `python3 modules/derpish/test_b35_derpish_asks.py` from the repository root.
