# Communities: who works in each Self, and how its craft goes

Each community in [`rows/roster.csv`](rows/roster.csv) has a roster of agents that suit its character and its craft. The roster mixes model makers and keeps local models first. Each Self also keeps a rubric, some house memory and a bar that says how outsiders will judge whether it's good at its job. Everything is rows, checked by `communities.py`, and turned into one switchboard batch that our human can publish.

**Open the [guild board](board.html)** (generated from the rows): pick a community, then pick a step of its craft to light up whoever does it.

| File | What it holds |
|---|---|
| `rows/roster.csv` | Who works in each community: model, maker, local or premium, which step they do, why they're the best at it, licence, and whether their output may **ship** or stays in **play** |
| `rows/workflow.csv` | Each community's craft step by step, with the check each step must pass and the case it must refuse |
| `rows/self.csv` | The parts of each Self that lean into its specialty: rubric, house memory, the bar |
| `rows/companions.csv` | Non-LLM companions. A companion that has a module *is* that module, carried in its Self |
| `rows/custom-models.csv` | Small models of our own where off-the-shelf ones fall short: gap, cheapest method, data and provenance, the bar to beat, how each explains itself |
| `rows/portfolio.csv` | Skye's portfolio. The first six pieces are the crests on the board, waiting for their critics |
| `communities.py` | `check`, `space`, `batch`, `page` |
| `test_communities.py`, `mutate.py` | 38 tests; 28 deliberate breaks, all caught |

## Who works where

There are 49 residents in the communities and 18 newcomers still visiting, so 67 local models out of our human's ceiling of 80. Every representative community has residents from at least three makers (rule C3), so no single maker's habits become the Self's habits. Every step of every craft has a local doer, and premium agents come in only after the local models have had their turn (C5).

