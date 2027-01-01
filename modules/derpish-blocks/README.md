# Derpish blocks

A block editor and a node editor over the same Derpish rows. Every program in `modules/derpish` (368 programs across core and 25 dialect packs) shows as nested blocks, the way Scratch, Snap! and MIT App Inventor show code, and also as nodes joined by wires, the way node editors show data flow. Kernel key-set filters, feel-library effects and the project's business process flows open in the same editor.

**Open it:** [`views/blocks.html`](views/blocks.html) (one self-contained file; download and open it in a browser). It is generated: change the rows, not the page.

## The one rule: blocks are a view, never a second copy

Nothing here stores a program. The page reads `steps.csv` rows, draws them, and every edit changes those rows. Check **B1** takes all 368 programs rows → blocks → rows and requires the result to be exactly equal, names and order included. Check **B2** requires the sentence on every block to equal `derpish.render_steps` in all three voices (little, core, butler). The editor's JavaScript is compared against the Python on every program and filter, with 0 differences.

## A hybrid: nested blocks and wires are the same thing

Derpish steps already name what they give, and later steps use those names. So a step used once, right away, can fold into the step that uses it (a nested block). A step used twice, or later on, stays a card with wires to every step that uses it (a node). Unfold any nested block to see it as its own card; fold it back. A program slot (`keep where`, `each`, `try each`) takes a whole program by name, and "▸ inside" peeks at it as a subroutine. The **routines** zoom shows programs as nodes, wired by who calls whom.

## Two takes (UX rule: every piece done twice)

| | Take A "Workbench" | Take B "Loom" |
|---|---|---|
| Look | light, warm paper | dark, monospace |
| Layout | stacks, nesting first | nodes in columns by dependency |
| Wires | on hover | always on, animated |
| Palette | pull-out drawer on the right | dock |
| Feel | desk (quiet) | arcade (livelier) |

Both take the gamer check from the feel library (`FX.play`): hover and press feedback, a pulse on a good drop, a shake and a quoted reason on a refused one, easing, optional original sounds (muted by default and remembered), and a Calm switch that follows reduced motion. Block text keeps 6.1:1 contrast or better on every family colour (B13).

## What it holds

| Mode | What you see | Rows |
|---|---|---|
| Programs | every Derpish program, shapes from what each word takes and gives; drops that don't fit are refused with the `fits.csv` row quoted; warnings counter for known clashes | `shapes.csv`, `fits.csv`, `families.csv`, `nesting.csv`, `misfits.csv` |
| Step-through | runs recorded from the real Python interpreter, a value bubble on each block | `runs.csv` |
| Filters | 78 real kernel key-set filters as nested and / or / not mouths; regroup by drag; keys A, O, N, U, Delete | `filter-atoms.csv`, `filter-joins.csv` |
| Effects | 39 feel-library patterns as "when … do …" blocks with a live preview; a bar never scales | `feel.csv` plus the feel library's own rows |
| Workflow | 14 process flows (96 boxes) as nodes coloured by what holds each box, plus whether each folds into blocks | `flow-looks.csv` plus `modules/process-log/flows/rows` |

## Will's question: does business workflow fit?

Both ways, with data (B12). 9 of the 14 process flows fold into Derpish blocks: 6 straight, and 3 with one `until` loop. The other 5 draw as nodes only, because they loop back with two ways in, or loop with no decision saying when to stop. A core "go back to" building block would fold them too; that is saved as a fork option (`fork:workflow-as-blocks`), to revisit when real use hits it.

## The semantic-layer walk

[`rows/walk.csv`](rows/walk.csv) goes through 16 places in the semantic layer: what we do now, the block version, what it gains and costs, and a verdict. The main finds:

- **Studio filters are flat "and"** (W03), and Studio key flags are a second grammar (W04). Nested filter blocks would allow "rich countries or ones with rising democracy" as one filter, which Tableau and Power BI can't do across fields.
- **The kernel's `key_filter` list form is a left fold** (W02): `a or b and c` means `((a or b) and c)` there, while the text form gives `and` precedence.
- **Studio calculated fields are a third formula language** (W05, 55 functions). Derpish already has the words, English read-back and SQL/Python targets.
- **A real clash:** Groovy routing and ticket changes use `plus` to join piles, while its row says it takes two numbers (W15, `misfits.csv`).

Already built here: key sets (W01), effects (W10), calendar terms (W12) and business workflow (W16).

## Inspirations, with credit

[`rows/inspirations.csv`](rows/inspirations.csv) lists each idea taken, where it came from, how we took it and why. Ideas came from [Scratch](https://scratch.mit.edu) (MIT Media Lab), [Snap!](https://snap.berkeley.edu) (UC Berkeley), [MIT App Inventor](https://appinventor.mit.edu), and node editors such as Blender geometry nodes, Unreal Blueprints and Node-RED. No code, art or look is copied: Snap! is AGPL and Scratch's look is its own, so the shapes, colours and renderer here are ours, drawn from our rows. Blockly (Apache 2.0) was considered and not used (I15); that option is saved in `fork:derpish-blocks`.

## Build and test

```
python modules/derpish-blocks/blocks.py check      # B1-B13
python modules/derpish-blocks/blocks.py build      # views/blocks.html, outline.csv (+ data.json, expect.json for tests)
node modules/derpish-blocks/test_editor.js         # 40 checks in node and a real browser; --shot DIR for pictures
python modules/derpish-blocks/blocks.py run FILE.csv   # run step rows exported from the editor
```

The workflow `.github/workflows/derpish-blocks.yml` builds, fails if the committed page is stale, and runs both suites.
