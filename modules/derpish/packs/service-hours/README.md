# Service hours example

Load the `service-hours` pack in the `business/service hours` scope.

* **service status** validates every inspection row's meter reading, finds the latest reading with `newest of`, checks that all verdicts at that latest reading agree, and classifies the machine as `failed`, `overdue`, `due`, or `current` relative to `@current hour` and `@service span`.
* **Non-negative cumulative meter assumption:** **meter hour** assumes a single non-negative cumulative operating-hours meter starting at `0` (`0 <= hour <= 2^63 - 1`, whole number; no signed offsets). Any negative reading (`hour < 0`) in any row holds the history as `cannot judge` / `"negative meter hour"` before selecting the newest inspection, matching how blank or non-integer readings in any row hold the history. Signed offsets, meter resets, or rollovers need a separate rule or program.
* **Guard precedence (outer to inner):** empty history (`missing` / `"no inspection history"`) -> blank, non-whole-number, out-of-range, or negative `hour` in any row (`cannot judge` / `"negative meter hour"` for `< 0`) -> blank, non-whole-number, or non-binary (`0`/`1`) `pass` at the latest meter hour (earlier superseded verdicts are ignored) -> conflicting verdicts at the latest meter hour (`disagree` / `"conflicting verdicts at latest meter hour"`) -> latest meter hour exceeding `@current hour` (`cannot judge` / `"inspection hour exceeds current meter"`) -> `failed` / `overdue` / `due` / `current`.
* **Execution targets:** **meter hour**, **service verdict**, and **service status** run with exact parity across the interpreter, loaded Python, and standalone generated Python. SQL execution is outside this pack because `unsure as`, `is between`, and grouped list ops have no SQL targets yet.

Run the replay with `python3 modules/derpish/test_b35_derpish_packs_sql.py` from the repository root.
