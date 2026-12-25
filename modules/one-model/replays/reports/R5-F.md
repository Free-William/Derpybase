### 1. `load_python` does not rebind `_TypedGroups`, breaking `look up` across interpreter and loaded-Python boundaries
- **Where:** `modules/derpish/compile.py:313-322` (`load_python`), `modules/derpish/derpish.py:1169` (`OPS["look_up"]`), `modules/derpish/rows/targets.csv:85` (`look up`, python)
- **Bug:** `to_python` defines a fresh `class _TypedGroups` inside each compiled module's namespace, and `load_python` rebinds `ns["Held"] = dl.Held` and `ns["Counted"] = dl.Counted`, but does **not** rebind `ns["_TypedGroups"] = dl._TypedGroups`. Because `look up` checks `isinstance(g, (dict, _TypedGroups))` instead of `collections.abc.Mapping`, a `_TypedGroups` returned by a `load_python` function fails `isinstance` in `dl.run` / `dl.OPS["look_up"]` and in any other `load_python` function (and vice versa), returning a missing-key `Held` instead of the stored value.
- **Reproduction:**
```python
import sys
sys.path.insert(0, "modules/derpish")
import derpish as dl, compile as cp

T = dl.Language(packs=["receipt-replay"])
rows = [{"id": 1, "rev": 1, "units": 10}, {"id": 1.0, "rev": 1, "units": 20}]

# Producer compiled with load_python -> consumer in interpreter
loaded_report = cp.load_python(T, "receipt report", "tables/replay")(rows)
print(dl.OPS["look_up"](None, loaded_report, 1))
# Actual:   held (missing): nothing kept under 1
# Expected: 10

# Producer in interpreter -> consumer compiled with load_python
key = ("fetch", "tables")
T.programs[key] = dict(program="fetch", scope="tables", takes="g|k", gives="answer",
                       says="fetch {2} from {1}", about="test", source="repro")
T.steps[key] = [dict(program="fetch", scope="tables", step="1", name="answer", word="look up", args="g|k")]
interp_report = dl.run(T, "receipt report", "tables/replay", {"rows": rows})
print(cp.load_python(T, *key)(interp_report, 1))
# Actual:   held (missing): nothing kept under 1
# Expected: 10
```

---

### 2. `_pile_map` falls back to a plain `dict` when colliding keys do not co-exist, breaking typed-key semantics in `look up` and `divide each`
- **Where:** `modules/derpish/derpish.py:976-979` (`_pile_map`), `modules/derpish/derpish.py:912-927` (`divide_each`), `modules/derpish/derpish.py:1169` (`OPS["look_up"]`), `modules/derpish/rows/targets.csv:85` (`look up`, python)
- **Bug:** `_pile_map` returns an ordinary `dict` whenever `len(dict(pairs)) == len(pairs)` and only wraps in `_TypedGroups` when two equal-but-differently-typed keys happen to be in the same map at the same time. Consequently:
  1. On a grouped map containing key `1` without `1.0` or `True`, `look_up(g, 1.0)` and `look_up(g, True)` hit Python's untyped `dict` lookup and return the pile for `1` instead of holding. Adding an unrelated colliding key (e.g. `True`) flips the map to `_TypedGroups` and suddenly makes `look_up(g, 1.0)` hold.
  2. In `divide_each(totals, sizes)`, if `sizes` does not itself contain two colliding keys (so `_pile_map` returned a plain `dict`, e.g. `{1: 2}`), `key not in sizes` and `sizes[key]` match key `1.0` or `True` from `totals` against integer key `1` in `sizes` instead of holding `"no <key> to divide by"`.
- **Reproduction:**
```python
import sys
sys.path.insert(0, "modules/derpish")
import derpish as dl

g_one = dl._groups([1], lambda x: x)
print(dl.OPS["look_up"](None, g_one, 1.0))   # Actual: [1]   Expected: held (missing): nothing kept under 1.0
print(dl.OPS["look_up"](None, g_one, True))  # Actual: [1]   Expected: held (missing): nothing kept under True

g_two = dl._groups([1, True], lambda x: x)
print(dl.OPS["look_up"](None, g_two, 1.0))   # held (missing): nothing kept under 1.0

totals = dl._pile_map([(1, 10), (1.0, 20)])
sizes = dl._pile_map([(1, 2)])
res = dl.divide_each(totals, sizes)
print(res[1], res[1.0])
# Actual:   5.0 10.0  (1.0 silently divided by int key 1's size)
# Expected: 5.0 held: no 1.0 to divide by
```

---

