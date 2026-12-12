# Swatch Hartley (`modules/swatch`)

Swatch is Kite's colour-blind chameleon: checks every shipped palette for WCAG 2 contrast against its background and colour-blind distinguishability (Machado, Oliveira & Fernandes 2009 matrices at severity 1.0, CIE76 Lab distance `>= 12.0` across typical, protan, deutan, and tritan vision).

Standard library only. Every tracked palette lives as rows in `palettes.csv`, verified directly against its live source file so code and registry cannot drift.

## Commands

```bash
# Check any ad-hoc comma-separated palette
python modules/swatch/swatch.py check "#ea580c,#0ea5e9,#d97706" --on "#ffffff"

# Run the CI ratchet gate (fails on any new bad pair, contrast drop, or source drift)
python modules/swatch/swatch.py gate

# Run strict (ignore baseline.csv; fails if any shipped palette has any finding)
python modules/swatch/swatch.py gate --strict

# Print the full Markdown findings table or regenerate findings.csv
python modules/swatch/swatch.py report --format md
python modules/swatch/swatch.py report --format csv --out modules/swatch/findings.csv

# Run unit tests and deliberate breaks (mutations)
python -m unittest modules/swatch/test_swatch.py
python modules/swatch/mutate.py
```

## How the CI gate works

- **`palettes.csv`** lists every shipped palette (`id`, `group`, `name`, `source`, `extract`, `bg`, `min_contrast`, `min_de`, `colours`, `notes`).
- **`baseline.csv`** records the 157 pre-gate findings discovered in the initial audit (`B03`, 2026-12-12) so the gate acts as a ratchet (the same pattern as `tools/core-line/baseline.csv`):
  1. Any **new** contrast failure, duplicate colour, or colour-blind `tell-apart` collision fails CI (`exit 1`).
  2. Any edit to a tracked palette in its source file without updating `palettes.csv` fails CI (`sync` finding, never baselined).
  3. Already-clean palettes (`homes-light`, `homes-dark`, `studio-feel-toy`) have zero baseline rows: any single bad colour or pair fails CI immediately.
  4. Whenever an existing finding is fixed, `swatch.py gate` prints `FIXED ... (remove from baseline.csv)` so the baseline shrinks permanently.
- **`.github/workflows/palette-gate.yml`** runs `swatch.py gate`, `test_swatch.py`, and `mutate.py` on pull requests touching `modules/swatch/**` or any tracked palette source.

## Shipped Palette Audit Findings (2026-12-12, `master@4dbdb781`)

Audited **26 shipped palettes** across Studio, Hybrids, Flows, Groovy, Homes, Tasks, and Campaign: **3 pass cleanly** (`homes-light`, `homes-dark`, `studio-feel-toy`), and **23 carry 157 baselined findings** (`32` contrast, `125` tell-apart: `8` typical, `38` protan, `49` deutan, `30` tritan). Full per-pair rows are in `findings.csv`.

