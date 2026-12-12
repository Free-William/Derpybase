# Every row, drawn as itself: an end-to-end pass on a data-made UX

**Status:** built, on `master`, as the Every row tab of the pipeline page. Written by a Claude session on 2026-12-02 in a Claude Code cloud container and checked by two fresh-context reviewers (below); not reviewed by another model family. It builds on the hourglass ([doc 17](17-the-whole-architecture.md)) and the staging and curation page ([doc 16](16-studio-the-whole-road.md)).

The project owner asked for another full pass over the whole UX, end to end, to see how much more of it can be a dynamic, data-driven visualization that uses the elegance underneath the system. This doc has two parts: what this draft builds (a new **Every row** tab on the pipeline page), and an audit of every surface with what's next.

![Every row: 22,203 marks regroup from the gate to two clocks to tall facts](images/rows-motion-regroup.gif)

## The idea: one row shape, so every view is a regrouping

Every fact in DERPYBase has the same shape: an entity, a dictionary key, a value, a source row, an origin and approval, when it was true (valid time) and when we learned it (recorded time), and what the gate did with it. Most dashboards draw a summary of the data, and each chart is its own little program. Here every chart can be the same marks, grouped by a different column. Nothing has to be summarized separately, so nothing can drift from the rows.

The **Every row** tab draws all 22,203 values staged from the payers' files, one small square each, refused and held values included. The presets are group-bys over columns every row already carries:

| Preset | Grouped by | What it shows |
|---|---|---|
| **The gate** | what the gate did | 21,712 values became store rows; 40 repeated something already known; 10 were held with a code; 441 went back with East Calder's refused unit |
| **Who sent it** | payer | the same marks, regrouped by Bluebonnet, Heronwood, East Calder and the crosswalk |
| **Tall facts** | dictionary key | 44 keys side by side in one chart, Finance, shared, Care, then link rows. One chart can hold them all because every key has the same shape |
| **Two clocks** | when it was true × when we learned it | each cell is the facts true in a month that arrived in a load; the runout triangle is made of the rows themselves |
| **Load by load** | admission unit | 27 units in the order they were learned, coloured by outcome |
| **Layers** | semantic layer | Finance and Care over the same rows, coloured by what each row is about |

![The gate preset: one mark per staged value, held values hollow](images/rows-gate.png)

![Two clocks: the runout triangle made of the rows themselves](images/rows-clocks.png)

Any column can be the grouping, a second grouping (a grid of small waffles), or the colour. Switching moves the same marks with a staggered transition, so a viewer can watch a group of rows land somewhere else.

What else the tab does, all from the rows:

