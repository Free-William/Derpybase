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
noninteger counts and duplicate ranks with ValueError. Direct calls to `seats free` hold Boolean,
fractional, floating-point, missing, text and out-of-range counts with
`bad seat counts`. The first source hold in size, booked, cancelled order keeps
its kind and note even when another count is empty text. Steps 21, 23 and 25
use the same result on both Boolean arms so only a held condition overrides it. Direct offers assume valid ranks,
and negative vacancies or group sizes below one hold both fits and left.

The pack calculates vacancies, orders the line and decides each offer.
The Python driver carries the returned balance to the next offer and collects
accepted ranks. Set compiled=True to run the same rows as generated Python.

replay.csv is the B35 ticketing grid from codex-derpy, 2026-12-20. Compare
against greedy_ranks. strict_ranks stops at the first group too large and
candidate_ranks tests each group against the original vacancy count.

## Offer expiry

Use a unique line name for each new queue. Keep the ledger for the life of
the queue and send the exact offer ID back on timeout. Each immutable row
records the line and sequence in its ID, the rank, size and current state.
A hold becomes expired once. Foreign and repeated events leave all rows alone.
Expired groups stay out of the line. Each release starts at the first group
still waiting. This in-memory sandbox example does not persist across restarts.

```python
from offer_identity import make_offers

start = make_offers(data="sandbox")
book = start("show", 1, 0, 0, [dict(rank=i, size=1) for i in range(1, 5)])
first = book.rows[0].offer_id
book.expire(first)
book.expire(first)
assert [(r.rank, r.state) for r in book.rows] == [(1, "expired"), (2, "held")]
assert book.free == 0
```

Run `python3 test_offer_identity.py` for the 923 duplicate expiry cases.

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

## Keeping flags out of seat counts

Before binding Python records, call `compile.stage_sql_rows(language, program, scope, rows)` for an independent row program. Each result is a SQL tuple or a Derpish Held naming the original one-based row and every boolean field the program reads. A flag in an unused column has no effect. The seven cases in boolean-stage.csv exercise a row that reads size, booked and cancelled with whole number field and calls seats free. See test_b35_boolean_stage.py for the complete call.

Use run_sql_rows for an indivisible batch. It refuses a lossy binding for the entire batch. Once a caller has bound a Python boolean directly to SQLite, even an untyped column stores only 0 or 1. A subsequent read cannot recover the flag.

Staging checks every required field at its original input position. A missing field or another invalid binding raises SQLTableError even when a boolean appears on the same row or an earlier one. Programs without source fields refuse the stream before reading it.

## Ticket-aware replay with retired rows

Use `make_ticket_replay(data="sandbox")` (or `compiled=True` for generated Python) to replay
an ordered stream of `{"ticket": id, "event": "S"|"C"}` rows or `(id, "S"|"C")` pairs through
the Derpish program `ticket change`. Active tickets are kept as
`{"ticket": id, "status": "active"}` rows and cancelled tickets stay in the list as
`{"ticket": id, "status": "retired"}` rows. Reusing any active or retired ticket ID holds
with `"used ticket"`, cancelling an unissued or retired ticket ID holds with
`"inactive ticket"`, and the replay stops on the first held step while preserving the last
valid rows.

## Importing seat counts

Pass the original CSV fields to the sandbox example before any float conversion.
Only ASCII digits in the nonnegative signed 64-bit range become integers.
The proposed `seat counts` program checks each field before calling `seats free`.

```python
import derpish
from seat_import import read_counts

row = read_counts({"size": "5", "booked": "2.0", "cancelled": "1"})
answer = derpish.run(derpish.Language(packs=["ticketing"]), "seat counts",
                     "business/ticketing", {"row": row}, data="sandbox")
assert answer.note == "booked '2.0' is not a whole number"
```

Run `python3 test_seat_import.py` for the B35 float rounding cases and the
2.0 and 2.5 checks in each column. All three engines use the same input rows.
