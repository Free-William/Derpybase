# Timelines: the engine under DERPYBase, rebuilt from scratch, many ways

Will, 2026-12-21: everything inside the DERPYBase footprint (core and modules, [spec/footprint](../../spec/footprint/README.md)) is open to rebuilding from scratch, the way Studio was, and that includes the query engines we stand on today (SQLite in the kernel, DuckDB for big tables). Don't assume we'll beat DuckDB, but really try, more than one stab: "start from scratch from the 50s and try all the timelines."

So each **timeline** is one road database history took (or could have), rebuilt by us for our own workloads and measured on the same data against the incumbents. Wins get folded in only with Will's go; losses are kept as data.

## The pieces (rows first)

| File | What it is |
|---|---|
| [`rows/tries.csv`](rows/tries.csv) | One row per timeline: era, year, the real systems it descends from, the idea, which foundation it would replace ([ground.csv](../../spec/footprint/rows/ground.csv)), which footprint parts it serves, who runs it, how deep it got (forks depths: named .. shipped), its command and its result. |
| [`rows/workloads.csv`](rows/workloads.csv) | The shared questions, each with the incumbent SQL for DuckDB and SQLite and the footprint parts it stands for. |
| [`rows/columns.csv`](rows/columns.csv) | The shared data as plain integer columns, so any engine in any language reads the same bytes. |
| [`rows/results.csv`](rows/results.csv) | Every measured run: machine, scale, workload, engine, threads, load and query time, and whether it agreed with DuckDB. |
| `make.py` | Makes the data: Gearwell-at-scale robots (synthetic, made by the scale kit's own generator; [how we make synthetic data](../../docs/33-how-we-make-synthetic-data.md)), coded to integer columns, plus the same tables in DuckDB and SQLite. Scale 20 = 3.7M claims, 2.9M member-months, 315k tall rows, in 10 s. |
| `bench.py` | Runs every workload on DuckDB (1 thread and all), SQLite and every try with a command. DuckDB's answer is the reference: a try that disagrees is never timed as a win. |
| [`tries/example/run.py`](tries/example/run.py) | The try contract in 30 lines. Copy it. |

## Why-hard (Will, 12-25)

[`why-hard/`](why-hard/README.md) walks the same eras asking, at every piece of forced code, "why can't this be data?":
17 steps, the roots of today's host code weighed by measured lines, nine paths, and a first try (the kernel gate as one
lookup table, folded back to its 13 rows, proved equal in Verilog).

## The workloads

| | Question | Stands for |
|---|---|---|
| W1 | Paid per member-month by county, county taken **as of each fact's own day** from the tall table | The signature tall-table question (store, current views, surfaces, the semantic model) |
| W2 | The authoritative county on one day: approved beats proposed, then later valid_from, then later row | The kernel's authoritative view at scale |
| W3 | Claims by category and year | The plain column-store home game, where DuckDB should shine; kept so we also see where we lose |
| W4 | W1 again after a 1% append | Stores grow in batches; a timeline may keep the answer warm instead of recomputing |

## Bonkers and messy datasets (Will, 12-21)

Beyond the robots, [`rows/datasets.csv`](rows/datasets.csv) names big, messy, real public sets every timeline also runs on, on both DERPY and BEAST: NYC taxi trips (about 3 billion rows with 15 years of schema drift) and NYC 311 requests (about 40 million rows of free text and changing status), plus the robots at bonkers scale. Each brings its own workloads (T1-T3, S1-S3) with DuckDB SQL as the reference. Their messy rows must be held with a reason, never silently dropped.

Studio itself is measured too (Will, 12-21). [`rows/interactions.csv`](rows/interactions.csv) lists the normal Tableau-style dashboard moves: open, filter, cross-highlight, drill, swap measure, tooltip, an as-of slider and a refresh. Each move is timed in the Studio suite on the big sets against the same query run straight in DuckDB, and against Tableau Desktop on BEAST where the data fits. Each row carries the time a move must beat to feel snappy. Box agents drive the GUI runs.

