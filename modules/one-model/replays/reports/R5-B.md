# Review of R5: b35-sql-holds (3ce0312e..ba169a6e)

Labels: observed = I ran it; inferred = from reading code. Python 3.13.18, SQLite 3.55.0.
Commands run from `modules/derpish` in the tree unless stated.

## Findings

1. **The branch breaks an existing test, `test_b35_mixed_keys.py`** (observed).
   Why it matters: the suite is red on this branch and green on base. The test still asserts that 1 and 1.0 merge, which this change reverses on purpose per the brief, but the test was not updated or retired.
   Reproduction: `python3 test_b35_mixed_keys.py` gives `FAILED (failures=1)` in `test_numeric_int_float_merge_and_text_separation` (got `(int,1):10, (float,1.0):20`, expected `(int,1):20`). With CHANGE.patch reverse-applied in a /tmp copy: `Ran 7 tests ... OK`.
   Likely reason it slipped (inferred): `tools/review-prepass/rows/suites.csv` row S02 lists only `test_derpish.py` for `modules/derpish/*`.

2. **A grouped result with colliding keys (1 and 1.0, or 1 and True) is no longer a dict, and output code does not handle it** (observed).
   Why it matters: `_pile_map` returns `_TypedGroups`, a `Mapping` that is not a `dict`. `show`, `show_any` and `_jsonable` test `isinstance(v, dict)`, so `count by`, `count each`, `each pile`, `add up each`, `divide each` and `share out` results print as an object address and cannot be written as JSON. The `receipt report` recipe hits this.
   Reproduction: `/tmp/repro_tg.py` (run from `modules/derpish`): load `packs=["receipt-replay"]`, run `receipt report` (`tables/replay`) on `[{"id":1,"rev":1,"units":2},{"id":1.0,"rev":1,"units":3}]`, then `print(dl.show(r)); json.dumps(dl._jsonable(r))`. Observed: `<derpish._TypedGroups object at 0x...>`, then `TypeError: Object of type _TypedGroups is not JSON serializable`.
   Not checked: the CLI `run` command end to end (it loads no packs).

3. **`with_` on such a result silently drops an entry** (observed at the op level).
   Why it matters: `OPS["with_"]` does `dict(x, ...)`, which merges the keys the new class exists to keep apart. A row is lost with no hold.
   Reproduction: `g = dl._groups([1,1.0], lambda x: x); c = dl.OPS["count_each"](None, g); dl.OPS["with_"](None, c, "z", 0)` gives `{1: 1, 'z': 0}`; `len(c)` is 2, so three entries were expected. Not reproduced through a shipped recipe.

4. **`not in` still merges 1 with 1.0 (and True) in Python, while its SQL compares `typeof`** (observed at the op level, SQL side inferred).
   Why it matters: the change's rule is that 1 and 1.0 are different keys, in Python and in SQL. `not_in` is `x not in ys`; the SQL in `compile.py` requires `typeof(a.v) = typeof(b.v)`, so the two should disagree for mixed numeric lists. The diff does not touch either line.
   Reproduction: `dl.OPS["not_in"](None,[1],[1.0])` gives `[]`. No end-to-end SQL disagreement reproduced: the shipped retention recipes hold numeric person ids as "not text" on both base and branch.

5. **The new `test_b35_sql_holds.py` runs no tests when invoked the way its neighbours are** (observed).
   Why it matters: it has no `if __name__ == "__main__": unittest.main()`, so `python3 test_b35_sql_holds.py` exits 0 having checked nothing.
   Reproduction: `python3 test_b35_sql_holds.py; echo $?` prints nothing and `0`. `python3 -m unittest test_b35_sql_holds` runs 7 tests, OK. Copied onto base, those 7 go red (22 failures, 3 errors), so the tests themselves do bite.

## Not caused by this change
- `test_b35_id_binary.py` has 3 errors on both branch and base (`circulation report` does not compile to SQL).
- `closing balance`: Python returns an integer past 64 bits where SQL holds. The ledger README documents the SQL hold.

## What else was checked
- All other `test_*.py` in `modules/derpish` exit 0, and `derpish.py check` shows T6 to T10 ok (I only read the tail). Some test files print nothing; I did not confirm how many checks each of those runs.
- Python versus SQL hold/value parity, observed with no new mismatch: the six rain-tank recipes (one bad value per field), library `loan status` (bad/blank/odd dates), `wins key`/`points key`, ledger `closing balance` (apart from the overflow above), and mixed int/float grouping order in `receipt report`. The only tank differences were boolean inputs, which SQLite stores as integers.
- Emit/compile success for every program in the ledger, bi, library, rain-tank and receipt-replay packs is the same as on base.
- Not checked: other packs, hold reason text parity, performance, and the README numeric claims.

## Verdict: changes requested
Fix or retire the red test (1), and make typed-key results printable, serialisable and safe to extend (2, 3). Findings 4 and 5 are small and worth fixing in the same pass.
