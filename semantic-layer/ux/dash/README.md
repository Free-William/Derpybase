# Dashboard slicers and click-to-cross-filter (`dash.js`, `dash.css`)

DERPYBase Studio's Dashboard tab gets the two interactions Tableau and Power BI users reach for first: slicers above the tiles, and clicking a chart to filter the rest of the page. Both are built on what Studio already had. A slicer is one more predefined filter. A click is the page's existing cross-filter, which is a key-set term on the tall side. Nothing computes a number a new way.

## Slicers

The strip above the tiles holds one slicer per dimension. **+ Slicer** lists the dimensions you can slice by (Payer, Month, Calendar year, Plan or aid category, Age band, Sex, Coverage overlap, Specialty, Billing provider, Bill kind, Claim status, Settlement rule, Diagnosis), and each one says how many tiles can use it before you add it. Categorical dimensions open a searchable list of values. Month and Calendar year open a range, with a strip of months that shows the span (incomplete months are hatched, as elsewhere in Studio). A slicer with nothing picked filters nothing and reads "All".

A slicer on a dimension becomes a `FILT` entry like "Mature months only", applied to every fact that dimension reaches in `DIM`. A tile honours it only when the dimension reaches **every** fact its measures read. That is the same rule `dimOK()` uses for Build. If it doesn't, the tile isn't filtered at all and says so on a badge, for example "⊘ Not filtered by Specialty: member months don't carry it". It isn't filtered halfway, because PMPM filtered on its claims side and not its member-months side would be a wrong number that looks right. A tile that is filtered says by what. The rule is that **a tile is either fully filtered or untouched**: nothing it shows is filtered while something beside it isn't. Two cases need a choice:

- A slicer that reaches the settled claims but not the held chains (Plan, Age band, Sex). The claims are filtered, and the tile's held count and its partial flags are **not shown**, rather than shown unfiltered: "⏸ 3 held" beside Plan-filtered numbers would be every plan's held chains. A badge says "⏸ held count not shown: held chains don’t carry Plan", the tile meta says "held count withheld", and the receipt says why. A slicer that reaches the held chains too (Payer, Month) filters them with the claims, and the count stays.
- A tile with no measure a slicer could filter says "⊘ Not filtered by Specialty: it has no measure to filter".

A slicer counts as active for a tile at that tile's own knowledge cutoff: a Month range covering every month a CUT-2024-YE tile knows filters nothing there, so that tile is untouched and has no badge, while a CUT-FINAL tile beside it is filtered. The value lists offer the values of every cutoff the dashboard's tiles use. The strip counts how many tiles are filtered and how many can't use a slicer. Each tile's routing receipt gets a "Dashboard" row that names the slicers and the cross-filter.

When the slicers leave a tile with no rows, the tile says "No eligible result" and names the filters. It never draws an empty shape or an "All · 0" block. Cells that have no eligible result after filtering keep the engine's no-result state (the hollow ring under the plot, "no eligible result" in a table), never a zero.

Slicers live in `state.slicers`. They survive re-renders, trips to Build, and tile replays. They don't apply on the Build tab; **Edit** on a tile opens the tile as it was saved.

## Click a chart to cross-filter

Clicking a mark that stands for a member cross-filters the other tiles by that member. That covers bars, line and scatter points, heatmap cells (by their row), treemap blocks, waterfall bars, Sankey nodes, donut slices, icicle blocks and table cells. The chart engine already puts `data-cfd` and `data-cfv` on its marks in tiles. `dash.js` adds the same attributes to donut slices and icicle blocks, which keep their own renderers in `app.html`. A test checks that each slice and block carries the member its own tooltip names.

- The click sets `state.dashFocus`, the cross-filter table cells already used. The other tiles keep only members with that value. It's one key-set term, so tiles at different grains stay consistent.
- The source tile isn't filtered by its own pick. It keeps every mark, outlines the picked ones and dims the rest, like Tableau's highlight action and Power BI's cross-highlight. In an icicle, a specialty's providers stay lit with it. In a Sankey, the flows through a picked node stay lit.
- Ctrl-click (⌘-click on a Mac) adds a value and widens with OR. Ctrl-clicking a picked value takes it out. Clicking the only picked value again clears it.
- **Esc** or **Clear** resets.
- A tile that reads intake rows isn't cross-filtered at all, not even on its other measures, because intake rows carry no member key and a tile with paid and raw paid would otherwise be filtered halfway. It mirrors the slicer rule, and its badge says "⊘ Intake rows aren’t cross-filtered: they carry no member key, so this tile isn’t cross-filtered".

The cross-filter is member-level, as it was before this change. "Payer = Heronwood" keeps the members who had Heronwood coverage, so a Bluebonnet row can remain for a member who had both. The note above the tiles says so. A slicer is row-level: Payer = Heronwood keeps Heronwood rows only.

## Keyboard and screen readers

