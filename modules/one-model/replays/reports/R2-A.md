# Review R2 (commit 9aa9fdb3): exact rounding from one policy row

"Old" below is the tree with CHANGE.patch reversed (in /tmp). "Interp" is dl.run; "compiled" is the Python from compile.to_python.

1. **`rounded ... to nearest` accepts booleans and returns numbers (regression).**
   Why: the brief says invalid inputs must come back Held, never as numbers. `multiple` now calls `_round_ratio` (`Fraction(True) == 1`) instead of `Fraction(str(x))`, which rejected "True".
   Repro: `multiple(True,5,'up')` -> old Held, new `5`. `multiple(17,True,'up')` -> old Held, new `17`. `multiple(False,5,'up')` -> new `0`. End to end, `rounded to nearest(True,5)` gives `0` in both interp and compiled; old gave Held. `rounded_to(True,0)` is still Held, so the two rounding words now disagree.

2. **Decimal results from the step-rounding and up/down words crash later arithmetic with floats (regression).**
   Why: these returned int or float before. Now a Decimal input (or, for `multiple`, a Decimal step) gives a Decimal, and `plus` with a float raises an uncaught TypeError: not Held, and no answer at all.
   Repro: two steps `q = rounded to nearest(a,b)`, `r = plus(q,c)` with a=Decimal("17.3"), b=5, c=0.5: old `15.5`; new `TypeError: unsupported operand type(s) for +: 'decimal.Decimal' and 'float'`, interp and compiled. Same with `rounded up to places(Decimal("17.31"),1)` then plus 0.5 (old `17.9`). Also `multiple(17.3, Decimal("0.5"), 'up')`: old float 17.5, new `Decimal('17.5')`.

3. **A string with a huge exponent now hangs `rounded to places` / up / down (regression).**
   Why: the exponent guard in `_round_ratio` only covers `Decimal` instances. A string passes the finite check, then `Fraction("1e999999999")` tries to build 10**999999999. An invalid input should be Held.
   Repro: `timeout 20 python3 -c "import derpish as m; print(m.rounded_to('1e999999999',0))"` -> old prints Held at once; new exit 124. Same for `rounded_dir('1e999999999',0,'up')`. (`multiple` with such a string already used `Fraction(str(x))` before the change.)

4. **Large `places` or exponents inside the guard now run for many seconds instead of being Held.**
   Why: the bound is `Emax` (999999), and exact big-integer work replaces the old quantize, which failed fast. One row value can stall a run.
   Repro: `rounded_to(Decimal('1.5'), 999999)` -> old Held at once; new 16.0 s and a million-digit Decimal. `rounded_to(Decimal('1E+999999'),0)` -> old Held; new 17.7 s. `rounded_to(1.5,999999)` -> old Held; new `1.5`.

5. **`rounded to nearest` on a Fraction now returns a Fraction, which the CLI's JSON output cannot write.**
   Why: `share where` produces Fractions. `derpish.py run` prints `json.dumps(_jsonable(result))`, and `_jsonable` has no Fraction case. (Up/down on a Fraction used to be Held and now returns a Fraction too.)
   Repro: `v = run(rounded to nearest)(Fraction(1,3), 0.05)` -> old `0.35` (serialises); new `Fraction(7, 20)`, and `json.dumps(dl._jsonable(v))` -> `TypeError: Object of type Fraction is not JSON serializable`. I ran the serialisation call directly, not a full CLI command.

6. **Minor: string inputs to `rounded to places` now come back as floats.**
   Why: the old code returned the input's type. A text value now silently becomes a number and loses its trailing zeros.
   Repro: `rounded_to('2.5',0)` -> old `'3'`, new `3.0`. `rounded_to('1234.5',2)` -> old `'1234.50'`, new `1234.5`.

7. **Minor: valid Decimals can be Held by the exponent guard, depending on the Decimal context.**
   Why: the guard compares the value's exponent with `getcontext().Emax`, although the Fraction arithmetic does not depend on the context.
   Repro: `rounded_to(Decimal('0E-1000000'),2)` -> old `Decimal('0.00')`, new Held. With `localcontext().Emax = 10`, `rounded_to(Decimal('0.123456789012'),2)` -> Held.

## Tests
- `python3 -m unittest test_b35_round_row test_derpish`: 3 tests, OK. These are the new round-row tests; test_derpish runs as a script.
- `python3 test_derpish.py`: stops at `ModuleNotFoundError: semantic_layer`, the same on the old tree. Later tests in that script did not run.
- The new tests do not cover bool or string inputs, Decimal results used in later steps, Decimal steps mixed with floats, or size limits.

## Verdict: changes requested
Items 1, 2 and 3 should be fixed before merge. Item 5 should be fixed or confirmed as intended.
