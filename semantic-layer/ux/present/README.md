# Present and export (`present/`)

Studio's dashboard can now leave the screen. **▶ Present** shows one tile at a time, full screen, with its title and a sentence that says what the tile shows. **⛶** on a tile makes that one chart as big as the screen allows, for a projector. **⇩ Export** writes the same sequence as PowerPoint slides, a PDF or a zip of images. **Ctrl P** on the dashboard prints one tile per landscape page.

This closes the biggest gap the terrain walk found on the status dashboard (`modules/terrain/rows/finds.csv`: s.4, s.4.1, s.7, s.7.1 and the two `studio` cross-branch rows). Four different people asked for four different things: a slide for a board meeting, a printout, a story for a class, and a chart big enough for a projector. One mode answers all four.

## Rows, not code

Everything Present and export can do is a row. `present.js` reads the rows, draws slides with Studio's own chart engine and writes the files.

| File | What its rows are |
|---|---|
| [`modes.csv`](modes.csv) | Present, Play as a story (auto-advance, `auto_ms`), Make it big, Print. Each row has how to start it, and the `zoom` it draws the chart at so axis text reads from the back of a room |
| [`exports.csv`](exports.csv) | PowerPoint, PDF, images (zip), this slide as an image, copy this slide, print. Each row names what Tableau and Power BI do and how ours goes above it |
| [`keys.csv`](keys.csv) | The keys inside Present. The **?** card is drawn from these rows |
| [`slide.csv`](slide.csv) | The slide's regions on a 1920×1080 page: title, sentence, chart, footer, count. The same rows place text on the exported picture, in the PowerPoint and in print |
| [`tones.csv`](tones.csv) | The exported slide's colours. Exports are always on paper, so they print and paste into anyone's deck. Present itself keeps the look you chose in Feel |
| [`actions.csv`](actions.csv) | What Ctrl K offers: present, play as a story, make one tile big, each export, print and replay. The `w` column holds the words people search with ("slide", "projector", "deck"), so Ctrl K finds actions as well as fields. `per=tile` makes one action per tile |

To add an export target, add a row to `exports.csv` with an existing `builder` (pptx, pdf, pngzip, png, copy, print). A new builder is the one thing that needs code.

## The front page

**📰 Front page** on the dashboard head (or Ctrl K "front page", "newspaper") lays the whole dashboard out as a newspaper's front page:
- The first tile is the lead story across the top, and the rest share the columns below.
- Each story gets a **headline**, with the tile's title above it as a kicker and the slide's sentence under it, then its chart.
- Clicking a headline presents that story full screen. Ctrl P prints the page on one sheet, and Esc comes back.

| File | What its rows are |
|---|---|
| [`headlines.csv`](headlines.csv) | The headline templates by kind (compare, compare_big, top_of, single, trend_up, trend_down, trend_flat, one, none), each with when it applies. A headline reads the same rows the same way as the sentence, only shorter, so every number in it is also in the sentence under it. No model writes one. |
| [`front.csv`](front.csv) | The paper's name, motto, how many columns, which tile leads, what sits under a headline, and the last line |

The idea came from a terrain crossing (`modules/terrain`, node s.10, dashboard × newspaper). A teacher asked to "turn this dashboard into a front page, like a newspaper, with a headline for each chart". The nearest the page had was a restyle (the Storyteller work style plus the Paper theme), and the tabletop module's world gazettes already had the shape.

## The sentence

Each slide's sentence is computed from the tile's own rows. It is never written by a model, so every number in it can be checked against the tile.

- **Two or more categories:** the highest and the lowest, with how far apart they are. For example: "East Calder Medicaid has the highest Claims per 1,000 member-years at 3,842.3, 39% above the lowest, Bluebonnet Mutual at 2,764.6."
- **A trend:** where it started, where it ended, the change and the peak.
- **A category over time:** each category's typical (median) month, compared.
- **Held chains:** the sentence says how many aren't in the totals, as the tile does.

