# Library circulation example

Load the `library-circulation` pack in the `business/library circulation` scope.

* **circulation report** groups scans by `loan` and runs **loan status** on each pile so one bad or missing date holds only that loan while valid loans stay classified (`open`, `late`, `closed`, or `future` relative to `@cutoff`).
* **Ordinary new loans assumption:** **loan status** assumes a loan begins at its checkout scan (`kind == "out"`) and therefore holds any due date earlier than checkout (`due < issued`) as `cannot judge` / `"due before checkout"` (whether outstanding or returned). Same-day checkout and due remain valid. A renewal inheriting an earlier deadline needs a separate rule or program.
* **Guard precedence (outer to inner):** invalid/blank scan `day` -> no visible scans on/before `@cutoff` (`"future"`) -> return without checkout -> invalid/blank checkout `due` -> conflicting due dates -> conflicting checkout dates -> due before checkout -> return before checkout -> `open`/`late`/`closed`.
* **Scalar SQLite parity:** **scan day** and **scan due** use `day field` and compile to SQLite with exact parity on valid ISO dates, whitespace-padded dates, invalid calendar dates, and blanks. Grouped **circulation report** runs in the interpreter, loaded Python, and standalone generated Python.

Run the replay with `python3 modules/derpish/test_b35_derpish_asks.py` from the repository root.
