# Derpish: code that reads as plain English and runs exactly

*Derpish is the language's name (Will, 2026-12-15: first Common Tongue, briefly Derpy, then Derpish, so Derpy stays the name of the assistant).*

Usually you have to choose between something a person can read and something a machine can run. Derpish keeps one set of rows that is both. Each step of a program is a row, every word in it has one exact meaning and one plain-English sentence, and the sentences read back into the same rows. The English isn't a comment that can drift away from the code: it *is* the code.

What a piece of code means also depends on where it's used, so meaning comes from higher up. A program is written once and runs *in* a scope, such as `healthcare/heronwood/eligibility`. Every word, setting and term is looked up from that scope upward, most specific first. So the same "member months" program reads Heronwood's "first day not covered" end date and Bluebonnet's "last day covered" end date correctly, and its explanation says which rule did what, and where that rule came from.

It's an experiment (a pack): nothing in the kernel changes. It grew out of the team's "common tongue" research (ChatGPT, 2026-12-10), which proposed a shared language that carries the data's own specification and treats examples as vocabulary.

**See it:** [`views/EXPLAIN.md`](views/EXPLAIN.md) has every program in words, at every scope it runs in. [`views/nests.csv`](views/nests.csv) shows which calendar levels nest, found by search. Both are generated, so change the rows, not them.

## A program, in its own words

This is `member months` run for Heronwood, exactly as `python modules/derpish/derpish.py explain "member months" --scope "healthcare/heronwood/eligibility"` prints it (shortened):

> 1. *cover rows* is those of *rows* for which *counts as cover*.
> 2. *day lists* is *covered days of* for each of *cover rows*.
> 3. *covered days* is all of *day lists* put together, each one only once.
> 4. *days by month* is *covered days* put into groups by *month of*, earliest group first.
> 5. *months touched* is the names of the groups in *days by month*, earliest first.
> 6. *middle months* is those of *months touched* for which *middle is covered*.
> 7. *days per month* is how many there are in each group of *days by month*.
>
> *last covered day* (set at healthcare/heronwood/eligibility): Heronwood writes the first day NOT covered, so the last covered day is the day before it.
>
>     1. *end text* is the *end field* [here: span_end_exclusive] of *it*.
>     2. *open* is whether *end text* is one of *open ends* [here: 9999-12-31].
>     3. *first day not covered* is *end text* read as a day written *date form* [here: iso].
>     4. *end day* is the day before *first day not covered*.
>     5. *answer* is *window end* [here: 2025-06-30] when *open*, and if not, *end day*.
>
> **Set higher up:** *date form* is iso, set at healthcare/heronwood (R-DATEFMT-HW). *end field* is span_end_exclusive, set at healthcare/heronwood/eligibility (R-ENDDATE-HW). ...

Run the same program at `healthcare/bluebonnet/eligibility` and step 4 disappears: Bluebonnet's end field is already the last covered day. That one change comes from one lower row, not from a branch in the code.

## The rows

| File | What it holds |
|---|---|
| [`rows/words.csv`](rows/words.csv) | The core verbs (31): each has one exact operation, one sentence pattern, a worked example and why it exists. |
| [`rows/lexicon.csv`](rows/lexicon.csv) | The limited plain-English core (about 400 words). Every sentence pattern, name and description must stay inside it. |
| [`rows/terms.csv`](rows/terms.csv) | Domain words (member, payer, Heronwood, window), each set at a scope and explained in core words. A term can be used only at and below its scope. |
| [`rows/programs.csv`](rows/programs.csv) | Named programs, each set at a scope, with what it takes, what it gives, its own sentence pattern (so it can be used as a word) and its source rule. |
| [`rows/steps.csv`](rows/steps.csv) | Each program's steps: `name = word(args)`. An argument is a name, `"text"`, a number, or `@key` for a value set higher up. |
| [`rows/context.csv`](rows/context.csv) | Values set at a scope: field names, date forms, the report window, the middle day of the month. Each names its rule. |
| [`rows/scopes.csv`](rows/scopes.csv) | What each scope is, and which other scopes it draws on (`healthcare` uses `calendar`). |
| [`rows/checks.csv`](rows/checks.csv) | Checks T1 to T7, each a row. |

The code ([`derpish.py`](derpish.py)) does only what rows can't: the 31 core operations, the lookup from a scope upward, the sentence renderer and parser, and the search behind `distinguish`.

## What it can do

- **Explain any program at any scope**, with the words it uses as they are *there*, the values set higher up (and the rule behind each), and what its names mean there.
- **Read its own English back** (check T3). Every sentence it writes parses into exactly one row, the one it came from. Swap a word in a program and the English changes and still reads back as the changed rows (25 of 25 behaviour-changing swaps in the tests).
- **Stay inside the plain-English core** (T1, T2). A new word has to be added to the lexicon on purpose, or explained as a term at a scope.
- **Distinguish.** `distinguish A B` searches small cases, smallest first, and says in words where two programs (or one program at two scopes) part ways: *"On cover from 2024-01-01 to 2024-01-01, both counted, months touched gives 2024-01, but middle months gives nothing."* No difference after a bounded search is reported as just that, never as proof that they agree.
- **Hold, not drop.** A claim line whose last day comes before its first is held with a note (`held when`) instead of being shared out over no days.

