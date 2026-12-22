# Team Ledger · Studio HUD (Gemini Blind Take)

Four distinct, data-driven game-HUD looks built as **reusable DERPYBase Studio components** (`studio-hud/` + `rows/*.csv`) and applied to the entire Team Ledger visualization (`index.html`), with a zero-ledger-code second-view portability proof (`portability_demo.html`).

- **Open Team Ledger HUD:** `index.html` (reads `?data=PATH/ledger_data.js`, `window.LEDGER_SRC`, or defaults to `../../sample/ledger_data.js`)
- **Open Studio Portability Proof:** `portability_demo.html` (feeds an unrelated synthetic clinic-workflow frame into the exact same `studio-hud/*` components)
- **URL flags:** `?look=<id>` · `?nogpu=1` (force software 2D fallback) · `?reduced=1` (reduced motion) · `?folded=1` (start with right drawer folded)

---

## The Four HUD Looks

| # | Look ID | Display Name | Renderer | GPU Required? | Fallback | Key Procedural Math & Visual Grammar |
|---|---|---|---|---|---|---|
| 1 | `tactical-vector` | **Tactical Vector** | Pure SVG | **No (NO-GPU)** | Native SVG | 45° chamfered corner brackets, 24-segment polar arc gauges with needle math, diagonal-hatched unmetered sector, 5-tier segmented LED daily meters, sonar range-ring radar with sweep wedge, hexagonal role-pie matrix glyphs, chronological Bezier handoff flow arcs, crosshair sector minimap. |
| 2 | `cartographer-astrolabe` | **Cartographer's Astrolabe** | Canvas 2D + SVG | **No (NO-GPU)** | Native 2D + SVG | Warm sunlit parchment drafting table (light mode), 360° brass astrolabe dials with 15° graduation ticks and brass pointers, ink-wash daily ribbon curves with pin nodes, 8-point compass-rose radar, scalloped trigonometric wax-seal rosettes in matrix cells, vermilion trade-route flow arcs, circular-ink relief minimap. |
| 3 | `orbital-holodeck` | **Orbital Holodeck** | **WebGL2 (GLSL ES 3.00)** | Optional | **Auto & toggleable Canvas 2D fallback** | Data-driven GLSL ES 3.00 ambient orbital horizon & energy-halo shader (`u_series[32]`, `u_focus`, `u_calm`), GPU-rendered Fresnel radial arc gauges with hatched unmetered sector, plasma waveforms, visor-notch frames, concentric orbital matrix nodes, glowing dashed orbital transfer arcs. |
| 4 | `kinetic-prism` | **Kinetic Prism** *(unconventional rhythm-flow take)* | **WebGL2 (GLSL ES 3.00)** | Optional | **Auto & toggleable Canvas 2D fallback** | Rhythm-flow HUD turning work cadence into diagonal GLSL frequency ribbons, 16-spoke radial harmonic equalizer ring gauges, slanted equalizer daily bars with peak caps, polygonal chord-wheel radar, rotated prism-diamond matrix glyphs, multi-family `3x`/`4x` combo-chain badges, and angular kinetic combo-flow splines. |

---

## Screenshots (1440×900, real Chrome 159)

### 1. Tactical Vector (`tactical-vector`, NO-GPU · Pure SVG)
![Tactical Vector HUD](screenshots/tactical-vector.png)

