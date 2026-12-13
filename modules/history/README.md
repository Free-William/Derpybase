# History: where ideas came from, and how fast they became work

**Why the speed is safe, first.** Everything here is data, so nearly any change can be rolled back: each pull request
is one revertable merge, unmerged work never reaches master, options not taken are saved as rows, logs are
append-only, and store rows supersede instead of overwrite. Checks that execute gate every merge, and review effort
goes to the running product rather than to line-by-line reading of code that is not the final product. That is what
lets the team move fast without it reading as fast slop ([below](#why-speed-is-safe)).

This module keeps the project's history as rows: an idea register of 356 dated records (each with a trigger, a
result, an evidence stage and sources, and 41 links between ideas, written by a reader outside the build work from
the team's records, 18 October to 12 December 2026), and every ask traced to the pull requests that answered it,
with what slowed it down and the rigor that ran. Each rule, discovery and change is described as what it is, with its
date, not by who it came from. One page draws it all (`views/history.html`).

## What's in it (all rows)

| rows | a row is |
|---|---|
| `log.csv` | one fact about a register record (`at, by, item, attr, value`), append-only. The reader's wording comes in under its proposer id, and every record starts **proposed** |
| `sources.csv` | where each kind of row comes from, who proposed it and its model family |
| `fields.csv` | the register's columns mapped to attrs, and which travel publicly (who-it-came-from columns and team-folder links don't) |
| `names.csv` | names of people, models and credited characters: a public value naming one is withheld for a neutral rewrite |
| `screen.csv` | the public-safety screen: text that matches holds the whole record in the team's private copy. Names our human keeps private are written as hex |
| `states.csv` | proposed, checked, disputed, approved, held: what each means and how it's reached |
| `guide.csv` | the reader's own caveats, verbatim ("these are not authorship percentages", "a date means documented by that point") |
| `families.csv`, `links.csv`, `refs.csv` | the reader's ranked idea families (13 public) with a next demonstration each, the 41 connections, and 88 outside references the team's notes cite |
| `asks.csv` | one row per project thread: when the ask that opened it arrived, and its title |
| `prs.csv` | every pull request (a GitHub snapshot from `history.py fetch`): opened, merged, branch, the thread it answers, and the tests and deliberate breaks its body cites |
| `visits.csv`, `rules.csv` | "Who came twice in May?": five guests' visits and the four honest rules that give 2, 4, 2 and 3 |
| `recover.csv` | each safety net that makes a change reversible, and which rows count it |
| `checks.csv` | H1 to H8, below |

`history.py` only reads the spreadsheet, screens, checks and draws. The views (`ideas.csv`, `action.csv`,
`origins.csv`, `HISTORY.md`, `history.html`) are generated: change the rows, not them.

## Why speed is safe

Everything is data, so nearly any change can be rolled back, and review effort goes to the running product and to
checks that execute rather than to line-by-line code reading. `rows/recover.csv` lists each safety net (one revertable
merge per pull request, unmerged work kept off master, saved fork options, append-only logs guarded by CI, store rows
that supersede instead of overwrite, the kernel's kill-tested durability, CI gates) and the build counts each from the
rows it names. On 2026-12-12: 181 merged pull requests and no revert pull requests.

## Idea to action, with rigor beside the speed

Each ask is traced from the moment it arrived to its first pull request and every merge, with how much was explored
(pull requests, decision forks from `modules/forks`) and the rigor its pull requests cite. A speed figure never
appears without that rigor column (check H3), so it never reads as fast slop. On 2026-12-12: 91 of 101 asks reached
a pull request, median 24 minutes after the ask; 71 merged, median 10.1 hours; 70 asks' pull requests cite tests or
checks. Rigor that was actually run comes first: GitHub CI check runs on each pull request's final commit (922
checks across 64 asks, read live from GitHub). What slowed things down sits beside the speed too: 14 merged asks had a
pull request wait more than a day, 43 of 189 pull requests never merged, and 18 of 67 fork options were saved rather
than taken.

## History that writes itself

`views/origins.csv` is rebuilt from rows the team keeps anyway: asks, pull requests and merges, process-log changes,
decision forks and terrain trees. Each pull request body already names its project thread, which ties it to the ask.
Nobody writes a retrospective by hand again; refresh with `history.py fetch` (and `asks` for new threads), then
`build`.

## What, not who

The rule (2026-12-12): describe each rule, discovery, change and idea as what it is, with its date, and don't say who it
came from. So the public rows keep the date, title, trigger, result, stage, theme and source type. The contributor
trail, the reader's origin reading, trigger type, record context and source titles stay in the team folder's private
copy (`fields.csv` marks them), and a public value that names a person or a model (`names.csv`) is withheld and
flagged for a neutral rewrite instead (check H8). The same goes for thread and pull request titles.

## Checking and correcting

- `history.py check ITEM --by WHO --family F --verdict ok|differs --note ...`: a source check by a model family other
  than the proposer's. One ok makes it **checked**, two families make it **approved**, a difference makes it
  **disputed** and stays visible.
- `history.py approve ITEM --by WHO --receipt KIND:REF`: a person's approval.
- `history.py correct ITEM --by WHO --source ... --date ... --claim ... --changes origin|trigger|outcome [--attr A --to V]`:
  the register's own protocol. Keep the ID, add the earlier source, date and exact claim; the corrected value is
  appended and the earlier attribution stays in the log.

## Checks

| | |
|---|---|
| H1 | `log.csv` only grows (CI compares it with the base branch) |
| H2 | no held record has any text in the public rows, and nothing public matches the screen |
| H3 | every speed figure sits beside a rigor column ("none cited" when there is none) |
| H4 | every register record has a source title, and the reader's caveats are present |
| H5 | checked and approved records name a checker from another family (or a person's receipt) |
| H6 | every connection and family points at a known record |
| H7 | a correction carries its source, date and what it changes |
| H8 | no public row says who an idea came from |

## Limits

The register's dates, wording and scores are editorial; all 343 public records are still proposed, and 40 of their
values (29 results, 8 triggers, 3 titles) await a neutral rewrite.
13 records are held by the screen and live only in the team folder's private copy. Asks are dated by when their
thread opened, which is within a minute or two of the message. Decision forks only count where their rows name the
pull request or its branch. Rigor counts are what each pull request says, and later pull requests often restate a
suite's running total, so the view takes the largest per ask rather than a sum.
