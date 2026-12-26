# Objects, read from the spec first: findings

Fork `fork/suite-objects-spec`, from master c7252f3. Exploratory, not to merge without the owner's go. I read the spec
before the suite code (READING.md, principles R1 to R22). This page says what one object concept bought, what it cost, and
where the spec has nothing to say.

## What was built

- **One row shape.** The 27 per-feature row files (datasets, fields, viz, calcs, hierarchies, groups, sets, bins, params,
  aliases, field_meta, model_filters, sources, relations, contexts, security, users, behaviors, holders, direct, selection,
  needs, likely, quickbar, keys, quickfilters, tablecalcs) are now one file, `rows/objects.csv`: `entity,attr,value,origin`.
  They were converted and deleted, not wrapped in a view (R1 one tall table, R13 module is data).
- **Kinds are objects.** An object's kind comes from its id (`calc:world/gdp_total` is a `kind:calc`). Kinds `isa` other kinds,
  more than one parent allowed (`kind:calc isa kind:derived isa kind:field`). Cycles are refused (spec: "Standing rules and
  scoped overrides").
- **Behaviours by kind.** A behaviour's `on` rows name kinds. The holder table is no longer listed one row per holder: it is
  worked out from `on` rows through `isa`. One `on` row added to `kind:derived` reaches calc, set, bin and group together.
- **Nesting and links are rows.** `in` is the container relation (a bucket sits in a group, which sits in a dataset). Every
  other link is a declared `rel:` (C5: a relationship is a thing). In the kernel these become `edge:` entities.
- **The old tables are spin-offs (C4).** `spinoff:` rows read the objects out into the wide tables the feature code still
  reads. The same rows also read the other way, turning a wide file or a person's edit into tall rows. Wide vocabularies and
  the exporter's files are `recipe:` rows (`kept_as` wide or intake) read through a spin-off backwards.
- **Gate and kernel at build (C3).** `build.py` runs the objects gate (`objects_lib.py`). Every object needs a declared
  kind, and every attribute needs a term or a rel. Relationship targets must exist, a container must be single, there can be
  no containment loops, and origins must be valid. Everything is then admitted to `derpybase_mini` and read back. The build
  fails on any refusal, any held row, or any difference in the readback. Result: dictionary 284 admitted, 0 held; objects
  8277 admitted, 0 held; read back equal.
- **Origin is kept (R origin/approval).** Rows the build makes itself are labelled. Formula `mentions` are inferred, and the
  kernel keeps them proposed. Aggregations taken from agg_rules and chart families taken from best_for are inherited. Row
  counts are observed.
- **C8, one meaning one key.** At master the files used `kind` for six meanings. They now use role, provenance, control and
  calc_kind. `type` became datatype and object_type, `group` became listed_under, and there are 11 other renames, each with its
  own term. No object uses an attribute called `kind`.
- **A person's model is object rows.** `semantic.js` stores what a person makes as tall rows under each spin-off's name
  (a group holds its buckets and reads its field). It draws them back with the same spin-off and deletes an object whole.
  Wide rows saved before this fork are still read.
- **Page state as rows.** `SUITE_OBJ.ofState` turns the page state into object rows: a dashboard holds its sheets, and each
  sheet points at the fields on its shelves. `toState` turns those rows back into exactly the same state.
- **Visible nesting.** Data > Every object (`objview.js`) has a kind tree by isa with counts, and a card per object with a
  small graph. The graph draws the container as rings, links out as lines (inferred ones dashed), what points at the object
  as lines in, and its contents as dots. The detail pane shows the "Inside:" chain, the object's rows, and its behaviours
  grouped by the kind they come from. A field's menu also has "{f} as an object".

## Checks (all pass)

`node test_suite.js`: 568 PASS, all passed (master: 554). This includes OBJS-01 to OBJS-14 in `test_objs.js`.
`node smoke_all.js`: 182 combos, no errors. `tools/dup-scan/check.py`: 0 new copies.

- OBJS-01: all 50 tables the code read at master (1711 rows) are drawn back equal row for row. There is one known
  difference: the old behaviors.csv cut the dsswitch `about` at an unquoted comma.
- OBJS-02: 1182 objects in 6100 rows pass the gate and the kernel, and read back equal.
- OBJS-03: the gate refuses all 7 known-bad inputs (no term, undeclared kind, dangling rel, isa cycle, two containers,
  containment loop, bad origin).
- OBJS-04: the 27 files are gone. 6 vocabularies stay wide on purpose and 2 exports are intake.
- OBJS-05: the menus' holders come from 301 `on` rows. That gives 346 pairs, 88 of them through the abstract kinds
  piece, view, point and derived, and they are the same pairs holders.csv listed.
- OBJS-06: a calculation has 2 behaviours of its own and inherits 57. One row on kind:derived reaches 4 kinds.
- OBJS-07: a person's rows are tall and nested, are drawn back, are deleted whole, and old wide saves are still read.
- OBJS-08: the page state with a dashboard of 2 sheets becomes 104 rows and comes back exactly.
- OBJS-09: the objects view shows the kind nesting by isa. A bucket is drawn as a doll in two rings, with its
  chain "World health and wealth > Old and New World > Old World".
- OBJS-10: the graph's lines are the object's relationship rows, and inferred lines are dashed.
- OBJS-11: build-made rows keep their origin (22 inferred mentions, 61 inherited aggregations, observed counts).
- OBJS-12: no attribute is called `kind`. There are 108 suite terms.
- OBJS-13: Every object is offered on kind:canvas, and "{f} as an object" is inherited from kind:field.
- OBJS-14: no page errors.

## Numbers (team/proposals/objects-spec/measure.py, master c7252f3 against this fork)

| measure | before | after |
|---|---|---|
| row files | 53 | 27 |
| lines in the 27 converted files / in objects.csv | 1067 | 4376 (3710 content + 666 terms, kinds, rels, spin-offs, recipes) |
| all row lines | 3845 | 7156 |
| non-empty cells | 26015 | 34654 |
| JS lines (app, 20 to 22 files) | 5414 | 5784 |
| JS lines (tests) | 1952 | 2081 |
| Python lines | 267 | 837 |
| rows.js bytes | 2,496,431 | 2,632,414 (+5%) |
| holder rows listed one per holder | 344 | 0 listed: 301 `on` rows to kinds, 43 of them to abstract kinds reaching 88 pairs |
| behaviours of a calculation: own / inherited | listed per holder | 2 / 57 |
| time to draw every table from the objects at page load | 0 | 12 to 21 ms |

## What works

- One shape really does carry everything the 27 files said. The gate and the kernel accept all of it with nothing held, and
  every old table comes back exactly. So the per-feature files were views all along (R1, C4).
- Kind inheritance is the clearest win. Behaviours stop being a list kept per holder: a new kind gets its parent's
  behaviours for free, and one row on a parent reaches every child.
- The gate caught real faults during the conversion. It found the six meanings of `kind`, collisions in role, on, mode and
  rule, and the old file cut at an unquoted comma. The flat files could not have shown any of these.
- Origin now says which rows came from a person, which the build inferred, and which were inherited. Inferred formula links
  stay proposed in the kernel until a person approves them.
- The objects view makes the nesting and the links visible, which no per-feature screen did.

## What did not work, or is not done

- **More rows, not fewer.** A tall row holds one value where a wide row held many, so 1067 wide lines became 3710 tall content
  lines, plus 666 lines of dictionary. Owning the meaning costs more lines. That is the price the spec asks for (C3), but
  "simpler" here means one shape, not less text.
- **More code.** The kernel bridge, gate, spin-offs and view add about 1100 lines of JS and Python. Feature code (`fields.js`,
  `calc.js`, menus and so on) still reads the projected wide tables. Only `semantic.js` writes objects. Moving each feature to
  read objects directly is the next step, and it is where code would shrink.
- **Partly done:** page state is turned into rows live and back, but it is not stored as rows (saved views and localStorage
  still hold JSON). The 6 wide vocabularies (functions, formats, looks, palettes, colorschemes, menu) are kept wide on
  purpose. The exporter's files are intake.
- Abstract kinds saved only 45 of the 344 holder rows. Most behaviours really do belong to one concrete kind.
- objects.csv is grouped by entity except for a few rows appended at the end. A regroup is cosmetic.
- One suite run hit a timing race in QB10, with the app's 2200 ms boot auto-hide. A fix to `objects.js` (indexing by
  relation name) did not change it. It then passed in isolation many times and in the next full run. Load cost was measured
  at 12 to 21 ms, so it is not the cause, but it is worth watching as flaky.

