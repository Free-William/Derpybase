# Sunny Hollow ED visits: what was written

From approved rows only. Not opened in Tableau or Power BI Desktop yet.

| Tile | | Mapping | Check | Why |
|---|---|---|---|---|
| Members with diabetes and no HbA1c test in 12 months | left out | mapping:care-gap-list | none | Not drawn: its mapping is held (nothing built) |
| Member months, by month | written | mapping:member-months | check:member-months | the model gives 2026-07 / 5; 2026-08 / 5; 2026-09 / 6, as its check proved |
| Member months, by month and region | left out | mapping:member-months | check:member-months-region | proved, but a line tile has no sheet to be written as yet |
| Quarter rate per 1,000 | left out | mapping:quarter-rate | check:quarter | Not drawn: its mapping is held (definition mismatch) |
| ED visits per 1,000 member months, by month | left out | mapping:ed-rate | check:monthly-rate | Not drawn: its mapping is held (built on a held field) |
| Region | left out | mapping:region | check:region | proved, but a filter tile has no sheet to be written as yet |

## What the files connect to

Nothing outside themselves. The Tableau workbook reads only the CSV packed inside it (Data/derpy/v_member_month.csv). The Power BI project carries the same rows inside its model, so it reads no file and no server. Neither holds a login, a server name or a live query.
