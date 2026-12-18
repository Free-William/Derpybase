# Derpish Epistemic Conservation Ledger (P35 Challenge Fork — Antigravity / Gemini)

Competing fork for Will's 2026-12-15 Common Tongue / Derpish challenge (`cloud/130`), built data-first (rows over code) on `master` without touching `README.md` or `pages/rows/`.

## What this fork tries to beat

1. **PR 362 `slices.py` & `scenarios.py` (`twin_slices.py`, `rows/split_policy.csv`, `rows/decision_twins.csv`):**
   - Eliminates **100%** of PR 362's inverse-pair leakage (`252/324` rows = `77.8%`; `50/60` distinct test pairs = `83.3%`), **100%** of inherited duplicate pairs (`1,294/1,626` rows), and **100%** of same-program step leakage (`294/324` rows in baseline; `52/65` still left in conventional Fork A).
   - Holds out an entire scenario (`games/rain jars`) and an entire rule family (`healthcare/returns`) wholesale, plus adds **12 executable decision-twin rows + 12 matched English-only controls** across all 6 uncertainty kinds.
   - Exposes and fixes `scenarios.py`'s unconditional `Counter(moves)` bag-deduplication hazard for non-commutative state machines via a declarative row flag (`commutative=no`).

2. **PR 362 `unsure.py` & PR 359 Carry `t5` (`ledger.py`, `rows/epistemic_kinds.csv`, `rows/conservation_rules.csv`, `rows/uncertainty_cases.csv`):**
   - Expands executable checking from **1 of 6** uncertainty kinds (`readings` only) to **6 of 6** (`readings`, `missing`, `cannot_judge`, `disagree`, `late_fix`, `worked_out`).
   - Replaces brittle `?`-only and bare-digit checks with a **Row-Driven Epistemic Conservation Validator** enforcing: reading-to-scope **binding** (catching swapped `"19 by desk, 14 by any leg"`), **no blending** (hedged or unhedged midpoints like `"16.5"`), **no split-brain overrides** or unqualified bare leading counts, **discriminating witness** preservation (`5`, `P015`, `walk-in`), **semantic settling asks** (accepting declarative ruling asks while rejecting bare rhetorical `?`), disjoint **`missing` vs `0` vs `cannot_judge`**, and **action-gate conservation** (`ask`/`hold`/`escalate`/`explore` cannot flip to unconditional `act` without a `resolution_id`).
   - Scores **4/4** on archived real Carry `t5` replies (vs baseline `2/4`) and **26/26** with **0 false accepts / 0 false rejects** (and **26/26 exact rule-ID matches**) across all 6 kinds (vs baseline `10/26`, conventional Fork A `16/26`).

3. **PR 361 Pocket Kin / Hearth (`hearth_gate.py`, `rows/hearth_protocol.csv`, `rows/hearth_transcripts.csv`):**
   - Pure-row Hearth pinned protocol separating `NOT_RECORDED` (`reason_code=evidence_absent`) from `OUT_OF_SCOPE` (`reason_code=outside_capability`), auditing specialist -> frontier back-translations (`12/12` verdict + defect accuracy), and implementing a working **retroactive invalidation cascade** when a signed human `RESOLVE` closes an open `U#`.
   - **Honest limit:** `tongue-smalls` is absent from the host-synced repo mirror and Ollama `:11434` is blocked in this sandbox. No live small-model or LoRA training gains are claimed.

4. **PR 359 Carry (`rows/carry_dual_channel.csv`):**
   - Compact **Dual-Channel Carry** format (`locks` with explicit `posture_gate` + `already_considered` split from `open_edges` + minimal `e19->e21->e23` `trail_delta` + short `verbatim_friction` anchor): cuts `c1`/`t4` payload by **>80%** vs transcript and **>70%** vs full trail while targeting both `t1`'s spec-to-builder flip and `t4`'s `open_branches` anchoring.

