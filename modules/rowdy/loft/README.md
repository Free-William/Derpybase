# Groovy Loft: a music studio made of rows

Groovy is a beat toy whose song is rows. The Loft is the same idea taken as far as it would go in one pass: an
arrangement of clips on tracks, a mixer with group and send buses, a browser, and a sampler instrument with a
waveform, envelopes, a filter, an LFO, effects and a keyboard. All of it is data. The song, the mixer's wiring, the
instrument's samples, every dial on every panel, the panels themselves, the rules the rows are held to, and the list
of what this build found missing in DERPYBase are 21 tables of CSV. The code is what rows can't be: a store, a rule
interpreter, a sound engine and the drawing.

It was also built as a stress test. A music studio asks things of a UX and chart layer that dashboards never do, so
every place the Loft could have used a DERPYBase piece it tried to, and wrote down each "no" as a row.

![The Loft plays the end of the break into the drop. The routing picture shows light travelling along each route, the sampler's keys and the mixer's meters follow, then a pan dial and a filter dial are turned, and the song charts, the rows and the findings are opened](../../../docs/images/rowdy-loft.gif)

**Open it:** `loft.html` is one self-contained file that opens from disk. Sound stays off until you turn it on.
**Build it:** `python3 modules/rowdy/loft/build.py` checks the rows against `rows/rules.csv` and stops at the first
build with a bad row, naming each one. Then it writes `loft.html`.
**Test it:** `node modules/rowdy/loft/test_loft.js` runs 73 whole-page checks, then each view's own file: 252 in all.

## What it has

- **Arrangement.** Tracks down the side, bars across. A clip is one row: a track playing a pattern for some bars.
  Drag to move, drag an edge to stretch, Ctrl-drag to copy, double-click a lane to add, split at the playhead, mute,
  delete, change pattern. A ruler you click to seek and drag to set the loop. Mute and solo per track. An automation
  lane per track: a dial that moves with the song is points on a line. A map of the whole song above the ruler.
- **Browser.** A folder per table (patterns, samples, instruments, effects, sounds) with search. Drag a pattern onto
  a lane, an effect onto a mixer strip, a sound onto a track; every drag also has a keyboard path.
- **Mixer.** One strip per channel and bus: effect slots, three tone knobs, pan, send amounts, a level fader with a
  live meter, mute, solo and an output picker. The master shows the limiter at work and a spectrum.
- **Routing.** Where the sound goes, as ribbons. Each ribbon is a route row, as wide as its amount. Drag one strip
  onto another to connect them. While the song plays, light travels along each route as loud as its strip.
- **Instrument.** A sampler. Its samples are recipes: rows of partials (sines and bands of noise) rendered in the
  browser, so there is no recorded audio. Zones map samples to keys. Pitch, filter and loudness each have dials and
  an envelope picture you can pull, both bound to the same rows. An LFO, the strip's effects, and a keyboard you can
  play with the pointer or the computer keys, which lights when the song plays the instrument.
- **Song charts.** The song read as data with Studio's chart engine: how busy each bar is, who plays most, which
  pattern carries which track, how hard notes are hit. One chart listens: it renders the song from the rows and
  measures each bar. Every chart offers every mark the engine has, and a mark that can't draw says why.
- **Rows.** Every table as it stands, with your changes marked, and every edit you made as a list.
- **Findings.** What building this asked of DERPYBase and didn't get.
- **The row lens.** The bar along the bottom shows the row behind whatever you point at, focus or drag, as it changes.
- **Everywhere.** Undo and redo for every gesture. Right-click, the menu key or Shift+F10 for a menu on anything.
  Files: every table as CSV, your edits as CSV, the song as WAV.

## What is rows and what is code

| | |
|---|---|
| Rows the Loft adds | 598 lines of CSV in 19 files (`rows/`), on top of Groovy's own sounds, tones, channels, patterns and notes |
| Code | 1,551 lines of JavaScript (`core.js` and seven views), 655 of CSS, 2 Python scripts |

| Table | What a row is |
|---|---|
| `tracks`, `clips` | a track and its group; a track playing a pattern from a bar for some bars |
| `strips`, `routes` | a mixer strip (level, pan, tone, mute, solo are columns); where a strip's sound goes and how much |
| `units`, `inserts` | a kind of effect; an effect in a slot on a strip |
| `instruments`, `zones` | a sampler on a channel; a sample mapped to a range of keys |
| `samples`, `partials` | a sample; one sine or band of noise in its recipe |
| `params` | one dial's value: a tall table (owner, param, value) for the song, every instrument and every effect |
| `controls` | one dial on a panel: its kind, range, curve, unit and words. The panels are drawn from these |
| `automation` | one point on a dial's line through the song |
| `panels` | one panel of the page: its title, where it sits, its key, the tables it is drawn from |
| `rules` | one rule the rows are held to: a key, a reference, a range or a list of allowed values |
| `findings` | one thing this build asked of DERPYBase, what it got, and what the Loft does instead |

