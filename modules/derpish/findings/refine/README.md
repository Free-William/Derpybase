# Refine a loose idea into compiled Derpish

Will, 2026-12-23: "Are we able to have a code concept that isn't overly precise and refine it?" Then, on
organization: "the whole code base should be in Derpish, but some of it may be never run as we have better compiled
code... if a new language comes along we can use that Derpish to compile new code as well." And: "I may want something
done but not care about the specific way. Which way would be a decision and we may want to come back and change or
review that decision later in the process."

This fork (`fork:tongue-refine`, `fork:tongue-open-ways`) is one flow that keeps a rough idea as rows and tightens it,
one recorded move at a time, until it compiles. The moves are rows; `refine.py` only applies them.

## How a sketch climbs

A sketch is a folder in `sketches/`: `sketch.csv` (the idea as it came, a line per thought), `about.csv` (the scope
it lands at, its name, how many rows it runs on, whether the data sits in a database), `answers.csv` (what a person
or model said when the rules ran out), `choices.csv` (steps left open: several ways, any would do), `picks.csv`
(which way, by whom, why; a later round is a repick) and `samples.csv` (inputs used as witnesses).

| stage | what has to be true | moves (rows/moves.csv) |
|---|---|---|
| loose | the idea is written down | |
| pieces | lines cut where punctuation falls (rows/splits.csv) | split |
| read | each piece is one High word, one loop shape (rows/loops.csv) or a hand-over | meet, loop shape, settle, ask which, hold gap |
| plain | High words opened into core steps | open |
| bound | every name is a step, input, program in reach, field, or a program the sketch defines | strip, name a step, make an input, use a program, define, field, weigh, pick, repick |
| tight | unused steps dropped, same steps merged, twins of existing programs found | drop unused, merge same, already have, raise, land |
| built | every form in rows/forms.csv built or refused with a reason; each built form witnessed against the interpreter | build, agree |
| chosen | rows/choose.csv picks the form that runs | choose |

Every move writes a trail row (stage, move, saw, made, by, deterministic). With the same rows and answers the trail
is the same byte for byte (its digest is printed). When a move needs someone, the climb stops at that stage with
the questions as `unsure as: readings` rows; adding the answer and running again climbs on.

## What the three asks became

- **Organization.** New programs land at the sketch's scope; names resolve through the scope chain first (reuse
  before new), an unknown test is asked once and its answer becomes a program row, and a sketch that equals a
  program we already have says so instead of growing a twin. The output is Derpish rows in `programs.csv`/`steps.csv`
  shape: the source. Compiled forms are built from it, and `build.csv` says which one runs. A new language is a row
  in `rows/forms.csv` plus its templates in `../../rows/targets.csv`.
- **Looping.** Loose loop phrasings are rows (`rows/loops.csv`): "for each store, ..." becomes group + each pile with
  the inner piece refined as its own program; "go through", "keep only", "keep trying ... up to n times" map onto
  each, keep and up to n tries. "repeat ... until" is not in the frozen core, so it stays held with the post-freeze
  word it needs.
- **Optimization.** On the rows: drop unused, merge same, raise to High for the short reading. Below the rows:
  `rows/choose.csv` picks interpreter, compiled Python or SQL by size and place (the crossover from findings/choose),
  and only a form that agreed with the interpreter on the samples can be picked.
- **Open ways (initial flexibility).** Every way in `choices.csv` is refined and built on the same samples
  (`weigh`). By `rows/picks.csv`: a person's pick wins; ways that agree on every sample are picked by rule (fewest
  steps) and stay swappable; ways that disagree change the meaning, so the climb stops and asks. The pick is written
  as decision-fork rows (`out/<run>/forks.csv`, modules/forks shape) with every way's result, the built code's
  header points to that decision, and a later round's pick is logged as a repick and rebuilds everything after it.

## Runs (out/)

| run | stops at | what it shows |
|---|---|---|
| late-orders, round 1 | plain | 'late' is unknown: one open question, no guess |
| late-orders | chosen | the answer becomes program `late`; Python and SQL agree; 500 rows, so the interpreter runs |
| late-by-store | chosen | loop shape; two ways of 'late' agree on the samples, picked by rule; SQL refused (`each pile` has no SQL template); 25,000 rows, so compiled Python runs |
| slow-shipping, round 1 | bound | two ways of 'late' disagree (3 vs 2 late): the climb asks |
| slow-shipping, round 2 | chosen | person picks "past its promise": answer 2 |
| slow-shipping, round 3 | chosen | person repicks "more than 3 days": answer 3, rows and SQL rebuilt, the fork row keeps both picks |
| restock-until | read | "repeat ... until" held as a post-freeze gap |

`out/page.html` shows every run two ways: **Ladder** (stages as a staircase, moves as cards) and **Tape** (one strip,
moves as ticks; hover for what each saw and made). Sound is off by default and remembered; reduced motion is honoured.

## Honest limits

- Agreeing on the samples is not agreeing always: "more than 3 days" and "at least 4 days" agree on whole days and
  differ on 3.5. The fork row records the evidence; better samples (algorithm busters) are the fix, not a caveat.
- `read` only knows the High phrasings and loop rows we have; a loose line outside them is a question. A model
  answering "which do you mean?" is where models stay in the loop, and their answers are kept as rows.
- `define` answers are written in a compact step form (`name = word: a | b`); a model writing Derpish rows would
  fill the same slot.
- SQL coverage is the compiler's: list words without SQL templates are refused by name, which is a to-do list.

Run: `python3 refine.py <sketch> [--round N] [--write]`, `python3 page.py`, `python3 test_refine.py` (32 checks).
