# bi-three-ways: bring your Tableau layer, leave three ways

**What it shows.** A team has a plain Tableau data source (the "bo-ring" Heronwood claims `.tds`: numbered captions,
flat folders, database names showing, one ratio summed). DERPYBase Studio connects to it, gathers its metadata and
statistics, and uses them to fill in every field card and every picture. Then you build a visualization and take it back
into Tableau or Power BI one of three ways, each with an honest receipt:

| Lane | You get | You give up |
|---|---|---|
| **1 · Native on our layer** | Only the tool's own visuals, but on our semantic layer (T1b's write-back: 30 fields re-captioned, described and filed, every original field and calculation name kept, in the `.tds` and in the workbook). A `.twbx` and a Power BI project with one native sheet per chart, carrying a snapshot of the demo rows (point them at your warehouse to refresh). | Anything the tool can't draw itself. A Sankey becomes "Paid by care setting and payer"; the receipt names what is lost. |
| **2 · Every visualization** | All 26 of ours (8 charts, the 10 hybrids, the 8 flows), drawn in full. Charts the tool draws natively travel whole in the file. | The rest travel as a frozen picture (SVG) plus the nearest native sheet: it looks right, but it doesn't refresh, filter or answer clicks. |
| **3 · Our suite, inside the tool** | Build in Studio; our plugin (PR 65) draws the real thing inside Tableau or Power BI, after the tool's own filters and row-level security. Flow clicks select members back in the host. | An admin step (the states extension for charts, the hybrids extension for hybrids and flows): a Tableau site safe list, or a Power BI organizational visual (org visuals don't export to PowerPoint or email subscriptions; Report Server is out). The plugin reads summary rows, so it refuses a box plot in words. |

![Connect and gather](../../docs/images/bi-three-ways-connect.png)
![Three lanes for a chart](../../docs/images/bi-three-ways-lanes.png)
![Three lanes for a flow](../../docs/images/bi-three-ways-flow.png)

## Build it

```
python3 ../bi-plugin/build.py tableau --lib PATH/tableau.extensions.1.latest.js           # optional: the Tableau zips
python3 ../bi-plugin/build.py tableau-hybrids --lib PATH/tableau.extensions.1.latest.js
python3 three_ways.py build OUT     # reads the .tds, runs the gathering pack on the demo warehouse, writes data.json + downloads/
python3 make_page.py OUT            # OUT/three_ways.html: one file that opens from disk, downloads beside it
node test_three_ways.js OUT         # 279 checks in a real browser, both tools, every viz, every lane
node mutations.js OUT               # 13 known-bad copies (page, builder, flow rows); every one must be caught
```

Everything on the page is built from rows: `vizzes.csv` (each viz, its native-support key, its fallback sheet per tool,
what it keeps and loses), `sheets.csv` (the native sheets each file holds; `tools` says which file), and `looks.csv`
(Studio's 15 theme looks from the game-feel layer). The pictures are drawn by Studio's own engines: DViz, the hybrids
gallery entries, FlowView, and the plugins' own entry points (`DerpyPlugin.draw`, `DerpyHybridsView.draw`). The tiers
come from `DViz.NATIVE`, so the page and Studio can't disagree about what a tool draws itself.

## Checked, and not yet

Checked here:
- T1b reads the data source; the round trip's gathering pack runs as 28 read-only statements on the demo warehouse
  (sqlite) and returns 473 profile rows. The cards' histograms and top values come from those rows.
- Lane 1's `.tds` is T1b's write-back: only captions, descriptions, folders and order change.
- The Power BI project passes Microsoft's published PBIR schemas (`tools/bi-check/pbir_schema_check.py`), including the
  native waterfall. The workbook's sheets add no new errors to the round trip's Tableau writer.
- "Draws as itself" in lane 1 is checked against the files: the test opens the `.twbx` and the project and fails unless
  the worksheet has that mark class and every encoding the picture uses (colour, size, text, detail), and the Power BI
  visual has that type and every role (Series for colour, Columns for a highlight table, X for a scatter's second measure).
- Held claims: the warehouse keeps 4 held chains out of the fact table; the pictures count them as held (partial badges),
  never add them into paid, and the flows leave them out with a note.
- The workbook keeps the data source's calculation names, and the improved `.tds` keeps every column name (both
  computed at build time and checked by the test).

Not yet:
- Opening these exact files in Tableau Desktop and Power BI Desktop. Sheets with marks (beyond text tables) and Power BI
  visuals beyond bars, lines, tables and cards are new to the writer. That run is booked for Sunday on the Windows box.
- Connecting to a live published data source. Today Studio reads the downloaded `.tds`; Tableau's REST and Metadata
  APIs come with T6.
- Writing a Tableau box plot or waterfall into the workbook. Tableau draws both itself; the file holds the nearest chart
  and the receipt says so.
- The warehouse has service months, not days. Flows read each month as the 1st and say so on the picture, so visits in
  the same month keep the view's row order.

Reviews (fresh context, two model families): a gamer check (narrow screens, next-step cues, empty tiers, control
sizes) and a code and claims review. Its findings were all fixed at the cause: Power BI visuals had dropped colour and
the scatter's second measure while lane 1 said "draws as itself"; receipts promised refresh from a file holding a row
snapshot; charts in Tableau linked the hybrids extension; the workbook renamed calculations; held claims never appeared;
the test compared two CSVs instead of the files; `flow_rows.js` had stopped reading `2024-01-05Z`-style dates.

Everything is invented (SYNTHETIC). Code Apache-2.0.
