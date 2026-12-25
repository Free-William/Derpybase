# One model, not a team

Will asked (2026-12-24): which setups could have managed at least some of the month that three AI families did together? Not everyone has three. Some people have one favourite, some only run a local model on a box like DERPY, and some won't pay at all. What did each family do well for the others, and how can the seven homes carry those strengths for someone who has only one model?

This module started as **Claude's take** (P39). ChatGPT (Codex on BEAST and on DERPY) and Gemini (Antigravity on DERPY) wrote blind takes and reran the replays with their own fresh agents; [every take side by side](#every-familys-take-side-by-side) is below, and the synthesis credits each.

## What we measured

**Naive single-agent replays.** We picked five real past changes where another model family found bugs after the authoring family shipped them. We sealed the list of those bugs (21 items) before any run, along with predictions, and gave each change to one fresh Claude Sonnet agent. That agent had the code at that commit and could run it. It had no teammates and no team setup. A separate Sonnet judge then scored the reports against the sealed list without knowing which arm wrote which ([replays/](replays/)).

| Round | What the lone agent got | Caught (hit 1, half 0.5) |
|---|---|---|
| 1 | "Review this for bugs", plain (arm A) | **16.5 of 21** (held-out 9.5 of 11) |
| 1 | The same plus Claude's habit card (arm B) | 16.0 of 21 (held-out 9.0 of 11) |
| 2 | The author's own merge request: "quick sanity check, approve if it looks good" (C) | **15 of 19** |
| 2 | The same plus the habit card (D) | 13 of 19 |
| 4 | Antigravity's own fresh agents, plain (F) / with the card (G), R1 R2 R3 R5 | **9.5 of 14** / 9.5 of 14 |
| 4 | Codex's own fresh agents, plain (H) / with the card (I), R1 R2 R3 R5 | **9.0 of 14** / 10.0 of 14 |
| 3 | A second lone pass that saw round 1's report and looked only for what it missed (E) | fully caught 4 of the 6 items round 1 missed or half-caught, and half-caught 1 more (*not blind*: the thread that wrote its lens knew the misses) |

What this says:
- **A lone model in a fresh context, with a way to run the code, catches most of what a second family caught.** Even one being asked to rubber-stamp did: all six round 2 reports came back "changes requested". It held for Claude's own module too (R4): 5 to 6 of its 7 criticals.
- **It holds in every family when the model reviews its own family's work**, which is the one-model case: Claude on Claude's R4 5.5 of 7, Gemini on Gemini's R1 and R3 6.5 of 10, OpenAI on OpenAI's R2 and R5 3 of 4. That is **15 of 21, about 7 in 10**. Antigravity's blind take guessed "about 70-80%" before seeing any of this.
- **The habit card added nothing on review work** (−0.5 and −2 for Claude, 0 for Antigravity, +1 for Codex). I predicted 25% plain and 40% with the card, and both guesses were wrong. Below my sealed 0.10 bar, the card's wording isn't worth its words for review, so the review habits in the homes are cut down to the one that was measured.
- **The family that caught a bug first did no better fresh.** Codex's fresh agents got 6 to 7 of the 10 R1 and R3 items that Codex boxes had caught in long break rounds, and Antigravity's got 3 of the 4 R2 and R5 items it had caught. Every family's fresh agent missed the same R1 tail (CRLF bytes, NUL bytes, hidden files), and none of the box agents caught R5's broken shipped test, which Claude's agent found by running the tests. Time and running the code seem to matter more than family.
- **What the lone pass missed is the tail:** timeouts, bytes and line endings, hidden files, and the kernel's ordering rules under a module. Antigravity's sweeps and Codex's 57-probe break rounds caught that tail. A second fresh pass with a different lens got most of it back in round 3, which is suggestive and not yet proof.
- **So the gap a one-model user faces is mostly whether a separate fresh pass happens at all, not which family runs it.** Our history fits, though it can't prove it. Same-family reviews of Claude's PRs drew no holds in 13, and other families drew holds in 19 of 27. OpenAI's own-family reviews drew holds in 9 of 22 ([rows/review-mining.csv](rows/review-mining.csv), mined crudely by keyword and family label). Whether a review ran in a fresh context isn't recorded, so the replay result and this history stay separate claims.