## Where the spec is silent: candidate rules

1. **Kind inheritance.** A kind may `isa` one or more kinds. Its objects take every standing rule and behaviour of each
   ancestor, origin inherited, with the nearest kind winning (the scoped-overrides rule applied to kinds). Cycles are
   refused.
2. **Containment.** `in` is the one container relation. Each object has at most one container, loops are refused, and order
   inside a container is a row, not a position in a file.
3. **A spin-off is read both ways.** The rows that generate a wide table also read that table, or a person's edit, back into
   tall rows. "Intake" is a spin-off read backwards, so there is no separate importer.
4. **Pack default origin.** Rows from a module's own file are supplied. Rows a build derives must carry inferred or
   inherited, and inferred rows stay proposed under the pack's policy.
5. **A person's edits are object rows** keyed by the spin-off they belong to, with an `edited` marker. A shipped object and a
   person's object with the same id: the person's object wins and both are kept.
6. **Page state is objects** (a view, its sheets, dashboard and pieces), with `path` rows so the state comes back exactly.
7. **Override attributes are distinct keys (C8).** A person's or model's override of a shipped value uses its own key
   (`model_agg`, not a second `agg`).
8. **Run a C8 audit when wide files are converted.** Converting makes any key with two meanings visible.

## Recommendation

Keep the object concept as the suite's storage and gate. Kind inheritance, the gate and the kernel round trip, origin on
derived rows, and the objects view all earned their place, and nothing a person sees got worse (568 checks, 182 smoke combos).
Do not merge as is. First move two or three features (fields pane, calc editor, menus) to read objects directly instead of
projected tables, then measure again. That is the test of whether code shrinks. If it does not, keep objects.csv as the
source and spin-offs as the interface, which is still the spec's own shape (C4). Adopt candidate rules 1 to 3 into the
spec first. They are the ones this fork depended on most.

