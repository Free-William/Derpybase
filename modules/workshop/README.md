# Report Workshop: requirements, source SQL and mockups to a clean semantic layer

**Status: first pass, 7 December 2026. All five stages run on two invented examples,** with 43 checks passing in a cloud container (browser included). Build draws the dashboard in the pack's own page; the [workshop-bi](../workshop-bi/README.md) adapter writes the proved tiles as Tableau and Power BI files, which **nobody has opened in the desktop tools yet.** Nothing here has been opened in Tableau or Power BI.

This is the running form of BEAST-Claude's Report Workshop profile (Habitat 345, spec 14.1 and 17), whose home is BEAST-Claude, and of the [starter](../../starters/report-workshop.md). It is 113 lines of CSV stacked on [Trace](../trace/README.md), which is stacked on [Paper Trail](../paper-trail/README.md). It has no code of its own.

What it adds is only what is special about reports:

- a target can be a **semantic field** or a **visual** (a mockup element);
- a mapping is clean only with approved, quoted evidence on **meaning, grain, unit, period anchor and filters** (one guard row in `rules.csv`);
- the report hold reasons (grain mismatch, period anchor mismatch, relationship not shown, missing filter, built on a held field);
- **datasets and columns** for the SQL's lineage, with the data catalog pack's kind and link names (`dataset`, `column`, `fed_by`, `column_of`), so one meaning has one name;
- **designs and tiles**: a design is drawn from the requirements or from the mockup, and a tile has a mark and a slot, draws a mapping and is proved by a check;
- the five **stages** and two **lanes** as rows.

![The Report Workshop page: the decision queue, a held mapping, the test kit, the dashboard and the appendices](../../docs/images/report-workshop.gif)

Full clip: [report-workshop.mp4](../../docs/videos/report-workshop.mp4).

## Handing it to an assistant

`paper_trail.py brief NAME --pack modules/workshop/pack --dir STORE` writes a plain file to hand to any assistant: the rules, the only shape an answer may take, what is already in the store, and the passages with their ids. There are four, and they stack like the packs: `read` (statements, from Paper Trail), `map` (targets, mappings and evidence, from Trace, with the report lines added here), `prove` (checks, from Trace) and `design` (designs and tiles, from here). Whatever comes back is taken with `--ai`, so it stays proposed until a person approves it. The briefs are rows in each pack's `briefs.csv`.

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

## A second example, read cold: Maple Fork

`samples/maple-fork/` is a school district's attendance dashboard: requirements, kickoff notes, source SQL, a five-field layer, a mockup and two small tables, all invented. The builder (Claude Fable) wrote only those inputs and worked the answers out by hand. A second model (Claude Sonnet), with no view of the build, was given the READMEs and the Sunny Hollow sample and wrote every row: statements, lineage, mappings, evidence, eight checks and both designs.

Its rows went through the door on the first build with nothing held. It found each mismatch that was planted (absences counted only when unexcused, a join on the student alone that counts a student who changed school at both, the district rate as an average of school rates) and one that wasn't (the month taken from the recorded date, which it raised as an open question because no document settles it). Its checks reached the builder's hand numbers independently: 66.7, 0, 50 and 50 percent by school and month, and 45.5 for the district. Two of seven mappings are clean and the dashboard draws two tiles of five.

What it tripped on is the useful part. It had to learn the row shapes from the first sample's CSVs, because the brief covered statements only; the format of an expected value was only in the prover's code; and nothing said a mapping takes one statement and one target. Those are now the `map`, `prove` and `design` briefs above. Still open from its log: a hold reason isn't checked against the evidence; and a refused clean doesn't say which property is missing. Same family as the builder, so this is a cold run, not a cross-family one.

## The test kit

Six check rows, run by Trace's prover against `samples/sunny-hollow/data/` (the tables from Habitat 345's worked example). Each gives the number BEAST-Claude's script gave on 27 November, and each catches its trap.

| Check | Expects | The break | The break gives |
|---|---|---|---|
| ED visits counted in the quarter | 7 | Join claims to eligibility on the member alone | 21 |
| ED visits by service month | July 3, August 2, September 2 | Take the month from the paid date | July 1, August 3, September 3, October 1 |
| Quarter rate per 1,000, pooled | 437.5 | Average the three monthly rates | 444.4 |
| Every ED claim is counted or listed | 8 | Drop a claim outside enrollment without listing it | 7 |
| ED visits in the quarter by region | North 3, South 4 | Use the member's latest region | North 2, South 5 |
| Member months by month | July 5, August 5, September 6 | Count members instead of member months | 7 |

The first three breaks are exactly what the held fields do, so the kit shows in numbers why those mappings are held.

## The dashboard that only draws what is proved

![The Sunny Hollow dashboard: two tiles drawn, three saying why they aren't](dashboard.png)

**Design.** An assistant drafts a design from the requirements alone: six tiles, each with a mark and a slot. A person approves and seals it. Only then can a design read off the mockup be written; one started early is held, and so is a tile added to the sealed design. Each difference between the two designs is an open question on a tile (is "Quarter total" a rate or a count?), not a silent choice. The mockup file itself was already read for the Map stage, so what the seal protects is the first design, not the designer's eyes.

**Build.** Whether a tile may be drawn is a computed field, not something anyone sets: its mapping must be clean and its check must have passed. A tile that may be drawn shows what its check gave, so the number on the page is the number that was proved. Any other tile says why. On Sunny Hollow that gives three tiles drawn and three held. The quarter tile shows the point: its check passed at 437.5, but the field built for it averages months, so it stays undrawn until the field is fixed. Whether a tile is drawn can't go stale, because it isn't stored; and once a check has run, its query, expected value and break can't be edited.

The dashboard is one row in `views.csv`, using a `tiles` view kind added to the row-app page for every pack.

```
python modules/workshop/test_workshop.py
```

## The same tiles as Tableau and Power BI files

That is a separate adapter, [workshop-bi](../workshop-bi/README.md), so this pack stays rows. It writes only the tiles this pack computes as certified, and nothing has been opened in the desktop tools yet.

## The appendices

Two documents, written from approved rows by `pack/docs.csv` with no code. **Source to target** lists, for each design, every tile with its requirement, the field built for it, each quoted line of evidence and its check. **Request to the owner** is written for each view that has held fields: on Sunny Hollow, one page for `v_ed_visits` that quotes the join on the member alone and the paid-date month, with 7 against 21 beside them. The statements appendix comes from Paper Trail.

## Not built yet

- **Prove, the rest:** the care gap list's checks and the assumption ladder as switches.
- **Build, the rest:** opening the files in Tableau and Power BI Desktop (a kit is ready for either box); sheets as bars and a filter tile as a real filter (today a sheet is the kernel's text table); number tiles with no breakdown; the same tiles in Studio.
- The monthly rate check gives 600, 400 and 333.3. The tile stays held until the source mapping is clean. The certified member-month line uses month on x and region as the series, with both columns in the tile's pipe-separated `by` field. Order the prove query by the x column to control the axis order.
- **Known gaps from the fresh review (7 December):** links aren't gated, so a tile's `draws` or `proved_by` link can still be added after its design is sealed; `found` matches inside a word, so a one-letter quote passes; a tile label containing ` | ` or `; ` is split wrongly.
- The mockup is text an assistant read off a picture; the picture itself isn't in the sample.
- Lineage is proposed by the reader and approved by a person. A second, deterministic route from the SQL (sqlglot) isn't wired.
- Scoped decisions, assumptions with alternatives, returned workbooks and lessons (Habitat 345 sections 8, W9, W10).
