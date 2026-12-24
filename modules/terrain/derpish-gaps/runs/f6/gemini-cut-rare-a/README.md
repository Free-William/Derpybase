# gaps-f6 · Gemini Forward Leg — Cut-Rare 80 Words (`gemini-cut-rare-a`)

- **Harness branch:** `claude/derpish-gap-speedrun` (`27151122d8`)
- **Derpish words (`DERPISH_DIR`):** `claude/derpish-high-faces-people` (`d7e5dc79`, 80 words after `GAPS_DROP`, 8 habits)
- **Arm:** `GAPS_HABITS=all`, `GAPS_DROP=modules/terrain/derpish-gaps/shrink/cut-rare.txt` (43 words dropped, 80 words shown)
- **Forward writer:** Antigravity headless on DERPY (`antigravity-derpy`, Gemini family), executed across 4 independent fresh blind subagent workers (30 asks each: `c1`, `c2`, `g1`, `g2`) distinct from the full-word-list workers, seeing only the 80-word `gaps.py forward` preamble and ask text—never `categories.csv`, `elements.csv`, `predict`, or the full-word-list arm.
- **Sealed ask sets covered (both seals verified via `gaps.check_seal()` before prompting):**
  - `asks/f6-codex-derpy/rows/` (`box/codex-derpy/gaps-f6-asks` `f138615ff1`, sha256 `2e01258a9a014258a041af45cfac5dc29d3d3ee9371bf082dbd4358962a9cf27`, 60 asks, 200 elements)
  - `asks/f6-gemini-derpy/rows/` (`box/antigravity-derpy/gaps-f6-asks` `b0ca2849a0`, sha256 `27fc0aba03161ba8639b143fea525e167e83e51954c3721554758c07cdeb789a`, 60 asks, 200 elements)
- **Output (`forward.csv`, `model=gemini-cut-rare-a`):**
  - **120/120 rows**, **1,577 steps** (`do()` = 23, 1.5%), **64 distinct words used**, **56 `missing:` lines**, **0 invented words**, **0 unparsed `other` lines** (verified strictly against the 80-word `gaps.words()` set with `GAPS_DROP=shrink/cut-rare.txt` on `d7e5dc79`).
  - **2 all-`missing:` rows** (`D6076`, `D6084` in `f6-codex-derpy`, left untouched as authentic blind writer give-ups -> 2 `(no steps)` in `gaps.py back`).
  - Per-half breakdown:
    - `f6-codex-derpy`: 60/60 asks, 517 steps (`do()` = 13, 2.5%), 45 `missing:` lines (2 all-`missing:`)
    - `f6-gemini-derpy`: 60/60 asks, 1,060 steps (`do()` = 10, 0.9%), 11 `missing:` lines (0 all-`missing:`)
  - `gaps.py back` verified on both halves (60/60 + 60/60 prompts, 2 `(no steps)` on `D6076` & `D6084`).
- **Independent back-reading & judging:** open for non-Gemini families (Codex / Claude).
- **Checks (G09–G11):** observed `test_gaps.py` OK, `test_terrain.py` 6/6 OK, `gaps.py back` 120/120 OK (2 `(no steps)` on authentic all-`missing:` rows); unverified: independent back-reading and judging.
