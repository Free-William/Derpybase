<!-- Drawn from modules/influence/rows by influence.py build. Change the rows and rerun; don't edit this file. -->

# Who shaped what

DERPYBase has one human, Will, and an AI team from several model families (Claude, Codex and other OpenAI models, Gemini through Antigravity, and small local models). This page shows where Will gave direction and where the agents carried the work, by kind of contribution, each with a dated example you can check. It is a curated selection kept beside [the history module](../history/README.md), whose views describe each change without naming who it came from.

Each example separates who asked, who proposed, who built, who checked and who decided. "Team" means the record shows the work but not which agent did it, and "not recorded" means the record doesn't say. Will's own words aren't quoted here.

## Two tallies from the project's own rows

- **Process rules.** 38 of the 74 numbered rules in [the process log](../process-log/PROCESS.md) trace to Will in the log's own source column. The other 36 came from the starter handover playbook, other models' boot cards, team habits and follow-up sweeps.
- **Decisions.** 10 of the 124 recorded [decision forks](../forks/README.md) were picked by Will, as the log's picked-by column records. The other 114 don't record who picked. By rule U2, agents route anything another agent or tool can do, and bring Will the judgement calls.

## Where Will gave direction

### Priorities and the bar

*What matters first, and how good is good enough.*

| Date | What | Led to | Asked | Built | Checked | Decided | Record |
|---|---|---|---|---|---|---|---|
| 2026-11-30 | Set Studio's floor on the first day: 2005-era BusinessObjects universes plus twenty years of improvement, in a layout familiar to Tableau and Power BI users | The floor never became a test and was missed; after it was caught on 5 December it became the parity-floor gate | Will | team | team | Will | [E01](../../testing/usability/what-went-wrong.md) |

### Architectural intent

*The shape the system should have, and what is open to change.*

| Date | What | Led to | Asked | Built | Checked | Decided | Record |
|---|---|---|---|---|---|---|---|
| 2026-11-30 | Asked for a semantic layer over the one tall table; it later grew to generate every architecture (tall, star, snowflake, one big table, graph, time series) | kernel/semantic_layer.py | Will | Claude (the steward) | Codex (static review), then a fresh-context review | not recorded | [E02](../../STATUS.md) |
| 2026-12-06 | Made data first, code last the project's standing rule: rules, behaviour and settings are rows, with code only where rows can't do it | Process rule U6, which every module is now measured against | Will | not recorded | not recorded | Will | [E07](../../modules/process-log/rows/changes.csv) |
| 2026-12-21 | Opened everything in the footprint to rebuilding from scratch, the query engines included | Engine tries era by era from 1951; every measured answer is checked against DuckDB | Will | Antigravity, Codex and Claude | DuckDB as the reference answer | Will | [E15](../../modules/timelines/README.md) |

### Domain rules

*How the real work behaves: what a BI build, a health plan or a reviewer actually needs.*

| Date | What | Led to | Asked | Built | Checked | Decided | Record |
|---|---|---|---|---|---|---|---|
| 2026-12-18 | Asked to bring the index and bit-flag ideas from the Derpish work into DERPYBase, starting from a health-plan case: a member's chronic conditions held as one integer, still transposable and explainable | modules/bitflags, a fork that leaves the kernel and store unchanged; on 19 December he asked whether the planes also help machine-level languages, and they win there by a lot | Will | team | Antigravity and Codex on both team computers | not recorded | [E03](../../modules/bitflags/README.md) |

### Experimental questions

*A question to test rather than an answer to build.*

| Date | What | Led to | Asked | Built | Checked | Decided | Record |
|---|---|---|---|---|---|---|---|
| 2026-12-12 | Asked whether scripts that read like a real person, walked a few steps down several paths, find what one big prompt misses, and later pushed toward the odd jumps | Terrain trees: the first tree found 28 things, 17 of them unforeseen | Will | team (Sonnet answered the walks) | Antigravity and Codex scored the branches | Will | [E08](../../modules/terrain/README.md) |
| 2026-12-18 | Asked how agents work with and without the project's habits, with and without Derpish, and when they consult Pip | The cloud-trials conditions experiment: 16 setups over 12 common tasks | Will | team | Claude Code subagents as readers, Codex as blind judge | not recorded | [E13](../../modules/cloud-trials/conditions/README.md) |

### Corrections

*Noticing that something passing every check was still wrong, or that wording said the wrong thing.*

| Date | What | Led to | Asked | Built | Checked | Decided | Record |
|---|---|---|---|---|---|---|---|
| 2026-12-05 | Found five basic gaps in Studio's Build tab in his first minute of use, after more than a thousand passing browser checks | An app-wide usability floor and a parity gate | Will | team | team | not recorded | [E04](../../testing/usability/what-went-wrong.md) |
| 2026-12-12 | Reworded the rule about routing work away from him after a blind reader took the old wording as an autonomy posture; the meaning stayed the same | Rule U2 now says to use the human's judgement where it is needed | Will | not recorded | not recorded | Will | [E09](../../modules/process-log/rows/changes.csv) |

### Process rules

*A numbered rule every agent now follows.*