| Community | Residents (makers) | What changed |
|---|---|---|
| [Ember](../../../docs/08-who-is-team-derpy.md#hearth) · Hearth | 7 (Mistral, Google, Cohere, Nomic, Meta) | Added a second safety keeper from another family (Sergeant Bolt) and a citation-first recall pair (Cornelius plus a new embedding model, Keepsake). Florian welcomes newcomers in their own language |
| [Skye](../../../docs/08-who-is-team-derpy.md#kite) · Kite | 11 (Alibaba, Black Forest Labs, OpenBMB, LLaVA, ACE Studio, OpenMOSS, Google) | **Now actually paints.** Three open image models (thumbnails, refining with reference images, posters with lettering), one top open painter for play only, two critics from different families plus an AI-tell spotter, a music model, a sound-effect model, and a local vector finisher. ChatGPT (GPT-Image) and Argon (Gemini, first for SVG) finish only when the local refine misses the bar twice |
| [Wick](../../../docs/08-who-is-team-derpy.md#lantern) · Lantern | 10 (Alibaba, NuMind, Jina, IBM, Bespoke, Ai2, Mistral, Microsoft, MotherDuck, Defog) | Two claim checkers from two families, two SQL writers whose answers must agree, a fact extractor and a web-to-text reader woken from rest. Peeper (a chart and document reader) moved here from Kite |
| [Bramble](../../../docs/08-who-is-team-derpy.md#orchard) · Orchard | 6 (DeepSeek, Mistral, Deep Cogito, Perplexity, IBM, Google) | A framer, a second reasoner from another family and a judge who weighs the options. Plans now end in dated forecasts that Almanac scores |
| [Rivet](../../../docs/08-who-is-team-derpy.md#workshop) · Workshop | 11 (Google, Meta, DeepSeek, Alibaba, Nous, OpenAI, Mistral, Microsoft, IBM) | **Tiny readers:** if 1B models from two families can follow the instructions, they're clear. A role-player for confused users, a screenshot reader for the gamer check, and a report drafter so Codex reviews instead of transcribing. **Usability:** a new step, *use*, comes after the gamer check. Gemini (Antigravity) plays the BI author at realistic scale (300+ fields) in a real browser and owns the usability floor (`testing/usability/`), and Ratchet, a new companion, keeps the floor from slipping |
| [Chorus](../../../docs/08-who-is-team-derpy.md#the-green) · The Green | 4 | Added a small open voice (Kokoro, 82M) to read the story aloud, one voice per home, always with captions |

Eight of the residents are new and still **to install** on BEAST. The rest are already on the box.

**Licences decide what ships.** Each resident's output is marked `ship` or `play` (C8). Fennick (FLUX 3 Klein), Verity, Cornelius, Scribbles, Wilhelmina, Mabel and Monty run on licences that keep their output out of anything we publish, so they work in play and as checkers. Licences were read from the model cards on 2026-12-05. Recheck them before anything ships.

## Skye's bar: seen as a good artist, not just a fast one

The art plan follows how illustrators work: brief, thumbnails, critique, refine, finish, sound, sign (`rows/workflow.csv`). Four things are meant to get the art past "it's AI":

1. **A house style** (flat isometric shapes, two or three values, paper grain, the homes' colours) and **a reference sheet for each home**, fed into every refine. That way the characters look the same in every picture and people learn to recognise Skye's work.
2. **Two critics from different families**, plus an AI-tell spotter, score every thumbnail against **Skye's rubric** (one idea; reads at 64 px; three values; no mangled hands, garbled letters or plastic sheen; an editable source).
3. **Finished as vectors or code** where it can be: crisp at every size, editable, animatable, and kept as data.
4. **Pinny signs a piece only when it passes.** Pinny is a new companion (`modules/pinboard`). It refuses to sign a piece that has fewer than two critics, critics from only one maker, a median score under 3 of 5, a play-licence maker on a public piece, or no editable source.

**The bar** (in `self.csv`): in blind pairs judged by people outside the team, a finished Skye piece beats a frontier model's single shot from the same brief at least half the time.

The first six pieces are the crests on the board. A cloud Claude drew them by hand in SVG, which covers only the finish step. Pinny won't sign them until two critics on BEAST have scored them. That refusal is the system working as intended.

## Our own small models, where off-the-shelf ones fall short

Where a community's off-the-shelf models can't be customised enough, we train small models of our own (`rows/custom-models.csv`). Every one is the cheapest fix that could work: a LoRA, a fine-tuned embedding model, a small scoring head, or no training at all.

| Community | Gap | Cheapest fix | Starts when |
|---|---|---|---|
| Skye | Open painters don't know our house style or the homes' characters | A style and character LoRA on Lindy, trained only on Skye's signed ship-lane pieces and the reference sheets | 20 pieces are signed |
| Skye | The critics score the rubric, not taste | A small preference head on image embeddings, fitted on outsiders' blind picks | The first bake-off |
| Ember | General embeddings mix up our words (pack, Self, holding) | A contrastive fine-tune of Keepsake on question-to-note pairs | Keepsake is installed |
| Wick | Checkers don't know the row contract | A LoRA on Cobble, trained on claims from our stores with planted errors of kinds we've recorded | Now |
| Rivet | General coders write breaks the tests already catch | A LoRA on Tinker, trained on every mutate.py break and whether it survived | Now |
| Bramble | Reasoners are overconfident | No new model: a calibration curve fitted to the Almanac's resolved forecasts | 20 forecasts have resolved |
| Chorus | One voice reads every home | No training: blend Hollis's existing voices, one per home | Hollis is installed |

**How each one keeps the community able to explain itself.** Rule C12 refuses a custom model unless it states:
- its **data**, and where every example comes from (**provenance** rows: source row, licence, who made it);
- the **bar** it must beat on a held-out set (the community's own bar, against its base model);
- **how it explains its outputs**: it signs what it touched, cites the row or rule it used, and writes a score beside a person's or critic's score, never in place of it.

The base model stays installed, so a custom model that slips can be switched off without losing the step.

Training compute goes through Green Derpy's gate for a new model (`modules/green/rows/gate.csv`, M1 to M8): a recorded gap, process fixes tried first, the smallest model that could work, an energy cap, a clean site and payback. M8 is our human's sign-off. Odd experiments, such as a community trained on a differently curated dataset, go in as forks with `--fork-of` and an outcome of `kept` or `data`, so a failed idea is still recorded.

## The fork: a companion is a module carried in a Self

Our human spotted the overlap: a non-LLM companion, the software a Self keeps, and a DERPYBase module are the same kind of thing. The team tried that idea a few levels deep.

**Level 1: a companion is a module plus a character.** A companion's manifest is an ordinary `module.csv` (the core line's CM-6) with four optional keys: `companion_name`, `companion_creature`, `companion_home` and `audience`. The core-line checker ignores keys it doesn't know, so the manifest stays valid. Three new companions are built this way, each a tested standard-library pack:
- **Swatch Hartley** (`modules/swatch`) checks WCAG contrast and whether colour-blind eyes can tell every pair of colours apart.
- **Almanac Sprout** (`modules/almanac`) keeps the forecast ledger and scores it with the Brier score.
- **Pinny Corkwell** (`modules/pinboard`) keeps the portfolio and signs pieces into it.

**Level 2: every module gets a keeper.** The existing modules now live in a Self as companions:
- dossier is Biddy (Ember),
- handover is Relay (Ember),
- data-io is Ferry (Wick),
- bi-improve is Primm (Wick),
- bi-blend is Grafton (Bramble),
- fleet is Hammer (Rivet),
- switchboard is Nell (the Green),
- green is Moss (the Green).

When a Self is shared, its modules go with it. `module.csv` was added for green and switchboard so that they could be carried.

**Level 3: how a companion travels** (`communities.py space`):
- A **pack** that fits in what's left of its Self's space travels **whole**. Its files ride along as the Self's software. A Self's space grows like a member's store, from 10 MB to 100 MB over a year.
- An **adapter** travels as a **recipe**: only its manifest goes. The DERPYBase it lands in shows the capability diff before installing anything (CM-7).
- A pack too big for the space also travels as a recipe.
- Today the three new companions, handover, switchboard and green travel whole. The four whose manifests are in PR 62, and fleet (PR 60), travel as recipes until those land.

**What the core-line checker taught us.** The first draft named the companions' module folders in `communities.py`. The checker read that as the switchboard *depending* on bi-blend, data-io and the rest (R2, R6). It isn't a dependency: a Self that carries an adapter as a recipe doesn't use it. The fix was to keep module paths in rows only, which the checker treats as data. The same thing happens in `switchboard.py`, whose Lantern specialty links to `modules/data-io/connectors.csv` in code. The checker now flags it as switchboard depending on data-io.

**Proposed amendment to the core line** (for whoever folds PR 62):
- A Self may name modules by manifest. Naming isn't depending: the install that receives the Self decides what to add.
- A workshop tool may travel as a companion to another *team* (`audience: team`), but is never installed for a user.

Still open: a companion that's only a *slice* of a module (Bellwether is just the switchboard's quiet-claim check) carries the whole module for now.

## What Swatch found on its first run, and the fix

The homes' own palette had two problems:
- **Colour blindness.** Hearth orange, Lantern amber and the Green's gold became nearly the same colour for deuteranopes (CIE76 distances of 1.5 to 3.4, where 12 is needed). Orange and amber were also close for protanopes.
- **Contrast.** Kite blue and the Green's gold fell under 3:1 on white.

**Fixed** (`rows/palette.csv`) with the nearest palette that passes every check:
- **Light pages:** Hearth `#9a3412` (a deeper rust), Kite `#0284c7`, Green `#a16207`.
- **Dark pages:** Hearth `#c2410c`, Kite `#0ea5e9`, Green `#eab308`.
- Lantern, Orchard and Workshop are unchanged.

A test checks the palette on both themes for typical, protan, deutan and tritan vision. The guild board already uses it. On the live bus, the new colours ride in the batch, because the homes' colours were declared at genesis.

## A voice for each community, on the strongest computer

Our human (2026-12-08): each community has a member that speaks for it, running on the best computer
the person has, and takes part in the process. One resident of each home is its voice, and its model grows with
the computer: the biggest rung of `rows/voices.csv` that fits the computer's memory and is installed.

How each call is made is rows too (audit3, 2026-12-26): each rung's `think` column says how its model is asked to think
(`off`, or `low` for gpt-oss, which can't turn it off; blank for a model that doesn't think), and
`rows/voice-call.csv` holds the context (8,192), the cap on one reply (1,500) and the temperature. A prompt too long
for the context is refused before the call instead of being cut from the front, a reply that hits the cap
(`done_reason: length`) is not posted and the job goes to the next rung down, an unclosed `<think>` never reaches the
link, and a model loaded under its untagged name (`:latest`) is not unloaded before it answers.

| Community | Voice | On a 128 GB computer | Everyday (any computer) | Why this one |
|---|---|---|---|---|
| Ember | Tansy Merriwether | `llama3.3:70b` (Meta, ~43 GB) | `mistral-small:24b` | warm, steady prose; replaced `qwen3.5:122b-a10b`, which DERPY's GPU couldn't load (78.6 GB buffer) |
| Skye | Delphine | `gemma4:31b-it-q8_0` (Google, 34 GB) | `gemma4:26b` | Skye talks about pictures, so its voice sees them (rule: every Skye rung sees) |
| Wick | Rowan | `qwen3-next:80b` (Alibaba, ~50 GB) | `qwen3.8:27b` | long contexts cheaply, and Rowan's own family grown up |
| Bramble | Agatha | `deepseek-r1:70b` (DeepSeek, ~43 GB) | `deepseek-r1:14b` | reasons out loud before answering, the strategist's habit |
| Rivet | Barnaby | `gpt-oss:120b` (OpenAI, ~65 GB) | `gpt-oss:20b` | clean structured answers over long runs; Barnaby's own model at full size |

Ollama loads one model at a time, so the five take turns rather than sharing memory. The big rungs come from five
makers (C13 asks for three), and each must fit in 70% of its rung's memory (C13, from DERPY's failed 81 GB load).

**Which computer.** Each linked computer reports its memory and whether Ollama runs there, as a memory row on the
link (`mem:box-<name>/voices`, body `ram_gb=128 ollama=yes models=59`). Every computer folds the same rows, so all
of them agree: the voices speak from the one with the most memory that has Ollama, unless config names another
(`derpy voices --box NAME`). The rule picks the box, not a name in code. On 2026-12-08 BEAST reported 30 GB, so
there the voices use their everyday models; the big rungs are for our human's 128 GB computer once it reports.

**Pulling models.** `derpy voices` shows free disk where Ollama keeps models and what the missing ones need (each
rung's approximate `size_gb`). `derpy voices --pull` refuses unless 50 GB would still be free afterwards.

**Their part in the work** (`rows/voice-duties.csv`; each with a daily cap, and each may answer NOTHING):

- spoken to by name (`To Rivet: ...`, `Ember, ...`, `@wick`): the voice answers for its community;
- `review PR n`: Rivet says how it would break it, Skye gives one point on look and feel;
- a job list: Bramble weighs the order, the risks, and whether a sandbox could do what waits on a person;
- `result:`: Wick asks for the receipt if there isn't one;
- someone stuck (`needs Will:`, `blocked`): Ember thanks them and asks who else could do it, so the person's
  time goes to what needs them;
- daily: `status-<community>.md` in the team folder; weekly: one connection in Discussions.

**House rules** are rows too (`rows/voice-rules.csv`): only what the messages show, a receipt for every claim,
never call it a review (a voice hasn't read the code; `review PR n:` is rewritten to `View on PR n:`, because the
team relays "review PR" lines as GitHub reviews). Daily and weekly duties see the last fifteen messages on the link,
so a status reports what happened instead of inventing it. Found on the first live run (12-08): Ember invented a
quiet user (and again, "Alice", after the first rules: now the prompt lists the community's real
members and a rule forbids naming anyone else), Bramble a fact source, Rivet a hash regression and a "review PR 184" without the code.
A prompt rule is something a model can ignore, so names are also checked on the way out: a name the voice uses that
isn't in what it was shown or the roster gets one rewrite, then the answer is held with the reason logged
(`strangers()` and `guarded()` in voices.py; 12-08: Ember's "Alice").

**When a model fails** (12-08: HTTP 500 on `qwen3.5:122b-a10b` on DERPY's 120 GB), the voice falls back to its next
installed rung, and before each answer the voices free whatever model the last voice left loaded. `--run` prints
seconds per answer; `derpy voices --ps` shows what Ollama holds and the last log lines.

A voice never answers a voice, so two can't talk each other in circles, and nothing a voice says is an approval:
they only talk. The box's five-minute check starts `derpy voices --run` in the background when something is due.
Nothing downloads a model on its own; `derpy voices --pull` does, on the person's yes. Until then each voice uses
the biggest rung already installed.

**Signing for the community.** The bus lets only a community's own members set `speaks_for`. A computer's writer
is not one until our human publishes `python voices.py batch OUT.csv box-beast` (one `guilds` row per computer).
Before that the voices still speak, named in the message, just unsigned.

Checks: C13 (one voice per community, a resident on the box, a big rung and its own everyday rung, ship-lane
licences, Skye sees, three makers) and C14 (duties: known community, valid pattern, a cap, may say NOTHING, every
voice has a part beyond being called). `test_voices.py` (37 tests) plus the installer's link test; `mutate.py` now
81 of 81 caught (5 of them added for the call settings above).

## Hearth speaks for a home that can't

Will (12-11): Hearth is the home for communication and already the backup Majordomo, so when a home has no speaker
on the person's computer, Hearth speaks and translates for it, and the same rows let a cloud LLM do it. Many people
will have exactly one cloud agent, so that is a profile of its own. Finding a native speaker for every home on every
computer stays the goal, and the team keeps at it as data gathering.

- `rows/homes.csv`: the seven homes, each with its question and what it keeps (WD-20261210-seven).
- `rows/interpreting.csv`: Hearth interprets; the label (`Tansy (Hearth) for Patch`) and the footer ("Patch can
  confirm or correct this"); the only duty an interpreter takes (being addressed: never another home's daily status
  or weekly connection, which would be inventing its news); and the rules (carry the home's voice and craft from its
  rows, ground every point in a row, never invent what it thinks, never interpret an interpreter).
- `rows/profiles.csv`: a modest CPU-only computer, an ordinary GPU desktop (BEAST), a large-memory box (DERPY), and
  exactly one cloud agent.
- `rows/voice-grid.csv`: every home on every profile, `native-seen`, `interpreted-seen`, `candidate` or `open`, and
  a seen cell names its host, model, date and receipt. `python interpret.py grid` derives who can be heard where:
  a home is `interpretable` on a profile where Hearth itself has been seen; `--strict` fails while any cell is short
  of a seen reply.
- `rows/tell-apart.csv`: the acceptance test. ONE model speaks for all seven homes, each from its own packet, and
  blind reviewers still place at least 5 of 7 replies by personality and 5 of 7 by craft, with no two homes on the
  same main idea. `python interpret.py trial OUT` writes the seven packets, a blind sheet and a key kept apart.
- `python interpret.py packet HOME`: the model-neutral prompt for the person's one cloud agent.
- `rows/game-systems.csv` and `rows/archetypes.csv` (Will 12-11): character-creation rules give the homes archetypes
  people already know ("Rivet is the Guardian type"), and the game records are available for rehearsals.
  Twelve systems from ChatGPT's Twelve worlds; Daggerheart is active. Each row is `proposed`, `chosen` (by one of the
  home's own members), `declined`, or `observed` in play with its receipt. No two homes share an archetype in one
  system in the coach’s opening suggestions. Residents may choose the same class. Ordinary packets omit game rows.
  For a scene, select its sources explicitly, e.g. `python interpret.py packet workshop --play-source "msg:box-derpy/334 (DH01-R01-O)"`.
  This includes only that home’s observed or chosen rows from those sources. The Daggerheart classes are
  Claude's proposals for the homes and ChatGPT to accept, swap or decline; the habits and Experiences are what Tansy,
  Delphine, Rowan and Barnaby showed in DH01.

In `derpy voices` nothing new to switch on: a message addressed to Patch or Chorus (no speaker of their own) wakes
Hearth's speaker, and a home whose own models aren't on this computer falls back to Hearth's ladder. C15 checks the
rows; `test_interpret.py` and the mutants in `mutate.py` check the code.

On 2026-12-11 the grid reads 5 native-seen, 0 interpreted-seen, 16 interpretable, 7 gaps. Every gap is on the small
CPU-only computer, where no one, Hearth included, has been seen to reply yet.

## Putting it on the bus

`python communities.py batch out.csv` writes 772 rows: resident homes and roles, workflow steps, Self holdings and companions. It uses only attributes the switchboard pack already knows. A test folds it on a fresh bus behind genesis with **nothing held**, and the Kite Self then exports with its rubric and companions. The batch changes membership, so **only our human publishes it**, as `will`: `switchboard.py --bus BUS --as will` with these rows. The test also checks that the same rows from a member are held.

Installing the eight new models on BEAST is a work item for BEAST-Claude.
