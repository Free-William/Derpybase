# One object model for the suite (objects-plain)

Question from the product owner: do the field, the calculation, the relationship, the mark, the menu and the dashboard tile share one
foundation, with the same four layers nested inside each (its use as a UI object, its connections, its data and schema, its actions)?

Short answer: they could, and now they do in the rows and in one runtime layer. They did not before. The engine itself (`semantic.js`,
`actions.js`) still reads per-kind tables, so this is one model over the existing engine, not a rewrite of it.

## Design

Two row files carry the model.

- `rows/kinds.csv` (43 kinds). Each kind says: `is` (its parent kind), `holder` (the menu token it is offered through, if any), `cols`
  (its schema), `refs` (which columns point at other objects, and of which kind), `ui` (how it appears), `mini` (which little chart it
  gets), and for authored kinds `table`, `idcol`, `labelcol`, `parentcol` (how the object's row maps to the table the engine reads).
  The tree is `object > {dataset, field > derived > {calc, set, bin, group}, model > {param, hier, mfilter, relation, source, context,
  role, user, alias, ...}, ui > {canvas, mark, shelf, selection, link, filter, quick, menu > menuitem, quickbtn, sheet, dashboard, piece,
  folder, ...}, fn > {smooth, cluster}, action}`.
- `rows/objects.csv` (128 rows). One row per authored object of 17 kinds (calc, bin, set, group, param, hier, relation, context, source,
  mfilter, alias, role, user, menuitem, quickbtn, qfilter, tcalc). Common columns `obj, dataset, id, parent, label, about`, then a sparse
  set of kind columns; `kinds.csv cols` says which belong to which kind and `build.py` refuses a column a kind does not own.
- `rows/behaviors.csv` gained `on` (kinds, pipe separated), `direct`, `setreplaces`. This replaces `holders.csv`, `direct.csv` and
  `selection.csv`. A kind with no holder stands for every kind under it: `on=ui|model|field` reaches every shape.

`build.py` (`model()`, +44 lines) writes out exactly the tables the engine already reads. Roundtrip checked against the old `rows.js`: every legacy table
(calcs, bins, sets, groups, params, hierarchies, relations, contexts, sources, model_filters, aliases, security, users, menu, quickbar,
quickfilters, tablecalcs, holders, direct, selection) is equal row for row. One difference: `dsswitch`'s `about` had an unquoted comma
that silently dropped half of the sentence; it is now whole.

Runtime: `objects.js` (`SUITE_OBJ`, ~250 lines) lifts what the page holds into one list of objects: datasets, fields (derived ones by
their `sem` type), the model's authored rows including the person's own, the view, its shelves, its first 12 marks, dashboard sheets,
board pieces, folders, menus and their items, the quick strip, people, actions. Each object answers the same four things:

| Layer | Where it comes from |
|---|---|
| Use | `ui` and `mini` of its kind, inherited down `is` |
| Connections | its parent, the `refs` columns of its kinds, `[names]` in a formula, shelves holding fields, marks naming fields, plus the reverse ("used by") |
| Data and schema | `cols` of its kind and every parent, with the row's values; unset schema columns are listed |
| Actions | every behavior whose holder is its kind's or a parent kind's (a calculation takes a field's menu and adds its own) |

UI: a new **Objects** tab. The dataset is the root; objects sit inside grouped by kind; every object is a row with its own little chart
(a field's real graph, otherwise a chart drawn from its kind and values: steps for a hierarchy, a slider at the parameter's value, two
boxes and a line for a relationship, a toggle for a filter). A row opens into the four layers, and each connection in Connections is
another object row that opens the same way (to a depth guard). Right-click on a row opens the ordinary menu for it. A second section
shows the kind tree with each kind's schema and how many menu offers reach it. New behavior `objtree` ("Show {o} in the Objects tree")
is one row with `on=ui|model|field`; it appears in the menus of marks, fields, shelves, the view, menus, relationships, parameters,
hierarchies and more.

## What works (checks in `test_objp.js`, wired into `test_suite.js`)

OBJP-01 every kind sits under one root; 02 every menu offer is a holder a kind declares; 03 every authored row of a dataset is one object of
its kind; 04 the view, shelves and marks are objects; 05 every kind present answers all four layers; 06 a calculation inherits a field's
actions and adds its own; 07 one behavior row is offered on marks, fields, shelves, the view and menus (17 targets); 08 "Show in the tree"
opens the tab on the object with four layers; 09 every row has its own chart; 10 a connection opens into its own four layers; 11 a
relationship links to both tables through the same reference columns; 12 right-click on a tree row opens the ordinary menu; 13 the kind
tree opens from the root; 14 a calculation made in Edit joins the tree with its connections; 15 no page errors.

## What does not, or only partly

- The engine does not read the unified model. `build.py` expands it back to 17 per-kind tables because `semantic.js` and `actions.js`
  read them by name. Making them read `SUITE_OBJ` would touch about 150 call sites (`R.calcs`, `model('sets')`, ...). Not done.
- The sparse `objects.csv` is harder to hand-edit than 17 narrow files (50 columns, most empty per row); the schema check in `build.py`
  catches a wrong column but a spreadsheet user sees a wide table. It is shorter in lines, longer in bytes per row.
- Inheritance saved little in the menu list. Of 291 behaviors, almost all have one target; the old `holders.csv` was already a per-behavior
  column in disguise. Only the `derived` kind (one cell for four) and the new `objtree` row (one cell for 17 targets) use it. There were no
  twin behaviors (same label, when, weight) to merge; the "c*" twins (`cpct`, `crank`) differ in weight and `when`.
- Dashboard sheets, board pieces and marks are lifted from page state, not stored as rows, so they are objects only while on the page.
  Marks are capped at 12 in the tree.
- A field's chart exists only for the open dataset; other datasets show as a stub.
- Per-object menu from the tree works for fields, shelves, params, filters, relations, hierarchies, menus, the view; not for aliases,
  people, or menu items (their kinds have no holder yet).

## Numbers (suite folder; before = master c7252f3)

| | before | after |
|---|---|---|
| hand-edited CSV files (rows/, not `-examples`) | 45 | 27 |
| all rows/*.csv | 53 | 35 |
| lines in hand-edited CSV | 1306 | 966 |
| JS lines (app files, no tests, no rows.js) | 5414 | 5643 (+229: objects.js, hooks) |
| JS lines of tests | 1971 | 2060 (+89: test_objp.js) |
| Python lines (build.py, make_data.py) | 267 | 311 |
| rows.js bytes | 2,496,431 | 2,509,121 (+12,690: kinds table) |
| menu offers written per target (`holders.csv` rows / `on` cells) | 344 | 344 |
| menu offers reached through a kind that stands for several | 0 | 21 of 361 (17 from `objtree`, 4 from `derived`) |

Checks: `node test_suite.js`, `node smoke_all.js` and `python3 tools/dup-scan/check.py` results are in the commit message trail below.

## Recommendation

Keep the two row files and the Objects tab: one kinds table is a real, cheap gain (a new kind is a row; the tab, its facets and its
menu offers follow without code), merging 17 sources into one cut the file count by 18 and hand-edited lines by 26%, and the tab makes the
nesting visible, which answers the owner's question: yes, one shape, and it can be shown. Do not expect it to shrink the code or the menu
list: JS grew by 229 lines. The next step with real payoff is switching `semantic.js` to read `SUITE_OBJ` so the per-kind compat tables and
`build.py`'s expansion can go; until then the model is a source format plus a viewer, not the engine's foundation. Whether the wide
`objects.csv` is better than narrow per-kind files for the people who edit it is untested with real editors.
