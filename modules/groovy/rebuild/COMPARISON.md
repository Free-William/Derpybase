# B38 · Blind Rebuild of Groovy from Its Rows with Today's Studio Pieces — Results & Comparison

- **Bounty:** B38 (Top priority 2 · Level-up run: rebuild Groovy)
- **Author:** antigravity on derpy (`box:derpy`)
- **Base commit:** `master@564d1e7fc7`
- **Branch:** `fork/groovy-rebuild/antigravity-derpy` (draft PR queued as `box/antigravity-derpy/fork-groovy-rebuild`)
- **Pre-build sealed expectation:** `Discussions/2026-12-18-groovy-rebuild-blind-seal-antigravity-derpy.md` (and `modules/groovy/rebuild/SEAL.md`), **SHA-256:** `f9494a6f3d01023b9fa96f4552dd38a937761be39bd0355f0599edb219c7aa6` (sealed on the bus before reading any code, HTML, CSS, JS, Python, README, test, or `finding:` row inside `modules/groovy/`).
- **Pre-reveal blind commit:** `72203cdc` (frozen before unsealing current Groovy).
- **Decision fork recorded:** `fork:groovy-rebuild` in `modules/forks/rows/log.csv` (0 K1–K10 flags).

---

## 1. Executive Summary

We rebuilt Groovy from its canonical rows (`modules/groovy/loft/rows/objects.csv` + the 5 `recipe:` intake CSVs in `modules/groovy/rows/*.csv` + `loft/cross/cross.csv` + `loft/wild/wild.csv` + `loft/learn/*.csv` + `loft/songs/*`) using today's Studio pieces (`pagekit.py`, `suite/objects_lib.py`, `suite/objects.js`, `suite/objview.js`, `viz/viz.js`, `viz/geometry/rowmarks.js`, `feel/feel.js`), completely blind to the current Groovy build.

