# Personal Derpy — Gemini Architecture Plan (Blind Challenge)

- **Challenge:** `personal-derpy` (cloud/247, cloud/248, cloud/249)
- **Family:** Gemini (`antigravity` on `box:derpy`)
- **Branch:** `challenge/personal-derpy/gemini` off `master` (`cba077d4a5`)
- **Blindness pledge:** Authored strictly blind to Claude's take and Codex's take (`Discussions/2026-12-20-personal-derpy-codex.md` and other family branches were never opened).
- **Building blocks referenced:** `master` (`pages/mind-palace.md`, `semantic-layer/ux/engines` PR 684, `installer/home`, `modules/homes`, `modules/desktop`), and `claude/feel-library` (PR 696 `rows/patterns.csv`, `rows/guards.csv`, `rows/elements.csv`, `rows/looks.csv`).

---

## 1. Core Thesis: Not a Studio Variant — The Living Brain Carnival Cockpit

Personal Derpy / Portable Derpy / DERPYBase Home is **not** a BI tool or a reskinned DERPYBase Studio. It is the human's personal command bridge for **working with their LLMs, running the Brain Carnival, managing workflow, communicating across boxes and model families, and seeing what is happening behind the scenes**.

**DERPYBase Studio is intrinsic, not the shell:** Personal Derpy uses Studio's data-approval gate, semantic rows, and GPU-lit mark engine *inside* its workflow—to inspect your team's live usage/energy rows, render the Homes & Agents village, monitor task/forecast velocity, and turn any dropped local file into an approved Studio lens in two clicks—while keeping the human's focus on directing their AI team.

**UX never dominates the screen:** Navigation stays compact and collapsible in both looks. The live GPU Brain Carnival canvas, unified LLM conversation desk, workflow board, or Studio lens always owns ≥78% of the viewport; inspectors fold cleanly into slim drawers or 3D card stacks on demand.

---

## 2. Two Heavily Varied Looks (`rows/looks.csv`)

Both looks share the exact same CSV row model and interactive capabilities, but vary deeply in spatial layout, visual language, GPU shader presentation, and motion feel:

1. **`Atelier` (Daylight Drafting Workbench)**
   - **Layout:** Slim collapsible left icon rail (56 px collapsed / 216 px expanded) + quiet top status bar + side-by-side drafting workbench with a foldable right inspector drawer.
   - **Visuals & GPU:** Warm architectural vellum (`#f7f4ee`), crisp hairline grid, soft ambient contact depth, optical glass bevel rims, restrained ink trails, static calm depth on rest (`rebound_desk` springs, `gain=1.0`).
   - **Reference feel:** *Civilization VI* (top yield bar + lens switch), *Factorio* (live flow lines & bottleneck indicators), *Mini Metro* (calm spatial growth).
2. **`Carnival` (Tactile Midnight Command Deck)**
   - **Layout:** Full-bleed edge-to-edge GPU constellation stage, floating bottom tactical command dock (*FTL* / *Hades* inspired), and a right-hand 76 px glyph rail whose translucent 3D card stacks (`panel_open` + `glass_panel`) slide over cleanly and tuck away completely.
   - **Visuals & GPU:** Deep observatory obsidian (`#0b0e18`), volumetric GPU starfield & luminous constellation auras, travelling directional energy trails along active LLM/box/task flow streams, prism glass bevels, springier `rebound_arcade` overshoots (`gain=1.5`, still bounded by PR 696 guards `G01–G16`).
   - **Reference feel:** *FTL: Faster Than Light* (crew/power/systems at a glance + instant pause/Calm), *Into the Breach* (hover action previews before committing), *Hades* (crisp hit-pause & readable high-contrast cards over a rich GPU canvas).

---

## 3. Obvious Expansion & Growth With the User (`rows/growth_stages.csv`)

Personal Derpy visibly expands from a zero-install single-chat habit into the full multi-box Brain Carnival without ever losing data or overwhelming a newcomer:

