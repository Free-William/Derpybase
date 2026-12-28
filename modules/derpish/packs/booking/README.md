# Finding a visit that stays in one room

Use `book one room` at `calendar/booking` with two people's free diaries, a list of rooms and a positive whole-minute duration. Supply one entry per room with a unique text name and its complete diary. A missing, non-text or whitespace-only name holds the request before sorting. Duplicate names return an `ask` action for the requester to distinguish the rooms, even if their diaries differ. Names are compared exactly. An empty list means unavailable, while a missing or malformed diary holds the request. Put every diary on the same timeline first. The end minute is exclusive.

```json
{
  "first": [{"start": 0, "end": 3}],
  "second": [{"start": 0, "end": 3}],
  "rooms": [
    {"name": "B", "diary": [{"start": 0, "end": 1}]},
    {"name": "A", "diary": [{"start": 1, "end": 2}, {"start": 2, "end": 3}]}
  ],
  "duration": 2
}
```

The answer is `{"room":"A","start":1,"end":3}`. Choosing minute zero before checking rooms would miss it. Combining B and A would falsely offer a room change mid-visit.

`merge free intervals` keeps the outer starts and ends of each diary separately. It joins touching spans and handles duplicates, nesting and overlap. Each maximal start pairs with the next surviving end. Checking endpoints against all spans takes quadratic time in the size of one diary.

For each room the earliest feasible start must be a start in one of the three merged diaries. The program visits those candidates in order and uses `try each` for the three availability checks at the same minute. All three must cover the full duration. Equal starts break ties by ascending room name. Invalid intervals, invalid durations and unavailable appointments are held. The program makes no reservation.

Run `python3 test_booking_merge.py` from modules/derpish to check the two engines on merge cases and the generated Python against all 12,288 three-minute availability cases.

## Preview a move

Use the same schedule, original booking and proposal for both `safe move` and
`move reason`. The first returns a preview in schedule order. The second
distinguishes a valid repeat from a rejected change. Neither writes a reservation.

In `examples.csv`, booking `01` moves from A to B. Ending at minute 2 works
because booking `1` begins then. Ending at minute 3 overlaps it and leaves
the schedule unchanged. The last row repeats the original booking.

Use nonblank text for each ID and room and whole minutes with start before end.
A definite rejection such as a changed ID or a reversed interval returns
`invalid proposal` or `invalid schedule` and leaves the preview unchanged.
If validation cannot decide, both programs return Held with the field reason.
For example, a missing proposal ID holds, as does a blank end minute in any
room. Reconcile the input before trusting an availability check. A missing, duplicate or changed
original must also be reconciled before moving it.

Run `python3 -m unittest test_booking_move` from modules/derpish to check
the interpreter and both Python exports.

## Equipment rentals

Run `rental summary` in `calendar/booking` with `rows` for one pool of three interchangeable units.
Each validated row has whole slots `start < end`, positive `qty` and its own nonnegative `clean` delay.
A booking occupies its units from pickup until, but excluding, `end + clean`. Repeated rows count separately.

If two units return at slot 2 and two leave then, immediate reuse gives a peak of two.
One slot of cleaning on the first booking gives `{"peak":4,"short":1,"over":1}`.
The program checks each pickup against all bookings because demand can rise only at pickups.
These four programs are proposed. Use `data="sandbox"` with practice rows in `derpish.run`.
Run `python3 modules/derpish/test_b35_rental_cleaning.py` to compare with a slot scan.

## Trading rooms together

Use the proposed `pair move reason` and `safe pair move` in `calendar/booking`
with a sandbox schedule and two original snapshots named `first` and `second`.
Start with a conflict-free schedule. Each ID must identify exactly one current
row, and the rooms and IDs must differ. Both bookings keep their own times
and other fields. Only their rooms change. An end touching a start is clear.

For each destination, check the existing move rules after setting aside just
the other snapshot. If either booking is blocked, the preview keeps the entire
schedule unchanged. Resolve a Held input before using a preview. This example
does not reserve rooms or coordinate concurrent writes.

Run `python3 modules/derpish/test_b35_room_exchange.py`. In pair-cases.csv,
ab and ba count individual moves completed in each sequential order. Both
orders miss 384 valid trades, including two meetings at the same time in
different rooms. The paired preview never moves just one meeting.