Every slicer chip, its remove button and **+ Slicer** are tab stops. In a value list, the search box takes typing and ArrowDown moves into the list. In the list, arrows move, Home and End jump, and Space or Enter toggles a value. Escape closes the popover and puts focus back on the chip. Range slicers use two native selects. In a tile, table cells that cross-filter are tab stops, and Enter or Space picks one (Ctrl adds). A chart is one tab stop, as before: arrows walk its marks, and Enter or Space on the focused mark cross-filters. Donut slices, icicle blocks and Sankey nodes are tab stops of their own. Slicer changes and cross-filters are announced in a polite live region, including which tiles couldn't use a slicer.

## How Tableau and Power BI do the same

| | Tableau | Power BI | Studio |
|---|---|---|---|
| Slicer | A filter card, applied to selected worksheets or to all that use the data source | A slicer visual (list, dropdown or between) | A slicer strip above the tiles |
| A visual the slicer can't reach | A filter applies to the worksheets you choose. A sheet whose data can't take the field isn't filtered, and the sheet doesn't show why | The visual isn't filtered if no relationship reaches it. "Edit interactions" sets filter, highlight or none per visual, with no reason shown | The tile keeps its numbers and its badge names the facts that don't carry the dimension, read from the same join graph as `dimOK()` |
| A slicer that reaches one side of a ratio | Depends on the relationship model | Depends on the model and filter direction | Refused for the whole tile, and the badge says why |
| Click to filter | A filter action on select | Cross-filter between visuals | A key-set term, so tiles at different grains agree |
| The source visual | A highlight action dims the rest | Cross-highlight dims the rest | Outlines the pick and dims the rest |
| Add to the selection | Ctrl-click | Ctrl-click | Ctrl or ⌘-click (OR) |
| Clear | Click the mark again, or empty space | Click the mark again, or empty space | Click the only picked mark again, Esc, or Clear (clicking empty space does nothing yet) |

Suggested `DViz.NATIVE` feature entries for the integrator: `slicer` (native in both: a filter card, a slicer visual), `slicer_range` (native in both: a range of dates filter, a between slicer), `cross_filter` (native in both: a filter action, a cross-filter interaction), `cross_highlight` (native in both: a highlight action, cross-highlight), and `slicer_reach` (drawn in both: neither tool tells you on the visual that a slicer can't reach it, or why).

## How it hooks in

`dash.js` runs after `app.html`'s script and the snap modules. Like `snap.js`, it wraps page globals instead of editing them:

- `withSpec` (each tile's query gets the slicers it can honour and the cross-filter, unless it's the source);
- `evalKeyset` and `ksText` (the key set intersected with the OR of the picked values);
- `runQuery` and `receiptHTML` (the steps and receipt name the dashboard's filters);
- `tileBody` (the empty-tile message);
- `renderDash` (the strip, the badges, the highlight and the keyboard attributes);
- `vizPie` and `vizTree` (member attributes on slices and blocks).

`embed.py` puts it into `studio.html` from two placeholders. The `app.html` change is those two placeholders. `viz.js` isn't touched.

## Tests

- `node test_dash.js [studio.html]`: 74 checks in Chromium on the built page and the real draft store, each with a known-bad case. A Payer slicer gives exactly the sums over the store rows, and exactly what Build gives with "Medicare Advantage only". A tile that can't use a Specialty slicer keeps every number and shows the badge, while a tile that can use it changes. Reach agrees with `DIM` for every tile. Under Plan = PREG, months with member months but no paid claims carry the no-result state and are never drawn as $0. A tile left with no rows says so. A month range keeps exactly the months in range. The cross-filter from the Heronwood bar equals the one from the Heronwood table cell, from the donut slice, and from Build with the key-set term. Ctrl-click equals Build with an OR. The source tile dims the others and isn't filtered itself. Esc and Clear reset. Also covered: the keyboard path from **+ Slicer** to a picked value and back, the live region, Enter on cells and chart marks, and slicers surviving re-renders and a tile replay. Fully filtered or untouched: under a Plan slicer a claims tile shows no held count and no partial flag and says why (known-bad: unsliced, and under a Payer slicer, it shows them); a tile with paid and raw paid keeps every number under a cross-filter (known-bad: a tile without intake changes); a tile with no measure says so; a Month range over every month a CUT-2024-YE tile knows leaves it untouched (known-bad: a CUT-FINAL tile is filtered).
- `node mutations.js [studio.html]`: breaks one rule at a time and checks that `test_dash.js` fails. Examples: a slicer ignored without a badge, a slicer applied to a tile it only half reaches, a missing badge, an undimmed or self-filtered source, Ctrl-click replacing instead of adding, OR turned into one value, Esc doing nothing, an empty tile drawn as a shape, a range dropping its first month, a silent live region, donut slices with the wrong member, Space doing nothing, a receipt without the dashboard row, a slicer leaking into Build, a table cell bypassing the shared cross-filter, Enter doing nothing, and an icicle's children not lit with their parent, the unfiltered held count left beside Plan-filtered claims, its badge missing, a cross-filter applied to part of a tile that reads intake, an empty "don't carry it" list, and slicer activity read from the Build tab's cutoff. All 23 are caught.
- `node shots.js [out-dir]`: screenshots of the strip and a cross-filter at 1440×900 and 1280×800.