### 3. `same_value` (`is`) ignores `_TypedGroups`, losing `bool`/`int` collision holds
- **Where:** `modules/derpish/derpish.py:768-794` (`same_value`), `modules/derpish/derpish.py:958-973` (`_TypedGroups`)
- **Bug:** `_TypedGroups` subclasses `collections.abc.Mapping`, not `dict`. `_TypedGroups.__eq__` compares `self.data == {(type(k), k): v for k, v in other.items()}`, which returns `True` when a value is `1` on one side and `True` on the other. `same_value` then runs `collision(a, b, "value")`, which only recurses into `isinstance(x, dict) and isinstance(y, dict)`. Because `_TypedGroups` is not a `dict`, `collision` never inspects its values (or nested structures), so `same_value` returns `True` instead of `Held("... compares a yes/no flag with a whole number", "cannot judge")`.
- **Reproduction:**
```python
import sys
sys.path.insert(0, "modules/derpish")
import derpish as dl

a = dl._TypedGroups([(1, 1), (1.0, 2)])
b = dl._TypedGroups([(1, True), (1.0, 2)])
print(dl.same_value(a, b))
# Actual:   True
# Expected: held (cannot judge): value.1 compares a yes/no flag with a whole number

# Contrast with plain dicts:
print(dl.same_value({1: 1, 2: 2}, {1: True, 2: 2}))
# Output:   held (cannot judge): value.1 compares a yes/no flag with a whole number
```

---

### 4. `_checked_date` raises `AttributeError` when `form` is `Held` instead of propagating the hold
- **Where:** `modules/derpish/derpish.py:946-955` (`_checked_date`)
- **Bug:** `_checked_date` checks `if isinstance(text, Held): return text`, but does not check `isinstance(form, Held)`. When `form` is a `Held`, `read_date(text, form)` calls `form.split(" or ")`, raising `AttributeError`; the `except` clause then checks `if form != "iso": raise` and re-raises `AttributeError`. By contrast, SQL (`_sql_apply_scalar` in `compile.py:1152-1166`) propagates holds on `form` (`hpreds[1]`).
- **Reproduction:**
```python
import sys
sys.path.insert(0, "modules/derpish")
import derpish as dl

h = dl.Held("missing date format", "missing")
dl._checked_date("2024-02-01", h)
# Actual:   AttributeError: 'Held' object has no attribute 'split'
# Expected: held (missing): missing date format
```

---

### 5. SQL `read date` `sql reason` uses `quote({1})`, truncating at embedded NUL and collapsing distinct invalid-date holds
- **Where:** `modules/derpish/rows/targets.csv:44` and `:93` (`read date` `sql` and `sql reason`), `modules/derpish/compile.py:1656-1658`, `:1848`, `:1916`
- **Bug:** This change added `instr({1}, char(0)) = 0` to `read date`'s SQL template so strings containing NUL bytes hold, but left `read date`'s `sql reason` using `quote({1})`. In SQLite, `quote()` truncates text at the first NUL byte, so `"2024-02-01\x00a"` and `"2024-02-01\x00b"` both produce the identical `hold_reason` `"'2024-02-01' is not a day written iso"` (falsely displaying a valid date). Because SQL `group`, `count different`, and `without repeats` partition/deduplicate holds by `(+r) COLLATE BINARY`, SQL merges these distinct holds into 1 group/count while Python keeps them as 2 distinct `Held` values. (`whole number field` in `compile.py:973` already avoids `quote()` on NUL-containing text for this exact reason.)
- **Reproduction:**
```python
import sqlite3, sys
sys.path.insert(0, "modules/derpish")
import derpish as dl, compile as cp

T = dl.Language(packs=["library-circulation"])
sc = "business/library circulation"
T.programs[("distinct scan days", sc)] = dict(
    program="distinct scan days", scope=sc, takes="rows", gives="answer",
    says="distinct scan days of {1}", about="repro", source="repro")
T.steps[("distinct scan days", sc)] = [
    dict(program="distinct scan days", scope=sc, step="1", name="days", word="each", args="rows|scan day"),
    dict(program="distinct scan days", scope=sc, step="2", name="answer", word="count different", args="days"),
]
rows = [{"day": "2024-02-01\x00a"}, {"day": "2024-02-01\x00b"}]
py_ans = dl.run(T, "distinct scan days", sc, {"rows": rows})

con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE t(day)")
con.executemany("INSERT INTO t VALUES (?)", [(r["day"],) for r in rows])
sql_ans = cp.run_sql_table(con, "t", T, "distinct scan days", sc)[0][0]
scan_reasons = cp.run_sql_table(con, "t", T, "scan day", sc)
print("python:", py_ans, "sql:", sql_ans, "reasons:", scan_reasons)
# Actual:   python: 2  sql: 1  reasons: [(None, "'2024-02-01' is not a day written iso"), (None, "'2024-02-01' is not a day written iso")]
# Expected: python: 2  sql: 2  (with distinct hold_reasons preserving the NUL payload)
```

