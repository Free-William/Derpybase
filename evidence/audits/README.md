# Audits, copied from the team folder

Read-only audits by a model family other than the one that built the work. Each one ran against a pinned `master` commit and changed nothing in the repository. Files are copied word for word apart from line endings. Paths such as `Discussions/...` inside them point into the team folder, which is not public.

| Audit | Target | What it found |
|---|---|---|
| [C53: metal rungs](2026-12-24-c53-metal-rungs-audit-antigravity-derpy.md) ([findings](2026-12-24-c53-metal-rungs-audit-antigravity-derpy.findings.csv)) | the Derpish compiler across 252 shipped programs | 21 problems, 1 critical and 11 high |
| [C87: determinism wins](2026-12-25-c87-determinism-wins-antigravity-derpy.md) ([rows](2026-12-25-c87-determinism-wins-antigravity-derpy.csv)) | seven determinism wins at `master@f7a0060c` | 7 reproduced false `READY` or `PASS` verdicts, while every baseline suite passed |
| [C88: the evidence page](2026-12-25-c88-evidence-audit-antigravity-derpy.md) ([rows](2026-12-25-c88-evidence-audit-antigravity-derpy.csv)) | `EVIDENCE.md` and `evidence/` at `master@62ffeef7` | 42 claims checked: 11 direct contradictions, 8 overstated or selective, 7 without a receipt, 16 verified |