## What it was tested on

`python modules/derpish/test_derpish.py` runs 51 checks on real modules (later ones cover "did you mean?", scenarios and slices, below):

| Test | Against | Result |
|---|---|---|
| Calendar levels (day, week, month, quarter, year) | the kernel's `TRANSFORMS` SQL from PR 274, every day 2020 to 2030 | all 4,018 days match at every level |
| Which levels nest | the kernel's hand-kept `CALENDAR_NESTS` | found by search, equal (7 pairs). Week-in-month is refused with two days that show why (2020-01-27 and 2020-02-01) |
| Member months (R-MM-ANY, R-MM-MID, R-MD with F-E1) | the Studio store builder (`semantic-layer/ux/build_store.py`), written separately | all 2,646 member-month rows match across Bluebonnet, Heronwood and East Calder |
| End-date conventions | Bluebonnet (inclusive) vs Heronwood (exclusive) on 2,484 spans | same answers. With Heronwood's override removed, the first case shows the difference |
| Money for multi-month stays (R-ALLOC-DAY v2) | the rule written again in the test | all 1,036 real claim lines. 5 run over more than one month, and 1 runs backwards and is held. Bluebonnet's 2025 rename of `paid_amt` to `paid_amount` is one context row at `claim lines/from 2025` |

Limits, stated plainly: the two member-month implementations and the two allocation implementations were written by the same model family, so their agreement is bounded consistency, not independent proof. The member crosswalk is still done by the test harness, not by a program. Sentences are fixed patterns: Derpish writes and reads its own English, not free English. And the lexicon was grown from what these programs needed, so it is small and untested by human readers.

## Did you mean this? People's own words, and looking back

Language is fluid and everyone uses words their own way. [`did_you_mean.py`](did_you_mean.py) reads a request in a person's own words. When a word could mean two things *here*, it asks once, and shows a real case from the data where the two readings part ways:

> By "clinic", did you mean:
>   1. the practice: the place, with all the doctors who work there
>   2. the provider: one doctor or other person who gives care
>
> For example, in providers.csv, Dr. Imogen Vale and Dr. Tobias Quillon are both under Sandpiper Family Practice. Read as the practice, "clinic" counts them together as one; read as the provider, it counts them apart.

> By "members", did you mean members (each person once) or member months? For example, in bb_eligibility.csv, BBM001007-01 is 1 as members but 18 as member months. (That case is worked out by the member months program above.)

Every answer is a row, and the log only ever grows, so answers become data:

- **Dialects.** A person's answer becomes their own meaning, so they aren't asked again. Anyone else still is. If someone changes their mind, the new answer sits beside the old one and the latest wins.
- **Looking back.** When an answer arrives, earlier requests that used the word are read again. Any that now read differently are offered back to run again, never changed silently.
- **Refining the language.** `refine` turns answers into proposals. If everyone who answered reads a word the same way, it's proposed as the shared meaning for that scope. If people differ, each keeps their own meaning. If only one person has answered, it stays theirs until a second person answers.

The phrases come from the three planners' word lists that the code-into-data thread pulled into rows (PR 300): the hybrids planner, the Flows planner and Studio's ask box, 318 phrases in all. Each planner is its own scope, and inside a scope nothing collides. Put all three into one shared vocabulary and 13 phrases collide, even after joining two planners' names for one meaning ([`rows/same.csv`](rows/same.csv)): *plans* (payer or plan), *clinic(s)* (practice or provider), *members* (people or member months), *claims/visits/volume* (claims or claim events), *held* (claims or chains) and *er* (a filter or a triage grouping). The member months one quietly changes a denominator, so it matters.

| File | What it holds |
|---|---|
| [`rows/phrases.csv`](rows/phrases.csv) | scope, phrase, concept: what a phrase can mean, per planner |
| [`rows/concepts.csv`](rows/concepts.csv) | each meaning in plain words |
| [`rows/examples.csv`](rows/examples.csv) | where to find a real case that tells two meanings apart (a table, or a Derpish program) |
| [`rows/said.csv`](rows/said.csv), [`rows/asks.csv`](rows/asks.csv) | what people asked, and every "did you mean?" with its answer. Append-only, and empty in the repository: no answers have been recorded yet |

```
python modules/derpish/did_you_mean.py conflicts --scope studio
python modules/derpish/did_you_mean.py read "paid by clinic for plans in March" --person will --scope studio
python modules/derpish/did_you_mean.py answer clinic practice --person will --scope studio --said "paid by clinic for plans in March"
python modules/derpish/did_you_mean.py look-back --person will
python modules/derpish/did_you_mean.py refine
```

Not yet: an answer in your own words (the "or tell me" line) isn't parsed yet; it should become a proposed phrase row. And no person has used it yet: the tests use invented people.

## Business and game problems: scenarios you can explore

