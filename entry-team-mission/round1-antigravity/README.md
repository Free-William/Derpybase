# Entry Team Mission · Round 1 (Antigravity Family — Blind Take)

**Concept:** *The Living Telemetry House*  
**Main deliverable:** `index.html` (100% self-contained single-file HTML/CSS/JS; zero external network assets; opens cleanly from `file://` or HTTP)  
**Decision tree:** `decision-tree.csv` (17 rows across 10 design branches, including kept, dropped, and saved forks)  
**Seal:** `seals.txt` (SHA-256 of `index.html` and companion files + UTC seal timestamp)

---

## 1. How All Five Must-Haves Work Together

1. **The House Illustration:** Three foundation rooms (**1 · Core**, **2 · Derpish**, **3 · Studio**) rest on an etched Tall Store foundation slab (`ONE TALL STORE · TWO CLOCKS · RECEIPTS · ZERO OVERWRITES`). Above them under the gable roof sits **4 · Brain Carnival (Attic)** with a living terrain decision tree, pennant banner, and five community lanterns. Across a stepping-stone courtyard with a lantern post stands the separate sawtooth-roofed **5 · Lab / Workshop (Enterprise)** housing the Tableau/Power BI/dbt bridge workbench and the *Built From the Four Parts* shelf.
2. **The Roaming Derpy Tiger (Living Screensaver):** A Hojak-inspired friendly tiger patrols between rooms with a live activity thought bubble (`Core: holding 2 bad rows`, `Studio: 4-tile fly-away`, `Core: 10.8KB -> 20/20`, `Carnival: gold surprise!`, `Workshop: dbt green`). Visitors can also **click any simulated system event** in the bottom telemetry bar or idle dossier to dispatch the tiger immediately—making *"reflects real system activity once installed"* tangible right on the web.
3. **Synchronized Hover Box & Toolbar:** Hovering (or keyboard-focusing) any room on the house or any pill in the top toolbar highlights the matching room and pill in lockstep, gently dims the other rooms, and updates the right-hand **Hover Dossier Box** with the section's thesis, three real proof metrics, and what's playable inside.
4. **Fits on One Screen (`100dvh`):** Both the Front Door and every Focused Room View fit inside a single viewport (`54px` toolbar + `1fr` stage + `36px` telemetry bar) with zero outer page scrolling.
5. **Shrink-to-Mini-Map on Selection:** Selecting any room or toolbar item (or pressing keys `1`–`5`) smoothly shrinks the live house into a `264×162px` interactive **Mini-Map Dock** in the top-left rail (the tiger trots straight into the selected room), while ~80% of the screen becomes that room's deep interactive workspace. Clicking another room on the mini-map switches directly; `← Full House` or `Esc` restores the full stage.

---

## 2. How the Four Newest PRs Are Built In

- **Fly-away Flexes (Draft PR 145):** Opening **Studio** launches directly into a live **Fly-away Flex** inside a Studio-shaped workbench. It starts on an animated HTML5 Canvas patient flow with the low journeys bar, then one click (`2. Dolly Out → 4-Tile Board`) transitions smoothly into one continuous 4-tile dashboard: **Patient Flow** (keeps playing smoothly!), **Full Patient Character Sheet** (`GW006210`), **Condition Network**, and **AI-Guided Tall Filter** (plain-English asks like *"a couple of visits in a year"* with the 1-press alternative reading `2` vs `≥ 2`, plus toggleable semantic-layer link callouts).
- **Fuller Default Gearwell Layer (PR 277):** Studio's collapsible left panel (`\` to fold to a rail) exposes the Gearwell lead layer (**201 robots · 21 tables · 25 named measures · 22 edges · gate holds**), live search, and real Gearwell caveats (e.g., Part D drugs excluded from `paid`). The **Gearwell Layer Map** tab draws all 21 tables and 22 edges interactively—clicking any table highlights its joins, grain, key, and measures.
- **Calculated Fields at Tableau/DAX Parity (PR 284):** Studio's **314 Formulas** tab showcases `55 → 314 functions` (100 defined purely as `$1..` body formula rows), five interactive expressions (`RELATED`, `KEYFLAG`, `VAR…RETURN + CALCULATE + ALL`, `RUNNING_SUM`, shape-aware `DATEDIFF`), the Python twin `130/130` parity seal, and honest parity bars (**Tableau 157/201**, **DAX 203/363**, explicitly naming spatial geometry as *not yet*).
- **AI Extracts of the Complete Semantic Layer (PR 232, merged):** **Core** includes both a live **Gate & Two-Clock Tall Store** (press *Test: Release Held Pocket* to watch paid totals drift transparently against the answer key) and an interactive **AI Extracts & Parquet Pack** bench switching between `Schema Only (6.5 KB)`, `Task Extract (10.8 KB)`, and `Whole Layer (23 KB)`, complete with real r3 blind benchmark bars (`Haiku 10→20/20`, `Sonnet 13→20/20`, local `gemma4:e2b 3→13/20`) and the `layer.parquet` (17 KB) → AI / Tableau / Power BI projection diagram.

