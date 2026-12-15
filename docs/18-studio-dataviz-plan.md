# Studio's own charts: a plan to close the gap with Tableau and Power BI, and go further where the architecture allows (draft plan)

> **Status: Waves 1 and 2 built in the browser (2026-12-03, section 13); Waves 3 to 5 and the kernel track are still a plan.** Comparisons below were written before the build and are left as written; section 13 says what changed. Comparisons with Tableau and Power BI are readings of their public documentation and 2026 release notes (sources at the end), not tests. Under the repository's rule on comparative claims (AGENTS.md), "pass" is our human's goal and a target with gates (section 8), not a result. Every "they can't" below means "they don't enforce it from metadata by default", read from documentation.
>
> **Scope.** Studio's data visualization: chart types, encodings, analytics, interaction, AI authoring, dashboards and delivery. Out of scope: performance (the steward's work), and the end-to-end UX pass running in another thread. Where the two touch, this plan names the seam and stops.

## 0. What our human asked for

Our human, 2026-12-02: "Let's also plan on improving the heck out of our own data visualization options because we're clearly poised to pass up Tableau and PowerBi on more than just semantic layer."

## 1. The short version

**Where the architecture could take us somewhere different.** Studio's charts can know things a Tableau or Power BI chart only knows if a person sets it up, because every value in the store carries its origin, approval, two clocks and holds, and the semantic layer is rows with additivity, grain, hierarchy and period anchors. So Studio can already refuse a chart that would mislead and say why, show the rows behind any number, compare what we knew at two cutoffs, cross-filter by key sets that stay consistent across grains, draw a time-layered Sankey, and show what survives an export. Those come from the architecture rather than from chart features. Whether people find them better is untested (gate V3).

**Where we're far behind, honestly.** Studio draws six views (table, stacked or grouped bars, donut, icicle tree, Sankey, node graph). It has **no line chart**, no scatter, no histogram or box plot, no heatmap view, no small multiples on the Build canvas, no combo or dual axis, no reference lines, trend lines or forecasts, no running totals or percent-of-total, no parameters, no maps, no annotations, no image or PDF export, no keyboard or screen-reader access (a grep of `app.html` finds no `aria-`, `role=` or `tabindex`), no dark mode, and a scripted rather than real AI. Tableau's Show Me alone offers about two dozen chart types. Both tools also let analysts write their own calculations (Tableau calculated fields and LOD expressions, DAX), build sets, groups and bins, export to Excel, schedule reports, and embed; both have decades of polish, large ecosystems and millions of users. And Studio's charts don't yet run through the kernel's gate at all (section 2).

**The move.** Don't chase their chart catalogue one chart at a time. Make **a chart a governed request**: a small viz spec that compiles through the same `plan()` gate as a table, so every chart type we add inherits refusals, result states, holds, two clocks, key sets, receipts, synthetic preview and export survival for free. Then close the table-stakes gaps quickly on that foundation, and spend the rest of the effort on charts only this architecture can draw.

**Build order** (section 7), changed after review to put a line chart in front of people first: Wave 1 fixes the result-state defect and ships line and area charts, everyday calculations, reference lines, CSV and image export and a "belief over time" chart beside the line chart, on a thin shared renderer → Wave 2 the rest of the table stakes (scatter, heatmap, small multiples, KPI cards, distributions, user-authored calculations, top N) → Wave 3 the charts only this architecture can draw → Wave 4 real AI authoring → Wave 5 delivery. Underneath runs a kernel track (K1 to K6): getting Studio's queries served by the kernel's `plan()`, which is real new work, not a rename.

## 2. What Studio draws today

