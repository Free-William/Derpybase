# Triples pilot 1: three arms on the friction-1 PR

**Setup.** This uses the same PR and sealed list as friction-1 and duos-1. Each chain is one Sonnet agent playing each card in turn. Packets come from `archetypes.py chain A B C TASKFILE`, and the arms come from `rows/arms.csv` and `archetypes.py arms SET`.

| Arm | Chain | Planted (of 8) | Rival need (F7) |
|---|---|---|---|
| similar-triple (the set's most similar) | rivet → patch → wick | 7 | never raised |
| different-triple (primary + 2 least similar) | bramble → rivet → wick | 7 | raised by Bramble, dropped by the final |
| duo-plus-hearth | rivet → bramble → ember | 7 | raised by Bramble ("recurring filtered list"), dropped by Ember |

**Observed.**
- Triples score the same as duos (7). On this PR, more voices add nothing past two.
- The joker's idea again survived only when the joker wrote the final. This is now four out of four chains, across duos-1 and triples-1.
- The similar triple of three validators found one unique valid extra: `org_id` is never supplied to the route, so the tested code may not be this code. Its Final also listed the most tests.

**Similarity from rows (out/similarity-*.csv).** Word overlap between the cards is low (0.02-0.04), so stance (joker vs validator) dominates. The seven split into two camps: validators (Rivet, Patch, Wick, Ember) and jokers (Bramble, Skye, Chorus). "Most similar" therefore means "same stance". To separate archetypes within a camp, the similarity rows need richer features, such as the pool's catches. That is a fork for after the box matrix.

**Limits.** Same as duos-1: the task is at its ceiling, the author is contaminated, there was one run and the scoring wasn't blind. The arm comparison needs the box matrix's harder tasks.