| Palette | Group | Source | Bg | Colours | Worst contrast | Worst delta-E | Contrast fails | Tell-apart fails | Status |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| `studio-viz-8` | studio | `semantic-layer/ux/viz/viz.js` | `#ffffff` | 8 | 2.25:1 | 3.4 (deutan) | 2 | 2 | baseline |
| `studio-app-12` | studio | `semantic-layer/ux/app.html` | `#ffffff` | 12 | 1.32:1 | 3.4 (deutan) | 3 | 9 | baseline |
| `studio-sources` | studio | `semantic-layer/ux/app.html` | `#ffffff` | 5 | 2.79:1 | 2.5 (deutan) | 2 | 1 | baseline |
| `studio-store-10` | studio | `semantic-layer/ux/store_studio_app.html` | `#ffffff` | 10 | 2.25:1 | 7.3 (tritan) | 3 | 8 | baseline |
| `studio-feel-toy` | studio | `semantic-layer/ux/feel/toy.js` | `#ffffff` | 4 | 5.49:1 | 14.9 (deutan) | 0 | 0 | pass |
| `hybrids-kcol-light` | hybrids | `semantic-layer/ux/hybrids/kit.js` | `#ffffff` | 6 | 1.75:1 | 19.2 (tritan) | 2 | 0 | baseline |
| `hybrids-kcol-dark` | hybrids | `semantic-layer/ux/hybrids/kit.js` | `#1b1b22` | 6 | 2.39:1 | 19.2 (tritan) | 2 | 0 | baseline |
| `hybrids-cat-light` | hybrids | `semantic-layer/ux/hybrids/kit.js` | `#ffffff` | 12 | 1.32:1 | 3.4 (deutan) | 3 | 9 | baseline |
| `hybrids-cat-dark` | hybrids | `semantic-layer/ux/hybrids/kit.js` | `#1b1b22` | 12 | 2.39:1 | 3.4 (deutan) | 3 | 9 | baseline |
| `hybrids-payers` | hybrids | `semantic-layer/ux/hybrids/entries/_scene-kit.js` | `#ffffff` | 4 | 2.83:1 | 13.6 (tritan) | 1 | 0 | baseline |
| `hybrids-origin` | hybrids | `semantic-layer/ux/hybrids/entries/_scene-kit.js` | `#ffffff` | 4 | 2.25:1 | 17.2 (tritan) | 2 | 0 | baseline |
| `hybrids-reshape` | hybrids | `semantic-layer/ux/hybrids/entries/scene-reshape.js` | `#ffffff` | 6 | 3.93:1 | 4.8 (protan) | 0 | 4 | baseline |
| `flow-cat` | flow | `modules/bi-plugin/core/flow_rows.js` | `#ffffff` | 10 | 3.06:1 | 1.0 (deutan) | 0 | 11 | baseline |
| `flow-hue` | flow | `semantic-layer/ux/flow/flow.js` | `#ffffff` | 10 | 3.94:1 | 1.6 (deutan) | 0 | 14 | baseline |
| `flow-layers-hue` | flow | `semantic-layer/ux/flow/layers_tab.js` | `#ffffff` | 6 | 3.94:1 | 4.2 (tritan) | 0 | 6 | baseline |
| `groovy-channels` | groovy | `modules/groovy/rows/channels.csv` | `#ffffff` | 9 | 5.30:1 | 2.8 (deutan) | 0 | 10 | baseline |
| `groovy-patterns` | groovy | `modules/groovy/rows/patterns.csv` | `#ffffff` | 4 | 5.30:1 | 10.3 (protan) | 0 | 1 | baseline |
| `groovy-plugin` | groovy | `modules/bi-plugin/core/groovy_rows.js` | `#ffffff` | 6 | 5.30:1 | 5.0 (deutan) | 0 | 4 | baseline |
| `homes-light` | homes | `modules/switchboard/communities/rows/palette.csv` | `#ffffff` | 6 | 3.19:1 | 13.1 (deutan) | 0 | 0 | pass |
| `homes-dark` | homes | `modules/switchboard/communities/rows/palette.csv` | `#211c17` | 6 | 3.26:1 | 16.4 (deutan) | 0 | 0 | pass |
| `switchboard-families` | homes | `modules/switchboard/demo-night/switchboard.html` | `#ffffff` | 5 | 2.94:1 | 1.7 (deutan) | 1 | 1 | baseline |
| `tasks-areas` | tasks | `modules/tasks/rows/areas.csv` | `#ffffff` | 8 | 3.19:1 | 1.7 (deutan) | 0 | 10 | baseline |
| `tasks-lanes` | tasks | `modules/tasks/rows/lanes.csv` | `#ffffff` | 7 | 2.54:1 | 2.9 (tritan) | 1 | 4 | baseline |
| `tasks-people` | tasks | `modules/tasks/rows/people.csv` | `#ffffff` | 11 | 2.15:1 | 0.7 (deutan) | 3 | 11 | baseline |
| `campaign-pal` | campaign | `semantic-layer/campaign/app.html` | `#ffffff` | 12 | 1.32:1 | 3.4 (deutan) | 3 | 9 | baseline |
| `campaign-sources` | campaign | `semantic-layer/campaign/app.html` | `#ffffff` | 5 | 2.25:1 | 8.6 (deutan) | 1 | 2 | baseline |

