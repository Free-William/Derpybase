# Read each show's balance from one snapshot

Run this example from modules/derpish with Python 3.10 or later.

```python
import sqlite3
from ticket_snapshot import balances

with sqlite3.connect(":memory:") as db:
    db.execute("CREATE TABLE shows(pos, show_id, size, booked, cancelled)")
    db.executemany("INSERT INTO shows VALUES(?,?,?,?,?)",
                   [(30, "C", 5, 4, 0), (10, "A", 5, 1, 0), (20, "B", 5, 6, 0)])
    db.commit()
    assert balances(db) == [("A", 4, None), ("B", None, "bad seat counts"), ("C", 1, None)]
db.close()
```

Use a committed, small database with unique integer positions and integer counts.
The in-memory backup freezes main before either read. Both reads order by pos.
The compiler verifies that order on the same copy. Replacing A with D at position
40 between live reads gives B the one seat belonging to C. See findings/ticket-snapshot.csv.
Check live availability again before booking.