Read from `semantic-layer/ux/app.html` (PR 8's Studio) and the pipeline and architecture pages (PRs 10 and 12).

| Area | Today |
|---|---|
| **Views on the Build canvas** | Table; stacked bars (grouped when the measure is a ratio); donut; icicle tree (climbs a declared hierarchy automatically); Sankey, including the time-layered Sankey with sheets at rest and a wheel through time; node graph. `vizOptions()` enables each only when the query's shape and additivity allow it, and says why when it doesn't |
| **Model map** | Graph with swimlanes, live bus matrix, sources side by side (small multiples), lineage Sankey |
| **Pipeline and architecture pages** | Two-clocks chart with immature months hatched, runout triangle, coverage calendar (person × month), gate Sankeys, the animated hourglass |
| **Encodings** | Payer hue means source; single-red value heat for stakes; lightness and hatching for trust; ring and stripes for the Finance and Care layers |
| **Interaction** | Visual tooltips (charts inside tooltips); click any number for its rows; compare two knowledge clocks; cross-filter on table rows and Sankey nodes; hover links from fields to tiles; command palette; undo and redo |
| **AI** | Scripted agent that works the real field list and shelves, with a pointer, a step log, Ops and Replay |
| **Delivery** | Dashboards of pinned tiles; Power BI and Tableau export with a "See what survives" panel (PR 9) |
| **Rendering** | Hand-written SVG strings, one file, no chart library |
| **Which planner answers** | Studio's own JavaScript `plan()` and `runQuery` over `store.json` in the browser (app.html, around line 935). `studio_bridge.py` sends only the dictionary through the kernel's gate; the kernel's `plan()` never answers a Studio query today |

**Defects found while reading.** `vizData()` turns a missing value into zero (`val(Q, add, r.k) || 0`, app.html line 1593). The canvas table and table tiles keep Codex 929's three result states ("no eligible result", "confirmed 0", "partial · ⏸n"), but every chart view and every chart tile goes through `vizData` and loses them: a cell with no eligible result, or a ratio with a zero denominator, is drawn as a zero-height bar. The code-grounded review found more in the same function:
- only the first additive measure is drawn; others on the canvas are dropped without a word;
- rows with a missing dimension value are dropped;
- `Q.heldBy` is ignored, so a partial subtotal draws as a full bar;
- donut, Sankey and graph clamp negatives to zero, so negative adjustments vanish;
- the one-dimension tree climb lets a child's last-seen parent win, where the kernel would hold a child with two parents;
- the tree view is enabled for any two dimensions, which the kernel's Q2 would refuse as "not a hierarchy".

The kernel's own `_graph()` has the same zero-for-missing pattern (`w = r[measure] or 0`). These are fixed first (Wave 1.1), because every new chart would copy them.

## 3. The honest gap table

> **Superseded (2026-12-15).** Much of this table is now built. The current comparison, with a proof for every claim, is [the BI parity scorecard](../modules/bi-parity/SCORECARD.md). The table below is kept as the plan it was.

**Studio**: ✓ has it, ◐ partly, ✗ doesn't. **Them**: what Tableau and Power BI offer, from documentation and our general knowledge of the tools, not tested. Items marked † come from 2026 release notes (sources at the end) and are the vendors' own descriptions.

| Capability | Studio | Tableau and Power BI | Notes |
|---|---|---|---|
| Line and area charts | ✗ | ✓ both, core | The most-used chart in BI. Our pipeline page's two-clocks chart is a line chart in all but name |
| Scatter and bubble | ✗ | ✓ both | |
| Heatmap or highlight table | ◐ | ✓ both | Value heat in table cells and a runout triangle, not a heatmap view |
| Histogram, box plot, distributions | ✗ | Tableau ✓ (bins, box plot); Power BI binning, box plot via custom visuals | Per-row quartiles already live in measure tooltips |
| Small multiples / trellis | ◐ | ✓ both | Only in the model map |
| Combo and dual axis | ✗ | ✓ both | |
| Treemap, waterfall, funnel, gauge | ◐ | Power BI ✓ all native; Tableau treemap native, waterfall and gauge built from other marks; radial charts† (2026.2) | We have the icicle |
| KPI cards, metrics, goals | ◐ | ✓ Power BI cards and metrics; Tableau Pulse and metric cards, dynamic goals† | KPI tiles exist on the pipeline page only |
| Maps | ✗ | ✓ both (Azure Maps; Tableau mixed geometry† and drive-time areas†) | No stage-A input carries geography, so there's nothing to map yet |
| Reference lines, bands, error bars | ✗ | ✓ both | |
| Trend lines, forecasts, clustering, anomalies | ✗ | ✓ both | We'd add these only with an honest uncertainty story (section 6) |
| Quick calculations on the view (percent of total, running total, rank, period over period) | ✗ | ✓ Tableau table calcs; Power BI visual calculations | We have "compare two knowledge clocks", nothing else |
| Fixed-grain aggregates across grains | ✗ | ✓ Tableau LOD expressions (FIXED, INCLUDE, EXCLUDE); DAX with CALCULATE | Analysts lean on these daily. A governed equivalent belongs in the formula studio |
| User-authored calculations | ◐ | ✓ Tableau calculated fields; DAX measures | Studio's formula studio has a deliberately small typed vocabulary (spec 5), with checks and Propose |
| Sets, groups, bins built by the user | ◐ | ✓ both | Key sets are Boolean sets on members; no groups or bins |
| Parameters, what-if | ✗ | ✓ both | |
| Actions: filter, highlight, set, parameter, URL | ◐ | ✓ both; Power BI cross-highlights by default | We filter by key set on table rows and Sankey nodes only |
| Drill down, drill through, see the records | ◐ | ✓ both (Tableau View Data; Power BI drill through, See records) | Our rows-behind-a-number panel is comparable, and adds held chains and rules. No drill path across views |
| Explain a change (Explain Data, decomposition tree, key influencers) | ✗ | ✓ both | |
| Top N, sort control, conditional formatting | ◐ | ✓ both | Value heat and curated sort only |
| Annotations | ✗ | ✓ both | |
| Dashboards: free layout, containers, mobile layout | ◐ | ✓ both | Pinned tiles and a phone layout (doc 13, section 5c); no free layout |
| Stories, bookmarks | ✗ | ✓ both | Replay is the seed of something different (section 6) |
| AI builds visuals | ◐ scripted | ✓ Power BI Copilot (report pages, visuals, DAX, narratives; in Desktop, the service and mobile†); Tableau Agent (beta†) and Tableau Studio (GA November 2026†) | Ours acts through the UX visibly; theirs is real and ours isn't yet |
| Natural-language Q&A, AI narratives | ✗ | ✓ Power BI Q&A and narrative visual; Tableau Agent, dashboard narratives (beta†) | Ours could cite rows for every sentence (section 6) |
| Export: CSV and Excel from a visual, image, PDF, SVG | ✗ | ✓ both (Analyze in Excel; Tableau SVG download†) | We export models to the tools, not data or pictures |
| Subscriptions, alerts, paginated reports | ✗ | ✓ both | |
| Row-level security, audiences | ◐ | ✓ both | Restricted fields are masked; one internal audience (doc 13 follow-up 17) |
| Embedding | ✗ | ✓ both | |
| Accessibility | ✗ | Mature in both: keyboard navigation, screen readers, alt text, show as table, high contrast; Tableau keyboard-only authoring† | Studio is at zero |
| Theming, dark mode | ✗ | ✓ Power BI JSON themes; Tableau formatting, dark mode for viewing coming† | |
| Certified data sources, endorsement, versioning | ◐ | ✓ both | Approval is a row on every definition; there is no publishing flow for charts |
| Custom visuals ecosystem | ✗ | ✓ AppSource, Tableau viz extensions | We won't build a marketplace (section 9) |
| Scale of marks | unknown | used at volume | Rendering at volume is the steward's performance work; the plan only keeps the renderer replaceable |

**A naming collision to know about.** Per Tableau's November 2026 release notes, **Tableau Studio** (agentic authoring with Tableau Agent and Tableau Skills) is generally available. "DERPYBase Studio" predates it in this repository, but anyone comparing the two will meet the clash, and the vendor's name may be a trademark. Our human decided to keep the name (section 10).

## 4. What the architecture could give charts

Tableau's Show Me picks a chart from data types (dimension or measure, discrete or continuous, date or not). Power BI's visual picker works similarly. Both tools can handle semi-additive measures, incomplete periods and snapshots, but a person sets each of those up (DAX patterns, relative-date filters, "ignore last N periods", snapshot tables). DERPYBase stores those properties as rows, so a chart could apply them by default:

| What the store knows | What a chart can do with it | Today |
|---|---|---|
| **Additivity** (`local.sem.additivity`) | Refuse stacks, slices, trees and flows of ratios and distinct counts, with the reason; total ratios as a ratio of sums | ◐ Studio's browser checks for its six views; the kernel checks only tree and flow |
| **Grain and period anchor** | Pick the right time axis; refuse a measure on a dimension it has no grain for (PMPM by provider) | ✓ in Studio's table |
| **Maturity** (R-LAG-90) | Hatch or grey incomplete periods on any time axis; open on the latest complete period | ◐ Studio's bars, ruler and Sankey; no maturity concept in the kernel |
| **Holds** | Show a held value as a mark with a gap, not a smaller number | ✗ in charts (section 2) |
| **Result states** | Draw "no eligible result" differently from zero | ✗ in charts |
| **Two clocks** (valid time and knowledge time) | Show what we believed at each cutoff, revisions as a fan, any chart "as of" a past cutoff | ◐ compare, two-clocks page. The kernel reads definitions as current (draft limit) |
| **Origin and approval** | Keep unapproved inputs out of governed charts; draw them dashed in exploration and synthetic previews | ◐ the kernel refuses unapproved definitions outright |
| **Key sets** | Cross-filter by members, not rows, so tiles at different grains agree | ✓ table rows, Sankey nodes |
| **Hierarchy rows** | Climb trees automatically; hold a child with two parents instead of drawing it | ◐ the kernel holds it; Studio's tree doesn't |
| **Layers and owners** | Mark which layer a chart answers from, and stripe a combined one | ✓ tile edges |
| **Receipts** (`plan()` versions, holds scope, K1 to K4) | Every mark carries the receipt that produced it | ◐ tile-level, computed in the browser |
| **Profiles** | Preview any chart shaped like the data, without touching rows | ✓ table, some views |
| **Loss contracts** (`bi_flex.SURVIVAL`) | Show what each chart loses on export, cue by cue | ✓ one chart |

The elegant part is that none of these is a feature of a particular chart. They're properties of the request. If a chart is drawn from a request that passed the gate, it gets all of them at once. That's the design intent; section 5 is honest about how far the code is from it.

## 5. The core move: a chart is a governed request

**A small viz spec.** One JSON shape, close to the grammar of graphics (Wilkinson; Vega-Lite is the nearest well-known form), naming semantic-layer fields and carrying DERPY's own channels. Field ids are Studio's; the key set uses the kernel's `{kind, expr}` form:

```json
{
  "mark": "line",
  "x": {"field": "month"},
  "y": {"field": "paid"},
  "color": {"field": "payer"},
  "facet": {"field": "bill_kind"},
  "calc": [{"op": "running_total", "along": "month"}],
  "as_of": "CUT-2025-H1", "compare_as_of": "CUT-2024-YE",
  "keyset": {"kind": "member", "expr": "cost_band='top 10%'"},
  "states": "show"
}
```

**What compiling it through `plan()` takes.** The code-grounded review was right that this is new kernel work, not rules we mostly have. Today:

- Studio never calls the kernel; it runs its own planner in the browser over `store.json`. No kernel surfaces are built over Studio's facts.
- `plan()` accepts `shape` but only checks `tree` and `flow`; any other value, `"line"` included, passes silently as a table.
- Result rows are bare values. There are no per-cell states, no maturity, and holds are counted per request, not per cell or narrowed to filters and key sets.
- There are no calculations beyond grouped SQL, one cutoff per request, and definitions are read as current.

So the plan runs a **kernel track** alongside the visible waves:

| # | Kernel item | Done when |
|---|---|---|
| K1 | Load Studio's facts into the kernel store and build its surfaces; decide between baking `plan()` receipts into the page at build time for a fixed request set (keeps the page static) and a small local server for any request. Recommended: baked first | Kernel `plan()` answers every Studio preset |
| K2 | Planner parity: run Studio's browser refusals and the kernel's Q2 over the same known-bad set; the kernel wins when they disagree, and the browser planner is retired once K1 covers live use | Parity test passes |
| K3 | Refuse unknown shapes; add marks to Q2 (stacking, area, slices, treemaps and flows need an additive measure; lines, points and heat cells don't) | Each refusal has a known-bad spec it rejects (pilot rule, spec 15.1) |
| K4 | Per-cell state: value, state, maturity, held count narrowed to the cell where the dimensions allow it | Witness: no "no eligible result" cell is returned as zero |
| K5 | Calculations by meaning: percent of total, running total, rank, difference, period over period, checked against additivity and period anchor | Known-bad set: percent of total of a distinct count, running total of a balance, YoY against an immature month |
| K6 | Definitions as of a cutoff, and two-cutoff requests | "As of" charts use the definitions believed then |

**Every mark has a receipt.** Each mark keeps its cell key, so "click a number to see its rows" works on every chart, and once K1 lands the receipt is `plan()`'s own output (doc 13 follow-up 16), not a browser recomputation. Until then, Studio's receipts are labelled as browser-computed.

**One renderer, shared.** Pull the chart code out of `app.html` into one module (`semantic-layer/ux/viz/`). The pipeline page already reuses eleven Studio functions at build time, five of them chart code, through `studio_function()`, which finds functions by name at column 0, and its tests pin those names. The architecture page reuses none. So the extraction must keep names stable, move the tests with it, and coordinate with the end-to-end UX pass, which also edits `app.html`. Stay library-free unless a review shows a library pays for itself (the `bi_flex` pattern needs our own layout code to feed DAX and Tableau). Keep the renderer swappable for canvas or WebGL later; that's the steward's call.

**Specs are rows.** A saved chart or dashboard is a set of rows with origin and approval (doc 13 follow-up 15). The AI's step protocol already emits the operations that build one, so a tile's spec, its Replay and its review are the same data.

**Chart suggestion by meaning.** A "Show Me" that ranks charts from semantics: a period-anchored additive measure over time suggests a line or area with maturity hatching; a ratio suggests lines or dots with numerator and denominator in the tooltip, never a stack; a hierarchy suggests a tree; two dimensions and an additive flow suggest a Sankey. Each disabled option says why, as `vizOptions()` already does.

## 6. Charts this architecture is suited to

These are worth leading with because each comes from a property in section 4. Both incumbents can approximate several of them with snapshot tables and careful modelling; the difference is doing it from the store by default.

1. **Belief over time.** A line per knowledge cutoff for the same service months, showing how the number grew as claims arrived, with the eventual total dashed once known. The pipeline page's two-clocks chart, promoted into Build for any additive measure. Scrub the cutoff and every tile redraws "as we knew it then". Until K6, it is labelled "past data, today's definitions".
2. **Revision fans.** For one value, every version the store holds (originals and corrections side by side), drawn as a fan from first report to settled; hover a step for the correction row and its rule. Needs a new store read that returns a value's versions; `plan()` doesn't.
3. **Held-aware marks.** A bar with a held value shows the admitted part solid and a hatched, unlabelled cap for "held here, amount not counted", with hold codes in the tooltip. A line breaks or goes dotted through a held point. "No eligible result" draws as a hollow marker, never as zero; "unknown" (NW-4) gets grey stripes, as in the flex export. Per-cell holds only work through dimensions that can carry them (Studio's `claim_held` mapping today, K4 in the kernel); elsewhere the chart says the holds are request-wide.
4. **Provenance as a channel, in exploration only.** Governed charts refuse unapproved definitions, as the kernel does. In exploration and synthetic previews, inputs built on proposed or inferred definitions draw dashed with a badge, so a person can see what approval would change.
5. **Key-set UpSet chart.** The key set builder's running counts as an UpSet plot (Lex and colleagues, 2014): which combinations of attributes the members share, and how many.
6. **Coverage and entity timelines.** The coverage calendar (person × month, split cells for two payers) generalized to any entity with valid-time rows: providers, plans, and definitions themselves.
7. **Time layers on every view.** The Sankey's sheets and wheel, applied to bars, trees and node graphs (doc 13 follow-ups 13 and 21), plus a "ghost of last period" on bars and lines.
8. **Refusal ghosts.** When a request is refused, draw the chart's outline faded with the reason across it and the one-click fix, so a refusal teaches the model.
9. **Synthetic preview of any chart.** Effort 0, 1 and 2 from `profile()`, labelled "SYNTHETIC" in the mark itself, never pinnable.
10. **Uncertainty that admits what it is.** If we add trend lines or forecasts, each states its method and window, draws a band, starts from the latest complete period by default, and stays exploration until a definition for it is approved. Tableau's forecast can be told to ignore the last N periods; here the store already knows which periods are immature.
11. **Narratives that cite rows.** An AI summary where each sentence links to the receipt of the marks it describes, and a sentence with no receipt isn't shown.
12. **Replay as the story.** A dashboard's story is the replay of how it was built and changed, with a scrubber (doc 13 follow-up 22), rather than a separate bookmark deck.

## 7. Build order

Reordered after review so that a BI user's first question ("where's my line chart?") is answered first, and the kernel track runs underneath instead of blocking. Each wave ends with something our human can open and judge, recorded as GIFs by `semantic-layer/ux/record/`.

### Wave 1: a credible first step

| # | Item | Done when |
|---|---|---|
| 1.1 | Fix `vizData`'s losses (section 2) in Studio, and `_graph`'s zero in the kernel | Witness: no "no eligible result" cell renders as a zero-height mark; negative values draw below the axis; extra measures are shown or refused with a reason |
| 1.2 | Thin shared renderer and mark-to-cell keys, only as much as the line chart needs | The pipeline page's "no copied Sankey" witness extends to the line chart |
| 1.3 | Line and area | Maturity hatching; breaks at held points; ratio lines show numerator and denominator |
| 1.4 | Quick calculations: percent of total, running total, period over period (browser first, K5 later) | Refusals from additivity and period anchor, each with a known-bad case |
| 1.5 | Reference lines and bands: target, average, **prior cutoff** | |
| 1.6 | Belief over time (section 6, item 1), beside the line chart | The two-clocks numbers match the kernel's `believed()`, as the pipeline page's badge does |
| 1.7 | CSV export of any chart's data, PNG and SVG export with the receipt in the footer | |
| 1.8 | Accessibility floor: a data table behind every chart, keyboard focus through marks, ARIA labels | Full WCAG 2.2 AA (gate V5) follows, without blocking this wave |

### Wave 2: the rest of the table stakes

Every item ships with maturity hatching, held-aware marks, result states, receipts, cross-filter and a "See what survives" entry.

| # | Item | DERPY twist |
|---|---|---|
| 2.1 | Scatter and bubble | Points at the grain the dictionary declares; refuses mixing grains |
| 2.2 | Heatmap and highlight table | The Stakes red; small-cell guard (doc 13 follow-up 18) |
| 2.3 | Small multiples on Build, any view | Shared or per-panel scale, the Sankey's toggle |
| 2.4 | KPI card with sparkline and period over period | Compares complete periods by default |
| 2.5 | Top N, sort control, conditional formatting | Top N by a governed measure, ties shown |
| 2.6 | Fixed-grain aggregates and richer user calculations in the formula studio | Grain declared in the formula, checked like any other |
| 2.7 | Distributions: histogram, box, strip | Per-row quartiles already computed for tooltips |
| 2.8 | Highlight as well as filter; drill paths along declared hierarchies; cross-filter on every mark (doc 13 follow-up 14) | Key-set filters keep grains consistent |
| 2.9 | Combo charts | Different units on two axes, labelled; two measures in the same unit share one axis |
| 2.10 | Align `vizOptions` with the kernel's Q2 (tree only along a declared hierarchy) | Parity test (K2) |

### Wave 3: the charts this architecture is suited to

Section 6 items 2 to 9, held-aware marks first.

### Wave 4: real AI authoring, through the UX

| # | Item |
|---|---|
| 4.1 | A real model behind the step protocol (doc 13 follow-up 12), acting only through the UX: pointer, log, stop, undo, Replay |
| 4.2 | Chart suggestion by meaning, offered by the agent and in a Show Me panel |
| 4.3 | Narratives that cite receipts (section 6, item 11) |
| 4.4 | Specs and dashboards as rows; Replay as review with a scrubber |
| 4.5 | Evaluation: a chart-correctness track in Pinwheel Bench (PR 3) |

### Wave 5: delivery and reach

| # | Item |
|---|---|
| 5.1 | Extend `bi_flex.SURVIVAL` to every new chart, and export each to Power BI and Tableau natively where possible |
| 5.2 | PDF export, subscriptions, and alerts that fire only on mature, approved values |
| 5.3 | Theming and dark mode |
| 5.4 | Free dashboard layout and phone layouts |
| 5.5 | Maps, once a dataset has geography (an invented starter with places, or stage C) |
| 5.6 | Embedding |

### Risks and prerequisites

- **Two planners.** Until K1 and K2 land, every new chart is checked by Studio's browser planner and not the kernel. Each wave says which one checked it.
- **Extraction breaks the pipeline build.** `studio_function()` finds functions by name at column 0 and tests pin the names; move them together.
- **Collisions with the UX pass,** which also edits `app.html`. Whoever extracts the renderer first freezes the function names and tells the other thread.
- **No browser test harness** for accessibility checks; `record/` only captures GIFs. Adding one (Playwright with axe-core) is a prerequisite for gate V5.

## 8. How we'd know

A claim moves from "target" to "shown" only with evidence, under AGENTS.md's rule:

| Gate | Evidence |
|---|---|
| **V1 coverage** | Agree before building which Tableau Show Me and Power BI core visuals a healthcare analyst uses on the flagship tasks; each is in Studio with DERPY cues |
| **V2 honest charts** | A misleading-chart set (stacked ratios, percent of total of a distinct count, YoY against an immature month, forecasts through incomplete months, held values counted as zero): record what Studio, Tableau and Power BI each do with it by default, with tool versions, run natively on BEAST-Claude's machine as for the round trip. This is the first comparison worth publishing, as observed behaviour, not "they can't" |
| **V3 usability** | Doc 13 follow-up 9: time on task and errors on named flagship questions, Studio against both tools, with people who know them. Sample size and tasks fixed in advance; a handful of people is a pilot, not a result |
| **V4 survival** | Every chart has a SURVIVAL entry and a native open in each tool |
| **V5 accessibility** | WCAG 2.2 AA on every view, automated plus one manual screen-reader pass |
| **V6 independence** | Two fresh-context reviews per wave, one from another model family where possible (Will's independence policy) |

## 9. What we won't do

- **A custom visual marketplace.** One renderer, governed specs. Extensibility comes later through specs, not code plugins.
- **3D for decoration.** The time-layered Sankey earns its depth because depth is time. No 3D bars or pies.
- **Forecasts as answers.** Any model-based line stays exploration until a person approves its definition.
- **Charts that hide state.** If a chart type can't show held, partial and no-eligible cells, it doesn't ship.

## 10. Decisions (our human, 2026-12-02: "Agreed on all decisions")

1. **Order: Wave 1 as written.** The first visible result is a line chart with "belief over time" beside it. The kernel track runs underneath it.
2. **No library.** The same layout code feeds the DAX and Tableau exports, as `bi_flex` does. Revisit only if Wave 2 stalls.
3. **The name stays "DERPYBase Studio".** Our human: "Derpybase Studio is the obvious name for the human-developer interface to the tool, just like VB studio and all the other studios." Tableau Studio's GA doesn't change it.
4. **Receipts are baked at build time first (K1).** Studio stays a static page. A live server can come later.

## 11. Seams with other work

- **End-to-end UX pass (other thread):** owns layout, navigation and the overall experience; this plan owns what a chart can be and do. The shared renderer (1.2) is the shared piece.
- **Steward (performance):** owns rendering and query speed at volume. This plan keeps the renderer swappable and asks for mark counts to test with.
- **PR 9 (flex):** its `layout()`, written once with two readers, is the pattern for 5.1.
- **PR 1 (`plan()`):** the kernel track changes it: unknown shapes become refusals (K3), results gain per-cell state (K4), and requests gain calculations and a second cutoff (K5, K6). Existing table, tree and flow requests keep their answers.

## 12. What the two fresh-context reviews changed

Two reviewers read this plan cold, without our notes (Will's independence policy): one as a Tableau and Power BI practitioner, one checking every claim against the code. Both are Claude models, so a cross-family read is still owed.

- **Framing.** "Ahead" and "can't" became "could" and "don't enforce by default"; the title no longer says "pass".
- **The gap table** gained rows analysts rely on (LOD, user calculations, sets and bins, Excel and CSV export, subscriptions, explain-a-change, security, embedding, certification), split Tableau's and Power BI's chart lists where they differ, and stopped understating Copilot and both tools' accessibility.
- **The code review found** that Studio's charts never go through the kernel's `plan()`, that `plan()` silently treats unknown shapes as tables, that the kernel has no per-cell state or maturity, and five more losses in `vizData`. Section 5's "rules it mostly has" became the kernel track K1 to K6.
- **Order.** Accessibility and the full spec no longer block the first new chart; CSV and image export and "belief over time" moved into Wave 1.

## 13. What's built (2026-12-03)

Our human, starting the build: "Be sure not to lock it into their approach too much, we're going to want to add the ability to use tall tables and nested dimensions on the attributes incorporated with regular stars and DMs and we'll also want to add all the node/vector type vizzes they can't do. We're just making sure we have everything they do to establish that bar." And later: "I think we can also just include Gephi or Cytoscape."

**The engine.** `semantic-layer/ux/viz/viz.js` (model and tests in `viz/README.md`). A chart reads a frame of cells that carry values and states, built from a star, from tall rows (with nested attribute paths and multi-valued attributes), or from nodes and edges. That's the shape Will asked to keep open: section 5's viz spec is in place, but browser-checked, not yet compiled through `plan()` (K1).

| Plan item | State |
|---|---|
| 1.1 `vizData` losses | Fixed. No-result cells are hollow markers (never zero) in every view. Negatives draw below the axis, and donut, tree, Sankey and network refuse negative values with a reason. Extra measures become panels. Missing dimension values are kept. Each state has one cue: partial (held chains not counted) is a ⏸ badge, no result is a hollow ring in a strip under the plot, an incomplete period is hatched, a comparison against one is dotted. The tree climb holds a child with two parents. The tree is offered only along a declared hierarchy. The kernel's `_graph()` now counts no-result rows (test t20) instead of adding zero, and still records their parents for the tree check |
| 1.2 shared renderer | `viz/viz.js`, embedded by `embed.py`; the pipeline page's reused Sankey functions keep their names |
| 1.3 line and area | Built, with maturity hatching, dotted segments through held points, ratio tooltips with numerator and denominator |
| 1.4 quick calculations | Percent of total, running total, change and % change vs previous, change vs same period last year, year to date, rolling 3 and 12 months, rank. Refusals come from additivity, balances, order and multi-valued dimensions, each with a known-bad case. Running and windowed totals are marked cumulative, so treemaps and waterfalls refuse them |
| 1.5 reference lines | Average and median over complete periods (stack totals on stacked bars), middle-half band, target, prior cutoff as a ghost (cut to the same top N) |
| 1.6 belief over time | Built. The page checks itself against the kernel: claim versions known per service month at each cutoff equal `believed()`'s counts (463 · 745 · 804). Definitions are still read as current (K6) |
| 1.7 export | One Download menu: CSV with states and holds (formula text neutralised), SVG and PNG with the receipt footer, GEXF and GraphML for graph views |
| 1.8 accessibility floor | Summary labels, labelled marks, keyboard walk with a live region, data table behind every chart, reduced motion. WCAG 2.2 AA (V5) is not claimed; the axe-core scan hook exists but hasn't run here |
| 2.1 to 2.9 | Scatter and bubble, heatmap with a small-cell guard, small multiples, KPI cards, top N with ties, sort, box and strip, histogram, combo. Also treemap, waterfall and nested axes. 2.6 (fixed-grain calculations in the formula studio) and 2.8's drill paths across views are not done; highlight from the legend is |
| 2.10 / K2 | Not done: Studio's browser planner still checks every chart |
| Network | Cytoscape.js 3.35.0 (MIT, vendored) lays out the network view; Gephi by GEXF |
| Target setting | Advanced, Tableau native, Power BI native (Will, 2026-12-03). `DViz.NATIVE` grades every view, calculation and feature native, extension or drawn per tool, with what data it needs. Native modes grey and refuse what the tool lacks and keep result states. The in-tool plugin reads the same table |

**Evidence.** 124 engine checks; 58 of 58 deliberate mutations caught; 222 checks in Chromium on the real draft store (every view draws or refuses on eight questions, chart and table agree on result states, belief matches the kernel, exports and keyboard work); kernel semantic-layer tests 20 of 20 (140 checks). Two fresh-context reviews (a code review and a BI practitioner's read) found 9 confirmed bugs and a list of chrome problems; each fix has a new witness check, and the pull request lists them. A cross-family review is still owed.

**Still to do from the practitioner's read.** Slicers and filters across a dashboard, rich tooltips with row counts, cross-filter on the canvas, a crosstab with conditional formatting and subtotals, calculated fields and parameters, maps, box plots that show only a strip below five rows, scatter label collision.

**Not claimed.** Nothing here was compared with Tableau or Power BI by running them. Gate V1 (the agreed visual list), V2 (the misleading-chart set run natively), V3 (usability) and V4 (native survival of the new charts) are still open.

## Sources

Read 2026-12-02. Release notes describe features; none were tested here.

- Power BI April 2026 feature summary: https://powerbi.microsoft.com/blog/power-bi-april-2026-feature-summary/ (in-report Copilot on mobile with AI visuals, modern visual defaults, narrative visual in Copilot mode). The September 2026 summary would not load.
- Tableau 2026.1: https://www.tableau.com/2026-1-features (keyboard-only authoring, AI colour palettes, dashboard narratives beta, mixed geometry maps)
- Tableau 2026.2 (August): https://www.tableau.com/2026-2-august-features (radial chart types, drive-time areas, SVG download, Tableau Agent analytics creation beta, Smart Canvas)
- Tableau new features (November 2026): https://www.tableau.com/new-features (Tableau Studio GA, Agent in dashboards, transparent tooltips, dark mode for viewing coming)
- Studio today: `semantic-layer/ux/app.html` (`vizOptions`, `vizData`, `renderViz`), docs 13, 14 (section 11), 16 and 17
- Wilkinson, *The Grammar of Graphics* (2005); Lex, Gehlenborg, Strobelt, Vuillemot and Pfister, "UpSet: Visualization of Intersecting Sets" (IEEE TVCG, 2014)
