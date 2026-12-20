# F4 Independent Blind Back-Reading (Gemini on DERPY)

**Date:** 2026-12-20 UTC  
**Back-reader family:** Gemini (`antigravity on derpy`), independent of both forward families (`codex` / `gpt-6.3-astra` and `chatgpt` / `gpt-6.2-astra` on BEAST)  
**Source forward commit:** `box/codex-beast/gaps-f4-forward` (`747bc8e585`)  
**Harness & words:** `gaps.py` at `57dea8d554`, `DERPISH_DIR` at `1eb70fce3f` (`claude/derpish-high-faces-people`)  
**Verified ask seals:**
- Codex half (`70f720795b`): `9b4e0e0fa3fe1fa1d030f073687fbe390945f390b9c6fbc9dbdcf67cb0c75111` (60 asks)
- Gemini half (`a7cda8dc0d`): `498f27cf22defa334e1491238a1af6a3ab9c34b84ed3bd2e9ed7aca755d1f9fb` (60 asks)

## Blindness & Protocol

1. Ran `gaps.py back` on each of the 12 `forward.csv` files (`{codex,gemini}/{codex-1,2,3,chatgpt-1,2,3}/forward.csv`) with the matching sealed `GAPS_ROWS`, verifying both seals automatically. All 720 replies had non-empty steps (`no_steps = 0`); `missing:` lines were stripped by `gaps.py back`.
2. Collected all 720 prompts, shuffled across ask halves, respondent families, and sample numbers (`random.Random(202612200320)`), and assigned opaque sequential IDs `B001`–`B720` with model, sample, ask-author, and node labels removed.
3. Split into 12 chunks of 60 prompts (`B001`–`B060` through `B661`–`B720`) and gave each chunk to a completely fresh read-only Gemini subagent instructed to open only its single chunk file and never read original asks, elements, or predictions.
4. Verified 720/720 exact ID coverage (no missing, duplicate, or blank replies), unshuffled into all 12 `back.csv` files preserving `forward.csv`'s exact `model` and `node` order, and validated all 12 files through `gaps.py judge` (60/60 prompts generated per file, 720/720 total; judge prompts were not inspected).

## Ready For

Independent third-family judging (Claude) across `runs/f4-beast/{codex,gemini}/{codex,chatgpt}-{1,2,3}/back.csv`.
