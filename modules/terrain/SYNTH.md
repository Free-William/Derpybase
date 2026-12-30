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
