# Functional Specification and Scope of Work: Data Curation Platform with Visual Semantic-Layer Workbench

**Document type:** Request for proposal, fixed-scope functional specification
**Subject:** Build a product equivalent in function and maturity to an existing reference system, called "the System" below.
**Audience:** Independent estimators. Price each work package to its stated maturity, not higher.

---

## 1. How to read this document

### 1.1 What the System is

The System is a local-first data curation platform. All information lives in one append-only "tall" row store: facts, definitions, rules, relationships, decisions and receipts. Every row records where it came from, when it was true, when it was learned, and its approval status. A single gate, driven by a data dictionary, controls what enters the store. Every other artefact is generated from the store and can be rebuilt: tables, star schemas, wiki pages, dashboards, BI files and app screens.

Around that core sit a browser-based semantic-layer workbench (charts, dashboards, flow and network views); Tableau and Power BI round trip, integration modules and in-tool plugins; import/export connectors; an apps-from-rows engine with sample apps; multi-machine coordination, VM provisioning and assistant-handover modules; an installer; test and benchmark harnesses; and documentation with animated demos.

### 1.2 Maturity scale (use these definitions when pricing)

| Label | Meaning for the estimate |
|---|---|
| **Production-grade** | Hardened, reviewed, deployable for real users and real data. *No area of the reference System reaches this level*, by its own status records. |
| **Working prototype** | Feature-complete for its stated scope. Runs end to end, has automated witness tests with deliberate known-bad cases, and where relevant has been opened in the target third-party tool. All data is invented. No real users, no multi-user concurrency, no production volume. |
| **Demo / first pass** | Runs and is tested at a basic level on invented data. It has not run in its real target environment (it uses mocked hosts or stand-in servers), or it is unreviewed. It has stated gaps. |

Estimators must price building to the **same** maturity. Hardening to production-grade is out of scope unless quoted separately as an option.

### 1.3 Reference implementation size: how it was counted

Sizes are given so estimators can sanity-check. They are not targets. Counting method:

- **Counted:** non-blank lines in `.py`, `.js`, `.ts`, `.html`, `.css`, `.sh`, `.ps1`, `.cmd`, `.yml`, across the main line plus all twelve unmerged feature lines (union, newest version of a file wins; each coordination module measured from its own line).
- **Excluded:** images, video, CSV/JSON data; vendored libraries and minified files; generated self-contained output pages (any file with lines over 3,000 characters, plus fourteen known build outputs such as the compiled workbench page, about 11,000 lines alone); plain-prompt comparison baselines; `node_modules`, `out/`, `dist/`.
- **Split:** "product" vs "test" (test, mutation and check scripts). The code is dense (about 80 characters per non-blank line, 95 in the workbench), so kilobytes are given too.

**Totals:** about **62,000 product lines (4.7 MB)** and **16,500 test lines (1.2 MB)**. There are also about 100,000 words of prose documentation in `docs/`, about 31,000 words of specification, 107 animated GIFs, 13 MP4 videos and 73 PNG figures.

### 1.4 Technology envelope (constraints, not suggestions)

