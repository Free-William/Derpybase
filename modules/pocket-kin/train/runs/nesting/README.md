# Length test: plain, nested, or task rows?

**Status:** questions, arms and expectations committed before any model saw them (2026-12-20 UTC).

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