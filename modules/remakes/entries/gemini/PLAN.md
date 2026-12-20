# Blind Remakes · Gemini Family Plan (Antigravity on DERPY)

- **Family:** `gemini` (Antigravity on `box:derpy`)
- **Base branch:** `claude/blind-remakes` (`5bace5fbc6`)
- **Hand-back branch:** `challenge/blind-remakes/antigravity-derpy`
- **Blind compliance:** Written and sealed **before** opening `entries/claude/`, `rows/ballot-claude.csv`, `rows/picks.csv`, or any other family's branch, ballot, ideas, or options.

---

## 1. Blind Ballot Summary (`rows/ballot-gemini.csv`)

Scoring all 12 candidates (`V01`–`V12`) on `K1`–`K6` (weights `3, 3, 2, 2, 1, 2`, max denominator `65`):

| Rank | Candidate | K1 | K2 | K3 | K4 | K5 | K6 | Weighted | Notes |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | **V01** Patient journeys (DotFlow) | 5 | 5 | 5 | 5 | 5 | 5 | **1.000** | Pinned by Will; deep clinical flow + full semantic UX fit |
| 2 | **V06** Cedar Valley population health | 5 | 5 | 5 | 5 | 4 | 5 | **0.985** | Full semantic layer (`fields`, `measures`, `terms`, `notes`, `edges`) + equity story |
| 3 | **V03** Gapminder world bubbles | 5 | 5 | 5 | 5 | 5 | 4 | **0.969** | Real CC-BY world health/wealth; rich outside viz vocabulary |
| 4 | **V08** What Spreads *(Gemini wildcard)* | 5 | 5 | 5 | 4 | 5 | 3 | **0.908** | Top non-common candidate: high public-health value & dual-spread storytelling |
| 5 | **V02** Layered energy Sankey | 5 | 4 | 3 | 5 | 5 | 3 | **0.831** | Real EIA data, great Sankey craft, weaker health/semantic fit |
| 6 | **V04** Network + chart hybrids | 4 | 4 | 4 | 4 | 4 | 3 | **0.769** | Strong healthcare finance hybrids |
| 7 | **V05** Bonkers century of robot claims | 4 | 4 | 2 | 5 | 4 | 3 | **0.738** | Fun scale/tooltip test, lower practical audience value |
| 8 | **V11** Groovy mixer | 3 | 4 | 3 | 5 | 5 | 2 | **0.708** | Creative row-music form, weaker semantic/health fit |
| 9 | **V07** Gearwell playback | 3 | 3 | 4 | 4 | 3 | 4 | **0.692** | Pipeline replay stronger than pure viz showcase |
| 10 | **V12** Process forest | 3 | 3 | 2 | 5 | 3 | 2 | **0.600** | Internal project trees |
| 11 | **V09** Tower (tall table) | 2 | 2 | 2 | 5 | 2 | 2 | **0.492** | Architecture explainer |
| 12 | **V10** Architecture hourglass | 2 | 2 | 2 | 5 | 2 | 2 | **0.492** | Architecture explainer |

Common three built in full: **V01**, **V03**, **V06**, plus our original healthcare **Personal Best** (4 full interactive, self-contained HTML pieces; 3 of the 4—**V01**, **V06**, and **Personal Best**—driven by a full semantic layer + live viz-making UX).

---

## 2. Two Heavily Varied UX Looks (P44)

Every single piece ships with a prominent instant switcher (`L` key or header toggle) between two structurally distinct UX architectures while keeping the visualization always in view:

1. **Look A — Clinic / Studio Rail (`rail`)**
   - Unobstructed full-bleed visualization stage on the left; slim 48px vertical icon rail pinned to the right edge when idle.
   - Clicking a rail tab (**Shelves**, **Semantics**, **Options**, **Story**, **Table**) slides out a structured drawer docked on the right without hiding the chart's focal area; Escape or clicking the active icon retracts it cleanly.
   - Familiar analytical precision (inspired by modern studio inspectors), crisp card borders, explicit provenance badges (`source`, `unit`, `grain`, `sensitivity`, `caveat`) on every semantic field chip.
