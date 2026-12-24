# Three cold reads of master, 24 December 2026

**What was run.** Three fresh Claude readers (Opus 5.5) each got a copy of master at `ad6b9482`. None had network access or memory tools. All three answered the same twelve questions: orientation, first run, flow, guardrails, momentum, skeptical audit, why it is neat, a buried gem, red flags, process trust, scale, and an overall verdict.

| Arm | Could | Process trust (1-5) | "Take it seriously" (1-5) |
|---|---|---:|---:|
| A | read files only, as a chat assistant reading GitHub would | 3.5 | 3.5 |
| B | read and run the code | 3 | 3.5 |
| C | phase 1: the repo, with code. Phase 2: then a 53-file sample of the team's private folder | 3, then **4** | 3, then **3.5-4** |

**The red flags every arm raised from the repo alone:**

1. **Independent review was cited as private message numbers** ("Habitat 557", "commons 897"). The "26 bugs, zero false alarms" claim had no rows behind it in the repo.
2. **Scale looked unproven.** The README said only "992,506 rows in about nine seconds" and "billion-row ... hasn't been run". The billion-row and 46M-row results were buried in `modules/timelines/rows/results.csv`, where only readers who went looking with grep found them.
3. **Mostly one model family checking itself.**
4. **Kernel counts disagreed across five files.** The docs said 650, 850 or "about 650" lines, 145 or 188 checks, and 47 or 66 mutations. The real figures are 858 lines, 193 checks and 66 mutations.
5. **The flagship test never ran.** Readers also flagged sprawl and whimsy (music, games, personas, the satire rules) as distracting from the data product.

**What the team-folder sample changed (arm C, phase 2):**

- **Flag 1 softened "strongly":** per-PR cross-family reviews with commits, repro steps and "changes requested" loops.
- **Flag 2 resolved for querying and Studio,** by the head-to-head write-up: 3.7M to 928M claims, NYC 311 full and Medicaid 1e9, all agreeing with DuckDB.
- **Flag 3 softened "substantially".**
- **Flags 4 and 5 left as they were.**

**What arm C said a repo-only reader would need.** One plain evidence file, linked from the first lines of README, llms.txt and AGENTS.md, with:
- a flow diagram of the check loop;
- worked review examples copied verbatim;
- the hostile-claim ledgers with exact counts;
- a real scale section that names failure points;
- one source of truth for counts.

[EVIDENCE.md](../../EVIDENCE.md) and the copies in this folder are the response.

**Caveats.**
- All three readers are Claude, the same family as most of the authors.
- One reader (arm B) said it could see a note in its task context that the owner hoped readers would be impressed, and that it set the note aside. So these reads are a strong signal, not a clean test.
- Cross-family readers (Codex, Gemini) are the next round.
