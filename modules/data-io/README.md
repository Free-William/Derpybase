# Data in and out (draft)

**A blend module, both ends of the road.** `bring_in.py` takes whatever a team already has (files, a database, any Singer tap, any Airbyte source, any dlt pipeline) through the kernel's one gate. `send_out.py` writes the store back out to the formats and places other tools read (Parquet, Arrow, CSV with CSVW, Excel, SQLite, Postgres, any Singer target, any dlt destination), with meanings, keys and every held cell's flag, and reads each target back to check it. With the BI modules (T1, the round trip) and staging and curation (PR 6, PR 10), that covers the whole road: intake, staging, the tall table, the semantic layer, BI and export.

**Status:** DRAFT, proposed. Written and run by a Claude session on 2026-12-03 in a Claude Code cloud container, not the team's sandbox. 65 tests pass there against a live PostgreSQL 16 server, and 68 of 68 deliberate breaks fail the suite (`mutate.py`). Snowflake, BigQuery, Databricks and the other warehouse destinations go through the same dlt code path as the tested Postgres and DuckDB destinations, but haven't been run against those services.

![Five sources come in through one gate and nine targets go out, each read back and checked. The pharmacy feed is shown as of delivery 1 and now, with its held cells, and the licences view says how close each wrapped tool may sit.](../../docs/images/data-in-and-out.gif)

Open [`io.html`](io.html): hover a source to see which entity kinds it fed, flip the pharmacy feed between "as of delivery 1" and "now", and open **Licences** for the registry. Every number on the page comes from one run of [`demo.py`](demo.py).

## Point to existing tools; let each licence decide how close they get

DERPYBase's code is Apache-2.0. Nothing here rebuilds a connector. Every outside tool is a row in [`connectors.csv`](connectors.csv) with its licence and the way DERPYBase uses it, and `io_core.license_ok()` decides whether that use is allowed:

| Licence class | Examples | Copy its code into ours | Import it in our process | Run it as its own process, speak its format | Read what it lands in your storage |
|---|---|---|---|---|---|
| Permissive | dlt, Arrow, DuckDB, openpyxl, Singer SDK, Meltano, ADBC, dbt Core | yes, with its notice | yes | yes | yes |
| Weak copyleft | psycopg, psycopg2 | no (our policy; the LGPL would allow it with conditions) | yes, installed by the customer, unmodified | yes | yes |
| Copyleft | Sling CLI (GPL-3.0) | no | no | yes | yes |
| Source-available | Airbyte connectors and platform (ELv2), PeerDB (ELv2) | no (our policy) | no (our policy) | yes, under the customer's own terms; nobody may offer it to third parties as a hosted service | yes |
| Proprietary (and anything unclassified) | Fivetran, Tableau, Power BI, the dbt binary | no | no | no | yes |

Two tests hold it: one refuses any registry row whose use its licence doesn't allow, and one parses every Python file here and refuses an import of any package without a registry row that permits importing it. Nothing is vendored; optional packages are imported only when installed.

Where the table says "our policy", it's stricter than the licence. ELv2 (most Airbyte connectors, PeerDB) allows use and redistribution, but nobody may offer the software to third parties as a hosted service. DERPYBase never bundles or imports ELv2 code, so those limits never reach its users. It reads the connectors' messages, which follow the MIT-licensed Airbyte protocol. LGPL drivers are imported unmodified and installed by the customer. If the project ever ships a container image or bundle, the LGPL's notice and source terms apply, and so do the notices for the libpq and OpenSSL inside psycopg2-binary. The same goes for a GPL binary such as Sling. A lawyer should look at two questions before anyone offers a hosted DERPYBase: whether letting its users configure ELv2 connectors counts as providing their features as a service, and how SSPL and each BUSL grant should be classed (today they're grouped with ELv2, product by product).

## In: `bring_in.py`

| Step | Command | Reads | Writes | Check (known-bad input in `test_data_io.py`) |
|---|---|---|---|---|
| 1. Read | (inside plan and load) | A source spec (below) | Streams: typed columns, a key, rows | A header, no repeated or ragged columns, nested objects flattened as `a__b` and lists refused, Singer SCHEMA before RECORD, exact decimals |
| 2. Plan | `bring_in.py plan SOURCE OUT [--store S]` | Streams, and the store's dictionary | `mapping.csv`, `review.md` | What the source declares (a primary key, a column comment, a Singer `description`, our own meanings in a Parquet file or CSVW sidecar) is approved under policy **P-SOURCE-DECLARED**. Everything inferred starts *proposed*. A column that only shares a name with a store key gets its own key until a person merges them (C8). Ids that are already store entities join their kind. A known feed keeps every earlier decision |
| 3. Approve | `bring_in.py approve mapping.csv TARGET [--attr --meaning --type --allowed --blank-meaning --role]` | `mapping.csv` | A row appended | A row a person approves is complete (role, kernel type, meaning) |
| 4. Load | `bring_in.py load SOURCE mapping.csv STORE` | Approved rows only | Tall rows through the kernel's `stage()` and `admit()`; `receipt-<stream>.json` | Every record has a key. Then the kernel's own gate: types, domains, blanks and conflicts held, one meaning per key, all or nothing. An identical reload admits nothing |