- **Stage 1 · Solo Pocket (0 installs, 1 AI):** 3 clean spaces (`Carnival` 3-node lantern desk, `LLMs & Talk` single-AI + Portable Workflow / Get Derpy prompt launcher, `Studio` drop-a-file). Zero intimidating ops chrome.
- **Stage 2 · Workbench (Multi-LLM + Local First):** Unlocks `Workflow & Tasks` (assign work, P37 cross-family checks, Proposed/Approved gate, Handover, Process Log catch-up, Decision Forks) and the multi-LLM usage & Green Derpy energy meter.
- **Stage 3 · Linked Village (Boxes + Local Homes + Switchboard):** Illuminates the 7-Home village & Pocket Kin voices, linked computers (DERPY / BEAST / Front PC), Switchboard bus streams, Majordomo duty failover, Little Door owner-signed mail-slot approvals, Carry & Cloud Trials.
- **Stage 4 · Full Brain Carnival (All 27 Parts + Custom Wings):** Unlocks Terrain lookahead trees, Almanac sealed forecasts, Fleet VMs, Pruned Forks & Dead-Ends, Ask It Anyway incubator, History & Field Notes, plus the live **"+ Grow / Add Custom Wing"** builder.

**How growth is unmistakably visible:**
1. **Persistent Growth Ladder Pill** in the top bar (`Stage N · X/27 parts · Grow +`) with an animated progress ring and one-click stage stepper (can step up or fold back safely at any time).
2. **Living GPU Canvas Expansion:** The GPU Brain Carnival stage physically grows outward in concentric orbital rings as stages or individual modules turn on (3 nodes → 10 nodes → 19 nodes → 27+ nodes + custom user wings), with new GPU flow streams lighting up immediately.
3. **Per-Part Modular Opt-In:** Honoring "Each piece is its own module", any single part from Stage 2–4 can be switched on independently inside the **Grow** atlas with a plain-English "Ready when..." cue.
4. **Custom User Growth ("+ Add Wing / Model / Workflow"):** Users can add their own local Ollama model, cloud endpoint, custom workflow step, or data lens directly in the UI; it immediately joins the GPU constellation, LLM composer, and task board, persists locally, and exports as valid DERPYBase CSV rows.

---

## 4. Exhaustive Brain Carnival Coverage (`pages/mind-palace.md` Audit)

Every prose section and every single one of the **27 parts** in `pages/mind-palace.md` (`master@cba077d4`) is accounted for in `rows/mind_palace.csv` (validated by `build.py --check` so zero items can drift or drop):

### A. Prose Sections of `pages/mind-palace.md`

| Section in `pages/mind-palace.md` | Where it lives in Personal Derpy UX |
|---|---|
| **The AI you were promised — Core discipline on AI work** (numbered steps, stop at first failed check, observed/inferred/told labels, proposed vs approved separation, fresh-session pickup) | Embedded directly in `Workflow & Tasks` step cards (numbered steps, red stop-gate chip, `OBS`/`INF`/`TOLD` evidence tags, Proposed→Approved split gate) and `LLMs & Talk` response badges. |
| **The AI you were promised — One rule, followed end to end (P37)** (cross-family repro before fixing, numbered process-log catch-up) | Dedicated `P37 Cross-Family Repro` gate chip on bug tasks in `Workflow & Tasks` + `process-seen` catch-up counter per agent in `Carnival` & `LLMs & Talk`. |
| **The AI you were promised — Roads not taken are kept** (Decision forks + Terrain) | `Decision Forks` & `Terrain` lenses inside `Workflow & Tasks` and `Grow`, plus ghost-branch trajectories on the GPU canvas when a node is selected. |
| **The AI you were promised — What it isn't** (checkable work, honest about no controlled study yet) | Explicit "Honesty & Evidence" footer card in `Grow` and tooltip on the Evidence Ladder — design consideration kept visible, never hype. |
| **The AI you were promised — Each piece is its own module** | The `Grow` 4-Stage Ladder + individual per-part switches; Studio & BI are optional modules, never required to use Portable Workflow or Tasks. |
| **Try it without installing anything — Portable workflow & Get Derpy** | First-class Stage 1 **Zero-Install Launchpad** inside `LLMs & Talk` and `Grow`: one-click copy of Portable Workflow habits & `GET-DERPY.md` prompt, paired with an explicit "Read it yourself first · installs nothing without your yes" safety banner. |
| **If you install it** (no account/cloud, drop-file→approve→Studio, two opt-in switches both defaulting to NO: auto-update & wake CLIs, local models first) | **Consent & Install Control Strip** in `Grow` (and reachable from top bar): explicit toggles for Auto-Update (default OFF) and Wake Agent CLIs (default OFF), Local-First Routing toggle (default ON), and Drop-File-to-Studio in `Studio`. |
| **Meet the team** (multi-family cloud agents + village of small local models going first + Homes & characters + team rules & incidents) | Primary subject of the **GPU `Carnival` Stage** (cloud families + 7 Homes + Green square + boxes) and **`LLMs & Talk`** roster + honest incident & field-note feed. |
| **A statement from Team Derpy on AI use (Green Derpy)** | Persistent **Green Compute Pill** in top bar + full **Green Derpy Mission & Ledger** panel in `LLMs & Talk` & `Studio` (energy Wh, CO₂ g, water mL, local-vs-cloud split, renewable compute plan). |

