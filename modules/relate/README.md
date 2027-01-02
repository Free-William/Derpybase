# Relate: relationships do the work

Rows made one thing easy: every value, rule and setting can be read on its own. This module puts the next step to
work: the **relationships** between them. Two columns in different feeds that hold the same values are one thing; a
code that always comes with another code is a crosswalk; a value that decides another is a rule nobody wrote down; a
date that is never after another is a gate check. Each of those can be found in the data, and each one, once found,
cleans, fills, links, documents or checks something else.

Everything found here is a **proposal**: a row with origin `inferred` (or `inherited`) and approval `proposed`, naming
the records it rests on. Nothing in the data is changed, filled or dropped. A person or a named policy decides, through
the kernel's gate (`gate.py`).

## The relationships, as rows

[`rows/relations.csv`](rows/relations.csv) lists each kind, what it reads and what it proposes:

| Relationship | Between | What it proposes |
|---|---|---|
| `same_as` | metadata and metadata, through values | a link: column A is column B (under a normalizer); and the values of A missing from the roster B |
| `crosswalk` | values, through a key link | a value map (F means 2), a transform (1939-12-21 is 19391221), and the records that break it |
| `fill` | values, through a link | the value a linked feed already has for a blank |
| `joined` | a code on a record and a property of the thing it points at | the rare record whose code almost never comes with that property |
| `depends` | values within a feed | X decides Y; conflicts held, a single dated change kept as succession |
| `unique` | metadata and values | this column names one record; repeats are resends or versions |
| `order` | two dates in a record | a gate check row (never after, or the same day) and its exceptions |
| `alias` | values within a column | the rare spelling that means the common one |
| `drift` | a column and its own history | a drop whose shape or size breaks from it; a column that arrives midstream |
| `echo` | a value and its column's name | a header row inside the values |
| `twin` | two keys | one entity under two ids |
| `inherit` | documentation and links | a meaning for every undocumented column linked to a documented one |

The thresholds are rows ([`rows/settings.csv`](rows/settings.csv)), each with why it is set where it is. So are the
normalizers that say when two spellings are one value ([`rows/normalizers.csv`](rows/normalizers.csv): SQL
expressions run by DuckDB and one character translation), the date formats ([`rows/date-shapes.csv`](rows/date-shapes.csv))
and the dictionary terms the gate needs ([`rows/terms.csv`](rows/terms.csv)). `relate.py` only interprets them.

**Never code alone.** What each relationship counts is also written as SQL over one tall table of cells, in
[`rows/checks.csv`](rows/checks.csv). `twin.py` runs those rows and compares them with the engine's counts; the test
fails on any difference, and on planted wrong counts, missing holds, a made-up alias and an extra hold. It covers five
of the twelve relations and reads the same parsed dates, so it is a check on counts, not a second engine; the second
engine is `engine.py`, which re-derives four relations from the data alone and is compared field by field.

## Run it

```
python data/examples/gearwell/fetch_metadata.py --out /tmp/meta
python data/examples/gearwell/build.py --meta /tmp/meta --out /tmp/gw          # the 400-member sample, about 3 minutes
python modules/relate/relate.py run --staging /tmp/gw/staging --out /tmp/relate \
    --described modules/relate/examples/gearwell-described.csv                   # about 85 seconds
python modules/relate/twin.py --staging /tmp/gw/staging --out /tmp/relate       # 1,736 counts, 0 disagree
python modules/relate/score.py --staging /tmp/gw/staging --answer /tmp/gw/answer_key --out /tmp/relate
python modules/relate/decide.py --out /tmp/relate                              # 4,593 proposals -> 595 decisions, 27 domains
python modules/relate/score.py --staging /tmp/gw/staging --answer /tmp/gw/answer_key --out /tmp/relate   # again, for score-decisions.csv
python -m pytest modules/relate/test_relate.py -q                               # 28 tests on an invented delivery
```

The run writes `proposals.csv` (every proposal, with up to 25 evidence records as `file:line`), `links.csv` (every
link found, date domains included), `checks-proposed.csv` (the order and key rules in the shape the Gearwell load's
gate already reads, level `note` until a person promotes one), `receipts.csv` and `summary.csv`.

## What it found on Gearwell

Gearwell's planted busters are the answer key. `relate.py` never reads it; `score.py` reads it after the run. A
proposal *touches* a buster when a record it rests on carries the buster's key (or an id the answer key says is the
same thing) in the buster's feed family. That match is loose: a member with a planted late death report has many
records, so `score.py` also prints the **share by chance**: how often a proposal resting on the same number of records,
picked at random from the same feeds (each record in its own feed; a whole file for drift), would touch a buster.
Compare the two, not the first alone. Full rows: [`rows/results.csv`](rows/results.csv).

The chance column was redone after a cross-family review (Antigravity): it used to compare a proposal resting
on many records with the chance for one record, and ignore the second feed, which flattered everything. Some kinds
that looked strong no longer beat chance, and the table says so.

