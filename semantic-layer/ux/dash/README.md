# Dashboard slicers and click-to-cross-filter (`dash.js`, `dash.css`)

DERPYBase Studio's Dashboard tab gets the two interactions Tableau and Power BI users reach for first: slicers above the tiles, and clicking a chart to filter the rest of the page. Both are built on what Studio already had. A slicer is one more predefined filter. A click is a temporary slicer on every dimension of the clicked mark. Nothing computes a number a new way.

## Slicers

The strip above the tiles holds one slicer per dimension. **+ Slicer** lists the dimensions you can slice by (Payer, Month, Calendar year, Plan or aid category, Age band, Sex, Coverage overlap, Specialty, Billing provider, Bill kind, Claim status, Settlement rule, Diagnosis), and each one says how many tiles can use it before you add it. Categorical dimensions open a searchable list of values. Month and Calendar year open a range, with a strip of months that shows the span (incomplete months are hatched, as elsewhere in Studio). A slicer with nothing picked filters nothing and reads "All".

A slicer on a dimension becomes a `FILT` entry like "Mature months only", applied to every fact that dimension reaches in `DIM`. A tile honours it only when the dimension reaches **every** fact its measures read. That is the same rule `dimOK()` uses for Build. If it doesn't, the tile isn't filtered at all and says so on a badge, for example "⊘ Not filtered by Specialty: member months don't carry it". It isn't filtered halfway, because PMPM filtered on its claims side and not its member-months side would be a wrong number that looks right. A tile that is filtered says by what. The rule is that **a tile is either fully filtered or untouched**: nothing it shows is filtered while something beside it isn't. Two cases need a choice:

- A slicer that reaches the settled claims but not the held chains (Plan, Age band, Sex). The claims are filtered, and the tile's held count and its partial flags are **not shown**, rather than shown unfiltered: "⏸ 3 held" beside Plan-filtered numbers would be every plan's held chains. A badge says "⏸ held count not shown: held chains don’t carry Plan", the tile meta says "held count withheld", and the receipt says why. A slicer that reaches the held chains too (Payer, Month) filters them with the claims, and the count stays.
- A tile with no measure a slicer could filter says "⊘ Not filtered by Specialty: it has no measure to filter".

A slicer counts as active for a tile at that tile's own knowledge cutoff: a Month range covering every month a CUT-2024-YE tile knows filters nothing there, so that tile is untouched and has no badge, while a CUT-FINAL tile beside it is filtered. The value lists offer the values of every cutoff the dashboard's tiles use. The strip counts how many tiles are filtered and how many can't use a slicer. Each tile's routing receipt gets a "Dashboard" row that names the slicers and the cross-filter.

When the slicers leave a tile with no rows, the tile says "No eligible result" and names the filters. It never draws an empty shape or an "All · 0" block. Cells that have no eligible result after filtering keep the engine's no-result state (the hollow ring under the plot, "no eligible result" in a table), never a zero.

Slicers live in `state.slicers`. They survive re-renders, trips to Build, and tile replays. They don't apply on the Build tab; **Edit** on a tile opens the tile as it was saved.

## Click a chart to cross-filter

Clicking a mark cross-filters the other tiles **the way a slicer would, on every dimension the mark stands for**, as Tableau's filter actions and Power BI's cross-filter do. A Heronwood bar in a chart of PMPM by payer is Payer = Heronwood. A Heronwood bar in a chart of PMPM by month and payer is Payer = Heronwood **and** Month = 2024-03. That covers bars, line and scatter points, heatmap cells (row and column), treemap blocks, waterfall bars, Sankey nodes, donut slices, icicle blocks (a provider block is its specialty and its provider) and table rows (a click on any cell of a row picks the whole row).

