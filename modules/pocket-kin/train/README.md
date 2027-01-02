# Hearth's own model

Will (2026-12-19): "Let's go ahead and do a 4B one that knows both High and regular Derpish for Hearth. And then we can make the other six after that."

[`hearth.py`](hearth.py) builds the training data from Derpish's own rows. There is no hand-written example in it. Every example carries Hearth's persona as its system prompt, habits included ("okay okay!", "who else").

| part | trains on | held out for the check |
|---|---|---|
| slices | every Derpish slice pair (word, read, write, say little), all scopes, because Hearth speaks for everyone | Derpish's own `split=test` pairs; an input held in any task stays out of all of them |
| voice | each say-little pair again in Hearth's own voice: its skin plus its voice rows ([`../rows/voice.csv`](../rows/voice.csv): "Okay okay!" or "Go go!" before, "Who else can it help?" after), and its own expansion words said the same way. Will (2026-12-19): each home leans into its own words | the same held-out inputs; the check scores the flavour and, separately, whether the meaning under it stayed exact |
| high | each High word's example line said the core way, and back (`tiers.csv` "said in core"; gaps skipped) | every third High word (by a hash of the word) read back to the core; its core-to-High pair still trains, because a word never seen can't be said (round 1: 0 of 10), so the check is whether a word learned one way reads the other way |
| steps | plans that cloud agents wrote and Pip read whole (cloud-trials round D1), as the picked-step JSON pairing p3 asks for | the "ours" task family, so the check is on unseen tasks |

Today that is 2,582 examples to train on and 641 held out (with Codex's 300 synthetic plans and its 60 lines in character for Hearth), about 6.4 million characters an epoch, system prompts included. The High part covers 33 words: 66 pairs, 7 of them held out, and it grows as Derpish adds High words. These numbers are `hearth.py build`'s own `receipt.json`; `test_hearth.py` rebuilds and fails when they drift (audit3 CW-P1-4: this paragraph said 1,217 and 346 and promised a High hold-out the build had dropped). `train_lora.py` now records in `run.json` how many examples `--max-len` cut short or left without a target; the rounds already run on BEAST at `--max-len 768` predate that count, so their numbers are owed a rerun.

## Run it (BEAST)

```bash
pip install torch transformers peft bitsandbytes accelerate
cd modules/pocket-kin/train
python hearth.py build --out work/hearth
python ../../savant/lora/train_lora.py work/hearth/train.jsonl work/hearth/run \
    --base Qwen/Qwen3.5-4B --bits 4 --dtype bf16 --targets all-linear --max-len 768 --steps 600 --batch 4
python hearth.py answer --held work/hearth/held.jsonl --out work/hearth/base-answers.jsonl              # base alone
python hearth.py answer --held work/hearth/held.jsonl --adapter work/hearth/run/adapter --out work/hearth/run/answers.jsonl
python hearth.py check --held work/hearth/held.jsonl --answers work/hearth/base-answers.jsonl
python hearth.py check --held work/hearth/held.jsonl --answers work/hearth/run/answers.jsonl
```

600 steps at a batch of 4 draw 2,400 examples, about 0.93 epochs if all 2,582 examples fit. Divide 2,400 by the actual number used in `run.json` to account for length exclusions. `run.json` records the base, its revision, the data's SHA-256 and the seconds taken. `hearth.py check` scores exact matches for the slice and High pairs, and for the plans, whether Pip reads the picked steps whole.

Then run pairing p3 (`modules/cloud-trials/conditions/pairing.py`) on the tuned model, so the score is on the same tasks as D1. For that, the adapter has to be served over an OpenAI-shaped endpoint, such as llama.cpp's server or vLLM, or merged and imported into Ollama.

**Where the personality comes from.** It isn't written fresh. Each home's voice rows are taken from the characters we already built:
- the persona sheets (tabletop `persona_traits.csv`, PR 313: each character's quirk, tell, wants and won'ts);
- its Daggerheart class and habits (switchboard `archetypes.csv`);
- its Self rows.

Every row names its source in [`../rows/voice.csv`](../rows/voice.csv). Will (2026-12-19): those game traits rest on well-studied human archetypes and map well to real work. So each home gets an opener and a closer said around its lines, plus a work habit that goes into its persona. Some examples:
- Mend opens with "Before-copy kept." and closes with "And can we get back from here?"
- Lantern opens with "Show me."
- Orchard opens with "Or...?" and closes with "The other way goes in Not Yet."

**The words each home leans toward.** Opener and closer lines alone won't move a 4B model much. What it learns is which words show up around which kinds of work, and that comes from many examples. [`../rows/traits.csv`](../rows/traits.csv) gives each home a vocabulary taken from its traits and game attributes. The game names don't go in. Examples:
- Lantern (Codex, Splendor) gets show, exact, source, ledger, recount.
- Orchard (Sage, Bone) gets or, another path, not yet, seed.

Each home has at least 15 such words, 10 or more of them its own (a test checks this).

The kit trains on lines said in character, in everyday work situations:
- the Selves lines from PR 313, once it merges;
- lines box agents write into [`../rows/character-lines.csv`](../rows/character-lines.csv). `hearth.py lines-check` lets a line in only if it uses at least one of the home's trait words (one, because lines in character are short; whether homes stay distinct is the blind read's job), says no number or `*name*`, and stays under 45 words.