A scenario is rows. It has a start, the moves you may make (each one a Derpish program, with a test for when it's allowed), a goal (a program that says yes or no) and, where it matters, a cost. Every number is a context row at the scenario's scope, so "what if a box cost more?" is one row set lower down, and the moves are written only once. [`scenarios.py`](scenarios.py) explores a scenario by trying every allowed move from every state, shortest plans first, and it keeps all of it:

- **Plans in plain words**, best first: cheapest, then fewest moves. The same moves in another order count as one choice, and a plan with a wasted move is dropped.
- **The whole tree as rows** (`tree --csv`): each state, the move that led there, and why each branch stopped (not allowed, seen before, too deep). A person, a small model or the carry module can read how the answer was found.
- **What if:** the same scenario with one row changed, and whether the best plan changes.
- **Runners-up as decision-fork rows**, so a person can still pick another plan.

Two scenarios to start, one business and one game:

> **Saturday at the pantry** (`business/food pantry`, invented): serve all 60 waiting families, spending as little as possible, with 300 in money, 4 helpers, 2 hours open and 20 boxes. Best plan: buy two loads of boxes and open the doors two more hours, spending 100.
> *What if each hour serves 20 families?* Then the best plan changes: buy one load, open one more hour and send two helpers on box drives, spending 50. *What if a load costs 500?* No plan reaches the goal, and it says so.

> **Measure the rain** (`games/rain jars`, the classic two-jar puzzle, retold for the Patent Office of Impossible Weather): get exactly 4 into the 5 jar using a 3 jar. Best plan: 6 moves, the same answer a separate solver in the tests gives.

```
python modules/derpish/scenarios.py list
python modules/derpish/scenarios.py explore "saturday at the pantry"
python modules/derpish/scenarios.py whatif "saturday at the pantry" "families per hour" 20
python modules/derpish/scenarios.py tree "measure the rain" --csv
```

| File | What it holds |
|---|---|
| [`rows/scenarios.csv`](rows/scenarios.csv) | scenario, scope, kind (business or game), start, goal program, cost program |
| [`rows/moves.csv`](rows/moves.csv) | each move's program, its allowed test and how to say it |

Six core words were added for this: plus, minus, times, smaller of, at least, and *with* (a move makes a new state from the old one and never changes the old one in place).

## Slices for small models

[`slices.py`](slices.py) cuts Derpish into training slices: [`views/slices/core.jsonl`](views/slices/core.jsonl) for the shared core, and one file per scope with exact pairs. The pairs go sentence to row (read), row to sentence (write) and situation to best plan (plan). A small model trained on the core plus its own scopes speaks the same tongue as the others, and as whichever model speaks for everyone, while knowing its own area. Every read pair parses back exactly: all 625 do in the tests. So a small model's answers can be graded by the parser, with no judge model needed. Each pair carries `split` (train or test, decided by a hash of its input, so a sentence that shows up in several programs never leaks across) and `own` (true when it reads differently here than one scope up, which is the part that makes an area distinct; the three health plans share most pairs and differ in 6 to 12). [`views/slices/slices.csv`](views/slices/slices.csv) lists each slice, its pair count, its own pairs and the terms it knows.

Not yet: no model has been trained on the slices. Pairs in a person's own looser wording are a saved fork option (`tongue-slices/paraphrases`). The scenarios are small enough to search completely; bigger games would need playouts or a model proposing moves, both saved fork options in `tongue-scenario-search`.

## Uncertainty that travels

Will asked (through ChatGPT, 2026-12-15) whether Derpish can carry what a small model knew, doubted or couldn't judge all the way up to a large model and back. The language side starts here; [Carry](https://github.com/Free-William/Derpybase/pull/359) measures what survives real handoffs.

- [`rows/unsure.csv`](rows/unsure.csv) lists six kinds of uncertainty and, for each, what a receiver must keep and how it usually gets lost: *missing* (never zero), *cannot judge* (not the same as missing), *disagree*, *readings*, *late fix* and *worked out*.
- [`unsure.py`](unsure.py) checks the *readings* kind. It runs one program at each reading's scope and keeps every answer, the items where they part ways, and the question that settles it. `kept()` checks a retelling and names what it lost.
- The test case is a synthetic twin ([`rows/returns.csv`](rows/returns.csv), invented) of ChatGPT's triage example: *how many people who came back had first come by ambulance?* `back after ambulance` gives 14 at `healthcare/returns/intake` (what the first desk wrote) and 19 at `healthcare/returns/any leg` (counting an ambulance move from a care home). Five people part the readings. An independent count straight from the CSV agrees. A retelling that says "about 16", or says 19 without asking, is caught.

First handoff trial (Carry, PR 359, t5; one reply per cell, so an anecdote): a fresh analyst turned `unsure.py returns` into one slide line. Sonnet kept both readings and the question with or without the *readings* row of `unsure.csv`. Haiku without the row led with a bare "14" and dropped the question; with it, Haiku kept everything. The rows may pay most when a small model receives.

A quick test of whether bigger models make Derpish less plain as they retell it is in [`findings/register-drift.md`](findings/register-drift.md).

Not yet: the other five kinds have rows but no checker; once a person picks a reading, the pick isn't yet carried back through `did_you_mean` look-back to earlier answers; and no model has been run on it (ChatGPT's runs A and B, a plain model against one given a Derpish Dialect pack, are the next step).

## Voices: a tiny agent that talks simply

Will (2026-12-16): the core should be very simple, childlike and blunt. A person asks a tiny agent something through a big agent, and the tiny agent answers in a sweet critter or naive-alien voice. That voice *is* the direct English reading of the rows.

