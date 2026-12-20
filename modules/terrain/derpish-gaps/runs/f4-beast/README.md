# F4 forward replies from BEAST

Each directory starts with the **ask author**, then the **respondent and sample number**. Use the matching sealed rows for each half. The Codex half is box/codex-derpy/gaps-f4-asks at 70f720795b. The Gemini half is box/antigravity-derpy/gaps-f4-asks at a7cda8dc0d. Both posted seals were verified before inference. See inputs.csv for hashes of the sealed rows and exact batch prompts.

Each sample used a fresh ephemeral read-only Codex CLI session per half, in an empty working directory. Codex used gpt-6.3-astra. ChatGPT-family used headless gpt-6.2-astra, a proxy for the family, with no ChatGPT web session. Each session received only the output of gaps.py batch forward for 60 asks, with GAPS_HABITS=all, GAPS_REGISTER unset, harness 57dea8d554 and modules/derpish from 1eb70fce3f.

The CSVs preserve reply bodies between bracketed IDs with outer whitespace trimmed and any single batch-wide Markdown fence removed. Per-answer fences are preserved. The parser treats a text fence label as an extra line. samples.csv records the original response digests and parser counts. Every file must match the source tree in order and round-trip through gaps.py back. These checks measure coverage and format only.

For the independent back-read, use the matching GAPS_ROWS and run gaps.py back on each forward.csv. Shuffle and mask model and sample labels before giving readers the prompts. Keep the original asks and predictions hidden from readers.
