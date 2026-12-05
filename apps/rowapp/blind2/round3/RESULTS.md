# Blind blends, round 3: does the wording of "use DERPYBase" matter?

**4 December 2026.** Twelve blind builds. Each got a normal prompt, DERPYBase in its folder, and one sentence telling it how to use DERPYBase: four wordings, from "exclusively" down to "it's there if useful". The targets, checks, builder models and scorer models are the same as [round 2](../RESULTS.md). The protocol and briefs were [pushed before any build](SCORING.md) (commit `af7dd41`). The four wordings are in that file word for word. No builder was told the four guarantees.

## The short answer

- **A firm wording works, and "prefer" is enough.** Builders told "exclusively" or "prefer it" all built on DERPYBase. They enforced about **three times the domain rules** of round 2's plain prompts (3.0 and 3.2 of 6, against 1.0). That's about what round 2's full blend scored when this round's scorers re-scored it (2.7).
- **A light mention depends on the model.** With "DERPYBase is available if it's useful", Opus built on it anyway, while Sonnet and Haiku read it and wrote their own app. Both said why in their notes: DERPYBase "needs a CSV pack and a build step, which was too much for a one-page app", and "doesn't fit CRM CRUD". The friction of the build step is what they weighed.
- **Without being told the guarantees, builds on DERPYBase got 3 of 4, not 4.** Every one missed the same thing. The engine holds two sources disagreeing only *inside one batch*, so a later batch from another source overwrites the value (G1). In round 2 every blend builder fixed this, but only because the brief spelled out G1. No round 3 builder changed the engine at all. **So that fix belongs in the engine itself.** It was already top of the engine's to-do list, and this round shows why.

## Scores

D = the domain checks (of 6), G = the guarantee checks (of 4), the same checks as round 2. The anchor is round 2's blend for that target, re-scored unlabelled among the new builds. It shows how far this round's scorers differ from round 2's.

| Target (builder / scorer) | exclusive | prefer | appropriate | light | Anchor: round 2 blend, re-scored (round 2 score) |
|---|---|---|---|---|---|
| Service desk (Sonnet / Opus) | 4 / 3 | **4.5 / 3** | 3 / 3 | 1.5 / 0 | 4.5 / 4 (4 / 3.5) |
| CRM (Haiku / Sonnet) | **1.5 / 3** | 1 / 3 | 0 / 3 | 1 / 0.5 | 0.5 / 4 (1.5 / 4) |
| GRC (Opus / Sonnet) | 3.5 / 2.5 | **4 / 3** | **4 / 3** | 3 / 3 | 3 / 4 (4.5 / 4) |
| **Average** | 3.0 / 2.8 | **3.2 / 3.0** | 2.3 / 3.0 | 1.8 / 1.2 | 2.7 / 4.0 (3.3 / 3.8) |

For comparison, round 2's other arms on these three targets averaged 1.0 / 0.5 for the plain prompt, and 0 / 4 for told (the guarantees as requirements, no engine).

**How much to trust a difference.** The anchor moved by up to 1.5 domain points between scorers. The GRC scorer marked a check down to ½ wherever an edit form could undo a guarded field after the fact; without that, the GRC anchor comes back to 4.5. So treat differences under about a point as noise. The gap between plain and any firm wording is several points. The gaps between exclusive, prefer and appropriate are not significant.

## Did they actually use it?

We measured this from the code. "Rule rows" counts the lines of `rules.csv`. "Screens" counts non-blank lines of app code, with the engine, pack, tests and sample-data generators left out. No build changed the engine.

| Build | Used DERPYBase | Rule rows | Pack CSV lines | Screens |
|---|---|---|---|---|
| Service desk, exclusive | yes | 65 | 170 | 298 |
| Service desk, prefer | yes | 75 | 201 | 346 |
| Service desk, appropriate | yes | 32 | 103 | 310 |
| Service desk, light | **no** | | | 133 |
| CRM, exclusive | yes | 47 | 117 | 349 |
| CRM, prefer | yes | 32 | 93 | 314 |
| CRM, appropriate | **partly**: the kernel's gate for types and lists, with the business rules in its own Python | | | 651 |
| CRM, light | **no** | | | 492 |
| GRC, exclusive | yes | 61 | 162 | 299 |
| GRC, prefer | yes | 76 | 179 | 410 |
| GRC, appropriate | yes | 55 | 147 | 349 |
| GRC, light | yes | 60 | 146 | 368 |

Adoption by wording: exclusive 3 of 3, prefer 3 of 3, appropriate 2½ of 3, light 1 of 3.

## What this means

- **For anyone telling an AI to use DERPYBase:** "prefer DERPYBase over writing your own data and rules layer" gets the full effect. It did as well as "exclusively", and left builders free to work around a limit. Two of them did, and listed where in their notes.
- **For the product:** the light-mention builds that skipped DERPYBase weren't put off by its ideas. They were put off by the CSV-pack-and-build step for a one-page app. If DERPYBase is to be the easy choice when nobody insists on it, that step needs to be cheaper: one file, or an in-page store with no build.
- **For the engine:** hold a later batch from another source that disagrees with a stored value (cross-batch G1), and pair a sign-off with "changed since" (G4). Then the guarantees no longer depend on the builder being told them.
- **What's unchanged from round 2:** the rules live in rows on every path, and the plain builds still enforce little. Haiku's CRM builds stay weak on domain rules under every wording, because none of them built quotes, permissions or duplicate checks.

## Limits

- **Every builder and scorer is Claude.** The round 2 Habitat ask (post 500) for Codex and Argon still stands.
- **There is one build per wording per target,** and the scorer spread measured by the anchor is about as large as the gaps between wordings.
- **Every folder had a `derpybase/` beside the app,** so the scorers knew DERPYBase was involved. They weren't told which wording any build had.
- **Builders stopped early again,** in 4 to 15 minutes of a 30 to 45 minute budget.

## Where everything is

- [`SCORING.md`](SCORING.md): the protocol, the four wordings and the predictions.
- [`briefs/`](briefs/): every brief, word for word, plus the script that made them.
- [`builds/`](builds/): all twelve builds. Each runs with `node test.js`.
- [`scores/`](scores/): each scorer's tables with evidence, their probe scripts, and the key from V to Z.
