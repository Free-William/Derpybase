# D2 Gemini replies on Derpy

All 12 conditions ran on 2026-12-19 UTC using Gemini via Antigravity CLI (`antigravity` on DERPY, High reasoning effort). Each packet ran in a separate fresh subagent session (`invoke_subagent`) with no inherited conversation context.

The stripped trial directory was built from `6d7d296fc3` on `claude/derpish-conditions` with `rows/d2/keys.csv`, `rows/d2/gold-replies.jsonl`, `rows/keys.csv` (replaced with header-only stub for `conditions.py` import), and all prior replies/scores/tables removed before any session started. Each session was instructed to read only its assigned packet file.

The three Pip setups (`d03`, `d13`, `d23`) ran `python modules/cloud-trials/conditions/conditions.py pip` locally inside the stripped trial directory:
- `d03`: 7 Pip calls across 6 tasks
- `d13`: 7 Pip calls across 6 tasks
- `d23`: 6 Pip calls across 6 tasks

No local language models were run. The coordinator verified JSONL structure, task order (`D01`–`D06`), and non-empty `derpish`/`answer` fields only; scoring and judging are separate.