- The click sets `state.dashFocus` to `{picks: [{dimension: value, …}], src}`. It becomes one more `FILT` entry, `dsl:cf`: a row passes when it matches every dimension value of at least one picked mark. It is **row-level, like a slicer**, so a click on the Heronwood bar gives exactly the numbers of a Payer = Heronwood slicer: Claims per 1,000 keeps the Heronwood row only, and the icicle's total is the slicer's.
- It uses the **slicer's reach rule**. A tile is cross-filtered only when every picked dimension reaches every fact it reads (`DIM`, as `dimOK()` reads it). Otherwise the tile is untouched and its badge says why, for example "⊘ Not cross-filtered: member months don’t carry Specialty". A pick that reaches the settled claims but not the held chains hides the held count, as a slicer does. Payer and Month reach intake rows too, so a tile with raw paid is cross-filtered by a payer click and untouched by a specialty click.
- Marks get their dimension values from the chart engine: `dash.js` wraps `dvCtx` so a tile mark's `cf` carries its whole cell (`data-cfk`), and puts the same on table rows, donut slices and icicle blocks. Only the dimensions a slicer could take count; a restricted dimension (ZIP3) never becomes a filter.
- The source tile isn't filtered by its own pick. It keeps every mark, outlines the picked ones and dims the rest, like Tableau's highlight action and Power BI's cross-highlight. In an icicle, a specialty's providers stay lit with it. In a Sankey, the flows through a picked node stay lit. A line's series stays lit when one of its points is picked.
- Ctrl-click (⌘-click on a Mac) adds a mark from the same tile, and the marks widen with OR. Ctrl-clicking a picked mark takes it out. Clicking the only picked mark again clears it. A click in another tile starts a new pick.
- **Esc** or the × on the strip's "Cross-filter" chip resets.

### Member sets: the other kind of focus