- **A voice is rows.** [`rows/voices.csv`](rows/voices.csv) gives a sentence for every core word, plus the frame of each line. The first voice is *little*: "*room*: *hours* times *families per hour* [here: 15]." Where a value comes from, and when this level doesn't know, are said out loud.
- **A skin is a thin flavour on top of a voice.** [`rows/skins.csv`](rows/skins.csv) holds whole-phrase swaps and a line ending. The first skin is *Pip*, a small critter from the Green, who says "yip if" for "yes if" and ends each line with "~". Each home or critter can have its own skin over the same voice.
- **Neither one can change meaning.** Check T8 reads every program, at every scope, back into exactly the same step rows: in the little voice, bare and with each skin. A skin that turned "yes if" into "if" is caught.
- **Doubt is said out loud.** In Pip's voice, the returns twin says: "Ooh. Two answers. 14 if we go by intake. 19 if we go by any leg. 5 people make them different. Which one you mean? Pip waits! ~" `kept()` finds nothing lost. This closes the leak the [register-drift test](findings/register-drift.md) found.
- **The relay rule.** A big agent passing on a tiny agent's answer quotes it word for word, then adds its own gloss. `unsure.relayed()` checks that the quote is whole, so any drift stays visible next to the source.
- **Training target.** The slices now include *say little* pairs (a step row, then the little-voice line) for small models.
- **Not just healthcare.** Groovy's talk-built ask 3 ("the drums are kind of in each other's way, can I treat them as one thing?") is five small programs at `music/groovy`. They make the same 11 channel routes the accepted step wrote, and Pip says them: "*answer*: if *drum*, then "drums", if not, then "master". ~". The one-off rows of that step (the drums and room strips, the reverb and its dials) stay plain rows; Derpish says the *rules*, and Groovy's gate still applies the change. Peak polyphony for paired note intervals (`most live` at `music/groovy`, B35) uses the direct sounding predicate (`voice sounding`): a note is live on half-open `[start, stop)`, so a note ending on tick `t` releases before another note starting on tick `t` begins, and silence (`[]`) gives `0`.
- **The tiny kaiju barometer** (Will, 2026-12-16: every Derpish conversation should look right spoken by tiny kaiju). Check T9: every program, in the little voice, keeps each line to 20 words or fewer. [`rows/activities.csv`](rows/activities.csv) lists what tiny agents do and whether Derpish covers it. Covered so far: care counts, saying what is unsure, the pantry, puzzles, Groovy asks, and sorting files through the door (it matches the door's own sort rules). Not yet: Campfire chat and tabletop turns. A tiny agent needn't know all of Derpish. Give it `knows` (the areas it was taught), and any word from outside them comes out in its own voice as "I don't get *main route* yet. Big one, tiny kaiju asks: what is *main route*? (stomp)". Once a bigger agent teaches it that area, it says the whole thing itself. An instruction in the kaiju's voice reads back as exactly one step row.
- **Both legs are Derpish** (Will, 2026-12-16: the big agent has to speak to the tiny one in Derpish too). `unsure.instruct()` reads a big agent's instruction, in the tiny agent's voice, back into step rows. Every line must read as exactly one row. A polished line such as "*room*: *hours* × *families per hour*, currently 15." isn't guessed at: the tiny agent asks back, in voice, for it to be said the Derpish way. That is the leg where a big model's polish could leak, so it is checked as strictly as the way up.
- **Expansions** (Will, 2026-12-16: each tiny agent gets more Derpish for its own area). [`rows/expansions.csv`](rows/expansions.csv) gives each home the scopes its agent is taught, over the same core. Check T10: each agent can say every program in its area without asking. [`views/expansions.csv`](views/expansions.csv) shows what each has that no other has. The Workshop (jars, the door) and the Kite (calendar, Groovy) are clearly their own. Hearth has the doubt-and-ask words. **Mend, Orchard and Lantern say the same healthcare programs and differ only in settings.** Will predicted it: sounding alike in Derpish shows where to make agents differ in ways that matter. Lantern and Mend now have programs of their own. Lantern has *adds up*: does a line's money, spread over the months, add back to what was paid? On East Calder's real lines, 220 add up and 24 can't be read because of a '$' in the amount, and a spread that loses a cent is caught. Mend has *end both ways*: Heronwood's end date as written down and as the last day covered, side by side, so a person can say which they mean. Measured: it didn't make them more distinct yet. Pocket Kin's tell-apart score, as 30-seed means out of 14, went from 4.7 to 4.7 for Patch and from 7.0 to 6.6 for Wick. One program is a handful of pairs next to about 300 shared healthcare pairs, and both programs are said mostly in core words. Next: more programs of their own that bring their own terms (at `more/mend`, `more/lantern`). Orchard's what-ifs come after that. A real model may still differ where the uniform stand-in can't; the box run will tell.
- **Two tiers: Derpish and High Derpish** (Will, 2026-12-16, replacing the earlier tiny/mid/fancy split). [`rows/tiers.csv`](rows/tiers.csv) marks the 11 High Derpish words. They are the ones that make things act on each other: doing something to every item (*each*, *keep*), building structure (*group*, *count each*, *keys of*, *days from*), moving amounts between groups (*share out*, *first group*, *last group*, *total of*), and choosing to hold (*held when*). The other 30 words are Derpish, and every agent says them. An agent that speaks only Derpish says every Derpish word itself and asks the big one, in voice, about the High ones. Sorting files and routing a sound need no High words at all. Member months walks lists and groups, so it does. High Derpish never holds a field's vocabulary: that comes in a pack. Both tiers are the same rows, so both read back the same.
- **The challenge ladder** (same message: harder and more varied challenges in line with each agent's work). [`views/ladder.csv`](views/ladder.csv) sorts every program from simplest to hardest. The rung is counted from the rows: steps, programs inside it, settings it reads, and big words it uses. Each row lists the agents that own it. Every agent has challenges on at least two rungs. The Workshop only reaches rung 2, so it needs harder work of its own.
- **Antigravity's review (2026-12-16, on e5fa596a).** Antigravity, a challenger from another model family, ran the little voice through a small model (flash_lite) and found four gaps. All are fixed and each one is now a check:
  - Skins rewrote quoted text, and Pip's "~" looked like a hedge. Skins now never touch names or quotes, and only a "~16" counts as a hedge.
  - The model split "(here it is 15)" into extra arguments and swapped "the {2} on {1}". The voice now uses brackets, "[here: 15]", as the core does, and says every part in order. A check holds every little-voice sentence to {1} before {2}.
  - Pip didn't name the deciding case. It now says "like P015". *held when* now states the hold condition before the value.
  - `relayed()` missed a gloss that overrules: it now catches a number the tiny agent never said, and "currently" in place of "here".
  
  Still open, for the synthesis round: speech-act rows for refusing, for holding while running, and for tricky joins. Antigravity counted 1 of 8 hard cases covered. Receipts: branch box/antigravity-derpy/common-tongue, commit 90ce468b.
- **Kind, never mocking.** A voice or skin is playful, never a parody of a real dialect, of children, or of a disability (the Mister Rogers test). A plain grown-up view is always one switch away: it is the core voice in `words.csv`.

## One Derpish: Derpish, High Derpish and Dialect packs

Will's shape (2026-12-16, sharpened 2026-12-17 and 2026-12-18) has two tiers and Dialect packs. **Derpish** is the small, complete spine that every agent speaks, even very small models: it can say anything a program can do, even when that takes more words than plain English. **High Derpish** is the full shelf: Derpish, plus the shortcut procedures (convenience, and ways to keep answers short and out of loops), plus every community's own words, so all seven homes can read each other. A tiny agent speaks Derpish plus its own home (`speaks(T, home)`); a big agent speaks all of High (`high_shelf()`, t33). **Dialect packs** carry a field, a context or a person's own world (an industry, a hobby, someone's RPG): its words, the senses they have there, its processes and its verbs. They stay outside High until a community adopts one. The layers, and what each is in a codebase, are rows in [`rows/layers.csv`](rows/layers.csv). The first cloud tell-apart runs (draft PR 468) are mixed, and that is useful. With Haiku playing the seven homes, the word scorer named the home right 28% of the time from Selves alone, 33% with each home's Derpish, and 48% when the homes talked to each other in it. With ChatGPT playing and a blind Sonnet judge reading for meaning, it went the other way: 107 of 119 right from Selves alone, 67 of 119 with home Derpish, and 21 of 28 when the homes talked to each other (chance is about 1 in 7). Derpish makes the homes sound alike to a reader judging by meaning, and talking to each other brings some of the difference back. As Will said on 2026-12-16, sounding alike shows where the homes need to differ, so each home's own words are the place to grow.

| Piece | Built as | Checked by |
|---|---|---|
| Derpish | The 30 core words not listed in [`rows/tiers.csv`](rows/tiers.csv), in [`words.csv`](rows/words.csv) and the little voice. | T1 to T10 |
| High Derpish | The shortcut words in `tiers.csv` (each says how it is spelled in core), plus every home's own words from [`expansions.csv`](rows/expansions.csv). A Derpish-only agent asks about a shortcut in voice. | t19: High holds no field's vocabulary |
| Areas | Words, settings and programs live at scopes. An agent's [expansion](rows/expansions.csv) lists the areas it works in, and areas can be shared: Hearth and the Orchard both know the pantry. | T10, [`views/expansions.csv`](views/expansions.csv) |
| Dialect packs | A folder of rows at the pack's own scope ([`packs/food-safety`](packs/food-safety/pack.csv), invented), loaded with `Language(packs=[...])`. It carries terms, including the sense a word has in that field ("fresh": days left, not newly made). It also carries processes and verbs, which are programs: *cold enough* is a verb of the pack, and *safe to give* uses it by name. It carries settings too. It never brings a core word. A pack's verbs are made of Derpish, so they need no new code. | Every check runs with the pack loaded. The pack adds rows only at its own scope, and a pack with core words is refused (t20). |
| A cut for each home | Will (2026-12-18): every Dialect pack comes as its full High Derpish version plus a version for each of the seven homes, so adding dialects sharpens the homes' differences instead of washing them out. [`homes.csv`](packs/ironsworn/homes.csv) gives each home its role in the dialect and the pack words it takes, and its own extra words sit at `<pack scope>/<home>`. In Ironsworn the Workshop checks the dice are fair (*is a fair roll*), the Lantern checks the cap of 10 (*goes past the cap*), Mend settles ties, and Hearth tells the whole table. A tiny agent speaks Derpish plus its own cut (`speaks`, `dialect_for`). Hearth speaks every cut and all of High Derpish. `cut_problems()` makes sure every home has a cut with a role and no two cuts are the same. | t34 |
| Handshake | Before they talk, two agents swap the pack versions they hold. `handshake()` returns the packs to use and the ones to avoid. | t20 |
| Finding packs on its own | Will (2026-12-16): models look for Dialect packs by themselves when they meet an unfamiliar word or a confusing scenario. [`views/pack-shelf.csv`](views/pack-shelf.csv) lists every word, verb, setting and area that each pack on the shelf brings. `find_packs()` looks up words the agent doesn't know, and areas it has never heard of. With `senses`, it also finds a known word that a field uses its own way ("claim"). A tiny agent says which pack it needs, in voice: "I don't get *cold enough* yet. The food-safety pack has it. Big one, can I have it?" `unsure.understand()` does the whole step itself: it finds the pack, loads it only if every check passes, and reads the instruction again. | t23 |
| Being told to go learn | Will (2026-12-16): a bigger agent can tell a smaller one to go and learn something when it sees the version the small one has isn't the best fit for the problem. `advise()` compares what a task needs with what the small one holds (its packs and their numbers, and its tier) and returns what to load, what to update and which High words to learn. `say_advice()` says it in the small one's voice: "Little one, go get the tabletop pack, number 1. Then try *action roll* again." `take_advice()` updates what the small one holds, and after that it says the whole task itself. When nothing is missing: "Little one, you have all you need for *folder for*. Go!" | t24 |
| A kit that comes when needed | Will (2026-12-16): a pack opens only when an agent realizes an ask goes past basic Derpish. Then the whole kit comes in: the words and verbs, plus the screen pieces the pack names in its `ux.csv`. [`packs/electronic-music`](packs/electronic-music/pack.csv) brings *four on the floor*, which hears the pulse in Groovy's own song (the drop has it, the outro doesn't), along with the piano keyboard, the step grid and the mixer. `pull_in(T, ask)` does this in Python. [`views/derpish-learn.js`](views/derpish-learn.js) does it in the browser for the Groovy studio: `DERPISH.understand(text)` names the packs an ask needs, and `DERPISH.learn(pack)` hands over that pack's rows and its kits (`kit:piano-keyboard`). | t25 |
| Personal Derpy grows | Will (same day): when a person names a gap, Personal Derpy grows both its language and its toolkit. `note_gap()` records the gap (a word, or a tool they miss) in append-only `gaps.csv`. Once the person approves it, `grow_personal()` writes it into their own pack: a word goes to its terms, a tool to its `ux.csv`, and their own words go to its lexicon. The pack must pass every check before it is used. | t26 |
| Growing the tiers | Will (same day): the two tiers can grow, in ways that stay Derpy, when concepts are shared among packs, above all working ones. A word's uses and its exceptions don't count. `propose_core()` writes [`views/promotions.csv`](views/promotions.csv): every pattern of two or more steps found in two or more places, either several packs or a pack and the core. Each one names the tier it would join. Three are proposed so far. One is "*field* then *at least*", the question of whether something's value reaches a bar, which the pantry, food safety and Groovy all share. A person or the challenge round accepts a proposal. | t23 |
| Growing from use | Every "I don't get X yet" is written to append-only [`rows/asked.csv`](rows/asked.csv). Once a word has been asked about three times, `propose_words()` proposes it for that agent's own area: a pack row, not a core word. | t20 |
| Code | Each tier and each pack writes out as Python and SQL with the same compiler. All 41 words have Python. SQL so far covers 20 of the 30 Derpish words and none of the High ones: High Derpish is where SQL needs GROUP BY and window functions, which is the next compiler work. A pack's program compiles with its verbs inlined. | t21 |

