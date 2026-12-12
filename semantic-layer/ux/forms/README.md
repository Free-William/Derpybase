# Forms: one Studio, many interfaces

A work style used to change a theme, a spacing and which tools were folded. Forms let it change the interface itself:
where the parts of the page sit, what a right-click looks like, how much a field says about itself, how deep a card
opens, and the outline and weight of every control. Each of those is a **family**, each family has a handful of
**forms**, and a person picks one form per family, either through a work style (`feel/work_styles.csv` names one form
per family) or one by one from the **Forms** button in the header.

Everything is rows first:

| File | What its rows say |
|---|---|
| `families.csv` | the families: shell, menu, drill, fields, shape, box, depth, lean, hold |
| `forms.csv` | the forms in each family, who each suits, and which one ships as default |
| `tokens.csv` | the numbers and words a form uses (radius, ring size, step texts, how deep a card opens) |
| `shell_steps.csv`, `shell_edges.csv` | the Guide layout's numbered steps and the Stage layout's two edge tabs |
| `movables.csv`, `zones.csv`, `move_tunings.csv` | which panels can be picked up, where each may snap, and the feel numbers |
| `pad_*.csv` | controller buttons, regions, contexts and the hints shown for each |
| `lean_next.csv` | what people usually do after a menu step: after, then, where the next step is found (`on`, with `{id}` for the field), weight, why |
| `hold_locks.csv` | which containers can be locked (shelves, tiles, panels), what a lock stops, and what it says |

| Family | Forms |
|---|---|
| shell (whole page) | desk, stage, ledger, guide, cockpit |
| menu (right-click) | list, radial, palette, strip, tiles |
| drill (how deep detail opens) | glance, card, deep |
| fields (what a field shows) | name, rich, card |
| shape (outline and weight) | studio, pill, block, line |
| box (the frame of every surface) | studio, curved, notch (cut corners), bevel (raised), glass, sketch (drawn by hand), frame (double rule) |
| depth (how far from flat) | flat, lift, tilt (cards lean to the pointer), stack, block |
| lean (next steps) | off, peek (names the usual next steps), pull (they slide in as choices; one press does both) |
| hold (locks) | free, lock (shelves, tiles and panels get a lock that refuses moves, drops and removals) |

## Every style against the usability floor

The floor (`testing/usability/`, 45 tasks at 1280×800, 1440×900 and 1920×1080) is the same for every work style: a style
may look and feel different, it may not hide or bury anything. Run one style with
`PROBE_QUERY="?style=<id>" node testing/usability/probe_workspace.js semantic-layer/ux/studio.html out.json`.

Measured 2026-12-12, each style at all three sizes:

| Style | Tasks passing | What does not pass |
|---|---|---|
| Studio, Deep focus, Presenter, Night owl, Playful | 45 of 45 | |
| Ledger | 43 | at 1280×800 the chart has 39% of the window's height (floor 40%) and the field list just under 70% |
| Learner, Storyteller | 43 | the Guide layout puts the four steps beside the chart, not above it, by design (the drop-zone task fails at every size); the field list has 61 to 66% of the window below 1920 wide |
| Pasta | 43 | at 1280×800 the chart has 35%; the field list has 65 to 69% below 1920 wide |
| Bonkers | 42 | at 1280×800 chart 35% and drop zones 22%; field list 65 to 69% below 1920 wide |
| Cockpit | 41 | field list 65 to 66% below 1920 wide; at 1280×800 the chart is not fully in view after a drag from the list's end; at 1440×900 a mark's hover values and a reorder drag did not work with both side lists open |
| Tinkerer | 41 | drop zones 21 to 29% at every size; chart 31 to 35% and field list 65 to 66% below 1920 wide; at 1280×800 the chart is not fully in view after a drag from the list's end |

The field-list shortfall appears in exactly the styles that have a room (`rig`): the room's extra row takes the height.
Not tried with people.

How the layouts keep the floor:

- **Stage** (Deep focus, Presenter) condenses, it does not hide: the Data panel is a rail of names (`shell,stage,rail`)
  with its search, layers and Hide control, and the sentence is two live lines that take drops, menus and reorders as
  they are. Each opens to full size over the chart from its edge tab, by hover, press or keyboard.
- **A line holds more than it shows** in stage and in the pill, block and line shapes: sentence rows stay on one line
  and move sideways by wheel, or by carrying a piece to the line's end.
- **Menus open where the press was**: the palette at the pointer, the action strip within a row of it, the ring around
  it with what does not fit listed under the ring at once (no second level).
- **The field list holds still**: rows are laid out for real in every form that changes their height, and a card has one
  height (`fields,card,rowh`) before and after its text is written, so a press after a scroll lands on the row it aimed at.
- **A card never blocks the thing under it**: a right-click on a detail card's own text closes it and goes through.

**Next steps never move what is there.** `lean` only adds below the item you rest on (or past its wedge in a ring):
the menu's own items keep their places, because menus that reorder themselves cost people more than they save
(Findlater and McGrenere 2004; Sears and Shneiderman's split menus kept the full menu intact too). What usually
comes next is rows; what this person does next is counted on their device only and added to the weights.

**A lock holds on every road.** It refuses at the door (drop, ×, menu item, a panel carried) and again where every
change to the shelves and the dashboard passes (renderAll, renderBuild, renderDash), so a road added later is held too.

Rules the code keeps, and the tests check:

- **Nothing is lost.** A form re-lays the same elements; it never makes a second copy. Every menu offers the same
  choices in every menu form, and every panel keeps working wherever it is moved.
- **Nothing moves by itself.** A layout changes only when a person picks a form or carries a panel. One press undoes a
  move, and Reset puts the shipped arrangement back exactly.
- **The default is untouched.** With every family at its default the page is the page Studio shipped.
- **No pointer needed.** Arrange mode, the ring menu and every chooser work from the keyboard and from a controller.
- **Reduced motion and contrast are kept** in every form.

For recorders and tests: `studio.html?form.shell=stage&form.menu=radial`, `?style=<work style>`, `?move=off`;
`FORMS.get/set/reset`, `FORMS.move.place(id, zone)`, `FORMS.pad`, `FORMS.menu`.

Tests: `test_menu.js`, `test_pad.js`, `test_shell.js`, `test_look.js`, `test_move.js`, `test_more.js` (box, depth, lean, hold, tiles), and `mutations_move.js`
(deliberate rule breaks that the move test must catch). Not yet tried with people or with a physical controller: the
controller checks drive the browser's gamepad interface with a stand-in.
