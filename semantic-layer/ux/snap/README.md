# Snap pieces (`snap.js`, `snap.css`)

DERPYBase Studio's Build tab used to have three Tableau-style shelves. Will asked for something friendlier, with some of the snap-together feel of block coding, because no gamer would put up with the BI tools' drag-and-hope shelves. Snap pieces are the result. It's an original design: block coding inspired the interaction, but the look doesn't copy it.

![Snap pieces: a piece that fits snaps in, one that doesn't is refused with the fix, then the sentence snaps back together from empty](../../../docs/images/studio-snap.gif)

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
| Drop a piece that doesn't fit | Nothing on the board changes. A note at the drop point leads with one plain sentence ("Member months is counted from member months, and those rows don't record a billing provider…"). The store's own wording (the chasm trap) is folded underneath. The fix is a button: **Swap** (take out the clashing pieces), **Use the successor**, or **Use Age band**. |
| Double-click a field, or use any other "add" path | The same fit check. Before this change, double-click added a clashing field and only refused it in the results. |
| Drag a piece along its rail, or off the board | Reorders it, or takes it out. |
| Keyboard | Every piece is a tab stop with a name that lists its teeth, and tab order follows the sentence. Delete takes it out, Alt+Left or Alt+Right moves it, and Enter opens its field page. In the field list, Enter snaps a field in, and so does Enter in the search box (top match). ArrowDown moves from search into the list. Snaps and refusals are announced in a live region. |
| Hover a piece | The plate rows its teeth belong to light up. |
| A board that already clashes (built in classic shelves, say) | The plate shows the clash in red, with a "take out …" button. |
| "fits next" | At the open end of each rail, one or two pieces that would snap in now, from the dictionary's `needs` pairings and reference counts. Every suggestion passes the same fit check. |
| The chart piece | It ends the sentence ("as Bars"), with a dashed "Line?" piece when the engine suggests something else. You can drag a view card from the picker onto it. A view the picker greys out is refused with the picker's own reason. |
| ▶ Snap it together | The "build it in front of me" replay for the sentence. The button turns into Stop while it runs, and the whole replay counts as one undo step. It clears the board, flies each piece in from the field list, snaps them in order, then draws the chart in recorded time with the chart engine's own replay. You end up with exactly the sentence you started with. |
| Sound button | A soft click on a snap and a low buzz on a refusal. It's off by default. |
| Classic shelves | The old three shelves, one click away. Your choice is remembered. When PR 50's fidelity setting (`toolOf(state.vz)`) is native Tableau or native Power BI, Studio shows the classic shelves, because native fidelity shows only what the tool does. |

When a snap rules out the chosen view (a donut once there are two dimensions, say), the chart piece keeps it waiting beside the table with its reason. It offers the view back when it fits again. The key set panel shrinks to one line until it's used, so the chart sits higher.

The wiring lane (store entities and their relationship lines) starts folded away under snap pieces, because the teeth and the plate already show the joins. **Wiring lines** brings it back, and the classic shelves keep it on.

## Parameters and hierarchy stacks (`links.js`)

![Parameter pieces and hierarchy stacks](../../../docs/images/studio-links.gif)

Two more piece kinds, both drawn from what the store already says.

**Parameters: a value you pick once, wired into every piece that uses it.** "Medicare Advantage only" is a filter with its value baked in (`[Payer] = "HW"`). With it on the board, the **with** rail offers to pop that value out. You get a **◆ Payer pick** piece, set to Heronwood, and the filter becomes **Payer = ◆ Payer pick**, with a filled ◆ socket and a wire back to the parameter. The numbers don't move, and a test checks that. Then the parameter plugs into more pieces: a **PMPM, ◆ payer** calculation sits beside the all-payer PMPM, and any sheet you pin keeps the link. Change the pick once and the filter, the calculation and every pinned sheet follow. A pulse runs down each wire, so you can see what moved. The dashboard shows the same control above its tiles. Taking the parameter out takes the pieces it drives with it, and one undo brings them all back.

Nothing is computed a new way. The linked filter is one more `FILT` entry, and the calculation is a ratio of two linked sums in `MEAS`, run by the same engine. They read the parameter's value when the query runs, which is why a pinned sheet follows. A filter with its value baked in doesn't follow, and a known-bad test checks that.

**Hierarchy stacks: drill as stacking and unstacking.** The declared roll-ups in the metadata rows are Year › Month, Specialty › Provider, Payer › Settlement rule, and Payer › Plan (still proposed). They stack dimension pieces: a child sits under its parent, joined by an elbow. The elbow is dashed, with a "proposed" tag, while the roll-up isn't approved. Each level keeps its own sockets, so you can see reach narrow as you drill. Payer reaches all four facts, Plan only Members and Claims, and the stack says "reaches 2 of 4". A stack offers **▾ child** to drill down, **▴ roll up** to take the deepest level off, and **▴ parent** on a lone child. A level the view's measures can't reach is locked (🔒). Pressing it gives the same refusal, with the same fix, as dropping that piece. For example, Settlement rule has no member months, so it can't sit under PMPM.

Snowflaked levels come from different tables (Specialty and Provider come from `providers.csv`). The elbow's tooltip names each joint's source. Nested attributes on the tall side (the member attribute index behind the key set) are the next step for the same shape. They would stack under Member as levels of any depth, each with sockets read the same way.

**Native modes stay honest.** Under Tableau native, the parameter is a parameter control. Under Power BI native, it's labelled as what Power BI would build: a slicer on a disconnected table, with `SELECTEDVALUE` in each measure, because Power BI has no text parameter. Stacks become the tools' own + and − drill on the pill. Both tools drill natively, so the support table marks `hier_drill` as native. The per-level reach check (locks and "reaches 2 of 4") is marked as drawn by DERPYBase in both, because neither tool tells you before you drill that a level can't be reached.

## Pull lines and Member's attributes (`pull.js`)

![Pull lines and the tall-side drawer](../../../docs/images/studio-pull.gif)

**The board leans toward what a piece usually goes with.** While you hold a piece, up to four live lines run from it to its strongest partners. Each line ends at a ghost piece in the rail where that partner would land, or at the partner itself if it's already on the board. Every ghost carries its reason:
- **The dictionary's pairings:** "needs it" (PMPM needs a period, so Month comes first) or "use with".
- **Declared roll-ups:** "rolls up to" and "drills to".
- **Sheets that used both:** the pinned dashboard plus the starter sheets ("together in 3 sheets").
- **The data, for Member:** how much PMPM spreads across an attribute's values ("PMPM spreads 11.6× across it" for Age band). Settled paid over the member months of the members who carry each value, for values with 10 or more members. Coverage only counts as a reason when it's under 90%, because "on 100% of members" says nothing.

"Avoid with" always wins, against the held piece and against anything already on the board. A partner that wouldn't fit is never suggested. A held piece that won't fit gets the refusal forecast instead of lines. The lines are faint and capped at four, and they go away when you let go. A real drop shows them again for a moment from where the piece landed; a cancelled drag doesn't. Adding a piece without dragging (double-click, Enter, "fits next") also shows them. Undo and redo don't. On a focused piece, **P** shows its lines and announces its partners, and Tab reaches the ghosts. Clicking a ghost snaps that partner in. In each rail, a ghost replaces the plain "fits next" button for the same field, so there's one offer per partner.

**Member's attributes, stacked under it.** The tall side keeps one row per member, attribute and value; it's the index behind the key set. With Member on the board, a drawer under it lists those attributes grouped by where each is recorded: member months, claims, derived, holds. The declared roll-ups nest one level deeper (Plan under Payer, Billing provider under Specialty). Each attribute shows the share of members who carry it and how many values it has. Each one opens to its top values with member counts, taken from that same index. **by** puts an attribute on the board as a dimension. An attribute that can't sit with the measures shows "by 🔒" with the reason. **only these** adds one key-set term. A second value of the same attribute widens with OR instead of intersecting.

Neither appears under native Tableau or Power BI fidelity. The support table marks `pull` and `tall_attrs` as drawn by DERPYBase in both tools.

## What it doesn't touch

Nothing here computes a number. The store, the browser planner, the refusals, and the chart engine are unchanged. `snap.js` runs after `app.html`'s script and wraps four of its functions: `renderBuild` (it draws the plate, the chart piece and "fits next" after each render), `chipHTML` (it adds the teeth and keyboard attributes), `addToCanvas` (it adds the fit check), and `renderAll` (it follows the fidelity setting). With classic shelves on, all four behave exactly as before. `embed.py` puts both files into `studio.html`. In `app.html` the change is the shelf headings, a guard on the old shelf drop handlers, and two placeholders.

## Tests

- `node test_snap.js [studio.html]`: 60 checks in Chromium on the real draft store, with real drag and drop. They cover the picture against the rule for every measure and dimension pair, a known-bad faked socket, a drop at the right index, refusals that leave the board unchanged and offer the fix, the swap, a retired field's successor, double-click, the keyboard, reordering and dragging off the board, "fits next", the chart piece, the replay giving back the same sentence, and the classic shelves round trip.
- `node mutations.js [studio.html]`: breaks one rule at a time in a copy of the page (every piece fits, teeth drawn by hand, no swap offered, the replay loses the chart, Delete does nothing, double-click skips the check, a drop lands at the end, the plate never locks). It also covers the review fixes: pieces swallowing their × button's keys, sentence reading order, the replay's undo step, Stop, and the plate's fix for a clashing board. Every mutation must be caught. Today 13 of 13 are caught.
- `node test_links.js [studio.html]`: 37 checks for parameters and stacks. They cover popping a baked value out with the same numbers, one pick driving the linked filter, the linked calculation (by payer and by month), and two pinned sheets, plus a known-bad baked filter that must not follow. They also check one wire per driven piece; undo, take-out and add-brings-its-parameter; the replay; stacks from the declared roll-ups with each level's own sockets; the locked drill refused with the board unchanged; roll up and roll-up-to; the keyboard inside a stack; and native Tableau and Power BI.
- `node mutations_links.js [studio.html]`: 13 mutations of those rules. Every one must be caught.
- `node test_pull.js [studio.html]`: 37 checks for pull lines and the drawer. They cover named sources only, "avoid with" never suggested (against the piece or the board), partners that fit, a planted pairing that wouldn't fit (known-bad), sheets as a source, and Member's reasons recomputed from the data. They also cover the held-piece lines, ghosts in the right rails, cancelled drags, re-holds, the keyboard (P, Tab, focus), undo, and drawer counts matching the key set's index. Plus OR for a second value, "by" with focus, native fidelity, and the replay.
- `node mutations_pull.js [studio.html]`: 19 mutations. Every one must be caught.
- `python ../test_studio_snap.py` runs them all.
- `../record/record_links.js` records the parameters and stacks GIF.
- `../record/record_pull.js` records the pull lines and drawer GIF.
- `../record/record_snap.js` records the GIF above from the real page. The screencast can't see the operating system's drag image, so the recorder fires the browser's own drag events and draws the held piece itself.

## Reviews

Three fresh-context reviews ran on 2026-12-03, each on a different Claude model: a code review, an expert usability walkthrough (Tableau and Power BI practitioner plus gamer), and a cold first-timer. Every finding that was in scope is fixed and has a test.
- **Code review:** the keyboard on × buttons, moving retired pieces already on the board, refusals raised from another tab, reading order, wiring on a fidelity flip, the replay's undo step and lock, the swap re-check, and stale animation flags.
- **Usability walkthroughs:** plain-language refusals, a "?" explainer on the plate, the view that waits, the hover card closing on drag, a forecast when a piece is held over the wrong rail, Stop on the replay, keyboard adding from the field list, the plate's fix for a clashing board, the one-line key set, and bigger × targets.

Fixed after the reviews:
- **Teeth readable at 100% zoom.** They were about 4px nubs on a piece's side. Now they are 14px wide and 8px deep: tabs hang under a measure, sockets are cut into the top of a dimension or filter, so a measure on the Show row points down at the sockets below it. A refusal turns the clashing tooth red, not only the piece's border.
- **Gallery height and Line across categories** were fixed on PR 50 (the gallery folds to one row once a view is chosen; a line over an unordered dimension is refused).

Still open:
- A first-run animated hint.

A check from another model family was asked for in Habitat 498.

## The kit on other pages

`kit.js` and `kit.css` are these pieces as a small kit any DERPYBase page can load, so the start and middle of the road speak the same language as Build instead of a copy of it. A page that uses the kit loads `snap.css` as it is and gets the same tooth (a test compares the kit's path with `keySVG`'s). It gives the kit its pieces, the rows each piece's teeth are read from, and one `fit()` function. The kit draws the teeth from the same rows and refuses with `fit()`'s words. It also brings the rest of Build's feel: the gap that opens under a held piece, the forecast line, a refusal that leaves the board unchanged and offers the fix as a button, the keyboard, undo, the sound toggle's tick, and ▶ Snap it together. See [docs/28](../../../docs/28-how-it-works-in-pieces.md).

- `../explain.html` (from `../explain_bridge.py` and `../explain_app.html`): tall rows and wide tables (pivot, unpivot, transpose, as-of), star or one big table (the fan-out refused), the gate's four checks and holds, and the two clocks, all on real kernel rows.
- `../pipeline.html`: Staging columns snap onto dictionary keys by the shape of their values, with D-PIPE-01 as a piece; Curate choices snap into the gate, and their tabs are the holds they release.
- `node test_kit.js [explain.html] [pipeline.html]` runs 72 checks. `node mutations_kit.js` breaks 32 rules one at a time, and every one must be caught. `python ../test_snap_kit.py` runs both, plus the bridge's data checks. `../record/record_explain.js` records the two GIFs in docs/28.

`snap.js` is unchanged. It could draw its teeth through `SnapKit.teethSVG` later. Until it does, the shared tooth test keeps the two from drifting.

### Reviews of the kit

Three fresh-context reviews ran on 2026-12-03, each on a different Claude model: a code review, an expert walkthrough (Tableau and Power BI practitioner, and gamer), and a cold first-timer. Every in-scope finding is fixed and has a test or a mutation.

- **Kit:**
  - Undo and outside changes are ignored while a replay runs. Before, they could duplicate pieces.
  - A replay no longer leaves an Undo step that does nothing.
  - A refusal's popover closes on any redraw.
  - A board whose container is redrawn unhooks its document listeners.
  - The × buttons are out of the Tab order, because Delete does the same.
  - Delete moves focus to the neighbouring piece.
  - A key under each board names the tooth positions, so the teeth read without hovering.
  - A one-piece rail says what it sent back to the tray.
  - A piece parked off its home rail (a held value) can be dragged, clicked or Entered home, through the same fit check.
- **Fixes that landed in a bad state:**
  - The reshape board's no-grain fixes offer only grains that fit.
  - A coarser grain offers "keep the columns" and "swap for columns that fit", not only "take them out".
  - Star or one big table no longer offers to roll lines up twice, and with no fact it offers only the fact that fits.
  - "Make lines the rows" says it is there to show what gets copied.
- **Gate:**
  - It starts where the kernel left it, with the 13 holds in Held.
  - A decision releases every value it covers, however it arrives: snapped, through a fix, or by undo.
  - The missing check is a red notch, and released values turn green.
  - Intake holds are labelled by the span date that failed.
  - Receipts show "(blank)" for blank values, and the Receipts panel hides when empty.
- **Reshape:**
  - A member fact on every claim row is counted as a repeat, not a blank.
  - Member attributes say they're kept once per member, not "measured".
  - One line maps the words to Tableau and Power Query (Tableau's Pivot is this page's unpivot).
- **Curate:**
  - A card goes through the board's fit check.
  - Card flips are undo steps.
  - Card clicks wait while a replay runs.
  - The board isn't re-parented on each render, so focus stays.
  - The evidence badge is neutral for a mix the kernel never ran.
- **Staging:**
  - Blank columns are shown, and a blank fits only with a declared meaning, following the Curate choices.
  - The note says the counts on the right are the recorded run.

Built after the reviews: **Turn it sideways** flies each cell to its transposed place, and the two-clocks chart has a cutoff line you drag, or move with the arrow keys, onto the nearest cutoff. Left for later: the pipeline page's layout under 820px, which predates this work. One more nit: `shape_of` rounds shares to 3 decimals, so a single odd value in a file of more than about 2,000 rows could lose its tooth. Today's files have at most 166 rows.

## Tooth shapes and colours (rows)

Will (2026-12-16): the nubs take shapes that say what they join to, and colour is a second, separate clue. Which clue
the shape carries and which the colour carries is a scheme, picked by the person in the "How pieces fit" box (stored as
`derpy.teeth`): **join** (shape = the fact table it joins, colour = measure or dimension; the default), **role**
(shape = measure, dimension or filter; colour = the fact), **grain** (shape = month, event or raw row; colour = the fact)
and **plain** (the first cups). The rows are `teeth_schemes.csv`, `teeth_marks.csv` and `teeth_grains.csv`;
`python snap/make_teeth.py` writes them into `kit.js`, and `--check` fails when kit.js is behind them. snap.js,
the kit and the Hybrids pieces all draw through `SnapKit.tooth`, so one change reaches every page.
