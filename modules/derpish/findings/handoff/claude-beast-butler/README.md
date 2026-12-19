# HDF-8 rerun on BEAST: ten untuned local models read the butler register (2026-12-19)

**Every model scored 0 of 72. Don't read that as a verdict on High Derpish: 33 of the 72 prompts can't be answered from
what they show, and two models mostly repeated the worked example.**

72 prompts from `model-read-prompts.csv` at `832c8ac0`, with the same ten models, settings and scorer as round 1:
temperature 0, thinking off (low for gpt-oss), a new chat per prompt.

| Model | Right | Every line in the asked layout | ...and only plain words | Has the example's `at least(#n; 100)` |
|---|---|---|---|---|
| gpt-oss:20b | 0 of 72 | 62 | 59 | 45 |
| qwen3.5:9b | 0 of 72 | 51 | 47 | 3 |
| granite3.3:8b | 0 of 72 | 17 | 8 | 1 |
| hermes3:8b | 0 of 72 | 47 | 25 | 0 |
| command-r7b | 0 of 72 | 0 | 0 | 22 |
| gemma4:e2b | 0 of 72 | 1 | 0 | 0 |
| qwen3.5:4b | 0 of 72 | 7 | 4 | 8 |
| gemma3:4b | 0 of 72 | 57 | 46 | 4 |
| phi4-mini | 0 of 72 | 49 | 47 | 70 |
| llama3.2:3b | 0 of 72 | 0 | 0 | 1 |

## Is the scorer right?

Yes. Perfect answers score 72 of 72. A forgiving version, which ignores numbering, quotes and commas, also finds no right
reply, and no reply has the right words in the right order.

## Why zero

- **33 prompts need text the model is never shown.** "Please ask Ana: the review" must become
  `new row("act"; "ask")` and so on, but `"act"` isn't in the prompt. This covers ask, because, by, came in time, every,
  hand to, remind, tell, until, wait for and when. No reader could get these right except by luck.
- **The worked example gets copied.** No wanted answer contains `at least(#n; 100)`, yet 154 of 720 replies do,
  including 70 of phi4-mini's 72 and 45 of gpt-oss:20b's.
- **The other 39 prompts are still all wrong.** They ask for several steps at once, and only one route counts as right.

Round 1 with an example got 3 of 360 (all gpt-oss:20b, *average of*). The prompts and the example both changed, so the two
rounds don't show whether the butler wording helped.

## Suggested next round

1. Show the row layout for the action words, or leave those 33 prompts out.
2. Use two or three varied examples, so that copying one is less tempting.
3. Add a multiple-choice version, which tests reading without testing writing.

Limits: one run per prompt. Replies stopped at 500 tokens (4,000 for gpt-oss), which cut many from llama3.2:3b, qwen3.5:4b
and command-r7b. `python3 summary.py` rebuilds `summary.csv`.