# Data written as code

**The architecture walk** ([`walk/`](walk/README.md), 2026-12-20) goes further: it sorts every line of code, kernel
upward, into rows, Mad Libs card or host code, names the Derpish words still missing, and checks itself by
converting sampled functions into Derpish and running both.

Our human's mantra is data first, code last (U6): rules, behaviour and config are rows, and code is only for what rows truly can't do. This folder finds the places where that slipped, and keeps the measurements.

```
python tools/data-in-code/survey.py --summary > findings.csv
```

`survey.py` reads every hand-written Python and JavaScript file outside the kernel, including the `<script>` blocks in HTML pages. Tests, built pages and frozen evidence are skipped, as `tools/dup-scan` lists them. It reports three kinds of finding, using the thresholds in `rules.csv` and the shapes in `shapes.csv`:

- **Pure data.** A literal table, map or list that holds only plain values, such as a roster, a dictionary or a type map. Each one says which row form it would take.
- **Mixed.** A literal that mixes data with functions, such as a chart entry that carries both a recipe and a `render()`.
- **SQL in code.** An SQL statement of three lines or more inside a string.

JavaScript is parsed with acorn. When acorn isn't installed, the JavaScript half is skipped and the summary says so.

## What moved on 2026-12-13 (branch `claude/data-in-code`)

Every move kept its outputs byte-identical, or for the rosters, identical row for row. The suites passed and the mutants still apply. The numbers are in `findings/measurements.csv`.

| What | Before | After |
|---|---|---|
| The Campaign Studio store: party, sheet, sessions, problems, links and the field dictionary (`semantic-layer/campaign/rows/`) | 236 lines of Python literals | 19 typed CSVs |
| Switchboard genesis: homes, personas, residents, members and boxes (`modules/switchboard/genesis/`) | 107 lines | 6 CSVs |
| Switchboard work actions (`pack/actions.csv`) | 7 lambdas | 16 rows in the row apps' expression language |
| The pipeline dictionary, "the dictionary is data too (C3)" (`semantic-layer/ux/rows/pipeline/`) | a Python dict | `terms.csv`, whose closed domains point at `status_domains.csv` instead of copying it |
| Type translations: SQL, CSVW, OSI, dlt, Power BI, Tableau, the store (`semantic-layer/rowkit/typemaps.csv`) | 22 dicts in 12 files | 1 crosswalk; the kernel's 5 maps stay in the kernel, and a test keeps them equal to the rows |
| Database catalog queries (`modules/bi-blend/sql/`) | 2 dialects with 2 assembly paths in code | `.sql` files named by `queries.csv` and 1 assembler; DuckDB added from 3 files and 3 rows |

All the typed rows folders are read by one small reader, `semantic-layer/rowkit/rowkit.py`. Each folder's `columns.csv` declares the type of every column, and the types themselves are rows (`types.csv`). A bad cell stops the load and names its file, line and column.

## What the rows showed that the code hid

- **Lossy round trips.** `semantic-layer/rowkit/typecheck.py` composes the type maps. It found four open losses, which are recorded in `typemap_losses.csv`:
  - a datetime brought into the store leaves it as a string;
  - so does a boolean;
  - a date written to Power BI reads back as a datetime;
  - bi-your-layer embeds a `dateTime` column as `type date`, which drops the time of day, where the round trip writes `type datetime`.

  Any new loss fails CI (`rowkit.yml`).
- **A test gap.** A row mutant on `actions.csv` survived, because no test covered a check that disagrees. That test exists now.
- **Mutants that had gone stale.** One ossie mutant was already stale on master. The data-io decimal mutant now mutates its row in the crosswalk.
- **Three planners with three vocabularies.** The hybrids, Flows and Studio planners each keep their own word list. Between them that's 318 phrases, 46 of which appear in more than one list, and 3 that conflict: "plans" means the payer in one list and the plan in another, and "clinic" means the practice in one and the provider in another. The extraction is in `findings/planner-vocabularies.csv`, for the plain-English language work.
- **A SQLite quirk, now visible.** SQLite lets a non-INTEGER primary key hold NULL, and the catalog reports this faithfully. DuckDB and Postgres don't allow it.

## What stays code, and why

- **Mixed findings (4,966 lines).** Most of these are the hybrids gallery's `render()` functions and other chart code with its settings inline. Their data part is about 18% of each entry. It moves when chart geometry becomes rows (PR 297), so the metadata and the drawing travel together. The decision is saved as `fork:dic-hybrids`.
- **SQL as SQL.** Splitting SQL into clause rows was sketched and kept as data, not taken: it breaks up a declarative language that people already read, and no check gets better. Instead, the rows name which query runs on which dialect, and every dialect's query answers the same columns.
- **Connection code.** A DuckDB adapter is 20 lines of code, because opening a database is something rows can't do.

## Next candidates (pure data still in code)

From `findings/survey-after.csv`, largest first:

- the dossier and data-catalog sample makers (about 160 lines of invented sample rows);
- Studio `app.html`'s planner synonyms, which should join the shared vocabulary;
- the Flows `WORDS` and journeys `triage.js` zones;
- `team/project/build_project.py`;
- the ossie bridge's remaining maps.

The decision forks are rows in `modules/forks` (`fork:dic-*`).
