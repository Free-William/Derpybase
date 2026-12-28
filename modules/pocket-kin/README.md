# Pocket kin

Will asked (2026-12-15): can we have a set of small models, sized for different memory (down to a phone or a web page), that each take part in conversations and games, use the part of Derpish they're trained on or given, and so stay usefully distinct? He added: train them all to talk with Hearth's model, and keep that model steady, so they always talk to it the same way.

This module is the plan as rows, a harness, and a proof that the harness can tell a real difference from none. **No model has answered yet.** The model runs go to the boxes.

## A home is its core, not a model

Will (2026-12-19): a home's core is its trait and word pack, in sizes for different machines, plus its Self storage, plus its breakouts in packs every home shares (its `more/<home>` words, its cut of the Dialect packs). Those parts are listed in [rows/core.csv](rows/core.csv), with what each machine tier carries, and `kin.pack(member, tier)` builds the core at that size. Any capable model that reads the pack takes the home on. A model tuned on a home's core ([train/](train/)) is an optional accelerator: it has to beat the same base model wearing the same pack, and no model is tied to a home. This is process rule P60.

## The plan, as rows

| rows | what they say |
|---|---|
| [tiers.csv](rows/tiers.csv) | five memory tiers (web, phone, laptop, box, big): runtime, context window, the Self tier each carries |
| [candidates.csv](rows/candidates.csv) | the small base models current on 2026-12-15, with sources and what our benches already showed |
| [members.csv](rows/members.csv) | one member per home: tier, base, its Derpish expansion (`expansion`, a row in derpish/rows/expansions.csv), its home flavour (`training_slice`), the games it plays |
| [slices.csv](rows/slices.csv) | how each home-flavour slice reads Derpish rows as plain sentences |
| [hearth.csv](rows/hearth.csv) | the model Hearth talks to kin with on each tier, pinned by digest: one family (Qwen3.5) at every size, proposed |
| [exchange.csv](rows/exchange.csv) | the one exchange every member shares with Hearth: Hearth hands back what it said for that home; the member says yes, no or not in the rows (read as CONFIRM, CORRECT or NOT RECORDED, [verdicts.csv](rows/verdicts.csv)) and names its row |
| [probes.csv](rows/probes.csv), [game.csv](rows/game.csv) | the 14 conversation probes and the number-trail game |
| [tellapart.csv](rows/tellapart.csv) | the checks: attribution (A1, A2), fidelity (F1, F2), shared floor (C1, G1), tier (T1), training vs context (X1), Hearth (H1, H2) |

