# Code Review Findings — Commit `9aa9fdb3`

> **Verification note:** Claims below are labeled `observed` (executed in Python 3.13.15 against the verbatim functions from `modules/derpish/derpish.py` and `_held2` wrappers matching `OPS` and `rows/targets.csv`), `inferred` (derived from static inspection of `compile.py`/`derpish.py`), or `unverified`. Direct `unittest` execution of `modules/derpish/test_b35_round_row.py` from the shell was skipped because the command sandbox cannot access the review directory path (`Access is denied`).

---

## Finding 1 (High — Regression): `bool` (`True`/`False`) accepted as numbers in `multiple` and as `places` in `rounded_to`/`rounded_dir`

- **Where:** `modules/derpish/derpish.py` (`_round_ratio`, `multiple`, `rounded_dir`, `_count`) and emitted Python via `modules/derpish/compile.py`.
- **Cause:**
  1. `_round_ratio(x)` changed `fractions.Fraction(str(x))` to `fractions.Fraction(str(x) if isinstance(x, float) else x)`. Because `bool` subclasses `int`, `Fraction(True) == Fraction(1, 1)` and `Fraction(False) == Fraction(0, 1)`. Before `9aa9fdb3`, `multiple` called `Fraction(str(x))` and `Fraction(str(n))`, so `Fraction("True")` raised `ValueError` and returned `Held`. Now `multiple` returns numbers for `bool` inputs (`x` or `n`).
  2. `rounded_dir` parses `places` through `_count`, which calls `int(places)` and coerces `True -> 1`, `False -> 0`.
  3. `_held2` (in both `OPS` and `rows/targets.csv` Python templates) only intercepts `Held` and `None`, so both the interpreter and emitted Python return numbers instead of `Held` (`inferred` for `to_python`/`load_python` dispatch; `observed` for the verbatim helper + `_held2` logic).
- **Reproduction (Python 3.13.15, `observed`):**
  ```python
  from decimal import Decimal as D
  from fractions import Fraction as F
  import derpish as dl

  dl.multiple(True, 1, "nearest")              # -> 1 (int), expected Held
  dl.multiple(False, 1, "nearest")             # -> 0 (int), expected Held
  dl.multiple(5, True, "nearest")              # -> 5 (int), expected Held
  dl.multiple(True, D("0.5"), "nearest")       # -> Decimal('1.0'), expected Held
  dl.multiple(F(3, 2), True, "up")             # -> Fraction(2, 1), expected Held
  dl.rounded_to(1.23, True)                    # -> 1.2 (float), expected Held
  dl.rounded_to(1.23, False)                   # -> 1.0 (float), expected Held
  dl.rounded_dir(1.23, True, "down")           # -> 1.2 (float), expected Held
  ```
  (Note the accidental asymmetry: `dl.multiple(D("1.5"), True, "nearest")` returns `Held` only because `Decimal(str(True))` fails on line 494, whereas `dl.multiple(1.5, True, "nearest")` returns `2` and `dl.multiple(True, D("0.5"), "nearest")` returns `Decimal('1.0')`.)

---

## Finding 2 (High): Strings and bytes accepted as numeric inputs instead of returning `Held`, and string exponents bypass the `Emax` guard

- **Where:** `modules/derpish/derpish.py` (`_round_ratio`, `rounded_dir`, `multiple`, `_count`) and emitted Python via `modules/derpish/compile.py`.
- **Cause:**
  1. `rounded_dir` checks `decimal.Decimal(str(x)).is_finite()` and passes `x` to `fractions.Fraction(x)`. Both accept numeric strings (including leading zeros `"01"`, whitespace `" 2.5 "`, underscores `"1_000.5"`, and Unicode digits `"٢.٥"`).
  2. `multiple` passes `x` directly to `fractions.Fraction(x)`, which accepts decimal strings (`"2.5"`), fraction strings (`"1/2"`, `"3/4"`), scientific notation strings (`"1e200000"`), and Unicode digit strings (`"١/٢"`), returning numbers while rejecting string `n` via `n <= 0`.
  3. `_count` calls `int(places)`, which accepts numeric `str` (`"2"`, `"٠"`), `bytes` (`b"2"`), `bytearray(b"2")`, and `memoryview(b"2")`.
  4. `_round_ratio` guards `Emax` only when `isinstance(x, decimal.Decimal)`. A string such as `"1e10"` (under `Emax=5`) or `"1e10000000"` (under default `Emax=999999`) passes `Decimal(str(x)).is_finite()` in O(1), skips the `Decimal`-only `Emax` check, and passes an unbounded exponent directly to `fractions.Fraction(...)` (risking CPU/memory exhaustion; `MemoryError` is not caught by `except (ArithmeticError, TypeError, ValueError):`).
