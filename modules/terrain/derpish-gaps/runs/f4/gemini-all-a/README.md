# gaps-f4 · Gemini Forward Leg (`gemini-all-a`)

- **Harness branch:** `claude/derpish-gap-speedrun` (`57dea8d554`)
- **Derpish words (`DERPISH_DIR`):** `claude/derpish-high-faces-people` (`1eb70fce3f`)
- **Arm:** `GAPS_HABITS=all`
- **Sealed ask sets covered (both verified via `test_gaps.py` before prompting):**
  - `asks/f4-codex-derpy/rows/` (`box/codex-derpy/gaps-f4-asks` `70f720795b`, sha256 `9b4e0e0fa3fe1fa1d030f073687fbe390945f390b9c6fbc9dbdcf67cb0c75111`, 60 asks)
  - `asks/f4-gemini-derpy/rows/` (`box/antigravity-derpy/gaps-f4-asks` `a7cda8dc0d`, sha256 `498f27cf22defa334e1491238a1af6a3ab9c34b84ed3bd2e9ed7aca755d1f9fb`, 60 asks)
- **Output:** `forward.csv` — 120 rows (`model=gemini-all-a`), **1,230 steps**, **15 `missing:` lines**, **0 invented words** (verified against `gaps.words()` on `1eb70fce3f`).

## Codex blind back-read

Three fresh Codex readers each received 40 numbered sets of steps and the
standard back-reading instruction. The coordinator ran `gaps.py back` on
the PR 674 forward file at 65151df6 and shuffled its rows with Python
`random.Random(674).shuffle` before splitting into consecutive batches.
Readers received no asks, elements, node IDs, family labels or missing lines.
The coordinator restored the original model and node order in `back.csv`.

Both seals and both sets of module tests passed. All 120 replies were
nonempty and generated judge prompts in order when split by membership
in the two sealed trees. Independent meaning judgments remain open.