**A pack for a niche: a gaming group** (Will, 2026-12-16). [`packs/tabletop`](packs/tabletop/pack.csv) carries what a group needs to talk about the rules (`games/tabletop/rules`), to talk in character (`games/tabletop/in character`), or both. Rules talk reads an action roll the way the Blades in the Dark SRD (CC BY 3.0) does, through two verbs of the pack, *is a six* and *is middling*. In-character talk brings the world's words ("claim" there means a filing that you made something first, not a demand for money), the rule that a plan is scored while a journal never is, and a *clerk* skin ("so ruled if ... — so filed."). Both cover two activities that were gaps, playing a tabletop turn and sending a plan in character. They are checked against the campaign module's own rows (t22). A player agent that speaks only Derpish says the in-character rule itself and asks the big one about *keep* in the roll. Not covered yet: a roll with no dice in the action (roll two and take the lower one).

**Packs for a health plan** (Will, 2026-12-17). [`packs/healthcare`](packs/healthcare/pack.csv), [`packs/population-health`](packs/population-health/pack.csv) and [`packs/bi`](packs/bi/pack.csv) speak the Gearwell example ([`data/examples/gearwell`](../../data/examples/gearwell/README.md)), a made-up plan whose members are robots. Will's rule for them: Derpish knows the universal ideas first (values over time, piles, sums, rates: "just math, time and context"), and a pack adds only words and settings. So division, sums in each pile and rates are core words, and the table moves (a range, a slice, counts and amounts by month or slice, an amount per row) are core programs at `tables`. PMPM is a healthcare word for *amount per row by month* on a member-month table; the BI pack maps Tableau's and Power BI's words and combines core operations for standings and rate comparisons. The healthcare pack also runs the shared `member months` on Gearwell's roster with context rows. What came up on the way is in [findings/rates-and-pmpm.md](findings/rates-and-pmpm.md).

