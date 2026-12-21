# What a DERPYBase holds

A DERPYBase is more than the tall table at its waist: it is everything one curation takes in, moves, builds and sends out. This page is drawn from the rows in [`rows/`](rows/): change a row, run `python spec/footprint/build.py`, and every page that defines a DERPYBase changes with it ([targets.csv](rows/targets.csv) lists them). CI runs `build.py --check` and `test_build.py`.

<!-- footprint:start -->
<!-- Drawn from spec/footprint/rows by spec/footprint/build.py. Change the rows and rerun; don't edit this block. -->
**What a DERPYBase is.** A DERPYBase is everything one curation takes in, moves, builds and sends out: its inputs, its ETL, the store at its waist, the semantic layers built over it and its outputs, each recorded in rows.

The tall table is the waist that makes the rest possible, not the whole of it. A DERPYBase also holds the sources, deliveries and meaning that come in (inputs); intake, the view chain, the gate and the transforms beside a pipeline (ETL); every semantic layer generated over the store, from stars and wide tables to Tableau and Power BI models; and every output sent out, from dashboards and plugin files to exports, pages and packets for AI. The trail of receipts, holds and decisions ties them together.

Each part belongs to the DERPYBase in one of three ways: as rows it owns, as a generated part whose recipe, version and receipt it owns, or as a description of something that lives in someone else's system. That is what lets any number be walked back to the source cell it came from, and any part be rebuilt, retired or handed on without losing its history; the parts table says how far each part is built.

Apart from the adapters, which talk to outside tools we don't control and stay thin, every part is either a tight core piece or a module that can be swapped or improved on its own, and each one aims past what the usual version of it does. So making any one part better pays off everywhere it is used.

It can still be small. One CSV and a script make a DERPYBase whose footprint is one input, one gate and one output, and it grows a part at a time through the same rows.

<p align="center"><img src="footprint.svg" width="760" alt="The parts of a DERPYBase in six columns, inputs, ETL, store, semantic layers, outputs and trail, each part coloured by whether the DERPYBase owns it as rows, generates it or describes it, with a dashed edge on parts not fully built."></p>

How each part belongs: **Owned rows**: the rows themselves, never edited in place; corrections sit beside the originals; **Generated**: its recipe rows, the data revision it was built from, its receipt and where it went; marked diverged if someone edits it outside; **Described**: its description (fields, grain, keys, contract), checks of how it behaves, and request rows to its owner; never patched locally.

Its role: **Core**: needs only the rows, the spec, a standard library and a browser; kept small and tight; **Module**: ours and swappable: added, replaced or improved without touching the rest; **Adapter**: talks to an outside tool's formats or engine, which we don't control; kept thin (13 core, 6 module, 5 adapter).

That makes a DERPYBase a suite that takes plugins. The core and the modules are the suite, the minimum a DERPYBase does itself; the adapters are its plugin slots. Everything inside that line, and the engines it currently stands on, is open to being rebuilt from scratch and tried more than one way.

| Role | From scratch? |
|---|---|
| Core | Open: inside the minimum boundary, so it can be rebuilt from scratch and tried several ways |
| Module | Open: part of the suite, so any module can be rebuilt from scratch or replaced by a better try |
| Adapter | Open for the adapter itself; the outside tool behind it is a plugin slot, not ours to rebuild |

