# Choosing the rung on the fly

Will, 2026-12-19 03:10Z: "Or do we have it so we can just dynamically choose between the best one on the fly so
that doesn't matter as much anymore?" This folder is the first answer, for one program (the Derpish Kernel's gate,
PR 533). The point: a program is written once as Derpish rows; the ladder lowers it to many targets; this picks one
target per call, by rows, and proves the pick agrees with the interpreter before trusting it.

## The rows

- `rungs.csv`: every rung (interpret, c, duckdb, plus rust, wasm and webgpu, which have no runner in the kernel
  yet), what each needs, and a seed for its costs (build ms, call ms, ms per million rows).
- `rules.csv`: the rules in the order they apply. Four filters (has a runner, needs met, can lower, agrees here),
  one score (cheapest predicted ms), one tie rule (earlier rung wins, so the interpreter, the spec, wins ties).

`choose.py` only probes the machine, keeps receipts and applies the rules by the names the rows give them. Every
choice returns one reason per rule, so "why C?" always has an answer.

## Receipts

One row per run, in the shape shared with the semantic layer planner and `modules/layout` (thread "Drive indexing
and partitioning from metadata"): chooser, subject, option, profile, size, ms, runs, measured_at, answers, receipt.
`answers` is witnessed_equal, witnessed_different (bars the option on that machine) or not_checked. Receipts are
per machine (host, architecture, CPU hash) and live in `~/.cache/derpish/measured.csv`, never in the repo.

Runners must return a plain list of one answer per row on every call. A new rung must match
2,000 interpreter answers, including nested types, mapping keys and values. Uneven columns or an
invalid interpreter sample trigger fallback without charging the runner. Invalid receipt sizes
provide neither trust nor timing evidence. Runners receive sliced columns and must treat their
contents as read-only, since nested objects and array views can still share storage.
Smaller batches use the interpreter when the selected rung still needs trust. Older undersized receipts
cannot grant trust. A disagreement or wrong output length bars the rung on this machine. Runner exceptions
fall back to the interpreter with the reason in the returned decision log.

## What it found (crossover.csv, cloud container, x86, 2026-12-19)

| rows | interpreter | C | DuckDB | cold machine chose | warm machine chose |
|---:|---:|---:|---:|---|---|
| 10 | 2.0 ms | 0.5 ms | 398 ms | interpreter | C |
| 1,000 | 126 ms | 1.4 ms | 392 ms | interpreter | C |
| 10,000 | 1,271 ms | 10.3 ms | 448 ms | C (pays the 231 ms build) | C |
| 50,000 | 6,514 ms | 49 ms | 651 ms | C | C |

- On a cold machine the chooser stays on the interpreter until the build pays for itself within one call (here
  about 2,000 rows), then builds C once. The compiled gate is kept per program and machine
  (`~/.cache/derpish/built`), so every later process starts warm and picks C from the first row.
- Warm, the chooser's own overhead (receipts, the first shadow run) costs 6 to 15 ms per call against the best rung.
- DuckDB never wins for this program here: each call pays about 0.4 s to open DuckDB and load the lanes. It only
  pays off inside a database that already holds the data, which is exactly where the ETL steps sit.
- Two cost-model bugs found on the way and fixed as rule text plus code: a 10-row run set the per-row rate (so
  10,000 rows went to DuckDB), and shadow runs were counted as timings although they also paid the build. Now
  small runs set the call cost and runs of 1,000 rows or more set the per-row rate.

## Not yet

- Amortizing a build over the calls still to come (a cold machine pays about 120 ms extra at 1,000 rows). Fork option.
- Rust, WASM and WebGPU runners in the kernel; ETL steps (staging, transforms, load and index choices) as
  `chooser=etl_step`, with the indexing thread reading the same rows.

Run: `python3 test_choose.py` (40 checks), `python3 crossover.py` (rewrites crossover.csv).
