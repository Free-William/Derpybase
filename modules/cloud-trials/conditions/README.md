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

| agent | setups | answered | all | no Derpish | plain | High | Pip |
|---|---|---|---|---|---|---|---|
| chatgpt (GPT-6.3 Astra Pro, desktop app) | 16 | 192 of 192 | 0.99 | 0.99 | 0.98 | 0.99 | 1.00 |
| qwen3.5:4b (thinking off) | 16 | 192 of 192 | 0.50 | 0.48 | 0.52 | 0.49 | 0.52 |
| hermes3:8b | 16 | 187 of 192 | 0.41 | 0.44 | 0.46 | 0.46 | 0.27 |
| gemma4:e2b (thinking off) | 16 | 192 of 192 | 0.39 | 0.40 | 0.43 | 0.35 | 0.38 |
| command-r7b | 16 | 192 of 192 | 0.39 | 0.40 | 0.35 | 0.43 | 0.37 |
| phi4-mini | 16 | 186 of 192 | 0.33 | 0.42 | 0.36 | 0.30 | 0.24 |
| llama3.2:3b | 16 | 153 of 192 | 0.26 | 0.29 | 0.25 | 0.32 | 0.18 |

What it says (observed, one run per setup):

1. **ChatGPT is at the ceiling**, like the Claude tiers, so these tasks can't separate its setups either.
2. **A fifth of the small models' answers failed on packaging, so read their scores as "answer plus format".** Of 1,152 answers, 73 hit the 900-token limit and 161 more were not valid JSON, which can zero a good answer. For five of the six, Derpish-first setups (plain or High) had more of these than no Derpish; command-r7b had fewer.
3. **Consulting Pip scored below no Derpish for five of the six small models, and that mostly survives a fairer look.** Counting only complete, valid answers: hermes3 0.28 against 0.48, llama3.2 0.09 against 0.34, phi4-mini 0.30 against 0.44; command-r7b (0.38 against 0.42) and qwen3.5 (0.52 against 0.54) are too close to call; gemma4 turns the other way, 0.54 against 0.45. Dropping bad answers also drops harder tasks, so this is a check, not a second score.
4. **No Derpish setup helped every small model.** One run per setup can't tell small differences from noise.

How it was run, and what to hold against it:

- **ChatGPT had tools and a PC.** Fresh chat per packet, but the app's memory and Library could not be turned off. It tested its own code and SQL before answering, which the one-shot local runs could not.
- **Pip setups differ.** In c06 a person-style relay pasted Pip's answers back, with one added line letting it send the remaining tasks together. In c07, c16 and c17 ChatGPT searched the PC, found this script and ran Pip itself. That folder holds the keys. Asked afterwards, all three chats said they did not open keys, gold replies or scores; that is their own report, not a trace.
- **Thinking models needed a switch.** Ollama ignored the `/no_think` prefix, so they spent every token thinking and answered nothing. `local` now takes `--reasoning-effort`.
- **Not done:** gemma3:4b (server error 500), granite3.3:8b (7 of 16 setups, not scored here), qwen3.5:9b and gpt-oss:20b (not started). The run was paused because BEAST ran out of memory.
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

Claude on BEAST ran p0 to p3 on the same six local models, 12 tasks under four conditions each (48 answers per model and pairing). The rows are in [`runs/D2/pairing/summary.csv`](runs/D2/pairing/summary.csv), and each answer is in `runs/D2/scores.csv`. Mean score over all six models:

| | p0 alone | p1 reply schema | p2 + 3 Pip tries | p3 picked steps |
|---|---|---|---|---|
| score | 0.40 | 0.39 | 0.38 | 0.36 |
| not JSON (of 288) | 34 | 0 | 0 | 0 |

- **The schema fixes the shape, not the answer.** Not-JSON answers went from 34 to 0. That alone lifted gemma4 e2b (0.38 to 0.42) and llama3.2 3b (0.29 to 0.37), the two that broke JSON most. hermes3 and command-r7b lost 5 to 11 points under every pairing, and qwen3.5 4b stayed level at about 0.51. So a pairing has to be picked per model, not for all of them.
- **Picked steps make tidy nonsense.** In p3, Pip reads every line by construction. But the words the models pick often have nothing to do with the task. One qwen3.5 4b plan for a summary task opened with *read date* on "Tuesday", and *day before* on "Monday". A plan that Pip reads whole but that means nothing doesn't help the answer, and it costs tokens: cut-off answers rose under every pairing.
- **So at answer time, Pip can check a small model's Derpish, but not lend it meaning.** The meaning has to be trained in. That is p4, and Hearth's 4B kit ([`../../pocket-kin/train/`](../../pocket-kin/train/)), which now has 544 Pip-read step sets to learn from (the cloud agents' sets plus Codex's 300 synthetic plans), with a fifth held out.

Caveats: this is one run on 12 tasks, and p0's scores come from round D1, not from the same run.
