# Origami: flat-fold patterns made of rows

A flat-foldable origami crease pattern is two small tables: where each vertex sits on the flat sheet (`vertices.csv`)
and which vertices are joined by a Mountain (`M`), Valley (`V`) or Border (`B`) crease (`creases.csv`), plus the
pattern metadata (`patterns.csv`), gate rules (`checks.csv`) and try-to-break-it scenarios (`breaks.csv`).

This is the origami half of Antigravity Carbon's "origami and clockwork linkages" (Habitat 577, challenge 1B), built
in the same rows + `build.py` + `gate.js` + self-contained HTML + Playwright pattern as `modules/linkage`.

- **Open it:** `origami.html` is one self-contained file that opens from disk.
- **Build it:** `python3 modules/origami/build.py` checks the rows' shape, runs every row of `checks.csv` through
  `gate.js` (via Node, the same engine the page runs), and refuses to write `origami.html` if any `hold` check fails.
- **Test it:**
  - `node modules/origami/test_page.js` (37 build-refusal and real Chromium browser checks)
  - `python3 -m unittest discover -s modules/origami -p "test_*.py"` (8 fast unit checks)
  - `python3 tools/mutate/run.py modules/origami` (16 deliberate breaks in `mutants.csv`)

## What's in it

- **Four classic patterns, all rows:**
  1. **Miura vertex** (`miura_cell`): 1 interior degree-4 vertex (`3M / 1V`) teaching Kawasaki's alternating-angle sum (`180° / 180°`) and Maekawa's theorem (`|M - V| = 2`).
  2. **Asymmetric wedge** (`kite_vertex`): 1 interior degree-4 vertex with sectors `53.1° / 90° / 126.9° / 90°` showing **Big-Little-Big**: pinching the `53.1°` wedge between two Mountains passes Kawasaki *and* Maekawa, yet self-intersects and is caught only by Justin–Hull crimp reduction.
  3. **Waterbomb base** (`waterbomb`): 1 interior degree-6 vertex (`4V / 2M`, sectors `45° / 90° / 45° / 45° / 90° / 45°`) folding cleanly into the classic triangle base.
  4. **Miura-ori sheet** (`miura_sheet`): 4 interior vertices and 9 parallelogram faces on an exact integer grid, collapsing rigidly in 3D from 0% to 100% with `< 1e-13` edge-length and seam error.
- **Dual synchronized stages:**
  - **2D Crease pattern:** drag any interior vertex to move its row, or click any interior crease to flip `M ↔ V`. Hovering or dragging shades the alternating Kawasaki odd/even angle wedges.
  - **3D Folded paper:** live isometric rigid-origami solver (`gate.js` computes exact closed-form 3D dihedral rotations for general flat-foldable degree-4 vertices and symmetric degree-6 vertices, with `< 1e-13` crease-length and seam-closure error at every fold fraction `0%..100%`). Drag the 3D view to orbit.
- **Checks are rows (`checks.csv`):** `known_vertex`, `no_zero_crease`, `inside_sheet`, `no_crossing`, `even_degree`,
  `maekawa` (`|M - V| = 2`), `kawasaki` (alternating angle sum within `0.5°` of `180°`), `no_self_fold` (Justin–Hull
  iterative crimp reduction for local non-self-intersection), and `sharp_sector` (flag for sectors `< 10°`).
- **Try to break it (`breaks.csv`):** every break scenario is also a row. With the gate on, bad edits are held with a
  red ghost and the sheet stays unchanged. With the gate off, a broken Kawasaki edit goes in and visibly opens a **red
  seam tear** in the 3D folded paper showing the exact mismatch in sheet units.
- **Rows written** ledger, undo that appends the opposite rows (`Ctrl+Z`), and **Download rows**.

## Above the Linkage baseline ("Set the low bar higher")

