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

Marks today: line, area, bars (stacked, grouped or nested), combo (two axes when the units differ, one when they match), scatter and bubble, heatmap (with a small-cell guard), KPI cards (they compare complete periods only), box and strip, histogram, treemap, waterfall. Studio adds donut, tree, Sankey (including the time-layered one) and the network, which keep their own renderers; their data now goes through the same state checks.

## Calculations by meaning (`DViz.calc`)

Percent of total, running total, change vs previous, % change vs previous, change vs same period last year, year to date, rolling 3 and 12 periods, rank. These are computed in the browser from governed cells until K5 moves them into the kernel. The refusals are known-bad cases in `test_viz.js`: percent of total of a ratio, a running total of a ratio or of a balance, and a period comparison with no ordered axis. A comparison that touches an incomplete month is flagged `immature` and hatched. A running total carries `partial` forward from the first held period. Running, year-to-date and rolling totals are marked `cumulative`, so treemaps and waterfalls refuse them (they'd count the same money twice). Top N keeps ties at the cut, never applies to an ordered axis, and sums the rest into "Other" only for additive measures; Other can't be drilled, because it isn't one member.

## What every chart gets

One cue per state: an incomplete period is hatched; partial (held chains not counted) is a ⏸ badge on the mark, with dotted line segments through it; no result is a hollow ring in a strip under the plot, never on the zero line; a comparison against an incomplete period is dotted. Compact axis numbers ($1.5K), data labels on request, and text set in `style` so the stylesheet can't override its colour. Reference lines (an average or median over complete periods only, a middle-half band, a target) and a ghost at a prior cutoff. A summary `aria-label`, a role and label on every mark, one tab stop with arrow-key navigation and a live region, and a data table behind every chart. CSV export with a state, held count, numerator and denominator per measure, plus the receipt. SVG and PNG with the receipt as a footer. GEXF (Gephi) and GraphML (Cytoscape desktop, yEd) for graph views. A replay ("build it in front of me") that draws marks in recorded order. For belief over time, that means one knowledge cutoff after another.

## Target: Advanced, Tableau native, Power BI native

Studio has one interface with every feature, plus a target setting (Will, 2026-12-03). `DViz.NATIVE` lists every view, calculation and feature with a level per tool:

- `native`: built into the tool;
- `extension`: available only as an official viz extension or an AppSource custom visual, such as Sankey in both tools or box plots in Power BI;
- `drawn`: only DERPYBase draws it, such as the network, tree blocks, the prior-cutoff ghost, the replay and the result-state cues.

Each entry also has a note on how that tool would build it, and a `needs` list: `rows`, `row_level`, `cutoffs`, `prior_cutoff` or `holds`. The in-tool plugin uses `needs` to tell whether a view can be drawn from the flat table a Tableau worksheet or Power BI visual hands over.

`DViz.options(F, S, {target})` greys what the target lacks and gives the reason. `DViz.render(F, S, {target})` refuses it, drops the ghost and the replay, and always keeps the result states. `DViz.fromRows(rows, {dims, meas, stateCol, heldCol})` builds a frame from plain rows and reads the state words the BI measures return. The engine builds no HTML strings for the DOM, which Power BI's visual lint requires. This is the single list. The exporters and the plugin read it rather than keep their own.

## Tests

- `node test_viz.js`: the engine's witness checks, each with a known-bad case.
- `node mutations.js`: breaks one rule at a time on purpose; every mutation must be caught.
- `node test_studio_page.js [studio.html]`: the built page in Chromium on the real draft store. It checks that every view draws or refuses with a reason, that no no-result cell is ever drawn filled, that chart and table agree on result states, that the belief chart matches the kernel's `believed()`, and it covers exports, keyboard use, Cytoscape and tiles. Set `AXE_JS` to add an axe-core scan; it isn't run in this repository yet.
- `python ../test_studio_charts.py` runs all of the above, plus the data-level belief check against `pipeline.json`.

## Cytoscape.js

`vendor/cytoscape-3.35.0.min.js` is unmodified from npm (MIT; `vendor/cytoscape-LICENSE.txt`, and the notice stays in the file). It draws only the network view on the Build canvas, using the built-in `cose` force layout. Tiles and thumbnails keep the small SVG ring. Gephi (CDDL or GPL desktop software) is reached by file, not by embedding, under the data-io rule that the licence decides how close an integration goes.
