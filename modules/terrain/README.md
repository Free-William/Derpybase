# Terrain: explore what a person might ask next, a few levels ahead

Will (2026-12-12): scripts that read like a real person ("now add this", "no, I mean...") gave Groovy sturdier results
than one big prompt. Separately: use the way a language model ranks likely next steps to walk a couple of steps down
several paths, where enhancements show up that were not visible at the first step. Combine the two, and use it not just
for clip scripts but for growing our tools and processes and finding our quirks before someone else does. "Explore the
terrain, don't just follow one path." Later the same day: lean into the odd jumps too (the bubbles ask in a music
mixer), the place where the weights get weird, and find out which of those silly ideas work.

## How it works (all rows)

| rows | a row is |
|---|---|
| `moves.csv` | a kind of human move: vague, add, correct, soften, undo, isolate, lost, why, compare, reuse, stretch, leap, with a prior and where we saw it |
| `personas.csv` | who is asking (newcomer, tinkerer, teacher) and which moves they lean on |
| `nodes.csv` | one possible next ask: parent, depth, persona, move, **p** (how likely a person asks it next), the ask in their words, and **expect**, our forecast of what the branch will turn up. Append-only |
| `seals.csv` | a hash over the first N nodes rows, made and committed before any of them is walked (the forecast only counts if it came first) |
| `walks.csv` | a node that was walked: who answered and under which seal |
| `finds.csv` | what a branch turned up: capability, quirk, failure, enhancement or none; **late** = no forecast above it saw it coming |
| `contexts.csv` | a world to cross with another (music, dashboard, newspaper, games, weather, classroom, nature, row apps) |
| `journeys.csv` | a product's road: the plain start, the full-featured ideal with best-of references, the estimated steps between, and ideas past the ideal |
| `gems.csv` | a crossing or leap idea judged: gem, maybe or nonsense, what it reuses, why |
| `checks.csv` | T1 at least two children wherever we stop to look ahead; T2 nothing walked before it was sealed; T3 every walk leaves a find; T4 finds hang off the tree; T5 sibling `p` over 1 |
| `move_grammar.csv` | 18 tactical human owner pivots across 6 move families (`concretize_ugly_data`, `raise_floor_invert`, `adversarial_break`, `cross_pollinate`, `collapse_human_friction`, `close_feedback_loop`), linked to `moves.csv` and `personas.csv`, with non-hedging `expect` forecasts, explicit `rationale_why`, and depth-2/3 transition edges |
| `state_signals.csv` | contextual cues from artifact, UX, schema, or process state that activate specific move families and tactical pivots |
| `persona_lenses.csv` | 5 owner perspective lenses (`empirical_skeptic`, `craft_bar_raiser`, `hostile_outsider`, `zero_help_newcomer`, `systems_weaver`) mapped to `personas.csv` |
| `anti_cliche.csv` | penalties against generic LLM filler ("increase unit test coverage to 95%", "add Redis caching") and hedging forecasts (`branch_reviews.csv`: "attempts to... might struggle") |
| `heldout_will_asks.csv` | 17 chronological held-out `(prior_state -> Will's actual next ask)` episodes (`WD01`..`WD17`) with automated 5-gram zero-leakage verification |
| `backtest_results.csv` | per-episode head-to-head backtest scores across Incumbent, Phase-A Blind Build, and Integrated Challenger |

`terrain.py` only seals, prepares a run folder (the parent's accepted steps plus an ASK.md for a fresh answerer),
checks and draws `views/terrain.html`. Each walk is a fresh agent that sees only the studio as the branch left it, and
answers through Groovy's own gate (`modules/groovy/loft/receipt/apply.js`): rows only, refusals kept.

The loop: name several next asks with p and a sealed forecast → walk the likely ones and the rich-looking ones → read
what came back and react as the person would (that reaction is the next level) → mark what was late.

## First tree: Groovy after "make it a song" (2026-12-12)

Trunk: the talk run's asks 1-4. Level 1: eight asks named (p 0.04 to 0.20), three walked (hear just the bass and kick,
a drop, two versions of the start). Level 2: seven named after reading the answers, six walked. Level 3: four named, two
walked. 11 walks by fresh Sonnet answerers, every one accepted on the first try. **28 finds, 17 late.**

What only showed up by going deeper or wider:

- **An audition layer is missing.** "Hear just", "for a sec" and "let me hear the busy one" (three different branches)
  all became lasting edits to the song; one put four bars on the end that a person then had to correct. No single branch
  says it; the terrain does.
- **Versions as one switch.** Two branches built busy and sparse patterns; flipping means editing every clip.
- **A section-event row.** One musical cut took 16 automation rows; a "cut these strips from bar to bar" row would keep
  the intent in one row.
- **Sampler defaults.** A whoosh from nothing worked first try, but needed 31 dial rows.
- **Our own gate was half deaf.** It listened to bar 1 only, so 4 of 9 answers could not hear their change and 2 got a
  false SILENT. **Folded in:** `apply.js` now renders every bar and names the loudest and the silent ones.
- **The blind note alone does not hold.** 2 of 11 answerers tried to open an earlier step before the sandbox stopped them.
- **Dogfooding.** Marking a node walked by editing its row broke the seals over it; nodes are append-only now and walks
  are their own rows (the reseal note in `seals.csv` says so).