The check scores a held-out character answer on whether it leans into the home's words. It isn't scored on matching the line word for word.

**Personality never changes meaning.** Voice rows go around a line, never inside it, and they may hold no names, quoted text or numbers. `kin.unflavored` strips them and the skin again, and pocket kin's tests require the plain Derpish line back for every member. The check counts "meaning kept" for voice answers on its own line, so a model that drifts in flavour but keeps the steps still counts, and one that changes a name under the flavour does not.

`test_hearth.py` checks the parts. Every part must have examples to train on and examples to check. No held-out input may appear in training. The checker must give the held set's own answers full marks and a chatty non-answer none.

The other six homes come after Hearth, the same way: one shared Pip-steps layer, plus a small layer per home on its own words (row b7 in [`train-options.csv`](../../cloud-trials/conditions/rows/train-options.csv)).

## The translator (one model for every Derpish)

Round D2 showed that pairing Pip with a small model at answer time doesn't help: the models pick Derpish words that mean nothing. Will (2026-12-19): the models were trained not to speak Derpish, so train one that translates English into the Derpishes, and let Pip have the final word. [`translator.py`](translator.py) builds that model's data from rows that check themselves:

| part | what it learns | today (train / held) |
|---|---|---|
| english to steps | an English task to the Derpish step lines for it | 1,444 / 346 |
| pathway | the same tasks as English to Unclear, High and plain Derpish (below) | 1,444 / 346 |
| plain | Derpish's own pairs: sentence and step row both ways, word meanings, best plans | 643 / 136 |
| home | the little voice in each home's Derpish, and back to plain | 2,366 / 644 |
| high | core lines and High Derpish, both ways (every third word's read-back held, as in Hearth's kit) | 59 / 7 |

The translator has no persona, because a model is a vessel (P60). A home's voice is laid on from its core pack. `translator.py check` scores step lines by what Pip reads: the same steps and slots as the gold, with step names free. Everything else must match exactly. Each home's cut of the Dialect packs joins as a part when those packs land. It trains with the same command as Hearth's kit (row b8 in train-options.csv).

### Pathways: English to High Derpish to plain Derpish

Will (2026-12-19): use High Derpish to clear up uncertainty on the way through, so the translator learns paths that organize the work and don't lose the workflow. Each pathway example answers an English task in three parts, a shape agreed with the Derpish thread (PR 611's `pathway()`):

