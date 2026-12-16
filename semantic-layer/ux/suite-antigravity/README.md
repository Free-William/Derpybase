# DERPYBase Studio Suite + Demo Gallery (`C-suite` Blind Fork — Antigravity / Gemini Family)

Standalone, zero-CDN, row-driven redesign splitting Studio into:
1. **Clean, uncluttered Authoring Suite** (`index.html`, default view): the active visualization stays centered and visible (≥75–85% of viewport); tools live on the right edge and pop out only on demand.
2. **Constellation Lens** (`index.html?view=constellation`, U8 above Tableau/Power BI single-sheet baseline): live multi-chart bento showing *every* fitting visualization for the selected dataset simultaneously, with 1-click promotion into the Suite.
3. **Separate, Larger Demo Gallery** (`gallery.html` or `index.html?view=gallery`): 24 live real-SVG data stories across 8 datasets and 14 chart types inspired by Tableau Public, Power BI Data Stories, and r/dataisbeautiful, each openable in either paired UX choice.

## Key Capabilities (All Row-Driven)

- **Theme-Immune Auto-Hiding Top Anchor**: Hover the top edge, click the slim peek handle, or press `Alt+M`. Uses isolated safe-chrome tokens so even the intentionally wild `Fever Dream` CRT/tilted stress theme cannot break readability or navigation. Press **`Alt+Shift+R`** (or click **Rescue Clean UX**) to snap back to Paper Studio + Atelier Rail **without losing dataset, chart bindings, filters, or Layer 2**.
- **Two Heavily Varied UX Choices (P44, `rows/ux_modes.csv`)**:
  - **Atelier Rail (`?ux=atelier_rail`)**: Minimal 48px floating right icon spine opening calm translucent slide-over drawers (`Paper Studio` / `Obsidian Slate`).
  - **Kinetic Command Deck (`?ux=kinetic_deck`)**: Floating right HUD shelf chips + live animated SVG **Flow Wires** + magnetic **Spatial Canvas Drop Zones** (drop fields directly onto X-axis, Y-axis, Color Legend, Layer 2 Ribbon, or Filter).
- **Dataset Row Contract (`rows/datasets.csv` + `rows/fields.csv` + `data/<id>.csv`)**:
  - Exact `fields.csv` schema: `dataset,field,kind,label,unit,about` with `kind ∈ {dim, measure, time, geo, parent, label}`.
  - Pure row-driven compatibility engine (`computeFittingViz`) matches `rows/fields.csv` kinds against `rows/viz_types.csv` with zero hardcoded dataset checks.
  - Built-in **Contract Swapper** (`Source & Contract ⓘ` drawer) lets any judge or fork load external `datasets.csv` + `fields.csv` + `data/*.csv` files live in the browser.
- **Scale & Usability Floor (U5)**: Includes `wide_telemetry_320` (**320 typed fields across 6 semantic layers**) with instant search, kind filter chips, collapsible layer groups, pinned hotbar favorites, right-click & `Shift+F10` keyboard context menus, `Ctrl+Z` / `Ctrl+Y` undo/redo, and drop-refusal feedback with 1-click fixes.
- **Gamer Check (U4)**: Checked against *Factorio* (inventory filter chips, pinned hotbar, animated flow wires), *Hades* (crisp micro-feedback, zero dead clicks), *Civilization VI* (center stage canvas + right collapsible drawers), *Balatro* (tactile drag-and-snap + optional procedural Web Audio from `rows/audio.csv` with remembered mute), and *Monument Valley* (uncluttered Atelier breathing room). Full `prefers-reduced-motion` + manual Calm toggle + live WCAG contrast readout.

## Build & Verify

```bash
python semantic-layer/ux/suite-antigravity/build_suite.py
node semantic-layer/ux/suite-antigravity/test_suite.js
```
