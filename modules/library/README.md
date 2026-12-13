# Dataset library

A library of outside datasets where the library keeps **where each dataset lives, never the data**. Every dataset is
one row: its address, licence, credit, the place it describes, who found it, its status and, once fetched, the sha256
of what came back. Other rows say how to read it, what kind of key each column holds, how a name in your data links to
a taxonomy, and which views a kind of key brings. `library.py` only interprets those rows.

The first example is a natural one: a species list linked to a proper taxonomy, then drawn as the tree it belongs to.

![The 21 Portal rodents as a tree, a radial tree and a sunburst sized by captures, then all 6,791 living mammals with theirs lit, the held deer mouse decided, and the platypus found by name](../../docs/images/library-tree.gif)

## What it does

- **Points, doesn't keep.** `rows/datasets.csv` holds the address. `library.py fetch` downloads into `.cache/`
  (git-ignored), checks the sha256 on the row, and says so if the source has changed since it was pinned. Licences
  decide how close a dataset gets (`rows/licences.csv`): `derive` (fetch it, keep derived rows, credit on every page),
  `point` (keep the pointer, never fetch or show it) or `refuse`.
- **Finds keys.** `library.py detect` checks each column against `rows/key_kinds.csv`. A column of `Genus species`
  names raises the signal `taxon`, which is what lets the library reach for a taxonomy and what Studio's adaptive
  workspace listens to.
- **AIs add datasets on the fly.** `library.py propose spec.json` takes a row from an AI or a person and runs the
  gates: fields, https, licence, topic (the sets Will ruled out), place, status, recipe, column kinds, duplicates, then
  a real fetch and a header check. A row that passes lands as `proposed`, never `approved`; a person approves it. A
  refused row leaves nothing behind but its line in `rows/proposals.csv`.
- **Links by rule.** `rows/link_rules.csv`, in order: L1 the same accepted name and the taxonomy's range covers the
  place your data comes from (linked); L2 an older name the taxonomy files under another species (proposed); L3 the
  name matches but the range doesn't cover your place, so a split may have moved your animals to a sister species
  (held, with the sisters that are recorded there and named in the notes); L4 no match (held).
- **Draws the tree four ways** from lineage rows: tree, radial tree, icicle and sunburst, for your species alone or
  for all mammals with yours lit. Press to fold or zoom, find any mammal by name, size by species or by captures, walk
  it with the arrow keys. Soft sound you can mute, and no motion under reduced motion.

## The worked example

