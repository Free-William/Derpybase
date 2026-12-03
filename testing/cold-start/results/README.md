# Cold-start results

One row per finding in [`findings.csv`](findings.csv), so a finding can't quietly disappear: each one ends as **fixed** (with where), **routed** (to the work that owns that file), **open**, or **known limit** (with the reason). The next run can then show what changed.

| Column | Meaning |
|---|---|
| `finding_id` | `CS-<run>-<n>`, for example `CS-AI1-07` |
| `run` | `AI1` for the AI stand-ins of 2026-12-03; `H1`, `H2`, `H3` for the first human testers |
| `tester` | profile only (data, hobbyist, developer), never a name unless they asked to be credited |
| `track` | `run`, `chat` or `read` |
| `where` | the file and line, page and section, or command |
| `what_happened` | what the tester did, said or hit, quoted where possible |
| `cost` | `quit` (would have left), `stuck` (needed a rescue or lost more than 2 minutes), `slowed`, or `nit` |
| `status` | `fixed`, `routed`, `open` or `known limit` |
| `fix` | the change, or where it went |

Each run's narrative goes in its own file: [`2026-12-03-ai-stand-ins.md`](2026-12-03-ai-stand-ins.md) is the first. Human runs go in `YYYY-MM-DD-<profile>.md`, with the observer sheet and the form pasted in (no names, no recordings in the repository: link a recording only if the tester agreed).