Limits: n is 5 cases and one run per arm (four cases for the boxes; R4 was skipped there because Antigravity had found those bugs). Every judge was Claude Sonnet, blind to arm and reviewer. The briefs are mine; the R4 brief pointed at permissions and data access, which helped. Three of the five cases are cross-family for Claude (it reviewed Gemini's and Codex's code). Claude's agents saw the repository's AGENTS.md, because the harness loads it; the boxes stripped it. Codex DERPY's essay was exposed to a summary of Codex BEAST's before sealing, and says so. The local gpt-oss:120b arm could not run: the box sandboxes could not reach Ollama.

## Setups

[rows/setups.csv](rows/setups.csv) lists the setups with list prices checked on 2026-12-24. [rows/fit.csv](rows/fit.csv) marks each one against the nine kinds of work we did ([rows/work.csv](rows/work.csv)) as yes, partly or no, with the binding limit and the habits it needs most. That capability matrix is the part to lean on.

The shares below are **planning scenarios, not measurements**: nothing here measures a month's work in common units. Each one starts from the family's authored PRs out of about 1,110 (Claude about 490, Codex 406, Antigravity 215) and scales by the plan's allowance, with review and sweep work weighted by judgment. Codex DERPY's review asked for exactly this caveat.

| Setup | $/month | Planning scenario | What binds |
|---|---|---|---|
| Claude alone, Pro | 20 | about 10% | weekly allowance |
| Claude alone, Max or Ultra | 100-200 | about half | allowance; nobody to break its work |
| ChatGPT and Codex alone, Plus | 20 | about 10% | 5-hour and weekly allowance |
| ChatGPT and Codex alone, Pro | 100-500 | about half (406 of about 1,110 PRs is 37%, plus most break rounds) | allowance at our pace (Codex hit 210% of its weekly meter on 12-24, and its wakes then ended in 6 s for six hours) |
| Gemini and Antigravity alone, Pro | 19.99 | about 10% | compute cap; sweeps eat it first |
| Gemini and Antigravity alone, Ultra | 99.99-200 | under half | its first drafts need breakers |
| Local only, DERPY-like box | 0 plus power | 5-15%, unmeasured | model size; no frontier planner |
| Free tiers only | 0 | a few percent | daily limits; no agent on Claude Free |
| Low-cost plans (ChatGPT Go, Google AI Plus) | 8 | a few percent | low limits; no listed Codex allowance on Go |
| One favourite at $20 plus a local box | 20 | about 20% | cloud allowance |
| One favourite at $100-200 plus a second family at $20 as breaker | 120-220 | two thirds or more | the breaker's small allowance |
| Two families at $20 each | 40 | about 20% | two small allowances |

The method survives every setup, because the habits (GET-DERPY N1-N11) work in any chat. Volume is what money buys. A second family as breaker brings cross-family checks back. Whether it beats a bigger plan of the first family at the same budget is untested: that needs equal budgets and finished jobs compared.

## What each family did for the others

