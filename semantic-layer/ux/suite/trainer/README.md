# The coach: Studio's AI as a visible trainer

Will (2026-12-24): people want their usual interfaces, not an AI taking over the left bar, and they like being taught
by an AI. So the coach works the suite the way a person does, fast, and then lets you rewind, step through and try it
yourself. The AI ends up as a trainer as well as something that does the work for you.

![Bubble + ghost cursor, and edge tab + filmstrip](../../../../docs/images/coach-pair.gif)

## What a person gets

- **The familiar shell first.** File, Edit, View, Data … Help, in the order desktop tools use (`rows/shell.csv`). Edit
  holds Undo, Redo and Find. Help holds the coach (`rows/menu.csv`). Your own menu order still wins.
- **A coach that stays out of the way.** It rests as a small round button (bubble) or a slim tab on the right edge
  (edge), and you pick which in its settings. It opens with Ctrl+. or Help › Ask the coach, gets out of the way while it
  works, and goes back to its button or tab after `idle_ms` with nothing happening (`rows/tune.csv`). You can drag a
  bubble to the right edge to dock it.
- **Every step is something you could do yourself.** A plan is a list of steps (`rows/verbs.csv`). Each step is a list
  of ordinary moves on the real controls (`rows/moves.csv`): open the Data menu, choose a dataset, open the Fields tab,
  drag a chip onto a shelf, open the funnel, untick everything, tick one value, press OK. A drag is sent as the same
  pointer events a mouse sends, so the suite's own drag and drop does the work. If the drop is refused (for example the
  control is covered), the step finishes through the same `dropOn()` the mouse ends in, and the Steps tab says so.
  Each step then checks that it did what it says (`expect`). If it didn't, the run stops at that step and names it.
- **Fast forward, then rewind.** The coach works at `ff_ms` a move. Every step keeps the state before and after it, so
  the Steps tab can jump to any step, replay from any step at `play_ms` through the same controls, or do one step at a
  time. Replays show one of two ways (`rows/styles.csv`): a **ghost cursor** that glides to each control with a
  spotlight and a caption, like a game tutorial, or a quiet **filmstrip** of numbered steps along the bottom, where the
  control pulses in place.
- **Your turn.** 🖐 (or Help › Teach me) rewinds to a step, points at the control, and waits until you have made the
  step true yourself, then moves on to the next.
- **The same work as code.** The Code tab writes each step as a Derpish sentence ("*sheet* is *sheet* with *Rows*
  holding *Attendance*."), says what a person does by hand, and lists the workbook rows the step writes (+ new,
  ~ changed, − gone, origin `inferred`). Copy it or export it as plain text. Edit the rows and press **Apply rows**,
  and the suite redraws from the rows alone, with no buttons pressed. Rows naming a field, view or dataset that isn't
  there are held with the reason.

## Who plans the steps (`rows/brains.csv`)

The **rules** are always there. They read your words against this dataset's own field labels, views and values, never
make anything up, and say what they left out. A **model** gets a prompt written from `rows/contract.csv` and the verbs:
this sandbox's small model on the online Space (no cloud AI), Savant or Ollama on your computer, or your own endpoint.
Its steps pass the same checks as anyone's (`vet`): unknown verbs, fields, views and datasets are held with the reason.
If the model fails, the rules plan instead.

## Pilot: your own AI drives the tab (the Pilot tab)

Four doors, so people can try it before installing anything:

1. **Connector.** Add the sandbox's `/mcp` address to Claude or ChatGPT and say "pilot DERPYBase Studio for me". The AI
   calls `pilot_open` and hands you a link; steps it sends with `pilot_send` play in that tab.
2. **Pairing code.** "Let my AI pilot this tab" gets a code (like `K7Q-2MX`) from the sandbox. Read it to your AI, and
   it calls `pilot_join`. Only that conversation can drive the tab, for an hour.
3. **Copy and paste, no connector.** Copy a prompt into any chat AI, add what you want, and paste its answer back.
4. **Replay link.** The steps ride in the address (`?steps=`). Share what the coach did, or have any AI write a link.

Whichever door is used, the steps are the coach's own verbs, never state, and the tab checks them against its own
fields again before anything plays. The server side is [`modules/sandbox-mcp/pilot.py`](../../../../modules/sandbox-mcp/pilot.py).
It holds a queue of steps in memory and touches no store, file or account. Anything beyond that is a security call for
our human.

## Files

| File | What it is |
|---|---|
| `rows/*.csv` | Everything above that can be a row: verbs, moves, menu order and items, styles, timings, planner words, brains, the model contract |
| `build.py` | Writes `trainer_rows.js` and checks the rows hang together (`--check` in CI) |
| `trainer.js`, `trainer.css` | Only what rows can't do: the moves on real controls, the checks, the ledger, the panels |
| `test_trainer.js` | 52 browser checks, covering both styles of each kind, reduced motion, rewind, your turn, code, and the doors |
| `test_pilot_e2e.js` | End to end with nothing mocked: the real gateway, an MCP conversation, a watched tab |
| `record_trainer.js` | Records the same script in both style pairs |

## Gamer check

Checked against the tutorial and replay patterns of *Portal 2* (developer commentary nodes), *Rocket League* (replay
scrubber with a timeline of events), *Hearthstone* (a pointing hand with a caption that waits for you to do the move),
*Factorio* (the tips-and-tricks ghost cursor demos) and *Celeste* (assist mode as an option the player picks).

Each move gives feedback: a press ring on the ghost, a pulsing outline in the filmstrip style, the suite's own sounds
through `feel.js` (start, done, refuse), and a caption for each step. State shows at a glance: numbered steps marked
done or held, and a "working…" status. With reduced motion, nothing slides, blooms, spins or glides, and outlines and
colour still mark the state. Text uses the look's own ink and card colours, so contrast follows the Desk and Arcade
looks.

## Not yet

- Enterprise piloting. Its HUD (`modules/accounts/hud.py`) needs its own verbs and moves rows and a snapshot/restore
  hook. The step format, the checks and the doors carry over unchanged.
- The rules planner handles single sheets. Dashboards, calculations and formats are reached by people today, not yet by
  coach verbs.
- The pilot queue lives in one Space process. A Space restart drops open codes, and people would need to pair again.
