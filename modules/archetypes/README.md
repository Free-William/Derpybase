# Archetypes

Also called **the voices in Derpy's head** (Will, 2026-12-30).

**Locked 2026-12-29: six archetypes** — Ember, Skye, Bramble, Wick, Rivet and Patch (`rows/lock.csv`). Chorus folded into Ember plus the no-delete rule; its pool is kept as a saved fork. Major tasks run as a phased chain with no deletions (P72, below).

**What they are.** An archetype is a character any one model can wear, carried by its own self pool. It is not a model and not a team of models. The pool holds a small card, rubrics, relationships, memories, observed voice and a record of what its lens caught. It grows over time and keeps its continuity whichever model loads it. The homes are recast as archetypes. Seven were tried (Ember, Patch, Rivet, Bramble, Skye, Wick and Chorus), and six are locked: Chorus, from the Green, folded into Ember plus the no-delete rule, and the Green stays the square where they meet.

**Why they exist.** There are three reasons, and each is an axis in [`rows/axes.csv`](rows/axes.csv) with how it's measured and its bar:

1. **Avatar likeness.** People already know how to work with a bard, a guardian or a scholar. A familiar character is easy to pick, predict and trust.
2. **Role likeness.** Teams staff work by role (product owner, data architect, QA, researcher, designer, analyst, facilitator). An archetype that lines up with a role is useful on real work.
3. **Useful friction.** Off its own field, an archetype still gives a usefully different answer. Jokers (Bramble, Skye, Chorus) widen the options before a choice. Validators (Ember, Patch, Rivet, Wick) check a draft before it's done.

**Why not models.** Earlier rows bound communities to models: rosters (PR 79) and a speaker model per community (PR 183). That was misguided (Will, 2026-12-29). Models change while a pool persists, and binding left people without a big box with less. The host is now metadata on each pool row ([`rows/pool.csv`](rows/pool.csv)). The old bindings are kept as data, recorded as `fork:archetype-identity/model-bound`.

## Rows

| File | Holds |
|---|---|
| `rows/archetypes.csv` | Each archetype's home, question, human archetype and its basis, role, lens, joker or validator, off-field move, blind spot, one refusal |
| `rows/axes.csv` | The two axes plus friction: question, why, how measured, bar |
| `rows/pool.csv` | What a self pool holds and each part's continuity rule |
| `rows/tiers.csv` | How much of a pool to load: S0 card (4 KB) to S3 whole pool (10 MB) |
| `rows/uses.csv` | Wear, cast, joker, validator, panel, each tied to an axis |
| `rows/catches.csv` | Each friction catch with its trial receipt and host |
| `rows/lock.csv` | The 2026-12-29 lock: six locked, Chorus folded, version 1 |
| `rows/folds.csv` | Where folded archetypes went and why |
| `rows/arms.csv`, `rows/similarity.csv`, `rows/sets.csv`, `rows/duo-protocol.csv` | The trial arms (duos, triples, phased), similarity from rows, the sets and the chain protocol |
| `rows/reset.csv` | What the lock-down (soft reset) keeps, freezes and opens |
| `rows/idle.csv` | Idle-time task kinds, each with in-field, joker and validator archetypes and how it is scored |
| `rows/carnival.csv` | BC-A1..A5: the idle rotation designed into the Brain Carnival (for its redesign from about 2027-01-11) |
| `rows/checks.csv` | A1-A7: distinct lenses, roles and human archetypes, no host names, both friction kinds, nesting tiers |

`python archetypes.py check` runs the checks. `python archetypes.py card rivet` prints the S0 card any model loads. The code only reads the rows.

## Friction trial 1 (observed, contaminated, one run)

The setup was one model, eight fresh agents and one PR with eight planted issues sealed before any run ([`trials/friction-1`](trials/friction-1/RESULT.md)). The default reviewer caught 4 of the 8. The seven archetype cards together caught all four it missed: a removed report nobody was told about, a column that silently changed meaning, a hover-only button, and the rival reading of the need (that one came only from Bramble). Every archetype added at least one. Off-field archetypes (Ember, Chorus 6/8) did as well as on-field ones (Rivet 5.5, Wick 4). The trial has limits: the same author wrote the planted issues and the cards, there was a four-point cap, and the scoring was not blind. Trial 2 needs planted issues from another family.

## The lock-down

Will (12-29) locked six as the soft reset: starting attributes, behaviours and focuses are version 1 in `rows/archetypes.csv` and `rows/lock.csv`, the same on any machine. What carries over is in `rows/reset.csv`; folds are in `rows/folds.csv`. Changes after this are new lock versions with a reason.

## The phased flow (P72)

For a major task, one model wears the archetypes in turn: Ember frames, Bramble and Skye widen, Wick, Rivet and Patch narrow, and Bramble returns last. No turn deletes; dropped points become saved options with when they'd win. `python archetypes.py chain --annotate ember bramble skye wick rivet patch bramble TASKFILE` builds the packet. Pilots (`trials/`): this chain kept 8 of 8 planted issues on a PR where the best pairs kept 7, the best single 6 and a plain reviewer 4; without the no-delete rule a middle catch was edited out. One run per arm on one PR, so the box sample on a harder task decides how far it holds.

## Next forks

- Make an archetype a context package (detector, references, samples) from `modules/contexts` (PR 140) that also carries a self.
- Friction trial 2: another family plants the issues and judges blind, with no cap, on a non-code artifact (a plan or a dashboard).
- Placement trial for both axes: blind judges name the archetype by personality and then by craft from S0 cards on one model (redo of T1 without model variety).

## Idle rotation and the Brain Carnival

Will (12-29): the team tries a range of tasks in idle time, and this rotation is built into the Brain Carnival's design. [`rows/idle.csv`](rows/idle.csv) lists eight task kinds. Each one names in-field archetypes, jokers and validators, plus how it is scored blind. [`rows/carnival.csv`](rows/carnival.csv) holds the carnival design rows (BC-A1..A5) for its redesign from about 2027-01-11. Every run appends to the archetype's pool.
