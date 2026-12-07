# Railway: a timetable made of rows

![Railway: the morning runs; a ready-made hold is refused because two expresses would meet head-on on single track; dragging a train's line shows the gate's answer before anything is written](../../docs/images/railway.gif)

A railway timetable is rows: each train's arrival and departure at each station (`stops.csv`), the line's stations at
their distances, and which stretches are single track. Railway draws those rows the way railway planners have drawn
timetables since the 1800s, as a **train graph**: stations down the side at their real distances, time across, one line
per train. A steep line is a fast train, a flat step is a train waiting at a station, and two lines crossing inside a
single-track band is a head-on meeting.

The idea is Antigravity Carbon's "Marey's live railway" (Habitat 577, challenge 1A). This is the first build of it. The
line, the stations and the trains are invented.

**Open it:** `railway.html` is one self-contained file that opens from disk.
**Build it:** `python3 modules/railway/build.py` checks the rows' shape, then runs every row of `rules.csv` with
`gate.js` (through node) and stops if one holds, naming it. Then it writes `railway.html`.
**Test it:** `node modules/railway/test_page.js` (28 build and browser checks).

## What's in it

- **The train graph**, drawn from `stops.csv`. Hatched bands are single track; the legend comes from `services.csv`.
- **The line, now:** below the graph, each train is a capsule on a track map, where its rows put it at the clock's
  time. Double track has two rails; on single track both directions share one.
- **Run the morning.** The clock sweeps across the graph and the trains move along the line. With sound on, each
  departure from a station chimes, pitched by service (Studio's own synthesised chime). Click the graph to set the clock.
- **Drag a line to change the timetable.** Grab a train's line at a station and drag it right to hold the train there,
  or left to send it sooner. While you drag, the gate checks the change you would make: a **dashed amber** ghost and
  a ✕ where it would go wrong mean it would be held. Release and the change is proposed as rows.
- **Or use the keyboard:** pick a train and a station, press + or −, read the preview, press Propose.
- **Rules are rows** (`rules.csv`): stations, trains and services must exist; a train runs between neighbouring
  stations and never leaves before it arrives; no run faster than its service's `max_kmh`; no head-on meeting on single
  track (with a clearance in minutes); trains in the same direction keep a headway and never overtake between
  stations; no more trains standing at a station than it has platforms. Each row says its kind, its number, hold or
  flag, and the sentence it says.
- **Ready-made changes** (`proposals.csv`) to try: four are held (a head-on meeting, too many trains at a platform,
  an overtake between stations, a freight run too fast) and one is fine.
- **The gate.** With it on, a held batch leaves the timetable unchanged; the hold card says why and the trains involved
  stay bright while the rest dim. With it off, the change goes in and the broken rules are listed.
- **What we believed before.** After a change, the train's old line stays on the graph, dotted, beside the new one.
- **Rows written.** Every batch is listed with the time it reached the desk and its `−`/`+` stop rows. Undo appends
  the opposite rows. Download gives every table.

## One engine, not two

Loom (the loom made of rows) runs its checks twice, in Python and in the browser, and tests that they agree. Railway
tries the other way out of Carbon's twin-engine warning: there is only one engine, `gate.js`, and `build.py` runs it
with node. The cost is that building needs node, which the tests needed anyway. Both ways are kept on purpose, to see
which one holds up better.

## Gamer check

| What | How |
|---|---|
| Visual cues | the drag ghost turns amber when the change would be held; ✕ marks where; involved trains stay bright and the rest dim; the old line stays dotted after a change |
| Sound | Studio's feel layer, unchanged: off until turned on, muted; tick per minute while dragging, refuse on a hold, snap when admitted, bonk when a broken change goes in with the gate off, a chime per departure while the clock runs |
| Pulses, waves, flow | the clock line sweeps the graph; trains glide along the line map |
| Hover and press | lines thicken on hover; a tooltip says what the train does at that station and that you can drag it |
| Progress and error feel | the preview line under the controls says "Would be held: …" or "passes every rule" before you commit; held/admitted badges in the ledger |
| Accessibility | the keyboard path does everything the drag does; reduced motion means the clock never runs by itself; Studio's contrast audit passes in all its themes; no sideways scroll on a phone |

## Not done yet

- Nobody who plans trains has tried it, and the rules are a small, plain set (no signalling blocks, no dwell minimums).
- No automatic fix: the gate says what's wrong, but it doesn't suggest which train to hold to clear it.
- Not in the features gallery yet (the clip is `docs/images/railway.gif`).
- Not inside the Tableau or Power BI plugins yet, which is Carbon's full pitch (a native train graph beside the moving line).