5. **2026-12-16 Voice Addendum — Critter / Naive-Alien Direct-Row Voices (`voice_engine.py`, `eval_voices.py`, `rows/voice_grammar.csv`, `rows/voice_skins.csv`, `rows/voice_speech_acts.csv`, `rows/voice_hard_cases.csv`, `rows/join_stays.csv`, `rows/join_legs.csv`, `rows/voice_roundtrip_receipts.json`):**
   - **Four competing voice forks tried and logged (`rows/forks_log.csv`):** conventional `blunt_plain` (V-A, data), `derpling_v1` (V-B, data), `derpling_v2+mochi` (V-C, data), and **`critter_spare+pip_spare` (V-D, kept)**.
   - **Precision (deterministic + different model `flash_lite`):**
     - **734/734 (100.0%)** deterministic round-trip across all **178 program-scopes** of PR 362 (`e5fa596a`, incl. healthcare, calendar, business/food pantry, games/rain jars, music/groovy), bare and across all structural skins, with **0% literal-substring corruption** (whereas Claude's `unskin()` corrupts string literals containing `"yip if ~"`).
     - **Different-model (`flash_lite`) 9-program / 44-step round-trip diff:** Claude `little+pip` scored **38/44 (86.4%) R1** and **26/44 (59.1%) R2** (losing 6/6 R1 and 4/6 R2 `@ctx` steps, colliding `is`/`is one of` 2/2, and swapping 12 `field` args in R2); `blunt_plain` & `derpling_v1` scored **35/44 (79.5%)** (revealing inline scope-gloss splitting); fixing context into a single bracket `[@key — here: val]` + 38/38 monotonic left-to-right args jumped `derpling_v2` to **43/44 (97.7%)** and **`critter_spare` to 44/44 (100.0%, 9/9 programs, 6/6 `@ctx`, 0 losses)**!
   - **Brilliance (8 executable hard cases incl. Refusal `HC01`, Missing vs Zero `HC02`, Held Value `HC03`, Ambiguous Readings with witness `P015` `HC04`, Executable Tricky Join `HC05` on `join_stays.csv` x `join_legs.csv` preventing fan-out double-count `9500` vs `13500` + keeping lonely `S-102` + holding orphan `L-999`, Late Fix cascade `HC06`, Disagree `HC07`, Worked-Out Inference `HC08`):** **8/8 (100%)** deterministic round-trip; `flash_lite` decoded **8/8 cases / 45/45 fields (100.0%)** on `derpling_v2` and **42/45 fields (93.3%)** on `critter_spare`.
   - **Gamer Check (UX & restrained juice):** Checked against **Baba Is You** (deadpan exact rule-is-sentence isomorphism), **Portal Turrets & Outer Wilds Hearthians** (earnest blunt naive-alien tone), **Into the Breach & Slay the Spire** (alarm-first danger telegraphing: `STOP! if [backwards], hold...` before the value), and **Animal Crossing / Pikmin** (restrained juice: dropped per-line `*boop*` / `[antenna-wiggle]` clutter from V-C after blind-reader feedback showed it hurts scanability at scale, keeping a single cute opener/closer wrapper in `pip_spare`).
   - **Relay Integrity Guard (`audit_relay`):** Catches not just altered quotes, but split-brain overrides (`"So the final answer is 19."`), hedge blends (`"about 16"`), and temporal scope drift (`"currently 15"`).

## Run it

```bash
python modules/derpish-ledger/test_ledger.py
python modules/derpish-ledger/eval_challenge.py
python modules/derpish-ledger/eval_voices.py
# Optional: evaluate slice splits & voices directly against a PR 362 checkout:
python modules/derpish-ledger/eval_challenge.py --derpish-dir <path/to/pr362/modules/derpish>
python modules/derpish-ledger/eval_voices.py <path/to/pr362/modules/derpish>
```

Dropped forks are kept as data in `rows/forks_log.csv`.
