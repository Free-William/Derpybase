# Ledger running balances and overdraft checks

Load the `ledger` pack in the `business/ledger` scope.

* **Core-word freeze note:** Built strictly with frozen core words (`whole number field`, `in order of`, `each`, `numbered from`, `first n of`, `add up`, `count`, `count different`, `smallest of`, `largest of`, `less than`, `held when`, `either`, `is`, `not`). Single-pass SQL window compilation for `running balances` and `ever overdrawn` awaits the post-freeze `running total` word (recorded on PR 993); **ordered total** and **closing balance** compile directly to SQLite using overflow-safe, order-preserving `add up`.
* **Input fields (`posting sequence`, `posting amount`):** Each posting row supplies an exact whole-number `seq` and signed whole-number `amount` (`whole number field`, symmetric signed 64-bit range `-(2^63 - 1)` to `+(2^63 - 1)`). Blank, missing, non-integer, boolean, or floating-point values are held with the field name and value rather than coerced.
* **Ordered total (`ordered total`) and closing balance (`closing balance`):** Both compile to interpreter, loaded Python, standalone Python, and SQLite (`sql_kind == "table"`). **ordered total** delegates to **closing balance**, which returns `0` on empty input, holds blank/bad/duplicate `seq` (`"duplicate sequence number"`) and unknown amounts, and uses exact base-10^9 limbs in SQLite `add up` so large canceling integer postings never trigger `OperationalError` while genuine 64-bit integer overflow holds cleanly (`add up outside 64-bit integer range`).
* **Ordered running balances (`running balances`):** Orders postings by unique `seq` and computes every cumulative balance from zero via `numbered from` + `first n of` + `add up` across the interpreter, loaded Python, and standalone generated Python:
  * Empty input returns `[]`.
  * Valid shuffled postings (e.g. `seq = -4, 2, 11, 19` with `amount = 30, -20, 30, -50` in any of the 24 insertion orders) return `[30, 10, 40, -10]`.
  * Blank, non-whole, or duplicate sequences are held (`"duplicate sequence number"`), never silently collapsed.
  * Unknown/non-whole `amount` holds from that posting onward with the exact field hold reason (preserving earlier known balances before the first bad posting).
* **Variable-length overdraft detection (`ever overdrawn`):** Starts from zero, checks every ordered running balance via `running balances` + `smallest of` + `less than 0`, treats zero as safe (`0` is not overdrawn), returns `False` on empty input, and holds unknown amounts or ambiguous/duplicate sequences. Catches recovered overdrafts that disappear from the closing balance (e.g. `+1, -2, +1` and four-posting histories such as `+1, -2, +1, 0` and `+1, 0, -2, +1`).
* **SQLite staging boundary:** Stage raw unvalidated postings in untyped columns (`CREATE TABLE ledger(seq, amount)`) or `STRICT ANY` (`CREATE TABLE ledger(seq ANY, amount ANY) STRICT`) so SQLite does not coerce values on insert before Derpish runs.

Run the replay with `python3 modules/derpish/test_b35_derpish_packs_sql.py` from the repository root.

## Replenishment and dispatch risk

Run `dispatch risk` in `business/ledger` with `rows` of validated whole-number `day` and signed `delta` for one item.
Start with two units. Dispatch negative movements in the morning and receive positive movements in the evening.
Carry backorders forward. Input order is immaterial and repeated movements count separately.

Sending two units and then one more on day 1 before receiving one that evening gives
`{"closing":0,"extra":1}`. Moving the receipt to day 0 gives the same close with no extra stock needed.
The lowest balance each day occurs after all withdrawals and before receipts. Checking those balances
gives the minimum extra opening stock without visiting idle days.
These four programs are proposed. Use `data="sandbox"` with practice rows in `derpish.run`.
Run `python3 modules/derpish/test_b35_dispatch_running.py` for a movement-by-movement comparison.

## Finding the line behind a held total

The reason starts with the one-based position after ordering or filtering. For example, adding one to 9223372036854775807 holds with `line 2: add up outside 64-bit integer range`. The closing balance still permits exact cancellation of large signed postings. If the final sum is out of range, the reason identifies where the last uninterrupted overflow began. An individual out-of-range integer is itself invalid. Missing or held inputs keep their own line numbers even when two notes match.

Ticket sales have an additional rule. Read each sale as a whole number and hold negative quantities before adding. Refunds belong in cancellations. The example rows in `../../examples/checked-sales/steps.csv` and replay in `../../test_b35_checked_total.py` show how to apply the rule without changing signed ledger arithmetic.

When a real amount follows integer postings, convert their exact subtotal to floating point once before adding the real amount. For example, adding 9223372036854775807, 145224706 and −9.223372037e18 in that order gives 2048.0. Rounding part of the integer subtotal early loses that difference.
