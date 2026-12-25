# Code Review Findings: `b35-sql-holds` (`3ce0312e..ba169a6e`)

**Scope / verification note:** Every code path below was inspected directly in the review tree and verified by running isolated Python 3.13 / SQLite 3.50.4 reproductions copied verbatim from the changed functions and SQL templates (`observed`). Full test-suite runs (`test_derpish.py`, `test_b35_derpish_packs_sql.py`, `test_b35_sql_holds.py`) could not be invoked directly against the scratch directory from the shell sandbox, so untouched tests and pack-check runtime status are `unverified`.

---

## 1. New single-underscore helpers (`_sort`, `_pile_map`, `_checked_date`) in Python templates are shadowed by step functions (`def _<step>():`)
- **Status:** `observed`
- **Locations:** `modules/derpish/rows/targets.csv` (lines 3, 15, 16, 19, 68, 92), `modules/derpish/compile.py` (lines 110, 160-161, 213).
- **Cause:** `compile.py` emits each step as a local function prefixed with one underscore (`def _%s():` using `ident(step_name)`), and line 160 explicitly warns `# Step functions start with one underscore. Keep logic helpers outside that namespace.` (aliasing `_both` -> `__both`, `_any_of` -> `__any_of`, `_held2` -> `___held2`, `_held3` -> `___held3`). This change places `_sort`, `_pile_map`, and `_checked_date` directly into `rows/targets.csv` Python templates without multi-underscore aliases. Any program with a step named `sort` (a core lexicon word in `rows/lexicon.csv`), `pile map`, or `checked date` that uses `without repeats` / `put together`, `count each` / `each pile` / `count by`, or `read date` shadows the helper in generated Python (`load_python` and `to_python`) and crashes with `TypeError`.
- **Smallest breaking input & observed output:**
  ```python
  import functools
  def _sort(xs): return xs
  def prog(xs):
      @functools.cache
      def _sort(): return _sort(xs)
      return _sort()

  prog([3, 1, 2])   # -> TypeError: unhashable type: 'list'
  prog((3, 1, 2))   # -> TypeError: prog.<locals>._sort() takes 0 positional arguments but 1 was given
  ```
  Same failure for step `checked date` with `read date` (`TypeError: prog.<locals>._checked_date() takes 0 positional arguments but 2 were given`) and step `pile map` with `count each` / `each pile` / `count by` (`TypeError: prog.<locals>._pile_map() takes 0 positional arguments but 1 was given`).

---

## 2. `_pile_map` returns a plain `dict` unless keys collide *within the same map*, making `look up`, `divide each`, and equality type-blind and subject to action-at-a-distance
- **Status:** `observed`
- **Locations:** `modules/derpish/derpish.py` (lines 914-927, 976-986, 1169), `modules/derpish/rows/targets.csv` (lines 19, 68, 85, 92).
- **Cause:** `_pile_map` returns `plain = dict(pairs)` whenever `len(plain) == len(pairs)`, only returning `_TypedGroups(pairs)` when two colliding keys (like `1` and `1.0`) appear in the same map. Because plain `dict` merges `1 == 1.0 == True`, any single-type group loses typed-key semantics until an unrelated colliding key happens to enter the same map:
  - `look up(g, 1.0)` and `look up(g, True)` hit integer key `1` when `g` only contains `1`, then flip to `Held("nothing kept under ...", "missing")` as soon as an unrelated colliding key (e.g. `True`) is added.
  - `divide each` matches integer key `1` in `totals` against float key `1.0` in `sizes` (`1 in {1.0: 2}` is `True`), then flips to `Held("no 1 to divide by")` if an unrelated key `True` is added to `sizes`.
  - Map equality treats `{1: 'a'} == {1.0: 'a'}` as `True` when no internal collision exists, but `False` once an unrelated colliding key is present.
- **Smallest breaking input & observed output:**
  ```python
  g_one = _groups([{"id": 1, "v": 10}], lambda r: r["id"])
  g_two = _groups([{"id": 1, "v": 10}, {"id": True, "v": 99}], lambda r: r["id"])
  look_up(g_one, 1.0)    # -> [{'id': 1, 'v': 10}]   (wrong: 1.0 is not a key)
  look_up(g_one, True)   # -> [{'id': 1, 'v': 10}]   (wrong: True is not a key)
  look_up(g_two, 1.0)    # -> held (missing): nothing kept under 1.0

  divide_each(_pile_map([(1, 10)]), _pile_map([(1.0, 2)]))
  # -> {1: 5.0}
  divide_each(_pile_map([(1, 10)]), _pile_map([(1.0, 2), (True, 5)]))
  # -> {1: held: no 1 to divide by}

  _pile_map([(1, 'a')]) == _pile_map([(1.0, 'a')])                        # -> True
  _pile_map([(1, 'a'), (True, 'b')]) == _pile_map([(1.0, 'a'), (True, 'b')])  # -> False
  ```

