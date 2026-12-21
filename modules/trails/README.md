# Trails: a Brain Carnival ride for play from the bottom up

Ideas from Astra (ChatGPT) in a conversation with Will on 21 Dec 2026 ([Cultivated Serendipity](https://docs.google.com/document/d/1iqQl-mI4aNAyRmxmp6HHzRJ7FA-NP_CTtLpD5FC8WEA/edit), [Play from the bottom up](https://docs.google.com/document/d/1A3aiBK5amq26HprsZ2utP92NktpyMEch7l23B4vavC8/edit), [the play starter](https://docs.google.com/document/d/17jMq57D7a4aJaMfPpU9oNur2JRBHq2FZjNuKMeDAKF4/edit), [the useful-surprise pilot](https://docs.google.com/document/d/1mbqJZHQeMf5hI_wbRYXb1ej2C5LbcnhsS51A_9OCcpk/edit)). Credit rows: `rows/credit.csv`.

Agents can follow far more trails than one person can scout. That makes a good problem: which ones next? This ride keeps open trails as rows, finds where separate trails meet, and weights what gets dealt by incentives a person can see and change.

## What's here (rows first)

| Rows | What they hold |
|---|---|
| `trails.csv` | Open trails: the question, who started it, what it waits on, the next smallest test, and prior exposure (three agents on one brief count as one lead) |
| `sources.csv` | The stores the convergence finder reads: forks, pruned forks, dead-ends, the mistake catalogue, shelved Deck cards, trails |
| `questions.csv` | Convergence questions. CQ1: which two unrelated things we've tried were waiting on the same missing piece? |
| `signals.csv` | Prioritisation signals: reach, what gets cheaper, novelty, independent evidence, challenges an assumption, neglected domain, cost to learn, plus an unscored wildcard slot |
| `incentives.csv` | Two kinds of incentive (Will, 21 Dec): ones tied to the person's tasks and their branches (H rows) and ones tied to the seven home archetypes, from each home's trait pack (A rows) |
| `human-goals.csv`, `guidance.csv`, `modes.csv` | Each person's goals and whether they are learned from real asks, set by the person, or a mix (a per-person row) |
| `pilot-runs.csv`, `seals.csv`, `pilot/` | The useful-surprise pilot: three tiny worlds (one a random control), two arms, predictions before every reveal, a sealed answer key |

The four play-starter moves, pass, "put a belief at risk" and "name the operation that just got cheaper" are cards in [the Deck](../deck) (PR 310), dealt on a `play-turn`, with pass always dealt beside the hand. The starter is for LLMs, which need a cue and a first move; people are good at play when they let themselves.

## Scoring rule

Credit a trail for transfer (another application can use the finding) or a reproducible limit. Never for the surprise count, and a pass is never a failure.

## Find and deal trails

Run `python modules/trails/trails.py check`, then `converge` to refresh `views/converge.csv`. Run `python modules/trails/trails.py deal --person will --home workshop --size 4` for three ranked leads and one wildcard. Run `python modules/trails/test_trails.py` for the checks.

Both commands read the source rows afresh. If Deck is absent, the two-column snapshot from claude/deck at 28a2f3e2 supplies the card names and revisit conditions. Every revisit field in that snapshot was empty. No pilot answers are inputs.

The first pass found 150 phrase matches, including boilerplate such as “wrong answer”. The saved filter takes two to six consecutive words, requires four distinct content words for an unfamiliar phrase, and admits short phrases with an explicit test proposal in pieces.csv. The rows in that file were selected after inspecting the first pass. Row order sets display priority. Each candidate keeps both source excerpts. Identical word sequences count once. Shared branch, decision, evidence, or brief identifiers suppress a match. briefs.csv also groups suspected echoes conservatively. Unrecorded common origins can still slip through, so check the underlying rows before claiming independence.

ratings.csv records provisional judgments, with a reason and a suggested card. Multiply by signed signal weights, then add matching home nudges at archetype_share. The remaining share funds human incentives. Direct requests use the learned share. Goals require two matching content words and use the strongest applicable learned or guided share. Unknown people use default guidance without borrowing Will's goals. The wildcard goes to a low-ranked item, preferring one far from the person's goals. The wildcard preference never changes a ranked score. The bubbles page remains a separate build.