2. **Look B — HUD / Radial Lens (`hud`)**
   - Game-HUD minimalism: visualization fills ~95% of the viewport; a compact floating pill bar of live semantic shelf chips docks neatly at the bottom-right and dims/shrinks when idle.
   - Clicking any shelf chip (or pressing `R`) pops open a **6-wedge radial ring command menu** right beside the chip (Swap Field, Filter Cohort, Highlight Focus, Inspect Semantic Source, Toggle Option, Reset) — tactile, low-travel (Fitts's Law), zero sidebar chrome.

---

## 3. Piece-by-Piece Architecture & Credited Outside Ideas

All outside ideas are tracked as rows in `entries/gemini/ideas.csv` and wired as live toggles in `entries/gemini/options.csv` (controllable via UI toggles and `#opt=id:1,id:0` URL hash keys).

### Piece 1: `v01-patient-journeys/index.html` *(Full Semantic Layer + Viz-Making UX)*
- **Data:** Real incumbent `semantic-layer/ux/journeys/journeys.json` (1,414 synthetic first-contact patients + lead-in cohort, 30-day stretched clock, clearly labelled synthetic with link to `docs/33-how-we-make-synthetic-data.md`) + semantic metadata from `semantic-layer/ux/journeys/rows/healthcare-fields.csv` and `journeys-steps.csv`.
- **Incumbent kept:** Multi-stage care map (`Ways in` -> `ER` -> `Hospital` -> `Home / SNF / Transfer`), return-loop arcs, 30-day playback clock, payer/condition/acuity cohort fidelity.
- **Outside ideas added as toggles:**
  - `IDEA-01` **Moving-Bubble Cluster Physics & Time-of-Day Ribbon** — Nathan Yau, FlowingData (*A Day in the Life of Americans*, 2015). Adapted to clinical care stages with hour-of-day surge ribbon and stage-cluster settling.
  - `IDEA-02` **Outflow Outcome-Colored Pathway Corridors** — Krist Wongsuphasawat & David Gotz (*Outflow*, IEEE InfoVis 2012). Translucent bundled Bezier corridors colored by 30-day outcome / bounce-back risk behind the live dots.
  - `IDEA-03` **EventFlow Cohort Anchor Alignment** — Megan Monroe, Krist Wongsuphasawat, Catherine Plaisant & Ben Shneiderman (*EventFlow*, HCIL/UMD). Switch time axis from wall clock to event-aligned elapsed hours (`T=0` at First Contact, ER Door, or Discharge) so wait tails and 72h bounce-backs align vertically.
  - `IDEA-04` **Bottleneck Heat Rings** — Dinosaur Polo Club (*Mini Motorways*). Pulsing amber/crimson congestion halos around stages (`wait`, `board`, `icu`) whenever active queue exceeds ESI door-to-provider target.
  - `IDEA-05` **Raincloud Door-to-Provider Strip** — Micah Allen et al. (*Raincloud plots*, Wellcome Open Research 2019). Compact synced density + raw jitter + median/IQR strip updating live as cohorts or shelves change.
  - `IDEA-06` **Patient Microscope & Guided Narrative Stepper** — The Pudding visual essays. Click any dot to lock onto one synthetic patient's exact timeline, ICD-10 code, attending, allowed vs. paid dollars, and return flags; plus 4 guided story bookmarks.
- **Semantic Viz-Making UX:** Full semantic palette of 14 self-describing fields/measures (`channel`, `esi`, `cond`, `payer`, `age_band`, `ret`, `outcome`, `early`, `door_to_provider`, `allowed_total`, `paid_total`, `actual_days`, `returns`, `waited_until_left`) with live `Color By`, `Size By`, `Split Lanes By`, and `Cohort Filter` shelves + click-to-inspect semantic provenance cards.

### Piece 2: `v03-gapminder-bubbles/index.html` *(Real Gapminder CC-BY 4.0 Data)*
- **Data:** Real `semantic-layer/ux/suite/data/world.csv` (195 countries × 13 five-year slices, 1960–2020, 2,534 rows). Full CC-BY 4.0 attribution: *"Based on free material from GAPMINDER.ORG, CC-BY LICENSE (Fast Track dataset, open-numbers/ddf--gapminder--fasttrack)"*.
- **Incumbent kept:** Regional colors, milestone crossing concept, follow-country focus, pentatonic crossing chimes, year scrubbing.
- **Outside ideas added as toggles:**
  - `IDEA-07` **Connected-Scatterplot Motion Trails** — Hannah Fairfield (*The New York Times*, 2010/2012). Pin countries (or click quick story pairs) to draw smooth curved historical trails with decade year labels and directional arrowheads.
  - `IDEA-08` **Income-Mountain Marginal Density Ridges** — Hans, Ola & Anna Rosling (*Gapminder*). Population-weighted kernel density mountain docked under X-axis + life-expectancy ridge beside Y-axis, moving live across 1960–2020.
  - `IDEA-09` **OWID Live Indicator Swapper & Log/Linear Toggle** — Our World in Data. Swap X, Y, and Bubble Size freely across all 5 real Gapminder measures (`gdp_per_person`, `life_expectancy`, `babies_per_woman`, `child_deaths_per_1000`, `population`) with instant log/linear X toggle.
  - `IDEA-10` **Tufte / FT Small-Multiples Regional Facet Grid** — Edward Tufte & Alan Smith (*Financial Times Visual Vocabulary*). Split the main chart into 4 synchronized regional facets (Africa, Americas, Asia, Europe) with a shared global-median ghost curve.
  - `IDEA-11` **Population-Weighted Regional Centroids & IQR Ellipses** — Gapminder / World Bank. Overlay population-weighted regional centroids and 25th–75th percentile spread ellipses to show global convergence vs. within-region dispersion.
  - `IDEA-12` **Milestone Crossing Gates & Share-of-World Meter** — DERPYBase `world.js` incumbent + *Balatro* tactile feel. Threshold lines (Life Expectancy ≥ 70y, Child Deaths ≤ 25/1k, Fertility ≤ 2.5) with live population share past the line and soft pentatonic chime on crossing.

### Piece 3: `v06-cedar-valley-pop-health/index.html` *(Full Semantic Layer + Viz-Making UX)*
- **Data:** Real `semantic-layer/ux/suite/data/cv-pop-health.csv` (190 rows, synthetic Cedar Valley plan, linked to `docs/33-how-we-make-synthetic-data.md`) + full semantic layer metadata from `semantic-layer/ux/suite/rows/{datasets,fields,measures,terms,notes,edges}-examples.csv` and `data/examples/cedar-valley/layer/*.csv`.
- **Incumbent kept:** Strict denominator hygiene (`PMPM = sum(allowed)/sum(months)`, `ED/1,000 = sum(ed_visits)/sum(months)*12000`, `Readmit % = sum(readmits)/sum(admits)`, `HbA1c % = sum(a1c_tests)/sum(has_diabetes)` — never averaging pre-computed rates), equity story across deprivation 1–5 and rurality.
- **Outside ideas added as toggles:**
  - `IDEA-13` **Datawrapper Dumbbell / Arrow Equity Plot** — Datawrapper (*Dumbbell & Arrow Charts*). Directly contrasts Rural vs. Urban or Low vs. High Deprivation (or 2024 vs. 2025) with directional delta arrows and direct value labels.
  - `IDEA-14` **Tufte Slopegraph (2024 -> 2025 Shift)** — Edward Tufte (*VDQI*, 1983). Ranked slope lines comparing every county or product from 2024 to 2025 with hover isolation and delta pills.
  - `IDEA-15` **FT Visual Vocabulary Live Chart Switcher** — Alan Smith (*Financial Times*). Semantic shelves (`Group By`, `Primary Measure`, `Compare / Split`, `Filter`) reshape the visualization live across Dumbbell, Slopegraph, Cost-vs-Quality Quadrant Scatter, Grouped Bars, and County Tile-Grid Map, displaying the semantic chart rationale.
  - `IDEA-16` **Direct Age-Standardization Toggle & Case-Mix Guardrail** — Cedar Valley semantic caveats + public-health epidemiology. Surfaces the semantic caveat ("Medicare Advantage runs ~3x Commercial — compare within product or age-adjust") and toggles Crude vs. Direct Age-Standardized rates using the overall Cedar Valley age-band weights.
  - `IDEA-17` **Stylized County Spatial Tile-Grid Cartogram** — NPR / FiveThirtyEight tile-grid maps. Spatial county grid showing all 6 Cedar Valley counties sized by member-months, colored by active measure, with deprivation/rural icons so color never carries identity alone.

### Piece 4: `personal-best/index.html` — *"Cedar Valley Clinical Equity & Integrity Atlas"* *(Original Healthcare / Pop-Health Personal Best · Full Semantic Layer + Viz-Making UX)*
- **Data:** Combines BOTH `cv-pop-health.csv` (190 rows) AND `cv-claims.csv` (894 monthly service rows) PLUS `holds-examples.csv` (all 42 real planted Cedar Valley algorithm-buster holds) PLUS **3 newly authored Gemini synthetic algorithm-buster stress scenarios** (P50: `HOLD-DUP-STAY` duplicate overlapping inpatient stay, `HOLD-RETRO-CHURN` retroactive coverage-gap claim mismatch, `HOLD-ZERO-DENOM` zero member-month division trap), all clearly labeled synthetic with link to `docs/33-how-we-make-synthetic-data.md`.
- **Why this is Gemini's personal best:** Brings together our strongest visual, clinical-analytics, and viz-making UX craft into one cohesive **3-Lens Semantic Workbench** (inspired by *Civilization VI* lenses + *Into the Breach* deterministic hover previews):
  1. **Lens 1 — Care Equity Cascade & Deprivation Dumbbell:** Interactive clinical funnel (`Enrolled Members -> Chronic Conditions -> Diabetes Cohort -> HbA1c Tested -> Preventive Wellness -> Avoidable ED & 30d Readmits`) paired with a live semantic-shelf chart (Dumbbell / Quadrant / Small Multiples) showing the equity gradient across Deprivation 1–5 and Rural vs. Urban.
  2. **Lens 2 — Claims Cost Marimekko & Stephen Few Horizon Sparklines:**
     - `IDEA-18` **Proportional Cost Marimekko** (Datawrapper / Mekko): column width = product share of total allowed spend (`COM`, `MA`, `MCD`); vertical blocks = service lines (`Hospital stay`, `ED visit`, `Primary care`, `Specialist`, `Imaging`, `Behavioral health`, `Labs`), revealing both volume and mix at once.
     - `IDEA-19` **3-Band Horizon Sparklines** (Stephen Few / Hannes Reijner, Panopticon): 24 months of monthly claims utilization and allowed spend packed into compact folded color bands per service line with Member Out-of-Pocket burden ratio.
  3. **Lens 3 — Semantic Lineage Graph & Algorithm-Buster Quarantine Simulator (P50):**
     - `IDEA-20` **Interactive Quarantine Delta Audit** (*Factorio* bottleneck telemetry + DERPYBase P50): displays all 42 planted Cedar Valley holds + 3 new stress busters grouped by rule (`HOLD-RANGE`, `HOLD-NO-ELIGIBILITY`, `HOLD-ORDER`, `HOLD-UNKNOWN-CODE`, `HOLD-DUP-STAY`, `HOLD-RETRO-CHURN`, `HOLD-ZERO-DENOM`) with a live **"Include vs. Quarantine Busters"** toggle showing the exact dollar and PMPM distortion prevented by the DERPYBase gate!
- **Full Semantic Viz-Making UX:** Users inspect every semantic object (`fact_member_year`, `fact_claim`, `dim_county`, `dim_product`, `dim_service`, measures, derived rates, caveats, holds), bind fields/measures to live shelves (`Group By`, `Primary Measure`, `Compare By`, `Cohort Filter`), preview changes deterministically on hover (*Into the Breach*), and toggle every option cleanly.

---

## 4. Gamer Check (U4)

Games explicitly checked against during design and verification:
- **Mini Motorways** (Dinosaur Polo Club): arterial flow lines, bottleneck congestion rings, uncluttered light/dark palette hierarchy, soft hover lift.
- **Factorio** (Wube Software): explicit recipe/lineage provenance on objects, live throughput/rate counters, unmistakable quarantine/bottleneck warning icons.
- **Into the Breach** (Subset Games): deterministic hover previews on interactive shelves/toggles, crisp keyboard focus rings, zero resting clutter.
- **Civilization VI** (Firaxis Games): switchable analytical lenses over shared data without losing user context, sticky lock-on inspect cards.
- **Hades** (Supergiant Games): snappy spring easing, distinct press detent (`scale(0.98)`), restrained release confirmation pulse, optional pentatonic Web Audio chimes with remembered mute (default **off** so first load is silent and respectful).
- **Frostpunk** (11 bit studios): radial ring command menu in Look B (`HUD Radial Lens`) and high-visibility alert halos for quarantined data holds.

---

## 5. Usability Principles Ledger (P51)

| Principle | Status | How Applied / Why Bent |
|---|---|---|
| Nielsen #1: Visibility of system status | Followed | Live clock/year readout, active cohort badge, quarantine delta pill, audio mute indicator, and active look pill always visible. |
| Nielsen #2: Match system & real world | Followed | Plain healthcare/public-health labels (`ED visits per 1,000`, `30-day readmission rate`, `HbA1c tested %`) with semantic formulas one click away. |
| Nielsen #3: User control & freedom | Followed | Instant Reset button, non-destructive filter/option toggles, URL-hash state sync, and Escape to close drawers/radials/microscopes. |
| Nielsen #6: Recognition over recall | Followed | Semantic field chips carry icons, role badges (`dim`/`measure`/`time`), units, and hover provenance cards; no hidden syntax required. |
| Nielsen #7: Flexibility & efficiency | Followed | Full keyboard support (`Space` play/pause, `L` switch look, `D` dark/light, `T` table view, `R` radial menu, `Esc` dismiss, `Tab` focus rings). |
| Fitts's Law | Followed | Primary playback, rail tabs, and Look B radial wedges sized ≥ 40–48px; radial menu spawns right next to the clicked chip to minimize pointer travel. |
| Hick's Law | Followed | Progressive disclosure: 3–4 core shelves visible; secondary visual options grouped cleanly in the Options drawer/pill rather than dumped across the header. |
| Gestalt (Proximity, Similarity, Common Fate) | Followed | Consistent cohort color + shape/badge redundancy across views; animated particles and bubble trails leverage Common Fate to show surges and shifts. |
| WCAG 2.1 AA/AAA & Motion Safety | Followed | ≥ 4.5:1 text contrast in both Light and Dark themes, shape/label redundancy so color never carries identity alone, full Data Table view (`T`), and strict `prefers-reduced-motion` support (auto-pauses loops, disables pulses, switches to clean static view). |
| Minimalism vs. High-Density Motion | **Bent on purpose** | In V01's 1,414-patient particle flow and V03's multi-country connected trails, active playback has higher simultaneous visual density than a static chart—intentionally bent because Common Fate reveals clinical bottlenecks and demographic momentum that static bars hide; mitigated by Pause, Focus Isolation, Calm mode, and Table View. |

---

## 6. Questions & Open Notes (P34 — Never a Gate)

1. For V03, we inline `semantic-layer/ux/suite/data/world.csv` (195 countries × 13 five-year slices, 1960–2020, Gapminder CC-BY 4.0) so the page works offline with zero network calls and compact file size; if Will prefers annual 1800–2024 frames in a synthesis pass, the same renderer accepts annual rows directly with zero code changes.
2. All 4 pages are built from a single data-first generator (`entries/gemini/build_gemini.py`) reading `ideas.csv`, `options.csv`, and the repo's CSV/JSON datasets so synthesis (`gallery.py`) can inspect or combine our options cleanly.

---

## 7. Changed After Seal

- Sealed commit `04b3ba67` holds the exact pre-build `PLAN.md` (`aa5bb69f...`) + `rows/ballot-gemini.csv` (`b06d5bde...`), combined SHA-256 `3df0bb568d14a201413f42a8161bc828a01b43f60f19b47ea994026338201aa8`.
- Data inspection during build showed Cedar Valley `cv-pop-health.csv` contains **7 counties** (Willow, Cedar, Ash, Riverbend, Sage Flats, Juniper, Pine Hollow) and **8 age bands** (`0-4` through `85+`), and `holds-examples.csv` contains **42 planted holds** across 5 hold families (`HOLD-NO-ELIGIBILITY`, `HOLD-ORDER`, `HOLD-UNKNOWN-CODE`, `HOLD-RANGE`, `HOLD-DUPLICATE`). All 7 counties, 8 age bands, and 45 total holds (42 Cedar Valley + 3 Gemini P50 stress busters, `+$271,626` net distortion) are built into V06 and Personal Best.
- Added `entries/gemini/usability.csv` (P51 rows) and fixed `world.csv` default pinned country name `'United States'` → `'USA'` after Playwright visual verification.
- Verified all four self-contained offline pages in real Chrome (`0` console/page errors, `0` external network requests, Look A Rail + Look B HUD Radial 6-wedge ring, Light/Dark, Calm, Accessible Data Table, Semantic Provenance modals, and live option toggles).

---

## 8. GPU Flex Addendum (2026-12-20, `cloud/250` / `BRIEF.md` §6)

Sealed before implementing the GPU flex pass (`b6a2fe61` -> GPU addendum), strictly blind to Claude's and Codex's `blind-remakes` entries.

- **Owner update (05:47Z):** Assume video cards exist and flex fully with WebGL2/WebGPU shaders, massive mark counts, real-time physics and glow; keep a simplified no-GPU fallback for viewers without hardware acceleration without letting the fallback cap the GPU ceiling.
- **Data-first GPU rows (`entries/gemini/gpu_effects.csv`):** Inherits PR 684 (`semantic-layer/ux/engines/rows/effects.csv`) `desk` (*Drafting Glass*) and `arcade` (*Neon Light Table*) shader parameters (`bloom`, `bevel`, `glass_alpha`, `pulse_hz`, `trail_speed`, `hover_swell`, `point_scale`, `calm_mode`) so look feel stays row-driven and respects PR 696 guards (no 0.2 Hz loops, all ambient motion off under `Calm`, crisp contrast, labels never lit).
- **Real-GPU Flex across all 4 pieces (plus automatic + one-click No-GPU Fallback):**
  1. **V01 (`v01-patient-journeys`):** **120,000-particle WebGL2 Clinical Flow Stream** advected in the vertex shader along cubic Bezier & return-arc trajectories synced to the 1,414 focal synthetic patients, active semantic shelves (`Color By`, `Size By`, `Cohort Filter`), and `EventFlow T=0` vs `Wall Clock` playhead — plus a fragment-shader **Bottleneck Thermal Pressure Field** around congested ER stages (`wait`, `board`, `icu`).
  2. **V03 (`v03-gapminder-bubbles`):** **200,000-particle WebGL2 Population Galaxy** where each glowing GPU point represents a slice of real human population proportionally allocated across all 195 Gapminder countries (CC-BY 4.0), morphing live across 1960–2020, OWID indicator swaps, Log/Linear X, and 4-panel Regional Small Multiples — paired with **SDF Fresnel Glass Orbs** (PR 684 `drafting_lens` / `neon_orb`) and a continuous 2D density glow field.
  3. **V06 (`v06-cedar-valley-pop-health`):** **120,000-mark WebGL2 Member-Month Cohort Field** visualizing every underlying Cedar Valley member-month cell proportionally to denominator volume and dispersion directly behind/inside all 5 FT chart lenses (`Dumbbell`, `Slope`, `Quadrant`, `Bars`, `County Map`), spring-morphing live in the vertex shader whenever **Direct Age-Adjustment**, `Group By`, or `Primary Measure` changes.
  4. **Personal Best (`personal-best`):** **250,000-mark WebGL2/WebGPU-probed Clinical Telemetry Engine** across all 3 synchronized lenses: (1) 250k-particle **Care Equity Cascade Flow & Subgroup Swarm**, (2) **Claims Spend & Member Out-of-Pocket GPU Density Field**, and (3) interactive **P50 Quarantine Gate Force-Field Shader** where the 45 planted algorithm-buster holds visibly deflect off the gate barrier when shielded — and breach into the live KPI pool when toggled OFF!
- **Hardware verification plan:** Take the `derpy/gpu` lease on `box:derpy`, verify all 4 pieces on real **AMD Radeon 8060S** (`software_gl=false`, WebGPU adapter probe + WebGL2 hardware renderer, `0` console/page errors, `0` network requests, GPU vs No-GPU fallback toggle, Calm/Light/Dark/Look A+B), capture real-GPU screenshots to `Discussions/`, and release `derpy/gpu`.
- **Hardware verification receipt (completed post-seal):** `test_gpu_remakes.js --real-gpu` passed **44/44 checks (0 FAIL)** on real **`AMD Radeon(TM) 8060S Graphics`** (`software_gl=false`, `webgpu=true · amd · rdna-3`, `0` console/page errors, `0` external network requests): V01 `120,000` marks (`0.0–0.3ms`), V03 `200,000` marks (`0.2ms`), V06 `120,000` marks (`0.1ms`), Personal Best `250,000` marks (`0.0–0.2ms`) — **690,000 total real-GPU marks** across all 4 pieces. Visual inspection refined additive `Arcade Neon` alpha calibration (preventing V06 white blowout) and upgraded Personal Best's GPU deck to an obsidian oscilloscope backdrop readable in both Light and Dark themes. Captures & report posted to `Discussions/2026-12-20-blind-remakes-gpu-gemini-derpy.md`.
