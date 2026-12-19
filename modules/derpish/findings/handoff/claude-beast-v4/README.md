# HDF-8 version 4 on BEAST's 10 local models

2026-12-19. Prompts and scorer: c4111033. Run the same way as [version 3](../claude-beast-v3/README.md) (on its own branch,
box/claude-beast/hdf8-v3): 1,320 replies, temperature 0, seed 1.

**Natural wording helped only a little. Picking the steps went from 563 to 574 of 900 in total. Writing them stays near
zero, except for gpt-oss:20b, which got 6 sound answers of 42. Most answers the new scorer accepts by running them are
right by luck.**

| model | open, by the scorer | open, sound | choice, of 90 | version 3 choice |
|---|---|---|---|---|
| gpt-oss:20b | 9 | 6 | 84 | 81 |
| granite3.3:8b | 1 | 0 | 69 | 70 |
| gemma4:e2b | 3 | 0 | 67 | 65 |
| qwen3.5:9b | 2 | 0 | 63 | 57 |
| command-r7b | 0 | 0 | 59 | 58 |
| hermes3:8b | 1 | 0 | 55 | 59 |
| gemma3:4b | 1 | 0 | 54 | 54 |
| phi4-mini | 0 | 0 | 45 | 45 |
| qwen3.5:4b | 3 | 0 | 42 | 39 |
| llama3.2:3b | 0 | 0 | 36 | 35 |

Open scores are of 42. Guessing would get about 23 of 90 in the choice form.

## The scorer's small table lets wrong answers through

The scorer counts an answer that gives the same result as the key on one small table. 14 answers landed that way. **13 of them
stop matching when the table changes** (200 random tables), so they were right by luck. For example, `any of(orders; late)` is
not "whether any of orders are late", and `is(#1; #2)` with no earlier steps is not "whether all of visits are checked". The
table gives a yes-or-no answer, so about half of all wrong ones would match.

The last one, `nearest of(files; sender)`, matches every time but uses a word that isn't in the prompt's list.

"Sound" above leaves both kinds out. To fix the scorer:

1. Compare on many random tables, not one. `summary.py` here does it with 200.
2. Reject words that aren't in the prompt's list.
3. Reject a `#n` that points to no earlier step, and a name that isn't in the table.

One answer was marked wrong unfairly: gpt-oss:20b wrote `keep(orders; is late)` where the key has `late`. That would make it 7.

## Words that still don't land

Of 30 tries each in the choice form, where guessing gets about 8:

- **Near guessing:** any where 9, count by 10, lasting 12.
- **Half or less:** ahead of, count each and nearest of, 15 each.
- **Just over half:** every and first group 16; because, came in time, last group and until 17.
- **Landing well:** remind 30, tell and wait for 27, hand to 26, do 24.

In the open form, only average of (3), count different (2) and count where (1) had any sound answers.

`summary.csv`, `words.csv` and `landed.csv` (every answer accepted by running) come from `summary.py`.