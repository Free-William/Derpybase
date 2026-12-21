# Rules-First English -> Derpish (Gemini / Antigravity on DERPY)

- **Profile:** `profile: enthusiast-unified (DERPY)`
- **Family / Writer:** `gemini` (`google`) / `antigravity-derpy`
- **Base commit:** `b44f8376` (`claude/pip-pairing`, words frozen at PR 611 `f0b15816`; 0 new Derpish words)
- **Blind protocol:** Built strictly from `train` examples at `b44f8376` without inspecting any other family's `rules-first` branch or Discussions, and without peeking at held-out `test` asks while authoring `phrases.csv` (`sha256=54d7b00ebf49851aa9f1e831fc405310fc1f4bf43a8536f8adca4e0f3679bc52`).

## Architecture (Data First, Code Last)

- `phrases.csv` — 93 pure-row phrase rules (`66` `strict` + `27` `fork_open_verb`): `id,scope,tier,pattern,emit,note`. Zero hardcoded Derpish words in Python.
- `rules_first.py` — generic row compiler + Pip (`unsure.understand`) admission check + High->plain `to_pathway()` projection. Any ask with an unmatched or Pip-refused sentence is left uncovered and emitted to `fallback_held_*.jsonl` for the BEAST GPU hybrid translator.
- `eval_rules.py` — deterministic held-out evaluator splitting **natural** (`D1`, `family=ours`) vs **synthetic** (`pp3` + `lp`) and emitting `results.csv` + hybrid fallback JSONLs.
- `test_rules_first.py` — verifies CSV integrity, frozen vocabulary compliance, strict operator translation, pair/multi-step rules, and High->plain pathway round-trips.

## Held-Out Results (346 held asks: 59 natural, 287 synthetic)

### Primary (`strict`, 66 rows — precision-first, zero open-verb guessing)

| Split | Total | Covered | Coverage | Exact | Wrong | Precision | Exact Pathways | Sentence Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Natural (`D1`, `ours`)** | 59 | 0 | 0.0% | 0 | 0 | — | 0 | 0 / 131 (0.0%) |
| **Synthetic (all)** | 287 | **223** | **77.7%** | **223** | **0** | **100.0%** | **223** | **1,277 / 1,341 (95.2%)** |
| ↳ `english to steps` (`pp3`) | 65 | 5 | 7.7% | 5 | 0 | 100.0% | 5 | 140 / 200 (70.0%) |
| ↳ `english to long steps` (`lp`) | 51 | 49 | 96.1% | 49 | 0 | 100.0% | 49 | 500 / 502 (99.6%) |
| ↳ `english to group steps` (`lp`) | 171 | 169 | 98.8% | 169 | 0 | 100.0% | 169 | 637 / 639 (99.7%) |
| **Combined** | 346 | **223** | **64.5%** | **223** | **0** | **100.0%** | **223** | 1,277 / 1,472 (86.8%) |

Hybrid fallback (`fallback_held_strict.jsonl`): **67 distinct asks** (3 natural, 64 synthetic).

### Unconventional Fork (`fork_open_verb`, +27 rows kept as data — train-only imperative `your way` verbs + open-noun slots)

| Split | Total | Covered | Coverage | Exact | Wrong | Precision | Exact Pathways | Sentence Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Natural (`D1`, `ours`)** | 59 | 0 | 0.0% | 0 | 0 | — | 0 | 0 / 131 (0.0%) |
| **Synthetic (all)** | 287 | **278** | **96.9%** | **273** | **5** | **98.2%** | **273** | **1,332 / 1,341 (99.3%)** |
| ↳ `english to steps` (`pp3`) | 65 | 60 | 92.3% | 55 | 5 | 91.7% | 55 | 195 / 200 (97.5%) |
| ↳ `english to long steps` (`lp`) | 51 | 49 | 96.1% | 49 | 0 | 100.0% | 49 | 500 / 502 (99.6%) |
| ↳ `english to group steps` (`lp`) | 171 | 169 | 98.8% | 169 | 0 | 100.0% | 169 | 637 / 639 (99.7%) |
| **Combined** | 346 | **278** | **80.3%** | **273** | **5** | **98.2%** | **273** | 1,332 / 1,472 (90.5%) |

Hybrid fallback (`fallback_held_fork.jsonl`): **12 distinct asks** (3 natural, 9 synthetic).

## Key Takeaways

1. **Train-derived imperative `your way` verbs generalize cleanly (`50/50` exact, `0` errors):** All 50 additional `your way` held tasks covered by `F02`–`F26` matched gold verbatim.
2. **All 5 fork errors come from one unstated synonym (`F01`):** `"Extract the venue from each flyer."` literals `"venue"`, whereas gold silently renamed the field to `"venue name"`. Keeping `strict` as the default preserves **100.0% precision (223/223, 0 wrong)** while `fork_open_verb` documents the exact boundary between literal extraction and glossary/model synonym resolution.
3. **Natural vs synthetic gap is stark (`0%` vs `77.7%–96.9%`):** Natural asks require open-ended multi-step synthesis and genuinely belong to the model arm; structured pipelines are almost entirely deterministic rows.
4. **Beyond the baseline:** Every exact rule translation also compiles cleanly into a full Pip-verified **High -> plain pathway** (`223/223` strict, `273/273` fork), and emits sentence-level diagnostics alongside whole-ask fallback JSONLs for the BEAST GPU hybrid arm.

## Reproduce

```bash
python -m unittest modules/pocket-kin/train/rules_first_gemini/test_rules_first.py
python modules/pocket-kin/train/rules_first_gemini/eval_rules.py
```
