# Start each copy on a fresh sheet

Ten copies of 33 pages need **170 sheets** when printed on both sides.
Each copy uses 16 full sheets and one more for page 33. Dividing all 330
pages by two gives 165 and puts the next cover on the previous copy.
At 32 pages the order takes 160 sheets. At 34 it still takes 170.

Run `python3 -B -m unittest test_duplex_example` from `modules/derpish`.
The test loads the proposed program into a temporary language, reads
`orders.csv` and compares the interpreter, loaded Python, standalone Python
and SQLite. It also checks both sides of every power of two through 16,384.
Each answer must be an integer. A value of 170.0 fails Derpish's whole
number check even though it compares equal to 170.

## Follow the 79 steps

* Steps 1–4 read one order and reserve a sheet for the first page.
* Steps 5–67 take blocks of 8,192 pages down to 2 whenever they fit.
  Each adds half the block size in whole sheets. For 33 pages the remaining
  32 add 16 sheets. A leftover single page fits on the reserved sheet.
* Steps 68–70 use the page count for single-sided printing or the block
  result for duplex, then multiply by copies.
* Steps 71–79 return zero for an out-of-range integer order. Reject that
  order before billing or adding up a batch.

Use synthetic integers with 1–16,384 pages, 1 or 2 sides and positive
copies. Keep products within signed 64-bit range. Larger products can
return NULL without a reason in SQLite. This example assumes well-formed
fields. The compact rounding request remains open in `post-freeze.csv`.
