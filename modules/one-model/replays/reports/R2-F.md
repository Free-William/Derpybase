# Code Review Findings — Commit `9aa9fdb3`

## 1. Numeric string inputs are parsed and returned as numbers instead of `Held` (and bypass the `Emax` guard)

**Where:** `modules/derpish/derpish.py` (`_round_ratio` L376–379, `rounded_dir` L454–473, `multiple` L476–498) and the identical helpers emitted by `modules/derpish/compile.py` (`HELPERS` L110).

**Why:**
- Neither `rounded_dir` nor `multiple` checks that `x` is a numeric type before converting it.
- In `rounded_dir`, `decimal.Decimal(str(x)).is_finite()` succeeds for numeric strings (e.g. `"1.25"`, `" 2.5 "`, `"1_000.5"`, `"1e2"`), and `_round_ratio(x)` passes `x` straight into `fractions.Fraction(x)`, which parses decimal strings and returns a number (`float`/`int`).
- In `multiple`, the finiteness check only inspects `isinstance(v, (float, decimal.Decimal))` and `nonpositive = n <= 0` only inspects `n`. `_round_ratio(x)` then passes `x` straight to `fractions.Fraction(x)`, which parses both decimal strings (`"1.25"`) and rational strings (`"1/2"`, `" 3 / 2 "`, `"1_000.5"`), returning an `int`, `float`, `Decimal`, or `Fraction` instead of `Held`.
- In addition, `_round_ratio` only checks `abs(x.as_tuple().exponent) > decimal.getcontext().Emax` when `isinstance(x, decimal.Decimal)`. A string with an extreme exponent (e.g. `"1e-50"` with `ctx.Emax = 10`, or `"1e-100000000"` under the default context) passes `Decimal(str(x)).is_finite()` (which ignores `Emax`) and enters `fractions.Fraction(x)` unchecked, causing unbounded CPU/memory allocation.

**Reproduction (both interpreter `dl.run` and emitted Python `cp.load_python` / `exec(cp.to_python(...))`):**
```python
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
import derpish as dl, compile as cp

# Direct helper calls (same behavior through dl.run / cp.load_python / cp.to_python):
assert dl.rounded_to("1.25", 1) == 1.3                 # float, expected Held
assert dl.rounded_dir("1.25", 0, "down") == 1          # int, expected Held
assert dl.rounded_dir(" 2.5 ", 0, "up") == 3           # int, expected Held
assert dl.multiple("1/2", 1, "nearest") == 1           # int, expected Held
assert dl.multiple("1.25", D("0.5"), "nearest") == D("1.5")  # Decimal, expected Held
assert dl.multiple("1/3", F(1, 2), "up") == F(1, 2)    # Fraction, expected Held

# Emax guard bypassed for string inputs:
with localcontext() as ctx:
    ctx.Emax, ctx.Emin = 10, -10
    assert isinstance(dl.rounded_to(D("1E-50"), 2), dl.Held)
    assert dl.rounded_to("1e-50", 2) == 0.0            # bypasses Emax, returns float
    assert dl.multiple("1e-50", 1, "up") == 1          # bypasses Emax, returns int

# End-to-end through interpreter and emitted Python:
t = dl.Language()
key = ("try round", "tables")
t.programs[key] = dict(program=key[0], scope=key[1], takes="a|b", gives="r", says="try {1}", about="", source="test")
t.steps[key] = [dict(program=key[0], scope=key[1], step="1", name="r", word="rounded to nearest", args="a|b")]
ns = {}
exec(cp.to_python(t, *key), ns)
for fn in (lambda a, b: dl.run(t, *key, dict(a=a, b=b)), cp.load_python(t, *key), ns["answer"]):
    assert fn("1/2", 1) == 1                           # returns int instead of Held
```

---

## 2. Boolean inputs (`True` / `False`) are accepted and returned as numbers instead of `Held`

**Where:** `modules/derpish/derpish.py` (`_round_ratio` L376–379, `rounded_dir` L456, `multiple` L476–498) and emitted Python via `modules/derpish/compile.py`.

**Why:**
- In Python, `bool` subclasses `int`, so `Fraction(True) == Fraction(1)`, `Fraction(False) == Fraction(0)`, `True <= 0` is `False`, and `_count(True, ...)` returns `1` (`_count(False, ...)` returns `0`).
- Derpish explicitly treats booleans as non-numeric (cf. `is_whole_number`, `whole_field`, `compare`, `same_value`), yet neither `_round_ratio`, `multiple`, nor `rounded_dir` rejects `isinstance(..., bool)`.
- Behavior is also inconsistent across types: `dl.rounded_to(True, 0)` and `dl.multiple(D("1.6"), True, "nearest")` happen to return `Held` only because `Decimal(str(True))` fails, whereas all the cases below return numbers.

**Reproduction (both interpreter and emitted Python):**
```python
from decimal import Decimal as D
from fractions import Fraction as F
import derpish as dl

assert dl.multiple(True, 1, "nearest") == 1               # int, expected Held
assert dl.multiple(False, 1, "nearest") == 0              # int, expected Held
assert dl.multiple(True, D("0.5"), "nearest") == D("1.0") # Decimal, expected Held
assert dl.multiple(True, F(1, 2), "nearest") == F(1, 1)   # Fraction, expected Held
assert dl.multiple(2.5, True, "nearest") == 3             # int, expected Held
assert dl.multiple(F(5, 2), True, "nearest") == F(3, 1)   # Fraction, expected Held
assert dl.rounded_to(1.25, True) == 1.3                   # float, expected Held
assert dl.rounded_to(1.25, False) == 1.0                  # float, expected Held
assert dl.rounded_dir(D("1.25"), True, "down") == D("1.2")# Decimal, expected Held
```

