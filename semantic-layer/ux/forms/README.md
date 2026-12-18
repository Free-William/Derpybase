# Forms: one Studio, many interfaces

A work style used to change a theme, a spacing and which tools were folded. Forms let it change the interface itself:
where the parts of the page sit, what a right-click looks like, how much a field says about itself, how deep a card
opens, and the outline and weight of every control. Each of those is a **family**, each family has a handful of
**forms**, and a person picks one form per family, either through a work style (`feel/work_styles.csv` names one form
per family) or one by one from the **Forms** button in the header.

Everything is rows first:

| File | What its rows say |
|---|---|
| `families.csv` | the families: shell, menu, drill, fields, shape, box, depth, lean, hold, aim, rig, bar, lift, hover, deck |
| `forms.csv` | the forms in each family, who each suits, and which one ships as default |
| `tokens.csv` | the numbers and words a form uses (radius, ring size, step texts, how deep a card opens) |
| `shell_steps.csv`, `shell_edges.csv` | the Guide layout's numbered steps and the Stage layout's two edge tabs |
| `movables.csv`, `zones.csv`, `move_tunings.csv` | which panels can be picked up, where each may snap, and the feel numbers |
| `pad_*.csv` | controller buttons, regions, contexts and the hints shown for each |
| `lean_next.csv` | what people usually do after a menu step: after, then, where the next step is found (`on`, with `{id}` for the field), weight, why |
| `hold_locks.csv` | which containers can be locked (shelves, tiles, panels), what a lock stops, and what it says |
| `deck_places.csv` | each placement as panel -> zone rows, laid out through the same mover a person uses |

| Family | Forms |
|---|---|
| shell (whole page) | desk, stage, ledger, guide, cockpit |
| menu (right-click) | list, radial (a ring of pills), pie (a weapon wheel cut into wedges), arc (a fan of cards over the pointer), palette, strip, tiles |
| drill (how deep detail opens) | glance, card, deep |
| fields (what a field shows) | name, rich, card |
| shape (outline and weight) | studio, pill, block, line |
| box (the frame of every surface) | studio, curved, notch (cut corners), bevel (raised), glass, sketch (drawn by hand), frame (double rule) |
| depth (how far from flat) | flat, lift, tilt (cards lean to the pointer), stack, block |
| lean (next steps) | off, peek (names the usual next steps), pull (they slide in as choices; one press does both) |
| hold (locks) | free, lock (shelves, tiles and panels get a lock that refuses moves, drops and removals) |
| lift (the top layer) | deep (ships: dark layered shadow, heavy edge, page dimmed behind a menu), soft, ink, neon, plate, blueprint, rainbow |
| hover (resting the pointer) | tip (the card beside a field), note (pinned in the margin with an inked line back), hud (corner brackets lock on, readout along the bottom), spot (the page dims round it), bench (an inspector on the far edge, measured outline), bounce (a bubble that follows, sparkles) |
| deck (placement) | home, mirror (fields right), low (sentence under the chart), side (tools beside the chart), flip (fields right, sentence below) |
| found (search results) | rename (a pencil floats over the end of each found field on hover or focus and renames it in one press, taking no width or height; challenge round C04), plain |

The six rooms in the synced gallery each take a different menu, hover, lift and placement, so no two right-clicks or
hovers look alike (record/gallery_rig.sh; checks in `test_rooms.js`):

| Room | Menu | Hover | Lift | Placement |
|---|---|---|---|---|
| Studio | list | tip | deep | home |
| Storybook | arc | note | ink | mirror |
| Pilot | pie | hud | neon | side |
| Pasta | palette | spot | plate | low |
| Workshop | tiles | bench | blueprint | mirror |
| Bonkers | radial | bounce | rainbow | flip |

## Every style against the usability floor

The floor (`testing/usability/`, 45 tasks at 1280×800, 1440×900 and 1920×1080) is the same for every work style: a style
may look and feel different, it may not hide or bury anything. Run one style with
`PROBE_QUERY="?style=<id>" node testing/usability/probe_workspace.js semantic-layer/ux/studio.html out.json`.

Measured 2026-12-12, each style at all three sizes:

| Style | Tasks passing | What does not pass |
|---|---|---|
| Studio, Deep focus, Presenter, Night owl, Playful | 45 of 45 | |
| Ledger | 43 | at 1280×800 the chart has 39% of the window's height (floor 40%) and the field list just under 70% |
| Learner, Storyteller | 44 | the Guide layout puts the four steps beside the chart, not above it, by design (the drop-zone task fails at every size) |
| Pasta | 44 | at 1280×800 the chart has 39% of the window's height (floor 40%) |
| Bonkers | 43 | at 1280×800 chart 39% and drop zones 22% |
| Tinkerer | 42 | the workbench's drop zones take 23 to 25% below 1920 wide (floor 20%); chart 35 to 38% below 1920 wide; at 1440×900 the field list has just under 70% |
| Cockpit | 40 | at 1440×900 the field list has 69%, and a mark's hover values, Swap and a reorder drag did not work with both side lists open; at 1280×800 the chart is not fully in view after a drag from the list's end |

The room rows were re-measured after PR 220. Rooms no longer take a row of the page: the story drawer docks under the
outline column (a corner pill in Workshop), and the codex opener is a small button in the list's toolbar.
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

Tests: `test_menu.js`, `test_pad.js`, `test_shell.js`, `test_look.js`, `test_move.js`, `test_more.js` (box, depth, lean, hold, tiles), `test_rooms.js`, `test_continuity.js` (C27 mid-task continuity, driven by `continuity/cases.csv` and `continuity/viewports.csv`, verified by `mutations_continuity.js` against `continuity/mutations.csv`), and `mutations_move.js`
(deliberate rule breaks that the move test must catch). Known limits flagged by `test_continuity.js --strict-probes`: pressing `Ctrl+Z` immediately after clicking a Feel-menu work-style radio is swallowed until `Escape` closes the menu (`app.html` treats any `<input>` as typing), and the Storybook/Pilot history drawer and outline omit `vfil` value filters (`rig.js`). Not yet tried with people or with a physical controller: the
controller checks drive the browser's gamepad interface with a stand-in.
