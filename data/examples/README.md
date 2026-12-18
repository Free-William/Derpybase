# Real example data sets (not healthcare)

Most of our worked examples were healthcare. These three are real, public data sets on everyday topics,
picked from [TidyTuesday](https://github.com/rfordatascience/tidytuesday/tree/main/data). Each one is built
as a DERPYBase data set: tidy tables, a semantic layer, and its odd values held instead of guessed. Use them
to test hybrids, combo charts, flows and Studio in general on data shaped differently from claims.

Nothing here is invented. Where a value looks wrong (an age of 110, a booking with no guests, a squirrel tag
used twice), it is listed in `holds.csv` and its cell in the table is left blank. Nobody fixed it by guessing.

| Set | Rows | Shape | Good for | Licence |
|---|---|---|---|---|
| [grand-bend](grand-bend/) | 960 invented students, 3 schools, school year 2021-22 (Ed-Fi sample district) | Five facts on one student key (enrollment, attendance, six-week grades, programs, tests); school in two roles | Studio's school example: attendance by week, grade trends, failing share by subject; Ed-Fi compatibility | Apache 2.0 (Ed-Fi Alliance), synthetic; grade trends add seeded depth, said in the column name |
| [owid-co2](owid-co2/) | 28,098 country-years, 223 countries, 1900-2025 (Our World in Data) | Fact x country (regions from Gapminder, a second source) x year; raw fetched on build | Maps over time, per person against total, stacked area by fuel | CC BY 4.0 (OWID, Global Carbon Project; Gapminder for regions) |
| [mammal-tree](mammal-tree/) | 6,904 mammal species (Mammal Diversity Database) | One table whose levels make a tree (subclass > order > family > genus); raw fetched on build | Trees, sunbursts, treemaps; threatened share by order | CC BY 4.0 (American Society of Mammalogists) |
| [tree-of-life](tree-of-life/) | 13,849 families of all life, 3.4M species names (Open Tree of Life + Catalogue of Life) | One table: domain > kingdom > phylum > class > order > family, species counts, extinct, estimated living | Sunbursts, treemaps, icicles; how much of life is still unnamed | CC0 1.0 (Open Tree) + CC BY 4.0 (Catalogue of Life) |
| [oulad](oulad/) | 32,593 Open University registrations, 2013-2014 (real, anonymised) | Students on module runs, assessment results, weekly online activity; Grand Bend's paired real demo | Outcomes by deprivation and prior education; click curves that part by final result | CC BY 4.0 (The Open University; Kuzilek, Hlosta, Zdrahal 2017) |
| [cedar-valley](cedar-valley/) | 120,000 invented health plan members, 2024-2025 (1,500 committed) | Eligibility, claims, pharmacy, conditions, pop health member-years; made from spec rows | PMPM, ED and admissions per 1,000, readmissions, care gaps, adherence | Apache-2.0 (ours, invented) |
| [gearwell](gearwell/) | 8,259 invented robot members of a Medicaid plan, 2022-2026, about 5,000 a month (made on build) | 60 monthly drops of 22 feeds (CCLF, 834, 820, plan claims, risk report, ADT, MDS, providers, money) with 45 kinds of planted busters, an answer key and a metadata shelf | Loading to dashboards step by step; retro loads; HCC and other scores; Derpish healthcare, population health and BI packs | Apache-2.0 (ours, invented); metadata from public sources listed in `metadata/sources.csv` |
| [hotel-bookings](hotel-bookings/) | 119,390 bookings, two hotels in Portugal, 2015-07 to 2017-08 | Star: 1 fact, 6 dimensions, date used in two roles | Measures and BI parity, combo charts (ADR against cancellations), cohorts by lead time | CC BY 4.0, verified on the article |
| [erasmus-mobility](erasmus-mobility/) | 164,635 Erasmus+ youth mobilities, 2014-15 to 2019-20 | Fact plus organisations, projects; one country table in three roles; a country-to-country flow table | Sankey and alluvial flows, networks, relate() hybrids | CC BY 4.0 (European Commission default for its content), verified |
| [squirrel-census](squirrel-census/) | 3,023 sightings, Central Park, October 2018 | Fact plus a 339-hectare grid and 22 sessions | Holds on real dirty values, small multiples, every-row apps ([row app](../../apps/rowapp/examples/squirrel-census/)) | No restrictions on use (NYC Admin. Code 23-502(d)), verified; name the source and changes |

## Layout of a set

```
<set>/
  raw/<file>-fetched-<date>.csv.gz   the file as fetched, gzipped
  raw/MANIFEST.csv                   url, fetch date, sha256, rows, licence, publisher, citation
  build.py                           raw -> tables/ + holds.csv; checks the sha256; standard library only
  tables/*.csv                       tidy tables, one key per row
  semantic/dictionary.csv            every column: meaning, type, unit, allowed values, role, what a blank means, source field
  semantic/relationships.csv         joins, with cardinality and meaning (roles named)
  semantic/measures.csv              named measures over the tables
  semantic/hierarchies.csv           drill paths
  holds.csv                          values held, with a code and a reason
```

The two big fact tables (`fact_booking.csv`, 16 MB, and `fact_mobility.csv`, 23 MB) are not committed.
Run `python data/examples/<set>/build.py` to make them. The build is deterministic.

`python data/examples/check.py` rebuilds every set and checks it: raw sha256 against the manifest, dictionary
and tables agree both ways (types, allowed values), keys are unique, relationships have no orphans, measures
name only real fields, hierarchies exist, and every hold points at a real row whose cell is blank.
`check.py --self-test` breaks a copy five ways and confirms each break is caught.

## What each set holds

- **mammal-tree**: 2 holds (marked extinct, but IUCN still says Near threatened). IUCN categories given under an
  older name are kept, with that name in `iucn_assessed_as`.
- **owid-co2**: 1 hold (a country Gapminder doesn't list, so no region). The sources-add-up check found nothing.
- **grand-bend**: 26 holds, all in the published sample: 3 absences dated on a Sunday (HOLD-CALENDAR), 19 test dates
  from before the 2021-22 year (HOLD-RANGE), 4 results for students not in the district (HOLD-NO-STUDENT). Unlike
  the others it is invented data (Ed-Fi's), and its grade trends carry a labeled synthetic-depth column. Our own
  invented sets, and the busters planted in them, are described in [How we make synthetic data](../../docs/33-how-we-make-synthetic-data.md).

- **hotel-bookings**: 193 holds. 180 bookings with no adults, children or babies (HOLD-NO-GUESTS; kept in
  the table, since the booking happened, but flagged), 7 unknown codes, 4 blank child counts, 2 ADRs out of
  range (one negative, one 5,400 EUR). "Undefined" and "SC" meal codes mean the same thing, per the authors.
- **erasmus-mobility**: 200 ages outside 5 to 90 held. Nationality "-" becomes a blank. Four columns that
  never vary in this extract (field and level of education, participant profile, group leader) are dropped.
- **playlist**: built from our own rows (`modules/library/rows`), not a fetched file, so `raw/MANIFEST.csv` is
  empty. dim_creator (every creator we looked at, with the list they're on and why not), fact_track (21 tracks and
  kits, each with its credit line) and fact_observation (the sourced counts behind love and reach). One hold: Kevin
  MacLeod's track page gives no length. `questions.csv` holds eight questions for Savant; they were written by the
  thread that built the layer, so they are a seen set, not a blind one (Savant's fallback got 6 of 8 on 2026-12-07).
- **squirrel-census**: 14 holds. Five tags the census used on two different sightings (10 rows,
  HOLD-CONFLICT) and four ages written as "?" (HOLD-UNKNOWN-CODE).

## Invented sets made from rows

`python synth.py SETDIR` makes a set from `SETDIR/spec/*.csv`: count series with weekday and month shapes, growth and
labeled events; record draws with skewed amounts; staged flows with tilts; and planted bad values that become holds.
Use it when a chart needs a clean shape to show off. Its first set, an invented food bank, is saved on branch
`claude/maple-hollow-food-bank` for a later follow-up. Real sets stay the default wherever they show the chart well.

## Studio suite datasets

`python suite/export.py OUTDIR [--name examples]` turns sets into the Studio suite's dataset rows (`rows/datasets.csv`, `rows/fields.csv`)
and small tidy files (`data/<cut>.csv`), as `suite/cuts.csv` says. `suite/kinds.csv` maps dictionary roles to field
kinds, and `suite/families.csv` names the chart families each cut is best for. Every field carries its source field
a synthetic flag and how it rolls up (`agg`: an averaged cut is a mean, otherwise `suite/agg.csv` by unit, else sum). A field spec `table.field=Label~kind` overrides its kind (an ordinal period as `time`).

## More candidates

[tidytuesday-shortlist.csv](tidytuesday-shortlist.csv) lists 14 sets with what each suits, the idea-library
pairing (PR 88) and licence status. Next up: UN Votes and LEGO (licences to verify first). Formula 1 is on
hold (non-commercial licence). Politically charged sets are welcome when they pass the Mister Rogers test (playbook U10).

**Room to explore (checked).** A cut that carries exactly the fields its featured chart needs leaves people nothing to swap, filter or slice. `suite/rules.csv` sets the floor (3 spare fields beyond the widest view in `best_for`, using the `slots` column of `families.csv`; at least 2 dimensions and 2 measures besides the Records count). `export.py` stops on any cut below it, and `check.py` (no arguments, or `--suite`) runs that export. The export also writes `rows/holds-<name>.csv` (held rows with code and reason) `rows/drill-<name>.csv` (drill paths from each set's hierarchies), and the semantic model rows Studio takes in through the gate: `terms` (business name, role, entity, grain, additivity, origin, meaning, lineage), `notes` (how to use, caveats, what breaks, what a blank or a value means; auto from the dictionary and holds plus hand-written `semantic/notes.csv`), `edges` (relationships among the tables a cut draws on, with the columns each brings) and `measures` (named measures with `per`/`scale` for ratios). `--from SET=DIR` reads a set's tables from elsewhere, such as the 120,000-member Cedar Valley run in project files.
