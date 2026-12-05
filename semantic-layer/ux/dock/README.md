# Dock: Build shaped like Tableau and Power BI

Will asked for this on 2026-12-05. It has three parts: a pop-out left section holding every object you can pick, the drop zones at the top with the chart in the main frame, and right-click menus on every object. It also had to manage screen space well enough for hundreds of objects from several semantic layers.

## What it does

| Part | How it works |
|---|---|
| **Data panel** (left) | You can drag its right edge to resize it, from 220 to 560 px. The arrow keys on the grip do the same, Home and End jump to the limits, and a double-click resets it. The width is remembered. **⇤** or **Ctrl+B** tucks the panel into a 40 px rail, and the page takes the room. The rail pops the whole panel out over the page without moving the page. Esc or a click on the page puts it away, and 📌 docks it again. |
| **Long lists** | The panel's bar shows how many objects and folders it holds, or how many match a search. **Fold all** and **Open all** cover the whole list. Folder headings stick while their objects scroll, with nested headings under their parents, so you always see where you are. Rows that are off screen skip layout (`content-visibility`). |
| **Drop zones on top** | The drop zones are Show, by, only, as and with, then what the view joins. Each is a full-width row across the top of Build, like Tableau's Columns / Rows / Filters / Marks. They stay in view while the chart scrolls under them, but only while they take 45% of the frame or less, so the chart always keeps most of it. |
| **Right-click menus** | **Fields** in the list: add to the right shelf, open the field page, show on the model map, open in formula studio, copy the name, keep in or take out of the project. **Shelf pieces:** take off, move earlier or later, and the field items. **Chart pieces:** draw as this chart. **Dashboard tiles:** replay, edit, routing receipt, remove. **Model-map boxes:** light up neighbours, open a field page, add to Build, highlight what the canvas uses. The menu key or Shift+F10 opens the same menu under a focused object. Arrows move, Enter runs, and Esc closes and gives focus back. Text boxes keep the browser's own menu. |

## Tests

- `node dock/test_dock.js` runs 40 checks. They include a 600-object stress test across four semantic layers: it must render in under 1.5 s, fold, search, and keep the headings stuck.
- `node dock/mutations.js` makes 18 deliberate breaks, and each one must be caught.
