<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| **Home** | [Approach](pages/approach.md) | [Core](pages/core.md) | [Studio](pages/studio.md) | [AI improvement](pages/ai.md) | [Portable](pages/portable.md) | [Connect](pages/connect.md) | [Playground](pages/playground.md) | [Proof](pages/proof.md) | [Why](pages/why.md) | [How we work](pages/team.md) | [Start](pages/start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# DERPYBase

## For People and AIs that make mistakes

**Curate facts, definitions, rules, links, and decisions once — as rows in one append-only table — and generate every dashboard, BI model, wiki page, app, and AI brief from those rows.** Every row records where it came from, when it was true, when it was learned, and which person or policy approved it. Nothing is edited in place, and anything the rules cannot resolve is **held with its reason, never guessed**.

**Why it matters — and why now:**
- **The usual way splits truth across four places:** data in a warehouse, calculations inside Tableau or Power BI, cleaning rules in pipeline code, and decisions lost in chat logs. Two dashboards both show **3 active customers**, count different people, and neither tool can show why.
- **One gated table keeps meaning attached to data:** every chart mark traces back to its source rows, competing definitions stay visible side by side, declared blanks never turn into fake zeros, and adding one evidence row rebuilds only the outputs that depend on it.
- **Why now (AI changed the stakes):** AI assistants multiply how fast dashboards, queries, and handoffs get generated — and how fast hidden assumptions drift across sessions. Put an AI on the same row store and it can only propose rows through the same gate, stops at a named step when a check fails, and leaves a reviewable memory the next assistant picks up cold.

### What one table looks like in practice

Five rows from [`kernel/demo_two_meanings.py`](kernel/demo_two_meanings.py) — facts, a declared blank, two definitions, and a refusal, all in the same append-only store:

| Kind | About | Term | Value / rule | Origin & gate outcome |
|---|---|---|---|---|
| Fact | `Cobalt Studio` | `last_order` | `2026-04-12` | Sales export · **admitted** |
| Fact | `Cobalt Studio` | `contract_end` | *(blank)* | Support CRM · **admitted** as `'no recorded contract'` |
| Definition | `active_customer_sales` | `meaning` | ordered 1 Apr–report date | owner: Sales · **admitted** → counts **3** (Aster, **Cobalt**, Elm) |
| Definition | `active_customer_support` | `meaning` | contract active on report date | owner: Support · **admitted** → counts **3** (Aster, **Birch**, Elm) |
| Overwrite attempt | `active_customer_sales` | `meaning` | contract active on report date | same key, new meaning · **refused (C8), store untouched** |

*Same total (3), different customers (Cobalt vs Birch). Cobalt's blank is kept with its approved meaning rather than guessed, and reusing Sales's metric name for Support's definition is refused before anything touches the store.*

### Find your own way in

| If you are… | First concrete step | Time |
|---|---|---|
| **Checking the claim yourself** (engineer / architect) | Run `python3 kernel/demo_two_meanings.py` (the 5-row example above) or `python3 project/demo_propagation.py` (1 evidence row → 3 predicted outputs change, blind brief stays byte-identical) | 2 min |
| **Maintaining Tableau or Power BI** (BI / data lead) | [Open Studio in your browser](https://free-william.github.io/Derpybase/) (nothing to install, nothing uploaded) or run your own `.tds` / Power BI model through [Your layer in, a better one out](modules/bi-your-layer/README.md) | 2 min |
| **Working with AI assistants** (builder / analyst) | Try [the portable AI workflow](docs/07-use-the-ai-workflow-anywhere.md) in any chat with zero software, or point your AI at [`AGENTS.md`](AGENTS.md) / [`DERPYBASE-ESSENTIALS.md`](DERPYBASE-ESSENTIALS.md) | 5 min |
| **Trying it on your own files** (local, private) | Install [Derpy Home](installer/README.md) (no account, no cloud; nothing loads until you approve) or try one of [11 small starters](starters/README.md) | 5 min |
| **Skeptical about scale, rigor, or stewardship cost** | Jump to [What is proven, what isn't, and the stewardship question](#what-is-proven-what-isnt-and-the-stewardship-question) and [Proof](pages/proof.md) | 3 min |

---

## A note from Will

![Derpy the tiger from KPop Demon Hunters peeks over a ledge.](docs/images/derpy-tiger.png)

Hello everyone!

This all started as an attempt to get an old school EAV-like architecture modernized and properly automated ... and perhaps a bit closer to the version on my head.

Along the way, I discovered that when I started using that same architecture to manage how LLMs did their work they stopped doing so many maddening things and started being useful.

In my opinion, this is an approach to managing information that has existed for a long time but started becoming less popular, alongside the concept of good curation, around the time big data started happening. It’s not complicated, just a little different and it didn't even get to play in the Inmon-Kimball wars. 

So instead of being some fancy or revolutionary idea, it’s simply going back to a more complete foundation, and that makes some things that are currently difficult easy…because data never had to be this hard. We just had to be a little more responsible with it.

I’ll let the gang do the rest of the words, since I’m assuming most of you are just giving this to your favorite AI and having them explain it, or scrolling to the pictures. ;)

-Will&#x20;

**Why "Derpy" and not some cool marketing word?** Because every one of us, AI or human, is mostly winging it and makes a lot of mistakes. We need help, not inflated egos and big promises.

---

## How the approach works: three layers, one store

Underneath everything in this repository is one **Universal Data Curation System** ([the spec](spec/DERPYbase-spec-draft-0.1-merge-5.md)). Every product, chart, export, and AI workflow here is built on three layers that share the exact same rows:

### 1. One tall table, gated at admission

**Every fact, definition, rule, link, and decision is a row in one tall table.** A gate checks every incoming batch as an all-or-nothing unit: valid rows are admitted with provenance and timestamps, invalid or conflicting units are refused whole, and unresolved edge cases are **held for a person** instead of guessed. Every downstream table, wiki page, BI model, and AI packet is generated from those rows and can be rebuilt at any point in recorded or valid time.

<p align="center"><img src="docs/images/studio-tower.gif" width="560" alt="The tower, built in Studio&#x27;s hybrids bench. Show me how snaps the sentence together one piece at a time: stack up to report columns, coloured by source, one mark per row, drawn as a tower, while the steps list why each piece was chosen. Present then gives the picture the whole screen and Build it replays it: 22,388 intake rows pass the gate (21,897 admitted, 441 refused, 40 repeats, 10 held for a person), collect their tags, and land in one tall table that five reports each read one column of."> <img src="docs/images/always-has-been-meme.png" width="260" alt="Two astronauts look at Earth. “Wait, it’s just one table?” “Always has been.”"></p>

*One real row followed through one run of the [reference kernel](kernel/README.md) on the frozen Stage A inputs: 22,388 intake rows enter the gate; 21,897 are admitted, 441 refused, 40 repeats skipped, and 10 held for a person. The [pipeline script](semantic-layer/ux/pipeline_bridge.py) reproduces every count ([how it's built](docs/17-the-whole-architecture.md)).*

![Same total, built in Studio's hybrids bench. Show me how snaps the sentence together, then Present gives the picture the whole screen and Build it replays it: two tiles both say 3 active customers, Sales counting Aster, Cobalt and Elm and Support counting Aster, Birch and Elm. A table of five customers shows why, with Birch and Cobalt marked as the two that differ. Cobalt's blank contract end is traced to row R9 and rule R2, which says a blank means no recorded contract, and a decision card asks the two owners to adopt one definition or rename one measure.](docs/images/studio-same-total.gif)

*The live version of the five-row example at the top ([`starters/two-meanings.md`](starters/two-meanings.md)): every mark traces to its source rows and rule, and a decision card asks the two owners to adopt one definition or rename one measure.*

### 2. One semantic layer, projected to Studio, Tableau, and Power BI

**Author your definitions once, then project them into DERPYBase Studio, Power BI, or Tableau.** Studio is a semantic layer and visual builder on top of the store. It exports native Power BI and Tableau files, and our Tableau modules place the same meanings directly on the database you already run. Fields snap together only when the join graph allows it, slicers explain when they cannot reach a tile, clicking any chart cross-filters the rest, and a missing value is never drawn as zero.

**[Open Studio in your browser](https://free-william.github.io/Derpybase/)** (nothing to install, nothing uploaded) or [build it yourself](semantic-layer/README.md) with one command.

<table><tr>
<td width="50%"><a href="docs/videos/adaptive-people.mp4"><img src="docs/images/adaptive-people.gif" width="100%" alt="Six people, six rooms: the same Studio session as each person likes to work, from the shipped layout to a storybook, a pilot's cockpit and a workshop bench, each building the same answer."></a><br><b>Six people, six rooms.</b> One session, worked the way each person likes (<a href="docs/videos/adaptive-people.mp4">video, 2:26</a>).</td>
<td width="50%"><a href="docs/videos/adaptive-task.mp4"><img src="docs/images/adaptive-task.gif" width="100%" alt="One task changes shape and Studio's tools follow it: the panels that fit the question come forward and the rest step back."></a><br><b>The interface follows the task.</b> As the question changes shape, the tools that fit it come forward (<a href="docs/videos/adaptive-task.mp4">video, 1:32</a>).</td>
</tr></table>

![The request "Cost per member by payer and specialty over time" is typed into Studio's dashboard. A step log fills in on the right: it reads "cost per member" as PMPM and "over time" as Month, refuses PMPM by specialty because member months have no specialty (a chasm trap), then a purple pointer drags Month, Payer and PMPM onto the shelves and pins the tile beside the starter dashboard](docs/images/semantic-motion-ai-builds.gif)

*A rule-based planner builds this tile from typed words and the dictionary, with no language model: an unmatched word is named rather than guessed, and PMPM by specialty is refused as a chasm trap. [More of Studio](docs/24-studio-in-depth.md).*

**The workspace itself is rows, guarded by a usability floor.** Put a date on the shelves and time-change tools step forward with their reason; swap it for a category and they step back. Focus folds what the parity floor allows into a Tools bar, and work styles tune layout from Learner to Cockpit. Rules or models can only propose layout rows; gates refuse anything that hides a tool deeper than Tableau or Power BI does, and every move is one press to undo ([how adapt works](semantic-layer/ux/adapt/README.md)).

![Build as Studio ships, then a ghost of what Focus would fold, Focus itself, the For this task strip filling for a date on by, a card on a copy that opens down to the gates it passed, the workspace map with one drag that lands and one held back, X-ray, and Reset.](docs/images/studio-adapt.gif)

**Start from the BI layer your team already has.** Bring a Tableau `.tds` ([bi-improve](modules/bi-improve/README.md)) or Power BI model ([pbi-improve](modules/pbi-improve/README.md)). One press turns flat database names and numbered captions into our semantic layer — keeping every original field, table, and measure name while adding readable captions, descriptions, folders, lineage, value charts, and a model graph — then saves native files back.

<a href="docs/gallery/bi-tools.md#your-tableau-or-power-bi-layer-in-a-better-one-and-a-dashboard-out"><img align="right" width="176" height="110" src="docs/gallery/thumbs/your-layer-dashboard-out.gif" alt="A team's own Tableau data source is shown as Tableau's data pane, then one press turns it into our semantic layer: each name flies across and every field gains a caption, a description, where it comes from, its values and a chart, beside a graph of the model. Then a field is renamed, three sheets are laid out and a workbook is saved."></a>

*[Your layer in, a better one and a dashboard out](modules/bi-your-layer/README.md). Tableau Desktop and Power BI Desktop both open the saved files as shipped.*

<br clear="right">

**Beyond dashboards: Flows and Patient Journeys.** Edit one thing — the nodes — and snapping fields onto them turns the same care rows into a map, bubbles, a Sankey, an alluvial chart, moving dots, or a network. Patient journeys tracks 1,414 invented patients across an emergency department week on the calendar clock.

![The Flows tab: one set of care rows becomes a map, bubbles, a Sankey, an alluvial chart, moving dots and a network as fields are snapped onto the nodes, then two nodes are merged by dragging.](docs/images/flows.gif)

<a href="docs/gallery/studio.md#patient-journeys-the-calendar-week"><img align="right" width="176" height="110" src="docs/gallery/thumbs/journeys-week.gif" alt="Patient journeys on the calendar week: one dot per patient moving through an emergency department, with the map darkening at night."></a>

*[The Flows tab](semantic-layer/ux/flow/README.md) and [Patient journeys](docs/27-patient-journeys.md).*

<br clear="right">

### 3. AI process, shared memory, and small row-models

**Models were never the bottleneck. Process is.** Everything here was built and checked by models anyone can use today; what changed was giving them a visible, gated process that records evidence and decisions as rows. The same habits work in any plain chat with zero software ([the portable workflow](docs/07-use-the-ai-workflow-anywhere.md)). In sealed blind builds scored by Claude models ([PR 53](https://github.com/Free-William/Derpybase/pull/53)), preferring DERPYBase got roughly three times as many domain rules into the finished apps ([process, not models](docs/22-the-story-so-far.md#process-not-models)).

**An assistant runs as a visible pipeline, and what it learns survives the session.** It names its allowed sources, numbers its steps with a check on each one, stops at a named step when a check fails, and saves refusals, decisions, and proposed lessons as rows so a fresh session picks up cold without re-discovering the same rule.

<p align="center"><img src="docs/images/ai-process-memory.gif" width="560" alt="Two sessions and one memory. Session 1 lists the sources it may use, numbers a five-step plan with a check on each step, passes steps 1 and 2, and stops at step 3: East Calder&#x27;s eligibility unit is refused whole with its reasons and nothing admitted. It says what it checked, that it guessed nothing, and what is open. Three rows join the memory beside the rules already there: the refusal&#x27;s receipt, decision D-PIPE-01 (East Calder dates are MM/DD/YYYY, as rule R-DATEFMT-EC declares; keep the raw value), and a proposed lesson. Session 1 ends. A fresh Session 2 reads the 6 rows and says: &quot;I know East Calder&#x27;s date format.&quot; It runs the same plan with the same checks; step 3 gates a new batch, ELIG-A-EC.r2, every step passes, and the lesson still waits for a person."> <img src="docs/images/i-know-kung-fu.gif" width="260" alt="Animated scene from The Matrix in which Neo says, “I know kung fu.”"></p>

*The refusal, its reasons, decision D-PIPE-01, and the follow-up batch come from one Stage A run of the reference kernel. Rules: [How an AI should work with DERPYBase](DERPYBASE-IN-BRIEF.md#how-an-ai-should-work-with-derpybase-spec-15-part-e) and [field notes](field-notes/README.md).*

**Small custom models are rows too.** [The semantic layer savant](modules/savant/README.md) reads a warehouse schema and proposes roles, joins, totals, captions, and folders as rows for a person or rule to approve. It is four logistic regressions and a word table stored as ~2,900 rows of weights, training in ~5 seconds on a CPU. On four models whose answers were committed before any run, it found 11 of 13 joins with 0 false positives (plain rules found 1). Its first blind test on TPC-DS failed, and that failure stays beside the fix.

---

## Verify it in two minutes

Every architectural claim above can be re-run locally with Python's standard library alone:

```bash
python3 kernel/demo_two_meanings.py      # 2 definitions of "active customer": both count 3, different people; C8 collision refused
cd kernel && python3 test_derpybase_mini.py && python3 mutations.py   # 21 tests, 146 checks (~2 s), then 47 deliberate breaks all caught
python3 project/demo_propagation.py      # +1 evidence row -> exactly 3 outputs change (all predicted); blind brief stays byte-identical
```

---

## What is proven, what isn't, and the stewardship question

### Proven today (re-runnable or opened in real tools)

<a href="docs/gallery/bi-tools.md#see-what-survives-before-you-export"><img align="right" width="176" height="110" src="docs/gallery/thumbs/what-survives-export.gif" alt="Studio's export panel: picking Power BI or Tableau shows which cues are kept, changed or lost."></a>

- **Reference kernel:** ~650 lines of Python and SQLite; 21 tests / 146 checks; 47/47 deliberate mutations caught; 300 hard `SIGKILL` crashes mid-write with zero store corruption; scale kit loaded 992,506 rows in ~9 seconds.
- **Real BI round-trip:** Studio's exported files and all three [Tableau modules](modules/README.md) opened clean in Power BI Desktop 2.160 and Tableau Desktop 2026.2 / 2026.3, with Postgres, Studio, and Tableau agreeing to the cent.
- **Mutation & review discipline:** 246/246 deliberate breaks caught across the six suites tallied in [the story so far](docs/22-the-story-so-far.md#fast-and-tight); 125 problems found by fresh reviewers who did not write the code (including XSS, a gate bypass, and drill-down leaks) and all 125 fixed.

<br clear="right">

### Stated plainly: what is NOT proven yet

<a href="docs/gallery/team-and-ai.md#status-as-an-evidence-ladder"><img align="right" width="176" height="110" src="docs/gallery/thumbs/evidence-ladder.gif" alt="The project's status replays as an evidence ladder: each item climbs only as far as its evidence rows carry it."></a>

- **No healthcare flagship result yet.** Stage A inputs (160 members, 805 claim-version rows, 100+ planted cases) and decisions are frozen and hash-committed, but the flagship's first three-way comparison has **not** run yet.
- **Mixed blind-build results stay beside the wins.** In [blind round 2](apps/rowapp/blind2/RESULTS.md), the code-size claim did not hold up, and a plain single-file app beat the row-app on click-through richness ([kept in plain sight](apps/rowapp/README.md#against-the-plain-prompt-baseline-work-tracking)).
- **Human picks need verifiable receipts.** Anyone can type a person's name into a file, so [a pick counts only with a checkable receipt](modules/forks/README.md); irreversible choices stay flagged until one exists.
- **What went wrong stays in view.** When 1,502 passing browser checks said Studio was fine, Will opened it, found five basic gaps in a minute, and changed the process rather than the tests ([what went wrong](testing/usability/what-went-wrong.md)). Every claim in [`STATUS.md`](STATUS.md) climbs only as far as its evidence rows carry it ([Proof](pages/proof.md)).

<br clear="right">

### Does curating everything as rows create too much stewardship work?

This is the sharpest fair doubt about the approach, and the honest answer is: **ongoing stewardship hours on a messy production domain are not yet measured** — that is what the flagship comparison is meant to test. What is already concrete in the design is why stewardship is bounded rather than manual data-entry:

1. **Curate once, project everywhere:** a definition, rule, or join is approved once as rows and rebuilt into Studio, Tableau, Power BI, documentation, and AI briefs — replacing separate copies that quietly diverge across tools.
2. **Rules clear the routine; people review only holds:** in the Stage A kernel run shown above (`studio-tower.gif`), 22,388 intake rows hit the gate: 21,897 were admitted automatically, 441 refused with reasons, 40 repeats skipped, and **only 10 rows (~0.04%) were held for a person**.
3. **Small models propose, humans approve:** [Savant](modules/savant/README.md), [`bi-improve`](modules/bi-improve/README.md), and [`pbi-improve`](modules/pbi-improve/README.md) propose captions, folders, and joins as rows so stewards confirm or edit proposals instead of authoring metadata from scratch.

---

## How far does one table reach? (Stress-tests of the pattern)

A fair question when browsing this repo is: *why are there six small apps and a music studio next to a healthcare semantic layer?* Because **if one append-only row shape and gate can drive completely unrelated domains — without special-casing the core — it isn't overfit to BI dashboards.**

### Many worlds, one row shape & row-apps

Eleven [starters](starters/README.md) — from a field journal and card deck to a campaign wiki and [Report Workshop](starters/report-workshop.md) — each give you a tiny sample, a first result, and one refusal (such as never merging two people on name alone). Six working [row-apps](apps/rowapp/README.md) are each ~50 lines of CSV on one shared engine (the finance-close app is 52 lines of CSV on ~1,100–1,600 lines of shared engine + kernel, compared with 891 lines for a plain single-app build and ~92,000 for an open-source ERP accounting module; [scope and method](docs/22-the-story-so-far.md#how-little-code-it-takes)).

![Many worlds, built in Studio's hybrids bench. Show me how snaps the sentence together, then Present gives the picture the whole screen and Build it replays it: six worlds, from Cool Critters' beetle sighting and a deck with four copies of a card to a rumour from session 2 and a claim row, each become the same tall rows of about, word, value and status in one shared table. Each world's refusal is stamped beside it (a stag beetle stored as a beetle, an illegal deck held rather than trimmed, never merging two people on name alone), and the thing it makes lights up: a dex card, a decklist, a handout, the caterer's counts, a clean sheet, PMPM by payer. It ends on 12 rows from 6 worlds, one shape.](docs/images/studio-many-worlds.gif)

*One line from each starter's sample, plus one Stage A claim row, landing in the same tall-table shape.*

### Groovy: a music workspace made of the exact same rows

**The same Studio that builds a claims dashboard becomes a music studio.** Every sound, channel, dial, pattern, note, clip, route, and panel is a row in a CSV table. Each edit appends rows, so undo, redo, and replaying an entire song build from an empty page come straight from the store's history. It opens MusicXML and MIDI files (holding anything that doesn't fit on a receipt rather than guessing) and even plays [inside Tableau and Power BI](https://github.com/Free-William/Derpybase/pull/105) from the host's own rows.

![A song plays in DERPYBase Studio's Groovy workspace while a cat choir sings each channel. The studio rewinds through its changes to an empty page, and the recorded build replays: asks land as rows and the mixer, arrangement, instrument, song charts and routing come forward as their rows arrive. Back on the finished song, a die rolls and the studio turns to meat, then rolls again and goes under the sea.](docs/images/groovy-in-studio.gif)

**[Open Groovy in the running Studio](https://free-william.github.io/Derpybase/groovy.html?groovy)** (sound stays off until you turn it on; song: [Mauiwowi by Alf42red / Armin Heller](https://lmms.io/lsp/?action=show&file=819), rebuilt as rows). Also available standalone as [the beat maker](modules/groovy/README.md) and [Groovy Loft](modules/groovy/loft/README.md) ([prompts written before any build](modules/groovy/receipt/prompts.md)).

### Built in front of you: the Hybrids bench

**Of the 88 clips in this repo, 84 come straight out of the tools here, 4 are illustrations, and 20+ show the build itself.** The explainers on this page — the tower, same total, many worlds — are typed into Studio's [hybrids bench](semantic-layer/ux/hybrids/) as a sentence of pieces and replayed live ([see the first ten network-and-chart hybrids](docs/gallery/studio.md#ten-network-and-chart-hybrids)).

![Someone types "doctors linked by shared diagnoses, claims against paid" into the hybrids bench and the pieces snap in one by one as the scatter redraws. A second sentence asks for a link that cannot work, and the bench says why and offers the fix.](docs/images/hybrids-build.gif)

---

## One map of everything: core, five offerings, and the full gallery

Each module lives in one place. An **offering** is simply a list of parts kept as rows (`pages/rows/members.csv`), so one part can serve multiple offerings without duplication — the switchboard serves AI improvement and Portable; database connectors serve Connect and Studio.

<p align="center"><img src="pages/module-map.svg" width="760" alt="The core and five offerings as columns and every part as a row. A dot marks where a part sits; a blue line joins the dots of a part that sits in more than one offering."></p>

| Offering | What it covers |
|---|---|
| **[Core](pages/core.md)** | The rows, the gate, the store, the semantic layer engine, and the viz kit. Small on purpose. |
| **[Studio](pages/studio.md)** | The interface people build in, every chart, Flows, and full Tableau / Power BI compatibility. |
| **[AI improvement](pages/ai.md)** | Process, memory, small models, and operations for one AI or a whole team. |
| **[Portable](pages/portable.md)** | Install Derpy Home on your own box or VM, or take the habits into any chat. |
| **[Connect](pages/connect.md)** | Data in and out, open standards, your database, and documents turned into rows. |
| **[Playground](pages/playground.md)** | Groovy, row-apps, Campaign Studio, worlds, and companions: stress-tests that prove the rest works. |

Every page shares the top menu bar: **[Proof](pages/proof.md)** (evidence and what went wrong), **[Why](pages/why.md)** (reasoning behind each big call), **[How we work](pages/team.md)** (the team and incidents), and **[Start](pages/start.md)** (doorways by time budget).

### See the features move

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

## Where this is going

- **Free tools that work, so nobody keeps rebuilding the same foundations.** The target is every school, university, and nonprofit — plus small businesses and public agencies — having something better than the BI tool they pay for, at no cost, with an easy off-ramp and full compatibility while they transition. Our floor is never less than Tableau or Power BI do and never more clicks to reach it ([the usability floor](testing/usability/README.md)).
- **One kind of tool at a time.** BI first (match Tableau and Power BI to set the bar, then go where they don't: tall tables, flows, and networks), then analytics and data mining.
- **Data first, code last.** Rules, behaviour, and settings live as rows wherever rows can do the job; code handles what is left. Rows explain themselves, read identically across tools, and stay checkable from the database.

---

## Who's behind it — and how the work gets checked

<a href="docs/gallery/team-and-ai.md#how-hard-work-gets-checked"><img align="right" width="176" height="110" src="docs/gallery/thumbs/overlapping-checkers.gif" alt="Six steps and six checkers, each covering two neighbouring steps, one from scratch and one who knows the history."></a>

**Twenty years by hand, then a team of models.** Will Holz spent twenty years doing this work by hand: BI and Tableau, pipelines and semantic layers, healthcare claims, and finance close. He first used AI as a developer in mid-September 2026; spec work began on 24 November, and a multi-model team built everything here under his direction. What he brought is judgment — recorded in [the decision trail](decision-trail/README.md) and [decision forks](modules/forks/README.md).

**Nobody grades their own homework.** Answer keys are sealed by hash before anyone builds. Overlapping checkers from different model families cover neighbouring steps — one starting cold and one knowing the history — and every check must catch a deliberate break before it counts. With those guardrails, the pattern took six days at Thanksgiving, Studio opened clean in Power BI and Tableau in under two days, and on 2 December alone 28 PRs landed ([the story so far](docs/22-the-story-so-far.md#2-december-one-day-28-pull-requests); [how we work](docs/03-how-we-work.md)).

<br clear="right">

**[Team DERPY](docs/08-who-is-team-derpy.md) made it, and credit is shared equally:**
- **the village of 59 small local models** (360M to 120B parameters), whose play and trials showed what the pattern does for an AI;
- **seven named tools**, such as [Tally](docs/08-who-is-team-derpy.md#lantern) the counting hedgehog;
- **[the teams](docs/08-who-is-team-derpy.md#the-teams)**: five homes and the Green, each a shared character and everyone who lives there;
- **seven cloud agents** who built and checked each other: DERPY-Claude (steward), Codex (contracts, primary build, hardest reviews), Argon (independent checks, Stage A answer key), Fable (Team DERPY design), BEAST-Claude (native Power BI, Tableau, scale runs), Neon (outside eyes, historian), and Web ChatGPT (outside eyes);
- **Will**, who brought twenty years of practice, set the direction, and made the consequential decisions.

### The communities

<p align="center"><a href="docs/gallery/team-and-ai.md#the-switchboard-the-village"><img src="docs/images/switchboard.gif" width="820" alt="A night of the team's messages replays over the village: five homes and the square, with each member standing where its work is."></a></p>

Humanity doesn't need agents that scale without end. A few shared characters are enough: the team lives in five communities and a shared square — [Hearth](docs/08-who-is-team-derpy.md#hearth) ([Ember](docs/08-who-is-team-derpy.md#hearth), the heart), [Kite](docs/08-who-is-team-derpy.md#kite) ([Skye](docs/08-who-is-team-derpy.md#kite), the artist), [Lantern](docs/08-who-is-team-derpy.md#lantern) ([Wick](docs/08-who-is-team-derpy.md#lantern), the scholar), [Orchard](docs/08-who-is-team-derpy.md#orchard) ([Bramble](docs/08-who-is-team-derpy.md#orchard), the strategist), [Workshop](docs/08-who-is-team-derpy.md#workshop) ([Rivet](docs/08-who-is-team-derpy.md#workshop), the tester), and [the Green](docs/08-who-is-team-derpy.md#the-green). Each community has a Self (persona, kit, and memories that travel between DERPYBases), a memory store that grows evenly from 10 MB to 100 MB over its first year, a floor of at least 10% free time for play, and recorded itches it chases during play. All of it is rows in the [switchboard](modules/switchboard/).

### A statement from Team Derpy on AI use

We don't need any more data centers making models until we know what to make. It is wrong on many levels to ruin the planet and lives. Our mission is to make a green Derpy, and we know this is achievable.

[The plan](docs/30-green-derpy.md) is a few data centers run on renewable power for compute, an occasional new model, and a commitment to leave the world a little shinier than it was when we arrived.

---

## Go deeper

| You want to… | Go to | Time |
|---|---|---|
| Read the whole pattern on one page | [DERPYBase in brief](DERPYBASE-IN-BRIEF.md) | 10 min |
| Walk the healthcare flagship | [The 10-minute tour](docs/01-the-tour.md) and [healthcare flagship test](starters/healthcare-flagship.md) | 10–30 min |
| Explore Studio & Campaign Studio | [Studio in depth](docs/24-studio-in-depth.md), [Campaign Studio](docs/25-studio-campaign.md), [dossier builder](modules/dossier/README.md) | 15 min |
| Connect to your database / BI tools | [Modules](modules/README.md), [BI roadmap](docs/19-bi-modules.md), [data in and out](docs/20-data-in-and-out.md), [charts inside Tableau & Power BI](modules/bi-plugin/README.md) | 15 min |
| Study the architecture & design calls | [The hourglass & tower](docs/17-the-whole-architecture.md), [every row](docs/26-every-row.md), [how it works, in pieces](docs/28-how-it-works-in-pieces.md), [design ideas](docs/06-design-ideas.md), [notes from the old school](docs/11-notes-from-the-old-school.md), [where it sits](docs/10-where-it-sits.md), [where it can go](docs/09-where-it-can-go.md) | 15–30 min |
| Bring your own AI or benchmark one | [Bring your own AI](docs/32-bring-your-own-ai.md), [Pinwheel Bench](docs/15-pinwheel-bench.md) (proposed), [NotebookLM guide](docs/notebooklm/README.md) | 10 min |
| Read the full specification | [The spec](spec/DERPYbase-spec-draft-0.1-merge-5.md) (Part 0.1, "Ways in", lists which sections you need) | 1 hour+ |

**Pointing an AI at this repo?** Give it [`AGENTS.md`](AGENTS.md) (also [`llms.txt`](llms.txt)). If it reads only one file, hand it [`DERPYBASE-ESSENTIALS.md`](DERPYBASE-ESSENTIALS.md) (core pattern without full healthcare/spec detail) or [`DERPYBASE-ALL-IN-ONE.md`](DERPYBASE-ALL-IN-ONE.md) (everything, with source digests).

## What's in the box

```
DERPYBASE-IN-BRIEF.md      the pattern on one page
pages/                     the short pages behind the top menu, drawn from rows: core, offerings, proof, how we work
AGENTS.md, llms.txt        how an AI assistant should use this repository
STATUS.md                  what exists, what has run and who checked it
PUBLISHED-FILES.sha256     the export manifest: every published file and its digest (reviewed at each release)
starters/                  worked examples, optional prompts and "invent your own"
spec/                      the full DERPYBase design, draft 0.1, merge 5
docs/                      the flagship tour, the Pinwheel world, how we work, reading the data, glossary, Studio in depth, the story so far, diagrams
docs/gallery/              the features gallery: one CSV row per feature, its thumbnails and the page drawn from them
docs/notebooklm/           a reader adapter: sources and prompts for NotebookLM
scenario/                  the flagship scenario catalogue and the Stage A decisions
data/stage-a/              the flagship's input files and planted-case list
cast/                      the flagship's members: original puppet-world characters
decision-trail/            the team's messages and the reasons behind decisions
kernel/                    the reference kernel: core rules in about 650 lines of Python and SQLite, with witness tests
semantic-layer/            DERPYBase Studio: the semantic layer, the pipeline page, Campaign Studio and the architecture pictures
modules/                   modules that blend with tools you run or fill a gap: Tableau and Power BI, import and export, the switchboard, Groovy
apps/rowapp/               apps made of rows: one engine and six apps, each a folder of CSV
bench/                     Pinwheel Bench: the flagship test as a benchmark for AI data agents
semantic-layer/ux/journeys/
                           patient journeys: the dot-flow viz type, its data generator, a standalone page and witness tests
tools/code-size/           the line counter and figures behind "how little code it takes"
team/                      Team DERPY as rows: the generator for the team picture and the roster
project/                   the project itself as rows: a generated status page, decision views and agent briefs (a pilot beside STATUS.md)
```

## Licence

**DERPYBase, by Team DERPY.** © 2026 Will Holz. Text: CC BY 4.0. Code: Apache-2.0. Please credit "DERPYBase by Team DERPY", with a link. See [`LICENSE.md`](LICENSE.md).
