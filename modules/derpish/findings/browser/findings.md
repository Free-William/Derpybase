# A million bills, live in the tab: Derpish on WebAssembly in a browser

Fork `studio-wasm-million` (Will, 2026-12-18 21:10Z: "there's a lot to explore there", and 21:15Z: "explore and test it all with lots of trees"). Exploratory: **nothing here is wired into Studio**, and nothing will be until the Derpish translation layer is hardened.

## What was built

- `programs.csv` + `steps.csv`: six Derpish programs for one dashboard (paid on time, pay month, cost per member, on time or noted, what-if bill, is big). The two slider programs read a *scenario lane* (`raise`, `big line`) that the slider fills.
- `build.py`: lowers them with the metal ladder (`../metal/lower.py`, `to_lang.py`, the `c` rows of `backends.csv`), adds the `r_tally` pile row and `glue.c`, and builds one **8 KB** WebAssembly module (`clang --target=wasm32 -O3 -msimd128`). It writes a million invented bills as Derpish lanes (int32 values + known bits), with 13 busters (`busters.csv`) planted on purpose. The data is synthetic: [how we make synthetic data](../../../../docs/33-how-we-make-synthetic-data.md). It also writes the Derpish interpreter's own answers for the first 20,000 rows.
- `page.html`: the dashboard. A mark per bill (due day across, days to pay up), bills by month, on time / late / held, a what-if slider, a big-bill line, plus two held-rule tiles. Click, shift-click, brush and drag all cross-filter. Every tile names its source program (hover it to see the rule's steps).
- Two heavily varied interface takes from `ux.csv`: **A, Night cockpit** (dark, a right rail that folds away, range sliders, WebGL, pulse feedback) and **B, Paper garden** (light, floating cards that fold to chips, round knobs, canvas raster, ripple feedback). Sound is off until turned on; reduced motion is respected.
- On every load the tab **checks its own answers against the interpreter**, and says so in the first tile.
- `bench.js` drives the same handlers a person uses in headless Chrome; `results.py` writes `results.csv` from `runs/`.
- A private artifact copy with a **Run the speed test** button, so anyone can measure on their own machine and copy the numbers back.

## Results (headless Chrome 158, this container: CPU only, SwiftShader standing in for a GPU)

| rows | first paint | one rule re-run | cross-filter refresh, compute | brush filter | WebAssembly memory |
|---|---|---|---|---|---|
| 1M | 0.4-0.6 s | 3-4 ms | 20-30 ms | 14 ms | 70 MB |
| 4M | 0.9 s | 12-16 ms | ~110 ms | 53 ms | 281 MB |
| 10M | 2.1 s | 31 ms | ~280 ms | 133 ms | 702 MB |

- **Correctness:** 120,000 checked answers (6 programs x 20,000 rows), **0 different**. 4,983 rows are held at a lane edge where the interpreter answers (fractions in cost per member, products past 32 bits); 424 are decided by "any of"'s own rule where today's interpreter gives up because its compare words raise on a missing day (PR 525 is the fix).
- **Compute is no longer the limit at 1M.** A rule runs at about 250-330M rows a second in the tab. The slowest rule is `month of` (16 ms/1M: scalar civil-date maths).
- **Tallies are now the largest compute cost** (20-30 ms of a refresh). The keyed tally (one `r_tally` pass with key = state, same row) took it from 30 to 24 ms; a single pass for every tile is the next step.
- **Drawing is the real limit, and this box can't say how much.** WebGL on SwiftShader (a CPU pretending to be a GPU) took 140-270 ms for 1M points; a canvas raster 50-80 ms; SVG only works to ~20k marks. Real-GPU numbers have to come from a person's machine (the artifact's button) or the boxes.
- **Memory sets the ceiling:** ~70 bytes a row with six programs' outputs. 32-bit WebAssembly caps a tab near 50M rows; a laptop's RAM bites sooner.
- **Getting the data in:** 7.8 MB gzipped per million rows. Fetch + inflate 120-150 ms on loopback, 16-30 ms into lanes. Over a 50 Mbit/s line the download alone is ~1.3 s.

## What it says about Derpish and its translation layer (for the hardening)

- **Words the page had to hand-write** (`glue.c`, and plane ops in the page): a picked-set plane, plane AND/OR, a dictionary for dense month keys, a state lane, a range-on-two-lanes filter. These are "the ones where", a dictionary word, and a range word.
- **No word for "a day plus some days"** ("days after"), so the grace-days rule became a money line. Worth a core word.
- **`divided by` holds fractions** (a quarter of cost-per-member rows): the open fork option `fraction-lane`.
- **The tab as a standing cross-target test** (k.2 in `trees.csv`) is cheap and catches drift wherever Derpish runs.

## Trees

`trees.csv` holds the exploration trees for Studio (s), Enterprise (e), the Mind Palace (m) and the kernel (k): 21 nodes, 11 walked here, with forecasts, finds and verdicts. Two worth naming:
- **e.1 row-level security in the tab: keep closed as security.** Rows in the browser are already on the person's machine; in-tab RLS is a view filter, never a boundary. The server must cut the extract (rights module); the tab may re-check.
- **m: the Mind Palace isn't speed-bound.** Every rows file in the repo outside datasets is ~172,000 rows: one pass is about a millisecond. The win is "all of it, live, in one view", not speed.

Unwalked branches are left for blind walks by the box agents, and a DERPY vs BEAST comparison (both AMD) of `bench.js`.

## Run it

```
cd modules/derpish/findings/browser
python build.py                 # site/: derpish.wasm, bills.bin(.gz), bills.wasm, expect.bin, manifest.json, index.html
node bench.js site runs-mine 1 4 10      # needs playwright and Chrome; TAKES=A, EXTRA="&tally=planes&draw=canvas"
python -m http.server -d site   # then open http://localhost:8000/?take=B
```

## Scale and a cross-source semantic layer

See [scale/findings.md](scale/findings.md): six sources up to a million robots (29M member-months, 37M claims), a
semantic layer as rows over the tall table plus star-style facts and the ledger, five strategies with one answer.
Five of six questions stay at 7-30 ms at a million robots; a browser tab holding only the rolls answers them in
7-19 ms (Q5 131 ms) in 265 MB.

## Games made of the dashboard (tree g)

Will, 2026-12-18 23:58Z: games that are mostly interactive data visualizations may be an easy win now. Quick try:
a **Play** button turns the bills dashboard into five timed rounds from `rounds.csv` (ask, metric, op, target,
tolerance, minimum share shown, hint). The board is the viz itself: a hot-cold meter fills as you get closer, a soft
note rises as it fills (the shared feel.js sound, off until you turn it on), and the tile pops on a win (no motion
with reduced motion). Rounds teach the data: where held bills hide, what a big-bill line does, where the on-time
seam sits. A scripted player won all five in both takes at 200k rows; times are kept per browser. Next branches are
rows in trees.csv (g.2 daily puzzle, g.3 versus, g.4 quests on the million-robot semantic layer).

## Box-agent rounds W1-W3 (2026-12-18, team Discussions/2026-12-18-browser-W*)

- **W1, real GPU (Antigravity on DERPY: Radeon 8060S through ANGLE D3D11, Chrome 159).** 120,000 of 120,000 checks
  right in every run. WebGL drawing: 5.8 ms at 1M, 10.8 ms at 4M, 19.1 ms at 10M, 24-92x faster than SwiftShader.
  **The bottleneck flips:** on a real GPU the CPU tallies are 52% of a 26 ms interaction at 1M and 71% of 183 ms at
  10M. Next: fuse the tile tallies into one pass (forecast: a 1M-row cross-filter under 16.6 ms, 60 fps). Take B's
  faint points on cream lose contrast in the late tail (to fix with the alpha floor per take). BEAST's Chromium only
  exposed SwiftShader, so its GPU run waits for a GPU-enabled worker.
- **W2.** Codex on DERPY (m.1): all 65,536 subsets match; bitmask decode 0.10 µs, cached list 0.018 µs. Antigravity
  (e.2/s.2): dbt-style tests over 1M bills in an 8 KB module, not_null at 16-19B rows/s, seven tests fused at 293M/s;
  it caught 4 bugs, including derpish.py treating None == None as true (sent to the Derpish thread).
- **W3, hostile read (Codex on BEAST): 5 discrepancies, all fixed here and now tested by `tile_check.js` inside
  `test_browser.py`.** (1) The big tile dropped 5,029 held rows silently: it now says how many it holds apart and why.
  (2) The notes tile counted any-of's own-rule answers as plain yes: they are now their own chip, and the chips add up
  to every bill shown. (3) The big-bill slider's native grid (from $10) and the rule's grid (from $0) differed: one
  grid now. (4) The sparklines sliced off the two extra piles while the totals included them: those piles are drawn,
  faint, after a gap. (5) Switching takes after moving a slider reported 201 false differences: rules whose slider
  moved are now listed as not rechecked instead. Also `bench.js` now works with a relative site path.
