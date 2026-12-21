# Functional Specification and Scope of Work, revision 2: Data Curation Platform, Agent-Workflow Kit, Row Language and BI Workbench

**Document type:** Request for proposal, fixed-scope functional specification
**Subject:** Build a product equivalent in function and maturity to an existing reference system, called "the System" below.
**Audience:** Independent estimators. Price each work package to its stated maturity, not higher.

---

## 1. How to read this document

### 1.1 What the System is

The System is a local-first, open-source data curation platform offered free to schools, nonprofits, small teams and businesses as an alternative to (and an on-ramp from) commercial BI tools. All information lives in one append-only "tall" row store: facts, definitions, rules, relationships, decisions and receipts. Every row records where it came from, when it was true, when it was learned and its approval status. A single gate, driven by a data dictionary, controls what enters the store; everything else (tables, star schemas, dashboards, BI files, app screens, documentation) is generated from the store and can be rebuilt. The product is built "data first": behaviour, configuration, interface layouts, chart geometry, rules and even small machine-learning models are stored as rows, with code only where rows cannot do the job.

It is offered as five parts sharing one record:

1. **Core:** the specification, kernel (gate and store), curation, the semantic-layer engine and a visualisation kit.
2. **Agent-workflow kit:** the same discipline applied to AI assistants: process rules, memory, multi-agent coordination, handover between assistant vendors, local helper models, an installer that sets up sandboxes for agents, desktop and phone shells.
3. **Row language:** a small programming language whose programs are rows that read as plain English and run exactly, with code generation to Python and SQL (and draft back ends further down).
4. **Studio:** an adaptive, browser-based semantic-layer and dashboard workbench shaped like Tableau and Power BI, with showcases (a music studio made of rows, very large synthetic datasets).
5. **Enterprise integration (still free):** the same layer carried into tools a business already runs: Tableau and Power BI models, plugins, row-level security, dbt, open interchange standards, import/export.

### 1.2 Maturity scale (use these definitions when pricing)

| Label | Meaning for the estimate |
|---|---|
| **Production-grade** | Hardened, reviewed, deployable for real users and real data. *No area of the System reaches this level*, by its own status records. |
| **Working prototype** | Feature-complete for its stated scope. Runs end to end, has automated witness tests with deliberate known-bad cases (mutation tests), and where relevant has been opened in the target third-party tool. All data is invented. No real users, no multi-user concurrency, no production volume. |
| **Demo / first pass** | Runs and is tested at a basic level on invented data. It has not run in its real target environment (mocked hosts or stand-in servers), or it is unreviewed. It has stated gaps. |
| **Experiment** | A bounded trial with its own checks and recorded results, kept whether it succeeded or not. Price as research spikes. |

Estimators must price building to the **same** maturity. Hardening to production-grade is out of scope unless quoted separately as an option.

### 1.3 Reference implementation size: how it was counted

Sizes are given so estimators can sanity-check. They are not targets.

- **Counted:** non-blank lines in `.py .js .ts .mjs .html .css .sh .ps1 .cmd .yml .yaml .rs .c .h .wat .toml` on the main line.
- **Excluded:** images, video; vendored and minified libraries; generated self-contained pages (any file with a line over 3,000 characters); two folders of plain-prompt comparison builds used only as experimental baselines (about 70,000 lines); `node_modules`, `out/`, `dist/`. About 210 further feature lines are open for review and are **not** counted; WP-X describes them.
- **Split:** "product" vs "test" (test, mutation, probe and check scripts).
- **Rows:** because behaviour is data, CSV rows are counted separately. About a third are behaviour and configuration (rules, layouts, chart geometry, process rules, model weights); the rest are example and reference datasets.

**Totals (main line):** about **143,000 product lines** and **46,000 test lines**; about **228,000 CSV rows** in about 2,100 files; about **150,000 words** of long-form documentation plus about 31,000 words of specification (about 1.1 million words of Markdown in all, including module guides and generated pages); 211 animated GIFs, 22 MP4 videos, 131 PNG figures. About 620 change requests have been raised (about 330 merged).

### 1.4 Technology envelope (constraints, not suggestions)

