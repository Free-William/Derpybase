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

## Run it

```bash
python modules/derpish-ledger/test_ledger.py
python modules/derpish-ledger/eval_challenge.py
# Optional: evaluate slice splits directly against a PR 362 checkout:
python modules/derpish-ledger/eval_challenge.py --derpish-dir <path/to/pr362/modules/derpish>
```

Dropped forks are kept as data in `rows/forks_log.csv`.
