# A brief-led tree: make me a synth (Brain Carnival's lead demo)

Most terrain trees start from a build that already happened and look a few asks ahead. This one starts from a
person's brief and lets the agents explore before anything is fixed, so a visitor can see the whole of the thinking:
which branches there were, which were and weren't walked, where each agent looked, what it tried and threw away, and
why. The brief is a row in `rows/briefs.csv`; everything that follows is rows in this module.

## The run, in five phases

1. **Brief.** The person says what they want in their own words: "use Studio to make me a synth like X and Y".
2. **Ask first.** Before building, the agent asks for a couple of examples (sounds or songs they love, one thing they
   hate in synths) and offers a few ideas of its own. Each question and answer is a `looks` row (kind `ask`). When the
   person is away, a persona from `rows/personas.csv` answers and the row says so.
3. **Mockups.** At least two clearly different mockups, built with Studio and Groovy's rows (gate: `apply.js`), each
   a `looks` row (kind `mockup`, kept yes/no, why). The person, or the persona, picks or mixes.
4. **Terrain.** Name the likely next asks a few levels ahead with p and a forecast, seal them (`terrain.py seal`),
   then walk the likely ones and the rich-looking ones with fresh agents. Every walk logs `looks` rows as it goes:
   `read` (a file or doc), `search` (a query), `listen` (a render it heard), `try` (a change sent to the gate),
   `reject` (a change it threw away or the gate refused), each with `kept`, a short `why`, a `bubble` (the stated reason for the decision as a short plain-English caption anyone gets at a glance, drawn as a thought bubble over the tree), the `voice` (the archetype it wore, or blank when plain) and the `tokens` that step spent, so the trees, the agents, when each voice was used and what it cost can all be drawn.
5. **Compare.** The same brief is run twice: once with the trees and the voices in Derpy's head (the archetypes) and
   once plain. Both synths are judged blind by another family; a voice is credited by name where its run won.

`terrain.py build` checks it: T6 flags a walk of a brief-led tree with no `looks` rows, T7 refuses a look that hangs
off no node. Studio draws it all as the Brain Carnival layer (`data/examples/inside`: bc-tree, bc-finds).

## Bring your own model

Anyone can walk a branch with their own AI, or a small one such as Qwen: give it the run folder's ASK.md and this
page. What it writes comes back through the same gate and lands in the same tree, credited to it.

## Plain words, tested

Every bubble and every sound description has to land with a person who has never seen the rows.

- `rows/calls.csv` holds the call made on each branch (walked, tabled, dropped), its reason, what was preferred
  instead, what would bring it back, and the bubble. Rows written as the call is made are `recorded`; rows worked out
  afterwards from the record (`calls.py`) are `reconstructed`, with the evidence named.
- `rows/sound-words.csv` turns studio settings into what you'd hear ("cutoff low: dark, muffled, as if behind a
  door"), so a bubble says "a slow, dark pad that breathes" rather than numbers. It is built from Groovy's control rows.
- `rows/words-tests.csv` is the scoreboard: a reader (a fresh model of a given size, or a person) reads only the text
  and says back what was decided and why, or what the sound is like; the verdict and any word they didn't know are
  kept. The same subjects are written by small and large models at growing context lengths (one branch, a tree, a
  long project), so where a small model is enough and where a bigger one is needed is measured, not assumed.

## Journeys as rows

`rows/uses.csv` names ways people might use the Brain Carnival, sized big or small on the data side, plus real tasks
from the record; `rows/journeys.csv` holds each one as a tree of steps (ask, frame, branch, find, answer) with the call,
the reason, the bubble and the voice. Studio draws them as `bc-journeys`. First conversion (2026-12-30): labelled by id
the trees were unreadable, so the table carries each step's parent bubble (`after_said`) and the view draws bubble to
bubble; sized by rows of data, a 20-million-row journey dwarfed a 120-row one, so the default view sizes by steps and
data size stays a column to filter or colour by.