- **Back end and tooling:** Python 3.9+ with the standard library first; SQLite is the store engine; optional DuckDB, PostgreSQL, pyarrow, openpyxl, dlt.
- **Front end:** single, self-contained, offline HTML pages with no framework, built by scripts that embed data and code. A graph-layout library (MIT) is the main vendored browser library.
- **Native shells:** a Tauri desktop shell (Rust) and an Android/phone shell; code generation to C, Rust, WebAssembly, ARM NEON/SVE2 and DuckDB SQL in draft.
- **Browser testing:** Node.js and Playwright/Chromium. CI on GitHub Actions (Linux, macOS, Windows).
- **Third-party targets:** Tableau Desktop 2026.x and Power BI Desktop (files must open natively), Microsoft's Tabular Object Model validator (.NET), Tableau REST API, Apache Ossie (open semantic interchange), dbt, Singer/Airbyte/dlt, QEMU and WSL, Ollama-hosted local language models, the Model Context Protocol (MCP).
- **Licensing:** Apache-2.0 code and CC BY 4.0 text.

---

## 2. Domain and reference data

All data is invented.

- **Reference claims scenario:** 55 input CSVs from three fictional payers, 160 members, 805 claim-version rows, planted anomalies with a sealed answer key and frozen business decisions. One kernel run gives about 22,400 intake rows and 21,900 store rows.
- **Synthetic health plan generator ("valley"):** members, monthly eligibility, medical and pharmacy claims, chronic conditions and quality measures, every parameter a row; 1,500 members committed, 120,000 members (about 2.3 million member-months and 2.2 million claims) generated on demand, with deliberately planted bad values.
- **Robot-health staging feed:** 60 deliveries of a fictional plan's raw feeds with "algorithm-buster" scenarios built blind by several independent authors, for testing a full staging pipeline.
- **Very-large showcase:** a century of synthetic care at about 117 million claim lines, explored in the browser.
- **Other example sets:** 1,414 synthetic patient journeys, an openly licensed game-statistics set, a tabletop campaign using CC BY rules text, sample rows for six business apps, a job-seeker dossier, public datasets referenced by address (Gapminder, energy flows, a music set), a demo warehouse for BI tests.

---

## 3. Work packages

Sizes are product / test lines, then CSV rows where significant. They are approximate allocations of folders to packages and sum to about 120,000 product lines; the rest is shared tooling, CI and generators. "Draft" items live on open feature lines and are not counted in totals.

### Part 1. Core

**WP1. Curation kernel and row store** (about 8,100 / 3,100) *Working prototype.*
- One tall table of assertions; seven persistent structures (intake, store, holds, outcomes, decisions, step receipts, admitted batches) and generated `current` and `dictionary` views.
- Every row: entity, attribute, value, source, origin (observed, inferred, inherited, supplied, not recorded), approval with named approver or scoped policy, valid-time and learned-time ("two clocks"), supersession, batch.
- One door: all-or-nothing batches with receipts inside the transaction; refusals leave the store untouched; holds carry reasons; corrections sit beside originals; replay to any past moment.
- Durability: survives killed writers and concurrent processes on one file. Command-line interface.
- 24 tests, 188 checks; 66 deliberate code mutations, all caught; a durability harness that kills writers mid-write.
- Metadata-driven physical layout (column metadata decides indexing, partitioning, load priority) and packed bit-flag views over tall rows (draft).

**WP2. Polyglot semantic-layer engine** (about 2,500 in the kernel, plus about 120 / 170 row toolkit) *Working prototype.*
- Generates star, snowflake, one-big-table, rollups, member-month time series, graph and document surfaces from the one tall table.
- Each generated surface must answer a set of witness questions identically to the tall table before it may serve; a planner picks the cheapest eligible surface and records why each other one was passed over.
- Ambiguity is held (a word matching several date fields), double-counting pairings refused with reasons; measures carry their grain and time anchor.
- A full semantic layer over the synthetic health plan (rare fields, derived fields, key flags, about 500,000 rows of held values).

**WP3. Specification and governance tooling** (about 2,000 / 2,000; 31,000-word spec) *Spec: proposed draft; tooling: working prototype.*
- A written specification (draft 0.1) with rule IDs; candidate spec text for the semantic layer.
- Evidence ladder and project status computed from evidence rows; static checks; bundle generators that build single-file "all-in-one" briefings with digests; a static site build with a top menu drawn from rows; CI workflows.

**WP4. Visualisation kit and chart geometry as rows** (about 2,500 / 1,400) *Working prototype.*
- Shared browser chart engine used by the workbench, the plugins and generated pages; chart marks, geometry, curves and interactions stored as rows; honest-chart rules (no truncated axes on bars, labelled units, etc.).

### Part 2. Agent-workflow kit

**WP5. Multi-machine coordination bus** (about 3,800 / 1,900) *Demo / first pass, in daily use by the reference team.*
- Messages, work items, claims, results, heartbeats, memories, time and per-community "self" profiles as rows; each writer appends hash-chained batch files to a shared folder (cloud-drive folders included); each machine folds the bus through the gate into its own store; equal inputs give equal digests.
- 56 tests; 74 deliberate breaks caught.

