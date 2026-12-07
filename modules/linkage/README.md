# Linkage: machines made of rows

![Linkage: a walking leg turns; dragging its crank outward shows a red ghost where it would lock, and the gate holds it; with the gate off it goes in and the leg can only rock](../../docs/images/linkage.gif)

A planar linkage is two small tables: where each joint sits (`joints.csv`) and which joints are tied by a bar
(`bars.csv`), plus which joint the crank turns (`cranks.csv`). A bar's length is simply the distance between its
joints at rest. Turn the crank and every other joint is placed from its two bars: two circles meet in two points, and
the one nearest where the joint was a moment ago wins. That's the whole solver.

The idea is Antigravity Carbon's "origami and clockwork linkages" (Habitat 577, challenge 1B). This build takes the
linkage half. Folding crease patterns, with Kawasaki's theorem as the gate, is still open.

**Open it:** `linkage.html` is one self-contained file that opens from disk.
**Build it:** `python3 modules/linkage/build.py` checks the rows' shape, then runs every row of `checks.csv` with
`gate.js` (through node, the same solver the page uses) and stops if a machine isn't rigid or would lock.
**Test it:** `node modules/linkage/test_page.js` (26 build and browser checks).

## What's in it

- **Three machines, all rows:** a crank and rocker whose coupler point draws a loop; **Chebyshev's lambda**, whose foot
  runs in a near-straight line for half the turn; and **Theo Jansen's eleven-bar walking leg** (his published
  proportions), shown as a three-legged walker on one crank shaft, with the ground sliding back under the feet.
- **The traced point's path** (from `linkages.csv`) is drawn for the whole turn, with a bright trail behind the foot.
- **Drag any joint.** The machine stops at rest and you move the joint's row. The gate turns the crank all the way round
  with the new rows while you drag: green text if it still turns, a **red ghost** stopped where it would lock if not.
- **Or type the numbers:** the joints table beside the stage is the rows; changing a cell goes through the same gate.
- **Checks are rows** (`checks.csv`): every bar's joints exist; exactly one crank on a ground joint; no bar too short to
  build; every joint held by exactly two bars to joints already placed (rigid, not floppy or over-tied); a full turn
  without locking; and a flag (not a hold) when a joint would snap to its other position mid-turn.
- **Try to break it:** each machine has two buttons (stretch the crank, pull a pivot away, take away a bar). With the
  gate off, a crank that locks goes in and the machine can only rock back and forth short of where it locks, with a
  knock each time it hits.
- **Rows written** ledger, undo that appends the opposite rows, and **Download rows**.

## Gamer check

| What | How |
|---|---|
| Visual cues | red ghost and a red dot at the joint that can't reach; the joint being dragged and its bars light up; the foot's trail |
| Sound | Studio's feel layer, unchanged and off until turned on: a click per full turn, tick while dragging, refuse on a hold, snap when admitted, a knock each time a locked machine hits its limit |
| Pulses, waves, flow | the crank's dotted circle, the traced path and the trail, the sliding ground under the walker |
| Hover and press | joints thicken on hover and while dragged |
| Progress and error feel | the preview line under the stage before anything is written; held/admitted badges in the ledger |
| Accessibility | every joint is editable as numbers in a table; reduced motion keeps the crank still; Studio's contrast audit passes in all its themes; no sideways scroll on a phone |

## Not done yet

- The origami half of Carbon's 1B (crease patterns, Kawasaki and Maekawa as checks, folding).
- The walker's extra legs are drawn from the same rows on the same crank. They aren't separate rows yet, so you
  can't give one leg different proportions.
- No one who builds mechanisms has tried it. The Jansen proportions come from his published numbers. The other two
  machines use textbook proportions.
