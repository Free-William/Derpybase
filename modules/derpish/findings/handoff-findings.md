# High Derpish faces people: first measurement

Will (2026-12-19) asked whether High Derpish should be the side that faces people and big models: phrased the way they talk, so the hand-off from a big model to a middleman to plain Derpish flows. He then asked that it also settle uncertainty and lay the work out as a workflow on the way, and that High Derpish in general become the language of process and workflow.

Two guardrails hold throughout:
- **Natural but never vague.** Every High phrase opens into exactly one set of plain steps.
- **Field words stay in the Dialect packs.**

Fork: `tongue-high-faces-people`.

## What was built (rows first)

| Rows | What they say | Code that reads them |
|---|---|---|
| `rows/phrasings.csv` | 44 everyday phrasings for 15 High words (person and model registers) | `meet()` |
| `rows/signals.csv` | 17 words inside a slot that show the ask holds more than one step (a filter, a grouping, a second measure, a field), each with its settling question | `pathway()` |
| `rows/opens.csv` | each High word as the plain step rows it stands for | `open_steps()`, `raise_steps()` |

`pathway(T, text)` turns English into four parts:
- **reading:** the High word and its slots;
- **unclear:** settling questions;
- **high:** stages in order (keep, then each, then the High word);
- **plain:** the opened Derpish.

t52 checks the guardrails: one word per phrasing, and no pack term in any phrasing. t53 checks that opening and raising round-trip.

## Measurement: Spider dev questions, blind

1,034 questions from Spider dev, written by Yale annotators in 2018. They are blind to the phrasings, which were written before the questions were read. Each question is labelled by the shape of its gold SQL alone: `count where`, `count by`, `average of`, or `none`. See `handoff/spider.py`; the derived file is CC BY-SA 4.0 with credit.

| Reader | High asks landed (of 83) | Asked | Missed | Wrong |
|---|---|---|---|---|
| Baseline (the words' own Derpish sentences) | 0 | 0 | 83 | 0 |
| Phrasings | 13 | 0 | 65 | 60 |
| Pathway (phrasings + signals) | 5 landed, 13 asked | 46 | 65 | 22 |

The Wrong column counts every question in the set, not only the 83 High asks.

What this says:
- Phrasings do open the door: High asks now reach a High word at all (16% at once, against 0).
- They also grab asks they shouldn't. Most of the 60 wrong readings are "How many X are there?" or "How many X are listed?", a plain count read as `count where` with "there" as the test. That breaks the never-vague guardrail.
- The pathway reader turns 38 of those 60 into settling questions instead of silent guesses. 22 are still wrong, so the guardrail isn't met yet.
- Most misses are question shapes the first phrasings never wrote, for example "How many X does each Y have?" and "What is the number of ...".

## Not done here, on purpose

The phrasings were not tuned on these questions: that would make the score meaningless. The next round writes new phrasings blind and scores them on new blind asks. The challenge round to Codex, ChatGPT and Antigravity is set up that way.
