# What a DERPYBase holds

A DERPYBase is more than the tall table at its waist: it is everything one curation takes in, moves, builds and sends out. This page is drawn from the rows in [`rows/`](rows/): change a row, run `python spec/footprint/build.py`, and every page that defines a DERPYBase changes with it ([targets.csv](rows/targets.csv) lists them). CI runs `build.py --check` and `test_build.py`.

<!-- footprint:start -->
<!-- Drawn from spec/footprint/rows by spec/footprint/build.py. Change the rows and rerun; don't edit this block. -->
**What a DERPYBase is.** A DERPYBase is one curated store together with everything it takes in, every step that moves data into it, every semantic layer built over it and everything it sends out, each recorded in rows.

A DERPYBase isn't only the tall table at its waist. It is the whole footprint of one curation: the sources, deliveries and meaning that come in (inputs); intake, the view chain, the gate and the transforms beside it (ETL); the one tall store; every semantic layer generated over the store, from stars and wide tables to Tableau and Power BI models; and every output sent out, from dashboards and plugin files to exports, pages and packets for AI. The trail of receipts, holds and decisions ties them together.

Each part belongs to the DERPYBase in one of three ways: as rows it owns, as a generated part whose recipe, version and receipt it owns, or as a description of something that lives in someone else's system. That is what lets any number be walked back to the source cell it came from, and any part be rebuilt, retired or handed on without losing its history; the parts table says how far each part is built.

It can still be small. One CSV and a script make a DERPYBase whose footprint is one input, one gate and one output, and it grows a part at a time through the same rows.

<p align="center"><img src="footprint.svg" width="760" alt="The parts of a DERPYBase in six columns, inputs, ETL, store, semantic layers, outputs and trail, each part coloured by whether the DERPYBase owns it as rows, generates it or describes it, with a dashed edge on parts not fully built."></p>

How each part belongs: **Owned rows**: the rows themselves, never edited in place; corrections sit beside the originals; **Generated**: its recipe rows, the data revision it was built from, its receipt and where it went; marked diverged if someone edits it outside; **Described**: its description (fields, grain, keys, contract), checks of how it behaves, and request rows to its owner; never patched locally.

