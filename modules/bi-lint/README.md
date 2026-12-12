# T7 · Lint your Tableau workbooks (draft)

**A blend module.** It reads a team's own `.twb` or `.twbx` files and flags the sheets that would mislead a reader, each with the field, the reason and the fix. **It never edits a workbook.** The same honest-chart checks DERPYBase's own charts follow (doc 18), pointed at the team's work.

**Status:** DRAFT, proposed. Written and run by a Claude session on 2026-12-03 in a Claude Code cloud container. The rules read elements and attributes Tableau's published schema defines (`tableau-document-schemas`, 2026.3: column-instance derivations, table-calc types, mark classes, axis encodings), and the test workbook's sheets validate against it. **Not yet run on workbooks Desktop saved itself.**

| Rule | Flags | Its twin that must not be flagged |
|---|---|---|
| **L1** summed ratio | A calculated field that divides one amount by another row by row (`[paid_amt] / [claim_count]`, or an LOD divided by a row value) drawn with SUM. Drawn with AVG it's a **check**, not misleading: an average rate per row is sometimes meant | A ratio of sums (`SUM([a]) / SUM([b])`), a ratio inside one LOD, a constant (`/ 100`, `/ (100)`, `/ -1`, `/ 1e3`), a parameter, a dimension, a per-row conversion (`[paid_amt] / [fx_rate]`, units per case, days in a period), a `/` in a comment or a string, a field only used as a filter |
| **L2** percent of a distinct count | Percent of total over COUNTD drawn as parts of a whole (a pie, or a bar or area stacked by color): a member in two plans counts in both, so the slices add to more than 100% | The same percentages side by side as bars (each is right on its own); COUNTD without the table calculation; percent of total over a SUM, even on a pie |
| **L3** truncated bar | A bar or area chart whose value axis is fixed above zero (`fixed`, `fixedmin`, `fixedminindependentmax`, `fixedminuniformmax`) or logarithmic. **Automatic** marks count when they draw bars: a measure against a discrete field that isn't a date part | The same axis on a line chart, or on Automatic with a year on the other shelf (that draws a line); a fixed axis from zero |
| **L4** missing as zero | A drawn field that reads `ZN()` or `IFNULL(x, 0)`, directly or through another calculation. One finding per field, naming every sheet it's on | `IFNULL([allowed], [billed])`; year-over-year table calculations (`ZN(SUM(x)) - ZN(LOOKUP(SUM(x), -1))`), where filling the first period's gap is the standard pattern |

```
python lint.py WORKBOOK.twb [MORE.twbx ...] --out DIR     # lint.md and lint.json; exit 1 when anything is flagged
python lint.py --check-rules [--rules PATH]                # validate the shared rules.csv table
python -m unittest test_lint -v                            # 13 tests; DERPY_TWB_XSD checks the fixture against Tableau's schema
python mutate.py                                           # 29 deliberate breaks, each must fail the suite
```

Every rule lives as a row in [`rules.csv`](rules.csv) (`id, tool, variant, name, severity, pattern, why, fix, caveat, source`), copied into `lint.json` and shared by `bi-lint` (T7), `bi-improve` (T1b) and `pbi-improve` (P1b). Power BI's workbook linter (P5, reading a `.pbip` report and its model) adds rows rather than a new design. Next rules, once we have Desktop-saved files to check their shapes against: "Include zero" switched off on an automatic axis (the schema has `domain-expand`, but we haven't seen Desktop write it), an axis judged per pane rather than per sheet, year over year against an immature month (needs our maturity rows), dual axes that aren't synchronized, and pies with more slices than anyone can compare.
