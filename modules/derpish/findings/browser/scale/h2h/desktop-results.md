# Tableau and Power BI on BEAST: timings

2026-12-19, for [plan.md](plan.md). Studio, and the zoom by clicking in all three,
are in [studio-results.md](studio-results.md).

With 1 million patients, both tools change views in under half a second on most views. Tableau was quicker on repeat
views and on the month slider. Power BI needed about 3 minutes to load first, and draws only a sample of the patients in
the one-county view.

## Click to picture, in milliseconds

"First" is one showing after the file was opened. "Repeat" is the mean of two later showings.

| view | Tableau 250k first | Tableau 1M first | Tableau 1M repeat | Power BI 250k first | Power BI 1M first | Power BI 1M repeat |
|---|---|---|---|---|---|---|
| Q1 county by month | 386 | 504 | 68 | 1021 | 1088 | 395 |
| Q2 loss ratio by month | 308 | 477 | 59 | 235 | 237 | 202 |
| Q3 share of patients with a claim | 245 | 673 | 56 | 505 | 2906 | 328\*\* |
| Q4 books less feeds | 304 | 293 | 62 | 154 | 174 | 174 |
| Q5 duals and heart failure | 225 | 317 | 61 | 387 | 404 | 204 |
| Q6 cash out over incurred | 240 | 408 | 59 | 419 | 438 | 386 |
| Z0 every patient | 244 | 315 | 69 | 387 | 388 | 379 |
| Z1 one county | 239 | 306 | 68 | 255 | 286 | 230 |
| Z2 one cohort | 337 | 438 | 79 | 420 | 470 | 380 |
| Z3 one patient | 79\* | 85\* | 80 | 220 | 224 | 233 |

\* Z3 is the page Tableau opened on, so it had already been drawn.

\*\* This small table is under the 0.35% rule below (which reads 65 ms), so this is the time until everything was still.

| step | Tableau | Power BI |
|---|---|---|
| Month slider, 1M, 18 moves, after letting go: median (range) | 153 ms (115-212) | 518 ms (469-553) |
| Open the file, 1M | about 7 s, data ready | about 8 s, no data yet |
| Load the data, 1M | none (extract already built) | about 3 min 6 s |
| Load the data, 250k | none | about 48 s |
| Peak memory of the data engine, 1M | not measured | about 5.4 GB |

## What each tool draws

- **Z1, one county.** Tableau draws all 12,669 patients. Power BI's own query asks for a sample of 3,500 points
  (`SAMPLECARTESIANPOINTSBYCOVER(3500, ...)`), so its time covers fewer marks.
- **Z0, every patient.** Tableau fits the whole grid on the page. Power BI's matrix shows about 32 counties by 19 months
  and scrolls, so it also draws fewer cells at a time.
- **Z0 cell count.** Tableau shows 5,532 cells and `truth.json` has 5,400. The other 132 are claims with no enrolment span
  that day or no patient. The views keep them visible; the key leaves them out.

## Were the answers right?

- `desktop_shape.py` checks Q1-Q6 from the prepared tables against `truth.json`: no group differs at either size.
- Read off the screen at 1M and matching the key: Tableau Z1 (12,669 patients, 326,111 months) and Z2 (47,863 cells,
  89,312,927.49); Power BI Z3 claims (101,836.66) and Q3 for 2022. The other views were not compared number by number.

## Help both tools were given

Both use `wide`, a table we prepare first (patient by month, 30.8 million rows at 1M). At 1M it takes 64 s to build,
then 12 s to write as Parquet for Power BI or 22 s as a Tableau extract (1.9 GB).

## Power BI's first load failed, both times

At both sizes the first "Refresh now" stopped with "A cyclic reference was encountered during evaluation". A second try
with nothing changed worked. The cause is unknown and may be in our generated project. The load times are for the second try.

## How it was timed

`watch_screen.py` watches the chart area and times from the mouse press to the last change of at least 0.35% of it. Smaller
changes, such as Power BI's fading scroll bars, are in `all_still_ms`. That rule was chosen after seeing the data, and it
favours Power BI: without it, several of its views read about 1 second later. It leaves Tableau's times unchanged.

- Slider moves 1 and 10 are left out for both tools, because our own screenshots repainted the screen then.
- In `tableau-200-warm.csv`, use clicks 1-20. Later ones are slider moves from the next run.
- Raw changes are in `runs/desktop-beast/*.json`; `watch_screen.py rescore` applies a different rule.
- Tableau's own recording gives 0.34 s for its slowest query. Power BI's Performance Analyzer, on repeat views, showed
  62-173 ms a visual. It was read off the screen, not exported.

## Not done

- Five runs a step: there is one first showing and two repeats.
- Click-through zoom here: views were changed by tab, with fixed filters. It was done later, in [studio-results.md](studio-results.md).
- Repeat views and the slider at 250k, and anything at 5 million patients.
- The second agent's check for a better build of either file.
- A controlled cold start: Windows' file cache was not cleared, and 1M ran before 250k.

60 fps recordings of both tools at 1M are on BEAST only, because they also show other windows.

## Run it again

`desktop_shape.py` prepares the data and `desktop_build.py` writes both files from `desktop_views.csv` and
`desktop_measures.csv`. The written files hold local paths, so they are not committed.