<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | **Core** | [Brain Carnival](brain-carnival.md) | [Derpish](derpish.md) | [Studio](studio.md) | [Enterprise](enterprise.md) | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# DERPYBase Core

**The whole hourglass: data and meaning come in at the top, one curated store sits at the waist, and every view anyone needs comes out at the bottom.** The spec says what a row must carry. The kernel's gate decides what gets in. Curation (a person approving, a rule clearing routine cases, a small model like the savant filling the gaps the rules leave) settles what the gate holds. The semantic layer engine plans every answer from the rows and generates the stars, wide tables, rollups and BI models people read, and the viz kit draws them. It is a [complete semantic layer](../spec/complete-layer/README.md): a star, a data mart and key-set filters answer together, with no fan or chasm traps, and the whole middle can be explored. The [Brain Carnival](brain-carnival.md), [Studio](studio.md) and [Enterprise](enterprise.md) are all built on this.

**Small on purpose.** Everything is a row in one tall table: each fact, definition, rule, link and decision says where it came from, when it was true, when it was learned, and who or what approved it. A gate admits a batch, holds what it can't place, or refuses it whole; nothing is edited in place, and every view is rebuilt from the rows.

**Every step keeps only what its metadata selects.** Each column of a delivery sits at a level kept as rows: readable as a view over the delivery at the very least, loaded through the gate once approved, and in the semantic layer once it has a field row. A one-big-table build carries only the columns it is given. A wide source doesn't have to come in whole, and a column someone later needs is promoted with one approval, from the delivery already recorded, not by rewriting a pipeline ([how intake does it](../modules/data-io/README.md#keep-the-columns-you-need-promote-the-rest-later)).

**The test for what's core is dependency, not fanciness.** A piece is core if it needs only the rows, the spec, the language's standard library and a browser ([the core line](../spec/candidate-core-and-modules.md), checked in CI by [tools/core-line](../tools/core-line/README.md)). That's why the semantic layer engine and the viz kit sit here: every semantic-layer element is itself a viz, and Studio, the Selves and the team views all draw with the same kit.

## What a DERPYBase holds

<!-- footprint:start -->
<!-- Drawn from spec/footprint/rows by spec/footprint/build.py. Change the rows and rerun; don't edit this block. -->
**What a DERPYBase is.** DERPYBase is a Universal Data Curation System. A DERPYBase is everything one curation takes in, moves, builds and sends out: its inputs, its ETL in both directions, the store at its waist, the semantic layers built over it, its outputs and drafts, and the trail that ties them together, each recorded in rows.

The tall table is the waist that makes the rest possible, not the whole of it. A DERPYBase also holds the sources, deliveries, meaning and decisions that come in, and the edits and proposals that come home (inputs); intake, the view chain, the gate, rules in Derpish and the transforms that shape rows for each destination (ETL); every semantic layer generated over the store, from stars and wide tables to rights and Tableau, Power BI and Ossie models; every output, sent or still a draft, from dashboards, apps and plugin files to exports, pages and packets for AI; and the trail of receipts, holds and decisions.

<p align="center"><img src="../spec/footprint/footprint.svg" width="760" alt="The parts of a DERPYBase in six columns, inputs, ETL, store, semantic layers, outputs and trail, each part coloured by whether the DERPYBase owns it as rows, generates it or describes it, with a dashed edge on parts not fully built."></p>

- **Inputs:** Source files and deliveries; Meaning: dictionary, rules and checks; Documents, requirements and source SQL; Layers people already have; Sources read where they sit; Decisions and approvals; Edits and proposals that come home.
- **ETL:** Intake; The view chain (staging); The gate; Rules and transforms in Derpish; Outbound transforms; Transforms beside a pipeline.
- **Store:** The tall store; Relationships; Current and authoritative views.
- **Semantic layers:** The semantic model; Surfaces: every shape over one tall table; Rights: who sees which rows and columns; Models for other tools; An overlay on a layer you don't own.
- **Outputs:** Dashboards and Studio views; Apps made of rows; Plugin files; Data exports; Pages and wikis; Drafts and intermediate results; Packets, briefs and live access for AI.
- **Trail:** Receipts; Holds; A register of every generated part.

Each artifact belongs in one of three ways, and one part can hold all three: rows the DERPYBase owns; a generated artifact whose recipe, version and receipt it owns, never replaced while it is marked diverged until its edits come home and are decided; or a description of something that lives in someone else's system. The design is that any number can be walked back to the source cell it came from and any part rebuilt, retired or handed on without losing its history; the parts table says how far each part does that today.

