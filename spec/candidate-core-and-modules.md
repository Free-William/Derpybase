# Candidate spec text: the core line (what's core, what's a module, where Studio sits)

> **Status: CANDIDATE TEXT, proposed. Not part of the spec.** Drafted 2026-12-04 by a DERPY-Claude cloud thread at our human's request. It's **not** edited into `DERPYbase-spec-draft-0.1-merge-5.md`: the steward folds it in at the merge our human and the steward choose, clause by clause, after the reviews in section F. Nothing is adopted. Nothing in the repository was moved to match it: before Monday's Studio launch (2026-12-07) this change only adds files. The sort in section C is checked by code ([`tools/core-line/check.py`](../tools/core-line/check.py), 30 tests, every rule with a known-bad input that a deliberately disabled rule lets through) wherever code shows it: Python imports, the scripts a page loads, and module paths named in code (a script run, a file read, a page served). The rest was checked by reading, and two fresh-context reviewers checked both (section F). Admission follows the practice written down in [candidate-semantic-layer.md, section A](candidate-semantic-layer.md#a-how-something-enters-the-spec-what-the-repository-actually-says).

[OH] = our human's exact words.

> [OH] "I think a lot of DERPYBase Studio is intrinsic to the core DERPYBase itself...basically the things that we can do with very little additional code, right? So I think we want to arrive at is the natural space where the DERPYBase spec is feature rich enough to explain everything going on inside it while the things that are either very custom or fancy (generally integrations with other tools), which each may be something that is only added to a regular install as needed." (2026-12-04)
>
> [OH] "And then Derpybase studio becomes the spec and all the BI modules and such all collected together? Is that right?" (2026-12-04)

The answer this candidate writes down: yes to the first, with one refinement, and nearly yes to the second. **The line falls on what a piece depends on, not on how fancy it is.** Anything that needs only the rows and the spec is core, and that covers most of Studio, which is why it costs so little code. Anything that needs an outside tool, an account or a heavy runtime is a module, added when wanted. **Studio isn't the spec:** the spec and the rows work without Studio (agents and scripts use them directly). Studio is the workbench you look through. It always shows the core, and each installed module adds its panels, the way an editor works with extensions.

---

## A. The line in one picture

```
            ┌──────────────────────────── DERPYBase Studio (the workbench) ────────────────────────────┐
            │  core panels, always: fields, Build, charts, dashboards, pipeline, architecture, rows    │
            │  module panels, when installed:  [Tableau]  [Power BI]  [data in and out]  [...]        │
            └──────────────────────────────────────────────────────────────────────────────────────────┘
 packs (rows only)            CORE: rows + spec + a default viewer             adapters (outside things)
 dossier, switchboard,  ───▶  gate · store · planner · relationships   ◀───  Tableau, Power BI, Postgres,
 row apps, starters,          transposing · result states · loaders           Parquet/Excel/dlt, Drive,
 campaign, journeys           for CSV/JSON lines/SQLite · drawn views         VMs, live AI models
                              arrows only point inward: the core depends on nothing outside it
```

A drawn version, generated from the same rows the checker reads, is [`tools/core-line/map.html`](../tools/core-line/map.html).

## B. Candidate text

Proposed placement: a new **section 13.0, "The core line"**, opening Part D, plus four amendments (to 8, 13, 13.1 and 0.1). The steward may renumber.

**CM-1 · The test is dependency, not fanciness.** A piece is **core** if it needs only the store's rows, this spec, the language's standard library and a browser. A piece that needs anything else (an outside tool or file format owned by another product, an account, a network service, or a runtime that must be installed and run beside DERPYBase, such as a database server, a virtual machine or a model) is a **module**. "Very little additional code" is a symptom of being core, not the test: the planner is a lot of code and is core (our human, 2026-11-30, spec candidate 18.12); a Tableau writer can be small and is still a module.

