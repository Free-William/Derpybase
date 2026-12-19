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
Lower care), drawn by the engine straight into RGBA memory the page hands to `putImageData` with no copy. It moves like
Patient Flows ([../journeys/dotflow.js](../journeys/dotflow.js)): every robot keeps a seat in its place, each place is a
bubble that grows and shrinks with its crowd, a move flies along a curve (over the top going right, underneath coming
back), holes close one at a time, and desire lines thicken with every trip so far. Two clocks
([rows/clock.csv](rows/clock.csv)): **calendar** (the default; all ten years, every robot on the same day, so winters
show) and **each robot's own** (a month before its first claim to three years after, log-stretched so the first days
get room).

**The character sheet.** Click a dot (or focus it and press the arrows): the robot's card goes above the map with a
portrait, its attributed doctor, its conditions and a timeline of every line. **Character sheet** (or `S`) opens it
down into seven sections from [rows/sheet.csv](rows/sheet.csv): six stats each placed among every robot and among the
cohort (one engine pass, [rows/sheet_stats.csv](rows/sheet_stats.csv)); every condition with its plane answer and dates;
paid by month for its whole time in the plan; stays grouped from its lines (ER → hospital → nursing, with the
hospital's name); the care team (attributed doctor with panel size, every doctor and facility seen); every claim line
with facility, doctor, specialty and why a held line was held; and robots like this one (XOR + popcount of the yes
plane over every robot). Glass shows sections as an accordion over the map; Workbench as tabs that push the map down.

**Providers and attribution.** Facilities come from [rows/facilities.csv](rows/facilities.csv) (hospitals, practices,
urgent care, EMS, nursing, rehab, home health, hospice; ER, stay, ICU and surgery share one named hospital), doctors and
specialties from [rows/specialties.csv](rows/specialties.csv), names from [rows/names.csv](rows/names.csv). The doctor on
a line is worked out from the line (no stored column): a robot keeps the same kind of doctor for the same condition
and mostly sees its usual one. Every robot is attributed by [rows/attribution.csv](rows/attribution.csv): plurality of
kept primary care visits in the last two years, then specialists, ties to the most recent.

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

Character sheet ([runs/chrome-sheet.json](runs/chrome-sheet.json)): the sheet opens in 25 ms (400k) and 35 ms (1M);
placing the robot among everyone (six stats for every robot) lands 0.2 s and 0.7 s later; robots-like-this scans every
robot in 5 ms and 12 ms; a doctor's panel in 1-2 ms. The journey holds 60 frames a second with 8,000 dots at both sizes.

How many robots fit ([runs/chrome-sheet.json](runs/chrome-sheet.json), same container): the page opens on 1M robots;
the picker goes to 7M robots, 152M claim lines, 3.8 GB, which is the ceiling: a WebAssembly memory stops at 4 GB, and
7.7M robots (167M lines) is the most the store holds with nothing left for the views. At 7M: made in 56 s, the plane
filter in 1 ms, the journey still at 60 frames a second with 20,000 dots, a sheet opens in 0.1 s and its rankings land
in 2 s, a full pass over every claim (Every claim) takes 2.6 s. Past that means keeping rolled answers instead of raw
lines (as PR 539's rolls-only tab does) or more than one memory.

Not measured yet: a real GPU (none here), BEAST or DERPY, phones.

## Build and test

```
python build.py                 # ops_gen.h from lowering.csv, engine.c -> out/engine.wasm, out/wreck.html
node test_engine.js 60000       # engine vs plain-JS references: planes, gate, 40 random filters, map, brush, links, busters, providers, attribution, sheet stats, twins, journey seats and trips on both clocks (43 checks)
node test_page.js               # the page in Chromium: layer, three tabs, cache hit, four-way filter, character sheet in both looks, calendar clock, both looks, reduced motion (37 checks)
node bench_page.js s400k s1m --out runs/chrome-sheet.json   # browser timings
```

Needs clang with the wasm32 target and wasm-ld (`apt install clang lld`), Node 22 and Playwright for the page test.
