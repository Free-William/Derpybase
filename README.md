# DERPYbase

**Big-data tools made it easier to collect, move and query data. The work of deciding what it means still piles up.** What counts as an active customer? Which field can we trust? Why did two reports disagree? When definitions, caveats and fixes have no shared place to live, people and AI assistants keep doing the same detective work.

**DERPYbase gives an LLM a way to take on much of that curation work.** Give an assistant approved sources and a place to record what it finds. It can draft a data dictionary from a spreadsheet and report notes, link each definition to its source, propose mappings and checks, and bring the contradictions to a person for a decision. Routine checks can run as rules. Approved definitions and decisions stay available for the next import, report or assistant.

## See it: DERPYbase Studio

**One semantic layer, many views.** On this dashboard, a cost-by-category Sankey stacked through time (scroll the months and each period's flow moves forward), PMPM bars by payer, and tables by payer and age band are all built from the same rows. Each tile names the surface that served it and the report cutoff. Each also says what it left out: "3 held, not in totals", or "partial" where a payer's numbers aren't complete.

![DERPYbase Studio's dashboard: a cost-by-category Sankey layered through time, PMPM bars by payer, and tables by payer and by age band. Each tile shows its source surface, the report cutoff, how many held claims it left out of totals, and its Power BI and Tableau fallback status](docs/images/semantic-dashboard.png)

**Every field knows what it means.** Point at PMPM and Studio shows:
- its definition, approval and sources;
- the whole-window value, with the 3 held claims kept out of it;
- a monthly sparkline with incomplete months greyed;
- each payer's share;
- the caveat that recent months are understated until they mature.

The lines show which surfaces of the same facts serve the request: wide views, a tall partitioned claim table, a materialised member-month table.

![Studio's build view: shelves for dimensions, measures and filters, wired to the surfaces that serve them, with a stacked bar chart below and a tooltip for PMPM showing its definition, approval, sources, value, held count, sparkline, payer share and maturity caveat](docs/images/semantic-tooltip-measure.png)

> **Status:** these are drafts for team review, built by Claude sessions in a Claude Code cloud container, not the team's sandbox. They're in the open pull requests ([semantic layer](https://github.com/Free-William/derpybase-flagship-test/pull/1), [Power BI and Tableau round trip](https://github.com/Free-William/derpybase-flagship-test/pull/2), [the whole road](https://github.com/Free-William/derpybase-flagship-test/pull/6)). Every number is computed in the page from the invented stage-A files. Studio's AI dashboard builder is scripted, not a live model.

## What it does for you

The store is the part nobody sees. **What you use is everything it makes:**

- **The documents you actually need,** generated from the store whenever you ask, so they never drift apart. Running a tabletop campaign? Character sheets, session recaps, an NPC roster, a faction tracker, a loot ledger, a timeline, and a handout for each player showing only what that character knows. Planning a reunion? One guest list, the caterer's counts, a seating plan. At work? A data dictionary, a definitions page for the meeting, a cleaned spreadsheet with every change listed.
- **Spreadsheets and tables for the tools you already use:** a CSV for Excel or Google Sheets, pages for your wiki or notes app, a file shaped for whatever app you import into. Change one fact in the store and every one of those can be regenerated to match.
- **Answers that show their working.** Ask "who knows the brass key is missing?" or "why are these two totals different?" and the answer points at the rows behind it.
- **An assistant that doesn't quietly make things up.** It answers from what's been recorded and approved, says where each fact came from, and marks anything unsettled as held instead of guessing. A rumour stays a rumour until you confirm it. That's the design aim; the team hasn't measured it yet.
- **A project any assistant can pick up.** The store is the context: save it as a file, hand it to another assistant tomorrow (Claude, ChatGPT, Gemini or another), and it starts from the same facts, decisions and open questions, not from a long chat it has to re-read. In a chat, that file is plain text the assistant keeps by following the rules, not software enforcing them, so [check what it carries](starters/two-meanings.md#save-it-then-hand-it-on) before relying on it. Our own team of three AI families works this way, and each describes what changed for it in the [field notes](field-notes/README.md).

![A cartoon: a small assistant in a big armchair gets a cartridge labelled store.derpy plugged in and says "I know the decisions." Asked "Show me," it answers from the rows: Birch isn't active for Sales, its last order was 3 February, before the 1 April window (rows R6 and R1), and decision D-1 is still open (row R14).](docs/images/i-know-the-decisions.svg)

No downloading kung fu, unfortunately. What a new assistant does get, in one file, is everything your project has already decided, along with the receipts for it.

You don't need to understand the store to get these. Pick a [starter](starters/README.md), paste its prompt, and ask for the document you want.

This repository is an **explorable spec**. Read it, hand it to your AI assistant and try one of the starters, or invent your own. It also holds a deliberately hard, entirely invented healthcare test that puts the pattern under deliberate pressure.

![Many doorways, one store](docs/images/doorways.svg)

> **Status:** a draft design (spec 0.1, merge 5), written by a small team of AI agents and one human, and published as it develops. The design and the starters are **proposed**. In the flagship test, the stage-A decisions and inputs are frozen, the answer key is hash-committed, and the steward's store is built and hash-committed. Codex's primary build is drafted and has had its first sandbox run (its four witnesses pass; its full export is waiting on a fix). The Power BI and Tableau layers haven't started, and nothing has yet run end to end through them. See [STATUS.md](STATUS.md).

> **Using an AI tool that reads only a few files at a time?** Give it one file:
> - [`DERPYBASE-ALL-IN-ONE.md`](DERPYBASE-ALL-IN-ONE.md), for everything (about 80,000 tokens), or
> - [`DERPYBASE-ESSENTIALS.md`](DERPYBASE-ESSENTIALS.md), for the core without the healthcare detail and the full spec (about 35,000 tokens).
>
> Both are generated straight from this repository's files, with a digest for each source.

## Try this in a minute

Two dashboards show **3 active customers**. Ask your AI, “Do Sales and Support agree on who is active? Work through the five invented rows and show me the difference.” [Open the five-row example](starters/two-meanings.md).

Sales counts Aster, Cobalt and Elm because they ordered recently. Support counts Aster, Birch and Elm because their contracts are current. **Same total, different people.** Here's what that looks like once the five rows are in a store:

![Two tiles both say 3 active customers. A table shows each customer's mark under each definition, with the reason; Birch and Cobalt differ. A tooltip on Cobalt shows the rows behind it, including the approved rule that says what a blank means. A decision card asks the owners to adopt one definition or rename one measure.](docs/images/same-total.svg)

Every number names its definition, every mark has a reason, and the reason points at rows. A blank only counts because a rule says what blanks mean. Without that rule it would be held, not guessed. The two measures stay apart until their owners decide. Once approved, the definitions travel with the measures to the next report and the next assistant.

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

First, the whole architecture in one cartoon:

![A cartoon: two astronauts float beside a planet whose surface is made of table rows (a last order, a rule saying what a blank means, a ticket linked to an incident, an open decision, a hold with its reason). One asks, "Wait... it's all rows?" The other, holding a clipboard marked G-1, says, "Always has been."](docs/images/always-has-been.svg)

Customers, definitions, rules, links, decisions, holds and receipts are all rows, read the same way. Facts, definitions and links share one tall store, and holds, decisions and receipts sit beside it. Since even the rules are rows, any number can be followed back to the cells it came from.

The three pictures below are Studio's own pages. They show one real run of the reference kernel over the invented stage-A files of the healthcare flagship, simplified for display. It isn't the flagship build. The same shapes fit card decks, guest lists or a tabletop campaign.

**1. One road, with every step on the record.** Intake, gate, store, two clocks, views and wiki, with the counts from the run:
- 4 files went in, and the gate admitted 3 units, held 1 value and refused 1 whole unit.
- 983 store rows came out, each with two clocks.
- 185 links are rows.
- 201 wiki pages were generated.

Replay steps through the kernel's own receipts in the order the loads were learned. It's a replay of what happened, not a live run. On the right, the gate draws payer → kind of load → outcome. The unit it refused gave 50 reasons and got one verdict: it was rolled back whole, so its receipt is all that remains. The fix arrived as a new batch.

| The road, replayed from the gate's receipts | The gate: admitted, held, refused |
|---|---|
| ![Studio's road page: cards for intake, gate, store, two clocks, views and wiki with their counts; a replay of the gate's receipts in the order loads were learned, including one refused unit; and a comparison of where the semantic layer lives in BI tools and in DERPYbase](docs/images/pipeline-replay.png) | ![Studio's gate page: every admission attempt with its numbered receipt, a Sankey from payer to kind of load to outcome, and the refused East Calder eligibility unit with its 50 reasons and its rollback](docs/images/pipeline-gate.png) |

**2. Two clocks on anything that can change:** when it was true, and when we learned it. Pick a report cutoff, and the bars show what the store believed then.
- **Solid:** known at that cutoff.
- **Dashed:** known by the final load.
- **Hatched:** a month too recent to be mature.

The runout triangle below shows each service month filling in as later loads arrive. The page checks itself against the kernel's two-clock question at all three cutoffs. A report from back then stays as it was sent, and what changed afterwards sits beside it.

![Studio's store page: what the store believed at each report cutoff, with known, later and immature months drawn differently, a runout triangle of service months by load, and a check that the page matches the kernel at all three cutoffs](docs/images/pipeline-two-clocks.png)

**3. Every hop is a row you can read.** One source row followed end to end:
- the file and its digest;
- the raw cells, with the ones converted under a declared format marked and the raw values kept;
- the gate's steps;
- the store rows, with their clocks, approval and origin;
- the link that says this member is the same person as P001, with the rule that made it and its approval;
- every view and wiki page that uses it.

A link the rule can't decide is held, not guessed.

![Lineage in Studio: a source file, one source row with converted cells marked, the gate's receipt, the store rows with their clocks and approval, the same-person link with its rule, and the views and wiki pages that use the row](docs/images/pipeline-lineage.png)

## Make your Power BI and Tableau files from it

Author in Studio, then open the result in the tool your team already uses.
- **Export:** Studio compiles its model to native Power BI and Tableau files. A receipt says, item by item, what travels natively, what falls back to a plainer form and what can't go at all.
- **Import:** an existing model gets an X-ray. Recognised items become Studio fields, opaque formulas are kept verbatim, and unresolved ones are flagged instead of guessed.

**Evidence, as it stands:** the exports are valid against the published schemas. They haven't yet been opened, read or compared in Power BI Desktop or Tableau Desktop, and a native workflow witness is in progress. The page itself lists what's been checked and what hasn't.

![Studio's Power BI and Tableau page: the steps from connect to export; a compatibility receipt for each target with native, fallback and blocked counts and the reason for each item; expected results to check once the files are open; an import X-ray of two invented models; and what has been checked and what hasn't](docs/images/semantic-bi-roundtrip.png)

## Same foundation, another world

The same Studio, the same store rules and the same audience rules run a tabletop campaign, The Saltmere Light. It's an early taste of the second flagship now being planned, the Player's Familiar.
- **Ranking:** a level-up ranks spells by what would have helped in past sessions, each linked to the session that shows it.
- **Labels:** the AI's suggestions are marked as suggestions.
- **Lenses:** here the GM's lens sees secrets the player's lens doesn't.
- **Rules:** rules text comes from SRD 5.2.1 rows, credited.

![Studio's campaign level-up page under the GM lens: spellbook picks ranked by new coverage and by the past sessions where each would have helped, AI suggestions marked, a See Invisibility detail with its SRD 5.2.1 rules text and credit, and filters such as canon only](docs/images/campaign-gm-lens.png)

*Rules text in the campaign example: this work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode. The campaign, characters and links are invented. Draft, in [the campaign pull request](https://github.com/Free-William/derpybase-flagship-test/pull/5).*

The healthcare flagship's own diagrams are in [the tour](docs/01-the-tour.md).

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