Apart from the adapters, which talk to outside tools we don't control and stay thin, every part is either a tight core piece or a module that can be swapped or improved on its own, and each one aims past what the usual version of it does. So making any one part better pays off everywhere it is used.

That makes a DERPYBase a suite that takes plugins. The core and the modules are the suite, the minimum a DERPYBase does itself; the adapters are its plugin slots. Everything inside that line is open to being rebuilt and tried more than one way; the database underneath is not ours to replace.

DERPYBase bundles DuckDB by default for large queries and Studio's big tables. The reference kernel runs the gate, store and semantic layer on SQLite. You can import and export data through Postgres and Parquet. Hosting the store on Postgres or Snowflake is proposed. DERPYBase adds curation on top of the database through reusable rows, the gate and the semantic layer. The design calls for SQL on the host to enforce holds instead of guesses, two clocks and receipts. Any faster implementation we build is optional and must match the host's answer.

Security works the way it does everywhere else: people sign in through your identity provider, and the host database or BI tool enforces who sees which rows and columns with its own policies, written out from our rights rows. Our own rights evaluator stays as the check those policies must agree with, and the extras (four-eyes changes, who-could-see audits, an AI acting for a person, people's requests) sit on top as options.

It can still be small. One CSV and a script make a DERPYBase whose footprint is one input, one gate and one output, and it grows a part at a time through the same rows.

Every part, how it belongs, its role, how it goes beyond the usual and how far it is built: [the footprint](../spec/footprint/README.md) (31 parts: 24 built, each naming a test that uses it, 5 partly built, 2 proposed; 16 core, 9 module, 6 adapter).
<!-- footprint:end -->

## The module map

Every part as a row, and the core and the four parts built on it (Brain Carnival, Derpish, Studio, Enterprise) as columns. A blue line joins the dots of a part that sits in more than one. It's drawn from [the same rows](rows/) as this menu.

<p align="center"><img src="module-map.svg" width="760" alt="The core, Brain Carnival, Derpish, Studio and Enterprise as columns and every part as a row. A dot marks where a part sits; a blue line joins the dots of a part that sits in more than one."></p>

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [The reference kernel](../kernel/README.md) | The gate and the store in about 1,500 lines of Python and SQLite plus its rules as rows, 404 witness checks, 171 deliberate breaks all caught |  |
| [The spec](../spec/DERPYbase-spec-draft-0.1-merge-5.md) | The whole design, draft 0.1 merge 5; Part 0.1 says which sections a goal needs |  |
| [Semantic layer engine](../docs/12-the-semantic-layer.md) | Planner, relationships, transposing and result states: every architecture joined by keys, no cubes | [Studio](studio.md), [Enterprise](enterprise.md) |
| [The viz kit](../semantic-layer/ux/viz/) | The default viewer's charts: every semantic-layer element is itself a viz, and Studio, Selves and team views draw with it | [Studio](studio.md) |
| [CSV, JSON lines and SQLite loaders](../modules/data-io/io_core.py) | The standard-library loaders the core needs and nothing more |  |
| [Row-app engine](../apps/rowapp/README.md) | One shared engine that turns a folder of CSV into a working app | [Studio](studio.md) |
| [The semantic layer savant](../modules/savant/README.md) | A small model stored as rows that works beside the rules: it fills the gaps they leave in a warehouse's semantic layer and proposes rows for a person or a rule to approve | [Enterprise](enterprise.md) |
| [The complete semantic layer](../spec/complete-layer/README.md) | A star, data marts and key-set filters in one layer, with no fan or chasm traps and the whole middle explorable | [Enterprise](enterprise.md) |
| [Effects as intake](../modules/effects/README.md) | Files, the clock and chance come in as logged rows, so a run replays exactly from its log, byte for byte |  |
| [AI extracts of the semantic layer](../modules/ai-extract/README.md) | A task-scoped slice of the complete semantic layer a small model can read whole, with an answer gate and the main layer as tall Parquet that AI, Tableau and Power BI extracts project from | [Enterprise](enterprise.md) |
<!-- parts:end -->

**Try it:** `cd kernel && python3 test_derpybase_mini.py` runs 88 tests and 404 checks in a few seconds. Then the CLI quick start in [the kernel README](../kernel/README.md) shows a hold, a refusal and an approval.