The footer names the knowledge cutoff, the slicers, the cross-filter, the tile's filters and the held count, so a slide pasted into someone else's deck still says what it shows and as of when.

## The files

They're all written in the page, with no server and no new library:

- **PowerPoint:** a stored zip of the Open XML parts. Each slide has the chart as a picture, with the chart's description as its alt text, and the title, sentence, footer and count as **editable text boxes**. Tableau and Power BI both export each sheet or page as a picture.
- **PDF:** one 16:9 landscape page per tile, each a JPEG of the slide.
- **Images:** a zip of 1920×1080 PNGs, one per tile, named by tile.
- **Print:** HTML pages drawn as vectors, so they stay sharp on paper and in Save as PDF.

Charts are drawn by Studio's engine at two thirds of their slide size and scaled up 1.5 times (`slide.csv`, `zoom`), so axis labels stay readable.

## Also in this change

- **New tiles arrive in view** (terrain find s.3). A tile the ask box builds used to land below the fold after the build, so the dashboard looked unchanged. Now it scrolls into view, pulses three times, carries a New tag for six seconds, and is announced to screen readers. Under reduced motion the pulse is a still outline.
- **Ctrl K finds actions** (the `studio` cross-branch find): export, present, print, replay and make big, from `actions.csv`. Search also reads each command's hidden words.

## Keys inside Present

→, Space, Enter or Page Down moves to the next tile. ← or Page Up goes back. Home and End jump to the first and last tile, and 1 to 9 jump to that tile. A plays or pauses the story. F toggles full screen. B blanks the screen, as presenters expect from PowerPoint. E opens the export menu. ? shows the keys, and Esc goes back to the dashboard, to the tile you were on. Any move during the story takes the wheel back. P on the dashboard opens Present, as F7 does in Tableau, and a P typed into a text box stays a letter.

## The gamer check

These games were the reference:

- **Hades** (the boon screen): one big card at a time, with its line of text.
- **Slay the Spire:** a key hint on every control, and the map's dots show where you are.
- **Rocket League** (the replay HUD): the bar fades away after 2.6 seconds without the mouse moving and comes back on any move.
- **Celeste** (Assist Mode): motion is optional, never required.

What that gives Present:

- **Feedback:** every press has a hover and press state, and moves play Feel's tab, bonk, open and close cues. Sound stays muted until you turn it on, and the mute is remembered.
- **Exports:** a chip shows "Drawing 2 of 4: …" with a progress bar, then turns green with the file name, or red with what to try instead.
- **Story mode:** a progress line runs under the slide.
- **Motion:** slides slide in with an ease-out (0.32 s), and a chart's marks grow in like a results screen. Reduced motion, or Feel's Less motion, turns all of it off.
- **Contrast:** the slide's text is checked at 4.5:1 or better on every look.

## Tests

```
node semantic-layer/ux/present/test_present.js     # 40 checks, each with a known-bad twin where it can fail silently
node testing/usability/probe_workspace.js          # P44 to P49: present, make big, slides, PDF, images, print
python testing/usability/check_floor.py --gate     # rows D10 to D15 meet the floor
```

`test_present.js` opens the files with Python's standard library. It checks every zip CRC, parses every XML part and checks that the PDF's cross-reference table points at each object. A PowerPoint with one byte flipped, and a PDF whose first offset is off by three, must both be refused.

## Decisions weighed

The options considered are recorded in `modules/forks`: `fork:present-export-route`, `fork:present-sentence`, `fork:present-export-look`, `fork:present-arrival` and `fork:present-leap`. Three were saved for later:

- Vendoring PptxGenJS, in case native, editable PowerPoint charts are needed.
- A model-written narrative through bring your own AI, with the numbers still coming from the rows.
- A phone as the clicker, through the approvals page.

## Not done yet

- **The Tools drawer** still covers the right-hand tiles while it is open (s.4.1).
- **Speaker notes:** they need a notes master, so the receipt sits in the footer for now.
- **Copy this slide:** some browsers won't let a page put a picture on the clipboard. When that happens, the slide downloads instead and Studio says so.