| Stage | Part | What it is | Beyond the usual | Belongs as | Role | Today | Where | Spec |
|---|---|---|---|---|---|---|---|---|
| Inputs | Source files and deliveries | Each delivery as it arrived, with its source, digest, columns and batch | Typical loads take a whole file or nothing; here a column nobody approved stays readable in the recorded delivery and is promoted later by one approval, with no reload | Owned rows | Module | built | [bring_in.py](../../modules/data-io/bring_in.py) · [test](../../modules/data-io/test_data_io.py) | 10 |
| Inputs | Meaning: dictionary, rules and checks | Every attribute's declared meaning, type and unit, and the rules and checks the gate applies; changes to it cross the gate too | A dictionary that gates admission rather than a wiki written afterwards; changes to it cross the same gate | Owned rows | Core | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | C3; 4 |
| Inputs | Documents, requirements and source SQL | Requirement documents, source SQL and mockups turned into rows with their origin attached | Requirements and SQL become sourced rows beside the data instead of staying in someone's inbox | Owned rows | Module | partial | [report-workshop.md](../../starters/report-workshop.md) | 10 |
| Inputs | Layers people already have | A team's own Tableau data source or Power BI model, read in as rows so it can be enriched and saved back | Their layer comes back richer (captions, descriptions, lineage, values) and is saved back into their own tool | Owned rows | Adapter | built | [README.md](../../modules/bi-your-layer/README.md) · [test](../../modules/bi-your-layer/test_your_layer.js) | 7.1 |
| Inputs | Sources read where they sit | Warehouses and sources the DERPYBase doesn't copy: read under a contract (virtual) or worked beside (alongside), with rare datasets brought in by a side door | Supplements a pipeline it doesn't own with request rows to the owner instead of local patches | Described | Module | proposed | [side-door.md](../../starters/side-door.md) | 7.1; 10 R5 |
| Inputs | Decisions and approvals | What a person or a named policy settled, with its reason, scope and who decided | Decisions are rows with a scope and a reason that later runs reuse, not chat history | Owned rows | Core | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | 11 |
| ETL | Intake | Where everything lands first, unvalidated: a row in intake is a claim someone made | Every arrival is kept as a claim, so refusals and holds can be explained later | Owned rows | Core | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | 1 |
| ETL | The view chain (staging) | Unpivot, typed, converted, coded, keyed, decided, ranked, checked and diff, each a view generated from dictionary rows; the kernel runs these steps inside admit and receipts them, and the chain as separate generated views is still proposed | Every staging step is generated from dictionary rows and receipted, so the ETL can be run for one field | Generated | Core | partial | [DERPYbase-spec-draft-0.1-merge-5.md](../DERPYbase-spec-draft-0.1-merge-5.md) | 7 |
| ETL | The gate | The only door: admits a whole unit or nothing, records an outcome for every value, and holds what it can't place with a reason | All or nothing per unit plus named holds, where typical ETL fails the job or loads silently | Owned rows | Core | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | C1; C7; 8 |
| ETL | Transforms beside a pipeline | A dbt project read as rows, with documented assumptions and checks written back and proved in real dbt | Writes documented assumptions and checks back into dbt and proves them in real dbt, without taking the project over | Described | Adapter | built | [README.md](../../modules/dbt-side/README.md) · [test](../../modules/dbt-side/test_dbt_side.py) | 9; 7.1 |
| Store | The tall store | One tall table: each fact, definition, rule and link says where it came from, when it was true, when it was learned and who or what approved it | Two clocks (when true, when learned) and origin and approval on every row; corrections sit beside originals | Owned rows | Core | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | 1; C6 |
| Store | Relationships | Links as rows (from, kind, to) with their own identity, rule and approval | Links carry their own rule and approval, so hierarchies are queried rather than baked into tables | Owned rows | Core | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | C5 |
| Store | Current and authoritative views | What is believed now and what is approved, read from the store and never stored apart from it | Views, never copies, so they can't drift from the store | Generated | Core | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | C4 |
| Semantic layers | The semantic model | Fields, measures, terms, relationships and coverage contracts as rows in the store, planned by the output gate | The model lives in the store with the same approval and history as the data | Owned rows | Core | built | [semantic_layer.py](../../kernel/semantic_layer.py) · [test](../../kernel/test_semantic_layer.py) | docs/12 2; 4 |
| Semantic layers | Surfaces: every shape over one tall table | Tall, partitioned, wide, star, rollups and documents, each generated and registered as a surface row with the revision it was built from, and served only after a witness against the store passes; snowflake, one big table, time series and graph are declared forms not built yet | Every shape comes from one tall table and is witnessed against it before it serves; no cubes | Generated | Core | built | [semantic_layer.py](../../kernel/semantic_layer.py) · [test](../../kernel/test_semantic_layer.py) | docs/12 3; 20 |
| Semantic layers | Models for other tools | Tableau data sources and workbooks and Power BI TMDL and projects, written from the same rows and read back | One set of rows writes both Tableau and Power BI, and each is read back and checked | Generated | Adapter | built | [bi_roundtrip.py](../../kernel/bi_roundtrip.py) · [test](../../kernel/test_bi_roundtrip.py) | docs/14 |
| Semantic layers | An overlay on a layer you don't own | Definitions, caveats, decisions and change requests kept beside someone else's warehouse layer; checks compare its behaviour and never transform inside it | Curation beside a layer you can't change, with checks that never transform inside it | Described | Module | partial | [README.md](../../modules/bi-improve/README.md) · [test](../../modules/bi-improve/test_improve.py) | 7.1 |
| Outputs | Dashboards and Studio views | Every chart, dashboard and presentation drawn from the semantic layer, with its exports to slides, PDF and images | Every chart is drawn from the semantic layer rows, and every element is itself a control | Generated | Module | built | [README.md](../../semantic-layer/ux/present/README.md) · [test](../../semantic-layer/ux/present/test_present.js) | docs/24 |
| Outputs | Plugin files | The Tableau viz extension and Power BI custom visual that run our dashboards inside those tools | Our dashboards run inside Tableau and Power BI while those tools keep their own data and security | Generated | Adapter | built | [README.md](../../modules/bi-plugin/README.md) · [test](../../modules/bi-plugin/test_plugin.js) |  |
| Outputs | Data exports | Parquet, Excel, CSV, Postgres and other copies sent out, each read back and checked against the rows | Each copy is read back and checked against the rows, with meanings carried in the schema | Generated | Adapter | built | [send_out.py](../../modules/data-io/send_out.py) · [test](../../modules/data-io/test_data_io.py) | docs/20 |
| Outputs | Pages and wikis | Markdown wiki pages for the dictionary and relationships, rendered from the store and rebuilt whenever it changes | Rebuilt from the store, never hand-edited; a hand edit is marked diverged and comes home as a proposal | Generated | Core | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | C4 |
| Outputs | Packets and briefs for AI | An assistant's working brief generated from rows with the same rules for meaning, evidence, approval and time as a report | An assistant's context is generated under the same rules as a report | Generated | Module | built | [README.md](../../project/README.md) · [test](../../project/test_project.py) | 16 |
| Trail | Receipts | A numbered record of every step: what it read, what it wrote, what it checked and the result, refused attempts included | Refused attempts get receipts too | Owned rows | Core | built | [derpybase_mini.py](../../kernel/derpybase_mini.py) · [test](../../kernel/test_derpybase_mini.py) | 11 |
| Trail | A register of every generated part | One row per generated part (recipe, data revision, receipt, where it went, diverged or not), the way surfaces are already registered; today only surfaces carry it, so outputs outside the store aren't registered yet | Every generated part traceable to the data revision it was built from | Owned rows | Core | proposed | [semantic_layer.py](../../kernel/semantic_layer.py) | C4; 8.6 |

