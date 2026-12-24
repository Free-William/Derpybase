# Verdict: changes requested

The date, tank and score holds behaved correctly on the inputs I tried. Four things block the merge: a red CI step, an existing test that now fails, a new test file that runs nothing, and a CLI/JSON export crash.

Labels: **observed** = I ran it, **inferred** = from reading the code. "Old" is the tree with CHANGE.patch reversed, "new" is as submitted.

## Blocking

**1. Committed views are stale, so the CI "Views are current" step will fail** (observed locally; CI itself not run)
`.github/workflows/derpish.yml` runs `derpish.py build` and then `git diff --exit-code modules/derpish/views`.
```
python -c "import derpish as d; d.build(d.Language(), out='/tmp/v')"   # in modules/derpish
diff /tmp/v/derpish-learn.js views/derpish-learn.js                    # differs
```
The fresh build has `whole number field` for the score keys and the new one-step `ordered total`; the committed file still has the old steps. The same build on old matches the committed file. Fix: rebuild and commit the view.

**2. `test_b35_mixed_keys.py` passes on old and fails on new** (observed). The request does not mention it.
`FAIL: test_numeric_int_float_merge_and_text_separation` (7 run, 1 failure; old: 7 OK).
```
receipt report, rows: {"id":1,"rev":1,"units":10}, {"id":1.0,"rev":2,"units":20}
old: [(1, 20)]                 new: [(1, 10), (1.0, 20)]
SQL old: [(1,None,20,None)]    new: [(1,None,10,None), (1.0,None,20,None)]
```
Revision 2 no longer replaces revision 1, so one receipt is counted as two. The existing contract is "equal numeric IDs (1 vs 1.0) merge preserving first key". Keeping `True` apart from `1` does not require splitting `1` from `1.0`. Either keep the numeric merge in Python and SQL (`gk_bucket`), or get the contract change agreed and update the test on purpose. I would keep the merge.

The same choice reaches `count different`: `[5, 5.0]` now gives 2, was 1 (observed, Python). SQLite's `count(distinct)` gives 1 (observed on bare SQLite; I did not run a compiled program that shows the mismatch).

**3. `test_b35_sql_holds.py` runs no tests when run the way the other test files are** (observed)
It has no `if __name__ == "__main__": unittest.main()`.
```
python3 test_b35_sql_holds.py          -> no output, exit 0
  (with _sort and _checked_date deliberately broken: still no output, exit 0)
python3 -m unittest test_b35_sql_holds -> Ran 7 tests, OK
```
So the seven tests do pass under `-m unittest`, but a direct run is a false green. Add the main guard. It is also not listed in `derpish.yml`, and neither is `test_b35_mixed_keys.py`, so CI would not catch finding 2.

**4. Group results with colliding keys cannot be exported as JSON** (observed)
```
r = run(T,"receipt report","tables/replay",{"rows":[{"id":1,"rev":1,"units":10},{"id":True,"rev":1,"units":20}]})
json.dumps(_jsonable(r))
new: TypeError: Object of type _TypedGroups is not JSON serializable
old: {"1": "conflict"}
```
The old answer was wrong too, but it did not crash. `derpish.py run` serialises with exactly this call (inferred for the command itself; I reproduced it through the two functions). `_TypedGroups` is a `Mapping`, not a `dict`, so `isinstance(x, dict)` checks skip it. For example, `whole_field` on such a pile reports "1 is blank" (observed). Teach `_jsonable` and those checks about `Mapping`, and decide how two keys that print alike should appear in JSON.

## Should fix

**5. `look up` now depends on unrelated rows** (observed)
```
look_up(_groups([1], id), 1.0)       -> [1]
look_up(_groups([1, True], id), 1.0) -> held (missing): nothing kept under 1.0
```
A plain dict is returned until some other key collides; after that the lookup is type-exact. Pick one rule. Keeping numeric equality and separating only booleans would fix this along with finding 2.

## Note, not blocking
- `read date` with `iso` now returns a hold instead of raising. I saw this in healthcare `last covered day` too (old: `ValueError`, new: held). Since `keep` and `count where` treat a hold as "no", a caller that relied on the exception could now drop a bad row without noticing (inferred; I found no pack program that does this, but did not trace them all).
- Single-interval `water over full` now requires `demand`. The README says so; existing callers that omit it will now get a hold (inferred).

## Checked and behaved
- Invalid ISO, US-format, bytes and NaN dates hold in circulation `loan status`, identically in interpreter, loaded and standalone Python (observed).
- Tank: fractional, blank, `None` and 2^63 inputs hold. `True` is 1 in SQL, as you said (observed).
- `ordered total`: empty gives 0, and a sum that cancels around 2^63-1 is exact in interpreter, loaded and SQL (observed).
- Score keys hold `1.0`, `"1"` and `None` (observed).
- `test_derpish.py`: 940 checks, 0 failed (observed). `test_b35_derpish_packs_sql.py`: ALL PASSED (observed).
- `test_b35_id_binary.py`: the same three test names error on old and new, in the same compile path (observed; I did not compare the final error text). "Old" here is your patch reversed, not a fresh checkout of 3ce0312e.

## Not checked
Windows / tzdata job, the metal check, merge conflicts with the row-order and held-keep branches, `derpish.py check`, and the decision record beyond reading its rows. No second reviewer or fresh-context breaker pass was run.