- **Back end and tooling:** Python 3.9+ with the standard library first; SQLite is the store engine.
- **Front end:** pages are single, self-contained, offline HTML files with no framework, built by "bridge" scripts that embed data and code. The only vendored browser libraries are a graph-layout library (MIT) and a pre-extracted geometry file.
- **Browser testing:** Node.js and Playwright/Chromium.
- **Optional external tools:** PostgreSQL 16/18, DuckDB, pyarrow, openpyxl, dlt, .NET (for Microsoft's Tabular Object Model validator), QEMU and WSL.
- **Licensing:** Apache-2.0 code and CC BY 4.0 text. Third-party integration closeness is governed by licence (see section 4).

---

## 2. Domain and reference data

The System ships with a **synthetic healthcare-claims reference scenario**. All of it is invented:

- 55 input CSV files from three fictional payers;
- 160 members and 805 claim-version rows;
- eligibility spans, provider and practice reference data;
- planted anomalies with a case list;
- a set of frozen business decisions;
- digests for every file.

One kernel run over it gives 22,388 intake rows and 21,897 store rows. Most demos and witness tests run against this scenario.

Secondary invented datasets: 1,414 synthetic patients (journeys), a tabletop campaign using openly licensed (CC BY 4.0) rules text, sample rows for six business apps, a job-seeker dossier, and a demo warehouse for BI tests.

---

## 3. Work packages

### WP1. Core curation kernel and row store

**Purpose:** The single source of truth. It holds one tall table of assertions behind one gate, with provenance, approvals, holds, corrections and two clocks.

**Functional requirements**

- **Data model.** Seven persistent structures (intake, store, holds, per-row outcomes, decisions, step receipts, admitted batches) and two views: `current` and `dictionary` (meaning, type, unit, allowed values, blank meaning, owner, grain, period anchor).
- **Row fields.** Entity, attribute, value, source; origin (observed, inferred, inherited, supplied, or "origin not recorded"); approval (proposed, approved, rejected) with `approved_by` naming a person or scoped policy; `valid_from`/`valid_to`, `learned_at`, supersession links, originating batch.
- **One door.** Data reaches the store only through the gate. A unit (batch) commits all-or-nothing in one transaction, and its receipts are recorded inside the unit. One refusal leaves the store untouched.
- **Dictionary is the gate.** A value enters only if its attribute has a complete, approved term with a supported type. Dictionary changes cross the gate too.
- **Validation.** Calendar-valid dates and intervals, types, code domains. A wrong-type value refuses the whole batch.
- **Holds.** Questionable values are held with a code and reason, never dropped or guessed. A hold is released only by a decision whose scope covers it, recorded no earlier than the decision, and only when the retried row is admitted in the same unit.
- **Corrections.** Replace-and-archive. Rows are never edited in place.
- **Two clocks.** `believed(T, D)` answers "what did the store believe at time T about date D". Recorded time is in one UTC shape and must never move backwards.
- **Authority order.** A declared source authority order applies within a unit. Corroboration keeps both sources and grants no approval.
- **Batch identity** is bound to an input digest and a policy.
- **Relationships are rows:** from, kind, to, rule.
- **Generated metadata wiki**, a **command-line interface** that keeps approvals between runs, and **storage** in memory or a file-backed SQLite store that survives killed writers and concurrent processes.

**Acceptance criteria**

- 20 tests and 113 checks, each with a known-bad case; 43 of 43 source mutations caught.
- Durability: 300 random writer kills with zero invariant failures; 6 processes × 40 batches on one file with zero errors.
- Passes on Linux and Windows.

**Known limits (reproduce, not fix):** edges bypass dictionary and cardinality checks; origin chosen at staging decides approval; recorded time is caller-supplied; conflicts are detected within one batch only; no "choose a source" operation; no access control, audience filtering or signed decisions.

**Maturity:** Working prototype. This is the most hardened component: several rounds of independent source review and runs on a second machine. Still reference scale.

**Reference size:** about 1,030 product lines (66 KB) and 720 test lines. The core module is about 570 lines.

---

### WP2. Polyglot semantic layer engine

**Purpose:** Generate every common analytical architecture from the one tall table, joined by keys, context and relationships, and answer questions through a planner that guards meaning.

**Functional requirements**

- **Generated surfaces,** each with a coverage contract and a witness against the tall table: wide; star (surrogate keys on anchor date); snowflake (multi-hop); one big table; time series (member-month); graph edges; JSON documents with version chains; inverted value index; rollups (no cubes); tuned tall tables.
- **Hybrid query model.**
  - The tall side answers *who*: each attribute value is a set of entity keys, combinable with AND, OR and NOT, with path traversal.
  - The star side answers *how much*: the key set is semi-joined into facts.
- **Output gate and planner.** Picks a surface per question, stitching two for cross-grain ratios. Refuses ambiguous join paths, fan-out and chasm traps (for example, a member-month measure by claim specialty). Excludes immature periods by default, keeps held items out of totals with a count, and attaches caveats to every answer.
- **Measure semantics:** additive, ratio of sums (numerator and denominator carried), balance, cumulative, rank, period anchor, maturity.
- **Field and value pages:** definition, approval, sources, value, held count, monthly sparkline, shares and caveats.
- **Profiles and labelled synthetic previews.** Previews are never presented as answers.
- **Store build for the workbench.** Dictionary generation, store build from the reference inputs, and build-time holds: reversed spans, orphans, duplicate reversals, header/line mismatch, ZIP normalisation, and source-disagreement holds.

**Acceptance criteria**

- 19 tests and 136 checks pass.
- Every generated architecture answers identically to the tall table for the reference build, with a known-bad case for each.
- A blind recomputation of the hybrid example's figures reproduces them exactly: 160 → 52 / 14 → 8 members, 146 of 2,646 member-month rows, and PMPM by payer.

**Maturity:** Working prototype. Review round one is done; a second reviewer is still owed.

**Reference size:** about 2,960 product lines (213 KB) and 390 test lines.

---

### WP3. Visual semantic-layer workbench ("Studio"): build, chart engine, dashboards

**Purpose:** A single-page, offline browser workbench where users author and read governed definitions and build charts and dashboards. All numbers are computed live in the page from the embedded store.

**Screens and tabs (9):**

1. Build
2. Dashboard
3. Model map
4. Formula studio
5. Flows (WP4)
6. Hybrids (WP5)
7. Patient journeys (WP4)
8. Power BI · Tableau (WP8)
9. Capability comparison ("raising the bar")

**Functional requirements**

- **Chart engine** (library-free, runs in browser and in Node.js for testing).
  - **Input.** It reads a *frame* of cells, and each cell carries a value and a state: ok, zero, none (never drawn as zero), partial (held count), unknown, or immature. Frames are built from a star query, from tall entity-attribute-value rows (nested and multi-valued dimensions), from plain rows, or from nodes and edges.
  - **19 view types:** table, line, area, bars (stacked/grouped/nested), combo (dual axis), scatter/bubble, heatmap (small-cell guard), KPI cards, box/strip, histogram, treemap, waterfall, donut, tree blocks, Sankey (including a time-layered Sankey scrollable through months that settles into translucent "sheets"), network (force layout), crosstab, filled map, belief over time (knowledge cutoffs as series).
  - **9 calculations:** percent of total, running total, change vs previous, % change, same period last year, year to date, rolling 3 and rolling 12, rank. Each has semantic refusals. For example, it refuses percent of total of a ratio, or a running total of a balance.
  - **26 features:** four reference-line kinds, prior-cutoff ghost, nested axes, small multiples, top N with ties, data labels, replay, small-cell suppression, slicers, range slicers, cross-filter, cross-highlight, slicer-reach badges, eight flow modes, two flow hybrids, result-state cues.
  - **Validity checks.** Every mark checks the frame and returns a reason when it cannot draw. The picker greys invalid views and shows the reason. Views are suggested by meaning.
  - **Target modes:** Advanced, Tableau-native, Power BI-native. A single capability table classifies every view, calculation and feature per tool as native, extension or drawn-only, with notes and data needs. The exporters, the plugins and the public site all read this one table.
- **Crosstab.** Stepped groups with subtotals and grand totals computed by measure meaning (ratios recomputed from summed parts; totals over multi-valued dimensions refused). Full ARIA grid keyboard model, header sort, drill to rows.
- **Map and restricted fields.** ZIP3 hex-tile map over public-domain census outlines. Restricted dimensions appear only as suppressed aggregates (k = 11, complementary suppression on the map) and are masked in tables, drill, receipts, held counts and key-set sizes. Presentation-level only; documented as not a security control.
- **Build tab ("snap pieces").** The query reads as a sentence (Show *measures* by *dimensions* only *filters* as *chart*). A piece's tabs and sockets are drawn from the join graph, so it fits only when every fact is reachable; refusals come with a one-click fix. Parameters, hierarchy stacks for drill, pull lines and a member-attributes drawer.
- **Dashboard.** Pinned tiles with layer-colour provenance; slicer strip (searchable lists, month/year ranges); reach rule (a tile is fully filtered or untouched, with a badge saying why); click-to-cross-filter on every mark type (Ctrl-click OR, Esc clears); member-set focus from other tabs; per-tile routing receipt; live-region announcements.
- **Hover links and tooltips.** Hovering a field draws lines to every tile using it, coloured by its owning semantic layer (two layers, shared keys ringed, combined fields striped). Tooltips are small visualisations (definition, approval, sources, sparkline, shares, caveats, chasm-trap warnings) with an "All values" field page.
- **Request box.** A deterministic planner (no machine-learning component) maps typed words to dictionary terms, names words it cannot match, and operates the same UI visibly (animated pointer, step log, "Ops" view). Showcase plans are scripted. Each tile stores its steps for **Replay**.
- **Exports:** CSV with state, held count, numerator and denominator per measure plus a receipt; SVG/PNG with a receipt footer; GEXF and GraphML for graphs.
- **"Your data" page.** Generates a workbench page over the user's own store from WP11, opened read-only.

**Acceptance criteria**

- Engine, restricted-field, snap-piece and dashboard (94 checks) suites, each with a mutation suite.
- Browser tests on the built page: every view draws or refuses with a reason; no "none" cell drawn filled; PMPM grand total equals total paid / total member months; every ZIP3 cell under 11 suppressed; keyboard paths work.

**Maturity:** Working prototype on invented data, not yet reviewed outside its authoring process. An optional accessibility scanner hook exists but is not run.

**Reference size:** about 8,250 product lines (764 KB) and 2,900 test lines.

---

### WP4. Flows tab and patient-journey (dot-flow) visualisation

**Purpose:** Show movement between states, such as care settings, from the same rows. The user edits one thing (the nodes) and snaps fields on.

**Functional requirements**

- **Grammar.** The fields on the board determine the view: map → bubbles → network → Sankey → alluvial (visit order unrolls loops) → moving dots (one per member, animated by service date). Views morph from one to the next.
- **Visit and move derivation from claims:** void exclusion, same-day care ordering, members/visits/paid as weight, return flows into "↺ Back to" nodes, alluvial cut-off rules.
- **Nodes are editable rows:** drag, merge by drop, split, rename, hide (which acts as a break), reassign a source value, undo, reset, and CSV download. Two starting node sets ship.
- **Flow hybrids:** nodes drawn as paid-by-payer bar cards on a shared scale; a journey strip (one calendar row per member) linked to the dots; invalid combinations refused with fixes.
- **Member-set cross-filter** into the Dashboard.
- **Patient journeys:** standalone page and workbench tab, one dot per patient through a process map over 30 days; calendar-week mode with night shading; swim-lanes; phone layout; synthetic data generator.

**Acceptance criteria**

- Flow core, view and page suites: 63 and 84 checks, plus mutations.
- Journeys: 17 tests.

**Maturity:** Working prototype. Journeys is a working demo on synthetic data.

**Reference size:** about 3,330 product lines and 720 test lines.

---

### WP5. Network-and-chart hybrids workbench

**Purpose:** Composite diagrams that combine a network and an ordinary chart in one interactive space, buildable from pieces or from a typed request.

**Functional requirements**

- **Shared recipe format:** nodes by key; links via a shared key or bipartite; placement per axis or a named layout; mark; size; companion charts with join behaviours (brush, select, open, facet, morph, path, filter, remove); time window.
- **10 hybrid forms** (for example scatter that keeps its links, handoff loom, corona of diagnoses, knock-a-provider-out) and **6 explainer "scene" forms** rebuilt from pieces (tall-to-star, hybrid layer, pivot/unpivot, same-total, tower, hourglass).
- **Per form:** slots (pieces with options), `fits()` refusals with machine-applicable fixes, planner words, and a finding checked against the rows.
- **Drawing kit:** relate, force layout, scales, marks, tooltips. No libraries and no network. Works at 400 px and in dark mode.
- **Hybrids tab** in the workbench, mounted on the workbench's rows at the current cutoff, with the request box routing to it.

**Acceptance criteria**

- Plan, rows-adapter and slots checks pass.
- Scene counts match the original explainers (48 counts).
- Tab tests each have a known-bad twin.

**Maturity:** Demo / first pass. Gallery-grade and in review. Some forms still set raw markup, which blocks plugin lint.

**Reference size:** about 4,200 product lines (dense; 17 form files) and 780 test lines.

---

### WP6. Theming and sound / "game-feel" layer

**Purpose:** Optional interaction feedback and visual themes for the workbench, defined as rows.

**Functional requirements**

- **14 themes,** each combining a look, a sound pack and a motion set: 5 professional (default, boardroom, paper, night, high contrast), 8 playful, and a "quiet" theme with no sound and no motion.
- **13 sound packs**, synthesised in the page with no audio files.
- **12 motion "tricks"**, switchable per motion set: press ripple, filter-origin ring, wave lines from a click to every tile it filters, tile pulse, changed-cell flash, refusal nod, flow streams, snap ring, sliding tab marker, view fade, pop-in, value-pitched mark tones.
- **Skin generator.** Derives each theme's stylesheet from the workbench's own CSS. Neutral colours follow the theme. Data and meaning colours are preserved.
- **Rules:** sound is off by default; nothing is conveyed by sound alone; reduced motion is respected.

**Acceptance criteria:** Themes switch without breaking data colours, and the "quiet" theme produces no motion or audio. The reference has **no automated tests** for this layer.

**Maturity:** Demo / first pass. Unmerged and untested.

**Reference size:** about 800 product lines, plus 440 lines of CSV definitions.

---

### WP7. Staging, gate and curation pipeline pages ("the whole road")

**Purpose:** Visualise and operate the path from file arrival to store, using one real kernel run.

**Functional requirements**

- **8 tabs:** The road (counts, replay of gate receipts in learned order), Staging, Gate, Curate, Store, Views, Wiki, Every row.
- **Staging mapping canvas.** Source columns are wired to dictionary keys. Each column shows its value shape and a frequency strip. Rename detection uses name similarity, value shape and quartiles, never column position, and writes proposed mapping rows.
- **Drop-a-file profiler.** It runs in the browser and nothing is uploaded. It suggests keys with match scores, from names, value shapes and code-domain fit.
- **Gate view.** Every admission attempt with its numbered receipt, an outcome Sankey (source → kind → outcome), and refused units with reasons and rollback.
- **Curate.** Each hold is a choice card; toggling re-runs all staged values through an in-browser copy of the gate (checked against kernel runs on load, with an agreement badge). Released holds are struck through and each choice becomes a proposed decision row. A time-layered Sankey shows one layer per choice; a scripted walkthrough clears the queue visibly.
- **Store tab.** Two-clock bars (known / learned later / immature), a runout triangle, and a self-check against the kernel at three cutoffs.
- **Lineage.** One source row is followed through file digest, raw cells, gate steps, store rows, entity-resolution links and every consuming view.

**Acceptance criteria:** 13 bridge tests pass, and the in-page gate agrees with kernel runs (9 of 9).

**Maturity:** Working prototype. Assistant runs are scripted demos and cannot approve.

**Reference size:** about 2,470 product lines (229 KB) and 130 test lines.

---

### WP8. Tableau and Power BI round trip, including the Sankey export

**Purpose:** Export governed definitions to native BI files with a compatibility receipt, and import existing BI models for inspection.

**Functional requirements**

- **Export:** Power BI project (`.pbip`, TMDL) and Tableau data source and workbook (`.tds`, `.twb`) with one check sheet per expected value.
- **Compatibility receipt.** Each item is labelled native, fallback or blocked, with the reason. Result states (held, partial, none) travel.
- **Import X-ray** of `.bim`, `.tmdl`, `.tds` and `.twb`. It runs in the browser for picked files. Opaque formulas are kept verbatim and unresolved items are flagged.
- **"See what survives" panel.** It shows the workbench's 13 visual cues as kept, changed or lost per target (Power BI: 5 changed and 1 lost; Tableau: 7 changed and 3 lost).
- **Sankey export without custom code:** in Power BI one DAX measure renders the time-layered Sankey as SVG from the live model; in Tableau, polygons from a geometry file with month on the Pages shelf.
- **Validators:** Tableau XSD and shape checks, PBIR schema checks, and a .NET Tabular Object Model loader.

**Integrations:** Power BI Desktop, Tableau Desktop.

**Acceptance criteria**

- 36 round-trip tests and 7 Sankey-export tests pass.
- Generated DAX reproduces the reference picture byte for byte.
- Files open in Power BI Desktop (2.160) and Tableau Desktop (2026.2 and 2026.3), with every checked value matching expected results.

**Maturity:** Working prototype, verified in the target desktop tools on invented data. The Sankey export is a first pass: it draws in Power BI, and the Tableau sheet was blank (a fix is in code; a re-run is owed). Audience filtering, interactions and edits returning as proposals are not built.

**Reference size:** about 4,400 product lines (260 KB) and 860 test lines.

---

### WP9. In-tool plugins: Tableau viz extensions and Power BI custom visuals

**Purpose:** Run the System's chart engine inside the customer's own BI tool, on data the tool already secures.

**Functional requirements**

- **Two Tableau viz extensions** (`.trex`) and **two Power BI custom visuals**: the main chart plugin, and a hybrids/flows plugin.
- **Plugin capabilities beyond the host tool:** result-state cues, node-link graph, hierarchy blocks, prior-cutoff ghost, replay, and Sankey. Power BI additionally gets box plot and interquartile band.
- **Capability source.** The capability list is read from the workbench's single native-support table, so the two cannot drift.
- **Hybrids plugin** draws any of the 10 hybrid cards and 8 Flows cards with the workbench's own code, maps host fields to roles by name, and refuses unsupported views with a reason.
- **Selection back to the host** (Tableau mark selection, Power BI selection IDs, Ctrl-click add/remove); Power BI windowed fetch (30,000 rows per window) with a cut-off notice; timezone-safe dates; claim de-duplication.
- **Security posture:** no network calls, and the plugins see only rows the viewer can see. The Power BI visual passes the vendor's certification audit (no fetch, XHR or eval).

**Acceptance criteria:**

Mocked-host suites (15 recipe-rows, 30 hybrids, 39 flows checks, plus plugin and host suites); mutations 14/14 and 16/16 caught; markup identical to the workbench's on the same rows.

**Maturity:** Demo / first pass. It has **not** run in real Tableau or Power BI, only in mocks that follow the documented APIs. Lint has 11 open errors in the hybrid cards. Store or marketplace certification is out of scope.

**Reference size:** about 950 product lines and 890 test lines.

---

### WP10. BI integration modules: blend, improve, lint, publish

**Purpose:** Bring the System's semantic metadata to teams that keep their existing BI tool and database.

**Functional requirements:** six modules. They share one tall `metadata.csv`, follow a staged command pipeline (connect → drift → approve → publish), and each emits `review.md`, `receipt.json` and `witness.json`.

1. **Tableau: metadata on your database.** Reads Postgres or SQLite read-only, keeps the semantic layer as rows bound to it, and writes live-connection data sources with captions, meanings, caveats, value labels, measures, order, folders and drill paths. Drift detection holds dependants and proposes remaps. Optional multi-fact data source so cross-fact ratios travel.
2. **Tableau: improve your data source.** Imports a customer's `.tds`/`.tdsx` as rows (every field name kept), diagnoses issues, proposes fills, and writes the same file back in place.
3. **Tableau workbook lint.** Four rules, each with "must not flag" twins: summed row-level ratio; percent of distinct count as part-to-whole; truncated or log bar axis; missing coerced to zero. Never edits a workbook.
4. **Publish to Tableau Server/Cloud.** REST API, token from the environment, API-version step-down, project lookup by path, multipart publish, overwrite semantics, credentials embedded only on request, always signs out, receipt kept on failure.
5. **Power BI: metadata on your database.** The same rows as a `.pbip` (TMDL), DirectQuery or Import; Checks report page; stable lineage tags; inactive relationships as `USERELATIONSHIP` measures; refuses to overwrite customer-authored objects.
6. **Power BI: improve your semantic model.** Reads TMDL as rows, diagnoses 8 issue types, proposes fills, writes the same TMDL back in place; renames proposed only.

**Integrations:** PostgreSQL (psql or optional driver), SQLite, Tableau Desktop/Server/Cloud REST, Power BI TMDL/PBIR, and a .NET TOM validator.

**Acceptance criteria**

- Tableau blend 54 tests; improve 34 tests (36 of 36 mutations); lint 9 tests (22 mutations); publish 18 tests against a REST stand-in; Power BI outputs load in TOM with no errors; about 100 deliberate breaks across the four newer modules.
- Tableau blend, improve and multi-fact outputs open in Tableau Desktop against live PostgreSQL with every check sheet matching to the cent.

**Maturity:**

- Tableau blend, improve and multi-fact: **working prototype**, verified in Desktop.
- Lint, Publish, and both Power BI modules: **demo / first pass**. They are validated against vendor schemas, TOM or a stand-in server, but have not been opened in the real tool or site.

**Reference size:** about 6,280 product lines (398 KB) and 2,430 test lines.

---

### WP11. Import and export connectors ("data in and out")

**Purpose:** End-to-end data movement through the one gate, wrapping existing tools under licence-appropriate integration.

**Functional requirements**

- **Connector registry** (34 rows):
  - 19 built and tested;
  - 3 built but untested (Snowflake, other warehouse destinations, filesystem/lake destinations);
  - 12 listed only.
- **Import:**
  - CSV (+ CSVW sidecar), JSON Lines, Parquet/Arrow (pyarrow or DuckDB), XLSX;
  - SQLite (read-only) and PostgreSQL (read-only session);
  - Singer taps (stdin);
  - Airbyte protocol messages;
  - dlt pipelines.
- **Export:**
  - Parquet, Arrow IPC, CSV + CSVW, JSONL, XLSX (dictionary sheet, header notes), SQLite;
  - PostgreSQL into an owned schema in one transaction, with `COMMENT ON` for every column;
  - Singer target stream;
  - dlt destinations.
  - Every export is read back and compared with the store. `--approved-only` refuses rather than silently drop rows. Wide exports carry a status column.
- **Mapping plan:**
  - Declared metadata is approved under a named policy, and inferred mappings stay proposed.
  - Same name does not mean same meaning.
  - Repeat deliveries reuse earlier decisions and hold only what is new.
- **Licence policy** (section 4, item 9) enforced by test.

**Acceptance criteria:**

- 65 tests against live PostgreSQL 16; 9 tests skip without DuckDB or pyarrow.
- 68 of 68 mutations caught.
- The licence-policy test fails on any forbidden import.

**Maturity:** Working prototype.

**Reference size:** about 2,440 product lines and 870 test lines.

---

### WP12. Row-defined apps engine and sample apps

**Purpose:** Build business apps whose entire definition is about 50 lines of CSV, running through the kernel's gate.

**Functional requirements**

- **Engine.** A pack is `app.csv`, `dictionary.csv`, `rules.csv` (transitions and requirements), `computed.csv` (expressions) and `views.csv`. Batches stage through the kernel; transitions failing a rule are held. Output is one self-contained page.
- **Generic page shell:** 11 view kinds (board, table, tree, timeline, bars, trend, flow, history, lanes, bubbles, doc); detail drawer with per-value source, origin, approval and history; as-of clock with replay; held queue and receipts; "propose a change" and card drag running the same gate in the browser; self-description views (rules drawn as a map with live item dots, every change as a mark, field profiles).
- **6 sample apps:** work tracking (Jira-like), service desk, data catalogue, CRM, prior authorisation, finance close. Each pack is 43–57 CSV lines, plus a sample-data generator.
- **Comparison builds.** Three "blend" builds (finance close, prior auth, data catalogue) that pair the engine with custom screens.

**Acceptance criteria**

- 122 checks.
- Browser and Python agree on 1,290 computed values and 15 tricky expressions.
- Every planted bad change is held for its own reason.
- Script-injection and gate-bypass adversarial packs are blocked.

**Maturity:**

- Engine: working prototype.
- Apps: demo / first pass. No real users, no concurrent editing.

**Reference size:**

- Engine: about 1,020 product lines and 230 test lines.
- Pack generators: about 670 lines.
- Blend builds: about 3,550 product lines and 690 test lines.
- Pack definitions: about 300 lines of CSV.

---

### WP13. Personal dossier builder

**Purpose:** A person's working life as sourced rows on the apps engine.

**Functional requirements**

- **Visualisations:** application flow from status history, a pipeline board, pipeline over time, a skills map, a timeline.
- **Tailored resume and cover letter.** Written per job posting from approved rows only. Bullets are ordered by the posting's asks, unshown must-haves are named, and every line is traceable to its rows.
- **"Blueprint."** Ranks the closest built-in examples for a user's idea and writes a starter app pack.
- **Privacy:** no network code; it runs from the local home app (WP17).

**Acceptance criteria:** 65 checks, including in the browser.

**Maturity:** Demo / first pass on one invented person.

**Reference size:** about 660 product lines and 260 test lines, plus about 300 lines of CSV.

---

### WP14. Multi-machine work distribution and messaging ("switchboard")

**Purpose:** Let several machines and workers share messages, work items, claims, results, checks, heartbeats and memory, with no server, through any shared folder.

**Functional requirements**

- **Bus.** Append-only batch files in a shared folder (local, synced cloud drive, or provider listings), named `writer.seq.hash.csv`, SHA-256 chained to the writer's previous file (detects edits, gaps, forks), Lamport-clock ordered independent of folder order.
- **Deterministic fold.** Every machine folds the bus through the kernel gate into its own store. Identical inputs give a byte-identical store, with the digest printed.
- **Ordered gates:** file integrity; declared writer; scope (ownership of ids, claims, checks; status-change rights); per-member quota; app rules via WP12 (double claim, wrong box, finish without result, self-check); kernel types and domains. Failures are held with reasons.
- **Work model.** Tiered work items (local-first with escalation timer, local-only, premium); routing that learns from check outcomes; forks; claim settlement under sync lag; cross-group check marking.
- **Member stores.** Per-member typed memory store with a growing quota; idle-time floor and logging; interest tracking.
- **Read-only page.** Village-style overview by group, animated packets and flow lines, cards and log, synthesised pentatonic sound cues (off by default, never sound-only), replay timeline (1–4×, keyboard shortcuts), reduced-motion support. A recorder makes 1080p video with matching offline-rendered audio.

**Acceptance criteria:** the switchboard test suite and its mutation suite pass, two machines folding the same files get the same digest, and every gate has a known-bad case.

**Known limits (reproduce, not fix):** writers are not authenticated; there is no compaction; writing from the page is not wired up; the demo night is invented.

**Maturity:** Demo / first pass.

**Reference size:** about 1,890 product lines and 840 test lines, plus a CSV app pack of about 105 lines.

---

### WP15. VM fleet provisioning and personal VM appliance

**Purpose:** Machines on the bus create, run and retire Linux VMs as rows, under a grant.

**Functional requirements**

- **Entities.** A grant (max VMs, CPUs, memory, providers, prefix, home group, expiry, budget); a VM entity carrying desired state (requester) and observed state (host); the VM registered as a box and member.
- **Gate holds** for scope violations and quota overruns.
- **Host loop** (`tick`, cron or Task Scheduler friendly): fold, pipe exchange with VMs, reconcile (create, start, stop, take down on request or when TTL expires), report, and record failures on the row.
- **Providers:** QEMU (pinned checksummed cloud image, cloud-init via relay, restricted user network); WSL (pinned rootfs, no automount or interop, unprivileged user, pipe-only I/O); fake (tests). Hyper-V and cloud are stubs.
- **In-VM worker.** Sync, fold, heartbeat, claim work addressed to it, and run only two built-in jobs (probe, and the kernel witness suite). It never runs arbitrary commands.
- **Personal appliance ("box").** One command creates a local VM running the whole System (Linux, Mac, Windows), with stop, URL and delete commands.

**Acceptance criteria:**

42 tests and the mutation suite pass; a real QEMU VM is requested, booted, joined, runs the kernel suite and is taken down with no manual step; the WSL path runs in CI on a hosted Windows runner.

**Maturity:** Demo / first pass. The WSL 2 path has not run on a real workstation.

**Reference size:** about 1,850 product lines and 580 test lines, plus about 160 lines inside the bus module.

---

### WP16. Assistant handover kit

**Purpose:** Let any of several third-party coding or chat assistants pick up work where another stopped, with the same rules, memory and work view.

**Functional requirements**

- A generated one-page briefing (about 900 words) of principles and rules, built from rows.
- **Kit folder:** start page, playbook, current-state board (work items, claims, messages and open change requests from the bus), memory files (one per subject), per-assistant adapter snippets for each tool's rules file, and an all-in-one upload file.
- A manifest with input digests, so stale copies can be detected.
- Memory snapshot from a folder into rows, with bus memories folded in.
- **Allowance tracking.** Each assistant reports its usage window as a row. `budget` advises SPEND / STEADY / SLOW / HANDOFF / STALE and names the assistant with the most headroom.
- Per-assistant inbox from the bus, and a scheduled refresh task for Windows.

**Acceptance criteria:** 29 tests, 22 of 22 mutations caught, and the kit rebuilds only the files whose rows changed.

**Maturity:** Demo / first pass. A dry run by a second assistant product is owed. Usage is self-reported.

**Reference size:** about 520 product lines and 320 test lines.

---

### WP17. Installer, local home app and hosted demo site

**Purpose:** Install and run everything locally with one command or a double-click, and offer a no-install public demo.

**Functional requirements**

- **Installers:** POSIX shell (`curl | sh`), PowerShell (`irm | iex`) and downloadable zips with launchers. Each installs a private Python, licence-checked packages and a short launcher command, with desktop/Start/app-menu shortcuts.
- **Home app** on 127.0.0.1 (per-run token, Host check): tiles for every installed piece with "Rebuild from rows"; drop a CSV, Excel, Parquet, JSONL or SQLite file, draft column meanings (proposed), approve, load through the gate, export with read-back totals check; start a private Postgres, run the data-road demo, build Tableau files.
- **Static launch site.** Built from the workbench pages. The tool-comparison table is read from the native-support table, and the evidence figures come from re-running the suites.
- **CI workflows:** installer matrix, VM fleet, and Pages publishing.

**Acceptance criteria:** 34 tests, and installs pass in CI on macOS, Ubuntu, Windows PowerShell 5.1 and PowerShell 7, including a non-ASCII path.

**Maturity:** Working prototype. Launchers are unsigned.

**Reference size:** about 3,590 product lines (installer about 2,500, site about 700, CI about 290) and 360 test lines.

---

### WP18. Governance, evidence and conformance tooling

**Purpose:** Run the project's own status, coordination and architecture rules as rows.

**Functional requirements**

- **Evidence ladder.** Project status, decisions and briefs are computed from evidence rows. The generated ladder page has the stages: proposed → built → run → independently checked → opened in target tool.
- **Coordination primitives:** claim-then-verify numbering, expiring leases with a queue, hash-based upload receipts anyone can make, queue hand-on.
- **Core-line conformance checker:** classifies every path as core, adapter, pack or workshop; reads imports, page scripts and module paths; applies 7 rules against a baseline of known crossings (new crossings fail); draws a map.
- **Compute sustainability ledger.** Sources, energy factors per workload class, sites, commitments and a gate, plus a ledger page with replay and range rings. Unsourced numbers are refused.
- **Code-size counter** and a roster page drawn from rows.

**Acceptance criteria:**

Project 15 tests / 75 checks / 16 of 16 breaks; coordination 10 tests / 92 checks / 27 of 27; core line 30 tests; ledger 39 tests / 26 of 26 mutations.

**Maturity:** Working prototype for the ladder, coordination and core line. Demo / first pass for the ledger (invented week).

**Reference size:** about 2,600 product lines and 1,680 test lines.

---

### WP19. Benchmark, reference scenario and usability-test harness

**Purpose:** Measure automated data-curation tools against the reference scenario, and test the product with newcomers.

**Functional requirements**

- The reference scenario data set (section 2), with digests and a planted-case list kept out of task packets.
- **Static scenario checks:** 8 check groups, each with known-bad controls (24 controls).
- **Benchmark CLI:** `packet` (frozen inputs, brief, contract), `validate`, `commit` (digest commitment), `score` (against a sealed key with pinned digest), `correlate` (shared errors across submissions).
- **Reconciliation format:** a disagreement report, not a scorecard.
- **Cold-start usability kit:** invitations, four no-hint tasks, an observer sheet and a feedback form (with an issue template).
- **Starters:** 13 worked "doorway" examples. Each has a small sample, a first result and one deliberate refusal case, plus blind-run logs.

**Acceptance criteria:** 53 witness checks on an invented miniature key, a 12-way scorer mutation pass, and the static checks reproducing exactly the planted exceptions.

**Maturity:** Working prototype harness. **No benchmark results exist.** The cold-start kit has been run only with simulated participants.

**Reference size:** about 1,900 product lines and 270 test lines, plus the 55-file data set.

---

### WP20. Documentation, galleries, animated demos, worked examples and the specification

**Purpose:** Explain, demonstrate and specify the System. Every figure is generated from tooling where possible.

**Functional requirements**

- **Feature gallery.** 53 features, each with a thumbnail clip, a description and the tool that builds it. The gallery is drawn from one CSV, and 15 of the features are still hand-made explainers.
- **Animated explainers built from kernel runs:** architecture "hourglass", tall-table "tower" (three metaphors), "how it works in pieces", every-row view.
- **Recording pipeline.** Playwright capture scripts (about 20) and GIF and MP4 encoding.
- **Worked example: tabletop-campaign workbench.** Level-up advisor, game-master and player lenses with secrets, suggestions marked as such, credited open rules text, choices reaching the character sheet through the gate; 20 tests.
- **Prose docs** (about 30 documents, about 100,000 words), a reader-adapter pack for document-summarising tools, machine-readable orientation files for assistants, generated all-in-one bundles, and a published-files manifest with SHA-256 digests.
- **Design specification.** A draft of about 19,600 words, plus two candidate clause sets: semantic layer (about 8,000 words) and core/modules boundary (about 3,400 words).

**Acceptance criteria:**

- Gallery, README block and bundles regenerate from rows without diffs.
- Explainer bridge tests pass (12 architecture, plus tall-table tests).
- Manifest digests match.

**Maturity:**

- Documentation: complete for the current state.
- Specification: proposed draft, not accepted.
- Campaign workbench: working prototype.

**Reference size:**

- Explainers, recording and figure scripts: about 5,270 product lines and 360 test lines.
- Campaign workbench: about 1,500 product lines and 170 test lines.
- Plus the prose and media listed in section 1.3.

---

## 4. Cross-cutting non-functional requirements

1. **Honest results.** A missing result is never drawn as zero; held items are excluded from totals and counted; immature periods are hatched; every refusal gives its reason and, where possible, a fix. Applies to every chart, table, export and plugin.
2. **Provenance.** Every displayed number traces to its rows; every view, tile and export carries a receipt (representation, cutoff, held count).
3. **Accessibility.** `aria-label` summaries and labelled marks; one tab stop per chart with arrow keys and a live region; a data table behind every chart; ARIA grid crosstab; keyboard paths for slicers, cross-filter, nodes and replay; high-contrast theme; nothing conveyed by colour or sound alone.
4. **Reduced motion.** Honour the OS setting (nothing flies or shakes; state cues and logs remain); a "quiet" theme removes motion and audio.
5. **Testing.** Every check ships with a known-bad input; each major component has a **mutation suite** (several hundred deliberate breaks enumerated across modules, all caught); browser tests in headless Chromium against built pages; separate fresh reviews of code and of claims where noted.
6. **Reproducible evidence.** Byte-identical rebuilds; digests for inputs, outputs and kits; hash commitments before comparisons; public evidence figures produced by re-running the suites and recorded with the source revision.
7. **Offline, local-first.** Self-contained pages with no network calls; home app on localhost with a token; nothing leaves the machine except declared downloads; plugins send nothing.
8. **Security posture.** Read-only intake sessions; credentials only in environment variables; plugin sandbox compliance; injection-resistant rendering with adversarial tests; suppression documented as presentation-only.
9. **Licensing of wrapped tools.** Permissive (Apache/MIT/BSD) may be imported; LGPL drivers imported unmodified and customer-installed, never vendored; GPL and Elastic-2.0 tools only as separate processes via open protocols; proprietary tools by file or landed data; enforced by a test. Openly licensed content (CC BY rules text, public-domain census geometry, MIT graph library) credited in place.
10. **Portability.** Linux, macOS, Windows (PowerShell 5.1 and 7); optional dependencies degrade with named skips.
11. **Performance.** Validated only at about 22,000 store rows in the browser; no warehouse-scale requirement.
12. **Supported external formats and tools (summary).** Power BI Desktop 2.160 (PBIP/TMDL/PBIR, visuals API 5.11); Tableau Desktop 2026.2/2026.3 (TDS/TDSX/TWB/TWBX, Extensions API 1.12+), Tableau Server/Cloud REST; PostgreSQL 16/18, SQLite, DuckDB; CSV+CSVW, JSONL, Parquet, Arrow, XLSX, Singer, Airbyte protocol, dlt; GEXF and GraphML (Gephi, Cytoscape, yEd); SVG/PNG export; GIF/MP4/WAV recordings; QEMU and WSL.

---

## 5. Out of scope / not yet built (do not price)

- **Generally:** production hardening; real data, real users, concurrent multi-user editing, warehouse scale.
- **Kernel:** access control, audience filtering, sensitivity zones; signed or scoped-policy decisions; in-kernel view chain and emitters; cross-batch conflict policy and "choose a source"; held-amount propagation; edge gating; power-loss and network-filesystem durability.
- **BI:** audience filtering, interactions and BI edits returning as proposals; holds as a related Tableau table; Tableau chart waves and dashboard writer; Power BI service/Fabric publish; Power BI report lint; Excel, Looker, Qlik and other targets; SQL Server and Snowflake intake tests; shared dimensions for fields carried by two facts; multi-column relationship keys; uploads over 64 MB; real-site Tableau publish run; Desktop runs of the Power BI modules.
- **Plugins:** real-host runs, store/marketplace certification, mobile, embedded and publish-to-web surfaces.
- **Workbench:** fixed-grain aggregates in the formula studio; drill paths across views; server-side suppression; dark theme outside the theming layer; click-empty-space to clear cross-filter.
- **Coordination, VMs, handover:** authenticated writers; bus compaction; writing from the page; automated yield on late claims; Hyper-V and cloud providers; arbitrary VM jobs; cross-vendor usage meters.
- **Connectors:** the 12 "listed" registry entries (CDC readers, Arrow ADBC, dbt manifest reading and others).
- **Benchmark:** actual runs and results; later scenario stages; episode-of-care rules.
- **Installers:** signed launchers.
