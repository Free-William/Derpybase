# R3 review: commit db3a46a7, per-schema split in dlt landing

Labels: **observed** = I ran it, **inferred** = from reading code. Runs used dlt 1.34.0 in a /tmp venv, on a copy of the tree at /tmp/r3copy. The repro script is `/tmp/r3t/rep.py` (`/tmp/r3venv/bin/python /tmp/r3t/rep.py <case>`). `run(...)` in it is a fresh dlt pipeline into the same landing dir.

## Findings

1. **A split name can be the same as a real table's name, and the two tables' rows get merged.** (observed, high)
   Why: `<name>__vN` is also a legal dlt table name (`__` is dlt's child and nesting separator). `_pick_stream` only compares stream name and schema signature, so it cannot tell which source table a file came from. Rows from one table are silently loaded as another's.
   Repro `collide`:
   - Load table `fills__v2` {id:a}, then `fills` {id,x}, then `fills` {id:c}, then `fills` {id:d}. Result: `fills__v2.singer.jsonl` holds a, c and d, so `fills` rows are inside the real `fills__v2` table.
   - Reverse order: `fills` {id}, then `fills` {id,x} (split to `__v2`), then a real table `fills__v2` {id,x} with id `OTHER_TABLE`. Its row is appended to the split file of `fills`.
   The new "foreign stream is never clobbered" test only covers a file whose SCHEMA names a different stream, not this case.

2. **A first plan over a split landing forks one table into two entity kinds, with keys auto-approved.** (observed, high)
   Why: the plan derives the entity kind from the stream name, so `fills__v2` gets kind `fills_v2`. The same `fill_id` becomes two unrelated entities and no error is raised.
   Repro `split_id2`: load {fill_id:RX0, paid_amt:10.00}, then {RX0, 12.00, days:30} (description on paid_amt), then plan and load with no manual approvals.
   - `map fills__v2 fill_id key fills_v2 approved`
   - `wide fills [RX0 paid_amt 10.00]` and `wide fills_v2 [RX0 paid_amt 12.00]`
   By reading the code (inferred), the parent commit would have refused the two-SCHEMA file loudly. The new end-to-end test hides this by passing `--attr fills` by hand.

3. **Load order is by file name, not arrival, so an older value can beat a newer one.** (observed, high)
   Why: when the schema returns to an earlier shape, newer rows are appended to the earlier file, which is read before `__v2`.
   Repro `stale2`: RX0 = 10.00 (v1), then 12.00 with `days` (v2), then 99.00 (v1 shape, newest). Approve `fills__v2.fill_id --attr fills` and load.
   - Result: `wide fills [RX0 paid_amt 12.00, days 30, 'paid_amt:held HOLD-CONFLICT (newer value; stored value kept)']`.
   - 10.00 and 99.00 are both held. The older 12.00 is the stored value, and the note calls it the other way round.
   - Control `control`, with no schema change: all three conflict and the cell stays empty. So the split is what picks a winner.

4. **`__v10` sorts before `__v2`.** (observed ordering; effect on values inferred, medium)
   Why: `open_source` uses `sorted(os.listdir)`, so from the tenth version on, the streams load out of version order. This adds to finding 3.
   Repro `ten`: ten successive schemas give `['fills', 'fills__v10', 'fills__v2', ..., 'fills__v9']`.

5. **After a column is added, the next delivery cannot load until someone re-approves every column, including the key.** (observed, medium)
   Why: earlier rows of `fills` keep their approvals, but the new data lands in `fills__v2`, which inherits nothing. The whole load is refused, not just the new column. The paid column is proposed under a new attribute (`fills_v2_paid_amt`), so approving as proposed splits its history.
   Repro `prev`: approve v1 and load, add `days`, then plan and load again.
   - `map fills__v2 fill_id key fills proposed`
   - `map fills__v2 paid_amt value fills_v2_paid_amt proposed`
   - `LOAD ERR IORefused fills__v2: its key (fill_id) isn't approved yet`
   A refusal is safe, but the change's aim (approved mappings stay useful across an optional column) is only half met.

6. **A landing dir already written by the old code stays unreadable.** (observed, low to medium)
   Why: an old file with two SCHEMA messages is marked occupied and new rows go to `__v2`, but `open_source` on the dir still refuses. There is no migration step and no message from `landing()`.
   Repro `legacy`: `fills.singer.jsonl line 2 stream 'fills' changes SCHEMA within a stream`.

7. **A truncated line from an interrupted write is silently routed around.** (observed, low)
   Why: `landing()` moves on to `__v2` without saying anything, and the failure only shows later at read time. The new `__v2` also carries the same schema as v1.
   Repro `partial`: append `{"type":"REC` to `fills.singer.jsonl` and run another load. Files are `fills`, `fills__v2`, and reading fails with `line 3 isn't a JSON message`.

8. **`_last_schema` has no production caller left.** (observed by grep, nit) Only `test_data_io.py` line 3631 still calls it. Not a behavior bug, so there is no reproduction.

## What I ran and did not run
- `python -m unittest test_data_io`: 106 tests, OK, **12 skipped**. The skips are Postgres (no `DERPY_PG_URL`, including dlt-to-Postgres), openpyxl, pyarrow and singer-sdk. Those paths never ran. The new dlt tests did run.
- `mutate.py --only ... --allow-skips` (in the /tmp copy, after `git init`): the 8 new or changed split mutants were all caught. The other mutants were not run.
- Not checked: parallel load jobs writing the same landing dir (`written` and the files have no lock, so this is unverified), case-insensitive filesystems, and very large landing dirs (`landing()` now parses every line of every file on start).

## Verdict: changes requested
Findings 1 to 3 can put rows under the wrong table or identity, or keep a stale value. Possible fixes:
- Name splits with something a dlt table cannot produce, or record the origin table in the file.
- Have the plan treat `X__vN` as the same kind and mapping lineage as `X`.
- Keep arrival order across versions.
