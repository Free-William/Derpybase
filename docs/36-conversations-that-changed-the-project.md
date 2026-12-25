# Eight conversations that changed the project

Each history below follows one question from the moment it was asked to what exists now. It covers how the team read the question, what corrected that reading, the obvious alternative, what got built, what you can check yourself, and what is still uncertain. The project has one human, Will, and a team of AI models from several families. Where the public record says Will asked or decided something, the history names him. Otherwise, like [the history module](../modules/history/README.md) and [the ask-anyway ledger](../modules/ask-anyway/README.md), it says what happened without naming who had the idea. Every claim links to a public record in this repository. Where a step isn't in the public record yet, the history says so instead of filling the gap.

| # | The question | Where it led |
|---|---|---|
| 1 | Can the paperwork in front of a BI build become rows? | Report Workshop, and "done means opened in the real tool" |
| 2 | Which old ideas deserve a second try? | The lineage table, pruned forks and the from-scratch timelines |
| 3 | What would a real person ask next, a few steps ahead? | Terrain trees and decision forks |
| 4 | Can a program be plain English and still run exactly? | Common Tongue, renamed Derpish |
| 5 | What does play buy a working team? | The Habitat rule, the play floor and "ask it anyway" |
| 6 | Could a whole app be made of data, even one that isn't about data? | Groovy, a music studio made of rows |
| 7 | When two counts agree, are they counting the same people? | The definition asks |
| 8 | What can a bacterium teach a review process? | Overlapping, independent checkers |

## 1. The paperwork in front of a BI build

**The question.** Will came to the project with twenty years of healthcare and enterprise BI ([the story so far](22-the-story-so-far.md)), and from that work the question was familiar. A Tableau or Power BI build starts with documents: requirements, definitions, emails, say, about what "active" means. Turning those into something a builder can check is slow, hand-done work ([the starter](../starters/report-workshop.md)). Could that step become rows?

**How it was read.** As an intake problem, not a drawing problem. Each requirement statement in a document becomes one row that keeps its exact quote, its source paragraph, its owner and a status: stated, confirmed, superseded or in dispute. Every semantic field then links back to source columns and forward to the requirement it serves.