| Relationship | Proposals | Touch a buster | By chance | What it was built to see |
|---|---|---|---|---|
| unique, version | 554 | 100% | 29% | B44 Part D reversal then refill: 362 of 362 |
| order, hold | 259 | 100% | 44% | B25 through before from: 33 of 37 |
| twin | 9 | 100% | 22% | B11 member id changed: 9 of 9 (roster keys only; 22 proposals before, see below) |
| drift, hold | 8 | 75% | 2% | B40 a month in cents, B20 a timestamp format switch, B19 lost zeros |
| joined, hold | 174 | 54% | 25% | B35 sex differs between feeds; B50-B54 not at this scale |
| fill | 141 | 35% | 11% | blanks another feed already knows |
| depends, hold | 32 | 91% | 70% | conflicts within a feed |
| depends, succession | 13 | 69% | 59% | B28 change of ownership: 3 of 3 (found, but at about chance) |
| crosswalk, hold | 108 | 39% | 30% | B35; 67 of the 108 are real Medicare versus Medicaid differences |
| alias | 760 | 83% | 80% | B17 diagnosis spellings 1,077 of 1,346; B19 65 of 86 (found, but no better than chance) |
| same_as, not found | 133 | 36% | 63% | B30 5 of 5, B41 1 of 1 (each rests on many records, so chance is high) |
| unique, resend | 1,630 | 100% | 92% | says nothing: nearly every claim touches some buster |
| echo, drift (column added) | 2 | 100% | 3-6% | B43 header row, B21 column added |

Busters touched: 25 of 54 kinds. The ones not touched are mostly stays and episodes (interim bills, transfers,
observation stays, readmissions), which need the domain's rules rather than a relationship, and the reality
contradictions B50-B54, which `joined` is meant to learn but which are too rare to learn a pattern from at 400 members.

Against the load's hand-written gate checks ([`rows/vs-gate.csv`](rows/vs-gate.csv)): 8 of 19 are proposed by a
relationship, often more widely (the cents check watched one column; drift watches all of them), 5 partly, and 6 not
at all (signs, check digits, business flags, blanks across columns). On top of those it proposes 67 date rules and 6
key rules nobody wrote.

**Documentation travels.** Eleven documented columns ([`examples/gearwell-described.csv`](examples/gearwell-described.csv),
invented) became 36 proposed meanings and 12 "see also" notes in other feeds. Only a roster key's meaning travels
far (every NPI names a clinician); a role ("the member's assigned primary care clinician") goes one link and is
offered as "see also", because a first version told billing NPIs they were primary care clinicians.

## What went wrong on the way (kept as data)

- A first run took over ten minutes: a generator called the normalizer once per value. Fixed; now about 85 seconds.
- `first5` (a ZIP+4 holds its ZIP) made 787 aliases of unrelated check numbers. Lossy normalizers may now link
  columns but never say two values are one (`use_for` in the normalizer rows).
- Sequence columns (line numbers, chart sample positions 1..n) linked claims to chart reviews, so learned
  contradictions joined claims to the wrong thing (9,576 holds). Counters are no longer linked, rosters are told
  apart from other key columns, and an exception must be surprising against everyone (`joined_surprise`): 174 holds.
- Groups seen once agree with any rule, so a dependency or map now counts only groups seen at least twice.
- A date rule learned on lines whose two dates are almost always equal pointed the wrong way ("through is never after
  from"). Equality is now its own rule.
- Twins were looked for among any key. On a blind delivery (Codex, new seed, 277 members) that gave 566 twin proposals
  at about chance: claim ids repeat across versions and their dates matched. Twins are now looked for only among roster
  keys (an id a roster names drop after drop), and every cut-off they use is a setting: 9 proposals on the sample, all
  touching B11.
- The SQL twin was driven by the proposals: deleting every order hold, or adding a made-up alias with a right count,
  passed it; depends allowed the engine extra holds; and Python's strip() and SQLite's trim() disagreed on tabs. Now
  the holds themselves are counted, each alias's rule is checked in SQL, depends is exact for holds and successions,
  and blank means the same characters everywhere (a test reads every SQL row for it).

## Decisions: a rule and its cases, answered once

4,593 proposals are not 4,593 questions. The 259 records held under the order checks are held *because of* those
checks; a value missing from a roster is missing only if the link to that roster is right. That is one more
relationship, between the proposals themselves, and it is rows too:

- [`rows/decisions.csv`](rows/decisions.csv) says, per relation, which actions are the rule (a link, a map, a check, a
  dependency, a key) and which are its cases (holds, values not found, resends, fills), the sentence a person reads for
  each, and whether the cases read values through a link between two feeds.
- [`rows/decide.csv`](rows/decide.csv) is the grouping, as ordered SQL steps: one decision per relation and column pair,
  its ask built from the rule's own words, the link decisions it waits on (`after`), and **link domains**: links chain
  (A is B, B is C) under one normalizer into one domain, so every NPI column or every diagnosis column is one answer.
  `decide.py` only loads the rows into DuckDB and runs the steps; a test checks the grouping against a plain Python
  version of it.
- [`rows/standing.csv`](rows/standing.csv) is the kernel view of where each proposal stands: its own answer if a
  person opened the group and answered it one by one, else its decision's, else its domain's. The nearest answer wins.
  `gate.stage_decisions` stages decisions as `relate-decision:<id>` and domains as `relate-domain:<id>`, so one
  `approve()` or `reject()` answers a whole group.

Every decision offers three answers: **accept** (the rule and its cases), **reject** (both: the cases exist only because
of the rule) and **one by one**.

On Gearwell: 4,593 proposals become 595 decisions, and the 353 links among them chain into 27 domains, so a person
answers at most **269** questions (27 domains + 242 other decisions), and approving the 17 order checks with
exceptions settles 276 proposals in 17 answers. The whole set stages through the kernel's gate in 2 seconds (about
61,000 rows, none held). Against the answer key (`score-decisions.csv`), 80% of the cases sit in decisions whose cases are
alike (all touch a planted problem, or none do), so answering the group whole is safe; the 20 mixed decisions are
mostly `joined` holds and trim aliases, where "one by one" is the right answer. Coarser and finer groupings were tried
and kept as a fork (`relate-decision-grain`): grouping by month as well gives 93% alike but 1,027 groups; by relation
and feed 87% but one answer would cover unrelated rules.

