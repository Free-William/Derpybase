# Can the band fit a 15-minute set?

Try `python3 -B modules/derpish/test_b35_setlist.py`. The programs are
proposed. Run them on sandbox rows with integer slot, seconds and reset.

Use checked order for the running list and past curfew for the time check.
Schedule only when the order is valid and past curfew returns false.
A hold on either check needs correction. A slot can start at zero and
gaps are fine. Include the reset after the final song. Exactly 900 seconds
fits. An empty list takes zero seconds.

Plain play order keeps ties and puts bad keys last. Checked order first
tests the largest slot to propagate bad keys without adding large IDs.
It compares the number of distinct slots with the row count to catch ties.
The test covers interpreter and generated Python, plus SQLite for the
two scalar timing results. SQLite does not return sorted song rows.