## Level two: the engine reads objects directly

Commits 30457dd, dbcfd5a, 4a024e7 and b26dddf on this branch (base 758ef8f). The brief set four steps and said to stop
any direction that doesn't shrink or simplify the code. In this section, "lines" means lines in the suite's app JS
(tests, recorders and rows.js left out), its Python, and its rows/*.csv. "Reads" counts the projected tables the app
reads (`R.<table>`, objects.js left out), as distinct tables / places in the code.

| step | commit | JS | Python | rows | reads | per-feature code paths removed |
|---|---|---|---|---|---|---|
| level one (start) | 758ef8f | 5784 | 837 | 7156 | 36 / 108 | |
| 1 menus read behaviour objects | 30457dd | 5769 | 806 | 7146 | 30 / 99 | the holder projection (JS `holders`/`tokens`, Python `holder_tokens`/`holders`); 5 holder-token branches in `items()` and semantic.js `cands` became one list of the objects a click is about, each with a kind; 6 table reads (behaviors, holders, likely, needs, direct, selection); 10 holder tokens dropped from the kinds, 15 kept as `surface` |
| 2 drill paths are hierarchies | dbcfd5a | 5764 | 809 | 7155 | 29 / 94 | the drill table and its 3 code paths (actions.js breakdown, fields.js connections, semantic.js rebuilding drill rows from hierarchies on every build); the badge glyph map (kinds carry glyph and label) |
| 3 what uses a field / replace it everywhere | 4a024e7 | 5767 | 809 | 7161 | 29 / 93 | 10 per-kind loops (6 in replaceRefs, 4 in usesOf) became one walk over every model object's field-naming columns |
| 4 one rules lookup, roles as objects | b26dddf | 5767 | 809 | 7161 | 29 / 87 | 5 copies of the rules.csv lookup became `SUITE.rule`; `roles()` no longer rebuilds roles by deduplicating the flattened security table; a pasted `srcOf` body |
| total | | **-17** | **-28** | **+5** | **-7 / -21** | |

Against master c7252f3 the suite still has +353 JS and +542 Python. That is the object layer itself: objects.js (200),
objview.js (139), objects_lib.py (441) and build.py's gate and kernel round trip.

Load cost: at 758ef8f, objects.js drew every spin-off at load in 12 to 22 ms. Spin-offs are now drawn the first time
code reads them. A page load takes 2 to 3 ms, and once the menus have opened, 23 of the 33 spin-offs have been drawn.

### What got simpler

- **No holder table, no holder tokens (step 1).** A click lands on objects: the surface clicked (the kind whose
  `surface` row names it), the data elements in it (calc, set, bin and group by their kind), the functions drawn on
  it, and the sets and folders those sit in. A behaviour applies if the object's kind or any parent kind has an `on`
  row for it. That is the same rule the objects view and `behaviors()` already used, so the menus, the view and the
  build no longer each work out holders their own way. OBJS2-02 rebuilds 1263 menus (every field, shelf, canvas and top
  menu in Use and Edit, marks, and a live function, on 2 views of each dataset) and compares them with the menus from
  before level two: they match item for item (label, group, score, order, and greyed items with their reason).
- **One concept for drill levels (step 2).** The exporter wrote drill paths as pairs, and the model wrote hierarchies
  as level lists. semantic.js turned the second into the first on every build, and three readers read the pairs. The
  pairs are now taken in as hierarchy objects (a spin-off read backwards, `recipe:drill-examples`), and the readers read
  hierarchies. A rule turned up on the way: a fact a wide file states twice is one fact. `build.py` now drops repeated
  (entity, attr, value) rows from intake, because the kernel's round trip refused them.
- **"What uses it?" is a walk, as spec §9 asks (step 3).** A column names fields if its spin-off says it is a
  field-like relationship, or if its term says `names_fields` (`formula` for expr, condition and row_filter; `list` for
  combine). The code walks those columns for every kind. It now also finds what the per-kind code missed: a parameter's
  list of values, a field that is a detail of another (`detail_of`), and the members of a combined set. Replacing a
  field moves those too, and a hierarchy never ends up with the same level twice.

### Richer, not only smaller

The four datasets whose drill paths are now hierarchies get the hierarchy behaviours ("Drill down to …", "Take … out of
its hierarchy"), a hierarchy group in the Fields pane, and named links in the connections. These are the only 36 of the
1263 sampled menus that changed, and OBJS2-02 allows changes on those datasets only. Asking what uses Region now
lists 8 things: a group, a calculation, a model filter, two security roles, a hierarchy, a parameter and the view.
Before it missed the parameter.

### What did not shrink, and why it stopped there

- **The calc editor and evaluation (step 3 as briefed).** `build()` and `compute()` branch by kind (bins work out
  ranges, groups map values, sets test membership, calcs run formulas). That is evaluation semantics, not structure:
  rows can't say how a bin rounds without a formula language for it. I wrote out a generic node builder (by kind,
  dependencies taken from the spin-off's ref columns). It came to the same 5 lines and still needed the set's `combine`
  as a special case, so I stopped there. The spin-off is the cheaper interface here. Reading the attributes directly
  would rename every consumer's reads (role for kind, entity ids for local names) and add code.
- **The Fields pane (step 2 as briefed).** There was already one renderer for a field (`chip()`). The pane groups
  fields as pinned, the person's folders, the model's folders, hierarchies, and role, and none of those are `in`
  children: a field is `in` its dataset and nothing else. A folder is still a value, not an object, and there are two
  folder stores (the person's `C.folders` and the model's `field_meta` folder). Making folders objects (an `in_folder`
  relationship, which spec 18.1 already names) is the prerequisite for a pane that walks objects, and it means
  migrating folders people have saved in their browsers. I left it undone. It is the next real one-concept target.
- **Security and sources** read as objects came to the same number of lines. Consumers read rule, hide and tables
  under their wide names. Only `roles()` changed, because it was rebuilding something the objects already hold.
- **Step 4's rules lookup** removed four implementations but no lines (each module keeps a one-line alias).

### Verdict

One concept now shows up as less structure. Behaviours have no holder table, the drill table is gone, the field
walks are one walk instead of ten, seven fewer projected tables are read in 21 fewer places, and load-time drawing is
gone. It does not show up as much less code: the four steps cut 17 JS lines and 28 Python lines, against the 1100
level one added. The code that stays per kind is the code that gives each kind its meaning (how a bin computes, what
a parameter's control looks like). An object walk can only replace the plumbing around it, and the plumbing was a
small share of the code. The biggest wins came where the old code held a second copy of a concept the objects already
had (holders as well as kinds, drill pairs as well as hierarchies, roles rebuilt from rows). The best next targets are
the remaining second copies: the two folder stores, and `field_meta` as an override table next to the field object.

### Candidate spec rules from level two

9. **A kind binds to the interface by one row** (`surface`: what a click on its objects is called). Behaviours name
   kinds, never surfaces or holders.
10. **A column that names other objects says so in the dictionary**, either as a relationship or with `names_fields`
    on its term (formula or list). "What uses X" and "replace X" are then one walk (§9, the process is data).
11. **A table that restates another object's shape is taken in as that object** (drill pairs are a hierarchy), not
    kept as a second table. During intake, a fact stated twice is one fact.

### Checks (level two)

OBJS2-01 to OBJS2-04 are in `test_objs.js`. OBJS-01, 05 and 06 were rewritten because there is no holder table any
more. `team/proposals/objects-spec/menus_snapshot.js` makes the menu sample, and `menus_before.json` holds a digest of it
from before level two.

- OBJS2-01: the menus (actions.js, quick.js, select.js) read no behaviors, holders, likely, needs, direct or selection
  table. Opening menus draws none of them, and each menu item keeps its own context.
- OBJS2-02: 1227 of 1263 sampled menus are identical to before. The 36 that differ are all on the drill datasets.
- OBJS2-03: drill pairs are hierarchy objects. Breakdown, the connections and the hierarchy behaviours read them, and
  nothing reads or rebuilds a drill table.
- OBJS2-04: "what uses it" and "replace it everywhere" have no per-kind loop. Replacing a field also moves the
  hierarchy, the group and the parameter's list.

At b26dddf: `node test_suite.js` gives 572 PASS, all passed (level one: 568). `node smoke_all.js` runs 182 combos with
no errors. `tools/dup-scan/check.py` reports 0 new. Level one's head reported 1 new: objects.js's regex escaper was
named `esc`, the name the HTML-escaper pattern looks for.