- **Reproduction (Python 3.13.15, `observed`):**
  ```python
  from decimal import Decimal as D, localcontext
  from fractions import Fraction as F
  import derpish as dl

  dl.rounded_to("2.5", 0)                      # -> 3.0 (float), expected Held
  dl.rounded_dir("2.5", 0, "down")             # -> 2 (int), expected Held
  dl.rounded_to("01", 0)                       # -> 1.0 (float), expected Held
  dl.rounded_to("1.235", "2")                  # -> 1.24 (float), expected Held
  dl.rounded_to("٢.٥", "٠")                    # -> 3.0 (float), expected Held
  dl.rounded_to(1.234, b"2")                   # -> 1.23 (float), expected Held
  dl.rounded_to(1.234, bytearray(b"2"))        # -> 1.23 (float), expected Held
  dl.multiple("2.5", 1, "nearest")             # -> 3 (int), expected Held
  dl.multiple("1/2", 1, "nearest")             # -> 1 (int), expected Held
  dl.multiple("1/2", D("0.1"), "nearest")      # -> Decimal('0.5'), expected Held
  dl.multiple("3/4", F(1, 2), "up")            # -> Fraction(1, 1), expected Held

  with localcontext() as ctx:
      ctx.Emax = 5
      ctx.Emin = -5
      dl.rounded_to("1e10", 0)                 # -> 10000000000.0 (bypasses Emax=5; D("1e10") returns Held)
      dl.multiple("1e10", 1, "nearest")        # -> 10000000000   (bypasses Emax=5; D("1e10") returns Held)
  ```

---

## Finding 3 (Medium): Non-integer `places` are silently truncated instead of returning `Held`

- **Where:** `modules/derpish/derpish.py` (`rounded_dir`, line 456).
- **Cause:** `rounded_dir` delegates `places` validation to `_count`, which intentionally truncates finite numeric values via `int(n)`. For rounding places, fractional values like `1.9`, `Decimal("1.9")`, or `Fraction(3, 2)` are silently truncated to `1` instead of being held as invalid place counts.
- **Reproduction (Python 3.13.15, `observed`):**
  ```python
  from decimal import Decimal as D
  from fractions import Fraction as F
  import derpish as dl

  dl.rounded_to(1.234, 1.9)                    # -> 1.2 (silently truncated to 1 place)
  dl.rounded_to(1.234, D("1.9"))               # -> 1.2
  dl.rounded_to(1.234, F(3, 2))                # -> 1.2
  ```

---

## Finding 4 (Medium): Policy error from `_round_units` is swallowed as a numeric-range `Held`; `Emax`/`Emin` checks are incomplete in `multiple` and `_round_ratio`

- **Where:** `modules/derpish/derpish.py` (`_round_units`, `_round_ratio`, `rounded_dir`, `multiple`, `_round_mode`).
- **Cause:**
  1. `_round_units` raises `ValueError("unknown rounding policy")` when `way` is invalid or `ROUND_MODE != "half away from zero"`. However, both callers (`rounded_dir` line 472 and `multiple` line 497) catch `ValueError` and return `Held("rounding outside numeric range", "cannot judge")`. A misconfigured policy or invalid `way` cannot fail closed through the rounding entry points and is misreported as a numeric-range error.
  2. In `multiple(x, n, way)`, when `x` is a `Decimal` and `n` is a `float`, `_round_ratio(n)` skips the `Emax` check (only applied to `Decimal`), and `multiple` never checks `places > decimal.getcontext().Emax`, returning a `Decimal` whose exponent violates context `Emin`/`Emax`. Additionally, `_round_ratio` and `rounded_dir` only check against `Emax` and ignore asymmetric `Emin`.
  3. `_round_mode()` reads `os.path.join(HERE, "rows", "rounding.csv")` once at module import time (`ROUND_MODE = _round_mode()`), ignoring `T.rows` when `Language(rows=...)` is instantiated with a custom rows directory (`inferred` from `derpish.py` lines 67, 352–360 and `compile.py` line 156).
