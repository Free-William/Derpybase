# Explain a held booking

Use booking_preview.prepared with the two previous examples. The adapter formats distinct reasons in rules.csv order. Grid, context and unexpected engine notes carry their own values. Input validation collects independent failures before attempting a search. Supply structurally valid room records and diaries as in booking-grid.

When no candidate fits the window, check all posted candidates independently for availability. A diagnostic match cannot become an offer. With no postings there is also no shared posted slot. With eligible candidates, only those candidates count. A missing or invalid clock, notice or horizon blocks offers. Check availability across the requested start or all postings in that case. Missing buffers prevent that check. Only an empty list or tuple counts as no postings. The end of the window is exclusive.

Run python3 modules/derpish/test_b35_hold_reasons.py. Each cases.csv row uses two free people over minutes 0 through 3 and one room A with zero setup and cleanup, open throughout when free is 1. Of 1,536 rows, 740 fail before the room check and 433 more lack a shared slot. The remaining 363 give the earliest start.