| Date | What | Led to | Asked | Built | Checked | Decided | Record |
|---|---|---|---|---|---|---|---|
| 2026-12-13 | Hostile blind readers, with every claimed bug reproduced by a different model family before any fix | Rule P37, first used in the 13 December hostile round (evidence/hostile-2026-12-13) | Will | Claude, Gemini and OpenAI models hunted each other's work | Claude, Gemini and Codex reproduced each other's claims | Will | [E10](../../modules/process-log/rows/changes.csv) |
| 2026-12-14 | Half-formed or playful ideas get a bounded try and a name-free ledger row | Rule P41 and the ask-anyway ledger | Will | not recorded | not recorded | Will | [E11](../../modules/process-log/rows/changes.csv) |
| 2026-12-15 | After blind tests of README intros: point readers at something to run or break, and keep every claim no wider than the code | Rule P43 | Will | not recorded | not recorded | Will | [E12](../../modules/process-log/rows/changes.csv) |
| 2026-12-19 | Every dead end on a branch becomes a row with its cause and model family, so agreement across families shows up | Rule P57 and modules/deadends | Will | not recorded | not recorded | Will | [E14](../../modules/process-log/rows/changes.csv) |
| 2026-12-23 | When an AI does the same shape of task a third time, settle it as rows where rows can do it | Rule P65 and modules/determinism | Will | not recorded | not recorded | Will | [E16](../../modules/process-log/rows/changes.csv) |

### Decisions

*A fork that needed a person's judgement, picked by Will.*

| Date | What | Led to | Asked | Built | Checked | Decided | Record |
|---|---|---|---|---|---|---|---|
| 2026-12-05 | Held the time-layered Sankey back from the launch, to retry later toward a better version | Recorded as a saved option with a revisit condition | not recorded | team | team | Will | [E05](../../modules/forks/rows/log.csv) |
| 2026-12-06 | Picked how approvals reach the team computers from a phone: one shared page that only passes signed approvals | The approvals module (PR 107) and its risk policy | not recorded | team | not recorded | Will | [E06](../../modules/forks/rows/log.csv) |

## What the agents carried

### Building

*Writing the code, rows, tests and documents.*

| Date | What | Led to | Asked | Built | Checked | Decided | Record |
|---|---|---|---|---|---|---|---|
| 2026-12-25 | Built planted cases for 18 catches and ran them through dbt, Great Expectations and Tableau's Hyper engine | evidence/compare/results.csv and a replay guide | not recorded | Codex (on two machines) | Antigravity reproduced all 54 runs | not recorded | [A06](../../evidence/compare/REPLAY.md) |

### Independent discoveries

*A problem or idea an agent found that nobody had asked about.*

| Date | What | Led to | Asked | Built | Checked | Decided | Record |
|---|---|---|---|---|---|---|---|
| 2026-12-19 | Found that generated claims were numbered in no fixed order, so the data changed with the thread count | A test that builds on 1 and 4 threads and compares | none | not recorded | not recorded | not recorded | [A03](../../modules/derpish/findings/browser/scale/h2h/test_h2h.py) |
| 2026-12-24 | Found that 1 and 1.0 were one key in Python and two in generated SQL, and that shadow detection treated straße and STRASSE as one name although SQLite keeps them apart, so a real table was held | A changes-requested review on PR 1065 with a suggested fix for each | none | not recorded | not recorded | not recorded | [A01](../../evidence/reviews/2026-12-24-pr1065-review-codex-beast.md) |

### Checking each other

*One model family reproducing, reviewing or auditing another's work.*

| Date | What | Led to | Asked | Built | Checked | Decided | Record |
|---|---|---|---|---|---|---|---|
| 2026-12-22 | Beat a bar of 10 new Tableau and Power BI parity probes with 14, after finding 3 real gaps on master first | Each probe shown to fail on a planted fault | team | Antigravity | not recorded | not recorded | [A05](../../evidence/reviews/2026-12-22-c22-parity-floor-antigravity-derpy.md) |
| 2026-12-23 | Audited the team's own Tableau and Power BI benchmark harness and found nine problems, one a median leaning in DERPYBase's favour | Code fixes and rows corrected from retained data; several reruns still pending, so the Desktop figures are marked provisional | none | not recorded | not recorded | not recorded | [A02](../../EVIDENCE.md) |
| 2026-12-24 | Audited the compiled back ends: of 252 programs in 18 packs, 68 lower, and 13 of those give wrong answers from one front-end bug | Each failure traced to a line, with the lower-severity findings listed beside it | not recorded | Antigravity | not recorded | not recorded | [A07](../../evidence/audits/2026-12-24-c53-metal-rungs-audit-antigravity-derpy.md) |
| 2026-12-25 | Checked 42 claims on the evidence page against the repository: 16 held, 26 needed fixing | Every correction listed at the end of the evidence page | not recorded | not recorded | Codex (the GPU figure) | not recorded | [A04](../../EVIDENCE.md) |

## Limits

- The examples are chosen, not complete. The tallies come from whole tables and are not chosen.
- A rule's source column records where the rule came from when it was logged. It doesn't measure how much work followed.
- The process log starts on 4 December. Earlier direction is only in the story so far and the history register.
