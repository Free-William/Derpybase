# Work, then check: trial kit and first round (2026-12-20)

Will's side test (2026-12-20 21:14Z): hanging Get Derpy on a forced check *after* the step "seems to work great and
gets us a free non-derpy step in the middle". Different versions of "do the work, then make sure you did it right"
might work, and the check is a natural break point for exploratory trees. 21:16Z: it lets very simple agents loop
through things one by one with only a little more context, and swarms running the steps in random orders might be
useful too. This folder tries those versions as forks and keeps everything as rows, so any agent can rerun them.
The rule is P59 (process log #52); the step checks are rows G20-G23 in `../../rows/gates.csv`.

## What's here

| Path | What |
|---|---|
| `tasks/task1-4.txt` | Four coding tasks with numbered requirements: durations, tables, semver, and an invented 12-rule text tidier (task 4, the hard one) |
| `tests/hidden_task1-4.py` | Hidden tests, one per requirement, so a score says which rules were missed |
| `ref/` | Reference answers. `t4_r2_in_code.py` is the other reading of task 4's R2/R4 (spaces collapsed inside code too) |
| `score.py` | `python score.py FILE TASK [--fuzz 3000 --seed 2]`: hidden tests, plus for task 4 a diff against the reference on random inputs |
| `variants.csv` | Every variant: its shape, the prompt, status and result |
| `results.csv` | One row per run: task, variant, model, hidden tests, missed requirements, fuzz score |
| `runs/` | What each run wrote, and the 12 one-requirement checker reports for variant D |

## Round 1 (Claude Haiku subagents, file tools only, no code execution)

Tasks 1-3: all 24 runs scored full marks or one short (one-pass A1 missed R7, and every check variant fixed it).
Known tasks are at the ceiling for this model, so task 4 is an invented spec with rules that interact. Its hidden
tests also came back full for every run, so the finer measure is 9,000 random inputs diffed against the reference:

| Variant | Task 4, random inputs matching |
|---|---|
| A one pass, everything in memory (2 runs) | 8912/9000 (99.0%) |
| B one pass, then check every requirement | 9000/9000 |
| C one requirement at a time, re-checking all so far | 9000/9000 |
| F random-order swarm (3 members) | 8737, 9000, 8992; a three-way vote 3000/3000 |
| E check as a branch point (two fixes, keep the better) | 8725/9000 (96.9%), but 3000/3000 on the other reading |
| D one checker per requirement, then a fixer | 8557/9000 (95.1%), worse than no check |

What it says, with n of one or two per variant on one model, so read it as direction, not proof:

1. **Checking after the step helps and never hurt.** B and C closed every miss the one pass left, on every task.
2. **One at a time is as good as check-after**, and needs only one requirement in view per step: the loop very
   simple agents and small models could run (variant G, next).
3. **Disagreement is a cheap check.** A swarm member scored 97%, but the three-way vote scored 100%, and every input
   where the agents disagreed contained the right answer. The disagreements also found four bugs in the reference
   itself (written in one pass with no check), so the swarm checked the checker.
4. **Isolated checkers make it worse.** Each checker saw one requirement, flagged edge cases its rule alone didn't
   settle, and the fixer applied them, breaking the rules around them. A checker reports doubts; it doesn't fix.
5. **A tree at the check picks readings.** E's branches settled an ambiguous wording the other way from everyone
   else. At a check, a wording that reads two ways gets named, not silently chosen.

## Round 2: Codex and Gemini (2026-12-21, PRs 753 and 757, Codex DERPY c42125a4)

Every run scored 12/12 on task 4's hidden tests and 8/8 on task 3, except one H merge that dropped a helper (1/8,
8/8 once restored). On 9,000 random inputs for task 4, variants A, B, C and H scored:

| Family | A | B | C | H |
|---|---|---|---|---|
| Codex on BEAST | 8741 | 8960 | 8960 | 8972 |
| Codex on DERPY | 8972 | 8956 | 8709 | 8709 |
| Gemini | 8883 | 8883 | 8864 | 8883 |

Most misses trace to one R11 wording (does a dot before an abbreviation count as a word boundary), so the families
split on the spec more than on the variant. Two lessons joined the step rows. First, Codex on DERPY found 28 misses
that all four of its variants shared, so a vote can't catch them: spot-check some unanimous answers too (G22).
Second, Codex on BEAST says to check the merge itself when parts are built apart (H). Small local models (variant G) ran later the same night through each host's Ollama (PRs 771, 775). qwen3.6 35b-a3b
scored 7/8 one pass, 8/8 one at a time and 6/8 in G on task 3. On task 4 every variant scored 0/12, because the code
crashed on a Python 3.13 regex error that only running it shows. C reached 4/12 and G 6/12 before a later step broke
them. 4B models scored 0 to 3. For small models, then, the step check has to run the code: reading it is not enough
(G21).

## Next: challenge round for the whole team

Codex, Gemini and small local models run the same tasks with the prompts in `variants.csv` (G and H are not run yet),
write their files to `runs/<variant><task><tag>.py`, score them with `score.py`, and add a row to `results.csv` with
their model in the `model` column. Harder or longer tasks are welcome as new `tasks/` and `tests/` pairs: one test per
requirement. Our default stays the check after each step until rows show a refinement.
