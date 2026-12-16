# One object row type: findings (fork `fork/suite-objects`, exploratory)

> **Status: exploratory fork, not merged.** It answers Will's question of 2026-12-16: do all the little objects share one
> foundation, with a hierarchy of connective tissue nested inside (a nesting doll, or a fractal)? It records what worked
> and what didn't. Nothing here merges without Will's go.

## The short answer

**Mostly yes, and the fork now shows it.** Every piece of the suite can be written as one kind of row: `id, kind, parent,
label, links` (plus where its data and its schema are). 605 objects of 30 kinds come out of the suite's rows, from the
model down to a calc's place under the field it uses. The page adds the ones it holds in its state: the open sheet, its
view, shelves, marks, filters and added lines, the dashboard's tiles and the board's pieces. The **Objects** tab draws
the whole tree, and each line has a tiny graph: its parent above, what sits inside it below, and its links to the side.
Clicking an object shows its kind chain, its links, and every behavior it has, with where each one comes from.

**Behaviors do come down the nesting, but only part of the way.** Of the 344 (behavior, holder) pairs the menus use,
28 now come by inheritance, not by a row that names them. A mark *is a* value (8 pairs), and a view *reaches down* to the
marks inside it (20 pairs). The rest are attached to exactly one kind. Inheritance stopped paying where a container's
behaviors would reach too far (below).

## What works (checks OBJ-01 to OBJ-12 in `test_obj.js`, run by `node test_suite.js`)

| Check | What it shows |
|---|---|
| OBJ-01, OBJ-01b | `holders.csv` is gone. The page works out the menus' 344 pairs from `attach.csv` (302 rows) and `kinds.csv`, and they match build.py's view. Known-bad inputs change them: a mark that doesn't take its view's behaviors loses 20 pairs, a mark that isn't a value loses 8, and a dropped attach row loses its pair |
| OBJ-02 | Every attachment names a kind, and every holder string belongs to a kind |
| OBJ-03, OBJ-04 | Hierarchies (with their levels nested in order), groups (with their buckets), bins and aliases are rows of `objects.csv`. Their old tables are views that build.py writes, checked row for row at migration. The hierarchy menu still works |
| OBJ-05 | Every option a mark's menu offers (77 on World bars) is in `SUITE_OBJ.behaviors()` for that mark |
| OBJ-06 | A mark gets Keep only because it is a value, Held rows because it sits inside the view, and Describe through the field it carries |
| OBJ-07 | A calc nests under the first field it uses and links to all of them. It carries the field's behaviors (is-a field) plus its own |
| OBJ-08 | The open sheet is an object inside its dataset, with its shelves (carrying their fields) and an added average line inside its view |
| OBJ-09, OBJ-09b | The Objects tab, with a tiny graph per object, a click for the detail and a right-click for the menu |
| OBJ-10 | Right-click on a field in the Objects tab opens the field's own menu, the same one its chip opens |
| OBJ-11 | Fields pane chips are objects. A calc's chip says what it sits inside, and the Source tab lists what sits inside the dataset |
| OBJ-12a to c | **Kernel mount**: Pinwheel claims, the classic Studio model, through the kernel's gate, with the same menus (below) |

`SUITE_OBJ` (obj.js) is the single accessor: `get(id)`, `children(id)`, `ancestors(id)`, `links(id)` (out and in),
`behaviors(id)` (each with its `via`), `holders()`, and `derive(kinds, attach)`. actions.js builds its menus from
`SUITE_OBJ.holders()`.

## The kernel mount

`kernel_mount.py`, called by build.py, does what `studio_bridge.py` does for classic Studio. `make_dictionary.py` drafts
the model, and `load_into_store()` admits it through `derpybase_mini`'s gate as `term:`, `field:`, `kind:`, `edge:` and
`note:` rows: 2,162 store rows, revision 2162, 0 held. `to_studio()` then generates the model back from the store; the
build stops if it differs from the draft. The claims are folded by `build_store.py` (785 settled chains at CUT-FINAL, 4
held), as for studio.html. `rows/kernel_mount.csv` (14 rows) says which kernel fields become the suite dataset's columns.
Everything else comes in as objects: 19 kernel tables, 38 fields, 27 relationships, 4 hierarchies and 45 notes, under
**Pinwheel model (kernel store)**.

The result: the suite has a 17th dataset, **Pinwheel claims (through the kernel)**, that doesn't come from rows.js's
CSVs. It draws (bars, lines, heat, treemap; `smoke_all.js` covers every view that fits it). It opens the same menus:
Keep only, Why, Describe, Filter, and Held rows, which lists the kernel's 4 held chains. Drill down follows the kernel's
own `rolls_up_to` edges (specialty to provider, year to month, payer to settlement rule). Build time for the mount: about
0.5 s.

**The limits.** Only the semantic model goes through the gate; the fact rows are `build_store.py`'s, as in classic
Studio. One kernel table is drawn; the other 18 are objects you can browse but not draw. Money is in cents, as the
kernel's unit says.

## What didn't pay, and why

1. **Inheritance down the containment tree over-reaches.** The view (canvas) holds 106 behaviors. Many of them belong to
   the dataset (Download the rows, View as a role) or the dashboard, so the natural move is to attach them there and let
   them come down. But "down" from a dataset reaches the view *and* every mark in it, and only 20 of the 106 should
   reach marks. Doing it properly needs a depth or a target list on each attachment, which is a holder list again. So
   inheritance is opt-in on both sides: an attachment says `reach=down`, and a kind says it `takes` its container's.
   Today only the mark takes them.
