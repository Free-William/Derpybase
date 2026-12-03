# Snap pieces (`snap.js`, `snap.css`)

DERPYBase Studio's Build tab used to have three Tableau-style shelves. Will asked for something friendlier, with some of the snap-together feel of block coding, because no gamer would put up with the BI tools' drag-and-hope shelves. Snap pieces are the result. It's an original design: block coding inspired the interaction, but the look doesn't copy it.

![Snap pieces: a piece that fits snaps in, one that doesn't is refused with the fix, then the sentence snaps back together from empty](../../../docs/images/studio-snap.gif)

![Before and after](../../../docs/images/studio-snap-before-after.png)

## The idea: the shape of a piece is drawn from the model

The shelves read as one sentence: **Show** *measures* **by** *dimensions* **only** *filters* **as** *chart*.

- A **measure** has a tab on its right edge for each fact table it reads (member months, settled claims, held chains, raw intake rows).
- A **dimension** has a socket on its left edge for each fact table it can reach through the join graph (`DIM` in `app.html`).
- A **filter** has a socket for each fact table it applies to.
- A piece fits when every tab finds a socket. That's exactly Studio's existing `dimOK()` rule. The teeth are read from the same rows, so the picture and the refusal can't disagree; `test_snap.js` checks that for every measure and dimension pair.
- On the board, a tab turns accent when every dimension reaches its fact, and red when one doesn't. A socket fills when some measure plugs into it.
- **The plate** between the measures and the dimensions ("facts it stitches") shows the whole view's stitch: one row per fact table, with a tab where a measure needs that fact and a socket that locks when every dimension reaches it. It's the drill-across in one glance. In keeping with "every semantic-layer element is itself a data visualization", the join is a picture, not a hidden rule.

Hue still means source only. Fit uses shape and the accent ink. A clash uses the refusal colours the page already uses.

## What it does

| You do | It does |
|---|---|
| Pick up a field | Its home rail glows if it fits, or turns red with a lock if it doesn't. The pieces it can't sit with shake, and their clashing teeth and the plate rows turn red. A forecast line says what letting go will do, for example "Snaps in · 3 × 18 = 54 cells", or "Won't fit · Member months can't sit with it". |
| Drop a piece that fits | It snaps in where you dropped it. The rail opens a gap at that spot as you hover, the piece lands with a small bounce, and the plate's locked lines pulse. Dropping anywhere on the board finds the piece's own rail. |
| Drop a piece that doesn't fit | Nothing on the board changes. A note at the drop point gives the store's reason (the chasm trap, a retired field, a restricted field) and the fix as a button: **Swap** (take out the clashing pieces), **Use the successor**, or **Use Age band**. |
| Double-click a field, or use any other "add" path | The same fit check. Before this change, double-click added a clashing field and only refused it in the results. |
| Drag a piece along its rail, or off the board | Reorders it, or takes it out. |
| Keyboard | Every piece is a tab stop with a name that lists its teeth. Delete takes it out, Alt+Left or Alt+Right moves it, and Enter opens its field page. Snaps and refusals are announced in a live region. |
| "fits next" | At the open end of each rail, one or two pieces that would snap in now, from the dictionary's `needs` pairings and reference counts. Every suggestion passes the same fit check. |
| The chart piece | It ends the sentence ("as Bars"), with a dashed "Line?" piece when the engine suggests something else. You can drag a view card from the picker onto it. A view the picker greys out is refused with the picker's own reason. |
| ▶ Snap it together | The "build it in front of me" replay for the sentence. It clears the board, flies each piece in from the field list, snaps them in order, then draws the chart in recorded time with the chart engine's own replay. You end up with exactly the sentence you started with. |
| Sound button | A soft click on a snap and a low buzz on a refusal. It's off by default. |
| Classic shelves | The old three shelves, one click away. Your choice is remembered. When PR 50's fidelity setting (`toolOf(state.vz)`) is native Tableau or native Power BI, Studio shows the classic shelves, because native fidelity shows only what the tool does. |

The wiring lane (store entities and their relationship lines) starts folded away under snap pieces, because the teeth and the plate already show the joins. **Wiring lines** brings it back, and the classic shelves keep it on.

## What it doesn't touch

Nothing here computes a number. The store, the browser planner, the refusals, and the chart engine are unchanged. `snap.js` runs after `app.html`'s script and wraps four of its functions: `renderBuild` (it draws the plate, the chart piece and "fits next" after each render), `chipHTML` (it adds the teeth and keyboard attributes), `addToCanvas` (it adds the fit check), and `renderAll` (it follows the fidelity setting). With classic shelves on, all four behave exactly as before. `embed.py` puts both files into `studio.html`. In `app.html` the change is the shelf headings, a guard on the old shelf drop handlers, and two placeholders.

## Tests

- `node test_snap.js [studio.html]`: 41 checks in Chromium on the real draft store, with real drag and drop. They cover the picture against the rule for every measure and dimension pair, a known-bad faked socket, a drop at the right index, refusals that leave the board unchanged and offer the fix, the swap, a retired field's successor, double-click, the keyboard, reordering and dragging off the board, "fits next", the chart piece, the replay giving back the same sentence, and the classic shelves round trip.
- `node mutations.js [studio.html]`: breaks one rule at a time in a copy of the page (every piece fits, teeth drawn by hand, no swap offered, the replay loses the chart, Delete does nothing, double-click skips the check, a drop lands at the end, the plate never locks). Every mutation must be caught. Today 8 of 8 are caught.
- `python ../test_studio_snap.py` runs both.
- `../record/record_snap.js` records the GIF above from the real page. The screencast can't see the operating system's drag image, so the recorder fires the browser's own drag events and draws the held piece itself.