---

## 3. `load_python` does not rebind `_TypedGroups`, breaking `look up` across loaded-Python and interpreter boundaries
- **Status:** `observed`
- **Locations:** `modules/derpish/compile.py` (lines 249-258), `modules/derpish/derpish.py` (line 1169), `modules/derpish/rows/targets.csv` (line 85).
- **Cause:** `load_python` rebinds `ns["Held"] = dl.Held` and `ns["Counted"] = dl.Counted`, but leaves `ns["_TypedGroups"]` as a fresh class local to that loaded module. `look up` checks `isinstance(g, (dict, _TypedGroups))` instead of `collections.abc.Mapping` (and `load_python` never unifies `_TypedGroups`). Passing a `_TypedGroups` returned by a `load_python` function to the interpreter or to another `load_python` function fails the `isinstance` check and returns `Held("nothing kept under ...", "missing")` for keys that exist.
- **Smallest breaking input & observed output:**
  ```python
  # Module loaded via compile.load_python defines its own _TypedGroups class:
  g_from_loaded = ns_loaded["_pile_map"]([(1, "int_val"), (1.0, "float_val")])
  1 in g_from_loaded          # -> True
  g_from_loaded[1]            # -> 'int_val'
  look_up(g_from_loaded, 1)   # -> held (missing): nothing kept under 1
  ```

---

## 4. `same_value` (`is`) and `one_of_values` (`is one of`) miss `bool`/`int` value collisions inside `_TypedGroups`
- **Status:** `observed`
- **Locations:** `modules/derpish/derpish.py` (lines 768-794, 958-974).
- **Cause:** `same_value` checks `a != b` (which succeeds for `_TypedGroups` because `True == 1` in Python), then recurses in `collision()` only when `isinstance(x, dict) and isinstance(y, dict)`. Because `_TypedGroups` subclasses `collections.abc.Mapping` rather than `dict`, `collision()` does not inspect its values (or nested lists/dicts inside them). `one_of_values` delegates to `same_value` and inherits the same gap.
- **Smallest breaking input & observed output:**
  ```python
  tg_bool = _pile_map([(1, True), (1.0, 2)])
  tg_int  = _pile_map([(1, 1),    (1.0, 2)])
  same_value({1: True}, {1: 1})      # -> held (cannot judge): value.1 compares a yes/no flag with a whole number
  same_value(tg_bool, tg_int)        # -> True   (missed bool/int collision)
  ```

---

## 5. Existing `dict`-only paths and `_TypedGroups.__eq__` break or drop keys on `_TypedGroups`
- **Status:** `observed`
- **Locations:** `modules/derpish/derpish.py` (`with_` line 1171, `whole_field` line 825, `_TypedGroups.__eq__` line 973, `show_any` line 2131), `modules/derpish/rows/targets.csv` (line 39), `modules/derpish/test_b35_derpish_packs_sql.py` (`_norm` line 37).
- **Causes & smallest breaking inputs:**
  1. **`with` silently merges/drops colliding keys:** `dict(x, **{k: v})` collapses `(1, "a")` and `(1.0, "b")`:
     ```python
     tg = _pile_map([(1, "a"), (1.0, "b"), ("n", 5)])
     dict(tg, **{"c": 3})  # -> {1: 'b', 'n': 5, 'c': 3}  (dropped (1, 'a'))
     ```
  2. **`whole number field` rejects `_TypedGroups`:** `whole_field` checks `isinstance(x, dict)`:
     ```python
     whole_field(tg, "n")  # -> held (missing): n is blank  (even though tg["n"] == 5)
     ```
  3. **`_TypedGroups.__eq__` crashes on non-Mapping objects with a non-callable `.items` attribute** (and returns `False` instead of `NotImplemented` for non-mappings):
     ```python
     class HasItems: items = [1, 2]
     tg == HasItems()  # -> TypeError: 'list' object is not callable
     ```
  4. **`test_b35_derpish_packs_sql._norm` (and `derpish.show_any`) check `isinstance(v, dict)`:** `_norm` does not normalize `Held` values inside `_TypedGroups`, so `_run_py3` raises a false 3-way mismatch whenever a `_TypedGroups` contains a `Held` value (e.g. `receipt report` on `[dict(id=1, rev=1, units=0), dict(id=1.0, rev=1, units=None)]`):
     ```python
     _norm(_TypedGroups([(1, 0), (1.0, Held("units is blank", "missing"))])) == \
     _norm(_TypedGroups([(1, 0), (1.0, Held2("units is blank", "missing"))]))
     # -> False
     ```

---

