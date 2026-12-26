# Lineage per value (standard R2)

In the timeline where curation won, every answer can say which rows and which rule made it (standard R2 in `modules/timelines/why-hard/rows/responsible.csv`). This folder is a first visit: lineage carried beside every Derpish value, with how each word passes it on written as rows.

## What it is

| File | What it is |
|---|---|
| [`rules.csv`](rules.csv) | One row per core op: its lineage rule and why. All 132 core ops covered |
| [`lineage.py`](lineage.py) | `LRun`, a subclass of `derpish.Run` that works out the same values and carries a set of tags beside each one. It reads `rules.csv` and nothing else decides how lineage passes on |
| [`test_lineage.py`](test_lineage.py) | The leave-one-out, kernel-gate, mutant, and all-ops checks below (runs [`test_lineage_all_ops.py`](test_lineage_all_ops.py)) |
| [`cost.py`](cost.py) → [`cost.csv`](cost.csv) | Plain run against lineage run, time and memory |
| [`stops.csv`](stops.csv) | What is left, and why |

Each input row is a `Row`: a plain dict (so every word reads it as before) with a row id, its origin and when it was learned. Beside every value the lineage run keeps tags:

- `row:<id>`: an input row that made the value;
- `rule:<program>/<step>=<arm>`: an `either` (or `held when`) and the arm it took, so the rule that made it.

The lineage follows the value's shape: a list keeps one tag set per item, a pile of rows one per row, a count one per key.

The rules (column `rule` in `rules.csv`):

| Rule | Ops | What passes on |
|---|---|---|
| union | scalar math, dates, text, aggregates, acts, share out | every tag of every input |
| none | always | nothing |
| pick-arm | either, held when | the test's tags plus the arm taken; the arm left out adds nothing |
| key-read / as-of-read | field, whole number field, look up, as it was at | only the chosen key/field/version plus the lookup key |
| record-new / record-with / compare-record | new row, with, compare | per-field lineage with no bleed across sibling fields |
| filter / sort-map | keep, in order of | each item keeps its own tags plus its test/sort key's; dropped items drop out |
| map | each | each answer has its item's tags plus what was read for it |
| pick-one | first where, newest of, oldest of, nearest of | only the winning item's tags plus its test/key's |
| filter-union / any-union / every-union / all-ones-union | count where, any where, every where, share where, pair up, up to n tries | exact predicate-scoped union (matching `count(keep(...))` for `count where`) |
| group-map / split-map / group-count | group, set aside, split at, count by | per-pile item/key lineage; piles never borrow from each other |
| group-union / pile-map / keywise-union | count each, add up each, each pile, divide each | per-pile union, exact pile output shape, or keywise union (including `_TypedGroups`) |
| group-keys / group-values / edge-group | keys of, values of, first group, last group | per-pile key/value/edge lineage without cross-pile bleed |
| first-item / last-item / slice-head / slice-tail / slice-step / number-map / next-item | first of, last of, first n of, last n of, from place, every nth, numbered from, next after | only the selected elements' shapes plus the index/step/target |
| dedupe / flatten-dedupe / exclude-list / filter-items | without repeats, put together, not in, who can | per-value deduped union or per-kept-item shape |
| join-by | match by, match all by | per-row join provenance (`this` from left, `that` from matched right(s) only) |
| branch-map | try each | per-option `{result, how it went}` provenance and rule tags, isolated per branch |

A program that uses an op with no row is refused by name, never guessed. A lazy word (either, held when) may only be pick-arm or none, because only one arm is worked out.

## Measure

R2's measure: *"For one program, every answer lists the row ids that made it; cost vs plain run recorded in results."* Met for four programs and the kernel gate, on the interpreter.

`python3 test_lineage.py` (2,655 checks, 0 failed):

- **Grouping programs from `rows/programs.csv`** (count by month, count by slice, amount by month, amount per row by month) on 60 random tables of 1 to 9 rows, about a fifth outside the range: the lineage run gives the plain answer, and each of the 546 answers lists exactly the rows that a brute-force check says contributed. The brute force uses plain runs only: leave each row out and see whether that answer changes or vanishes.
- **R1 by lookup:** each answer's origins and learned-at dates are exactly those of its contributing rows.
- **The kernel gate** (`findings/kernel`), 400 random fact rows reaching all 13 gate rows: each answer names only its own row, the gate row read from the `either` arms taken is the gate row in the answer, and every gate row above it in `gate.csv` is listed as tested and not taken.
- **8 of 8 mutants caught:** count each's row removed (refused by name), count each, add up each and divide each set to none, keep and group widened to union (brute force disagrees), either set to union (refused: one arm only), and either set to none (the gate can no longer say which row fired).
- **The known gap, pinned:** a row whose amount is 0 is in its month's lineage but leaving it out changes nothing. The test checks that this is the only difference.

## Cost

`python3 cost.py` → [`cost.csv`](cost.csv), one core, best of three:

| | Rows | Time, lineage vs plain | Extra memory |
|---|---:|---:|---:|
| Grouping programs | 1,000 and 5,000 | 1.1x to 2.1x | about 760 to 880 bytes per input row |
| Kernel gate, one run per row | 5,000 | about 2.3x | about 800 bytes per row |

The memory multiple in the CSV looks large (9x to 60x) because the plain run's peak does not count the rows, which were already loaded; bytes per row is the fairer number. Two changes found while measuring cut it from about 1,400 bytes: each row's tag set is made once and shared, and a plain list replaced a deque per item.

## Stops

See [`stops.csv`](stops.csv). In short: all 132 core ops (and all 261 shipped core + pack programs) now have lineage rules; lineage is why-provenance, so a zero amount is listed though it changes nothing; `both` and `any_of` over-count when one side already decides; the kernel's facts are made in Python, so a conflict hold does not name the other rows behind it; interpreter only (no C or GPU yet, which is R16); R1's origin and learned-at come by lookup, not inside the value; the run lives here, not in `derpish.py`.
