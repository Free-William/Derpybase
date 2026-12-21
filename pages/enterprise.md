<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | [Core](core.md) | [Mind Palace](mind-palace.md) | [Derpish](derpish.md) | [Studio](studio.md) | **Enterprise** | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# DERPYBase Enterprise (But still free!)

*Enterprise-class tools, built to share rather than to sell: open source, with no account and no licence fee.*

**The other parts, working inside the tools a business already runs.** The core keeps the facts and their meaning, the Mind Palace keeps the AI work disciplined, Derpish lets people and agents say what they mean exactly, and Studio is where people build. Enterprise puts them to work beside Tableau, Power BI, dbt and the documents a team already has: definitions authored once and used in every tool, the security those tools expect, and a way in for the requirements and process documents that usually live in someone's inbox.

**It's a proof of concept, and it says so.** Studio's Power BI and Tableau exports, the three Tableau modules and the round trip open in the real desktop tools on invented data, with every checked value matching. No outside team has run them on its own warehouse yet.

## Tableau and Power BI

**Tableau and Power BI compatibility lives here, not in the core.** The round trip, the plugins, "import your layer" and the BI-flavoured semantic layer upgrades are Enterprise modules, so the core stays small and someone who never touches BI never carries them. The floor is never less than those tools do and never more clicks to reach it.

**Start from the layer your team already has.** The page walks through a sample team's Tableau data source and Power BI model (Heronwood); to bring your own file today, use [bi-improve](../modules/bi-improve/README.md) for a `.tds` or [pbi-improve](../modules/pbi-improve/README.md) for a Power BI model. It opens on the layer as Tableau shows it, numbered captions, flat folders and database names, and one press makes it ours: every field keeps its Tableau name and gains a readable caption, a description, a folder, the table and column it comes from, its values and a chart of them, beside a graph of the model. Health meters and the data pane before and after show what changed. Take the captions, meanings and folders it proposes, or write your own, lay out a dashboard, and save native files back. Every field, table and measure name is kept.

<a href="../docs/gallery/bi-tools.md#your-tableau-or-power-bi-layer-in-a-better-one-and-a-dashboard-out"><img align="right" width="176" height="110" src="../docs/gallery/thumbs/your-layer-dashboard-out.gif" alt="A team's own Tableau data source is shown as Tableau's data pane, then one press turns it into our semantic layer: each name flies across and every field gains a caption, a description, where it comes from, its values and a chart, beside a graph of the model. Then a field is renamed, three sheets are laid out and a workbook is saved."></a>

*[Your layer in, a better one and a dashboard out](../modules/bi-your-layer/README.md). Tableau Desktop and Power BI Desktop both open the saved files as shipped.*

<br clear="right">

## The healthcare flagship