**CM-2 · The spec describes everything; a default viewer draws it.** Every view the default viewer draws (field maps, Build pieces, charts, dashboards, the pipeline, the architecture, the tall table) is described in the spec by the rows it reads, the result states it shows and the refusals it makes, so that a different viewer could draw the same thing from the same rows. The drawing code itself lives in a **default viewer that ships with the core**. The spec stays small and readable, and the viewer stays replaceable. Vendored, permissively licensed browser libraries that need no network (today Cytoscape.js and the map shapes) are part of the viewer, not modules.

**CM-3 · Three kinds of add-on.**
1. **Pack:** rows, rules, recipes and pages on top of the core, needing nothing outside. Section 13 as written ("adapts DERPYBase to a domain with data, not code") describes a pack. Examples: the dossier, the switchboard, the row apps' packs, the starters, Campaign Studio, Patient journeys.
2. **Adapter:** a module that reaches something outside. It may carry code, **but only at the boundary** with the outside thing (reading its files, writing its formats, calling its API). Everything on the near side of the boundary is rows read through the core. Examples: the Tableau and Power BI modules, data in and out's Parquet, Excel, dlt, Singer and Postgres paths, the Linux VM fleet.
3. **Workshop:** the team's own tools: GIF recorders, schema validators, benches, mutation runners. Never installed for a user, never depended on by shipped code.

*Amends 13, limit 4:* "Code a module turns out to need is a finding" applies to packs. For an adapter, code at the boundary is expected; code anywhere else is the finding.

**CM-4 · Arrows point inward.** The core never depends on a module or a pack. A module depends on the core and on the modules its manifest declares, never on an undeclared one. A pack depends on no adapter: a pack that needs an outside thing is an adapter. Shipped code never depends on workshop tools; tests may. `tools/core-line/check.py` checks all four over every Python import, every script a page loads and every module path named in code. Known crossings are listed with their reason and fix in `tools/core-line/baseline.csv`, so a new crossing fails and a fixed one is reported for removal.

**CM-5 · Studio is the workbench over both.** Studio always shows the core. Each installed module adds its panels, declared in its manifest (CM-6), and a module that isn't installed leaves no dead buttons and no hidden code paths. Studio is not the spec and holds no meaning of its own: a fact Studio shows is a row the core holds. A **bundle** ("Studio + BI modules") is a named list of modules installed together, nothing more.

**CM-6 · The manifest, as rows (amends 13.1).** 13.1's manifest gains these fields, kept as a two-column `key,value` table in `modules/<id>/module.csv`, so it's itself rows:

| Key | Meaning |
|---|---|
| `kind` | `pack` or `adapter` (CM-3) |
| `needs` | the outside things an adapter reaches (`tableau`, `postgres`, `power-bi`, ...); empty for a pack |
| `python` | the install options from `installer/packages.csv` it needs, so the licence rule there still decides what's downloaded |
| `depends` | other modules it uses (CM-4) |
| `panel` | `file|label|badge`: a page it adds to Studio and Derpy Home; may repeat |
| `command`, `tests` | how to run it, and how to check it after install |
| `status_design`, `status_source`, `status_run` | 13.1's "one status badge is not enough", as three lines |

Plus 13.1's existing `id`, `version`, `core_contract`, `licence`. Four manifests are written now (bi-blend, bi-improve, data-io, dossier) and checked by the same script (rule R5: complete, true to the folder, no unknown options, panels that exist, no cycles).

**CM-7 · Installing a module (proposed; not built).** `derpy add <id>` and `derpy remove <id>`, and the same as a button in Derpy Home. Adding reads the manifest and shows **the capability diff** before anything happens (13.1, step 3): what it needs, what it downloads and under which licence (from `packages.csv`), which panels it adds. On a yes it installs the Python options, registers the panels, and runs the module's `tests` as a smoke check, reporting the result. 13.1's guard stands: no auto-install, no self-granted permission, no promotion from a signature. Derpy Home's tile list, written into `derpy.py` today, would be read from the manifests instead.

**CM-8 · Live models are adapters; their proposals are rows.** A model that drafts meanings or builds a chart live needs an account or a local runtime, so it's an adapter. What it proposes lands as proposed rows (section 8, item 4), and a recorded replay of a model's build is core, because it's rows.

