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
- **Marks describe themselves.** Hover or focus says what a mark is. Pressing one opens a menu to keep only, leave out
  or show the numbers. Desk opens it as a list, Arcade as a radial ring. Filters show as chips, and Ctrl+Z undoes any step.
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
