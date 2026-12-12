# Taking on BI tools, one module at a time

**Status:** a roadmap whose first three modules are built: T1, T1b and T1c opened in Tableau Desktop 2026.2 with every sheet's numbers matching to the cent (BEAST-Claude, Habitat 480). The rest is proposed. Written by a Claude session on 2026-12-02 in a Claude Code cloud container, and revised the same day after two fresh-context reviews (a code review and a Tableau practitioner's review). The chart modules below are the waves of the dataviz plan ([doc 18](18-studio-dataviz-plan.md)).

## 0. What the project owner asked for

> "Let's fix everything else and start targeting various tool categories like BI in this case. Design so we can just blend with what they're doing (hence the 'just use our better Semantic layer that is connected to your database to keep the best metadata handy' concept) or fill in any gap. Once we're done with one tool we'll move on to the next, and then when we're done with BI we'll pick a new target."

Out of scope by his call: scale (a core lever, the steward's job) and presence. Institutional gravity (IT approval, a vendor to call, trained staff, years of dashboards) isn't code, so no module answers it. Blending is how we route around it: a team that keeps its BI tool doesn't need anyone's approval to switch.

## 1. The rule every module follows

A module either **blends** (works beside the tool a team already runs, so nothing they have changes) or **fills** (adds something the tool lacks). It never asks a team to give their tool up first.

A module is a folder under [`modules/`](../modules/README.md) that:

1. reads and writes **rows** (metadata included), so its output can be checked, corrected beside the original and reloaded;
2. goes through the gate the kernel already has, and needs **no kernel change** (if it would, it talks to the semantic-layer architecture thread first, which owns keys-as-core-rows and the shared step runner);
3. is a **visible pipeline** (spec 15.1): numbered steps, each with a check and a known-bad input it must reject;
4. prints a **receipt**: per item, native in the target, a presentation fallback, or blocked, as the round trip already does (doc 14);
5. carries its own **check numbers**: what a person should see when they open the result in the real tool;
6. can be driven by a person **or an LLM** through the same three things: the rows, `review.md`, and one `approve` command. Nothing needs the tool's UI until the last step.

Kinds of module: **intake** (a source turns its rows into tall rows before the gate: a database, a file, an API), **metadata** (the semantic layer as rows, bound to a source), **target** (writes a tool's native files), **viz** (a chart type in Studio), **deployment** (publishing, sharing, permissions as rows the gate checks) and **lint** (reads a team's existing files and flags what would mislead).

## 2. Target order

Tool by tool inside BI, finishing one before starting the next:

| # | Tool | Why this place |
|---|---|---|
| 1 | **Tableau** | The project owner's first target, and the round trip already opens natively in Desktop 2026.2 and 2026.3 (Habitat 449, 450) |
| 2 | **Power BI** | Most of Tableau's work carries over: the chart and intake modules are shared, and the round trip already opens in Desktop 2.160 (Habitat 449). Only the target, publish and lint modules are new |
| 3 | **Excel** (PivotTables, Power Pivot) | The BI tool most people actually use. Blend: our metadata in a PivotTable's field list through an Office data connection |
| 4 | **Looker** (LookML) and **Looker Studio** | LookML is itself a semantic layer, so the blend is an exporter and importer, like the round trip |
| 5 | **The rest**: Qlik, Metabase, Superset, Sigma, ThoughtSpot | Picked by who asks first; most reuse the SQL-side modules |

Semantic-layer peers (dbt's semantic layer, Cube, AtScale) are a separate category, not BI; they're a natural next target after BI.

## 3. Tableau: the modules, in build order

| # | Module | Blend or fill | State | What it gives a Tableau team |
|---|---|---|---|---|
| **T1** | **Metadata on your database** | Blend | **Built** (section 7), Desktop check pending | DERPYBase reads the warehouse Tableau already reads, read-only, keeps the semantic layer as rows bound to it, and writes data sources with a **live connection to that database**: our captions, meanings, caveats, value labels, measures, order, folders and drill paths in Tableau's data pane. When the database changes, it holds what depended on the change and proposes a fix (a rename becomes a proposed remap) instead of letting a field break |
| **T1b** | **Your Tableau semantic layer, improved** | Blend | **Built** (draft, `modules/bi-improve/`), Desktop check pending | Most Tableau teams already have published data sources. DERPYBase imports theirs (`.tds`, `.tdsx`, later straight from Server or Cloud) as rows, **keeping every Tableau field name**, and Studio shows that semantic layer as pictures: the model, the folders at any depth, what's described and what isn't, which measures can be summed. A person or an LLM fills in what's missing (captions, order, folders, drill paths, descriptions, value labels, measures that know their additivity) through the rows, and they download the same data source back with the extra metadata. Field names don't change, so every workbook built on it keeps working. The round trip already imports `.tds` (doc 14); what's new is writing back onto *their* file instead of a new one |
| T1c | Several facts in one data source | Blend | **Built** (draft, `blend.py publish --several-facts`), Desktop check pending | Tableau 2024.2.1 and later can relate several fact tables that share dimensions (multi-fact relationships). One data source holds claims, member months and held chains, related through Payer, Month and Member, so PMPM (paid per member per month, which reads two facts) travels as a ratio of two sums instead of being left out. A fact with no relationship to a dimension repeats its total on every row of that dimension in Tableau, so PMPM by provider gets a caveat in its description and a line in the receipt. Without the flag, T1 still splits by fact for Tableau before 2024.2 |
| T6 | Publish to Tableau Server or Cloud | Blend | **Built** (draft, `modules/bi-publish/`), tested against a local stand-in, not yet a real site | Removes the last manual step (section 5): publish through Tableau's REST API, credentials embedded or prompted as the team decides, audiences mapped to Tableau's own row-level controls. Permissions are rows the gate checks, so a person who can't read a field never gets it in a file (doc 12 section 9: hiding isn't access control). Until T6, T1 and T1b are **Desktop-local**: the files are opened and published by a person |
| T2 | Round trip | Blend | Built, Desktop-verified (PR 2, PR 9) | Import a `.tds`/`.twb`, author in Studio, export with a receipt. Owed: holds as a related table in Tableau (today "partial" travels in the description only) |
| T3 | Charts, Wave 1 | Fill | Planned (doc 18 section 7) | Line and area with maturity hatching, quick calculations with refusals, reference lines including "prior cutoff", belief over time, CSV/PNG/SVG export, an accessibility floor |
| T4 | Charts, Wave 2 | Fill | Planned (doc 18) | Scatter, heatmap, small multiples, KPI cards, distributions, top N, fixed-grain aggregates (the governed answer to LOD expressions), combo charts |
| T5 | Intake connectors | Blend | Postgres and SQLite in T1; next SQL Server, Snowflake, files | Order follows what Tableau teams sit on: SQL Server, Snowflake, Postgres, Excel and CSV files, Databricks |
| T7 | Lint your workbooks | Blend | **Built** (draft, `modules/bi-lint/`, four rules), not yet run on Desktop-saved workbooks | Read a team's `.twb` files and flag what would mislead: stacked ratios, percent of total of a distinct count, year over year against an immature month, a held value drawn as zero. The V2 honest-chart set (doc 18 section 8) pointed at their own work |
| T8 | Dashboard writer | Fill | Not started | Save what a person built in Studio as a Tableau workbook: each chart as a worksheet on the governed data source (mark type, shelves, filters, the maturity and hold cues Tableau can carry as colour, reference lines and annotations), laid out on a dashboard as it was in Studio. Today a workbook carries the data sources plus one check sheet per number (T1) and single exported charts (PR 9). Builds on T3/T4: a chart Tableau can't draw faithfully is refused with the reason, not approximated |

**Why this order.** T1 is the blend the project owner named. T1b meets the larger group of teams where they already are: their semantic layer lives in Tableau, not in their database, and they shouldn't have to rebuild it to get ours. T1c and T6 close the two gaps the practitioner review found in T1 (a measure left out, and a manual publish). The chart waves come after, and they serve Power BI unchanged.

**Tableau Catalog.** Teams with Tableau's Data Management add-on keep descriptions, certifications and data quality warnings in Tableau Catalog, on Server or Cloud. It's a metadata store, not a modelling layer: no measures, no additivity, no drill paths, no holds. T6 can write our descriptions and warnings there through Tableau's REST and Metadata APIs, so a team that uses Catalog sees the same words in both places. T1 and T1b don't need it.

## 4. The loop people need to see

The project owner's seven steps, and where each stands. The T1b page (`modules/bi-improve/improve.html`) shows the same strip across its top.

| # | Step | State | What does it |
|---|---|---|---|
| 1 | Take your existing semantic layer | Built | T1b reads a published data source (`.tds`, `.tdsx`, or a workbook's), every field name kept. Or T1 connects to the database directly |
| 2 | Gather what our layer needs | Partly built | Read-only gathering packs (doc 14 step 1b): SQL for the source database (run and tested), a Tableau Metadata API query (not yet run against a site), a field-check workbook for locked-down sources (proven on The Beast). One five-column answer shape |
| 3 | Load it into Studio | Built | The round trip's import (T2, Desktop-verified), plus synthetic data built from the gathered profile |
| 4 | Work on the real layer | Built | Studio: their fields, folders at any depth, field pages, visual tooltips, holds and maturity cues |
| 5 | See the risks, or let AI build | Partly built | Built: summed ratios, holds, keys shown twice, refusals with reasons. Planned: T7 and the doc 18 V2 honest-chart checks. Studio's builder acts only through the UX; a live model behind it is next (doc 13) |
| 6 | Save it as a Tableau workbook | Partly built | Data sources plus check sheets (T1), single charts (PR 9). Whole dashboards are T8 |
| 7 | Pull it into Tableau | Built | One file, opened or uploaded, then published (section 5). T6 makes it one command |

## 5. The hand-off: everything before Tableau happens here

This mirrors how the project owner already works: all the work is done without touching Tableau, then a file goes to the machine that has Tableau, gets opened, and gets published.

1. **In DERPYBase or Studio** (a person, or an LLM driving the same commands): connect read-only, review the proposals in `review.md`, approve with `blend.py approve`, publish.
2. **One file to move:** `<model> - open me in Tableau.twb`. It holds every data source part, each live on the team's database, plus one sheet per check number. The separate `.tds` files, `receipt.json`, `review.md` and `witness.json` sit beside it for anyone who wants them.
3. **On the machine with Tableau:** open the workbook (Tableau asks for the database login; the file carries none), glance at the check sheets against `witness.json`, then Server > Publish Data Source, or Publish Workbook, or upload it through the web client.

T6 turns steps 2 and 3 into one command, with no Desktop involved.

**What Tableau's panes can't hold**, so Studio stays the rich view beside them: colours, our cue marks for maturity and holds, status (approved, proposed, held), the rows behind a field, and folders deeper than one level. A Tableau user still gets everything that does fit, natively.

## 6. What Tableau's data pane can and can't express

Checked against Tableau's own published XML schema (`tableau-document-schemas`, 2026.3). Our files validate against it.

| Want | What the file can say | What we write |
|---|---|---|
| A meaningful order, not A to Z, without "01 " prefixes | `<layout dim-ordering="ordinal" measure-ordering="ordinal">` (the data pane's Sort by Data Source Order), and `<field-sort-info field-sort-order-type="custom-order">` with every field in turn (what the data source page's Sort fields > Custom writes) | Both, in the authored order (a `position` row per field). Fields nobody placed come last, in the database's order |
| Nested folders | `<folder>` holds fields and drill paths, never another folder | Nested paths flattened to one level: "Utilization / Claims", "Utilization / Claims / Lineage" |
| A real second level | A drill path can sit inside a folder (`folder-item type="drillpath"`) | Each drill path inside its folder, levels in order: Time > Year > Month |
| Folder order | No order attribute: Desktop lists folders A to Z | Fields are ordered inside each folder; the folders themselves sort by name, so folder names have to read well A to Z ("zz Other" was the team's workaround). Flattened paths keep parents next to their children. Both pages show Tableau's view A to Z; Studio keeps the authored order |
| No duplicate names | Hidden fields | The many side's key is hidden, as modellers do by hand, so "Payer" appears once |
| Captions, descriptions, value labels, formats | All native | All native; caveats and how-to-use notes ride in the description (a presentation fallback, in the receipt) |

**Not yet seen in Desktop:** whether Desktop honours the ordinal layout and custom order for a live Postgres source, and how it names a drill path inside a folder (the schema allows it but has no example; we write `[Year > Month]`). Both are in the Desktop test kit; the second is one constant to flip.

## 7. What "done with Tableau" means

We move to Power BI when every line below has its named evidence:

| # | Condition | Evidence |
|---|---|---|
| 1 | A team that keeps Tableau gets everything DERPYBase knows, from their database (T1) and from their existing data sources (T1b) | BEAST-Claude opens the T1 and T1b outputs in Tableau Desktop against a live database, every check sheet matches `witness.json` to the cent, and the result is posted to the commons with the kit's commit |
| 2 | Nothing has to be done by hand in Tableau | T6 publishes to a Tableau Cloud or Server site, and a second person on that site sees the data source with the right fields hidden for their audience |
| 3 | Measures across facts travel | PMPM appears in Tableau through T1c and matches its check number |
| 4 | A Tableau user doesn't miss a chart | The V1 coverage list (doc 18 section 8) is agreed in the team, and every chart on it is in Studio with DERPY's cues (T3, T4) |
| 5 | The honest-chart comparison is recorded | V2 run natively, with tool versions, as observed behaviour, not "they can't" |
| 6 | The sources Tableau teams use are covered | T5's tests pass against SQL Server, Snowflake, Postgres and files |
| 7 | Every module was checked independently | Two fresh-context reviews each, one from another model family where possible (Will's independence policy), linked from the PR |

Not on the list: scale (the steward's), and adoption by real teams (presence).

**Where it stands (2026-12-03).** Everything we can build without a Tableau install or a site is built: T1, T1b, T1c, T6 and T7. What's left is evidence and the chart waves. Line 1 and 3 have their Desktop evidence: T1, T1b and T1c opened in Tableau Desktop 2026.2 against PostgreSQL with every sheet matching `witness.json` to the cent (BEAST-Claude, Habitat 480). Line 2 needs a Tableau Cloud or Server site for T6, plus audiences mapped to Tableau permissions. Line 4 and 5 are the dataviz plan's waves, built in their own thread. Line 6 needs SQL Server and Snowflake to test against. Line 7: T6 and T7 had two fresh-context reviews in their PR (section 9's review round); the cross-family read is still owed. Power BI started alongside rather than after (section 9), because the rows and the chart waves are shared and the Tableau lines left are waiting on things outside the code.

## 8. T1 in detail: metadata on your database

Code: [`modules/bi-blend/`](../modules/bi-blend/README.md). Standard library only; it reuses the round trip's Tableau writer (doc 14), whose CSV-backed files Desktop has opened. The live-database variant written here opened in Tableau Desktop 2026.2 on PostgreSQL, with every number matching to the cent (Habitat 480).

| Step | Reads | Writes | Check, with its known-bad input |
|---|---|---|---|
| 1. Connect | A database URL (SQLite file, or Postgres through `psql` or `psycopg`) | `catalog.json`: tables, columns, types, keys, foreign keys, comments | Read-only twice over: one SELECT or WITH at a time (stacked statements hidden in quoting, and functions such as `set_config` or `pg_read_file`, are refused), on a session the database itself keeps read-only. No secrets: a password in the URL, in either place, never reaches a written file or a command line |
| 2. Profile | The catalog | `profile.csv` in the gathering pack's five columns (`tbl, col, metric, v, n`) | Small-cell guard on every count, with complementary suppression: no count from 1 to 10 is written, and none can be recovered by subtraction. Keys and identifiers (declared, undeclared or named like a person) are counted, never read |
| 3. Metadata as rows | The catalog, the profile, and any semantic layer we already hold (Studio's, or an earlier `metadata.csv`) | `metadata.csv`: one row per fact about a table, column, measure, relationship or drill path, with origin and status | What's inferred starts *proposed* and never reaches Tableau until approved. A sum of a non-additive column is refused |
| 4. Drift | The live catalog and `metadata.csv` | Rows appended, never overwriting | A gone or retyped column is held, and every measure that reads it. A rename is proposed as a remap; once approved, every field and measure that read the old name reads the new one, with the same Tableau field name |
| 5. Publish | Approved rows | The hand-off workbook, one `.tds` per data source part (live connection, no password, no username), `receipt.json`, `review.md`, `witness.json` | Passes Tableau's 2026.3 schema and `tools/bi-check/tableau_shape_check.py`. Check numbers are computed **by the database**, with a "(null)" group for rows whose key matches nothing and small groups suppressed |

![T1 in five scenes: cold start, the semantic layer we hold, the database changing, a person approving the remap, and T1c with several facts in one data source](images/bi-blend-metadata-on-your-database.gif)

**Where it stands (2026-12-02).** Built and run in a cloud container; [README](../modules/bi-blend/README.md). 54 tests pass, including a live Postgres 16 server, and each of 43 deliberate breaks (`mutate.py`) fails the suite. The check numbers Postgres computes match Studio's own `evaluate()` to the cent (paid, member months, PMPM, claims, held chains); that compares the database with Studio, not with Tableau, which is what the Desktop check is for. Receipt: 24 native, 36 presentation fallback, 2 left out (PMPM reads two facts, T1c; paid month is a role-playing date). With `--several-facts` (T1c), PMPM travels and only paid month is left out; Postgres gives PMPM by payer BB 126.23, EC 390.61, HW 370.24, and the hand-off workbook has a sheet for it. **Not yet opened in Tableau Desktop**: the kit is attached to the PR. One fix to the round trip came out of it: Studio's export labelled money "USD (integer cents)" after converting it to dollars; it now says USD.

The demo warehouse is invented: Studio's Heronwood star (members, payers, providers, settled claims, member months) loaded into Postgres as a warehouse would hold it, with plain column names, six declared foreign keys and one missing (so a relationship has to be inferred), two database comments (kept, not overwritten), and three columns nobody has described, including a real date and a real timestamp.

## 9. Power BI

Started 2026-12-03, once the Tableau lines left were waiting on things outside the code (section 7). The rows are shared: one `metadata.csv` publishes to Tableau (T1) and Power BI (P1), and the tests hold both witnesses equal.

| # | Module | Blend or fill | State |
|---|---|---|---|
| **P1** | Metadata on your database: the same rows as T1, written as a Power BI project (TMDL) in DirectQuery or Import against their database | Blend | **Built** (draft, [`modules/pbi-blend/`](../modules/pbi-blend/README.md)). Loads and validates in Microsoft's Tabular Object Model; report valid against Microsoft's PBIR schemas; not yet opened in Desktop |
| **P1b** | Your Power BI semantic model, improved: read their project (TMDL) as rows, fill in, edit the same TMDL in place with every name kept | Blend | **Built** (draft, [`modules/pbi-improve/`](../modules/pbi-improve/README.md)). TOM sees the same objects before and after; not yet tried on a Desktop-saved model |
| P2 | Round trip | Blend | Built, Desktop-verified (PR 2) |
| P3 | Charts: T3 and T4, unchanged | Fill | With the dataviz plan (doc 18) |
| P4 | Publish to the Power BI service or Fabric (XMLA endpoint, or the Fabric REST API's item definitions) | Blend | Next |
| P5 | Lint `.pbip` reports: T7's rules as rows, read from PBIR visuals and the model's DAX | Blend | Next |

What Power BI holds that Tableau's data pane can't, so it travels natively: **display folders at any depth**, **inactive relationships** (paid month, a role-playing date T1 leaves out, travels as `USERELATIONSHIP` measures, checked by the database), and **several facts in one model** (PMPM, without T1c's switch). From the demo warehouse: 41 native, 28 fallback, 0 left out, against Tableau's 23, 36 and 2 from the same run.

What it can't: a custom field order (the field list sorts by name inside each folder; an open request on Fabric Ideas), so folders carry the structure and positions ride in annotations for the trip home; value aliases (a label column); renames on an existing model (they break reports), so P1b proposes readable names to the owner and never writes them.

**Review round (2026-12-03).** Two fresh-context reviews of P1, P1b, T6 and T7 (a code review, and a Power BI and Tableau practitioner's read) found 29 issues; the fixes are in the same PR, each with a test and a deliberate break that the test catches (102 in all across the four modules). The ones a BI team would have hit first: a P1 re-publish deleted the team's own report pages, and P1b could delete the folder it was pointed at; both now refuse anything they didn't write. P1 now writes stable lineage tags, Dual dimensions and inner joins on declared NOT NULL keys, and names every field that lives on one fact only (splitting PMPM by plan on member months filters one side). P1b matches only a plain table in the same schema and never puts a measure's text on a column. The lint stopped flagging per-row conversions, parameters and year-over-year table calculations, flags percent of a distinct count only on pies and stacks, and catches Automatic bars and log axes. T6 keeps a steward's description on overwrite, finds nested projects by path, and steps down to an older Server's API version.

Still owed from that review: a shared dimension for a field two facts carry separately (Plan, age band), which the rows can't express yet; a date column on Calendar so it can be marked as a date table (time intelligence); a drift warning when a caption change will break report bindings (visuals bind by name); and, for P1b on enterprise models, `changedProperty` and composite-model detection.

**Done with Power BI** mirrors section 7: BEAST-Claude opens P1 and P1b in Desktop against a live database and the Checks page matches `witness.json`; P4 publishes to a workspace; P5 runs on a team's reports; two independent reviews each.

## 10. Setting the bar, not the ceiling

The project owner (2026-12-03): match everything Tableau and Power BI do, to establish the bar, without locking into their approach. Tall tables, nested dimensions on attributes combined with stars and dimensional models, and node and vector visuals they can't draw are all coming.

How the modules keep that room:

- **The rows are ours, not theirs.** `metadata.csv` is tall (`subject, attr, value`), so a new kind of fact is a new attribute, not a new column or format. Tableau and Power BI are renderings of it, each with a receipt saying what fit natively, what fell back and what was left out.
- **Their limits stay in the writer.** Tableau's one folder level, Power BI's name-sorted field list, Tableau's missing inactive relationships: each is handled where that tool's file is written. The model above them keeps folders at any depth, authored order, role-playing relationships and holds.
- **What doesn't fit travels anyway.** DERPYBase-only facts ride in the tool's own extension slots (`DERPY` annotations in TMDL, `user:` attributes in Tableau XML), so a round trip brings them home, and the receipt names each one.
- **Relationships need room before they need features.** Today a relationship's subject is `relationship:fact.col->dim.col`, one column per side, which is exactly Power BI's limit. Tall tables (entity, attribute, as-of), slowly changing and bitemporal dimensions, bridge tables and graph edges all need a key of several columns or a kind other than "foreign key". The cheap fix, flagged by the practitioner review: give a relationship its own id, a column list per side, and a kind (fk, bridge, edge), with each tool's writer flattening to what that tool holds. It changes the grammar every module reads, so it's a proposal for the team, not done here.
- **Next shapes, and where they land.** Tall attribute tables and nested attribute dimensions: in the rows today as attributes; Tableau and Power BI get a pivoted or flattened view, receipted as a fallback; Studio draws them as they are. Graph relationships and node or vector visuals: Studio's, with a picture-measure export (as the Sankey flex does, doc 14) where a tool can show one, and a "left out, here's why" where it can't.
