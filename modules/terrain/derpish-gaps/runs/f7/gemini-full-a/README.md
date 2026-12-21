# gaps-f7 · Gemini Forward Leg — Full Word List (`gemini-full-a`)

- **Harness branch:** `claude/derpish-gap-speedrun` (`060899d4cc`, `gaps.py` unchanged since `58794688`)
- **Derpish words (`DERPISH_DIR`):** `claude/derpish-high-faces-people` (`f0b1581625`, 132 words, 9 habits — freeze candidate)
- **Arm:** `GAPS_HABITS=all`, full word list (no `GAPS_DROP`)
- **Forward writer:** Antigravity headless on DERPY (`antigravity-derpy`, Gemini family), executed across 4 fresh strictly blind subagent workers (30 asks each: `c1`, `c2`, `l1`, `l2`) that read only their single batch file containing the exact `gaps.py forward` preamble and ask text—never `categories.csv`, `elements.csv`, `predict`, `seals.csv`, or any repository files.
- **Sealed ask sets covered (both seals verified via `gaps.check_seal()` before prompting):**
  - `asks/f7-codex-beast/rows/` (`box/codex-beast/gaps-f7-asks` `9cbf5329e7`, sha256 `ed757aa492a3882448af480a97700e967ae387c68174868a7a7884490cb2bbbf`, 60 asks `f7cb011`..`f7cb106`, 200 elements)
  - `asks/f7-local-derpy/rows/` (`box/antigravity-derpy/gaps-f7-asks` `ce1b30de36`, sha256 `88d49216f4c9b1f4c3d188e840032322c272eb5bf53f114b394d3980fad79ccd`, 60 asks `f7ld01`..`f7ld60`, 200 elements)
- **Output (`forward.csv`, `model=gemini-full-a`, sha256 `77efbe68a88bac02784e86e0ed20d5f32c85938392cd1a8291701a0d991c6730`):**
  - **120/120 rows**, **1,842 steps** (`do()` = 18, 1.0%), **94 distinct words used** out of 132, **14 `missing:` lines**, **0 invented words**, **0 unparsed `other` lines**, **0 zero-step / all-`missing:` rows**, **0 forward/self `#k` step-reference errors** (verified against `gaps.words()` on `f0b1581625`).
  - Usage of the 9 new words added since `d7e5dc79`: **54 total uses across 8/9 words** (`compare` 13, `match all by` 11, `set aside` 9, `is between` 9, `distance between` 8, `median of` 2, `first where` 1, `whole number field` 1).
  - Per-half breakdown:
    - `f7-codex-beast`: 60/60 asks, 582 steps (`do()` = 13, 2.2%), 4 `missing:` lines, 0 invented, 0 other
    - `f7-local-derpy`: 60/60 asks, 1,260 steps (`do()` = 5, 0.4%), 10 `missing:` lines, 0 invented, 0 other
  - `gaps.py back` verified on both halves (60/60 + 60/60 prompts, 0 `(no steps)`).
- **Independent back-reading & judging:** open for non-Gemini families (Claude / Codex).
- **Checks (G09–G11):** observed `gaps.check_seal()` OK on both F7 halves, `test_gaps.py` OK, `test_terrain.py` 6/6 OK, `gaps.py back` 120/120 OK (0 `(no steps)`); unverified: independent back-reading and blind judging.
