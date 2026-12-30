# Small-model bug hunters

Which small local models are good at finding bugs, of every kind and usability included, and above all bugs that our bigger reviewers missed? And what helps them find more? This is a standing round, not a one-off: every round adds targets, runs the models, judges blind, and writes the results as rows.

## What a round is

The rows say everything; `hunters.py` only reads them.

| Rows | What they hold |
|---|---|
| [models.csv](rows/models.csv) | The small models on the boxes (Qwen 3.5 at 0.8, 4 and 9B, Qwen 3 1.7B, phi4-mini, Gemma 3 4B, Gemma 4 E2B, Llama 3.2 3B), each with why it's in |
| [kinds.csv](rows/kinds.csv) | Bug kinds: leak, logic, numeric, data meaning, usability, accessibility, docs truth, concurrency, performance |
| [supports.csv](rows/supports.csv) | What we give a model besides the code: nothing (the control), a brief, a kinds checklist, an archetype card, chunks, the code without comments, a two-pass "show it" ask |
| [targets.csv](rows/targets.csv), [truths.csv](rows/truths.csv) | What they read and what is really wrong in it. **Real misses** are pre-fix code from our own PRs where a bigger reviewer approved code that a later round showed was wrong; each names who found it and who missed it. **Seeded** targets are planted by one family and sealed before anyone reads them |
| [steps.csv](rows/steps.csv) | Who does what in a round: plant, add real misses, run on a box, judge blind (a family that neither planted nor ran), score, route new real bugs to a fix |
| [catches.csv](rows/catches.csv), [verdicts.csv](rows/verdicts.csv) | Every judged claim: hit, new-real, overstated, phantom or vague |
| [metrics.csv](rows/metrics.csv) | Recall, **unique** finds (no other model hit it that round), hits on bigger reviewers' misses, phantom rate, the lift of each support, per kind, and cost |
| [rounds.csv](rows/rounds.csv) | One row per round with its summary |

```
python modules/bug-hunters/hunters.py check             # the rows agree (H1-H4)
python modules/bug-hunters/hunters.py card T05 brief    # the prompt one model gets for one cell
python modules/bug-hunters/hunters.py score R1          # one line per model x support
python modules/bug-hunters/hunters.py next              # the cells we know least about, cheapest model first
```

## The first targets

Seven real misses from the C97 and C100 review rounds (PRs 130 and 136): five audience-gate leaks, a number that printed as 0, and a Sankey chart that hid its negative-flow note. In each case the author and at least one approving reviewer missed the bug, and Antigravity's next break-it round found it. Usability and accessibility targets come from seeded pages, since our real misses so far are mostly code.

Every target is a frozen excerpt of our own code, never a live hole. Each one says what it is and where it runs ([targets.csv](rows/targets.csv) provenance: local SQLite test store or pure formatting, no network, accounts or credentials), and each real miss names the merged fix and the regression test that now guards it ([fixed.csv](rows/fixed.csv)). Check H5 refuses a real-miss truth that is still live on master: fix it first, then it may become a target.

## Rules it keeps

- A model's claim counts only once a judge from another family has read it beside the sealed truths. A new claim counts only when it is shown from the code or a one-line input (P37).
- A target never contains its own answer (check H4). The `nocomments` support tests whether a model reads the code or the comment, since some comments explain a bug away.
- A new real bug on live code goes to its owner as a bug row with a failing test, the same day. Our human isn't the bottleneck.
