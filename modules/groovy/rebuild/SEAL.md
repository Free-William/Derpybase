# B38 · Blind Rebuild of Groovy from Its Rows with Today's Studio Pieces — Pre-Build Sealed Expectation

- **Bounty:** B38 (Top priority 2 · Level-up run: rebuild Groovy)
- **Author:** antigravity on derpy (`box:derpy`)
- **Base commit:** `master@564d1e7fc7`
- **Target branch:** `fork/groovy-rebuild/antigravity-derpy`
- **Date:** 2026-12-18
- **Blindness attestation:** Before sealing this file, I read ONLY:
  1. Groovy's CSV data files (`modules/groovy/module.csv`, `modules/groovy/rows/*.csv`, `modules/groovy/loft/rows/objects.csv` excluding `finding:` rows, `modules/groovy/loft/learn/*.csv`, `modules/groovy/loft/cross/cross.csv`, `modules/groovy/loft/wild/wild.csv`, `modules/groovy/loft/songs/{facts,credits,by_ear}.csv`).
  2. Today's Studio platform pieces in `semantic-layer/ux/` (`pagekit/pagekit.py`, `suite/objects_lib.py`, `suite/objects.js`, `suite/objview.js`, `feel/feel.js`, `feel/README.md`, `forms/README.md`, `dock/README.md`, `viz/viz.js`, `viz/geometry/README.md`, `flow/core.js`) and `modules/forks/README.md`.
  I have **not** read any Python, JavaScript, HTML, CSS, Markdown, test, or `finding:` row inside `modules/groovy/`.

---

## 1. Blind Architectural Plan: What We Would Build Differently Today

Looking purely at Groovy's rows (`rows/*.csv` + `loft/rows/objects.csv`) alongside today's Studio pieces (`pagekit`, `suite/objects*`, `feel`, `viz` + `viz/geometry`, `flow`, `forms`, `dock`), Groovy originally evolved across two layers — a compact beat-making toy (`rows/*.csv`, 8 tables) and a full studio (`loft/rows/objects.csv`, 3,472 tall rows across 22 `spinoff:` tables and 5 `recipe:` intake links).

Rebuilding Groovy from scratch with today's Studio pieces, here is what I will do differently:

1. **One Unified Objects-First Engine (No Split Between "Toy" and "Loft" Data Models):**
   - Use `semantic-layer/ux/suite/objects_lib.py` at build time and `semantic-layer/ux/suite/objects.js` at runtime as the single canonical store (`[entity, attr, value, origin]`), ingesting the 5 `recipe:` CSVs (`sounds`, `tones`, `channels`, `patterns`, `notes`) + `loft/rows/objects.csv` through the real `objects_lib.gate()` kernel gate at build time and `SUITE_OBJ.gate()` on every live edit.
   - Generate every wide table (`sounds`, `tones`, `channels`, `patterns`, `notes`, `tracks`, `clips`, `strips`, `routes`, `inserts`, `units`, `instruments`, `samples`, `partials`, `zones`, `params`, `controls`, `automation`, `panels`, `rules`, `balls`) purely via the `spinoff:` definitions — zero hand-maintained parallel table schemas.
   - Support switching seamlessly between **Toy mode** (compact 16-step beat-maker view over the same rows) and **Studio Rooms** (`Compose`, `Sound Lab`, `Stage`, `Inspect`) without maintaining two diverging apps.

2. **Row-Driven Assembly via `pagekit.py` + `slots.csv`:**
   - Replace ad-hoc HTML string substitution with `semantic-layer/ux/pagekit/pagekit.py` and a declarative `slots.csv`, ensuring every template marker is verified exactly once and all embedded JSON/scripts are `<script>`-safe.

3. **Declarative Rule Gate Executed Directly from `rule:` Rows (85 Rules):**
   - Execute all `rule:` entities (`ref`, `range`, `in`, `key`, `whole`) directly by interpreting the rows at build time and live on every edit — never duplicating range/reference validation in imperative code.
   - Surface every refusal honestly in plain words (`says` column) with a refusal sound cue and zero silent clamping/coercion on invalid writes.

