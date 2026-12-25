<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | **Approach** | [Core](core.md) | [Brain Carnival](brain-carnival.md) | [Derpish](derpish.md) | [Studio](studio.md) | [Enterprise](enterprise.md) | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# The approach

**Curate the facts, what they mean and how they fit together once. Generate the view each person or AI needs.**

**Think of it as the timeline where curation won.** Ours kept dropping good ideas (decision tables, catalogs, temporal databases, rule engines) because nobody could keep their meaning, origin and history up. What people need to look up later scattered across policies, procedures, spreadsheets, specs and code, and code, just one kind of documentation, got curated first, so it became the only trusted copy. In the other timeline the building blocks were kept true from the start, and every document, code included, is built from them and checked against them. This page is how that world stores and serves information; [the timeline walk](../modules/timelines/why-hard/README.md#a-second-lens-the-timeline-where-curation-won) lists the standards we're still catching up to.

A claims analyst wants a table. A data steward wants to know who approved the definition of "paid amount". An AI assistant needs to know which figures it can safely add up. All three are asking about the same information. In most shops it gets explained three times, in three places, and the three explanations drift apart. DERPYBase keeps one curated record and draws all three from it.

## Store it once, the way it really is

Everything is a row in one tall table: a fact (claim line L7 paid $120), a definition (what "paid" means and who owns it), a relationship (L7 belongs to claim C9, which belongs to episode E4), a rule (bill kind rolls up to claim form) and a decision (who approved that rule, and when). Each row carries where it came from, when it was true, when it was learned, and whether a named person or policy approved it. Nothing is edited in place: a correction is a new row beside the old one.

<p align="center"><img src="diagrams/data-and-meaning.svg" width="600" alt="The same two values reached two ways. Data relationships: member M1 has claim C9, which has line L7, and the line contains $120 and $175. Metadata relationships: Financial measures holds Paid amount and Allowed amount, which define $120 as paid and $175 as allowed. Both kinds are rows in one store, so either path can be followed."></p>

The part that's easy to miss is that **data and metadata get the same treatment**. A field's owner, its lineage, which calculations use it and which hierarchy it belongs to are rows too, so they can be linked, versioned, approved and queried like any fact. Each kind of link keeps its own meaning: ownership doesn't authorise summing, and lineage doesn't grant access.

## Generate the shape each reader needs

The stored shape and the shape people read no longer have to be the same thing.

<p align="center"><img src="diagrams/one-store-many-views.svg" width="760" alt="One curated store of facts, meaning, relationships and approvals. From it, each reader gets its own shape: a wide table or star for the analyst, a native Tableau or Power BI model for the BI tool, the approval trail for the steward, and a brief of the definitions a task needs for the AI assistant. Each view names the revision it was built from."></p>

| Reader | What they get, drawn from the same rows |
|---|---|
| An analyst | A wide table, or a star schema with the right grain |
| A BI tool | A native Tableau data source or Power BI model, with captions, folders and descriptions |
| A steward | Who defined each field, from which source, approved by whom, and what depends on it |
| An AI assistant | The five definitions a task needs, their sources and the two decisions still open |
| An auditor | Any past moment, as it was believed then |

Each output records the rows and the revision it was built from, so it can be rebuilt, compared or traced back.

<p align="center"><img src="../docs/images/build-tall-to-star.gif" width="560" alt="Typed into Studio's hybrids bench: fold the tall rows up to the star, centred on claims. A member table joins 32 claims worth $65,229. Then: same but one big table, which copies every member column onto each claim row with the same total."></p>

## Hold, don't guess

A gate admits a batch, refuses it whole with its reasons, or holds what it can't place until a person or an approved rule decides. A blank counts only where a rule says how to read it, and a value with no result is never drawn as zero. When two teams mean different things by "active customer", both meanings stay visible and the second can't reuse the first one's name.

Holds also catch problems a total hides. In the semantic layer's tree builder, two cities both labelled Springfield (Illinois $120, Massachusetts $175) become one node weighing $295 with two parents, and the tree is held for review. Give them stable ids and they become two nodes with no conflict. The grand total is $295 both times. **A correct total can hide a wrong identity**, and only the curated key decides which it is.

<p align="center"><img src="diagrams/same-label.svg" width="760" alt="Run A keys cities by their label: Illinois $120 and Massachusetts $175 both point at one Springfield node weighing $295 with two parents, and the tree is held for review. Run B keys them by stable ids IL-001 and MA-001: two nodes, $120 and $175, no conflict. The total is $295 both times."></p>

## Follow a change through

When a fact or a definition changes, its links say what depends on it. `python3 team/project/demo_propagation.py` adds one new evidence row to the project's own store: three outputs change, the dependency index predicted all three, and the brief given to a blind reviewer stays byte-identical. That index covers the project's own pages and briefs today. Across the semantic layer, each field's links show what uses it, and following every kind of link automatically is still being built.

## EAV-like storage, not EAV thinking

A tall table makes people think of entity-attribute-value, and the storage looks alike. The intent is the opposite. Classic EAV put values in a narrow table and left their meaning in application code, report logic and people's heads. DERPYBase keeps the meaning in the data: definitions, relationships, rules, time and approval are rows under one spec, held to the same gate as the facts they describe. The stored form is the truth, and every table, star, BI model, app and AI brief is a view of it.

Clinical research systems got close to this decades ago: [EAV/CR](https://pmc.ncbi.nlm.nih.gov/articles/PMC61391/) (1999) had classes, relationships and class hierarchies, and [i2b2](https://pmc.ncbi.nlm.nih.gov/articles/PMC3000779/) kept observations under a separate ontology. Most architects in the 1990s and 2000s left the richer relationships out on purpose, because keeping them curated cost more than it saved, and a layer of abstractions grew up to make up for what was lost.

## Why now

Both costs have moved.

- **Curation got cheaper.** AI can draft definitions, propose mappings, find duplicates and prepare the exceptions for a person to decide. The person still approves; they no longer type it all.
- **Computing the views got cheaper.** Modern engines and materialised views turn tall rows into familiar wide tables and stars quickly. The reference kernel's store loaded 992,506 rows in about nine seconds.
- **The loop feeds itself.** Better-described data gives AI assistants better context, and better-informed assistants make the next round of curation cheaper. A wrong definition would spread just as efficiently, which is why the gate holds instead of guessing and every proposal waits for approval.

<p align="center"><img src="diagrams/curation-loop.svg" width="440" alt="AI drafts definitions, mappings and joins. A person or an approved rule decides at the gate. More gets defined, so relationships and dependencies become discoverable, so AI gets more relevant, reliable context, so the next round of curation is cheaper and better, and the loop returns to the drafting step."></p>

Three costs are worth measuring separately: curation (review minutes, errors that survive review), computation (refresh time, storage, staleness) and consumption (does each reader get what they need). Speed is a bonus; a fast wrong payment figure is still wrong.

## Applications made of data

Once the meaning lives in the data, an application is mostly data too. Six [apps made of rows](../apps/rowapp/README.md) (a service desk, a work tracker, a finance close, a CRM, a data catalog and an equipment loan desk) are each about 50 lines of CSV on one shared engine: their states, allowed moves, computed fields and views are rows, and their history, audit and replay come with the store. Studio's own workspace layout is rows, a [Groovy](../modules/groovy/README.md) song is rows, and the menu on this page is drawn from rows. Code is for what rows truly can't do.

<p align="center"><a href="diagrams/map.svg"><img src="diagrams/map.svg" width="760" alt="The core in the middle: the kernel (the gate and the store), the spec, the semantic engine and the row-app engine. Above it, Studio and Connect plan with the semantic engine and load through the gate. Below it, AI improvement saves its work as rows, Portable runs the kernel on your own box, and the Playground apps are made of rows on the row-app engine. Each box links to its part."></a></p>

*Every box in [the map](diagrams/map.svg) opens its part.*

![The equipment loan desk shows its own machinery: the status rules as a map of states and allowed moves, then every recorded change as a mark on a time grid, then the desk replays from empty.](../docs/images/row-app-rules.gif)

*One of the row apps drawing its own rules and history from its rows.*

## The same idea, pointed at AI work

An assistant's rules, lessons and decisions are rows too, saved beside the evidence they came from. A fresh assistant reads them and picks up where the last one stopped, and anything it learns waits for approval like any other proposal. That's how this project was built: the [Brain Carnival](brain-carnival.md) has the pieces.

## Where the evidence stops

A field's `hierarchy_parent` names one parent today, so several named hierarchies over the same field need more work. Most checking so far is by one model family. [Proof](proof.md) keeps the full list, and [Why](why.md) gives the reasoning behind each design call.

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [The reference kernel](../kernel/README.md) | The gate and the store in about 860 lines of Python and SQLite, 193 witness checks, 66 deliberate breaks all caught | [Core](core.md) |
| [The spec](../spec/DERPYbase-spec-draft-0.1-merge-5.md) | The whole design, draft 0.1 merge 5; Part 0.1 says which sections a goal needs | [Core](core.md) |
| [Semantic layer engine](../docs/12-the-semantic-layer.md) | Planner, relationships, transposing and result states: every architecture joined by keys, no cubes | [Core](core.md), [Studio](studio.md), [Enterprise](enterprise.md) |
| [Status as rows](../team/project/README.md) | Status, decisions and agent briefs generated from rows; the evidence ladder | [Brain Carnival](brain-carnival.md) |
| [The Brain Carnival in any chat](../docs/07-use-the-ai-workflow-anywhere.md) | The same habits in any chat, with no software at all | [Brain Carnival](brain-carnival.md) |
<!-- parts:end -->