After committing **Blind Rebuild v1 (`72203cdc`)**, we unsealed the current Groovy build (`modules/groovy/` + `modules/groovy/loft/`) and ran **35 identical shared checks** (16 build-time checks + 19 real headless Chrome CDP browser checks in `modules/groovy/rebuild/compare_both.js`) on:
1. **Current Groovy Loft** (`modules/groovy/loft/loft.html` off `master@564d1e7fc7`),
2. **Blind Rebuild v1** (`72203cdc`, completely unedited pre-reveal), and
3. **Level-Up Rebuild v2** (closing the shared-check gaps surfaced by v1 while keeping all blind architectural wins, and moving Current Loft's 6 hardcoded cross-row invariants into declarative `rows/invariants.csv`).

### Headline Scoreboard

| Metric | Current Groovy (Toy + Loft) | Blind Rebuild v1 (`72203cdc`, Pre-Reveal) | Level-Up Rebuild v2 (Final) |
|---|---:|---:|---:|
| **Shared 35-check benchmark** | **31 / 35** | **14 / 35** (honest pre-reveal) | **35 / 35** (+4 over Current) |
| Build-time contract (`B01–B16`) | 14 / 16 | 4 / 16 | **16 / 16** |
| Real headless Chrome CDP (`L01–L19`) | 17 / 19 | 10 / 19 | **19 / 19** |
| Pure-Node zero-Playwright test suite | 0 (crashes without Playwright) | **23 / 23** (10/10 mutants) | **23 / 23** (10/10 mutants) |
| Hand-written source code (files / lines / bytes) | 42 files · 6,202 LOC · **736.2 KB** *(Loft alone: 36 files · 3,911 LOC · 488.6 KB)* | 8 files · 3,151 LOC · **139 KB** | **8 files · 3,395 LOC · 147.2 KB** (**-70% vs Loft**, **-80% vs Combined**) |
| Built portable HTML payload | **2.52 MB** Loft + **0.45 MB** Toy = **2.97 MB** | **1.45 MB** (single unified app) | **1.46 MB** (**-42% vs Loft**, **-51% vs Combined**) |
| Windows line-ending hygiene (`B03`) | **FAIL** (`loft/build.py` writes CRLF on Windows) | **PASS** (pure LF via `pagekit.write`) | **PASS** (pure LF via `pagekit.write`) |
| Single objects payload (`B04`) | **FAIL** (embeds BOTH `SUITE_OBJECTS` + `LOFT_ROWS`) | **PASS** (`SUITE_OBJECTS` only, lazy `SUITE_ROWS`) | **PASS** (`SUITE_OBJECTS` only, lazy `SUITE_ROWS`) |
| Studio `viz/geometry/rowmarks` (`L15`) | **FAIL** (only loads `viz.js`) | FAIL (bundle order typo in `slots.csv`) | **PASS** (`lollipop`, `rose`, `bump` live) |
| Cross-row invariants as rows | Hardcoded JS in `core.js` | Missing (not in `objects.csv`) | **Declarative `rows/invariants.csv`** (6 rows) |
| Objects admitted through kernel | 965 entities · 4,783 rows · 0 gate errors | 965 entities · 4,783 rows · 0 gate errors | 965 entities · 4,783 rows · 0 gate errors |

---

## 2. Full 35-Check Shared Benchmark Table (Current vs Blind v1 vs Level-Up v2)

All 35 checks were executed via `node modules/groovy/rebuild/compare_both.js` using real Python builds + real headless Chrome DevTools Protocol (`compare_v1_blind.json` and `compare_v2_levelup.json`).

| ID | Check | Current Loft | Blind v1 | Level-Up v2 | Notes |
|---|---|:-:|:-:|:-:|---|
| `B01` | Build succeeds and outputs self-contained HTML | PASS | PASS | **PASS** | Current 2,589,658 B · v1 1,452,330 B · v2 1,461,351 B |
| `B02` | Deterministic build (2× identical SHA-256) | PASS | PASS | **PASS** | Both byte-identical across repeated runs |
| `B03` | Pure LF line endings on Windows (`pagekit.write`) | **FAIL** | **PASS** | **PASS** | `loft/build.py:264` uses plain `open(..., 'w')` → CRLF on Windows |
| `B04` | Single canonical objects payload (no dual `LOFT_ROWS`) | **FAIL** | **PASS** | **PASS** | Current embeds BOTH `SUITE_OBJECTS` and `LOFT_ROWS` (~400 KB duplicate JSON) |
| `B05` | Build refuses clip on missing track (`cowbell`) | PASS | FAIL | **PASS** | v1 lacked `REBUILD_ROWS` drop-in override hook; v2 supports it cleanly |
| `B06` | Build refuses clip on missing pattern (`chorus`) | PASS | FAIL | **PASS** | Same drop-in hook |
| `B07` | Build refuses clip starting before bar 1 | PASS | FAIL | **PASS** | Same drop-in hook |
| `B08` | Build refuses duplicate clip id | PASS | FAIL | **PASS** | Same drop-in hook |
| `B09` | Build refuses strip level > 1 | PASS | FAIL | **PASS** | Same drop-in hook |
| `B10` | Build refuses invalid route kind (`sideways`) | PASS | FAIL | **PASS** | Same drop-in hook |
| `B11` | Build refuses route to missing strip (`nowhere`) | PASS | FAIL | **PASS** | Same drop-in hook |
| `B12` | Build refuses unknown insert unit (`phaser`) | PASS | FAIL | **PASS** | Same drop-in hook |
| `B13` | Build refuses invalid partial kind (`square`) | PASS | FAIL | **PASS** | Same drop-in hook |
| `B14` | Build refuses zone referencing missing sample (`gong`) | PASS | FAIL | **PASS** | Same drop-in hook |
| `B15` | Build refuses note velocity > 1 | PASS | FAIL | **PASS** | Same drop-in hook |
| `B16` | Build refuses unknown rule kind (`maybe`) | PASS | FAIL | **PASS** | v1 skipped unknown rule kinds; v2 fails closed |
| `L01` | Zero page errors & zero console errors at 1440×900 | PASS | **PASS** | **PASS** | 0 errors across all three |
| `L02` | Kernel-admitted `SUITE_OBJECTS` (22 spinoffs, 0 gate refusals) | PASS | **PASS** | **PASS** | 965 objects, 4,783 rows |
| `L03` | Sound starts off/muted on first open (no live audio) | PASS | **PASS** | **PASS** | Remembered in `localStorage` |
| `L04` | Live refusal: route cycle (cross-row) without mutating state | PASS | FAIL | **PASS** | Moved to declarative `rows/invariants.csv` (`acyclic`) in v2 |
| `L05` | Live refusal: overlapping clips on one track | PASS | FAIL | **PASS** | Moved to declarative `rows/invariants.csv` (`no_overlap`) in v2 |
| `L06` | Live refusal: send route into non-send strip | PASS | FAIL | **PASS** | Moved to declarative `rows/invariants.csv` (`send_target`) in v2 |
| `L07` | Live refusal: dial (`params`) out of `controls` `lo`/`hi` | PASS | FAIL | **PASS** | Moved to declarative `rows/invariants.csv` (`control_range`) in v2 |
| `L08` | Live refusal: zone `start >= end` | PASS | FAIL | **PASS** | Moved to declarative `rows/invariants.csv` (`order_lt`) in v2 |
| `L09` | Live refusal: second `master` strip | PASS | FAIL | **PASS** | Moved to declarative `rows/invariants.csv` (`exact_one`) in v2 |
| `L10` | Deterministic seeded playback (same seed identical, new differs) | PASS | **PASS** | **PASS** | Current 1,697 events · Rebuild 1,700 events (minor chance PRNG stream diff) |
| `L11` | Automation linear interpolation (`bass#1/cutoff` 500/1200/400) | PASS | **PASS** | **PASS** | Exact match across all three |
| `L12` | Live edit + Undo + Redo restores exact row state | PASS | **PASS** | **PASS** | `swing` 56 → 60 → 56 → 60 |
| `L13` | Edits persist across page reload + Reset restores shipped rows | PASS | FAIL | **PASS** | Added `localStorage` state save + `reset()` in v2 |
| `L14` | `OfflineAudioContext` renders real unclipped audio | PASS | FAIL | **PASS** | Current rms=0.1449 pk=0.4747 · v2 rms=0.0570 pk=0.5087 (44.1 kHz) |
| `L15` | Studio `DViz` Song Charts + `viz/geometry/rowmarks` live | **FAIL** | FAIL | **PASS** | v2 fixed `slots.csv` load order (`rows.bundle.js` before `rowmarks.js`) |
| `L16` | Studio Suite `SUITE_OBJVIEW` Every Object graph opens cleanly | PASS | **PASS** | **PASS** | Live edited rows wired via `SUITE_OBJVIEW.host(...)` |
| `L17` | Mobile 390×800 zero horizontal page scroll (`scrollWidth <= 392`) | PASS | **PASS** | **PASS** | Both 390px exact |
| `L18` | `prefers-reduced-motion: reduce` disables transitions (`0s`) | PASS | **PASS** | **PASS** | Both honor reduced motion |
| `L19` | Pure-Node logic testability without Playwright | **FAIL** | **PASS** | **PASS** | 23/23 tests + 10/10 mutants in <0.3s in plain Node |
| **TOTAL** | | **31 / 35** | **14 / 35** | **35 / 35** | |

---

## 3. What We Would Do Differently (and What Current Groovy Already Got Right)

### Where our blind expectation underestimated Current Groovy (honest post-reveal credit)
1. **Current Loft already ran on `objects_lib.py` + `kernel_admit()` + `objview.js`!** Our blind seal predicted partial or split validation; in reality, Loft was upgraded on 2026-12-16 to `objects.csv` with full kernel admission and `SUITE_OBJVIEW`.
2. **Current Loft has rich interactive craftsmanship we did NOT rebuild in a single pass:** pointer-drag clip moving/stretching/splitting on the Arrangement ruler, interactive envelope-curve pulling in Instrument, full WAV export, built-by-prompts 8-step replay (`LOFT_BUILD`), live audio spectrum canvas, 15-theme contrast audit (`FEEL.audit()`), and 479 Playwright checks (which require Playwright in Docker/Linux to run).

### Six Genuine Architectural Improvements Demonstrated by the Blind Rebuild
1. **Eliminate dual `SUITE_OBJECTS` + `LOFT_ROWS` serialization (`-42%` HTML size):** Current `loft/build.py:260` embeds both the tall objects and all 22 projected wide tables in HTML (`2.52 MB`). Projecting lazily via `objects.js`'s `SUITE_ROWS` drops the single-file studio to `1.46 MB` and makes objects/table drift impossible.
2. **Use `pagekit.build(template, slots.csv)` + `pagekit.write()` instead of imperative marker dicts + `open(..., 'w')`:** Fixes Current Loft's Windows CRLF build bug (`B03`) and turns the HTML assembly order into declarative rows (`rows/slots.csv`).
3. **Move the 6 cross-row invariants out of imperative JS (`core.js`) into rows (`rows/invariants.csv`):** The single biggest surprise of the blind run was that 6 critical studio invariants (`acyclic` routes, `no_overlap` clips, `send_target` strips, `control_range` params, `order_lt` zones, `exact_one` master) lived only in `core.js`, invisible to anyone reading `objects.csv`! Declaring them as rows in `invariants.csv` lets both Python build-time checks and JS live edits execute the same row spec.
4. **Separate pure deterministic JS (`engine.js`, `scores.js`, `stage.js`) from DOM/Web Audio:** Current Groovy's entire test suite (`test_page.js`, `test_scores.js`, `test_loft.js`, `views/test_*.js`) fails on any machine without Playwright (`L19`). Separating pure logic enables 23/23 deterministic unit, rule-gate, scheduler, DViz, MIDI/MusicXML round-trip, SVG stage, and 10/10 mutation tests to run in <300ms in plain Node.
5. **Studio Forms-style Rooms (`rows/rooms.csv`) + Unified Toy/Studio App (`-80%` source bytes):** Unifying the 16-step beat-maker (`Toy` room) with 4 task-focused rooms (`Compose`, `Sound Lab`, `Stage`, `Inspect`) replaces two diverging apps (`groovy.html` + `loft.html`, 42 source files / 736 KB) with 8 modular files (147 KB).
6. **Wire `viz/geometry/rowmarks.js` directly into Song Charts (`L15`):** Loads Studio's row-driven `lollipop`, `rose`, and `bump` marks right inside Groovy's Song Charts panel (with honest `none` cell states for silent bars).

---

## 4. Gamer Check & Usability Floor Notes

- **Games checked against:** *Teenage Engineering OP-1 / Ableton Live* (color-coded tracks, immediate tactile toggle/fader feedback, zero modal dead ends), *Mini Metro / Factorio* (visible signal-flow routing ribbons with load tooltips), *Rhythm Heaven* (playhead sync + calm/reduced-motion toggle), *Into the Breach* (every edit is an atomic row transaction with plain-English refusal receipts and 1-click Undo/Redo).
- **Usability floor:** All core controls (`Play/Stop`, `Song/Pattern`, `BPM`, `Swing`, `Loop`, `Room 1–5`, `Undo/Redo`, `Mute`, `Calm`, `Theme`, `Every Object`, `MIDI/MusicXML/CSV`) are top-level (depth 1), keyboard-accessible (`rows/shortcuts.csv`), zero horizontal scroll at 390px mobile (`L17`), and reduced-motion clean (`L18`).
- **Scope note:** No merges, no pushes to `master`, original `modules/groovy/` files left completely untouched.
