# bi-your-layer: your semantic layer in, a better one and a dashboard out

**What it shows.** Will's seven-step loop, end to end, for both tools, on one page a person drives with a mouse:

1. **Import** the team's own semantic layer and its metadata: their Tableau data source (`Claims (Heronwood).tds`, with
   the workbook that uses it) or their Power BI project (`Heronwood Claims.pbip`, TMDL model plus a report).
2. **See it** with our metadata visualizations: a model map, health meters with the issues behind them (numbered
   captions, database names, summed ratios, missing descriptions, auto date tables), the data pane before and after,
   and a field card with the gathered statistics.
3. **Enrich** it: take what our layer, our rules or the fill pass propose, one by one or a source at a time, or write
   your own (rename, describe, move to a folder, hide, from the right-click menu or the editor). Undo and redo all of it.
4. **Build a dashboard** from six sheets and four layouts. The axis titles are your captions, so a rename shows up there.
5. **Save** files the tool opens:
   - Tableau: a `.twbx` holding the improved data source, one native worksheet per sheet and a real Tableau dashboard
     (zones placed as you laid them out), plus the team's `.tds` edited in place, to publish over the old one.
   - Power BI: a `.pbip` with the improved model and a "dashboard" report page holding native visuals where you placed
     them, with the demo rows inside so it opens anywhere, plus the team's own model edited in place (still pointing at
     their warehouse; commit the changed `.tmdl` files and the diff is the review).

Every field, column, table, measure, calculation and connection name is kept. Only captions, descriptions, folders,
order, formats, default totals, drill paths and (one at a time, never in a "take all") hides change. Power BI names are
never written: a suggested name is kept for the model's owner.

![Your layer, made more useful](../../docs/images/bi-your-layer.gif)

Full clip, both tools: [bi-your-layer.mp4](../../docs/videos/bi-your-layer.mp4).

## Build it

```
python3 your_layer.py build OUT     # team files (via bi-improve, pbi-improve), proposals, profiles -> OUT/data.json, OUT/base/
python3 make_page.py OUT            # OUT/your_layer.html: one file that opens from disk
node test_your_layer.js OUT         # the whole journey in Chromium for both tools at three widths, then check_saved.py
node test_twin.js OUT 40            # 40 random approval sets: the browser writers must equal the Python modules
node mutations.js OUT               # 17 known-bad copies; every one must be caught
node record_clip.js OUT DEST        # DEST/bi-your-layer.webm
```

Optional validators, as for the other BI modules: `DERPY_TWB_XSD` (Tableau's published schema, advisory),
`DERPY_PBIR_SCHEMAS` (Microsoft's report schemas) and `DERPY_TOMCHECK` (Microsoft's TOM loads the model). Playwright is
found through `NODE_PATH=$(npm root -g)`.

The page is built from rows: `tiles.csv` (each sheet: its mark, its Tableau shelves, its Power BI visual and roles),
`layouts.csv` (slot fractions), and `parity.csv` (each command, its depth here and the parity floor row it answers).
The pictures are drawn by Studio's DViz (`semantic-layer/ux/viz/viz.js`, read only).

## How the files are written

The page writes the files in the browser with `writers.js`, a line-for-line port of T1b (`bi-improve/improve.py`
`write_back`) and P1b (`pbi-improve/pbi_improve.py` `write_back`), plus two new writers:

- **Tableau dashboard**: `<dashboards><dashboard>` with a fixed 1280×800 size, a layout-basic root zone, a title zone
  and one zone per sheet in Tableau's 100000-unit coordinates, and the matching `<window class='dashboard'>`. The shape
  follows dashboards saved by Tableau Desktop.
- **Power BI page**: the kept visuals moved to your slots (the page height comes from the round trip's `_page_height`),
  titled, the page renamed and made the active page.

The `.twbx` and `.pbip` downloads are stored zips the page builds itself (CRC-32, fixed dates).

## Checked, and not yet

Checked here:
- **Twin:** `twin.py` reruns every approval set through the Python modules. Tableau output must match on canonical XML,
  Power BI byte for byte. The random sets include person edits, deliberately bad values and hides on fields the sheets
  use. 40 of 40 match.
- **Saved files** (`check_saved.py`, a second reader of what the browser downloaded): the `.tds` equals its twin and
  `untouched()` holds; the `.twbx` zip is sound (local headers agree with the central directory), its data source
  equals the twin, it holds one dashboard whose zones name real worksheets and don't overlap, and its windows line up;
  the Power BI team model equals its twin byte for byte, keeps every name, and its page holds every placed visual with
  no overlap; both Power BI copies pass Microsoft's PBIR schemas and load in TOM. 38 of 38 checks pass.
- **Browser:** 67 checks over the whole journey for both tools at 1280, 1440 and 1920 wide, with no console errors.
  The rail, keyboard (1–5, Ctrl+Z, Ctrl+Y, Ctrl+S, /, Esc, Shift+F10), right-click menu, drag and press-then-place all
  work.
- **Parity floor:** every command in `parity.csv` is reached in no more actions than Tableau or Power BI need (rows
  N01, N03, N04, C01, W06, W08, E01 of `testing/usability/parity_floor.csv`), measured by the test, not claimed.
- **Mutations:** 17 of 17 known-bad copies of the writers, page and checker are caught.
- **Gamer check:** sound is off until you turn it on and stays mutable; "less motion" follows the system setting.

Not yet:
- Opening these exact files in Tableau Desktop and Power BI Desktop. The data source parts are T1b and P1b, which
  BEAST-Claude has opened before; the dashboard zones and the dashboard page are new.
- Tableau's shape check flags R6 ("no `<columns>` list") on the workbook. The round trip's writer has made that choice
  since BEAST's Habitat 534 run, and the base workbook flags it too, so `check_saved.py` only fails on new findings.
- A live connection: the page reads the team's files. Tableau's REST and Metadata APIs come with T6.

Everything is invented (SYNTHETIC). Code Apache-2.0.
