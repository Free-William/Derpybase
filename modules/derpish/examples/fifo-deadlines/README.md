# Which orders are overdue?

At close on March 1, 2024, three units are due March 5 and the next unit
was due February 29. Three units arrive. FIFO gives them to the first
order, leaving **one overdue unit**. Subtracting supply from overdue demand
alone gives zero. This shortcut failed on 878 of 7,381 synthetic histories.

Give `late units` a record with a Python date in `close` and an ordered
list in `events`. Start with one product and no stock. Each posting has
integer `units` (negative orders, positive deliveries) and a date in `due`.
Use the closing date for deliveries and zero postings. Include only events
through close. Validate and sort upstream. Returns and cancellations are
outside this example.

For each order, subtract total supply from demand through that order.
Clamp the result between zero and the order size. Count this remainder
only when the deadline precedes close. Repeated prefix sums take quadratic
work. In cases.csv each pair gives units and days from close.

Run `python3 -m unittest test_fifo_deadlines` from modules/derpish to
compare the interpreter and both Python paths against a unit queue.