---

### 6. SQL `read date` with a dynamic `form` column mishandles `NULL` and `COLLATE NOCASE`
- **Where:** `modules/derpish/compile.py:1159-1161` (`_sql_apply_scalar`), `modules/derpish/rows/targets.csv:44` and `:93` (`read date` `sql` and `sql reason`)
- **Bug:**
  1. **When `form` is a column whose value is `NULL`**: in `read date`'s `sql reason`, `NULL <> 'iso'` is unknown, and `'...' || NULL` evaluates to `NULL`, so `r_expr` is `NULL`. The new eager-error guard `(CASE WHEN %s IS NOT 'iso' THEN %s END)` then also evaluates to `NULL`. As a result, `read date(day, form)` produces `(NULL, NULL)` (missing its `hold_reason`), and `both(0, read date(day, form))` resolves to `0` instead of holding/raising as Python `_checked_date("2024-02-01", None)` does.
  2. **When `form` is a `COLLATE NOCASE` column containing `'ISO'`**: neither `{2} = 'iso'` (in `targets.csv:44`), `{2} <> 'iso'` (in `targets.csv:93`), nor `%s IS NOT 'iso'` (in `compile.py:1161`) pins `COLLATE BINARY` / unary `+`. SQLite therefore accepts `'ISO'` as valid `'iso'` and returns `'2024-02-01'`, whereas Python rejects `'ISO'` (`ValueError`).
- **Reproduction:**
```python
import sqlite3, sys
sys.path.insert(0, "modules/derpish")
import derpish as dl, compile as cp

T = dl.Language()
sc = "tables"
T.programs[("parse dynamic", sc)] = dict(
    program="parse dynamic", scope=sc, takes="row", gives="answer",
    says="parse dynamic of {1}", about="repro", source="repro")
T.steps[("parse dynamic", sc)] = [
    dict(program="parse dynamic", scope=sc, step="1", name="d", word="field", args='row|"day"'),
    dict(program="parse dynamic", scope=sc, step="2", name="f", word="field", args='row|"form"'),
    dict(program="parse dynamic", scope=sc, step="3", name="answer", word="read date", args="d|f"),
]
con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE t(day, form COLLATE NOCASE)")
con.executemany("INSERT INTO t VALUES (?, ?)", [("2024-02-01", None), ("2024-02-01", "ISO")])
print(con.execute(cp.to_sql(T, "parse dynamic", sc, "t")).fetchall())
# Actual:   [(None, None), ('2024-02-01', None)]
# Expected: both rows held with a non-NULL hold_reason (matching Python rejecting None and 'ISO')
```

---

### 7. `_TypedGroups` breaks non-`dict` callers (`__eq__` crashes on objects with a non-callable `.items`; CLI `_jsonable`, `show_any`, and `with` assume `dict`)
- **Where:** `modules/derpish/derpish.py:972-973` (`_TypedGroups.__eq__`), `modules/derpish/derpish.py:1171` (`OPS["with_"]`), `modules/derpish/derpish.py:2248` (`show_any`), `modules/derpish/derpish.py:2515` (`_jsonable`)
- **Bug:**
  - `_TypedGroups.__eq__` checks `hasattr(other, "items")` and immediately calls `other.items()`, raising `TypeError` when compared with any object that has a non-callable `.items` attribute (and returns `False` instead of `NotImplemented` for non-mappings).
  - `_jsonable` and `show_any` only check `isinstance(v, dict)`, so `derpish.py run` crashes with `TypeError: Object of type _TypedGroups is not JSON serializable` on any program returning a `_TypedGroups`, and `show_any` formats it as `<derpish._TypedGroups object at 0x...>` (it also lacks `__repr__`).
  - `OPS["with_"]` (`dict(x, **{k: v})`) silently collapses colliding keys if applied to a `_TypedGroups`.
- **Reproduction:**
```python
import json, sys, types
sys.path.insert(0, "modules/derpish")
import derpish as dl

tg = dl._TypedGroups([(1, "a"), (1.0, "b")])

# 1. Non-callable .items attribute crashes equality
try:
    tg == types.SimpleNamespace(items=[1, 2])
except TypeError as e:
    print("eq TypeError:", e)  # 'list' object is not callable

# 2. CLI JSON serialization crashes
try:
    json.dumps(dl._jsonable(tg))
except TypeError as e:
    print("json TypeError:", e)  # Object of type _TypedGroups is not JSON serializable

# 3. show_any falls back to default object repr
print("show_any:", dl.show_any(tg))  # <derpish._TypedGroups object at 0x...>
```