**WP6. VM fleet and personal appliance** (about 1,900 / 500) *Demo.* Linux VMs as rows: owner grant per host, request, provision (QEMU, WSL), join the bus, run, tear down with no human step; a personal instance inside a VM served to the browser.

**WP7. Assistant handover and process kit** (about 2,500 / 1,600; about 6,000 rows) *Working prototype, in daily use.*
- Handover between assistant vendors (two commercial chat assistants, a coding agent, an IDE agent): shared memory, rules, work view and claim protocol, with a one-page boot file per vendor.
- A numbered, append-only process-rule log with read receipts and a "paste one line into any chat" catch-up; a rule brief generator that gives each task only the rules it needs, each with a checker.
- Decision-fork records (options weighed, how far each went, which was kept); a "next likely asks" tree tool that seals predictions and then has blind walkers test them; a "pruned forks" tool that hunts for options a field closed off; a ledger for long-shot ideas; thought-to-context "seam" scoring; project history as rows with idea-to-change tracing.
- A "get set up" page any assistant can read to turn the habits on.

**WP8. Agent operations on the user's machines** (about 4,100 / 1,500) *Demo / first pass.*
- Duty recovery: when an agent holding a duty disconnects or runs out of allowance, the most competent eligible local agent takes it over, with notices, and hands it back at a checkpoint.
- A "little door" protocol by which remote agents file steps for a user's PC through a signed mail slot (owner-signed passes, available/enabled/authorised kept separate).
- Task inbox ("what is waiting on me") across threads, change requests and work items; 63 browser checks.
- Per-community agent "homes" with personas, interpreter fallback for homes without a speaking agent, and a village view in the workbench.
- Weekly cross-vendor trials of the same test packets; green ledger of compute, energy, carbon and water.
- A team chat page for phones; an MCP server that lets anyone's assistant try a throwaway store.

**WP9. Installer, home app and shells** (about 6,700 / 2,000; plus about 1,400 shells) *Working prototype (installer) / demo (shells).*
- One-command install on macOS, Linux and Windows (PowerShell 5.1 and 7, non-ASCII paths) of a private Python and licence-checked packages; a local home app on 127.0.0.1 with token and Host checks; sandbox profiles, network allowlists, mounts and wake/idle policies for agents, all as rows.
- A Tauri desktop shell with two faces (workbench window; personal assistant in the tray); a phone app for the personal assistant (draft); a small-PC "front" that drives large boxes.

### Part 3. Row language

**WP10. Row language: interpreter, voices and dialects** (about 7,800 / 1,900; about 4,000 rows) *Experiment, well tested.*
- Programs are rows; each word has one exact meaning and one plain-English sentence, and sentences read back into identical rows. Two tiers (a small complete spine; a richer tier for agent-to-agent work) plus field "dialect packs" (healthcare, food safety, tabletop, music).
- Three-valued logic carried through: held values stay held.
- Code generation to Python and SQL (SQLite and DuckDB): 430 of 430 answers match the interpreter. "Voices" (playful character skins that cannot change meaning) and a quoted-relay check.
- 241 checks in its own suite plus several hundred regression cases from cross-vendor bug hunts.
- Draft back ends (open lines, not counted): binary encoding with yes/known bit planes (merged), C, Rust, WebAssembly, ARM NEON/SVE2, DuckDB SQL from template rows; WebGPU/ONNX trials; a browser tab handling a million rows on WebAssembly; a kernel gate expressed in the language and lowered to C.

**WP11. Small helper models** (about 4,500 / 700; about 22,000 rows) *Experiment.*
- A "savant": four logistic regressions and a word table (2,298 weight rows, 571 word rows), trained in seconds on CPU, that proposes semantic-layer rows from a warehouse, with benchmarks against rules and against local LLM tiers.
- A plan, harness and discrimination test for one small model per community sized from a web page to a server, all talking to one steady hub model.

### Part 4. Studio (workbench)

**WP12. Studio core: build, fields, dashboards** (about 13,000 / 5,000; about 37,000 rows) *Working prototype.*
- One page rebuilt from the store: model map, field lists with measured joins, Tableau/Power BI-shaped build surface (pop-out object panel, shelves, canvas, right-click menus everywhere, hundreds of objects), formula studio, starter dashboard, movable tiles with keyboard focus, filters linked across views, multilevel dimensions.
- A usability-floor gate: 43 task probes never deeper in clicks than the competitors' documented paths.
- A clean "suite" of objects separate from a demo gallery; present mode and dashboard export to PPTX, PDF, PNG and print.
- An ask box that plans from typed words and the dictionary without a language model (unknown words named, never guessed), plus "bring your own AI" providers behind gates, and voice chat with the agents.