Three things show the mantra (data first, code last) paying off:

- **A new dial is a row.** Add a `controls` row and a `params` row and the knob appears, bound, with its range,
  keyboard, undo and lens. The sampler's 31 dials and every effect's dials are drawn by one function.
- **The mixer's wiring is rows.** The sound engine builds its graph from `strips`, `routes` and `inserts`. Re-point a
  route or add an effect row and the graph is rebuilt to match. A send bus is only a strip with an effect on it.
- **The rules are rows, and they caught the first bug.** The first build stopped with "notes row 233: pattern +
  channel + step + pitch drop|snare|12| appears twice": the script that made the first rows had put a fill on top
  of a snare hit. The page holds its own edits to the same rule rows, so a route that would send the sound round in
  a circle, two clips at once on a track or a dial past its range is refused in words and nothing changes.

Where code was still needed: the sound engine (each effect unit is a few lines of Web Audio), the rules that span
rows (a circle of routes, overlapping clips), and all of the drawing and dragging.

## How it was made

One session wrote the tables, `seed.py` (the script that made the first rows), the core and the build, and checked
that the engine rendered real sound. Then three builders worked side by side in the same folder, each on its own
files and its own scratch build, to one contract: read rows, edit through the store, never touch the audio graph.
One built the arrangement and browser, one the mixer and routing, one the instrument. Each wrote its own browser
checks with known-bad cases and reported its findings as rows. All three reported the same bug in the core first:
four live values (the rows among them) had been handed out as copies, so a view kept the old rows after a refused
edit. That and three smaller ones were fixed before the views met on one page.

## The gamer check

Every action has feedback: dials lift under the pointer and grow when held, clips and effects snap with a sound,
a refusal is a sound, a sentence and nothing changed, the Play button pulses on the beat, sounding clips pulse,
meters and travelling light show the mix at a glance. Sound is Studio's own cue pack, off until asked for and
remembered. With less motion asked for (the system setting or the Feel menu) nothing pulses, eases or travels:
the playhead steps, meters show numbers and the LFO preview is still. Text passes Studio's contrast audit on every
panel in all 15 themes. The builders checked their feel against Factorio (ghost placement with a reason when it
can't go there, drag from one thing to another to connect), Mini Metro (line weight and colour carry the meaning),
Hades (a short spring on press), Into the Breach (state at a glance), Stardew Valley (a landing bounce), Celeste's
assist menu (a calm path that loses nothing) and rhythm games (pulse on the hit, a steady playhead).

## What it found

24 findings, in [`rows/findings.csv`](rows/findings.csv) and on the page's Findings tab. The ones that matter most:

- **The chart engine has no mark for a span** (a clip from bar 5 to bar 12; also a stay, an episode, a schedule),
  **no way to drag a mark** to change its row, **no update call** for anything that moves, **no log axis** and
  **no fixed axis range**. So the arrangement, every editor, the meters, the spectrum and the filter curve are the
  Loft's own drawing. It did draw the song charts well, and its refusals read well.
- **A histogram or box plot can't be made from plain rows:** they need row-level values and `fromRows` has no way
  to hand them over.
- **Studio's crosstab breaks in a dark theme outside Studio:** fixed light cells, themed text, contrast near 1.
- **The flow pieces don't travel.** FlowLoops is one process line with its title, unit and story sentence written
  into the code: our mixer came back as "133% of the wood's energy leaves as gas".
- **The dock's menu, resizable panel and tree only run inside Studio.** The Loft rebuilt all three.
- **The feel layer's cues are one-shot** (nothing for a drag in flight or a meter), its output bus is private, and
  its less-motion class is not written down anywhere a module would find it.

## Not done yet

- **Listening:** nobody has listened to it. Every sound check measures an offline render or a meter.
- **Notes are still edited in Groovy.** The Loft arranges patterns; it has no piano roll or step grid of its own.
- **No recorded audio:** samples are recipes. A sample's root note and length can't be edited on the page yet.
- **No pitch-bend or mod wheel**, no MIDI in, no multi-select of clips, no long-press menu on touch.
- **Splitting a clip** restarts its pattern at the cut, which is only exact for 16-step patterns.
- **Automation on a dial that is not a plain audio parameter** (echo time, room size, drive amount) is followed
  live but not in an offline render.
- **A whole-song WAV** takes about 15 seconds to render, four bars at a time.
