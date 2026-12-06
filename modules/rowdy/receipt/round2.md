# Round two: what each prompt changed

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
