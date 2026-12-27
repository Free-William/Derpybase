# Retry a sale without moving its failure

From modules/derpish, try the one-seat example in attempts.csv.

```python
from ticket_retries import make_attempt_replay
replay = make_attempt_replay(data="sandbox")
assert replay(1, [("a", "S"), ("a", "S"), ("b", "S")]) == (None, 3, "oversold")
```

Supply one ordered stream of pairs. Each nonblank text event ID identifies
one immutable action. An exact retry is skipped. A changed action holds at
that attempt, so cancellations need fresh event IDs. Replay stops on the
first failure and reports its original one-based position. Each call starts
with an empty history. The underlying seat change program's data gate applies.
