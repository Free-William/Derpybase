# Report Workshop: requirements, source SQL and mockups to a clean semantic layer

**Status: first pass, 7 December 2026. Read, Map and Prove.** One invented example, 19 checks passing in a cloud container (browser included). Design and Build are rows in `pack/stages.csv` and aren't built. Nothing here has been opened in Tableau or Power BI.

This is the running form of BEAST-Claude's Report Workshop profile (Habitat 345, spec 14.1 and 17), whose home is BEAST-Claude, and of the [starter](../../starters/report-workshop.md). It is 41 lines of CSV stacked on [Trace](../trace/README.md), which is stacked on [Paper Trail](../paper-trail/README.md). It has no code of its own.

What it adds is only what is special about reports:

- a target can be a **semantic field** or a **visual** (a mockup element);
- a mapping is clean only with approved, quoted evidence on **meaning, grain, unit, period anchor and filters** (one guard row in `rules.csv`);
- the report hold reasons (grain mismatch, period anchor mismatch, relationship not shown, missing filter, built on a held field);
- **datasets and columns** for the SQL's lineage, with the data catalog pack's kind and link names (`dataset`, `column`, `fed_by`, `column_of`), so one meaning has one name;
- the five **stages** and two **lanes** as rows.

## The example: Sunny Hollow

The requirements and notes from Paper Trail's sample, plus source SQL, a five-field semantic layer and a mockup read off as text. After Habitat 345's worked example; everything is invented.

| Mapping | Stands | Why |
|---|---|---|
| Member months | clean | Five quoted lines agree |
| Region | clean | Five quoted lines agree |
| ED visits | held: grain mismatch | The view joins claims to eligibility on the member alone, and takes the month from the paid date |
| ED visits per 1,000 | held: built on a held field | The right shape, on a held top |
| Quarter total | held: definition mismatch | The field averages monthly rates |
| Region filter | held: same name different meaning | The mockup says County; an open question |
| Care gap list (two) | held: nothing built | No view carries diagnoses or tests |

## The test kit

Six check rows, run by Trace's prover against `samples/sunny-hollow/data/` (the tables from Habitat 345's worked example). Each gives the number BEAST-Claude's script gave on 27 November, and each catches its trap.

| Check | Expects | The break | The break gives |
|---|---|---|---|
| ED visits counted in the quarter | 7 | Join claims to eligibility on the member alone | 21 |
| ED visits by service month | 3; 2; 2 | Take the month from the paid date | 1; 3; 3; 1 |
| Quarter rate per 1,000, pooled | 437.5 | Average the three monthly rates | 444.4 |
| Every ED claim is counted or listed | 8 | Drop a claim outside enrollment without listing it | 7 |
| ED visits in the quarter, North then South | 3; 4 | Use the member's latest region | 2; 5 |
| Member months by month | 5; 5; 6 | Count members instead of member months | 7 |

The first three breaks are exactly what the held fields do, so the kit shows in numbers why those mappings are held.

```
python modules/workshop/test_workshop.py
```

## Not built yet

- **Prove, the rest:** the care gap list's checks, the assumption ladder as switches, the requirements and source-to-target appendices, and the request to the owner of the SQL.
- **Design and Build:** design A sealed before the mockup is read; tile and layout rows; the dashboard in Studio and as Tableau and Power BI files through [bi-your-layer](../bi-your-layer/README.md)'s writers.
- The mockup is text an assistant read off a picture; the picture itself isn't in the sample.
- Lineage is proposed by the reader and approved by a person. A second, deterministic route from the SQL (sqlglot) isn't wired.
- Scoped decisions, assumptions with alternatives, returned workbooks and lessons (Habitat 345 sections 8, W9, W10).
