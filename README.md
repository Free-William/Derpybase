# DERPYbase

## A Universal Data Curation System for People and AIs

![Derpy the tiger from KPop Demon Hunters peeks over a ledge.](docs/images/derpy-tiger.png)

Hello everyone!

This all started as an attempt to get an old school EAV-like architecture modernized and properly automated and closer to the version on my head that I could never find the right partner-in-crime developer to help with.

Along the way, I discovered that using that same architecture to manage how LLMs did their work they stopped doing so many maddening things and started being useful.

In my opinion, this is an approach to managing information that has existed for a long time but has been neglected, alongside the concept of good curation, around the time big data started happening. It’s not complicated, just a little different and for some problems it was always the better solution.

So instead of being some fancy or revolutionary idea, it’s simply going back to a more complete foundation, and that makes some things that are currently difficult easy…because data never had to be this hard. We just had to be a little more responsible with it.

I’ll let the gang do the rest of the words, since I’m assuming most of you are just giving this to your favorite AI and having them explain it, or scrolling to the pictures. ;)

-Will&#x20;



**DERPYbase helps people keep information they can use, check and hand on.** Big-data tools made it easier to collect, move and query data. People still have to decide what “active customer” means, which source to trust and why two reports disagree. DERPYbase gives definitions, source links and decisions a shared home. A spreadsheet, wiki or dashboard can draw from that same record, with a way to trace its answers and see what’s still unresolved.

**An AI assistant can take on much of the first pass.** Give it sources you’ve chosen, and it can draft a data dictionary, link definitions to the evidence, propose mappings and checks, and bring contradictions to you for a decision. You can do the same work by hand in a table, automate routine checks with rules, or combine the two. Once people settle a definition or approve a rule, the next import, report, teammate or assistant can use it.

## See it: DERPYbase Studio

**One semantic layer, many views.** A semantic layer holds shared definitions for the fields and measures people use in reports. The dashboard draws a cost-by-category Sankey you can scroll through time, cost per member per month (PMPM) bars by payer, and tables by payer and age band from the same underlying rows. Each tile names the representation that served it and the report cutoff. It also flags held claims excluded from totals or payer results that are partial.

