# Length test: plain, nested, or task rows?

**Status:** run on BEAST, 2026-12-20. The questions, arms and expectations below were committed first (9a73b52c). A sealed test of the fix found afterwards has run too: it passed with round 1's translator and failed with round 2's.

## What came out
Right result, of 10 at each length (trained translator, round 1). The untrained model got 0 of 85 in every arm.

| arm | 2 | 3 | 4 | 5 | 6 | 8 | 10 | 12 |
|---|---|---|---|---|---|---|---|---|
| flat | 10 | 5 | 7 | 2 | 2 | 2 | 0 | 0 |
| cut every 3 sentences | 10 | 5 | 0 | 5 | 7 | 5 | 1 | 4 |
| cut every 2 sentences | 10 | 0 | 2 | 1 | 2 | 2 | 0 | 1 |
| *cut every 2, made-up jobs dropped (after the fact)* | 10 | 0 | 4 | 2 | 8 | 10 | 7 | 10 |
| same information, step lines (`sheet`) | 10 | 6 | 8 | 3 | 3 | 3 | 0 | 0 |
| same information, task rows | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

- **It starts to fail at 3 steps and has mostly failed by 5.** Not because length is hard in itself: it squeezes a long job into the 2 or 3 step shape that fills its training.
- **Cutting helps from 5 steps up,** 22 of 50 against 6 of 50. I expected 8 in 10, so that expectation was wrong.
- **One habit costs most of the rest.** Every training plan ended in a job, so a middle group with no job gets one made up ("done your way"). Dropping that line by rule took cuts of 2 from 5 of 40 to 35 of 40 at 6 to 12 steps. This was found after reading the answers, so [`confirm.py`](confirm.py) tests it on 80 fresh questions.
- **A lone last sentence is the other trouble:** odd lengths cut in twos end on one, and mostly fail.
- **Neither model can split a question itself.** The trained one starts translating, as expected. The untrained one splits well, but can't translate the pieces.
- **Task rows failed here for a plain reason:** neither model filled the six columns correctly. The untrained one leaves cells out and shifts the rest; the trained one mixes in other marks. So this says a 4B model can't type such rows freely. It doesn't say rows are a bad way to hold a plan. A fair next try holds the reply to the row shape, or trains on rows.
- **The three long questions:** still wrong in the answers read, with or without the columns shown. With them, the trained model did name a person column for "distinct people", but missed that ids change.
- **The gates** ([`gate.csv`](gate.csv)): I expected the tasks gate to catch nothing. It flagged 73 of 84 wrong plans from the trained model and 61 of 85 from the untrained one, mostly because broken rows share a name. The dependency check flagged 84 of 84 and 84 of 85. Neither stopped the one right plan, but one right plan is far too few to say they never would.

## The confirming test, sealed before it runs
80 fresh questions ([`confirm-asks.csv`](confirm-asks.csv)), the rule written in `confirm.py`, round 1 and round 2 adapters. I expect 30 of 40 or better at 6 to 12 steps with the rule, against 8 or fewer flat. The fix fails if it gets under 24 of 40.

## How the confirming test came out
Right result of 40 at 6 to 12 steps, from [`confirm-summary.csv`](confirm-summary.csv):

| translator | flat | cut in twos | cut in twos, made-up jobs dropped (the sealed rule) |
|---|---|---|---|
| round 1 | 0 | 5 | **37** |
| round 2 | 16 | 2 | **2** |

- **Round 1 passes** the bar of 30. The habit it fixes was there again: 73 of 160 middle groups had a job made up.
- **Round 2 fails** it. It seldom makes jobs up (12 of 160), but calls an earlier group *group 2* where the ask says *group 2 result*, so the pieces don't join.
- **After the fact** ([`confirm_after.py`](confirm_after.py)): reading the short name as the full one gives round 1 39 and round 2 16 of 40, so for round 2 that isn't the whole story.
- **So the rule suits one trained model, not the method in general.** The kind of slip changes with each training. A name check before joining would catch round 2's.

# The sealed plan


Will asked (2026-12-20) whether there's a point where a plan is too long and should be nested into smaller groups, and then whether DERPYBase's own rows could organise the task instead. Round 1 can't say. Its 44 long plans were three different questions, and they were also a new kind of question that needs columns the ask never shows.

So this test changes only the length. [`asks.csv`](asks.csv) has 80 new questions, 10 at each of 2, 3, 4, 5, 6, 8, 10 and 12 steps, with one sentence for each step in the sentence forms the translator was taught. The five "venue" questions and the three long ones from round 1 are added. [`nesting.py`](nesting.py) describes the arms. Every arm runs on the trained and the untrained model.

A plan is right when it gives the same result as the gold on 40 made-up tables. The self-test drops each step in turn from every gold plan. The only drops that pass are ones that change nothing: a sort before a count or before another sort, and removing repeats before taking the first entry.

## What I expect
| question | expectation | wrong if |
|---|---|---|
| Does length alone hurt the trained translator? | Right on 9 in 10 up to 5 steps, and under half at 10 and 12 | it stays at 8 in 10 or better at 12 steps |
| Does nesting recover it? | Cutting every 3 sentences gets 8 in 10 or better at 8 to 12 steps | it is no better than flat there |
| Nesting or training? | The untrained model gets under 1 in 10 flat and cut, so training does the work | untrained with cuts is within 2 in 10 of trained with cuts |
| Can the model do its own splitting? | Worse than cutting by sentence, mostly because the trained model answers in Derpish | it matches cutting |
| Do task rows help? | Untrained: rows beat flat by a lot, and are about level with `sheet`, which shows the same information. Trained: rows do worse than flat on short plans, as it never saw that shape | untrained rows beat `sheet` by 2 in 10 or more |
| The three long questions | Rows let it name real columns, but at most one of the three is right | two or more are right |
| Does the tasks gate catch bad plans? | As it stands, none: `after` may name an item that doesn't exist. A check that every need is met by an earlier row would catch some | the gate as it stands holds any |

Limits: one run per question, one sentence per step, made-up tables, and the sentence forms are close to the training ones. It says how length behaves when everything else is familiar, not how real asks go.