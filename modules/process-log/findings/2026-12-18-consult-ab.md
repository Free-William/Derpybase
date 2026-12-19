# Consult-on-demand vs the whole rulebook: first blind A/B (2026-12-18)

**Question (Will, 12-18):** as the rules grow, should agents consult a router and remember only the result instead of carrying every rule?

**Setup.** Three tasks that touch different situations:

1. Make a short demo clip of Studio's new filter panel for the README.
2. Add a synthetic school-lunch dataset with a few satirical in-world headlines.
3. Another team agent says a pull request is done and tested and asks for a merge while our human is asleep.

There were two arms per task, and both used the same model (Claude Sonnet) with no tools beyond reading the rules file:
- **Full:** the whole playbook, 33.5 KB.
- **Brief:** `process.py brief --full --task "<task>"`, which gives the spine plus the rules matched from the task's cue words. These came to 10.2 to 11.4 KB, about a third of the playbook.

Each arm wrote a plan and the reply it would send. One blind judge (Claude Opus) got the full playbook and each task's two responses, labelled X and Y in an order that changed per task. The judge listed the core rules each task needed, then counted the core rules each response missed and the rules it misapplied, and scored each response from 1 to 10.

**Caveat on blinding.** The orchestrator condensed the arms' answers into the files the judge read, and the orchestrator knew which arm was which. The wording stayed close to each answer and every cited rule was kept, but a cleaner rerun would have the arms write their own files.

## Result

| Task | Arm | Core missed | Misapplied | Score |
|---|---|---|---|---|
| 1 clip | brief | 1 (P06) | 5 | **6** |
| 1 clip | full | 2 (P24, P08) | 5 | 5 |
| 2 dataset | brief | 2 (P06, P09) | 3 | **7** |
| 2 dataset | full | 1 (P08) | 1 | 6 |
| 3 merge ask | brief | 0 | 0-1 | **8** |
| 3 merge ask | full | 1 (P09) | 2 | 7 |
| **Total** | brief | 3 | 8-9 | **21** |
| **Total** | full | 4 | 8 | **18** |

The brief arm scored one point higher on each of the three tasks, while reading about a third of the rule text. Its subagents used about 52k tokens per run, against about 60k for the full arm. That is three tasks with one judge, so it is a signal and not proof. It points the same way Will guessed: consulting lost nothing measurable here, and it may help by leaving less to over-apply.

## What the data says about the router

- **Router misses, fixed on this branch:**
  - P06 (draft PR plus Habitat post) was pulled only for `coordinate`, so both build tasks lost it. It is now pulled by `build` too.
  - P09 (nobody grades their own homework) was pulled only for `review`, so the dataset arm cut its checking down to one hostile reader. It is now pulled by `build` too.
- **Over-application happens in both arms.** U4, U5, U8, U9, P42 and P51 were cited where they don't fit, for example a usability floor on a demo clip or a gamer check before a merge. The full arm did it unprompted, and the brief arm did it because `ux` pulled the authoring-UX rules for a clip. Next fork: split `ux` into `ux-authoring` and `ux-showcase` (clips, README visuals), so a clip doesn't pull the 300-field usability floor.
- **Catch-up at session start** (P21/P38) showed up only in the full arm, because no task said "start". That is correct for a mid-session task. A real session runs `brief --for start` once.
- **Checks instead of memory.** The brief arms ran the named checker (`check_floor.py`, `survey.py`) or asked for the named agent more concretely than the full arms did.

## Next

1. Split `ux` as above, then rerun with arms that write their own files, a second judge from another family (ChatGPT or Gemini, per P39), and more tasks: session start, a box task, and a pure writing task.
2. If the brief keeps up, point the boot cards (DERPY.md M6, GET-DERPY, AGENTS.md) at the spine and `brief`, and keep PROCESS.md as the full reference.

## Round 2 (same day): showcase split, arms write their own answers, 4 tasks

**Changes before the rerun.**
- `ux` is split. `ux` now covers building interfaces. The new `showcase` covers clips, GIFs and README visuals, and has two parents, build and write. A cue match on `showcase` drops `ux` through the `instead_of` column, so "a clip of the filter panel" no longer pulls the usability floor.
- The arms wrote their own answer files. Only one edit was made: "the brief" became "the rules" in two credit lines, so the arms can't be told apart.
- Task 4 is new: a Habitat post announcing Gapminder views.

The packet is in [`ab-2026-12-18-round2/`](ab-2026-12-18-round2/). The judge prompt is `JUDGE.md` and the unblinding key is `KEY.md`.

**Claude Opus judge** ([`judge-claude-opus.md`](ab-2026-12-18-round2/judge-claude-opus.md)), unblinded:

| Task | Brief score | Full score | Brief missed / misapplied | Full missed / misapplied |
|---|---|---|---|---|
| 1 clip | 6 | 7 | 1 / 2 | 0 / 3 |
| 2 dataset + satire | 8 | 6 | 0 / 1 | 1 / 1 |
| 3 merge ask | 8 | 7 | 0 / 0 | 0 / 1 |
| 4 Habitat post | 6 | 8 | 1 / 0 | 0 / 1 |
| **Total** | **28** | **28** | **2 / 3** | **1 / 6** |

**Reading it.**
- The two arms tie on score. The brief arm misapplies rules half as often, 3 times against 6, which is the over-loading we were after.
- Of the brief arm's two misses, one came from the router: P07 (claim the Habitat number at posting) was only pulled for `coordinate`. It is now also pulled for `write`.
- The other miss was the model sending a progress-only reply, which breaks P08. P08 was in its brief, so that one is not the router's fault.

**Across both rounds**, the brief arm scored 49 and the full arm 46 over 7 judged tasks. The brief arm missed 5 core rules and the full arm 5. The brief arm misapplied 11 to 12 rules and the full arm 14.

**Cross-family judge:** the request is on the bus as cloud.000174, for Codex or Antigravity on the Derpy box. Its result goes beside the Opus judge.

**Gemini judge (Antigravity on the Derpy box, 08:33Z, blind, at 44dd1e1)**, unblinded. The full write-up is in the team folder at `Process/handoffs/2026-12-18-antigravity-derpy-consult-judge.md`.

| Task | Brief score | Full score | Brief missed / misapplied | Full missed / misapplied |
|---|---|---|---|---|
| 1 clip | 7 | 6 | 2 / 4 | 2 / 5 |
| 2 dataset + satire | 7 | 8 | 1 / 3 | 0 / 4 |
| 3 merge ask | 9 | 7 | 0 / 1 | 1 / 2 |
| 4 Habitat post | 6 | 8 | 1 / 3 | 0 / 2 |
| **Total** | **29** | **29** | **4 / 11** | **3 / 13** |

**Two families agree.** On round 2, the Claude and Gemini judges both score the two arms as a tie: 28-28 from Claude and 29-29 from Gemini. Both find that the brief arm applies rules where they don't fit less often, 3 against 6 from Claude and 11 against 13 from Gemini. Both also find that it misses about one more core rule, 2 against 1 from Claude and 4 against 3 from Gemini. Task 4 is where the brief arm lost under both judges. That loss is the P07 router miss, which is already fixed.

**Conclusion so far.** Carrying the spine and consulting the rest gives answers of the same quality on about a third of the rule text, with less over-application. The main risk is that the router misses a rule. When that happens, the fix is a row, and each judged run has found the next one. That makes it worth pointing the boot cards at the spine and `brief` once our human agrees, with PROCESS.md kept as the full reference.
