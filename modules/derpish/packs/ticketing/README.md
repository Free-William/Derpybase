# Reopened seats

Offer a group all its seats or skip it and continue down the waiting line.
This is a proposed policy for the B35 example. It makes no bookings.

From modules/derpish run `python3 test_ticketing.py` or try

```python
from ticketing import make_queue
accepted = make_queue()
line = [{"rank": 3, "size": 2}, {"rank": 1, "size": 4}, {"rank": 2, "size": 2}]
assert accepted(5, 5, 3, line) == [2]
```

The inputs are capacity, booked before cancellations, cancelled and an iterable
of groups. Counts obey 0 <= cancelled <= booked <= capacity. Each group
has a distinct integer rank and a positive integer size. Lower ranks go first.

Use make_queue for input validation. It rejects malformed group dictionaries,
noninteger counts and duplicate ranks with ValueError. Direct pack calls assume
integer counts and valid ranks. Out-of-range counts hold the vacancy result,
and negative vacancies or group sizes below one hold both fits and left.

The pack calculates vacancies, orders the line and decides each offer.
The Python driver carries the returned balance to the next offer and collects
accepted ranks. Set compiled=True to run the same rows as generated Python.

replay.csv is the B35 ticketing grid from codex-derpy, 2026-12-20. Compare
against greedy_ranks. strict_ranks stops at the first group too large and
candidate_ranks tests each group against the original vacancy count.

## Ordered resale

From `modules/derpish`, call `make_replay(data="sandbox")` from `ticketing`. Give the
returned function a nonnegative integer capacity and an ordered stream
of unique one-seat events. S sells a seat and C cancels a booking.
The Python loop passes the free count to the Derpish program `seat change`
and stops as soon as it returns a hold. Positions start at one.

* `make_replay(data="sandbox")(1, "SCS")` returns `(0, None, None)`. The seat sold again.
* `make_replay(data="sandbox")(1, "SSC")` returns `(None, 2, "oversold")`. The later cancellation cannot cure the second sale.

Use `make_replay(compiled=True, data="sandbox")` for generated Python. The replay checks
capacity only. It assumes the caller has verified ticket ownership.
