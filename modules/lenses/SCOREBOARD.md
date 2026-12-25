# Review lens scoreboard

Drawn from `rows/` by `python modules/lenses/lenses.py score`. Do not edit by hand.

A lens earns its keep by **unique real** bugs (found by no other lens in its round) at a low **phantom rate**. Known recall is out of the target's known bugs; new real bugs join `rows/bugs.csv` only after someone else reproduces them.

| run | round | lens | family | model | target | claims | real | phantom rate | overstated rate | known recall | unique | new | shown share | waiting |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CR-1225 | R0 | unrecorded unrecorded | unrecorded | unrecorded | T01;T02 | 16 | 15 | 0/16 | 1/16 | 16/16 |  | 0 | 0 | 0 |
| R1-L01 | R1 | L01 generic reviewer | Claude | claude-sonnet-5-6 | T01 | 26 | 9 | 0/24 | 0/24 | 9/10 | 2 | 15 | 26 | 2 |
| R1-L02 | R1 | L02 hostile quota | Claude | claude-sonnet-5-6 | T01 | 16 | 2 | 0/15 | 0/15 | 2/10 | 1 | 13 | 16 | 1 |
| R1-L03 | R1 | L03 double-entry accountant | Claude | claude-sonnet-5-6 | T01 | 12 | 7 | 0/10 | 0/10 | 7/10 | 1 | 3 | 12 | 2 |
| R1-L04 | R1 | L04 archivist | Claude | claude-sonnet-5-6 | T01 | 14 | 3 | 0/13 | 0/13 | 3/10 | 1 | 9 | 14 | 1 |
| R1-L05 | R1 | L05 speedrunner | Claude | claude-sonnet-5-6 | T01 | 20 | 6 | 0/20 | 0/20 | 6/10 | 0 | 14 | 20 | 0 |
| R1-L06 | R1 | L06 localization tester | Claude | claude-sonnet-5-6 | T01 | 13 | 3 | 0/11 | 0/11 | 1/10 | 2 | 8 | 13 | 2 |
| R1-L07 | R1 | L07 regulator | Claude | claude-sonnet-5-6 | T01 | 17 | 6 | 0/16 | 0/16 | 5/10 | 1 | 9 | 17 | 1 |
| R1-L08 | R1 | L08 rogue AI agent | Claude | claude-sonnet-5-6 | T01 | 16 | 6 | 0/15 | 0/15 | 6/10 | 2 | 9 | 16 | 1 |
| R1-L10 | R1 | L10 curious kid | Claude | claude-sonnet-5-6 | T01 | 17 | 7 | 0/16 | 0/16 | 6/10 | 1 | 8 | 17 | 1 |
| R1-L11 | R1 | L11 mathematician | Claude | claude-sonnet-5-6 | T01 | 17 | 7 | 0/17 | 0/17 | 7/10 | 0 | 10 | 17 | 0 |
| R1-L12 | R1 | L12 future maintainer | Claude | claude-sonnet-5-6 | T01 | 23 | 8 | 0/21 | 0/21 | 8/10 | 3 | 12 | 23 | 2 |
| R1-L13 | R1 | L13 insurance claims adjuster | Claude | claude-sonnet-5-6 | T01 | 11 | 6 | 0/10 | 0/10 | 6/10 | 3 | 4 | 11 | 1 |
| R1-L18 | R1 | L18 performance engineer | Claude | claude-sonnet-5-6 | T01 | 8 | 1 | 0/1 | 0/1 | 1/10 | 7 | 0 | 8 | 7 |
| R1-L21 | R1 | L21 time traveller | Claude | claude-sonnet-5-6 | T01 | 25 | 8 | 0/25 | 0/25 | 8/10 | 0 | 16 | 25 | 0 |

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
