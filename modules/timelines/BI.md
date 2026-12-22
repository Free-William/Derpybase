# BEAST desktop replay

This is the input and answer set for cloud/354. No desktop timing was observed in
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
