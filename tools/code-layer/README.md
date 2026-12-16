# The code layer: our code, seen like a semantic layer

A semantic layer turns a database into objects people can read: fields and measures, each with a kind, a place it
lives, and links to what it relates to. This folder does the same to our own code. Every folder, file, class and
function becomes an object row, and code that repeats becomes a **shape**: a Mad Libs card of fixed words with
numbered blanks, plus one row of fills per place it is used. It is the same move as a dynamic SQL transpose of EAV
rows, where one statement with blanks plus the attribute rows makes the wide table. Here the card plus the fill rows
makes the Python.

```
python tools/code-layer/layer.py --summary     # rows into tools/code-layer/out/
python tools/code-layer/view.py                # out/code-layer.html, the picture
python tools/code-layer/test_layer.py
```

Python only so far. The JavaScript half is next (`tools/data-in-code/survey_js.mjs` already parses it with acorn).
Frozen evidence and built pages are skipped as `tools/dup-scan` lists them; the kernel and the tests are kept, and
test files carry the role `test`.

## What it writes

| File | Rows | What a row is |
|---|---|---|
| `out/objects.csv` | about 45,000 | `entity, attr, value, origin`: kind, `in` (its container), name, lines, role, `calls` links, the shape it fills, and its group in each cut. Rebuilt on every run, so not committed. |
| `out/shapes.csv` | 189 | One card per shape: `shape, key, lang, text, slot_kinds, members, tested`. `shape` (T###, P###) is a rank for this run; `key` (`py-` plus a hash of the card text) stays the same while the shape does, so other rows link to it. The text has `{1}`, `{2}` ... where the blanks go. |
| `out/fills.csv` | 1 per member and blank | `shape, member, slot, slot_kind, value`. Constants are Python literals, so they drop in as written. |
| `out/cards.csv` | a few dozen per shape | The robustness around each card, tall and keyed by the shape's `key`: what it is, each blank's kind, how many values it takes and its likely default, every member, how many tests reach it, both proofs, and any hand-written notes from `rows/card_notes.csv` (meaning, what it refuses, the Derpish word, what it should be). The Python is only regenerated from the card now and then; these rows are what make it trustworthy. |
| `out/templates.csv`, `out/phrases.csv` | | The shapes again with their sizes: whole functions (T###) and blocks inside functions (P###). |
| `out/idioms.csv` | 173 | One idea written several ways (looser than a shape: keyword arguments dropped, every word blanked). |
| `out/cuts.csv` | 3 | Three ways to cut the same objects into modules, each measured. |

The rows describing the method are in `rows/`: the settings (`settings.csv`, each with its reason), the kinds of
object and their is-a parents (`kinds.csv`), the kinds of blank (`slot_kinds.csv`) and the cuts (`cuts.csv`).

## Every shape is pre-tested

A shape is only kept if every member comes back exactly. Each member is rebuilt twice: once by putting its fills
back into the syntax tree, and once by dropping them into the card's text and parsing the result as Python. Both must
give the same syntax tree as the original (a docstring is prose and travels as its own fill, slot `doc`). On the repository at
the time of writing, **508 of 508 members derive back exactly**. CI (`rowkit.yml`) fails if one doesn't, and a test
checks that a swapped fill is caught.

So for these 508 functions and blocks, the rows are already a complete source: the Python can be derived from them.
That is the first floor of a code abstraction stored as data with Python as an output, and the shape table uses the
same `{n}` slots as Derpish's `targets.csv` (draft PR 407), so a Derpish word and a code shape can be one row.

## What the first run found (2026-12-16)

- **The repeated code is small at the exact level.** 68 whole-function shapes and 121 shapes inside functions,
  582 + 354 lines that could each be written once. That's under 1% of the roughly 120,000 lines of Python. The code is not
  copy-paste heavy.
- **The Mad Libs feel is real one level looser.** 173 ideas are written in 507 different spellings across 1,112
  places. The commonest: "open a CSV and read its rows" (`with open(path, newline='', encoding='utf-8') as f:`) in
  28 places across 21 folders, two spellings; the `--repo` argument (`p.add_argument('--repo', default=...)`) in 24 places with 17 spellings. The same idea drifting
  into several spellings is the thing a shared row stops.
- **Folders are a good cut for calls, a poor one for ideas.** Cut by folders, only 6% of resolved calls cross a
  folder line, but 25 shapes are split across folders and 134 lines repeat across them. Lifting every shared shape
  into one module of its own removes all 134 and doubles the crossings (12%), one per member that now calls the
  shared code. Cutting by who calls whom (communities on the call links) splits the code into 344 smaller groups and
  still repeats shapes: call structure alone doesn't find the shared ideas. The shapes find them.

## Reading the picture

`out/code-layer.html` draws every function as a dot, grouped by the chosen cut. Coloured dots fill a shared shape,
and blue-grey dots are tests. Click one, or a shape in the panel, to see:

- **Card**: the fixed words with the blanks marked; pick a member to fill it in.
- **Fills**: the member rows, pivoted (one row per member, one column per blank, like the wide table a transpose
  makes) or tall (the rows as stored).
- **Derive**: the Python for one member, from the card and its fills, with the check that it matches.

Flow lines connect every member of the picked shape across the cut. Switch the cut at the top and the dots regroup.
Two looks, per the two-variations rule: **Ledger** (paper, waffle blocks, panel docked right, square marks) and
**Blueprint** (dark, folders round a ring, chords through the middle, a floating glass card bottom-left, round marks).
Sound is off until pressed and goes through the shared `feel.js`; reduced motion turns the animation off.

## How this relates to the other code-as-data work

- `tools/data-in-code` finds **data** written as code (literal tables, SQL strings) and moved it into rows. This finds
  **code shapes** and stores them as rows.
- `tools/dup-scan` refuses known duplicate patterns by regular expression. This finds the ones nobody named yet; a
  shape that matters can become a dup-scan pattern.
- The Studio objects forks (`studio-suite/objects-forks`) put the suite's own objects in one tall table. The code layer
  uses the same tall shape (entity, attr, value, origin) with kinds and is-a, so code objects and UX objects can sit in
  one store.

## Limits, said plainly

- Python only. Calls are resolved only within a file, or to a name the caller imports that is defined once in the
  repository; dynamic calls and same-named functions in several files aren't linked.
- A shape is an exact match after renaming. Two functions that differ by one extra line are two shapes; the idioms
  table is the looser view, and it is coarse (it can lump unrelated one-liners of the same form).
- Nothing here changes the code. Moving a shape into a shared module is the consolidation thread's call; this shows
  where, how much, and proves the derived code is the same.
