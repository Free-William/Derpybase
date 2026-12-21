# D2 Codex replies on Derpy

All 12 conditions used Codex with model `gpt-6.3-astra` and medium reasoning effort on 2026-12-19 UTC. Each packet ran in a fresh session with no inherited conversation. Each session received its own packet path and output path.

The shared trial worktree was based on `45afed372897844bded3ee117b278cf1d2601f09` from `claude/derpish-conditions`. I removed `rows/d2/keys.csv` and `rows/d2/gold-replies.jsonl` from the worktree before starting any packet. Sessions were instructed to read only their assigned packet. File access was not sandboxed per packet.

The Pip sessions ran `python3 modules/cloud-trials/conditions/conditions.py pip` locally. No local language models ran. The coordinator checked JSON structure and task order only. Judging is separate.

Each of d03, d13 and d23 reported 12 Pip calls. Pip accepted each task on the second attempt. This records parsing only.
