# Rowyard: a factory where every item is a row

Rowyard is a small factory puzzle. A delivery of rows arrives at a dock. You lay belts and machines so that exactly
the ordered table reaches the store, and nothing else. It is a prototype, built to find out whether the DERPYBase road
is fun to play on. Nobody has played it yet.

**Open it:** `rowyard.html` is one self-contained file that opens from disk.
**Build it:** `python3 modules/rowyard/build.py` checks the rows, stops at the first bad one and names it, then writes
`rowyard.html`.
**Test it:**
- `node modules/rowyard/test_core.js` runs 68 checks on the engine in plain node.
- `node modules/rowyard/test_page.js` runs 89 checks on the built page in a browser.

## Where it comes from

The team's GAME-01 jam (20 and 21 November) settled on a factory builder that starts with one of each thing, where
SQL makes the abundance, and paused before the slice was built. Rowyard picks up those notes: the machines do
arithmetic on the number of rows, there is one joiner whose ratio depends on the data on its shelf, the ledger reports
"in, out, made here" without judging, and the lesson worth the most is the join that changes its mind when a second
tag arrives. What is new is that the yard is the DERPYBase road itself.

## The road is the yard

| On the floor | In DERPYBase | What it does in play |
|---|---|---|
| Dock | Intake | Unloads a source table, unchecked. A later delivery can bring more rows. |
| Machines before the gate | Staging | Sieve, Mapper, Joiner, Picker and Counter. Cleanup work lives here. |
| Gate | The gate (C1, C3) | Checks every word of every row against the dictionary. Unknown words are held, with a reason. |
| Dictionary | The dictionary | You can define a held word. Your definitions are marked as yours and can be retired. |
| Holding yard | Held items (C7) | Rows the gate will not admit wait here. Nothing is guessed. |
| Store | The store (C6, C7) | Takes the whole delivery or none of it, and shows which rows are missing, not ordered or one too many. |

## Every machine is a sentence

A machine's behaviour is one sentence from `machines.csv`, and the words that fill its slots are rows in `verbs.csv`.
Changing a word changes the mechanic:

- Sieve: *drop | keep* rows where a column *is | is not* a word.
- Mapper: where a column is one word, write another.
- Joiner: match on a column; pass on *every match | only the first match*; with no match, *drop the row | keep it with blanks*.
- Picker: per column, keep the *latest | earliest* by another column.
- Counter: one row per column, with a count.
- Gate: when a word is not in the dictionary, *hold the row | refuse the whole delivery*.

You can also type what a machine should do in plain words. The page turns the words it recognises into a **proposal**,
shows the sentence it would make, and applies nothing until you approve it. The matcher is a few lines of word lookup
against the same rows, not a model. A small helper model could fill the same shape, since all it would do is propose
rows.

## The eight levels

1. **First delivery.** Belts from the dock to the gate.
2. **Nobody ordered grey.** A Sieve, and its sentence.
3. **A word nobody defined.** The gate holds a row with an unknown status. Define the word.
4. **Clean it in staging.** A typo. A Mapper fixes it before the gate. Defining the typo lets it in, and the order still fails.
5. **One of each, twelve wanted.** Three frames and four tails make twelve kites, no two alike.
6. **The kite with no tag.** Change one word in the Joiner to keep the row that has no match.
7. **The join that changed its mind.** The plain join is taken on delivery 1 and refused on delivery 2, when a newer tag arrives beside the old one. First match is not latest.
8. **Count the yard.** Sieve, then Counter.

## Everything is rows

| File | Holds |
|---|---|
| `rows/levels.csv` | Each level's title, brief, hint, size, tools and number of deliveries |
| `rows/tiles.csv` | The fixed squares: docks, the gate, the store |
| `rows/source_rows.csv` | The source tables, tall: level, source, delivery, row, attr, value |
| `rows/orders.csv` | What the store wants, tall, per delivery |
| `rows/dictionary.csv` | The words the gate knows, per level |
| `rows/machines.csv` | Each machine's title, glyph, sentence and blurb |
| `rows/verbs.csv` | The words that fill each sentence, and which of the engine's meanings each carries |
| `rows/values.csv` | Swatches for words that have a colour |
| `rows/solutions.csv` | One recorded answer per level, used by the tests and not shipped in the page |

A new level is a few lines in five of those files. A reworded or translated machine is an edit to `machines.csv` and
`verbs.csv`. The engine (`core.js`, about 150 lines) holds only the closed set of meanings: union, filter, rewrite,
join, pick, count, gate.

The player's build is rows too. Every click appends one edit row (`place`, `turn`, `remove`, `set`, `define`,
`retire`), and the yard on screen is the fold of that log. Undo, redo and "Replay my build" walk it. "My build as rows"
shows it as CSV, and pasting rows back loads them. A recorded answer in `solutions.csv` has the same shape.

A delivery is worked out as a dataflow over the tiles, so the result never depends on animation timing. The animation
only shows the answer.

## The gamer check

Checked by the building agent against how factory builders (shapez, Factorio), puzzle-programming games (Opus Magnum)
and rule-rewriting puzzles (Baba Is You) treat the same moments. These are reference points for feel only. Rowyard
shares no names, art, levels or content with any of them.

| Moment | What Rowyard does |
|---|---|
| Placing and turning | The tile pops, a short tick plays, and the caption says what changed. An empty square shows a ghost of the tool in hand. |
| Flow | Belts march in their direction. On a run, rows travel the belts as strips of coloured cells. |
| A machine working | It pulses and shows what it did: `+9` in the "made here" colour, `−2` for drops, `held 1` at the gate. |
| Before you commit | Under a sentence, each other word shows what the machine would send out if you chose it. Nothing changes until you do. |
| Looking without changing | Selecting an arrived row lights every square it passed through. It writes no edit row. |
| State at a glance | After a run each machine wears its in and out count. A machine with a blank in its sentence has a dashed border. |
| Losing | The store shakes, a low two-note plays, and one sentence says why. The order table marks each row. |
| Winning | The store flashes, a quiet rising chord plays, the level is ticked and Next level takes focus. |
| Sound | Synthesised, low and low-passed. Off until turned on, and the choice is remembered. Every sound has a caption line. |
| Less motion | Follows the system setting and has its own switch. Deliveries then show their result at once. |
| Reach | Right-click, long-press or the menu key opens a menu on any square. Arrow keys walk the yard; R turns, Delete removes, number keys pick tools, Ctrl+Z undoes. |

In Select mode, drag a movable tile or use Alt + arrow keys on its focused square. Use Multi-select or Shift-click to
pick a group. A group move keeps machine settings, writes one edit row and can be undone in one action. Zoom controls
resize the yard in its own scroll area. Step delivery starts paused and advances one animation interval per press.
Pause and Resume control playback. The result still comes from the same evaluation.

Reference check for these changes: shapez and Factorio informed group movement and keeping the yard in view. Opus Magnum
informed stepping and pausing the display of an already evaluated delivery. Rowyard also gives keyboard moves and keeps
a group translation in its exportable build history.

Still open: crossing belts, a playback speed control, music and an end screen. The yards are at most 9 by 5.

## Not done

- No person has played it. Whether it is fun is unknown.
- The "say it" box is word lookup. No model is wired in.
- Both themes pass a 4.5:1 contrast check on their text. The moving strips on the canvas were not audited.
- Checked in headless Chromium only, at 1280 and 390 pixels wide.
