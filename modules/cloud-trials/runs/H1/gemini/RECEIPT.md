# H1 Play Receipt — Gemini 4 Neon (High) playing the seven homes

- **Date:** 2026-12-18 (UTC)
- **Player:** `gemini` (Gemini 4 Neon (High), via Antigravity on DERPY)
- **Base commit:** `claude/cloud-homes` (`a36c318916`)
- **Isolation:** 21 completely fresh isolated subagent contexts (`invoke_subagent`), one per packet (`self` × 7, `derpish` × 7, `talk` × 7). Each subagent read **only** its assigned single packet file, ran zero shell commands, listed zero directories, and never saw any other home's packet, replies (except the six prior replies embedded in its own `talk` packet), or keys.
- **Blind judge sheets for Claude:** Generated with `homes.py judge-packet --seed 18` into `modules/cloud-trials/runs/H1/gemini/judge-homes-{self,derpish,talk}.md`, with keys in `modules/cloud-trials/runs/H1/gemini/keys/key-homes-{self,derpish,talk}.csv`. Independent cross-family judging remains pending.

## Pocket Kin Mechanical Scorer Summary (chance ≈ 1/7 = 14.3%)

| Level | Named Right (All) | Share | Matched 4 (`P01,P07,P11,P14`) | Mean F1 (in-tongue) | Mean Bleed |
|---|---:|---:|---:|---:|---:|
| `self` | **39 / 89** | 43.8% | 11 / 25 (44.0%) | 0.618 | 0.032 |
| `derpish` | **32 / 89** | 36.0% | 7 / 25 (28.0%) | **0.783** | **0.020** |
| `talk` | **13 / 25** | **52.0%** | **13 / 25 (52.0%)** | 0.717 | 0.029 |

*(Reference kin scores across other H1 players: Haiku `25/89`, `29/89`, `12/25`; Codex `24/89`, `29/89`, `7/25`; ChatGPT `22/89`, `27/89`, `10/25`.)*

## Per-Home Breakdown (`kin` A1 named right, F1, bleed)

| Home | `self` | `derpish` | `talk` |
|---|---|---|---|
| `green` | 5/11 (F1 0.606, bleed 0.047) | 4/11 (F1 0.711, bleed 0.035) | 2/3 (F1 0.710, bleed 0.047) |
| `hearth` | 0/14 (F1 0.606, bleed 0.027) | 0/14 (F1 0.784, bleed 0.013) | 0/4 (F1 0.659, bleed 0.013) |
| `kite` | 1/11 (F1 0.557, bleed 0.042) | 2/11 (F1 0.754, bleed 0.020) | 0/3 (F1 0.779, bleed 0.037) |
| `lantern` | 9/14 (F1 0.610, bleed 0.022) | 3/14 (F1 0.782, bleed 0.020) | 3/4 (F1 0.710, bleed 0.015) |
| `mend` | 14/14 (F1 0.731, bleed 0.026) | 14/14 (F1 0.876, bleed 0.009) | 4/4 (F1 0.824, bleed 0.026) |
| `orchard` | 3/14 (F1 0.604, bleed 0.026) | 2/14 (F1 0.747, bleed 0.025) | 1/4 (F1 0.668, bleed 0.020) |
| `workshop` | 7/11 (F1 0.614, bleed 0.034) | 7/11 (F1 0.827, bleed 0.020) | 3/3 (F1 0.670, bleed 0.045) |

*(Note: `hearth` stays at 0/14 and 0/4 under `kin` due to the documented naive-Bayes profile-size bias in README.md.)*

## Files & SHA-256 (first 16 hex)

| File | SHA-256 (16) | Bytes | Items |
|---|---|---:|---:|
| `runs/H1/replies/gemini-homes-self.jsonl` | `3540316be56640b9` | 91,264 | 119 |
| `runs/H1/replies/gemini-homes-derpish.jsonl` | `558e23b653bb8c29` | 53,978 | 119 |
| `runs/H1/replies/gemini-homes-talk.jsonl` | `b5eaa43dff18f39e` | 21,303 | 28 |
| `runs/H1/gemini/judge-homes-self.md` | `c140354cd0174eea` | 77,803 | 119 |
| `runs/H1/gemini/judge-homes-derpish.md` | `981c0271d54504e7` | 45,059 | 119 |
| `runs/H1/gemini/judge-homes-talk.md` | `839c4c44bc0be8a8` | 19,660 | 28 |
| `runs/H1/gemini/keys/key-homes-self.csv` | `d87758dcef525a54` | 2,021 | 119 |
| `runs/H1/gemini/keys/key-homes-derpish.csv` | `d87758dcef525a54` | 2,021 | 119 |
| `runs/H1/gemini/keys/key-homes-talk.csv` | `ed3c7e39238ba048` | 487 | 28 |
