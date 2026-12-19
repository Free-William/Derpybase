# Wrecking Ball: a dashboard Tableau can't touch

Will (2026-12-19): flex our WebAssembly-and-C skills with a dashboard that has (1) a hybrid semantic layer (our tall
structure, a star and a node map, all in data) in a pop-out tab on the left, with built-in charts and lines as
connections; (2) a node map of conditions for any primary diagnosis on a claim, side by side with a patient journey,
where clicking a patient puts their details above the node map; (3) at least two more views on the same data, one
another hybrid; (4) an excessively large dataset with complete information, cached sensibly for each tab. Don't match
Tableau or Power BI: make it obviously the kind of dashboard that would wreck them.

All the data is **synthetic**: invented robots with real condition names, made in the browser tab from rows. See
[how we make synthetic data](../../../docs/33-how-we-make-synthetic-data.md). It ships with algorithm-buster lines
([rows/busters.csv](rows/busters.csv)), held at the gate and never counted.

## What it is

One HTML page (~300 KB) with a 46 KB WebAssembly engine inside it. `engine.c` is plain C with no libc and no
emscripten, compiled by `clang --target=wasm32`. Nothing is downloaded: the engine **makes** the data in the tab.
Each robot comes from a hash of its id and the seed, so any robot can be made again on its own (the tests do), and two
passes (count, then fill) allocate the columns exactly once.

| Scale (rows/scales.csv) | Robots | Claim lines | Made in (headless Chrome, 4-core container, CPU only) | Memory |
|---|---|---|---|---|
| default | 400,000 | 8.9 million | 3.5 s | 225 MB |
| | 1,000,000 | 22.3 million | 9.0 s | 550 MB |
| | 2,000,000 | 44.5 million | 15.4 s (node, same engine) | 1.1 GB |

Every claim line has every field: robot, day, three conditions, place, provider, paid, days in a stay, buster flags.

## The views

**Semantic layer (left, pops out; `L`).** One drawing from [rows/layer.csv](rows/layer.csv) and
[rows/layer_links.csv](rows/layer_links.csv): tall attribute rows at the top, the star (fact_claim and five dimensions)
in the middle, three graphs at the bottom. Every object draws its own data from one engine pass (bars, histograms, a
ten-year sparkline, the condition planes as stacked columns, mini networks). Lines show what feeds what; hovering an
object lights its lines and draws a line out to the view that uses it. Click a bar in dim_condition to make it the
primary diagnosis. "Who uses what" lists each tab's objects and cache.

**Map + journeys.** Left: the robot's card above a network of the conditions that robots with the chosen primary
diagnosis also carry (size = share, ring = *don't know* and *held* share, arrows = which condition came next), laid
out by a force simulation in C. Right: up to 40,000 robots as dots on the care map (Community, Ways in, ER, Hospital,
Lower care), clock from their first trip away from the clinic, drawn by the engine straight into RGBA memory the page
hands to `putImageData` with no copy (about 1 to 5 ms a frame). Click a dot (or focus it and press the arrows): the
robot's card goes above the map with its conditions (approved, proposed, held, don't know), its claims on a timeline,
its four bit planes bit by bit, and a trail through the care map; its conditions are ringed on the network.

**Every claim.** Every kept claim line of the store as a density map (age or calendar or time since joining, against
paid or days or age), coloured by place or condition group. Wheel to zoom (a 1-in-N preview while you move, then the
full pass), drag a box to get its lines, paid, an exact distinct-robot count, places, conditions, months and the held
lines those robots have, then **use those robots as the filter** everywhere.

**Referral web (the second hybrid).** Every provider in its county (hospitals and ERs on an inner ring, community care
outside); the busiest hubs open into a small chart of the conditions they treat. Lines are robots moving between
providers within the window (clinic-to-clinic hops left out); dashes run the way they moved. Big care is drawn to hub
cities ([rows/counties.csv](rows/counties.csv) hub, [rows/settings.csv](rows/settings.csv) regional). Years, window
and line count are controls; click a provider for its ten-year sparkline, conditions, where its robots went next and
came from.

## The bit-flag planes (PR 541) do the cohorts

Each robot's 40 conditions are four 64-bit planes: **yes, known, held, approved**, folded from its claims by
[rows/planes.csv](rows/planes.csv) (PR 541's derive rules: one claim proposes, two approve; a *no* is known after six
months in the plan and approved after twelve; a condition seen only on held lines is held). The engine keeps them both
member-major (the card) and flag-major (one bit per robot per condition, 64 robots to a word). The filter bar splits
robots four ways and shows them all: **yes, no, don't know, held**; any of them can drive the tabs, so *don't know*
is never quietly read as *no*. The combine step is Derpish's `both` and `not`: `build.py` writes them from
[modules/derpish/rows/lowering.csv](../../../modules/derpish/rows/lowering.csv) into `ops_gen.h`, and `engine.c`
never spells a formula. A filter on 400,000 robots takes about 0.1 to 0.2 ms; distinct counts are a popcount.

## Caches, per tab ([rows/tabs.csv](rows/tabs.csv))

The store lives once in the engine's memory and every tab reads it in place. On top of that: diagnosis maps per
(condition, filter, side) in memory (LRU 24) and IndexedDB; terrain images per (axes, window, colour, condition,
filter) in memory only (they are big); referral links per (years, window, filter) in memory and IndexedDB; the
layer's charts once per dataset. The ⚡ button shows each cache's size, hits, disk hits and last cost. Caches are
keyed by a hash of the rows and the engine, so a row change never serves a stale answer.

## Two looks ([rows/ux.csv](rows/ux.csv))

**Glass**: dark, translucent drawer that floats over the views with a slight 3-D swing and tucks away when you click
outside it; pill tabs; curved connection lines; dots coloured by place. **Workbench**: light paper grid, a docked layer
that pushes the views aside; square tabs with an underline; elbow connection lines; dots coloured by condition. Sound
is the shared feel layer (off until pressed, captions available). Reduced motion stops autoplay, gliding and the
swing. Gamer check: [rows/gamer.csv](rows/gamer.csv). Usability principles followed and bent: [rows/usability.csv](rows/usability.csv).
Forks weighed: [rows/forks.csv](rows/forks.csv).

## Measured (`runs/`)

Headless Chrome 158, 4-core cloud container, CPU only ([runs/chrome-container.json](runs/chrome-container.json)):

| | 400k robots, 8.9M lines | 1M robots, 22.3M lines |
|---|---|---|
| make the data | 3.5 s | 9.0 s |
| filter on the planes (two conditions, Kleene) | 0.2 ms | 0.9 ms |
| diagnosis map (cohort + its claims) | 9.7 ms | 27.8 ms |
| box on Every claim (lines, paid, exact distinct robots) | 111 ms | 403 ms |
| referral links (every claim, 1.3M-cell matrix) | 147 ms | 358 ms |
| full terrain pass | 245 ms | not timed |

A journey frame is 1 to 5 ms. Not measured yet: a real GPU (none here), BEAST or DERPY, phones.

## Build and test

```
python build.py                 # ops_gen.h from lowering.csv, engine.c -> out/engine.wasm, out/wreck.html
node test_engine.js 60000       # engine vs plain-JS references: planes, gate, 40 random filters, map, brush, links, busters (31 checks)
node test_page.js               # the page in Chromium: layer, three tabs, cache hit, four-way filter, both looks, reduced motion (23 checks)
```

Needs clang with the wasm32 target and wasm-ld (`apt install clang lld`), Node 22 and Playwright for the page test.
