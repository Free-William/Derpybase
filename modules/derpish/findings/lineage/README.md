# Lineage per value (standard R2)

In the timeline where curation won, every answer can say which rows and which rule made it (standard R2 in `modules/timelines/why-hard/rows/responsible.csv`). This folder is a first visit: lineage carried beside every Derpish value, with how each word passes it on written as rows.

## What it is

| File | What it is |
|---|---|
| [`rules.csv`](rules.csv) | One row per core op: its lineage rule and why. 19 ops so far |
| [`lineage.py`](lineage.py) | `LRun`, a subclass of `derpish.Run` that works out the same values and carries a set of tags beside each one. It reads `rules.csv` and nothing else decides how lineage passes on |
| [`test_lineage.py`](test_lineage.py) | The checks below |
| [`cost.py`](cost.py) → [`cost.csv`](cost.csv) | Plain run against lineage run, time and memory |
| [`stops.csv`](stops.csv) | What is left, and why |

Each input row is a `Row`: a plain dict (so every word reads it as before) with a row id, its origin and when it was learned. Beside every value the lineage run keeps tags:

- `row:<id>`: an input row that made the value;
- `rule:<program>/<step>=<arm>`: an `either` (or `held when`) and the arm it took, so the rule that made it.

The lineage follows the value's shape: a list keeps one tag set per item, a pile of rows one per row, a count one per key.

The rules (column `rule` in `rules.csv`):

| Rule | Ops | What passes on |
|---|---|---|
| union | field, read date, is before, not, both, and the other scalar words | every tag of every input |
| pick-arm | either, held when | the test's tags plus the arm taken; the arm left out adds nothing |
| filter | keep | a kept item keeps its own tags plus its test's; items left out drop out |
| map | each | each answer has its item's tags plus what was read for it |
| group-map | group | an item in a pile keeps its own tags plus its key's |
| group-union | count each, add up each | a pile's answer has the tags of every item in it |
| keywise-union | divide each | one key's answer has that key's tags on both sides |
| none | (none yet) | nothing |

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

See [`stops.csv`](stops.csv). In short: 19 of 132 ops have a rule; lineage is why-provenance, so a zero amount is listed though it changes nothing; `both` over-counts when one side is already no; the kernel's facts are made in Python, so a conflict hold does not name the other rows behind it; interpreter only (no C or GPU yet, which is R16); R1's origin and learned-at come by lookup, not inside the value; the run lives here, not in `derpish.py`.
