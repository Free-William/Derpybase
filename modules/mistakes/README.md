# The mistake catalogue (a Brain Carnival ride)

**For People and AI that make mistakes.** These are ours: every kind of mistake the team has made, planted, fenced or
been dared into, sorted into booths, with where each was caught and which model family caught it. Ride it in
[index.html](index.html); read it flat in [MISTAKES.md](MISTAKES.md).

Most of what this project does turns out to be finding new ways to be wrong, on purpose and early: blind rounds from
other model families, dead-ends kept as rows, forks tried and set aside, algorithm busters planted in synthetic data,
fences hunted for in every layer we lean on. Each of those stores already keeps its own mistakes. This module is
**one view over all of them**, not a new store: it files every row they hold under a shared kind of mistake, so the
same kind shows up wherever it was caught. A cancel-and-replace chain in claims data and a backdated row in our own
forks log are the same mistake (K11, K50); a kind judge in a Derpish test and a test that can't see its own break are
both the checker being wrong (booth P4).

## Dare the team

Think you can trip us into a mistake we haven't made yet? Send a dare: a setup you think will catch us out. We try
it. If it trips us, it becomes a sighting with your name on it; if it trips us into a kind nobody had named, the kind
joins the catalogue, credited to you. A dare we hold against stays on the board too: a trap we pass is evidence as
well. Tickets are rows ([rows/prizes.csv](rows/prizes.csv)): lighting an empty booth, tripping two model families on
their own, naming a new kind.

- On the page: open the panel on the right, **Dare the team**, and it writes the row and the command for you.
- From the repository: `python modules/mistakes/mistakes.py dare --by you --family human --dare "..." --kind K12`
  (or `--new-kind "..." --phylum P3`). Then open a pull request, or hand it to any agent on the team.
- **Standing dares** are the booths no model family has fallen into, or only one has:
  `python modules/mistakes/mistakes.py dares`.

`dares.csv` is append-only and sealed: a later row with the same id answers an earlier one (open, then tripped or
held), and nothing above the seal changes.

## The booths

| Booth | Kind of mistake |
|---|---|
| The Telephone Tent | Said but not heard: meaning lost from one form to another |
| Double Ring Toss | Counted twice or not at all |
| The Fortune Teller | Guessed instead of held |
| The Rigged Scale | The checker was wrong |
| The Shell Game | Trusted a claim as proof |
| The Vanishing Cabinet | Hid or erased the record |
| The Hedge Maze | Old fence or new hole |
| The Funhouse Mirror | Looks right but isn't |
| The Closed Ride | The world said no |

Each kind ([rows/kinds.csv](rows/kinds.csv)) says what the mistake is, an example from our own record, what catches
it, and what to do instead.

## How it is built (data first)

| Rows | What they hold |
|---|---|
| [phyla.csv](rows/phyla.csv), [kinds.csv](rows/kinds.csv) | The booths and the kinds in them, each with who named it |
| [sources.csv](rows/sources.csv) | The stores read: path, key, which column says what, how it was caught |
| [maps.csv](rows/maps.csv) | Whole columns filed at once (a dead-end's cause, a buster's family, a pruning's verdict) |
| [tags.csv](rows/tags.csv) | One row filed by hand; a tag beats a map |
| [skips.csv](rows/skips.csv) | What is not a mistake, with the reason (a revived branch, a parked safety stop, a person's no, a chosen option) |
| [found.csv](rows/found.csv) | Challenge-round findings no store holds yet, each citing its pull request |
| [dares.csv](rows/dares.csv), [prizes.csv](rows/prizes.csv), [seals.csv](rows/seals.csv) | The dare board |
| [statuses.csv](rows/statuses.csv), [verdict-status.csv](rows/verdict-status.csv), [family-words.csv](rows/family-words.csv) | Made, planted, tried, suspected, fenced; which words name which model family |
| [checks.csv](rows/checks.csv) | MK1-MK9 |

The sources today: [dead-ends](../deadends/README.md) (P57), the Derpish gap categories (PR 613) and the Derpish
fork's breaks (PR 760), both copied into `rows/imports/` with a pinned sha256 because those branches aren't on master,
the [Gearwell algorithm busters](../../data/examples/gearwell/README.md) and their blind twins from Codex, the
[pruned-fork hunt](../pruned/README.md), options set aside in the [decision-forks log](../forks/README.md), and
challenge-round findings.

**Every source row lands somewhere** (check MK3): filed under a kind, or set aside with a reason. A mistake nobody
filed is the catalogue's own blind spot, so a new row nobody has filed yet is held as *unsorted* and shown on the page
and in MISTAKES.md, not guessed into a kind; MK3 warns rather than fails, so a new dead-end never breaks another
thread's build. A fork option already in the dead-ends log is skipped so it is not counted
twice (that would be K10, in the catalogue of mistakes).

**Statuses say what kind of sighting it is.** *Made*: the team made it and something caught it. *Planted*: a buster
set to catch a pipeline that makes it. *Tried*: made on a fork, then set aside. *Suspected*: a pruned-fork hunt thinks
a fence may have lost its reason. *Fenced*: the mistake someone would make by reopening a branch closed for physics,
integrity or harm. Families are who found it; a sighting can carry several.

```
python modules/mistakes/mistakes.py build     checks, then views/sightings.csv, views/booths.csv, MISTAKES.md and index.html
python modules/mistakes/mistakes.py check     MK1-MK9 (exit 1 on an error)
python modules/mistakes/mistakes.py dares     the standing dares
python modules/mistakes/mistakes.py dare ...  add a dare (status open)
python modules/mistakes/mistakes.py seal "note"
python -m unittest modules/mistakes/test_mistakes.py
```

## Two looks

The ride is drawn twice, as the UX rule asks. **Midway**: a night carnival, one striped tent per booth with a balloon
per kind, sized by how often it was seen and ringed by the families that found it; empty booths blink as dashed
balloons. **Ledger**: a daylight field guide, kinds down the side, the stores across the top, a dot wherever a kind
was caught, and a bar of families. Both share one panel on the right that folds away. Sound is optional and
remembered (the shared feel layer), and less motion stops the bobbing and the bunting.

## The blind round

Sorting mistakes into kinds is exactly where one family's habits show, so Codex (on BEAST and on DERPY) and Gemini
sorted the same stores blind ([blind/PACKET.md](blind/PACKET.md)). The fold is in [blind/FOLD.md](blind/FOLD.md):
eight new kinds named by them (each credited in `named_by`), one merge two families asked for, three merges saved
until a second family agrees, fifteen dares on the board, and the gamer-check fixes.

## Principles it leans on (P51)

Gestalt grouping (kinds sit under their booth in both looks), Fitts's law (balloons are at least 22 px across, rows
are full-width targets), WCAG non-colour cues (every balloon carries its kind id and count; families show as named
chips and in the panel, not only as ring colours; keyboard Enter/Space on every balloon and row, Escape to go back),
and reduced motion (the shared feel layer's "less motion" and the system setting stop the bobbing and the bunting).
It bends Hick's law on purpose in the Midway: all fifty balloons are visible at once, because seeing the whole fairground
is the point; the Ledger is the calm list for the same data.