24 parts: 19 built with a test, 3 partly built, 2 proposed. Every row is checked in CI: its file and test exist, and a part called built names its test.

**What it stands on.** **Foundation**: An engine or runtime the suite currently stands on; open to being rebuilt from scratch, tried more than once, and kept only where it keeps winning. **Plugin slot**: An outside tool, format or system people already run; we speak to it through a thin adapter and don't try to replace it.

| Stands on | Kind | Side | Used by | Our tries so far | Note |
|---|---|---|---|---|---|
| SQLite (Python's sqlite3) | engine | Foundation | Intake, The gate, The tall store, Relationships, Current and authoritative views, Decisions and approvals, Meaning: dictionary, rules and checks, The semantic model, Surfaces: every shape over one tall table, Pages and wikis, Receipts | [README.md](../../modules/derpish/findings/kernel/README.md) | The kernel's gate and store; one try so far is the kernel's gate rewritten as Derpish rows, run beside derpybase_mini |
| DuckDB (native and in the browser) | engine | Foundation | Source files and deliveries, Dashboards and Studio views | [wreck.html](../../semantic-layer/ux/wreck/wreck.html) | Reads Parquet and backs Studio's big tables; one try so far is a compact WebAssembly and C store for a dashboard |
| The browser's DOM, canvas and WebGPU | runtime | Foundation | Dashboards and Studio views, Pages and wikis | [README.md](../../semantic-layer/ux/engines/README.md) | Where every chart is drawn; the engine room tries GPU first with exact fallbacks |
| Python's standard library (csv, json) | runtime | Foundation | Source files and deliveries, Data exports, Meaning: dictionary, rules and checks | none yet | Loaders the core needs and nothing more |
| Apache Arrow and Parquet (pyarrow) | format | Plugin slot | Source files and deliveries, Data exports | none yet | A format we must read and write as others do; the library behind it is replaceable |
| Excel files (openpyxl) | format | Plugin slot | Source files and deliveries, Data exports | none yet | A format we must speak; the library is replaceable |
| dlt, Singer and Airbyte protocols | protocol | Plugin slot | Source files and deliveries, Sources read where they sit | none yet | Other people's connectors; we read and write their messages |
| Postgres, Snowflake and other warehouses | engine | Plugin slot | Data exports, Sources read where they sit, An overlay on a layer you don't own | none yet | Someone else's system: read under a contract or written into a schema we own |
| Tableau | tool | Plugin slot | Layers people already have, Models for other tools, Plugin files, An overlay on a layer you don't own | none yet | Their app and formats; only the adapter is ours |
| Power BI | tool | Plugin slot | Layers people already have, Models for other tools, Plugin files | none yet | Their app and formats; only the adapter is ours |
| dbt | tool | Plugin slot | Transforms beside a pipeline | none yet | Their project; we read it as rows and write checks back |
<!-- footprint:end -->

## The rows

| File | Holds |
|---|---|
| [definition.csv](rows/definition.csv) | The sentences: short, long, how parts belong, how small it can be |
| [stages.csv](rows/stages.csv) | Inputs, ETL, store, semantic layers, outputs, trail |
| [kinds.csv](rows/kinds.csv) | The three ways a part belongs: owned rows, generated, described |
| [roles.csv](rows/roles.csv) | Core (tight), module (swappable) or adapter (talks to an outside tool, kept thin), and whether each is open to rebuilding from scratch |
| [ground.csv](rows/ground.csv) | What the parts stand on (SQLite, DuckDB, the browser, Tableau, dbt...), which parts use it, and our tries at rebuilding it so far |
| [sides.csv](rows/sides.csv) | Foundation (open to rebuilding from scratch) or plugin slot (an outside tool we speak to through an adapter) |
| [parts.csv](rows/parts.csv) | Every part: stage, what it is, how it belongs, its role, how far it's built (built, partial, proposed), where it lives, its test, its spec section, and how it goes beyond the usual version of it |
| [targets.csv](rows/targets.csv) | Which file shows which form of the definition |

**Adding a part.** Add a row to `parts.csv`, including how it goes beyond the usual version (the build refuses a part without one). A part called `built` must name a test that exists; `partial` and `proposed` parts name where the design or the nearest work lives. The build refuses an unknown stage or kind, a missing file, and a stage or kind with no parts.

**This is the map for from-scratch work.** Everything inside the core and module line, and every foundation in `ground.csv`, is open to being rebuilt from scratch and tried more than one way. A new try adds or updates its `tries` path, so this stays the single list of parts and what they stand on.

**What's open.** The register of generated parts is proposed: surfaces in the semantic layer are already registered as rows with the data revision they were built from, but dashboards, plugin files, exports and pages are not, so a dashboard can't yet be walked back through a register row to the revision it was drawn from. Extending the surface register to every generated output is the next step that makes the definition fully true in code.