**The full enterprise test lives here.** [The healthcare flagship](../starters/healthcare-flagship.md) is an invented payer world (Pinwheel's claims, eligibility and three payers, with over a hundred planted cases) built to run the whole chain at once: intake through the gate, curation, the semantic layer, and dashboards in Studio, Tableau and Power BI. Its first stage's decisions and inputs are frozen, and its answer key is hash-committed and sealed. Its one hard rule is that every planted case ends up handled, held with a reason, or failed at a named step, and none silently vanishes. The same invented data drives Studio, the semantic layer and most of the healthcare examples. [Pinwheel Bench](../docs/15-pinwheel-bench.md) offers the same world as a benchmark for AI data agents, and [patient journeys](../docs/27-patient-journeys.md) draws one invented week of it.

## Reading a disagreement between builds

**When two builds, or a build and an answer key, disagree, the report is a list of disagreements, not a scorecard.** There's no overall pass rate. Each difference is followed down to the first intermediate value where the two part, with the input rows and the rule involved, and then put in one of six classes:

| Class | Meaning | What happens |
|---|---|---|
| Mapping | The difference is in a translation into the shared comparison form | Fix the mapping and keep both versions; it isn't a data disagreement |
| Implementation | A build doesn't do what the frozen rules say | That build publishes a revised run with its own digest; the first stays visible |
| Key | The answer key doesn't follow the frozen rules | The key gets a revision with a new digest; the committed key stays visible |
| Reading | The rules support more than one reading, and the builds chose differently | Recorded as an ambiguity and reported under each reading, not re-scored; a clarification goes into a later, separately marked revision |
| Fixture | The input data contradicts its own declared contract | Recorded as a fixture defect and fixed only in a new input revision, never in place |
| Open | Nobody can yet say which of the above | Held, with a reason. A hold is never a pass |

**Majority isn't truth.** Two builds agreeing against a third settles nothing. The frozen rules decide, and where they can't, the difference is a reading. A case that silently vanishes from any build is a failure, whatever the numbers say. [Pinwheel Bench](../docs/15-pinwheel-bench.md) uses the same triage for key challenges.

## Security, pipelines and documents

**Row-level and object-level security as rows.** [Rights](../modules/rights/README.md) holds who may see which rows, fields and capabilities, and exports them to the BI tools' own security models.

**Beside dbt, not instead of it.** [dbt-side](../modules/dbt-side/README.md) reads a dbt project as rows, so its models and tests sit under the same gate as everything else.

**Blend with what you already run.** Data comes in from the formats and tools people use (Parquet, Excel, dlt, Singer, Postgres) and goes out again, each copy read back and checked. Semantic layers travel through the open Ossie standard. Requirements, SQL, mockups and documents become rows with their origin attached.

**Wrap, don't rebuild.** Each connector carries code only at its boundary with the outside thing, and the licence rule decides what is downloaded.

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [Power BI and Tableau round trip](../docs/14-studio-bi-roundtrip.md) | Studio's layer out to both desktop tools and back, every checked value matching | [Studio](studio.md) |
| [Your layer in, a better one out](../modules/bi-your-layer/README.md) | Import a Tableau or Power BI layer, enrich it, build a dashboard, save it back |  |
| [Bring your layer and leave three ways](../modules/bi-three-ways/README.md) | Your Tableau layer in, out as native sheets, our layer, or our visuals |  |
| [Tableau on your database](../modules/bi-blend/README.md) | A tidy Tableau data pane on the database you already run |  |
| [Improve a Tableau data source](../modules/bi-improve/README.md) | Fix up a Tableau data source you already have |  |
| [Tableau lint](../modules/bi-lint/) | Checks a Tableau layer against the rows |  |
| [Tableau publish](../modules/bi-publish/) | Publishes a checked layer to Tableau |  |
| [Power BI on your database](../modules/pbi-blend/README.md) | Power BI metadata on your database |  |
| [Improve a Power BI model](../modules/pbi-improve/README.md) | Your Power BI semantic model, improved |  |
| [Our charts inside Tableau and Power BI](../modules/bi-plugin/README.md) | A Tableau viz extension and a Power BI custom visual, so the host keeps its data and security |  |
| [Rights](../modules/rights/README.md) | Who may see which rows and columns, enforced by one evaluator and carried out to Tableau and Power BI |  |
| [Layout from metadata](../modules/layout/README.md) | The column metadata key drives indexing, partitioning, load order and load priority; only approved columns are indexed, every column is a view |  |
| [Beside your dbt project](../modules/dbt-side/README.md) | Reads a dbt project as rows, writes back documented assumptions and checks, and proves every check in real dbt |  |
| [Data in and out](../docs/20-data-in-and-out.md) | Parquet, Excel, dlt, Singer and Postgres in and out, each copy read back and checked |  |
| [Apache Ossie](../modules/ossie/README.md) | Our semantic layer in the open interchange standard (was OSI), and Ossie models in as rows |  |
| [Dossier builder](../modules/dossier/README.md) | Documents and history turned into a checked dossier of rows |  |
| [Report Workshop](../starters/report-workshop.md) | Requirements, SQL and mockups to a semantic layer and dashboards |  |
| [The semantic layer savant](../modules/savant/README.md) | A small model stored as rows that works beside the rules: it fills the gaps they leave in a warehouse's semantic layer and proposes rows for a person or a rule to approve | [Core](core.md) |
| [Semantic layer engine](../docs/12-the-semantic-layer.md) | Planner, relationships, transposing and result states: every architecture joined by keys, no cubes | [Core](core.md), [Studio](studio.md) |
| [Healthcare flagship test](../starters/healthcare-flagship.md) | Pinwheel's claims and three payers, Stage A frozen, over a hundred planted cases |  |
| [Pinwheel Bench](../docs/15-pinwheel-bench.md) | The flagship as a benchmark for AI data agents |  |
| [Patient journeys](../docs/27-patient-journeys.md) | The dot-flow viz type: journeys on an abstract care map | [Studio](studio.md) |
| [The engine room](../semantic-layer/ux/engines/README.md) | Studio and the BI plugins detect WebAssembly and the GPU, default to the best engine, check it against the original and fall back with a reason | [Studio](studio.md) |
<!-- parts:end -->

**Try it:** bring your own Tableau or Power BI layer through [your layer in, a better one out](../modules/bi-your-layer/README.md), or a report request to the [Report Workshop](../starters/report-workshop.md).
