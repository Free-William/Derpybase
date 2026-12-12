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
