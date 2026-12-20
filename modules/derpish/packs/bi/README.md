# Reporting examples

Load the bi pack in the business/reporting scope. Both examples use whole-number inputs.

* **score order** takes rows with wins and points. It lists complete rows by descending wins and then descending points. Ties keep their input order. If either field is null or held, the row stays in the pending group at the end, unchanged. If all rows are pending there is no winner. Each key subtracts its own score from a zero formed by subtracting the other score from itself. That makes both keys depend on both scores. Sort points first, then wins, using stable sorts. The list program runs in the interpreter and generated Python.
* **rate at least as high** takes one line with first_count, first_total, next_count and next_total. Validate before calling it. Each total must be positive and each count between zero and its total. The result says whether the first completion rate meets or exceeds the next. Compare the missed shares in reverse order, multiplying each missed count by the opposite total. For example, 100000008 of 100000009 falls short of 100000009 of 100000010 even when the displayed rates agree. SQLite needs INTEGER inputs and can still return NULL for an overflowing product. Treat that as undecided.

Run the replay with `python3 modules/derpish/test_derpish.py` from the repository root.
