# How far DuckDB and our in-memory tricks stretch (fork studio-scale-layer)

Will, 2026-12-18 23:04Z: run bigger checks; see how much data the visualizations can involve and still move snappily
under different memory and hardware; how far DuckDB plus our in-memory tricks go; a complex semantic layer over the
hybrid Derpy tall table and star-style tables, working across them with tricks that would hurt Tableau (blending, math
across sources, member-month (MM) with non-MM tables, finance).

All data is synthetic, robot-themed like Gearwell, with algorithm busters (busters.csv). How we make it:
[docs/33-how-we-make-synthetic-data.md](../../../../../docs/33-how-we-make-synthetic-data.md).

## What was built (rows first)

| Piece | What it is |
|---|---|
| `gen.py` | Six sources in DuckDB SQL, hash-seeded so a scale is the same on any machine. Scale 1 = 5,000 robots over 60 months; scale 200 = 1,000,000 robots, 29.2M member-months, 37.1M claims, 29.7M capitation rows, 37.1M checks (1.2 GB DuckDB file, built in 31 s on 4 cores). `statements()` gives the same SQL to a browser tab. |
| `layer/sources.csv` | `mm` (834 roster, MM grain), `claims` (events with service and paid days, voids), `cap` (820 capitation, paid a month later, retro takebacks), `payments` (checks with a claim id but no robot), `ledger` (account x period, no robot at all), `tall` (the hybrid Derpy table: county, dual, packed chronic flags as time-valid rows with approval and holds). |
| `layer/measures.csv`, `dims.csv`, `joins.csv`, `questions.csv`, `rolls.csv` | The semantic layer as rows. Each measure names its source, aggregate, anchor date, whether it's additive, and its fold expression. Each question names dims and formulas (several formulas = several ratios side by side). |
| `layer.py` | Compiles a question to SQL: each measure aggregated in its own source at its own anchor (drill-across), robot attributes taken **as of that measure's own anchor day** from the tall table, pieces full-outer-joined on the dims. A dim a source can't reach is **refused with the reason** (ledger by county), never faked. |
| `bench.py`, `summary.py` | Rows x memory limit x threads x strategy -> `results.csv`, `summary.csv` (snappy budget), `slowest.csv`. `--profile` names the machine. |
| `wasm.html`, `wasm_bench.js`, `export.py` | The same compiled SQL inside a browser tab on DuckDB-WASM 1.29; data generated in the tab (default), loaded from CSV, or only the rolls (`?source=rolls`). Every strategy is checked against the slow path in the tab. |
| `test_scale.py` | Scale 1: 21 strategy answers match asof; 3 refusals carry reasons; busters show as held, not dropped. |

## The six questions (Tableau's pain in the last column of questions.csv)