"People who ever had X" is still there, as an explicit choice rather than the click default. A **member set** focus keeps only the members in a set, on every fact that carries `member_key`, exactly like a key-set term (`atomSet` over `KEY_ATTRS`, intersected with the tile's own key set). It comes from:

- the Flows tab ("members who made this move": `care_node`, `care_path`, `flow_member`), and any other caller, through the hook `DASH.focusMembers(attr, values, {label, src})`; `attr` must be a `KEY_ATTRS` attribute, `values` one value or a list (OR), `label` the words the chip and badges show, `src` a tile id or null. `DASH.focusMembers(attr, [])` clears it. `DASH.focusRows(picks, {src})` sets a row-level focus the same way.
- the Build tab's key set, for a member-level filter on one view (for example "payer = HW" keeps every row of members who ever had Heronwood, including their Bluebonnet rows).

A focus written the old way, `{attr, value}` with no `picks`, is read as a member set. A member set gets the same reach treatment: a tile that reads intake rows, which carry no member key, is untouched and says "⊘ Not cross-filtered: intake rows carry no member key". The receipt and the steps say which kind of focus applied.

## Keyboard and screen readers

Every slicer chip, its remove button, **+ Slicer**, the cross-filter chip's × and **Two layers ⓘ** are tab stops. In a value list, the search box takes typing and ArrowDown moves into the list. In the list, arrows move, Home and End jump, and Space or Enter toggles a value. Escape closes the popover and puts focus back on the chip. Range slicers use two native selects. In a tile, every chart and table is **one tab stop** (a roving tabindex, `arrange.js`): bars, points, treemap and icicle blocks, Sankey nodes and table cells each take real focus, and the arrows walk them (`move_keys.csv`, mode `marks`: arrows one mark, Page Up and Page Down ten, Home and End the ends). The focused mark shows the chart's tooltip and plays its note when sound is on, and Enter or Space cross-filters exactly as a click does (Ctrl adds). Focus comes back to the same mark after the tiles redraw, matched by all its dimension values, and each tile remembers its last mark. Before this, a bar chart's 45 marks were walked by a class on the svg (no real focus), and a treemap was 33 tab stops. Slicer changes and cross-filters are announced in a polite live region, including which tiles couldn't use a slicer.

## Arrange the dashboard (`arrange.js`, `arrange.css`, `moves.csv`, `move_keys.csv`, `move_tunings.csv`)

Tiles move the way they do in Tableau and Power BI, and a little better:

- **Drag** a tile by its title or its ⠿ grip. It lifts, follows the pointer, and the other tiles slide out of the way as it passes over their places (the page's order changes, nothing is redrawn until you let go). Letting go puts it down with one soft pulse and the snap cue. Escape while dragging puts it back. A press that travels under the threshold (5 px, `move_tunings.csv`) is still a click.
- **Keyboard**: Tab to the tile's ⠿ grip, Enter or Space picks it up, the arrows carry it (left and right one place, up and down a row of the grid as you see it, Home and End to the ends), Enter or Space puts it down, Escape puts it back. Each step is announced with its place ("now 3 of 4"); a step past an end is refused with the refuse cue.
- **Menus**: right-click a tile (or Shift+F10 on its grip) for Move earlier, Move later, Move to the top and Move to the end; a move that can't happen is greyed out with the reason. **Ctrl K** lists the same moves per tile, and only the ones that can happen.

What a move is, which menus and commands offer it, its cue and its words are rows in `moves.csv`; the keys are rows in `move_keys.csv`; the feel (threshold, slide, settle, lift) is `move_tunings.csv`. The order is `state.dash`'s order, so Present, every export and Ctrl+S follow it. A tile locked with the hold family (`forms/hold.js`) is not moved and says so. With less motion there is no slide, lift or pulse; the carried tile still follows the pointer, because that motion is your own hand.

Gamer check: the lift, slide and settle follow card reordering in deck builders (a hand of cards that opens a gap where the card will land), inventory grids that show the slot before you drop, and sortable lists in good task boards; the keyboard carry is the accessible drag pattern those boards use (pick up, move, drop, cancel, every step spoken). Sound uses the existing cues (unsnap, tick, snap, refuse, close), so it follows the theme's pack and the remembered mute.

## How Tableau and Power BI do the same

| | Tableau | Power BI | Studio |
|---|---|---|---|
| Slicer | A filter card, applied to selected worksheets or to all that use the data source | A slicer visual (list, dropdown or between) | A slicer strip above the tiles |
| A visual the slicer can't reach | A filter applies to the worksheets you choose. A sheet whose data can't take the field isn't filtered, and the sheet doesn't show why | The visual isn't filtered if no relationship reaches it. "Edit interactions" sets filter, highlight or none per visual, with no reason shown | The tile keeps its numbers and its badge names the facts that don't carry the dimension, read from the same join graph as `dimOK()` |
| A slicer that reaches one side of a ratio | Depends on the relationship model | Depends on the model and filter direction | Refused for the whole tile, and the badge says why |
| Click to filter | A filter action on select, on all the mark's fields | Cross-filter between visuals, on all the mark's fields | A temporary slicer on all the mark's dimensions, row-level, with the slicer's reach rule; member sets ("members who ever had X") from the Flows tab or the key set |
| The source visual | A highlight action dims the rest | Cross-highlight dims the rest | Outlines the pick and dims the rest |
| Add to the selection | Ctrl-click | Ctrl-click | Ctrl or ⌘-click (OR across marks) |
| Clear | Click the mark again, or empty space | Click the mark again, or empty space | Click the only picked mark again, Esc, or Clear (clicking empty space does nothing yet) |

Suggested `DViz.NATIVE` feature entries for the integrator: `slicer` (native in both: a filter card, a slicer visual), `slicer_range` (native in both: a range of dates filter, a between slicer), `cross_filter` (native in both: a filter action, a cross-filter interaction), `cross_highlight` (native in both: a highlight action, cross-highlight), and `slicer_reach` (drawn in both: neither tool tells you on the visual that a slicer can't reach it, or why).

## The first screen and the tile headers

The Dashboard opens calm: the title and the Ask box, **one line** under them ("Four tiles on an invented health plan, computed live. Click a bar to cross-filter, add a slicer, or ▶ Replay a tile."), a compact inline layer legend (Finance, Care, shared key, both; each with a tooltip), and **Two layers ⓘ**, which opens the longer introduction, the pin hint and the full two-layer legend with owners. Below 1400px the inline legend folds into the button's two swatches. The cross-filter is a chip in the slicer strip, so a click never pushes the tiles down.

Each tile's header is its chips, one grey provenance line (the routing chip, cutoff, holds, then the export targets: ⛁ stitch(member_month, claim_event) · CUT-2025-H1 · ⏸ 2 held, not in totals · PBI … · Tableau …) at 6:1 contrast, cut with an ellipsis when it doesn't fit (the routing chip gives way first; the whole line is its tooltip, and the ⛁ receipt holds the details), and **one** line of short badges ("Filtered: Payer", "⊘ Specialty", "⏸ held count hidden", "Cross-filtered: Heronwood Advantage", "⊘ Not cross-filtered"). Each badge's full wording is its tooltip and is in the badge's text for screen readers.

Below 700px a panel at the top says what Studio is, that it is built for a laptop-sized screen, links to the tour (`index.html`), and offers **Show it anyway** (remembered for the visit). The header and the Ask row stay inside the screen.

## How it hooks in

`dash.js` runs after `app.html`'s script and the snap modules. Like `snap.js`, it wraps page globals instead of editing them:

- `withSpec` (each tile's query gets the slicers it can honour and the cross-filter, unless it's the source);
- `dvCtx` (a tile mark's `cf` carries every dimension value of its cell);
- `evalKeyset` and `ksText` (a member-set focus: the key set intersected with the OR of its values);
- `runQuery` and `receiptHTML` (the steps and receipt name the dashboard's filters);
- `tileBody` (the empty-tile message);
- `renderDash` (the intro line, the strip, the badges, the highlight and the keyboard attributes);
- `vizPie` and `vizTree` (member attributes on slices and blocks).

`embed.py` puts it into `studio.html` from two placeholders. The `app.html` change is those two placeholders. `viz.js` isn't touched.

## Tests

- `node test_arrange.js [studio.html]`: 32 checks on moving tiles and reaching marks, each with a known-bad case (one tab stop per chart, arrows move real focus, Enter equals a click and comes back to the same bar, the tooltip follows focus, drag, Escape, the keyboard carry, rows of the grid, the menu, Ctrl K, a locked tile, less motion). `node mutations_arrange.js`: 16 mutations, all caught.

- `node test_dash.js [studio.html]`: 94 checks in Chromium on the built page and the real draft store, each with a known-bad case. A Payer slicer gives exactly the sums over the store rows, and exactly what Build gives with "Medicare Advantage only". A tile that can't use a Specialty slicer keeps every number and shows the badge, while a tile that can use it changes. Reach agrees with `DIM` for every tile. Under Plan = PREG, months with member months but no paid claims carry the no-result state and are never drawn as $0. A tile left with no rows says so. A month range keeps exactly the months in range. The cross-filter from the Heronwood bar gives exactly the numbers of a Payer = Heronwood slicer, in Claims per 1,000 (Heronwood row only) and in the icicle's total (known-bad: the old member-level key-set result keeps other payers' rows), and equals the one from the Heronwood table cell, from the donut slice, and from Build with "Medicare Advantage only". A bar for Heronwood in 2024-03 picks both dimensions and equals a Payer slicer with a one-month range, matching the store rows (known-bad: the payer alone), and the source lights that one bar only. Ctrl-click equals a slicer on both values (known-bad: the member-level OR). A specialty click leaves a tile with raw paid, and a member-months tile, untouched with their badges, while a payer click reaches intake rows and equals the Payer slicer there. A member set from `DASH.focusMembers` (and a focus written the old way) equals Build with the key-set term, leaves intake tiles untouched, and shows its label. The source tile dims the others and isn't filtered itself. Esc and Clear reset. Also covered: the keyboard path from **+ Slicer** to a picked value and back, the live region, Enter on cells and chart marks, and slicers surviving re-renders and a tile replay. Fully filtered or untouched: under a Plan slicer a claims tile shows no held count and no partial flag and says why (known-bad: unsliced, and under a Payer slicer, it shows them); a tile with no measure says so; a Month range over every month a CUT-2024-YE tile knows leaves it untouched (known-bad: a CUT-FINAL tile is filtered).
- `node mutations.js [studio.html]`: breaks one rule at a time and checks that `test_dash.js` fails. Examples: a slicer ignored without a badge, a slicer applied to a tile it only half reaches, a missing badge, an undimmed or self-filtered source, Ctrl-click replacing instead of adding, OR across marks turned into AND, Esc doing nothing, an empty tile drawn as a shape, a range dropping its first month, a silent live region, donut slices with the wrong member, Space doing nothing, a receipt without the dashboard row, a slicer leaking into Build, a table cell bypassing the shared cross-filter, Enter doing nothing, and an icicle's children not lit with their parent, the unfiltered held count left beside Plan-filtered claims, its badge missing, an empty "don't carry it" list, slicer activity read from the Build tab's cutoff, a cross-filter applied to a tile its dimensions only half reach, a click that keeps only the colour dimension (the bar's month ignored), a mark's dimensions widened with OR instead of AND, the click falling back to the member-level key set, a member-set focus applied without its key-set term, and a member set applied to part of a tile that reads intake. All 28 are caught.
- `node shots.js [out-dir]`: screenshots of the strip and a cross-filter at 1440×900 and 1280×800.
