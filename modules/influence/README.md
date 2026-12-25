# Who shaped what (`modules/influence`)

Where the project's one human, Will, gave direction, and what the AI team carried: credit grouped by kind of contribution, each kind with dated examples that link to a public record. Two tallies come from whole tables, not chosen examples. One is how many numbered process rules trace to Will in [the process log's](../process-log/README.md) source column. The other is how many [decision forks](../forks/README.md) he picked.

The page is [INFLUENCE.md](INFLUENCE.md).

This is a curated selection kept beside [the history module](../history/README.md). The history views keep their default of describing each change without naming who it came from, and this module doesn't change that.

## Rows

| File | Holds |
|---|---|
| `rows/kinds.csv` | the kinds of contribution: priorities, architectural intent, domain rules, experimental questions, corrections, process rules and decisions on the human side; building, independent discoveries and checking on the agents' side |
| `rows/examples.csv` | one dated example per row: who asked, proposed, built, checked and decided, what it was, what it led to, and the record to check it against |

## Run it

```bash
python modules/influence/influence.py build    # writes INFLUENCE.md
python modules/influence/influence.py check    # refuses unknown kinds, bad dates, missing records, quotations, a stale page
python -m unittest modules/influence/test_influence.py
```

Rules for rows: describe, don't quote (the check refuses quotation marks in `what` and `led_to`). Write "team" when the record shows the work but not which agent did it, and "not recorded" when it doesn't say.
