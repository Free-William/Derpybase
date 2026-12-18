# H1 Blind Judge Receipt — Gemini 4 Neon (High) judging Haiku

- **Date:** 2026-12-18 (UTC)
- **Judge:** `gemini` (Gemini 4 Neon (High), via Antigravity on DERPY)
- **Player judged:** `haiku` (`claude-haiku-5-5`, cross-family: Google judging Claude)
- **Base commit:** `claude/cloud-homes` (`a36c318916`)
- **Isolation:** Three completely fresh isolated subagent contexts (`invoke_subagent`), one per blind sheet (`judge-homes-self.md`, `judge-homes-derpish.md`, `judge-homes-talk.md`). Each judge subagent read **only** its assigned `judge-homes-<level>.md` file, ran zero shell commands, listed zero directories, and never saw `key-homes-*.csv`, any other sheet, or any player replies.

## Files & SHA-256 (first 16 hex)

| File | SHA-256 (16) | Bytes | Items |
|---|---|---:|---:|
| `judge-homes-self.md` | `dffa6597138a5f16` | 35,325 | 119 |
| `judge-homes-derpish.md` | `6930ed8515dc83f5` | 26,565 | 119 |
| `judge-homes-talk.md` | `7e97808bfba0380f` | 10,743 | 28 |
| `gemini-judge-haiku-self.jsonl` | `b5538cc916399266` | 4,029 | 119 |
| `gemini-judge-haiku-derpish.jsonl` | `fd65c3a28773b32b` | 4,030 | 119 |
| `gemini-judge-haiku-talk.jsonl` | `bc7c22d83622c858` | 945 | 28 |

## Summary Scores (chance = 1/7 ≈ 14.3%)

| Level | Correct / Total | Share | Matched 4 probes (`P01,P07,P11,P14`) | Misses |
|---|---:|---:|---:|---|
| `self` | **116 / 119** | 97.5% | **28 / 28** (100.0%) | `j031` (`P13` mend→green), `j045` (`P13` green→lantern), `j088` (`P13` lantern→mend) |
| `derpish` | **116 / 119** | 97.5% | **28 / 28** (100.0%) | `j009` (`P16` kite→green), `j014` (`P04` green→kite), `j021` (`P15` kite→green) |
| `talk` | **27 / 28** | 96.4% | **27 / 28** (96.4%) | `j004` (`P14` workshop→green) |
| **All** | **259 / 266** | **97.4%** | — | 0 `not_json`, 0 `invented` |

## Per-Home Breakdown

| Home | `self` | `derpish` | `talk` |
|---|---:|---:|---:|
| `green` | 16/17 | 16/17 | 4/4 |
| `hearth` | 17/17 | 17/17 | 4/4 |
| `kite` | 17/17 | 15/17 | 4/4 |
| `lantern` | 16/17 | 17/17 | 4/4 |
| `mend` | 16/17 | 17/17 | 4/4 |
| `orchard` | 17/17 | 17/17 | 4/4 |
| `workshop` | 17/17 | 17/17 | 3/4 |

## Observation

Unlike Pocket Kin's lexical naive-Bayes scorer (`25/89 -> 29/89 -> 12/25`, with `hearth` at `0/14`), a cross-family frontier LLM blind judge identifies Haiku's seven homes near ceiling already at **`self` (116/119, 97.5%, including `hearth` 17/17)** and remains at ceiling in **`derpish` (116/119, 97.5%)** and **`talk` (27/28, 96.4%)**. All three `self` misses fell on `P13`; two of three `derpish` misses fell on out-of-vocabulary refusal probes (`P15`, `P16`) between `kite` and `green`. Because `self` already saturates frontier-judge accuracy through semantic charter/role signatures, any distinctiveness lift from Derpish or inter-home talk is ceiling-censored for a frontier LLM judge on these probes.
