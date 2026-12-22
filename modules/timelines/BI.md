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
WebGL2 on the RTX 5060. Use live facts for studio-live and the month by area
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
  held county spans every 14 days ending on day 19523. NYC shows reconstructed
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

Median milliseconds over five repetitions per interaction. The final column counts medians within the interaction budgets.

| Scale | Mode | Open | Filter | Highlight | Drill | Swap | Tooltip | Slider | Refresh | In budget |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gearwell 20 | live | 538.8 | 147.0 | 196.8 | 46.5 | 363.8 | 164.1 | 33.3 | 364.5 | 6 |
| Gearwell 20 | rolled | 188.9 | 30.3 | 30.4 | 46.5 | 29.4 | 30.5 | 33.4 | 96.7 | 8 |
| Gearwell 100 | live | 1909.9 | 529.1 | 1130.3 | 112.0 | 2180.9 | 764.2 | 66.6 | 1919.1 | 2 |
| Gearwell 100 | rolled | 267.6 | 28.2 | 29.0 | 127.4 | 28.8 | 29.1 | 66.7 | 297.3 | 7 |
| Gearwell 200 | live | 4719.2 | 1379.6 | 2180.7 | 194.5 | 4299.7 | 1430.2 | 83.3 | 4350.7 | 1 |
| Gearwell 200 | rolled | 207.9 | 30.0 | 30.3 | 195.2 | 29.3 | 29.2 | 83.3 | 514.7 | 7 |
| NYC 311 | live | 430.7 | 128.5 | 145.2 | 78.3 | 179.2 | 129.5 | 33.3 | 166.1 | 7 |
| NYC 311 | rolled | 205.4 | 29.9 | 29.3 | 77.5 | 28.5 | 29.2 | 33.4 | 37.0 | 8 |

All 320 observed answers matched. Rolled mode met 30 of 32 budgets and live
mode met 16. The two rolled misses were the date slider at Gearwell 100
and 200, where both modes need detail. A budget miss alone does not establish
unusability. Other workloads and larger rungs remain unmeasured here.
