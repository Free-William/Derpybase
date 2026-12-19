# HDF-8 version 3 on BEAST's 10 local models

2026-12-19. Prompts: `model-read-prompts.csv` at 811e73e8. Scored by `model_read.py`'s own rule.

**Writing the plain steps still fails: 9 of 10 models got 0 of 42, and gpt-oss:20b got 5. Picking the right steps from a
list works much better: 35 to 81 of 90, where guessing would get about 23.**

| model | open form, of 42 | choice form, of 90 |
|---|---|---|
| gpt-oss:20b | 5 | 81 |
| granite3.3:8b | 0 | 70 |
| gemma4:e2b | 0 | 65 |
| hermes3:8b | 0 | 59 |
| command-r7b | 0 | 58 |
| qwen3.5:9b | 0 | 57 |
| gemma3:4b | 0 | 54 |
| phi4-mini | 0 | 45 |
| qwen3.5:4b | 0 | 39 |
| llama3.2:3b | 0 | 35 |

## What went wrong in the open form

- **Only gpt-oss:20b got any whole line right.** The other nine rarely got even the first step right, at most 3 of 42.
- **Copying moved but didn't stop.** About 26 of 420 replies reuse a worked example's steps, 16 of them from phi4-mini.
  Another 32 recite the word list, nearly all from command-r7b and qwen3.5:4b.
- **Some misses are fair readings marked wrong.** For "the proportion of orders satisfying is late", gpt-oss:20b wrote
  `divided by` where the key has `out of`. For "the grand total of visits by month" it grouped the visits first, since
  nothing says `visits by month` is one ready-made input.
- **Some lines are not natural English.** "How many of orders satisfy is late" and "a tally of orders by is late" put a
  yes-or-no test where a noun belongs.
- **The order of one input can't be known.** "The full 100 assigned to the earliest group" must open with
  `new row(#2; 100)`, but the list describes `new row` as setting a field to a value.

## What the choice form shows

- **Easiest words:** remind 30 of 30, wait for and tell 27, hand to 26.
- **Hardest:** count by 8, any where 9, nearest of 11. Guessing would get about 8, so these two or three aren't landing.
- **Small models lean on A.** qwen3.5:4b answered A 75 times of 90 and phi4-mini 60, when A was right 25 times.
- **Some options can't be told apart by sense.** `ahead of` fills a name, a person and a lead time with "the fix, Priya,
  Priya", which gives "the fix, carried out Priya ahead of Priya".

## Suggested for a next round

1. Fill test inputs with adjectives ("the late ones"), and give `ahead of` and `message` inputs of the right kind.
2. Say in the prompt which names are ready-made inputs.
3. Score by running both answers on a small table, so a different route to the same result counts.

## How it was run

- 1,320 replies: 42 open and 90 choice prompts for each model. Temperature 0, seed 1, 8,192 tokens of context, replies capped
  at 500 tokens (4,000 for gpt-oss:20b, with low reasoning; thinking off for qwen3.5 and gemma4).
- The cap cut off open replies from llama3.2:3b (41), command-r7b (21), qwen3.5:4b (16), phi4-mini (6),
  granite3.3:8b (3) and gemma4:e2b (2).
- The scorer gives perfect answers 42 of 42 and 90 of 90. Forgiving bullets, numbering and quotes changes no score.
- The choice rule reads the word "a" as answer A. It made no difference here: a stricter reading gives the same totals.

`summary.csv` has the totals, `summary.py` makes it, and `replies-*.csv` has every reply.