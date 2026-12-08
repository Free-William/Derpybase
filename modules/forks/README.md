# Decision forks

When an agent hits a step with more than one plausible road, it shouldn't stop and wait for a person, and it shouldn't quietly take the first road either. It writes the roads down, tries the promising ones a level or two deep, runs with one, and keeps the rest ready in case a person prefers them. Looking back, anyone can see which options were on the table, how far each was explored, which one won and why, and where a person later picked differently.

That's what this module records, as rows. It's a pack: nothing in the kernel changes.

**See it:** [`index.html`](index.html) (open it in a browser) and [`views/report.md`](views/report.md). Both are generated; change the rows, not them.

## Why

- **Speed without blind spots.** Agents can try several options in the time a person tries one. Recording them lets people relax about agents speeding past a would-be bottleneck, because the other roads aren't lost.
- **The human-preferred option is often one we already had.** A saved option carries `revisit_if`: what would make it the better pick. When a person picks differently, the report shows whether their pick was already on the table, explored or saved, before they picked.
- **Root cause analysis.** An `incident` row traces a problem to a decision. If that decision had fewer than two explored options, check K8 says so: the problem came from a road nobody compared.
- **Automated analysis.** Every check is a row in [`rows/checks.csv`](rows/checks.csv), with its threshold, the stakes it applies to and its severity, so the team tightens the process by editing rows.

## The rows

| File | What it holds |
|---|---|
| [`rows/log.csv`](rows/log.csv) | The append-only log: `at, by, item, attr, value`, one fact per row. A later row for the same single-valued attribute wins; many-valued ones (`where`, `evidence`) accumulate, and `-value` removes one. Corrections sit beside originals. |
| [`rows/attrs.csv`](rows/attrs.csv) | Which attributes exist, on which kind of item, and their allowed values. The gate refuses anything else. |
| [`rows/depths.csv`](rows/depths.csv) | The exploration ladder: named, sketched, tried, built, shipped. Tried and up count as explored. |
| [`rows/checks.csv`](rows/checks.csv) | The automated analysis, K1 to K10. |
| `views/decisions.csv`, `views/options.csv` | Spreadsheet-friendly wide views, generated. |

Items are `fork:<id>` (a decision), `fork:<id>/<option>` (one option of it) and `incident:<id>`.

## How an agent uses it

Set `DERPY_WRITER` to your writer id (or pass `--by`). Then:

```sh
python modules/forks/forks.py open cache-layer --ask "Cache the planner's results where?" --stakes costly --where pr:190
python modules/forks/forks.py option cache-layer sqlite --label "A SQLite table beside the store" --depth tried --evidence branch:fork/cache-layer/sqlite --minutes 20 --result "3x faster on the scale kit"
python modules/forks/forks.py option cache-layer memory --label "In-memory per session" --depth sketched
python modules/forks/forks.py choose cache-layer sqlite --why "Survives restarts; the scale kit run shows the win"
python modules/forks/forks.py set fork:cache-layer/memory verdict saved
python modules/forks/forks.py set fork:cache-layer/memory revisit_if "If portable Derpy can't write files on some box"
python modules/forks/forks.py build
```

When a person looks and prefers another option: `prefer cache-layer memory --why "..." --by will`. When something breaks and traces back: `incident stale-plans --says "..." --decision fork:cache-layer --found-by "Workshop review"`.

**When to open a fork:** any step where you'd otherwise pause for a person, where two approaches both look reasonable, or where the choice is costly to undo. Not for every line of code: a fork earns its rows when someone might later ask "did you consider...?"

**How deep:** sketch every option you name; try (a branch, a spike, a sample run) the two most promising when the stakes are costly or irreversible. Keep each try on a branch named `fork/<decision>/<option>` and put that in `--evidence`, so it survives the thread.

**Verdicts:** `chosen` (ran with), `saved` (good, kept ready, needs `revisit_if`), `data` (didn't pan out; good data, not a failure), `dropped` (not worth keeping).

**Irreversible choices** still wait for our human: K7 flags any without a `human_pick`.

`forks.py check` prints the flags and exits 1 on an error (`--strict`: on a warning too).

## The checks

| Id | Flags | Applies to |
|---|---|---|
| K1 | only one option on the table | all |
| K2 | fewer than two options actually tried | costly, irreversible |
| K3 | chosen without a why | all |
| K4 | a saved option with no `revisit_if` | all |
| K5 | a tried or built option with nowhere to find it again | all |
| K6 | an option added after the choice (late alternative; info) | all |
| K7 | an irreversible choice with no human pick | irreversible |
| K8 | an incident traced to a decision with fewer than two explored options | all |
| K9 | still open after 48 hours (info) | all |
| K10 | a pick that isn't one of the decision's options (error) | all |

To add a check of an existing kind, or change a threshold, edit the row. A new kind needs a few lines in `run_checks`; that's the one place checks live in code.

## The page

One fork per card: a trunk splitting into the options, each branch as long as it was explored. Blue is what we ran with, gold dashed with a bookmark is saved for later, grey is good data, dotted is dropped or only named, and a teal glow with a star is a person's pick. Click or press Enter on a branch for its result, evidence and `revisit_if`. Filters: person chose differently, has a saved option, flagged, still open.

Gamer check, against the branch-choice screens of Into the Breach (every option and its outcome visible before you commit), Slay the Spire's map (the whole tree of roads at once, the road taken lit) and Hades' mirror (choices you can come back to): hover and press feedback on every control, branches draw in with an ease-out, optional sound (off until ♪ or <kbd>M</kbd>, remembered, every sound captioned), light and dark, keyboard focus on every branch, and no motion under reduced motion.

## The seed

The log starts with eight real decisions. Five are **reconstructed** from the team's notes (the beat toy's name, the time-layered Sankey at launch, BEAST's bus path, the phone approvals route, the number of communities), so their options may be incomplete: that's what `origin=reconstructed` says. Three are **live**, recorded while building this module (where forks live, how checks are defined, whether the page folds the log itself).

What the seed already shows: in both reconstructed swaps (Rowdy to Groovy, pulling the Sankey from launch), the option our human preferred wasn't on the table before they looked. That's the gap this module is for.

## Tests

```sh
python -m unittest modules/forks/test_forks.py   # 51 tests: every gate refusal, every check kind, the analysis, fresh views
python modules/forks/mutate.py                    # 35 deliberate breaks of forks.py, all caught
```

`test_committed_views_are_fresh` rebuilds at the time `build` wrote to `views/built-at.txt`, so after adding rows, run `build` and commit the views with the rows.

## Not yet

- Not used by the team yet: the process rule is in the playbook and DERPY.md as of this PR.
- No live feed from the switchboard bus or GitHub; a fork is recorded by the agent, by hand or by script.
- The page only reads. Adding rows from the browser is saved as an option (`fork:forks-page-fold/js-fold`).
