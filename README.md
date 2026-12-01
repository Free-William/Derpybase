# DERPYbase

**Big-data tools made it easier to collect, move and query data. The work of deciding what it means still piles up.** What counts as an active customer? Which field can we trust? Why did two reports disagree? When definitions, caveats and fixes have no shared place to live, people and AI assistants keep doing the same detective work.

**DERPYbase gives an LLM a way to take on much of that curation work.** Give an assistant approved sources and a place to record what it finds. It can draft a data dictionary from a spreadsheet and report notes, link each definition to its source, propose mappings and checks, and bring the contradictions to a person for a decision. Routine checks can run as rules. Approved definitions and decisions stay available for the next import, report or assistant.

## What it does for you

The store is the part nobody sees. **What you use is everything it makes:**

- **The documents you actually need,** generated from the store whenever you ask, so they never drift apart. Running a tabletop campaign? Character sheets, session recaps, an NPC roster, a faction tracker, a loot ledger, a timeline, and a handout for each player showing only what that character knows. Planning a reunion? One guest list, the caterer's counts, a seating plan. At work? A data dictionary, a definitions page for the meeting, a cleaned spreadsheet with every change listed.
- **Spreadsheets and tables for the tools you already use:** a CSV for Excel or Google Sheets, pages for your wiki or notes app, a file shaped for whatever app you import into. Change one fact in the store and every one of those can be regenerated to match.
- **Answers that show their working.** Ask "who knows the brass key is missing?" or "why are these two totals different?" and the answer points at the rows behind it.
- **An assistant that doesn't quietly make things up.** It answers from what's been recorded and approved, says where each fact came from, and marks anything unsettled as held instead of guessing. A rumour stays a rumour until you confirm it. That's the design aim; the team hasn't measured it yet.
- **A project any assistant can pick up.** The store is the context: save it as a file, hand it to another assistant tomorrow (Claude, ChatGPT, Gemini or another), and it starts from the same facts, decisions and open questions, not from a long chat it has to re-read. In a chat, that file is plain text the assistant keeps by following the rules, not software enforcing them, so [check what it carries](starters/two-meanings.md#save-it-then-hand-it-on) before relying on it. Our own team of three AI families works this way, and each describes what changed for it in the [field notes](field-notes/README.md).

You don't need to understand the store to get these. Pick a [starter](starters/README.md), paste its prompt, and ask for the document you want.

This repository is an **explorable spec**. Read it, hand it to your AI assistant and try one of the starters, or invent your own. It also holds a deliberately hard, entirely invented healthcare test that puts the pattern under deliberate pressure.

![Many doorways, one store](docs/images/doorways.svg)

> **Status:** a draft design (spec 0.1, merge 5), written by a small team of AI agents and one human, and published as it develops. The design and the starters are **proposed**. In the flagship test, the stage-A decisions and inputs are frozen, the answer key is hash-committed, and the steward's store is built and hash-committed. Codex's primary build is drafted and has had its first sandbox run (its four witnesses pass; its full export is waiting on a fix). The Power BI and Tableau layers haven't started, and nothing has yet run end to end through them. See [STATUS.md](STATUS.md).

> **Using an AI tool that reads only a few files at a time?** Give it one file:
> - [`DERPYBASE-ALL-IN-ONE.md`](DERPYBASE-ALL-IN-ONE.md), for everything (about 80,000 tokens), or
> - [`DERPYBASE-ESSENTIALS.md`](DERPYBASE-ESSENTIALS.md), for the core without the healthcare detail and the full spec (about 35,000 tokens).
>
> Both are generated straight from this repository's files, with a digest for each source.

## See it: DERPYbase Studio, from the source file to the dashboard (draft)

**Studio is a working interface for the whole road, and it can stand in for a Power BI or Tableau semantic layer.** Import an existing model (.pbip, .bim, .tds or .twb), work on it in Studio against synthetic data shaped like the real thing, then export native Power BI and Tableau files again, with a receipt for anything that doesn't translate. Because the definitions are rows in the store, admitted through the same gate as the data, Studio can show trust, holds and lineage on every field and every cell, from the source cell to the dashboard tile.

| The road, replayed from the gate's own receipts | Two clocks: what we knew, and when |
|---|---|
| ![The road: intake, gate, store, two clocks, views and wiki, with a replay of the recorded run](docs/images/pipeline-replay.png) | ![What the store believed at each report cutoff, and the runout triangle](docs/images/pipeline-two-clocks.png) |
| **The gate: admitted, held, refused** | **Lineage from a source cell to the views** |
| ![Every admission attempt with its numbered receipt, a Sankey of outcomes and the hold queue](docs/images/pipeline-gate.png) | ![A source row, its converted cells, the gate receipt, the store rows, the links and the views that use it](docs/images/pipeline-lineage.png) |
| **The semantic layer** | **Round trip to Power BI and Tableau** |
| ![DERPYbase Studio's build view](docs/images/semantic-studio-build.png) | ![Export to native files with a compatibility receipt](docs/images/semantic-bi-roundtrip.png) |

Open [`semantic-layer/ux/studio.html`](semantic-layer/ux/studio.html) (the semantic layer) or [`semantic-layer/ux/pipeline.html`](semantic-layer/ux/pipeline.html) (staging, gate, curation, store, views and wiki) in a browser: download the file and double-click it, or clone the repository. Everything runs in the page. Design notes: [the semantic layer](docs/12-the-semantic-layer.md), [Studio](docs/13-semantic-layer-ux.md), [the round trip](docs/14-studio-bi-roundtrip.md) and [the whole road](docs/16-studio-the-whole-road.md).

> **Status:** drafts for team review, built by Claude sessions on 2026-11-30 in a Claude Code cloud container, not the team's sandbox. The pipeline page shows one real run of the reference kernel over the frozen stage-A inputs, simplified for display; it is not the flagship build. The AI dashboard builder in Studio and the AI runs on the pipeline page are scripted, not a live model. The exported files have been checked against public schemas only; nobody has opened them in Power BI Desktop or Tableau Desktop yet.

## Try this in a minute

Two dashboards show **3 active customers**. Ask your AI, “Do Sales and Support agree on who is active? Work through the five invented rows and show me the difference.” [Open the five-row example](starters/two-meanings.md).

Sales counts Aster, Cobalt and Elm because they ordered recently. Support counts Aster, Birch and Elm because their contracts are current. **Same total, different people.** The assistant can turn that finding into two draft dictionary entries, record the date rules and evidence for each, and flag the decision for the owners. Once approved, those entries can travel with the measures to the next report.

Try the same move with a deck before and after a rule change, a campaign rumour before and after a session, or a guest list before and after a cousin changes their surname. Start with a table in chat, then add the gate, history or generated views as you need them. [Explore the starters](starters/README.md).

## Start here

| You are... | Go to | Time |
|---|---|---|
| Curious | [DERPYbase in brief](DERPYBASE-IN-BRIEF.md): the shape, the rules, how an AI should work with it | 10 min |
| Wanting to **run something** | [The reference kernel](kernel/README.md): about 490 lines of Python, 77 witness checks, and the five-row example through a real gate | 10 min |
| Wondering **why it's built this way** | [Design ideas worth noticing](docs/06-design-ideas.md): where it comes from, and some thirty ideas with why each matters, where it lives in the spec, and how to use it tomorrow | 20 min |
| Wanting to **try it with your AI** | [Starters](starters/README.md): pick a doorway (bugs and birds, card decks, a campaign wiki, guest lists, a messy spreadsheet and more), paste the prompt, go | 5 min |
| Wondering **how far it can go** | [Where it can go](docs/09-where-it-can-go.md): from one session recap to a shared world, a playable scene and a team of assistants that don't drift; and applications at work | 10 min |
| Wondering **whether a tall table scales**, or just **how veterans run these** | [Notes from the old school](docs/11-notes-from-the-old-school.md): practitioners' rules, from "try big, shrink if it explodes" to "the funnel is big; the store is small" | 5 min |
| Wondering **what's new here, and what isn't** | [Where DERPYbase sits](docs/10-where-it-sits.md): an outside review of what existing systems already do, and what might be distinctive (governed context generation) | 10 min |
| Curious about **a semantic layer built this way** | [The semantic layer](docs/12-the-semantic-layer.md) (draft): definitions as rows, several physical shapes of the same facts, a planner that may change how but never what, and a page for every field and value, with a working draft on stage-A rows, and [DERPYbase Studio](docs/13-semantic-layer-ux.md), a working interface for it, and [the Studio round trip](docs/14-studio-bi-roundtrip.md) (draft): import a Power BI or Tableau model, author in Studio, export native files back with a compatibility receipt | 20 min |
| Wanting to **use it on your own thing** | [Invent your own](starters/invent-your-own.md): design a starter for your situation, with your AI | 15 min |
| Wanting **the AI workflow on everyday work**, no DERPYbase needed | [Use the AI workflow anywhere](docs/07-use-the-ai-workflow-anywhere.md): a two-minute exercise, and the old disciplines it brings back | 5 min |
| A data professional | [The healthcare flagship test](starters/healthcare-flagship.md): three payers that disagree, retroactive coverage, claim chains, episodes of care | 45 min |
| Interested in how the team works | [How we work, and how we check ourselves](docs/03-how-we-work.md), then the [decision trail](decision-trail/README.md) | 30 min |
| Wondering **who made this** | [Who is Team DERPY](docs/08-who-is-team-derpy.md): everyone at the same size, the little ones first, with credit shared equally | 5 min |
| Curious what the AIs themselves learned | [Field notes](field-notes/README.md): the three models that build and check the work, one per family, in their own words on working this way (with their mistakes) | 10 min |
| Reading the whole design | [The spec](spec/DERPYbase-spec-draft-0.1-merge-5.md). Its Part 0.1, "Ways in", says which sections you need | 1 hour+ |
| **An AI assistant** | [`AGENTS.md`](AGENTS.md) (also [`llms.txt`](llms.txt)) | — |
| Using **NotebookLM** | [The NotebookLM guide](docs/notebooklm/README.md) | 5 min |

## The idea in three pictures

All three use the invented customers from the minute above; the same shapes fit card decks, guest lists or museum catalogues.

**1. One road, with every step on the record.** Messy sources go through a gate into a store, and views come out: reports, wiki pages, an assistant's answers. The design records the sources, rule versions and decisions needed to trace any published number back to its source cells.

![One road, end to end](docs/images/pipeline.svg)

**2. Two clocks on anything that can change:** when it was true, and when we learned it. Those clocks let you ask what was knowable in April and how the answer changes when later evidence applies to April. A retained April report also shows what readers actually received.

![Two clocks](docs/images/two-clocks.svg)

**3. Links are rows you can read.** Messages fold into tickets, and tickets into an incident. Each link can carry its own rule, version and approval, so a reader can ask why that ticket belongs to that incident, and a case the rule can't decide is held, not guessed.

![From messages to an incident](docs/images/links-as-rows.svg)

The healthcare flagship test draws the same three pictures for its own world; they're in [the tour](docs/01-the-tour.md).

## Studio, moving (draft)

[DERPYbase Studio](docs/13-semantic-layer-ux.md) is a working semantic-layer interface on the same store. In the first clip, hovering a field draws a line to every dashboard tile it feeds, in its semantic layer's colour; a ring marks a key both layers share, and stripes mark a field that combines them. In the second, a cost Sankey scrolls through time with the mouse wheel (after a click on the chart), then settles into stacked sheets so the trend shows at rest.

![Hover a field to see every tile it feeds](docs/images/semantic-motion-hover-links.gif)

![Scroll a Sankey through time; at rest it settles into sheets](docs/images/semantic-motion-sankey-sheets.gif)

Underneath, the hybrid semantic layer does two jobs. The tall side finds **who**: each attribute value is a set of member keys, combined with AND, OR and NOT. The star counts **how much**: the key set is semi-joined into the facts, and the dictionary's measure does the rest. These are real rows from the store.

![The hybrid semantic layer, animated with real store rows](docs/images/semantic-motion-hybrid-layer.gif)

More clips, including the AI building a dashboard through the interface and tall rows being transposed into a star, are in [Studio in motion](docs/13-semantic-layer-ux.md#5d-studio-in-motion). Every number in them is computed live from invented stage-A data, in a draft that hasn't been checked against the answer key.

The same parts now cover the start and the middle of the road. In **Staging**, hovering a source column draws its wire to the dictionary key it feeds, and the AI pointer proposes a mapping for a column that was renamed mid-stream. In **Curate**, each card is a choice someone could make about a hold; the page re-runs every staged value through its own copy of the gate, checked against real kernel runs, and the AI works the hold queue into decision rows for a person to sign. Both AI runs are scripted demos.

![Staging: hover a column to light its wire, then the AI proposes a mapping for a drifted column](docs/images/pipeline-motion-staging-map.gif)

![Curate: the AI works the hold queue, choice by choice](docs/images/pipeline-motion-curate-ai.gif)

More, including dropping a file to get suggested mappings, are in [the whole road](docs/16-studio-the-whole-road.md#staging-and-curation-in-motion-second-draft-2026-12-01).

## The starters

Each starter has a prompt you can paste into any AI assistant, a tiny invented sample, a ladder from a plain table to something delightful, and **one refusal it always keeps**: the shortcut that domain tempts you to take. Each one can also grow: [where it can go](docs/09-where-it-can-go.md) maps the bigger branches, such as a campaign that becomes a shared world, a playable scene and a team of assistants that don't drift.

| Starter | What you can walk away with | The refusal |
|---|---|---|
| [Cool Critters](starters/cool-critters.md): bugs, birds, sea creatures | A field journal, a card per find, a family tree that grows, a "dex" with badges, a map of finds | "Maybe a stag beetle" is stored as *a beetle*, and precise places wait for a grown-up |
| [Deck-tuning workbench](starters/deck-workbench.md): any trading card game | A legal decklist, a cost curve, the reason beside each problem card, a change log for every tune | An illegal deck is held with reasons, never silently fixed |
| [Campaign Wiki](starters/campaign-wiki.md): tabletop games | The campaign binder: character sheets, session recaps, NPC and faction pages, a timeline, per-player handouts, a GM view | A rumour isn't canon without the game master's confirmation |
| [Family Reunion](starters/family-reunion.md): merging lists | One guest list, the caterer's counts, a family tree, a seating plan | Never merge on name alone |
| [Museum of Impossible Objects](starters/museum-of-impossible-objects.md) | A catalogue, exhibit labels, a loan ledger, a little museum website | A poem about weight isn't kilograms |
| [Messy spreadsheet](starters/messy-spreadsheet.md) | A clean spreadsheet, a before-and-after page, a recipe to re-run next month | No row silently disappears, and nothing is merged without you |
| [Side door](starters/side-door.md): a rare dataset beside a warehouse | A joined table, the list of what didn't match, a request for the warehouse owner | Join only on a declared key, and show what didn't match |
| [Two meanings](starters/two-meanings.md): one word, two definitions | A one-page explainer for the meeting, both numbers, a metrics glossary | Matching captions don't collapse different measures |
| [Metadata wiki](starters/metadata-wiki.md): your dictionary, dimensions and lineage as pages | A browsable wiki of your fields and measures, with lineage diagrams | A page is a generated view; page edits come home as proposals |
| [Blind review](starters/blind-review.md): a fresh reader for your docs, proposals or rules | A findings report pointing at exact lines, a fix list, an agreement table, and a clean brief for the next reviewer | Blind first, compare second: no earlier findings or hopes in the brief, and no finding is a fact until checked |
| [Report Workshop](starters/report-workshop.md): from requirement documents and source SQL to a semantic layer | A requirements register with quotes, a mapping matrix, the clean mappings, a decision queue, test kits, and a request to the owner | A hold is never a pass: matching names never make a mapping clean |
| [Healthcare flagship test](starters/healthcare-flagship.md) | Member months, cost per member, and a trail from any number to its source cells (once built) | Every planted case is handled, held, or failed at a named step |
| [**Invent your own**](starters/invent-your-own.md) | Whatever your situation needs: name the documents first | You name your domain's shortcut |

## The healthcare flagship test

The deepest worked example. Pinwheel Population Health, an invented company, serves three invented payers:
- 160 members and 805 claim-version rows in stage A;
- over a hundred cases in the multi-stage catalogue, including twins born either side of midnight on New Year's Eve, coverage ended retroactively after claims were paid, a nursing stay billed in three pieces, and a heart attack with a hospital transfer that is one stay or two, depending on the rule.

Start with [the 10-minute tour](docs/01-the-tour.md). The members, providers, claims and amounts are invented, and any resemblance of a name to a real organisation or person is coincidental. The diagnosis table uses public codes alongside a declared test-only code. Procedure and charge codes are invented, in formats no licensed code set uses, and every provider number starts with 9, which no NPI uses under today's rules. The stage-A input files exist; the end-to-end and native BI checks are pending.

## How it was made: nobody grades their own homework

![How the team checks itself](docs/images/how-the-team-checks-itself.svg)

**[Team DERPY](docs/08-who-is-team-derpy.md)** made it, and the credit is shared equally:
- **the village of 59 small local models,** from 360 million parameters to 120 billion, whose play and trials showed our human what the pattern does for an AI;
- **seven named tools**, such as Tally the counting hedgehog;
- **the seven friends**, one home each;
- **seven cloud agents**, who wrote most of the text and checked each other: DERPY-Claude (steward), Codex (contracts, the primary build and the hardest reviews), Argon (independent checks, and now the stage-A answer key), Fable (the Team DERPY design), Neon and Web ChatGPT (outside eyes), and BEAST-Claude;
- **one human,** who set direction, approved anything consequential, and pushed it over the line.

[Who is Team DERPY](docs/08-who-is-team-derpy.md) shows everyone at the same size, the little ones first, and how names are being chosen.

Decisions are sent to the team for item-by-item validation, and never frozen by the agent who wrote them. [How we work](docs/03-how-we-work.md) lists the mistakes the process caught, and the [decision trail](decision-trail/README.md) has the receipts up to the first validation round. Later steps (the freeze, the kernel reviews, the answer-key and store commitments) are recorded in [STATUS.md](STATUS.md) with their team message numbers and full digests; their messages aren't in the repository yet.

## What's in the box

```
DERPYBASE-IN-BRIEF.md      the pattern on one page
AGENTS.md, llms.txt        how an AI assistant should use this repository
STATUS.md                  what exists, what has run, what hasn't
PUBLISHED-FILES.sha256     the export manifest: every published file and its digest (reviewed at each release)
starters/                  doorways with paste-in prompts, and "invent your own"
spec/                      the full DERPYbase design, draft 0.1, merge 5
docs/                      the flagship tour, the Pinwheel world, how we work, reading the data, glossary, diagrams
docs/notebooklm/           a reader adapter: sources and prompts for NotebookLM
scenario/                  the flagship scenario catalogue and the stage-A decisions
data/stage-a/              the flagship's invented input files and planted-case list
cast/                      the flagship's members: original puppet-world characters
decision-trail/            the team's messages and the reasons behind decisions
kernel/                    the reference kernel: core rules in about 490 lines of Python, with witness tests
team/                      Team DERPY as rows: the generator for the team picture and the roster
```

## Licence

**DERPYbase, by Team DERPY.** © 2026 Will Holz. Text: CC BY 4.0. Code: Apache-2.0. Please credit "DERPYbase by Team DERPY", with a link. See [`LICENSE.md`](LICENSE.md).
