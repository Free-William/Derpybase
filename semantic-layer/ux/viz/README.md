# Studio's chart engine (`viz.js`)

One renderer for every chart DERPYBase Studio draws. Library-free, except network views, which Cytoscape.js lays out. It runs in the browser (`window.DViz`) and in node, so its rules are tested without a page. `embed.py` puts it into `studio.html` at build time; `app.html` holds only a placeholder.

## The model: a frame of cells with states, not "dimensions and measures"

Tableau's Show Me and Power BI's visual picker choose a chart from data types (dimension or measure, discrete or continuous). That's the bar to match, and the engine matches it, but it doesn't copy the model. A chart here reads a **frame**:

- **cells** keyed by any number of dimensions. Each cell carries a value **and its state**: `ok`, `zero` (approved facts that sum to zero), `none` (no eligible fact, never drawn as zero), `partial` (held chains are not in it, with their count), `unknown`, or `immature` (a comparison that leans on an incomplete period);
- **fields** with the semantic properties the store already knows: additivity, ratio of sums, valid time or knowledge time, declared order, parent in a hierarchy, multi-valued;
- optionally **row-level values** (`rowsOf`) for distributions, a **ghost** frame at another cutoff, and **edges** for relational views.

Three sources build frames today:

| Source | Function | What it shows the model can hold |
|---|---|---|
| A star (Studio's drill-across query over facts and conformed dimensions) | `frameOf(Q)` in `app.html` | Stars and dimensional models, stitched across grains |
| Tall entity-attribute-value rows | `DViz.fromTall(rows, {dims, measure})` | Attribute paths like `address.city` become **nested dimensions**. An entity with two values of one attribute belongs to both, so that dimension is marked **multi-valued**, and stacks, slices and percent of total refuse it, because its parts would double count |
| Nodes and edges | `DViz.fromGraph(g)` | Relational views, and the round trip to Gephi and Cytoscape |

The same cells can be laid out on a **nested axis** (`x: [outer, inner]`, drawn with group brackets), split into **small multiples** (`facet`), or carry the **knowledge clock as a dimension** (`__cut`): "belief over time" is a line chart whose series are knowledge cutoffs. Tall rows, nested attributes, stars and graphs all end in the same cell shape, so a view written once works on all of them. That's the room Will asked to keep: tall tables and nested dimensions on attributes alongside regular stars, and node or vector views the incumbents don't have.

## Marks state what they need in semantic terms

Each mark has a `check(frame, spec)` that returns a reason or nothing. Examples: area, treemap and waterfall need an additive measure ("a ratio of sums: its parts don't add up to the whole"), refuse negative values rather than hide them, and refuse multi-valued dimensions. Box and histogram need row-level values, so ratios have nothing to distribute. A line takes ratios. `DViz.options()` returns every mark with its reason, and Studio's picker greys a view and shows that reason. `DViz.suggest()` ranks marks by meaning: a measure over a time dimension suggests a line. An unknown view is refused, never drawn as a table by accident (K3).

Marks today: line, area, spans, bars (stacked, grouped or nested), combo (two axes when the units differ, one when they match), scatter and bubble, heatmap (with a small-cell guard), KPI cards (they compare complete periods only), box and strip, histogram, treemap, waterfall, crosstab and map. Studio adds donut, tree, Sankey (including the time-layered one) and the network, which keep their own renderers; their data now goes through the same state checks.

## Crosstab

The crosstab is a pivot table: dimensions on rows and, optionally, one or two across, with any number of measures. By default the dimension with the fewest values (12 or fewer) goes across; `cols` in the spec, or "Across" in Studio, overrides it. Rows are stepped: a group row carries its subtotal and its children follow, indented. A grand total row and a total column close the table.

Totals and subtotals are computed by each measure's meaning (`DViz.aggregate`), never by adding up what is on screen:

- An additive measure sums the cells that have a value. A cell with no eligible result is absent from the sum, not a zero.
- A ratio of sums, such as PMPM, is recomputed: the numerators and the denominators carried by each cell (`parts`, the same pair the CSV export writes) are summed separately and then divided, times the measure's scale. A cell with member months and no claims has no PMPM of its own, but its member months still count in the total's denominator. If a cell with a value carries no numerator and denominator, the total is refused rather than summed or averaged.
- A total across a multi-valued dimension is refused, because a member with two values would be counted twice. A total across another dimension of the same table is still drawn.
- A calculated, cumulative or ranked measure has no total. A balance has no total across time.
- A held cell makes its totals partial; an incomplete period makes them hatched.

Every cell shows its state with the same cues as the charts: "no result" in grey italics (never 0), a confirmed zero as 0, the ⏸ badge on partial cells, hatching for an incomplete period, a dotted underline for a comparison against one. A refused total reads "n/a", its reason is in the cell's label and tooltip, and each reason is written once under the table. Optional heat shading runs from the lowest to the highest cell within each measure; totals are not shaded.

The table is an ARIA grid with one tab stop. Arrow keys move by cell, Page Up and Page Down by ten rows, Home and End to the ends of a row (with Ctrl, of the grid). Enter or Space on a column header sorts by it (largest first, then smallest first, then the natural order), and so does a click. Siblings move together, children stay with their group, values that are not numbers go last, and the total stays at the bottom. Sorting moves the existing row elements; it builds no HTML. Enter on a cell opens the rows behind it.

## Map, and restricted fields

The map is a filled map by one geographic dimension and one measure. It refuses a dimension that is not geographic ("Payer is not a geographic dimension, so it has no place on a map"), a second dimension, and a geography it has no shapes for.

**What the shapes are.** Only ZIP3 is drawn, and only in New England. Each ZIP3 is a hexagonal tile placed near the area's centre: the unweighted mean of the centres of its ZIP Code Tabulation Areas, snapped to a hex grid and moved at most 11 km to fit. The tiles are not ZIP3 boundaries. State outlines and county lines underneath come from the US Census Bureau's 2017 cartographic boundary files. ZIP3s that fall outside New England, and values such as "(held: sources disagree)", are listed beside the map with their values or states. The invented members are in Massachusetts (ZIP3 010 to 027), Rhode Island (028, 029) and New Hampshire (030), so in this store nothing falls outside New England; the five members whose sources give different ZIPs are listed beside the map as "(held: sources disagree)". `build_store.py` reads a ZIP as five digits: one source's export drops the leading zero (1625 for 01625), so digits are zero-padded back to five, a member's ZIP3 is never picked from sources that disagree, and a member with no ZIP in any source is "(not recorded)".

**What Restricted means.** In the dictionary ZIP3 is marked restricted. ZIP3 has one release rule in `app.html` (`RELEASE`): it is shown only as aggregates with small cells suppressed. The crosstab and the map read it that way; every other chart refuses it. The engine enforces the same thing on its own: any view other than those two refuses a restricted dimension, a calculation over one is refused, and a restricted dimension with no small-cell rule, or without a member count per cell, is refused too.

The paths `app.html` draws outside the engine go through the same rule (`supOf(Q)`, which runs `DViz.suppress` exactly as the crosstab does, with no complementary cells):

- the Build table and a tile's table mask ZIP3 labels as •••, write a small cell as "suppressed · <11" (never its value), and withhold the total with the reason;
- the drill behind a ZIP3 number is refused ("ZIP3 is restricted: no drill to member rows"), and its header masks the label;
- when suppression hid any cell, the held count is withheld everywhere it would be written (the receipt, the routing receipt, the tile meta, the table's held row and footer): "held chains kept out of totals (count withheld: small cells are suppressed)". Otherwise the held total minus the visible cells' held counts would give a suppressed cell's held chains back. The steps also leave out the row and member counts after filters, which equal a suppressed cell's size when it is the only cell;
- a question with ZIP3 shows no comparison against another cutoff in the table, because the change would give a cell suppressed at one cutoff away.

**The small-cell rule (`DViz.suppress`).** k is 11 members, following the CMS cell-size suppression policy (no cell of 1 to 10 people). Studio counts distinct members per cell when a restricted dimension is in the question. A cell with fewer than 11 members behind it is suppressed if it has a value or any member at all: its value, numerator, denominator, held count and member count are removed, it can't be drilled to member rows, and it is drawn as a grey hatched tile marked "<11" (in the crosstab, "suppressed"), never as zero or as a shade. The CSV writes it blank with the state `suppressed`. No ZIP3 area of any size can be drilled, because the rows behind it would name its members.

A total must not let anyone subtract their way back to a suppressed cell. The two views do this in different ways:

- The map shows a total, so it applies complementary suppression: it hides more areas, smallest first, until the hidden areas are at least two and hold at least 11 members together. Those areas are marked "hidden". If there is nothing left to hide behind, the total is withheld with the reason.
- The crosstab refuses any total or subtotal that contains a suppressed cell, with the reason.

**This is presentation-level suppression, not a security control.** The whole store ships inside the page, so anyone with the file can read every member's ZIP3 from it. What Studio shows is what a governed release would look like; a real deployment enforces the rule in the server's read layer and sends the browser only suppressed aggregates. Suppression is also per view: differencing two questions with different filters is not guarded in general, which is a known weakness of cell suppression. One such path is closed: the key set's own member counts (its size, each step's count, each value's count in the pickers, the receipt's K2 and K3, and the "give N member keys" step) read "<11" for any count from 1 to 10 (`kCount`, k = `DViz.SUPPRESS_K`), always, and a key set that small doesn't list its member keys. Before, key set plan = ABD showed 3 members, all in one suppressed ZIP3 cell, so beside a ZIP3 crosstab it gave the cell's size away.

## Calculations by meaning (`DViz.calc`)

Percent of total, running total, change vs previous, % change vs previous, change vs same period last year, year to date, rolling 3 and 12 periods, rank. These are computed in the browser from governed cells until K5 moves them into the kernel. The refusals are known-bad cases in `test_viz.js`: percent of total of a ratio, a running total of a ratio or of a balance, and a period comparison with no ordered axis. A comparison that touches an incomplete month is flagged `immature` and hatched. A running total carries `partial` forward from the first held period. Running, year-to-date and rolling totals are marked `cumulative`, so treemaps and waterfalls refuse them (they'd count the same money twice). Top N keeps ties at the cut, never applies to an ordered axis, and sums the rest into "Other" only for additive measures; Other can't be drilled, because it isn't one member.

## What every chart gets

One cue per state: an incomplete period is hatched; partial (held chains not counted) is a ⏸ badge on the mark, with dotted line segments through it; no result is a hollow ring in a strip under the plot, never on the zero line; a comparison against an incomplete period is dotted. Compact axis numbers ($1.5K), data labels on request, and text set in `style` so the stylesheet can't override its colour. Reference lines (an average or median over complete periods only, a middle-half band, a target) and a ghost at a prior cutoff. A summary `aria-label`, a role and label on every mark, one tab stop with arrow-key navigation and a live region, and a data table behind every chart. CSV export with a state, held count, numerator and denominator per measure, plus the receipt. SVG and PNG with the receipt as a footer. GEXF (Gephi) and GraphML (Cytoscape desktop, yEd) for graph views. A replay ("build it in front of me") that draws marks in recorded order. For belief over time, that means one knowledge cutoff after another.

## Spans, a fixed axis, marks you can work, and a chart that stays put

These four came from Groovy Loft, a music studio built on the engine, which wrote down every "no" it got. They are general: none of them knows about music.

**Spans (`mark: 'span'`).** One bar per row from a start to an end, on a lane per value of a dimension: a Gantt bar, a hospital stay, a clip on a track. It needs one dimension for the lanes (`x`) and exactly two measures, the start and the end (`y: [start, end]`). A second dimension colours the spans (`color`); any others stay on the row, so two spans can share a lane. It is refused in words without both measures, without a lane, with panels, when a span ends before it starts, and when no row has both a start and an end. Tableau draws it natively (a Gantt bar); Power BI needs a custom visual.

**A fixed axis (`domain`).** `domain: {y: [lo, hi]}` holds the value axis of bars, lines, areas and combos; `domain: {x: [lo, hi]}` holds the axis of a span chart. Without it the axis is fitted to the data, as before. A range that is not two rising numbers is refused in words. There is still no logarithmic axis.

**Marks you can work (`DViz.editable(el, res, options)`).** A plain bar is dragged by its top to change its measure. A span is dragged sideways to move it, and by either end to stretch it. The engine never writes a row: it reports what the mark would become, in data terms, and the caller owns the rows.

- `step` snaps the value (1 for spans unless given); `min` and `max` limit it (the axis by default).
- `onLive(e)` is called as the mark moves, `onCommit(e)` once when it is let go, `onCancel(e)` when Escape ends a drag. If `onCommit` returns `false` the mark goes back and shakes (an outline, with reduced motion).
- `can(e)` returning `false` leaves a mark unworkable.
- `e` is `{type: 'bar' | 'span', part: 'value' | 'move' | 'start' | 'end', key, kv, values, from}`: the cell's key and dimension values, the new value per measure and the old one.
- Keyboard: arrows pick a mark as before; Shift + arrows change the picked mark by one step (Page Up and Page Down by ten). For a span, Shift + Left or Right moves it and Alt + Shift + Left or Right moves its end. Each press is one commit.
- Not workable: stacked bars (a segment's top is not its value), combo bars, ranks and calculated measures, points on a line, heat cells.

**A chart that stays put (`DViz.mount(el, frame, spec, ctx, handlers)`).** Draws into `el` and returns `{res, update(frame, spec)}`. `update` draws new rows in the same place: `el` stays, the drawing inside is swapped in one step with no entrance animation, the focused mark keeps focus, and an update that arrives while a mark is being dragged waits until it is let go. `handlers` are `DViz.wire`'s, plus `edit` for `DViz.editable`'s options. A refused view leaves its reason in `el`. The drawing is still rebuilt as text on each update, so this is for a fader's pace, not for 60 frames a second.

Tests: section 16 of `test_viz.js` (rules and geometry, in node) and `modules/groovy/loft/views/test_insight.js` (dragging, keyboard, refusal and update, in Chromium).

## Target: Advanced, Tableau native, Power BI native

Studio has one interface with every feature, plus a target setting (Will, 2026-12-03). `DViz.NATIVE` lists every view, calculation and feature with a level per tool:

- `native`: built into the tool;
- `extension`: available only as an official viz extension or an AppSource custom visual, such as Sankey in both tools or box plots in Power BI;
- `drawn`: only DERPYBase draws it, such as the network, tree blocks, the prior-cutoff ghost, the replay and the result-state cues.

Each entry also has a note on how that tool would build it, and a `needs` list: `rows`, `row_level`, `cutoffs`, `prior_cutoff`, `holds` or `geometry` (shapes the tool doesn't have, which the plugin must supply). The in-tool plugin uses `needs` to tell whether a view can be drawn from the flat table a Tableau worksheet or Power BI visual hands over.

`DViz.options(F, S, {target})` greys what the target lacks and gives the reason. `DViz.render(F, S, {target})` refuses it, drops the ghost and the replay, and always keeps the result states. `DViz.fromRows(rows, {dims, meas, stateCol, heldCol})` builds a frame from plain rows and reads the state words the BI measures return. The engine builds no HTML strings for the DOM, which Power BI's visual lint requires. This is the single list. The exporters and the plugin read it rather than keep their own.

The crosstab is native in both tools: a Tableau text table with totals, and a Power BI matrix. Both recompute a ratio at the total only when it is defined as an aggregate calculation or a DAX measure over sums. The map is native in both with a caveat. Tableau draws filled maps, but ZIP3 is not one of its built-in geographic roles, so it needs a spatial file of ZIP3 shapes. Power BI's filled map geocodes with Bing, which Microsoft lists as scheduled for deprecation in favour of Azure Maps, and it doesn't know ZIP3; its shape map takes a custom TopoJSON but was still a preview feature when we checked on 2026-12-04. Small-cell suppression (`feature.suppress`) is drawn: neither tool has it built in.

## Tests

- `node test_viz.js`: the engine's witness checks, each with a known-bad case.
- `node mutations.js`: breaks one rule at a time on purpose; every mutation must be caught.
- `node test_studio_page.js [studio.html]`: the built page in Chromium on the real draft store. It checks that every view draws or refuses with a reason, that no no-result cell is ever drawn filled, that chart and table agree on result states, that the belief chart matches the kernel's `believed()`, and it covers exports, keyboard use, Cytoscape and tiles. For the crosstab it checks that the PMPM grand total equals the store's total paid over total member months (and not a sum or mean of cells), the grid keyboard and header sort; for the map, that every ZIP3 area under 11 members is suppressed, no area can be drilled, the plain table still masks ZIP3, and a non-geographic dimension is greyed with the reason. Both views are also drawn as dashboard tiles. Set `AXE_JS` to add an axe-core scan; it isn't run in this repository yet.
- `node test_restricted.js [studio.html]`: ZIP3 through every path drawn outside the engine, in Chromium on the real store, each check with a known-bad case run with the rule switched off in the page. The Build table and a pinned ZIP3 tile (as a table, and as a refused chart that falls back to one) show no value of a cell under 11 members and no clear ZIP3, and withhold the total; the drill is refused; under key set plan = ABD at CUT-2025-H1 (one ZIP3 cell, suppressed, with a held chain) no receipt, step, table row, footer or tile meta gives a held count or the cell's size; the key set's own member counts read "<11" there (known-bad: printed as they are, they show the key set's size, 3); and no member's ZIP3 falls outside New England.
- `node mutations_restricted.js [studio.html]`: breaks those rules one at a time in a copy of the page; every mutation must be caught.
- `python ../test_studio_charts.py` runs all of the above, plus the data-level belief check against `pipeline.json`.

## Vendored geometry

`vendor/geo-new-england.js` (27 KB) is generated by `geo_extract.js` from two npm packages, unpacked by hand and not kept in the repository: `us-atlas` 3.0.1 (ISC; `vendor/us-atlas-LICENSE.txt`), the Census Bureau's 2017 cartographic boundary files as TopoJSON, and `us-zips` 2022.9.1 (MIT; `vendor/us-zips-LICENSE.txt`), the centre of every ZIP Code Tabulation Area. The boundary files and the ZCTA centres are US government works in the public domain. The projection is equirectangular, with distances east-west scaled by the cosine of 42.5°, in kilometres; over New England that is close enough for context, and it is not an equal-area projection. `embed.py` puts the file into `studio.html` just before `viz.js`, which reads it as `window.DVIZ_GEO` (in node, set `DViz.GEO`).

## Cytoscape.js

`vendor/cytoscape-3.35.0.min.js` is unmodified from npm (MIT; `vendor/cytoscape-LICENSE.txt`, and the notice stays in the file). It draws only the network view on the Build canvas, using the built-in `cose` force layout. Tiles and thumbnails keep the small SVG ring. Gephi (CDDL or GPL desktop software) is reached by file, not by embedding, under the data-io rule that the licence decides how close an integration goes.

### Which marks can write back

Bars, spans and row-defined drag marks share one edit rule. The key must be unique in the input frame and each edited measure must have one contributing row. A computed view, an Other group or conflicting membership evidence makes the mark read-only. The tooltip and accessible label explain the refusal. For spans this applies to both ends, even when only one end is moving.

Use `DV.fromRows` for individual records. For pre-aggregated input use `DV.frame` and provide the underlying count in `cell.rowCount` or per measure in `cell.n[measure]`. Missing counts leave the mark read-only. A caller that supplies an already summed record as an individual row discards the evidence this check needs. The caller still owns the final lookup and write.