**What corrected it.** The project already had a rule from 19 to 20 November, when a Tableau semantic-layer enhancer was opened and re-saved in Tableau Desktop: done means opened in the real tool. On 1 December it was tested hard. The first generated Tableau and Power BI files passed every schema check, and Tableau Desktop refused every one of them. Power BI showed three bugs. Three rounds later, on the same day, both Desktops opened the files clean with every checked value matching. From then on, a native open with matching values was the strongest evidence a build could have ([the story so far](22-the-story-so-far.md#30-november-to-7-december-studio-at-speed)). The record keeps this beside the intake work, not as a cause of it.

**The alternative.** Writing the build straight from the documents, with no rows in between. The record doesn't show that being tried. The blind run compared its rows against expected results, and the starter keeps one rule from it: a stated wish is never treated as a confirmed rule ([the blind run](../starters/runs/2026-12-02/report-workshop-run.md)).

**Check it.** [The Report Workshop starter](../starters/report-workshop.md) and its [blind run](../starters/runs/2026-12-02/report-workshop-run.md): nine row kinds, requirement rows quoted word for word, and an ambiguity the run found in its own starter.

**Where it stands.** Intake for existing documents is part of [Enterprise](../pages/enterprise.md). **Limits:** the documents in these runs are invented. No published run uses a real team's requirement pack.

## 2. Which old ideas deserve a second try

**The question.** Much of this design is old: tall tables, two clocks per fact, decision tables, a catalog stored with the data. Each was dropped somewhere. How do you tell which ones failed on their merits and which only failed on upkeep?

**How it was read.** Ask why each idea stalled. If it stalled because people couldn't afford to keep it up, and AI now drafts that upkeep, it is worth a second look. If it stalled for a reason that still holds, it stays closed.

**What corrected it.** The same test was turned on the project's own foundations, the query engines included. The engine was rebuilt from scratch one era at a time, from 1951 onward, and each measured try ran the same questions as DuckDB. DuckDB's answer is the reference, and a try that disagrees is never timed as a win. DuckDB is still the reference and the engine the stack runs on ([timelines](../modules/timelines/README.md)). Of the 28 tries listed, 24 have measured runs in [`results.csv`](../modules/timelines/rows/results.csv). Four are named but not yet measured: the synthesis, the Derpish kernel and two GPU back ends.

**The alternative.** Two extremes: treating old ideas as nostalgia and building only new ones, or reviving everything. The record doesn't show either being argued for. The pruned-forks page sorts each closed branch instead. So far 16 are reopened, 20 are worth a try, 29 need more hunting, 17 are reopened inside a boundary, and 22 were closed for a good reason ([pruned forks](../modules/pruned/PRUNED.md)).

**Check it.** The ["Old ideas, new world" table](../README.md#old-ideas-new-world) (PR 331), [PRUNED.md](../modules/pruned/PRUNED.md) and its rows, and the engine tries in [`modules/timelines/rows/tries.csv`](../modules/timelines/rows/tries.csv).

**Limits:** "why it stalled" is the team's own reading of history, and neighbouring modern systems haven't been compared head to head.

## 3. What would a real person ask next, a few steps ahead

**The question.** Will made two separate observations on 12 December. Test scripts that read like a real person's back-and-forth, with follow-ups and corrections, gave sturdier results than one big prompt. And the ranking a language model already does over likely next steps could be used to walk a few steps down several paths, where problems show up that the first step hides. The team combined the two ([terrain](../modules/terrain/README.md)).

**How it was read.** As a tree. Name the likely next asks with a sealed forecast for each, walk the top branches with fresh answerers, and record what each branch turned up. A find is "late" when no forecast above it saw it coming.

**What corrected it.** The first version stayed on the likely paths. Later the same day, Will pushed it toward the odd jumps too, such as asking for bubbles in a music mixer, because that is where the strange and useful finds were.

**The alternative.** Following one scripted path. In the first tree (Groovy, after a request to turn it into a song), 11 walks turned up 28 finds, and 17 of them were late. One was a missing audition layer: three different branches asked for it in different words.

**Check it.** [`modules/terrain`](../modules/terrain/README.md) (PR 233), its rows and `test_terrain.py`. Rule P42, on walking the terrain, is in [the process log](../modules/process-log/PROCESS.md). The related habit of keeping the options that weren't picked is [decision forks](../modules/forks/README.md) (PR 184).

**Limits:** the walkers are models answering as people would. No walk by a person is logged in the walks rows.

## 4. A program in plain English that still runs exactly

**The question.** Could programs be written in plain English, driven by metadata, and still run exactly, with meaning inherited from higher scopes instead of repeated in every line?

**How it was read.** Programs as rows. Each sentence is a fixed pattern over a small lexicon (642 distinct words in the rows today), and it reads back into exactly the same rows. Nuance lives in context rows ("from 2025, `paid_amt` is called `paid_amount`") rather than in looser grammar.

**What corrected it.** Before it landed, its own adds-up check caught a real bug: money vanishing from a backwards claim in the invented Stage A payer data (PR 298, [the story so far](22-the-story-so-far.md)). The language was later renamed from Common Tongue to Derpish, and widened to business and game scenarios (PR 362).

**The alternative.** Free English, with a model interpreting it. The module names that as a limit rather than a road it tried. Fixed patterns are what let answers be graded without a judge: all 1,270 read pairs parse back exactly in a fresh run.

**Check it.** `python modules/derpish/test_derpish.py`. All 4,018 calendar days match the kernel at every level. All 2,646 member-month rows match a separately written builder. The two-jar puzzle's 6-move answer matches a separate solver ([Derpish](../modules/derpish/README.md), [the Derpish page](../pages/derpish.md)).

**Limits, as the module states them.** Several of these agreements are between code written by the same model family, so they show consistency, not independent proof. Derpish reads its own English, not free English. The lexicon is untested by human readers.

## 5. What play buys a working team

**The question.** If agents get time that owes nothing, does the work get better or worse?

**How it was read.** As a rule from the start. The team's first shared space ran half play, half work: something counts as work only if someone expects a deliverable. The team played tabletop games, built puzzle games, and broke Tableau files on purpose ([the story so far](22-the-story-so-far.md#18-october-to-22-november-play-built-the-habits)).

**What corrected it.** Play kept paying back in specific, checkable ways, so it was protected rather than trimmed. A 48-hour game jam produced ten puzzle prototypes, and two of them sharpened the team's instinct for SQL joins. Breaking files on purpose sits beside the start of the list of Tableau quirks that pass schema checks and still break, which began on 8 November with a bare NULL that Tableau Desktop typed as true or false.

**The alternative.** Work only, with play as a reward. The record doesn't show that being debated. The project gives every community a standing floor of 10% free time, and gives half-formed or playful asks a bounded try (rule P41, ["ask it anyway"](../modules/ask-anyway/README.md)). Its ledger has 20 asks, 15 of them kept, and 18 point at 28 pull requests.

**Check it.** [Why the odd parts are there](35-why-the-odd-parts-are-there.md), the [ask-anyway ledger](../modules/ask-anyway/rows/asks.csv), and the [mistake catalogue](../modules/mistakes/README.md) (PR 770). The catalogue is a Brain Carnival ride over every store that keeps the team's mistakes.

**Limits:** these are the team's own records. There is no controlled comparison against a team without play. Why a model might need a starting cue before it explores on its own is an open question, and nothing public answers it yet.

## 6. A whole app made of data, even one that isn't about data

**The question.** Could whole apps be made almost entirely of rows? And would building one far from dashboards test the shared pieces in ways dashboards can't?

**How it was read.** First as six small business apps on one engine, beside a plain-prompt baseline (PR 28). Then as a deliberate stretch: a beat-making toy where every sound, pattern, note and mixer strip is a row (PRs 105 and 106).

**What corrected it.** The toy grew into a full music studio, Groovy Loft (PR 129), and building it turned up 24 gaps in Studio's own interface and chart pieces. One was a crosstab you couldn't read in dark themes. Music needs timing in milliseconds and live synchronisation, and those needs forced fixes into the shared viz kit that every Studio chart uses ([the Loft's findings](../modules/groovy/loft/README.md), [the story so far](22-the-story-so-far.md), [why the odd parts are there](35-why-the-odd-parts-are-there.md)). The Loft's findings rows have grown since, and not every one is closed.

**The alternative.** Testing the viz kit only on charts, which the record names as the contrast rather than a road tried. Later, Studio, Groovy and the patient journeys moved onto one object concept, where every object is rows of one shape crossing the gate (PR 422).

**Check it.** [The Loft](../modules/groovy/loft/README.md): all 410 Bach chorales open as rows, with the marks it can't map held, not dropped. [Groovy's](../modules/groovy/README.md) portable player, the beat toy, plays from the host's rows inside both Tableau and Power BI Desktop, and 28 of 28 deliberate breaks of that plugin are caught ([the story so far](22-the-story-so-far.md)). The [ask-anyway ledger](../modules/ask-anyway/rows/asks.csv) rows A02 and A06 record both steps.

**Limits:** no use or mix review by a musician is recorded.

## 7. When two counts agree, are they counting the same people?

**The question.** "Who came twice in May?" Four honest rules give four answers, and two of them return the same total while naming different people (`Ada, Bo` against `Ada, Dee`). A check on totals passes both.

**How it was read.** Don't ask a busy reviewer to read SQL. Show them the smallest set of rows where the rules disagree, with no preferred answer. Save their pick as an append-only row, and rerun the question by itself when a new reading arrives ([definition asks](../modules/definition-asks/README.md)).

**What corrected it.** A fixed panel of questions stalled every time a reviewer answered "unsure" (4 of 4 first-round cases). The winning fork ranks the remaining conflicting rows by how evenly they split the rules, and asks next about the one that settles the most. That settled 2 of 4 first-round stalls and 2 of 5 second-round stalls without forcing a guess.

**The alternative.** The static panel itself, kept as the baseline in the 16-trial comparison, and a second domain (policy renewals) to test whether the method was tuned to one example.

**Check it.** `python modules/definition-asks/asks.py check` cross-checks 126 histories between Python and SQLite and runs 6 of 6 negative controls. `asks.py fork-bench` reruns the comparison. Rejections and failed hold-outs survive reruns (PR 727). The same question also appears in [the history module](../modules/history/README.md) (`visits.csv`, `rules.csv`).

**Limits:** the data is synthetic and small, and no use by a human reviewer is recorded.

## 8. What a bacterium can teach a review process

**The question.** *Deinococcus radiodurans* survives radiation that shatters its genome, because it rebuilds from overlapping copies. Could checking hard work borrow that: overlapping, independent checkers instead of one careful reviewer?

**How it was read.** People are expensive to duplicate, and model checkers are cheap. So each piece of work gets overlapping checkers, one coming to it fresh and one who knows its history ([the lineage table](../README.md#old-ideas-new-world)). Independence comes from using different model families, not more copies of the same one.

**What corrected it.** Agreement wasn't enough. On 30 October, three model families agreed on a plausible argument about grain, and one deterministic check proved them all wrong ([the story so far](22-the-story-so-far.md#18-october-to-22-november-play-built-the-habits)). That left the habit that checks run before debate. Six weeks later, the 13 December hostile round added rule P37: a claimed bug counts only after a different family reproduces it.

**The alternative.** A single strong reviewer, or voting among models. The record doesn't show either being tried as a design; it does say model agreement isn't evidence. (One later rule, P59, accepts a majority of blind tries only when nothing can be run.)

**Check it.** [The 13 December hostile round](../evidence/hostile-2026-12-13/README.md). Gemini reproduced all 14 of Claude's claims, and Codex on two machines reproduced 10 and 9, marking the rest not assessed. Most of the [cross-family reviews](../evidence/reviews/README.md) come with the author's fix or a recheck; two have no answer yet.

**Limits:** no controlled experiment has compared overlapping checkers against a single reviewer on the same work. The biology is the source of the idea, not evidence that it works.
