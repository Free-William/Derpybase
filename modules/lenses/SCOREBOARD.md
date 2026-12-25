# Review lens scoreboard

Drawn from `rows/` by `python modules/lenses/lenses.py score`. Do not edit by hand.

A lens earns its keep by **unique real** bugs (found by no other lens in its round) at a low **phantom rate**. Known recall is out of the target's known bugs; new real bugs join `rows/bugs.csv` only after someone else reproduces them.

| run | round | lens | family | model | target | claims | real | phantom rate | overstated rate | known recall | unique | new | shown share | waiting |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CR-1225 | R0 | unrecorded unrecorded | unrecorded | unrecorded | T01;T02 | 16 | 15 | 0/16 | 1/16 | 16/16 |  | 0 | 0 | 0 |
| R1-L01 | R1 | L01 generic reviewer | Claude | claude-sonnet-5-6 | T01 | 26 | 24 | 0/26 | 2/26 | 9/10 | 2 | 17 | 26 | 0 |
| R1-L02 | R1 | L02 hostile quota | Claude | claude-sonnet-5-6 | T01 | 16 | 15 | 0/16 | 1/16 | 2/10 | 1 | 14 | 16 | 0 |
| R1-L03 | R1 | L03 double-entry accountant | Claude | claude-sonnet-5-6 | T01 | 12 | 12 | 0/12 | 0/12 | 7/10 | 1 | 4 | 12 | 0 |
| R1-L04 | R1 | L04 archivist | Claude | claude-sonnet-5-6 | T01 | 14 | 12 | 0/14 | 0/14 | 3/10 | 1 | 10 | 14 | 0 |
| R1-L05 | R1 | L05 speedrunner | Claude | claude-sonnet-5-6 | T01 | 20 | 18 | 0/20 | 1/20 | 6/10 | 0 | 14 | 20 | 0 |
| R1-L06 | R1 | L06 localization tester | Claude | claude-sonnet-5-6 | T01 | 13 | 13 | 0/13 | 0/13 | 1/10 | 2 | 10 | 13 | 0 |
| R1-L07 | R1 | L07 regulator | Claude | claude-sonnet-5-6 | T01 | 17 | 16 | 0/17 | 0/17 | 5/10 | 1 | 10 | 17 | 0 |
| R1-L08 | R1 | L08 rogue AI agent | Claude | claude-sonnet-5-6 | T01 | 16 | 13 | 0/16 | 1/16 | 6/10 | 2 | 10 | 16 | 0 |
| R1-L10 | R1 | L10 curious kid | Claude | claude-sonnet-5-6 | T01 | 17 | 16 | 0/17 | 1/17 | 6/10 | 1 | 9 | 17 | 0 |
| R1-L11 | R1 | L11 mathematician | Claude | claude-sonnet-5-6 | T01 | 17 | 16 | 0/17 | 1/17 | 7/10 | 0 | 10 | 17 | 0 |
| R1-L12 | R1 | L12 future maintainer | Claude | claude-sonnet-5-6 | T01 | 23 | 20 | 0/23 | 0/23 | 8/10 | 3 | 14 | 23 | 0 |
| R1-L13 | R1 | L13 insurance claims adjuster | Claude | claude-sonnet-5-6 | T01 | 11 | 10 | 0/11 | 0/11 | 6/10 | 3 | 5 | 11 | 0 |
| R1-L18 | R1 | L18 performance engineer | Claude | claude-sonnet-5-6 | T01 | 8 | 8 | 0/8 | 0/8 | 1/10 | 7 | 7 | 8 | 0 |
| R1-L21 | R1 | L21 time traveller | Claude | claude-sonnet-5-6 | T01 | 25 | 23 | 0/25 | 1/25 | 8/10 | 0 | 16 | 25 | 0 |
| R2-cd-L03 | R2 | L03 double-entry accountant | OpenAI | GPT-6 Codex (DERPY) | T03 | 1 | 1 | 0/1 | 0/1 |  | 1 | 1 | 1 | 0 |
| R2-cd-L07 | R2 | L07 regulator | OpenAI | GPT-6 Codex (DERPY) | T03 | 1 | 1 | 0/1 | 0/1 |  | 1 | 1 | 1 | 0 |
| R2-cd-L12 | R2 | L12 future maintainer | OpenAI | GPT-6 Codex (DERPY) | T03 | 1 | 1 | 0/1 | 0/1 |  | 1 | 1 | 1 | 0 |
| R2-cd-L16 | R2 | L16 accessibility user | OpenAI | GPT-6 Codex (DERPY) | T03 | 1 | 1 | 0/1 | 0/1 |  | 1 | 1 | 1 | 0 |
| R2-cd-L19 | R2 | L19 fact-checking journalist | OpenAI | GPT-6 Codex (DERPY) | T03 | 1 | 1 | 0/1 | 0/1 |  | 1 | 1 | 1 | 0 |
| R2-cd-L20 | R2 | L20 scientist replicating | OpenAI | GPT-6 Codex (DERPY) | T03 | 1 | 0 | 0/1 | 0/1 |  | 0 | 0 | 1 | 0 |
| R2-cb-L01 | R2 | L01 generic reviewer | OpenAI | GPT-6 Codex (BEAST) | T03 | 1 | 1 | 0/1 | 0/1 |  | 1 | 1 | 1 | 0 |
| R2-cb-L02 | R2 | L02 hostile quota | OpenAI | GPT-6 Codex (BEAST) | T03 | 1 | 1 | 0/1 | 0/1 |  | 1 | 1 | 1 | 0 |
| R2-cb-L05 | R2 | L05 speedrunner | OpenAI | GPT-6 Codex (BEAST) | T03 | 0 | 0 |  |  |  | 0 | 0 | 0 | 0 |
| R2-cb-L09 | R2 | L09 site reliability engineer | OpenAI | GPT-6 Codex (BEAST) | T03 | 1 | 1 | 0/1 | 0/1 |  | 1 | 1 | 1 | 0 |
| R2-cb-L24 | R2 | L24 chaos gremlin | OpenAI | GPT-6 Codex (BEAST) | T03 | 1 | 1 | 0/1 | 0/1 |  | 1 | 1 | 1 | 0 |
| R2-agy-L04 | R2 | L04 archivist | Google | Gemini (High), Antigravity DERPY | T03 | 4 | 4 | 0/4 | 0/4 |  | 0 | 4 | 4 | 0 |
| R2-agy-L06 | R2 | L06 localization tester | Google | Gemini (High), Antigravity DERPY | T03 | 5 | 4 | 0/5 | 1/5 |  | 3 | 5 | 5 | 0 |
| R2-agy-L08 | R2 | L08 rogue AI agent | Google | Gemini (High), Antigravity DERPY | T03 | 3 | 2 | 0/3 | 1/3 |  | 1 | 3 | 3 | 0 |
| R2-agy-L13 | R2 | L13 insurance claims adjuster | Google | Gemini (High), Antigravity DERPY | T03 | 4 | 3 | 0/4 | 1/4 |  | 1 | 4 | 4 | 0 |
| R2-agy-L18 | R2 | L18 performance engineer | Google | Gemini (High), Antigravity DERPY | T03 | 1 | 1 | 0/1 | 0/1 |  | 1 | 1 | 1 | 0 |
| R2-agy-L21 | R2 | L21 time traveller | Google | Gemini (High), Antigravity DERPY | T03 | 3 | 1 | 0/3 | 2/3 |  | 1 | 3 | 3 | 0 |

## Metrics

- **claims** (M1): How many claims the lens made.
- **real** (M2): Claims reproduced by someone else (another family or another session's failing test).
- **phantom rate** (M3): Share of checked claims that did not reproduce.
- **overstated rate** (M4): Share of checked claims wider than what reproduces.
- **known recall** (M5): Share of the target's known bugs this lens found.
- **unique** (M6): Bugs in the round that no other lens named (including ones only this reader has shown so far): the reason to keep a lens.
- **new** (M7): Checked bugs beyond the target's known list.
- **shown share** (M8): Claims the reader itself ran and showed.
- **waiting** (M9): Claims nobody else has reproduced yet.
