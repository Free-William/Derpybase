# Marks made of rows (`viz/geometry`)

The chart engine's marks used to be a closed list written in code (`DV.MARKS` in `viz.js`), and each one drew its own geometry. In this module a mark is rows: its shape, its curve, its layout, the semantic needs it checks with their refusals in words, how each cell state is shown, and which interaction modules it attaches. Nine marks are built this way, **with no mark-specific code**: a lollipop, a Cleveland dot plot, a tick strip, a bump chart with S-curve ribbons, a slope chart, a step-flow chart, a crossing-free rank grid, a Nightingale rose, and an area-honest annular radial bar chart. Twelve code marks (`bar`, `line`, `area`, `combo`, `point`, `heat`, `kpi`, `box`, `hist`, `treemap`, `waterfall`, `waffle`) also run their semantic `check()` functions from `rows/checks.csv`, and `viz.js`'s colour ramps run live from `rows/ramps.csv`. Studio loads the bundle via `studio_slots.csv` and dynamically registers every row-defined mark into its view picker and command palette.

![A new mark typed in as rows, a typo refused, then drawn](../../../../docs/images/geometry-rows.gif)

Open `demo.html` in a browser (after `node rowmarks.js --bundle`, which writes `rows.bundle.js`).

## The rows

| File | One row is | Example |
|---|---|---|
| `rows/marks.csv` | a mark: label, layout, needs, score, interactions, native support in Tableau and Power BI | `rose,Rose,Part to whole,radial,,measures:1 additive not_cumulative no_negative no_multivalued dims:1,...` |
| `rows/layers.csv` | one thing the mark draws: a primitive, per cell or per neighbouring pair, its channels as formulas | `bump,1,ribbon,pair,deco,sigmoid,"x0=xa+rr; y0=ya; x1=xb-rr; y1=yb; w0=7; w1=7",fill=color; opacity=0.82` |
| `rows/needs.csv` | a semantic need: which test, and the refusal it says | `additive,additive,"{m} is a ratio of sums, so its parts don't add up to the whole..."` |
| `rows/checks.csv` | a code mark's semantic `check()` expressed as `needs.csv` ids | `treemap,measures:1 additive not_cumulative dims_range:1-2 no_multivalued no_negative,...` |
| `rows/curves.csv` | a parametric curve: a family and its numbers, or any formula in `t`. Also the motion curves the feel library plays (Material 3 easings and springs, Penner's eases, the GPU marks' rebound springs as formulas) | `sigmoid,sigmoid,10` · `spring,bezier,0.34,1.56,0.64,1` · `wave,expr,"t - sin(2*PI*t)/(2*PI)"` · `m3_standard,bezier,0.2,0,0,1` |
| `rows/ramps.csv` | a colour ramp: two stops and a curve | `heat_red,#fff5f0,#a50f15,ramp_55,0` |
| `rows/primitives.csv` | a shape primitive and its channels | `ribbon,path,x0 y0 x1 y1 w0 w1` · `arc,path,cx cy r0 r1 a0 a1` |
| `rows/layouts.csv` | a coordinate frame | `xy` (band × linear with zero) · `xy_free` (band × fitted linear) · `rank` (point × rank within each point) · `radial` (band around × square-root radius) |
| `rows/states.csv` | how a cell state is shown | `none,ring` · `partial,badge` · `immature,hatch` · `suppressed,skip` |
| `rows/interactions.csv` | an interaction module a mark attaches by name | `tooltip`, `keyboard`, `drill`, `legend` (DV.wire) · `lift` (CSS) · `drag_value` |

## What stays code, and why

