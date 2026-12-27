# Two rooms sharing a cleanup crew

Run `python3 -m unittest test_shared_crew` in modules/derpish. These proposed booking rows are for synthetic data only. Call team list with visits (scheduled rows) and first (the proposal). Each row has a crew ID (whole number or nonblank text), an integer end minute and whole cleanup minutes.

A crew working from 1 up to 4 can start again at 4. Starting a two-minute job at 3 conflicts. Different crews can work at the same time. The result keeps matching visits in input order, including repeats. Room and staff availability and travel time are separate checks.

Zero minutes is a likely data error. Only the exact text `"no cleanup": "yes"` waives a zero on that row. A positive duration still reserves time. A negative or malformed duration holds even with a waiver. Missing or invalid end minutes and crew IDs also hold. The good cleanup check covers the proposal even for an empty schedule and every visit even for another crew. Checking only inside the keep predicate lost invalid visits in the original test.

The interpreter and both Python exports compare against occupied minute sets across 24 proposals and 52 schedules, plus explicit error cases.