The first pack found a real bug. The parser split "*warmest allowed* (here it is 5) is *warmth* or more" at the "is" inside the note, so the line didn't read back. Arguments are now matched whole.

## Derpish as Python and SQL

Will (2026-12-16): Derpish, with its packs, should translate straight into Python and SQL, and later other languages. That output needn't read like English, but it keeps Derpish's own phrasing wherever it can. So code is one more way of saying the same rows, like the little voice.

- [`rows/targets.csv`](rows/targets.csv) gives each core word a template per language (`word, lang, template, shape, note`). For example, `is one of` is `({1} in {2})` in Python and `({1} IN {2})` in SQL. The `shape` column is where a word meets the code-as-layer thread's `shapes.csv`, so the two share one in-between form rather than keeping two.
- [`compile.py`](compile.py) only walks the step rows and fills the slots. Each program becomes a Python function, with one cached function per step, named after the step and commented with its Derpish sentence. A program that reads one row and gives one value becomes a single `SELECT` (row-level, `sql_kind == "row"`). A program that reads a table of rows and gives one summary value (`sql_kind == "table"`) or an ordered list of scalars (`sql_kind == "list"`) through `each`, `keep`, `without repeats`, `in order of`, `not in`, `count`, `count where`, `count different`, `any where`, `every where`, `first of`, `last of`, `smallest of`, `largest of`, `add up`, `running total`, `held when`, or `unsure as` also becomes a single SQLite `SELECT` (e.g. `most live` at `music/groovy`, `back after ambulance` at `healthcare/returns/intake`, checked BI customer retention, and the `ledger` pack's `running balances`, `ever overdrawn`, and `closing balance`). Context turns into literals, fields into quoted columns, and a scope's own settings choose the columns.
- SQLite queries that read dates or take the previous day return `answer` and `hold_reason`. A rejected date gives a NULL answer and the first applicable reason. Success gives a NULL reason. Other queries keep their single column. The `sql reason` rows take the same arguments as the SQL word followed by its result. Only ISO parsing is supported. SQLite quotes the input with `quote()`, so apostrophes and control characters can display differently from Python's `repr()`.
- **SQLite parity boundary (B35):** SQLite resolves column names case-insensitively (`Person` silently binds `person`) and coerces typed columns on insert (`TEXT` turns `0` into `"0"`, `NUMERIC`/`INTEGER` and non-`STRICT` `ANY` turn `"01"` into `1`, which cannot be recovered after storage). Use `sql_fields()` / `sql_table_problems()` / `check_sql_table()` (via `PRAGMA table_xinfo` / `PRAGMA table_list`) to verify exact case-sensitive column names and raw staging (untyped columns or `STRICT ANY`) before running generated SQL. When rebuilding or copying a `STRICT ANY` staging table, preserve the `STRICT` flag (`PRAGMA table_list.strict`) and compare `typeof(col)` and exact `COLLATE BINARY` values against the source before counting; casting coerced values back to `TEXT` cannot recover them, so restage from the original if changed.
- **Source order contract (B35):** Table-level operations that depend on input order (`in order of` ties, `first of`, `last of`, `without repeats`, `add up`, `running total`, first-hold selection) and row-level queries use `src.rowid` by default, which matches input order only on plain rowid tables loaded sequentially without explicit `rowid` overrides. An unread declared column named `rowid` (any case, e.g. `RoWiD`) shadows SQLite's implicit `rowid`, views and `WITHOUT ROWID` tables have no implicit `rowid`, and a single-column `INTEGER PRIMARY KEY` aliases `rowid` to arbitrary key values. `sql_table_problems()` / `check_sql_table()` resolves unqualified table names in SQLite's exact lookup order (`temp`, `main`, then attached schemas by attachment order), inspects the entire declared schema (including columns the recipe never reads), and uses `PRAGMA index_list` (`origin == 'pk'`) rather than DDL regexes to reject ambiguous staging when `order_col` is omitted. Pass a verified monotonic integer ordinal column via `to_sql(..., order_col="seq")` and `check_sql_table(..., order_col="seq")` for guaranteed stable ties, order-preserving `add up` summation, exact 64-bit `running total` window scans (using base-`10^9` integer limb sums so genuine 64-bit intermediate overflows hold cleanly with `running total outside 64-bit integer range` instead of raising SQLite `OperationalError`, preserving the exact integer subtotal up to the first finite real item before switching to mixed floating-point accumulation, and carrying the first hold/missing/non-numeric/overflow reason forward across subsequent postings), and explicit `ORDER BY` on both direct and layered row queries (while keeping default SQL unchanged when `order_col` is omitted). On connections where attached or temporary schemas change while SQLite statement caching is enabled (`cached_statements > 0`), use `checked_sql()` or `run_sql_table()` (or `to_sql(..., schema=...)`) so preflight and execution stay together and the source `FROM` binds the resolved schema and table as separately quoted identifiers (`"schema"."table"`).
- For dict/JSON sources where per-row key absence differs from explicit `NULL`, check key presence before projecting into a nullable SQL column. Comparisons and set operations pin `COLLATE BINARY` on both sides so `NOCASE`/`RTRIM` columns never merge distinct IDs or period labels. SQL `plus`, `minus`, and `times` hold (`NULL`) two-integer operations iff SQLite's exact result leaves the symmetric signed 64-bit integer range `-(2^63 - 1)..(2^63 - 1)` (checked via `typeof((a op b)) <> 'integer' OR (a op b) < -9223372036854775807`, with zero binary64 rounding threshold), while mixed integer/real and real/real arithmetic stay unchanged. Compare hold status (`answer IS NULL` / `hold_reason IS NOT NULL`) separately from diagnostic display text, since SQLite `quote()` formats blobs (`X'41'`) and floats (`1.0e+20`) differently from Python `repr()`.
- `python compile.py coverage` writes [`views/targets.csv`](views/targets.csv). All 47 programs write out as Python: 46 stand alone, and `middle is covered` only runs inside `member months`, since it reads that program's names. 22 also write out as SQL. The others wait on SQL templates for `with`, `count`, `each`, `total of`, `days from`, `held when` and the group words, or they give more than one value.
- The first word that comes from the code-as-layer shapes is `rows of file` (their P002, key `py-367fa9b38584` in the `shape` column). Their T010 "now as UTC timestamp" stays out of the core: a Derpish program gives the same answer every time it runs, so today's date comes in as a context row, never from the clock.
- Test t21 runs the written Python on real inputs (stage-A eligibility and claim lines, the returns twin, the door's files, calendar days) and gets 430 of 430 answers the same as the interpreter. It also runs the written SQL in SQLite for four programs. Changing one template row breaks it.

```
python modules/derpish/compile.py python "folder for" --scope door
python modules/derpish/compile.py sql "came by ambulance" --scope "healthcare/returns/any leg"
python modules/derpish/compile.py coverage
```

## Try it

```
python modules/derpish/derpish.py explain "stay money by month" --scope "healthcare/east calder/claim lines"
python modules/derpish/derpish.py distinguish "stay money by month" "stay money to first month" --scope "healthcare/bluebonnet/claim lines" --space lines
python modules/derpish/derpish.py nests
python modules/derpish/unsure.py returns
python modules/derpish/derpish.py check
python modules/derpish/test_derpish.py
```

## Decision forks

Eight decisions are recorded in [`modules/forks`](../forks/README.md): `tongue-form` (step rows, chosen; English-as-source tried and saved), `tongue-context` (scope chain, chosen; wording-only context saved), `tongue-core` (house lexicon, chosen; Basic English saved), `tongue-name` (our human picked Derpish on 2026-12-13; Tongue, Plainspeak and Rowspeak stay saved) `tongue-backwards-line` (hold, chosen after sharing out over no days lost money silently) and `tongue-collisions` (scopes, then ask; one merged vocabulary saved until the refine proposals show agreement), `tongue-scenario-search` (breadth-first, chosen; best-first, playouts and a model proposing moves saved) and `tongue-slices` (exact round-trip pairs, chosen; paraphrases saved). `tongue-tiers-two` chose Derpish plus High Derpish, with field words in packs; the earlier tiny/mid/fancy split is saved. `tongue-code` chose template rows per word and language; a hand-written generator, going through the code-as-layer shapes, and model translation are saved.

## Next

- Derpish as binary (fork, [findings/bits-findings.md](findings/bits-findings.md)): bytecode reads back to the same rows, and bit-planes lowered from [`rows/lowering.csv`](rows/lowering.csv) to [`rows/primitives.csv`](rows/primitives.csv) agree with the interpreter, held rows included (t40). Next: lower keep/group/each pile, and point the primitives at real vector kernels.
- From the chip level (metal thread, 2026-12-18): core now has *larger of*, *both*, *any of*, *out of* (exact shares) and *look up*, a held answer counts as no in *keep*, and date words hold a missing day (t41). Still a candidate: High *the ones where*, a yes plane that keep, count, add up and first of can share.
- From the Gearwell playback (2026-12-18), still to add: *join touching spans* (stays, shifts and bookings all join spans that end the day before the next starts; a program with its settings as rows, likely core), *every feed like this* (one rule said once for a family of feeds, a High shortcut over each), and *same as before* (a file that hasn't changed). *Newest of* landed in High, built on the new core *in order of*, *first of* and *last of* (t35). *Share out* still needs a core way to round down.
- A Studio panel: any measure's definition in words, with its scope and three questions: what could this mean, when would the answers differ (distinguish), and what can I safely do with it. This is the first deliverable the common tongue research proposed.
- Carry the kernel's measures over: the semantic layer's `transform` and `hierarchy_parent` rows could point at Derpish programs, so a measure's explanation is generated from the same rows that compute it.
- Let a word's examples run as its tests (T6 checks that each word has one; the examples aren't executed yet).
- Learn new words from repeated step patterns (the DreamCoder idea in the common tongue research). Each new word must earn its place on held-out programs.
