# Rainwater storage example

Load the `rain-tank` pack in the `business/rain tank` scope.

* **Event order (rain before use):** All three single-interval recipes (`water over full`, `water still short`, `water left after use`) assume **rain arrives first**, any excess over tank `capacity` runs off immediately as overflow, and then the household draws `demand` from the remaining water.
* **Worked example:** A full 5 L tank (`capacity=5`, `opening=5`) takes `rain=3` L and the household asks for `demand=4` L. Under **rain before use**, `[water over full, water still short, water left after use] = [3, 0, 1]`. Under **draw first**, the same inputs give `[0, 0, 4]`. Across the 1,344 integer grid (`capacity 0..5`, `opening 0..capacity`, `rain 0..7`, `demand 0..7`), reversing event order changes at least one answer on 945 cases.
* **When event order is unknown:** Ask which event happened first before selecting a recipe.
* **Scope boundary:** Single-interval recipes using core arithmetic words only (`field`, `plus`, `smaller of`, `minus`) with 4-way parity across interpreter, loaded Python, standalone emitted Python, and SQLite. Multi-day carryover and negative/invalid input guards are outside this pack.

Run the replay with `python3 modules/derpish/test_b35_derpish_asks.py` from the repository root.