- **Reproduction (Python 3.13.15, `observed`):**
  ```python
  from decimal import Decimal as D, localcontext
  import derpish as dl

  # 1. Swallowed policy / way ValueError:
  dl.rounded_dir(2.5, 0, "half_even")          # -> held (cannot judge): rounding outside numeric range
  dl.multiple(2.5, 1, "half_even")             # -> held (cannot judge): rounding outside numeric range
  dl.ROUND_MODE = "half even"
  dl.rounded_to(2.5, 0)                        # -> held (cannot judge): rounding outside numeric range
  dl.multiple(2.5, 1, "nearest")               # -> held (cannot judge): rounding outside numeric range

  # 2. multiple float step bypasses Decimal Emax/Emin:
  with localcontext() as ctx:
      ctx.Emax = 5
      ctx.Emin = -5
      r = dl.multiple(D("1.5"), 1e-20, "nearest")
      # -> Decimal('1.50000000000000000000') with exponent -20 (< Emin=-5)
  ```

---

## Finding 5 (Medium): Valid large `int` inputs (>4300 digits) falsely return `Held` due to unnecessary `Decimal(str(...))`

- **Where:** `modules/derpish/derpish.py` (`rounded_dir` line 460; `multiple` line 494).
- **Cause:**
  1. `rounded_dir` runs `decimal.Decimal(str(x)).is_finite()` for any non-`Fraction`, including `int`. In Python 3.11+ (`sys.get_int_max_str_digits() == 4300`), `str(10**5000)` raises `ValueError`, which is caught and turned into `Held("rounding outside numeric range", "cannot judge")`, even though `rounded_to(Fraction(10**5000), 0)`, `rounded_to(Decimal("1e5000"), 0)`, and `multiple(10**5000, 1, "nearest")` all succeed.
  2. `multiple` line 494 runs `decimal.Decimal(str(n))` even when `n` is an `int` (whose decimal places are trivially `0`), so `multiple(Decimal("1.5"), 10**5000, "nearest")` fails with `Held` instead of returning `Decimal("0")`.
- **Reproduction (Python 3.13.15, `observed`):**
  ```python
  from decimal import Decimal as D
  import derpish as dl

  dl.rounded_to(10**5000, 0)                   # -> held (cannot judge): rounding outside numeric range
  dl.multiple(D("1.5"), 10**5000, "nearest")   # -> held (cannot judge): rounding outside numeric range
  # Contrast:
  dl.multiple(1.5, 10**5000, "nearest")        # -> 0
  dl.rounded_to(D("1e5000"), 0)                # -> Decimal('1000...0') (5001 digits)
  ```

---

## Finding 6 (Low): Signed-zero loss on `Decimal`, float-overflow return-type inconsistency in `multiple`, and test suite blind spots

- **Where:** `modules/derpish/derpish.py` (`_scaled_decimal`, `multiple`), `modules/derpish/test_b35_round_row.py`.
- **Details:**
  1. **Signed zero (`observed`):** `_scaled_decimal` constructs `Decimal(units)` from a Python `int`, which has no `-0`. `rounded_to(Decimal("-0.001"), 2)` and `rounded_to(Decimal("-0.0"), 2)` return `Decimal("0.00")` instead of `Decimal("-0.00")` (differing from `Decimal.quantize` on 94 tested signed-zero cases).
  2. **Float overflow inconsistency (`observed`):** `rounded_to(1.5e308, -308)` returns `Held` because `float(out)` overflows IEEE 754 float, whereas `multiple(1.5e308, 1e308, "nearest")` returns a 309-digit `int` (`2 * 10**308`) because `out.denominator == 1` selects `int(out)`.
  3. **Test coverage gaps (`inferred` from reading `test_b35_round_row.py`):**
     - `test_exact_in_all_python_paths` uses `assertEqual` without asserting return types (`Fraction(0, 1) == 0`, `20 == Fraction(20)`, `-3.0 == -3` all pass even if exact types were lost).
     - `rounded up to nearest` and `rounded down to nearest` are never tested.
     - No invalid inputs (`bool`, `str`, `bytes`, `None`, `Held`, `NaN`, `sNaN`, `Inf`, non-positive step, out-of-range places) are tested on either interpreter or emitted Python paths.
     - `test_bad_policy_fails_closed` only calls `_round_mode()` directly and does not catch that `rounded_dir`/`multiple` swallow `ValueError("unknown rounding policy")` as a numeric-range `Held`.