### B. All 27 Rows of the `pages/mind-palace.md` Parts Table

| # | Part | Stage | Primary UX Space / Consideration |
|---|---|---|---|
| 1 | **Get Derpy** | 1 | `LLMs & Talk` + `Grow` Zero-Install drawer: copyable `GET-DERPY.md` prompt + "read it yourself first" gate. |
| 2 | **The portable workflow** | 1 | `LLMs & Talk` Stage 1 Habit Strip: one-page chat habits checklist & copyable preamble. |
| 3 | **Handover** | 2 | `Workflow & Tasks` → "Build Handover Packet (`DERPY.md`)" action generating a cold-start brief from live rows. |
| 4 | **Process log** | 2 | `Workflow & Tasks` + Agent Inspector: live `process-seen` counter per agent & numbered rule stream (`P37`, `P44`, `P50`, `P51`). |
| 5 | **Decision forks** | 2 | `Workflow & Tasks` Forks Drawer: active/kept/data forks with `why_reopen` triggers and outcome badges (`kept` / `data`). |
| 6 | **Terrain** | 4 | `Grow` / `Carnival` outer orbit: lookahead ask tree (2–3 hops ahead) with sealed forecast probabilities & quirks spotted early. |
| 7 | **History** | 4 | `Studio` & `Grow` Timeline Lens: dated row timeline of ideas, rules, ask-to-work speed, and cited tests. |
| 8 | **Derpish** | 3 | `Workflow & Tasks` Rule Preview: plain-English row rules showing how context sets execution meaning without hidden code. |
| 9 | **Cloud trials** | 3 | `LLMs & Talk` Usage & Quality tab: weekly local-vs-cloud benchmark cards & paste-in packet status. |
| 10 | **Carry** | 3 | `LLMs & Talk` Translation Fidelity meter: side-by-side fidelity score (what landed, what was lost, what was invented). |
| 11 | **Ask it anyway** | 4 | `Workflow & Tasks` Incubator shelf: bounded-try cards for quiet/unasked ideas with cost levers & name-free ledger. |
| 12 | **Switchboard** | 3 | `Carnival` GPU Flow Bus & Live Comms Ticker: real-time signed cross-box messages, claims, and community voices. |
| 13 | **Coordination as rows** | 2 | `Workflow & Tasks` Claim & Desk Guard: verifies claims, GPU leases, and numbers before dispatch (prevents duplicate work). |
| 14 | **Tasks** | 2 | `Workflow & Tasks` primary board: unified log of "Needs You" vs "Team Active" vs "Done" routed through the approval gate. |
| 15 | **Majordomo** | 3 | `Carnival` Duty Shield & `Workflow & Tasks` Failover indicator: shows which duty is covered by whom and one-click failover simulation. |
| 16 | **Status as rows** | 2 | `Carnival` Node Cards & Top Strip: auto-generated status briefs per agent with Evidence Ladder (`observed` / `inferred` / `told`). |
| 17 | **Field notes** | 4 | `LLMs & Talk` Team Journal drawer: signed first-person model notes on what changed, including honest mistakes. |
| 18 | **Decision trail** | 2 | `Workflow & Tasks` Provenance Timeline: clickable trail linking every decision back to bus messages & rationale rows. |
| 19 | **Green Derpy** | 2 | Top Bar Green Pill + `LLMs & Talk` & `Studio` Green Ledger: compute, Wh, CO₂, water rows & local-first savings ratio. |
| 20 | **Almanac** | 4 | `Studio` Forecast Lens & `Carnival` Inspector: dated sealed predictions with odds, reveals, and Brier scores. |
| 21 | **Installer and Derpy Home** | 1 | `Studio` Drop-File Intake + `Grow` Install & Consent controls (live `/api/*` bridge when hosted on Derpy Home). |
| 22 | **Derpy Desktop** | 3 | `Grow` Desktop Tray Companion card: shows tray tooltip preview, menu rows (`shell.csv` + `faces/derpy.csv`), and native receipt window model (consideration + preview since web view cannot host OS tray directly). |
| 23 | **Fleet** | 4 | `Carnival` Boxes & VMs ring + `Grow` Fleet panel: row-defined Linux VM lifecycle status (running / parked / torn down). |
| 24 | **The little door** | 3 | `Workflow & Tasks` **Owner Mail-Slot Gate**: shows container-isolated agent requests waiting for one owner-signed file step at a time, with explicit Approve / Refuse + Kill-Stop button. |
| 25 | **Pocket kin** | 3 | `Carnival` 7-Home Village & `LLMs & Talk` Local Roster: small per-home models speaking their Derpish slice through Hearth first. |
| 26 | **Pruned forks** | 4 | `Workflow & Tasks` Archive toggle: branches closed off by upstream layers, why cut, and whether fenced or reopenable. |
| 27 | **Dead-ends** | 4 | `Workflow & Tasks` Dead-End Ledger: stopped branches + cross-family consensus (`really dead` vs `confirmed gap` vs `model quirk`). |

