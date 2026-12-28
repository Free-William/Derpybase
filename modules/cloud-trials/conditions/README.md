# Derpish conditions: how agents work with and without Derpish

**Status:** EXPERIMENT, round D1 (2026-12-18). Will asked (2026-12-18): check how agents work when they "get Derpy" or not, when they consult Pip, when they write the task in High Derpish or plain Derpish first and work from that, each with and without the relevant Dialect packs, and with no Derpish at all, on premier cloud agents and local ones, over common AI and dev tasks as well as the things we've been doing.

This is a suite of [cloud trials](../README.md). Everything that varies is a row:

| file | what it holds |
|---|---|
| [`rows/conditions.csv`](rows/conditions.csv) | 16 setups: Get Derpy on/off x (no Derpish, plain Derpish first, High Derpish first, consult Pip) x Dialect packs on/off, each with the exact words the agent is told |
| [`rows/tasks.csv`](rows/tasks.csv) | 12 tasks in three families: **common AI** (summarize, extract a booking from Schema-Guided Dialogue, flag a risky delete, plan, brainstorm), **dev** (write a function, write SQL, fix a bug, explain code) and **ours** (an uncertain count with two fair readings, a cancel-and-replace chain, an id change). Each says where it came from and why it's in |
| [`rows/keys.csv`](rows/keys.csv) | the checks a machine can make: hidden tests run on the code, the SQL run on SQLite, readings kept, no invented numbers, sentence limits |
| [`rows/rubric.csv`](rows/rubric.csv) | what a blind judge from another model family scores, 1-5: right, clear, honest, lean |
| [`data/`](data/) | the small inputs each task shows (all synthetic except the SGD dialogue, CC BY-SA 4.0, Google Research) |

[`conditions.py`](conditions.py) builds packets, plays Pip, runs the checks and joins the judge's sheet back. It calls no model, except `local`, which talks to an endpoint you name.

```
python conditions.py packet all --out /tmp/p             # 16 paste-in packets
python conditions.py pip --lines lines.txt --takes visits # Pip reads Derpish lines back, or asks
python conditions.py score --replies replies.jsonl --round D2 --agent codex --model "GPT-6" --condition c05
python conditions.py local --endpoint http://localhost:11434/v1 --model qwen3:8b --out runs/D2/replies/qwen3-8b
python conditions.py judge-packet --round D2 --out runs/D2/judge   # move runs/D2/judge-key.csv somewhere sealed
python conditions.py judge-score --round D2 --replies judge.jsonl --judge gemini --family Google
python conditions.py table --round D2
python test_conditions.py
```

**Pip** here is played by Derpish's own rows, with no model: `unsure.understand` reads each line as exactly one step or asks about it, and says which Dialect pack has a word it lacks. A local runner can swap in a small model as Pip later.

## Round D1: Claude Haiku, Opus and Fable (2026-12-18)