2. **The runtime doesn't honour is-a uniformly.** A calc is a field: the menus already give a calc the field's
   behaviors, because the `data` holder matches any data element. A quick filter is a filter, but its menu has only its
   own behavior. So `takes=isa` is set only where the legacy holder strings need it (mark), and kinds.csv records the
   rest as true but not expanded.
3. **Twenty of the 48 kinds hold no behaviors.** These include model, source, table, dataset, level, role, sheet,
   dashboard and tile. Menus attach to *surfaces* (canvas, mark, chip, shelf), not to model objects, because a surface is
   what you right-click. The objects make that visible, but they don't change it.
4. **Moving JS state into rows didn't pay, so it is projected instead.** Sheets, dashboards, overlays and the board
   already live in one serializable blob (`st.ext`). Undo, the address and saved views carry that blob. Writing it back as
   rows would need a second write path for no gain. `SUITE_OBJ.live()` projects it as objects of the same shape. The model
   objects a person makes (calcs, sets, bins, parameters, filters, hierarchies) already persist as rows, in
   `localStorage` through semantic.js, and `live()` reads them from there.
5. **A generic objects.csv suits only the families that are nothing but nesting.** Hierarchies, groups, bins and aliases
   fit `id, kind, parent, label, ref, value` with nothing lost. Parameters (type, default, min, max, step, list), sets
   (top, by, condition, combine) and calcs (an expression, a format and an aggregation) would need a `props` column of
   key=value pairs. That is harder to read and to check than their own columns. They stay sources, and objects are
   generated *from* them.

## Numbers (item 5)

| | Before (2d07941) | After |
|---|---|---|
| Row files in `rows/` | 53 | 52 |
| Row lines (all `rows/*.csv`) | 3,845 | 3,898 (+53) |
| Menu wiring: holders.csv, now attach.csv | 344 | 302 (−42) |
| Page JS (not tests or recorders) | 5,414 lines in 20 files | 5,596 in 21 (+182; obj.js is 180) |
| Python | 267 lines in 2 files | 650 in 4 (objects.py, kernel_mount.py) |
| Test JS | 1,952 | 2,051 (test_obj.js) |
| rows.js | 2.50 MB | 2.83 MB (the kernel dataset and 605 objects) |

- **Row files that became views:** 5 of the 53. `holders.csv` comes from `attach.csv` and `kinds.csv`; `hierarchies.csv`,
  `groups.csv`, `bins.csv` and `aliases.csv` come from `objects.csv`. Four new sources replace them: `kinds.csv` (48
  kinds), `attach.csv`, `objects.csv` (56 objects) and `kernel_mount.csv`. The other 48 stay sources, and `R.objects` is
  generated from 20 of them.
- **The 42 rows saved:** 28 by inheritance and 14 by a kind that opens on two surfaces. A board piece opens as a mark or
  as a menu: 13 behaviors × 2 holders become 13 rows, and obj_group's three holders become two.
- **Behaviors that now come by inheritance:**
  - Down from the view (20): holds, tc_off, png, pdf, xtsub, xtsub2, xtgrand, xtgrand2, xtsec, xtsec2, tipedit, drilltop,
    xtrank, xttopk, and tc_pct, tc_running, tc_rank, tc_diff, tc_pctdiff, tc_mavg (those six also on fields).
  - Is-a value (8): keep, leave, hl, breakdown, showas, rows, lineage, ask.
- **Through links:** in `SUITE_OBJ.behaviors()`, a mark, shelf or filter `carries` its fields and lists their
  behaviors. The menus already did this through the `data` holder, so this one is a rename that shows the link, not a
  saving.

## The runs

On the final tree: `node test_suite.js` gives 570 passed and 0 failed, OBJ-01 to OBJ-12 included. The baseline at
2d07941 gave 553 passed and 1 failed (JD-OS07-2, a Shift+F10 focus check that passes on this run, so flaky).
`node smoke_all.js` covers 194 combos, Pinwheel's included, in both looks, with no errors.
`python3 tools/dup-scan/check.py` reports 114 known copies, 0 new and 0 fewer than the baseline. `build.py` gives a
byte-identical rows.js twice running, and every table the page had before is unchanged, prefix-equal or set-equal.
`holders` changed only in order, which no code reads.

## Recommendation

**Keep three parts, and don't merge the rest as it stands.**

- **Merge (with Will's go):** `kinds.csv` plus `attach.csv` in place of `holders.csv`. It is a smaller source, it names
  each kind once with what it is a kind of and what nests in it, and the derivation is checked both ways (OBJ-01,
  OBJ-01b). Also `SUITE_OBJ` with the Objects tab, which is the literal picture of the fractal Will asked about.
- **Merge if Will wants it in the suite:** the kernel mount. It is the first suite dataset that arrives through the gate.
  It costs about 0.5 s of build time and 0.3 MB of rows.js. It needs a decision on whether Pinwheel (flagship test data)
  belongs in the suite's chooser.
- **Leave as a finding:** `objects.csv` as a single source for everything. It pays only for the pure-nesting families.
  For the rest, generating objects from their own tables keeps them readable. Leave the push to move `st.ext` state into
  rows as a finding too.
- **Next, if pursued:** give attachments an explicit reach depth (`down:1`). Then re-home the dataset-level and
  dashboard-level behaviors that now sit on the canvas, and count again.
