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
| [`rows/seals.csv`](rows/seals.csv) | Digests of the log's first N rows, so committed rows can't move or change. Written by `build`. |
| [`rows/people.csv`](rows/people.csv) | Who counts as a person for a human pick. |
| [`rows/receipts.csv`](rows/receipts.csv) | The kinds of receipt a human pick can carry, each with a strength and whether it can be verified here. |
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

When a person looks and prefers another option: `prefer cache-layer memory --picked-by will --receipt chat:<message id> --why "..."`. Anyone may record the pick, but it must name a person from `rows/people.csv` and a receipt where it can be checked. When something breaks and traces back: `incident stale-plans --says "..." --decision fork:cache-layer --found-by "Workshop review"`.

**When to open a fork:** any step where you'd otherwise pause for a person, where two approaches both look reasonable, or where the choice is costly to undo. Not for every line of code: a fork earns its rows when someone might later ask "did you consider...?"

**How deep:** sketch every option you name; try (a branch, a spike, a sample run) the two most promising when the stakes are costly or irreversible. Keep each try on a branch named `fork/<decision>/<option>` and put that in `--evidence`, so it survives the thread.

**Verdicts:** `chosen` (ran with), `saved` (good, kept ready, needs `revisit_if`), `data` (didn't pan out; good data, not a failure), `dropped` (not worth keeping).

**Irreversible choices** still wait for our human: K7 checks every choice made while the stakes stood at irreversible. It flags the choice unless our human had already picked that same option, with a receipt of strength 2 that can be verified here. A pick made afterwards, matching or not, doesn't clear it. Lowering the stakes later doesn't either.

**Why a receipt, not a name.** Anyone can type `by=will`, so a writer field proves nothing. A pick's weight comes from its receipt (`rows/receipts.csv`). `approval` is a token signed with Will's own passkey on his phone (modules/approvals), the only kind only he can make: strength 2. `github` and `chat` are strength 1, because our sessions post under his login too. `note`, for reconstructed decisions, is strength 0. Signed tokens can't be verified here until modules/approvals (PR 107) is on master, so `approval` is marked not verifiable for now, and K7 keeps flagging every irreversible choice. That's deliberate, and it's Will's call (decision card, 8 December): only his passkey signature counts. The row flips to verifiable only once a verifier checks three things: that the token is signed by the picker's paired key, with verb `fork-pick`, and for the target `fork:<id>/<option>` named in the pick. A test makes sure every shipped receipt kind leaves K7 flagged. The clean K7 tests simulate that verifier in a scratch copy.

`forks.py check` prints the flags and exits 1 on an error (`--strict`: on a warning too).

## The checks

| Id | Flags | Applies to |
|---|---|---|
| K1 | fewer than two options on the table at any choice (or now, if not chosen yet) | all |
| K2 | fewer than two options tried at any choice made while the stakes were costly or irreversible | costly, irreversible |
| K3 | the latest choice has no why written with or after it | all |
| K4 | a saved option with no `revisit_if` | all |
| K5 | an explored option (tried or further), whatever its verdict, with nowhere to find it again | all |
| K6 | an option added after the choice (late alternative; info) | all |
| K7 | a choice made while irreversible without our human's prior pick of that option, carrying a strong, verifiable receipt | irreversible |
| K8 | an incident linked to a decision whose choice in force at the link had fewer than two explored options (or, if unchosen, at the link itself); every link counts | all |
| K9 | still open after 48 hours (info) | all |
| K10 | a pick that isn't one of the decision's options (error) | all |

To add a check of an existing kind, or change a threshold, edit the row. A new kind needs a few lines in `run_checks`; that's the one place checks live in code.

## The page

One fork per card: a trunk splitting into the options, each branch as long as it was explored. Blue is what we ran with, gold dashed with a bookmark is saved for later, grey is good data, dotted is dropped or only named, and a teal glow with a star is a person's pick. Click or press Enter on a branch for its result, evidence and `revisit_if`. Filters: person chose differently, has a saved option, flagged, still open.

Gamer check, against the branch-choice screens of Into the Breach (every option and its outcome visible before you commit), Slay the Spire's map (the whole tree of roads at once, the road taken lit) and Hades' mirror (choices you can come back to): hover and press feedback on every control, branches draw in with an ease-out, optional sound (off until ♪ or <kbd>M</kbd>, remembered, every sound captioned), light and dark, keyboard focus on every branch, and no motion under reduced motion.

## History: what was true at the time

Rows are only ever added, so later work could fool a check. It can't, because **the log's own order is the clock.** Times are for people to read. A row appended later lands at its position even if it carries the same time or an earlier one, and it never changes what earlier rows saw. The checks fold the log up to the row that matters:

- **K1 and K2** read the options, and the stakes, as they stood at every choice. Trying an option afterwards, or lowering the stakes, doesn't clear them, and a later choice made on thinner ground (say, after the stakes were raised) is caught too.
- **K7** reads every choice made while the stakes were irreversible (see above).
- **K8** reads every link from an incident to a fork. Each link is judged by what was weighed for the choice in force at that link. Relinking the incident or lowering the stakes doesn't clear it.
- **A swap** compares a person's latest pick with what the agents had chosen by the row before the pick. A choice appended afterwards neither creates nor erases a swap. Picks with no earlier agent choice aren't counted in the swap rate.
- **"Was their pick on the table?"** counts only rows appended before the pick row. A backdated trial appended later doesn't count. For a decision marked reconstructed at the time of the pick, the answer is "unknown", because notes written afterwards can't show what was weighed beforehand.

**The file's row order is the history, so it is append-only.** `forks.py append-only --base <old log.csv>` refuses a log whose committed rows moved, changed or went. The `forks` workflow runs it against the base branch on every pull request, along with the tests and the deliberate breaks. Reordering rows by hand is an edit to history, and CI catches it. On top of that, `rows/seals.csv` pins the order: each seal is a sha256 of the log's first N rows, `build` adds one whenever the log grows, seals may only grow, and every seal must still match. So a swap of two sealed rows is refused by `check`, `build`, every write and the unit tests, even where the base branch has no log to compare with yet (found by Codex's confirm pass).

The gate refuses impossible dates (`2026-02-30`, `24:00`) and non-finite minutes. A hand-edited log with a bad time is refused with its line number before anything is folded. Duplicate ids or unknown kinds in the rule files refuse the whole build.

## The seed

The log starts with ten real decisions. Five are **reconstructed** from the team's notes and git (the beat toy's name, the time-layered Sankey at launch, BEAST's bus path, the phone approvals route, the number of communities). Each carries a `note` saying where its times come from. Most times are git receipts, so they are upper bounds, not the moments the decisions were made. Five are **live**, recorded while building this module, including two forks taken in response to Codex's reviews (how checks see history, and how a human pick is trusted).

What the seed shows: for both reconstructed swaps (Rowdy to Groovy, pulling the Sankey from the launch), the record holds only one option at the time of the choice (K1), and the option our human preferred enters the record afterwards (K6). The receipts can't show whether anyone weighed it earlier, so readiness is "unknown". Live forks exist to close that gap. Every reconstructed pick carries a `note` receipt (strength 0), so none of them could ever clear K7.

## Tests

```sh
python -m unittest modules/forks/test_forks.py   # 112 tests: every gate refusal, every check kind, history, receipts, the analysis, fresh views
python modules/forks/mutate.py                    # runs the unchanged code first, then 75 deliberate breaks, all caught
```

`test_committed_views_are_fresh` rebuilds at the time `build` wrote to `views/built-at.txt`, so after adding rows, run `build` and commit the views with the rows.

## Not yet

- In use since this PR: by 2026-12-25 the log held 2,897 rows about 565 forks from 61 writers. What is still missing is in the lines below.
- No live feed from the switchboard bus or GitHub; a fork is recorded by the agent, by hand or by script.
- The page only reads. Adding rows from the browser is saved as an option (`fork:forks-page-fold/js-fold`).
