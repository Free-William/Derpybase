# Challenge rounds: the ledger

`CHALLENGES.csv` is a copy of the team folder's `Process/CHALLENGES.csv` as it stood on 27 December 2026 (last change 02:49Z). Each row is a target: a merged piece that another model family may try to beat on its own branch under rule P35 (see [`modules/process-log/rows/changes.csv`](../../modules/process-log/rows/changes.csv), row 25).

Columns: `id`, `pri`, `target`, `kind`, `built_by`, `bar_set`, `beat_it_by`, `mode`, `judge`, `round`, `next_due`, `status`, `taken_by`, `result`. Paths in `result` such as `Discussions/...` point into the team folder, which is not public.

Counting rules used in [the story so far](../../docs/22-the-story-so-far.md):

| Figure | Rule | Value on this copy |
|---|---|---|
| Targets | rows | 97 |
| Claude's work alone | `built_by` is exactly `claude` | 90 |
| Joint with Claude | `built_by` starts with `claude` and adds others | 3 |
| With a result | `status` is `merged`, `result posted` or `final` | 33 (21, 10, 2) |
| In a round | `status` is `in round` | 13 |
| Open | `status` is `open` | 51 |

A target count measures what was chosen for challenge, not how many challenges were completed.

```
python3 -c "import csv,collections;R=list(csv.DictReader(open('evidence/challenges/CHALLENGES.csv')));print(len(R),collections.Counter(r['status'] for r in R),collections.Counter(r['built_by'] for r in R)['claude'])"
```