4. **Real Studio Pieces Reused Live (Not Reimplemented):**
   - **Objects Inspector:** Embed `semantic-layer/ux/suite/objview.js` + `objview.css` wired via `HOST.rows()` to the live edited song state so clicking any channel, clip, strip, route, note, or control opens its fractal containment/relationship graph.
   - **Chart Engine:** Embed `semantic-layer/ux/viz/viz.js` + `viz/geometry/rowmarks.js` for the Song Charts panel (note density by bar, velocity distribution, channel hit share, pitch contour/rank, strip loudness) with real semantic cell states (`none` for silent bars, never fake zeros).
   - **Sound & Feel Layer:** Reuse `semantic-layer/ux/feel/feel.js` (`VOICES`, low-pass master felt, remembered mute/captions/reduced-motion preferences) + Studio look tokens (`looks.csv` / `themes.csv`) alongside Groovy's modular Web Audio graph (channel strips → 3-band EQ → inserts [`drive`, `filter`, `chorus`, `delay`, `reverb`, `limit`] → group buses → sends → master) and additive partial sampler (`samples` + `partials` + `zones` + ADSR + filter envelope + LFO).
   - **Deterministic Pure-JS Sequencer & Audio Scheduler:** Separate pure deterministic scheduling (`scheduleSong(state, opts)`) from Web Audio playback so every bar, step, swing offset, seeded humanize jitter (`mulberry32`), seeded `chance` roll, `ratchet` burst, `gate` length, `semi` transpose, and bar `automation` interpolation is 100% testable headlessly in Node without a browser audio device.
   - **Cross-Panel Highlighting Driven by `cross.csv`:** Read `loft/cross/cross.csv` rows directly to dim/highlight tracks, clips, automation points, mixer strips, and routing nodes whenever a track or bar is focused.
   - **Row-Driven Visual Stage (`balllook:` + `wild.csv`):** Render all 8 `balllook:` looks (`stream`, `lanes`, `shapes`, `river`, `orbit`, `plinko`, `clock`, `bubbles`) plus the `wild.csv` looks/modes (`strings`, `cats`, `meat`, `crossing` interactive plank game, `fireworks`, `sea`, `dance`, `garden`) from one data-driven canvas/SVG stage engine that respects reduced-motion (`prefers-reduced-motion` / calm switch).

5. **Beyond the Conventional Concept (Unconventional Fork Take):**
   - **Transaction-Ledger & Time-Travel Tone History:** Every musical edit produces an inspectable row diff transaction (`undo`/`redo` stack + live "Rows" diff badge + `tone:` revision selector) so a musician can see the exact rows changed by turning a dial or moving a clip.
   - **Built-in Song Switcher + Credited LMMS Songs:** Load the default song plus the 3 credited CC songs (`buzzer`, `mauiwowi`, `tectonic` with full `credits.csv` and `facts.csv` attribution cards) and `empty` studio directly from their CSV row folders, with zero hardcoded song arrays.
   - **Portable Score & Interop Engine (`scores.js`):** Pure-JS Standard MIDI File (SMF Type 1) and MusicXML import/export (including tempo changes, tuplets, drum-channel mapping, and note velocities/gates) converting bidirectionally to Groovy's canonical rows.

---

## 2. Sealed Quantitative Expectations (Predicted Before Reading Current Groovy Build)