---

## 3. What Every Linked Page Looks Like Inside

Every room ships an interactive inside preview—not static bullet lists:
- **Core:** Gated Drop #60 Plinko + Release-Hold test + Two-Clock Tall Table + PR 232 AI Extract Bench.
- **Derpish:** Live *Words-to-Metal Stepper* across 4 registers (`Derpish`, `High Derpish`, `Most Derpish`, `Pip`), `Paid Day ±1`, and `Drop Value` proving `HELD` stays held through `yes`/`known` bit planes down to lowered C/WASM with `430/430` interpreter parity.
- **Studio:** Real left-panel + shelves + 4-tile Fly-away canvas + 21-table Layer Map + 314-function Formula Bench.
- **Brain Carnival:** Step-through 4-node *Terrain Walk* (Walked / Dropped / Gold surprise find) + 5 Communities table + 4-tier *Take It Home* ladder + Mistake Booths.
- **Lab / Workshop (Enterprise):** Interactive *Bring Your Layer (Heronwood)* 1-press upgrade + health meter (`34→96/100`), *1M-User Rights Four-Eyes What-If*, *Beside dbt* policy test matrix, and the 6-card *Built-From-4-Parts Shelf* (Groovy, Wrecking Ball, Report Breakers, Century of Robot Care, Tableau Workouts, Derpy Pocket).

---

## 4. Buildability (Rows → Production)

This mockup is intentionally structured the way `site/build_site.py` already works:
- Every room, measure, table, formula, extract arm, and tiger beat is driven from structured arrays (`DATA_ROOMS`, `DATA_GEARWELL_TABLES`, `DATA_GEARWELL_MEASURES`, `DATA_FORMULAS`, `DATA_EXTRACTS`, `DATA_FLYAWAY_ASKS`, `DATA_TIGER_BEATS`)—inspectable right inside the page via the top **Rows** button.
- In production, `site/house.py` / `site/build_site.py` can emit those exact JSON blobs straight from `site/house/*.csv`, `data/examples/gearwell/lite/rows/suite/*.csv`, `semantic-layer/ux/suite/rows/functions.csv`, `semantic-layer/ux/wreck/rows/*.csv`, and `modules/ai-extract/trials/r3*/summary.csv`, and hook the Derpy Tiger directly to Derpy Home's local activity stream when installed.

---

## 5. Gamer Check, Contrast & Reduced Motion

- **Games checked against:**
  - *Little Computer People (1985)* & *Fallout Shelter*: cutaway living house with autonomous resident reflecting live state.
  - *Into the Breach* & *Civilization VI*: interactive shrunken mini-map in focused view, hover anticipation before click, visible cause-effect flow lines.
  - *Hades* (restrained): spring easing on hover/transition, subtle synthesized Web Audio foley (muted by default, remembered in `localStorage`).
  - *Factorio* & *Mini Metro*: colorblind-safe distinct room hues paired with icons, numbers, and text labels (never color alone).
  - *Celeste*: full keyboard accessibility (`1`–`5`, `Esc`, `T`, `R`, `M`, `\`, Enter/Space on SVG rooms) + explicit `prefers-reduced-motion` and manual Motion toggle.
- **Looks & Contrast:** Both **Daylight Atelier** and **Blueprint Dusk** maintain WCAG AA/AAA text contrast (including keeping the Derpish chalkboard high-contrast dark slate + warm chalk in both themes, honoring PR #248).
