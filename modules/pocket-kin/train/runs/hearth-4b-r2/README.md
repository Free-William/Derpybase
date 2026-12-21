# Hearth 4B round 2, trained on BEAST (2026-12-20 UTC)

Fresh from the base model, round 1 settings, 760 steps, 2,519 seconds. Kit pip-pairing 0b22bf49, train 551ace2c959c, held f6368075433e. Pack off. Adapter SHA-256 `c5ec63451c4dc2972fde55c66324d5d282ed6776fc330492ab3ce5e35ffbbea8` (weights not committed). All three answered the same 414 held questions.

| check | of | untrained | round 1 | round 2 |
|---|---|---|---|---|
| Plan can be read | 124 | 0 | 100 | 124 |
| Plan has the right steps | 124 | 0 | 60 | 60 |
| Hearth's voice, meaning kept | 47 | 0 | 0 | 29 |
| Say it in the little voice | 47 | 0 | 0 | 32 |
| Write a step row as a line | 47 | 0 | 0 | 35 |
| Read a line back | 43 | 0 | 33 | 35 |
| **Character, on its own** | 103 | **81** | 42 | 53 |

- The checker's "plan steps 124" means the plan can be read. The steps match a reference in 60, the same as round 1. Of the 64 misses, 59 are three questions repeated and 5 are single ones.
- Round 1's zeros come partly from strictness: with line numbers and sample values ignored, it gets 37 at writing and 36 at the little voice, so round 2 is no better there.
- **Training still costs character:** the untrained model says more of what each character should. There are only 19 different character questions, so read that line loosely. The check looks for trait words, not whether a reply is good.