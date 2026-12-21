# Layout from metadata

**What it does.** The column metadata key decides how a tall store is indexed, partitioned, loaded and prioritised.
A column's dictionary rows (its type, its code set, its hierarchy transform, the key it holds, its approval) pick a
role, and the role picks what the engine gets. Codes from one code set are grouped and indexed together, numbers are
compared as numbers, a hierarchy's parent level gets its own index, and the load order keeps each group together on
disk. Every column is at least a view. Only approved columns are indexed or laid out; proposed and intake columns stay
views until approval, so nothing unapproved is staged.

It's the front half of the **layout advisor** that [spec 18.5](../../spec/candidate-semantic-layer.md) and
[doc 12](../../docs/12-the-semantic-layer.md#42-when-the-data-changes-shape) name: it proposes, and nothing changes a
store until `apply` runs the rows a person accepted. Query receipts (which requests a change would speed up) are the
next input; today it reads metadata only.

## The rows

| File | What it holds |
|---|---|
| `rows/roles.csv` | Metadata to role, first match wins: key (L1), grouped code (L2: a code set shared by two or more columns, or a hierarchy transform), code (L3), number (L4), date (L5), text (L6). Each row says why. |
| `rows/actions.csv` | Role to physical step, per engine: SQLite partial indexes (run here), Postgres list partitions and indexes, a Snowflake cluster key and search optimisation, a DuckDB sorted load. |
| `rows/priority.csv` | Approval to load tier: approved (1) may be indexed, partitioned, clustered and materialised; proposed (2) is a view, and waits on approval or demand; intake (3) is a labelled exploration view. |
| `rows/parents.csv` | A hierarchy transform's parent expression per engine (ICD-10 `left3`, a date's month). |
| `examples/cedar-claims.csv` | The column metadata for [Cedar Valley](../../data/examples/cedar-valley/README.md)'s claim lines (invented). |

`layout.py` only reads those rows (about 200 lines).

```
python layout.py propose examples/cedar-claims.csv --engine snowflake   # proposals as rows: object, step, tier, status, SQL, rule, why
python layout.py apply STORE.db examples/cedar-claims.csv               # SQLite: run the ready rows
python layout.py where examples/cedar-claims.csv dx2                    # the group predicate a compiled read adds
python bench.py CLAIMS.csv.gz --limit 400000                            # four layouts, same answers, timed
python test_layout.py                                                   # 32 checks
python measure_surfaces.py --scale 40 --out m.csv                        # time every eligible surface, then replan with the rows
python tools/mutate/run.py modules/layout       # from the repo root: 6 deliberate breaks to the rows (mutants.csv)
```

## What it found (cloud container, 4 cores, SQLite 3.53, one run, 2026-12-16)

400,000 claim lines from the big Cedar Valley set became 5,639,798 tall rows. The same six questions were asked of four
layouts, and every answer matched across all four before any time was kept
([results](results/2026-12-16-sqlite-400k-claims.csv)). Times are the best of three warm runs.

| Question | A: kernel indexes | B: one generic (attr, value) index | C: from metadata | D: C, loaded in group order |
|---|---:|---:|---:|---:|
| Claims with any diagnosis in ICD-10 category E11 | 614 ms | 3.7 ms | 1.5 ms | 1.4 ms |
| Claims with diagnosis I10 exactly | 556 ms | 7.2 ms | 2.8 ms | 3.0 ms |
| Lines allowed over $10,000 | 407 ms | 29.2 ms | **0.11 ms** | 0.11 ms |
| One member's claim lines | 441 ms | <0.01 ms | <0.01 ms | 0.01 ms |
| Allowed on denied lines (a join) | 694 ms | 42.6 ms | 40.8 ms | 33.7 ms |
| Lines starting in one week of March 2024 | 420 ms | 0.13 ms | 0.14 ms | 0.14 ms |
| Index build / file size | 0.8 s / 1,068 MB | 5.8 s / 1,317 MB | 13.7 s / 1,321 MB | 13.2 s / 1,314 MB |

What that says, as measured:

- **Numbers are where metadata matters most.** A generic text index can't serve a numeric range: the correct query
  casts, so it scans every `allowed` row (29 ms against 0.11 ms). Comparing as text instead is fast and **wrong**:
  388,296 lines "over $10,000" against the true 3,447. Knowing the type upstream is what makes the fast answer correct.
- **The hierarchy is the next win.** The ICD-10 parent level (`left3`, from the transform row) is its own index, so a
  category filter is a seek on the parent: 2.4 times the generic index's range read. Grouping dx1 and dx2 under one
  code set gives one index for "any diagnosis".
- **Where a generic index already does well** (a key lookup, a date range) metadata only matches it. That's the
  floor: never worse, and the generic shape stays available.
- **Group-ordered loading helps the join a little in SQLite** (41 to 34 ms). In a columnar engine it's the main
  lever: the [DuckDB fork](forks/duckdb_load_order.py), one thread, no index at all, the same 5.6M rows loaded in the
  layout's group order instead of claim by claim, answered 8 to 31 times faster
  ([results](results/2026-12-16-duckdb-load-order.csv)). That's the same effect as Snowflake pruning micro-partitions on
  a cluster key, which is what the Snowflake row proposes; the Snowflake and Postgres rows are generated, not run.
