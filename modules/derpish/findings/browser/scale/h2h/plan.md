# Studio vs Tableau vs Power BI: the head-to-head plan

Will (12-19): "We want to test 'snappiness' with large datasets as well as the ability to handle excessively large ones
visually (filtering down from huge numbers of patients with claim histories down to smaller groups that contain all the
detail and back... so it carries the same sort of visual punch as a fractal zoom)." Runs on BEAST (Windows, Tableau
Desktop and Power BI Desktop installed) **after** the Hearth 4B / translator training there finishes, so the timings
don't fight the GPU and disk for the training job.

Nothing here has been timed against Tableau or Power BI yet. Every speed number in `../findings.md` compares our tricks
with our own slow path on DuckDB.

## The data (the same rows for all three)

`export_h2h.py SCALE OUT` writes one dataset three ways. The data is synthetic: robot-themed Gearwell patients with planted
awkward rows ([how we make synthetic data](../../../../../../docs/33-how-we-make-synthetic-data.md), busters in `../busters.csv`).

| scale | patients | member months | claims | capitation | Parquet | Tableau .hyper |
|---|---|---|---|---|---|---|
| 1 | 5,000 | 145k | 185k | 149k | 4 MB | 5 MB |
| 50 | 250,000 | 7.3M | 9.3M | 7.4M | ~190 MB (est.) | ~260 MB (est.) |
| 200 | 1,000,000 | 29.2M | 37.1M | 29.7M | 771 MB | 1.04 GB |
| 1000 (stretch) | 5,000,000 | ~146M | ~185M | ~149M | ~3.9 GB (est.) | ~5.2 GB (est.) |

