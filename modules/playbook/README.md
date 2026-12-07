# Playbook: two clocks made of rows

![Playbook: one attacking move plays on Sunday's tracking with Tuesday's chalkboard plan as ghost rings; a flag shows the pass that ran through the left back; the striker teleporting into the box is held by the top-speed rule](../../docs/images/playbook.gif)

A match is rows: every player's position every half second (`frames.csv`: clock, tick, player, x, y). A coach's plan
is rows too, in exactly the same shape, on a different clock. Playbook keeps both in one table and shows one attacking
move three ways: the **Tuesday chalkboard** (the plan, as Xs and Os), the **Sunday match** (the tracking), or **both**,
with the match in colour, the plan as chalk rings, and a yellow dash from each player to where Tuesday wanted them.

There are two clocks, and they mean different things. `tick` is match time, which both clocks share, so a plan frame
and a match frame at tick 23 are about the same moment. `clocks.csv` says *when each clock's rows were recorded*
(Tuesday 18:00 for the plan, Sunday 16:10 for the tracking), and every change you make is stamped with the time it was
written, a third time that is neither of them. That is the data lesson: "what we planned", "what happened" and "when
we wrote it down" are three different columns, and a table that keeps them apart can answer questions a single
timeline can't.

The idea is Antigravity Carbon's "two-clock tactical playbook" (Habitat 577, challenge 1D). This is the first build of
it. The teams (Kestrels and Herons), the move and every position are invented.

**Open it:** `playbook.html` is one self-contained file that opens from disk.
**Build it:** `python3 modules/playbook/build.py` checks the rows' shape, then runs every row of `rules.csv` with
`gate.js` (through node) and stops if one holds, naming it. Then it writes `playbook.html`.
**Test it:** `node modules/playbook/test_page.js` (37 build and browser checks).

## What's in it

- **The pitch**, drawn from the frames of the clock on show. Trails show where each player has been; the ball and the
  pass in the air come from `carriers.csv` (who has the ball at each tick).
- **Pitch control:** the grass shaded by which team would reach each spot first (the nearest player), with the share
  of the pitch above it for each clock. Eleven and a half seconds into this move, Tuesday's plan gave the Kestrels 71%;
  on Sunday it was 66%.
- **Play the move.** Players glide between frames; with sound on, each pass is a kick and each first touch a click.
- **Plan against match:** a small chart per player of how far they were from Tuesday's chalk across the move, biggest
  first, with the playhead on each. Click one to pick that player out.
- **What the rules noticed:** flags (they don't stop anything). On Sunday, two passes ran within a couple of metres of
  a defender: the Herons' left back stayed in the lane that Tuesday's plan expected him to leave. Click a flag to see
  the moment with the lane and the defender ringed.
- **Drag a player to change the plan.** The change feathers over two seconds either side of the moment, like moving a
  magnet on a tactics board and letting the run bend to it. While you drag, the gate checks the rows you would write:
  a small move passes; a big one turns the path **amber** with a ✕ on each frame that would break a rule.
- **Or use the keyboard:** pick a player, nudge with the arrow buttons (or the arrow keys with the pitch focused),
  read the preview, press Propose (or Enter). Space plays and pauses; `[` and `]` step a tick.
- **Rules are rows** (`rules.csv`): players must exist; nobody stands more than 3 m off the pitch; nobody covers ground
  faster than 11 m/s; every player has a frame at every tick; the carrier is near the ball (flag); no pass goes within
  2 m of a defender (flag). And one rule reads the batch rather than the rows: **the record is kept**. The `actual`
  clock is what the cameras recorded, so any change to it, however small, is held. Change the plan, not the record.
- **Ready-made changes** (`proposals.csv`) to try: three are held (a striker who would have to sprint 15 m/s, a full
  back pushed off the pitch, tidying Sunday's tape) and two are fine.
- **The gate.** With it on, a held batch leaves the rows unchanged and the hold card says why. With it off, the change
  goes in and the broken rules are listed.
- **Rows written.** Every batch is listed with the time it was written and its `−`/`+` frame rows. Undo appends the
  opposite rows. Download gives every table.

## One engine

Like Railway and Linkage, there is one engine: `gate.js` runs in the page, and `build.py` runs the same file with node.
(Loom runs two engines, Python and JS, with a parity test, to compare the two approaches.)

## Gamer check

| What | How |
|---|---|
| Visual cues | the chalkboard look for the plan, team colours for the match; drift dashes between the two; the dragged path turns amber with ✕ marks when it would be held; the lane and the defender are ringed for a flag |
| Sound | Studio's feel layer, unchanged: off until turned on, muted; tap on pick, tick while dragging, bonk when a drag crosses into a hold, refuse on a hold, snap when admitted, a kick per pass and a click per first touch while playing |
| Pulses, waves, flow | players glide between frames; trails grow behind them; the pass flies as a dashed arrow; a ring pulses on the player whose rows just changed; the share bars ease to their new width |
| Hover and press | players' outlines thicken on hover; every button lifts on hover and presses down |
| Progress and error feel | "Would be held: …" or "passes every rule" under the controls before you commit; held/admitted badges in the ledger; the hold card shakes once |
| Accessibility | the keyboard path does everything the drag does; reduced motion means the move never plays by itself (it opens at the first flagged pass) and drops the shake and pulse; Studio's contrast audit passes in all its themes; no sideways scroll on a phone |

## Not done yet

- Nobody who coaches has tried it. Pitch control is the simplest kind (nearest player, no running speeds or ball time).
- One move, 20 seconds, 41 frames per player per clock. Real tracking runs at 10 to 25 frames a second for 90 minutes;
  the table shape is the same, but the page has not been tried at that size.
- Offside is not a rule yet (it needs the moment of each pass and the second-last defender, both of which the rows have).
- Not in the features gallery yet (the clip is `docs/images/playbook.gif`), and not inside the Tableau or Power BI
  plugins yet.