Forecasts that held: the solo-is-permanent quirk, no versions concept, the drop working first try, one-correction cost.
Forecasts that missed: the spread-out undo (six solos) worked fine; the "echo" answer noticed the master cut problem.

## Second tree: Studio's starter dashboard (2026-12-12)

The answerer is a person's hands: it sees only the screen (`drivers/studio.js` writes look.json and a screenshot) and
acts by writing a list of clicks and keys, never Studio's code. 21 asks named, 11 walked, 3 levels.

- **Getting the dashboard off the screen is the biggest gap.** A slide for the board, print, a class story one chart at
  a time and one chart big on a projector were four branches; all four dead-ended. Tableau and Power BI export to PDF,
  PowerPoint and image, so this is under the parity floor. One Present mode plus export answers all four (handed to its
  own thread).
- Ctrl K finds fields, tabs and charts but no actions (export, present, replay), across three branches.
- A new ask-box tile lands below the fold after a 10 to 15 second build; an edit on Build is not pinned back.
- Click-to-highlight exists but nobody found it when they wanted "this one against the rest".
- The slicer suspicion was our driver's miss (the page's listbox is right); the driver now lists option rows.

## Crossings (Will: "have fun with context boundaries")

`cross` pairs two contexts that rarely meet; `leap` is a sideways jump. Seven judged in `gems.csv`, four gems:
a voice per series when a chart plays as sound (dashboard x music), a front-page form with a headline per tile
(dashboard x newspaper), a watched number in the Tasks quest tracker (dashboard x games), and Studio's cross-filter rule
in Groovy's panels (music x cross-filter). A haiku answerer declined to write a no-op step rather than fake progress.

## Other writers: the bounties (2026-12-12 evening)

The box agents took both bounties blind. Their 24 branches are in `nodes.csv` as written, credited in `by`, sealed
before any walk; `branch_reviews.csv` judges each one; `gem_scores.csv` holds Codex's and Antigravity's scores.

- **Antigravity (5 branches): the sharpest.** All fresh. Its forecast for "put the new chart up top" named the
  below-the-fold problem before it read any finds, and a walk confirmed no tile can be moved (under the parity floor).
  Its "spike to follow-up ticket" crossing came twice, once in each bounty.
- **qwen2.5:3b, trimmed by Codex (7 Studio branches): small and real.** Board-readable titles, a newsletter caption
  that warns against inferring a trend, and a grayscale print check none of us had asked.
- **granite3.3:8b alone (4): the weakest.** One repeats its parent's ask, one is generic, and its forecasts hedge
  ("the tool attempts... might struggle"); one assumed an export that does not exist. Trimmed by Codex (4 Groovy
  branches), the same model's asks read plain and honest.
- **phi4:14b (4):** one near-duplicate of a walked sibling, generic forecasts, but its leap (a thunderstorm drop) was
  built from rows on the first try.
- **Blind p:** writers who can't see siblings over-assign p (two parents add to 1.01 and 1.09); T5 flags it.
- **Gem scores agree:** both scorers say start with the watched number, and both add a risk we missed (a pinned number
  must keep its measure's identity and say whether it follows the slicers).

Pattern: a small local model writes useful asks when a stronger model trims them; alone it hedges and repeats. That is
a cheap pipeline: local models name many branches, one stronger pass trims, Claude seals and walks.

## Next

- Walk each journey to its ideal and two steps past it (Will: the steps from plain to ideal are about as many as the
  plain version took, and the ideas past the ideal are where the gems are).
- Bounties B-T1 (name branches, local models welcome) and B-T2 (score the gems) are requested in the team folder.
- Studio interfaces (the status dashboard first), same loop, through Studio's own gates.
- Blind personas and branches from ChatGPT and Gemini (feed, don't block); score forecasts like the futures kit.
- The four-way comparison: one prompt, a fixed human script, lookahead only, and the combined tree, on one target.

## Row-Driven Human Next-Ask Predictor & U9 Negative-Space Detector (Challenge C07)

To grow tools, UX, and processes (not just static product scripts), `predict.py` adds a pure-stdlib, row-driven 3-level tree expander and probability-calibrated ranker (`sum(p) <= 1.0`, `T5`-clean):

```bash
python modules/terrain/terrain.py predict "Studio shelf matches Tableau baseline parity on clean sample demo data." --depth 3 --html modules/terrain/views/predict.html
python modules/terrain/terrain.py predict "Next Studio dashboard walk" --tree studio --depth 2
python modules/terrain/terrain.py backtest
```

- **U9 Negative-Space / Blind-Spot Detector:** Linear predictors repeat recent momentum (e.g., predicting a 6th feature turn after 5 feature turns). `compute_negative_space()` inspects either recent `--history` turns or the walked branches of an existing `--tree` (`nodes.csv` + `walks.csv`), measures streak absence (`turns_since_seen`) and equilibrium share deficit, dampens over-saturated ruts, and boosts neglected move families (such as `adversarial_break` or `concretize_ugly_data`).
- **Gamer Check (`views/predict.html`):** Interactive tree explorer checked against *Into the Breach* (telegraphed move probabilities and explicit causal `Forecast` + `Why`), *Slay the Spire* (3-hop route preview and blind-spot warning tags), and *Civilization VI* (clear parent-to-child dashed flow lines, keyboard focus rings, high contrast, and `prefers-reduced-motion`).
