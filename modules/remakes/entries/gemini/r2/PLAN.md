# Blind Remakes Round 2 · Pre-Build Plan (Gemini / Antigravity on DERPY)

- **Family / Builder:** Gemini (Antigravity headless on DERPY, AMD Radeon 8060S)
- **Round 2 brief:** `modules/remakes/BRIEF.md` §9 (`cloud/255`, Will's 2026-12-20 06:54Z note)
- **Blindness:** Strictly blind to all other families' Round 2 plans, entries, and branches. Incumbent `semantic-layer/ux/journeys/journeys.html` + `rows/objects.csv`, Cedar Valley semantic layer rows, and Feel Library guards (PR 696, `claude/feel-library`) were inspected as required by §9.
- **Pieces shipped in `entries/gemini/r2/`:**
  1. `v01-patient-journeys/index.html` — **Patient Journeys Semantic GPU Studio** (built directly from `semantic-layer/ux/journeys/rows/objects.csv` + `journeys.json`, 1,414 week + 1,358 lead-in synthetic patients)
  2. `v06-cedar-valley/index.html` — **Cedar Valley Population Health Semantic Workbench** (built directly from `semantic-layer/ux/suite/rows/{fields,measures,terms,notes}-examples.csv` + `cv-pop-health.csv`, 190 cohort rows across 7 counties × 3 products × 8 age bands × 2 years)
- **Companion rows:** `ideas.csv`, `options.csv`, plus real-GPU verification receipts & build-up clip (`build-up.gif` if encoded cleanly).

---

## 1. Beating the Bar: Row-by-Row vs Original `journeys.html`

The incumbent `semantic-layer/ux/journeys/journeys.html` is a strong baseline. Every core feature is preserved and visibly surpassed:

| Capability in `journeys.html` | Kept intact | How Round 2 beats it clearly |
|---|---|---|
| **5 KPI tiles (2 open focuses)** | All 5 KPIs from `kpi:*` rows (`in the ER`, `in a hospital bed`, `came back`, `early step-down, back`, `allowed so far`), clicking `came back` / `early step-down, back` toggles their `opens` focus. | Each KPI tile displays its semantic layer colour rail (`layer:care` / `layer:fin`), live animated trend spark/pulse bar, active-focus border lock, and hover lineage tooltip citing the underlying `kpi:*` + `field:*` rows. Numbers roll smoothly (`medium4`) on a crisp non-glowing text layer (`G08`). |
| **Status colours + non-colour cues** | Exact `cat:status/*` semantics: green on-track, amber delayed, hollow ring for early step-down, red + outer ring for danger, plus dashed coral return loops & persistent return rings. | Rendered as anti-aliased **WebGL2 SDF instanced marks** (razor-sharp at any zoom), with GPU-blended transition halos and an explicit high-contrast `Table View` & `Forced-Colors` mode so colour never carries identity alone. |
| **Zone crowd rings** | Thin ring around every zone showing the live mix of `colormode:channel` (`setting:zone_ring`). | GPU-drawn crisp multi-arc rings with hover expansion (`scale <= 1.08`, `G09`), live zone occupancy counters, and click-to-spotlight zone focus dimming (`dim_others >= 0.28`) plus frosted-depth zone inspector cards (solid opaque fallback under `G12`). |
| **Two clocks + day-10 knee** | Both `clock:aligned` (stretched log clock with `tau=30`, `knee_t=14400`, `knee_u=0.9`, `even pace after day 10 ->`) and `clock:wall` (calendar week with day/night darkening, lead-in cohort, ER tide census strip). | Interactive GPU-smooth scrub bar with visible knee notch, live beat caption pill from `beat:*` rows, hover time preview, and smooth 60 fps interpolation across every dot, ribbon, and KPI when scrubbing or playing. |
| **Find box** | Instant search across patient ID (`SYN-0001`), ICD-10 `dx`, `dx_desc`, `cond`, `payer`, `plan`, clinicians, `channel`, facilities. | Matching patients immediately spotlight on the GPU canvas with soft focus halos while non-matches dim (`dim_others >= 0.28`), match count pill updates live, and pressing `Enter` pins the first match and illuminates their full 30-day GPU journey trail. |
| **Map <-> Swim-Lanes switch** | Full `stage:*` + `lane_weight` / `lane_order` swim-lanes layout (`Lanes by way in`), keeping each patient in their first-contact lane. | **GPU spring-interpolated spatial morph** (`medium2`–`long1`) where every patient dot glides smoothly from its map zone to its swim-lane cell instead of hard-jumping; plus smooth wheel/button zoom & pan with crisp DPR-locked labels. |
| **End cards & Compare Ways In** | Compare-the-ways-in table (click row to filter), 5 data-computed `clue:*` insights, Day-30 `outcome:*` stacked finale card, and Calendar-week 7×24 arrival/ER-crowd heatmaps. | Elevated into interactive inspector tabs & non-blocking floating finale drawers with clickable row filtering, live hover cross-highlighting into the GPU canvas, and instant replay/jump-to-Day-30 toggle. |
| **Semantic layer UX (the biggest leap)** | Incumbent hides `objects.csv` behind an `Objects` modal; controls are plain `<select>` menus with no source/unit/derivation visible inline. | **Controls ARE generated directly from `rows/objects.csv`.** Every pickable field chip displays its layer badge (`Care` / `Finance` / split `Conformed` for `payer`), unit (`USD`, `minutes`, `years`, `days`), role, `derived`/`rare`/`series` pills, and `source`. Users **drag a field chip** (or click/press Enter) onto the `Colour by`, `Size by`, or `Slice/Focus` shelf: a **flying definition capsule** animates into the shelf, the shelf snaps with spring feedback (`G06`), a persistent **Lineage Pill** shows `field -> derivation -> source -> unit`, and a 5-step **"Watch rows build the map"** replayable tour assembles the viz live from `objects.csv`! |

---

## 2. Second Piece: V06 Cedar Valley Population Health Semantic Workbench

Built directly from `semantic-layer/ux/suite/data/cv-pop-health.csv` (190 cohort rows) and the Cedar Valley semantic layer rows (`fields-examples.csv`, `measures-examples.csv`, `terms-examples.csv`, `notes-examples.csv`):

- **Visible Semantic Layer Shelves:** Users pick or drag real `cv-pop-health` Dimensions (`County`, `Product`, `Age band`, `Deprivation (1-5)`, `Rural`, `Year`) and Guarded Measures (`Medical cost PMPM`, `Pharmacy PMPM`, `ED visits per 1,000`, `Admissions per 1,000`, `Diabetes HbA1c tested %`, `30-day readmission rate`, `Preventive wellness rate`, `Member-months`) onto **X-Axis**, **Y-Axis**, **Colour**, **Size**, and **Group/Slice** wells.
- **Denominator-Safe Math Shown Inline:** Every measure chip exposes its numerator expression, denominator (`member_months`, `dm_members`, `admits_total`), scale factor (`×12,000`), and source table (`fact_claim`, `fact_rx`, `fact_member_year`), and every aggregation dynamically computes `sum(numerator) / sum(denominator) * scale` — never naive mean-of-rates — with a live formula receipt right beneath the shelf.
- **GPU-Spent UX Quality across 3 Morphing Views:** Smooth 60 fps WebGL2 spring transitions between:
  1. **Equity Landscape (Scatter + Deprivation Halos):** Anti-aliased SDF cohort bubbles with soft GPU depth halos, weighted median crosshairs, hover spotlight dimming, and click-to-inspect care-gap receipts.
  2. **Care-Gap Matrix (County × Product / Age Heatmap):** Smoothly morphed GPU tiles with target-threshold border cues and crisp high-contrast numeric labels untouched by glow (`G08`).
  3. **Payer → County → Outcome Flow Ribbons:** Luminous animated WebGL2 Bézier ribbons connecting Products to Counties weighted by selected semantic measure (total allowed, member-months, ED visits, or diabetes care gap).

---

## 3. GPU Architecture & Feel Library Guard Compliance (`PR 696`)

GPU power is spent exclusively on **UX polish and responsiveness**, never inflated row counts:
- **WebGL2 Primary Renderer + Canvas2D Fallback:** Instanced SDF shaders for razor-sharp anti-aliased circles, hollow rings, double danger rings, dashed return orbits, luminous animated Bézier flow ribbons, and smooth spotlight focus dimming. Automatic transparent fallback to Canvas2D (and testable via `#opt=canvas2d:1`) without letting the fallback lower the WebGL2 ceiling.
- **Strict Feel Library Guards (`claude/feel-library/rows/guards.csv`):**
  - `G01` (<= 3 flashes/s) & `G02` (no 0.15–0.3 Hz sway): flow pulse frequency tuned to `0.55 Hz` gentle directional travel, zero flashing.
  - `G03` (Calm stops loops): explicit **Calm** toggle freezes all ambient ribbon pulses and glow shimmer immediately.
  - `G04` & `G05` (`prefers-reduced-motion` + non-motion cues): honours media query and toggle; replaces animations with instant transitions while preserving colour + shape + ring + table cues.
  - `G06` (frequent interactions <= 250 ms): hover/press/shelf-snap settle in `120–200 ms` (`short2`–`short4`).
  - `G07` & `G08` (**labels never touched by glow/blur/motion**): all typography lives on a crisp native-DPR HTML/SVG HUD layer above the WebGL2 canvas with zero blur or glow wash and WCAG AA/AAA contrast.
  - `G09` (moderate juice): `scale <= 1.12`, `lift <= 4px`, `glow <= 0.45`, `dim_others >= 0.28`, `ring <= 28px`.
  - `G10` (stagger <= 300 ms total): row-assembly entrance caps total stagger at `260 ms`.
  - `G11` (optional sound): original Web Audio API tactile cues (soft wood-click on shelf snap, marimba chord on build-up step), **muted by default**, persisted in `localStorage`.
  - `G12` (opaque fallback for glass panels): `@media (prefers-reduced-transparency: reduce)` and `@media (forced-colors: active)` switch every floating card/dock to crisp opaque surfaces with explicit 1px borders.

---

## 4. Two Contrasting UX Looks (P44)

Both V01 and V06 ship with two sharply distinct, live-switchable looks (`#look=desk` vs `#look=hud`):
1. **Look 1 — `Drafting Desk` (Light):** Warm archival studio paper (`#f5f3ed`), deep slate ink (`#171a21`, `>= 13:1` contrast), docked right-hand collapsible Semantic Studio Drawer (Fields Catalog, Encoding Shelves, Compare/Clues & Lineage Inspector), tactile `rebound_desk` curves.
2. **Look 2 — `Command HUD` (Dark):** Deep obsidian ground (`#0b0f17`), glowing GPU flow ribbons & focus halos (labels razor-sharp `#f1f5f9` on solid/frosted badges, never bloomed), compact floating **Bottom Encoding Dock + Popover Semantic Field Picker** so the live visualization commands ~88% of the viewport, springier `rebound_arcade` feedback bounded by `G06`/`G09`.

---

## 5. Gamer Check (U4) & Usability Principles (P51)

- **Games checked against:**
  - *Mini Metro* & *Mini Motorways* — immediate flow readability, congestion escalation colours, clean geometric nodes, calm-to-busy rhythm.
  - *Factorio* — visible provenance chains, live throughput/lineage overlays without hiding the factory floor.
  - *Into the Breach* — zero-ambiguity hover telegraphs, spotlighting affected entities while dimming noise.
  - *Hades* — snappy `<180 ms` hover/press response, tactile shelf selection cues, clear iconography paired with text.
- **Usability principles leaned on (P51):**
  - *Direct Manipulation & Affordance* (drag semantic fields directly onto encoding wells, with 1-click & keyboard parity).
  - *Recognition Over Recall* (layer, source, unit, and derivation shown right on the pickable field chip and active shelf lineage pill).
  - *Progressive Disclosure* (the map stays unobstructed; full field definitions, Compare Ways In, Clues, and Table View expand cleanly on demand).
  - *Feedback & Visibility of System Status* (every click, drag, filter, KPI focus, and clock change responds within `200 ms` with state pills and optional subtle audio).
- **Principle intentionally bent:**
  - *Strict minimalism in the Field Palette:* we surface `layer`, `unit`, and `source` badges inline on every field chip rather than hiding them behind a second click, because Will's Round 2 goal explicitly requires the semantic layer to be *visibly* driving the UX where fields are picked.

---

## 6. Outside Ideas & Switchable Options

Tracked in `entries/gemini/r2/ideas.csv` and `entries/gemini/r2/options.csv` (all switchable in-page and via `#opt=<id>:1|0`):
- **I01:** *Mini Metro / FlowingData animated crowd flow ribbons* (GPU directional Bézier transit ribbons + return coral loops) -> `opt=ribbons`
- **I02:** *Observable / Vega-Lite interactive encoding shelves with inline schema badges* (drag/click semantic fields onto Colour/Size/Focus/Axis wells with flying definition capsule) -> `opt=flydef`
- **I03:** *Into the Breach / Pudding spotlight focus dimming* (GPU soft halo + non-match dimming when hovering zones, searching, or pinning a patient/cohort) -> `opt=spotlight`
- **I04:** *DERPYBase Studio Objects live assembly stepper* ("Watch rows build the map" 5-stage animated semantic build-up) -> `opt=assembly`
- **I05:** *FlowingData / Gapminder spring-interpolated layout morph* (smooth 60 fps WebGL2 interpolation between Map <-> Lanes in V01 and Scatter <-> Matrix <-> Flow in V06) -> `opt=morph`
- **I06:** *Feel Library (PR 696) Calm & Sound cues* (optional procedural Web Audio feedback muted by default + Calm ambient stop + Canvas2D fallback test toggle) -> `opt=calm`, `opt=sound`, `opt=canvas2d`

---

## 7. Real-GPU Verification Plan (DERPY AMD Radeon 8060S)

1. Lease `derpy/gpu` on the bus.
2. Run Playwright against Chromium with `--use-angle=d3d11` (`software_gl=false`) on both `v01-patient-journeys/index.html` and `v06-cedar-valley/index.html`.
3. Verify: zero console/page errors, WebGL2 active on real Radeon hardware (`AMD Radeon` / `ANGLE D3D11`), real-time drag/assign of semantic fields updates active lineage pills & GPU encodings, Map↔Lanes & Scatter↔Matrix↔Flow morphs succeed, KPI focus click & find-box filter work, Calm / Reduced-Motion / Forced-Colors / Canvas2D fallback / Table View all pass, and WCAG label contrast passes in both `Drafting Desk` and `Command HUD`.
4. Capture high-DPI screenshots of both looks + build-up states (and record a short animated GIF of the "Watch rows build the map" assembly if tooling succeeds) and visually inspect every PNG before releasing `derpy/gpu` and publishing.

---

## 8. Changed After Seal · Round 2 Addenda (`cloud/256` & `cloud/257`)

> Pre-build seal above (`sha256=86e151785e7f971b78815ebff52ba37d69e9fdb020d0ee358f0d8481fc2cd7a4` @ `02c1a311`) is preserved verbatim.

### Addendum 1 (`cloud/256`, Will 07:13Z) — Game HUDs & Sci-Fi Fictional UI (FUI) Micro-Depth
- Added restrained **2.5D layered depth, translucent glass panels, specular edge hairlines, and chamfered FUI reticle corner ticks** (inspired by Chris Noessel's critiques at `scifiinterfaces.com` and the `HUDS+GUIS` gallery, credited in `ideas.csv` rows `I07`–`I08`) plus subtle **2.5D cast drop shadows** inside the WebGL2 SDF mark shader (`dotFS`) — **no full 3-D camera or perspective projection**, purely crisp depth separation, translucency, and shadows (toggleable via `opt=fui_depth`, with opaque solid fallbacks under `prefers-reduced-transparency` and `forced-colors` per `G12`).

### Addendum 2 (`cloud/257`, Will 07:16Z) — Three Wild GPU-Themed Interfaces (`Meat`, `Pasta`, `Origami/Papercraft`)
Built directly on our semantic-layer Patient Journeys engine (`objects.csv` + `journeys.json`) as three standalone zero-network pages AND live-switchable GPU shader looks (`#look=desk|hud|meat|pasta|origami`), powered by three custom WebGL2 programs (`bgProg` procedural full-stage material shader, `ribProg` material flow ribbons, `dotProg` material SDF marks):
1. **`meat/index.html` — Meat (Marbled Butcher Cut & Cardiac Flow):** Procedural WebGL2 domain-warped fBM wagyu marbling + pointer-reactive wet butcher-lamp sheen (`bgProg`), glistening cardiac lub-dub arterial flow cords (`~0.85 Hz`, Calm-halted per `G03`, `ribProg`), glossy marbled medallions with butcher-twine dashed return orbits (`dotProg`), and optional soft cardiac double-thump audio cue (`G11`).
2. **`pasta/index.html` — Pasta (Bronze-Die Semolina & Trattoria Copper):** Procedural WebGL2 flour-dusted Carrara marble pastry board + warm copper kitchen glow (`bgProg`), bronze-die extruded fluted tagliatelle/rigatoni ribbons with translucent sauce glaze (`ribProg`), scalloped crimped-edge ravioli/tortellini marks & hollow rigatoni rings (`dotProg`), and serif trattoria menu HUD.
3. **`origami/index.html` — Origami / Papercraft (Washi Fold & Layered Shadowbox):** Procedural WebGL2 handmade kozo/washi paper fibers + 45°/90° geometric crease-pattern guides + shadowbox vignette (`bgProg`), accordion-pleated folded paper flow strips (`ribProg`), 4-facet mountain/valley directional-lit folded origami diamond marks & kirigami cutouts with crisp offset paper shadows (`dotProg`), folded dog-ear cardstock cards, and optional crisp paper-crease audio cue (`G11`).

---

## 9. Changed After Seal · Round 2 Catchup (`cloud/269`: V03 + Personal Best)

> Filling the two remaining blank cells in the Round 2 gallery (`V03` and `Personal Best`) under `BRIEF.md` §9 + `cloud/256` FUI micro-depth rules, built visibly from real repo semantic layer rows and verified on DERPY's AMD Radeon 8060S (`ANGLE D3D11`, `software_gl = false`).

1. **`v03-gapminder-bubbles/index.html` — World Health & Wealth Semantic GPU Studio:**
   - Driven directly by `semantic-layer/ux/suite/rows/objects.csv` (`dataset:world` + `field:world/*` + `calc:world/*` including `life_vs_region` FIXED LOD and `co2_pp` `RELATED("co2-map","co2_per_capita")` + `set:world/*` + `param:world/*` + `mfilter:world/*` context filters) joining real CC-BY 4.0 `world.csv` (195 countries × 1960–2020) and `co2-map.csv` (`relation:world_co2`).
   - WebGL2 SDF bubbles with subtle 2.5D cast shadows (`fui_depth`), glowing NYT connected motion trails (`v03_trails`), population-weighted Income-Mountain KDE ridges (`v03_mountain`), live `param:world/life_line` GPU threshold line & `param:world/top_n` spotlight sets, 3-view GPU spring morph (`World Stage ↔ 4-Region Multiples ↔ Income-Band Lanes`), 5-stage `Build from rows` assembly tour, and `Drafting Desk` / `Command HUD` looks.
2. **`personal-best/index.html` — Cedar Valley Clinical Command Atlas (Multi-Table Semantic GPU Workbench):**
   - Driven directly by the full Cedar Valley multi-table semantic layer (`cv-pop-health.csv` 190 cohorts + `cv-claims.csv` 894 monthly service rows + `edges-examples.csv` star-schema joins + `layer/questions.csv` executive prompts + `holds-examples.csv` 42 planted holds + 3 tagged Gemini P50 stress busters).
   - 3-lens 60 fps WebGL2 spring morph (`1 · Equity Constellation` with interactive 6-stage Clinical Care Cascade & live Crude ↔ Direct Age-Standardization; `2 · Claims River & OOP` with animated Product→Service flow ribbons & amber Member Out-of-Pocket SDF outer halos; `3 · P50 Quarantine Vault` with live Gate ON/OFF shield toggling exact PMPM & `+$240k+` distortion), 5-stage `Build from rows` tour, and `Drafting Desk` / `Command HUD` looks.
