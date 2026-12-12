<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | [Core](core.md) | [Studio](studio.md) | [AI improvement](ai.md) | [Portable](portable.md) | **Connect** | [Playground](playground.md) | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# Connect

**Blend with what you already run.** Data comes in from the formats and tools people use (Parquet, Excel, dlt, Singer, Postgres) and goes out again, each copy read back and checked. Semantic layers travel through the open Ossie standard. Requirements, SQL, mockups and documents become rows with their origin attached.

**Wrap, don't rebuild.** Each connector carries code only at its boundary with the outside thing, and the licence rule decides what is downloaded.

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [Data in and out](../docs/20-data-in-and-out.md) | Parquet, Excel, dlt, Singer and Postgres in and out, each copy read back and checked |  |
| [CSV, JSON lines and SQLite loaders](../modules/data-io/io_core.py) | The standard-library loaders the core needs and nothing more | [Core](core.md), [Portable](portable.md) |
| [Apache Ossie](../modules/ossie/README.md) | Our semantic layer in the open interchange standard (was OSI), and Ossie models in as rows |  |
| [Tableau on your database](../modules/bi-blend/README.md) | A tidy Tableau data pane on the database you already run | [Studio](studio.md) |
| [Power BI on your database](../modules/pbi-blend/README.md) | Power BI metadata on your database | [Studio](studio.md) |
| [Your layer in, a better one out](../modules/bi-your-layer/README.md) | Import a Tableau or Power BI layer, enrich it, build a dashboard, save it back | [Studio](studio.md) |
| [Dossier builder](../modules/dossier/README.md) | Documents and history turned into a checked dossier of rows |  |
| [Report Workshop](../starters/report-workshop.md) | Requirements, SQL and mockups to a semantic layer and dashboards |  |
| [Dataset library](../modules/library/README.md) | Outside datasets as rows: where each lives, its licence, credit and checksum, never the data itself | [Studio](studio.md) |
| [The semantic layer savant](../modules/savant/README.md) | A small model stored as rows that proposes a warehouse's semantic layer for a person or a rule to approve | [Studio](studio.md), [AI improvement](ai.md) |
| [Beside your dbt project](../modules/dbt-side/README.md) | Reads a dbt project as rows, writes back documented assumptions and checks, and proves every check in real dbt |  |
<!-- parts:end -->

**Try it:** [data in and out](../docs/20-data-in-and-out.md), or bring a report request to the [Report Workshop](../starters/report-workshop.md).