The whole footprint goes on the ladder too, not only queries (Will, 12-21). [`rows/pipeline.csv`](rows/pipeline.csv) walks the footprint parts end to end. That covers deliveries, the dictionary and layout, and intake in three modes: virtual (views only), complete, and selective against the spine. Then the view chain, the gate with its holds, the store, promote-without-reload, the semantic model, surfaces, BI models, dashboards, exports, plugin files and receipts. Each stage is timed and checked on both boxes, for DuckDB alone and for each from-scratch try.

Two more families ride the ladder (Will, 12-21). The first is our original kernel and components exactly as they are (k-original), plus the kernel as Derpish rows. The second is the Derpish back ends: native C per chip, CUDA on BEAST, HIP/ROCm and Vulkan on DERPY's unified memory, and WebGPU in the tab. Will's bet is that this run could flip the enterprise-readiness verdict, because the process is different, not just the engine. So the report scores the process too: how much work selective loading, held-not-dropped rows, promote-without-reload and kept-warm surfaces avoid altogether, beside raw engine speed.

## The incumbents (cloud box, 4 cores, scale 20, 2026-12-21)

| | DuckDB 1 thread | DuckDB 4 threads | SQLite |
|---|---|---|---|
| W1 | 262 ms | 82 ms | 6,750 ms |
| W2 | 8.8 ms | 8.6 ms | 72 ms |
| W3 | 49 ms | 14 ms | 1,991 ms |
| W4 | 234 ms | 78 ms | 6,943 ms |

W1 is where the kernel's own engine (SQLite) hurts most: 80x behind DuckDB. That gap, and W4's "recompute everything for a 1% batch", are the openings.

## How to add a try

1. Copy `tries/example/` to `tries/<try id>/` on a branch `timelines/<try id>/<who>` off this one. Any language; read the column files named in `manifest.json`.
2. Print the answer as integer CSV on stdout, and one JSON line on stderr: `{"load_ms": .., "query_ms": [..]}`. `load_ms` is turning the shared columns into your own form, once; `query_ms` is each hot rep. For W4 a rep is taking `claims_append` and bringing the W1 answer up to date.
3. Fill your row in `rows/tries.csv` (command, path, status), then `python make.py --scale 20` and `python bench.py --data /tmp/timelines-20 --tries <id> --machine <box>`. Results append to `rows/results.csv`.
4. Go a level or two deeper on what looks promising (a second row `t1956-address-2` etc.), and record the roads in modules/forks (`fork:timelines-<try id>`).
5. Fair play: report load time beside query time; a try that needs a prepared surface says so in `idea`; no try may skip the held or proposed rows the incumbent SQL handles.

Nothing here replaces SQLite or DuckDB on master without Will's go.

## NYC 311 snapshots

Run from this directory with Python, NumPy, DuckDB and curl. Use a fresh output directory.
For a smaller test add `--limit 1000000` to fetch one million records per source.
Set the observed day to the date of capture. The examples use the December 21 run.

```sh
python fetch_311.py raw311
python make_nyc_311.py --observed 2026-12-21 --out coded311 raw311/76ig-c548.csv raw311/erm2-nwe9.csv
python bench.py --dataset nyc-311 --data coded311 --machine BEAST --reps 3
python test_nyc_311.py
```

The two official resources cover 2010–2019 and 2020 onward. Save the fetch receipts with the
run. Counts can change on refresh. The manifest reconciles input rows to accepted rows plus
held rows. Inspect held.parquet for the original projected fields, file and first reason.
No source records belong in git. Duplicate keys are all held. No winner is guessed.

S1 counts requests open at the end of each local calendar day from the first accepted
creation through observation, using half-open intervals. This cannot reveal reopenings.
S2 returns the source status per accepted key on the observation day only. S3 folds
case and whitespace through a mapping table. The DuckDB file keeps the original dictionaries.
The raw integer files follow the manifest column order, with signed 64-bit request keys
and signed 32-bit IDs and epoch days. Missing closure is the day after observation.

Each worker reports peak process memory including imports, result conversion and validation.
SQL connections open at load time and read on demand. The array variant loads just the
columns needed before timing. Timings include ordered result consumption and hashing, which
costs more for SQL tuples than NumPy blocks. Compare end-to-end costs before drawing engine
conclusions. The results scale is the input row count. Use `--tries` without IDs to omit
the array implementation, or `--incumbents duckdb` to skip SQLite.