Sources: `.csv`/`.tsv`, `.jsonl`, `.parquet`/`.arrow`/`.feather` (pyarrow, or DuckDB when pyarrow is missing), `.xlsx`, a folder of them, `sqlite:///` and `postgresql://` (read-only, through T1's `dbconnect`), `singer:FILE` or `singer:-` for a pipe, `airbyte:FILE?catalog=C`, and anything a dlt pipeline lands through `dlt_bridge.landing(DIR)`.

A Singer stream can add nullable columns in later SCHEMA messages, as a dlt landing does. Earlier records get blanks and the first column order is preserved. Each addition must declare one type plus `null`, be optional and have no earlier record value under that name. Changes to keys, identity, existing types, descriptions or required status, and drops or renames stop the read with the stream, line and reason. Split incompatible versions before import.

## Keep the columns you need, promote the rest later

Many sources come with dozens or hundreds of columns nobody wants or understands. Each column sits at a level, and the levels are rows in [`levels.csv`](levels.csv), so a team can add its own:

| Level | What the column gets | How it gets there |
|---|---|---|
| virtual | A view over the recorded delivery, read where it sits. Nothing staged, nothing indexed. The minimum every column of a recorded delivery gets | Any column of a delivery `load` read |
| loaded | Tall rows in the store through the gate, with both clocks, holds and receipts, covered by the store's indexes | `approve` before a load, or `promote` afterwards |
| field | A `field:` row, so [the semantic layer](../../docs/12-the-semantic-layer.md)'s planner can answer with it | `promote --field dimension\|attribute\|measure` |

So which fields go on to the next step is a setting in the metadata, not in code. For a big feed that's one more option on top of the usual ones: take only what a step needs now, or all of it, or anything between. Nothing unapproved is staged (the virtual staging the spec accepted for its next merge; [notes from the old school](../../docs/11-notes-from-the-old-school.md#3-admitting-isnt-copying-virtualise-the-staging), section 3).

Every `load` records the delivery it read in `deliveries.csv` beside `mapping.csv`: the source, its SHA-256, every column it had, and the batch. `bring_in.py view OUT/mapping.csv STREAM --left-out` reads the columns that weren't loaded, straight from that delivery. `bring_in.py levels OUT/mapping.csv --store STORE` lists each column's level.

When someone says "I need that", one call does it:

```
python bring_in.py promote OUT/mapping.csv fills.fill_date STORE
python bring_in.py promote OUT/mapping.csv fills.days_supply STORE --field measure --aggregation sum --period-anchor fill_date
```

That approves the column, admits it from every recorded delivery of the stream with no reload (only that column is staged; nothing already admitted is restated), and with `--field` adds its field row: role, kind, source, label and `--sensitivity` (default `internal`; the planner refuses a field with none), and for a measure its additivity, grain and period anchor, so the planner can answer with it at once. The period anchor is the stream's approved `valid_from` column or a stored date attribute named with `--period-anchor`; it is never guessed. Every check runs before `mapping.csv` changes: a column that would be approved as a key, a bad type or a missing anchor leaves the file as it was, and the approval row is written once the column's rows are in the store. `levels` reads its level names from `levels.csv` and refuses if a level it can tell is missing; a column counts as loaded only when its own stream's kind holds the attribute (a dictionary attribute such as `type` doesn't count; `test_audit3_data_io.py`). The feed keeps the decision, so every later delivery carries the column. A delivery that changed or vanished since it was recorded is refused before anything is approved. A database, a pipe or a protocol stream has no digest, so it is marked "replay unavailable", and its column comes in with the next delivery instead. Tests: `test_a_left_out_column_is_promoted_from_the_recorded_delivery_with_no_reload`, `test_a_promotion_refuses_a_delivery_that_changed_since_it_was_recorded` and `test_promote_with_a_field_role_reaches_the_semantic_layer_in_one_step`.

## Out: `send_out.py`

`send_out.py STORE TARGET [--shape wide|tall|both] [--as-of T] [--approved-only] [--kinds a,b]`

