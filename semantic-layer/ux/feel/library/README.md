# Feel library: game feel and UX effects as rows

Hover, press, focus, pulses, swells, rebounds, see-through panels and depth, mined from the places UX designers and game developers actually learn them, and written down as rows that **any element of the same kind takes**. A pattern written for `bubble` plays on every bubble in Studio, a plugin or a demo, in SVG or HTML; where the GPU draws the mark, the row names the `engines/rows/effects.csv` columns it drives, so the two stay one idea.

Open `index.html` in a browser. Point at, click, tab through or drag anything; the panel on the right lists every pattern with where it came from, and **Play** shows it on the dashboard. The same page comes in two very different forms (P44):

| Desk | Arcade |
|---|---|
| ![Desk: a calm dashboard, a drawer of folding sections on the right](feel-library-desk.png) | ![Arcade: neon marks, a glyph rail on the right whose card stacks slide over](feel-library-arcade.png) |
| Amounts and curves as written. The library is a right-hand drawer of folding sections; it folds to a 40 px tab. | Half again as far from rest, springier curves that overshoot. The library is a 92 px rail of glyphs; each opens one stack of cards that slides over in 3-D. |

The full list with every credit is [CATALOG.md](CATALOG.md) (generated).

## The rows

| File | One row is |
|---|---|
| `rows/patterns.csv` | an effect: family, the element kinds it applies to, the trigger, its shape (`to` a state, `from` a state, or a `blip`), what it does (`scale=1.08 glow=0.3`), duration, curve, repeat, stagger, what Calm does, what reduced motion does instead, the solid form for reduced transparency, the feel cue it plays, the feel trick it already is, the GPU columns it drives, its sources, a Game UI Database search for a person, and why |
| `rows/sources.csv` | where an idea or a value came from: licence, how we use it (`values`, `pattern`, `asset`, `tool`, `reference`), and the credit line |
| `rows/elements.csv` | an element kind (bar, line, bubble, node, tile, button, chip, panel, label...): the channels it accepts and the ones it never takes |
| `rows/channels.csv` | what can change (scale, lift, glow, rim, outline, dim the others, trace, hold...) and whether it moves |
| `rows/triggers.csv` | the state machine (after Rive's): each trigger, its layer, which trigger it undoes, and the event that fires it |
| `rows/durations.csv` | Material 3's duration tokens, plus the time each spring takes to settle |
| `rows/looks.csv` | Desk and Arcade: how far from rest, how long, and which curves swap |
| `rows/guards.csv` | the 16 rules every row is checked against, each with its source and why |
| `../../viz/geometry/rows/curves.csv` | the curves, shared with the chart engine: Material 3's easings and springs, Penner's back/expo/quint/cubic, and the Desk and Arcade GPU springs written as formulas |

## Where it came from

24 sources, each with its licence, in `rows/sources.csv`. In short: **Material 3 motion** (duration tokens, easing curves and springs, Apache-2.0 values), **Apple's Human Interface Guidelines** (brief feedback, little motion on frequent interactions, cancellable, never the only signal, no sway near 0.2 Hz, fade rather than fly), **Robert Penner's easing equations** (BSD; easings.net used only to compare), **Rive** (state machines), **Motion** (springs set by a felt duration), **GSAP** (stagger; not vendored, its licence isn't open source), **Juice It or Lose It** (Jonasson and Purho) and **The Art of Screenshake** (Nijman: hit pause, permanence), the **Designing Game Feel** survey (Pichlmair and Johansen), Kao's juiciness study, and two studies of juice in charts (**Juicy Interactive Visualization**, Liang, Chen and Harrison; **Juicy or Dry?**, Campos). Asset sources we may use later are recorded with their terms: **Kenney** (CC0), **game-icons.net** (CC BY 3.0, credit each author), **Freesound** (CC0 or CC BY only), **jsfxr** (a tool; what it makes is ours), **Lottie** (Lottie Simple License). **Game UI Database** and **Shadertoy** are reference-only: the first asks that its content not feed machine learning, so it was not mined (each pattern carries a search a person can run there instead), and Shadertoy's usual licence is non-commercial share-alike.

What the research says, and what we took from it: moderate juice beats none and beats extreme (Kao); in charts the gains came from feedback after an interaction, not from more intensity (Liang et al.); and juice can cost correct answers (Campos). So every pattern answers something you did, amounts are capped (G09), labels and values are never touched (G08), and idle decoration is a trial at most.

## The guards

`node build.js` refuses any row that breaks one, naming the guard. Highlights: no more than three changes of light a second (G01, WCAG 2.3.1); no loop near 0.2 Hz (G02, Apple); every loop stops under Calm (G03, WCAG 2.2.2); reduced motion moves nothing (G04, WCAG 2.3.3) and meaning survives without motion (G05); hover, press and focus are felt within 250 ms, springs included (G06); every channel fits its element, so a bar never scales about its centre and a label never glows (G07, G08); moderate amounts, checked after Arcade's gain (G09); sound only through existing feel cues, off until switched on (G11); see-through surfaces have a solid form (G12); every source has a licence and credit, and only licences we can ship become assets (G13, G14). The applier keeps the same rules at run time: nothing blocks input, a press can't stick down, and the focus ring follows keyboard focus.

## What stays code, and why

`fx.js` draws each **channel** (a transform, a filter, a shadow, a ring, a rolling number, a trace dot) and wires each **trigger** (pointer, keyboard, focus, `aria-pressed`). It knows no pattern by name. Curves play through the Web Animations API, a bezier as `cubic-bezier()` and any other curve row sampled into CSS `linear()`, so a spring needs no animation loop. Studio's Calm flag (`body[data-calm]`, the one the GPU engines read) and feel's Less motion both count as Calm. `build.js` checks the guards with the same parsing and look math as `fx.js`, and writes `fx_rows.js` and `CATALOG.md`.

To use it on any page: load `fx_rows.js` then `fx.js`, mark elements with `data-fx="<kind>"`, call `FX.bind(document)`. For events only the page knows: `FX.enter(els)`, `FX.changed(el, from, to)`, `FX.commit(el)`, `FX.refuse(el)`, `FX.done(el)`, `FX.error(el)`, `FX.edge(el)`, `FX.open(panel)`, `FX.live(el, on)`. Narrow or widen what an area takes with `data-fx-use` / `data-fx-skip`.

## Tests

- `node build.js --check`: every guard holds and the generated files are current.
- `node test_library.js`: 50 checks, including a known-bad row for every guard, the Desk and Arcade math, and that the `rebound_desk` and `rebound_arcade` curve rows follow the GPU's own springs (integrated from `effects.csv`) to within 1%.
- `node test_fx.js` (Playwright): 47 checks in both looks: every pattern plays on every kind it names, hover lights and plays back, a bar never scales, labels are never animated, presses come back up, the focus ring follows, pulses stay under 3 a second, the panel's text keeps 4.5:1 with black or white behind the glass, Calm stops loops, reduced motion moves nothing (even if a row slipped a move in), solid panels drop the blur, sound starts off.
- `python tools/mutate/run.py semantic-layer/ux/feel/library`: 17 deliberate breaks in the checker, the applier and the rows; all 17 are caught.

## Next

- The GPU round on subtle interactions can read `gpu` and `why` here: each pattern names the `effects.csv` columns it maps to.
- Studio's suite and the plugins don't load `fx.js` yet; `feel/` tricks marked `existing` would then be retired into rows.
- Trials (`hover_preview_ghost`, `live_beacon`, `idle_breath`) wait for a person to try them.