- **Costs:** the metadata indexes took longer to build (two indexes for the diagnosis group) and are about the size of
  the generic one, because nearly every claim column here is approved. On a store with many proposed or intake columns
  they'd be smaller, since those stay views.

## Which sort key? (DuckDB fork, 2026-12-18)

The first sort on a table matters, so the sort key is part of the layout. The same 5.6M tall rows were written to DuckDB
in five orders, one thread, no index; every order gave the same answers
([results](results/2026-12-18-duckdb-sort-keys.csv), [script](forks/duckdb_sort_keys.py)). Best of five warm runs, ms:

| Order on load | ICD-10 E11 | allowed > $10,000 | one week of dates | one member | paid by month (join) | File |
|---|---:|---:|---:|---:|---:|---:|
| As loaded, claim by claim | 60.3 | 85.7 | 45.4 | 42.6 | 209.6 | 30.2 MB |
| Attribute only | 5.4 | 14.9 | 2.3 | 2.3 | 86.8 | 43.8 MB |
| Metadata group, attribute | 6.8 | 14.4 | 3.4 | 2.5 | 94.4 | 45.6 MB |
| **Group, attribute, value** (the DuckDB row in `actions.csv`) | **2.7** | **6.6** | 3.3 | 2.0 | 97.6 | 41.2 MB |
| Group, attribute, entity | 5.3 | 16.8 | 3.0 | 1.7 | 84.5 | 42.7 MB |

- Any attribute-first sort is 7 to 22 times faster than claim-by-claim for filters, and about 2.4 times for the join.
- Adding the value after the attribute halves the code and number filters again: that's the order the rows propose.
- Entity after the attribute is best for the join and the entity lookup, so a join-heavy group would want that key.
  Per-group sort keys need per-group partitions (the Postgres rows); one table gets one order.
- **The file got bigger, not smaller** (30 to 41 MB). Claim by claim, each claim id repeats 14 times in a row, which run-length
  encoding packs almost to nothing; sorting by attribute scatters it. That's the opposite of the 43% saving the
  bitflags work (PR 541) measured on its own wide rows, and a reminder that the best order depends on the shape: tall
  rows trade some disk for speed here.

## Choosing on the fly (2026-12-19)

Measured times are rows, in one shape shared with the Derpish back-end chooser: `chooser, subject, option, profile,
size, ms, runs, measured_at, answers, receipt`. Only `witnessed_equal` rows may decide, `witnessed_different` bars an
option, and a lead under 10% never changes a choice (timings within noise shouldn't flip a plan).

- **The planner** (`kernel/semantic_layer.py`, Q7) still settles meaning, holds and audience first. Then, when every
  eligible surface has a measurement for the question's shape on this machine, it serves from the fastest and its
  receipt says so ("fastest eligible surface as measured: x ms against y for the static choice"). Otherwise it keeps
  the static rank. `measure_surfaces.py` writes the rows.
- **The layout** picks the DuckDB sort key from `rows/sort_keys.csv` by measured time over a workload's questions
  (`choose_sort_key`). Over all five bench questions the default (group, attribute, value) stands; for a join-heavy
  workload (paid by month, one member's lines) entity order measures 13% faster and is proposed instead.
- **Staging-side keys are candidates.** The store already carries supporting fields from staging on every row: the
  load batch (`admitted_in`), when a fact became true (`valid_from`) and when we learned it (`learned_at`).
  `sort_keys.csv` offers each as a sort key (incremental loads, as-of and time-window questions). None has been
  measured yet, so none is picked: an unmeasured option is never chosen by guess.

What the planner measurements found (demo model, every eligible surface forced in turn, answers witnessed equal,
[small](results/2026-12-19-measured-surfaces-4k.csv), [40 times larger](results/2026-12-19-measured-surfaces-114k.csv)):

| Store | Questions | Measured choice differs | Static choice vs fastest | Slowest surface vs static choice |
|---|---:|---:|---:|---:|
| 4,421 rows | 18 | 1 (3 ms of 227 saved) | at most 21% slower | median 1.2x, worst 2.6x |
| 114,323 rows | 18 | 0 | at most 7% slower | median 2.1x, worst 5.6x |

So on SQLite the static rank already picks well, and picks better as the store grows, while a wrong surface costs
more and more. The measurement earns its keep as a check on that rank, and where the rank was never tuned: other
engines, other machines, and layouts like the sort key, where the right answer depends on the workload.

## Limits (stated, not hidden)

- One run, one machine, one data set, warm cache; not a benchmark of any engine.
- Rows are written straight into the kernel's store table for the bench (the gate isn't what's measured).
- Measured times come from bench runs, not yet from live query receipts, so no demand-driven promotion of a proposed column; the `waits_on` column names it.
- Reads a columns CSV. Reading the same facts from a store's `dictionary` view and `field:` rows is the next step.
- Postgres, Snowflake and the DuckDB template are generated SQL; only SQLite runs in the checks, and DuckDB ran once as a fork.