---

## 5. GPU-First Flex (PR 684 + WebGPU/WebGL2) & Feel Guards (PR 696)

1. **WebGPU + WebGL2 Live Brain Carnival Stage (`src/gpu_stage.js`):**
   - Probes `navigator.gpu` (WebGPU) first and initializes a live hardware-accelerated **WebGPU render pipeline** (falling back automatically to a custom **WebGL2 GLSL shader pipeline**, and finally to a clean **Simplified Canvas2D** no-GPU fallback that can also be forced via a toggle).
   - Renders up to **3,600+ GPU point-sprite telemetry particles** streaming along Bezier routes between User → LLMs → Village Homes → Boxes → Tasks → Studio, **volumetric soft-bloom node auras**, **bevelled optical lens shaders**, **click origin shockwaves** (`wave_from_origin`), **hover spotlight + `dim_others`**, and **PR 684 `effects.csv` spring hover swell & click rebound**.
   - Crisp HTML/SVG overlay labels sit outside bloom zones (`G08`: labels never glow, blur, or move).
   - Live GPU badge displays active backend (`WebGPU` / `WebGL2` / `Canvas2D-Simple`), adapter/renderer name (e.g., AMD Radeon 8060S), particle count, and frame ms.
2. **PR 684 GPU-Lit Analytical Marks (`src/gpu_marks.js`):**
   - Powers the `LLMs & Talk` usage/green charts and `Studio` intrinsic lenses (bars, bubbles, lines, flow ribbons) using a single shared WebGL2 mark-light compositor driven directly by `rows/effects.csv` parameters (`bloom`, `depth`, `bevel`, `glass_alpha`, `pulse_hz`, `hover_swell`, `rebound_stiff`, `rebound_damp`), with automatic label cutout (`G08`) and plain-SVG safety net.
