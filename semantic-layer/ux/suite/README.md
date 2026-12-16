# Studio suite: the tool on its own, demos in the gallery

`suite.html` is DERPYBase Studio cut down to the tool: pick a dataset, get every view that fits it, and work it by
dragging fields. `gallery.html` holds the demos, outside the tool. Both pages are drawn from rows; open either from disk.

## What a person gets

- **The view always has the room.** It takes about four fifths of the screen with the panel open, and nearly all of it
  with the panel folded to a rail (`\`). Hovering the rail slides the panel over the view without moving it.
- **A small top menu that hides itself** to a thin lip and comes back at the top edge, on Alt, or on the lip. Pin it with
  the button on its right. **Reset › Plain look and layout** (Ctrl+0) is the anchor: whatever a look changed, one press
  returns to the plain look, the panel open and the menu pinned.
- **A dataset chooser** (D, or Data › Choose a dataset). Every dataset shows a live preview, its licence, whether it is
  real, synthetic or mixed, what it is best for, and how many views fit. Picking one opens its best view and fills the
  Views tab with every other view that fits.
- **Drag and drop everywhere,** with pointer events, so mouse, pen and touch all work. Fields go onto shelves (a field of the
  wrong kind is refused with the reason), onto the view itself (the suite puts it where it fits, or switches to a view
  that uses it), or back to the panel to take them off. View cards drag onto the canvas.
- **Deep right-click menus, from rows** (`rows/actions.csv`: 34 actions on marks, fields and the empty canvas, each
  shown only when its `when` holds). Filter (keep, leave out, highlight), explore (drill into a branch, break down by
  the dataset's drill path, back up, show as any fitting view), compare (change since the last period, against the rest,
  the five most alike, outliers), explain (why this number, the rows behind it, lineage from source to mark, held rows
  and why), keep (pin a note, copy, copy a question for your own AI). Fields get describe, filter by ticking values,
  colour by, show as. Answers open in the panel's Detail tab and each offers the next step, so questions chain.
  Desk shows a grouped list; Arcade a ring of groups that opens into a ring of actions.
- **Time plays.** Views that don't put time on an axis get a year scrubber with play.
- **Fields carry their source.** Each field shows its kind, its unit, where it came from (`source_field`) and whether its
  values are synthetic. The Source tab lists the licence, credit and link.

## Two heavily varied looks

| | Desk | Arcade |
|---|---|---|
| Feel | calm and light, square edges, no bounce | night and neon, glass panels, spring easing, glow |
| Menu on a mark | list | radial ring |
| Sound | Studio's own engine (`../feel/feel.js`) and its one remembered switch, off until you turn it on (Look › Sound) | the same |

Both looks respect reduced motion (the system setting or Look › Reduce motion) and keep text contrast high. The paired
clips record one script in both looks: `node record_pair.js OUTDIR`.

## Rows

| File | What its rows say |
|---|---|
| `rows/datasets.csv`, `rows/datasets-*.csv` | each dataset: title, blurb, grain, kind (real, synthetic or mixed), licence, credit, link, best_for (view ids or chart families) |
| `rows/fields.csv`, `rows/fields-*.csv` | each field: kind (dim, measure, time, label, level, from, to, geo), label, unit, about, source_field, synthetic, agg, scale |
| `rows/viz.csv` | each view: the slots it needs and the kinds each slot takes (`?` optional, `+` many), the question it answers |
| `rows/families.csv` | chart families (the data thread's catalogue) mapped to views |
| `rows/withheld.csv` | datasets kept out of the chooser, with why |
| `rows/rules.csv` | `spare_fields`: every dataset keeps at least this many fields beyond its best view's slots, so there is room to play; build.py stops if one is too thin |
| `rows/agg_rules.csv`, `rows/demote.csv` | how a measure adds up when its row doesn't say, and which fields fit but shouldn't be picked first |
| `rows/actions.csv` | right-click actions: where they show (mark, field, canvas), group, label, when (named tests), what they do |
| `rows/holds-*.csv`, `rows/drill-*.csv` | held rows with reasons, and drill paths, from the data thread's exporter |
| `rows/menu.csv`, `rows/looks.csv`, `rows/palettes.csv` | the top menu, the looks (CSS variables, easing, menu shape) and their colours |
| `rows/gallery.csv` | gallery shelves: each demo with its dataset, view, shelves and the two looks it is shown in |

A view fits a dataset when each of its required slots finds a field of an allowed kind. So a new dataset brings its views
with it, and a new view row reaches every dataset that can feed it.

`python make_data.py --gapminder DIR` writes the starter sets (US energy from the repository's EIA rows, Gapminder
health and wealth, a seeded school year, a rounded tree of life, a seeded listening log). The `-examples` rows and
their data come from the data thread's exporter (`python data/examples/suite/export.py semantic-layer/ux/suite --name examples`): Grand Bend (Ed-Fi sample), the Mammal Diversity Database tree and Our World in Data CO2.
Sets listed in `rows/withheld.csv` stay out of the chooser even after a re-export (the Maple Hollow food bank is saved
for a later follow-up). `python build.py` writes `rows.js`, which both pages load.

## Checks

`node test_suite.js`: 22 browser checks, covering the menu hiding and returning, every drag (shelf, wrong kind, off, view
card), the chooser, the views that fit, both menu shapes, the rail, the reset anchor and reduced motion. Every dataset
and fitting view is also drawn in both looks with no page errors.

## Workbook experiment (C-suite round 3)

Open **Workbook** above the chart. The workbook starts from the complete bundled dataset, independently of the chart's current year and filters. Select Subject and Ctrl-select Students, choose **Use selection**, then **Run**. Shift selects a range. Ctrl+Enter adds a focused object or mark. The view buttons below the objects open matching source charts in the main suite. Workbook-only fields stay in the workbook.

* Open **Model** to define or edit rules. New field IDs use letters, digits and underscores. Calculations take two numeric operands. Fixed totals group the full source before filters. A subtotal counts each fixed key once. Non-additive measures can therefore have subtotals different from the sum of the displayed marks.
* To link Grand Bend grades, use **Left lookup** with short_name on both sides, gb-attendance as source, level as column, distinct attribute as cardinality and campus as name. Try category instead to see a conflicting lookup held. A lookup preserves the left row count. A linked measure contributes once per matched key.
* Use **Pin sheet** after running a query, change the axis and run again. Click a pinned mark to filter all sheets. Mark selections use the axis value across sections. Top N includes tied ranks. Percent of total uses the section's full aggregate before top N. Moving averages use the current and two preceding visible values.
* **Save** replaces the browser's one saved workbook for this dataset. **Share workbook** selects JSON to copy into another browser with the same dataset. Definitions include entered values and filter selections. CSV and printable HTML slides include all sheets. SVG exports the current summary table. Choose Save as PDF in the browser print dialog.

The local bundle contains the source data. Filters do not enforce access control. Use approved public or synthetic data only. The experiment does not implement a server query planner or independent join contexts.

Run `python3 build.py`, then `node test_workbook.js` with Playwright and Chromium available. Individual checks accept IDs such as `node test_workbook.js SL06 VW11`. The inventory keeps the baseline descriptions and status. Probe commands run from the repository root. A missing capability returns a failing check. These are scoped behavior samples, not the usability gate.
