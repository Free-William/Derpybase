# Studio suite: the tool on its own, demos in the gallery

`suite.html` is DERPYBase Studio cut down to the tool: pick a dataset, get every view that fits it, and work it by
dragging fields. `gallery.html` holds the demos, outside the tool. Both pages are drawn from rows; open either from disk.

## What a person gets

- **The view always has the room.** It takes about four fifths of the screen with the panel open, and nearly all of it
  with the panel folded to a rail (`\`). Hovering the rail slides the panel over the view without moving it.
- **A small top menu that hides itself** to a thin lip and comes back at the top edge, on Alt, or on the lip. Pin it with
  the button on its right. **Reset › Plain look and layout** (Ctrl+0) is the anchor: whatever a look changed, one press
  returns to the plain look, the panel open and the menu pinned.
- **A dataset chooser** (D, or Data › Choose a dataset). Every dataset shows a live preview, its licence, whether it is
  real, synthetic or mixed, what it is best for, and how many views fit. Picking one opens its best view and fills the
  Views tab with every other view that fits.
- **Drag and drop everywhere,** with pointer events, so mouse, pen and touch all work. Fields go onto shelves (a field of the
  wrong kind is refused with the reason), onto the view itself (the suite puts it where it fits, or switches to a view
  that uses it), or back to the panel to take them off. View cards drag onto the canvas.
- **Deep right-click menus, from rows** (`rows/actions.csv`: 34 actions on marks, fields and the empty canvas, each
  shown only when its `when` holds). Filter (keep, leave out, highlight), explore (drill into a branch, break down by
  the dataset's drill path, back up, show as any fitting view), compare (change since the last period, against the rest,
  the five most alike, outliers), explain (why this number, the rows behind it, lineage from source to mark, held rows
  and why), keep (pin a note, copy, copy a question for your own AI). Fields get describe, filter by ticking values,
  colour by, show as. Answers open in the panel's Detail tab and each offers the next step, so questions chain.
  Desk shows a grouped list; Arcade a ring of groups that opens into a ring of actions.
- **Time plays.** Views that don't put time on an axis get a year scrubber with play.
- **Fields carry their source.** Each field shows its kind, its unit, where it came from (`source_field`) and whether its
  values are synthetic. The Source tab lists the licence, credit and link.

## Two heavily varied looks

| | Desk | Arcade |
|---|---|---|
| Feel | calm and light, square edges, no bounce | night and neon, glass panels, spring easing, glow |
| Menu on a mark | list | radial ring |
| Sound | Studio's own engine (`../feel/feel.js`) and its one remembered switch, off until you turn it on (Look › Sound) | the same |

Both looks respect reduced motion (the system setting or Look › Reduce motion) and keep text contrast high. The paired
clips record one script in both looks: `node record_pair.js OUTDIR`.

## Object selection and views (OS01-OS07, VW01-VW14)

Code lives in new files so the semantic-layer work can merge cleanly: `select.js` (selection, search, Show Me, keys), `filters.js`
(every filter kind, filter cards, quick filters, the filter dialog), `views.js` (table calculations, formats, query panel,
export, saving), `charts.js` (crosstab, combined chart), `dash.js` (dashboards). Everything they do is a row: behaviors,
holders, `quickfilters.csv`, `tablecalcs.csv`, `formats.csv`, `colorschemes.csv`, `keys.csv`, `selection.csv`.

- **A multi-selection is an object.** Ctrl/Shift-click fields, Ctrl-click, rectangle or lasso marks (Alt-drag or the lasso tool): the
  selection opens the same ranked menu, click bar and `/` palette. Its list is `shape:selection` behaviors plus its primary member's
  list, minus the single-mark versions `rows/selection.csv` says the set replaces. Keep only, Leave out, Group, Show details.
- **Filters** are cards with a tiny graph of the field's values (kept ones lit); quick filters (list, range slider, date range,
  wildcard, top N) stand beside the view with the same graphs; the filter dialog has General, Condition and Top.
- **Query tab**: result objects, query filters, scope of analysis, row counts, Run.
- **Table calculations** rewrite the marks themselves; **Format tab** (Edit mode) sets number format, axis range, colour legend and tooltip text.
- **Crosstab** with subtotals, grand totals and sections; **combined chart** with two axes; **dashboards** with filter or highlight actions.
- **Export** CSV, SVG, PNG, PDF (print); **save** by address (`?s=`), last state, and named views in the File menu; undo and redo.

## Your own data, dashboards further, one press (BEAST round 2)

- **Open your own data** (`owndata.js`; File menu, the chooser's first tile, a file dropped anywhere on the page, or a pasted table): CSV with quotes,
  TSV, semicolon or JSON. Kinds (time, measure, dimension, level, label, geo) and units are inferred from the values and from `rows/own_hints.csv` and
  `rows/own_units.csv`; every field gets a label, `about` "from your file" and synthetic 0; the set is registered like any dataset, so every fitting view,
  chip graph, menu and the semantic layer work. It is kept in `localStorage suite.own` up to `rules.csv own_store_max` characters (`own_rows_max` rows
  are read). Nothing leaves the browser.
- **Studio extracts (`.dsx`)** open the same way. The browser checks every part against `extract.json`'s SHA-256 before showing
  anything, then registers each dataset in `semantic/rows/datasets.csv` using the extract's own kinds, labels, units, meanings and source columns
  from `semantic/rows/fields.csv` instead of guessing. The format is in
  [Gearwell's reality checks](../../../data/examples/gearwell/pipeline/reality/README.md#the-studio-extract-dsx).
- **Speed**: thumbnails and any view with more marks than `rules.csv animate_max_marks` draw still (class `still`), so the Views tab on the
  7,000-species tree no longer runs thousands of animations.
- **Dashboards** (`dashplus.js`, `pptx.js`): Present (one sheet at a time), Maximize and Back, move a sheet (drag its grip, or an arrow key on it),
  one PNG or SVG of every sheet, Enter on a focused mark filters the other sheets (Shift+Enter opens the menu), landscape print fits each sheet to the
  page, and **Save as PowerPoint (.pptx)**: a stored zip with CRC-32 written by hand, one slide per sheet with its PNG.
- **Levels** keep the order you drop them in (the drop position decides; `fit()` keeps an explicit list).
- **One press** (`quick.js`, `rows/quickbar.csv`): a chart-type strip, Sort, Swap axes, Labels, Average, Calculation and Save above the view; sheet tabs with
  a + tab; double-click a field chip (best shelf) or a mark (drill); Ctrl+S saves; the dataset name opens the chooser. `rows/direct.csv` lists the Edit
  options (calculation, parameter, tooltip, rename, hide, aggregation, group) that also show in Use and switch to Edit by themselves.

## Click depth, round 3 (a real-browser test against Tableau and Power BI)

Checks `R3-01` to `R3-08` are in `test_r3.js` (also `node test_r3.js` alone). Each finding is rows plus a little code:

- **Search to shelf** (`select.js`): a field found with Ctrl+K is draggable onto a shelf or the view; double-click or Enter puts it on its best shelf; Shift+Enter or a click keeps the ranked menu.
- **Tooltip** and **Add up by** are buttons in the quick strip (`rows/quickbar.csv`); the dataset name in the top bar is a list of every dataset (`dsswitch`, Shift+D), one pick switches; the view's name still opens the chooser.
- **Present** asks the browser for the real full screen (`requestFullscreen`) and falls back to filling the window; Esc leaves either.
- **Aggregation per view** (`sheetagg.js`, `opts.agg` in `suite.js`): kept in `st.ext.agg` and in each dashboard sheet's `agg`; `S.aggOf(ds, field)` answers the view's own choice, else the model's default (Edit: Default aggregation of ...).
- **A dataset per sheet** (`dash.js`): a sheet is `{ ds, viz, enc, agg }`. A pick filters sheets of the same dataset, of a related dataset (`rows/relations.csv` keys) or sharing a field of the same name; the dashboard bar says which sheets a pick did not reach.
- **Exports** (`dashplus.js`): each sheet is drawn fresh at 1280x720 in a hidden holder, margins widened until no text box leaves the picture, then used for PowerPoint, the whole-dashboard image and Present. Not carried into those pictures: the average and other overlay lines and pinned notes of the live view.
- **Fields pane at scale** (`fieldspane.js`, `rules.csv fields_open_max, fields_page`): folders with counts, closed when there are many, paged, one find box over every field.

## Judged round (three judges from other model families)

Antigravity on DERPY and Codex on DERPY and on BEAST scored eb0c88f against `testing/usability/suite_parity.csv` by hand in
real browsers. Every row any of them marked partial is fixed in behavior, with a check named `JD-<id>-<n>` in `test_jd.js`
(also `node test_jd.js` alone) that would have failed before. The comparison with the rival versions is in
`proposals/r3/side_by_side.csv`.

- **Several fields dragged at once** (`select.js placeAll`): each takes its own slot, never one another's; if the view cannot
  take them all the suite switches to one that can; the message counts what is on the finished view and names what is not.
- **Search** narrows everything in the Fields pane (parameters, model filters and related tables too), and Ctrl+K reads synonyms.
- **Keys** (OS07): every object with a menu is in the Tab order; Shift+F10, the menu key or Enter opens its menu; **B** draws a
  selection box from the keys (Space drops lasso points).
- **Pages shelf** (VW03) on every view for any field that is not a measure, with play. **Sort** (VW06) by any field either
  way, Z to A, and from a field's own menu. **Drill trail** (VW10) above the view, every step clickable, kept in the saved state;
  no second filter for the branch you are in. **Top N per group** (VW11) in the filter dialog and quick filter; crosstab rank and
  top N within each group, subtotals still counting the hidden rows.
- **Relationships** (SL02): change the keys (pairs of fields, checked against the rows before saving), new, take away.
  **Loops and contexts** (SL08, `rows/contexts.csv`): the Source tab names a loop, counts what one query around it would make,
  and a context picks the relationships `RELATED` uses (two steps through the middle table, each key counted once).
- **Row-level security per user** (SL18, `security.js`, `rows/users.csv`): Sign in as a person; kept in this browser; their
  role's rules (`[region] = USER("region")` per person) run on the page's data before the suite builds anything, so views,
  exports, quick filters, search, lists of values, the query panel and dashboards all see only their rows. What a browser page
  cannot do: this picks a person, it does not authenticate one, and the dataset chunk files (`data-js/*.js`) still hold every row on disk for whoever opens them directly.
- **Query a file before it loads** (OS04, `qfile.js`): only the header is read; Run streams the file and keeps only the rows
  that pass the query filters and the columns picked. Bundled datasets are already in the page, and the Query tab says so.

## Several semantic layers at once (`layers.js`, rows/layers.csv, rows/bridges.csv)

A semantic layer is a row of `rows/layers.csv`: World in numbers, Gearwell lite, Cedar Valley, Grand Bend, CO2 and the
rest, each with its tables (its own `tables`, or its source row's). The Fields pane opens with a **Semantic layers** strip:
a chip per layer in its source colour (`rows/origins.csv`). Turn on as many as you like; each other layer lists its
tables with their grain, and one press opens any of them while every layer stays on. Where layers meet is a row of
`rows/bridges.csv` (today: the calendar year across World, Gearwell, Cedar Valley and CO2), named under the chips.
**Side by side** opens a dashboard with one sheet per layer, each on its table that carries the bridge, so a year picked
on one sheet filters the others; layers that share nothing still sit side by side and the dashboard says a pick can't
reach them. Kept in `st.ext.layers` (undo, saved views, links); `?layers=world,gearwell` turns layers on.
Desk shows quiet chips with a colour dot; Arcade shows lit cartridges with a pulsing dot and a glow (still under reduced motion).
`build.py` refuses a dataset in no layer or in two, a bridge whose field is missing or of mixed kinds, and a bridge
where two tables share no values. Checks: `L-06a`-`L-06g` in `test_layer.js`.

## Screen zones: where an object sits filters its options (`zone:*` rows)

Any object on screen carries one universal list of behaviours (the same list right-click, click, hover and `/` show).
The **screen zone** it sits in filters that list by default (Will, 2026-12-28). Zones are rows in `rows/objects.csv`:

| Zone | Covers (`selector`) | Leads | Folds under More | Brings into Using |
|---|---|---|---|---|
| Object pane | `#pane-fields`, `#pane-views` | Use, Filter, Quick filter, Create, Find, Query | Compare, Calculate, Crosstab, Dashboard, Grid, Format, Tune | Create |
| Semantic layer | `#pane-source`, the model sections, the Source field table | Explain, Arrange, Keys, Defaults, Trust, Hierarchy, Relationship... | Use, Filter, Quick filter, Calculate, Query, View... | Arrange, Keys, Defaults, Trust, Hierarchy, Relationship, Create |
| Shelves | `#shelves`, `#filters`, the query bar | Use, Filter, Quick filter, Tune, Calculate, Explore | definitions, Dashboard, File, Export | |
| Visualization | `#view`, dashboard tiles, the board | Filter, Explore, Compare, Explain, Keep, Selection, View, Dashboard | definitions, Data, Export, File, Create | |
| Query, Format, Detail, Top menu | their panes | their own headings | | Format: Format, Defaults |

- **Leads** adds `zone_lead` (rules.csv, 25) to the score, so the zone's own options take the big buttons. **Folds** puts an
  option under More and keeps it out of the big slots: nothing is ever removed, and **Everything** still lists it all.
  **Brings** offers that heading's Edit options while Using, as a one-step edit (Using comes back after).
- The nearest page part a zone's selector names wins (a model section inside the Fields tab is the semantic layer).
  Callers with no zone are unchanged. A likely.csv signal or a `when` can test `zone=semantic|objects`.
- "Why this order?" names the zone in each score.
- **Two heavily varied cues** (rows `zonecue:*`, Look › Zone cue, remembered): **band** (Desk: a band in the zone colour
  names the zone and what leads there; the zone is outlined while the menu is open) and **lens** (Arcade: tabs, one per
  zone, under a ring menu or across a list; press one to peek at the same object as another zone would offer it, like
  comparing gear before you equip it). **None** keeps the filter and drops the cue. Reduced motion stills the outline.
- A new part of any UX gets a zone row before any menu code (process rule P70).
- Checks: `node test_zones.js` (29). Paired clip: `node record_zones.js OUTDIR`.

## Rows

**Objects (fork `fork/suite-objects-spec`).** The 27 per-feature files this section and the semantic layer's table name (datasets, fields,
viz, calcs, groups, sets, bins, params, aliases, field_meta, model_filters, sources, relations, contexts, security, users, behaviors,
holders, direct, selection, needs, likely, quickbar, keys, quickfilters, tablecalcs, hierarchies) are now one file,
`rows/objects.csv`: rows `entity,attr,value,origin`, an object's kind from its id (`calc:world/gdp_total` is a `kind:calc`), `in` rows
for nesting and other declared `rel:` rows for links, a `term:` row for every attribute. Kinds `isa` other kinds, and a behaviour's
`on` rows name kinds, so a calculation has its kind's behaviours and inherits the field's (`holders` is worked out, not listed).
The old tables are `spinoff:` rows that read the objects one way and a wide file (or a person's edit) the other way.
`build.py` derives (origin inherited or inferred), runs the gate and the kernel (`objects_lib.py`) and fails on any refusal or
held row; `objects.js` draws the tables at load; `objview.js` is Data > Every object (each object with its small graph).
Each shipped CSV in `data/` enters its own in-memory kernel with its dataset and dictionary. For example,
`record:world/1` sits `in` `dataset:world` and has a `cell.world.region` value. Source record numbers start at one
and preserve duplicate observations. They can change when the source is sorted. Fields supply the column order
and types. A blank means the source supplied no value. Duplicate headers, short or long records, invalid measures,
holds and readback differences stop the build. Only the compact projection of the admitted records ships in
`SUITE_DATA`. See `SUITE_OBJECTS.receipt.datasets` for each kernel's admission counts. The browser object
index covers the catalog. Run `python3 test_datasets.py` to check the intake and its refusals.

Checks OBJS-01 to OBJS-14 (`test_objs.js`). The rows below that are still files are vocabularies kept wide on purpose.


| File | What its rows say |
|---|---|
| `rows/datasets.csv`, `rows/datasets-*.csv` | each dataset: title, blurb, grain, kind (real, synthetic or mixed), licence, credit, link, best_for (view ids or chart families) |
| `rows/fields.csv`, `rows/fields-*.csv` | each field: kind (dim, measure, time, label, level, from, to, geo), label, unit, about, source_field, synthetic, agg, scale |
| `rows/viz.csv` | each view: the slots it needs and the kinds each slot takes (`?` optional, `+` many), the question it answers |
| `rows/families.csv` | chart families (the data thread's catalogue) mapped to views |
| `rows/withheld.csv` | datasets kept out of the chooser, with why |
| `rows/rules.csv` | `spare_fields`: every dataset keeps at least this many fields beyond its best view's slots, so there is room to play; build.py stops if one is too thin |
| `rows/agg_rules.csv`, `rows/demote.csv` | how a measure adds up when its row doesn't say, and which fields fit but shouldn't be picked first |
| `rows/actions.csv` | right-click actions: where they show (mark, field, canvas), group, label, when (named tests), what they do |
| `rows/holds-*.csv`, `rows/drill-*.csv` | held rows with reasons, and drill paths, from the data thread's exporter |
| `rows/menu.csv`, `rows/looks.csv`, `rows/palettes.csv` | the top menu, the looks (CSS variables, easing, menu shape) and their colours |
| `rows/gallery.csv` | gallery shelves: each demo with its dataset, view, shelves and the two looks it is shown in |

A view fits a dataset when each of its required slots finds a field of an allowed kind. So a new dataset brings its views
with it, and a new view row reaches every dataset that can feed it.

`python make_data.py --gapminder DIR` writes the starter sets (US energy from the repository's EIA rows, Gapminder
health and wealth, a seeded school year, a rounded tree of life, a seeded listening log). The `-examples` rows and
their data come from the data thread's exporter (`python data/examples/suite/export.py semantic-layer/ux/suite --name examples`): Grand Bend (Ed-Fi sample), the Mammal Diversity Database tree and Our World in Data CO2.
Sets listed in `rows/withheld.csv` stay out of the chooser even after a re-export (the Maple Hollow food bank is saved
for a later follow-up). `python build.py` writes `rows.js` (objects and metadata, ~485 KB) plus per-dataset lazy scripts in `data-js/` (dataset rows and held-row reasons, declared as observed `data_chunk`, `data_bytes` and `holds_chunk` rows on each `dataset:*` object, loaded on demand via `<script>` so `file://` works too).

## The semantic layer (`semantic.js`, rows first)

Every object of the model is rows; what a person makes in Edit mode is saved in this browser
(`localStorage suite.custom.<ds>`, under `sem`) in the same row shapes. `semantic.js` is the smallest code that reads them:
a formula interpreter written by hand (no `eval`), one pipeline that turns the rows into columns, and the cards behind
the behaviors. Each derived object is a field, so it gets a chip with its own little graph, a nub, drag and drop, and
the same ranked right-click and `/` menus (holders `data:calc`, `data:set`, `data:bin`, `data:group`, `shape:param`,
`shape:hier`, `shape:mfilter`, `shape:relation`, `shape:relfield`, `sem:setmark`).

| File | What its rows say |
|---|---|
| `rows/calcs.csv` | calculated fields: a formula with `[fields]`, IF/ELSEIF/CASE, functions, totals (aggregate level) and `{ FIXED / INCLUDE / EXCLUDE [dims] : total }` |
| `rows/functions.csv` | the formula language's 314 functions: group, level (row, total, table calculation, filter), how many values, signature, meaning, example, and for about 100 of them a `body`: the function *is* that formula, with `$1`, `$2` for its values (`DIVIDE` is `IF ISNULL($2) OR $2 = 0 THEN $3 ELSE $1 / $2 END`). Autocomplete, the function list and the argument checks read it |
| `rows/hierarchies.csv` | levels to drill down and up on every view (marks, shelves and the hierarchy's own header) |
| `rows/groups.csv`, `rows/sets.csv`, `rows/bins.csv` | values grouped under a name; sets in or out (by hand, top N by a measure, a condition, or combined); bins of a measure |
| `rows/params.csv` | parameters with controls in the Fields pane; a list parameter takes its list of values from a field (a prompt) |
| `rows/aliases.csv` | display names for values |
| `rows/field_meta.csv`, `rows/number_formats.csv`, `rows/aggregations.csv` | per field: dimension, detail (of another field) or measure; default number format and aggregation; folder; synonyms; certification |
| `rows/model_filters.csv` | data source filters (always on), context filters (before sets, Top N and FIXED) and predefined conditions |
| `rows/sources.csv`, `rows/relations.csv` | sources made of several tables, and their relationships with keys and declared cardinality; `RELATED("table", "field")` blends a field across one, added up to the keys first so nothing counts twice |
| `rows/security.csv`, `rows/users.csv` | roles for row-level security: a rule per table (with `USER("attr")` from the person's row) and the fields a role may not see; people to sign in as, kept in this browser and enforced by `security.js`; View as a role previews |
| `rows/contexts.csv` | contexts: loop-free sets of a source's relationships; the one picked decides which way `RELATED` goes |

Order of operations: data source filters, the role's rows, context filters, then bins, groups, calculations and sets
in dependency order, then predefined conditions, then aliases. A loop between calculations is named, not followed.

## Calculated fields at Tableau and DAX parity

One formula language reads both vendors' habits, so a Tableau calculation or a Power BI measure can be typed as people
already write it:

- **Tableau:** the whole function list except spatial, XPath, model extensions and pass-through SQL or scripts
  (157 of 201 as Tableau has them, 5 partly), including table calculations across the marks (`RUNNING_SUM`,
  `WINDOW_AVG(…, -2, 0)`, `LOOKUP`, `PREVIOUS_VALUE`, `TOTAL`, the five `RANK`s, `INDEX`, `SIZE`), addressed along the
  view's first key with one partition per colour, in the order the bars are drawn.
- **DAX:** `CALCULATE` with conditions (a condition on a field of the view replaces it, as in DAX), `ALL`,
  `ALLEXCEPT`, `REMOVEFILTERS`, `KEEPFILTERS` and the time filters (`DATESYTD`, `SAMEPERIODLASTYEAR`, `PREVIOUSMONTH`,
  `PARALLELPERIOD`, `DATEADD`, `DATESINPERIOD`, `DATESBETWEEN`), `TOTALYTD`, iterators (`SUMX(FILTER(table, test), …)`),
  `DIVIDE`, `SWITCH(TRUE(), …)`, `VAR … RETURN`, `&`, `IN { }`, `Table[Column]` (another table's column goes through
  `RELATED`), the visual calculations (`RUNNINGSUM`, `MOVINGAVERAGE`, `PREVIOUS`) and the DAX names of the rest
  (203 of 363 DAX functions; most of the others return tables, which the view and the query panel make here, or are
  financial and probability functions, not yet).
- **Beyond both:** `KEYFLAG("gw-chf-now")` reads a key flag (rows/keysets-*.csv) on any table that carries its key, so a
  fact on the tall side or a relative's stay in the network filters a measure on the star without a join:
  `SUM(IIF(KEYFLAG("gw-chf-now"), [paid], 0)) / SUM(IIF(KEYFLAG("gw-chf-now"), [member_month], 0))`.

Where a name means different things in the two tools, the shape of the call decides (`DATEDIFF(start, end, DAY)` is
DAX's order, `DATEDIFF("day", start, end)` Tableau's; `REPLACE` with four values replaces by position). Misuse is
refused in plain words (`ALL` outside `CALCULATE`, a row value in `RUNNING_SUM`, a total as a `CALCULATE` filter).

`checks/formula_parity.csv` holds every Tableau function and the DAX functions by family, each with its status here
(have, same name, partly, not yet, by design, not here) and why. `checks/formula_checks.csv` holds known answers;
`python checks/formula_twin.py` is a second, independent reading of the language in Python that must give every one of
them (data first, code last, never code alone), and checks the coverage rows point at real functions.
`node test_formulas.js` gives the same answers in the browser, then checks totals, table calculations, `CALCULATE`,
time intelligence, iterators and `KEYFLAG` on World and Gearwell views against the rows under each mark, and that every
shipped measure (rows/measures-*.csv) compiles.

## Checks

`node test_suite.js`: the browser checks (named after their parity ids in testing/usability/suite_parity.csv: SL for the semantic layer, OS and VW for selection and views), covering the menu hiding and returning, every drag (shelf, wrong kind, off, view
card), the chooser, the views that fit, both menu shapes, the rail, the reset anchor and reduced motion. Every dataset
and fitting view is also drawn in both looks with no page errors.

## The ranking audit and the board (B3 and B1)

- **Ranking audit (B3).** Antigravity on DERPY judged blind whether the menus put the right things big for a newcomer on every dataset and view
  (`proposals/b3/`). Its findings are folded in as rows (weights, `holder=` signals in `likely.csv`, new guards and their reasons in
  `needs.csv`) and small guards in `actions.js` and `suite.js`; checks `B3-01` to `B3-18` are in `test_b3.js`.
- **The board (B1).** Codex on BEAST mapped 26 diagram-tool behaviors (Visio, Lucidchart, Figma, Miro, draw.io) as rows (`proposals/b1/`). In Edit
  mode, *Arrange the pieces on a board* lays the dashboard's sheets, the view's shelves, the panel's tabs, the top menus and the field chips out as
  pieces (`diagram.js`). Align, space evenly, tidy, set gap, swap, lock, group, nest in a container, seal membership, duplicate and connect, attach
  ends, bend, reverse, insert a step, label and line jumps are all behavior rows with handlers; grid size and the two snaps (grid, objects) apply
  to dragging. Connections the suite found in the rows are lines whose ends and direction are read-only but whose drawn path and labels are yours;
  "How was this connection found?" answers the same before and after. Sheet pieces in reading order set the dashboard's sheet order. The board
  lives in `st.ext.board`, so undo, the address and saved views carry it. Checks `B1-00` to `B1-31` are in `test_diagram.js`.

## With a game controller (`pad.js`, `pad.css`)

Plug in a controller (standard layout) and the suite is driven from it, with a drawing of a generic controller (our own
SVG, no maker's marks) in the bottom right that lights each button and leans each stick as it is used, and a hint strip
above it saying what each button does where the pointer is. The left stick moves a pointer of its own (dead zone,
response curve, speed that builds); the D-pad steps focus between controls, fields, shelves and marks; A clicks, and on a
field, shelf pill or view card picks it up, carry it with the stick, A again drops it (or hold A and let go); B backs
out; X opens the ranked right-click list of whatever is under the pointer as a ring in every look, the right stick picks
a wedge and letting go (or A) runs it; Y switches Use and Edit; RB next sheet, RT next panel tab; Start the top menu as a
ring; View/Back undo; Guide shows or hides the drawing. LB and LT are left free for the voice module (`VOICE.padButton`).
The controller sends the same pointer and context-menu events a mouse does, so drag and drop and every menu are the
suite's own. The map is objects in `rows/objects.csv`: `padbinding:` (button, index, `fires` a `padaction:`), `padaction:`
(Y's `runs` the suite behaviour `mode2`), `padcontext:` with `padhint:` inside, and `padtune:` numbers. Checks:
`node test_pad.js` (PAD-01..24, also run by `test_suite.js`); a recorded session: `node record_pad.js [out.mp4]`.

## Credits

- Base suite, universal ranked menu and the wiring of both rounds: Claude.
- B3 ranking audit (105 dataset-by-view combinations, 16 findings, row proposals): Antigravity on DERPY (Gemini family), `proposals/b3/`.
- B1 diagram-tool rows (26 behaviors, 41 holder mappings, 22 reasons): Codex on BEAST, `proposals/b1/`.
- Judged round: Antigravity on DERPY and Codex on DERPY and BEAST judged eb0c88f hands-on; their findings are the `JD-` checks.
- Contexts as rows (`rows/contexts.csv`): from Antigravity on DERPY, PR 399. Reading only a file's header before a query runs
  (`qfile.js`) and the per-section top N whose totals keep the hidden rows (crosstab): from Codex on BEAST, PR 398.

## Round 6 (real Chrome + PowerPoint)

Checks `R6-01` to `R6-04` are in `test_r6.js` (also `node test_r6.js` alone). Labels, average/median lines, bands, trend, smooth and clusters are part of each sheet
(`st.ext.ov`, stored in the sheet as `ov`) and drawn by one `paintOv` for the view, tiles, Present, the whole-dashboard image and the PowerPoint slides. Crosstab
options (`xt`) are per sheet too. Exports draw with `big` text (18 px) and measure text (`SUITE.kit.clip`, `wrap`, `fitRow`, `spreadY`) so labels do not overlap.

## Round 7 (real Chrome + PowerPoint)

Checks `R7-01` to `R7-07` are in `test_r7.js` (also `node test_r7.js` alone).

- **Aggregate calculations at the view's grain.** A calculation that used another aggregate calculation (`[gpp] * 1` over `SUM([gdp_total]) / SUM([population])`)
  was read as row level and its per-row column was added up: Africa showed 333k for a GDP per person of 5,577. A reference to an aggregate calculation is now an
  aggregate itself (`semantic.js check`, `calcLv`), worked out over each mark's rows; mixing it with a row value, or totalling it again, is refused in plain words.
  The same mistake, a measure added up row by row, was also in the treemap, sunburst and tree (`hier`), filter Top N and conditions (`filters.js totals`), the
  query panel, tooltip inserts and "share of all", selection totals, and the heat/series/sankey/crosstab rankings. Each is checked against hand totals.
- **One undo stack** (`app.js`): a snapshot holds the stored model (`suite.custom.<ds>`), the context and who is signed in; every model write pushes once per action.
- **Renamed fields in formulas** (`semantic.js shown`, `stored`): the new name, the model label and the source name all resolve; formulas read with the new name and keep the model label underneath.
- **Tree exports** take two columns to show the screen's 40 rows and say "+N more not shown". **Line value labels** are drawn per point with collision avoidance.
- **Top N per group** ranks inside what the view shows (its year and one-value filters, `S.scopeOf`) and by the view's own measure, in the filter dialog, the quick filter, tiles and slides; "in each" offers the time field.
- **Legends** on every view with a colour field (screen and exports), click to highlight; **Rename this sheet** (double-click a tab, behavior `dashrename`); **values on hover** in Present.
