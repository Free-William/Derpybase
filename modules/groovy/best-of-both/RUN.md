# Groovy Blind Build — Antigravity (`antigravity-beast`)

**App:** **Groovy Row Studio** — a self-contained browser Digital Audio Workstation (DAW) made of CSV rows (`index.html`), playing an original 16-bar composition (*"Midnight Ledger"*, 118 BPM, A minor) via pure Web Audio API with zero external plugins or paid libraries.

---

## 1. Run Identity, Blindness & Safety Receipt

| Field | Value |
|---|---|
| **Writer / Family Arm** | `antigravity-beast` (Antigravity family arm on `box:beast`, Windows) |
| **Model** | Gemini Neon (High) |
| **Archetypes Run (Phased-Annotate Order)** | `ember` -> `skye` -> `bramble` -> `wick` -> `rivet` -> `patch` -> `bramble` (one agent wearing each archetype in turn; annotate-don't-delete protocol from `modules/archetypes/trials/phased-1/RESULT.md`) |
| **Baseline Commit** | `master @ ab753a9d78` (read via host-synced `.derpy/repo-mirror.git`; **0 new git clones** created) |
| **Blindness Discipline** | Opened **only** `modules/groovy/ride/blind/brief.csv` on `claude/groovy-ride`. Did **not** open any other file in `modules/groovy/ride/` or on `claude/groovy-ride`, and did not read or share with Codex/Claude blind arms. |
| **Allowed References Used** | `modules/groovy/` (older Groovy & Loft READMEs/schemas on `master`), `modules/archetypes/rows/archetypes.csv`, `modules/archetypes/trials/phased-1/RESULT.md`, `modules/archetypes/rows/human-side.csv` (`claude/three-pass-tickets`), `semantic-layer/ux/pagekit/README.md`, `semantic-layer/ux/viz/README.md`. |
| **Runtime & Tools Used** | Pure HTML5 / CSS3 / Vanilla JS + Web Audio API (`AudioContext`, `OfflineAudioContext`, `MediaRecorder`); Python 3.12 (`build.py`, Pillow, Matplotlib); Node.js v24.19 (`tests/verify_all.mjs`); Headless Google Chrome 159 (live screenshots, WebM VP8+Opus capture, 2x offline WAV verification, DOM XSS & cycle-refusal E2E). Zero third-party JS/CSS/audio libraries or paid plugins. |
| **Safety Stops (P56)** | **0 safety stops.** Sandbox only, no push, no store load. |

---

## 2. Architecture: Data First, Code Last

Every piece of the song, every track, clip, pattern, note, instrument parameter, partial recipe, mixer strip, bus route, insert FX slot, automation breakpoint, mix snapshot, keyboard shortcut, view tab, validation rule, and **every on-screen control** lives in `rows/*.csv` (18 tables + root `scorecard.csv` = **19 CSV tables, 838 rows**). Code exists only for sound (`src/audio_engine.js`), reactive CSV store/gate (`src/csv_store.js`), drawing (`src/ui_draw.js`), and build/validation (`build.py`).

### Open, Rebuild & Verify
- **Open directly from disk:** Open `index.html` in any modern browser. Sound starts **OFF** by default with a remembered mute (`localStorage`); click **Enable Audio & Play** or press `Space`.
- **Rebuild & validate all 27 rules in `rows/rules.csv`:** `python build.py`
- **Run automated verification suite (18 checks):** `node tests/verify_all.mjs`

---

## 3. Logic Pro + FL Studio Scorecard Summary (`scorecard.csv`)

Audited honestly by Wick across **48 features** (`feature,area,name,logic,fl,ours,note`):

| Verdict (`ours`) | Count | Highlights |
|---|---:|---|
| **`built`** | **40** | Transport + LCD + Tap Tempo + Cycle Loop + Swing (with per-track opt-out) + Seeded Humanize + Metronome; Arrangement Timeline + Minimap + Drag/Resize/Split/Dup/Mute/Double-Click Add Clip + Live/Offline Breakpoint Automation; FL Channel Rack + Drag Paint + Per-Step Velocity/Pitch/Gate/Chance/Ratchet Lanes + Euclidean Polyrhythm Generator; Piano Roll + Scale Guides + Chord Stamp + Arp Bake-to-Rows + Velocity Stalks + QWERTY Musical Typing; Row-Driven Dual-Osc + Sub + Noise + Additive Partials Synth + Draggable ADSR + Live Filter Bode Curve + Oscilloscope + 2-Octave Keyboard; 13-Strip Mixer (8 tracks, 2 group buses, 2 FX returns, Master) + 3-Band EQ + Sends + 7 Web Audio Insert FX Units + Live Meters/FFT/Limiter GR + Numeric dB Fallback; Signal-Flow Ribbon Graph + R23 Cycle-Safe Routing + Groove Orbit; Offline 44.1 kHz Stereo WAV Export + SMF Type 1 MIDI Export + Lossless CSV Bundle & Tall EAV `objects.csv` Round-Trip + A/B/C Row-Diff Mix Snapshots + Edit Ledger Replay from Empty + 3 WCAG AA+ Themes. |
| **`partial`** | **2** | `F15` Multi-clip marquee select & group move (single-clip drag/resize/split built; marquee group move not built); `F38` Sidechain compression ducking (bus compressor built; external key sidechain input partial). |
| **`held`** | **6** | `F08` Mid-song time signature changes; `F14` Microphone/line-in audio recording & comping; `F25` Continuous MIDI pitch-bend/mod-wheel CC lanes; `F31` Native VST3/AU plugin hosting (impossible in browser sandbox); `F32` Binary `.wav`/`.aiff` sample import & keygroup slicing; `F48` Hardware Web MIDI API controller input. |

---

## 4. Forks, Gamer Check & Usability Floor

- **Forks Explored (Bramble):**
  - **Fork 1 (Kept Core):** Normalized relational multi-table CSVs (`rows/*.csv`) — spreadsheet-friendly, human-editable, validated by `rows/rules.csv`.
  - **Fork 2 (Unconventional — Folded In, Sets Low Bar Higher):** **A/B/C Row-Diff Mix Snapshots (`rows/snapshots.csv`)** + **Euclidean Polyrhythm Generator & Groove Orbit** + **Live Row Lens** showing exact table/row/column diffs on every hover and drag — capabilities Logic Pro and FL Studio lack natively.
  - **Fork 3 (Saved as Bridge):** Tall EAV `objects.csv` format (comparable to earlier Loft objects) — kept as a 100% lossless export/import bridge (`6,601` triples round-trip byte-identical).
- **Gamer Check (Skye):** Audited against *Teenage Engineering EP-133*, *Crypt of the NecroDancer*, *Lumines*, *Mini Metro*, and *Factorio*: immediate visual hit rings and meters on every action, sound OFF by default with remembered mute, visible signal-flow ribbons & Row Lens provenance, state at a glance in the transport HUD, restrained motion with `prefers-reduced-motion` numeric dB fallback, `?` shortcut sheet from `rows/shortcuts.csv`, and 3 WCAG AA+ themes (`studio-dark`, `paper-light`, `high-contrast`).
- **Usability Floor (Skye):** Every core view (`Arrangement`, `Channel Rack`, `Piano Roll`, `Mixer`, `Instrument`, `Routing & Motion`, `Rows & Insights`) is 1 click or 1 key (`1`–`7`) away; visual inspection of our own 1280×820 screenshots caught Mixer faders and Synth keys sitting below the scroll fold and drove a compact 2-column mini-knob refactor so every fader, meter, curve, and keyboard key sits above the fold with zero scrolling.

---

## 5. Verification Receipts & Key Catches

**26/26 automated checks PASS + 4/4 `build.py` gate mutations KILLED:**
- **Wick (`W01–W06` + Chrome Audio Audit):** Exact 118 BPM timing (`0.127119 s/step`, 16 bars = `32.542 s`, 568 events), swing & kick opt-out, A4=440 Hz tuning, exponential automation midpoint (`4195.24 Hz` at bar 8.25), all 16 bars active (`-22.1` to `-7.7 dBFS`), whole-song RMS `-9.15 dBFS`, true peak `-0.37 dBFS` (**0 digital clipping**).
  - **Wick Data-Trap Caught:** Running 2x independent `OfflineAudioContext` renders in Chrome 159 showed `<= 3` int16 LSB (`-80.8 dBFS`) sample rounding variance across 3,002,538 stereo samples despite 100% bit-identical PRNG/events — caused by Chromium's multi-threaded `ConvolverNode` FFT partition summation order. Documented honestly rather than hidden.
- **Rivet (`R01–R07` + Live Chrome E2E + 4/4 Build Mutations):**
  - **Rivet P1 Bug Caught & Fixed:** Live Chrome E2E asserting intermediate state caught that `csv_store.js` `applyOp()` looked up `tables[op.table]` before checking `op.kind === 'batch'`, silently dropping all batch edits (`applySnapshot`, `splitSelectedClip`, `bakeArpeggio`, `applyEuclideanTrack`). Fixed and locked with regression assertion in `tests/verify_all.mjs` `P03`.
  - Verified 0-row/empty resilience, R23 2-hop & 3-hop circular routing refusal (0 state corruption), 6/6 NaN/out-of-range/broken-FK refusals, live Chrome DOM XSS safety (`0` injected `<img>` nodes), 100x rapid edit/undo/redo symmetry, and 64-bar / 856-event compile + MIDI export in `7.0 ms`.
- **Patch (`P01–P05` + Live Snapshot Round-Trip):** 19-table CSV Bundle round-trip (`47,426 B` byte-identical), Tall EAV `objects.csv` round-trip (`6,601` triples byte-identical), Edit Ledger replay from empty, binary SMF Type 1 MIDI parse-back (`568 noteOn == 568 noteOff`, tempo `508,475 us/quarter`), and atomic `song.master_volume` <-> `strips.master.level` sync.

---

## 6. Endpoints & Visual Artifacts (`visuals/`)

| Artifact | Type | Details |
|---|---|---|
| `visuals/ep1_ember_mvp_clip.webm` | Endpoint 1 Video+Audio | 9.0s live Chrome WebM (VP8+Opus, `971,990 B`) of Ember MVP playing Bar 8→12 with its own Web Audio sound |
| `visuals/ep1_ember_mvp_song.wav` | Endpoint 1 Full WAV | 34.042s 44.1 kHz 16-bit stereo PCM (`6,005,120 B`, peak `-0.37 dBFS`, RMS `-9.15 dBFS`) |
| `visuals/ep1_ember_mvp.png` | Endpoint 1 Screenshot | Stage 1 Ember vertical slice (`1280×820`) |
| `visuals/ep2_final_daw_clip.webm` | Endpoint 2 Video+Audio | 9.2s live Chrome WebM (VP8+Opus, `1,989,080 B`) of Final DAW playing Arrangement + live Routing pulses + live Web Audio sound |
| `visuals/ep2_final_daw_song.wav` | Endpoint 2 Full WAV | 34.042s 44.1 kHz 16-bit stereo PCM (`6,005,120 B`, peak `-0.37 dBFS`, RMS `-9.15 dBFS`) |
| `visuals/ep2_final_daw.png` | Endpoint 2 Screenshot | Final hardened 7-view Studio (`1280×820`) |
| `visuals/skye_views_tour.gif` | Animated GIF | 7-frame tour across all Skye & Bramble Studio views |
| `visuals/bramble_route_change.gif` | Animated GIF | Before→after evolution from Ember MVP to Final Studio |
| `visuals/skye_{rack,pianoroll,mixer,synth,routing_graph,paper_light}.png` | Screenshots | Individual verified views (dark + paper-light themes) |
| `visuals/bramble_{groove_orbit,snapshots_diff}.png` | Screenshots | Euclidean Groove Orbit & A/B/C Row-Diff Mix Snapshots |
| `visuals/wick_audio_audit.png` | Chart | 16-bar measured audio RMS dBFS + Music Bus filter automation sweep |
| `visuals/rivet_cycle_refusal.png` | Screenshot | Live Row Lens displaying `HELD` R23 cycle refusal in Routing view |
| `visuals/patch_rivet_receipt.png` | Chart | 26/26 verification receipt across Wick, Rivet, and Patch |

---

## 7. What Is Left Open

1. **Human listening & mix review:** All audio checks measured real `OfflineAudioContext` buffers and live Web Audio recordings; a human ear check on studio monitors remains open.
2. **Explicitly `held` / `partial` DAW features (`scorecard.csv`):** Audio recording/comping (`F14`), external sample import (`F32`), native VST3/AU hosting (`F31`), hardware Web MIDI (`F48`), mid-song meter changes (`F08`), MIDI CC lanes (`F25`), multi-clip marquee drag (`F15`), and external-key sidechain ducking (`F38`).
3. **Bit-exact cross-browser offline reverb:** Chromium `ConvolverNode` background FFT threads introduce `<= 3` LSB (`-80.8 dBFS`) float variance across runs; a pure-JS deterministic offline reverb fallback is noted as a saved option if bit-identical WAV hashing across browsers is ever required.
4. **Cross-browser live audio testing:** Verified on Headless Chrome 159 (Windows); Firefox and Safari live audio/UI testing remain open.
5. **External DAW `.mid` import check:** Binary SMF Type 1 structure and all 568 Note-On/Off pairs passed automated parse-back, while interactive import into desktop Logic Pro / FL Studio waits for a desktop session.
