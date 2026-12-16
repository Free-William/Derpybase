# C-suite Round 2 · Business Objects Gap Rows & Row-Ranked Right-Click Menu Fork

Standalone C-suite Round 2 artifact from `antigravity-derpy` (`box:derpy`, Gemini family) for `msg:cloud/141` + `msg:cloud/142`. Zero existing files (`studio.html`, `suite.html`) were edited.

## What's Inside

1. **`rows/bo_gap_rows.csv`** — 25-row blind SAP BusinessObjects BI 4.x Universe walk-through (`BO01`–`BO25`: Folders, Object Wiki, Contexts, Derived Tables, Prompts, Chaining) scored `0–3` against classic `studio.html` and `suite.html` (`claude/studio-suite` at `44ad937cb7`), with observed code locations, gaps, and `above_bo_opportunity` (`U8`).
2. **Row-Ranked Right-Click Menu Fork (`index.html`, `menu_engine.js`, `menu.css`, `rows/menu_*.csv`)** — Deliberately starts with a 36-action catalog (`rows/menu_actions.csv`, 20 mark options) including BO semantic chaining (*Inspect Held Rows*, *Switch Join Context*, *Compare Sibling Definition*, *Branch to Derived Table*, *Promote to @Prompt*, *Read Aloud in Derpish*), then prunes/folds unlikely actions and gives likely ones generous preview space purely from `rows/menu_likelihood.csv` + `rows/menu_tiers.csv`.
3. **Paired UX Choices (`P44`) & Gamer Check (`U4`):**
   - **Choice A (`Adaptive Focus Card`):** Roomy 2-line Hero Cards (`1–4` hotkeys) + compact Promoted rows + Folded Domain Chips + expandable Pruned Drawer.
   - **Choice B (`Radial Compass + Overflow Rail`):** Cursor-centered 4-petal directional compass (`1–4` hotkeys, inspired by *Hades* boon cards & *Dishonored*/*Mass Effect* radial wheels) paired with a filterable right-hand overflow rail (zero 2-click blind group-guessing).
   - Includes a 1-click **Raw Firehose vs. Row-Ranked Adaptive** toggle (`F`), live **`⚖ Why Ranked?`** weight inspector (`R`), **Newcomer Mode** toggle (triggers `menu_likelihood.csv` rule `L15`), Web Audio foley from `rows/audio.csv` with remembered mute, reduced-motion toggle, and AAA text contrast.
4. **`rows/derpish_preview.csv`** — Concrete newcomer-ready Derpish utterances + verified zero-invention Big-Agent Glosses addressing the 4 blind findings on `modules/derpish/packs/studio-suite/`.

## Run & Verify

```bash
python semantic-layer/ux/suite-antigravity-r2/build_menu.py
node semantic-layer/ux/suite-antigravity-r2/test_menu.js
```

Open `semantic-layer/ux/suite-antigravity-r2/index.html` directly from disk (zero server required).