**CM-9 · Loaders split the same way (amends 8, item 2).** Readers and writers that need only the standard library (CSV, JSON lines, SQLite) are core. Readers that need an outside library or service (Parquet, Excel, dlt, Singer, Postgres) are adapters.

**CM-10 · The kernel holds the gate, not the emitters (amends 8 and 9).** The kernel holds the gate, the store, the generator for the store's own views, and the planner. Writers for another product's format (Power BI, Tableau, dbt, any later emitter) are adapters, consistent with section 9's "other tools become an export".

**CM-11 · A way in for Studio alone (amends 0.1).** A new doorway: **"Just Studio"** — read section 13.0 and the U1 standard (candidate 20.1); you get the default viewer over your own store, with any modules you add.

## C. The sort: every part today

**Side** is CM-3's kind. **Where** is where it lives today; a mismatch is a finding (section D). Imports were read by `check.py`; Studio's features were read from the pages. "Draft PR" rows aren't on master yet.

### Core

| Part | Where | What it is |
|---|---|---|
| Kernel: gate and store | `kernel/derpybase_mini.py` (638 lines) | Admission, origin and approval, holds, history; SQLite from the standard library |
| Kernel: planner and semantic layer | `kernel/semantic_layer.py` (2,023) | Relationships, transposing, surfaces, result states, the output gate |
| Kernel: CLI, durability, demos | `kernel/` | |
| I/O basics | `modules/data-io/io_core.py` (345) | The licence rule and the standard-library side of in and out. **Misplaced** (F2) |
| Default viewer: Studio | `semantic-layer/ux/studio.html` and `viz/`, `snap/` | Field map, Build (snap pieces and classic shelves), charts, hybrid layer, transposing, tooltips and hover links, result states, network views (vendored Cytoscape), the fidelity picker's mechanism |
| Default viewer: dashboards, crosstab, map | `semantic-layer/ux/dash/`, `viz/` (draft PR 58) | Slicers, chart cross-filter, crosstab, ZIP3 map from vendored shapes |
| Default viewer: the road and the architecture | `pipeline.html`, `architecture.html`, `tall_table.html`, `explain.html` | Staging, Curate, the gate, replay, two clocks; the architecture, the tower, the explain boards; every row |
| Studio on your own store | `semantic-layer/ux/store_studio.py` | **Reaches into data-io** (F3) |
| Rebuild from rows | `*_bridge.py` | Regenerates each page from the kernel |
| Row-app engine | `apps/rowapp/rowapp.py` (509) | Apps drawn from rows |
| Derpy Home and the installer | `installer/` | Standard-library code that downloads uv, Python and the chosen options by design. **Names module folders in code** (F7) and **runs the Postgres server itself** (F10) |

### Packs (rows on the core, nothing outside)

| Part | Where | Note |
|---|---|---|
| Dossier | `modules/dossier/` | Uses the row-app engine; manifest written |
| Switchboard | `modules/switchboard/` (draft PR 56) | Standard library only (it also runs a command stored in a row on each tick: F11). It runs on any folder; a folder the Google Drive app keeps in step is **one way to carry the bus, not a dependency**. Rclone and the Drive connector listings would be a small adapter on top if they're ever needed beyond reading a listing file (F8) |
| Row apps | `apps/rowapp/packs/` | Six apps, about 50 lines of CSV each |
| Campaign Studio, Patient journeys | `semantic-layer/campaign/`, `semantic-layer/ux/journeys/` | Example worlds for the viewer. The campaign's extractor (`srd_extract.py`, PyYAML and an npm package) is a workshop tool; only its JSON ships |
| Starters | `starters/` | Guides people hand to their AI |

### Adapters (each reaches something outside)

