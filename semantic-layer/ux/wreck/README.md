# Wrecking Ball: a dashboard Tableau can't touch

Will (2026-12-19): flex our WebAssembly-and-C skills with a dashboard that has (1) a hybrid semantic layer (our tall
structure, a star and a node map, all in data) in a pop-out tab on the left, with built-in charts and lines as
connections; (2) a node map of conditions for any primary diagnosis on a claim, side by side with a patient journey,
where clicking a patient puts their details above the node map; (3) at least two more views on the same data, one
another hybrid; (4) an excessively large dataset with complete information, cached sensibly for each tab. Don't match
Tableau or Power BI: make it obviously the kind of dashboard that would wreck them.

All the data is **synthetic**: invented patients (robots: robot names and faces, so nobody mistakes them for people) with real condition names, made in the browser tab from rows. See
[how we make synthetic data](../../../docs/33-how-we-make-synthetic-data.md). It ships with algorithm-buster lines
([rows/busters.csv](rows/busters.csv)), held at the gate and never counted.

## What it is

One HTML page (~300 KB) with a compact WebAssembly engine inside it. `engine.c` is plain C with no libc and no
emscripten, compiled by `clang --target=wasm32`. Nothing is downloaded: the engine **makes** the data in the tab.
Each patient comes from a hash of its id and the seed, so any patient can be made again on its own (the tests do), and a
single pass fills pre-sized 65,536-claim chunked-SoA blocks (`u32 lo` + `u32 hi` + bit-exact `float32 paid`, 12 B/claim)
alongside a compact patient store (44 B/patient, deriving `F_k = F_y | (P_LONG & ~F_h)` on the fly with WASM SIMD `v128`
Kleene filters).

| Scale (rows/scales.csv) | Patients | Claim lines | Made in (headless Chrome, 4-core container, CPU only) | Memory |
|---|---|---|---|---|
| default | 400,000 | 8.9 million | 3.5 s | 225 MB |
| | 1,000,000 | 22.3 million | 9.0 s | 550 MB |
| | 2,000,000 | 44.5 million | 15.4 s (node, same engine) | 1.1 GB |

Every claim line has every field: patient, day, three conditions, place, provider, paid, days in a stay, buster flags.

## The views

**Semantic layer (left, pops out; `L`).** One drawing from [rows/layer.csv](rows/layer.csv) and
[rows/layer_links.csv](rows/layer_links.csv): tall attribute rows at the top, the star (fact_claim and five dimensions)
in the middle, three graphs at the bottom. Every object draws its own data from one engine pass (bars, histograms, a
ten-year sparkline, the condition planes as stacked columns, mini networks). Lines show what feeds what; hovering an
object lights its lines and draws a line out to the view that uses it. Click a bar in dim_condition to make it the
primary diagnosis. "Who uses what" lists each tab's objects and cache.

**Map + journeys.** Left: the patient's card above a network of the conditions that patients with the chosen primary
diagnosis also carry (size = share, ring = *don't know* and *held* share, arrows = which condition came next), laid
out by a force simulation in C. Right: up to two million patients as dots on the care map (Community, Ways in, ER, Hospital,
Lower care), drawn by the engine straight into RGBA memory the page hands to `putImageData` with no copy. It moves like
Patient Flows ([../journeys/dotflow.js](../journeys/dotflow.js)): every patient keeps a seat in its place, each place is a
bubble that grows and shrinks with its crowd, a move flies along a curve (over the top going right, underneath coming
back), holes close one at a time, and desire lines thicken with every trip so far. Two clocks
([rows/clock.csv](rows/clock.csv)): **calendar** (the default; all ten years, every patient on the same day, so winters
show) and **each patient's own** (a month before its first claim to three years after, log-stretched so the first days
get room).

**Dots on the graphics card.** The engine keeps one 24-byte record per dot (where its last move started, when, its seat
and place, its colour) and only looks at a dot again on its next event day (a claim, the end of a stay, death, leaving
the plan). Every frame the whole array goes to WebGL2 as is, and a vertex shader works out each dot's position: the
spiral seat in its bubble, or partway along its curved flight. `dotpos()` in engine.c, `dotPos()` in wb.js and the
shader are the same maths; the engine test checks the C against the JavaScript and the page test checks that every
sampled dot is inked where the engine says. Dots are small lit spheres with a halo that thins as the crowd grows;
dots in flight swell, glow and leave a short comet tail (none with reduced motion). Draw on → engine (CPU) keeps the
old path, also the fallback without WebGL2. Who → everyone shows the whole selection, not just one diagnosis; the Dots
menu ([rows/clock.csv](rows/clock.csv) `dot_choices`) goes to two million. Engine work per frame (node, 4-core
container, calendar clock at 1x): 0.4 ms for 90,000 dots, 5.6 ms for 900,000, 15 ms for 1.8 million; the engine
drawing 90,000 dots itself took 22 ms. The graphics card's share is not timed here (no real GPU in the container).

