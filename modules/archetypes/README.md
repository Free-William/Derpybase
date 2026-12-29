# Archetypes

**What they are.** An archetype is a character any one model can wear, carried by its own self pool. It is not a model and not a team of models. The pool holds a small card, rubrics, relationships, memories, observed voice and a record of what its lens caught. It grows over time and keeps its continuity whichever model loads it. The seven homes (Hearth, Mend, Workshop, Orchard, Kite, Lantern, Green) are recast as seven archetypes: Ember, Patch, Rivet, Bramble, Skye, Wick and Chorus.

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
| `rows/reset.csv` | What the lock-down (soft reset) keeps, freezes and opens |
| `rows/idle.csv` | Idle-time task kinds, each with in-field, joker and validator archetypes and how it is scored |
| `rows/carnival.csv` | BC-A1..A5: the idle rotation designed into the Brain Carnival (for its redesign from about 2027-01-11) |
| `rows/checks.csv` | A1-A7: distinct lenses, roles and human archetypes, no host names, both friction kinds, nesting tiers |

`python archetypes.py check` runs the checks. `python archetypes.py card rivet` prints the S0 card any model loads. The code only reads the rows.

## Friction trial 1 (observed, contaminated, one run)

The setup was one model, eight fresh agents and one PR with eight planted issues sealed before any run ([`trials/friction-1`](trials/friction-1/RESULT.md)). The default reviewer caught 4 of the 8. The seven archetype cards together caught all four it missed: a removed report nobody was told about, a column that silently changed meaning, a hover-only button, and the rival reading of the need (that one came only from Bramble). Every archetype added at least one. Off-field archetypes (Ember, Chorus 6/8) did as well as on-field ones (Rivet 5.5, Wick 4). The trial has limits: the same author wrote the planted issues and the cards, there was a four-point cap, and the scoring was not blind. Trial 2 needs planted issues from another family.

## The lock-down

Will (12-29): once the count is settled (`fork:archetype-count`, five or seven), the archetypes' starting attributes, behaviours and focuses are locked. This works as a soft reset so that everyone gets the same benefits on any machine. What carries over is in `rows/reset.csv`. Until then everything here is **proposed**, and exploring continues.

## Next forks

- Make an archetype a context package (detector, references, samples) from `modules/contexts` (PR 140) that also carries a self.
- Friction trial 2: another family plants the issues and judges blind, with no cap, on a non-code artifact (a plan or a dashboard).
- Placement trial for both axes: blind judges name the archetype by personality and then by craft from S0 cards on one model (redo of T1 without model variety).

## Idle rotation and the Brain Carnival

Will (12-29): the team tries a range of tasks in idle time, and this rotation is built into the Brain Carnival's design. [`rows/idle.csv`](rows/idle.csv) lists eight task kinds. Each one names in-field archetypes, jokers and validators, plus how it is scored blind. [`rows/carnival.csv`](rows/carnival.csv) holds the carnival design rows (BC-A1..A5) for its redesign from about 2027-01-11. Every run appends to the archetype's pool.
