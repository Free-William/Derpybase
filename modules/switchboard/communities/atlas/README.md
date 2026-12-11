# Village Dispatch & Futures Atlas (`comm:village-atlas`)

Blind community & agent view for decision fork `fork:community-view` (`fork/community-view/antigravity-derpy`).

## How to open in DERPYBase Studio

```bash
python semantic-layer/ux/studio_bridge.py
```

Open `semantic-layer/ux/studio.html#build`, click **Start from a source**, and choose **Communities & Futures Atlas (7 homes)** (or open `semantic-layer/ux/studio.html?source=comm:village-atlas#build` directly).

## Data first, code last

Every view, panel, tool, ADAPT rule, encoding, deutan palette colour, bridge, archetype, and probability-tree branch lives in CSV rows:

- Canonical rows (`../rows/`): `homes.csv`, `profiles.csv`, `voice-grid.csv`, `interpreting.csv`, `tell-apart.csv`, `palette.csv`, `roster.csv`, `self.csv`, `workflow.csv`, `companions.csv`, `portfolio.csv`, `custom-models.csv`, `voices.csv`, `voice-duties.csv`, `voice-rules.csv`.
- Atlas & futures rows (`./rows/`): `workspaces.csv`, `panels.csv`, `tools.csv`, `rules.csv`, `views.csv`, `encodings.csv`, `bridges.csv`, `game_systems.csv`, `archetypes.csv`, `bus_activity.csv`, `community_forecasts.csv` (+ `.sha256`), `community_trials.csv`, `community_reuses.csv`, `build_forecasts.csv` (+ `.sha256`), `build_trials.csv`, `build_reuses.csv`.

Compile & verify rows:

```bash
python modules/switchboard/communities/atlas/build_atlas.py
```

## Four lenses + three dock panels

1. **Constellation** (`1`): 7-home map orbiting The Green with animated interpreting, provenance, and workflow bridges; shape-encoded orbiting residents (circle), free agents (diamond), and companions (square); live box-profile simulation; honest gap markers (`Mend: 0 members · 0 Self`, `Green: no receipt · Hearth interprets`, `Orchard: candidate only`).
2. **Voice & Box Matrix** (`2`): 7 homes × 4 hardware profiles (`small-cpu`, `gpu-desktop`, `big`, `one-cloud`) with Hearth and one-cloud interpreting fallbacks from `interpreting.csv`.
3. **Roster & Workflows** (`3`): All 60 agents, 20 companions, and 33 numbered workflow steps with `check` and `known_bad` callouts, plus Mend's honest empty-state banner.
4. **Probability Tree** (`4`): Branching sealed forecasts, separate linked trials, and hindsight reuses (`WD-20261210-futures`) for both **Team Communities Futures** and **This Build's Own Sealed Process Forecasts**, with live pure-JS SHA-256 seal verification, tamper-catch demo, interactive Brier SSE scoring (preserving `unknown` and `unreachable` branches), and CSV export.

Dock panels: **Home & Agent Inspector** (Self rubric, C15 separation of observed vs coach-only proposed archetypes, read-only grounded packet preview), **Futures Ledger & Scorer**, and **Rows & Rules Behind This**.

## Gamer check & accessibility

- **Games checked against**: *Into the Breach* (tactical glanceable board & consequence preview before action), *Hades* (crisp hover lift, press detent, card state feedback), *Factorio / Mini Metro* (animated directional flow bridges), and *Civilization VI* (1-key lens switching & coverage overlay).
- **Sound & captions**: Wired into Studio's `window.FEEL` cues with a remembered mute toggle (`derpy-va-mute`) and live status captions.
- **Reduced motion**: `@media (prefers-reduced-motion: reduce)` and `[data-feel-motion="still"]` disable all motion and flow animations.
- **Deutan-safe palette & contrast**: Uses `palette.csv` verbatim plus deutan-checked Mend teal (`#0f766e` light / `#2dd4bf` dark; CR 5.47 light / 9.59 dark; min deutan distance 0.132), paired with unique geometric emblems per home and 0 `FEEL.audit()` WCAG contrast errors.

## Verification

```bash
node modules/switchboard/communities/atlas/test_atlas_core.js   # 24/24 passed
node modules/switchboard/communities/atlas/test_studio.js       # 27/27 passed in Chromium
node modules/library/test_studio.js                             # 14/14 passed (no regression)
```
