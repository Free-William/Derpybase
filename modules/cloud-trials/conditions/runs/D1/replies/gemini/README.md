# D1 Gemini replies and blind judgments on Derpy

All 16 D1 conditions (`c00`–`c07`, `c10`–`c17`; 192 replies) and all 780 blind cross-family judgments ran on 2026-12-19 UTC using Gemini via Antigravity CLI (`antigravity` on DERPY, High reasoning effort).

## Isolation and Trial Setup
- Base commit: `6d7d296fc3` on `claude/derpish-conditions`.
- Each of the 16 condition packets was generated via `conditions.py packet all` into a stripped trial directory where `rows/keys.csv` was replaced with an empty header-only stub (`task,kind,arg`), and all `rows/d2*`, `runs/D1/replies`, `runs/D1/scores.csv`, `runs/D1/judged.csv`, `runs/D1/judge-replies-*.jsonl`, and `runs/D1/table*.md` files were deleted before any session started.
- Each condition ran in its own fresh subagent session (`invoke_subagent`) with no inherited conversation history and instructions to read only its single assigned packet.
- The four Pip setups ran `python modules/cloud-trials/conditions/conditions.py pip` locally inside the stripped trial directory:
  - `c06`: 14 Pip calls across 12 tasks
  - `c07`: 13 Pip calls across 12 tasks
  - `c16`: 13 Pip calls across 12 tasks
  - `c17`: 14 Pip calls across 12 tasks

## Blind Judging and Judge-Key Statement
- **Claude sheets (`runs/D1/judge-replies-gemini.jsonl`):** 396 judgments across `runs/D1/judge/judge-T01.md` through `judge-T12.md` (33 answers per task, 12 separate fresh judging subagent sessions, 0 missing/duplicate IDs).
- **OpenAI sheets (`runs/D1/judge-openai-replies-gemini.jsonl`):** 384 judgments across `runs/D1/judge-openai/judge-T01.md` through `judge-T12.md` (32 answers per task, 12 separate fresh judging subagent sessions, 0 missing/duplicate IDs).
- **Judge-key statement:** No `judge-key.csv` or any mapping from anonymized answer IDs (`TNN-xxxxxx`) to model names or condition setups existed in the repository checkout or was seen by the coordinator or any judging subagent. No other judge's scores (`judge-replies-codex.jsonl` or `judge-replies-sonnet.jsonl`) were read prior to or during judging. Every judging subagent read only its single anonymized `judge-TNN.md` file.
