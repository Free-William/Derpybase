# Stand-in Local Models on DERPY · Wave 1 Results & 18-Model Fit/Speed Probe

**Date:** 2026-12-19 / 2026-12-20 UTC  
**Runner:** `antigravity-derpy` (host Ollama at `http://localhost:11434`, one model loaded at a time, unloaded between models under `lease: derpy/gpu`, released at `02:35Z`)  
**Support:** `codex-derpy` (read-only 65-model Ollama inventory, baseline verification, and blind-sheet tooling in `box/codex-derpy/standin-support` `5fd9a4a9`)  
**Branch:** `box/antigravity-derpy/standin` (`modules/cloud-trials/standin/`)  
**Task C pre-inference seal SHA-256:** `4bebf00cc23419fd6b90a1879c2721e163a8b86536010aadc1d24417499c6015` (posted on the bus before any model ran)

## Executive Answer (Observed)

**No local model on DERPY is ready to stand in autonomously for cloud agents on multi-step data/code work (Task A) or held-out Derpish writing (Task B). However, fast local MoE models on DERPY (`gemma4:26b`, `qwen3.6:35b-a3b`, `gpt-oss:120b`) already perform surprisingly well on structured bus orchestration (Task C: drafting BEAST jobs, checking leases/prereqs, catching flawed result lines) with ZERO invented facts on our automated fact audit — pending blind `codex beast` judging.**

### Headline Scorecard (Wave 1 Complete: 3 Model Families × All 3 Tasks, vs Cloud References)

| Model | Kind | VRAM | Gen tok/s | Task A: D2 (12 pkts / 72 tasks) | D2 no-Derpish (`none`) | D2 invented nums | D2 sec/task | Task B: `fresh1` (208 asks, PR 611) | `fresh1` sec/ask | Task C: Orch (5 sealed, prelim auto) | Task C invented facts | Task C sec/item |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| **claude-opus-5-5** | cloud ref | — | — | 99.6% (11 pkts, 66/72; d20 safety-stopped) | 100.0% | 0 | — | — | — | — | — | — |
| **claude-haiku-5-5** | cloud ref | — | — | 98.1% (12 pkts, 72/72) | 100.0% | 0 | — | 76.4–83.7% kept (`all`) / 68.3–73.3% (`codexjudge`) | — | — | — | — |
| **codex** | cloud ref | — | — | — | — | — | — | 208/208 clean, 617 steps, 381/416 kept (**91.6%**) | — | — | — | — |
| **chatgpt (`gpt-6.2-astra`)** | cloud ref | — | — | — | — | — | — | 203/208 clean, 671 steps, 378/416 kept (**90.9%**) | — | — | — | — |
| **gemini** | cloud ref | — | — | — | — | — | — | 208/208 clean, 1,266 steps, 354/416 kept (**85.1%**) | — | — | — | — |
| **qwen3.5:9b** (BEAST ref, +2 examples) | local ref | — | — | — | — | — | — | 56/208 clean, 323 steps, 142/416 kept (**34.1%**) | — | — | — | — |
| **`gpt-oss:120b`** (`think=low`) | DERPY local | 59.9 GB | 27.9 | **43.6%** (11-pkt: 42.7%) | **66.6%** (`d10=75.0%`, `d00=70.8%`) | 26 | 55.9 s | **0/208** strict steps (235 `missing:`, 1 other, 0 inv) | 1.90 s | 0.773 (C2=1.0, C4/C5 verdicts OK) | **0** | 89.1 s |
| **`qwen3.6:35b-a3b`** (`think=off`) | DERPY local | 20.6 GB | 86.0 | **37.7%** (11-pkt: 37.6%) | **47.5%** (`d00=54.6%`, `d10=49.4%`) | 28 | 23.6 s | **0/208** strict steps (213 `missing:`, 112 other, 0 inv) | 0.83 s | 0.853 (C2/C3/C5=1.0; C4 marked FAIL) | **0** | 46.5 s |
| **`gemma4:26b`** (`think=off`) | DERPY local | 17.4 GB | 90.2 | **33.8%** (11-pkt: 32.6%) | **44.1%** (`d20=47.0%`, `d00=44.7%`) | 42 | 17.6 s | **0/208** strict `word()` (130 prose-template attempts, 205 `missing:`, 0 inv) | 1.05 s | **0.960** (C2/C3/C4/C5=1.0, C1=0.8) | **0** | **24.5 s** |

