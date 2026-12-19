# dbt-side: beside your dbt project, not instead of it

**What it does.** A team already runs dbt. This module reads their project as rows, writes back what we learned (each
assumption the SQL makes, in words, with the requirement it serves or breaks), turns the requirements into dbt tests,
and proves all of it by running the real dbt. Their SQL is never edited. A change we'd suggest to a model is a
proposal beside it, proved in a scratch copy.

It brings over what made the Tableau and Power BI work good:

| What worked in BI | Here |
|---|---|
| Well-documented assumptions | `rows/assumptions.csv`: each assumption the SQL makes, where it is, and whether it agrees with a quoted requirement (`rows/requirements.csv`). They are written into the team's own YAML as descriptions and `meta.derpy`, so they show in dbt docs, the catalog, and OpenLineage. |
| Actually opening it in the real tool | `prove` runs dbt Core on the written copy and reads every written row back from dbt's own manifest. CI does the same on every change (`.github/workflows/dbt-side.yml`). |
| Synthetic twins of semantic layers | `twin/alder_valley/`: an invented school district's dbt project, written the way a busy team often has it: green tests, one wrong number. |
| Requirements to checks (Paper Trail, Trace) | Requirement rows become dbt tests, and each test must catch a known-bad row before we count it. |

## The twin's story, as run

Alder Valley's dbt project builds green: all 8 of its tests pass and every model builds (dbt Core 1.12.8, DuckDB). Its dashboard
column `is_chronically_absent` flags **12** students. The district's policy (`twin/attendance-policy.md`, invented)
counts **30**: excused absences count, half days count half, and the rate is over the days a student was enrolled, not
the whole term. dbt's tests can't see that, because nothing in them says what the number is for.

After `write`, the project carries five assumptions in words, five new checks and one proposal. The build stays green
(the policy check is `severity: warn` and lists the 18 students who disagree), and the proposed model passes every
test, its unit test included. A plain Python count from the seeds gives the same 30 and 12 without any of the SQL.

## Run it

```
pip install -r requirements.txt          # dbt-core, dbt-duckdb, ruamel.yaml, jsonschema
python dbt_side.py write twin/alder_valley OUT     # OUT = a copy with our rows written back + DERPY-RECEIPT.md
python dbt_side.py prove OUT                       # real dbt: six steps, stops at the first that fails
python dbt_side.py read OUT/target READ --store store.db   # dbt's artifacts as rows, through the kernel's gate
python dbt_side.py lineage EVENTS.jsonl lineage.csv         # OpenLineage events (dbt-ol, Airflow, Dagster, Spark)
python dbt_side.py osi OUT/target/osi_document.json ossie.json   # dbt's own OSI document as Apache Ossie
python test_dbt_side.py                            # 28 checks, then 5 deliberate breaks
```

`prove`'s six steps: (1) `dbt build` on the written copy; (2) every approved row reads back from dbt's manifest exactly,
and no proposed row does; (3) every check is a dbt test; (4) on the team's models each check says what its row
expects; (5) with the proposals swapped in, everything passes; (6) every check catches its known-bad row
(`break_row` appended to a seed). Step 6 is the part dbt doesn't do: a dbt test that has never failed hasn't shown it
can.

## Rows, not code

| File | What it decides |
|---|---|
| `rows/artifact_map.csv` | Which parts of `manifest.json`, `catalog.json` and `run_results.json` become which rows and terms |
| `rows/requirements.csv` | Quoted requirement statements, each with its source and section |
| `rows/assumptions.csv` | What the SQL assumes, where, and against which requirement (agrees, conflicts, two meanings) |
| `rows/enrich.csv` | Descriptions and `meta.*` to write, each with origin, status (only `approved` is written) and basis |
| `rows/checks.csv` | dbt tests: kind, requirement, severity, what it should say on the team's model and on the proposal, and its break |
| `rows/proposals.csv` | Model changes we suggest, the unit test they supersede, and the new unit test's rows |
| `rows/openlineage_map.csv` | Which OpenLineage facets become which rows and edges |
| `rows/osi_versions.csv` | How dbt's OSI 0.1.1 document moves to Apache Ossie 0.3.0.dev0 |

`dbt_side.py` is the engine (about 620 lines): readers, the YAML writer, and the prove steps.

## How it writes into a team's files

- **In place, comments kept.** ruamel.yaml round-trip mode keeps comments, flow style (`[unique, not_null]`) and blank
  lines; a description goes right under the name; `meta` goes under `config:` (dbt 1.10+). The diff a team reviews is
  only what we added.
