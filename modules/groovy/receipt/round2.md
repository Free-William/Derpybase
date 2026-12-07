# Round two: what each prompt changed

> **Name:** this toy was called Rowdy until 2026-12-07, when it was renamed Groovy (and `modules/rowdy` became `modules/groovy`). This receipt is kept exactly as written, so it still uses the old name and paths.

Round two applied eight prompts in order, one commit each. Each section below says what that prompt changed, what I
could not do, and what I guessed.

## 2.1 Sound dials

**What changed.** There is a new table, `rows/tones.csv`, with one row per channel at first: `channel, rev, tune,
decay, cutoff, resonance, drive, attack, release`. A channel's sound is its row with the highest `rev`. Turning a dial
never changes a row. When you let go of the dial, Rowdy appends a new row with the next `rev`, and that row carries the
other dials forward. The old rows stay as they were, so the table is a history of the channel's sound.

The dials sit under the grid, in the lane of the selected channel: tune, decay, cutoff, resonance and drive for every
channel, plus attack and release for bass, chords and lead. Each is a round knob. You turn it by dragging up or down
(Shift for fine steps), or with the arrow keys, Page Up and Page Down, Home and End. Each knob has a tooltip and a
screen-reader label and value. While a knob turns, the sound follows at once and the channel previews its note every
fifth of a second or so. The row is written on release, or after a 0.4 second pause when you use the keyboard.

