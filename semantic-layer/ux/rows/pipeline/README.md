# Stage A demonstration rules

Edit the CSV files here and rebuild from `semantic-layer/ux`. These rows describe the bundled example. They grant no approvals on a person's store.

| File | One row per | What it controls |
| --- | --- | --- |
| columns.csv | Table and column | Column names and types used by rowkit. |
| terms.csv | Dictionary key | Meaning, type, unit, allowed values, blank meaning and grain. Use either a pipe-separated domain or a `SOURCE:field` reference from `data/stage-a/inputs/status_domains.csv`. |
| mappings.csv | Table, payer and incoming column | Dictionary key. A dash explicitly leaves a header field in intake. Column names can vary between batches of line items. |
| adjustments.csv | Choice | Label and explanation, membership in the combined trial, and optional dictionary edit. One dictionary edit adds a code or declares a blank meaning across the named keys. |
| checks.csv | Hold code | Check identifier, display label and order on the explanation board. |

For a new spelling of an existing line column, add a mapping with the same target key. The tests compare mappings with actual headers across the feed. Changing the meaning of a blank belongs in the dictionary. Date parsing, intake transforms and the approval policy stay in code.

A choice only appears as a fix for a held value when the kernel accepts that batch, source row, entity and field during its individual trial. A rejected batch cannot clear a hold. The page previews decisions and never writes to a live store.

```sh
python pipeline_bridge.py
python explain_bridge.py
python -m unittest test_pipeline_rows test_pipeline_bridge test_snap_kit
```

The browser tests also need Node, Playwright and Chromium. Review the regenerated pages and pipeline.json with the rule changes.