- **Our own file only where nobody described the model yet** (`_derpy_<model>.yml`). dbt refuses a second properties
  entry for the same model ("dbt found two schema.yml entries for the same resource"), so a separate file for an
  already-described model is not an option (decision fork `fork:dbt-writeback`).
- **Tests we own live in `tests/derpy/`** and carry `meta.derpy_check`, so every test traces to its row.
- **Never**: model SQL, names, materializations. Proposals go in `derpy_proposals/` with the receipt.

## Past dbt: the rest of the pipeline

- **OpenLineage** (Apache-2.0) is what Airflow, Dagster, Spark, Flink and `dbt-ol` emit. One reader turns run events into
  jobs, datasets, reads and writes edges, and column `fed_by` edges. On the twin, `dbt-ol build` (openlineage-dbt 1.56.0)
  emitted 26 events; column lineage shows `is_absent` (assumption A1) feeding `is_chronically_absent`, and the
  descriptions we wrote back travel in OpenLineage's documentation facet, so a lineage tool shows them too.
  Airflow, Dagster and Spark weren't run here; their events have the same shape.
- **dbt's own semantic layer.** dbt Core 1.12 writes `target/osi_document.json` (OSI 0.1.1) on every parse. Six rows in
  `osi_versions.csv` make it a valid Apache Ossie 0.3.0.dev0 document, and `modules/ossie` imports it as proposed rows
  (7 native, 4 fallback, on the semantic-model fork in `fixtures/semantic_fork_semantic.yml`).
- **Ingestion** (dlt, Singer, Airbyte, files, Postgres) and export are `modules/data-io`.

## Findings from the real tools

1. dbt refuses a second YAML entry for an already-described model (above).
2. dbt's OSI export writes the ratio metric as `(SUM(...)) / (COUNT(DISTINCT ...))` and labels it ANSI SQL. On SQLite
   it gives **0** (integer division); run there, the chronic absence rate is 0. Observed on SQLite; Postgres divides
   integers the same way (not run here).
3. `modules/ossie`'s import keeps `COUNT(DISTINCT student_attendance.student_id)` verbatim even though count distinct
   is one of its operators: the qualified column name stops the planner. A fix belongs in `modules/ossie`.
4. dbt's semantic layer needs a time spine model and a time dimension on every semantic model before it parses; a mart
   with no date (like the twin's) needs one added.
5. dbt Core 2.0 (Rust, Apache-2.0, alpha since 1 June 2026) is announced by the 1.12 CLI as the default for new
   installs. Our written-back project parses with `dbt parse --use-v2-parser` (dbt-oss 2.0.15). v2 adds Parquet
   artifacts; reading them is the next reader to add.
6. dbt Core sends usage data unless told not to. The twin sets `send_anonymous_usage_stats: false`; the v2 parser still
   tried to reach `p.vx.dbt.com` under `DO_NOT_TRACK=1` (refused by this container's network, so its content is unknown).

## Status

Draft. 28 checks pass in a Claude Code cloud container with dbt Core 1.12.8 and dbt-duckdb 1.11.1, and 5 of 5
deliberate breaks are caught at the step that should catch them. Not reviewed by another model family. Not run: dbt on
Postgres, Snowflake or BigQuery; Airflow, Dagster or Spark emitting OpenLineage; dbt Core 2.0 `build`; a real team's
project. Everything in the twin is invented.

## Next

1. A box runs the kit on Windows with dbt on Postgres (finding 2 for real) and on dbt Core 2.0.
2. Read dbt v2's Parquet artifacts beside the JSON ones.
3. Airflow with the OpenLineage provider on a box: one DAG that runs the twin, events read by `lineage`.
4. Wire `requirements.csv` to Paper Trail and `checks.csv` to Trace when PR 127 lands, so requirements arrive quoted
   from the team's own documents.
5. A Studio view: the lineage graph with each assumption pinned where it enters and every exposure it reaches.

### C09 optional customer reconciliation

Copy `rows/tests/jaffle_customer_value.sql` into the enriched Jaffle Shop
project's `tests/` directory when orders and customer lifetime value cover
the same payments and currency. Each failing row shows the customer, order
total and reported value. Customers without orders may have a null value.
Errors shared by both models can still pass.

Run `python test_jaffle_shop.py` to replay the original ten defects and a
separate balanced swap suggested by Codex on Derpy. Swapping orders 1 and 2
in the customer payment join preserves total revenue but moves $10 from
customer 3 to customer 1. The regression checks both rows and amounts.