- **Unclear:** the either-or questions the English leaves open (Derpish's `rows/signals.csv`), each with how the gold settled it, or "nothing".
- **High:** the step set raised to High words (`raise_steps`), which group runs of plain steps into stages.
- **Derpish:** the same steps opened into plain Derpish (`open_steps`).

A gold set goes in only if its High part opens back to exactly its plain part and Pip reads both. All 544 do today, and 157 of them use at least one High word. The rest have no High word for their shape yet, and that list went to the Derpish thread. `check` scores the shape, the Unclear part, whether High opens to the plain part, and whether the plain part is the gold's steps. Today only grouping questions count as unclear. Filters and fields are structure that the High part carries.

### Many Dialect packs on one translator (fork `translator-packs`)

Will (2026-12-19) asked whether one agent can know High Derpish and every Dialect pack, contradictions included, and turn off whatever isn't relevant, or whether it's better to keep the core in the model and add packs on top. He prefers adding them on top, because new Dialects then join without changing the core model. `build` writes all three shapes, so BEAST can score them side by side:

| shape | how packs are carried | what adding a Dialect costs |
|---|---|---|
| tagged | one model trained on every pack, with each question tagged with the packs that are on | retrain the whole model |
| adapter | core trained once, plus a small adapter per pack, plugged in and out (`packs-adapter/adapters/<pack>/`) | train one small adapter |
| context | core trained once to read pack rows placed in front of the question | nothing: the pack is only rows |

The test questions come from the packs' own terms (`pack_cases`). Each term is asked with its pack on, which should give the pack's meaning. It is also asked with another pack on, or with no pack on, which should give Derpish's core meaning or the don't-know line. A home's own term is asked under another home's cut too. So the same question has different right answers depending on what's on, and that is the contradiction test. `recall.jsonl` asks the trained questions again, to see whether packs that disagree stay apart. `unseen.jsonl` is the Willows pack, which no shape trains on. Only the context shape can answer it without new training, and that is the case for adding packs on top. The pack data is small (145 questions plus 45 unseen), so a pack that adds more terms makes the test sharper.

## Where the lines come from

Will (2026-12-19) also pointed at the game systems themselves and at public archetype references. Game rulebooks are full of worked examples of play (Fate Core's table talk, Blades in the Dark's playbook questions, Ironsworn's vows said aloud), and our archetypes (seven then, six since 29 December) are close cousins of well-studied ones in psychology (the twelve archetypes, the Big Five), real work (Holland's RIASEC codes in O*NET), writing and cinema (mentor, trickster, threshold guardian). [`../rows/character-sources.csv`](../rows/character-sources.csv) lists them with their licences. They are patterns only. We read how a type talks and write our own lines, credit the source in each line's `source` column, and never copy protected text or characters. Every line still passes `lines-check` and the Mister Rogers test.

## The shape: the core is the home, the model is a vessel

Will (2026-12-19, second call): a home's core is not a model. It is the home's trait and word pack, in sizes for different machines, plus its Self storage, plus its breakouts in packs every home shares (its `more/<home>` words in Derpish, its cut of the Dialect packs). The parts are rows in [`../rows/core.csv`](../rows/core.csv), and `kin.pack(member, tier)` builds the core at each tier's size. Any capable model that reads that pack takes the home on, whether it's a plain local model or a cloud one, and a model is never tied to one home.

So the tuned models this kit makes are optional accelerators. A model tuned on a home's core needs less of the pack in its context window and holds the voice more steadily, but it isn't the home, and it isn't needed. A tuned model can also carry parts of several personas. Bigger or specialist models stay tools that a home calls beside its Self rows and context packs, which today happens through Derpish's @ask line ("Big one, what is ...?").

This is fork `pocket-kin-model-shape` in the decision forks log. It is now chosen as `pack-core`. `home-core` (each home's own tuned model is its core) was the first pick an hour earlier and is kept as data. `shared-model` is saved too. The test for any tuned vessel stays the same: it must beat the same base model wearing the same pack, on pocket kin's tell-apart and the held Derpish checks. Hearth's 4B run on BEAST is the first measurement.
