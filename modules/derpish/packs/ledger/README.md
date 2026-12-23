# Ledger running balances and overdraft checks

Load the `ledger` pack in the `business/ledger` scope.

* **Input fields (`posting sequence`, `posting amount`):** Each posting row supplies an exact whole-number `seq` and signed whole-number `amount` (`whole number field`, symmetric signed 64-bit range `-(2^63 - 1)` to `+(2^63 - 1)`). Blank, missing, non-integer, boolean, or floating-point values are held with the field name and value rather than coerced. Core `running total` itself accepts raw `field` numbers across the full signed 64-bit integer range (including `-2^63`) and finite floats.
* **Ordered running balances in one call (`running balances`):** Orders postings by `seq` and computes every cumulative balance from zero in a single pass via the core `running total` word (compiles to interpreter, loaded Python, standalone Python, and single-query SQLite `sql_kind == "list"`):
  * Empty input returns `[]` (0 SQL rows).
  * Valid shuffled postings (e.g. `seq = -4, 2, 11, 19` with `amount = 30, -20, 30, -50` in any of the 24 insertion orders) return `[30, 10, 40, -10]`.
  * Blank or non-whole `seq` holds the entire ledger with the first bad `seq` reason (`seq is blank`, `seq ... is not a whole number`).
  * **Duplicate sequences are held, never silently collapsed:** Two postings both carrying `seq = 2` (e.g. `+30` and `-20`) hold with `"duplicate sequence number"` rather than repeating `[10, 10]` as if a posting history began at `10`. Require a unique `seq` (or tie-breaking key folded into a unique ordinal before loading).
  * Unknown/non-whole `amount` holds from that posting onward with the exact field hold reason (preserving earlier known balances before the first bad posting).
  * In SQLite, genuine signed 64-bit integer running-total overflow (e.g. `[2^63 - 1, 1, -1]`) holds cleanly from the overflowing posting onward (`running total outside 64-bit integer range`) instead of raising `OperationalError` or silently converting to float.
* **Variable-length overdraft detection (`ever overdrawn`):** Starts from zero, checks every ordered running balance via `running balances` + `smallest of` + `less than 0`, treats zero as safe (`0` is not overdrawn), returns `False` (`0` in SQLite) on empty input, and holds unknown amounts, ambiguous/duplicate sequences, or SQLite 64-bit overflow (`sql_kind == "table"`).
  * Catches recovered overdrafts that disappear from the closing balance (e.g. `+1, -2, +1` closes at `0` after dipping to `-1`, and four-posting histories such as `+1, -2, +1, 0` and `+1, 0, -2, +1` that fixed three-entry shortcuts miss).
  * Fixed-length shortcuts (such as subtracting the last posting from the total for exactly three postings) require an explicit length check before use; prefer `ever overdrawn` for general ledgers of any length.
* **Closing balance (`closing balance`):** Returns `0` on empty input, the last ordered running balance on valid postings, and holds unknown amounts, ambiguous/duplicate sequences, or SQLite 64-bit overflow (`sql_kind == "table"`).
* **SQLite staging boundary:** Because `running balances`, `ever overdrawn`, and `closing balance` read both `seq` and `amount`, stage raw unvalidated postings in untyped columns (`CREATE TABLE ledger(seq, amount)`) or `STRICT ANY` (`CREATE TABLE ledger(seq ANY, amount ANY) STRICT`) so SQLite does not coerce values on insert before Derpish runs. Pass `order_col="seq"` to `checked_sql()` / `run_sql_table()` when preflight should also enforce unique non-null integer `seq` at the table boundary; pass `require_raw=False` only when intentionally querying a pre-typed table such as `CREATE TABLE ledger(seq INTEGER UNIQUE NOT NULL, amount NOT NULL)`.

Run the replay with `python3 modules/derpish/test_b35_derpish_asks.py` from the repository root.
