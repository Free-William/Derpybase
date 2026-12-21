# Studio workouts W05–08 · Codex Beast · everyday-pc

Open any Wnn/index.html from disk. Each file carries its own data, scripts and styles. The pages use Studio pagekit and a new reusable semantic-layer/ux/dash/series.js kit. The views consume their own layer rows. The main Studio authoring menus have no new commands.

| View | Try it | Extra capability |
|---|---|---|
| W05 | Change End year, then sort by Change | Inspect before, after and signed movement on the same scale. |
| W06 | Change range or project, then override Date level | Read the same filtered total through any grain. Empty cells stay empty. |
| W07 | Office Supplies → Art → Technology | The path and total confirm the reset immediately. All categories takes one click. |
| W08 | Change Columns and arrow through a focused panel | Compare a single real month across every panel without opening tooltips one by one. |

Paper keeps continuous rows and compact time labels. Night pairs cards, sizes dots by area, steps the drilldown line and adds monthly stems. Display and Sound are direct controls. Sound starts off and uses local storage where available. Keyboard focus mirrors hover and reduced motion removes transitions and press movement.

## Reproduction and limits

Source URLs, credits and challenge links come from ../../rows/workouts.csv at b3576db. Save the files under the names in sources.sha256 and verify with sha256sum -c. W05 and W07 point to the same rounded 2016–2019 CSV. For W05 the 2023 W08 workbook supplies actual 2021 and 2022 orders. Its Accessories sales round to $40,524 and $41,896. The reference’s $41,896 and $59,946 occur one year later in this edition. No dates were relabelled. W07 shows the assigned CSV’s USD and years. Exact Tableau screenshot values, fonts and pixel dimensions are not claimed. The width targets apply to the plot area, with controls alongside and responsive height. Long ranges and wide grids scroll within the chart.

From this directory, run the following with SheetJS xlsx 0.18.5 available for extraction and playwright-core with Chromium for testing. To rebuild from the committed grouped facts only, run python3 build.py. Extraction reads 10,194 Orders, 8,187 timesheet rows and 9,994 CSV orders. No store load occurs.

```sh
TZ=UTC node extract.cjs /path/to/sources
python3 build.py /path/to/sources/W07.csv
CHROME=/path/to/chromium node test.cjs
```

The browser run checks both displays, desktop and 375 px document width, live controls, invalid date recovery, muted preference storage, calendar boundaries, reset and linked panels. Set SHOTS to an existing directory to save captures. The Studio workspace floor measures the authoring workspace separately. Cross-family review and visual preference remain open.