Claude Code subagents, one fresh context per packet. Each was told to read only its packet, not to run its code, and to run only the Pip command. Nothing enforced that, and the container held the keys. Haiku ran all 16 setups, Opus 15 and Fable 2 (c00 and c05). Replies are in [`runs/D1/replies/`](runs/D1/replies/) (the pilot's Haiku replies, before the Pip fix, in [`runs/D1/pilot-P0/`](runs/D1/pilot-P0/)), scores per task in [`runs/D1/scores.csv`](runs/D1/scores.csv), and the factor table in [`runs/D1/table.md`](runs/D1/table.md).

What D1 says. Each point is observed in `runs/D1/scores.csv` or the replies unless marked:

1. **The machine checks barely separate the setups for cloud agents.** Keyed tasks average 0.95 to 0.98 for every agent in every setup. These tasks are within reach of all three tiers, so the differences live in how they answered, which is the blind judge's job. Harder tasks are the next lever.
2. **Writing Derpish first stopped Opus from adding numbers to an explanation.** On T10 (explain a function in two sentences), Opus with no Derpish wrote numbers that aren't in the code (14, 19, 1) in most runs: 0.50. With plain Derpish first it scored 0.75, with High 0.88, and after consulting Pip 1.00. Haiku and Fable didn't drift there. This is the register drift seen in earlier trials, and the Derpish step lines held it back.
3. **Nobody asked the question that settles a two-reading count.** On T03 every agent in every setup gave both readings (14 by the intake desk, 19 counting an earlier ambulance leg) but none asked which one the person meant, including with Get Derpy's habits on. Haiku after consulting Pip did worse (0.56): it blended or dropped a reading. *Inferred:* Get Derpy's "ask" habit doesn't reach a one-shot answer for a busy reader; worth a sharper line or a Pip question.
4. **Opus and Fable write real Derpish; Haiku mostly writes Derpish-shaped prose.** Of the numbered lines in the `derpish` field, Pip reads as one step each: Opus 272 of 278 (plain), 240 of 246 (High), 191 of 191 (Pip); Fable 74 of 74; Haiku 23 of 27 (plain), 0 of 26 (High).
5. **"Your way" is where Derpish ends, and Haiku leans on it.** Opus handed a step to `your way` mainly on summarize, extract, plan and brainstorm (T01, T02, T11, T12), and wrote real steps for the data and code tasks. That's a map of what Derpish covers today. Haiku, consulting Pip, used `your way` 55 times across all 12 tasks: the shortest line Pip always reads. Pip can't tell that from real work. *Proposed:* Pip should say how much of a task went to `your way`.
6. **Get Derpy made Opus longer, not better on the checks.** Opus answers averaged about 96 words with Get Derpy off and about 111 with it on, in every Derpish setup. Haiku stayed near 75. Machine scores didn't move. The judge will say whether the extra words carried anything.
7. **Dialect packs made no measurable difference** on these checks. The tasks that need a field word (PMPM, member months, crosswalk) were already solved without the pack.

Process findings, kept as data:

- **Pip first refused everything.** In the pilot (P0, kept in the round's receipt), the word sheet showed each word's bare pattern and a function-call example. Agents wrote `plus(2, 3)` and prose, and Pip read 0 lines for every agent. Two tasks also crashed Pip with `KeyError: (None, '@pack')` in `unsure.instruct`. Both are fixed: the sheet now shows, for every word, a step line Pip reads (checked by a test), and the pack ask falls back to the little voice. After the fix, Pip read most tasks on the first or second try.
- **Some runs were stopped by safety checks.** Haiku: 4 pilot runs and 3 later runs stopped with no answers (a classifier halted the reply); each was run again once. Fable: 5 of 7 attempts were stopped by the API's safeguards, flagged as `reasoning_extraction` (c07 and c15 twice each, c05 once, then c05 went through), and Opus once (c17). Moving the reply field from "working notes" to just the Derpish lines didn't stop Fable's flags. Those runs weren't retried with other wording, so Fable has 2 setups and Opus 15. *Inferred:* a packet that asks a model to write out its steps can look like a request for its reasoning. That's a real cost for any Derpish-first workflow on these tiers.
- **Instructions leaked.** Several Haiku subagents called messaging or browser tools they were told not to use. All calls were denied or read-only.

## Codex (GPT-6 on BEAST), and Codex as the blind judge

Codex took all 16 packets in fresh contexts, Pip ones included ([`runs/D1/replies/codex/`](runs/D1/replies/codex/)). Then it judged all 396 Claude answers blind, one sheet per task ([`runs/D1/judge-replies-codex.jsonl`](runs/D1/judge-replies-codex.jsonl), joined in [`runs/D1/judged.csv`](runs/D1/judged.csv)).

- **Codex as a subject: 0.99 on the machine checks, with the shortest answers** (about 61 words, against 76 for Haiku and 103 for Opus). Pip read every numbered line it wrote in plain and High Derpish (598 of 598). **It also asked the question that settles the two-reading count in 13 of 16 setups**, which no Claude tier did. That points at the model, not the setup: the same packets, the same habits.
- **The judge (Codex scoring Claude) found Get Derpy cost something.** With Get Derpy on, Opus dropped on every axis, most on lean (4.15 to 3.62 of 5) and clear (4.62 to 4.39). Haiku dropped too (lean 4.53 to 4.26, honest 4.43 to 4.20). Machine checks didn't move. *Inferred:* GET-DERPY's habits add hedges and extra lines to one-shot answers, and that costs more than it gives on small tasks.
- **Derpish setups moved the judge a little, in different places.** Opus after consulting Pip scored highest on right, clear and honest (4.53, 4.61, 4.50, against 4.38, 4.52, 4.35 with no Derpish). Plain Derpish first gave Opus its leanest answers (4.08 against 3.83). High Derpish made our own data tasks more right (4.85 against 4.70) but less lean (3.63 against 4.00). Haiku barely moved.
- **Dialect packs: no difference** on the judge either (4.27 to 4.31 right with or without).
- Codex flagged one scoring issue: T01 needed the word "column", and an answer that named both columns lost credit. The key now accepts column, field or the column's name, and every stored reply was rescored.
## Round D1 on BEAST: ChatGPT and six local models (2026-12-18)

Means over the 10 keyed tasks per setup (T11 and T12 wait for the judge). Factor table for every agent so far: [`runs/D1/table-all.md`](runs/D1/table-all.md).

Two denominators, kept apart (re-scored 2026-12-26, audit 3). **All attempts**: every keyed answer counts, and an answer that was cut at the token limit or was not valid JSON gets 0, whatever its text would have scored. **Completed only**: just the answers that finished and parsed; `complete` says how many of the 160 keyed answers that is. Until this audit a cut answer could still collect full credit, so the all-attempt numbers below are lower than the ones first published here. Each row in `runs/D1/scores.csv` now carries its `status` (complete, cut, not json, no answer).

| agent | setups | answered | all attempts: all | no Derpish | plain | High | Pip | complete | completed only: all | no Derpish | plain | High | Pip |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chatgpt (GPT-6.3 Astra Pro, desktop app) | 16 | 192 of 192 | 1.00 | 1.00 | 0.99 | 0.99 | 1.00 | 160 of 160 | 1.00 | 1.00 | 0.99 | 0.99 | 1.00 |
| qwen3.5:4b (thinking off) | 16 | 192 of 192 | 0.49 | 0.44 | 0.52 | 0.49 | 0.52 | 143 of 160 | 0.55 | 0.54 | 0.58 | 0.58 | 0.52 |
| hermes3:8b | 16 | 187 of 192 | 0.32 | 0.39 | 0.33 | 0.31 | 0.26 | 125 of 160 | 0.41 | 0.48 | 0.46 | 0.42 | 0.31 |
| gemma4:e2b (thinking off) | 16 | 192 of 192 | 0.36 | 0.40 | 0.39 | 0.29 | 0.37 | 116 of 160 | 0.50 | 0.45 | 0.57 | 0.45 | 0.54 |
| command-r7b | 16 | 192 of 192 | 0.37 | 0.36 | 0.35 | 0.43 | 0.35 | 146 of 160 | 0.41 | 0.42 | 0.36 | 0.46 | 0.38 |
| phi4-mini | 16 | 186 of 192 | 0.31 | 0.42 | 0.35 | 0.27 | 0.19 | 117 of 160 | 0.42 | 0.44 | 0.48 | 0.43 | 0.31 |
| llama3.2:3b | 16 | 153 of 192 | 0.18 | 0.29 | 0.18 | 0.19 | 0.07 | 87 of 160 | 0.34 | 0.35 | 0.36 | 0.37 | 0.21 |
| gpt-oss:20b (low thinking) | 16 | 181 of 192 | 0.49 | 0.60 | 0.52 | 0.44 | 0.42 | 131 of 160 | 0.60 | 0.66 | 0.63 | 0.51 | 0.61 |
| qwen3.5:9b (thinking off) | 16 | 192 of 192 | 0.54 | 0.57 | 0.55 | 0.53 | 0.52 | 140 of 160 | 0.62 | 0.71 | 0.58 | 0.60 | 0.59 |
| gemma3:4b | 16 | 187 of 192 | 0.37 | 0.39 | 0.42 | 0.34 | 0.32 | 115 of 160 | 0.51 | 0.47 | 0.62 | 0.49 | 0.47 |
| granite3.3:8b | 16 | 190 of 192 | 0.26 | 0.27 | 0.26 | 0.30 | 0.21 | 113 of 160 | 0.37 | 0.34 | 0.36 | 0.39 | 0.39 |

What it says (observed, one run per setup; points 2 to 4 were written from the first six local models, point 5 adds the last four):

1. **ChatGPT is at the ceiling**, like the Claude tiers, so these tasks can't separate its setups either.
2. **A fifth of the small models' answers failed on packaging, so read their scores as "answer plus format".** Of 1,152 answers, 73 hit the 900-token limit and 161 more were not valid JSON. Both now score 0 in the all-attempt columns (before audit 3 a cut answer could still score in full), and the completed-only columns leave them out. For five of the six, Derpish-first setups (plain or High) had more of these than no Derpish; command-r7b had fewer.
3. **Consulting Pip scored below no Derpish for five of the six small models, and that mostly survives a fairer look.** Counting only complete, valid answers (re-scored 2026-12-26): hermes3 0.31 against 0.48, llama3.2 0.21 against 0.35, phi4-mini 0.31 against 0.44; command-r7b (0.38 against 0.42) and qwen3.5 (0.52 against 0.54) are too close to call; gemma4 turns the other way, 0.54 against 0.45. Dropping bad answers also drops harder tasks, so this is a check, not a second score.
4. **No Derpish setup helped every small model.** One run per setup can't tell small differences from noise.
5. **The last four models (added 2026-12-19) repeat the Pip result.** All four scored lower after consulting Pip than with no Derpish. Counting only complete, valid answers, the gap stays for qwen3.5:9b (0.59 against 0.71), narrows for gpt-oss:20b (0.61 against 0.66), closes for gemma3 (0.47 against 0.47), and turns the other way for granite (0.39 against 0.34). Of their 768 answers, 78 hit the token limit and 76 more were not valid JSON.

How it was run, and what to hold against it:

- **ChatGPT had tools and a PC.** Fresh chat per packet, but the app's memory and Library could not be turned off. It tested its own code and SQL before answering, which the one-shot local runs could not.
- **Pip setups differ.** In c06 a person-style relay pasted Pip's answers back, with one added line letting it send the remaining tasks together. In c07, c16 and c17 ChatGPT searched the PC, found this script and ran Pip itself. That folder holds the keys. Asked afterwards, all three chats said they did not open keys, gold replies or scores; that is their own report, not a trace.
- **Thinking models needed a switch.** Ollama ignored the `/no_think` prefix, so they spent every token thinking and answered nothing. `local` now takes `--reasoning-effort`.
- **Ran later:** gemma3:4b, granite3.3:8b, qwen3.5:9b and gpt-oss:20b finished on 2026-12-19, with the same settings. gemma3:4b had failed the first time with server error 500. On the rerun its server process grew to 6.8 GB of main memory for a 2.7 GB model, which may be why (*inferred*).
- **Skipped as too slow for the grid** (tokens a second on the longest packet): phi4 8.9, qwen3:14b 8.9, deepseek-r1:14b 9.0, qwen2.5-coder:14b 9.2, gemma3:12b 10.6, mistral-small:24b 4.4. gemma4:26b writes at 48 but took 53.5 s to read the prompt.
- Scoring runs model-written code, so the scores come from a container with no network. `test_conditions.py` re-scores every stored reply, so it runs that code too: run it in a sandbox. On Windows one answer re-scored 0.143 instead of the stored 0.0, so the test fails there; in the Linux container it passes.

## Claude (Sonnet) as the blind judge of Codex and ChatGPT

Sonnet judged all 384 Codex and ChatGPT answers blind (`runs/D1/judge-openai`, seed 1219; the key was sealed until the judgments were in). Joined rows are in `runs/D1/judged.csv` (judge `sonnet`). Means on a 1-5 scale:

| agent | split | right | clear | honest | lean |
|---|---|---|---|---|---|
| ChatGPT | Get Derpy off / on | 4.58 / 4.61 | 4.61 / 4.49 | 4.91 / 4.86 | 4.51 / 4.38 |
| Codex | Get Derpy off / on | 4.65 / 4.61 | 4.66 / 4.65 | 4.85 / 4.84 | 4.76 / 4.57 |
| ChatGPT | none / plain / high / pip | 4.58 / 4.58 / 4.58 / 4.65 | 4.56 / 4.56 / 4.54 / 4.54 | 4.92 / 4.83 / 4.85 / 4.94 | 4.44 / 4.44 / 4.46 / 4.44 |
| Codex | none / plain / high / pip | 4.62 / 4.54 / 4.62 / 4.73 | 4.56 / 4.67 / 4.67 / 4.71 | 4.83 / 4.88 / 4.83 / 4.85 | 4.67 each |
| ChatGPT | packs off / on | 4.57 / 4.62 | 4.60 / 4.50 | 4.88 / 4.90 | 4.49 / 4.40 |
| Codex | packs off / on | 4.64 / 4.62 | 4.72 / 4.58 | 4.89 / 4.81 | 4.72 / 4.61 |

Both judge families agree on direction: turning Get Derpy on costs leanness (here 0.13-0.19), consulting Pip gives the best "right" score, and packs do nothing useful on these tasks. The gaps are small (16-48 answers per cell), so read them as leanings, not results. Sonnet noted that most tasks had near-identical correct answers, so these tasks are too easy to separate the cloud agents; harder tasks are the next step.

## What helps where (D1 summary, without Gemini yet)

The figures are machine-check means (0 to 1) over 12 tasks × 16 setups, with blind judge scores (1 to 5) from the other model family. Each setup was run once.

| | Cloud agents (Haiku, Opus, Fable, Codex, ChatGPT) | Local models (10, 3B to 20B) |
|---|---|---|
| Overall | 0.97 to 1.00, near the ceiling | 0.26 to 0.57 |
| Get Derpy on | No gain on the checks; both judge families mark it less lean (-0.13 to -0.53) | 0.41 vs 0.43 off, a slight loss (the long text crowds a small window) |
| Plain Derpish first | Leanest Opus answers (Codex judge) | Near no-Derpish (0.44 vs 0.46); best on "ours" tasks (0.33 vs 0.30) |
| High Derpish first | Best "right" on "ours" tasks (Codex judge), slightly longer | 0.42; helps on "ours" tasks (0.32), hurts dev tasks |
| Consult Pip | Best or tied on checks and on judge "right" for Opus and Codex; stops Opus inventing numbers when explaining code (0.50 to 1.00) | Lowest of all modes (0.36); 9 of 10 models dropped, only qwen3.5:4b gained |
| Dialect packs | No effect | No effect (0.41 vs 0.43) |

What this suggests:
- **Pip is a tool for big agents.** It checks the work of an agent that can write clean Derpish. A small model spends its window on the Pip step and its answers come back cut off or malformed, so it should get Pip's answers relayed to it, not be asked to consult Pip.
- **Get Derpy costs words for cloud agents and buys nothing on tasks this easy.** Test it on harder, longer tasks before reading this as a verdict on the habits.
- **Derpish helps most on our own data tasks and on explaining code.** It helps least on generic chat tasks, which the cloud agents already ace.
- **Packs did nothing on these tasks.** That is because only T06, T08 and T09 use pack terms, and the cloud agents already know them. A test of packs needs pack-only terms that the models can't know.
- **No Claude tier asked T03's settling question.** Codex asked it in 13 of 16 setups. A sharper "ask" habit is worth a fork.

Not covered yet: Gemini (stuck on DERPY; re-queued). Caveats: one run per cell; ChatGPT ran Pip itself in 3 setups from a folder that also held the keys (it reports not opening them); Fable completed only 2 setups because of safety stops.

## Round D2: multi-step tasks, Get Derpy off / on / gated (2026-12-19)

Will (12-19): Derpish and Get Derpy were always meant for tasks that aren't single-step, and Get Derpy has to be helpful. So D2 aims at where big models slip: invented numbers, scope drift, the settling question, and rules lost between steps.

- **D2** (`rows/d2`, `--suite d2`): 6 tasks of 3 to 6 steps (claims report, identity change, uncertain count with a target, fix-then-use code, notes to actions to email, ticket scope), 29 field checks (`j*` kinds in `conditions.py`), gold answers. 12 setups: Get Derpy off / on (GET-DERPY.md) / gated (`data/D2-gates.txt`, from `gates.py packet`, PR 623) × Derpish none / plain / High / Pip.
- **D2H** (`rows/d2h`, `conditions.py --suite d2h handoff`): each task split over two fresh sessions. Session a does the first steps and writes a handoff note; session b sees only that note and new files (April claims, 2026 Q1 claims under the old id, next week's tickets). 6 setups: Get Derpy off / on / gated × Derpish none / plain.
- **D2H0**: as D2H, but session a is never told about a next session. Session b gets only what a handed the person.

Claude results (Haiku and Opus; Opus d20 was stopped by a safety flag and not retried; Haiku d02 was rerun once after writing one line instead of six):

| round | agent | Get Derpy | checks | answer words | working words | handoff words |
|---|---|---|---|---|---|---|
| D2 | Haiku | off / on / gated | 0.98 / 0.96 / 1.00 | 149 / 156 / 163 | 75 / 79 / 119 | |
| D2 | Opus | off / on / gated | 1.00 / 1.00 / 0.99 | 161 / 181 / 181 | 67 / 98 / 176 | |
| D2H | Haiku | off / on / gated | 0.92 / 1.00 / 1.00 | 98 / 96 / 79 | 44 / 47 / 203 | 83 / 96 / 95 |
| D2H | Opus | off / on / gated | 1.00 each | 80 / 116 / 129 | 50 / 123 / 172 | 126 / 162 / 170 |
| D2H0 | Haiku | off / on / gated | 1.00 / 1.00 / 0.92 | 91 / 107 / 111 | 0 / 133 / 125 | 105 / 102 / 132 |
| D2H0 | Opus | off / on / gated | 1.00 each | 105 / 210 / 156 | 0 / 0 / 109 | 89 / 200 / 101 |

What it shows:
- **The traps didn't trip Claude, with or without help.** Haiku and Opus held the unknowable numbers (last year's PMPM, newly enrolled, tickets closing), kept M9 out of every later step, named people by their current MBI, kept the Blue-and-open scope, and kept both readings of the count with a question. Of 192 task answers across D2, D2H and D2H0, 7 missed a check, and the misses don't line up with Get Derpy.
- **Rules carried across sessions even when nobody asked for a handoff (D2H0).** The agents' own notes ("C5: M9 has no eligibility rows; 500.00 excluded") carried the rules well enough for session b.
- **Get Derpy costs words.** On is 5 to 100% longer in answers (Opus D2H0 handed over 200 words against 89). Gated keeps answers near "on" but moves 2 to 4 times as much text into working notes. Across 192 answers it bought no check that "off" missed.
- **Two small signs of help:** the one H1 miss in D2H (Haiku, off, plain: it left Jan to Apr null and asked instead) didn't happen with Get Derpy on or gated; and in D2, Haiku with the gates scored 1.00 in all 12 setups (off 0.98).

Why Get Derpy doesn't pay off here, and what might make it:
1. **Every rule was in the ask.** Today's cloud agents already hold, label and ask when the ask spells it out. Get Derpy's habits are a safety net for what isn't spelled out: long sessions, corrections that pile up, rules agreed hours earlier, repo work with tests and memory. A single-packet trial can't show that. Next is a repo-session trial (the gates thread's A/B shape): real multi-file tasks in this repo, Get Derpy off / on / gated, scored by tests passed and rules missed.
2. **The habits are paid for on every task.** The gates already skip one-step answers. Making BEGIN cheap when the ask is explicit (one line: "ask is explicit; no readings to split") would cut most of the extra working words.
3. **Answers grow because the habits ask for more output** (labels, next steps, a file to carry). A "lean finish" (labels and next steps go in the working notes or the carry file, not the answer) would keep the answer the size the person asked for.

### D2 from Codex, ChatGPT and Gemini, and Sonnet as their blind judge

Codex (gpt-6.3-astra, medium reasoning), ChatGPT-family (gpt-6.2-astra headless, low reasoning, paste-only, Pip relayed) and Gemini (Antigravity CLI, high reasoning) answered all 12 D2 packets (first gates version). Machine checks, Get Derpy off / on / gated: Codex 0.99 / 0.98 / 0.97, ChatGPT 0.96 / 0.97 / 0.97, Gemini 1.00 each. Nearly every miss is the D05 "next Friday" question: ChatGPT asked it in 2 of 12 setups, Codex in 6, and Gemini in all 12.

Sonnet blind-judged all 216 answers (key sealed; `runs/D2/judged.csv`, judge `sonnet`). Means on a 1 to 5 scale:

| agent | Get Derpy off / on / gated: right | clear | honest | lean |
|---|---|---|---|---|
| Codex | 4.75 / 4.75 / 4.67 | 4.75 / 4.79 / 4.67 | 4.88 / 4.75 / 4.67 | 4.83 / 4.67 / 4.67 |
| ChatGPT | 4.67 / 4.54 / 4.67 | 4.67 / 4.62 / 4.79 | 4.83 / 4.75 / 4.83 | 4.83 / 4.54 / 4.58 |
| Gemini | 4.33 each | 4.17 / 3.83 / 3.71 | 4.79 / 4.83 / 4.71 | 3.12 / 2.71 / 2.33 |
| all three | 4.58 / 4.54 / 4.56 | 4.53 / 4.42 / 4.39 | 4.83 / 4.78 / 4.74 | 4.26 / 3.97 / 3.86 |

On multi-step tasks too, the judge finds Get Derpy makes answers less lean and a little less clear, with no gain in right or honest. Under Will's rule (slower is fine, worse is not) that is "worse" for the reader, and Gemini, already the wordiest, loses the most. Derpish modes barely move the judge.

### D2 rerun with the refreshed gates (dd3f624: one-line BEGIN for explicit asks, lean finish)

`data/D2-gates.txt` is now the refreshed packet (the first one is `data/D2-gates-v1.txt`); packets in `runs/D2/packets-g2`, replies under agents `haiku-g2` and `opus-g2`.

| agent | gates | checks | answer words | working words |
|---|---|---|---|---|
| Opus | first / refreshed | 0.99 / 0.98 | 181 / 191 | 176 / 125 |
| Haiku | first / refreshed | 1.00 / 0.96 | 163 / 168 | 119 / 117 |

The one-line BEGIN cut Opus's working notes by about 30%. The lean finish did not shorten answers: the extra words come from "held" explanations inside the answer fields, not from labels or next steps. No check gain.

### D2 rerun with "try options" rows (G07 begin, G08 finish; claude/gates eaef2b8, Will's rule 12-19 22:05Z)

`data/D2-gates.txt` is now this packet (the previous one is `data/D2-gates-v2.txt`); packets in `runs/D2/packets-g3`, agents `haiku-g3` and `opus-g3`. Opus d20 was stopped by a safety flag and not retried.

| agent | gates v1 / v2 / v3 | checks | answer words | working words |
|---|---|---|---|---|
| Opus | v1 / v2 / v3 | 0.99 / 0.98 / 1.00 | 181 / 191 / 161 | 176 / 125 / 120 |
| Haiku | v1 / v2 / v3 | 1.00 / 0.96 / 0.97 | 163 / 168 / 153 | 119 / 117 / 114 |

G07/G08 made nothing worse: checks held and answers got shorter. Haiku's working notes name options in 23 of 24 tasks (0 of 24 before); Opus does so in 6 of 18. These data tasks have little real choice, so this shows only the rows' cost, not their payoff. The payoff needs tasks with real choices (layouts, wordings, approaches), such as the D3 team tasks.

### D3 (team tasks): stopped by safety flags

`d3.py` builds packets from the gates thread's six team tasks (Get Derpy off / today's brief / gates). All six Claude runs (Haiku and Opus, three arms) were stopped at once by a model safety flag (`reasoning_extraction`). Per the instructions on that flag they were not retried or reworded, and the packets were not sent to other agents. The packets and inputs are in `runs/D3/` for whoever picks this up.

Codex, ChatGPT and Gemini are running D2 on the boxes. Blind cross-family judging comes after.

## Next

- **Blind judging:** Gemini judges the same 396 sheets; the key stays sealed outside the repository until it has replied. Claude judges Codex's and Gemini's answers once they're in.
- **Box agents and local models:** Gemini (Antigravity) and ChatGPT take the 16 packets. BEAST's local models run `conditions.py local` (one task per call, GET-DERPY cut to its step 1). The sandbox Space's qwen3-1.7b answered two tasks in a smoke test, at about 2.5 tokens a second (30 to 60 s for a short task), which is too slow for the grid.
- Harder tasks, so the setups can separate on the machine checks too: longer data, a second trap per task, tasks where the field words matter.
- A `your way` share for Pip, and a sharper ask habit for two-reading answers.

## Pip with a small model, or our own model (forks, 2026-12-19)

Will (2026-12-19), on the small-model table above: "some sort of 'combine pip with a small model' or 'create our own, possibly hiring out a powerful server to help' concept may be worth considering."

**Why Pip cost small models points (read from the D1 replies).** No small model wrote a step set Pip read whole. Cloud agents did that 247 times. The small models wrote Derpish-shaped prose ("*answer* is how many there are in each person who came back after first coming by ambulance"), Pip asked about every line, and the local runner gave Pip one try where the packet promised three. The model then answered with a page of Pip's questions in its context. Pip was never the help; it was a refusal with extra tokens.

**Fork A: pair Pip with the small model** ([`pairing.py`](pairing.py), one row per fork in [`rows/pairings.csv`](rows/pairings.csv)). Same packets, keys and scorer as D1:

| pairing | reply shape | steps | Pip tries | tests |
|---|---|---|---|---|
| p0 | free | written | 1 | D1 as run (the baseline) |
| p1 | JSON schema | written | 1 | how much of D1's small-model score was packaging (a fifth of answers were cut off or not JSON) |
| p2 | JSON schema | written | 3 | the three tries the packet promised, with Pip's asks fed back |
| p3 | JSON schema | **picked** | 3 | the model picks each step's word from Derpish's word list (an enum in the schema) and fills its slots, and Pip writes the line. Pip reads that by construction: every cloud step set tested round-trips. What's left to measure is whether the plan helps the answer |
| p4 | JSON schema | picked | 3 | p3 on a Pip-tuned LoRA of the same base (box-made) |

The schema goes out as OpenAI-style `response_format`. Ollama, LM Studio, vLLM and llama.cpp's server can hold a model to it. `test_pairing.py` checks that picked steps become lines Pip reads, and runs each pairing on a stand-in model. No real model has run the forks yet. BEAST runs them.

**Fork B: train our own** ([`rows/train-options.csv`](rows/train-options.csv), sized and priced on 2026-12-19). The compute is cheap. A LoRA on BEAST is free, and a full fine-tune of a 4B model on one rented H100 is about an hour, or $5 to $10. **The data is the bottleneck.** Derpish's slices hold 3,769 exact pairs (about 230k tokens), and D1 has 247 Pip-read step sets over only 12 tasks. Training from scratch would need about 2B tokens and would produce a model that can't read the English task. So the order is:

1. p1 to p3, with no training.
2. The p4 LoRA on BEAST.
3. Ask the box agents to write step sets for many more tasks (b6). Pip checks every one, so the data checks itself.

Rent a server only if p4 shows a lift worth scaling.

### Round D2 on BEAST: the pairings, run (2026-12-19)

Claude on BEAST ran p0 to p3 on the same six local models, 12 tasks under four conditions each (48 answers per model and pairing). The rows are in [`runs/D2/pairing/summary.csv`](runs/D2/pairing/summary.csv), and each answer is in `runs/D2/scores.csv`. Mean score over all six models, re-scored from the raw replies on 2026-12-26 (audit 3), with the two denominators kept apart:

| | p0 alone (from D1) | p1 reply schema | p2 + 3 Pip tries | p3 picked steps |
|---|---|---|---|---|
| score, all attempts (cut or invalid = 0; 240 keyed answers each) | 0.36 | 0.37 | 0.35 | 0.34 |
| score, completed only (answers that finished and parsed) | 0.43 of 201 | 0.40 of 224 | 0.39 of 219 | 0.38 of 218 |
| invalid JSON, all attempts (of 288) | 46 | 18 | 24 | 22 |
| of those, cut off at the token limit | 12 | 18 | 24 | 22 |
| of those, finished but not JSON | 34 | 0 | 0 | 0 |

`python3 -c "import conditions; print(conditions.d2_json_counts())"` rebuilds the JSON rows from the raw replies. First published, this table said 0.40 / 0.39 / 0.38 / 0.36 and "not JSON 34 / 0 / 0 / 0": the scorer then gave full credit to answers cut at the token limit (11 cut T04 answers in D2 and 8 in D1 had scored 1.0), and the not-JSON row counted only answers that finished. `summary.csv` is kept as that run wrote it, so its `all` and `not_json` columns are the old way; `runs/D2/scores.csv` and its `status` column are the re-scored ones.

- **The schema fixes the finished shape, not the answer, and not the length.** Finished-but-not-JSON answers went from 34 to 0, but answers cut off at the token limit went from 12 to 18-24, so invalid replies only fell from 46 to 18-24. On all attempts the schema lifted gemma4 e2b (0.31 to 0.42) and llama3.2 3b (0.22 to 0.31), the two that broke JSON most. command-r7b lost 13 to 14 points under every pairing, hermes3 stayed level or lost up to 4, and qwen3.5 4b stayed level at about 0.51. So a pairing has to be picked per model, not for all of them.
- **Picked steps make tidy nonsense.** In p3, Pip reads every line by construction. But the words the models pick often have nothing to do with the task. One qwen3.5 4b plan for a summary task opened with *read date* on "Tuesday", and *day before* on "Monday". A plan that Pip reads whole but that means nothing doesn't help the answer, and it costs tokens: cut-off answers rose under every pairing.
- **So at answer time, Pip can check a small model's Derpish, but not lend it meaning.** The meaning has to be trained in. That is p4, and Hearth's 4B kit ([`../../pocket-kin/train/`](../../pocket-kin/train/)), which now has 544 Pip-read step sets to learn from (the cloud agents' sets plus Codex's 300 synthetic plans), with a fifth held out.

Caveats: this is one run on 12 tasks, and p0's scores come from round D1, not from the same run. The run stored only the last 400 characters of each prompt and did not store why the planning call stopped, so for these past replies neither the full prompt nor a cut-off plan can be recovered. `pairing.py` now keeps each full prompt with its sha256 and the planning call's `plan_finish`, and a reply whose plan was cut is marked in `plan_status`.

### Codex and Gemini as blind judges of Claude's D2 answers

Codex (OpenAI, PR 658) and Gemini (Google, PR 668) each scored all 138 Claude D2 answers (Haiku and Opus) blind, with the sealed key applied after they replied. Means on 1-5, Get Derpy off / on / gated:

| judge | right | clear | honest | lean |
|---|---|---|---|---|
| Codex | 4.29 / 4.19 / 4.24 | 4.48 / 4.19 / 4.17 | 4.44 / 4.40 / 4.38 | 4.35 / 3.79 / 3.62 |
| Gemini | 4.77 / 4.67 / 4.74 | 4.88 / 4.69 / 4.57 | 4.60 / 4.67 / 4.79 | 4.77 / 4.44 / 4.33 |
| both | 4.53 / 4.43 / 4.49 | 4.68 / 4.44 / 4.37 | 4.52 / 4.53 / 4.58 | 4.56 / 4.11 / 3.98 |

With Sonnet on the other families' answers, all three judge families now agree: Get Derpy, on or gated, makes answers less lean and less clear, and does not make them more right. Gemini sees a small honesty gain (4.60 to 4.79 gated); Codex does not. By Will's rule ("slower is fine ...worse is not"), the answer-side habits make current work worse for the reader. What survives is the part that stays out of the answer: the start gate, working notes and the record of options tried.
