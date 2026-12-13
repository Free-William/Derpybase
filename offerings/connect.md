<!-- catalog:nav:start -->
<!-- Drawn from offerings/rows/nav.csv by offerings/catalog.py. -->
[Home](../README.md) · [Offerings](README.md) · [Core](core.md) · [Studio](studio.md) · [AI Improvement](ai-improvement.md) · [Portable](portable.md) · **Connect** · [Playground](playground.md) · [Receipts](receipts.md)
<!-- catalog:nav:end -->

# Connect: warehouses, dbt, open standards & document bridges

Meet your data where it already lives. Every bridge in Connect reads external systems into proposed rows through Core's admission gate, respects the licence registry in `installer/packages.csv`, and writes back cleanly without breaking your existing pipelines.

## What Connect owns

- **Files, databases & ELT (`data-io`, `dbconnect`):** Parquet, Arrow, Excel, DuckDB, Postgres, dlt, and Singer in and out. Standard-library CSV/JSONL/SQLite stays in [Core](core.md) (`io-basics`), while shared database connection code (`dbconnect.py`, `core-line` F5) converges here so Studio and Data I/O both declare it cleanly.
- **Beside your dbt project (`dbt-side`):** Reads dbt models, OpenLineage events (Airflow, Dagster, Spark), and dbt OSI metadata as rows — then writes proved assumptions and requirement checks back into your team's YAML with comments preserved and SQL untouched.
- **Open semantic exchange (`ossie`):** Bidirectional exchange with **Apache Ossie** (formerly OSI), keeping tall-table filters native and naming every extension item on the receipt.
- **External dataset catalog (`library`):** Tracks outside datasets as metadata rows (URL, licence, credit, recipe, SHA-256) without ever bundling third-party raw data.
- **Planned roadmap:** Enterprise ETL metadata bridges (Informatica, SSIS, warehouse semantic sync) and **business-process & documentation importers** (SOPs, data dictionaries, runbooks -> sourced proposed rows).

## Try Connect

```sh
python -m unittest modules/ossie/test_ossie.py
```

Read [Data in and out](../docs/20-data-in-and-out.md), [dbt-side](../modules/dbt-side/README.md), and [Apache Ossie](../modules/ossie/README.md).

## Components in Connect

<!-- catalog:table:start -->
<!-- Drawn from offerings/rows/components.csv and bundles.csv. -->
| Component | Kind | Status | Where today | What it does |
|---|---|---|---|---|
| **Data in and out adapters** (`data-io`) | adapter | shipped | [`modules/data-io/`](../modules/data-io/) | Parquet, Excel, DuckDB, Postgres, dlt, and Singer in and out through one licence gate. |
| **Shared database connections** (`dbconnect`) | adapter | shipped | [`modules/bi-blend/dbconnect.py`](../modules/bi-blend/dbconnect.py) -> `modules/connect/` | Shared Postgres connection helper used across data-io and BI modules. |
| **dbt side-by-side bridge** (`dbt-side`) | adapter | shipped | [`modules/dbt-side/`](../modules/dbt-side/) | Read dbt, OpenLineage, and dbt OSI as rows; write proved requirement checks back into YAML untouched. |
| **Apache Ossie open semantic exchange** (`ossie`) | adapter | shipped | [`modules/ossie/`](../modules/ossie/) | Bidirectional exchange with Apache Ossie (formerly OSI) open semantic-model files. |
| **External dataset catalog** (`library`) | adapter | shipped | [`modules/library/`](../modules/library/) | Outside datasets tracked as metadata rows (source, licence, sha256, recipe) without bundling raw data. |
| **Enterprise ETL and warehouse metadata bridges** (`etl-metadata-bridges`) | adapter | planned | [`docs/20-data-in-and-out.md`](../docs/20-data-in-and-out.md) -> `modules/etl-bridges/` | Planned bridges for Informatica, SSIS, and warehouse semantic sync into proposed rows. |
| **Business process and documentation importers** (`business-doc-importers`) | adapter | planned | [`docs/09-where-it-can-go.md`](../docs/09-where-it-can-go.md) -> `modules/doc-import/` | Planned importers turning SOPs, data dictionaries, and process docs into sourced proposed rows. |

### Also bundled here (owned elsewhere)

| Component | Primary home | Role | Why bundled |
|---|---|---|---|
| **Row and column rights** (`rights`) | [Studio](studio.md) | integration | Row/column security and suppression rules travel alongside warehouse and Ossie governance exports. |
<!-- catalog:table:end -->