---

## 3. Non-integer, string, and bytes `places` inputs are coerced to integers instead of returning `Held`

**Where:** `modules/derpish/derpish.py` (`rounded_dir` L456 calling `_count` L309–317) and emitted Python.

**Why:**
- `rounded_dir` validates `places` with `_count(places, ...)`, which calls `int(places)`.
- `int()` silently parses strings (`"1"`, `" 2 "`), `bytes`/`bytearray`/`memoryview` (`b"1"`), and silently truncates fractional `float`/`Decimal`/`Fraction` values (`1.9` -> `1`, `Decimal("1.9")` -> `1`, `Fraction(3, 2)` -> `1`) instead of returning `Held`.
- In addition, for a huge-exponent `Decimal` like `places = Decimal("1E100000000")`, `_count` runs `int(places)` *before* `abs(places) > decimal.getcontext().Emax` is checked on L462, attempting to materialize a 100-million-digit integer.

**Reproduction (both interpreter and emitted Python):**
```python
from decimal import Decimal as D
from fractions import Fraction as F
import derpish as dl

assert dl.rounded_to(1.25, "1") == 1.3          # string places -> float, expected Held
assert dl.rounded_to(1.25, b"1") == 1.3         # bytes places -> float, expected Held
assert dl.rounded_to(1.234, 1.9) == 1.2         # fractional float silently truncated to 1
assert dl.rounded_to(1.234, D("1.9")) == 1.2    # fractional Decimal silently truncated to 1
assert dl.rounded_to(1.234, F(3, 2)) == 1.2     # fractional Fraction silently truncated to 1
```

---

## 4. Valid large `int` values (> 4300 digits) erroneously return `Held` due to unnecessary `Decimal(str(...))` conversion

**Where:** `modules/derpish/derpish.py` (`rounded_dir` L460, `multiple` L494) and emitted Python.

**Why:**
- On Python 3.11+, `str(n)` raises `ValueError` once an `int` exceeds `sys.get_int_max_str_digits()` (default 4300).
- In `rounded_dir` (L460), `if not isinstance(x, fractions.Fraction) and not decimal.Decimal(str(x)).is_finite():` runs `str(x)` even when `x` is a plain `int` (which is always finite), so valid integers with > 4300 digits raise `ValueError` and are caught and returned as `Held("rounding outside numeric range", "cannot judge")`.
- In `multiple` (L494), `places = max(0, -decimal.Decimal(str(n)).as_tuple().exponent)` calls `str(n)` even when `n` is a plain `int` (whose decimal places are always `0`), so `multiple(Decimal("1.5"), 10**5000, "nearest")` returns `Held` instead of `Decimal("0")`.

**Reproduction (both interpreter and emitted Python):**
```python
from decimal import Decimal as D
from fractions import Fraction as F
import derpish as dl

assert isinstance(dl.rounded_to(10**5000, 0), dl.Held)              # Held, expected 10**5000
assert dl.rounded_to(F(10**5000), 0) == F(10**5000, 1)             # Fraction works
assert dl.multiple(10**5000, 1, "nearest") == 10**5000             # int multiple works

assert isinstance(dl.multiple(D("1.5"), 10**5000, "nearest"), dl.Held)  # Held, expected D("0")
assert dl.multiple(1.5, 10**5000, "nearest") == 0                  # float version works
```

---

## 5. Policy validation / `Emin` edge cases

**Where:** `modules/derpish/derpish.py` (`_round_mode` L352–360, `_round_units` L363–373, `_round_ratio` L376–379, `rounded_dir` L462/472, `multiple` L497) and `modules/derpish/compile.py` (L156).

**Details & reproductions:**
1. **`ValueError("unknown rounding policy")` from `_round_units` is swallowed as a numeric-range `Held`:** Because `rounded_dir` (L472) and `multiple` (L497) catch `ValueError`, an invalid `way` or corrupted `ROUND_MODE` does not fail closed with an error; it silently returns `Held("rounding outside numeric range", "cannot judge")`.
   ```python
   import derpish as dl
   got = dl.rounded_dir(1.5, 0, "bogus")
   assert isinstance(got, dl.Held) and got.note == "rounding outside numeric range"
   ```
2. **Rounding policy ignores `T.rows`:** `derpish.py` reads `HERE/rows/rounding.csv` once at import time (`ROUND_MODE = _round_mode()`), and `compile.to_python(T, ...)` embeds `dl.ROUND_MODE` rather than reading `os.path.join(T.rows, "rounding.csv")` (unlike `templates(T, ...)`). A `Language(rows=custom_dir)` with a different or invalid `rounding.csv` silently uses the module's import-time `ROUND_MODE`.
3. **`Emin` is ignored when checking Decimal range:** `_round_ratio` checks `abs(x.as_tuple().exponent) > decimal.getcontext().Emax` and `rounded_dir` checks `abs(places) > decimal.getcontext().Emax`, rather than checking against `ctx.Emin` as well. Under an asymmetric context (`ctx.Emin = -2, ctx.Emax = 10`), `dl.rounded_to(Decimal("1E-5"), 5)` succeeds and returns `Decimal("0.00001")` with exponent `-5 < ctx.Emin`.
   ```python
   from decimal import Decimal as D, localcontext
   import derpish as dl
   with localcontext() as ctx:
       ctx.Emin, ctx.Emax = -2, 10
       assert dl.rounded_to(D("1E-5"), 5) == D("0.00001")
   ```
