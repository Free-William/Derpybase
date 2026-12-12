# P1b · Your Power BI semantic model, improved (draft)

**A blend module, Power BI's twin of [T1b](../bi-improve/README.md).** Most Power BI teams already have a semantic layer: their semantic models. DERPYBase reads one saved as a **Power BI Project** (`.pbip`, the TMDL folder Desktop writes and Fabric's Git integration commits), keeps it as rows, says what its field list trips over, proposes the rest from the semantic layer we hold for the same database and from plain rules, lets a person or an LLM fill in what's left, and writes **the same TMDL back, edited in place**. Every table, column, measure and hierarchy keeps its name, so every report on the model keeps working.

**Status:** DRAFT, proposed. Written and run by a Claude session on 2026-12-03 in a Claude Code cloud container. The team model (`team_model.py`) is invented and written the way Desktop saves one (lineage tags, `SummarizationSetBy`, an auto date/time table, a report that uses some fields). Both it and the written model load and validate in **Microsoft's Tabular Object Model**, and TOM sees the same columns, measures, expressions and relationships before and after. **Not yet tried on a model Desktop saved itself, and not yet opened in Desktop.**

## The pipeline

| Step | Command | Writes | Check (known-bad input in `test_pbi_improve.py`) |
|---|---|---|---|
| 1. Read | `pbi_improve.py read PROJECT OUT [--ours metadata.csv --url DB]` | `rows.csv` (their facts, origin `powerbi`, approved: it's their own) | Reads a `.pbip`, a `.SemanticModel` folder or its `definition`. Every table and the warehouse table it reads (from its Power Query), columns, measures (single-line, multi-line and fenced DAX), hierarchies, relationships, Desktop's auto date/time tables (kept out of the rows), and the fields the project's own report uses. A project still in `model.bim` format is refused with the setting that converts it |
| 2. Issues | (same) | `issues.md` | No description, a flat list of more than six fields, warehouse names showing, identifiers and years added up by default, keys shown on both sides of a relationship, measures with no format string, a row-by-row ratio averaged (`AVERAGEX(..., DIVIDE(...))`, read from the shared `L1` row in [`../bi-lint/rules.csv`](../bi-lint/rules.csv)), auto date/time tables |
| 3. Propose | (same) | rows appended, `proposed`; `review.md`; `fill.csv` | Our layer first (descriptions, nested display folders, formats, drill paths), matched by warehouse table and source column, and for a `SUM(t[c])` measure by the column it sums. It matches only a plain navigation to one table, in the same schema when both say: a partition that filters, joins or runs a native query is the team's own shape and gets rules only. A column gets the column's text, never a measure's, and our text is cut to what is true of their model (no "held in DERPYBase", no DERPY formula, no pairing that names a field their model doesn't have). Then plain rules: `summarizeBy: none` on IDs and years, a format from the measure's name, a caveat (never a rewrite) on an averaged ratio, a hide for a many-side key the project's report doesn't use. The team's own words are never overwritten. **Readable names are proposed but never written** (`suggested_name`): a rename breaks every report on the model, so it goes to the owner in `change-note.md` |
| 4. Fill | `pbi_improve.py accept fill.csv rows.csv` | rows appended, origin `fill`, `proposed` | Each value is checked for its attribute (hidden is true or false, summarize one of Power BI's seven, a folder one line, levels a list of columns); a wrong one is skipped and named |
| 5. Write | `pbi_improve.py approve-all rows.csv [--origin O] [--kind descriptions pane formats hides]`, then `pbi_improve.py write PROJECT rows.csv OUT` | The whole project copied to `OUT` with the changed `.tmdl` files edited in place; `receipt.json`; `change-note.md` | Writable: description, display folder, hidden, format string, default summarization, sort-by column, a **new** hierarchy. Refused: names, expressions, types, partitions, relationships, roles, an existing hierarchy's levels, a sort-by or hierarchy level naming a column that isn't there. After writing, the project is read again and compared: if anything outside the writable set moved, nothing is kept. Every approved value must read back. Nothing approved gives the project back byte for byte; line endings and byte-order mark are kept. Changing summarization also sets Desktop's `SummarizationSetBy` to `User`, or the next refresh would put `sum` back. It never writes over the original, never into a folder that contains the project or sits inside it, and never into a folder holding files it didn't write; a failed write leaves nothing behind |

`approve-all` takes descriptions, the pane (folders, hierarchies, sort order) and formats by default; **hides only when asked for**. Power BI keeps a hidden field working in visuals that already use it, unlike Tableau, but other reports on the published model can't be seen from here, so the change note says to check them.

## Putting it back

`change-note.md` lists every change, every new hide, the refused rows, the suggested names, and the steps: open the written `.pbip` in Desktop, then publish to the same workspace replacing the model, **or commit the changed `.tmdl` files where the workspace's Git integration syncs them**, so the diff is the review. The original stays untouched for an undo.

## What it can't do yet

- **Straight from the Power BI service or Fabric** (the XMLA endpoint or the Fabric REST API's item definition): that's P4. Today it reads a project folder.
- **Calculation groups, perspectives, translations, roles:** read past, never touched.
- **Value meanings:** they go into the description ("Values: OFFICE = office or clinic visit; ..."); a label column would be a new calculated column, which this module doesn't add yet.
- **Rewriting a formula:** an averaged ratio gets a caveat; the fix is the team's.

## Run it

```
python -m unittest test_pbi_improve -v     # 27 tests; Microsoft's TOM with DERPY_TOMCHECK
python mutate.py                           # 34 deliberate breaks, each must fail the suite
```