| Q | Asks | Why it hurts in Tableau |
|---|---|---|
| Q1 | PMPM by county and month | County lives in neither fact: it's a time-valid attribute in a third, tall table. A blend links on fields by value; an as-of join needs a prepared extract. |
| Q2 | Medical loss ratio by month, accrual and cash side by side | Two facts, each on its own date (service vs paid, coverage vs received) on one axis. |
| Q3 | Share of enrolled robots with a claim, by rate cell and year | COUNTD from a secondary source is refused unless the linking field is in the view ([Troubleshoot Data Blending](https://help.tableau.com/current/pro/desktop/en-us/multipleconnections_troubleshooting.htm)); rate cell lives only on the roster. |
| Q4 | Books vs feeds by month (ledger minus capitation earned, ledger minus claims) | Math across sources whose only shared key is a period. The ledger can't be split by any robot attribute, and the layer says so. |
| Q5 | PMPM for duals with heart failure | Tableau's operators have no bitwise ones (`^` is power), so a bit test on packed flags takes DIV and % or RAWSQL ([Writing Calculations](https://help.tableau.com/current/pro/desktop/en-us/functions_operators.htm)); the flags are also time-valid rows, not a column. |
| Q6 | Cash out vs incurred by county | Three hops (check -> claim -> robot -> county as of the day) from a source with no robot key; checks with no claim id stay **held**. In multi-fact models, row-level calcs can't span base-table trees and stitching needs a shared dimension in the view ([multiple base tables](https://help.tableau.com/current/pro/desktop/en-us/datasource_mfr_multiple_base_tables.htm)). |

## Five strategies, one answer

| Strategy | How | Verdict |
|---|---|---|
| asof | Range join to the tall table inside every query | The reference. Always current, no build. 0.4-3.7 s at 1M robots on 4 cores. |
| snapshot | Member-month attribute table built once | Slower than asof (strings at robot grain); ENUM packing only bought 15%. Saved. |
| folded | Claims folded to robot x service month beside the attributes | Handles distinct counts (Q3) because it keeps robots; 5x faster than asof. |
| **rolled** | Every additive measure summed once per roll in `rolls.csv` (place: month, county, dual, rate cell, category/account; health: month, dual, chronic bits, rate cell) | The big win: 3.84M roll rows stand in for ~130M source rows at 1M robots. Non-additive measures can't roll up; the layer says so and falls back. |
| **best** | Rolls when every measure is additive; fold when a distinct count needs robots | Chosen. Same answers as asof everywhere it was run. |

Every run compared every strategy to asof: **0 differences** natively (scales 1, 10, 50, 200; 1-12 GB; 1 and 4
threads) and in the tab (scales 1, 10; rolls-only at 200 checked by column sums against the native asof answer).

## How much stays snappy (cloud container: 4 cores, 15 GB, no GPU)

Warm milliseconds for the `best` strategy, 4 threads (1 thread in brackets), memory limit 2 GB at scale 200, 1 GB below:

| Scale | Robots | Member-months | Claims | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | asof, slowest |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 5k | 0.15M | 0.19M | 18 | 7 | 13 | 6 | 16 | 22 | 55 ms |
| 10 | 50k | 1.5M | 1.9M | 23 | 10 | 43 (105) | 9 | 19 (33) | 26 | 218 ms |
| 50 | 250k | 7.3M | 9.3M | 21 | 9 | 149 (642) | 8 | 21 (55) | 27 | 1.1 s |
| 200 | 1M | 29.2M | 37.1M | 30 | 11 | 585 (2,735) | 9 | 25 (77) | 26 | 3.9 s (14.6 s) |

- **Five of six cross-source questions stay at 7-30 ms all the way to a million robots**, from 1 GB to 12 GB and on
  one core or four. At scale 200 that is 40-150x faster than asof on four cores and 180-520x on one, with the same
  answer.
- The memory limit barely matters for `best` (1-2 GB and 12 GB within noise). The only native failure in 788 timed runs:
  the snapshot strategy on Q6 at scale 50 with 1 GB and one thread ran out of memory; asof and best did not.
- **The one that doesn't stay snappy is the distinct count** (Q3): 0.6 s on 4 cores at a million robots, 2.7 s on
  one. Distinct counts don't add up across rolls. That is exactly where Tableau blending refuses outright; we answer,
  but slower. Next trick to try: per-robot bit planes (the packed-flags and `sel_plane` work), one bit per robot
  per rate cell and year, so a distinct count becomes a popcount.
- Build costs, once per refresh at scale 200: snapshot 3.3 s, fold 12 s, rolls 38 s (4 threads).

## In a browser tab (DuckDB-WASM 1.29, one thread, headless Chrome)

| Mode | Scale | What reaches the tab | Load | DuckDB memory | best, warm | asof, slowest |
|---|---|---|---|---|---|---|
| generated in the tab | 1 | 22 KB of SQL | 0.5 s (+1.1 s rolls) | 119 MB | 6-18 ms | 81 ms |
| generated in the tab | 10 | 22 KB of SQL | 2.4 s (+10 s rolls) | 682 MB | 7-52 ms, Q3 156 ms | 773 ms |
| generated in the tab | 50 | 22 KB of SQL | 11 s | out of memory building the fold (3.0 of 3.1 GB) | - | - |
| **rolls only** | **200** | 194 MB of CSV (16 roll tables, 3.84M rows) | 4.1 s | **265 MB** | **7-19 ms; Q5 131 ms** | (not in the tab) |

- **A tab can work the semantic layer over a million robots** if it holds the rolls, not the rows: 265 MB, answers
  identical to the native slow path. Q3 needs robots, so it stays on the server (or on bit planes, above).
- Raw rows in a tab top out between scale 10 and 50 (1.5M-7M member-months): the 32-bit WASM heap is about 3 GB.
- Shipping the generator instead of the data works: 22 KB of SQL builds 1.5M member-months in 2.4 s. DuckDB-WASM's
  `hash()` differs from DuckDB 2.0's, so the tab's robots differ slightly from native ones; each side checks itself.
- DuckDB-WASM fetches its Parquet reader from extensions.duckdb.org at run time; CSV needs nothing. A page that ships
  Parquet must host the extension itself.
- The bills fork (findings.md one folder up) already draws 1M marks in the tab; rolls are what let those marks come
  from a million-robot layer instead of a million-row extract.

## Refusals and holds (said, not hidden)

- Ledger by county: refused, "ledger, which has no robot key and no path to one".
- Checks with no claim id: county `held: no robot`. County codes nobody can map: `held`. Proposed county moves:
  `not approved yet`. These show as their own values in every strategy.

## Open trees (rows in ../trees.csv)

- s.7 bit planes for distinct counts (Q3) - forecast: under 50 ms at a million robots.
- s.8 rolls chosen from the questions people actually ask (rows in `rolls.csv` today are hand-written).
- s.9 the same bench on DERPY and BEAST (`--profile derpy` / `--profile beast`), and `wasm_bench.js` in a real
  Chrome on each, with and without cross-origin isolation (DuckDB-WASM threads).
- s.10 roll refresh by month instead of from scratch (38 s at a million robots today).

## Correction (12-20): claim numbering depended on the thread count

`gen.py` gave claims a `row_number()` with no order, and voids and replacements are chosen by hashing that number. So two
builds of the same scale on different thread counts had the same row counts but different voids, totals and "patient with
the most claims" (found by Codex on BEAST). Speed results above are unaffected, and every strategy answer was checked
against `asof` on the same file, so those checks stand. Totals quoted from one build won't match a fresh build made
before this fix. Claims are now numbered by patient, month and slot, and `h2h/test_h2h.py` checks that 1 and 4 threads
build identical data.
