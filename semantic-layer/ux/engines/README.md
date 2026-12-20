# The engine room: Studio and Enterprise on the fast engines

One shared piece that lets Studio's suite and the Tableau and Power BI plugins (Enterprise) use the new speed work:
WebAssembly (from the million-row fork, PR 539, and the wrecking-ball page, PR 633), GPU dots (PR 653) and bit planes
(PR 541). It finds out what the device and the host can do, **defaults to the best engine**, checks a fast answer
against the original engine the first time, and **falls back with a reason** whenever anything is refused or fails.

**GPU first** (our human, 2026-12-20): with a video card the GPU draws by default, even when it is a software one, and
the CPU picture is only the safety net when a GPU path fails.

## What answers each job

| Job | Engines, best first (rows/engines.csv) | Always-there fallback |
|---|---|---|
| Adding up (every bar, line, table, total) | WebAssembly SIMD, plain WebAssembly, typed-array columns | Studio's row engine, the reference |
| Drawing dots past 3,000 | WebGPU, WebGL 2, canvas density | one SVG mark per dot (below the threshold, each keeps its own menu) |
| Bit planes | WebAssembly SIMD, plain WebAssembly | JavaScript words |

Everything that decides is a row: `rows/caps.csv` (each probe and why it matters), `rows/engines.csv` (job, engine,
rank, needs, size where it pays, where it came from), `rows/tiers.csv` (how many rows a device carries: 250k, 1M, 4M),
`rows/policy.csv` (check on first use, race size, keep a pick, `svg_marks_kept`), `rows/jobs.csv` and `rows/looks.csv`
(the panel's words and its two forms). `engines.c` holds only the inner loops; `engines.js` the probes and glue.

## How it stays exact

- Sums run per group **in row order**, the order the row engine adds in, so both give the same doubles to the last bit.
  SIMD is used only where order can't change an answer (planes, counts).
- Keys become small numbers by `String(v)`, null and undefined as `''`, exactly the row engine's text key.
- The first time a fast engine answers on a dataset, the row engine answers too and **every group is compared**. A
  difference holds that engine for the session, says why, and the row engine's answer is the one shown.
- Lanes are spot-checked against the rows on every use (an edit in place rebuilds them); a real `NaN`, rows that aren't
  objects or keys whose product won't fit decline, and the row engine answers.

## In Studio (semantic-layer/ux/suite)

- `agg()` groups through the engines; `enginehost.js` draws big scatters as **one picture** (GPU, else density) with a
  hit layer that names the nearest dot and opens the same mark menu; the caption says how many dots, which engine and how long.
- **Look › Engines…** opens the panel in the Detail tab: the device as chips, each job's engine and why, a switch per job
  (Auto first), a **Race** on this data (every engine checked against the row engine; the fastest that matched becomes
  Auto) and the last answers. Desk shows a calm list; Arcade shows a gauge per job (times faster than the row engine).
  A small chip in the view's corner pulses when a fast engine answers and opens the same panel.
- Your own file reads up to the device tier (a million rows on a laptop; `own_rows_max` stays the floor).
- On a big dataset the Views tab's thumbnails draw after the view, one a frame, and are kept (`thumbs_later_rows`).

## In Enterprise (modules/bi-plugin)

Both plugins draw with Studio's viz kit (`semantic-layer/ux/viz/viz.js`), which now sends a scatter past the threshold
through the engines: every point in one picture, and the first `svg_marks_kept` (1,500) keep their own tooltip and the
click that filters the host. The build copies the engine room into both plugins; a chip in the corner opens the panel on
the right, so a person can see what Tableau's or Power BI's embedded browser allows. The Power BI package passes
`pbiviz` lint and the certification audit (no external requests).

## Measured (headless Chrome, 4-core container, SwiftShader GPU; runs/)

| | Row engine | Chosen engine |
|---|---|---|
| Add up a 1M-row file by region × kind | 149 ms | 5.9 ms (WebAssembly SIMD) |
| Same in node, 1M rows, three groupings | 107-171 ms | 4.5-5.6 ms |
| Repaint of a view on a 1M-row file | ~10 s before (SVG dots and thumbnails) | ~0.3-0.4 s |

The repaint gain is mostly the big-dot picture and the deferred thumbnails; the bar view's own drawing code (a filter
per bar) is now the largest cost. No real GPU has run this yet: BEAST and DERPY are next.

## Run

```
python build.py                    # rows + engines.c -> engines_data.js (needs clang with wasm32 and wasm-ld)
node test_engines.js [--bench N]   # every engine against the row engine, busters, choosing rules (70 checks)
python ../../../tools/mutate/run.py semantic-layer/ux/engines   # 12 deliberate breaks, all caught
node test_page.js --rows 100000    # suite in both looks, no WebAssembly / no SIMD / no GPU / GPU failure, viz kit + plugin
```
