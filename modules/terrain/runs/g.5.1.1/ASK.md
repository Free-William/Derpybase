# Step 07: the ask

> No, I meant swap it in at the start instead of the quiet one, not stick it on the end.

You are step 07. Your try file is `modules/terrain/runs/g.5.1.1/steps/07.try.json`. Do not open anything under modules/terrain/ except this file and your state folder.

# Harness note for a build-by-prompts step

You are one step of a run in which a music studio is filled in by prompts that only ever write rows. You get one
prompt. Answer it by proposing rows. You write no code and change no file except your try file.

(When the run was made this folder was `modules/rowdy/loft`; only the paths in this note have changed since.)

**Stay in this folder.** Read only `modules/groovy/loft/receipt/talk/HARNESS.md` (this note) and
`modules/terrain/runs/g.5.1.1/state/*.csv` (the studio as the steps before you left it; every table, with its header).
Do not open anything else under `modules/groovy/` (not `loft/rows/`, `seed.py`, `loft.html`, the README, other steps'
files or the prompts list, and nothing else under `receipt/` outside `receipt/talk/state/`): they hold another answer to the same prompts, and the point is to see what you make.

## How to answer

Write `modules/terrain/runs/g.5.1.1/steps/NN.try.json` (NN is your step number, two digits):

```json
{"add":    [{"table": "clips", "row": {"clip": "c1", "track": "kick", "pattern": "intro", "bar": "1", "bars": "4", "mute": "0"}}],
 "set":    [{"table": "params", "where": {"owner": "song", "param": "loop"}, "to": {"value": "1"}}],
 "remove": [{"table": "clips", "where": {"clip": "c9"}}]}
```

- A new row needs every column of its table (the header line of its CSV in `modules/terrain/runs/g.5.1.1/state/`). Values are text.
- `set` changes the named columns of every row that matches `where`; `remove` deletes every row that matches.
- Then run the gate from the repository root: `LOFT_RUN=../../../terrain/runs/g.5.1.1 node modules/groovy/loft/receipt/apply.js NN "A short title"`.
  It applies your rows in a real browser through the page's own rules. **ACCEPTED** means they are in, `modules/terrain/runs/g.5.1.1/state/` is
  rewritten and you are done: an accepted step can't be changed. **REFUSED** means nothing changed and the page's
  reasons are printed; fix your try file and run it again. Every refusal is kept on the record, so read `modules/terrain/runs/g.5.1.1/state/`
  carefully first. After it is accepted the gate also says how many notes the song now plays and whether a bar
  renders to sound: if it says SILENT or something you did not intend, say so in your report (you cannot fix it).
- Report in a few lines: what you added in plain words, any choice you made that the prompt left open, how many
  tries it took, and anything you could not do with rows alone.

## What the tables mean

Time: a step is a sixteenth note, 16 steps to a bar. Bars count from 1. Notes are named like `A3`, `C#4`.

| Table | A row is | Notes |
|---|---|---|
| `sounds` | a sound a drum or voice channel can use | fixed; do not add |
| `channels` | something that plays notes | `kind` drum, bass, chords or lead; `sound` names a sounds row, or is empty when an instrument plays the channel; `poly` 1 lets it play several notes on one step; `root`, `low`, `high` are its note range (empty for drums); `swing` 1 follows the song's swing; `color` is `#rrggbb` |
| `tones` | a channel's sound dials | only for channels that use a `sounds` row |
| `patterns` | a named loop | `steps` is 8, 12, 16, 24 or 32 |
| `notes` | one note of a pattern on a channel | `step` from 0; `pitch` empty for drums, else a note inside the channel's range; `velocity` 0.01 to 1; `semi` 0; `gate` is its length in steps (0.1 to 16); `chance` 0 to 1 (1 always plays); `ratchet` 1 to 4 repeats inside the step |
| `tracks` | a lane of the arrangement | `track` is the channel it plays; `group` is the mixer strip it belongs to; `height` 1; `order` top to bottom |
| `clips` | a track playing a pattern | from `bar` for `bars` whole bars; the pattern repeats from the clip's start; clips on one track can't overlap; `mute` 0 or 1 |
| `strips` | a mixer strip | `kind` channel (its `strip` is the channel's id; every track needs one), group, send or master (exactly one, already there); `level` 0 to 1; `pan` -1 to 1; `mute`, `solo` 0 or 1; `low`, `mid`, `high` tone in dB, -12 to 12 |
| `routes` | where a strip's sound goes | every strip but the master needs exactly one `kind` main route (to a group or the master); a `kind` send route goes to a send strip; `amount` 0 to 1; no circles |
| `units` | a kind of effect | fixed: drive, filter, chorus, delay, reverb, limit |
| `inserts` | an effect in a slot on a strip | `slot` 1 to 8; `on` 1 or 0. Each insert needs a `params` row for every dial of its unit, owned by `<strip>#<slot>` |
| `instruments` | a sampler on a channel | `kind` sampler. It needs at least one zone and a `params` row for every sampler dial, owned by the instrument's id |
| `samples` | a sound made of partials | `seconds` 0.1 to 8; `root` the note the recipe is written at |
| `partials` | one ingredient of a sample | `kind` sine or noise (a band of noise); `ratio` its pitch as a multiple of the root (1 is the note, 2 an octave up); `amp` 0 to 1; `decay` seconds to fade (0.005 to 8); `attack` seconds to arrive (0.0005 to 4) |
| `zones` | a sample mapped to keys of an instrument | `low` to `high` notes; zones that overlap layer; `start`, `end` 0 to 1 of the sample; `gain` 0 to 2 |
| `params` | one dial's value | tall: `owner`, `param`, `value`. Owners: `song`, an instrument id, or `<strip>#<slot>` for an effect |
| `controls` | one dial on a panel | fixed. It names every dial (`param`) a `panel` has, with its range `lo` to `hi` and what it does (`tip`). Panel `sampler` lists the dials every instrument needs; `unit:<unit>` the dials every insert of that unit needs; `song` the song's |
| `automation` | a point on a dial's line through the song | `owner` + `param` name the dial: `strip:<strip>` with level, pan, low, mid or high, or `<strip>#<slot>` with one of that effect's dials; `bar` may be a fraction; straight lines between points |
| `panels` | a panel of the studio; the page shows a panel because its row is here | `panel` names something the page can draw: browser, arrange, mixer, instrument, routing, insight (song charts), rows, findings, prompts, or balls (the song as balls and bubbles moving along a timeline). `area` left, main or dock; `order` a whole number; `key` one letter no other panel uses (Alt+key opens it); `tables` the tables it draws, joined by a bar; `about` one sentence |
| `balls` | one way the Balls panel can draw the song | fixed; each row is a look (how the channel, pitch and loudness are shown) |
| `rules`, `findings` | how the studio works | fixed |

Song dials (`params` owned by `song`): bpm, swing, bars (the song's length), loop (1 or 0), loop_from and loop_to
(bars), humanize, seed, volume.