### Key findings by family

- **Studio (`studio-viz-8`, `studio-app-12`, `studio-sources`, `studio-store-10`, `studio-feel-toy`)**:
  - `studio-viz-8` (`viz.js` `CATS`) has 4 findings: `#56B4E9` (`2.31:1`) and `#E69F00` (`2.25:1`) fall below `3.0:1` on `#ffffff`, and Okabe-Ito rose `#CC79A7` collapses onto cool grey `#8f8f9c` for deutan (`delta-E 3.4`) and protan (`10.4`) vision.
  - `studio-app-12` adds `#F0E442` (`1.32:1` on white) and `#2f8f5b` which collides with `#009E73` even for typical vision (`delta-E 10.0`).
  - `studio-feel-toy` passes `4.5:1` contrast and all four vision types with zero findings.
- **Hybrids (`hybrids-kcol-*`, `hybrids-cat-*`, `hybrids-payers`, `hybrids-origin`, `hybrids-reshape`)**:
  - `K.KCOL` has **zero tell-apart failures** (`min delta-E 19.2`), but uses the same hexes across light (`#ffffff`) and dark (`#1b1b22`) panels, failing contrast on light (`#56B4E9`, `#c3c3cc`) and dark (`#4b3fd1`, `#6b4e9b`).
  - `K.CAT` shares `studio-app-12`'s 9 tell-apart findings plus light/dark contrast failures.
  - `hybrids-payers` has zero tell-apart failures and only one slight contrast miss (`#D08C00` at `2.83:1`).
- **Groovy (`groovy-channels`, `groovy-patterns`, `groovy-plugin`)**:
  - **Zero contrast failures** across all three Groovy palettes (every colour is `>= 5.30:1` on white).
  - `groovy-patterns` has a single near-miss (`#b8401f|#2e7a3c` at `10.3` protan).
  - `groovy-channels` clusters kick (`#b8401f`), snare (`#9a5a00`), and clap (`#7d6a00`) to `delta-E 2.8–5.0` under deutan/protan, and hat/open-hat/shaker (`#2e7a3c`, `#1d7468`, `#22689e`) under tritan.
- **The homes (`homes-light`, `homes-dark`, `switchboard-families`)**:
  - `modules/switchboard/communities/rows/palette.csv` passes cleanly on both light (`#ffffff`) and dark (`#211c17`).
  - Note: `modules/switchboard/switchboard.py:1026` still holds the original 2026-12-04 genesis colours (`#ea580c`, `#0ea5e9`, `#d97706`, `#e11d48`, `#64748b`, `#ca8a04`; 8 findings), overridden on the live bus by `rows/palette.csv`. `modules/switchboard/communities/board.template.html:103` (`MAKER_COL`, 22 model-maker colours) is an uncurated rainbow (57 findings) excluded from the gate until makers share a smaller grouped palette.
- **Tasks (`tasks-areas`, `tasks-lanes`, `tasks-people`)**:
  - `tasks-people` still carries pre-Swatch guild hexes (`skye=#0ea5e9`, `wick=#ca8a04`, `ember=#e11d48`) instead of `palette.csv`'s light values.

### Swatch-verified clean candidates (for follow-up PRs)

These candidates were checked with `swatch.py check ... --on "#ffffff"` and return **0 findings** across WCAG `3.0:1` contrast and all four vision types (`delta-E >= 12.0`):

- **Studio 8 colours (`studio-viz-8`)**: `#4b3fd1,#2188c4,#9e7400,#158f55,#d14d96,#004c7a,#a83300,#52525c` (preserves `#4b3fd1` accent and all 8 semantic hue slots).
- **Groovy 4 patterns (`groovy-patterns`)**: `#4b3fd1,#b8401f,#1d7a52,#93378a` (shifts only Lift `#2e7a3c -> #1d7a52`).

*(Consulted: Kite / Swatch Hartley for palette rubric, Workshop / Rivet for known-bad tests and mutation gate, Lantern / Wick for tidy rows and exact source citations.)*