- **Curve families** (linear, step, smoothstep, sigmoid, bezier, power, expr). A family checks its numbers when the rows load and is exact: the bezier is solved for x (refusing x1/x2 outside 0..1), and the sigmoid is rescaled to pass through 0 and 1 (refusing k=0). The `expr` family takes any formula, so the variety is open-ended.
- **Primitive writers** (rect, circle, line, text, ribbon, arc): about one line each.
- **Layout scales** (band, point, linear, rank, square-root radius).
- **Need tests** (19 of them). The refusal words are rows.
- **A small formula evaluator**: numbers, `'strings'`, names, arithmetic, comparisons, `a ? b : c`, and calls to `min max abs sqrt pow exp log sin cos atan2 floor round clamp`. There's no `eval`. Every formula is compiled when the rows load, and a formula that names anything outside its layer's names (or `constructor`, `process`, `toString`...) is refused then, with the reason.

## What every rows mark keeps from the engine

It goes through `DV.render`, so it gets the same rules as a code mark. Unknown views are refused (K3). Restricted dimensions are refused outside the crosstab and the map. A native target (Tableau or Power BI) refuses a mark the tool can't draw. Calculations and top N run first, and the picker (`DV.options`) shows the mark with its reason. Cell states come from `states.csv`: no result is a hollow ring, never a mark at zero and never a rank; partial gets the ⏸ badge; an incomplete period is hatched and says so. Ribbons that touch either one are faded. Every mark has a role, a label, a tooltip, keyboard focus and drill. A rows mark may not take a code mark's name.

## Loading refuses, drawing doesn't guess

`G.load(rows)` returns `{ok: false, errors}` and installs nothing when a row names an unknown family, need, test, layout, primitive, channel, curve, state treatment or interaction, or a duplicate ID, orphan layer, malformed `vars`, or a formula name the layer can't see (a pair-only name in a cell layer, a polar name in a cartesian layout, or cartesian pair names on a polar layout), or when a mark has no single `mark` layer. On the demo page those refusals appear as you type.

## Tests

`node test_geometry.js` runs 118 checks. They cover all 9 zero-code row marks, curves (including sigmoid `k=0` and bezier `x` domain refusals), ramps (wired live into `viz.js` and verified byte-identical to the fallback code ramps), 10 formula escape attempts, duplicate ID and orphan layer refusals, malformed `vars` refusals, every state cue, refusals from needs rows through the engine, 276 parity checks across all 12 ported code-mark `check()`s in `checks.csv`, drag data, exact square-root and annular area math, high-density polar wedge orientation (no reversal or collapse across 1–300 categories for `rose` and `radial_bar`, including the baseline ring), Studio loading wiring, and the bundle being in step with the rows. `node mutations.js` breaks 24 rules in the code and 9 rows; all 33 are caught. `viz.js`'s own 233 checks and 99 mutations still pass.

## Decision forks

These are recorded with `modules/forks` as `fork:geometry-binding`, `fork:geometry-curves`, `fork:geometry-existing`, `fork:geometry-drag`, and `fork:geometry-reactive-ink`.

- **Formulas, not a fixed encoding list.** Formulas reach shapes an encoding list can't, such as a ribbon inset by a node's radius, an area-preserving annular outer radius, or a label on the rim. The encoding list is saved: it could compile to formulas if people other than agents write marks often.
- **Families plus formulas, not formulas only.** The raw logistic as a formula row misses its ends (0.007 and 0.993). It's kept as `logistic_expr` to show why the sigmoid family rescales. Control-point splines are saved.
- **Checks and ramps ported to rows; code drawing beside for now.** `fork:geometry-existing/port-checks` (12 code marks via `checks.csv`) and `fork:geometry-existing/port-ramps` (live `DV._ramps` wiring) are now shipped while keeping `viz.js` standalone-compatible. Porting the drawing of bar and line waits until ghost, reference lines, facets and the crosshair have row forms.
- **Drag by re-evaluating formulas.** `drag_value` re-runs a cell's layers with the new value. The lollipop's stick follows its head with no drag code of its own, and keyboard focus survives because the nodes stay.

## Not yet

- No facets, ghost, reference lines or crosshair for rows marks.
- One measure per rows mark.
- `drag_value` works on linear layouts only.