A domain can also be the place a wrong link shows: S007 chains three different claim-number columns together, and the
person sees all seven columns at once instead of 18 separate links.

## The SQL engine: the same relationships at 5 million rows

`relate.py` holds every record in Python memory. On the full Gearwell set (8,182 members, 5,028,746 rows, 1,305 files)
it reached 12.8 GB of a 15 GB machine and had finished nothing after 23 minutes, so it was stopped.

`engine.py` loads each feed once into its own DuckDB table on disk and runs the relationships as the SQL steps in
[`rows/engine.csv`](rows/engine.csv). A step with an `over` query runs once per row of it (each column, each link,
each pair of dates), and that row's fields fill the step's placeholders. The settings are `$parameters`. The only
Python is the loader (Python's own CSV reader, so a file reads exactly as `relate.py` reads it) and the step runner.
`shape()` and `as_day()` are SQL macros that [`db.py`](db.py) builds from rows: the shape normalizer's character map and
`rows/date-shapes.csv`. Every SQL row in the module (normalizers, checks, decisions, engine steps) runs on DuckDB, the
host engine; only `rows/standing.csv` runs on the kernel's own store.

Ported so far: the profile, `same_as` (links and values not found), `unique` and `order`. On the 400-member sample it
proposes exactly what `relate.py` does for those relations (3,002 of 3,002 proposals, compared field by field), and two
tests hold that on the invented delivery and catch a bent count (`engine.py compare` does the same for any run).

```
python modules/relate/engine.py run --staging /tmp/gwfull/staging --out /tmp/relate-sql-full   # 10 minutes on DuckDB, disk not RAM
python modules/relate/decide.py --out /tmp/relate-sql-full
python modules/relate/score.py --staging /tmp/gwfull/staging --answer /tmp/gwfull/answer_key --out /tmp/relate-sql-full
```

Full set, those relations: 54,813 proposals in 10 minutes on DuckDB (35 on SQLite, same rows). Reading the files
takes 2.8 of the 10, counting shapes per column 1.9, `order` 2.5 and `unique` 1.5. DuckDB proposes 54,811 of SQLite's
54,813 exactly; the other two are surname links whose share rose from 0.925 to 0.975, because DuckDB's `upper()` folds
accented letters (Diodé, Ångström) and SQLite's folds only A to Z. They group into 483 decisions, and the 389 links
chain into 28 domains, so a person answers at most 122 questions. Against the answer key, 96.9% of the cases sit in
decisions whose cases are alike. Chance below is per proposal, over the records each one names (rerun on DuckDB
2026-12-28).

| Proposal | Count | Touch a planted problem | By chance |
|---|---|---|---|
| order hold | 5,294 | 85.5% | 55.4% |
| same_as not found | 1,054 | 64.2% | 71.3% (below chance: at this size, values missing from a roster are not a sign of a planted problem) |
| unique version | 10,870 | 100% | 26.8% |
| unique resend | 37,124 | 100% | 97.5% (at this size nearly every record touches some problem, so this says nothing) |

Recall holds at scale: B03 4,341 of 4,341, B30 79 of 79, B44 7,560 of 7,560, B41 1 of 1, B25 715 of 753 (95%, was 89% on
the sample), B11 156 of 174. Still Python-only: crosswalk, fill, joined, depends, alias, drift, echo, twin, inherit.

## Limits

- `relate.py` keeps everything in Python memory: fine for the sample, not for the full set. `engine.py` runs four of the
  twelve relations as SQL rows at full size; the other eight still need porting.
- Thresholds were tuned on this one sample with the answer key closed but the data open. A second delivery, blind, is
  the honest test.
- Decisions are not yet ranked: which of the 269 to ask first (by records touched, by what waits on them) is open.
  Mixed decisions are found here only with the answer key; spotting them without it is open too.
