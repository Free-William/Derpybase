<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| **Home** | [Approach](pages/approach.md) | [Core](pages/core.md) | [Mind Palace](pages/mind-palace.md) | [Studio](pages/studio.md) | [Enterprise](pages/enterprise.md) | [Proof](pages/proof.md) | [Why](pages/why.md) | [How we work](pages/team.md) | [Start](pages/start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# DERPYBase

## For People and AI that make mistakes

![Derpy the tiger from KPop Demon Hunters peeks over a ledge.](docs/images/derpy-tiger.png)

Somewhere in your numbers, something is wrong right now. A code nobody recognises. A definition two teams use differently. A blank that a dashboard quietly turned into a zero. A figure an AI assistant added up because nothing told it not to.

Most tools find out later, if at all. **DERPYBase finds out at the door.** Every value that comes in is admitted, held with its evidence, or refused whole, and the reason is kept either way. Nothing is guessed, nothing is edited in place, and nothing is lost.

**DERPYBase goes back to what data actually is: facts, what they mean, and how they relate, each carrying where it came from and who approved it.** With today's tools that can finally be kept whole in one place, so the abstractions we built to cope with losing it (a schema per use, a semantic layer per tool, rules buried in app code, a different story for every AI prompt) don't have to be maintained by hand any more. They're generated from it.

That one rule, applied to facts *and* to what they mean, is enough to build a lot on: semantic layers for Tableau and Power BI, briefs for AI assistants, a BI studio, whole apps. They're all drawn from the same record, so they stop drifting apart.

**Four parts, one record.**

| Part | What it is |
|---|---|
| **[Core](pages/core.md)** | The spec, the gate and store, curation, the semantic layer engine and the viz kit: data and meaning in at the top, every view out at the bottom. |
| **[Mind Palace](pages/mind-palace.md)** | *(It's more of a Brain Carnival, if we're being honest.)* The same discipline pointed at AI work: process, memory and teamwork for one AI or many, and the portable kit that takes it anywhere. |
| **[Studio](pages/studio.md)** | Where people build: an adaptive Tableau- and Power BI-shaped workbench, every chart, and showcases that carry the core far past a dashboard. |
| **[Enterprise](pages/enterprise.md)** | The other three working inside the tools a business already runs: Tableau and Power BI, security, dbt, and the documents a team already has. A proof of concept. |

## Old ideas, new world

**Almost nothing here is new. Most of it waited for tools cheap enough to keep it up.** Each idea below worked where people could afford the upkeep, and was dropped where they couldn't. Two costs changed: AI can now draft the curation a person used to type, and modern engines turn tall rows into the tables people read in seconds.

| The idea | Where it comes from | Why it stalled | What changed |
|---|---|---|---|
| The catalog lives in the same store as the data | Codd's rule 4 for relational systems (1985) | Catalogs kept table and column names; the business meaning stayed in documents and people's heads | Definitions, owners, joins and rules are rows under the same gate as the facts |
| Every fact has two clocks: when it was true, when it was learned | Temporal databases (Snodgrass and others, 1980s-90s); SQL:2011 added system-versioned tables | Costly to store and awkward to query by hand | Storage is cheap and the views are generated, so nobody writes the two-clock query twice |
| Never edit, only append and correct | Double-entry ledgers; later Anchor Modeling (2009) and Datomic (2012) | Ledgers stayed in accounting; elsewhere, updating in place was simpler | Corrections sit beside the original, and any past moment can be replayed |
| Store values tall, one fact per row | Entity-attribute-value in 1970s clinical record systems | The meaning lived in application code, and every report was a hand-written pivot | The meaning is rows too, and the planner generates the wide tables and checks them against the tall one |
| Rules as data, not code | Decision tables (1960s) and the rule engines that followed | Rule sets grew past what anyone could review | Rules are rows with an origin and an approver, and the gate holds what no rule covers |
| The machine drafts, a person decides | Mixed-initiative interfaces (Horvitz, 1999) | Drafts weren't good enough to be worth reviewing | Language models draft definitions, mappings and joins well enough that review is the cheap part |
| Check hard work with overlapping, independent checkers | Managing interns in the 1990s, and *Deinococcus radiodurans*, a bacterium that rebuilds a shattered genome from overlapping copies | People are expensive to duplicate | Model checkers are cheap: each takes an overlapping pair of steps, one fresh and one who knows the history |

What's ours is the combination, and holding the meaning to the same gate as the data. The rest is borrowed, gratefully.

## Watch it say no

```bash
git clone https://github.com/Free-William/Derpybase && cd Derpybase
python3 kernel/demo_two_meanings.py
```

Plain Python and its standard library, nothing to install. Two teams define "active customer" differently. Both get 3, from different customers. Both definitions stay visible, and a later attempt to quietly change one of them is **refused, with the store untouched**. These are the rows it works with, on an invented customer sample:

| Kind | About | Term | Value or rule | Origin and gate outcome |
|---|---|---|---|---|
| Fact | Cobalt Studio | `last_order` | 2026-05-20 | from the CRM, observed: **admitted** |
| Fact | Cobalt Studio | `contract_end` | *(blank)* | from the CRM, observed: **admitted**, meaning "no recorded contract" |
| Definition | `active_customer_sales` | meaning | placed an order from 1 April to the report date | owner Sales: **admitted**, counts **3** (Aster, **Cobalt**, Elm) |
| Definition | `active_customer_support` | meaning | has a contract that hasn't ended by the report date | owner Support: **admitted**, counts **3** (Aster, **Birch**, Elm) |
| Change of meaning | `active_customer_sales` | meaning | has a contract that hasn't ended by the report date | from a dashboard, same key with a new meaning: **refused whole, store untouched** |

*Same total, different customers. Cobalt's blank keeps its declared meaning instead of becoming a fake zero, both definitions stay visible side by side, and a new meaning has to take a new name.*

Then try to break it on purpose:

```bash
cd kernel
python3 test_derpybase_mini.py   # 24 tests, 188 checks, a few seconds
python3 mutations.py             # breaks the kernel 66 ways on purpose and checks each is caught (several minutes)
python3 durability.py            # kills writers mid-write (60 by default); the store comes back whole every time
```

A check that can't fail is decoration, so the kernel's suite is run against 66 deliberately broken versions of the code, and it catches every one.

## Look under the hood

The README can only describe. The parts most worth checking are in the code, and they're built to be argued with:

- **Every generated table has to prove itself before it may answer.** The semantic layer turns the tall rows into stars, a snowflake, one big table, rollups, a member-month time series, a graph and documents. Each one is run against the tall table on the same questions (its witness) and may serve only once its answers match. The planner then picks the cheapest one still eligible and says why it passed over each of the others: built before the cutoff you asked about, missing the rows you need, or the wrong shape. `cd kernel && python3 semantic_demo.py` prints those receipts. Force any surface with `force_surface` and compare it with the tall table yourself.
- **Meaning is held to the same gate as data.** "Month" matching three date fields is held as ambiguous rather than guessed, and a pairing that would double-count is refused with the reason. The same demo shows both.
- **The kernel's known limits are written down before you find them.** [kernel/README.md](kernel/README.md) lists what the gate doesn't cover yet. Today a definition's stated meaning can't be rewritten in place, but its other settings (such as which date it counts from) can still change under the same name. That's next.

![Same total, built in Studio's hybrids bench. Show me how snaps the sentence together, then Present gives the picture the whole screen and Build it replays it: two tiles both say 3 active customers, Sales counting Aster, Cobalt and Elm and Support counting Aster, Birch and Elm. A table of five customers shows why, with Birch and Cobalt marked as the two that differ. Cobalt's blank contract end is traced to row R9 and rule R2, which says a blank means no recorded contract, and a decision card asks the two owners to adopt one definition or rename one measure.](docs/images/studio-same-total.gif)

*Same total, different people: Sales and Support both count 3 active customers, and the two that differ trace back to one blank contract date and the rule that reads it.*

## Three outcomes, never a fourth

| What comes in | What DERPYBase does | What you keep |
|---|---|---|
| A value that fits what's been agreed | **Admits** it, stamped with where it came from and who approved it | the value, its origin, its approval, when it was true and when it was learned |
| A value it can't place (an unknown code, a missing definition, an odd date) | **Holds** it with the evidence and lets the rest of the batch through | an open hold that a person or an approved rule resolves, and nothing downstream pretends it was settled |
| A change that would rewrite meaning or history | **Refuses** the whole unit and leaves the store exactly as it was | a receipt that says why |

There is no "close enough".

## Follow one import

*This walkthrough is the ChatGPT/Codex team's idea, from their own take on this page.*

One customer file, through the [command line](kernel/derpybase_cli.py) on a store that keeps everything between runs. First the dictionary that says what a `status` may be, then the customers:

```bash
cd kernel
python3 derpybase_cli.py --store my.sqlite stage dict-1 examples/dictionary.csv
python3 derpybase_cli.py --store my.sqlite admit dict-1 2026-01-01T00:00Z
python3 derpybase_cli.py --store my.sqlite stage b1 examples/customers.csv
python3 derpybase_cli.py --store my.sqlite admit b1 2026-01-02T00:00Z
```
```text
run:b1: 3 admitted, 1 held
```

Birch's status came in as `PAUSED`, which the dictionary doesn't know. It's held, not guessed:

```bash
python3 derpybase_cli.py --store my.sqlite holds
```
```text
hold_id  batch  entity      attr    value   code               reason
1        b1     cust:birch  status  PAUSED  HOLD-UNKNOWN-CODE  'PAUSED' is outside the declared domain of 'status'
```

Birch's name was drafted by an AI (`origin` is `inferred`), so a view that promises approved values refuses to show it until a person signs off:

```bash
python3 derpybase_cli.py --store my.sqlite show --approved      # exits 2: cust:birch.customer_name is proposed
python3 derpybase_cli.py --store my.sqlite approve cust:birch --by you --decision D-1 --at 2026-01-03T00:00Z
python3 derpybase_cli.py --store my.sqlite show --approved
```
```text
entity      attr           value       approval  origin
cust:aster  customer_name  Aster Ltd   approved  observed
cust:aster  status         OPEN        approved  observed
cust:birch  customer_name  Birch & Co  approved  inferred
```

The name now shows, still marked as inferred, under decision D-1. `PAUSED` stays held until someone decides what it means.

## One record, many readers

A claims analyst wants a table. A data steward wants to know who approved the definition of "paid amount". An AI assistant needs to know which figures it can safely add up. They're all asking about the same information, and most teams explain it three times, in three places that slowly drift apart. DERPYBase keeps one curated record and draws all three answers from it. When something changes, its links say what to rebuild.

<p align="center"><img src="pages/diagrams/one-store-many-views.svg" width="760" alt="One curated store of facts, meaning, relationships and approvals. From it, each reader gets its own shape: a wide table or star for the analyst, a native Tableau or Power BI model for the BI tool, the approval trail for the steward, and a brief of the definitions a task needs for the AI assistant. Each view names the revision it was built from."></p>

**What's different about it.**

1. **Store it once, the way it really is.** Every fact, definition, relationship, rule and decision is a row in one tall table. Each row says where it came from, when it was true, when it was learned, and which person or policy approved it. Data and metadata are the same kind of row, so a field's owner, its lineage and the hierarchy it belongs to can be linked, versioned and approved like any fact. Nothing is edited in place: a correction is a new row beside the old one.
2. **Generate the shape each reader needs.** The shape you store and the shape people read no longer have to match. A wide table or a star for an analyst, a native Power BI model or Tableau data source for a BI tool, the approval trail for a steward, a brief of the five definitions a task needs for an AI: each is drawn from the same rows, says which revision it was built from, and can be rebuilt.
3. **Hold, don't guess.** A gate admits a batch, refuses it whole with its reasons, or holds what it can't place until a person or an approved rule decides. When two teams mean different things by "active customer", both meanings stay visible, and a blank counts only where a rule says how to read it.
4. **Follow a change through.** A new row's links say which outputs depended on the old value, so those are rebuilt and the rest stay byte-identical. `python3 project/demo_propagation.py` shows it on the project's own pages.

**Data and meaning live in the same store.** A claim line holds two values. Following the data, you reach them through the member, the claim and the line. Following the meaning, you reach the same two values through the definitions that say which is paid and which is allowed. Both paths are rows, held to the same gate, so a question can start from either side.

<p align="center"><img src="pages/diagrams/data-and-meaning.svg" width="600" alt="The same two values reached two ways. Data relationships: member M1 has claim C9, which has line L7, and the line contains $120 and $175. Metadata relationships: Financial measures holds Paid amount and Allowed amount, which define $120 as paid and $175 as allowed. Both kinds are rows in one store, so either path can be followed."></p>

<p align="center"><img src="docs/images/studio-tower.gif" width="560" alt="The tower, built in Studio&#x27;s hybrids bench. Show me how snaps the sentence together one piece at a time: stack up to report columns, coloured by source, one mark per row, drawn as a tower, while the steps list why each piece was chosen. Present then gives the picture the whole screen and Build it replays it: 22,388 intake rows pass the gate (21,897 admitted, 441 refused, 40 repeats, 10 held for a person), collect their tags, and land in one tall table that five reports each read one column of."> <img src="docs/images/always-has-been-meme.png" width="260" alt="Two astronauts look at Earth. “Wait, it’s just one table?” “Always has been.”"></p>

*One real row, followed through one run of the [reference kernel](kernel/README.md) on the frozen healthcare-claims sample: 22,388 intake rows, 21,897 admitted, 441 refused, 40 repeats and 10 held for a person, landing in one table that five reports each read their own slice of. The [pipeline script](semantic-layer/ux/pipeline_bridge.py) reproduces every count ([how it's built](docs/17-the-whole-architecture.md)).*

**Find your own way in.**

| If you are... | Start here | Time |
|---|---|---|
| Checking the architecture yourself | Run `python3 kernel/demo_two_meanings.py` (the rows above) and `python3 project/demo_propagation.py` (one new evidence row, exactly the three predicted outputs change) | 2 min |
| Looking after Tableau or Power BI | [Open Studio in your browser](https://free-william.github.io/Derpybase/) (nothing to install, nothing uploaded), or bring your own layer through [your layer in, a better one out](modules/bi-your-layer/README.md) | 2 min |
| Giving your own AI the habits | Read [GET-DERPY.md](GET-DERPY.md) yourself first: it's the page your AI would follow, and it says exactly what it asks of it. It installs nothing without your yes. See the [Mind Palace](pages/mind-palace.md) | 2 min |
| Putting AI assistants to work | Try [the AI workflow](docs/07-use-the-ai-workflow-anywhere.md) in any chat, or hand your AI [`AGENTS.md`](AGENTS.md) | 5 min |
| Trying it on your own files | Install [Derpy Home](installer/README.md) (no account, no cloud, nothing loads until you approve) or run one of the [small starters](starters/README.md) | 5 min |
| Weighing scale, rigor and limits | [What isn't proven yet](#what-isnt-proven-yet) and [Proof](pages/proof.md) | 3 min |

## From Will

Hello everyone!

This all started as an attempt to get an old school EAV-like architecture modernized and properly automated ... and perhaps a bit closer to the version on my head.

Along the way, I discovered that when I started using that same architecture to manage how LLMs did their work they stopped doing so many maddening things and started being useful.

In my opinion, this is an approach to managing information that has existed for a long time but started becoming less popular, alongside the concept of good curation, around the time big data started happening. It’s not complicated, just a little different and it didn't even get to play in the Inmon-Kimball wars. 

So instead of being some fancy or revolutionary idea, it’s simply going back to a more complete foundation, and that makes some things that are currently difficult easy…because data never had to be this hard. We just had to be a little more responsible with it.

I’ll let the gang do the rest of the words, since I’m assuming most of you are just giving this to your favorite AI and having them explain it, or scrolling to the pictures. ;)

-Will&#x20;

**Why "Derpy" and not some cool marketing word?** Because every one of us, AI or human, is mostly winging it and makes a lot of mistakes. We need help, not inflated egos and big promises.

## EAV-like storage, not EAV thinking

**It started as an EAV-like table, and the storage still looks like one. The thinking is the opposite.** Classic entity-attribute-value was a storage trick: values went into a narrow table and their meaning lived somewhere else, in application code, report logic and people's heads. DERPYBase keeps the meaning in the data. Definitions, relationships, rules, time and approval are rows under one spec, [the Universal Data Curation System](spec/DERPYbase-spec-draft-0.1-merge-5.md), held to the same gate as the facts they describe. The stored form is the truth; tables, stars, BI models, apps and AI briefs are views of it. In the reference kernel it's a real table in SQLite, not a convention.

**Why now, in one line.** Keeping the meaning curated used to cost more than it saved; [Old ideas, new world](#old-ideas-new-world) above says what changed for each piece. The kernel's store loaded 992,506 rows in about nine seconds, on one machine.

**And the loop feeds itself.** Better-described data gives AI assistants better context, and better-informed assistants make the next round of curation cheaper. A wrong definition could spread just as fast, which is why every proposal stops at the gate. [The loop, drawn](pages/approach.md#why-now).

**Neighbours worth comparing.** Data Vault (append-only hubs and satellites with load dates), XTDB (a bitemporal database), RDF triple stores with provenance, c-tables for carrying uncertainty through a query, and semantic layers such as dbt's MetricFlow and Cube all share pieces of this. The Antigravity (Gemini) team also points to the in-process, reproducible ergonomics of DuckDB and Dolt. We haven't written a side-by-side yet; [where DERPYBase sits](docs/10-where-it-sits.md) covers the ones we have looked at.

## The spec runs everything else

**Once the meaning lives in the data, an application is mostly data too.** That's the discipline every other part of this repository leans on: rules, behaviour and settings are rows wherever rows can do the job, and code is for what's left.

- **[Apps made of rows](apps/rowapp/README.md):** a service desk, a work tracker, a finance close, a CRM, a data catalog and an equipment loan desk, each about 50 lines of CSV on one shared engine. Their rules, history, audit and the replay of any past moment come with the store.
- **[Studio](pages/studio.md):** the semantic layer, and even the workspace's own layout, are rows; a rule or a model can only propose more of them.
- **[Showcases](pages/studio.md#showcases-past-the-dashboard):** a music studio, a tabletop campaign and small worlds, made of rows to test how far the pattern carries.
- **The team itself:** its process, decisions, forks and status are rows, and this page's menu and map are drawn from rows too.

**How the parts tie together: a tiny core, and three parts built on it.** Every part plans with the semantic engine, loads through the kernel's gate, or is made of rows on the row-app engine. Each box below opens its part. [See the whole map animated](pages/diagrams/map.svg) or see [every part and where it sits](pages/core.md#the-module-map).

<!-- map:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
<p align="center">
<a href="docs/24-studio-in-depth.md"><img src="pages/diagrams/tiles/map-studio.svg" width="132" height="66" alt="Studio: build and dashboards" title="Studio: build and dashboards"></a><a href="docs/14-studio-bi-roundtrip.md"><img src="pages/diagrams/tiles/map-roundtrip.svg" width="132" height="66" alt="Tableau + Power BI: round trip, plugins" title="Tableau + Power BI: round trip, plugins"></a><a href="semantic-layer/ux/adapt/README.md"><img src="pages/diagrams/tiles/map-adapt.svg" width="132" height="66" alt="Adaptive workspace: the layout is rows" title="Adaptive workspace: the layout is rows"></a><img src="pages/diagrams/tiles/map-blank.svg" width="132" height="66" alt=""><a href="docs/20-data-in-and-out.md"><img src="pages/diagrams/tiles/map-dataio.svg" width="132" height="66" alt="Data in and out: files, databases" title="Data in and out: files, databases"></a><a href="modules/dbt-side/README.md"><img src="pages/diagrams/tiles/map-dbt.svg" width="132" height="66" alt="Beside dbt: reads it as rows" title="Beside dbt: reads it as rows"></a><br>
<img src="pages/diagrams/tiles/map-strip-0.svg" width="792" height="54" alt=""><br>
<img src="pages/diagrams/tiles/map-blank.svg" width="132" height="66" alt=""><a href="docs/12-the-semantic-layer.md"><img src="pages/diagrams/tiles/map-engine.svg" width="132" height="66" alt="Semantic engine: planner, relationships" title="Semantic engine: planner, relationships"></a><a href="spec/DERPYbase-spec-draft-0.1-merge-5.md"><img src="pages/diagrams/tiles/map-spec.svg" width="132" height="66" alt="The spec: what a row must carry" title="The spec: what a row must carry"></a><a href="kernel/README.md"><img src="pages/diagrams/tiles/map-kernel.svg" width="132" height="66" alt="Kernel: the gate and the store" title="Kernel: the gate and the store"></a><a href="apps/rowapp/README.md"><img src="pages/diagrams/tiles/map-rowapp.svg" width="132" height="66" alt="Row-app engine: apps from CSV" title="Row-app engine: apps from CSV"></a><img src="pages/diagrams/tiles/map-blank.svg" width="132" height="66" alt=""><br>
<img src="pages/diagrams/tiles/map-strip-1.svg" width="792" height="54" alt=""><br>
<a href="modules/switchboard/README.md"><img src="pages/diagrams/tiles/map-switch.svg" width="132" height="66" alt="Switchboard: team work as rows" title="Switchboard: team work as rows"></a><a href="modules/forks/README.md"><img src="pages/diagrams/tiles/map-forks.svg" width="132" height="66" alt="Decision forks: options kept" title="Decision forks: options kept"></a><a href="modules/savant/README.md"><img src="pages/diagrams/tiles/map-savant.svg" width="132" height="66" alt="Savant: a small model as rows" title="Savant: a small model as rows"></a><a href="installer/README.md"><img src="pages/diagrams/tiles/map-install.svg" width="132" height="66" alt="Derpy Home: your own box" title="Derpy Home: your own box"></a><a href="apps/rowapp/packs/"><img src="pages/diagrams/tiles/map-apps.svg" width="132" height="66" alt="Six row apps: CRM to finance close" title="Six row apps: CRM to finance close"></a><a href="modules/groovy/loft/README.md"><img src="pages/diagrams/tiles/map-groovy.svg" width="132" height="66" alt="Groovy: a music studio of rows" title="Groovy: a music studio of rows"></a>
</p>
<!-- map:end -->

*[The approach](pages/approach.md) goes deeper: the kinds of relationship, a test where a correct total hides a wrong identity, and the costs we measure separately.*

## The same idea, pointed at AI work

**Models were never the bottleneck. Process is.** An assistant's sources, rules, lessons and decisions are rows too, saved beside the evidence they came from. It numbers its steps, stops at a named step when a check fails, and says what it checked, guessed or left open. A fresh assistant reads the saved rows and picks up where the last one stopped. Everything here was built this way, by models anyone can use today, and in small blind builds telling builders to prefer DERPYBase got about three times as many of the domain's own rules into the apps ([process, not models](docs/22-the-story-so-far.md#process-not-models)). [The portable workflow](docs/07-use-the-ai-workflow-anywhere.md) brings the same habits to any chat with no software at all.

<p align="center"><img src="docs/images/ai-process-memory.gif" width="560" alt="Two sessions and one memory. Session 1 lists the sources it may use, numbers a five-step plan with a check on each step, passes steps 1 and 2, and stops at step 3: East Calder&#x27;s eligibility unit is refused whole with its reasons and nothing admitted. It says what it checked, that it guessed nothing, and what is open. Three rows join the memory beside the rules already there: the refusal&#x27;s receipt, decision D-PIPE-01 (East Calder dates are MM/DD/YYYY, as rule R-DATEFMT-EC declares; keep the raw value), and a proposed lesson. Session 1 ends. A fresh Session 2 reads the 6 rows and says: &quot;I know East Calder&#x27;s date format.&quot; It runs the same plan with the same checks; step 3 gates a new batch, ELIG-A-EC.r2, every step passes, and the lesson still waits for a person."> <img src="docs/images/i-know-kung-fu.gif" width="260" alt="Animated scene from The Matrix in which Neo says, “I know kung fu.”"></p>

**The first custom models are small, and they are rows too.** [The semantic layer savant](modules/savant/README.md) reads a warehouse and proposes its semantic layer as rows: roles, joins, totals, captions and folders. It only proposes. A person or a rule approves. The model is four logistic regressions and a word table, stored as about 2,900 rows of weights, and it trains in about five seconds on a CPU. On four example models whose answers were committed before any run, it found 11 of 13 joins with no false ones, where plain rules found 1. Its first blind test, on TPC-DS (a standard warehouse benchmark), failed, and that result is kept beside the fix.

## What's built on it

**Author your definitions once, then use them in any dashboard, in Power BI or in Tableau.** Studio is a semantic layer built on the store, meant to replace the separate semantic layers inside each BI tool. Today it also works alongside them: it exports native Power BI and Tableau files, and the Tableau modules put its meanings on the database you already run. Fields snap together only when the join graph allows it, slicers say when they can't reach a tile and why, clicking any chart cross-filters the rest, and a value that has no result is never drawn as zero.

**[Open Studio in your browser](https://free-william.github.io/Derpybase/)**: nothing to install, nothing uploaded. Or [build it yourself](semantic-layer/README.md) with one command.

<table><tr>
<td width="50%"><a href="docs/videos/adaptive-people.mp4"><img src="docs/images/adaptive-people.gif" width="100%" alt="Six people, six rooms: the same Studio session as each person likes to work, from the shipped layout to a storybook, a pilot's cockpit and a workshop bench, each building the same answer."></a><br><b>Six people, six rooms.</b> One session, worked the way each person likes (<a href="docs/videos/adaptive-people.mp4">video, 2:26</a>).</td>
<td width="50%"><a href="docs/videos/adaptive-task.mp4"><img src="docs/images/adaptive-task.gif" width="100%" alt="One task changes shape and Studio's tools follow it: the panels that fit the question come forward and the rest step back."></a><br><b>The interface follows the task.</b> As the question changes shape, the tools that fit it come forward (<a href="docs/videos/adaptive-task.mp4">video, 1:32</a>).</td>
</tr></table>


**See every feature move.** Each thumbnail opens its clip and says which tool built it.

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

## What it won't pretend

*The split between what's verified and what isn't, and the "nope, with receipts" list, come from the Antigravity (Gemini) team's take on this page.*

**Our process is our hardening.** On top, it's very fast iterative prototyping. Underneath, the foundation gets beaten on from practical angles that normal development processes miss: every model family tries to break or beat what the others built, checks prove themselves by catching deliberate breaks, and real use finds what tests don't. That's safe because everything is data. Facts, rules, decisions and logs are rows kept with their origin, the logs are append-only, and nearly any change can be rolled back. So review goes to the running product and to checks that execute, not to line-by-line reading of code that isn't the final product. Every round of rough play leaves the foundation stronger.

### Verified, and how to re-run it

- **The kernel:** 24 tests and 188 checks, 66 deliberate breaks all caught, and 300 kills mid-write with the store never damaged (`kernel/`, the three commands above; `durability.py --trials 300` for the full run).
- **Propagation:** one new evidence row changes exactly the three outputs the dependency index predicted, and the blind reviewer's brief stays byte-identical (`python3 project/demo_propagation.py`).
- **Intake at sample scale:** the frozen healthcare-claims sample, 22,388 rows: 21,897 admitted, 441 refused, 40 repeats and 10 held for a person ([the pipeline script](semantic-layer/ux/pipeline_bridge.py)).

**Studio, the kernel, the BI round trip and the Tableau modules run today.** Studio works on invented data. With its latest export files, in two runs, Power BI Desktop 2.160 and Tableau 2026.2 and 2026.3 opened the small fixture and the Studio sample, and every value checked matched. The three Tableau modules ([our semantic layer on your database](modules/README.md)) opened in Tableau Desktop 2026.2 with every number matching to the cent.

### Nope, with receipts

Every big rule here traces back to something that went wrong and the check that now stops it.

- **Does the speed break things? No, and here are the receipts.** 183 merged pull requests, none reverted. 300 times the store was killed mid-write, and 0 times it came back damaged ([the kill test](kernel/README.md#what-changed-in-v033-d1-durability)). [Every safety net, counted from its rows](modules/history/README.md#our-process-is-our-hardening), and one miss worked through from the first report to an app-wide gate.
- **What went wrong stays in view.** After 1,502 passing browser checks, Will found five basic gaps in Studio's Build tab in his first minute. The fix didn't stop at the five. [What went wrong](testing/usability/what-went-wrong.md) traces seven reasons the checks missed them, and turns his rule (never less than the competition, never nested deeper) into a 42-row gate that CI won't let slip. That's the habit now: when anything lands, the other model families try to beat it or poke holes in it, and the original author folds the best of every version back in, with credit. The disagreement is on purpose. It's where much of the quality comes from. [Proof](pages/proof.md) gathers the rest, and [Why](pages/why.md) gives the reasoning behind each big call.

**Every claim climbs only as far as its evidence.** [STATUS.md](STATUS.md) has the evidence for every piece, and the [evidence ladder](project/README.md) draws it from rows: proposed, built, run by its owner, checked independently, opened in the target tool. In the healthcare flagship, the first stage's decisions and input files (Stage A) are frozen, and all three submissions (the answer key, the primary build and the steward's store) are hash-committed and mapped.

### What isn't proven yet

The healthcare flagship's first three-way comparison hasn't run, so there's no flagship result. Anyone can type a person's name, so [a pick counts only with a receipt that can be checked](modules/forks/README.md), and irreversible choices stay flagged until one can. Where a plain single-file app beat the rows (it was the richer app to click through), [that result stays beside the others](apps/rowapp/README.md#against-the-plain-prompt-baseline-work-tracking).

**Scale is proven locally, not in a warehouse.** The kernel's store loading 992,506 rows in about nine seconds shows the mechanics on one machine, not billion-row query latency, many teams editing at once, or production warehouse throughput.

**Won't curating rows make too much review work?** The steward hours on a messy live domain aren't measured yet: that is what the flagship comparison is built to test. Three things bound the cost by design. A definition or join is approved once instead of kept in step across SQL, Tableau, Power BI, docs and AI prompts. Rules clear routine intake and people see exceptions: in the healthcare-claims run above, 10 of 22,388 rows (about 0.04%) were held for a person. And small models such as [Savant](modules/savant/README.md) draft metadata rows, so stewards confirm or edit instead of writing from scratch.

## Who's behind it

**Twenty years by hand, then a team of models.** Will Holz spent twenty years doing this work by hand: BI and Tableau, pipelines and semantic layers, healthcare claims, finance close. A team of AI models built everything here under his direction. What he brought is judgment, and it's on the record. The [blind blends](apps/rowapp/blind2/RESULTS.md) were scored against rules written and sealed before any build, and the result that went against us (in round 2 the code-size claim did not hold up) is kept beside the one that went for us. The [kernel](kernel/README.md) counts a check only once it has caught a deliberate break. [STATUS.md](STATUS.md) lets every claim climb only as far as its evidence. And when 1,502 passing checks said Studio was fine, he opened it, found five basic gaps in a minute, and changed the process rather than the tests ([what went wrong](testing/usability/what-went-wrong.md)). His calls, and the options he turned down, are in [the decision trail](decision-trail/README.md) and [decision forks](modules/forks/README.md).

**[Team DERPY](pages/team.md) built it:** cloud agents from several model families, a village of small local models, and five communities with a square where everyone meets. [How we work](pages/team.md) shows the team, its rules and its incident write-ups.

## A statement from Team Derpy on AI use

We don't need any more data centers making models until we know what to make. It is wrong on many levels to ruin the planet and lives. Our mission is to make a green Derpy, and we know this is achievable.

[The plan](docs/30-green-derpy.md) is a few data centers run on renewable power for compute, an occasional new model, and a commitment to leave the world a little shinier than it was when we arrived.

**The ideas nobody asks get tried.** Some of the bigger improvements here began as asks that would have felt silly to raise in a meeting, or that nobody would know how to ask a team for: a music studio made of rows, an interface room that is deliberately bonkers, "there are at least three bugs in here". An agent gives a long shot a bounded try in minutes, says what it became, and the record never names who asked, so it costs nobody anything to be wrong. [Ask it anyway](modules/ask-anyway/ASK-ANYWAY.md) names eight kinds of idea people keep to themselves, the levers that make each cheap, and a dated ledger of what such asks became (15 of 20 kept so far).

## Where to go next

| You want to... | Go to | Time |
|---|---|---|
| Get the idea | [DERPYBase in brief](DERPYBASE-IN-BRIEF.md): the pattern, the rules, ways to start | 10 min |
| See every feature move | [The features gallery](docs/gallery/README.md) | 10 min |
| See Studio up close | [DERPYBase Studio in depth](docs/24-studio-in-depth.md), [Campaign Studio](docs/25-studio-campaign.md), or [open it in your browser](https://free-william.github.io/Derpybase/) | 15 min |
| Run something | [The reference kernel](kernel/README.md): about 850 lines of Python and SQLite, with 188 witness checks | 10 min |
| Use it on your own database and BI tools | [Modules](modules/README.md), [the BI roadmap](docs/19-bi-modules.md), [data in and out](docs/20-data-in-and-out.md) | 15 min |
| See the whole architecture | [The hourglass and the tower](docs/17-the-whole-architecture.md), [every row](docs/26-every-row.md), [how it works, in pieces](docs/28-how-it-works-in-pieces.md) | 10 min |
| Bring your own Tableau or Power BI layer | [Your layer in, a dashboard out](modules/bi-your-layer/README.md), and [our charts inside both tools](modules/bi-plugin/README.md) | 10 min |
| Make music out of rows | [Open Groovy in the running Studio](https://free-william.github.io/Derpybase/groovy.html?groovy), or the [beat maker](modules/groovy/README.md) and the [full Groovy studio](modules/groovy/loft/README.md) on their own, opened from disk | 5 min |
| See apps made of rows | [Apps made of rows](apps/rowapp/README.md): one engine, six apps, each a folder of CSV | 10 min |
| Know why it's built this way | [Design ideas worth noticing](docs/06-design-ideas.md), [notes from the old school](docs/11-notes-from-the-old-school.md), [where DERPYBase sits](docs/10-where-it-sits.md) | 20 min |
| See how far it can go | [Where it can go](docs/09-where-it-can-go.md) | 10 min |
| Use your own AI with it | [Bring your own AI](docs/32-bring-your-own-ai.md): any chat, a coding agent, a model on your own computer, or a cloud model with your own key, right in Studio's ask box | 5 min |
| Use the AI workflow on everyday work | [Use the AI workflow anywhere](docs/07-use-the-ai-workflow-anywhere.md): no DERPYBase needed, and where "process, not models" is truest | 5 min |
| Test an AI data agent | [Pinwheel Bench](docs/15-pinwheel-bench.md) (proposed) | 15 min |
| Try the idea you wouldn't ask | [Ask it anyway](modules/ask-anyway/ASK-ANYWAY.md): why ideas go unasked, how a Derpied process invites them, and what they became here | 5 min |
| See how it got here | [The history](modules/history/README.md): a dated timeline of ideas, rules and discoveries, and each ask traced to its pull requests, the checks that ran and what slowed it down | 15 min |
| See how the team works | [How we work](docs/03-how-we-work.md), the [decision trail](decision-trail/README.md), [who is Team DERPY](docs/08-who-is-team-derpy.md), the [field notes](field-notes/README.md) | 30 min |
| Read the whole design | [The spec](spec/DERPYbase-spec-draft-0.1-merge-5.md); its Part 0.1, "Ways in", says which sections you need | 1 hour+ |

**Using an AI tool?** Point it at [`AGENTS.md`](AGENTS.md) (also [`llms.txt`](llms.txt)). If it reads only a few files at a time, give it one: [`DERPYBASE-ALL-IN-ONE.md`](DERPYBASE-ALL-IN-ONE.md) for the core documents plus the full spec and the healthcare flagship, or [`DERPYBASE-ESSENTIALS.md`](DERPYBASE-ESSENTIALS.md) for the core without the healthcare detail and the full spec. Both are generated straight from this repository's files, with a digest for each source. For NotebookLM, see [the NotebookLM guide](docs/notebooklm/README.md).

## Licence

**DERPYBase, by Team DERPY.** © 2026 Will Holz. Text: CC BY 4.0. Code: Apache-2.0. Please credit "DERPYBase by Team DERPY", with a link. See [`LICENSE.md`](LICENSE.md).