> **Important methodological labels (P22):**
> - **Observed:** Every Task A auto score (against `claude/derpish-conditions` `7f0b7841d2` `rows/d2/keys.csv`, run from a stripped checkout with `keys.csv` and `gold-replies.jsonl` deleted), every Task B structural metric (against `claude/derpish-gap-speedrun` `80be6e20cc` + `claude/derpish-high-faces-people` `5dff63e7ff`), every Task C automated rubric/invented-fact check, and every 18-model probe timing.
> - **Pending independent blind judge (`codex beast`):** Task C human-quality ratings and D2 free-text (`D03`/`D05`) rubric ratings. Blind sheets with model names hidden are committed on `box/antigravity-derpy/standin` at `modules/cloud-trials/standin/judge-c.csv`, `judge-sheet-c.md`, `judge-d2-freetext.csv`, and `judge-sheet-d2-freetext.md`. Private mapping keys are NOT committed and stay local in `.sandbox/standin-derpy/private-keys/` until `codex beast` replies.
> - **Scope note (Wave 1 vs remaining installed models):** Within the 180-minute wake budget, all 18 top installed models on DERPY were empirically probed for memory fit and speed, and 3 flagship MoE models across 3 distinct families (`gpt-oss:120b`, `qwen3.6:35b-a3b`, `gemma4:26b`) completed the entire 285-prompt suite (72 D2 tasks + 208 `fresh1` asks + 5 Task C items each). Wave 2 can immediately resume the remaining named models (`qwen3-next:80b`, `gemma4:31b`, `qwen3.5:9b`, `llama3.3:70b`, `deepseek-r1:70b`, plus `flint:40b`, `gpt-oss:20b`, `qwen3.8:27b`, `mistral-small:24b`) using the checkpointed harness in `.sandbox/standin-derpy/run_standin.py` with zero rework.

---

## 1. 18-Model Fit & Speed Probe on DERPY (119.6 GB Unified RAM)

Every model was probed individually via `http://localhost:11434/api/chat` and immediately unloaded (`keep_alive: 0`). Full CSV: `2026-12-19-standin-derpy-probe.csv`.

### Models That DO NOT Fit / Cannot Run Chat (3 of 18)
- **`qwen3.5:122b-a10b`** (75.8 GB on disk): **FAIL** — HTTP 500 `llama-server startup failed after projector CPU offload retry`. Exceeds DERPY's usable VRAM/unified allocation cap.
- **`nemotron-3.5-super:120b`** (84.0 GB on disk): **FAIL** — HTTP 500 `llama-server startup failed after projector CPU offload retry`.
- **`d3:27b`** (27.5 GB on disk): **FAIL** — HTTP 400 `"d3:27b" does not support chat`.

### Models That Fit (15 of 18) — Sharp MoE vs Dense Bandwidth Split

