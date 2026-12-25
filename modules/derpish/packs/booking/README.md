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

## Counting occupied room nights

Run `occupied room nights` with a list of `stays`. Each stay has a stable `room` identifier and validated local dates named `arrival` and `departure`. Departure is exclusive. A same-day stay contributes zero nights.

For example, A has stays from February 28 to March 2 and March 1 to March 3 in 2024. B has a stay from February 29 to March 2. A contributes four nights and B contributes two. Grouping by room before combining dates keeps both rooms on shared nights and counts A's overlap once. The result measures occupancy and does not resolve booking conflicts.