**The full patient dashboard.** Click a dot (or focus it and press the arrows): the patient's card goes above the map
with a portrait, the attributed doctor, conditions, the latest risk score and a timeline of every line. **Full patient
dashboard** (or `S`) opens it down into eight sections from [rows/sheet.csv](rows/sheet.csv): seven stats each placed
among every patient and among the cohort (one engine pass, [rows/sheet_stats.csv](rows/sheet_stats.csv)); every
condition with its plane answer and dates; the HCC risk score for every year (below); paid by month for the whole time
in the plan; stays grouped from the lines (ER → hospital → nursing, with the hospital's name); the care team
(attributed doctor with panel size, every doctor and facility seen); every claim line with facility, doctor, specialty,
ICD-10 codes and why a held line was held; and patients like this one (XOR + popcount of the yes plane over every
patient). Glass shows sections as an accordion over the map; Workbench as tabs that push the map down.

**HCC risk scores.** CMS-HCC V28 (community, non-dual, continuing enrollee), computed by the engine for any patient
and calendar year: demographic factor by sex and age band, plus each payment HCC after the hierarchy (a higher HCC in a
family trumps the lower ones), plus interactions (diabetes x heart failure, heart failure x lung, kidney or arrhythmia,
and substance use x psychiatric under 65) and the payment-HCC count factor. 65 and over uses the aged factors, 18 to 64
the disabled ones, under 18 is not scored. Diagnoses count from kept lines at face-to-face places
([rows/settings.csv](rows/settings.csv) `risk_ok`: not ambulance or home health). Every coefficient is a row:
[hcc_rows.py](hcc_rows.py) fetches the Tuva Project's CMS-HCC tables (Apache-2.0), checks their sha256
([rows/hcc_sources.csv](rows/hcc_sources.csv)) and writes [rows/hcc_codes.csv](rows/hcc_codes.csv) (each condition's
one real ICD-10 code, chosen in [rows/hcc_codes_in.csv](rows/hcc_codes_in.csv), and its HCC),
[rows/hcc_factors.csv](rows/hcc_factors.csv) and [rows/hcc_hier.csv](rows/hcc_hier.csv). 18 HCCs are in play (20 of
the 40 conditions map to none, as in the real model: high blood pressure, arthritis, back pain and so on). Payment year
2026 coefficients are used for every year and the score is shown before normalization and the coding adjustment. The
engine test recomputes 12,000 patient-years in plain JavaScript straight from the rows; dropping the hierarchy or
swapping the sexes in the engine both fail it.

**Providers and attribution.** Facilities come from [rows/facilities.csv](rows/facilities.csv) (hospitals, practices,
urgent care, EMS, nursing, rehab, home health, hospice; ER, stay, ICU and surgery share one named hospital), doctors and
specialties from [rows/specialties.csv](rows/specialties.csv), names from [rows/names.csv](rows/names.csv). The doctor on
a line is worked out from the line (no stored column): a patient keeps the same kind of doctor for the same condition
and mostly sees its usual one. Every patient is attributed by [rows/attribution.csv](rows/attribution.csv): plurality of
kept primary care visits in the last two years, then specialists, ties to the most recent.

**Every claim.** Every kept claim line of the store as a density map (age or calendar or time since joining, against
paid or days or age), coloured by place or condition group. Wheel to zoom (a 1-in-N preview while you move, then the
full pass), drag a box to get its lines, paid, an exact distinct-patient count, places, conditions, months and the held
lines those patients have, then **use those patients as the filter** everywhere.

**Referral web (the second hybrid).** Every provider in its county (hospitals and ERs on an inner ring, community care
outside); the busiest hubs open into a small chart of the conditions they treat. Lines are patients moving between
providers within the window (clinic-to-clinic hops left out); dashes run the way they moved. Big care is drawn to hub
cities ([rows/counties.csv](rows/counties.csv) hub, [rows/settings.csv](rows/settings.csv) regional). Years, window
and line count are controls; click a provider for its ten-year sparkline, conditions, where its patients went next and
came from.

## The fly-away dashboards ([rows/dash.csv](rows/dash.csv))

Two dashboards built from the same engine, each opening on one ordinary chart and pulling back to everything behind it.

- **Flow board** (`?fly=1`, add `&auto=1` to pull back by itself, `&cam=unfold` for the other camera). It opens on the patient flow with every patient as a dot and a plain semantic layer. The flow starts from the Patient journeys low bar: patients per part of care as tiles you can press, a big clock, and a census strip that fills as it plays and jumps when pressed. Pulling back shows one grid of four tiles: the flow (upper left), a full patient dashboard (upper right), the condition network (lower right) and the tall attribute filter (lower left). The layer objects each tile reads light up in turn, draw their lines to the tile, then the layer folds away.
- **Classic board** (`?fly=board`): six headline cards, bars by diagnosis, paid per month, a county map, a table of where the money goes, and the same tall filter. Pressing a bar, a county or a table row filters every tile. Each tile's **≡ data** button opens a drawer with the layer objects it reads, its rule, and every row behind it (all 40 conditions, not just the top ones). Pressing a row lists the patients under it, and pressing a patient opens their full patient dashboard.
- **Tall attribute filter** ([rows/tall.csv](rows/tall.csv)): attributes worked out per patient from their claims, such as visits in their busiest calendar year, ER visits, providers seen, the longest stretch with no care, county and sex. Each one is a single engine pass, about 10 ms at 100,000 patients. Each value is a bar, so pressing it filters. **Ask in words**: "what if we only included people with two visits in a year" becomes `t.patient.visits_yr = 2`, and "at least 2" sits one press away. Every word the reader knows is a row in [rows/asks.csv](rows/asks.csv), and conditions come from [rows/dx.csv](rows/dx.csv). There's no language model in it. **⇤ Expand** spreads the filter over the left side.
- Two cameras ([rows/forks.csv](rows/forks.csv)): **dolly** pulls a camera back over the finished grid. **unfold** starts with only the first tile's grid tracks open and grows the rest. Reduced motion jumps straight to the end.
- Checks: `test_engine.js` reads every tall measure back from its row's rule in plain JavaScript, and checks the marks, the sides, the histograms, the board pass and the patient lister. `test_page.js` checks both boards, five asks, the drawer and the patient inside it.

## The bit-flag planes (PR 541) do the cohorts

Each patient's 40 conditions are four 64-bit planes: **yes, known, held, approved**, folded from its claims by
[rows/planes.csv](rows/planes.csv) (PR 541's derive rules: one claim proposes, two approve; a *no* is known after six
months in the plan and approved after twelve; a condition seen only on held lines is held). The engine keeps them both
member-major (the card) and flag-major (one bit per patient per condition, 64 patients to a word). The filter bar splits
patients four ways and shows them all: **yes, no, don't know, held**; any of them can drive the tabs, so *don't know*
is never quietly read as *no*. The combine step is Derpish's `both` and `not`: `build.py` writes them from
[modules/derpish/rows/lowering.csv](../../../modules/derpish/rows/lowering.csv) into `ops_gen.h`, and `engine.c`
never spells a formula. A filter on 400,000 patients takes about 0.1 to 0.2 ms; distinct counts are a popcount.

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

| | 400k patients, 8.9M lines | 1M patients, 22.3M lines |
|---|---|---|
| make the data | 3.5 s | 9.0 s |
| filter on the planes (two conditions, Kleene) | 0.2 ms | 0.9 ms |
| diagnosis map (cohort + its claims) | 9.7 ms | 27.8 ms |
| box on Every claim (lines, paid, exact distinct patients) | 111 ms | 403 ms |
| referral links (every claim, 1.3M-cell matrix) | 147 ms | 358 ms |
| full terrain pass | 245 ms | not timed |

Full patient dashboard ([runs/chrome-sheet.json](runs/chrome-sheet.json)): the sheet opens in 25 ms (400k) and 35 ms (1M);
placing the patient among everyone (six stats for every patient) lands 0.2 s and 0.7 s later; patients-like-this scans every
patient in 5 ms and 12 ms; a doctor's panel in 1-2 ms. The journey holds 60 frames a second with 8,000 dots at both sizes.

How many patients fit ([runs/derpy-chrome-c62.json](runs/derpy-chrome-c62.json), Chrome 159 on DERPY): the page opens
on 1M patients (`314 MB`, made in `2.09 s`, `Every claim` full pass in `213 ms`, `sheet` opens in `16 ms`, `twins` in `3 ms`);
the picker goes to **13M patients, 282M claim lines, `4,008 MB`** inside a single 4 GB WebAssembly memory with 100%
bit-exact `float32` paid (vs the original 7M / 152M ceiling in `3,798 MB`). At 7M: `2,161 MB` (`1,637 MB` saved), made
in `23.4 s` in Chrome (`16.3 s` in Node), `open_sheet` `29 ms`, `twins` `20.5 ms`. At 13M in Chrome: made in `28.7 s`,
`20,000`-dot journey at `17.4 ms/frame`, `open_sheet` `87 ms`, `twins` `65 ms`, `web` tab `48 ms`, `0` page errors.
An optional `-DCOMPACT_10B=1` compile-time fork (`rows/forks.csv`, `fp23` paid) reaches **15M patients (325M lines)**
in `3,963 MB`.

Not measured yet: a real GPU for canvas draw, BEAST, phones.

## Build and test

```
python build.py                 # ops_gen.h from lowering.csv, engine.c -> out/engine.wasm, out/wreck.html
node test_engine.js 60000       # engine vs plain-JS references: planes, gate, 40 random filters, map, brush, links, busters, providers, attribution, sheet stats, HCC risk scores, twins, journey seats and trips on both clocks, event-only frames, dot positions = shader maths (49 checks)
node test_page.js               # the page in Chromium: layer, three tabs, cache hit, four-way filter, full patient dashboard in both looks, risk score and ICD-10 codes, calendar clock, dots on the graphics card where the engine puts them, CPU path, everyone at a million dots, reduced motion (48 checks)
python hcc_rows.py               # re-fetch the CMS-HCC tables (sha-checked) and rewrite rows/hcc_*.csv
node bench_page.js s400k s1m --out runs/chrome-sheet.json   # browser timings
```

Needs clang with the wasm32 target and wasm-ld (`apt install clang lld`), Node 22 and Playwright for the page test.
