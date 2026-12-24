# BEAST desktop replay

This is the input and answer set for cloud/354. No desktop timing was collected directly in
the Linux container. The blank timing and agreement cells in results.csv record
blocked attempts. The previous zoom benchmark uses other actions and cannot fill them.

## Build or reuse

Use the retained BEAST workspace under `.sandbox/bi-round` with folders
`g20`, `g100`, `g200` and `nyc-final`. Each has coded.duckdb and a bi directory
containing I1.json through I8.json, raw Parquet inputs and rolled.parquet.
The Gearwell late file is beside coded.duckdb. The NYC late file is under bi.
Keep late files outside any watched input folder until I8.

To rebuild in a fresh directory, use Python 3.11, DuckDB 2.0.1, NumPy and curl.
Run from modules/timelines, replacing D with the scratch directory path.

```sh
for s in 20 100 200; do python bi_data.py D/g$s $s; done
python fetch_311.py D/paired --limit 1000000
python make_nyc_311.py --observed 2026-12-22 --out D/nyc-final D/paired/76ig-c548.csv D/paired/erm2-nwe9.csv
for d in g20 g100 g200 nyc-final; do python bi_reference.py D/$d; done
python test_bi.py
```

Use the retained paired CSVs for exact replay. A later capture can change and
requires a fresh observed date and receipts. Compare output with rows/bi_reference.csv
before timing. Gearwell uses make.py's generator and CODED queries through claims,
without the unused payment tables, NumPy materialization or SQLite copy. The W4
reservoir sample runs on one thread. Keep the same files across tools.

## Matching the dashboard

Start each move from the unfiltered opening state. Time real input to settled pixels.
For Studio record the engines panel and adapter first. Require hardware WebGPU or
WebGL2 (use `--renderer "RTX 5060"` on BEAST when pinning the host GPU; DERPY runs
on its hardware AMD Radeon adapter). Use live facts for studio-live and the month by area
aggregates for studio-rolled, disclosing any detail fallback for drill or as-of.
The rolled columns are period, area, amount and extra, bound by name.

* I1 opens area bars, monthly trend, top ten areas and total. Sort ties by ascending
  area ID. Record first tile and all tiles separately. Gearwell uses W1 net paid
  cents including voids and county -1. NYC uses counts by agency ID and opening
  YYYYMM. Exclude requests with request % 100 = 0 until I8, even when connecting
  directly to the complete requests table.
* I2 selects the highest ranked known area. I3 highlights the same mark while
  keeping all totals in view. Compare numerator and denominator separately.
* I4 drills the highest total month to epoch days and returns. I6 hovers the
  selected area for the monthly sparkline and its total.
* I5 uses ratio of totals in cents per member-month rounded to six decimals,
  or total elapsed calendar days through closure or observation for NYC.
* I7 traverses the five dated frames in I7.json. Gearwell uses W2 winners plus
  held county spans across five distinct calendar months (`19403, 19431, 19462,
  19492, 19523`, Feb-Jun 15, 2023; replacing the earlier 14-day grid that duplicated
  two frames). NYC shows reconstructed
  end-of-day open counts over five days ending on the busiest opening day.
  Show the snapshot hold total separately. Historical status is unknown.
* I8 appends the supplied late file once and checks all four tiles. NYC is an
  extra trial beyond the catalog, using a deterministic holdback of valid requests.
  Restore the baseline before every repetition.

## Record

Use five runs per move and engine. Keep the capture and raw evidence. Each capture
is a JSON object with at (ISO timestamp), machine, dataset, scale, move, engine,
source (screen capture or named app log with evidence path), and runs. Each run
has ms, first_ms for I1, and answer in the exact structure of the move JSON,
transcribed from observed marks or exports. For I7 use median frame latency per
traverse. Never populate observed values from the reference. Run
`python bi_score.py capture.json D/g20/bi` to print one results.csv row.
Check mismatch run numbers even when the median is inside budget. Record Hyper
build and Power BI refresh separately from I8. Preserve blocked reasons.
Do not sign in or install drivers. Keep all legs on the same draft branch.

The paired CSV SHA-256 digests for the December 22 capture are

- 76ig-c548.csv `6c04272f365466b1ec685283fd0f267ac1ff7c9cfc75faf1524783bcf2aede09`
- erm2-nwe9.csv `df7e2d853b504c1dcecfe7ab63b7915172425bef88fef945336a8ae1d9c0295d`

