# bi-your-layer: your semantic layer in, a better one and a dashboard out

**What it shows.** Will's seven-step loop, end to end, for both tools, on one page a person drives with a mouse:

1. **Import** the team's own semantic layer and its metadata: their Tableau data source (`Claims (Heronwood).tds`, with
   the workbook that uses it) or their Power BI project (`Heronwood Claims.pbip`, TMDL model plus a report).
2. **See it**, theirs and then ours. First the layer as the team's tool shows it (its own data pane, fields with problems
   marked) beside what a field carries there and in ours (`become.csv`). One press, **Make it ours**, takes what our
   semantic layer holds: each name flies from the tool's pane into ours, where every field shows its readable caption
   over the kept name, the table and column it comes from, its role, the problems fixed, its description, a built-in
   chart of its values and the gathered counts, beside a graph of the model. Ctrl+Z takes it back. Below that, our
   metadata visualizations: a model map, health meters with the issues behind them (numbered captions, database names,
   summed ratios, missing descriptions, auto date tables), the data pane before and after, and a field card with the
   gathered statistics.
3. **Enrich** it: take what our layer, our rules or the fill pass propose, one by one or a source at a time, or write
   your own (rename, describe, move to a folder, hide, from the right-click menu or the editor). Undo and redo all of it.
4. **Build a dashboard** from six sheets and four layouts. The axis titles are your captions, so a rename shows up there.
5. **Save** files the tool opens:
   - Tableau: a `.twbx` holding the improved data source, one native worksheet for each sheet you placed and a real Tableau dashboard
     (zones placed as you laid them out), plus the team's `.tds` edited in place, to publish over the old one.
   - Power BI: a zip holding a `.pbip` project with the improved model and a "dashboard" report page holding native visuals where you placed
     them, with the demo rows inside so it opens anywhere (press Refresh: a project carries no data cache, and the first Refresh of a fresh copy can stop on a cyclic-reference error that a second Refresh clears; see below), plus the team's own model edited in place (still pointing at
     their warehouse; commit the changed `.tmdl` files and the diff is the review).

Below the save cards, two panels drawn from `beyond.csv` say what this means: all the work happens here, in our
semantic layer, and lands in files the team opens in its own tool; and for the charts the tool can't draw, the free
[plugin](../bi-plugin/README.md) (a Tableau viz extension and a Power BI custom visual) brings them into its reports.

Every field, column, table, measure, calculation and connection name is kept. Only captions, descriptions, folders,
order, formats, default totals, drill paths and (one at a time, never in a "take all") hides change. Power BI names are
never written: a suggested name is listed in the page's receipt for the model's owner, and nothing goes into the files.

![Your layer, made more useful](../../docs/images/bi-your-layer.gif)

Full clip, both tools: [bi-your-layer.mp4](../../docs/videos/bi-your-layer.mp4).

## Build it

```
python3 your_layer.py build OUT     # team files (via bi-improve, pbi-improve), proposals, profiles -> OUT/data.json, OUT/base/
python3 make_page.py OUT            # OUT/your_layer.html: one file that opens from disk
node test_your_layer.js OUT         # the whole journey in Chromium for both tools at three widths, then check_saved.py
node test_twin.js OUT 40            # 40 random approval sets: the browser writers must equal the Python modules
node mutations.js OUT               # 17 known-bad copies; every one must be caught
node record_clip.js OUT DEST        # DEST/bi-your-layer.webm, plus bi-your-layer.marks.json (where each part starts)
```

