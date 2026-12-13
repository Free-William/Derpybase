# Present and export (`present/`)

Studio's dashboard leaves the screen without losing its vectors, its words or its provenance. **▶ Present** shows one tile at a time, full screen, with its data-computed takeaway sentence and a zero-help **Teacher Control Dock**. **⛶** on a tile makes that one chart as big as the screen allows, for a projector. **⇩ Export** writes the same sequence as native editable PowerPoint slides (`.pptx`), a selectable-text vector PDF (`.pdf`), a classroom **Predict → Reveal** deck, a **Speaker Notes Handout**, or a zip of 1920×1080 PNGs. **Ctrl P** on the dashboard prints one tile per landscape page.

This closes the terrain walk findings on the status dashboard (`modules/terrain/rows/finds.csv`: s.4, s.4.1, s.7, s.7.1 and the two `studio` cross-branch rows) and raises the Challenge `C06` bar above bitmap-wrapper exports and hidden presenter hotkeys.

## Rows, not code

Everything Present and export can do is a row in `present/*.csv`:

| File | What its rows are |
|---|---|
| [`modes.csv`](modes.csv) | Present, Play as a story (`auto_ms`), Make it big (`spotlight`), Print, and **Predict before reveal** (`predict`). Each row sets how to start it and the base `zoom` for back-of-room legibility |
| [`exports.csv`](exports.csv) | PowerPoint (`.pptx`), PDF (`.pdf`), Predict → Reveal (`.pptx` and `.pdf`), PDF Handout + Speaker Notes (`.pdf`), images (`.zip`), single slide (`.png`), clipboard copy, and print. Each row names its `builder`, `variant`, what Tableau and Power BI do, and how ours goes above them |
| [`keys.csv`](keys.csv) | Both the keyboard shortcuts inside Present, the **?** card, and the 1-click **Teacher Control Dock** buttons (`dock`, `icon`, `tip`) |
| [`slide.csv`](slide.csv) | Slide regions on a 1920×1080 canvas: `title`, `sentence`, `chart`, `predict`, `notes`, `footer`, `count` |
| [`tones.csv`](tones.csv) | Paper-first export palette (`ink`, `muted`, `paper`, `accent`, `soft`, `line`, `warn`), all verified at WCAG AA/AAA contrast |
| [`actions.csv`](actions.csv) | What `Ctrl K` offers across Present modes, classroom Predict mode, all exports, print and tile replay |

To add an export target, add a row to `exports.csv` with an existing `builder` (`pptx`, `pdf`, `pngzip`, `png`, `copy`, `print`) and optional `variant` (`predict`, `notes`).

## The files (zero external libraries, zero server)

- **Native Editable OOXML PowerPoint (`.pptx`):** Valid stored ZIP of Open XML parts (`[Content_Types].xml`, `presentation.xml`, `slideMasters`, `notesMasters`, `slideLayouts`, `theme1.xml`, `slides/slideN.xml`, and `notesSlides/notesSlideN.xml`).
  - Every title, takeaway sentence, chart axis/mark label, provenance footer and slide count is a **real editable DrawingML `<a:t>` text box**.
  - Tabular tiles export as **real editable `<a:tbl>` PowerPoint tables** (`<a:tr>`, `<a:tc>`), never a picture of a table.
  - Chart marks (bars, treemap rectangles, axes, gridlines, scatter dots, and cubic Bezier Sankey ribbons with `<a:alpha>`) export as **crisp native DrawingML `<p:sp>` vector shapes** (`0` raster PNG chart blobs).
  - Every slide carries **native `notesSlideN.xml` speaker notes** with the takeaway, classroom discussion prompt, top figures, provenance receipt, and any teacher note typed in Present.
- **Native Selectable-Text Vector PDF (`.pdf`):** Standards-compliant multi-page 16:9 landscape `%PDF-1.4` (`960 × 540 pt`) with exact byte-offset `xref` table, embedded `/Type1` `/WinAnsiEncoding` fonts (`Helvetica`, `Helvetica-Bold`, `Courier`), `/ExtGState` translucency, crisp PDF vector paths (`re`, `m`, `l`, `c`, `f`, `S`), and **100% selectable `BT ... Tf Td/Tm (...) Tj ET` text streams** (`0` `/DCTDecode` JPEG slide blobs).
- **Predict → Reveal & Speaker Notes Handouts (`.pptx` / `.pdf`):** One-click classroom variants that pair a masked *"What do you predict?"* prompt slide with its measured data reveal slide, or place full selectable Speaker Notes underneath each slide.
- **Images & Print:** 1920×1080 PNG zip/single-slide export and vector `@media print` pages.

## Zero-help Teacher Control Dock (`<= 1` click)

Every presenter aid sits un-nested (`<= 1` click) on the dock, driven by `keys.csv`:

1. **⊞ Slides (`G`):** Visual slide overview grid showing slide number, chart type, title and takeaway to jump anywhere in one click.
2. **🎯 Predict (`P`):** *Predict Before Reveal* classroom mode (U9 unconventional fork, kept as rows) — masks the winning marks and table figures behind an *"Ask the class first"* card with clickable candidate pills from the tile's own rows, then reveals the measured answer on `Space` or **Reveal answer**.
3. **⏸ Focus (`B`):** Calm classroom pause card (*"Eyes up front — discuss with your partner"* on a high-contrast slate card, rather than a dead black screen that looks like an unplugged projector).
4. **◎ Pointer (`L`) & `A−` / `A+` (`-` / `+` / `0`):** High-visibility spotlight callout ring that tracks the teacher's pointer, plus remembered back-of-room text zoom (`85%`–`145%`) scaling slide typography and chart labels together.
5. **🗒 Notes (`N`):** Non-modal Speaker Notes & Classroom Pacing Timer drawer (`1m`, `3m`, `5m`, pause/reset, smooth progress bar) plus a per-slide teacher scratchpad saved in `localStorage` and exported straight into `.pptx` `notesSlides` and `.pdf` handouts.
6. **♪ Sound (`M`):** One-click toggle for Studio's shared `FEEL` WebAudio chimes with remembered mute (`derpy-sound`).

## The gamer check (U4)

Checked against:

- **Jackbox Party Pack** (group prompt → vote → reveal loop): *Predict Before Reveal* turns any chart or table into a shared prediction round with candidate pills and a clean reveal beat.
- **Dorfromantik** (calm focus & zero-anxiety pacing): *Classroom Focus* (`B`) and the *Classroom Pacing Timer* (`N`) use calm surfaces and smooth progress bars with no flashing alarms.
- **FTL: Faster Than Light** (1-level tactical HUD): every presenter tool is visible at depth `<= 1` with its key hint and `aria-pressed` state.
- **Hades, Slay the Spire, Rocket League & Celeste:** one big card per view, dot map, 2.6 s idle dock fade (held open whenever a drawer or grid is active), WCAG AA `>= 4.5:1` contrast across every `FEEL` theme, and instant stillness under `prefers-reduced-motion` or Feel's *Less motion*.

## Tests

```
node semantic-layer/ux/present/test_present.js     # 60 checks: UI, teacher HUD, 12/12 OOXML+PDF structural audits & known-bad twins
python tools/core-line/check.py
python tools/dup-scan/check.py
```