**WP13. Adaptive interface** (about 6,000 / 3,100; about 700 rows) *Working prototype.*
- The workspace layout is rows; the interface adapts to the task as the user works; six themed "rooms" and several "work styles" (truly different interfaces for the same data: radial or list menus, box styles, locking containers, depth, hover-suggested next steps); every animation and demo made in two heavily varied styles.
- Game-feel layer: feedback on every action, optional sound with remembered mute, easing, reduced-motion respected, contrast checked.

**WP14. Flows, journeys and hybrids** (about 10,300 / 2,500; about 10,600 rows) *Working prototype.*
- Map to bubbles to network to Sankey to alluvial grammar; a dot-per-person journey view on a process map; ten network-plus-chart hybrids; works on phones.

**WP15. Showcases** (about 12,000 / 3,000; about 16,000 rows) *Demo / first pass.*
- A music studio made of rows (every sound, channel, pattern, effect and mixer strip a row; sheet-music and MIDI import; played inside Tableau and Power BI through the plugins).
- Very-large exploration (117 million claim lines; viz-in-tooltip filters).
- Tabletop play-by-post module with a generated in-world newspaper; a campaign advisor on SRD rules; a game-stats field guide; six row-defined business apps (about 50 CSV lines each) on one engine; a personal dossier builder.

### Part 5. Enterprise integration

**WP16. Tableau and Power BI round trip** (about 2,000 / 1,500) *Working prototype; opened in both Desktops with every checked value matching.* Generates `.tds/.twb(x)` and `.pbip/.bim/.tmdl`; reads a team's existing layer back; Sankey export.

**WP17. In-tool plugins** (about 1,400 / 1,300) *Working prototype; used in both Desktops.* A Tableau viz extension and a Power BI custom visual drawing the workbench's charts, hybrids and flows inside the host's data and security layers, with cross-filtering.

**WP18. BI modules** (about 10,000 / 3,500) *Mixed: three opened in Tableau Desktop; the rest demo.*
- Blend (keep the team's database, publish live data sources carrying captions, meanings, caveats, folders and drill paths); improve (read an existing data source or semantic model, propose missing metadata, write the same file back); lint (flag misleading sheets in a team's workbooks); publish (REST); several facts in one source; Power BI twins of blend and improve (validated in Microsoft's object model); "bring your layer, leave three ways"; your-layer round trip.

**WP19. Security, pipelines and interchange** (about 10,000 / 2,000; about 2,000 rows) *Demo / first pass.*
- Row-, object- and capability-level security as rows with one evaluator, carried out to both BI tools; a 30-row parity table against the vendors' documentation (9 meet, 16 go beyond, 5 open).
- dbt side-car: reads a dbt project as rows, writes assumptions back in words, turns requirements into dbt tests.
- Apache Ossie import/export with a loss contract.
- Import/export connectors (files, databases, Singer, Airbyte, dlt in; Parquet, Arrow, CSVW, Excel, SQLite, Postgres, dlt out) with read-back checks and column "promotion" without reload.
- A dataset library that stores where data lives (address, licence, credit, digest), never the data.

**WP20. Synthetic data and evidence harnesses** (about 7,000 / 2,500; about 80,000 rows) *Working prototype.*
- Generators in section 2 (parameters as rows, byte-reproducible); algorithm-buster scenarios; benchmark harness with a sealed key; cold-start and usability kits; blind-review and challenge-round records.

### Part 6. Documentation and media

**WP21. Documentation, site, galleries and media.** About 150,000 words of long-form docs, a 31,000-word spec, module guides, a static site with a five-part menu, 211 animated GIFs, 22 MP4 videos and 131 figures, most recorded from the running system in two contrasting interface styles; a logo set after a folk-painting tradition.

### WP-X. Open feature lines (not counted above)

About 210 open change requests, chiefly: row-language back ends and cross-vendor bug-hunt fixes (more than half), new Studio and BI fixes, synthetic-data checks, a phone shell and small-model trials. Price as an option if you wish; state it separately.

---

## 4. Out of scope

Production hardening, real customer data, hosted multi-tenant service, certification of plugins in vendor marketplaces, accessibility audit to WCAG AA by an outside firm, 24x7 support.

## 5. What to return

For each work package: effort in person-months (low, likely, high), the roles needed, and a note on risk. Then: total person-months, calendar duration with a realistic team, peak team size, quotes for a US boutique firm, an offshore firm and a large systems integrator (state your blended rates and sources), and the probability of delivering full scope on time and budget, with the benchmark you used.
