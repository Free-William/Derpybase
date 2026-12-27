# How long did orders wait?

Give `dated wait` a chronological list of postings for one product, starting with zero stock. Each posting has a Python date in `day` and a signed integer in `units`. Negative values order units and positive values supply them. Keep postings on the same day in sequence. They add no elapsed time between them. Close at the last posting or add a zero on a later closing date. Empty input returns three zeros. Callers validate order and types. Returns and cancellations are outside this example.

Order five units on February 28, 2024, and four on March 3. Deliver six on March 4. Five units wait four days, then nine wait one day. The **total** is 29 unit-days. Filling oldest orders first leaves three units **pending** for one day each. The **served** units account for 26 unit-days.

The rows multiply each closing backlog by days until the next posting. To find what remains open on each order, subtract final supply from demand through that order and clamp the result between zero and the order size. Multiply by days to close. Subtract this pending time from the total to get served time. Repeated prefixes cost quadratic work.

Run `python3 -B modules/derpish/test_fifo_days.py` from the repository root. It loads these proposed rows in memory and checks the interpreter and both Python outputs against a queue of individual units. The grid covers zero through four postings of −3, −1, 0, 1 or 3 with gaps of 0, 1 or 4 days. Counting rows changes 9,010 of 18,081 answers. Filling newest first changes 1,416. These counts can overlap. See [findings.csv](findings.csv).
