# Blocks: small, directly workable pieces drawn from rows

A dashboard shows rows. A studio, a schedule or a planner also lets you put your hands on them. Blocks are the
shared pieces for that: each one is drawn from a spec row (its range, step, unit, curve and words) and bound to a
value in a data row. Turn it, drag it or press it, and the row changes.

The set is small on purpose, because repetition is the point:

| Block | What it is | Works with |
|---|---|---|
| `dial` | one number, on a round face | drag up or down (Shift is fine), wheel when focused, arrows, Page Up and Down, Home, End, Delete or double-click to put it back |
| `slider` | one number, on a track | the same |
| `number` | one number, typed | the browser's number box, held to the range |
| `select` | one of a few named options | the browser's select |
| `toggle` | on or off | press, Space, Enter |
| `cell` | a pressable square: on or off when bound to a value, momentary when it is not | press; where on the cell it was pressed comes along as a strength |
| `cells` | a run or grid of cells that works as one thing | one tab stop, arrows, Home, End, Enter or Space, and a press dragged across cells presses each |
| `meter` | a value shown, not worked | nothing; it repaints from the row |

**Open the demo:** `blocks_demo.html` is one file that opens from disk. It is a house's heating held as rows
(`demo/rooms.csv`, `hours.csv`, `controls.csv`, `rules.csv`), with nothing about music in it. A bar shows the row and
column each move is changing while you make it, then the one edit it became. Two rule rows can refuse you.
**Build it:** `python3 semantic-layer/ux/blocks/build_demo.py`.
**Test it:** `node semantic-layer/ux/blocks/test_blocks.js` (36 checks in a real browser).

## One protocol

Every block is made the same way and tells whatever holds the rows the same things:

```js
const el = BLOCKS.make(spec, bind);      // spec.kind picks the block; or BLOCKS.dial(spec, bind) and so on
```

`spec` is a plain object, usually a row: `kind`, `label`, `name` (what assistive tech reads), `lo`, `hi`, `step`,
`unit`, `curve` (`lin` or `log`), `options` (`a|b|c`, for a select), `tip`.

`bind` is how the block reaches the row:

| Call | Meaning |
|---|---|
| `get()` | the value now |
| `begin()` | a change is starting |
| `set(v)` then `live()` | the value is written into the row; it is still moving |
| `commit(label)` | the change is done: make it one edit. Return `false` to refuse, and the block repaints from the row and shakes its head once |
| `cancel()` | nothing changed after all (a press with no drag) |
| `reset()` | optional: the value to go back to on Delete or double-click |
| `show()` | optional: the block has focus or the pointer |
| `cue(name)` | optional: a sound or pulse. Left out, the block calls `window.FEEL.play` if the page has a feel layer and is silent if it does not |

Only `get` is required. A block never decides whether a change is allowed: the rows' own rules do, in `commit`.
`BLOCKS.repaint(element)` repaints every block under an element from its row, after an undo or someone else's edit.

## What it does not do

- It makes no HTML from strings and fetches nothing.
- It knows nothing about what a value means. A test reads the source for words of music and finds none.
- It holds no rows and keeps no history. The page's store does that; the demo's is forty lines.

## Access and motion

A dial and a slider are `role="slider"` with their range, value and the value in words. A toggle is a `switch`, a
cell is a `button` with `aria-pressed` when it holds a value, a meter is a `meter`. Everything has a visible focus
ring and works from the keyboard. With less motion asked for (the system setting, or the feel layer's
`body.feel-calm`), nothing eases or shakes, and a refusal is still said in words by the page.

## Where it is used

- **Groovy Loft** ([`modules/groovy/loft`](../../../modules/groovy/loft/README.md)): every dial, fader, select and
  number box on every panel is a `controls` row handed to `BLOCKS.make`, and the sampler's piano keyboard is one
  `cell` repeated (a key is a cell with a shape; the run of cells makes Up and Down an octave). `prefix: 'lf'` adds
  the Loft's own class names beside the blocks' so its style sheet still applies.
- **The demo** here.

## Not done yet

- **Studio does not use these yet.** Its Build page still makes its own inputs.
- **No span, handle or link.** A bar on a lane that drags and stretches, a point on a curve, and a ribbon between
  two things are still the Loft's own code. They are the next three blocks.
- **Touch:** dragging works by pointer events; there is no long-press or pinch.
- Nobody has tried it with a screen reader; the roles and names are checked by test only.