| Row | Dataset | Licence | Use |
|---|---|---|---|
| `mdd` | [Mammal Diversity Database](https://www.mammaldiversity.org/), American Society of Mammalogists | CC BY 4.0 | The taxonomy: every living mammal with its rank path, older names, range by state and notes |
| `portal-species` | [Portal Project](https://github.com/weecology/PortalData) species, via TidyTuesday 2023-05-02 | CC0 | "Your data": 21 rodent species trapped near Portal, Arizona |
| `portal-surveys` | Portal Project captures, same source | CC0 | 28,364 captures, counted per species to size the tree |
| `gbif-match` | [GBIF name match on the Catalogue of Life](https://techdocs.gbif.org/en/openapi/) | CC BY 4.0 | A live, per-name pointer for anything that isn't a mammal |
| `frogid` | FrogID frog calls (Australian Museum), via TidyTuesday 2025-09-02 | CC BY-NC 4.0 | Proposed by an AI; kept as a pointer only, because the licence is non-commercial |

20 of the 21 Portal names link by L1. The 21st is a real finding: the Portal data says *Peromyscus maniculatus*, but
the MDD's range for that species no longer includes Arizona. Its notes say it "previously included P. gambelii, P.
labecula, and P. sonoriensis", and *P. sonoriensis* and *P. gambelii* are both recorded in Arizona. So the link is
held, the page shows both candidates with their ranges, and a person decides. The decision is a row with its time, it
moves the leaf in every view, and Undo puts it back.

An AI also proposed IUCN's *Plants in danger* (TidyTuesday 2020-08-18). It was refused at the licence gate, because the
Red List's terms don't allow redistribution, and that refusal is the first line of the ledger after FrogID's.

## When each country crossed the line (Gapminder's Fast Track)

![Region lanes filling with a dot per country as the years sweep past, the share of the world's people living past the line climbing above them, then each region's spread of incomes as bands](../../docs/images/library-world.gif)

Seven of Gapminder's Fast Track indicators and its country table are library rows (`gm-*`); `rows/collections.csv`
says which plays which role. Rather than redraw Gapminder's own famous chart, `world.html` asks two questions of the
same rows:

- **When each crossed.** `rows/milestones.csv` holds lines worth crossing (life expectancy reaches 60, fewer than 1
  child in 20 dies before five, families under 2.5 children, half the people online, average income past $10,000),
  each a measure, `>=` or `<=`, a threshold and a `forgive` number of years. A country gets a dot in its region's lane
  at the first year from which it stays across. A fall back of up to `forgive` years (a pandemic year) is a dip and
  keeps the year; a longer one (a war, an epidemic) moves it, and the dot gets a dashed edge. Above the lanes, the
  share of the world's people living past the line, weighted by each year's population. Press play and the dots leave
  the "not there yet" pile for their lanes, each with a soft note.
- **How far apart.** For any measure, each region's countries as bands (the middle half, the middle 80%), the region
  median, the world median for reference, and any followed country's own line. Hover reads one year across every
  region.

Follow a country in either view and a card lists the year it crossed every milestone. `rows/presets.csv` holds six
starting views. Only observed years are drawn (to 2025), never the source's projections. `world.py` checks the
milestone and preset rows (known-bad rows in `test_library.py`), fetches each dataset through the library (sha256
pinned on its row) and writes `world.html`. The credit is worded as Gapminder asks: *Based on free material from
GAPMINDER.ORG, CC-BY LICENSE*.

## The people who make the art

**The playlist and sample kits** (`rows/tracks.csv`) are built only from featured creators: 13 songs (Kevin MacLeod,
Ketsa, Josh Woodward, HoliznaCC0, Komiku), two Bach chorales from the music21 corpus, and six drum kits for Groovy
(Karoryfer Samples' CC0 kits and the DrumGizmo team's CC BY kits). Each row carries the exact credit line and the page
it lives on; no audio is stored. `creators.gate_track` refuses a track whose creator isn't featured, whose licence we
can't use or differs from the creator row, or whose page isn't https (or a library `dataset:`). The same rows are a
prebuilt data set, `data/examples/playlist` (tables, semantic layer, holds), that Studio and Savant read like the other
examples.

For music, art and games, the library ranks sources by the people behind them, and in two passes:

- **Loved and shared**: what people demonstrably love and pass around, by counted signals (`rows/signals.csv`: itch.io
  ratings and comments, Free Music Archive favourites, downloads and plays, plays inside videos people made). Each count
  is a row in `rows/observations.csv` with the page it came from and the date.
- **Lift-up**: creators with less reach (under `lift_reach_max` in `rows/settings.csv`, or unmeasured for a solo
  creator) whom the people who find them love (at least `lift_love_min`). `loved_reach_min` equals `lift_reach_max`,
  so nobody falls between the two passes.
- **Welcome, love not counted yet**: creators who said yes but whose love we haven't found a count for (two sample
  library makers so far). They are featured and credited; an observation row moves them up.

The general rule is three rows in `rows/creator_rules.csv`: include anyone who has already put themselves out there in
a way that fits (C1); leave out anyone who fails the Mister Rogers test, demeaning or dehumanising people (C2, using
the lens ids of `modules/good-humans`: political advocacy that demeans nobody is fine, demonising immigrants is not);
and leave out, until asked, anyone who reserved their rights, said no to AI, or spoke up with concerns about AI (C3). So a creator (`rows/creators.csv`)
is featured only when they welcome it, in their own words or through the open licence they chose, haven't said no to
AI projects, have a clear neighbour check (`rows/neighbour_checks.csv`: what was searched, what was found, sources; a
fail must name the lens and cite the page), and a person approved the row. A creator who spoke up about AI without saying
no (`ai_ok` concerned, as Kenney did for artists' rights in 2024) waits too: Will wants to be sure we're welcome, and
asking people directly comes later. Everyone else is listed with the reason and how to ask. The first run found two of those:
TheFatRat's AI rights statement reserves "linking to or ingesting" the works without written permission, and
Abstraction's CC0 music loops "do not endorse" AI/ML projects, so both wait until someone asks them. The cards on the
library page credit each featured creator with their name, a thumbnail (their own published art, or a monogram where
there's none we may use, as with Kenney's logo), links, a support link where they have one, and the credit line they
ask for. `library.py propose` takes `{"creator": {...}, "observations": [...]}` for an AI-found creator: it lands as
proposed, or is refused with a ledger line.

## Music for Groovy

`m21-bach` (410 Bach chorales as MusicXML: 408 compressed `.mxl` plus `bwv67.4.xml` and `bwv69.6.xml`, which the
wheel ships uncompressed) and `m21-ryans` (Ryan's Mammoth Collection, 1883, 1,059 fiddle
tunes in ABC) point into the music21 wheel on PyPI. `music.py` reads only each piece's header and writes
`rows/pieces.csv` (dataset, path inside the archive, title, key, metre, voices, bars, format), so a player can list and
pick without downloading everything. `music.py extract OUT` writes each piece as
its own small file plus `OUT/index.csv` (2.7 MB for all 1,469), so a site build can host a picker; only datasets whose
licence allows copies, and the folder is never committed. Groovy's "Open a score" (draft PR 150) opened all 410
chorales and passed its rules: 103,308 notes over 7,699 bars. TheSession.org's tunes were proposed and **refused**: its licence forbids any
processing with large language models.

## Run it

```
python3 modules/library/library.py check            # every gate over every row
python3 modules/library/library.py build            # fetch (or reuse .cache/), link, write page.html
python3 modules/library/world.py                    # world.html from the Gapminder rows
python3 modules/library/music.py                    # rows/pieces.csv from the music21 corpus
python3 modules/library/creators.py                 # the loved and lift-up passes, and who to ask first
python3 modules/library/library.py link portal-species mdd
python3 modules/library/library.py propose modules/library/proposals/frogid.json
python3 modules/library/test_library.py             # 51 tests; known-bad rows for every gate
python3 modules/library/mutate.py                   # 33 deliberate breaks, all must be caught
node modules/library/test_page.js                   # 47 browser checks (Playwright + Chrome)
node modules/library/test_world.js                  # 33 browser checks on world.html
```

## Files

| File | One row is |
|---|---|
| `rows/datasets.csv` | an outside dataset: address, licence, credit, place, found by, status, sha256 |
| `rows/columns.csv` | a column and its kind of key (`taxon_name`, `rank` with its level, `range`, `code`...) |
| `rows/recipes.csv` | one step of reading it: `fetch`, `csv`, `replace`, `blank`, `count`, `per-name` |
| `rows/licences.csv` | a licence and how close it lets a dataset get |
| `rows/refuse.csv` | a topic the library won't take, with Will's reason |
| `rows/key_kinds.csv` | a kind of key, the pattern that detects it, and the signal it raises |
| `rows/link_rules.csv` | one linking test, in order, with the status it gives |
| `rows/views.csv` | a view a signal brings |
| `rows/places.csv`, `rows/settings.csv` | places a dataset can describe; the rank colour follows |
| `rows/proposals.csv` | the ledger of every proposal, passed or refused |
| `rows/collections.csv`, `rows/milestones.csv`, `rows/presets.csv` | which datasets play which role in a view; a line worth crossing (measure, op, threshold, forgive years); a starting view |
| `rows/taxonomies.csv`, `rows/catalog.csv` | every multi-rank taxonomy tree wired on `page.html` (`mammals`, `colleges`, `museums`); each dataset's audience (`schools`, `nonprofits`, `civic`, `world`, `science`, `art`), grain, primary key and newcomer pitfall for the Join-Spine Matchmaker |
| `rows/creator_rules.csv`, `rows/neighbour_checks.csv` | the general include/exclude rule in words; one quick controversy check per creator |
| `rows/creators.csv`, `rows/signals.csv`, `rows/observations.csv` | a creator behind artistic work (credit, thumbnail, links, support, welcome and AI stance with evidence); a love or reach signal; one counted value with its source and date |
| `rows/pieces.csv` | one piece of music inside a library archive, with its header facts |
| `proposals/*.json` | the specs the AI proposed with |

## Schools, nonprofits and the Join-Spine Matchmaker

Beyond the mammal and Gapminder worked examples, the library ships **37 verified non-healthcare datasets** (`2.47x` the baseline catalog), prioritizing **Schools & Education** (NCES public school districts, IPEDS college tuition & enrollment, Federal Pell Grants, Federal Student Loans, HBCU enrollment, Opportunity Insights college mobility, ONS English towns, UNESCO teacher ratios, OWID/Gapminder education index) and **Nonprofits, Libraries & Civic Operations** (IRS Exempt Organizations Business Master File, IRS Form 1023-EZ approvals, Urban Institute public spending on kids & libraries, Mapping Museums, Grants.gov opportunities, Science Foundation Ireland grants, US DOL county childcare prices, Microsoft/FCC county & ZIP broadband usage, Shelter Lifesaving, and Transparency International CPI).

- **Three live multi-rank taxonomy trees** (`rows/taxonomies.csv`): switch on `page.html` between **Mammals (`mdd`)**, **US Colleges & Community Colleges (`college-tuition` linked with `college-admissions` and sized by `pell-grants`)**, and **Civic & Nonprofit Museums (`uk-museums`)**.
- **Join-Spine Matchmaker** (`library.py` `matchmaker`): connects school, nonprofit and civic tables across shared keys (`ein`, `nces_id`, `fips`, `zip5`, `state_us`, `iso3`, `geo`, `year`), surfacing newcomer pitfalls (`rows/catalog.csv`) and one-click DuckDB/SQL joins over the live HTTPS URLs.

## Not done yet

- The GBIF live match is a row and a recipe step, not run: this cloud session's network refuses api.gbif.org (the
  endpoint itself answers; checked by a fetch from outside). It's the route for frogs, plants and bugs.
- Studio: the source card and the tree tools on the strip go through the adaptive workspace's `ADAPT.source.add`,
  which is on draft PR 147, not master.