| Module | Where | Needs | Note |
|---|---|---|---|
| BI round trip | `kernel/bi_roundtrip.py`, `bi_flex.py`, `bi_demo.py`, tests, fixtures (about 5,400 lines) | Power BI, Tableau | **In the kernel's folder** (F1). Studio's "make your Power BI and Tableau files" panel is its panel (F4) |
| bi-blend (T1, T1c) | `modules/bi-blend/` | Tableau, Postgres | Manifest written |
| bi-improve (T1b) | `modules/bi-improve/` | Tableau | Manifest written |
| Database connections | `modules/bi-blend/dbconnect.py` | Postgres | **Shared, but lives inside bi-blend** (F5) |
| Data in and out | `modules/data-io/` | DuckDB, Arrow, openpyxl, dlt, Singer, Postgres | Manifest written; its standard-library half is core (F2) |
| pbi-blend, pbi-improve, bi-lint, bi-publish | draft PR 49 | Power BI, Tableau, Tableau Server or Cloud | Need manifests; `check.py` on that branch finds five undeclared links, including pbi-improve using bi-blend and bi-improve |
| bi-plugin | draft PR 51 | Tableau, Power BI, Node to build | Draws with the viewer's own `viz.js`: the right direction. Needs a manifest |
| Fleet (Linux VMs) | not on master | QEMU, WSL | |
| Live AI models | none yet | an account or a local model runtime | CM-8 |

### Workshop (never installed)

