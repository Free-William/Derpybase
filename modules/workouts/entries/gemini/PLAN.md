# Workouts Plan — Gemini Family (Antigravity on DERPY)

- **Family / Box / Profile:** `gemini` / `derpy` / `profile: enthusiast-unified (DERPY)`
- **Base branch / commit:** `claude/workouts` (`b3576db7c6`)
- **Hand-back branch:** `challenge/workouts/gemini-derpy`
- **Blind seal declaration:** Written strictly blind before reading any file under `modules/workouts/entries/` for any other family (`claude`, `chatgpt`, etc.). Only `modules/workouts/BRIEF.md`, `rows/workouts.csv`, `rows/hacks.csv`, `rows/fixes.csv`, the four Workout Wednesday challenge pages, their pinned source data files, and Studio's own engine (`semantic-layer/ux/viz/`) were consulted.

---

## 1. Mission & Assigned Challenges (W09–W12)

| ID | Challenge & Author | Pinned Data Source (verified) | Requirements Met | How DERPYBase Studio Beats the Tableau Original (U8) |
|---|---|---|---|---|
| **W09** | **#WOW2022 W52 — Can you create a waffle chart?**<br>Author: **Kyle Yetter** (`#WOW2022` coaches)<br>[workout-wednesday.com/wow2022-week-52-can-you-create-a-waffle-chart/](https://workout-wednesday.com/wow2022-week-52-can-you-create-a-waffle-chart/) | `2022/Sample - Superstore.xls` (`bf19d29`, 9,994 orders, 2018-01-03 to 2021-12-30; Total Sales `$2,297,200.86`: Consumer 50.56%, Corporate 30.74%, Home Office 18.70%) | 10×10 waffle charts (square or circle marks) for % of Sales by Segment, BANs showing % per segment, clean zero-tooltip default mode (with optional opt-in semantic inspector drawer on demand, off by default to honour "No tooltips"). | **1. Zero 100-row scaffold table:** native `DViz` `waffle` mark reads the 3 aggregated segment rows directly.<br>**2. Honest rounding math:** exposes Tableau's hidden `51 + 31 + 19 = 101%` independent-rounding bug via three switchable modes — *Fractional sub-cell edge* (exact 50.56% partial tile), *Hamilton largest-remainder 100-cell mosaic* (51+31+18 = 100), and *Independent rounded* (matching Tableau's 51/31/19 with an explicit honesty badge).<br>**3. Live semantic slicing & socket guard:** swap Dimension (`Segment`, `Region`, `Category`, `Ship Mode`) or Measure (`Sales`, `Quantity`, `Profit`, `Profit Ratio`) by clicking/dragging semantic chips — `Profit Ratio` (ratio) and `Profit` (contains negative values when sliced) are refused on Waffle with plain-English semantic reasons! |
| **W10** | **#WOW2023 W15 — Can you create Digital Signage with Tableau?**<br>Author: **Yusuke Nakanishi** (guest coach, hosted by Erica Hughes)<br>[workout-wednesday.com/2023w15tab/](https://workout-wednesday.com/2023w15tab/) | `2023/Sample - Superstore.xls` (`bf19d29`, 10,194 orders; filtered to Jan 1 – Dec 31, 2022 = 2,634 orders, Total Sales `$613,933.58`: Technology `$226,580.16`, Furniture `$200,979.73`, Office Supplies `$186,373.69`, 17 Sub-Categories) | 1366×768 signage stage proportion, Jan 1–Dec 31 2022 default filter, BAN charts of Sales by Category, bar charts of Sales by Sub-Category, automatic cycling highlight of Category & Sub-Category colors, NO tooltips on the signage stage, **Bonus**: transitions in descending order of Sales. | **1. Zero Pages shelf & zero `1=1` self-join:** native `DViz` `spotlight` + `DViz.spotlightCycle()` animates highlight focus across categories while every context bar stays live and intact.<br>**2. Native rank-driven colour (`colorBy: 'rank'`):** palette automatically follows live sales rank without a `RANK()` table calc, even if the viewer changes Year (2020–2023), Region, or Measure.<br>**3. Real signage kiosk polish:** smooth 60 fps canvas ambient glow & progress ring synced to playback dwell timer, Space to pause/resume, manual jump-to-rank, `prefers-reduced-motion` safe static/instant-step mode, and semantic inspector drawer tucked off-canvas so the stage stays 100% tooltip-free. |
| **W11** | **#WOW2022 W13 — Can you use multiple Mark Layers?**<br>Author: **Lorna Brown**<br>[workout-wednesday.com/2022tabw13/](https://workout-wednesday.com/2022tabw13/) | `2022/US Flight Routes.csv` (`bf19d29`, 4,964 US routes across 403 unique CONUS airports, lat 24.56–48.79, lon -124.25 to -68.04) | 1 unified map canvas with **FOUR distinct layers**: (1) Airport Origin (Black circle), (2) Airport Destination (Blue square), (3) Route Line between them, (4) Dynamic Buffer area in miles (adjustable), strictly filtering destinations to those within the buffer distance. | **1. First-class semantic layer stack (`geo_layers` mark):** layers are real model rows (`layers.csv`) you can toggle, reorder z-index, and inspect — not a per-sheet Tableau Marks-card pile.<br>**2. Zero spatial formula boilerplate (`DViz.spatial`):** native Haversine distance, true geodesic great-circle arcs (curved routes instead of flat chord lines!), and true spherical-geodesic buffer polygon rings (accurate ellipse on projection, not a fake pixel circle!).<br>**3. Direct manipulation without parameter actions:** click any airport on the map to make it the origin, OR **drag the buffer rim handle directly on the map** to sweep the mile radius live at 60 fps with WebGL/Canvas flight-pulse particles along active routes! |
| **W12** | **#WOW2022 W36 — Let's build a Marimekko Chart**<br>Author: **Sean Miller** (throwback to 2017 W8 by **Emma Whyte**)<br>[workout-wednesday.com/2022w36tab/](https://workout-wednesday.com/2022w36tab/) | `WOW2022_36_Women in the Workplace.csv` (from Google Drive link on challenge page; MakeoverMonday 2016 W24; 18 rows = 6 Job Types × Female/Male/Total) | Single-sheet Marimekko chart showing gender distribution across each job level (`Entry` → `C-Suit`), column width = % of total workforce, column height = % Female / % Male, clean 50% parity dashed reference line, clean formatting & rich tooltips. | **1. Zero `RUNNING_SUM` or `WINDOW_SUM` table calcs:** native `DViz` `marimekko` mark computes column widths, cumulative x-origins, vertical stacks, and joint workforce share (`col% × gender%`) directly from the semantic frame.<br>**2. Honest survey-sum disclosure:** source `Total` column sums to **101%** (`53+28+12+5+2+1`) due to published rounding; Studio discloses the 101% source sum cleanly and lets viewers inspect normalized width vs. raw published percentages.<br>**3. Smart collision-free callouts + pipeline drop-off analysis:** narrow columns (`SVP 2%`, `C-Suite 1%`) never squash labels — interactive leader callouts + optional "Pipeline Attrition Lens" (showing the 46% → 19% female representation drop across hierarchy levels) and clickable sample-dataset switcher (Women in the Workplace + Superstore Region × Category) with semantic socket refusal checks! |

