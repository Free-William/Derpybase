# Data in and out (draft)

**A blend module, both ends of the road.** `bring_in.py` takes whatever a team already has (files, a database, any Singer tap, any Airbyte source, any dlt pipeline) through the kernel's one gate. `send_out.py` writes the store back out to the formats and places other tools read (Parquet, Arrow, CSV with CSVW, Excel, SQLite, Postgres, any Singer target, any dlt destination), with meanings, keys and every held cell's flag, and reads each target back to check it. With the BI modules (T1, the round trip) and staging and curation (PR 6, PR 10), that covers the whole road: intake, staging, the tall table, the semantic layer, BI and export.

**Status:** DRAFT, proposed. Written and run by a Claude session on 2026-12-03 in a Claude Code cloud container, not the team's sandbox. 46 tests pass there against a live PostgreSQL 16 server, and 34 of 34 deliberate breaks fail the suite (`mutate.py`). Snowflake, BigQuery, Databricks and the other warehouse destinations go through the same dlt code path as the tested Postgres and DuckDB destinations, but haven't been run against those services.

![The whole road: five sources in, one gate, nine targets out, each read back](../../docs/images/data-io-road.png)

Open [`io.html`](io.html): hover a source to see which entity kinds it fed, flip the pharmacy feed between "as of delivery 1" and "now", and open **Licences** for the registry. Every number on the page comes from one run of [`demo.py`](demo.py).

## Point to existing tools; let each licence decide how close they get

DERPYBase's code is Apache-2.0. Nothing here rebuilds a connector. Every outside tool is a row in [`connectors.csv`](connectors.csv) with its licence and the way DERPYBase uses it, and `io_core.license_ok()` decides whether that use is allowed:

| Licence class | Examples | Copy its code into ours | Import it in our process | Run it as its own process, speak its format | Read what it lands in your storage |
|---|---|---|---|---|---|
| Permissive | dlt, Arrow, DuckDB, openpyxl, Singer SDK, Meltano, ADBC, dbt Core | yes, with its notice | yes | yes | yes |
| Weak copyleft | psycopg, psycopg2 | no | yes, installed by the customer, unmodified | yes | yes |
| Copyleft | Sling CLI (GPL-3.0) | no | no | yes | yes |
| Source-available | Airbyte connectors and platform (ELv2), PeerDB (ELv2) | no | no | yes, under the customer's own terms; we never host it | yes |
| Proprietary (and anything unclassified) | Fivetran, Tableau, Power BI, the dbt binary | no | no | no | yes |

Two tests hold it: one refuses any registry row whose use its licence doesn't allow, and one parses every Python file here and refuses an import of any package without a registry row that permits importing it. Nothing is vendored; optional packages are imported only when installed. One conflict to know about: most Airbyte connectors are ELv2, so DERPYBase never imports or bundles them and never offers them as a hosted service. It reads their messages, which follow the MIT-licensed Airbyte protocol. Airbyte's CDK is MIT on PyPI (airbyte-cdk 7.49), and source-faker, the one connector the demo ran, is ELv2.

## In: `bring_in.py`

| Step | Command | Reads | Writes | Check (known-bad input in `test_data_io.py`) |
|---|---|---|---|---|
| 1. Read | (inside plan and load) | A source spec (below) | Streams: typed columns, a key, rows | A header, no repeated or ragged columns, nested objects flattened as `a__b` and lists refused, Singer SCHEMA before RECORD, exact decimals |
| 2. Plan | `bring_in.py plan SOURCE OUT [--store S]` | Streams, and the store's dictionary | `mapping.csv`, `review.md` | What the source declares (a primary key, a column comment, a Singer `description`, our own meanings in a Parquet file or CSVW sidecar) is approved under policy **P-SOURCE-DECLARED**. Everything inferred starts *proposed*. A column that only shares a name with a store key gets its own key until a person merges them (C8). Ids that are already store entities join their kind. A known feed keeps every earlier decision |
| 3. Approve | `bring_in.py approve mapping.csv TARGET [--attr --meaning --type --allowed --blank-meaning --role]` | `mapping.csv` | A row appended | A row a person approves is complete (role, kernel type, meaning) |
| 4. Load | `bring_in.py load SOURCE mapping.csv STORE` | Approved rows only | Tall rows through the kernel's `stage()` and `admit()`; `receipt-<stream>.json` | Every record has a key. Then the kernel's own gate: types, domains, blanks and conflicts held, one meaning per key, all or nothing. An identical reload admits nothing |