## 6. Switching `read date` (`_checked_date`) from raising `ValueError` to returning `Held` for ISO dates breaks existing ISO callers and crashes on a `Held` `form` argument
- **Status:** `observed`
- **Locations:** `modules/derpish/derpish.py` (lines 946-955, 1050), `modules/derpish/rows/targets.csv` (line 3), `modules/derpish/rows/steps.csv` (lines 5-8, 30-42, 167-189).
- **Causes & smallest breaking inputs:**
  1. **Silent row drop in `keep` (`count by month`, `count by slice`, `amount by month`, `amount by slice` in `tables` scope):** `in the range` now returns `Held` on an invalid ISO date instead of raising `ValueError`. `keep` checks `if r.one(p, x)` where `bool(Held)` is `False`, silently dropping invalid-date rows instead of holding or failing:
     ```python
     bad_rows = [{"day": "2024-02-30"}, {"day": "2026-06-01"}]
     [r for r in bad_rows if in_the_range(r)]
     # -> [{'day': '2026-06-01'}]  (invalid ISO row silently dropped)
     ```
  2. **`TypeError` crash in `put together` / `group` (`months covered` and `stay money by month` in `healthcare/heronwood/*`, where `@date form` is `iso`):** `days_from` propagates the `Held` from `_checked_date`, and downstream `put together` / `group` try to iterate over the `Held`:
     ```python
     day_lists = [_checked_date("2024-02-30", "iso")]
     _sort(x for xs in day_lists for x in xs)          # -> TypeError: 'Held' object is not iterable
     _groups(_checked_date("2024-02-30", "iso"), str)  # -> TypeError: 'Held' object is not iterable
     ```
  3. **`_checked_date` does not check `isinstance(form, Held)`:** Passing a `Held` `form` raises `AttributeError` in Python instead of propagating the `Held`, disagreeing with SQL (`compile.py` line 1164 `hp = _sql_any_pred(hpreds)`):
     ```python
     _checked_date("2024-02-01", Held("missing form", "missing"))
     # -> AttributeError: 'Held' object has no attribute 'split'
     ```

---

## 7. SQL `read date` drops `hold_reason` / eager hold when `form` is `NULL`, and fails to pin `COLLATE BINARY` on `form`
- **Status:** `observed`
- **Locations:** `modules/derpish/compile.py` (lines 1159-1161), `modules/derpish/rows/targets.csv` (lines 44, 94).
- **Cause:**
  - In `rows/targets.csv` line 94 (`read date, sql reason`), when `{2}` (`form`) is `NULL`, `{2} <> 'iso'` is `NULL` (false) and `'...' || {2}` evaluates to `NULL`. `compile.py` line 1161 then wraps `causes_e` in `(CASE WHEN {2} IS NOT 'iso' THEN r_expr END)`, which also yields `NULL`. Consequently `hold_reason` is `NULL` and `both(0, read_date(d, NULL))` evaluates to `0` instead of holding/raising as Python `_checked_date("2024-02-01", None)` does (`AttributeError`).
  - Neither `{2} = 'iso'` in `rows/targets.csv` line 44 nor `parts[1] IS NOT 'iso'` in `compile.py` line 1161 pins `COLLATE BINARY`, so a `COLLATE NOCASE` `form` column containing `'ISO'` parses dates in SQL where Python raises `ValueError`.
- **Smallest breaking input & observed output (SQLite 3.50.4):**
  ```sql
  CREATE TABLE df(d, fmt COLLATE NOCASE);
  INSERT INTO df VALUES ('2024-02-01', NULL), ('2024-02-01', 'ISO');
  -- Evaluated with targets.csv read date + sql reason + compile.py causes_e:
  -- ('2024-02-01', None,  val=None,         hold_reason=None, eager=None)
  -- ('2024-02-01', 'ISO', val='2024-02-01', hold_reason=None, eager=None)
  ```

---

## 8. Python vs SQLite typed-key parity gap remains in `not in` for `1` vs `1.0`
- **Status:** `observed`
- **Locations:** `modules/derpish/derpish.py` (line 1117), `modules/derpish/rows/targets.csv` (line 125), `modules/derpish/compile.py` (lines 1848-1850).
- **Cause:** This branch updated `group`, `without repeats`, `put together`, and `count different` in Python to distinguish `(type(x), x)` so `1` and `1.0` stay distinct as in SQLite's `typeof(v)`, but left `not in` as `[x for x in xs if x not in ys]` while SQLite checks `typeof(a.v) = typeof(b.v)`.
- **Smallest breaking input & observed output:**
  ```python
  # Python:
  [x for x in [1, 1.0] if x not in [1]]   # -> []
  # SQLite (compile.py line 1849):
  # [1, 1.0] not in [1]                   -> [('float', 1.0)]
  ```