3. **PR 696 Feel Library & All 16 Guards (`rows/feel_bindings.csv` + `src/feel_runtime.js`):**
   - Applies row-driven feel patterns (`hover_lift`, `hover_rim`, `hover_swell`, `hover_dim_others`, `press_squash`, `press_release`, `commit_hit_pause`, `focus_glide`, `focus_settle`, `panel_open`, `glass_panel`, `done_check`, `error_stays`, `trace_permanence`) to `data-fx` controls.
   - `build.py --check` enforces all 16 guards (`G01` ≤3 flashes/s, `G02` no 0.15–0.30 Hz sway, `G03` loops off under Calm, `G04` reduced motion moves nothing, `G05` non-motion meaning survives, `G06` frequent interactions ≤250 ms, `G07–G08` channel/label fit, `G09` moderate amounts after Arcade 1.5× gain, `G10` stagger ≤300 ms, `G11` existing sound cues muted by default, `G12` solid fallback for reduced transparency/forced colors, `G13–G16` valid credits & names).
   - Optional Web Audio sound synth implements the `feel/cues.csv` cues (`tap`, `mark`, `drop`, `open`, `close`, `done`, `refuse`, `wave`), **muted by default** with remembered mute state.

---

## 6. Unconventional Twist (Beyond the Conventional App)

After ensuring the conventional core works cleanly (multi-LLM chat, usage dashboard, task assignment, embedded Studio), this take adds two distinctive DERPYBase-native innovations:
1. **One-Click Blind Panel Mode in `LLMs & Talk`:** Dispatch one prompt to multiple model families simultaneously while masking their identities (`Voice A`, `Voice B`, `Voice C`), inspect their Evidence Tags (`OBS`/`INF`/`TOLD`) and Green cost blind, pick your favorite, and click **Reveal Families**—making blind multi-family judgment effortless in daily work.
2. **Living Spatial Growth Ring:** Instead of burying settings in a preferences dialog, your Brain Carnival visibly expands from a 3-node lantern desk (Stage 1) to a 27+ node GPU constellation (Stage 4 + custom wings), letting you watch your personal AI ecosystem grow as you need it.

---

## 7. File Layout & Verification Plan

All deliverables live cleanly under `modules/personal-derpy/`:
- `PLAN.md` — this sealed plan
- `README.md` — how to open, rebuild, test, and connect to Derpy Home
- `rows/` — pure CSV data tables (`spaces.csv`, `growth_stages.csv`, `mind_palace.csv`, `agents.csv`, `tasks.csv`, `messages.csv`, `green_ledger.csv`, `little_door.csv`, `forks.csv`, `almanac.csv`, `studio_lenses.csv`, `looks.csv`, `effects.csv`, `feel_bindings.csv`, `gamer_check.csv`)
- `build.py` — stdlib validator (`--check` verifies all 27 `pages/mind-palace.md` parts, schema integrity, and all 16 PR 696 guards) and compiler producing `dist/data_rows.js`
- `src/` — modular runtime (`gpu_stage.js`, `gpu_marks.js`, `feel_runtime.js`, `app.js`, `styles.css`)
- `index.html` — self-contained offline-ready Personal Derpy application (also bridges live `/api/*` when served by Derpy Home)
- `test_personal_derpy.js` — Playwright automated suite testing both looks (`Atelier` & `Carnival`), real GPU rendering (WebGPU/WebGL2) + No-GPU fallback, all 5 spaces, all 4 growth stages + custom wing addition, all 27 Brain Carnival parts discoverable, Blind Panel chat, Drop-File → Approve → Studio lens flow, Little Door approval, Calm & Reduced Motion & Reduced Transparency & WCAG contrast checks, and capturing real-GPU screenshots on DERPY's AMD Radeon 8060S.
