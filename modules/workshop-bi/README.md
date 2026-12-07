# workshop-bi: the Report Workshop's proved tiles as Tableau and Power BI files

**Status: first pass, 7 December 2026.** One invented example; 8 checks pass in a cloud container. The files pass the repo's shape and schema checks. **Nobody has opened them in Tableau or Power BI Desktop yet**; a kit for either box is ready.

An adapter for the [Report Workshop](../workshop/README.md), kept apart from it so the pack stays rows.

```
python modules/workshop-bi/build_bi.py DATA_FOLDER OUT --dir STORE --sql source.sql --name "Sunny Hollow ED visits"
```

`build_bi.py` decides nothing. A tile the pack computes as certified is written; every other tile goes in `receipt.md` with its reason. The data source, sheets, model and report come from the kernel's round-trip writers, and the Tableau dashboard zones from [bi-your-layer](../bi-your-layer/README.md)'s writer, with each tile in its own slot. Before anything is saved, the kernel's reference evaluator must give for each tile exactly what its check gave; if the tables have changed since the check ran, nothing is written.

On Sunny Hollow ([`sunny-hollow/`](sunny-hollow/receipt.md)) that is one sheet, Member months by month, and four tiles left out: three for their held mappings, and Region because a filter tile has no sheet writer yet. A thin dashboard is the honest one here. It fills in as the held fields are fixed.

Checked without the desktop tools: the workbook passes `tools/bi-check/tableau_shape_check.py` (rules taken from Desktop's own refusals), and every JSON file of the project passes Microsoft's published report schemas (`pbir_schema_check.py`, run by hand on 7 December; the test suite doesn't fetch the schemas).

## Not done

- Opening the files in Tableau and Power BI Desktop.
- A sheet is the kernel's text table, not bars; a filter tile has no writer; a number tile with no breakdown isn't written.
- A measure is read from the field's own expression only when the kernel can read it (`COUNTROWS`, `SUM`, `DISTINCTCOUNT`, `MIN`, `MAX`, ratios of those).
- The Tableau zones are placed by bi-your-layer's browser writer, so the build needs node with Playwright.

```
python modules/workshop-bi/test_workshop_bi.py
```