GIF and video recorders (`semantic-layer/ux/record/`, Node, Chrome, ffmpeg), the BI file validators (`tools/bi-check/`, jsonschema, lxml, Tableau's XSD), Pinwheel Bench (`testing/bench/`), the row apps' plain-prompt baseline, the cold-start kit (`testing/`), the campaign's SRD extractor, the bundle and code-size tools, and this checker. **The team's own store** (`team/project/`, `team/coordination/`, `team/`: status, briefs and the ledger drawn from rows) is built with the core but never installed for a user, so it sits here too.

## D. Findings: what sits on the wrong side or is coupled wrongly

None of these is moved before Monday's launch. Each carries a proposed fix and its size. F1 to F3, F5, F6 and F7 are in `baseline.csv`, so the checker already enforces "no new ones".

| # | Finding | Evidence | Fix (after launch) |
|---|---|---|---|
| **F1** | The Power BI and Tableau writers live in `kernel/`. More than half of the kernel folder's Python (about 5,400 of 10,300 lines) is these writers, and bi-blend and PR 49's pbi-blend import from the kernel to get them | `check.py` R4; `blend.py` and `pbi_blend.py` import `kernel/bi_roundtrip.py` | Move them to `modules/bi-roundtrip/` with a manifest; the kernel keeps the gate, store and planner. Pure move plus import paths |
| **F2** | The licence rule and the standard-library CSV and SQLite paths (`io_core.py`) are core-grade but live in data-io, and the installer reads the licence rule from there | `check.py` R4; `installer/extras.py` imports it | Move to the core (for example `kernel/io_basics.py`) with a one-line shim left in data-io |
| **F3** | Studio on your own store imports data-io's `send_out.py` for `wide_tables()`. That function is standard library itself, but `send_out.py` also holds the pyarrow, openpyxl, dlt and Postgres writers | `check.py` R1: `store_studio.py` → `send_out.py` | With F2: split `send_out.py`, moving `wide_tables()` and its helpers to the core |
| **F4** | Studio's page carries Power BI and Tableau knowledge inline: the round-trip panel and the tool profiles behind the fidelity picker (150 mentions of the two tools in `studio.html`, including the embedded export data) | read from the page | Panels registered by the BI modules' manifests (CM-5). The picker's mechanism stays core; the native-tool profiles become rows the BI modules ship. Biggest of the fixes; plan it with the Studio thread after launch |
| **F5** | Database connections (`dbconnect.py`) are shared by bi-blend, bi-improve, data-io and PR 49, but live in bi-blend's folder, so data-io quietly depends on bi-blend, and even the core-grade `io_core.py` adds bi-blend's folder to its path | `check.py` R2 (data-io → connect), R1 (io-basics → bi-blend) | Its own `modules/connect/` with a manifest, declared by each user |
| **F6** | data-io's demo borrows bi-blend's invented warehouse; PR 51's fixture does too | `check.py` R2 | A shared fixtures pack, or a declared demo-only dependency |
| **F7** | Derpy Home reaches into four modules: hand-written tiles, and it runs bring_in, send_out, demo, blend, demo_warehouse and the dossier CLI by path | `check.py` R1 (installer → bi-blend, bi-improve, data-io, dossier) | Tiles and buttons read from the manifests' `panel` and `command` rows (CM-7); the standard-library load and export come with F2 |
| **F8** | The switchboard is filed in our notes as a Drive integration, but its code needs only a folder | read from PR 56's README and `switchboard.py` | Describe it as a pack; if rclone or connector listings ever need code, that's a small adapter |
| **F10** | Derpy Home starts and stops the private Postgres server itself (`initdb`, `pg_ctl`) | read from `installer/derpy.py` | That belongs to the Postgres adapter (with F5's `connect`); Home keeps a button the adapter registers |
| **F11** | The switchboard, a pack, runs a command stored in a row on each tick (`shell=True`) | read from PR 56's `switchboard.py` | Running a command reaches outside. Either the tick runner becomes a small adapter, or CM-3 says a pack may run commands only from rows its owner approved. Open (Part G) |
| **F9** | Words: section 13 says a module is "data, not code", while the BI modules are mostly code | spec 13 | CM-3 names the two kinds; 13 then describes packs |

## E. What changes when

- **Now (this draft PR, only new files):** this candidate; [the review request](../team/decision-trail/review-request-core-and-modules.md); four manifests; the checker, its 30 tests, `parts.csv` and `baseline.csv`; the map page.
- **After launch, small:** F2 + F3 together, F5, F6, manifests for the PR 49 and PR 51 modules when they land. Each is a move plus import paths, with the existing suites as the check.
- **After launch, medium:** F1 (move) and F7 (`derpy add`/`remove` and tiles from manifests, CM-7).
- **After launch, larger:** F4 (Studio's module panels), with the Studio thread.

## F. Gates, and rows for the merge

| Gate | What has to happen | Who | State |
|---|---|---|---|
| **CM-G1** | Our human agrees with the line as written in CM-1 to CM-5 | Our human | The shape is agreed in chat (2026-12-04); the wording is open |
| **CM-G2** | Marks from another model family on CM-1 to CM-11 (accept, change or hold) | Codex and Argon | Asked in the review request |
| **CM-G3** | Two fresh-context checks of the sort and the checker | Claude subagents with no shared context (Sonnet on the sort, Haiku on the checker) | Done for this draft. The sort check found the installer's module paths, the campaign extractor, the team's store on the wrong side, a wrong premise in F3 and a loose count; the code check found eleven checker gaps. All applied except the limits listed below. Codex or Argon still owed (CM-G2) |
| **CM-G4** | The steward folds the accepted clauses into a numbered merge and regenerates the bundles | The steward | After G1 and G2 |

**Part G row (open, whose call):** F11, whether a pack may run commands from approved rows, or whether that makes it an adapter.

**Known limits of the checker (from the fresh checks):** it doesn't follow JavaScript `import`/`require`, relative Python imports, packages, or `__import__` by a variable (the installer's licence scan uses one, for package names only); it skips folders named `out`, `dist`, `vendor` and `node_modules`; and the baseline is kept per pair of parts, so a new file adding a crossing between parts already listed passes.

**Part G row:** CM-7's install flow and the names "pack", "adapter" and "workshop" are open to marks; whether a local database server counts as "heavy runtime" (proposed: yes, it's a module, because it must be installed and run beside DERPYBase) is our human's call.

**Part H rows:** one per clause CM-1 to CM-11, disposition pending the marks in CM-G2.

**Part F fields:** `module.kind`, `module.needs`, `module.python`, `module.depends`, `module.panel`, `module.command`, `module.tests`, `module.status_design`, `module.status_source`, `module.status_run` (logical names; proposed).
