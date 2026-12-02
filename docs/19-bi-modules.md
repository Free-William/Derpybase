# Taking on BI tools, one module at a time (draft)

**Status:** DRAFT roadmap, proposed, not reviewed by the team. Written by a Claude session on 2026-12-02 in a Claude Code cloud container, at our human's request. Stacked on the dataviz plan (PR 13, [doc 18](18-studio-dataviz-plan.md)), because the chart modules below are that plan's waves.

## 0. What our human asked for

> "Let's fix everything else and start targeting various tool categories like BI in this case. Design so we can just blend with what they're doing (hence the 'just use our better Semantic layer that is connected to your database to keep the best metadata handy' concept) or fill in any gap. Once we're done with one tool we'll move on to the next, and then when we're done with BI we'll pick a new target."

Out of scope by his call: scale (a core lever, the steward's job) and presence. Institutional gravity (IT approval, a vendor to call, trained staff, years of dashboards) isn't code, so no module answers it. Blending is how we route around it: a team that keeps its BI tool doesn't need anyone's approval to switch.

## 1. The rule every module follows

A module either **blends** (works beside the tool a team already runs, so nothing they have changes) or **fills** (adds something the tool lacks). It never asks a team to give their tool up first.

A module is a folder under [`modules/`](../modules/README.md) that:

1. reads and writes **rows** (metadata included), so its output can be checked, corrected beside the original and reloaded;
2. goes through the gate the kernel already has, and needs **no kernel change** (if it would, it talks to the semantic-layer architecture thread first, which owns keys-as-core-rows and the shared step runner);
3. is a **visible pipeline** (spec 15.1): numbered steps, each with a check and a known-bad input it must reject;
4. prints a **receipt**: per item, native in the target, a presentation fallback, or blocked, as the round trip already does (doc 14);
5. carries its own **witness**: the numbers a person should see when they open the result in the real tool.

Kinds of module: **intake** (a source turns its rows into tall rows before the gate: a database, a file, an API), **metadata** (the semantic layer as rows, bound to a source), **target** (writes a tool's native files), **viz** (a chart type in Studio), **deployment** (publishing, sharing, permissions as rows the gate checks) and **lint** (reads a team's existing files and flags what would mislead).

## 2. Target order

Tool by tool inside BI, finishing one before starting the next:

| # | Tool | Why this place |
|---|---|---|
| 1 | **Tableau** | Our human's first target, and the round trip already opens natively in Desktop 2026.2 and 2026.3 (Habitat 449, 450) |
| 2 | **Power BI** | Most of Tableau's work carries over: the chart and intake modules are shared, and the round trip already opens in Desktop 2.160 (Habitat 449). Only the target, publish and lint modules are new |
| 3 | **Excel** (PivotTables, Power Pivot) | The BI tool most people actually use. Blend: our metadata in a PivotTable's field list through an Office data connection |
| 4 | **Looker** (LookML) and **Looker Studio** | LookML is itself a semantic layer, so the blend is an exporter and importer, like the round trip |
| 5 | **The rest**: Qlik, Metabase, Superset, Sigma, ThoughtSpot | Picked by who asks first; most reuse the SQL-side modules |

Semantic-layer peers (dbt's semantic layer, Cube, AtScale) are a separate category, not BI; they're a natural next target after BI.

## 3. Tableau: the modules

| # | Module | Blend or fill | State | What it gives a Tableau team |
|---|---|---|---|---|
| **T1** | **Metadata on your database** | Blend | **Building now** (section 5) | Point DERPYBase at the warehouse Tableau already reads, read-only. It reads the catalog, profiles columns with a small-cell guard, and keeps the semantic layer as rows (captions, meanings, caveats, value labels, measures that know their additivity, relationships, drill paths). It publishes a `.tds` with a **live connection to their own database**, so Tableau queries their data with our metadata in the data pane. A drift check holds metadata when the database changes under it, instead of letting a field break quietly |
| T2 | Round trip | Blend | Built, Desktop-verified (PR 2, PR 9) | Import a `.tds`/`.twb`, author in Studio, export with a receipt. Owed: holds as a related table in Tableau (today "partial" travels in the description only) |
| T3 | Charts, Wave 1 | Fill | Planned (doc 18 section 7) | Line and area with maturity hatching, quick calculations with refusals, reference lines including "prior cutoff", belief over time, CSV/PNG/SVG export, an accessibility floor |
| T4 | Charts, Wave 2 | Fill | Planned (doc 18) | Scatter, heatmap, small multiples, KPI cards, distributions, top N, fixed-grain aggregates (the governed answer to LOD expressions), combo charts |
| T5 | Intake connectors | Blend | Postgres and SQLite in T1; next SQL Server, Snowflake, files | Each source turns rows into tall rows before the gate. Order follows what Tableau teams sit on: SQL Server, Snowflake, Postgres, Excel and CSV files, Databricks |
| T6 | Publish to Tableau Server or Cloud | Blend | Not started | Publish T1's data source through Tableau's REST API, with audiences mapped to Tableau's own row-level controls. Permissions are rows the gate checks, so a person who can't read a field never gets it in a file (doc 12 section 9: hiding isn't access control) |
| T7 | Lint your workbooks | Blend | Not started | Read a team's `.twb` files and flag what would mislead: stacked ratios, percent of total of a distinct count, year over year against an immature month, a held value drawn as zero. This is the V2 honest-chart set (doc 18 section 8) pointed at their own work |

**Why T1 first.** It's the blend our human named, it asks nothing of the team except a read-only login, and it works the day it's installed, before any chart module ships. It's also the base the other blend modules stand on: T6 publishes what T1 writes, and T7 checks workbooks against T1's metadata. The chart waves (T3, T4) are the biggest fill and come right after, and they serve Power BI unchanged.

## 4. What "done with Tableau" means

We move to Power BI when all of these hold:

1. **A Tableau team can keep Tableau and still get everything DERPYBase knows.** T1, T2 and T6 each pass a native check by BEAST-Claude: the file opens in Tableau Desktop (and T6 on Server or Cloud), and the numbers match the module's witness.
2. **A Tableau user doesn't miss a chart.** The V1 coverage list (doc 18 section 8) is agreed, and every chart on it is in Studio with DERPY's cues (T3, T4).
3. **The honest-chart comparison is recorded.** V2 run natively, with tool versions, as observed behaviour, not "they can't".
4. **The sources Tableau teams use are covered.** At least SQL Server, Snowflake, Postgres and files (T5).
5. **Every module was checked independently.** Two fresh-context reviews each, and one from another model family where possible (Will's independence policy).

Not on the list: scale (the steward's), and adoption by real teams (presence).

## 5. T1 in detail: metadata on your database

Code: [`modules/bi-blend/`](../modules/bi-blend/README.md). Standard library only; it reuses the round trip's Tableau writer, which Desktop has opened.

| Step | Reads | Writes | Check, with its known-bad input |
|---|---|---|---|
| 1. Connect | A database URL (SQLite file, or Postgres through `psql` or `psycopg`) | `catalog.json`: tables, columns, types, keys, foreign keys, comments | Read-only: a write statement through the adapter is refused. No secrets: a password in the URL never reaches any written file |
| 2. Profile | The catalog | `profile.csv` in the gathering pack's five columns (`tbl, col, metric, v, n`) | Small-cell guard: a value seen fewer than 11 times is never written as itself |
| 3. Metadata as rows | The catalog, the profile, and any semantic layer we already hold (Studio's, or an earlier `metadata.csv`) | `metadata.csv`: one row per fact about a table, column, measure, relationship or drill path, with origin and status | An inferred link or measure starts *proposed* and never reaches the Tableau file until approved. A sum of a ratio column is refused |
| 4. Drift | The live catalog and `metadata.csv` | Drift rows (appended, never overwriting): held when a column is gone or changed type, proposed when a new one appears | A metadata row on a dropped column, and every measure that reads it, are held and left out of the file |
| 5. Publish | Approved rows | A `.tds` with a live connection to their database (no password, no username), a receipt, and `witness.json` | Passes `tools/bi-check/tableau_shape_check.py`. Witness numbers are computed **by their database**, so whatever Tableau shows can be checked against the source itself |

![T1 in three scenes: cold start, the semantic layer we hold, the database changing under it](images/bi-blend-metadata-on-your-database.gif)

**Where it stands (2026-12-02).** Built and run in a cloud container; [README](../modules/bi-blend/README.md). 24 tests pass, including a live Postgres 16 server, and each of 21 deliberate breaks (`mutate.py`) fails the suite. The witness that Postgres computes matches Studio's own numbers to the cent (paid, member months, PMPM, claims, held chains). The three `.tds` files pass the shape check. Receipt: 23 native, 36 fallback, 2 left out (PMPM reads two facts; paid month is a role-playing date). **Not yet opened in Tableau Desktop against a live database**: that's BEAST-Claude's native check, with the kit in the PR. One fix to the round trip came out of it: Studio's export labelled money "USD (integer cents)" after converting it to dollars; it now says USD.

The demo warehouse is invented: Studio's Heronwood star (members, payers, providers, settled claims, member months) loaded into Postgres as a warehouse would hold it, with plain column names, two declared foreign keys, one missing one (so a relationship has to be inferred), and a couple of database comments (so existing metadata is kept, not overwritten).

## 6. Power BI, next

| # | Module | Blend or fill |
|---|---|---|
| P1 | Metadata on your database: the same rows as T1, written as a TMDL model in DirectQuery or Import against their database | Blend |
| P2 | Round trip (built, Desktop-verified) | Blend |
| P3 | Charts: T3 and T4, unchanged | Fill |
| P4 | Publish to the Power BI service or Fabric (XMLA endpoint) | Blend |
| P5 | Lint `.pbip` reports | Blend |