In the audio, each channel strip now runs drive (a tanh soft clip with a pre-gain), then the tone filter (a low-pass
with the dial's cutoff in Hz and resonance as Q), then level and pan. Tune shifts the voice's pitch in semitones and
decay multiplies feel.js's own decay (its `MOD.d`). A melodic note now passes through its own envelope: attack, held
for one step, then release. The build and the page both check the new table: a channel with no tones row, a value out
of range, or an attack on a drum is refused.

**What moved.** Round one's per-channel "Tone" slider in the mixer was the same filter, so it moved here as the
cutoff (`mixer.csv` lost its `tone` column, and its values became Hz in `tones.csv`).

**Tests.** Eight new checks: the build refuses three kinds of bad tones row; drums show five dials and melodic channels
seven, all with tooltips; dragging the bass cutoff appends rev 2 and leaves rev 1 alone; arrow keys write one row after
a pause; and offline renders show that a 60 Hz cutoff is darker and full drive is hotter without clipping.

**Guesses.** The ranges are mine: tune ±24 semitones, decay ×0.25 to ×4, cutoff 60 Hz to 16 kHz, resonance Q 0.5 to
15, drive 0 to 1, attack 1 ms to 0.5 s, release 20 ms to 3 s. I kept attack and release off the drum channels, as the
prompt says. The default releases (bass 0.3 s, chords 1.4 s, lead 0.6 s) are chosen so the shipped song still rings
roughly as it did in round one. A melodic note is held for one step until 2.2 adds gate length. Its envelope can shorten
a voice but can't make it ring longer than feel.js's voice does; the decay dial is the way to make it longer. Saved
edits from round one are not carried over (the saved-rows key changed), because their mixer rows have a column that no
longer exists.

## 2.2 Step dials

**What changed.** Every note row in `notes.csv` has four new columns beside velocity: `semi` (pitch in semitones,
-12 to +12), `gate` (how long the note is held, 0.1 to 4 steps), `chance` (0 to 1, the probability it plays each time
round) and `ratchet` (1 to 4 hits inside the step). The shipped song uses them a little: the chords hold for three
steps, the bass for 0.8, some shaker hits have a 60% chance, and two hat steps ratchet.

Under the grid, a column of five buttons (Velocity, Pitch, Gate, Chance, Ratchet) picks the one lane the bars show. You
draw on it by dragging across it like a bar chart, and the arrow keys nudge a focused bar. Pitch is drawn from the
middle line, up or down. The other lanes are drawn from the bottom, and the lanes other than velocity print each bar's
value on it. For a chord, a lane sets every note at that step. In the grid, a step with a chance below 100% is striped,
a ratchet shows one dot per hit, a drum step with a pitch shows "+5" or "-3", and the step's spoken label says all of
it.

What a step plays now comes from one function, `stepNotes`. Live play and the offline render both use it. A ratchet of
n plays n hits spread evenly over the step, each held for 1/n of the gate. Gate is the hold time of the envelope that
2.1 put on melodic notes. On a drum, a gate under one step chops the hit. Chance draws from a seeded hash of where the
step is in the music (the pass, the pattern, the channel and the step). So a step with a 50% chance plays about half the
passes, and the same passes every time. For a chord, chance is drawn once per step, so the whole chord plays or none of
it does.

**Tests.** Eleven new checks: the build refuses a ratchet of 5 and a chance above 1; the five lanes are offered;
dragging each lane writes only its own column (chance 50%, pitch +12 at the top and 0 at the middle, ratchet 3, gate 2);
the grid marks and says chance and ratchet; a ratchet of 3 gives three evenly spaced hits; a 50% step plays 150 to 250
of 400 passes and the same ones on a second count; and a short gate cuts chords off sooner than a long one.

**Guesses.** The ranges are mine. A step's semitones add to the channel's tune, and to the note's own pitch on melodic
channels, so the piano roll and the pitch lane both move a melodic note. Gate is in steps rather than a fraction of
one, so a chord can be held across several steps. On a drum, a gate of one step or more lets the hit ring out
naturally, because chopping every kick at one step sounded like a fault. Until 2.3 the chance seed is fixed at 1.
Chance doesn't change what is logged: every note is still logged with whether it played.

## 2.3 Groove

**What changed.** Swing already ran from 50% (straight) to 75% and delayed every second sixteenth. Now each channel can
opt out. `channels.csv` has a new `swing` column (1 follows the swing, 0 stays straight), and a "Swings / Straight"
switch in the selected channel's lane writes it. The shipped kick stays straight and everything else swings.

Humanize is new. `effects.csv` has two new rows: `groove,humanize` (0 to 1, shipped at 0.25) and `groove,seed` (a whole
number, shipped as 2026). At full humanize, each hit moves up to 20 ms early or late, and its velocity moves up to 20%
either way. Each ratchet hit wobbles separately. The header has a Humanize slider, a Seed box and a dice button that
picks a new seed.

Chance (from 2.2) and humanize both draw from one hash of the seed and the note's place in the music: the pass, the
pattern, the channel, the step, the pitch and the ratchet hit. The pass is the loop count when a pattern loops, and the
section and repeat when the song plays. No `Math.random` is involved. The same seed and the same rows give the same
performance on every play and after every reload, and a new seed gives a new one.

**Tests.** Seven new checks: the build refuses a channel swing of 2 and a seed of 20.5; the kick opts out while the
snare swings; the lane switch writes the channel row; humanize 0 is exact, and full humanize stays within 20 ms and 20%
while moving most hits; the same seed gives the same wobble and another seed a different one; and playing the same bar
twice live logs the same notes, the same chance outcomes and the same times.

**Guesses.** The 20 ms and 20% ceilings, the 0.25 default and the seed 2026 are mine. "The same song always plays the
same way" means the same rows, seed included: change the seed and it plays a new, equally repeatable way. The dice button
is the only place that uses `Math.random`, to choose a new seed, and that seed is then a row. Humanize can pull a hit on
the first step slightly early. Live, that is fine, because steps are scheduled ahead. In the offline render, the very
first hit is clamped to time zero.

## 2.4 Mixer

**What changed.** Round one already built most of this mixer: a strip per channel with level, pan, mute, solo and
sends to a tempo-synced echo and a room reverb, solo winning over mute with solos adding up, a master with a limiter, and
meters that turn into numbers with less motion. This prompt changed the following.

- **The limiter is gentler and visible.** The master compressor is now set as a limiter with a soft knee (ratio 12,
  6 dB knee, 3 ms attack, 250 ms release). The master strip reports how much it is holding the mix down ("Limiter:
  holding 2.1 dB" or "resting").
- **Every fader shows its value.** Level is in dB, pan is L50 / C / R30, and the sends are percentages. The values
  update while the fader moves and are given to screen readers as the fader's value text. The echo says its time as a
  note length and in milliseconds ("3 steps: a dotted eighth, 450 ms"). The room says its length in seconds and the
  limit its threshold in dB.
- **Meters move with the music even with sound off.** With sound on they read each strip's analyser, as before. With
  sound off there is nothing to measure, and since sound is off by default the mixer sat still. So now each played hit
  sets its strip's meter to velocity times level, and the meter falls away over about a tenth of a second. The master
  meter sums the strips. Each meter has a peak-hold tick. With less motion they print dB numbers four or five times a
  second instead of moving.
- The per-channel tone filter moved out of the mixer and into the sound dials in 2.1. The strips are wider so the
  faders have room.

**Tests.** Six new checks: every strip has level, pan, mute, solo and both sends; pan writes its row, and the faders show
"L50" and "-14.0 dB"; the echo names its note length and the master shows the limiter reading; meters take more than
five different widths while playing with sound off and drop to zero on stop; the echo's delay follows a tempo change
from 100 to 150 bpm; and with every level, send and the volume at full, the limited mix stays under full scale. The
reduced-motion check now also reads a dB number off the master meter.

**Guesses.** The meters driven by notes are my addition. They show what is playing, not a measurement. The page keeps
the two cases apart: an analyser when sound is on, the notes when it is off. "Gentle" is my reading of the limiter
settings. The mixer rows (`mixer.csv`) are still changed in place. Only the sound dials were asked to write new rows;
2.6 records every mixer change as an edit row.

## 2.5 Song

**What changed.** `song.csv` is now `order, pattern, bars, label`. Round one's `repeats` became `bars`; the shipped
patterns are all one bar long, so the numbers didn't change. A section lasts its bars (16 steps a bar). Its pattern
starts from the top and repeats as often as fits, so a 12-step pattern in a 1-bar section plays one and a third
times.

The song panel is now a timeline:

- **A palette** of the patterns. Drag one onto the timeline and a marker shows where it will land. Drop it and a
  section row is inserted there. A plain click adds it at the end.
- **A ruler** with bar numbers and the loop range. Drag along the ruler to set a range (this also turns the loop on),
  drag either end of the range, or focus an end and use the arrow keys. The range is three new `effects.csv` rows:
  `song,loop`, `song,from` and `song,to`. "⟲ Loop bars 2–5" turns it on and off.
- **The timeline.** One block per section, as wide as its bars. Drag a block to reorder the song. Drag its right edge
  to stretch or shrink it a bar at a time. Click it to pick it: Play song then starts there, and the grid edits its
  pattern. While the song plays, a playhead line crosses the timeline and the playing block is outlined.
- **An editor** for the picked section, for the keyboard and for fine changes: its pattern, a label, bars −/+, Earlier,
  Later, Remove, and "Add (pattern) at the end".

The clock walks the song as one timeline of steps. With the loop on it jumps from the end of the range back to its
start, and Play song starts inside the range. The "Loop pattern / Play song" switch in the header is the switch the
prompt asks for; it already existed. The header shows the bar number while the song plays.

**Tests.** Fourteen new checks replace round one's song checks: the build refuses a section of 0 bars and a loop range
that ends before it starts; the rows have the new columns; block widths follow bars; a pattern dragged from the palette
lands where it is dropped; dragging a block reorders; dragging a right edge stretches a section from 1 to 3 bars; a click
adds at the end; the editor writes bars and order; Remove works; the song walks its sections for their bars and starts
again; dragging the ruler sets bars 3–4 and turns the loop on; the clock then plays bars 3 and 4 over and over; arrow
keys move a loop end; the switch turns the loop off; and playing from a picked section moves the grid and a playhead.

**Guesses.** Bars are whole bars from 1 to 64. Dropped sections get as many bars as their pattern needs, and at least
one. With the loop off, the song starts again at the end, as round one's did. Dragging uses pointer events rather than
HTML drag-and-drop, so it works with touch too. A click on a palette chip adds the pattern at once, because one click
should be enough. The "Add" button, which adds the pattern you are editing, stays for the keyboard.

## 2.6 As data

**What changed.** Every edit is now a group of rows in an edit log. Each row records the table, the key of the table row
it touched, the row before and the row after (empty for an add or a removal), the edit's label and the time it was made
(an ISO timestamp). An edit is whatever one action changed: a click, a drag of the velocity lane, a turn of a dial, a
fader let go, a section dropped onto the timeline, a CSV loaded, "Back to the shipped rows". The page finds what changed
by comparing the tables before and after the action, key by key. So every way of editing is logged, including the ones
from round one, without each one having to report itself. The label is what the page said aloud for that edit ("Clap
step 6: on"), or a count of the rows it changed.

The song is the log folded together. The shipped rows are the first edits: one for the instruments, sound dials,
mixer, effects, patterns and song layout, then one per pattern per channel for the notes (25 in all, stamped
"shipped"). On load, Rowdy folds the shipped edits and then your saved edits, so the edits are what is saved in the
browser now, not the tables.

- **Undo and redo** walk the edit groups: ↶ and ↷ in the header, the same buttons in the panel, and Ctrl+Z,
  Ctrl+Shift+Z and Ctrl+Y. A new edit after an undo drops the undone ones. You can't undo past the shipped song. The
  history survives a reload.
- **Replay my session** starts from empty tables and folds the edits back in one at a time. It draws each step, so the
  instruments arrive, then the notes channel by channel, then each of your edits, at up to about seven seconds in all.
  You can stop it, and the song comes back as it was.
- **The edits panel** ("Edits: n of yours · m rows in all") shows the newest 160 rows: number, time, label, table, row
  key and what changed ("level 0.8 → 0.3"). Undone rows are struck through, and the latest is highlighted. "edits.csv"
  downloads every row with the before and after rows as JSON.
- **Export.** "CSV rows" downloads the whole song as one CSV file: a `table` column, then every table's columns, with
  each row filling its own table's columns. "Import CSV" reads that file back, checks it with the same rules as the
  build, and applies it as one edit (so it can be undone). "WAV" renders the whole song offline through the same voices,
  mixer, swing, humanize, chance and ratchets as live play, plus a 2.5 second tail, as 16-bit stereo at 44.1 kHz.
  "MIDI" writes a format-1 file at 96 ticks a quarter: a tempo track, then one track per channel that has notes. Drums
  go on channel 10 as General MIDI drum notes, and each melodic channel gets its own channel and a General MIDI program.
- To make the tables the same however they are reached, `notes.csv` is now saved in the page's own order (pattern,
  channel, step, pitch). The only change is that twelve chord notes swapped places.

**Tests.** Sixteen new checks: a click is one edit row with an ISO time, its label and the note row it added; a dial
turn and a fader move are one edit each; the panel shows the rows and "level 0.8 → 0.3"; Ctrl+Z undoes and the row shows
as undone; undoing everything returns exactly the earlier tables, and redo returns exactly the later ones; the shipped
song is the first edits; Replay starts near zero notes, passes through partial songs and ends on the same rows; the edit
history survives a reload; Export CSV downloads one file, and importing it after clearing two patterns gives back the
same song, row for row, as one undoable edit; a CSV that is not a whole song is refused; the WAV header, length and level
are right and the button downloads it; and a MIDI file parsed in Node has the tempo (600000 µs a quarter at 100 bpm), a
track per channel, and exactly as many note-ons as the song plays, with drums on channel 10.

**Guesses.** The WAV is normalised to a peak of -1 dBFS. Live play is kept as quiet as Studio's cues, so an export at
that level would be nearly inaudible. Both exports play the whole song from the top, ignoring the loop range and the
"Loop pattern" switch. They include the seeded chance and humanize, so they are one particular performance, the same
one the page plays. MIDI has no per-channel tone or drive, and drum pitch offsets are dropped, because a drum note's
number picks the drum. The General MIDI programs (synth bass, warm pad, square lead) are my choice. "Replay my session"
replays the shipped edits too, because the prompt says "from empty". The undone edits after the current one are dropped
by the next new edit, as in most editors, rather than kept as a branch.

## 2.7 Feel and reach

**What changed.**

- **Keyboard.** Space plays and stops from anywhere except a text or number box, a drop-down or a menu. The grid has
  one step in the tab order. The arrow keys move around it (left and right wrap along the row, up and down change
  channel), Home and End go to the ends of a row, and Enter toggles the step. The focus stays on the step after the
  grid redraws. The number keys 1 to 9 pick a channel: its lane opens, and if you were in the grid, the focus moves to
  that channel's row in the same column. Ctrl+Z and Ctrl+Shift+Z (from 2.6) undo and redo.
- **The row menu.** Right-click a step or a channel name, long-press one on a touch screen, or press Shift+F10 or the
  menu key on a focused step. The menu offers Copy, Paste, Fill every 2 steps, Fill every 4 steps, Shift left, Shift
  right, Randomize (seeded) and Clear, for that channel in the pattern you are editing. Fill starts from the step you
  clicked. Shifts wrap around. Pasting a drum row into a melodic channel gives it the channel's root note, and pasting
  out of range falls back to the root. Randomize draws from the song's seed and the edit count, so undoing it and
  randomizing again gives the same notes. Melodic channels get notes from a minor pentatonic scale around their root,
  and beats are favoured. The menu works with the arrow keys, Home, End, Enter, Space and Escape, and gives the focus
  back when it closes. Every menu action is one edit (2.6), so it can be undone.
- **Fewer clicks.** Press a step and drag along the row to paint every step you cross on (or off, if the first step was
  on). That counts as one edit. A plain click still toggles one step, and a tap does on a phone. A click on a palette
  pattern adds it to the song (2.5). The number keys pick a channel without the mouse.
- **Feel.** Steps lift on hover and press in when clicked, and every button presses in a pixel. The playhead pulses on
  each beat: the beat's ruler mark bounces and that column's lit steps glow. With less motion there is no pulse and no
  pop (the test counts both).
- **Tooltips.** Every dial, fader, lane bar, header slider and number box has a tooltip, and the test checks that none
  is missing.
- **Phone width.** At 390 px the page doesn't scroll sideways. The grid, the piano roll and the timeline scroll inside
  their panels. The selected channel's header and sound dials stay pinned on screen while the grid scrolls under them.
  The mixer strips go two to a row. Menu items are taller for fingers, and the menu always opens inside the screen.

**Tests.** Twenty-two new checks: Space on a focused step plays rather than toggling, and stops; arrows move the one
tabbable step; Enter toggles; 7 picks the bass and the focus follows; the menu has the eight actions; Fill 4, Fill 2
from step 2, Shift right and Shift left give the expected steps; Copy and Paste from the hat into the lead give A4s;
Randomize, undo, Randomize gives identical notes; Clear; Shift+F10, arrows and Escape (focus returns); a drag across four
steps sets four steps as one edit; a plain click still toggles; no dial is missing a tooltip; the playhead pulses during
play and not with less motion; and on a phone a long press opens the menu inside the screen, a tap on Fill works, and
the dials, palette and strips fit on screen.

**Guesses.** Space no longer presses the focused button. That is what the prompt asks, and it is how music tools
behave, but it departs from the usual web convention; Enter still presses every button. The randomize densities (about
30%, more on beats) and the scale are mine. "Nothing should take more clicks than in other step sequencers" can't be
proven by a test. I made the common actions one gesture each and checked that none needs a menu: toggle a step, paint a
row, pick a channel, open its dials, add a section, undo.

## 2.8 Balls in motion

**What changed.** While Rowdy plays, every channel that has notes in the pattern on screen gets a ball in its own colour,
and the balls flow through the beats over the grid. A ball sits on the note it last played, hops in an arc along its
row during the step before its next note, and lands as that note sounds. Each played note lands with a bubble (a ring
that grows and fades) and a spray of five small dots, sized by how hard the note was hit. A note skipped by its chance
gets the ball but no bubble, so you can see chance working. After the last note of the pattern, the ball hops round to
the first note for the next time through.

The balls are drawn on one canvas laid over the grid. They can't be clicked (`pointer-events: none`), they are hidden
from screen readers, and they disappear when playback stops. With reduced motion (the system setting or Studio's Less
motion) there are no travelling balls and no bubbles; the canvas is hidden and nothing is drawn.

**What it reuses.** The movement is FlowCore's (`semantic-layer/ux/flow/core.js`). The build copies it into the page
unchanged, the same way it copies feel.js, and a test checks the copy. The balls read the rows the way Studio's music
toy (`semantic-layer/ux/feel/toy.js`) reads its notes: FlowCore's "a member is at a node on a day" becomes "a channel is
at a step at step k". `FlowCore.visits` turns the pattern's notes into each channel's visits, and `FlowCore.whereAt`,
with one day of travel, says where each ball is at any moment. As in the toy, the page adds the hop from the last note
back round to the first, because a loop is the one link FlowCore can't know about. I didn't use the journeys DotFlow.
It draws its own canvas, controls and cards around many items moving between zones on a map, and here the balls had to
sit on the step grid.

**Tests.** Four new checks: the page carries FlowCore unchanged; for the groove's kick, the ball is on step 4 at step
4.0, half way from step 0 to step 4 at 3.5, still on step 0 at 2.5, on step 12 at 13, and half way round from 12 to 0
at 15.5; with full motion, five or more balls are drawn, bubbles land, the canvas changes between frames and never takes
the pointer; and with reduced motion no balls and no bubbles are drawn and the canvas is hidden.

**Guesses.** "Bubbles and dots" became the landing ring and spray, and "multicoloured balls" became one ball per
channel in the channel's colour. The balls follow the pattern on screen, which in song mode is the section playing.
Muted channels have no ball. Chords are one ball, because FlowCore folds notes at the same step into one visit.
`receipt/round2.png` is a screenshot of round two as built, taken mid-bar with the balls in flight.

## Overall: what I could not do

Nobody has listened to round two either. Every sound check is a measurement: offline renders compared by loudness and
peak, a WAV header and level, MIDI events counted. Whether the dials, drive, humanize or the mix sound good is untested.
I also didn't open the WAV or MIDI files in other software; the MIDI file was parsed by the test's own reader in Node.
feel.js's voices are one-shots with their own envelopes, so attack, release and gate can only shorten or shape a voice.
They can't make it sustain longer than the voice does. Rowdy still isn't listed in `modules/README.md` or `STATUS.md`,
because I was told to work only in `modules/rowdy/`. `node modules/rowdy/test_page.js` now runs 162 checks, and all of
them pass.