The answer_json column carries all expected marks for independent review.

## Step 2 desktop evidence

From modules/timelines, run `python bi_studio_score.py D/captures` to replay the
BEAST Studio rows with the Python standard library. D is the BEAST workspace
directory .sandbox/bi-round. Each evidence path is relative to D. Preserve the
raw page logs there. Compare capture hashes before importing another run.
Rows marked BEAST-container describe local availability only. An independent
desktop session on the same machine can supply measurements for those gaps.

The desktop harness uses Edge and WebGL2 for charts. WebGPU is an adapter
probe. Timing ends on the second animation frame after drawing. The live
bridge queries facts, while the rolled page uses its month-by-area aggregate
and asks the bridge for daily drill, historical frames and the late delta.
The dashboard is a four-tile benchmark. Results do not establish performance
for larger sheet counts or the general Studio authoring interface. Slider
times use the median of five frame times within each of five traversals.
Five matching answers and a missed time budget can coexist. Extract creation,
query execution and rendered interactions are separate measurements.

### Desktop results on BEAST, December 22

Median milliseconds over five repetitions per interaction; every run's answer matched the
DuckDB reference. Studio rows include drawing (input to the second animation frame after the
draw, so about 33 ms is the floor at 60 Hz). The `-engine` rows are **engine time without
render**: Tableau's Hyper engine and Power BI Desktop's own engine, driven without clicks because
the desktop clicks need screen control on BEAST (P55). Bold marks an unusable median (over 10x
the budget, over 30 s, or a wrong answer); `—` is a move that never ran (the import failed, or BEAST could not build the rung).

The first BEAST Studio set overlapped Hyper container builds and ran 40–80% slow; it was
replaced by a quiet-machine rerun with the same harness (contended captures kept as
`captures-contended/`). BEAST's first Hyper extract-build timing wrote the extract into a Windows
folder mounted in the container and so timed Docker's file sharing; `hyper_build.py` now writes
it on the container's own disk.

| Scale | Engine | Open | Filter | Highlight | Drill | Swap | Tooltip | Slider | Refresh | In budget | Unusable |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gearwell 20 | studio-live | 512.2 | 147.2 | 180.8 | 46.7 | 347.4 | 148.2 | 33.3 | 356.4 | 6 | 0 |
| Gearwell 20 | studio-rolled | 189.4 | 30.2 | 30.5 | 46.5 | 30.4 | 30.4 | 33.3 | 81.2 | 8 | 0 |
| Gearwell 20 | tableau-hyper-engine | 104.8 | 107.8 | 110.8 | 1.4 | 109.1 | 110.3 | 4.9 | 116.9 | 7 | 0 |
| Gearwell 20 | tableau-hyper-agg-engine | 3.0 | 3.0 | 2.8 | 1.2 | 3.0 | 2.7 | 4.3 | 19.3 | 8 | 0 |
| Gearwell 20 | pbi-import-engine | 37.3 | 24.1 | 22.3 | 5.2 | 35.0 | 21.1 | 127.8 | 9562.0 | 6 | 0 |
| Gearwell 100 | studio-live | 1523.4 | 463.8 | 747.6 | 96.2 | 1464.6 | 463.9 | 49.9 | 1448.4 | 3 | 0 |
| Gearwell 100 | studio-rolled | 195.1 | 29.9 | 30.2 | 95.9 | 30.0 | 30.5 | 49.9 | 181.5 | 8 | 0 |
| Gearwell 100 | tableau-hyper-engine | 404.6 | 431.8 | 445.5 | 2.0 | 439.1 | 404.1 | 8.7 | 445.2 | 5 | 0 |
| Gearwell 100 | tableau-hyper-agg-engine | 2.9 | 2.8 | 2.8 | 1.8 | 3.1 | 2.8 | 7.9 | 23.2 | 8 | 0 |
| Gearwell 100 | pbi-import-engine | — | — | — | — | — | — | — | — | 0 | not run |
| Gearwell 200 | studio-live | 2661.3 | 830.1 | 1247.5 | 130.2 | 2482.2 | 814.6 | 50.0 | 2485.9 | 2 | 0 |
| Gearwell 200 | studio-rolled | 189.3 | 30.3 | 30.2 | 130.1 | 30.6 | 30.4 | 50.0 | 284.1 | 8 | 0 |
| Gearwell 200 | tableau-hyper-engine | 888.7 | 887.2 | 819.7 | 2.6 | 825.0 | 811.3 | 12.1 | 841.8 | 4 | 0 |
| Gearwell 200 | tableau-hyper-agg-engine | 2.9 | 2.7 | 2.7 | 2.6 | 3.3 | 2.8 | 11.8 | 28.4 | 8 | 0 |
| Gearwell 200 | pbi-import-engine | — | — | — | — | — | — | — | — | 0 | not run |
| NYC 311 | studio-live | 271.3 | 80.0 | 80.4 | 63.0 | 113.8 | 80.7 | 33.3 | 98.3 | 8 | 0 |
| NYC 311 | studio-rolled | 190.1 | 30.3 | 30.3 | 63.2 | 30.3 | 30.9 | 33.3 | 31.8 | 8 | 0 |
| NYC 311 | tableau-hyper-engine | 14.2 | 8.4 | 8.5 | 1.6 | 14.2 | 8.0 | 1.2 | 16.6 | 8 | 0 |
| NYC 311 | tableau-hyper-agg-engine | 2.8 | 2.7 | 2.7 | 1.8 | 3.0 | 2.6 | 1.1 | 14.1 | 8 | 0 |
| NYC 311 | pbi-import-engine | 35.4 | 18.5 | 17.1 | 6.7 | 46.5 | 17.6 | 4.0 | 290.6 | 8 | 0 |

