# Deliberate breaks, one row per suite

The break total in [the story so far](../../docs/22-the-story-so-far.md#fast-and-tight) is the sum of [`suites.csv`](suites.csv), and [`total.csv`](total.csv) holds that sum. A doc-truth quote row ties the story's figure to `total.csv`, so the two can't drift apart.

Columns of `suites.csv`:

| Column | Meaning |
|---|---|
| suite | the piece, as the story's table names it |
| runner | the command that plants the breaks, run from the repository root |
| caught | breaks the suite failed on (an `ERROR` in a runner's output counts as caught) |
| total | breaks the runner planted |
| run | the date of the run the figure comes from |
| commit | the `master` commit it ran on, or the pull request the figure comes from |
| how | `rerun` when it was run again for the story, `pr` when the figure is the pull request's own |

A suite whose runner outran the time the story had keeps the figure of its last full run, and says so in `how`. Rows are checked by hand against the runner logs when the story refreshes; a runner's own output is the authority.
