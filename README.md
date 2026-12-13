<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| **Home** | [Approach](pages/approach.md) | [Core](pages/core.md) | [Studio](pages/studio.md) | [AI improvement](pages/ai.md) | [Portable](pages/portable.md) | [Connect](pages/connect.md) | [Playground](pages/playground.md) | [Proof](pages/proof.md) | [Why](pages/why.md) | [How we work](pages/team.md) | [Start](pages/start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# DERPYBase

## For People and AIs that make mistakes

**Curate facts, definitions, relationships, rules, and approvals once — as rows in one append-only table — and generate every table, BI model, app, and AI brief from those rows.**

A claims analyst wants a wide table. A data steward wants to know who approved the definition of "paid amount". An AI assistant needs to know which figures it can safely add up. Most teams maintain those answers in three or four separate places (warehouse SQL, Tableau/Power BI formulas, ETL scripts, and ephemeral chat logs) that silently drift apart. DERPYBase keeps one curated record behind a strict admission gate — holding ambiguities with a reason instead of guessing — and generates every view from it. When something changes, its links say which outputs to rebuild.

### What one table looks like in practice

Five runnable rows from [`kernel/demo_two_meanings.py`](kernel/demo_two_meanings.py) (synthetic customer sample) — facts, a declared blank, two competing definitions, and a refusal, all in the same append-only store:

| Kind | About | Term | Value / rule | Origin & gate outcome |
|---|---|---|---|---|
| Fact | `Cobalt Studio` | `last_order` | `2026-05-20` | `source=crm` (`observed`) · **admitted** |
| Fact | `Cobalt Studio` | `contract_end` | *(blank)* | `source=crm` (`observed`) · **admitted** as `'no recorded contract'` |
| Definition | `active_customer_sales` | `meaning` | placed an order 1 Apr–report date (inclusive) | `source=owners`, owner: Sales · **admitted** → counts **3** (Aster, **Cobalt**, Elm) |
| Definition | `active_customer_support` | `meaning` | contract hasn't ended by report date | `source=owners`, owner: Support · **admitted** → counts **3** (Aster, **Birch**, Elm) |
| Overwrite attempt | `active_customer_sales` | `meaning` | contract hasn't ended by report date | `source=a dashboard`, same key / new meaning · **refused (one meaning per key), store untouched** |

*Same total (3), different people (Cobalt vs Birch). Cobalt's blank keeps its declared meaning instead of turning into a fake zero, both definitions stay visible side by side, and reusing an existing metric key for a different meaning is refused whole.*

### Find your own way in

| If you are… | First concrete step | Time |
|---|---|---|
| **Checking the architecture yourself** (engineer / architect) | Run `python3 kernel/demo_two_meanings.py` (the 5-row trace above) and `python3 project/demo_propagation.py` (1 evidence row → 3 predicted outputs change, blind brief stays byte-identical) | 2 min |
| **Maintaining Tableau or Power BI** (BI / data lead) | [Open Studio in your browser](https://free-william.github.io/Derpybase/) (nothing to install, nothing uploaded) or pass your own `.tds` / Power BI model through [Your layer in, a better one out](modules/bi-your-layer/README.md) | 2 min |
| **Governing AI assistants** (builder / analyst) | Try [the portable AI workflow](docs/07-use-the-ai-workflow-anywhere.md) in any chat (zero software), or hand your AI [`AGENTS.md`](AGENTS.md) / [`DERPYBASE-ESSENTIALS.md`](DERPYBASE-ESSENTIALS.md) | 5 min |
| **Trying it on your own files** (local, private) | Install [Derpy Home](installer/README.md) (no account, no cloud; nothing loads until you approve) or run one of [11 small starters](starters/README.md) | 5 min |
| **Evaluating scale, rigor, and limits** (skeptic / reviewer) | Jump straight to [What is proven, what isn't, and the scale and stewardship questions](#what-is-proven-what-isnt-and-the-scale-and-stewardship-questions) and [Proof](pages/proof.md) | 3 min |

---

## How the approach works

1. **Store it once, the way it really is.** Every fact, definition, relationship, rule, and decision is an immutable row in one tall table, stamped with where it came from, when it was true, when it was learned, and who or what policy approved it. Data and metadata get identical treatment — a field's owner, lineage, and hierarchy are rows too, versioned and linked like any fact. Corrections sit beside originals; nothing is overwritten in place.
2. **Generate the shape each reader needs.** Storage shape and consumption shape no longer have to match. A wide table or star schema for an analyst, a native Power BI model or Tableau data source for a BI tool, an approval trail for a steward, or a five-definition task brief for an AI — each is projected from the same rows, stamps the revision it was built from, and can be rebuilt.
3. **Hold, don't guess.** An admission gate accepts a batch as an all-or-nothing unit, refuses invalid units whole with reasons, or holds ambiguous inputs until a person or approved rule decides. Missing values never silently become zero, and conflicting definitions cannot overwrite one another.
4. **Follow a change through.** Links record which outputs depended on a changed fact or rule, so only affected outputs rebuild and unrelated outputs stay byte-identical (`python3 project/demo_propagation.py`).

<p align="center"><img src="docs/images/studio-tower.gif" width="560" alt="The tower, built in Studio&#x27;s hybrids bench. Show me how snaps the sentence together one piece at a time: stack up to report columns, coloured by source, one mark per row, drawn as a tower, while the steps list why each piece was chosen. Present then gives the picture the whole screen and Build it replays it: 22,388 intake rows pass the gate (21,897 admitted, 441 refused, 40 repeats, 10 held for a person), collect their tags, and land in one tall table that five reports each read one column of."> <img src="docs/images/always-has-been-meme.png" width="260" alt="Two astronauts look at Earth. “Wait, it’s just one table?” “Always has been.”"></p>

*One run of the [reference kernel](kernel/README.md) on the frozen healthcare-claims sample (Stage A): 22,388 intake rows enter the gate; 21,897 are admitted, 441 refused, 40 repeats skipped, and **10 held for a person** (~0.04%), landing in one table that five reports each read their own slice of ([pipeline script](semantic-layer/ux/pipeline_bridge.py), [how it's built](docs/17-the-whole-architecture.md)).*

## EAV-like storage, not EAV thinking — and why now

**The storage looks like entity-attribute-value. The architecture is the opposite.** Classic EAV dumped values into a narrow table and left their meaning in application code, report formulas, and people's heads — producing unmaintainable queries and silent bugs. DERPYBase puts the meaning *inside* the store under one specification ([the Universal Data Curation System](spec/DERPYbase-spec-draft-0.1-merge-5.md)): definitions, relationships, rules, bitemporal bounds, and approvals pass through the same gate as facts. The tall table is the governed source of truth; wide tables, star schemas, BI models, and apps are disposable views projected from it.

**Why this works now when it failed in the 1990s and 2000s.** Earlier architects (like clinical EAV/CR and i2b2) dropped richer curation because keeping relationships curated cost more than it saved, and projecting readable tables was too slow. Both costs have shifted:

- **Curation got cheaper.** AI and small local models draft definitions, propose mappings and joins, flag duplicates, and prepare exceptions for review. Humans still approve; they no longer type metadata from scratch.
- **View projection got cheaper.** Modern engines materialize wide tables and star schemas from tall rows fast enough for everyday use.
- **The feedback loop compounds — if gated.** Better-curated metadata stops AI assistants from hallucinating joins and definitions, and better-grounded assistants make the next curation pass cheaper. Because a wrong definition would spread just as fast, every proposal stops at the gate until approved.

*[The approach](pages/approach.md) goes deeper: historical EAV/CR and i2b2 context, the Springfield identity test (where a correct total hides a wrong identity), and the three costs we measure separately (curation, computation, consumption).*

## Check it yourself in two minutes

Every core claim runs locally with Python's standard library alone:

```bash
python3 kernel/demo_two_meanings.py                                    # 2 definitions of "active customer": both count 3, different people; overwrite refused
(cd kernel && python3 test_derpybase_mini.py && python3 mutations.py)  # full reference kernel suite (~2 s), then 47 deliberate breaks all caught
python3 project/demo_propagation.py                                    # +1 evidence row -> exactly 3 predicted outputs change; blind brief stays byte-identical
```

![Same total, built in Studio's hybrids bench. Show me how snaps the sentence together, then Present gives the picture the whole screen and Build it replays it: two tiles both say 3 active customers, Sales counting Aster, Cobalt and Elm and Support counting Aster, Birch and Elm. A table of five customers shows why, with Birch and Cobalt marked as the two that differ. Cobalt's blank contract end is traced to row R9 and rule R2, which says a blank means no recorded contract, and a decision card asks the two owners to adopt one definition or rename one measure.](docs/images/studio-same-total.gif)

*The interactive view of [`starters/two-meanings.md`](starters/two-meanings.md): every chart mark traces back to its rows and rules, with a decision card to reconcile or rename.*

## The same store for BI, AI, and row-driven software

### 1. Semantic layer & BI Studio (with native Tableau and Power BI compatibility)

**Author definitions once; use them in Studio, Power BI, or Tableau.** [DERPYBase Studio](pages/studio.md) is a browser-based semantic layer and visual builder on top of the store. Fields snap together only when the join graph allows it (blocking chasm traps rather than guessing), slicers explain when they cannot reach a tile, missing values never draw as zero, and the workspace's own layout is rows guarded by a usability floor against Tableau and Power BI ([adapt](semantic-layer/ux/adapt/README.md)). You can also bring an existing Tableau `.tds` ([bi-improve](modules/bi-improve/README.md)) or Power BI model ([pbi-improve](modules/pbi-improve/README.md)), enrich it in place, and export native files back ([Your layer in, a better one out](modules/bi-your-layer/README.md)).

**[Open Studio in your browser](https://free-william.github.io/Derpybase/)** (nothing to install, nothing uploaded) or [build it yourself](semantic-layer/README.md).

<table><tr>
<td width="50%"><a href="docs/videos/adaptive-people.mp4"><img src="docs/images/adaptive-people.gif" width="100%" alt="Six people, six rooms: the same Studio session as each person likes to work, from the shipped layout to a storybook, a pilot's cockpit and a workshop bench, each building the same answer."></a><br><b>Six people, six rooms.</b> One session, worked the way each person likes (<a href="docs/videos/adaptive-people.mp4">video, 2:26</a>).</td>
<td width="50%"><a href="docs/videos/adaptive-task.mp4"><img src="docs/images/adaptive-task.gif" width="100%" alt="One task changes shape and Studio's tools follow it: the panels that fit the question come forward and the rest step back."></a><br><b>The interface follows the task.</b> As the question changes shape, the tools that fit it come forward (<a href="docs/videos/adaptive-task.mp4">video, 1:32</a>).</td>
</tr></table>

### 2. AI process, shared memory, and small row-models

**Models were never the bottleneck. Process is.** An assistant's allowed sources, numbered checks, refusals, lessons, and decisions are rows in the same store. When a check fails, the run stops at a named step with a receipt instead of improvising; a fresh session reads the saved rows and picks up cold. Everything in this repo was built that way with standard models, and [the portable workflow](docs/07-use-the-ai-workflow-anywhere.md) brings the same habits to any chat with zero software. In sealed [blind-build comparisons](https://github.com/Free-William/Derpybase/pull/53), preferring DERPYBase got roughly three times as many domain rules into finished apps ([process, not models](docs/22-the-story-so-far.md#process-not-models)).

<p align="center"><img src="docs/images/ai-process-memory.gif" width="560" alt="Two sessions and one memory. Session 1 lists the sources it may use, numbers a five-step plan with a check on each step, passes steps 1 and 2, and stops at step 3: East Calder&#x27;s eligibility unit is refused whole with its reasons and nothing admitted. It says what it checked, that it guessed nothing, and what is open. Three rows join the memory beside the rules already there: the refusal&#x27;s receipt, decision D-PIPE-01 (East Calder dates are MM/DD/YYYY, as rule R-DATEFMT-EC declares; keep the raw value), and a proposed lesson. Session 1 ends. A fresh Session 2 reads the 6 rows and says: &quot;I know East Calder&#x27;s date format.&quot; It runs the same plan with the same checks; step 3 gates a new batch, ELIG-A-EC.r2, every step passes, and the lesson still waits for a person."> <img src="docs/images/i-know-kung-fu.gif" width="260" alt="Animated scene from The Matrix in which Neo says, “I know kung fu.”"></p>

**Small custom models are rows too.** [Savant](modules/savant/README.md) reads a warehouse schema and proposes roles, joins, totals, captions, and folders as rows for approval. It is four logistic regressions and a word table stored as ~2,900 rows of weights (trains in ~5 s on CPU). On four committed example models, it found 11 of 13 joins with 0 false positives (plain rules found 1); its first blind test on TPC-DS failed, and that failure stays beside the fix.

### 3. Data-first applications & pattern stress-tests

Once meaning and rules live in rows, code is only what rows cannot express. Six [apps made of rows](apps/rowapp/README.md) (service desk, work tracker, finance close, CRM, data catalog, equipment loan desk) are each ~50 lines of CSV on one shared engine — inheriting history, audit, and replay from the store. The same row-and-gate pattern also drives Studio's workspace layout, [Flows & Patient Journeys](semantic-layer/ux/flow/README.md), and stress-test showcases like [Groovy](modules/groovy/README.md) (a browser music sequencer whose notes and undo history are rows, also running inside Tableau and Power BI) — kept in [Playground](pages/playground.md) so core data tooling stays separate from showcases.

![The equipment loan desk shows its own machinery: the status rules as a map of states and allowed moves, then every recorded change as a mark on a time grid, then the desk replays from empty.](docs/images/row-app-rules.gif)

*An equipment loan desk rendering its own state rules and history directly from its rows.*

---

## What is proven, what isn't, and the scale and stewardship questions

### Proven today (re-runnable or verified in target tools)

- **Reference kernel:** ~650 lines of Python and SQLite; 47/47 deliberate mutations caught; 300 hard `SIGKILL` crashes mid-write with zero store corruption; local scale kit loaded 992,506 rows in ~9 seconds.
- **Native BI round-trips:** Studio exports and all three [Tableau modules](modules/README.md) opened clean in Power BI Desktop 2.160 and Tableau Desktop 2026.2 / 2026.3, matching Postgres to the cent on the fixture and Studio sample.
- **Mutation & independent-review discipline:** 246/246 deliberate breaks caught across the six suites tallied in [the story so far](docs/22-the-story-so-far.md#fast-and-tight); 125 defects found by fresh reviewers who did not write the code (including XSS, a gate bypass, and drill-down leaks) and all 125 fixed.

### Stated plainly: what is NOT proven yet

- **No healthcare flagship result yet.** The healthcare-claims benchmark inputs (160 members, 805 claim-version rows, 100+ planted cases) and decisions are frozen and hash-committed, but its three-way comparison has **not** run yet.
- **Enterprise warehouse scale and concurrency are unproven.** Loading 992k rows into SQLite proves local kernel mechanics, not billion-row analytical query latency, concurrent multi-team editing, or production warehouse throughput.
- **Known modeling gaps.** Today a field's `hierarchy_parent` names a single parent (multiple named hierarchies over one field need more work), automatic cross-layer dependency propagation is only complete on the project's own store (`project/demo_propagation.py`), approval picks need verifiable receipts rather than typed names ([`modules/forks`](modules/forks/README.md)), and most verification so far has been single-family.
- **Failures stay beside wins.** In [our second blind comparison](apps/rowapp/blind2/RESULTS.md), the row-app code-size claim did not hold up and a plain single-file app beat the row-app on click-through richness. When 1,502 passing browser checks said Studio was fine, founder Will Holz opened it, caught five basic usability gaps in one minute, and changed the process ([what went wrong](testing/usability/what-went-wrong.md)). Every claim in [`STATUS.md`](STATUS.md) climbs only as far as its evidence rows carry it ([Proof](pages/proof.md)).

### The stewardship question: won't curating rows create too much review work?

**Honest answer: ongoing human stewardship hours on a messy live domain are not yet measured** — that is what the flagship comparison is built to test. Three concrete mechanisms bound that cost in the design:
1. **Curate once, project everywhere:** approving a definition or join once replaces maintaining separate copies across SQL, Tableau, Power BI, docs, and AI prompts.
2. **Rules clear routine intake; people review exceptions:** in the Stage A kernel run above, 21,897 of 22,388 intake rows admitted automatically, 441 refused cleanly, 40 repeats skipped, and **only 10 rows (~0.04%) held for a person**.
3. **Small models propose, humans approve:** Savant, `bi-improve`, and `pbi-improve` draft metadata rows so stewards confirm or edit proposals instead of authoring definitions by hand.

---

## One map of everything

Each part lives in one place; an offering is simply a list of parts kept as rows (`pages/rows/members.csv`), so shared parts serve multiple offerings without duplication.

<p align="center"><img src="pages/module-map.svg" width="760" alt="The core and five offerings as columns and every part as a row. A dot marks where a part sits; a blue line joins the dots of a part that sits in more than one offering."></p>

| Offering | What it covers |
|---|---|
| **[Core](pages/core.md)** | The rows, the gate, the store, the semantic layer engine, and the viz kit. Small on purpose. |
| **[Studio](pages/studio.md)** | The visual interface, every chart, Flows, and native Tableau / Power BI compatibility. |
| **[AI improvement](pages/ai.md)** | Process, shared memory, small models, and operations for one AI or a team. |
| **[Portable](pages/portable.md)** | Install Derpy Home locally or take the workflow habits into any chat. |
| **[Connect](pages/connect.md)** | Data in and out, open standards, database connectors, and document intake. |
| **[Playground](pages/playground.md)** | Row-apps, Groovy, Campaign Studio, and stress-test showcases kept separate from core tooling. |

Every page shares the top bar: **[Approach](pages/approach.md)** (architecture & trade-offs), **[Proof](pages/proof.md)** (evidence & incidents), **[Why](pages/why.md)** (design decisions), **[How we work](pages/team.md)** (team & process), and **[Start](pages/start.md)** (doorways by time budget).

### Visual gallery (optional tour)

<!-- gallery:start -->
<!-- Drawn from docs/gallery/features.csv by docs/gallery/build_gallery.py. Edit the CSV and rerun; don't edit this block. -->
<p align="center">
<a href="docs/gallery/studio.md#slicers-and-click-to-cross-filter"><img src="docs/gallery/thumbs/studio-slicers.gif" width="128" height="80" alt="Slicers and click to cross-filter" title="Slicers and click to cross-filter"></a>
<a href="docs/gallery/studio.md#crosstab-with-totals-by-meaning"><img src="docs/gallery/thumbs/studio-crosstab.gif" width="128" height="80" alt="Crosstab with totals by meaning" title="Crosstab with totals by meaning"></a>
<a href="docs/gallery/studio.md#zip3-map-with-small-cell-suppression"><img src="docs/gallery/thumbs/studio-map.gif" width="128" height="80" alt="ZIP3 map with small-cell suppression" title="ZIP3 map with small-cell suppression"></a>
<a href="docs/gallery/studio.md#the-ai-builds-a-dashboard-from-words"><img src="docs/gallery/thumbs/ai-builds-a-dashboard.gif" width="128" height="80" alt="The AI builds a dashboard from words" title="The AI builds a dashboard from words"></a>
<a href="docs/gallery/studio.md#the-flows-tab"><img src="docs/gallery/thumbs/flows-tab.gif" width="128" height="80" alt="The Flows tab" title="The Flows tab"></a>
<a href="docs/gallery/studio.md#handoff-loom-built-piece-by-piece"><img src="docs/gallery/thumbs/hybrids-build-loom.gif" width="128" height="80" alt="Handoff loom, built piece by piece" title="Handoff loom, built piece by piece"></a>
<a href="docs/gallery/studio.md#campaign-studio-builds-a-level-up-advisor"><img src="docs/gallery/thumbs/campaign-studio.gif" width="128" height="80" alt="Campaign Studio builds a level-up advisor" title="Campaign Studio builds a level-up advisor"></a>
<a href="docs/gallery/studio.md#layered-energy-flow-of-the-us-one-layer-per-year"><img src="docs/gallery/thumbs/flow-layers.gif" width="128" height="80" alt="Layered energy flow of the US, one layer per year" title="Layered energy flow of the US, one layer per year"></a>
<a href="docs/gallery/studio.md#one-question-changes-shape-and-the-tools-follow"><img src="docs/gallery/thumbs/adapt-task-shape.gif" width="128" height="80" alt="One question changes shape, and the tools follow (in review, PR 146)" title="One question changes shape, and the tools follow (in review, PR 146)"></a>
<a href="docs/gallery/bi-tools.md#see-what-survives-before-you-export"><img src="docs/gallery/thumbs/what-survives-export.gif" width="128" height="80" alt="See what survives, before you export" title="See what survives, before you export"></a>
<a href="docs/gallery/bi-tools.md#tableau-our-semantic-layer-on-your-database"><img src="docs/gallery/thumbs/tableau-on-your-database.gif" width="128" height="80" alt="Tableau: our semantic layer on your database" title="Tableau: our semantic layer on your database"></a>
<a href="docs/gallery/bi-tools.md#our-sankey-inside-power-bi-desktop-cross-filtering-a-native-table"><img src="docs/gallery/thumbs/plugin-in-power-bi.gif" width="128" height="80" alt="Our Sankey inside Power BI Desktop, cross-filtering a native table" title="Our Sankey inside Power BI Desktop, cross-filtering a native table"></a>
<a href="docs/gallery/bi-tools.md#your-tableau-or-power-bi-layer-in-a-better-one-and-a-dashboard-out"><img src="docs/gallery/thumbs/your-layer-dashboard-out.gif" width="128" height="80" alt="Your Tableau or Power BI layer in, a better one and a dashboard out" title="Your Tableau or Power BI layer in, a better one and a dashboard out"></a>
<a href="docs/gallery/pipeline.md#curate-the-ai-works-the-hold-queue"><img src="docs/gallery/thumbs/curate-holds.gif" width="128" height="80" alt="Curate: the AI works the hold queue" title="Curate: the AI works the hold queue"></a>
<a href="docs/gallery/pipeline.md#every-row-drawn-as-itself"><img src="docs/gallery/thumbs/every-row.gif" width="128" height="80" alt="Every row, drawn as itself" title="Every row, drawn as itself"></a>
<a href="docs/gallery/architecture.md#the-tower-built-from-a-sentence"><img src="docs/gallery/thumbs/build-tower.gif" width="128" height="80" alt="The tower, built from a sentence" title="The tower, built from a sentence"></a>
<a href="docs/gallery/architecture.md#the-whole-architecture-the-hourglass"><img src="docs/gallery/thumbs/the-hourglass.gif" width="128" height="80" alt="The whole architecture: the hourglass" title="The whole architecture: the hourglass"></a>
<a href="docs/gallery/modules.md#groovy-inside-studio-one-interface-a-music-workspace"><img src="docs/gallery/thumbs/groovy-in-studio.gif" width="128" height="80" alt="Groovy inside Studio: one interface, a music workspace" title="Groovy inside Studio: one interface, a music workspace"></a>
<a href="docs/gallery/modules.md#many-worlds-built-from-a-sentence"><img src="docs/gallery/thumbs/build-many-worlds.gif" width="128" height="80" alt="Many worlds, built from a sentence" title="Many worlds, built from a sentence"></a>
<a href="docs/gallery/modules.md#a-service-desk-built-in-front-of-you"><img src="docs/gallery/thumbs/row-app-service-desk.gif" width="128" height="80" alt="A service desk, built in front of you" title="A service desk, built in front of you"></a>
<a href="docs/gallery/modules.md#the-dossier-builder"><img src="docs/gallery/thumbs/dossier.gif" width="128" height="80" alt="The dossier builder" title="The dossier builder"></a>
<a href="docs/gallery/modules.md#when-each-country-crossed-the-line"><img src="docs/gallery/thumbs/library-world.gif" width="128" height="80" alt="When each country crossed the line" title="When each country crossed the line"></a>
<a href="docs/gallery/modules.md#derpy-home-install-open-load-a-file"><img src="docs/gallery/thumbs/derpy-home.gif" width="128" height="80" alt="Derpy Home: install, open, load a file" title="Derpy Home: install, open, load a file"></a>
<a href="docs/gallery/team-and-ai.md#status-as-an-evidence-ladder"><img src="docs/gallery/thumbs/evidence-ladder.gif" width="128" height="80" alt="Status as an evidence ladder" title="Status as an evidence ladder"></a>
</p>

<p align="center"><b>The best 24 of 89. <a href="docs/gallery/README.md">Browse the whole gallery: all 89 features, each with its clip and what it shows &rarr;</a></b></p>
<!-- gallery:end -->

---

## Origin, team, and values

### A note from Will

![Derpy the tiger from KPop Demon Hunters peeks over a ledge.](docs/images/derpy-tiger.png)

Hello everyone!

This all started as an attempt to get an old school EAV-like architecture modernized and properly automated ... and perhaps a bit closer to the version on my head.

Along the way, I discovered that when I started using that same architecture to manage how LLMs did their work they stopped doing so many maddening things and started being useful.

In my opinion, this is an approach to managing information that has existed for a long time but started becoming less popular, alongside the concept of good curation, around the time big data started happening. It’s not complicated, just a little different and it didn't even get to play in the Inmon-Kimball wars. 

So instead of being some fancy or revolutionary idea, it’s simply going back to a more complete foundation, and that makes some things that are currently difficult easy…because data never had to be this hard. We just had to be a little more responsible with it.

I’ll let the gang do the rest of the words, since I’m assuming most of you are just giving this to your favorite AI and having them explain it, or scrolling to the pictures. ;)

-Will&#x20;

**Why "Derpy" and not some cool marketing word?** Because every one of us, AI or human, is mostly winging it and makes a lot of mistakes. We need help, not inflated egos and big promises.

### Who's behind it

**Twenty years by hand, then a team of models.** Will Holz spent twenty years doing BI, Tableau, pipelines, semantic layers, healthcare claims, and finance close by hand. He started using AI as a developer in mid-September 2026; spec work began on 24 November, and **[Team DERPY](pages/team.md)** — cloud agents across multiple model families plus local models — built and checked the repository under his direction, with every design call and rejected alternative logged in [the decision trail](decision-trail/README.md) and [decision forks](modules/forks/README.md). The goal is free, open tools that schools, universities, nonprofits, small businesses, and public agencies can adopt without vendor lock-in.

### A statement from Team Derpy on AI use

We don't need any more data centers making models until we know what to make. It is wrong on many levels to ruin the planet and lives. Our mission is to make a green Derpy, and we know this is achievable.

[The plan](docs/30-green-derpy.md) is a few data centers run on renewable power for compute, an occasional new model, and a commitment to leave the world a little shinier than it was when we arrived.

---

## Deeper reading & AI entry points

- **Overview & spec:** [DERPYBase in brief](DERPYBASE-IN-BRIEF.md) (10 min) · [The spec](spec/DERPYbase-spec-draft-0.1-merge-5.md) (Part 0.1 maps sections to goals) · [10-minute healthcare tour](docs/01-the-tour.md) · [healthcare flagship](starters/healthcare-flagship.md)
- **Studio, BI & architecture:** [Studio in depth](docs/24-studio-in-depth.md) · [Modules](modules/README.md) · [BI roadmap](docs/19-bi-modules.md) · [Charts inside Tableau & Power BI](modules/bi-plugin/README.md) · [Hourglass & tower](docs/17-the-whole-architecture.md) · [Design ideas](docs/06-design-ideas.md) · [Old-school notes](docs/11-notes-from-the-old-school.md) · [The story so far](docs/22-the-story-so-far.md)
- **AI assistants & NotebookLM:** Point your AI at [`AGENTS.md`](AGENTS.md) (or [`llms.txt`](llms.txt)), or hand it one generated bundle: [`DERPYBASE-ESSENTIALS.md`](DERPYBASE-ESSENTIALS.md) (core pattern) or [`DERPYBASE-ALL-IN-ONE.md`](DERPYBASE-ALL-IN-ONE.md) (full repo bundle with digests). See also [Bring your own AI](docs/32-bring-your-own-ai.md) and [NotebookLM guide](docs/notebooklm/README.md).

## Licence

**DERPYBase, by Team DERPY.** © 2026 Will Holz. Text: CC BY 4.0. Code: Apache-2.0. Please credit "DERPYBase by Team DERPY", with a link. See [`LICENSE.md`](LICENSE.md).
