# Challenge C22 Result · Studio Build Parity Floor (`51 -> 65` Checks, `3` Real Baseline Gaps Fixed, `14/14` Fault-Falsified)

- **Challenge:** `C22` — PR 108 Studio Build parity floor (`bar_set`: 43/43, now 51/51 on `master@1e0b6941a2`; `beat_it_by`: *Add 10 floor checks Tableau/PBI pass that we don't check yet; then pass them*)
- **Author:** `antigravity-derpy` (Gemini family on `box:derpy`)
- **Branch & Commit:** `box/antigravity-derpy/c22-parity-floor` @ `6ee403b542` (off `master@1e0b6941a2`, queued in `publish-outbox/c22-parity-floor`)
- **Blind Pre-Inspection Seal:** `da8b12f491c3ade9a3ebe6ab98a7a9754da83cc3ea1d26e21b1629d3b90eff2b` (`Process/challenges/C22-antigravity-derpy-seal.md`)
- **Status:** **READY FOR CROSS-FAMILY JUDGE** (OpenAI/Codex or Anthropic/Claude)

## Summary of Results (Observed)

1. **Added 14 new Tableau / Power BI parity floor rows** (`51 -> 65` rows, `+40%` above the `+10` target) in `testing/usability/parity_floor.csv`, mapped to 14 live Playwright browser probes (`P52`–`P65`) in `probe_map.csv` and `probe_workspace.js`.
2. **Exposed and fixed 3 genuine baseline gaps on unmodified `master@1e0b6941a2`** before making them pass:
   - **`P03` / `P52-remove-piece-keyboard` (FAIL -> PASS):** `heuristics.csv` (`H04`) claimed *"Delete removes"*, and `snap.js` handled `Delete`/`Backspace` on standard shelf chips (`.chip[data-id]`), **but** Keep-only / Exclude filter pills (`.chip.dvf` on `#sh-filters`) ignored `Delete`/`Backspace` (`vf0=2 -> vf1=2` on baseline). Fixed in `dock.js` so focused `.chip.dvf` removes the filter on `Delete`/`Backspace` and moves focus to the neighbouring pill.
   - **`W09` / `P54-clear-sheet` (FAIL -> PASS):** Clicking `#clear` in `app.html` cleared `rows`, `vals`, `filters`, and `vfil`, **but left zombie `state.vslicers` (`1`), `state.agg` (`1`), `state.keyset`, and `state.vz` analytics behind** — silently corrupting the next chart built on that sheet. Fixed in `app.html` so `#clear` resets all sheet-level state cleanly in one undoable step (`Ctrl+Z` restores everything).
   - **`F17` / `P62-filter-value-search` (FAIL -> PASS):** Right-click dimension piece > `Filter: choose values…` (`valuesMenu` in `dock.js`) had **no search input**, no `Select matching` / `Clear ticks`, and truncated at the first 60 values (making values past #60 unreachable). Added live search (`input[data-dvsearch]`) across **all** distinct dimension values, live `matched of total` header count, and `Select all matching` / `Clear ticked` actions while keeping `2` actions to open.
3. **Cross-browser keyboard hardening (2 additional probes):** Added an explicit `Escape` clear handler on `#q` (`W12` / `P57`) and an explicit `Shift+F10` / `ContextMenu` keydown trigger with 80 ms dedup guard (`C06` / `P59`) in `dock.js` so keyboard flows hold identically across Windows, Linux, and macOS browsers.
4. **Fork A vs Fork B (U1 / U9):**
   - **Fork A (Conventional):** 14 static parity rows + 14 Playwright probes + Studio fixes (`65/65 MEETS · GATE: clean`).
   - **Fork B (Unconventional — Self-Falsifying Floor + P51 Principle Rows, shipped on top of Fork A):** Added `testing/usability/floor_principles.csv` (P51 `follows|bends` + U8 `above_floor_how` for all 14 rows), `testing/usability/floor_faults.csv` (14 single-anchor faults in `studio.html`), `PROBE_ONLY=<id>` targeted execution in `probe_workspace.js`, `verify_floor_faults.js`, and row-integrity validation in `check_floor.py --self-test`.
   - **Immediate Fork B payoff:** On the first fault-verification run, `verify_floor_faults.js` caught `13/14` and **immediately revealed** why the initial `P57` fault on `$('#q').oninput` survived (our new explicit `Escape` handler in `dock.js` cleared `state.q` directly without going through `oninput`). Pointing the fault at the `Escape` clear path brought verification to **`14/14` faults caught (`0` missed)** in ~103 s.

## Before / After Table (`master@1e0b6941a2` vs `6ee403b542`)

| Row | Probe | Feature | Comp. Floor (T / PBI) | Studio Depth | Baseline `1e0b6941` | Branch `6ee403b5` | Fault Falsified (`verify_floor_faults.js`) |
|---|---|---|---:|---:|---|---|---|
| `P03` | `P52-remove-piece-keyboard` | Remove shelf piece or value-filter pill via `Delete`/`Backspace` | 1 (1 / 1) | 1 | **FAIL** (`vf0=2 -> vf1=2`) | **PASS** (`vf0=2 -> vf1=1`, `r0=2 -> r1=1`) | **CAUGHT** |
| `N06` | `P53-redo-keyboard` | Multi-step undo + `Ctrl+Y` redo | 1 (1 / 1) | 1 | PASS (unprobed) | **PASS** (`u1_ok`, `u2_ok`, `r1_ok`) | **CAUGHT** |
| `W09` | `P54-clear-sheet` | Clear whole sheet incl. slicers/aggs/keyset, undoable | 1 (1 / 1) | 1 | **FAIL** (`slicers=1, aggs=1` left) | **PASS** (`0/0/0/0`, `restored=true`) | **CAUGHT** |
| `W10` | `P55-resize-field-pane` | Resize Data panel & persist width across reload | 1 (1 / 1) | 1 | PASS (unprobed) | **PASS** (`310 -> 358 -> 358`) | **CAUGHT** |
| `W11` | `P56-fold-all-folders` | Fold all / Open all folders (`1` click vs `2`) | 2 (2 / 2) | **1** | PASS (unprobed) | **PASS** (`357 -> 0 -> 357`) | **CAUGHT** |
| `W12` | `P57-clear-search` | Clear field search (`Escape`) & restore 350+ list | 1 (1 / 1) | 1 | PASS (browser-only) | **PASS** (`357 -> 8 -> 357`, explicit handler) | **CAUGHT** |
| `N07` | `P58-keyboard-field-add` | Navigate 350+ `#tree` with `ArrowDown` + `Enter` | 1 (1 / 1) | 1 | PASS (unprobed) | **PASS** (`dob -> zip3`, added) | **CAUGHT** |
| `C06` | `P59-context-menu-keyboard` | `Shift+F10` opens `#ctxmenu` below row + `Enter` runs | 2 (2 / 2) | 2 | PASS (Windows-only) | **PASS** (`9` items, anchored, explicit fallback) | **CAUGHT** |
| `F15` | `P60-exclude-mark` | Right-click mark > `Exclude` adds `⊘` pill & filters | 2 (2 / 2) | 2 | PASS (unprobed) | **PASS** (`135 -> 90` marks, `⊘Payer: HW`) | **CAUGHT** |
| `F16` | `P61-top-n-filter` | Filter dimension to `Top 5` (`2` actions vs `3`) | 3 (3 / 3) | **2** | PASS (unprobed) | **PASS** (`11 -> 6` incl. honest Other/ties) | **CAUGHT** |
| `F17` | `P62-filter-value-search` | Live search inside `Filter: choose values…` | 2 (2 / 2) | 2 | **FAIL** (`box=false`, 60-val cap) | **PASS** (`opts 3 -> 1`, query `BB`, pill landed) | **CAUGHT** |
| `D05` | `P63-rename-and-delete-sheet` | Right-click sheet tab > Rename & Delete | 2 (2 / 2) | 2 | PASS (unprobed) | **PASS** (`renamed=true`, `2 -> 1` tabs) | **CAUGHT** |
| `D06` | `P64-clear-cross-filter` | Clear dashboard cross-filter (`Escape` & button) | 1 (1 / 1) | 1 | PASS (unprobed) | **PASS** (`esc_cleared=true`, `btn_cleared=true`) | **CAUGHT** |
| `W13` | `P65-zero-horizontal-overflow` | Zero horizontal document overflow (`1280`/`1440`/`1920`) | 0 (0 / 0) | 0 | PASS (unprobed) | **PASS** (`overflow_px=0` at all 3 sizes) | **CAUGHT** |

## Setting the Low Bar Higher (U8) & Gamer Check (U4)

- **Shallower than both Tableau and Power BI:** `W11` (`Fold all` / `Open all` in `1` click vs `2` in both), `F16` (`Top 5` in `2` actions vs `3` in both, plus keeping ties at the cut and adding an honest `Other` bucket for additive measures while refusing a fake `Other` on ratios).
- **Above-floor honesty & resilience:** `W09` (`Clear` clears hidden slicers/aggs/keysets cleanly AND restores every one of them on a single `Ctrl+Z`), `F17` (live value search lifts the 60-value cap with exact `matched of total` counts inline), and Fork B (`floor_faults.csv` + `verify_floor_faults.js` proves no floor probe is vacuous).
- **Gamer check (U4 — checked against *Factorio*, *Path of Exile*, *Diablo IV*, and *Civilization VI*):**
  - *Inventory search & clear (`Factorio` / `PoE`):* `Escape` clears search immediately with toast feedback and zero disruption to equipped shelves; filter value search narrows live in-menu without modal switching.
  - *Instant feedback & restrained juice (`Civ VI` / `Factorio`):* Every keyboard removal (`Delete` on `.chip.dvf`), clear, and filter application confirms with a status toast and predictable focus shift to the adjacent pill; sound stays off by default.
  - *HUD discipline (`Factorio` / `Civ VI`):* Zero horizontal overflow (`0 px`) at `1280×800`, `1440×900`, and `1920×1080` while keeping 351 fields across 6 layers accessible.

## P62 Cross-Field Transfer Trail

- **Operation made cheaper:** Turning a usability/accessibility invariant into a single-anchor, browser-falsified check via `floor_faults.csv` + `PROBE_ONLY=<id>` (~7 s per fault vs ~4 min full suite).
- **Outside-field test:** Clinical EHR patient-allergy intake form (`WCAG 2.2 AA 1.4.10` Reflow at `320px` + `2.1.1` Keyboard `Escape` search-clear & `Delete` allergy-chip removal).
- **Pre-run prediction:** The row-driven fault-injection loop transfers cleanly, **but** Studio's BI desktop widths (`1280/1440/1920`) will miss a WCAG `320px` reflow fault unless viewport budgets and DOM selectors are domain rows.
- **Observed result (`scratch/p62-transfer-ehr.js`):** Clean form `4/4` PASS; fault injection **`3/3` CAUGHT** — and specifically `EHR-01-reflow-320` (`minmax(260px,1fr)` -> `minmax(480px,1fr)`) **FAILED at `320px` while STILL PASSING at `1280px`** (`{"EHR-01-reflow-320":false,"EHR-01-reflow-1280":true}`), confirming our prediction that the falsification engine transfers while viewport/selector tables must stay domain-row data.

## Verification Receipts (All Observed on `6ee403b542`)

| Check | Result |
|---|---|
| `python testing/usability/check_floor.py --self-test` | **PASS** (14 classifier cases + `floor_principles.csv` 14/14 + `floor_faults.csv` 14/14) |
| `node testing/usability/probe_workspace.js` + `check_floor.py --gate` | **MEETS 65 (65 rows) · GATE: clean** |
| `python testing/usability/check_floor.py` (ratchet) | **RATCHET: no regressions (0 known gaps left to close)** |
| `node testing/usability/verify_floor_faults.js` (Fork B) | **14/14 faults caught (0 missed)** |
| `probe_workspace.js testing/usability/fixture_conventional.html` (`P1–P8` + `P65`) | **11/11 PASS at every size (`1280×800`, `1440×900`, `1920×1080`)** |
| `node semantic-layer/ux/dock/test_dock.js` | **90/90 dock checks passed** |
| `semantic-layer/ux/dock/mutations.js` anchor audit | **50/50 exact-1 hits in `studio.html`** (caught & fixed a `Shift+F10` duplicate anchor before commit) |
| `node semantic-layer/ux/adapt/test_adapt.js` | **126/126 checks pass** |
| `python -m unittest semantic-layer/ux/test_studio_{drawn,charts,dash}.py` | **OK** (`15 tests, 8 skipped`, `embed.py` freshness clean) |
| Hygiene | **LF-only (`0` CRLF across all 12 files)**, `git diff --check` clean, **`0` merge conflicts** on `master@1e0b6941a2` |

### What Was Checked vs Not Checked (P22 / G11)
- **Observed:** All commands in the verification table above ran directly against `6ee403b542` in headless Chrome (`1280×800`, `1440×900`, `1920×1080`) and Python 3.13 on Windows.
- **Pre-existing gap outside our diff (observed):** `gates.py finish --run` ran `semantic-layer/ux/test_architecture_bridge.py`, which errored (`JSONDecodeError` on Windows control-char output in `architecture.html`, untouched by this PR).
- **Not checked (owed to cross-family judge / interactive Desktop):** Full 50-worker `dock/mutations.js` runtime execution (all 50/50 anchors verified unique + 90/90 `test_dock.js` passed), live Tableau Desktop / Power BI Desktop manual verification (`source=docs`), and second-family gamer check (U4/P09).

Consulted: finish gate(build, review, ux, write) -> G08, G09, G10, G11, G12, G13, G15, G17, G18, U4, U5, U8, P06, P07, P08, P09, P10, P11, P13, P14, P15, P16, P24, P28, P35, P37, P39, P42, P43, P44, P51, P62
