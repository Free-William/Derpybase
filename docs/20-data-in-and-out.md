# Data in and out: the whole road, end to end (draft)

**Status:** DRAFT, proposed, not reviewed by the team. Written by a Claude session on 2026-12-03 in a Claude Code cloud container, at our human's request. Stacked on the BI modules roadmap (PR 25, [doc 19](19-bi-modules.md)). The module is [`modules/data-io/`](../modules/data-io/README.md).

## 0. The ask

Set up import and export modules, so DERPYBase can say it covers the end-to-end data management process. The modules should point to existing solutions with licences as permissive as ours or more so, and blend with the tools a team already runs.

## 1. The answer, in one paragraph

Yes, with one refinement: the licence decides *how close* a tool may get, not whether we can work with it at all. DERPYBase's code is Apache-2.0, so permissive tools (Apache-2.0, MIT, BSD) are imported directly, and every built adapter sits on one of them: dlt, Apache Arrow, DuckDB, openpyxl, the Singer SDK. LGPL drivers (psycopg) are imported unmodified when the customer installs them. GPL tools (Sling) and source-available tools (Airbyte's ELv2 connectors, PeerDB) also work, as their own processes under the customer's terms. We read and write their open message formats (Singer, the MIT-licensed Airbyte protocol), so their licence never reaches our code. Proprietary platforms (Fivetran, Tableau, Power BI) blend by landing data where we read it, or by opening files we write. Restricting ourselves to permissive tools would have dropped most of Airbyte's catalogue, and we don't need to.

**Conflicts flagged:** most Airbyte connectors (ELv2) and PeerDB (ELv2) may not be bundled, imported, or offered by us as a hosted service. Sling (GPL-3.0) may not be imported or linked. psycopg and psycopg2 (LGPL) may not be vendored or patched. None of these is used that way, and `test_data_io.py` fails if one ever is.

## 2. Where this sits on the road

| Stage | Module | State |
|---|---|---|
| Intake | **`bring_in.py`**: files, databases, Singer taps, Airbyte sources, dlt pipelines | Built here |
| Staging and curation | Studio's mapping canvas and Curate tab (PR 6, PR 10); `mapping.csv` + `review.md` here | Built (drafts) |
| The tall table | The reference kernel's gate (`admit()`), unchanged | Built |
| Semantic layer | PR 1, PR 23 | Built (drafts) |
| BI | T1/T1b/T1c (PR 25 to 27), round trip (PR 2, PR 9) | Built; round trip Desktop-verified |
| Export | **`send_out.py`**: Parquet, Arrow, CSV + CSVW, Excel, SQLite, Postgres, Singer, dlt | Built here |

The two ends meet: `send_out` writes Postgres with `COMMENT ON` every column, and T1's `connect` reads those comments back as the owners' meanings, so the export is a Tableau-ready source. Doc 19's T5 ("intake connectors") becomes this module's job: Postgres and SQLite came with T1, and files, Singer, Airbyte and dlt come here. SQL Server, Snowflake and Databricks as *sources* arrive through dlt's `sql_database` source or a Singer tap, with no new adapter.

## 3. Design choices

1. **One gate.** Nothing new decides what enters the store. Readers make streams, the plan makes `mapping.csv`, and the kernel's `stage()` and `admit()` do the rest. The kernel is unchanged; the module opens its schema on a file and adds two indexes.
2. **Declared versus inferred.** What a source's owners declared (keys, column comments, Singer descriptions, our own meanings coming back) is approved under a named policy, P-SOURCE-DECLARED. What the plan infers stays proposed and never loads.
3. **Same name is not same meaning.** A column that shares a name with a store key gets its own key until a person merges them, because two different meanings under one key is what C8 forbids. The demo's pharmacy `paid_amt` stays apart from the warehouse's claim `paid_amt`.
4. **Known feeds don't ask twice.** The second delivery of a feed reuses every decision. It only stops on what's new, and what's new is held, not dropped.
5. **Nothing goes out quietly.** Wide exports carry a `derpy_status` column. `--approved-only` refuses rather than leave rows out. Every target is read back and compared with the store.
6. **Writes only where we own the space.** Postgres export writes only into a schema it marked as its own, in one transaction.

## 4. Evidence

From one cloud run (2026-12-03): 46 tests pass, including live PostgreSQL 16 (read-only intake, export, comments read back through T1, someone else's schema refused, a failed export changing nothing, dlt to Postgres). 34 of 34 deliberate breaks fail the suite. The demo admits 14,412 warehouse rows plus four other sources, holds 3 values with their evidence, and sends nine targets that all read back matching. The Singer tap is a real Singer SDK tap run as its own process. The Airbyte input is the recorded output of a real `source-faker` 7.2.4 run, in its own environment.

**Not yet run:** the dlt destinations for Snowflake, BigQuery, Databricks and Redshift (same code path as the tested ones, no accounts here). Lists inside records are refused, with dlt named as the way in.

## 5. Next, in order

1. Run `dlt:snowflake` against a real account. It's a configuration change, not code.
2. ADBC (Apache-2.0) as an Arrow-native path to Snowflake, BigQuery and Flight SQL.
3. Read dbt's `manifest.json` for descriptions and tests: dbt Core is Apache-2.0, and many teams' meanings already live there.
4. Debezium change events as supersession: a CDC stream is already "a newer value replaces, the old one is kept".