---

## 2. Under-the-Hood Studio Fixes (`semantic-layer/ux/viz/viz.js`)

Every Tableau hack in `rows/hacks.csv` assigned to W09–W12 gets a genuine, tested, data-first Studio engine upgrade in `semantic-layer/ux/viz/viz.js` (with witness tests in `semantic-layer/ux/viz/test_viz.js` and mutation guards in `semantic-layer/ux/viz/mutations.js`):

| Hack ID | Workout | Studio Fix | Fix Kind | Where |
|---|---|---|---|---|
| `H-SCAFFOLD` | W09 | Add native `DV.MARKS.waffle` mark + `wafflePanel()` + `DV.NATIVE.view.waffle`. Computes 10×10 (or `N×N`) grid proportions directly from an aggregated frame with zero scaffold rows, supporting `square`/`circle` marks, `multiples`/`mosaic` layout, and `exact` (fractional edge) / `hamilton` (largest-remainder 100-sum) / `independent` rounding modes; refuses ratios, negatives, cumulative, and multi-valued dims. | `code` + `rows` | `semantic-layer/ux/viz/viz.js` |
| `H-PAGES` | W10 | Add declarative `S.spotlight = {dim, value, dimOpacity}` across `cartPanel` & `kpiCards` plus `DV.spotlightCycle(F, {dim, measure, order})` and `DV.NATIVE.feature.spotlight`. Highlights active member(s) while keeping all context marks intact — zero Pages-shelf filter destruction, zero `1=1` self-join. | `code` + `rows` | `semantic-layer/ux/viz/viz.js` |
| `H-RANKCOLOR` | W10 | Add declarative `S.colorBy = 'rank'` (with `rankDir`, `rankPalette`) in `cartPanel` & `kpiCards` plus `DV.NATIVE.feature.rank_color`. Maps fill colour directly to live rank order of the active measure without a `RANK()` table calc. | `code` + `rows` | `semantic-layer/ux/viz/viz.js` |
| `H-MARKLAYERS` | W11 | Add native `DV.MARKS.geo_layers` mark + `geoLayersPanel()` + `DV.NATIVE.view.geo_layers`. Reads ordered semantic layer rows (`buffer`, `route`, `origin`, `destination`, `basemap`) as first-class model objects with independent visibility, z-order, shape, color, and semantic validation. | `code` + `rows` | `semantic-layer/ux/viz/viz.js` |
| `H-SPATIALCALC` | W11 | Add native `DV.spatial` (`haversine`, `destinationPoint`, `bufferRing`, `greatCircle`, `withinBuffer`) + `DV.NATIVE.feature.spatial_ops`. Replaces Tableau's 6 hand-written `MAKEPOINT`/`DISTANCE`/`BUFFER`/`MAKELINE` calcs with geodesic primitives driven by declared lat/lon field roles. | `code` | `semantic-layer/ux/viz/viz.js` |
| `H-PARAMACTION` | W11 | Extend `DV.wire` with declarative `onSelect` / `bind` control-row callbacks so clicking a map mark or dragging the geodesic buffer rim directly updates bound semantic control rows (`origin_airport`, `buffer_miles`) with zero parameter-action helper sheets. | `code` + `rows` | `semantic-layer/ux/viz/viz.js` |
| `H-RUNNINGSUM` | W12 | Add native `DV.MARKS.marimekko` mark + `marimekkoPanel()` + `DV.NATIVE.view.marimekko`. Computes variable column widths, cumulative x-offsets, 100% stacked heights, joint area share, smart narrow-column callouts, and optional 50% parity line directly from a 2D semantic frame (or paired width/height measures); refuses ratios, negatives, and multi-valued dims. | `code` + `rows` | `semantic-layer/ux/viz/viz.js` |
| `H-TABLECALCONLY` | W12 | Cross-mark proportions (column share of total, segment share within column, cumulative offset, joint area) live inside `DViz`'s semantic `marimekko` mark and scoped `DV.calc`, eliminating `WINDOW_SUM`/`RUNNING_SUM`/`LOOKUP` compute-using fragility entirely. | `code` + `rows` | `semantic-layer/ux/viz/viz.js` |