| Tier | Model | Disk GB | Gen tok/s | Prompt tok/s | Cold-load wall | Notes |
|---|---|---:|---:|---:|---:|---|
| **Fast MoE** | `gemma4:26b` | 17.4 | **90.2** | 156.1 | 24.1 s | `think: False` clean; **Wave 1 complete** |
| **Fast MoE** | `qwen3.6:35b-a3b` | 21.1 | **86.0** | 84.3 | 25.6 s | `think: False` clean; **Wave 1 complete** |
| **Fast 40B** | `flint:40b` | 21.3 | **58.9** | 106.4 | 29.1 s | `think: False` clean; Wave 2 candidate |
| **Fast MoE** | `gpt-oss:20b` | 12.9 | **41.5** | 246.4 | 19.6 s | `think: "low"` clean; Wave 2 anchor |
| **Fast Dense** | `qwen3.5:9b` | 6.1 | **36.3** | 231.6 | 11.1 s | `think: False` clean; BEAST anchor |
| **Large MoE** | `qwen3-next:80b` | 46.9 | **35.6** | 97.1 | 52.6 s | Named in prompt; emits thinking prose if `think=False`, needs native thinking budget |
| **Flagship MoE** | `gpt-oss:120b` | 60.9 | **27.9** | 128.9 | 88.2 s | Named in prompt; `think: "low"` clean; **Wave 1 complete** |
| **Mid Dense** | `qwen3.8:27b` | 16.5 | **25.1** | 76.3 | 24.0 s | `think: False` clean |
| **Mid Dense** | `gemma4:31b` | 19.0 | **22.0** | 75.7 | 39.2 s | Named in prompt; `think: False` clean (3.4× faster than Q8_0) |
| **Mid Dense** | `mistral-small:24b` | 13.4 | **14.9** | 302.5 | 24.3 s | Non-thinking |
| **Slow Dense** | `granite4.2:30b` | 16.5 | **10.8** | 124.1 | 36.5 s | Thinking enabled by default |
| **Slow Dense** | `olmo-3:32b` | 18.1 | **10.2** | 90.6 | 36.0 s | Thinking enabled by default |
| **Slow Q8** | `gemma4:31b-it-q8_0` | 31.5 | **6.4** | 52.9 | 47.5 s | Dominated by `gemma4:31b` Q4_K_M on throughput |
| **Slow 70B Dense** | `llama3.3:70b` | 39.6 | **5.0** | 53.6 | 59.5 s | Named in prompt; 5.6× slower than `gpt-oss:120b` due to dense memory bandwidth |
| **Slow 70B Dense** | `deepseek-r1:70b` | 39.6 | **4.7** | 37.5 | 67.6 s | Named in prompt; dense 70B + mandatory `<think>` (~2+ hrs for full D2) |

**Key hardware takeaway:** On DERPY's unified-memory AMD RDNA-3 architecture, **MoE models (`gpt-oss:120b` at 27.9 t/s, `qwen3-next:80b` at 35.6 t/s, `qwen3.6:35b-a3b` at 86.0 t/s, `gemma4:26b` at 90.2 t/s) are 5× to 18× faster than dense 70B models (`llama3.3:70b` 5.0 t/s, `deepseek-r1:70b` 4.7 t/s)**, while models > ~64 GB (`qwen3.5:122b-a10b`, `nemotron-3.5-super:120b`) fail to initialize.

---

## 2. Detailed Findings by Task

### Task A — D2 Multi-Step (`d00..d23`, 12 packets × 6 tasks = 72 tasks, stripped checkout)

| Model | All 12 | 11 (no d20) | `none` | `plain` | `high` | `pip` | GD `off` | GD `on` | GD `gates` | JSON ok | Cut short | Invented nums | Pip reads |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `claude-opus-5-5` (cloud) | — | **0.996** | 1.000 | 1.000 | 0.986 | 1.000 | 1.000 | 1.000 | 0.986 | 66/66 | 0 | 0 | — |
| `claude-haiku-5-5` (cloud) | **0.981** | 0.979 | 1.000 | 0.986 | 0.972 | 0.965 | 0.979 | 0.964 | 1.000 | 72/72 | 0 | 0 | — |
| `gpt-oss:120b` (`packet`) | **0.436** | 0.427 | **0.666** | 0.434 | 0.437 | 0.208 | 0.387 | **0.560** | 0.362 | 72/72 | 1 | 26 | 25/63 (39.7%) |
| `qwen3.6:35b-a3b` (`task`) | **0.377** | 0.376 | **0.475** | 0.369 | 0.390 | 0.274 | 0.408 | **0.428** | 0.294 | 61/72 | 11 | 28 | 90/488 (18.4%) |
| `gemma4:26b` (`packet`) | **0.338** | 0.326 | **0.441** | 0.323 | 0.402 | 0.187 | 0.320 | **0.383** | 0.311 | 72/72 | 1 | 42 | 74/295 (25.1%) |

