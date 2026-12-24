# gaps-f6 · Gemini Forward Leg — Full Word List (`gemini-full-a`)

- **Harness branch:** `claude/derpish-gap-speedrun` (`27151122d8`)
- **Derpish words (`DERPISH_DIR`):** `claude/derpish-high-faces-people` (`d7e5dc79`, 123 words, 8 habits)
- **Arm:** `GAPS_HABITS=all`, full word list (no `GAPS_DROP`)
- **Forward writer:** Antigravity headless on DERPY (`antigravity-derpy`, Gemini family), executed across 4 fresh blind subagent workers (30 asks each: `c1`, `c2`, `g1`, `g2`) that saw only the `gaps.py forward` preamble and ask text—never `categories.csv`, `elements.csv`, `predict`, or the `cut-rare` arm.
- **Sealed ask sets covered (both seals verified via `gaps.check_seal()` before prompting):**
  - `asks/f6-codex-derpy/rows/` (`box/codex-derpy/gaps-f6-asks` `f138615ff1`, sha256 `2e01258a9a014258a041af45cfac5dc29d3d3ee9371bf082dbd4358962a9cf27`, 60 asks, 200 elements)
  - `asks/f6-gemini-derpy/rows/` (`box/antigravity-derpy/gaps-f6-asks` `b0ca2849a0`, sha256 `27fc0aba03161ba8639b143fea525e167e83e51954c3721554758c07cdeb789a`, 60 asks, 200 elements)
- **Output (`forward.csv`, `model=gemini-full-a`):**
  - **120/120 rows**, **1,687 steps** (`do()` = 34, 2.0%), **85 distinct words used** (including 23 distinct words from `shrink/cut-rare.txt`, 111 total uses—top: `new row` 26, `each pile` 19, `without repeats` 8, `year of` 8, `smallest of` 7, `share where` 6), **70 `missing:` lines**, **0 invented words**, **0 unparsed `other` lines**, **0 all-`missing:` rows** (verified against `gaps.words()` on `d7e5dc79`).
  - Per-half breakdown:
    - `f6-codex-derpy`: 60/60 asks, 533 steps (`do()` = 20, 3.8%), 59 `missing:` lines
    - `f6-gemini-derpy`: 60/60 asks, 1,154 steps (`do()` = 14, 1.2%), 11 `missing:` lines
  - `gaps.py back` verified on both halves (60/60 + 60/60 prompts, 0 `(no steps)`).
- **Independent back-reading & judging:** open for non-Gemini families (Codex / Claude).
- **Checks (G09–G11):** observed `test_gaps.py` OK, `test_terrain.py` 6/6 OK, `gaps.py back` 120/120 OK (0 `(no steps)`); unverified: independent back-reading and judging.
