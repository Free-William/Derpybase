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
(the panel's words and its two forms). `rows/share.csv` says what Studio does when it shares the video card with a local AI or a game:
per mode, the GPU capabilities it sets aside, the GPU it asks the browser for and whether marks get GPU light
([modules/gpu-share](../../../modules/gpu-share/README.md) picks the mode; `?card=MODE` or the panel's **Video card** switch sets it). `engines.c` holds only the inner loops; `engines.js` the probes and glue.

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

## Light on ordinary marks (rows/effects.csv)

Bars, lines, areas, bubbles and flows in the suite and in Studio's viz kit get GPU light: depth, a bevel, see-through
glaze, a glow, a spring swell on hover or focus, a rebound on click, and travelling trails on Arcade. One row per look
and kind of mark says how much of each (`rows/effects.csv`, 6 Desk rows and 6 Arcade rows); `build.py` refuses a row
outside its range. The SVG stays the chart: it keeps colour, text, focus, tooltips and clicks, and the light is a
layer above it that takes no pointer events.

The light never costs the data its meaning:

- text is cut out of it (`marks_label_pad` in `rows/policy.csv`), so a glow never sits on a label or a value;
- a mark keeps its own hue: the browser test composites the light over every mark the way the page does and refuses
  a hue shift over 12° or a loss of more than a third of its colour, and line joints may not glow brighter than the
  segments beside them;
- forced colours or "more contrast" in the system settings give the plain SVG, and so does a chart past
  `marks_max_items` or `marks_max_pixels`;
- reduced motion and Calm stop it at once: Arcade's light goes away, Desk's stays as still depth, and a hover or
  click shows focus without a spring;
- a chart off the screen or in a hidden tab does not animate, and a chart that changes size is lit again at its size.

One WebGL 2 context lights every chart on the page, and each chart gets a plain 2D canvas with its picture, so a
dashboard of many tiles never runs into the browser's limit of about 16 live contexts. If WebGL 2 is missing or the
context is lost, every chart goes back to plain SVG.

`suite/mark-lights.html` shows one chart in both looks side by side, with a Plain SVG switch and a Calm switch.

This came from the "GPU-first marks" team round (12-20): Gemini on DERPY built the rows, the shader and the motion
(PR 673, the only take run on a real GPU), Codex on BEAST (PR 666) and Codex on DERPY (PR 670) built the shared
context, the label cutouts, the contrast and size guards and the comparison page, and Claude folded them together and
added the colour and joint checks. The saved options are in `modules/forks` (fork:studio-gpu-marks).

## How a mark answers a touch (round 2)

Hover, press, release and focus are light first and motion second, all from more columns of the same rows
(`press_dip`, `rebound_kick`, `wake_decay`, `cursor_sheen`, `focus_ring`, `series_sympathy`, `neighbor_kick`,
`align_guide`, `pulse_stagger`). A mark leans toward the pointer, dips while pressed, rebounds where the press let go,
nudges its nearest neighbours, warms its own series and the legend entry, and shows a still focus frame for the
keyboard. Each mark has its own springs, stepped in 4 ms pieces so a slow software frame feels the same as a fast one.

The feel library's guards (`semantic-layer/ux/feel/library`) are rows here too, in `rows/guards.csv`, and `build.py`
refuses a row of `rows/effects.csv` that breaks one: no light faster than 3 Hz (G01), no sway near 0.2 Hz (G02), every
spring settles within 250 ms after a hover and after a release kick (G06), glow at most 0.6 and swell and dip
moderate (G09). The guards a row cannot break on its own live in the code: Calm keeps a still focus frame because
focus is a meaning (G05), and "reduce transparency" in the system settings removes the see-through glaze (G12).
Only the pointer that pressed can release; a cancelled press leaves nothing behind.

Contrast is measured on the page as people see it, light included (`test_contrast.js`): every text 4.5:1 against
what is behind it and every mark 3:1 against its card, lit, as plain SVG and in forced colours. It found, and the
synthesis fixed: bubbles drawn over the axis numbers (the plot now keeps the biggest bubble inside), faint flow
ribbons (`--flow-a` per look in `suite/rows/looks.csv`), area fills with no edge, Desk light that whitened lenses and
lines on a light card (Desk now deepens instead), and Desk's amber, darkened in `suite/rows/palettes.csv`.

This came from round 2 of the team round (12-20): Gemini on DERPY built the rows, the springs and the interactions
(PR 695, 436 checks on a real GPU); Codex on BEAST (PR 692) and Codex on DERPY (PR 693) built the input guards,
ported here as `test_mark_input.js`; Codex audits found the five guard failures; Codex on BEAST's PR 687 gave flow
labels a backdrop and forced colours their own ink; the ChatGPT family and Codex on DERPY measured the contrast gaps.
Claude folded them together. The saved options are in `modules/forks` (fork:studio-gpu-touch).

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
python ../../../tools/mutate/run.py semantic-layer/ux/engines   # 31 deliberate breaks, all caught
python test_guards.py               # each feel-library guard refuses a bad effects row
node test_page.js --rows 100000    # suite in both looks, no WebAssembly / no SIMD / no GPU / GPU failure, viz kit + plugin
node test_gpu_marks.js [--shot x.png]   # light on ordinary marks and touch: both looks, labels, colour, calm, 24 tiles (82 checks)
node test_mark_input.js            # focus over hover, foreign pointer, cancel, release point, keyboard, calm, glaze, stacked bubbles (32 checks)
node test_contrast.js [--report]   # measured contrast, lit / plain / forced colours, seams and crossings (78 checks)
```