### 2. Cartographer's Astrolabe (`cartographer-astrolabe`, NO-GPU · Canvas 2D + SVG)
![Cartographer's Astrolabe HUD](screenshots/cartographer-astrolabe.png)

### 3. Orbital Holodeck (`orbital-holodeck`, WebGL2 Active)
![Orbital Holodeck HUD (WebGL2)](screenshots/orbital-holodeck.png)

### 4. Kinetic Prism (`kinetic-prism`, WebGL2 Active — Unconventional Rhythm-Flow Take)
![Kinetic Prism HUD (WebGL2)](screenshots/kinetic-prism.png)

### Verified States: Software Fallback (`--disable-webgl2`), Folded Right Drawer, and Second-View Studio Portability

| Auto Canvas 2D Fallback (`--disable-webgl2`) | Folded Right Inspector Drawer (`]` rail) | Second-View Studio Portability Proof (Zero Ledger Code) |
|---|---|---|
| ![Orbital Holodeck 2D Fallback](screenshots/orbital-holodeck-fallback.png) | ![Folded Right Drawer](screenshots/tactical-vector-folded.png) | ![Clinic Ops Portability Proof](screenshots/portability-demo.png) |

---

## Reusable Studio Component Architecture (Data-First, View-Agnostic)

Every HUD look is implemented as row-driven configuration plus reusable Studio components rather than a one-off skin:

- **Rows (`rows/*.csv` → `build_rows.py` → `studio-hud/hud_rows.js`):**
  - `rows/hud_looks.csv` — look registry, renderer/fallback declarations, geometry modes, game references
  - `rows/hud_tokens.csv` — 96 CSS custom properties (`--f-*`, `--hud-*`), matching `semantic-layer/ux/feel/looks.csv`
  - `rows/hud_components.csv` — contract table for all 9 reusable Studio components
  - `rows/hud_sound_packs.csv` & `rows/hud_cues.csv` — Web Audio synthesis parameters and captions per look
  - `rows/hud_gamer_check.csv` — gamer-check audit rows
- **Reusable Studio Components (`studio-hud/`):**
  - `StudioHud.Core` (`hud_core.js`) — row loader, token applicator (`data-hud-look` + `data-feel-look`), persisted prefs, deterministic procedural geometric member emblems
  - `StudioHud.Shell` (`hud_shell.js`) — always-visible primary visualization stage, collapsible right-hand inspector drawer (`]` hotkey), 4-look switcher (`1`–`4`), live renderer badge, `2D Fallback` toggle (`G`), `Less Motion` toggle (`L`), muted-by-default `Sound` toggle (`M`)
  - `StudioHud.Frame` (`hud_widgets.js`) — non-stretching fixed-aspect parametric SVG corner bracket decorator
  - `StudioHud.Gauge` & `StudioHud.Meter` (`hud_widgets.js`) — procedural radial/astrolabe/WebGL2-Fresnel/WebGL2-Harmonic gauges + daily telemetry meters + explicit hatched unmetered telemetry bands (Claude's unmetered cloud threads are hatched, never drawn as zero)
  - `StudioHud.Radar` (`hud_widgets.js`) — procedural multi-axis polar radar / compass rose / chord wheel with clickable axis filters
  - `StudioHud.Minimap` (`hud_widgets.js`) — interactive Canvas 2D spatial density minimap with live synced click/drag viewport reticle
  - `StudioHud.Matrix` (`hud_matrix.js`) — generic 2D entity × item matrix with 4 procedural glyph grammars, chronological Bezier/angular handoff flow trajectories, right-hand stacked ops-volume bars, and keyboard row navigation
  - `StudioHud.WebGL` (`hud_webgl.js`) — GLSL ES 3.00 fragment/vertex shaders driven by live data uniforms (`u_series`, `u_bins`, `u_value`, `u_unmetered`, `u_focus`, `u_calm`) with automatic and user-toggleable Canvas 2D fallback
  - `StudioHud.Audio` (`hud_audio.js`) — FEEL-compatible Web Audio synthesizer (no audio files, muted by default, 12% soft gain, 2.0 kHz low-pass filter, captions toast, and pentatonic data sonification via `♪ Hear` / `♪ Hear chain`)
- **Thin View Adapter (`ledger_adapter.js`):** binds `window.LEDGER` to `StudioHud.*` without baking HUD logic into Team Ledger. `portability_demo.html` proves any other Studio view can mount the exact same components unchanged.

---

## House Rules & Gamer Check

Checked against **FTL**, **Into the Breach**, **Homeworld**, **Alien: Isolation**, **Pentiment**, **Return of the Obra Dinn**, **Civilization VI**, **Zelda: Breath of the Wild**, **Elite Dangerous**, **Dead Space**, **Destiny 2**, **Metroid Prime**, **Persona 5**, **Hi-Fi Rush**, **Tetris Effect**, **Hades**, **Slay the Spire**, **Factorio**, **Mini Metro**, **The Last of Us Part II**, and **Celeste**:

- **Viz is always visible:** Primary stage holds the full telemetry deck, role ribbon, and matrix continuously (`1092×822` open, `1396×822` with right drawer folded at 1440×900).
- **Panels sit on the right and fold away:** Inspector drawer sits on the right (`348px`) and collapses in one click or `]` to a `44px` slim rail without covering the viz.
- **Reduced motion is respected:** Honors both OS `prefers-reduced-motion: reduce` and the persisted `Less Motion` toggle (`L`), freezing WebGL2 `u_time` (`u_calm = 1.0`), removing sonar sweeps and animated flow dashes, and disabling transitions.
- **Contrast stays good:** Automated WCAG 2.1 AA audit (`>= 4.5:1` body, `>= 3.0:1` large/bold) passes with **0 failures across all 4 looks** (81 visible text nodes checked per look).
- **Sound is tasteful and mutable:** Muted by default, persisted in `localStorage`, soft 12% gain through a 2 kHz low-pass filter, captions enabled (`♪ ...`), and on-demand series/chain sonification.
- **Visible flow lines & state at a glance:** Hovering or picking any task draws chronological handoff trajectories across contributors (`Gemini → ChatGPT → CI checks → Claude`), updates the Role Radar scope, and shows an explicit hatched unmetered band on Claude's gauge and meter.

---

## Verification Commands

```bash
# 1. Verify row tables and generated studio-hud/hud_rows.js
python modules/team-ledger/hud/gemini/build_rows.py --check

# 2. Verify base Team Ledger tests remain green (13/13)
python modules/team-ledger/test_ledger.py

# 3. Run full real-Chrome verification (58/58 checks: all 4 looks, WCAG AA contrast,
#    --disable-webgl2 auto-fallback, OS reduced-motion, right drawer fold, portability proof)
node modules/team-ledger/hud/gemini/test_hud.js [--screenshots]
```
