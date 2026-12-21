# Workouts: Tableau challenges, rebuilt in DERPYBase Studio

Will's mission (2026-12-20): rebuild a selection of Tableau workbook challenges so they look better than the Tableau
versions, and fix Studio under the hood wherever a challenge existed partly because Tableau needed a hack.

- **The set:** twelve public [Workout Wednesday](https://workout-wednesday.com/) Tableau challenges
  (`rows/workouts.csv`), picked for variety and for the hacks they need, four per AI family. Data is each challenge's own
  file from [Workout-Wednesday/data](https://github.com/Workout-Wednesday/data), pinned to commit bf19d29. Every page
  credits the challenge author and links the challenge and the file.
- **The hacks:** `rows/hacks.csv` names each Tableau workaround (aggregate of an aggregate, dual axis, +1000 sort, zero
  fill, densification table, spatial calcs, top N within a group, parameter-driven sort or chart type, and more) and why
  Tableau needs it.
- **The fixes:** one row per hack per workout in `entries/<family>/<Wnn>/rows/fixes.csv`: what Studio does instead and
  whether the fix is rows, kit code or core code. `gallery.py` gathers them into the table on `index.html`.
- **The brief** for the other families: `BRIEF.md`. Claude's sealed plan: `entries/claude/PLAN.md`.

## The layer kit (`kit/`)

`kit/layer.js` reads layer rows and knows the row kinds that replace the Tableau workarounds:

| Row kind | Replaces |
|---|---|
| measures `then` + `across` (+ `keep top {n}`) | FIXED LOD, AVG(SUM()), INDEX()/RANK() restarted per group |
| measures `op` (ratio, gt, minus) and `scale`, `adjust` | NULL-returning calcs for flagged marks, threshold maths |
| fields `fill` | ZN(LOOKUP()), Show Missing Values |
| fields kind `slot` (start, end, step, cycle) | a densification table joined on rounded times |
| fields kind `nearest` / `distance` (target table) | MAKEPOINT + DISTANCE + a cross join |
| fields kind `band` | bin calcs |
| `sort.csv` (ordered keys, `when` a control says) | +1000 sort keys, parameter + CASE sort pills |
| `layers.csv` (one row per mark layer, `when`) | dual axes, mark layers, sheet swapping |
| `controls.csv` (`{id}` anywhere in a row) | parameters and parameter actions |

`kit/ui.js` + `kit/kit.css` build the page shell from the same rows, in two looks that differ in layout as well as
colour: **Desk** (light, calm, a right rail of drawers, no bounce) and **Night HUD** (dark glass, controls as pills at
the viz's top right, a radial pocket on right-click or Q, drawers that swing in from the right edge). Sound is original
synth ticks, off until turned on and remembered; reduced motion is honoured (system setting or the Calm button). Gamer
check against Mini Metro (calm lines, state at a glance), Into the Breach (hover shows consequence before you commit),
Destiny 2 (radial quick menu) and Hades (springy, readable feedback).

## Claude's four

| | Challenge | What goes past the original |
|---|---|---|
| W01 | [Can you filter a Small Multiples chart?](https://workout-wednesday.com/2024w11tab/) (Erica Hughes) | columns and shared/own axis are controls; hovering a quarter lights it in every panel; panels reflow with motion |
| W02 | [Patients waiting per 30 minutes](https://workout-wednesday.com/2024w10tab/) (Yoshi) | split by referral in the same view; the detail draws each wait on the clock with the slot shaded; busiest-slot line |
| W03 | [Visualise the Cholera Outbreak](https://workout-wednesday.com/2021w24tab/) (Lorna Brown) | nearest-pump areas (Snow's own idea), deaths-by-distance bands that follow the buffer, click a bar to set the buffer |
| W04 | [Interactive Proportional Brushing](https://workout-wednesday.com/2022w50tab/) (Erica Hughes) | the same bars morph between sized and 100% modes; hovering lists the top N products; N is a slider |

## Build and check

    python modules/workouts/build.py [--wow DIR]     # fetch pinned data (or use a local clone), write each index.html
    python modules/workouts/check.py [--wow DIR]     # plain-Python answers straight from the files -> expected.json
    node modules/workouts/test_layer.js              # the layer's answers against them, fix rows, refusals
    python modules/workouts/gallery.py               # index.html

`test_layer.js`: 163 checks (every state's threshold, urgent flag and quarters-above count; every 30-minute slot count;
nearest-pump counts and average distances; top-5 sales and share for every sub-category; both sort orders; every listed
hack has a fix row; unknown measures, fields and unreadable `where` text are refused).

## Open

- Port the new row kinds into the Studio suite's own layer (`semantic-layer/ux/suite/semantic.js`) so the suite's
  shelves get them too; the kit proves them first on real challenge data.
- ChatGPT/Codex (W05-W08) and Gemini/Antigravity (W09-W12) entries, then challenge rounds and synthesis (P35).
