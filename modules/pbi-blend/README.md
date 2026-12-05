# P1 · Power BI metadata on your database (draft)

**A blend module, Power BI's twin of [T1](../bi-blend/README.md).** A team keeps Power BI and keeps its database. DERPYBase reads that database read-only, keeps the semantic layer as rows bound to it, and writes a **Power BI project** (`.pbip`) whose semantic model queries the database **live** (DirectQuery, or Import if the team prefers), carrying DERPYBase's names, descriptions, caveats, value meanings, measures, folders and drill paths. The rows are the same `metadata.csv` T1 publishes to Tableau: one semantic layer, two tools.

**Status:** DRAFT, proposed. Written and run by a Claude session on 2026-12-03 in a Claude Code cloud container. The model loads and validates in **Microsoft's own Tabular Object Model** (`tools/bi-check/tomcheck`, the library Power BI and Analysis Services use) and the report passes **Microsoft's PBIR JSON schemas**, but it **hasn't been opened in Power BI Desktop** yet. Roadmap: [doc 19](../../docs/19-bi-modules.md) section 9.

Open [`two-tools.html`](two-tools.html): Tableau's data pane (T1) on the left, Power BI's field list (P1, read back from the TMDL written) on the right, both published from the same `metadata.csv`. Hover a field on either side and it lights up on the other, with its rows in the middle; the check numbers the database computed for each tool sit side by side. `python make_page.py --pg URL` rebuilds it from a fresh run.

![Tableau's data pane and Power BI's field list from one metadata.csv, the rows behind a field between them](../../docs/images/bi-two-tools-same-rows.png)

## The pipeline

Steps 1 to 4 are T1's, unchanged: `blend.py connect`, `drift`, `approve` (see [bi-blend](../bi-blend/README.md)). This module adds step 5 for Power BI.

| Step | Command | Writes | Check (known-bad input in `test_pbi_blend.py`) |
|---|---|---|---|
| 5. Publish | `pbi_blend.py publish URL metadata.csv OUT [--mode directquery\|import] [--dims dual\|directquery] [--witness MEASURE=T.c ...] [--server host:port]` | `<db>.pbip` with `<db>.SemanticModel` (TMDL) and `<db>.Report` (a **Checks** page, one table per check number), `receipt.json`, `review.md`, `witness.json` | Drift runs first, every time, so nothing stale is written. Proposed rows never reach the model. A dropped column holds every measure that reads it (and their role-playing variants). The connection is two Power Query parameters (`DERPY Server`, `DERPY Database`) with no login in any file. Every check names a real measure and column before anything is written, and the model is built beside the old one and swapped in, so a failure leaves the last good model. TOM loads the model with no errors, and refuses one with a dangling relationship |

**A re-publish is safe for the team's work.** The report is theirs: an existing report keeps every page and visual, and only the Checks page is replaced. The semantic model is replaced only when every table, column and measure in it came from DERPYBase rows; anything the team added there is named and the publish refused (edit a team's model in place with [P1b](../pbi-improve/README.md)). Fabric Git's `.platform` file is kept, so the item stays the same item.

**Built the way Desktop saves it.** Each table, column, measure, hierarchy and level carries a `lineageTag` derived from DERPYBase's id, so the same object gets the same tag on every publish (small Git diffs, nothing for Desktop to mint on first save), columns carry `SummarizationSetBy = User`, and `model.tmdl` lists its tables. In DirectQuery, dimensions are **Dual** by default (Microsoft's guidance for DirectQuery stars: slicers read a cache, the database sees fewer queries), and a relationship that rests on a foreign key the database declares on a NOT NULL column is marked `relyOnReferentialIntegrity`, so Power BI joins it inner. A column no row describes yet sits in an **Unreviewed** folder instead of beside reviewed fields.

A person or an LLM can drive all of it through the rows, `review.md` and `approve`; Power BI Desktop is only needed to open the result.

## What Power BI holds that Tableau's data pane can't

From the same Postgres warehouse and the same rows, the receipt reads **41 native, 28 presentation fallback, 0 left out** (T1's Tableau receipt from the same run: 23 native, 36 fallback, 2 left out).

- **Display folders nest.** `Cost\Paid`, `Membership\Members`: no flattening to "Cost / Paid".
- **Role-playing dates travel.** Tableau's relationships have no inactive state, so T1 leaves paid month out. Here the paid-month relationship is written inactive, and every measure that reads only claims gets a twin, `Paid amount (settled) by paid month = CALCULATE([Paid amount (settled)], USERELATIONSHIP('Claim'[Paid month (key)], 'Calendar'[Month]))`. The witness computes it in the database through the paid-month join, and the totals match the service-month version to the cent.
- **Several facts, one model.** PMPM reads claims and member months; Power BI's star holds both, so PMPM travels without T1c's multi-fact switch. Postgres says BB 126.23, EC 390.61, HW 370.24, the same as T1c.

## What it can't

- **A custom field order.** Power BI's field list sorts by name inside each folder, with no way to say otherwise (it's an open request on Fabric Ideas). Folders carry the structure; each field's authored position rides in its `DERPY` annotation, so it comes home on a re-import and Studio keeps the order.
- **Value aliases.** A `(label)` column carries the meanings, as the round trip already does (doc 14).
- **Result states from holds.** The rows say four chains are held; the warehouse has a `held_chain` table, but it isn't yet wired to per-cell state measures (the round trip does this when holds carry keys). The held count is in each description for now.
- **A field that lives on one fact.** Plan and age band sit on member months (`plan_code`) and on claims (`plan_on_svc`) separately, with no shared dimension, and relationships run from facts to dimensions. Splitting PMPM by `plan_code` filters member months and not claims, so each plan shows all paid over its own member months. The receipt names every such field for every measure that reads two facts; the fix is a shared Plan dimension, which the rows can't make yet.
- **SQLite:** Power BI has no SQLite connector; the model reads it through an ODBC driver the machine must have, Import only, and the receipt says so.

## Same rows, two tools

```
python ../bi-blend/blend.py publish URL metadata.csv tableau --witness paid=dim_payer.payer_code
python pbi_blend.py publish URL metadata.csv powerbi --witness paid=dim_payer.payer_code
```

Both witnesses are computed by the database with the same queries, and the tests hold them equal (`test_same_rows_same_files_on_postgres`). A caption or folder approved once reaches both.

## Run it

```
python -m unittest test_pbi_blend -v       # 26 tests: SQLite always; Postgres with DERPY_PG_URL; TOM with DERPY_TOMCHECK; PBIR with DERPY_PBIR_SCHEMAS
python mutate.py                           # 26 deliberate breaks, each must fail the suite (run with the same environment)
```

Building TOM: `cd tools/bi-check/tomcheck && dotnet build -c Release` (needs the .NET 8 SDK), then `DERPY_TOMCHECK=tools/bi-check/tomcheck/bin/Release/net8.0/tomcheck.dll`. Microsoft's schemas: a sparse clone of `microsoft/json-schemas` (`fabric/`), as `DERPY_PBIR_SCHEMAS`.