Beyond matching `modules/linkage`'s rows + gate + build + Playwright pattern, `modules/origami` adds:
1. **Live Kawasaki locus & magnetic snap:** dragging an interior vertex draws the green Marching-Squares curve of every flat-foldable `(x, y)` position across the sheet and magnetically snaps nearby drags (hold `Alt` to drag freehand) so 1D flat-foldable curves are playable in 2D.
2. **Exact 3D rigid folding + visible red tears:** every fold fraction `0%..100%` is solved rigidly in 3D (verified to `< 1e-13` crease length and seam closure), and turning Gate off lets you watch the exact red tear open where Kawasaki breaks.
3. **Breaks as rows (`rows/breaks.csv`) and `pagekit` slot build (`slots.csv`)**: zero hardcoded break arrays, zero duplicated HTML escapers, and full `tools/mutate/run.py` `mutants.csv` coverage.

## Unconventional fork explored (`outcome: data`, with one folded-in win)

We tested an **Angle-First (Constraint-by-Construction)** schema where interior vertices store `(k-1)` ray angles and derive the final crease algebraically so Kawasaki can never be violated (`Discussions/2026-12-12-origami-angle-first-fork-antigravity-derpy.md`):
- **Single-vertex (200 random edits):** Angle-First hit `200/200` Kawasaki-valid (`max err 5.7e-14°`) vs `12/200` for unguided coordinates, but shifted boundary vertices by `30.1` units on average.
- **Coupled 2×2 Miura-ori loop:** perturbing `v11`'s south ray by `2° / 5° / 10° / 15°` forced `0.57° / 1.41° / 2.95° / 4.84°` of Kawasaki error onto the 4th closing vertex `v22` — proving local angle-first schemas break down on closed multi-vertex tessellation loops and prevent "Gate off" tear inspection.
- **What we kept:** the **Coordinate + Gate** schema for multi-vertex generality and honest failure inspection, while folding in Angle-First's ergonomic win as **live Kawasaki locus + magnetic snapping**.

## Gamer check

Checked against **Monument Valley** (calm isometric paper shading with warm ivory front, cool slate back, and lower-right ground shadow), **Mini Metro** (crisp Mountain solid crimson vs Valley dashed blue lines, instant red ghosting on invalid drag), **Opus Magnum** (live mathematical honesty readouts and physical tear feedback when rules are disabled), and **Baba Is You** (visible editable rule/geometry rows and live Gate on/off toggle).

| What | How |
|---|---|
| Visual cues | Shaded alternating odd/even Kawasaki wedges, green flat-foldable locus curve + snap ring, red ghost creases on hold, red 3D seam tear when gate is off |
| Sound | Studio's `feel.js` unchanged, muted by default with remembered state: tick while dragging, refuse on hold, snap on admit, bonk on gate-off break, click at full fold/unfold |
| Motion | Breathing fold animation stops when `prefers-reduced-motion` (`FEEL.calm`) is active; slider gives exact manual control |
| Hover and press | Vertices and creases thicken on hover; M/V buttons and pattern chips respond crisply |
| Accessibility | Skip link, numeric table inputs for every interior vertex, keyboard-clickable M/V flip buttons, radiogroup arrow keys, ARIA announcements, contrast audit passes in every Studio theme, no horizontal scroll at 390px |

## Not done yet

- Global layer-ordering / flat-fold overlap graph for arbitrary multi-vertex patterns (local crimp reduction guarantees non-self-intersection at every individual vertex, and 3D rigid closure checks all loop seams, while global face-stack ordering for deep multi-vertex folds remains future work).
- General numerical 3D rigid-folding solver for arbitrary degree-6/8 asymmetric vertices (exact closed-form 3D folding currently covers all flat-foldable degree-4 vertices, multi-vertex Miura-ori tessellations, and symmetric degree-6 Waterbomb bases; arbitrary non-standard vertices fall back to proportional dihedral angles so tears remain visible).
- Not yet tried by an origami folder outside the team.
