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