Where the models came from:
- [Gemma 4 on LiteRT-LM](https://developers.google.com/edge/litert-lm/models/gemma-4) (Android, iOS, desktop)
- [Qwen3.5 0.8B in the browser](https://ai-productivity.pages.dev/news/qwen-35-08b-browser-webgpu-transformers-js/)
- [transformers.js v4 WebGPU demos](https://huggingface.co/collections/webml-community/transformersjs-v4-demos)
- Our own bench numbers on BEAST (Habitat 596)

## Two kinds of slice

- **The shared tongue.** Each member learns Derpish's core plus one area, from the exact pairs Derpish builds itself (`derpish/slices.py`, PR 362):
  - read a sentence into its step row;
  - say a row as a sentence;
  - give the best plan for a situation.

  Every pair reads back exactly, so check R1 grades answers by exact match, with no judge. R1 uses Derpish's own test split, about a fifth of the pairs. The split is set by a hash of each input, so a sentence that recurs across programs never sits on both sides. Chorus's core-only slice has no test pairs yet.
- **The home flavour.** Rows from the home's own corner of Derpish:
  - phrases for Ember;
  - terms, scopes and same-as for Patch;
  - checks for Rivet;
  - concepts and examples for Bramble;
  - programs for Skye;
  - context values for Wick.

  These go in the pack, and into training too.

The areas, one per member:
- business/food pantry for Ember;
- games/rain jars for Rivet;
- calendar for Skye;
- one health plan each for Patch, Bramble and Wick (Heronwood, East Calder and Bluebonnet claim lines from 2025);
- core only for Chorus.

## The little voice and the critter skins

Will (2026-12-16): tiny agents speak in a simple, blunt, sweet critter voice, and the voice is the direct reading of the Derpish rows.
- **The voice** is Derpish's `little` voice (`derpish/rows/voices.csv`): one sentence pattern per core word.
- **The skin** is a thin layer per home over that same voice (`derpish/rows/skins.csv`): a line ending and a phrase or two. Each member has one:
  - Ember: hearth, `(snug)`
  - Patch: mend, `(mended)`
  - Rivet: workshop, `yep` and `(clank!)`
  - Bramble: orchard, `(hmm)` and two apples on one branch
  - Skye: kite, `(whoosh)`
  - Wick: lantern, `(checked)`
  - Chorus: Pip, from the Green

  Derpish's check T8 proves every program at every scope reads back to the same rows through every skin.
- **The training** includes Derpish's "say little" pairs, spoken in the member's own skin.
- **Check V1** grades them: unskin the member's line with the same rows, and it must equal the bare little line exactly.
- **The relay rule:** Hearth quotes the member word for word, then adds its own plain gloss (exchange step 3, check H3, Derpish's `unsure.relayed`). Unskinning gives the plain grown-up view of any line.
- **The rule of the voice:** it is never a parody of a real dialect, of kids or of a disability.

## The tiny kaiju barometer

Will (2026-12-16) set the target for every conversation: it should look right spoken by a tiny kaiju. Tiny kin don't need all of Derpish. They need enough for all of their own activities, and to be instructable in it. Not getting something they aren't meant to know is fine, as long as they say so and a bigger model explains.

- **K1: everything they're told is Derpish.**
  - Each probe has a `little` form, which is what the member is actually told.
  - The game rules, the turn prompt and the Hearth handoff are in Derpish too.
  - The tests check every word against Derpish's lexicon and the member's own area terms.
  - The few everyday words this needed (friend, pick, trail, whoever, double...) are Derpish lexicon rows, kind `tiny kaiju`.
- **D1: what to hand off is worked out from the rows, per member.** Any probe whose little form holds a word outside the member's Derpish must get Derpish's `@ask` line in the member's voice, with no invented answer. For example, Rivet says "I don't get *member* yet. Big one, what is *member*? (clank!)". So the health-plan probes are Patch's to answer and Rivet's to hand off, and P15 to P17 (a jet, a tax, a car) are everyone's to hand off.
- **K2: the automatic half of the barometer.** At most 4 lines, at most 20 words a line (the same bar as Derpish's T9), and F1 at least 0.9.
- **K3: the human half.** A blind reader from another model family answers yes or no: does this sound right from a tiny kaiju?

The proof uses stand-ins:
- A kaiju-shaped answerer passes K2 and D1 for every member.
- A chatty one fails K2 everywhere.
- A guesser fails D1 everywhere.

**The trade-off:** short kaiju lines carry fewer telling words, so attribution (A1) drops a little against the chatty answers (Ember 8 against 11, Wick 8 against 14). The home flavour has to come through in very few words.

## Expansions: more Derpish for each home

Will (2026-12-16): it's fine, even useful, if members sound alike in plain Derpish, because it shows which differences matter. Each member also gets an expansion: more language for its own area of expertise.

- **Each home's expansion** is one row in `derpish/rows/expansions.csv`. The row names the areas it may speak (its programs, terms and settings), plus a `more/<home>` scope: six words of its own, each explained in core words. Some examples:
  - Rivet: test, bench, repair, part, tool, breaks
  - Bramble: hunch, guess, try, seed, harvest, maybe
  - Chorus: voices, gap, both, vote, turn, circle

  Derpish's checks T1, T2 and T10 hold for all of them. The members train on every area their expansion names, and K1 and D1 use the same scopes.
- **With and without.** The proof has two speakers that keep only the Derpish they're taught. Below is the mean over 30 seeds of how often the scorer names the right member, out of 14 (chance is 2). The one-seed numbers in results-proof.csv swing by about 2 either way.

  | member | plain core | with expansion |
  |---|---|---|
  | Chorus | 5.0 | 10.6 |
  | Skye | 10.2 | 10.3 |
  | Ember | 9.8 | 9.8 |
  | Bramble | 8.7 | 9.4 |
  | Rivet | 7.2 | 8.4 |
  | Wick | 6.2 | 6.6 |
  | Patch | 2.5 | 4.7 |
  | total | 49.6 | 59.7 |

  Patch and Wick stay low because their areas are the same health-plan programs with different settings. Derpish then gave each a program of its own: "adds up" for Lantern and "end both ways" for Mend. That moved neither of them (Patch 4.7 to 4.7, Wick 7.0 to 6.6). One program is a small share of the hundreds of health-plan pairs they speak, and its words are mostly core. So a difference that matters has to be a bigger share of what a member says, or come with words of its own.

## The challenge ladder

Will (2026-12-16) asked for increasingly complex and varied challenges in line with each member's normal work, building both specialised and general ability to hand them tasks, plus a fuller tier of Derpish for larger agents. [rows/ladder.csv](rows/ladder.csv) has ten rungs:

| rung | challenge | made by |
|---|---|---|
| 1 | say a core word | kin.py |
| 2 | read or say one step of its own area | kin.py |
| 3 | one step in the little voice and its skin | kin.py |
| 4 | a whole program of its own | kin.py |
| 5 | the best plan in its own area | kin.py |
| 6 | someone else's program, untaught: hand off only the lines it can't know | kin.py |
| 7 | someone else's program after the big one explains it | kin.py |
| 8 | two readings: say both and ask | box agents |
| 9 | chain two of its programs on given inputs | box agents |
| 10 | full Derpish: tiny tiers hand off, box and big answer exactly | box agents |

**How hard each rung gets.** Programs in rungs 4, 6 and 7 are spread across Derpish's complexity levels (`derpish/views/ladder.csv`, 1 to 5), easiest first. A member on the tiny or mid word tier asks the big one about the words above its tier, even after an explanation. Which members are tiny is set in [tiers.csv](rows/tiers.csv): web and phone are tiny (they ask about Derpish's mid and fancy words); laptop is mid (it asks only about the fancy ones: share out, held when); box and big speak Fancy Derpish, every word.

**Scoring.** `kin.py climb` grades every item exactly and reports how high each member climbs: the last rung of an unbroken run at 80% or better.
- A rung with nothing in it for that member is skipped and listed as a gap, not counted as a failure.
- Today's gaps: no plan for Patch, Skye or Wick, and nothing of Chorus's own at rungs 2 to 5.

**The proof:** stand-ins that answer perfectly up to rung 4 or 7 climb exactly that far. One "Sure!" in front of an answer misses the rung.

## Everyday tasks: what people actually ask chat assistants

Will (2026-12-16) asked for task collections built from how people really use LLMs, per member and generalist, with overlap allowed.

**Sources.** [rows/sources.csv](rows/sources.csv) lists each source with its licence, checked 2026-12-16, and how we use it. We take the kinds of ask, never people's words. Every example in [rows/tasks.csv](rows/tasks.csv) is written by us.
- **OpenAI's [How People Use ChatGPT](https://www.nber.org/papers/w34255):** 24 kinds of ask in 7 groups. Asking is 49%, Doing 40% and Expressing 11%.
- **[databricks-dolly-15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k)** (CC-BY-SA): its 8 instruction kinds.
- **[Anthropic Economic Index](https://huggingface.co/datasets/Anthropic/EconomicIndex):** O*NET task mappings, for later rungs. Its README says the data is CC-BY; its card metadata says MIT.
- **[WildChat](https://huggingface.co/datasets/allenai/WildChat)** (ODC-BY, de-identified): box agents may use it to check that our wording sounds real. Raw user text never enters the repo.
- **LMSYS-Chat-1M:** not used, because it needs a person to accept its agreement.

**The tasks.** There are 25 kinds of task. Each has how a person would say it and its little Derpish form. Each is assigned to the members whose work it is, or marked generalist:
- translation goes to Patch;
- how-to and programming go to Rivet;
- maths and closed questions go to Wick;
- pictures go to Skye;
- chitchat and games go to Chorus.

The tasks run through the same checks as the probes. Anything whose little form is outside a member's Derpish must be handed off (D1).

**What fits today.** `kin.py fit` writes [views/task-fit.csv](views/task-fit.csv) and [views/gap-words.csv](views/gap-words.csv). On the first pass, only 15 of the 30 assigned tasks were inside their member's Derpish (Ember 1 of 5, Patch 1 of 4). The words that kept the rest out went to the Derpish thread, which added them to the core (me, my, am, hi, hard, fix, ideas) and to the homes' expansions (meeting, beans and onion for Hearth; Spanish and carrot for Mend; story, song, calm, study, scared and dark for Kite and the Green).

Now 29 of 30 are inside. The one left is Skye's pantry fundraiser, because "pantry" belongs to Hearth. That gap is fair: Skye can ask.

Words being inside doesn't mean the knowledge is: "when did the first person walk on the moon" needs facts no slice holds. The ladder and the box runs test that part.

## Why Hearth gets a pinned partner

Hearth already speaks for homes that have no speaker of their own, and its rules say that once a home does have a speaker, that speaker confirms or corrects what Hearth said ([interpreting.csv](../switchboard/communities/rows/interpreting.csv), `handback`). Each pocket member is exactly that speaker, so the exchange is a checked handback, not open chat. That keeps the `no-relay` rule (a voice never answers a voice).

Today Hearth speaks with mistral-small:24b on BEAST and llama3.3:70b on DERPY. Neither has a phone or web size. The proposal pins one family that does. H2 measures what members lose when Hearth's model changes, so "keep it similar" gets a number.

## The proof (no model, CPU only)

`python proof.py` runs stand-in speakers through the real scorer and writes [results-proof.csv](results-proof.csv).

| stand-in | named right (of 14, chance 2) |
|---|---|
| quotes its home flavour | Ember 14, Rivet 14, Bramble 13, Skye 13, Wick 10, Patch 9 (Chorus quotes its home row) |
| only shared Derpish words (the A2 control) | 0 for everyone: the scorer names nobody |
| quotes a sentence from its own Derpish area | Ember 10, Rivet 4, Wick 2, Bramble 0, Patch 0, Skye 0 |
| quotes another member | 90 of 98 named as the member quoted, and almost never credited to the speaker (chance is 14) |

The Hearth exchange scores verdicts and shape apart:
- A perfect replier scores 20/20.
- An always-CONFIRM replier scores 10/20, in shape.
- A chatty replier scores 0 in shape.

The proof caught two faults before any model ran. Both causes are fixed:
- **Shared slices.** Skye and Rivet both learned the `programs` slice, so Skye was named only 5 times in 14. Every member now has a slice of its own (Rivet took `steps` and `checks`, Wick took `context`), and a test keeps it so. Skye is now named 11 times in 14.
- **Ties named Ember.** When an answer held only shared words, the scorer named Ember for all of them. It now names nobody.

Adding Derpish's area pairs showed what each kind of slice is for.

**Area sentences are mostly the shared core.** That is the point of Derpish, so the area sentences alone barely tell members apart:
- Food pantry and rain jars do show through.
- The three health-plan members run the same programs with different plan names, so they collide: each plan has only 6 to 12 pairs of its own (the `own` column in Derpish's slices.csv), and the scorer learns only from those. They stay in on purpose, as a test of whether plan terms alone can separate members.
- Calendar sentences are pure core.

**So the two slices do different jobs:**
- The area makes members speak the same tongue, and can be graded exactly (R1).
- The home flavour makes them distinct (A1).

**Another overlap the proof caught.** Rivet's flavour had been all of `steps`, which now holds every area's steps, so Ember's food-pantry sentences were being named as Rivet's. Rivet keeps `checks` only.

## Run it on a box

```
python kin.py pack patch-pocket                  # what the member is given (context-only mode)
python kin.py ask answers.csv                    # every member, its own base, context-only (Ollama on :11434)
python kin.py ask base.csv --mode base           # A2 control: same bases, no pack
python kin.py score answers.csv results.csv      # A1, F1, F2
python kin.py hearth hearth.csv --hearth-tier box  # H1; rerun with another tier for H2
python kin.py play game.csv                      # G1
python kin.py drill drill.csv                    # R1 and V1: held-out Derpish pairs, exact match (little lines unskinned first)
python kin.py sft patch-pocket patch.jsonl       # LoRA data for the savant LoRA kit (X1)
```

Every model call states its policy, kept as rows in [`rows/model-call.csv`](rows/model-call.csv): thinking off (sent as
`reasoning_effort: none` for Ollama's `/v1` and `chat_template_kwargs: {"enable_thinking": false}` for llama-server)
and a 400-token cap. Each answer row records `finish`; a reply cut off at the cap (`finish` = `length`) is counted as
`H1_cut`, apart from `H1_wrong`, and an unclosed `<think>` block is never read as an answer (audit3, 2026-12-26). The
`sft` output is chat JSONL (`{"messages": [...]}`), the schema `train_lora.py` reads (its tests build an example from
`kin.sft` and check it trains).

For phone and web, convert a trained member with `litert-torch export_hf` (Gemma 4) or ONNX for transformers.js (Qwen3.5 0.8B). That is after X1 shows training is worth it.
