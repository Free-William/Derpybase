# R2 review: commit 9aa9fdb3 (exact rounding from one policy row)

Conditions checked: (1) exact rounding, (2) policy from rows/rounding.csv, (3) interpreter and emitted Python agree, (4) invalid input returns Held, never a number. Condition 4 is broken. In the cases tried, 2 and 3 held.

Reproduction harness for items 1-3 (observed, interpreter and emitted gave the same results): build a one-step program the way test_b35_round_row.py does, with `word` as the step word, then call `dl.run(...)` and the `answer` from the `cp.to_python(...)` output. "Before" means the same harness on the patch reverse-applied in /tmp/r2old.

## Findings

1. **`rounded ... to nearest` (all three directions share this code) now turns booleans into numbers.** (observed)
   - Why it matters: this is a direct break of "invalid inputs come back as Held, never as numbers", and a regression.
   - Reproduction: `rounded to nearest(17, True)` returns `17`; `rounded to nearest(True, 5)` returns `0`; `multiple(True, 5, "up")` returns `5`. Before, all were `held (cannot judge): rounding outside numeric range`.
   - `rounded to places(True, 0)` is still Held, so the two words now disagree.
   - Cause: `_round_ratio` calls `Fraction(True)`. The old code used `Fraction(str(True))`, which raises.

2. **A short text value can now hang `rounded to places` (and the up/down variants by the same path).** (observed for `rounded_to`; up/down inferred)
   - Why it matters: an 11-character input stalls the program instead of returning Held promptly.
   - Reproduction: `dl.rounded_to("1e999999999", 0)` did not return within 60 s (exit 124). Before, it was Held in 0.00 s. `"1e10000000"` took 7.59 s before being Held (0.00 s before). `"1e3000000"` took 0.73 s through both the interpreter and the emitted code.
   - Cause: the new exponent guard in `_round_ratio` only covers `Decimal` instances. Strings pass the `Decimal(str(x)).is_finite()` check and go to `Fraction(str)`, which builds the whole integer.

3. **Large `places`, or a Decimal with a huge exponent, now does very expensive work where it used to hold at once.** (observed)
   - Why it matters: one row value can cost many seconds and yields a million-digit result.
   - Reproduction: `rounded to places(Decimal("1.5"), 999999)` returns a million-digit Decimal after 12.6 s (before: Held, 0.00 s). `multiple(1, Decimal("1E-999999"), "up")` also returns a million-digit Decimal (before: `1`; time not measured).
   - The only bound is `decimal.getcontext().Emax` (999999 by default), which is too loose now that the arithmetic is exact.

4. **The new Decimal exponent guard has no test.** (observed)
   - Why it matters: it can be removed and the new test file stays green.
   - Reproduction: in a /tmp copy, change `if isinstance(x, decimal.Decimal) and abs` to `if False and abs`, then run `python3 -m unittest test_b35_round_row`: `OK`.
   - The other two mutants tried (`>=` to `>` for halves, and dropping the negative sign) did fail the tests.
   - No test covers bool or huge-string input either, which is how 1 and 2 got through.

## Behaviour changes to confirm (not counted as bugs)

All observed, comparing before and after:
- `rounded to places("2.5", 0)` used to return the string `'3'`; it now returns the float `3.0`. Text is still accepted as a number. `rounded to nearest("17", 5)` returned 15 both before and after.
- `rounded to nearest` with a Decimal operand now returns a Decimal (`(Decimal("17.3"), 5, "up")` was `20`, now `Decimal("20")`). With a Fraction operand it returns a Fraction.
- `rounded up to places(5, 2)` was `5.0`, now `5`.
- `-0.001` to 2 places was `-0.0`, now `0.0`.

## What ran and what did not

- `python3 test_derpish.py`: 940 checks, 0 failed, exit 0. A grep for skip/xfail/not installed showed no skipped tests.
- `test_b35_round_row`: passes (run under unittest, as part of the 3-test run).
- Not run: the other test_*.py files in modules/derpish and the rest of the repo.
- SQL: no rounding rows with target `sql` turned up in targets.csv, so I did not review SQL.
- PUBLISHED-FILES.sha256 does not list rounding.csv. Its hashes for derpish.py and compile.py did not match even before this patch, so I did not count it (inferred: regenerated separately).
- I did not seal a prediction before running, and did not run a separate fresh-context breaker.

## Verdict: changes requested

Fix 1 and 2 before merge: reject bools, and bound or reject text before calling `Fraction`. For 3, set a sane cap on places and exponents. Add tests for all three.