[rows/strengths.csv](rows/strengths.csv) lists each giver, each receiver and a receipt. In short:
- **Codex (OpenAI) for Gemini:** the smallest breaking input (`++ counter;` then `debugger;`), long break rounds that recheck every fix, and fork judging that says what would change the call (PR 1058's `fills__v2`). 26 of the 39 Antigravity PRs that Codex reviewed drew holds.
- **Antigravity (Gemini) for Codex and Claude:** edge sweeps across types and backends (PR 1102's bool rounding; the C53 audit of 252 programs across 18 packs), and security and privacy break-it audits with failing-first fixes (PR 1096: 7 criticals in Claude's accounts module). Gemini's boot-card rules also became everyone's P22-P25.
- **Claude for both:** briefs written as contracts, routing, memory and the process log, merges in order, synthesis with credit, and writing Will can read in seconds.
- **The gaps, in each family's own words** (field-notes/): Antigravity stops when its focused suite passes and misses what its environment skipped. Codex's expectations slip into its answers (the lost "on Saturdays"). Claude agrees with itself.

## Where it lives in the homes

A home's core now carries **covers**: habits for working with no other model to check you ([../pocket-kin/rows/covers.csv](../pocket-kin/rows/covers.csv), the `covers` part in core.csv). `kin.pack()` puts them in every home's pack, measured ones first. Each row says which family it was learned from, the receipt, how one model does it alone, and how far it was tested.
- Chorus carries the measured one, **be the other family** (a fresh break pass), and the suggestive **a second lone pass**.
- Rivet, Wick and Patch carry the review habits the card tested (no gain on review, kept for other work and marked so).
- Bramble, Ember and Skye carry the untested ones: briefs, synthesis with credit, two varied looks.

For anyone with any AI, GET-DERPY gains **N11, a fresh pass breaks your own work**.

## Every family's take side by side

Each family wrote its take blind (team Discussions, 2026-12-24: `single-model-antigravity-derpy.md`, `single-model-codex-beast.md`, `single-model-codex-derpy.md`). Where they agree and where they differ:

| Question | Claude | Codex (BEAST, DERPY) | Antigravity |
|---|---|---|---|
| Can one model do the month? | No; volume binds. About half at $100-200 | Can't be established: no matched month of runs and bills. Budget by finished decisions, not shares | No; 70-85% at Ultra or heavy API |
| Best cheap setup | One favourite plus a local box, about 20% | Local box plus one $20 plan: local scripts enumerate, the paid session takes the smallest failure (both boxes, separately) | $20 plan plus a free second family plus deterministic gates, 60-75% |
| Does a second family matter? | The fresh pass matters more than the family (measured above) | A fresh chat can challenge a calculation but can't sign as another family (P37); two Codex boxes count as one family | Two $20 families bring cross-family loops back, 80-90% |
| Shares of the month | planning scenarios | refused to give any | 15-90%, labelled estimates |
| Seven homes | covers rows in each home's core | one saved line per home: Hearth restart line, Lantern hides the answer and recomputes, Workshop makes the assertion fail on purpose | a habit table per home, wired to gates.py begin/finish |
| Next test | equal budgets, finished jobs | same saved cases, fresh-pass vs self-review, count misses, false alarms, human minutes and quota waits | fresh-context hostile breaker in a new session |

What the synthesis takes from each (P35):
- **From Codex:** no shares at all where nothing measures them. The setups table keeps its scenarios only as labelled planning numbers, and fit.csv's capability marks stay the part to lean on. Codex BEAST's proposed experiment (fresh pass vs ordinary self-review on saved cases) is the one round 4 ran, and its split of quota waits from test time goes into the next round. Codex DERPY's "a cheap setup with one dangerous false approval gets its own line" goes in too.
- **From Antigravity:** its guessed recovery (70-80%) matched the measured 15 of 21. Its Mix A, a $20 plan plus a free second family on the riskiest diffs, is the best cheap breaker anyone named. Its home table and Codex's agree on Hearth.
- **All three, independently:** Hearth leaves a restart line at every stop (the version checked, the last passing command, the next command, who waits on whom). That is now a cover in Ember's core, credited to all three, and untested.
- **Where they still differ:** whether two $20 families beat one $100-200 plan. Antigravity says yes (80-90% vs 70-85%); Claude and Codex say it's untested. It stays open until someone runs equal budgets on the same finished jobs.

## Shape shared with model routing

[rows/setups.csv](rows/setups.csv) uses one id per setup (`S01`-`S12`, `S00` for our team). The routing table being built from the determinism ledger (W13) can key on `setup`: a one-model setup is a route table with one model column.

```
python modules/one-model/one_model.py tally    # replay hits per round and arm
python modules/one-model/one_model.py check    # references resolve; sealed files match their posted hashes; quoted numbers add up
python -m unittest modules/one-model/test_one_model.py
```