Build and refresh times:

- Gearwell 20 tableau-hyper extract-build: median 462 ms, best 436 ms
- Gearwell 100 tableau-hyper extract-build: median 1234 ms, best 1219 ms
- Gearwell 200 tableau-hyper extract-build: median 2110 ms, best 2051 ms
- NYC 311 tableau-hyper extract-build: median 218 ms, best 214 ms
- Gearwell 500 tableau-hyper extract-build: median 4956 ms, best 4956 ms
- Gearwell 500 tableau-hyper-agg-engine extract-build: median 5978 ms, best 5978 ms
- Gearwell 1000 tableau-hyper extract-build: median 8794 ms, best 8794 ms
- Gearwell 1000 tableau-hyper-agg-engine extract-build: median 10505 ms, best 10505 ms
- Gearwell 2000 tableau-hyper-agg-engine extract-build: median 22358 ms, best 22358 ms
- Gearwell 20 pbi-import-engine refresh: median 43698 ms, best 41872 ms (unloaded rerun, PR #979)
- Gearwell 100 pbi-import-engine refresh: failed (out of memory on BEAST: the memory watchdog stopped Power BI Desktop at 1.4 GB free RAM about 3 min into the first import (BEAST also serves a local m)
- Gearwell 200 pbi-import-engine refresh: failed (out of memory on BEAST: the memory watchdog stopped Power BI Desktop at 1.5 GB free RAM about 4 min into the first import (BEAST also serves a local m)
- NYC 311 pbi-import-engine refresh: median 13043 ms, best 12290 ms

Engine ids: `tableau-hyper-engine` recomputes the month-by-area roll from a row-grain extract on
every move; `tableau-hyper-agg-engine` stores the roll in the extract (an aggregated extract), so
it is the like-for-like competitor of `studio-rolled`; `pbi-import-engine` is Power BI Desktop
opened by file, refreshed as TMSL and queried as DAX over its local XMLA port.

### Ladder past 200 on BEAST

`bi_studio/ladder.py` generates each rung on the bench drive, runs every tool still standing,
judges the rung, deletes it and writes a P63 receipt. A tool leaves after two unusable rungs in
a row. Ladder rows say `ladder rung`: their agreement was checked on the rung against
`bi_reference.py`'s output before the rung was deleted, and each row carries the agreed answer's
digest for other boxes to compare.

| Scale | Engine | Open | Filter | Highlight | Drill | Swap | Tooltip | Slider | Refresh | In budget | Unusable |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gearwell 500 | studio-live | 7414.5 | 2649.7 | **4517.8** | 264.2 | **7103.7** | **2649.8** | 100.0 | 6954.4 | 1 | 3 |
| Gearwell 500 | studio-rolled | 187.9 | 31.0 | 31.0 | 264.0 | 30.6 | 31.1 | 83.5 | 750.8 | 7 | 0 |
| Gearwell 500 | tableau-hyper-engine | 2038.3 | 2019.0 | **2027.6** | 3.9 | 2080.4 | **2153.0** | 21.5 | 2276.4 | 2 | 2 |
| Gearwell 500 | tableau-hyper-agg-engine | 3.1 | 3.2 | 3.0 | 3.9 | 3.4 | 3.0 | 21.7 | 48.2 | 8 | 0 |
| Gearwell 1000 | studio-live | **14368.9** | **5235.3** | **9771.6** | 530.3 | **14426.2** | **5302.3** | 149.9 | 14243.6 | 0 | 5 |
| Gearwell 1000 | studio-rolled | 199.5 | 30.2 | 30.4 | 529.7 | 30.5 | 30.9 | 150.0 | 1599.6 | 6 | 0 |
| Gearwell 1000 | tableau-hyper-engine | 4785.4 | **4725.6** | **4722.3** | 6.5 | 4775.4 | **4694.1** | 33.5 | 4996.9 | 2 | 3 |
| Gearwell 1000 | tableau-hyper-agg-engine | 3.1 | 3.1 | 3.0 | 7.3 | 5.2 | 4.1 | 35.8 | 79.4 | 8 | 0 |
| Gearwell 2000 | studio-rolled | 178.3 | 30.9 | 30.9 | 948.0 | 31.1 | 31.4 | 233.5 | 2952.7 | 5 | 0 |
| Gearwell 2000 | tableau-hyper-agg-engine | 2.8 | 2.8 | 2.8 | 9.9 | 3.3 | 2.9 | 54.4 | 177.2 | 7 | 0 |
| Gearwell 5000 | studio-rolled | — | — | — | — | — | — | — | — | 0 | not run |
| Gearwell 5000 | tableau-hyper-agg-engine | — | — | — | — | — | — | — | — | 0 | not run |

Gearwell 5000 was not run on BEAST: its generator reached 12.6 GB with BEAST's free memory at
1.5 GB and the pagefile pushing C: toward its floor, so it was stopped (rows say so). DERPY, with
more memory, measured Studio at 5000.

### Dashboard load on BEAST

`bi_studio/load.html` with `load_drive.py`: 4, 8 and 16 linked sheets in one WebGL2 canvas (each
sheet computes its own tiles, the way each sheet in a BI tool runs its own query) and a million
or more claim marks drawn as GPU points (filter, highlight and swap are shader uniforms, hover is
a grid lookup, nothing is sampled). Answers are checked against DuckDB computed by the driver.

| Load | Engine | Open | Filter | Highlight | Swap | Hover | Lit pixels |
|---|---|---:|---:|---:|---:|---:|---:|
| 200-sheets4 | studio-live | 7147.6 | 2366.4 | 1382.1 | **7353.3** | — |  |
| 200-sheets4 | studio-rolled | 65.8 | 29.3 | 30.5 | 29.7 | — |  |
| 200-sheets8 | studio-live | **13037.3** | **4267.9** | **2515.7** | **12958.7** | — |  |
| 200-sheets8 | studio-rolled | 58.8 | 30.8 | 30.4 | 30.9 | — |  |
| 200-sheets16 | studio-live | **26845.3** | **9272.1** | **4884.7** | **25685.6** | — |  |
| 200-sheets16 | studio-rolled | 60.0 | 30.8 | 31.1 | 31.1 | — |  |
| 200-sheets4-shared | studio-live | 4501.0 | 1414.6 | 1415.2 | 4400.9 | — |  |
| 200-sheets8-shared | studio-live | 4183.2 | 1332.2 | 1349.0 | 4168.0 | — |  |
| 200-sheets16-shared | studio-live | 4165.8 | 1431.9 | 1432.1 | 4201.3 | — |  |
| marks-1000000 | studio-rolled | 1342.4 | 31.6 | 31.6 | 31.6 | 31.3 | 148124 |
| marks-2000000 | studio-rolled | 1459.2 | 31.5 | 31.4 | 31.4 | 31.2 | 170611 |
| marks-5000000 | studio-rolled | 1751.7 | 31.6 | 31.6 | 31.1 | 31.1 | 207288 |
| marks-10000000 | studio-rolled | 2246.2 | 31.5 | 31.6 | 30.9 | 31.4 | 232785 |


### All eight moves clicked in the desktop apps on BEAST, December 23

The generated Tableau workbook (`bi_studio/tableau_ui.py`) and Power BI report
(`pbi_model.py`, `visuals='ui'`) now carry every move: a Top list that filters every tile (I2),
Area bars that highlight (I3), day-level Days that a Trend month filters (I4), a measure switch
(I5), a tooltip on Area (I6), an as-of day control with a Held tile and the AsOf table (I7), and an
in-app refresh after the late file lands (I8: Tableau's own extract of facts refreshed through Data
> Extract > Refresh; Power BI's Home > Refresh). `tableau_ui_moves.ps1` and `pbi_ui_moves.ps1`
drive them with mouse messages posted to the app's own window: the cursor never moves and no
permission card is raised. Tableau is timed from the post to its log's last `Finished rendering
sheet`; Power BI from the post until UI Automation shows the settled tiles. In the December 23
capture below, answers were checked via Windows OCR for Tableau's KPI and Held tiles, UI Automation
for Data Guide, tooltips, cards, bars and slicers, and Tableau's log for result sizes (see Pending
BEAST GUI / Engine Reruns below for the stricter F1/F3 verification checks added in the harnesses).
Median milliseconds of five; bold is unusable (over 10x the budget or over 30 s).

| Scale | Engine | Open | Filter | Highlight | Drill | Swap | Tooltip | Slider | Refresh | In budget | Unusable |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gearwell 20 | tableau-desktop-log | — | 589.7 | 82.3 | 515.9 | 596.4 | 72.0 | **526.1** | 5578.3 | 2 | 1 |
| Gearwell 20 | pbi-desktop-trace | — | 239.1 | 704.8 | 1257.1 | 408.8 | 710.8 | 331.7 | **45824.4** | 2 | 1 |
| Gearwell 100 | tableau-desktop-log | — | 569.7 | 80.8 | 499.3 | 593.0 | 71.6 | **541.0** | 18963.8 | 3 | 1 |
| Gearwell 100 | pbi-desktop-trace | — | 371.6 | 684.6 | 1488.3 | 456.0 | 565.4 | 314.4 | **255914.0** | 1 | 1 |

Note on `Open` (`I1`): the December 23 full-dashboard UI runs recorded single-open setup latency for Tableau g20 (`6.2 s` in `results.csv` notes) rather than a 5-rep `I1` row; earlier December 22 `I1`-only open rows (`tableau-desktop-log` `848.0 ms` and `pbi-desktop-trace` `6922.9 ms` at g20) remain in `results.csv`.

What differs from Studio's moves: Tableau's tooltip opens on a click, because a posted hover does
not raise it (it checks the real cursor); Power BI's tooltip is its own (area and value). Days in
Tableau keeps one empty-day bucket for the member-month rows. Power BI's refresh reloads every
table, not only the late one. In this December 23 capture a Power BI as-of step whose Held and
visible AsOf cells did not change was left out of that run's median (fixed on December 24, below).
Gearwell 100 ran from the bench drive.

Ladder: both apps are unusable at Gearwell 20 and again at 100, so both ladders stop at 100 (two
in a row). Tableau breaks on the as-of slider alone (0.53 s and 0.54 s a step against 50 ms; every
other move is inside 10x, the refresh 5.6 s and 19 s); Power BI on the refresh (46 s and 256 s).
Studio at the breaking rung, Gearwell 20: slider 33.3 ms and refresh 356.4 ms live, 81.2 ms rolled;
at 100: slider 49.9 ms, refresh 1448.4 ms live and 181.5 ms rolled. Power BI imported Gearwell 100
this time (256 s, 13.6 GB peak), where it ran out of memory twice before.

### C81 reruns on BEAST, December 24

The C81 audit fixes, rerun on BEAST from a fresh branch off master. Data, captures and every
temporary file lived on BEAST's data drive. Each leg's C: free space and pagefile size at its start
and end were recorded. Median of five, each run checked strictly against DuckDB; every row below
agrees 5/5. The 26 leg rows, with C: free space and pagefile size at each start and end and the
Power BI engine workspace size on C: (89 MB at the first leg, 139 MB at the last; the pagefile stayed
43340 MB), are in ows/beast-c81-legs.csv.

- **F1 (I7 reference):** the Gearwell I7 rows in `bi_reference.csv` for 20, 100 and 200 were
  regenerated with the five distinct-month days. 200 needed DuckDB 2.0.1, because its rung file is
  storage version 69; its other seven moves came out byte-identical.
- **I7 rerun, every step timed:** Tableau Desktop's as-of step is 541 ms at 20 and 540 ms at 100.
  That is still unusable against 50 ms. Power BI Desktop's is 348 ms and 332 ms, also over the
  50 ms budget but inside 10x. The Power BI harness now lays the five days across the slicer so all
  five are on screen, and checks every AsOf row in view at every step. Studio: 33.3 ms and 50.0 ms.
  Hyper engine: 4.7 ms and 7.9 ms. Power BI engine: 116 ms and 882 ms.
- **I8 like for like (a late append, not a full refresh):**

| Scale | Engine | Full refresh | Late append only | How |
|---|---|---:|---:|---|
| Gearwell 20 | tableau-desktop-log | 6.66 s | 3.48 s | Extract > Append Data from File, the late rows alone; to the rows-added box plus the redraw |
| Gearwell 100 | tableau-desktop-log | 19.9 s | 4.88 s | same |
| Gearwell 20 | pbi-desktop-trace | **23.2 s** | 2.93 s | Data pane > late > Refresh (only the late table reloads) |
| Gearwell 100 | pbi-desktop-trace | **119.6 s** | 4.41 s | same |
| Gearwell 20 | studio-live / studio-rolled | 396 ms / 52.9 ms | (Studio always lands only the delta) | late_delta(), no mm scan |
| Gearwell 100 | studio-live / studio-rolled | 1556 ms / 56.6 ms | | |
| Gearwell 2000 | studio-live / studio-rolled | **25.0 s** / 261 ms | | |
| Gearwell 2000 | tableau-hyper-engine / -agg-engine | 10.8 s / 205 ms | | |

  The late-append rows sit in `results.csv` as workload I8 with their own engine names
  (`tableau-desktop-log-late-append`, `pbi-desktop-trace-late-append`), next to the full-refresh
  rows. Studio-rolled's refresh at 2000 fell from 2953 ms on the December 22 ladder to 261 ms with
  the disk-landed late delta.
- **Power BI Desktop I4 and I5 (F2, F3):** 801 ms and 233 ms at 20; 750 ms and 245 ms at 100. The
  Top visual's broken filter is now Power BI's own TopN shape, and the Days header follows the C81
  rename. I4 ran without I3 in the same session: right after I3 its check failed, while on its own it
  passes 5/5 (the cause is not yet known).
- **Power BI engine with the F6 model (`pbi_engine.py`):** every move at 20, 100 and NYC 311 2M
  agrees. I4 is 4.9, 6.3 and 5.5 ms; I5 34.2, 40.5 and 28.3 ms. The import is 24.2 s at 20, 119.7 s
  at 100 (it ran out of memory there before; these rows replace the blocked ones) and 14.5 s on NYC.
- **Gearwell 2000 (Studio and Hyper):** built on the data drive with DuckDB 2.0.1, because 1.5.6
  ran out of memory at 6 GB and 10 GB. Scored against the rung's own `bi_reference.py` answers, as
  the ladder does: there is no recorded reference row at 2000, and the rows carry the answer digest.
  Studio-rolled I1/I7/I8 are 177, 250 and 261 ms; studio-live 25.0 s, 250 ms and 25.0 s. Hyper
  with the stored roll is inside budget on every move but I7 (54 ms against 50); the row-grain
  extract is about 10 s on every move that rescans claims.

Harness notes:
- Tableau's append needs the late file shaped like Tableau's own extract: schema `Extract`, table
  `Extract`, every column BIGINT. `tableau_desktop_extract.py` writes `{n}-ui-late.hyper` that way.
- The append move gives up after 15 minutes without the rows-added box and records what is on
  screen instead.
- Power BI Desktop does not close on WM_CLOSE while its promo dialog is up. Runs stop it by
  process id, and each run leaves its engine workspace (about 6 MB on C:).
- Power BI tracing was never turned on.

Not done this round:
- Power BI's engine leg once hung on its fourth refresh, behind "Something went wrong" dialogs. The
  rerun used one refresh per scale.
- The Hyper 2000 leg cost about 1.3 GB on C:. Docker's disk file is sparse and keeps copied files
  until it is trimmed, so the stop rule ended the legs there.