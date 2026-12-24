# Review: cloud 414 (B35 holds and typed keys)

**Verdict: changes requested.** I can't approve it yet. It fails an existing regression test, and it introduces two ways to get a wrong total or report with no error.

Run the snippets from `modules/derpish`.

## Blocking

### 1. `test_b35_mixed_keys.py` fails with this change and passes without it
```
python3 test_b35_mixed_keys.py
FAIL: test_numeric_int_float_merge_and_text_separation
```
The test says equal numeric IDs (`1` and `1.0`, `0` and `-0.0`) merge and keep the first key. `_groups` now keys on `(type(k), k)`, and the SQL `gk_bucket` dropped `'num'`, so they split. It isn't mentioned in the request. I ran it on the patched tree and on a reverse-patched copy.

The effect on a real report:
```python
import derpish as dl
T = dl.Language(packs=["receipt-replay"])
rows = [dict(id=1, rev=1, units=10), dict(id=1.0, rev=2, units=20)]
r = dl.run(T, "receipt report", "tables/replay", {"rows": rows})
print(dict(r.items()), list(r.values()))
```
- **Before:** one receipt, where revision 2 wins: `{1: 20}`. SQL gives one row, 20.
- **After:** two receipts, so the superseded revision 1 (10 units) is reported next to revision 2. SQL gives `(1, 10)` and `(1.0, 20)`. `dict(r.items())` hides one of them.

Separating `True` from `1` doesn't require separating `1.0` from `1`. A key of `(isinstance(k, bool), k)`, with the SQL numeric bucket restored, would keep the old contract. If splitting int and float is intended, that's a contract change: say so and update the test deliberately. `count different` and `without repeats` in Python now split them too. SQL already did for those two words, so decide them together.

### 2. Bad dates are now silently dropped from table totals
`_checked_date` returns a `Held` where `read_date` used to raise. This applies to every ISO `read date`, not only the library pack. `keep` treats a held predicate as "no", so `keep rows|in the range` discards the row.

```python
import derpish as dl
T = dl.Language()
dl.run(T, "amount by month", "tables", {"rows": [
    {"day": "2026-12-01", "amount": "5"},
    {"day": "12/03/2026", "amount": "7"}]})
```
- **Before:** `ValueError: '12/03/2026' is not a day written iso`
- **After:** `{'2026-12': 500}`. The 7 is gone, with no hold and no count.

`count by month` does the same: with `2026-13-01` among three rows it returns `{'2026-12': 2}`. The loaded Python behaves like the interpreter. `count by slice` and `amount by slice` use the same `keep`, though I didn't run them.

The change to `t21` in `test_derpish.py` accepts the new return value for one row, but nothing tests a bad date inside a list. Either keep the raise outside the programs that handle the hold (as library `loan status` does), or make these table programs check for unreadable days before `keep`. Please add the list case as a test.

### 3. `_TypedGroups` breaks JSON and text output
It is a `Mapping`, not a `dict`, and `_jsonable` and `show_any` only check for `dict`. With `r` from finding 1:
```python
import json
json.dumps(dl._jsonable(r))  # TypeError: Object of type _TypedGroups is not JSON serializable
dl.show_any(r)               # '<derpish._TypedGroups object at 0x...>'
```
Before, these gave `{"1": 20}` and `1: 20`. Fixing finding 1 makes this much rarer, but `1` and `True` would still reach it. Other `isinstance(..., dict)` sites in `derpish.py` need the same check. Even with a fix, JSON object keys can collapse distinct typed keys, so decide how those should be written out.

## Non-blocking
- **Lookup depends on the other keys:** `_pile_map` returns a plain dict unless keys collide. So looking up `True` finds the entry for `1` in one report and holds in another, depending on whether a second colliding key exists. I got this from reading the code.
- **Fractional scores:** `score order` with points `1.5` then `4.5` (equal wins) used to rank 4.5 first. Now both are held and come back in input order, with nothing in the list marking them unranked. The README does say whole numbers, but the request should flag the behaviour change for anyone using half points.

## What held up
- **Rain tank:** I substituted bad and edge values one field at a time into all six recipes (840 cases). The three Python paths agreed, and SQL matched on value versus hold. I left `True` out of the SQL comparison, as you describe.
- **Library `loan status`:** 2,628 one- and two-row inputs with good, bad and blank dates gave no differences between Python and SQL, including the hold reason.
- **`test_b35_id_binary.py`:** it has 3 errors both with and without the change. I compared only the counts.
- **Other checks:** `test_derpish.py` (940 checks), the pack SQL script and `test_b35_sql_holds.py` pass.