Sources: `.csv`/`.tsv`, `.jsonl`, `.parquet`/`.arrow`/`.feather` (pyarrow, or DuckDB when pyarrow is missing), `.xlsx`, a folder of them, `sqlite:///` and `postgresql://` (read-only, through T1's `dbconnect`), `singer:FILE` or `singer:-` for a pipe, `airbyte:FILE?catalog=C`, and anything a dlt pipeline lands through `dlt_bridge.landing(DIR)`.

## Out: `send_out.py`

`send_out.py STORE TARGET [--shape wide|tall|both] [--as-of T] [--approved-only] [--kinds a,b]`

| Target | What travels with the data |
|---|---|
| `parquet:DIR`, `arrow:DIR` | Meanings in each field's metadata (`derpybase.meaning`), key and table name in the schema's |
| `csv:DIR` | A W3C CSVW sidecar per file: types, meanings, primary key |
| `xlsx:FILE` | A note on every header cell, a dictionary sheet |
| `sqlite:///FILE` | Tables, plus `_derpy_comments`, which T1's `dbconnect` reads as comments |
| `postgresql://…?schema=S` | Only into a schema `send_out` owns (marked by its comment); never `public` or a schema holding someone else's tables. One transaction. `COMMENT ON` every table and column, so T1's `connect` reads them back as the owners' meanings, ready for Tableau |
| `singer:FILE` or `singer:-` | SCHEMA (descriptions, key properties), RECORD, STATE, for any Singer target (Meltano runs hundreds) |
| `dlt:DESTINATION[?dataset=D]` | Column descriptions and primary keys, to any dlt destination: Snowflake, BigQuery, Databricks, Redshift, Postgres, DuckDB, MotherDuck, filesystem with Delta or Iceberg. Credentials stay in dlt's own config |

- **wide**: one table per entity kind, plus `derpy_status` naming every cell that's proposed or held. A held value is never written as a blank without its flag.
- **tall**: every store row with both clocks, superseded rows included, plus open holds.
- **derpy_dictionary** goes with both.
- `--approved-only` refuses, naming the cells, rather than leaving anything out. `--as-of` writes what the store believed then.
- **Read-back:** every run writes `receipt.json` with each table's row count, non-blank count per column and sum of every numeric column, computed from the store and then read back from the target. A mismatch fails the run.

Read your own export back in and nothing needs approving twice (`test_our_own_export_reads_back_with_nothing_to_approve`).

## The demo

`python demo.py OUT --pg postgresql://USER:PASSWORD@HOST:5432/DB` runs the whole road:

1. **The team's warehouse**: T1's Heronwood demo, read-only from Postgres.
2. **A pharmacy feed** through a dlt pipeline.
3. **A provider directory**, from a real Singer SDK tap run as its own process ([`fixtures/tap_provider_directory.py`](fixtures/tap_provider_directory.py)). Its ids match the warehouse's providers, so it joins `dim_provider`, and one specialty supersedes the warehouse's. The old value is kept.
4. **Airbyte's source-faker** (ELv2), run in its own environment. Its recorded output is in `fixtures/`.
5. **The pharmacy feed's second delivery**: a corrected amount, a drug class the feed never used before (held: `HOLD-UNKNOWN-CODE`), and the same blank (held: `HOLD-BLANK`). Nobody approves anything, because the feed's decisions are remembered.

Then it sends the store to nine targets, all read back and matching. Two refusals are shown on purpose: someone else's schema, and `--approved-only` while two cells are held. The approvals are scripted stand-ins for a person, and `mapping.csv` says so on every one. Everything is invented.

## Run it

```
python -m unittest test_data_io -v     # 46 tests; Postgres ones run with DERPY_PG_URL set
python mutate.py                        # 34 deliberate breaks, each must fail the suite
python demo.py OUT --pg postgresql://USER:PASSWORD@HOST:5432/DB
python make_page.py --pg postgresql://USER:PASSWORD@HOST:5432/DB     # rebuilds io.html
```

The core is standard library only, on the reference kernel, unchanged. Optional: `pyarrow`, `duckdb`, `openpyxl`, `dlt[duckdb,postgres]`, `singer-sdk`. dlt's anonymous telemetry is switched off unless you switch it back on (`RUNTIME__DLTHUB_TELEMETRY`).

## Not done yet

- ADBC as a direct Arrow path to Snowflake, BigQuery and Flight SQL without dlt (listed in the registry; the driver installs here).
- Debezium change events mapped to supersession, and dbt's `manifest.json` read for descriptions and tests (both listed).
- Lists inside records: refused today, with dlt (child tables) named as the way in.