Optional validators, as for the other BI modules: `DERPY_TWB_XSD` (Tableau's published schema, advisory),
`DERPY_PBIR_SCHEMAS` (Microsoft's report schemas) and `DERPY_TOMCHECK` (Microsoft's TOM loads the model). Playwright is
found through `NODE_PATH=$(npm root -g)`.

The page is built from rows: `become.csv` (what a field carries in Tableau's layer, in Power BI's, and in ours), `tiles.csv` (each sheet: its mark, its Tableau shelves, its Power BI visual and roles),
`layouts.csv` (slot fractions), and `parity.csv` (each command, its depth here and the parity floor row it answers).
The pictures are drawn by Studio's DViz (`semantic-layer/ux/viz/viz.js`, read only).

## How the files are written

The page writes the files in the browser with `writers.js`, a line-for-line port of T1b (`bi-improve/improve.py`
`write_back`) and P1b (`pbi-improve/pbi_improve.py` `write_back`), plus two new writers:

- **Tableau dashboard**: `<dashboards><dashboard>` with a fixed 1280×800 size, a layout-basic root zone, a title zone
  and one zone per sheet in Tableau's 100000-unit coordinates, and the matching `<window class='dashboard'>`. The shape
  follows dashboards saved by Tableau Desktop.
- **Power BI page**: a fixed 1280×720 page; the kept visuals moved to your spaces, titled, the page renamed and made the
  active page.

The `.twbx` and Power BI downloads are stored zips the page builds itself (CRC-32, fixed dates). A TMDL file saved with a
byte-order mark or Windows line ends keeps both, as P1b does.

The Python modules' own guards (T1b's `untouched()`, P1b's `_sig` read-back) run on the browser's output in the tests
and in `check_saved.py`; the page itself doesn't re-run them.

## Checked, and not yet

Checked here:
- **Twin:** `twin.py` reruns every approval set through the Python modules. Tableau output must match on canonical XML,
  Power BI byte for byte. The random sets include person edits, deliberately bad values and hides on fields the sheets
  use. Each case also runs on a copy of the Power BI project saved with a byte-order mark and Windows line ends, compared
  byte for byte. 40 of 40 match.
- **Saved files** (`check_saved.py`, a second reader of what the browser downloaded): the `.tds` equals its twin and
  `untouched()` holds; the `.twbx` zip is sound (local headers agree with the central directory), its data source
  equals the twin, it holds one dashboard whose zones name real worksheets, sit in the spaces `layouts.csv` gives them
  and don't overlap, and its windows line up; the Power BI team model equals its twin byte for byte, keeps every name,
  and its page holds every placed visual in its space; both Power BI copies pass Microsoft's PBIR schemas and load in
  TOM. 42 of 42 checks pass with all three validators set; `YL_STRICT=1` turns a skipped validator into a failure.
- **Browser:** 99 checks over the whole journey for both tools at 1280, 1440 and 1920 wide, with no console errors.
  The rail, keyboard (1–5, Ctrl+Z, Ctrl+Y, Ctrl+S, /, Esc, Shift+F10, F2, arrow keys in the field lists), right-click
  menu (it fits on screen), drag and press-then-place all work; focus comes back to the field after a menu or a rename;
  a bundle take never replaces your own edit; a drop from outside the page is ignored.
- **Parity floor:** every command in `parity.csv` is reached in no more actions than Tableau or Power BI need (rows
  N01, N03, N04, C01, W06, W08, E01 of `testing/usability/parity_floor.csv`), measured by the test, not claimed.
- **Mutations:** 24 of 24 known-bad copies of the writers and the page are caught.
- **Gamer check:** sound is off until you turn it on and stays mutable; sound and "less motion" are remembered, and
  less motion also follows the system setting.

In Desktop (BEAST-Claude, Habitat 559, Tableau 2026.3 and Power BI 2.160, on commit 38dd3fd5):
- Tableau refused the first `.twbx` (D2E8DA72): the dashboard carried `enable-sort-zone-taborder` bare. With it gone
  (fixed here, and `check_saved.py` now fails on any dashboard attribute beyond `name`), the dashboard, sheets,
  values to the cent, captions, descriptions, folders and order all passed.
- Power BI: the page, layout, values to the cent, nested folders, descriptions and unchanged names all passed. A
  project carries no data cache, so the page draws after a Refresh.

Rerun of kit v2 (BEAST-Claude, Habitat 574, on commit a288f780):
- Tableau: the `.twbx` opens straight onto the dashboard, three sheets where they were put, no dialog. Keyboard focus
  on dashboard zones isn't visible in Desktop at all (authoring or Presentation Mode), so the tab order could only be
  read from Layout > Item hierarchy, which matches the file's zone order (top left, top right, bottom left).
- Power BI, six fresh copies: the first Home > Refresh drew the page on 4 and failed on 2 with "A cyclic reference was
  encountered during evaluation" (once with auto date/time on, once with it off, on byte-identical files), and a
  second Refresh cleared both. Every drawn page matched to the cent. The model has no calculated columns, no
  bidirectional filters and no query that refers to another, so this reads as Desktop's parallel first load (a
  long-standing forum report, "Cyclic Reference Error on Initial Refresh"); the save card says to press Refresh again.

Not yet:
- The keyboard order of dashboard zones in a published view (needs a Server or Cloud site).
- Whether turning off parallel loading removes the first-refresh cyclic reference.
- Power BI line colours follow load order, not the payer; a measure the team left without a format (Allowed to Billed)
  stays General.
- Tableau's shape check flags R6 ("no `<columns>` list") on the workbook. The round trip's writer has made that choice
  since BEAST's Habitat 534 run, and the base workbook flags it too, so `check_saved.py` only fails on new findings.
- A live connection: the page reads the team's files. Tableau's REST and Metadata APIs come with T6.

Reviews (two fresh-context reviewers, Sonnet for code and claims and Fable for a gamer and usability check; both are
Claude models, so a review from another family is still owed). Fixed at the cause: Windows line ends and byte-order marks were lost on save; the workbook's own
refusal of a hide (its sheets use the field) went unsaid; a bundle take replaced your own edits; describing a measure
added a stray default-total row; a foreign drop broke the dashboard; the field menu ran off the bottom; focus fell to
the page after most actions; no F2 or double-click rename; numbers on the field card were all dollars; several texts
were below 4.5:1 contrast; the sound and less-motion options vanished once you scrolled; `check_saved.py` never checked
that sheets sit where you put them, and passed quietly with validators unset. Still open from the reviews: a
multi-select in the field lists, an inline editor for descriptions at the field (today the menu jumps to the editor
and comes back).

Everything is invented (SYNTHETIC). Code Apache-2.0.