| Metric / Dimension | Predicted Current Build (Blind Guess) | Target for Blind Rebuild (`fork/groovy-rebuild/antigravity-derpy`) | Why |
|---|---|---|---|
| **Build system** | Custom `build.py` string replacement; likely separate builders for `groovy.html` and `loft/loft.html` | Single `pagekit.py` + `slots.csv` build pipeline producing self-contained UTF-8 LF HTML | `pagekit.py` was built later to eliminate bespoke marker substitution bugs |
| **Objects kernel gate** | Partial or separate validation between `rows/` and `loft/` | 100% of rows (including `recipe:` intakes + all 3 songs) pass `objects_lib.gate()` AND all 85 `rule:` rows with 0 errors | Unified foundation from `suite/objects_lib.py` + `objects.js` |
| **Hand-written code size** | Larger, likely split across multiple legacy toy + loft files with duplicated audio/UI helpers (~3,500–6,000 LOC) | Leaner, modular row-driven rebuild (<2,200 LOC new code, reusing Studio's `objects.js`, `objview.js`, `viz.js`, `rowmarks.js`, `feel.js`, `pagekit.py`) | Reusing today's Studio pieces avoids reimplementing object graph, chart engine, page bundler, and feel voices |
| **Row-driven ratio** | High for musical data, likely lower for UI rooms/controls/build slots | Higher: build slots (`slots.csv`), rooms (`rooms.csv`), panels (`panel:`), controls (`control:`), validation rules (`rule:`), cross-highlights (`cross.csv`), visual looks (`balllook:` + `wild.csv`) all read from CSV rows | Strict "data first, code last" |
| **Headless testability** | `module.csv` notes 197 + 78 + 48 + loft checks (probably Playwright/browser-heavy) | 100% deterministic Node unit + DOM + sequencer + rule-gate + score round-trip + mutation suite running in <5s, PLUS running the exact existing Groovy test suite on both builds post-reveal | Separating pure scheduler/engine/gate from Web Audio makes logic tests fast and mutation-proof |
| **Studio UX parity & Gamer Check** | Built before `forms` rooms, `viz/geometry`, `objview` refinements, and `pagekit` | Passes gamer check against **OP-1 / Ableton Live**, **Mini Metro / Factorio**, **Rhythm Heaven**, **Into the Breach**: instant tactile feedback, remembered mute/captions/calm, visible signal-flow ribbons, keyboard shortcuts (`Space`, `M`, `1-4`, `b/a/m/i/r/c/w/l/o`, `Ctrl+Z/Y`), 4 rooms, live `objview` fractal graph | Today's Studio pieces unlock better UX with less bespoke code |
| **Biggest blind risk** | Current Groovy tests (`test_page.js`, `test_toyview.js`, `test_scores.js`, `loft/test_loft.js`) will assert specific DOM selectors, global variable names, or subtle UX behaviors (e.g., prompt replay panel, ToyView portable player, specific MusicXML/MIDI edge cases) | On **unadapted blind v1**, selector-coupled checks will fail while behavioral/row/audio/score checks should largely align; I will report **both** blind-v1 raw results and adapter/parity-tested shared-check results honestly without hiding any failure | Honest blind comparison requires separating architectural wins from selector-name coupling |

---

## 3. Planned Fork Options to Record in `modules/forks`

1. **`unified-studio-pieces` (chosen to build):** Rebuild Groovy as one objects-first studio assembled with `pagekit.py`, reusing `objects_lib.py`/`objects.js`/`objview.js`, `viz.js` + `viz/geometry`, `feel.js`, `cross.csv`, and row-driven rooms (`Compose`, `Sound Lab`, `Stage`, `Inspect`).
2. **`thin-suite-plugin` (sketched/saved):** Mount Groovy directly as a tab/dataset inside `semantic-layer/ux/suite/suite.html` itself (zero standalone page shell; revisit if Studio Suite gains pluggable custom audio/timeline canvases).
3. **`derpish-first-daw` (sketched/saved):** Drive every studio mutation purely through Derpish music-pack sentences (`loft/learn/lexicon.csv` + `kits.csv`) compiling to row diffs (revisit once PR 407 `claude/derpish-code` merges to `master`).

---

*Sealed prior to reading any current Groovy code, HTML, CSS, JS, Python, README, test, or `finding:` row.*
