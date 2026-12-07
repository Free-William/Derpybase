# Adapt: the workspace as rows

Will asked for this on 2026-12-07. Studio should open with one good workspace, and from then on the workspace should
shape itself to the task: extra tools wait in pop-out bars that say what each is for, the ones the task calls for come
forward, and a person can choose between presentations of similar things. He also said what makes it worth doing: this
is a large part of what an AI can add to BI and to any application made of data.

The layout is rows. The page only reads them.

| File | One row is |
|---|---|
| `places.csv` | a bar, strip or pop-out a tool can sit in (the Loft's `panels.csv` column names, plus kind and capacity) |
| `tools.csv` | one command: its title, what it is for, its home, the control it drives, and its row in the parity floor |
| `placements.csv` | a tool put in a place by a workspace |
| `workspaces.csv` | a named set of placements: **Everything out** (as Studio ships) and **Focus** |
| `presentations.csv` | one way to show a family of similar elements |
| `rules.csv` | when these signals hold, propose this change, for this reason |

Three more tables live in the session and are shown in the Tools bar under **The rows behind this**: `signals` (what
the task looks like), `proposals` (every change asked for, with the gate that passed or refused it) and the placement
log (append-only: a change is a new row that names the row it supersedes).

## What it does

- **Tools bar.** A tab on the right edge, or **Ctrl+.**, pops a bar out over the page without moving it. It lists every
  Build tool in groups with one line on what it is for, searches by purpose, marks tools you have never run, and runs
  any of them in place. 📌 keeps it open beside the page. Esc closes it and gives focus back.
- **Focus.** One press folds 14 tools into the Tools bar. Only tools the parity floor lets be two actions away may
  fold, and the three whose probes measure them at home (data table, download, the sort list) stay out. At 1440x900
  the chart starts 46 px higher (475 to 429) and Build shows 22 fewer controls at rest (75 to 53).
- **For this task.** One marked strip in the view bar holds copies of folded tools the task calls for. A date on *by*
  brings Calculation and Compare cutoffs. A ratio on *Show* brings the wiring lines. Held chains bring sources. A
  category with no date brings Top N. A tool run twice from the bar gets a copy. Asking the builder to get something
  ready to present brings the replay. Each copy carries its reason, works exactly as its home does, and leaves when
  its reason does.
- **Yours wins.** × or Delete sends a copy away and it does not come back. 📌 keeps one. ⌂ puts a folded tool back at
  its home. Nothing a rule or a model proposes can move, hide or bring back anything you placed.
- **Ledger.** *why?* on the strip opens every change with its rule, its signals and their values, an Undo each, the
  proposals that were refused and by which gate, and **Reset to how Studio ships**.
- **Three levels.** Off, Suggest on the strip (the default), and Ask first, where each change is a card.
- **Presentations.** Tool buttons as words, icons or both, and the Tools bar as a list with guidance or a compact grid,
  each one press on the family itself, each remembered.

## The promises, and the gate behind each

1. **A home never moves by itself.** A rule or a model may only put a copy on the strip or take its own copy away.
   Folding is a workspace a person chooses, or accepts on a card.
2. **Whoever proposes writes rows, and the rows pass the gates or nothing changes.** `ADAPT.propose(rows, who)` is the
   one way in, for the rule engine in the page and for anything else.
3. **Every change can be undone**, and Reset goes back to how Studio ships.

| Gate | Refuses |
|---|---|
| reach | an unknown tool, place or change, or an empty proposal |
| floor | anything that leaves a tool more actions away than `testing/usability/parity_floor.csv` allows |
| yours | moving, hiding or bringing back what you placed or sent away |
| steady | more than three changes at once, or any change to a home that you did not make |
| room | more copies than the strip holds (five) |
| reason | a proposal with no reason or no signal a person can open |
| undo | a change whose inverse would not put the placements back as they were |

Nothing is proposed while a pointer is down, a menu is open, you are typing, or the builder is building.

## What proposes

The proposer in the page is a small rule engine over `rules.csv`, in the same spirit as Studio's rule-based dashboard
planner. No language model is involved. A model would call `ADAPT.propose` with the same rows and meet the same gates.

## Kits: a module's rows turn Build into its own workspace

`ADAPT.kit(rows, hooks)` registers a module's workspace, panels, tools, placements and rules after the page has loaded.
Nothing changes until its workspace is chosen (`ADAPT.workspace(id)`), and going back puts Studio as it was.

- Panels are placed like tools. `{op: 'show', tool: 'panel:<id>'}` goes through the gates with a reason and can be
  undone. A rule with `op: show` opens a panel from the kit's own signals. A panel is drawn once and then only moved.
- A kit tool is an action, a toggle, a select or a **view**: a tool drawn as a small visualization by the kit.
- The kit's `signals()` are read at each rest point, each open panel is a signal (`<panel>_open`), and the page fires
  `adapt:change` with the workspace, the strip and the open panels.

- A copy a rule brought leaves when the rule's `when` stops holding, so a signal meant to keep a tool should not
  fall back. A panel behind another dock tab has no size: `hooks.shown[panel](el, row)` is called each time one comes
  into view.

Section 9 of `test_adapt.js` is a worked kit.

## For recorders and checks

`?adapt=<workspace>`, `?adaptlevel=off|suggest|ask`, `?adaptrest=<ms>`, `ADAPT.seed({asks, uses})`, `ADAPT.think()`.

## Evidence

- `node adapt/test_adapt.js` runs 126 checks, each gate with a known-bad proposal it must refuse.
- `node adapt/mutations.js` makes 24 deliberate breaks, and each one is caught.
- `node testing/usability/probe_workspace.js` passes 45 of 45 probes as shipped, and again in Focus with
  `PROBE_QUERY='?adapt=focus'`. `check_floor.py --gate` is clean. `dock/test_dock.js` still passes 90 of 90.

## The gamer check

Checked against Factorio (a quick bar you fill, the whole catalogue one key away), Civilization VI (advisor
suggestions that say why and can be ignored), The Sims 4 (a panel that follows the need) and Hades (restrained
arrivals). A copy arrives with one pulse and a line from the Tools tab, one cue through the Feel layer, and a polite
announcement. With reduced motion there is no pulse and no line, only a steady outline for two seconds.

## What this does not show yet

- Nobody has used it. Whether the strip earns its room needs people doing real tasks with it on and off.
- It covers Build. Dashboard, Flows and the other tabs keep their fixed layouts.
- Two of six presentation families are built.
- Signals are simple counts read from the page. A richer reading of the task is where a model would help.
- Accepting a card can switch the workspace. A rule cannot yet propose folding one tool.
