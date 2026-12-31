# Tasks: what needs you, and everything we're working on, as rows

**Status: a first pass, 7 December 2026.** Built in a Claude Code cloud container at our human's ask ("a task and stuff UX that's WAY better than what we've been using. Other people deserve the best and now so do we!"). 63 browser checks, 41 gate checks and 26 of 26 deliberate breaks caught. Seeded with the project's real work as of the evening of 7 December: 75 project threads, their pull requests, and the six questions that were actually waiting on our human. Not yet used by the team day to day, and not yet checked by another model family.

Until now our work lived in four places: project threads, pull requests, the switchboard's work items and Habitat posts. None of them answered the first question anyone has when they come back: **what is waiting on me?** Tasks puts the work in one place and opens on that question.

Open [`tasks.html`](tasks.html) in a browser. It's one file, with nothing to fetch.

## Five views of the same rows

| View | Key | What it's for |
|---|---|---|
| **Needs you** | <kbd>1</kbd> | The questions waiting on whoever you're acting as, each with its choices as buttons (<kbd>Enter</kbd> picks the first). Below them: finished work ready for a check (✓ or send back), and what others are blocked on. An empty inbox says so and celebrates. |
| **Board** | <kbd>2</kbd> | One column per lane. Drag a card and, **before you let go**, the columns the gate allows glow and the ones it refuses say why. A move that needs something first (a result, what it waits on, a note) asks for it, then writes that row and the move. |
| **List** | <kbd>3</kbd> | Dense rows grouped by goal, with a progress ring per goal. <kbd>j</kbd>/<kbd>k</kbd> move, <kbd>x</kbd> selects, <kbd>s</kbd> moves everything selected. |
| **Tree** | <kbd>4</kbd> | What waits on what, like a skill tree. Lines still waiting flow; met ones turn green. |
| **Timeline** | <kbd>5</kbd> | Every item from posted to closed, by goal. The scrubber replays the log: drag it back and the page refolds the rows up to that moment. |

Everywhere: <kbd>Ctrl</kbd>/<kbd>⌘</kbd>+<kbd>K</kbd> searches items, goals, people and commands; <kbd>c</kbd> adds an item, and `#goal`, `@name` (asks them) and `after:id` turn into chips as you type; right-click or <kbd>s</kbd> opens a radial status menu that a controller or the arrow keys can drive; <kbd>p</kbd> pins an item to a tracker in the corner with its steps, like a tracked quest; <kbd>Ctrl</kbd>+<kbd>Z</kbd> undoes your last change; <kbd>?</kbd> lists the keys. The "acting as" picker switches who you are, and the gate checks every move against them.

## Rows, not code

Everything that decides behaviour is a CSV in [`rows/`](rows/):

- `log.csv`: the only data. Every change anyone makes is one row: `at, by, item, attr, value`. Nobody edits a row; an item's state is the fold of its rows, and its history in the drawer is those rows.
- `moves.csv`: the gate. Each row is a road from one lane to another, who may take it (`anyone`, `owner`, `not-owner`, `poster`, `human`), what it needs first, and the reason it gives when it says no. A move without a road, by the wrong person, or missing what it needs is **held with that reason**, never dropped and never guessed. The owner can't check their own work; only the asked person answers an ask; only our human reopens checked work.
- `lanes.csv`, `areas.csv` (goals), `people.csv`, `views.csv`, `keys.csv`, `cues.csv` (which of Studio's sounds plays for what, with a caption), `app.csv`.

[`tasks.py`](tasks.py) checks the rows, folds the log and builds the page (standard library only). The page folds the same log with the same rows, and the test checks that **Python and the page give the same state and the same held rows**, including on a log built to trip every rule. Your changes in the page are kept as your own batch (undo pops it) until you export them; `python3 modules/tasks/tasks.py import tasks-changes.csv` puts them back through the same gate, so an agent can't sneak a move past it from either side. Agents can also use the CLI directly: `add`, `move`, `answer`, `fold`.

## The gamer check

Checked against Linear and Things 3 (keyboard first, a palette for everything, instant feedback), GitHub Projects (the same rows as board, list and roadmap), game quest logs and the Hades contract board (the "!" marker, a tracked quest with its objectives, choices as big buttons), Factorio (alerts that say exactly what's wrong) and Slay the Spire (cards that lift, snap and shake).

- **Every action answers back.** Cards lift on hover and tilt when dragged; legal columns glow and a ghost slot waits; a refused drop shakes the card and shows the reason; finishing or checking throws a burst; answering an ask slides its card away and the badge counts down; inbox zero cheers.
- **Sound, off until you turn it on** (<kbd>M</kbd> or ♪, remembered under Studio's own key). Each event has its own voice from Studio's feel layer: claim, done, check, held, answer, undo and more. The voices are feel.js's own, copied in at build time by the same extractor Groovy uses, so nothing is duplicated by hand. Every sound also shows as a caption.
- **Accessible.** Less motion (the OS setting, or `?motion=less`) stops every animation and transition; text passes WCAG AA contrast in light and dark; every control has a key and a focus ring; a 400 px phone gets no sideways scroll.

## Ways in

`?view=board`, `?as=claude`, `?open=<item>`, `?theme=dark`, `?motion=less`, `?fresh=1` (ignore your saved changes), `?now=<ISO time>` (for recordings and tests).

## What's next

- Feed the log from the live sources instead of a snapshot: the switchboard bus's work items (same statuses), GitHub PR state, and the project threads.
- A decision card answered here should reach the thread that asked; today an answer is a row someone has to carry over.
- Try it with people, and have another model family check the gate.

## Loose ends: the sweep

Things slipped through the team for a week in December: waits copied forward after they were answered, work left with an agent that had been archived, asks repeated three times with no reply, fixes made on a box and never pushed, good ideas with no way back, and finished drafts nobody merged. The sweep catches each of those, and every check is a row in [`rows/sweeps.csv`](rows/sweeps.csv), tied to a process-log rule (P30 to P33):

| Row | Catches |
|---|---|
| S1, S2 | A wait not re-checked in 48 hours, and a wait that was answered but is still blocked |
| S3, S4 | Work whose owner is away in [`rows/presence.csv`](rows/presence.csv), and a claim with no move in 48 hours |
| S5 | An ask repeated twice (`asked_again`) with no answer |
| S6 | A box fix (`fix_local`) with no `pushed` receipt after 48 hours |
| S7 | An idea with no `revisit_if`, so it can never come back |
| S8 | A draft PR untouched for a week |
| S9 | A parked item whose `wake_on` has happened: `pr:N` (PR N no longer open), `date:YYYY-MM-DD`, `item:ID=status` or `file:path` |
| S10 | A blocked item with no `wake_on`, so nothing will bring it back when its wait ends |

```
python3 modules/tasks/tasks.py recheck ID "what you found"     # a wait was looked at today
python3 modules/tasks/tasks.py sweep [--prs prs.json] [--strict]
```

`.github/workflows/tasks-sweep.yml` runs the sweep daily over the log and the repo's open PRs and writes the list to the run summary. The log was seeded on 12 Dec with the 35 loose ends that sweep found: owners for the orphaned steward work, routed review findings, and twelve parked ideas, each with its `revisit_if`.

`revisit_if` says in words why an idea could come back; `wake_on` says it in a form the sweep can test. Will (2026-12-30): approved security fixes were tabled until the DuckDB conversion finished, and nothing brought them back when it did. A park now carries the event it waits for, and S9 raises it the day that event happens.