- **Recorded time.** A slider (and Play) cuts the store at each load date. Rows learned later fade to the background and every count follows. On Two clocks the triangle fills in load by load.
- **Key sets by clicking.** Click a name under a bar to keep that group; shift-click adds another value of the same column (or); conditions on different columns combine with and. A checkbox widens the set to **every fact of these entities**, the semi-join Studio's key sets use. Another regroups only the matching rows.
- **Follow one entity.** Click any mark and every value staged for its entity is outlined and joined by a thin line, wherever the arrangement put it, with a list of its values and verdicts and a link to its source cell (the Store tab's lineage). That is the tall store made visible: one entity, many rows.
- **Flip a choice, watch rows walk.** The same choices as the Curate tab are toggles here. Each flip re-runs the page's gate and the affected rows move to their new group with a violet highlight. For example, undoing D-PIPE-01 sends 5,294 more values back with refused East Calder units.
- **Held is visible in every colouring.** Held values are hollow squares and refused values carry a white centre, so the gate's verdict never depends on colour alone.
- **Keyboard.** With the chart focused, arrow keys move between groups, Enter keeps the focused group (shift adds), and Escape clears the key set. A live region announces counts and changes.
- **A receipt.** The panel shows the data revision, the gate mix, the recorded-time cut and a digest of the selection.

## Where the numbers come from

All marks come from the same embedded run as the rest of `pipeline.html`: the reference kernel over the frozen stage-A inputs (`pipeline_bridge.py`). The verdict for each staged value comes from the page's own gate (`simulate()` in the PAGE-GATE section), which now records each value's outcome as well as the tallies. That gate is the one the Curate tab checks against the kernel.

The witness test `test_page_gate_matches_the_kernel` now also checks that, for the recorded run, every single choice, all five fixes and three mixes the page never showed the kernel, the per-row verdicts add up exactly to the per-unit admitted, held and refused counts that match the kernel. So the marks can't disagree with the numbers on the Gate and Curate tabs.

Not checked: whether these choices are the right ones for the flagship build (they're the same draft choices as the Curate tab), and anything about performance at the flagship's scale, which the steward is testing separately.

## What the two independent reviews found

Following the project owner's independence policy, two fresh-context reviewers checked this draft: one for UX (a different model size, driving the page in a browser at desktop, laptop and phone widths) and one for correctness (reading the code and checking every number against the kernel run). What changed because of them:

- **Correctness, fixed.** Values that a gate mix doesn't stage (ELIG-A-EC.r2 when D-PIPE-01 is undone) were counted as "met the gate"; now they're excluded and the panel says how many. The Load by load caption was fixed text and wrong under other mixes; it's now computed from the refused units. The tooltip showed the recorded store row even when the current mix refused the value, and for "unchanged" values it showed their twin's row; now it shows a store row only for values admitted as recorded. The hold reason ignored the source row, so two of three ZIP conflicts showed the wrong value; now it matches on it. Clicking a slanted label often picked the neighbouring group; labels are now hit-tested in their own rotated frame (checked on every label in four presets: 185 of 185 correct).
- **UX, fixed.** The tab collapsed to nothing on a phone and broke on resize; it now stacks below 980 px and re-lays out on any size change. Small groups on the gate preset now get horizontal, staggered labels with leader lines instead of clipped slanted ones. Flipping a choice now says what moved ("5,735 rows moved: 3,840 admitted → refused with its unit, ..."). The followed entity is easier to see. Keyboard and live-region support were added, and the choice toggles are switches for screen readers.
- **Still open.** No touch equivalent of hover (tap selects an entity, but there's no tooltip). The semi-join widens to every value of the same entity but doesn't follow link rows to a claim's lines or a member's claims, so on claim lines it often adds nothing; the panel now says so when that happens. A table view of the current grouping doesn't exist yet. "Play recorded time" steps through the eight distinct recorded times, which the three payers' loads share.

## The audit: every surface, how much of it is made of the data

"Made of the data" here means the visual is computed from rows at view time, so it changes when the rows or the choices do. "Authored" means the shape or the words were written by hand.

| Surface | Already made of the data | Still authored or summarized | Next step (ranked in the list below) |
|---|---|---|---|
| Pipeline: The road | stage counts, payer mix, outcome mix, the mini triangle and calendar | the pitch text and the comparison table; each mini chart is its own summary | make the stage cards small live views of the Every row marks (A) |
| Pipeline: Every row (new) | all of it | captions per preset are templates with computed counts | a table view, mark-level keyboard paths, touch (B) |
| Pipeline: Staging | mapping canvas from the mappings, profiles from the files, drop-a-file suggestions | the AI drift demo is scripted (labelled) | draw a dropped file's values as marks heading to their keys (C) |
| Pipeline: Gate | per-attempt receipts, the payer → kind → outcome Sankey, the time-layered Sankey | held flows drawn at a minimum width (labelled) | let a Sankey band open as its marks (D) |
| Pipeline: Curate | the page's gate on every mix, witness against the kernel | the AI run is scripted (labelled) | now linked: its choices drive Every row too |
| Pipeline: Store | believed-at bars, runout triangle, lineage | lineage picks are a short list | lineage as marks: source cell → staged value → store row (E) |
| Pipeline: Views and Wiki | generated documents and pages with receipts | none | a page's value histogram as marks you can click into a key set (F) |
| Studio: Build, dashboards, formula studio | live and synthetic previews from store rows, fields with frequency cues, hover links, time-layered Sankey | the AI builder is a scripted step protocol (labelled) | a key set made on Every row opens in Studio's key set builder (G) |
| Studio: Model map | the graph, bus matrix, sources and lineage views | layout is hand-arranged | lay the graph out from the store's relationship rows (H) |
| Studio: Raising the bar | the capability scores are computed from its table | the comparison itself is a written judgement (labelled schematic) | leave as is |
| Studio: Power BI · Tableau | exports and the "what survives" receipt are generated | none | out of scope here (a separate thread is planning visualization capability) |
| Campaign example | same Studio machinery on its own store | none noticed | reuse Every row on the campaign store to show the pattern isn't healthcare-specific (I) |
| Architecture hourglass | every count read from the run and Studio's model | the shape is a designed animation | the project owner plans to revisit it; not changed here |

Ranked by what each would add per unit of work:

- **A. Live stage cards.** The road's six cards become six small canvases of the same marks, each in its preset. Clicking one opens Every row in that arrangement.
- **G. One key set across pages.** A key set built by clicking here opens in Studio as the same Boolean conditions. Both pages would need to agree on attribute names, because Studio runs on its own store build today.
- **E. Lineage as marks.** Follow a dashboard number back through its store rows to the staged values and source cells, all as marks that move.
- **B. Accessibility and touch.** Moving between individual marks by keyboard, a table view of the current grouping, and a touch equivalent of hover.
- **D, F, C, H, I** as listed.

## Choices the team should check

- **EV-1.** One mark per staged value (22,203) rather than per store row (21,897). Staged values include refused and held ones, which is the point of showing the gate, but it means "rows" on this tab includes values that never became rows. The panel says "of 22,203 staged values".
- **EV-2.** Two packings for bars: one shared bar width when groups are similar (heights compare), and square blocks whose area is the count when one group dwarfs the rest (the gate preset). The tab picks the shared width unless blocks get marks at least 1.6 times larger.
- **EV-3.** The semi-join widens to every staged value of the matching entities, including ones from other loads and outcomes, which is what Studio's key set does with member keys.

- **EV-4.** The semi-join follows the entity, not link rows. Following `same_person_as` and claim-to-line links would make it match what a person expects ("everything about these members"), at the cost of a second, slower pass.

## Run it

```
cd semantic-layer/ux
python pipeline_bridge.py           # rebuilds pipeline.html
open pipeline.html#rows:gate        # or #rows:clocks, #rows:keys, #rows:payers, #rows:loads, #rows:layers
python -m unittest test_pipeline_bridge
(cd record && node record_pipeline.js rows-regroup && ./encode.sh rows-regroup 900 8 96 rows-motion-regroup)   # the GIF above
```