Tables: robots, tall (attribute spans with approval and holds), mm, claims, cap, payments, ledger, snap.
`snap` (one row per patient and month with that month's attributes) is handed to Tableau and Power BI as **help**: without
it, both would need an as-of join they can't express cheaply, and we want to time their best case, not a trap.
`truth.json` holds the answers (Q1-Q6 and every zoom level) so all three tools are checked against the same key.

- Studio: DuckDB file + `server.py` + `zoom.html` (this folder).
- Tableau: `derpy-h2h.hyper` (built with Tableau's own Hyper API; Tableau has no native Parquet connector).
- Power BI: the Parquet files through Power Query's Parquet connector, Import mode.

## What gets timed

1. **Cold load.** Open the file to first view drawn. Tableau: open the .hyper. Power BI: Import refresh. Studio: `server.py`
   start + first paint.
2. **The six layer questions (Q1-Q6, `../layer/questions.csv`)** as one view each, including the cross-source and
   finance ones (blending claims with the ledger, money over months, distinct patients with a claim).
3. **Slider drag.** 20 moves of a month-range filter on the Q1 view; median and p95 time per move.
4. **The fractal zoom (`zoom.csv`)**, the part Will asked for:
   - Z0 every patient: a county × month heat grid (5,400 cells from 29M member months).
   - Z1 one county (C17): one mark per patient (12,669 marks).
   - Z2 a cohort inside it (duals with heart failure): patient × month cells (1,887 patients, 47,863 cells).
   - Z3 one patient: every claim, void and replacement, attribute span, capitation row and check.
   - Z4 back out to Z0 through the breadcrumbs, with the path still marked.
   Each step: click to the new picture fully drawn, run 5 times, cold first then warm.

## How each tool is timed

- **Tableau**: Help > Settings and Performance > Start Performance Recording, run the steps, Stop. It records query
  execution, compiling, layout and blending per event ([Tableau help](https://help.tableau.com/current/pro/desktop/en-us/perf_record_create_desktop.htm)).
- **Power BI**: View > Performance Analyzer > Start recording, Refresh visuals, run the steps, Export (.json). It records
  DAX query, visual display and other per visual ([Microsoft Learn](https://learn.microsoft.com/en-us/power-bi/create-reports/performance-analyzer)).
- **Studio**: `zoom_bench.js` writes `__zoom.log` (database ms, fetch ms, click to painted ms) and checks every level
  against `truth.json`.
- **All three**: one 60 fps screen recording per tool (OBS) so click-to-pixel is measured the same way everywhere, since
  each tool's own recorder sees a different slice of the work. Frame-count from the click flash to the settled picture.

## Freeze one dataset per scale

The Codex review (team Discussions 2026-12-19-h2h-studio-review-codex-beast.md) found that `gen.py` numbered claims in no
fixed order, so a build on 1 thread and one on 2 threads had the same counts but different voids, totals and Z3 patient.
That is fixed (claims are numbered by patient, month and slot; `test_h2h.py` checks 1 and 4 threads agree), but any
timing taken before the fix used data that another export would not reproduce. So: export once per scale, keep that DB,
the Parquet, the .hyper and truth.json together, and check each tool's imported claims total (`truth.json` built_with)
and the Z3 patient before timing. `server.py` now builds any missing helper table instead of skipping all rolls when one
exists, and never serves a fold built from an older snap.

## Correctness first

A time only counts if the view shows the truth.json numbers: counts exact, money equal in whole cents. `zoom_bench.js`
checks every level, on the way in and on the way back, and that the trail is still marked. A wrong fast answer is a
finding, not a win.

## Fairness rules

- Same box (BEAST), same power plan, nothing else running, the training finished.
- Each tool gets its best native shape: Hyper extract for Tableau, Import mode for Power BI, our rolls and fold for Studio.
  Build times for each shape (extract, refresh, rolls) are reported alongside, not hidden.
- Tableau and Power BI views are built by a box agent who knows each tool, then checked by a second agent for an obviously
  better build (e.g. a Tableau context filter, a PBI aggregation table). If one exists, rebuild and rerun.
- Animation is reported both ways for Studio (full motion and reduced motion), because 0.6 s of every Studio step is a
  deliberate zoom animation the other tools don't have.
- Purpose test: we're gathering where our approach helps, not chasing wins. If Tableau or Power BI is faster somewhere,
  that's data for the next fork.

## What Studio does already (cloud container, 4 cores, no GPU, scale 200)

Click to painted, reduced motion, warm (full detail in `runs/zoom-cloud-container.csv`, both takes):

| step | rows drawn | database | click to painted |
|---|---|---|---|
| Z0 every patient | 5,400 cells | 21-34 ms | 200-213 ms |
| Z1 county C17 | 12,669 patients | 80-100 ms | 215-230 ms |
| Z2 duals with heart failure | 47,863 cells | 130-180 ms | 250-285 ms |
| Z3 one patient | 231 rows | 22-50 ms | 30-70 ms |

With the zoom animation on, every step is 690-910 ms. The first Z1 after the server starts took 5.6 s (cold file cache
reading the fold); the BEAST run must report cold and warm separately. All levels match `truth.json` in both takes.

## Steps for the box agents on BEAST (after training)

1. Pull PR 539's branch. In WSL or Windows Python 3.11+: `pip install duckdb tableauhyperapi`.
2. `python export_h2h.py <out> 200` (and `50`). It builds `scale-200.duckdb` in the temp folder if missing (set
   `H2H_DB_DIR` to a fast disk), then writes the Parquet, the .hyper and truth.json under `<out>/200`.
3. Studio: `python server.py <db> 8539`, then `node zoom_bench.js http://127.0.0.1:8539/ <out>/200/truth.json run.json A`
   (and `B`, and with `CALM=1`), using real Chrome with the GPU, not SwiftShader.
4. Tableau: open the .hyper, build Q1-Q6 and Z0-Z3 (Z0 grid, Z1 patient scatter with a county action filter, Z2
   patient × month with a cohort filter, Z3 a patient detail dashboard), record performance, screen-record.
5. Power BI: Get data > Parquet, Import, same views with drill-through for the zoom, Performance Analyzer, screen-record.
6. Write `Discussions/2026-12-xx-h2h-<tool>-beast.md` with the timings, the recording, and any answer that didn't match.
7. Repeat at scale 50 (and 1000 if the first two finish) to see where each tool stops feeling snappy.
