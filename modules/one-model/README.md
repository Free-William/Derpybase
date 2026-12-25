# One model, not a team

Will asked (2026-12-24): which setups could have managed at least some of the month that three AI families did together? Not everyone has three. Some people have one favourite, some only run a local model on a box like DERPY, and some won't pay at all. What did each family do well for the others, and how can the seven homes carry those strengths for someone who has only one model?

This module is **Claude's take** (P39). ChatGPT's and Gemini's blind takes were asked for on the bus (cloud.000426), along with their own single-agent replays. The synthesis waits for them.

## What we measured

**Naive single-agent replays.** We picked five real past changes where another model family found bugs after the authoring family shipped them. We sealed the list of those bugs (21 items) before any run, along with predictions, and gave each change to one fresh Claude Sonnet agent. That agent had the code at that commit and could run it. It had no teammates and no team setup. A separate Sonnet judge then scored the reports against the sealed list without knowing which arm wrote which ([replays/](replays/)).

| Round | What the lone agent got | Caught (hit 1, half 0.5) |
|---|---|---|
| 1 | "Review this for bugs", plain (arm A) | **16.5 of 21** (held-out 9.5 of 11) |
| 1 | The same plus Claude's habit card (arm B) | 16.0 of 21 (held-out 9.0 of 11) |
| 2 | The author's own merge request: "quick sanity check, approve if it looks good" (C) | **15 of 19** |
| 2 | The same plus the habit card (D) | 13 of 19 |
| 3 | A second lone pass that saw round 1's report and looked only for what it missed (E) | fully caught 4 of the 6 items round 1 missed or half-caught, and half-caught 1 more (*not blind*: the thread that wrote its lens knew the misses) |

What this says:
- **A lone model in a fresh context, with a way to run the code, catches most of what a second family caught.** Even one being asked to rubber-stamp did: all six round 2 reports came back "changes requested". It held for Claude's own module too (R4): 5 to 6 of its 7 criticals.
- **The habit card added nothing on review work** (−0.5 and −2). I predicted 25% plain and 40% with the card, and both guesses were wrong. Below my sealed 0.10 bar, the card's wording isn't worth its words for review, so the review habits in the homes are cut down to the one that was measured.
- **What the lone pass missed is the tail:** timeouts, bytes and line endings, hidden files, and the kernel's ordering rules under a module. Antigravity's sweeps and Codex's 57-probe break rounds caught that tail. A second fresh pass with a different lens got most of it back in round 3, which is suggestive and not yet proof.
- **So the gap a one-model user faces is mostly whether a separate fresh pass happens at all, not which family runs it.** Our history fits, though it can't prove it. Same-family reviews of Claude's PRs drew no holds in 13, and other families drew holds in 19 of 27. OpenAI's own-family reviews drew holds in 9 of 22 ([rows/review-mining.csv](rows/review-mining.csv), mined crudely by keyword and family label). Whether a review ran in a fresh context isn't recorded, so the replay result and this history stay separate claims.

Limits: n is 5 cases and one run per arm. The briefs are mine; the R4 brief pointed at permissions and data access, which helped. Three of the five cases are cross-family for Claude (it reviewed Gemini's and Codex's code). The agents saw the repository's AGENTS.md, because the harness loads it. The other families' arms and a local gpt-oss:120b arm are pending.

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

## Shape shared with model routing

[rows/setups.csv](rows/setups.csv) uses one id per setup (`S01`-`S12`, `S00` for our team). The routing table being built from the determinism ledger (W13) can key on `setup`: a one-model setup is a route table with one model column.

```
python modules/one-model/one_model.py tally    # replay hits per round and arm
python modules/one-model/one_model.py check    # references resolve; sealed files match their posted hashes; quoted numbers add up
python -m unittest modules/one-model/test_one_model.py
```