| Stage | Part | What it is | Belongs as | Today | Where | Spec |
|---|---|---|---|---|---|---|
| Inputs | Source files and deliveries | Each delivery as it arrived, with its source, digest, columns and batch; a column nobody approved stays readable in the delivery and is promoted later with one approval | Owned rows | built | [bring_in.py](../../modules/data-io/bring_in.py) · [test](../../modules/data-io/test_data_io.py) | 10 |
| Inputs | Meaning: dictionary, rules and checks | Every attribute's declared meaning, type and unit, and the rules and checks the gate applies; changes to it cross the gate too | Owned rows | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | C3; 4 |
| Inputs | Documents, requirements and source SQL | Requirement documents, source SQL and mockups turned into rows with their origin attached | Owned rows | partial | [report-workshop.md](../../starters/report-workshop.md) | 10 |
| Inputs | Layers people already have | A team's own Tableau data source or Power BI model, read in as rows so it can be enriched and saved back | Owned rows | built | [README.md](../../modules/bi-your-layer/README.md) · [test](../../modules/bi-your-layer/test_your_layer.js) | 7.1 |
| Inputs | Sources read where they sit | Warehouses and sources the DERPYBase doesn't copy: read under a contract (virtual) or worked beside (alongside), with rare datasets brought in by a side door | Described | proposed | [side-door.md](../../starters/side-door.md) | 7.1; 10 R5 |
| Inputs | Decisions and approvals | What a person or a named policy settled, with its reason, scope and who decided | Owned rows | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | 11 |
| ETL | Intake | Where everything lands first, unvalidated: a row in intake is a claim someone made | Owned rows | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | 1 |
| ETL | The view chain (staging) | Unpivot, typed, converted, coded, keyed, decided, ranked, checked and diff, each a view generated from dictionary rows; the kernel runs these steps inside admit and receipts them, and the chain as separate generated views is still proposed | Generated | partial | [DERPYbase-spec-draft-0.1-merge-5.md](../DERPYbase-spec-draft-0.1-merge-5.md) | 7 |
| ETL | The gate | The only door: admits a whole unit or nothing, records an outcome for every value, and holds what it can't place with a reason | Owned rows | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | C1; C7; 8 |
| ETL | Transforms beside a pipeline | A dbt project read as rows, with documented assumptions and checks written back and proved in real dbt | Described | built | [README.md](../../modules/dbt-side/README.md) · [test](../../modules/dbt-side/test_dbt_side.py) | 9; 7.1 |
| Store | The tall store | One tall table: each fact, definition, rule and link says where it came from, when it was true, when it was learned and who or what approved it | Owned rows | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | 1; C6 |
| Store | Relationships | Links as rows (from, kind, to) with their own identity, rule and approval | Owned rows | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | C5 |
| Store | Current and authoritative views | What is believed now and what is approved, read from the store and never stored apart from it | Generated | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | C4 |
| Semantic layers | The semantic model | Fields, measures, terms, relationships and coverage contracts as rows in the store, planned by the output gate | Owned rows | built | [semantic_layer.py](../../kernel/semantic_layer.py) · [test](../../kernel/test_semantic_layer.py) | docs/12 2; 4 |
| Semantic layers | Surfaces: every shape over one tall table | Tall, partitioned, wide, star, rollups and documents, each generated and registered as a surface row with the revision it was built from, and served only after a witness against the store passes; snowflake, one big table, time series and graph are declared forms not built yet | Generated | built | [semantic_layer.py](../../kernel/semantic_layer.py) · [test](../../kernel/test_semantic_layer.py) | docs/12 3; 20 |
| Semantic layers | Models for other tools | Tableau data sources and workbooks and Power BI TMDL and projects, written from the same rows and read back | Generated | built | [bi_roundtrip.py](../../kernel/bi_roundtrip.py) · [test](../../kernel/test_bi_roundtrip.py) | docs/14 |
| Semantic layers | An overlay on a layer you don't own | Definitions, caveats, decisions and change requests kept beside someone else's warehouse layer; checks compare its behaviour and never transform inside it | Described | partial | [README.md](../../modules/bi-improve/README.md) · [test](../../modules/bi-improve/test_improve.py) | 7.1 |
| Outputs | Dashboards and Studio views | Every chart, dashboard and presentation drawn from the semantic layer, with its exports to slides, PDF and images | Generated | built | [README.md](../../semantic-layer/ux/present/README.md) · [test](../../semantic-layer/ux/present/test_present.js) | docs/24 |
| Outputs | Plugin files | The Tableau viz extension and Power BI custom visual that run our dashboards inside those tools | Generated | built | [README.md](../../modules/bi-plugin/README.md) · [test](../../modules/bi-plugin/test_plugin.js) |  |
| Outputs | Data exports | Parquet, Excel, CSV, Postgres and other copies sent out, each read back and checked against the rows | Generated | built | [send_out.py](../../modules/data-io/send_out.py) · [test](../../modules/data-io/test_data_io.py) | docs/20 |
| Outputs | Pages and wikis | Markdown wiki pages for the dictionary and relationships, rendered from the store and rebuilt whenever it changes | Generated | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | C4 |
| Outputs | Packets and briefs for AI | An assistant's working brief generated from rows with the same rules for meaning, evidence, approval and time as a report | Generated | built | [README.md](../../project/README.md) · [test](../../project/test_project.py) | 16 |
| Trail | Receipts | A numbered record of every step: what it read, what it wrote, what it checked and the result, refused attempts included | Owned rows | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | 11 |
| Trail | A register of every generated part | One row per generated part (recipe, data revision, receipt, where it went, diverged or not), the way surfaces are already registered; today only surfaces carry it, so outputs outside the store aren't registered yet | Owned rows | proposed | [semantic_layer.py](../../kernel/semantic_layer.py) | C4; 8.6 |

24 parts: 19 built with a test, 3 partly built, 2 proposed. Every row is checked in CI: its file and test exist, and a part called built names its test.
<!-- footprint:end -->

## The rows

| File | Holds |
|---|---|
| [definition.csv](rows/definition.csv) | The sentences: short, long, how parts belong, how small it can be |
| [stages.csv](rows/stages.csv) | Inputs, ETL, store, semantic layers, outputs, trail |
| [kinds.csv](rows/kinds.csv) | The three ways a part belongs: owned rows, generated, described |
| [parts.csv](rows/parts.csv) | Every part: stage, what it is, how it belongs, how far it's built (built, partial, proposed), where it lives, its test, its spec section |
| [targets.csv](rows/targets.csv) | Which file shows which form of the definition |

**Adding a part.** Add a row to `parts.csv`. A part called `built` must name a test that exists; `partial` and `proposed` parts name where the design or the nearest work lives. The build refuses an unknown stage or kind, a missing file, and a stage or kind with no parts.

**What's open.** The register of generated parts is proposed: surfaces in the semantic layer are already registered as rows with the data revision they were built from, but dashboards, plugin files, exports and pages are not, so a dashboard can't yet be walked back through a register row to the revision it was drawn from. Extending the surface register to every generated output is the next step that makes the definition fully true in code.
