# Carry

**Every point where a thought has to become something else, made visible and scored.**

Programming languages, specs, SQL, prompts, briefs and our own rows are all attempts at one job: get a concept out of one head and rebuild it as context somewhere else (a compiler, a database, a model or a person). Carry treats each of those points as a *seam*, like a stage in a Tableau pipeline (what went in, what came out, the check), and adds the two things a pipeline stage never had:

1. **The form is a choice we test.** The same thought can be sent as the sender's raw words, a tight spec, a territory map, rows, examples, a pair of variants or a round trip. Each suits some *shapes* of thought better than others.
2. **Landing is scored both ways.** A fresh receiver says the thought back blind. *Loss* is what didn't land, against a key sealed before anyone answered. *Gain* is what came back that was never sent, which only counts once the sender says "yes, that's what I meant".

## Rows

| File | What it holds |
|---|---|
| `rows/shapes.csv` | point, cloud, tree, territory, collection: what each is and what the receiver must do with it |
| `rows/forms.csv` | the ways of sending, what each suits and what it costs |
| `rows/receivers.csv` | engine, small model, frontier model, person, next session: what each needs and whether it meanders |
| `rows/seams.csv` | the 22 "this into that" points we already have, the form each uses today, its check and its gap |
| `rows/trials.csv` | one row per trial, with when the key was sealed and the bias |
| `rows/checks.csv` | C1-C4 |
| `trials/<id>/` | `key.csv` + `key.sha256`, the forms sent, `ask.md`, verbatim replies, `landed.csv`, `gains.csv`, `modes.csv` |

`python modules/carry/carry.py check` runs C1-C4. `python modules/carry/carry.py build` writes [views/CARRY.md](views/CARRY.md).

## First trial (t1, 2026-12-15)

Will's three messages about delivering "what's in my head into someone else's brain" went to fresh Sonnet and Haiku receivers (no tools, no context) in three forms.

| Form | Words | Landed (Sonnet / Haiku) | Mode it put the receiver in |
|---|---|---|---|
| raw words | 387 | 100% / 92% | explorer |
| territory map | 344 | 88% / 96% | explorer |
| tight spec | 146 | 44% / 44% | builder |

What the spec lost was the heart of it: the AI's value is meandering, the journey should become self-directed, programming languages are the same kind of attempt, and "Thoughts?" asks for exploration. Both spec receivers asked "is the deliverable a spec, a tool or a process?" **The form didn't just drop content; it switched the receiver into a different mode.**

Bias, said plainly: one Opus session drew the key and the map, so the map was written knowing the key. Receivers were all Claude. A cross-family grader and receivers from other families are the next step.

Chosen as a decision fork (`fork:carry-form`): send the person's raw words cited, with a map beside them, and never a spec alone for a cloud or a territory.

## Status

Proposed. First pass, one trial. The seam inventory was drawn from project memory and the repository by one session and isn't checked by a second.