| Target | What travels with the data |
|---|---|
| `parquet:DIR`, `arrow:DIR` | Meanings in each field's metadata (`derpybase.meaning`), key and table name in the schema's |
| `csv:DIR` | A W3C CSVW sidecar per file: types, meanings, primary key. A text cell that starts like a spreadsheet formula (`=` `+` `-` `@`, tab, CR; rows in [`csv_formula_guard.csv`](csv_formula_guard.csv); a plain signed number is left alone) gets a leading `'` so Excel shows it as text; the sidecar marks the column and `bring_in` takes the `'` off again, so the round trip stays exact. A tool that reads the CSV without the sidecar sees the `'` |
| `xlsx:FILE` | A note on every header cell, a dictionary sheet |
| `jsonl:DIR` | The same CSVW sidecar beside each JSON-lines file |
| `sqlite:///FILE` | Tables, plus `_derpy_comments`, which T1's `dbconnect` reads as comments |
| `postgresql://…?schema=S` | Only into a schema `send_out` created (marked by its comment), never `public`, never an existing schema without the mark, and never over a table inside it that lacks `send_out`'s table mark. The check runs inside the same transaction as the writes, under a lock, and the data goes to `psql` over stdin, never to disk. `COMMENT ON` every table and column, so T1's `connect` reads them back as the owners' meanings, ready for Tableau |
| `singer:FILE` or `singer:-` | SCHEMA (descriptions, key properties), RECORD, STATE, for any Singer target (Meltano runs hundreds) |
| `dlt:DESTINATION[?dataset=D]` | Any dlt destination: Snowflake, BigQuery, Databricks, Redshift, Postgres, DuckDB, MotherDuck, filesystem with Delta or Iceberg. On Postgres, DuckDB, Snowflake and Redshift, `send_out` writes `COMMENT ON` every column after the load (tested on Postgres and DuckDB); elsewhere meanings stay as dlt's description hints. A dataset that exists must have been created by `send_out`'s own pipeline, and `public`/`main` are refused. Credentials stay in dlt's own config |

- **wide**: one table per entity kind, plus `derpy_status` naming every cell that's proposed or held. A held value is never written as a blank without its flag. Where a proposal waits beside an approved value for the same period, the cell carries the approved value and `derpy_status` says `proposal waiting`.
- The store is opened through the kernel's own `connect()`, so what `bring_in` writes opens in `derpybase_mini` and its CLI (schema version, `synchronous=FULL`, busy timeout); a store an older `data-io` wrote is upgraded in place. Every call closes its connection.
- Wide tables keep the columns and rows in the order the source sent them. A keyed table leads with `id`, the source's key. Records from a source with no key carry an id made from their content, written last as `derpy_record_id`. Read back in, that column is the key, so the records rejoin themselves.
- `xlsx:FOLDER/` names the workbook after what's in it (`members.xlsx` for one kind, the store's name for several).
- **tall**: every store row with both clocks, superseded rows included, plus open holds.
- **derpy_dictionary** goes with both.
- `--approved-only` refuses, naming the cells, rather than leaving anything out. `--as-of` writes what the store believed then.
- **Read-back:** every run writes `receipt.json` with each table's row count, non-blank count per column, sum of every numeric column and a digest of every column's values, computed from the store and then read back from the target. A mismatch fails the run.
- **Exact numbers:** decimals keep every digit in every target. Parquet, Arrow and dlt get a precision and scale that fit the data (refused past 38 digits, rather than rounded), SQLite keeps them as text, and Excel gets a number only when a double holds it exactly.

Read your own export back in and nothing needs approving twice, in every file format (`test_every_file_format_reads_back_with_nothing_to_approve`: CSV, JSON lines, SQLite, Singer, Excel, Parquet). Parquet needs pyarrow for this; the DuckDB fallback reads the values but not the meanings. `derpy_dictionary`, `derpy_tall` and `derpy_status` are recognised and skipped, because the store they came from already holds them.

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
python -m unittest test_data_io -v     # 109 tests (counted 2026-12-26); the Postgres ones skip without DERPY_PG_URL, and others without their optional package (duckdb, pyarrow, openpyxl, dlt, singer-sdk), each saying which
python mutate.py                        # 192 deliberate breaks (rows in mutants.csv), each must fail the suite
python demo.py OUT --pg postgresql://USER:PASSWORD@HOST:5432/DB
python make_page.py --pg postgresql://USER:PASSWORD@HOST:5432/DB     # rebuilds io.html
```

The core is standard library only, on the reference kernel, unchanged. Optional: `pyarrow`, `duckdb`, `openpyxl`, `dlt[duckdb,postgres]`, `singer-sdk`. dlt's anonymous telemetry is switched off unless you switch it back on (`RUNTIME__DLTHUB_TELEMETRY`).

## Not done yet

- ADBC as a direct Arrow path to Snowflake, BigQuery and Flight SQL without dlt (listed in the registry; the driver installs here).
- Debezium change events mapped to supersession, and dbt's `manifest.json` read for descriptions and tests (both listed).
- Lists inside records: refused today, with dlt (child tables) named as the way in.

### Explicit code lists

Repetition in a delivery never defines a code list. For a controlled identifier such as the retention report's person column, use a separately approved CSV with one `code` per row. Pass its `csv.DictReader` to `bring_in.approve_codes(mapping_path, "visits.person", rows)` as the column approval. The mapping keeps the list across refreshes. Unknown spellings receive HOLD-UNKNOWN-CODE. The mapping format reserves pipes as separators, so a literal pipe or surrounding whitespace in a code row blocks approval. Never split or trim the source ID. Ordinary text columns remain open. Review legacy inferred lists against their original sources before reuse.
