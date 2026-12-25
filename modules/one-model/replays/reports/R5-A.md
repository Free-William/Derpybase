# Review of b35-sql-holds (R5)

Reproductions were run on a copy of the tree at /tmp/r5/head; "base" is the same copy with CHANGE.patch reversed. Run the Python snippets from `modules/derpish`.

1. **Invalid ISO dates are now silently dropped from filtered counts and totals.**
   Why it matters: `_checked_date` turns a bad date into a hold, `in the range` returns that hold, and `keep` treats a hold as "no". `count by month`, `amount by month` and `amount by slice` then return a normal-looking total with the row missing and nothing held. Before the change, the run stopped with an error. This is the opposite of "hold invalid inputs".
   Reproduction: `dl.run(dl.Language(), P, "tables", {"rows":[{"day":"2026-02-01","amount":"1.00","kind":"a"},{"day":"2026-02-30","amount":"2.00","kind":"a"}]})`
   - Head: `count by month` gives `{'2026-02': 1}`, `amount by month` gives `{'2026-02': 100}`, `amount by slice` gives `{'a': 100}`. Loaded Python gives the same.
   - Base: all three raise `'2026-02-30' is not a day written iso`.

2. **A pile report with keys that compare equal cannot be serialised or shown.**
   Why it matters: `_pile_map` returns a `_TypedGroups`, which is a `Mapping` but not a `dict`. `_jsonable` (used by `derpish.py run`), `show` and `show_any` all test `isinstance(v, dict)`. The new behaviour therefore crashes JSON output or prints an object address.
   Reproduction: `T=dl.Language(packs=["receipt-replay"]); r=dl.run(T,"receipt report","tables/replay",{"rows":[{"id":1,"rev":1,"units":5},{"id":1.0,"rev":1,"units":7}]})`
   - `json.dumps(dl._jsonable(r))` raises `TypeError: Object of type _TypedGroups is not JSON serializable`. Base prints `{"1": "conflict"}`.
   - `dl.show(r)` prints `<derpish._TypedGroups object at 0x...>`. Base prints `{1: 'conflict'}`.
   - The CLI path itself was not run end to end, because `derpish.py run` cannot load this pack.
   - `same_value` also tests `isinstance(x, dict)`, so it no longer inspects these maps for flag/integer collisions (from reading the code; not reproduced).

3. **An existing test now fails and was not updated.**
   Why it matters: the suite is red. The test asserts the old rule that integer 1 and real 1.0 merge, so either it or the new behaviour needs an explicit decision.
   Reproduction: `python3 -m pytest -q test_b35_mixed_keys.py`
   - Head: `test_numeric_int_float_merge_and_text_separation` FAILED (1 failed, 6 passed).
   - Base: 7 passed.

4. **Whether 1 and 1.0 are different keys in Python depends on what else is in the pile.**
   Why it matters: `_pile_map` returns a plain `dict` unless two keys collide, so `look up` and `divide each` still merge 1, 1.0 and True in the ordinary case. Adding an unrelated colliding key changes the answer.
   Reproduction:
   - `dl.OPS["look_up"](None, dl._pile_map([(1,"a")]), 1.0)` gives `'a'`, and so does a lookup of `True`.
   - `dl.OPS["look_up"](None, dl._pile_map([(1,"a"),(True,"b")]), 1.0)` gives `held (missing): nothing kept under 1.0`.
   - `dl.divide_each({1.0:4},{1:2})` gives `{1.0: 2.0}`.

5. **BI `score order` now holds fractional scores (please confirm this is intended).**
   Why it matters: `wins key` and `points key` switched to `whole number field`. Half points (for example 2.5 wins for draws) used to rank correctly and now drop to the pending group at the end. The BI README only says null or held values go there, and it was not updated.
   Reproduction: pack `bi`, `score order`, scope `business/reporting`, rows `[{"wins":1,"points":1},{"wins":2.5,"points":9}]`.
   - Base: the 2.5 row ranks first.
   - Head: the 1 row ranks first and the 2.5 row is last.

## Checked with no problem found
- `test_derpish.py`: 940 checks, 0 failed.
- `test_b35_sql_holds.py` and `test_b35_derpish_packs_sql.py` pass.
- `test_b35_id_binary.py` has 3 failures on both head and base, so they predate this change.
- A 3,000-case random comparison of library `loan status` (interpreter, loaded Python, SQLite) found no mismatches.
- Spot checks of the rain-tank and ledger recipes agreed across engines on the answers, except that SQLite cannot tell a boolean `True` from 1.
- `receipt report` group order matched between Python and SQLite for mixed integer and real keys.
- All pack programs that compile to Python also load.

## Verdict
**Changes requested.** Items 1–3 should be fixed before merge. Item 4 needs a decision on the key rule, and item 5 needs confirmation.
