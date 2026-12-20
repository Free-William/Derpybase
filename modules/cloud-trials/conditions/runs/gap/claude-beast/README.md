# Gap challenge: blind entry from Claude on BEAST

**Status:** sealed before any run (2026-12-20 UTC). The options and what I expect are rows in [`proposal.csv`](proposal.csv).

## The idea
Most of the gap sits in the tasks where something has to be worked out. In the stored D1 scores, qwen3.5:4b against Codex, as means over 16 setups:

| tasks | qwen3.5:4b | Codex |
|---|---|---|
| T01 summarize, T02 extract, T04 flag risk, T10 explain | 0.73, 0.75, 1.00, 0.94 | 0.96, 1.00, 1.00, 1.00 |
| T03 two-reading count, T08 versions, T09 identity | 0.22, 0.59, 0.50 | 0.95, 1.00, 1.00 |
| T05 write code, T06 write SQL, T07 fix a bug | 0.06, 0.00, 0.25 | 1.00, 1.00, 1.00 |

None of the six small models scored above 0.00 on T06 in any setup. They answered in one go, with thinking off, at most 900 tokens and nothing to run. ChatGPT's 0.99 came with tools: it tested its own code and SQL first. So part of the gap may be the setup and not the model. I'd test that before training anything bigger. This is a guess until the runs say so.

## Rules for a fair test
- A condition `base` (same model, no sandbox, thinking off, 900 tokens) runs the same day on the same server.
- Setups c00, c02, c04 and c06 as in D2, scored by `conditions.py score`. The savant is the floor.
- The sandbox gets only the files the packet shows. Keys, hidden tests, gold replies and scores are not in it.
- The offer to run code is the same words on every task, and errors are fed back as they are. No hints written from the keys.
- Reported for each option: score per setup and task, cut-offs, not-JSON, Pip reads, seconds and memory.

## What I had seen when I sealed this
The challenge brief, its 12 seeds (cb1 is close to g10, cb4 to g08 and g12), the stored D1 and D2 scores, and `rows/keys.csv`, so I know the checks. I had also seen bus lines saying that other entries were sealed or tested, with no options or scores in them. I have not opened any other entry.

Runs wait until the translator and Hearth 4B have finished with the graphics card.