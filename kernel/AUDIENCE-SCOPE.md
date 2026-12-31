# The audience read boundary: a first fork (2026-12-31)

**Question (Will, from a blind read):** `semantic_layer.py` grew from 4,656 to 6,940 lines in five days. Is that because
we asked for a more complete layer than anyone else's, or is it a real problem?

**Answer: both, and the second part is real.** The nine subsystems the blind read lists are features we asked for. But
this week's growth is mostly the audience gate: PR 31 alone added 1,528 net lines, and PRs 31, 61, 87, 125 and 136
together about 2,000. The cause is where the gate sits. `_gated()` (one rows-driven reader, NB63 round 4) and `_redact()`
filter what a function *returns*, while the planner, key sets, stitch, compile and network read the whole store. The
`raw_in` column of [`rows/audience-sources.csv`](rows/audience-sources.csv) lists 37 such raw readers; each is
a place a hostile reviewer can find another leak, and they kept finding them.

The blind read is right about the cause. One correction: a single rows-driven reader already exists; it guards outputs,
not reads.

## The fork: put the boundary on the connection

[`audience_scope.py`](audience_scope.py) (prototype). While an audience-facing call runs:

1. The base tables named in [`rows/scope-tables.csv`](rows/scope-tables.csv) (store, intake, holds, outcomes) are
   shadowed by SQLite TEMP views holding only the rows the existing gate passes for that audience, with references
   already shown as that audience sees them. The gated copies are cached per audience and store revision.
2. Every view of the main schema (current, authoritative, dictionary, relationships, all sem_* views) is re-created in
   TEMP over the shadows, so a reader that isn't the gate cannot see what the audience can't read.
3. The functions in [`rows/scope-readers.csv`](rows/scope-readers.csv) read the whole store: role `gate` (it decides)
   and role `integrity` (staleness, shape and revision checks that must see every row and return only a verdict). A flag
   row lowers the shadows while they run; no DDL.
4. Writes during a scoped call fail loudly (a TEMP view can't be written), which shows where a read writes.

`DERPY_SCOPE=on` runs the scope plus the output gate; `only` turns the output gate's rewriting off to measure what the
scope closes alone; `gateoff` turns the output gate off with no scope (the control arm). `python3 scope_trial.py MODE
out.csv [test prefixes]` writes per-test rows.

## What it showed (rows: [`runs/audience-scope-2026-12-31.csv`](runs/audience-scope-2026-12-31.csv))

- **Control arm:** of 141 audience tests, 66 fail with the output gate off. Those are the leak tests.
- **Scope alone, first 30 tests measured** (the scoped arm runs several times slower; the rest didn't finish in the
  session): 17 were leak tests; **9 pass on the scope alone** (pending restrictions, hop attributes, parent chains,
  one-to-many keys, mart scopes, unreadable kinds), with no output filtering at all.
- **7 of the 8 still open are receipts** (a batch's receipt quotes rows): the receipts table isn't scoped yet. The 8th
  is t30 (object_page's "rows are hidden" count).
- **4 tests changed answer inside the scope**, all the same lesson: refusals and diagnostics ("ambiguous date anchor",
  "reverse-link conflict", "unknown mart" for the widest audience) need rows the audience can't read, and staleness
  needs model rows the audience can't read (t3_c78_surface_cutoff). Those reads move to the `integrity` role: they read
  everything and say only a verdict, named through the gate.
- **Cost:** a scoped call costs a gate reading per model row (about 2 ms each in Python) the first time per revision.
  Data rows are read once per (kind, attribute). The suite runs about an hour plain on CI, so the scoped arm needs CI
  or the boxes.

## Recommendation

1. Keep the fork. Scope receipts (batch gate on run_id), move the diagnostic reads to `integrity`, then rerun all 141
   tests in both arms on CI. Target: every leak test passes on the scope alone, so the output pass becomes a second wall
   whose firings we count instead of the only wall.
2. Then the gate readings move from Python per row to allow-set rows (`audience, kind, attr` and `audience, entity`)
   with the shadow views generated as SQL from them. The same allow-set rows can drive host views on DuckDB or Postgres,
   which is the planned SEC-01 host row-level security: one boundary for both.
3. Then split the file along [`rows/semantic-modules.csv`](rows/semantic-modules.csv): gate and scope first, the rest
   as scoped readers, with `semantic_layer.py` kept as a facade for its 26 importers. With the boundary in place the
   split is mechanical; without it, it would just spread the same leak paths across more files.

On size: we don't endorse the blind read's "15,000 to 30,000 lines" figure; nothing here measured it.
