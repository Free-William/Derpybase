# Marks made of rows (`viz/geometry`)

**Draft fork** (branch `claude/geometry-rows`). The chart engine's marks were a closed list written in code (`DV.MARKS` in `viz.js`), and each one drew its own geometry. In this module a mark is rows: its shape, its curve, its layout, the semantic needs it checks with their refusals in words, how each cell state is shown, and which interaction modules it attaches. Six marks are built this way, **with no mark-specific code**: a lollipop, a bump chart with S-curve ribbons, a rose (Nightingale's coxcomb), a dot comparison, value ticks and a rank grid. The grid leaves out connecting ribbons so a missing period stays visible. The demo page adds a smooth line live.

![A new mark typed in as rows, a typo refused, then drawn](../../../../docs/images/geometry-rows.gif)

Open `demo.html` in a browser (after `node rowmarks.js --bundle`, which writes `rows.bundle.js`).

## The rows

| File | One row is | Example |
|---|---|---|
| `rows/marks.csv` | a mark: label, layout, needs, score, interactions, native support in Tableau and Power BI | `rose,Rose,Part to whole,radial,,measures:1 additive not_cumulative no_negative no_multivalued dims:1,...` |
| `rows/layers.csv` | one thing the mark draws: a primitive, per cell or per neighbouring pair, its channels as formulas | `bump,1,ribbon,pair,deco,sigmoid,"x0=xa+rr; y0=ya; x1=xb-rr; y1=yb; w0=7; w1=7",fill=color; opacity=0.82` |
| `rows/needs.csv` | a semantic need: which test, and the refusal it says | `additive,additive,"{m} is a ratio of sums, so its parts don't add up to the whole..."` |
| `rows/curves.csv` | a parametric curve: a family and its numbers, or any formula in `t` | `sigmoid,sigmoid,10` · `spring,bezier,0.34,1.56,0.64,1` · `wave,expr,"t - sin(2*PI*t)/(2*PI)"` |
| `rows/ramps.csv` | a colour ramp: two stops and a curve | `heat_red,#fff5f0,#a50f15,ramp_55,0` |
| `rows/primitives.csv` | a shape primitive and its channels | `ribbon,path,x0 y0 x1 y1 w0 w1` · `arc,path,cx cy r0 r1 a0 a1` |
| `rows/layouts.csv` | a coordinate frame | `xy` (band × linear) · `rank` (point × rank within each point) · `radial` (band around × square-root radius) |
| `rows/states.csv` | how a cell state is shown | `none,ring` · `partial,badge` · `immature,hatch` · `suppressed,skip` |
| `rows/interactions.csv` | an interaction module a mark attaches by name | `tooltip`, `keyboard`, `drill`, `legend` (DV.wire) · `lift` (CSS) · `drag_value` |

## What stays code, and why

- **Curve families** (linear, step, smoothstep, sigmoid, bezier, power, expr). A family checks its numbers when the rows load and is exact: the bezier is solved for x, and the sigmoid is rescaled to pass through 0 and 1. The `expr` family takes any formula, so the variety is open-ended.
- **Primitive writers** (rect, circle, line, text, ribbon, arc): about one line each.
- **Layout scales** (band, point, linear, rank, square-root radius).
- **Need tests** (13 of them). The refusal words are rows.
- **A small formula evaluator**: numbers, `'strings'`, names, arithmetic, comparisons, `a ? b : c`, and calls to `min max abs sqrt pow exp log sin cos atan2 floor round clamp`. There's no `eval`. Every formula is compiled when the rows load, and a formula that names anything outside its layer's names (or `constructor`, `process`, `toString`...) is refused then, with the reason.

## What every rows mark keeps from the engine

It goes through `DV.render`, so it gets the same rules as a code mark. Unknown views are refused (K3). Restricted dimensions are refused outside the crosstab and the map. A native target (Tableau or Power BI) refuses a mark the tool can't draw. Calculations and top N run first, and the picker (`DV.options`) shows the mark with its reason. Cell states come from `states.csv`: no result is a hollow ring, never a mark at zero and never a rank; partial gets the ⏸ badge; an incomplete period is hatched and says so. Ribbons that touch either one are faded. Every mark has a role, a label, a tooltip, keyboard focus and drill. A rows mark may not take a code mark's name.

## Loading refuses, drawing doesn't guess

`G.load(rows)` returns `{ok: false, errors}` and installs nothing when a row names an unknown family, need, test, layout, primitive, channel, curve, state treatment or interaction, or a formula name the layer can't see (a pair-only name in a cell layer, a polar name in a cartesian layout), or when a mark has no single `mark` layer. On the demo page those refusals appear as you type.

## Tests

`node test_geometry.js` runs 88 checks. They cover curves, ramps (the three ramp rows are byte-identical to `viz.js`'s `heatRed`, `heatBlue` and `seqP`), 10 formula escape attempts, 15 load refusals, every state cue, refusals from needs rows through the engine, drag data, the square-root radius, and the bundle being in step with the rows. `node mutations.js` breaks 15 rules in the code and 4 rows; all 19 are caught. `viz.js`'s own 212 checks still pass.

## Decision forks

These are recorded with `modules/forks` as `fork:geometry-binding`, `fork:geometry-curves`, `fork:geometry-existing` and `fork:geometry-drag`.

- **Formulas, not a fixed encoding list.** Formulas reach shapes an encoding list can't, such as a ribbon inset by a node's radius or a label on the rim. The encoding list is saved: it could compile to formulas if people other than agents write marks often.
- **Families plus formulas, not formulas only.** The raw logistic as a formula row misses its ends (0.007 and 0.993). It's kept as `logistic_expr` to show why the family rescales. Control-point splines are saved.
- **Beside the code marks for now.** Treemap's code check, written as needs rows, agrees with the code on 7 cases (in `test_geometry.js`), and the ramp rows match the code exactly. Those two ports are the next moves. Porting the drawing of bar and line waits until ghost, reference lines, facets and the crosshair have row forms.
- **Drag by re-evaluating formulas.** `drag_value` re-runs a cell's layers with the new value. The lollipop's stick follows its head with no drag code of its own, and keyboard focus survives because the nodes stay.

## Studio

The chart slot loads the bundle and row renderer after `viz.js`. The picker takes labels and groups from the installed marks. After changing rows, run `node rowmarks.js --bundle` here and `python studio_bridge.py` from `semantic-layer/ux`. The checks execute the embedded engine and picker registration in a browser-like Node context.

For a timing comparison, set `C37_BASE` to the path of the original three-mark bundle when running `node test_geometry.js`. The test alternates the two renderers and reports median microseconds per three-category lollipop over 13 batches of 500 after three warm-ups. This measures SVG generation only.

## Not yet

- No facets, ghost, reference lines or crosshair for rows marks.
- One measure per rows mark.
- `drag_value` works on linear layouts only.