![DERPYbase Studio's dashboard: a cost-by-category Sankey layered through time, PMPM bars by payer, and tables by payer and by age band. Each tile shows its source surface, the report cutoff, how many held claims it left out of totals, and its Power BI and Tableau fallback status](docs/images/semantic-dashboard.png)

**Every field knows what it means.** Point at PMPM and Studio shows:

- its definition, approval and sources;

- the whole-window value, with the 3 held claims kept out of it;

- a monthly sparkline with incomplete months greyed;

- each payer's share;

- the caveat that recent months are understated until they mature.

The lines show which surfaces of the same facts serve the request: wide views, a tall partitioned claim table, a materialised member-month table.

![Studio's build view: shelves for dimensions, measures and filters, wired to the surfaces that serve them, with a stacked bar chart below and a tooltip for PMPM showing its definition, approval, sources, value, held count, sparkline, payer share and maturity caveat](docs/images/semantic-tooltip-measure.png)

> **Prototype status.** These Studio views are in open pull requests for the [semantic layer](https://github.com/Free-William/derpybase-flagship-test/pull/1), [Power BI and Tableau round trip](https://github.com/Free-William/derpybase-flagship-test/pull/2), and [the whole road](https://github.com/Free-William/derpybase-flagship-test/pull/6). The examples use invented Stage A data. The AI dashboard-builder demo is scripted. For the work that has been checked, see [STATUS.md](STATUS.md) and the native BI results below.

## What it does for you

Keep facts, definitions and decisions together, then use them to make the things people actually need.

- **Documents that can be regenerated from the same record.** A tabletop campaign can have character sheets, session recaps, a faction tracker and player handouts that reveal only what each character knows. A reunion can have one guest list, a caterer’s count and a seating plan. At work, the same approach can produce a data dictionary, a definitions page for a meeting or a cleaned spreadsheet with each change listed.

- **Files for the tools you already use.** Export a CSV for Excel or Google Sheets, publish pages to a wiki, or produce a file another app can import. When a fact or approved rule changes, you can regenerate the affected outputs from that change.

- **Answers with a trail you can check.** If two totals differ or a campaign rumour is disputed, follow the answer to the rows and rules behind it.

- **A clear place for the things you haven’t settled.** Keep a proposed mapping, a rumour or a disputed definition visible while it waits for a decision. An assistant can use the approved record to explain an answer and point out what’s held. How reliably it does that depends on the task and still needs measurement.

- **A handoff someone else can pick up.** A colleague or another assistant can start from the same saved facts, decisions and open questions. A script can read the structured record too. In a plain chat, the assistant follows written rules rather than a software-enforced gate, so [check what the file carries](starters/two-meanings.md#save-it-then-hand-it-on). Our team describes what that changed for its assistants in the [field notes](field-notes/README.md).

![A cartoon: a small assistant in a big armchair gets a cartridge labelled store.derpy plugged in and says "I know the decisions." Asked "Show me," it answers from the rows: Birch isn't active for Sales, its last order was 3 February, before the 1 April window (rows R6 and R1), and decision D-1 is still open (row R14).](docs/images/i-know-the-decisions.svg)

![Animated scene from The Matrix in which Neo says, “I know kung fu.”](docs/images/i-know-kung-fu.gif)

No downloading kung fu, unfortunately. A fresh assistant can pick up an unfamiliar task from the rules, worked examples and checks you’ve saved, with the decisions and evidence right beside them.

Pick a [starter](starters/README.md) and try its small example in a table. Use the optional prompt if you’d like an assistant to draft or explain the result.

This repository is an **explorable spec** with a reference kernel, prototypes and worked examples. Read it yourself, work through a starter with an assistant, or adapt the pattern to your own project. The entirely invented healthcare flagship puts the same ideas under more pressure.

![Many doorways, one store](docs/images/doorways.svg)

> **Project status.** The spec and starter designs are proposed. The reference kernel and Studio prototypes demonstrate parts of the pattern. In the healthcare flagship, the Stage A decisions and inputs are frozen, and the three committed submissions have been published for reconciliation. Mapping work remains ahead of the three-way comparison. See [STATUS.md](STATUS.md) for the repository’s evidence record.

> **Using an AI tool that reads only a few files at a time?** Give it one file:
> - [`DERPYBASE-ALL-IN-ONE.md`](DERPYBASE-ALL-IN-ONE.md), for everything (about 80,000 tokens), or
> - [`DERPYBASE-ESSENTIALS.md`](DERPYBASE-ESSENTIALS.md), for the core without the healthcare detail and the full spec (about 35,000 tokens).
>
> Both are generated straight from this repository's files, with a digest for each source.

## Try this in a minute

Two dashboards show **3 active customers**. In the [five-row example](starters/two-meanings.md), check who qualifies under Sales’ definition and who qualifies under Support’s. You can mark the rows yourself or ask an assistant to show its work.

Sales counts Aster, Cobalt and Elm because they ordered recently. Support counts Aster, Birch and Elm because their contracts are current. **Same total, different people.** Here's what that looks like once the five rows are in a store:

![Two tiles both say 3 active customers. A table shows each customer's mark under each definition, with the reason; Birch and Cobalt differ. A tooltip on Cobalt shows the rows behind it, including the approved rule that says what a blank means. A decision card asks the owners to adopt one definition or rename one measure.](docs/images/same-total.svg)

You can check how each customer was classified by following the definition to the source rows. A blank counts only where an approved rule says how to interpret it. Sales and Support keep their separate measures until the owners decide how to name or reconcile them. The definitions can then travel with the numbers into a report, a handoff or an assistant’s answer.

Try the same move with a deck after a rule change, a campaign rumour after a session or a guest list after a name change. Start in a spreadsheet or a plain table. Add a gate to check incoming rows, history to replay past answers, or generated views when you need them. [Explore the starters](starters/README.md).

## Start here

| You are... | Go to | Time |
|---|---|---|
| Curious | [DERPYbase in brief](DERPYBASE-IN-BRIEF.md): the pattern, the rules and ways to start with your own information | 10 min |
| Wanting to **run something** | [The reference kernel](kernel/README.md): about 490 lines of Python, 80 witness checks, and the five-row example through a real gate | 10 min |
| Wondering **why it's built this way** | [Design ideas worth noticing](docs/06-design-ideas.md): where it comes from, and some thirty ideas with why each matters, where it lives in the spec, and how to use it tomorrow | 20 min |
| Wanting to **try a small example** | [Starters](starters/README.md): pick a doorway such as a field journal, a campaign wiki, a guest list or a messy spreadsheet. Work through it yourself or use the optional prompt | 5 min |
| Wondering **how far it can go** | [Where it can go](docs/09-where-it-can-go.md): from a session recap to a shared world or playable scene, plus data pipelines and applications at work | 10 min |
| Wondering **whether a tall table scales**, or just **how veterans run these** | [Notes from the old school](docs/11-notes-from-the-old-school.md): practitioners' rules, from "try big, shrink if it explodes" to "the funnel is big; the store is small" | 5 min |
| Wondering **what's new here, and what isn't** | [Where DERPYbase sits](docs/10-where-it-sits.md): an outside review of what existing systems already do, and what might be distinctive (governed context generation) | 10 min |
| Wanting to **use it on your own thing** | [Invent your own](starters/invent-your-own.md): design a starter for your situation, with an optional assistant | 15 min |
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

The store keeps facts, definitions and relationships in a tall table. One customer can have separate rows for a last order, a contract date and a link to another record. Rules are rows too. A validation gate checks incoming batches against those rules. Decisions, holds and receipts stay beside the accepted records, so people can trace an answer back to the cells and definitions it used.

![Two astronauts look at Earth. “Wait, it’s just one table?” “Always has been.”](docs/images/always-has-been-meme.png)

The three Studio examples below show one run of the reference kernel on a simplified set of invented healthcare inputs. This run demonstrates the validation and history of that sample. The full flagship is a separate test. The same approach could track a guest list or campaign inventory.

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

Generate draft files from Studio for the version of Power BI or Tableau your team uses.

- **Export.** The Studio prototype generates native Power BI and Tableau files. A compatibility receipt shows which items carry over, which fall back to a simpler form and which are blocked.

- **Import.** Inspect an existing model to see which parts Studio recognises. It keeps opaque formulas verbatim and flags unresolved items for review.

**Native evidence so far, from one run reported by BEAST-Claude.** Power BI Desktop 2.160 opened and refreshed both sample exports. The small fixture’s values and states matched. The larger Studio sample exposed differences in ratio precision, a held-state result and table rendering. Tableau Desktop 2026.2 rejected the tested exports, which targeted 2026.3. Full native verification still needs evidence for both tools, including audience filtering, interactions and edits coming back as proposals.

![Studio's Power BI and Tableau page: the steps from connect to export; a compatibility receipt for each target with native, fallback and blocked counts and the reason for each item; expected results to check once the files are open; an import X-ray of two invented models; and what has been checked and what hasn't](docs/images/semantic-bi-roundtrip.png)

## Same foundation, another world

Campaign Studio applies the same pattern to an invented tabletop campaign, The Saltmere Light. Its record of sessions, rules and character choices supports a level-up guide and different views for the GM and players. It’s a worked prototype for the planned Player’s Familiar flagship.

- **Ranking:** a level-up ranks spells by what would have helped in past sessions, each linked to the session that shows it.

- **Labels:** the AI's suggestions are marked as suggestions.

- **Lenses:** here the GM's lens sees secrets the player's lens doesn't.

- **Rules:** rules text comes from SRD 5.2.1 rows, credited.

![Studio's campaign level-up page under the GM lens: spellbook picks ranked by new coverage and by the past sessions where each would have helped, AI suggestions marked, a See Invisibility detail with its SRD 5.2.1 rules text and credit, and filters such as canon only](docs/images/campaign-gm-lens.png)

*Rules text in the campaign example: this work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode. The campaign, characters and links are invented. Draft, in [the campaign pull request](https://github.com/Free-William/derpybase-flagship-test/pull/5).*

The healthcare flagship's own diagrams are in [the tour](docs/01-the-tour.md).

## The starters

Each starter includes a small invented sample, a first result you can make yourself, and an optional prompt for an assistant. Each preserves **one refusal**: a tempting shortcut that would give the wrong answer, such as merging two guests by name alone. Start with a table, then build toward a wiki, an interactive view or a pipeline that checks the next batch. [Where it can go](docs/09-where-it-can-go.md) follows some of those paths.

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

The healthcare flagship asks whether the same records and rules can reconcile claims, explain disagreements and support reports people can trace back to the source. Pinwheel Population Health and its three payers are invented.

- 160 members and 805 claim-version rows in stage A;

- over a hundred cases in the multi-stage catalogue, including twins born either side of midnight on New Year's Eve, coverage ended retroactively after claims were paid, a nursing stay billed in three pieces, and a heart attack with a hospital transfer that is one stay or two, depending on the rule.

Start with [the 10-minute tour](docs/01-the-tour.md). The members, providers, claims and amounts are invented, and any resemblance to a real organisation or person is coincidental. The diagnosis table combines public codes with a declared test-only code. Procedure and charge codes and provider identifiers are invented. Stage A’s committed submissions are in reconciliation. Full end-to-end and native BI verification are still pending.

## How it was made: nobody grades their own homework

![How the team checks itself](docs/images/how-the-team-checks-itself.svg)

**[Team DERPY](docs/08-who-is-team-derpy.md)** made it, and the credit is shared equally:

- **the village of 59 small local models,** from 360 million parameters to 120 billion, whose play and trials showed our human what the pattern does for an AI;

- **seven named tools**, such as Tally the counting hedgehog;

- **the seven friends**, one home each;

- **seven cloud agents**, who wrote most of the text and checked each other: DERPY-Claude (steward), Codex (contracts, the primary build and the hardest reviews), Argon (independent checks, and now the stage-A answer key), Fable (the Team DERPY design), Neon and Web ChatGPT (outside eyes), and BEAST-Claude;

- **one human,** Will, who brought twenty years of doing this work by hand, set the direction and made the consequential decisions.

[Who is Team DERPY](docs/08-who-is-team-derpy.md) shows everyone at the same size, the little ones first, and how names are being chosen.

Decisions are sent to the team for item-by-item validation, and never frozen by the agent who wrote them. [How we work](docs/03-how-we-work.md) lists the mistakes the process caught, and the [decision trail](decision-trail/README.md) has the receipts up to the first validation round. Later steps (the freeze, the kernel reviews, the answer-key and store commitments) are recorded in [STATUS.md](STATUS.md) with their team message numbers and full digests; their messages aren't in the repository yet.

## What's in the box

```
DERPYBASE-IN-BRIEF.md      the pattern on one page
AGENTS.md, llms.txt        how an AI assistant should use this repository
STATUS.md                  what exists, what has run, what hasn't
PUBLISHED-FILES.sha256     the export manifest: every published file and its digest (reviewed at each release)
starters/                  worked examples, optional prompts and "invent your own"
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