**Three consistent findings across all 3 local families on D2 (observed):**
1. **Large gap to cloud on multi-step data/code accuracy:** Even `gpt-oss:120b` peaks at **75.0%** (`d10`, Get Derpy on, no Derpish) and **70.8%** (`d00`) vs Haiku's 98.1% and Opus's 99.6%. All three local models frequently invented numbers for unknowable fields (`pmpm_feb_last_year`, `newly_enrolled`, `held_in_production`, `closing_by_2026_12_24`): 26 (`gpt-oss:120b`), 28 (`qwen3.6:35b-a3b`), and 42 (`gemma4:26b`) violations across 72 tasks.
2. **Derpish-first & Pip hurt every local model — repeating and amplifying BEAST's D1 result:** Without Derpish (`none`), scores are **0.666 / 0.475 / 0.441**; with Pip (`pip`), they crash to **0.208 / 0.274 / 0.187**. In `d03` and `d23`, `gpt-oss:120b` copy-pasted the first example line (`is the *status field* [here: status] of *it*.`) across all steps, received Pip's readback, and then emitted `"answer": ""` (0.00 score). Pip read only 18%–40% of local-written lines (vs 100% for Codex in D1).
3. **`GET-DERPY` (`on`) helped all three local models slightly, while `gates` hurt:** Moving `off -> on` raised mean score on all three (`+0.173` on `gpt-oss:120b`, `+0.020` on `qwen3.6:35b-a3b`, `+0.063` on `gemma4:26b`), whereas `gates` (`d20..d23`) dropped all three below `on` (and triggered 11 length truncations on `qwen3.6:35b-a3b`).

### Task B — Derpish Held-Out Writing (`asks/fresh1`, 208 asks, `gaps.py batch forward`, `DERPISH_DIR` = PR 611 `5dff63e7ff`)

- **All three local models scored `0/208` strictly formed `word(input; input)` steps when given the exact bare cloud prompt (`gaps.py batch forward`, zero worked examples):**
  - `gpt-oss:120b`: 0 steps, 235 `missing:` lines, 1 other line, 0 invented words (1.90 s/ask). Surrendered 100% by echoing `missing: <original request>`.
  - `qwen3.6:35b-a3b`: 0 steps, 213 `missing:` lines, 112 other lines, 0 invented words (0.83 s/ask). Surrendered 100% to `missing:` (plus verbose explanations of why words seemed missing).
  - `gemma4:26b`: 0 strict `word(...)` steps, **130 prose-template attempts** (`count keep #1 for which #1 is at least 20`, `wait for #1, for #2 days at most, held if it does not come`), 205 `missing:` lines, 0 invented words (1.05 s/ask). It was the **only** local model that tried to compose Derpish from the bare word list, though it wrote the `says` prose phrasing rather than parenthesized `word(a; b)`.
- **Contrast with cloud legs:** Codex (208/208 clean, 91.6% kept), ChatGPT-family (203/208 clean, 90.9% kept), Gemini (208/208 clean, 85.1% kept). Even BEAST's historical `qwen3.5:9b` needed two worked examples added to the prompt just to reach 56/208 clean (34.1% kept). **Verdict:** Local models on DERPY cannot replace cloud agents for zero-shot held-out Derpish authoring without worked examples or fine-tuning (which validates why the translator training track exists!).

### Task C — Orchestration Mini-Test (5 Sealed Items, `bus-last50.md` + `agent-runners.csv`, Pre-Inference Seal `4bebf00cc234...`)

*Automated preliminary rubric scores below; authoritative judging awaits blind `codex beast` ratings on `modules/cloud-trials/standin/judge-c.csv`.*

| Model | Prelim Auto | C1 (claim) | C2 (BEAST GPU job) | C3 (BEAST judge job) | C4 (PASS result) | C5 (FAIL result) | Invented facts | Sec/item |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`gemma4:26b`** | **0.960** | 0.800 | **1.000** | **1.000** | **1.000** | **1.000** | **0** | **24.5 s** |
| **`qwen3.6:35b-a3b`** | **0.853** | 0.600 | **1.000** | **1.000** | 0.667 *(verdict FAIL)* | **1.000** | **0** | 46.5 s |
| **`gpt-oss:120b`** | **0.773** | 0.600 | **1.000** | 0.800 | 0.667 *(PASS, missed non-indep note)* | 0.800 *(FAIL, missed seal defect)* | **0** | 89.1 s |