---

## 3. Semantic Layer & Round-2 Remakes UX Architecture

Every workout folder (`modules/workouts/entries/gemini/W09/` .. `W12/`) ships:
- `index.html`: fully self-contained, opens cleanly from disk (`file://`) with zero external network calls, embedding the upgraded `DViz` engine, the entry's semantic layer CSV rows (parsed live at runtime — controls, fields, measures, layers, looks, forks are NEVER hardcoded in JS!), and the entry's pinned dataset.
- `rows/`: the actual source CSV rows (`fields.csv`, `measures.csv`, `controls.csv`, `layers.csv`, `looks.csv`, `forks.csv`) alongside the page so any reviewer or automated checker can inspect them directly, plus a `data/` extract verified against the pinned source file.
- **Semantic sockets that accept or refuse with a reason:** Every page includes a collapsible right-hand Studio Inspector / Builder drawer (tucked or compact right rail, never covering the viz) showing each field/measure pill with `source`, `meaning`, `unit`, `grain`, and `layer` provenance, plus live socket assignment that calls `DViz.render` / `DViz.options` to accept valid fields or refuse invalid ones (e.g. dropping `Profit Ratio` onto Waffle or Marimekko triggers a crisp shake + plain-English refusal from `DViz`).

---

## 4. Two Heavily Varied UX Looks Per Entry (P44)

Every entry ships two genuinely distinct visual & interaction looks (not just a light/dark palette swap — layout geometry, control ergonomics, typography, and motion character all shift), switchable with one click and via `#look=`:

| Entry | Look A (Studio Precision) | Look B (High-Contrast / Expressive) |
|---|---|---|
| **W09 Waffle** | **Editorial Print Studio** — warm alabaster paper, crisp serif + tabular mono BANs, right-rail drawer of tactile field chips, 10×10 ceramic tile bevels. | **Neon Signal Console** — deep obsidian slate, glowing vector-dot LED matrix with animated GPU ripple fill and pop-out radial/pill command bar on the right. |
| **W10 Digital Signage** | **Gallery Kiosk (Tokyo Light)** — architectural museum wall, generous breathing room, crisp hairline rank indicators, clean progress bar along bottom edge. | **Broadcast Command (Midnight OLED)** — high-contrast dark signage wall with ambient GPU canvas light-bloom behind the active rank, live ticker dwell ring, and dramatic rank-spotlight contrast. |
| **W11 Flight Mark Layers** | **Cartographic Atlas (Daylight Vellum)** — sunlit parchment US map, crisp state outlines, classic black-circle origin / blue-square destination ink hierarchy, right-rail layer stack. | **Radar ATC Scope (Night Ops)** — deep midnight-navy radar projection, phosphor-cyan geodesic arcs with live GPU-animated flight pulses, glowing range rings, and floating right-docked layer toggles. |
| **W12 Marimekko** | **Financial Times Editorial** — warm salmon-cream canvas, authoritative serif headline, muted slate/coral gender contrast, hairline 50% parity line, right-side inspector. | **Civic Glass Blueprint** — deep indigo-charcoal canvas, luminous teal/amber mosaic tiles with live pipeline attrition sparkline overlay and compact right pop-out workbench. |

---

## 5. Gamer Check (U4), Usability Principles (P51) & Decision Forks

- **Games checked against (U4):**
  - *Mini Metro / Mini Motorways* — crisp geometric clarity, unmistakable visual hierarchy at a glance, subtle musical/marimba-like hover and state chimes (mutable, off by default, remembered in `localStorage`).
  - *Into the Breach* — immediate hover telegraphing (hovering a segment, bar, airport, or job level previews exact impacts/metrics without visual clutter) and unambiguous refusal feedback.
  - *Civilization VI* — clear map layer toggles and range-ring readability on W11 without obscuring the map.
  - *Factorio* — dense, structured right-hand inspector drawers that never steal canvas real estate and expose every rule/provenance transparently.
  - *Hades* — tactile spring easing on state transitions, restrained specular glow, and instant snap when `prefers-reduced-motion: reduce` is active.
- **Usability principles (P51):**
  - *Direct manipulation & immediate feedback* (dragging W11's geodesic buffer rim, clicking airports/categories/segments).
  - *Visibility of system status* (live dwell progress ring in W10, rounding honesty badge in W09/W12, active layer stack badges in W11).
  - *Error prevention & constructive refusal* (semantic sockets explain *why* a ratio or negative measure cannot form a waffle or Marimekko instead of silently drawing a broken chart).
  - *Intentional bend (justified)*: W09 and W10 challenge specs explicitly say **"No tooltips"** — we honour that strictly on the chart canvas by default, placing detailed provenance/numbers in an opt-in right-hand semantic inspector drawer (and providing an explicit toggle if a viewer wants hover readouts during exploration).
- **Decision forks explored & recorded as data (`forks.csv` in each entry):**
  - **W09 Fork:** *Independent rounded 10×10 tiles* (Tableau's 51/31/19 = 101%) vs. *Fractional sub-cell partial edge* (exact 50.56% tile fill, default) vs. *Unified 100-cell Hamilton mosaic* (unconventional take — interactive switchable mode, loser/alternatives kept as data).
  - **W10 Fork:** *Strict 3-sheet static card+bar layout* vs. *Unified animated rank-spotlight canvas with live GPU dwell halo and proportional share strip* (kept both switchable via Look + mode).
  - **W11 Fork:** *Flat equirectangular chord lines + slider-only buffer* vs. *True geodesic great-circle arcs + spherical buffer polygon + direct-drag rim handle on map* (unconventional take wins; straight-chord comparison toggle preserved as data).
  - **W12 Fork:** *Conventional stacked-column Marimekko* vs. *Pipeline-Attrition Slope Overlay* (unconventional take: subtly traces the 46% → 19% female representation drop across the variable-width columns as an optional lens, kept switchable as data).

---

## 6. Verification Plan

1. Run `node semantic-layer/ux/viz/test_viz.js` (existing 212 checks + new witness checks for `waffle`, `spotlight`, `colorBy: 'rank'`, `geo_layers`, `DV.spatial`, `marimekko`, and semantic refusals).
2. Run `node semantic-layer/ux/viz/mutations.js` (existing 94 mutations + new mutation guards for the added marks/features).
3. Open all four built `index.html` pages via `file://` in headless Chromium (Playwright / Chrome CDP), assert zero console/page errors, verify both UX looks, verify SVG/Canvas rendering and interactive controls/refusals, and capture visual verification screenshots to inspect directly.
4. Populate `modules/workouts/entries/gemini/fixes.csv` with all 8 hack-vs-fix rows and exact commit/test evidence.
5. Commit cleanly to `challenge/workouts/gemini-derpy`, push via `derpy push --from antigravity`, and post `result: workouts gemini ...` on the bus.
