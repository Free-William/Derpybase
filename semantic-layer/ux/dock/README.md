# Dock: Build shaped like Tableau and Power BI, and never below them

Will asked for this on 2026-12-05. He wanted three things: a pop-out left section holding every object you can pick, the drop zones at the top with the chart in the main frame, and right-click menus on every object. It also had to manage screen space well enough for hundreds of objects from several semantic layers.

He then set the rule for it. Studio never has less than Tableau or Power BI, and none of its features sits deeper than theirs. "Tableau and Power BI should be the low bar." The usability floor (`testing/usability/`, PR 96) measures that rule. On this branch all 43 of its rows meet the floor under the hard gate, and all of its probes pass at 1280x800, 1440x900 and 1920x1080.

## The workspace

| Part | How it works |
|---|---|
| **Data panel** (left, full height) | Drag its right edge to resize it, from 220 to 560 px. The arrow keys on the grip do the same, Home and End jump to the limits, and a double-click resets it. The width is remembered. **⇤ Hide the Data panel**, or **Ctrl+B**, tucks it into a 40 px rail and gives the page the room. The rail pops the panel out over the page without moving the page. Esc or a click on the page puts it away, and 📌 docks it again. |
| **Long lists** | The panel's bar shows how many objects and folders it holds, or how many match a search. **Fold all** and **Open all** cover the whole list. Folder headings stick while their objects scroll, and nested headings sit under their parents. Rows that are off screen skip layout. The **layer chips** under the search box browse one semantic layer, or all of them, in one click. **ƒ+** on the bar starts a new calculation. |
| **Example workspace** | Three more layers (Pharmacy, Quality, Provider network) hold 313 designed fields, which makes 351 fields across 5 layers. Every one of them is invented and designed, with no rows, and its meaning says so. The names come from fixed word lists, so they are the same every time. A project starts with its own pieces, and **Choose pieces…** brings in the rest. `?workspace=small`, or the switch in ⚙ View options, leaves them out. |
| **Drop zones on top** | Show and by are full-width strips, like Tableau's Columns and Rows. Only, as and with share the third strip, like Filters, Marks and Parameters. Together they take 19% of a 1280x800 window. Each strip stays one line, and extra pieces scroll sideways inside it. The strips stay in view while the chart scrolls, as long as they take 45% of the frame or less. |
| **The view** | The chart fills the rest of the window and is drawn at the height that fits. Its own bar holds **⇅ Sort** (one press: largest, smallest, natural), **⇄ Swap** (also Ctrl+W), **Tooltip…** (choose the lines, add your own) and **⤢ Full screen** (Esc comes back). |
| **Sheets** | Tabs sit under the view, as in Tableau. **＋** makes a new sheet. Right-click a tab to Duplicate, Rename, Pin it to the dashboard or Delete it. **Ctrl+S** saves every sheet and the dashboard in this browser, and a reload reopens them. Undo and redo (Ctrl+Z, Ctrl+Y) cover every change below. |

## Right-click menus

The menu key or Shift+F10 opens the same menu under a focused object. The arrow keys move through it, Enter runs a command, and Esc closes it and gives focus back. A submenu opens in place, and **← Back** returns. Text boxes and lists keep the browser's own menu.

| On | Commands |
|---|---|
| **A field** in the list | Add to the right shelf · Open its field page · **Rename…** (or F2, in place) · **Hide** / Unhide · **New calculation from it…** · **Number format** · **Group values…** (tick, name, and a new field puts them together) · **Move to a folder…** · Show it on the model map · Copy its name · Keep in / take out of this project |
| **A piece** on a drop zone | Take off · Move earlier / later · **Filter: choose values…** · **Show a filter control on the view** · **Sort** · **Aggregation: Average / Minimum / Maximum**, right there in the menu (two actions, as in Power BI) · **Quick calculation** · **Number format** |
| **A mark** in the chart | **Keep only** that mark · **Exclude** its value · **View the rows behind it** · **Format** its measure · **Drill down / up** the declared hierarchy · **Sort** · Clear keep / exclude · Show as a table · Swap · Pin to the dashboard · Download · **Edit the tooltip…** · **Full screen** |
| **A filter pill** (keep only / exclude) | Turn it into Exclude or Keep only · Choose values… · Remove |
| Chart pieces, dashboard tiles, model-map boxes, sheet tabs | What each one does, from where it sits |

## How each rule stays honest

- **Keep only and Exclude are filters on rows, not on pixels.** They filter the facts that carry the dimension, they show as pills on the only shelf, and the receipt gets a line for each one.
- **Aggregation is the governed sum unless you choose otherwise.** Average, minimum and maximum are computed per group of rows, and the receipt says which. A ratio of sums refuses them, and says why. A measure that a ratio on the view divides stays a sum, so the ratio stays right.
- **A group is a new field.** The original stays as it was. The new field says what it puts together, and the totals don't move.
- **Renames, hidden fields, folders, groups, number formats and the workbook are saved in this browser.** The field page always keeps the real name.
- **Saved means the browser kept it.** Ctrl+S (or Retry) writes the workbook and reads it back. Only then does Studio say "Saved", at your local time, and play the pin. If the browser refuses (a full quota, private mode, a write that doesn't stick), nothing claims success. The edits stay live, the last confirmed time stays, and the status line says "Save failed. Keep this tab open." It names the sheets (and the dashboard) that reopening would lose. It announces assertively and offers Retry, and focus stays on the sheet tab. Reopening shows the same local time, says "yesterday" or the date for another day, and shows the plain hint if the stored time is damaged. The words, the cue per outcome and the list length are rows: `save_words.csv`, `save_outcomes.csv`, `save_rules.csv`.
- **Dashboard tiles cross-filter by default**, as in Power BI: a click on a mark in one tile filters every tile (the dashboard's own feature, which the dock leaves alone).

## Tests

- `node dock/test_dock.js` runs 90 checks. They cover the strips and the sticky rule, with a short-window known-bad. They also cover the grip, tuck and pop-out, folding, and every menu and its keyboard. The parity commands are checked against independent arithmetic (keep only, exclude, average, groups), along with two ratio known-bads. The checks also cover sheets, save and reload, full screen, swap, tooltip, the layer chips, ƒ+, the example workspace with and without `?workspace=small`, and a 600-object stress test across four layers. Six more cover the PR 108 checker findings: deleting another sheet, pinned tiles keeping their own keep-only filters, the rows behind a number honoring them, and everyday asks that name a breakdown.
- `node dock/mutations.js` makes 50 deliberate breaks, and each one must be caught.
- `node dock/test_save.js` runs 49 checks on the save: the rows, a real full quota in Chromium, a thrown error, a silently dropped write, focus through Ctrl+S and Retry, and reopening in New York, Kathmandu and UTC. `node dock/save_mutations.js` makes 32 breaks to the save, and each one must be caught. How the cues sound and what a real screen reader says still need a person at a screen.
- `node testing/usability/probe_workspace.js`, then `python3 testing/usability/check_floor.py`, run from the repository root, measure Build against the parity floor.
