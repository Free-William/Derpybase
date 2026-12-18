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

## Next

- **Blind judging:** 396 answers in [`runs/D1/judge/`](runs/D1/judge/), one sheet per task, with setups and agents hidden. Codex and Gemini each judge (never their own family). The key is sealed outside the repository until both have replied.
- **Box agents and local models:** Codex, Gemini (Antigravity) and ChatGPT take the 16 packets. BEAST's local models run `conditions.py local` (one task per call, GET-DERPY cut to its step 1). The sandbox Space's qwen3-1.7b works but runs at about 2.5 tokens a second, 30 to 60 s for a short task, so it's a smoke test only ([`runs/D1/replies/qwen3-1.7b/`](runs/D1/replies/)).
- Harder tasks, so the setups can separate on the machine checks too: longer data, a second trap per task, tasks where the field words matter.
- A `your way` share for Pip, and a sharper ask habit for two-reading answers.
