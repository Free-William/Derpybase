# Library circulation example

Load the `library-circulation` pack in the `business/library circulation` scope.

* **circulation report** groups scans by `loan` and runs **loan status** on each pile so one bad or missing date holds only that loan while valid loans stay classified (`open`, `late`, `closed`, or `future` relative to `@cutoff`).
* **Ordinary new loans assumption:** **loan status** assumes a loan begins at its checkout scan (`kind == "out"`) and therefore holds any due date earlier than checkout (`due < issued`) as `cannot judge` / `"due before checkout"` (whether outstanding or returned). Same-day checkout and due remain valid. A renewal inheriting an earlier deadline needs a separate rule or program.
* **Guard precedence (outer to inner):** absent, blank, or non-text scan `day` -> no visible scans on/before `@cutoff` (`"future"`) -> return without checkout -> absent, blank, or non-text checkout `due` -> conflicting due dates -> conflicting checkout dates -> due before checkout -> return before checkout -> `open`/`late`/`closed`.
* **Core-word freeze note:** Built strictly with frozen core words (`field`, `keys of`, `is one of`, `is empty`, `read date`, `unsure as`, `either`, `group`, `each pile`). **scan day** and **scan due** compile to SQLite via `read date` (where SQLite holds invalid ISO calendar dates such as `"2024-02-30"` as `NULL` with a hold reason); per-loan Python holds for impossible calendar strings in `read date` await the post-freeze `day field` word (recorded on PR 993).

Run the replay with `python3 modules/derpish/test_b35_derpish_packs_sql.py` from the repository root.

Use `circulation.open_scans(path)` for plain CSV or JSONL. It declares loan, copy, kind, day and due as strings and keeps empty text. Check the returned holds before reporting. The report checks every loan key before grouping. A missing, blank or nontext key holds the report because the affected loan cannot be identified. Distinct spellings such as `1` and `1.0` stay separate.

For SQLite, run the checked circulation report as one statement. Empty input gives no rows. A report-wide ID hold gives exactly one row `(NULL, NULL, NULL, reason)` with all distinct ID problems. A date hold keeps its loan key. Supply a verified `order_col` when insertion order is not the scan order. SQLite spells offending blobs and some real numbers differently from Python.

## Overdue at close

Run `overdue at close` with one issued loan as `it`. Supply ISO dates in
`due`, `returned` and `cutoff`. A blank return means still out. A return on
the cutoff clears the loan, even when the due date is unreadable. A later
return leaves it overdue only if the due date precedes the cutoff.
An unreadable nonblank return holds the answer even when the due date
alone could rule out lateness. The 49-pair test counts two such holds
with returns first and eight with due dates first.

**First seen** (proposed in version 2) takes a list of reader IDs in ticket order.
Cancel individual tickets before sorting the remaining tickets by number. Pass their
reader IDs to `first seen`, exclude active readers, then take as many as there are
free copies. For one title, `[B, A, B]` gives `[B, A]` so B gets the only copy.
The core word `without repeats` sorts the same IDs to `[A, B]`. Use nonblank
text IDs and try the proposed program with sandbox data.

**Waiting readers** takes a validated snapshot for one title in the sandbox.
Give it `tickets` with unique integer ticket numbers (`ticket`), text `reader`
IDs and `state` of live or cancel, current borrowers in `now` and a nonnegative
whole number of copies in `free`. A canceled ticket loses its place. If reader
“1” cancels ticket 2 and rejoins at 11, reader “01” at 10 gets the only copy
and “1” waits.

In queue-cases.csv the IDs are in ticket order (2, 10, 11), pipes separate
values and a dash means empty. The test supplies tickets in reverse. Canceling
by reader misses 208 queues. Retaining the canceled place misses 16 even
though the count stays right. Run `python3 modules/derpish/test_b35_library_queue.py`
from the repository root to compare ordered results across three Python paths.
