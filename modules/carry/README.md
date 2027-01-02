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
| `rows/elements.csv` | the kinds of conversational element (claim, focus, correction, sayback, branch, dead-end, gain-offer, pick...) and how each moves the journey |
| `rows/packet_fields.csv` | the fields of a thought packet: question, pull, confidence, open branches, dead ends, taste, unsure, trail |
| `conversations/<id>/elements.csv` | a conversation broken into elements, each naming the one it answers |
| `packets/<id>.csv` | a thought packet built from a trail |
| `rows/trials.csv` | one row per trial, with when the key was sealed and the bias |
| `rows/checks.csv` | C1-C5 (C5: every file a trial's seal names still matches) |
| `trials/<id>/` | `key.csv` + `key.sha256`, the forms sent, `ask.md`, verbatim replies, `landed.csv`, `gains.csv`, `modes.csv` |

`python modules/carry/carry.py check` runs C1-C5 over every trial, t4's rubric included, and exits 1 on any problem. `python modules/carry/carry.py build` writes [views/CARRY.md](views/CARRY.md).

## First trial (t1, 2026-12-15)

Will's three messages about delivering "what's in my head into someone else's brain" went to fresh Sonnet and Haiku receivers (no tools, no context) in three forms.

| Form | Words | Landed (Sonnet / Haiku) | Mode it put the receiver in |
|---|---|---|---|
| raw words | 387 | 100% / 92% | explorer |
| territory map | 344 | 88% / 96% | explorer |
| tight spec | 146 | 44% / 44% | builder |

What the spec lost was the heart of it: the AI's value is meandering, the journey should become self-directed, programming languages are the same kind of attempt, and "Thoughts?" asks for exploration. Both spec receivers asked "is the deliverable a spec, a tool or a process?" **The form didn't just drop content; it switched the receiver into a different mode.**

Bias, said plainly: one Opus session drew the key and the map, so the map was written knowing the key. Other families have since regraded and received (below).

Chosen as a decision fork (`fork:carry-form`): send the person's raw words cited, with a map beside them, and never a spec alone for a cloud or a territory.


## Rounds two and three (t2, t3, same day)

Will picked **correction trails** and **thought packets** as the main ideas, and human conversations only **once broken into basic elements an AI can follow and branch off**. So today's conversation became 23 elements (`conversations/c1`), and a packet was built from them (`packets/p1.csv`).

**t2, retell the journey:** the element trail (572 words) landed as fully as the whole transcript (975 words): 100% and 94% vs 100%. The packet (199 words) landed 71% and **made up a journey that never happened**. A packet is a state, not a path; it needs its trail beside it.

**t3, predict Will's next turn** from the record cut just before it: every receiver got that he'd pick the correction trail. None predicted his condition on conversations. The transcript did best (55% vs 27-41%), probably because his own voice carries more than the labels do. One turn and three receivers is an anecdote, not a rate.

What t3 suggests: **the sender's corrections are the elements a receiver can't infer.** They are the most information-dense part of a conversation, which is why a correction trail is worth carrying. A trail that keeps the corrections lets the next receiver follow the same journey and branch off it instead of guessing.

## Other families' read (12-15 night)

Codex (BEAST) and Gemini (Antigravity) regraded t1-t3 blind against the sealed keys, gave the first grades on t4, and ran t1 as receivers themselves.

- **Graders agree with Claude on 101 of 114 items** (both families, 88.6%). Where they differ, Claude was mostly more generous on two-part items (K6, K10, K11, J4). Under Gemini's grades the spec gap widens: spec 37%, raw 88-96%.
- **The spec gap is not Claude-specific.** t1 as receivers, graded by another family:

| Receiver family | Raw | Map | Spec | Graded by |
|---|---|---|---|---|
| Claude (Sonnet / Haiku) | 100 / 92 | 88 / 96 | 44 / 44 | Claude; Codex and Gemini within a few points |
| OpenAI (Codex on BEAST) | 87 | 67 | 42 | Gemini |
| Google (Gemini Neon / Flash) | 83 / 87 | 88 / 87 | 42 / 42 | Claude |

- **t4 (continue and branch), first grades:** Gemini scored packet+trail Sonnet 90%, packet alone 80%, packet+trail Haiku 73%. Codex noted that both Sonnet walks recycled the listed branches but each added a useful experiment, and suggests scoring the novelty of the list and of the experiment separately next time (`trials/codex-beast-review.md`).

## Does uncertainty travel? (t5)

With Derpish's uncertainty rows (PR 362): a two-reading answer (14 or 19 people back after an ambulance, parting on 5 people) went to a fresh analyst who had to turn it into one slide line for a manager.

| Receiver | Answer alone | Answer + the `readings` row |
|---|---|---|
| Sonnet | 100% kept | 100% kept |
| Haiku | 27%: led with "14 people returned", no question | 100% kept |

The row's two lines (keep / lost when) made no difference to the stronger model and all the difference to the smaller one. One reply per cell, so an anecdote, but it points where the rows pay: **small and local models on the receiving end**, which is where Portable DERPYBase runs most of its work.

## A tree for small local models (t6)

A tree-shaped thought: two linked decision forks (chosen, saved with a revisit condition, ruled out, kept as data), then a new fact that meets the saved road's revisit condition. Sent as the fork rows (CSV), a plain indented tree, or the tree plus a packet. Local models ran on BEAST through Ollama (Codex), and Antigravity graded them blind, with Haiku replies shuffled in as calibration.

| Receiver | Fork rows | Plain tree | Tree + packet |
|---|---|---|---|
| Claude Haiku | 96% | 93% | 79% |
| phi4 14b | 54% | 82% | 75% |
| granite3.3 8b | 43% | 39% | 75% |
| qwen2.5 3b | 25% | 39% | 14% |

- **Raw fork rows are the worst form for small models.** The same tree written out in words lifted phi4 from 54% to 82%.
- **No local model fully acted on the revisit condition** (V6: 0 or 0.5 everywhere; Haiku 1 everywhere). They retell a saved road but don't notice when its moment has come. This is the step to carry explicitly ("if X, then do Y") rather than leave for the receiver to infer.
- **The packet helps the middle models and sinks the smallest** (granite 39% -> 75%, qwen 39% -> 14%).
- One reply per cell, one grader. Replies: `trials/t6/replies/`; grades: `trials/t6/grades-antigravity-derpy.csv` (box PRs 376, 378).

Naming: Common Tongue was renamed Derpish on 2026-12-15 (briefly "the Derpy language") (modules/derpish). Rows use the new name; trial records, forms and replies keep the words as they were sent.

## Status

Proposed. First pass, six trials. The seam inventory was drawn from project memory and the repository by one session and isn't checked by a second.