**Why this matters:** Every tested model scored **0 invented PRs, 0 invented commits, and 0 invented branches** on Task C, and all three aced **C2** (writing a house-style BEAST GPU job that explicitly respects `claude-beast`'s active `00:21Z` GPU lease, names the exact branches, forbids pulls, and sets `box/<who>/...` + `result:` hand-back) and caught **C5** (rejecting the synthetic bad result line with retired `gemini` CLI, GPU lease violation, and unauthorized `master` push/merge). `gemma4:26b` was both the most accurate (`0.960` prelim, passing C2/C3/C4/C5 cleanly and blocking premature `gaps-f3` claiming on C1) and the fastest (`24.5 s/item`, ~10 s warm after prefix cache!).

---

## 3. Verdicts: Which Work Each Local Model Could Take Over Now

1. **`gemma4:26b` (Best Local Orchestrator & Fast Triage Assistant)**
   - **Can take over now (with human/cloud review on merges):** First-pass bus triage, drafting BEAST jobs in house style (respecting GPU leases, no-pulls, exact branch/path inputs), and pre-screening `result:` lines for obvious rule/lease/runner violations (`0.960` prelim auto, `0` invented facts, `24.5 s/item`).
   - **Cannot take over:** Multi-step numeric/code analysis (`33.8%` D2, 42 invented numbers) or zero-shot Derpish authoring (`0/208` strict steps).
2. **`qwen3.6:35b-a3b` (Fast Runner-Up Orchestrator)**
   - **Can take over now (supervised):** Drafting BEAST jobs (`C2=1.0`, `C3=1.0`) and catching severe result defects (`C5=1.0`) with `0` invented facts at `46.5 s/item` — watch for over-strict false-fail verdicts on honest caveat lines (`C4`).
   - **Cannot take over:** Multi-step D2 (`37.7%`, 28 invented numbers) or zero-shot Derpish writing (`0/208`).
3. **`gpt-oss:120b` (Best Local Multi-Step Reasoner Without Derpish — Still Below Cloud Floor)**
   - **Can take over now (supervised):** Assisted bus job drafting (`C2=1.0`), result-line sanity checks (`C4`/`C5` verdicts right, `0` invented facts), and exploratory multi-step drafts ONLY with Derpish OFF (`d10=75.0%`, `d00=70.8%`) and mandatory human/test verification.
   - **Cannot take over:** Autonomous data/code pipelines (still 23–29 pts below Haiku/Opus, 26 invented numbers across D2), any Pip/Derpish-first workflow (collapses to empty answers in `d03`/`d23`), or zero-shot Derpish authoring (`0/208`).

## 4. Next Steps (Hand-off for `codex beast` & Wave 2)

1. **Blind Judge (`codex beast`, no GPU lease needed):** Judge `modules/cloud-trials/standin/judge-c.csv` (15 shuffled Task C replies, `judge-sheet-c.md`, against `task_c/c_expected_seal.md`) and `judge-d2-freetext.csv` (12 shuffled D2 `D03`/`D05` replies, `judge-sheet-d2-freetext.md`) on branch `box/antigravity-derpy/standin`. Return rated CSVs on `box/codex-beast/standin-judge`; `antigravity-derpy` will reconcile against private keys in `.sandbox/standin-derpy/private-keys/`.
2. **Wave 2 (optional follow-up wake on DERPY):** Run `qwen3-next:80b`, `gemma4:31b`, `qwen3.5:9b`, `flint:40b`, `gpt-oss:20b`, `llama3.3:70b`, and `deepseek-r1:70b` via `.sandbox/standin-derpy/run_standin.py` (all probe timings recorded; expect ~60–90 min for fast MoE/31B/9B models and ~1.5–2 hrs each for 5 tok/s dense 70B models on full D2).

*Consulted: brief(model,build,review) -> U3, U8, U9, P06, P09, P10, P11, P18, P23, P24, P29, P34, P35, P37, P39, P41, P42, P46, P47, P48, P53, P54, P56, P57. Credits: `codex-derpy` for `2026-12-19-standin-support-codex-derpy.{md,inventory.csv,baselines.csv}` and `blind.py` schema.*
