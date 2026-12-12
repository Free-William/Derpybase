# Sheet music and MIDI into Groovy: the hard-file run

Will asked for two things. Groovy should read sheet music (MusicXML) and the MIDI files that beat makers export. It
should also be tried on tough files, so we find any feature it is missing. This page records what we ran, what came
through, what is held, and which gaps we closed.

## What was run

- **13 hard MIDI files, made here.** They are in [`midi/`](midi/), written by [`make_midi.py`](make_midi.py), and
  each one stresses a single thing:
  - type 0 with running status, and note-on at velocity 0 used as note-off;
  - tempo changes and meter changes (4/4 to 3/4 to 7/8);
  - pitch bend, mod wheel, volume, pan and sustain;
  - triplets and 32nds;
  - the whole General MIDI drum kit;
  - three amounts of swing;
  - 16 channels on 10 tracks;
  - a 200-bar song;
  - overlapping, zero-length and out-of-range notes;
  - sysex and meta events;
  - two files that must be refused: a type 2 file, and one timed in SMPTE frames.
- **The W3C MusicXML repository's example scores and test files.** That is 21 files from `docs/src/data/examples`
  and `tests/files` in `github.com/w3c/musicxml` at commit `1b5b3c8`. They include the spec's tutorial pieces (a
  Chopin prelude, Fauré's *Après un rêve*, percussion, tablature and chord symbols) and its repeats-and-jumps test.
  The files were read where they sit and not copied here: they are the Community Group's, and this page only
  reports what our importer did with them.
- **Our own score.** [`../scores/ode-to-joy.musicxml`](../scores/ode-to-joy.musicxml) is Beethoven's theme, which is
  in the public domain, encoded here from the tune rather than taken from any edition. It is also run as a
  compressed `.mxl`.
- **Round trips of Groovy's shipped song (plus tuplets and tempo changes):**
  - MIDI out and back in: every note comes back on the same bar, channel, step and pitch, with its ratchet, pattern `div`, and per-section `bpm`.
  - MusicXML out and back in: every note comes back on the same bar, channel, step and pitch, with its `div` and per-section `bpm`.
  - A swung, humanized MIDI export comes back with its swing dial set and its notes on the grid.

Run it yourself with `node modules/groovy/corpus/run_corpus.js <files or folders>`. It prints, for each file, what
was made and what was held. For MusicXML it also lists every element the importer neither reads nor knows to be
layout only. The 64 checks in `test_scores.js` pin the behaviour described below.

## Result

| | Files | Imported | Refused, in words |
|---|---|---|---|
| Hard MIDI files (ours) | 13 | 11 | 2, both on purpose (type 2, SMPTE) |
| W3C MusicXML examples and tests | 21 | 17 | 4: files that hold only rests (the repeats-and-jumps test, a coda layout example and a rest-position example) |
| Our score (.musicxml and .mxl) | 2 | 2 | 0 |

**Nothing is rounded silently.** A note that doesn't fit is held, which means it is left out and named on the
receipt with its bar, its part and the reason. The page shows that receipt after every import, and one Undo takes
the whole import back.

## Gaps found and closed in this pass

| Found by | Gap | Now |
|---|---|---|
| General MIDI kit | Only 6 drums: toms, crash, ride, cowbell, conga and tambourine were held | 8 new sound rows (`rows/sounds.csv`), built from the same Studio voices; each becomes a channel of its own. Only rare percussion is still held (wood block, for example) |
| repeats-jumps test | D.C., D.S., Fine, segno and coda were not followed | Followed into the song order, along with repeats played *n* times and endings like "1, 3, 5". After a jump, repeats play once and the last ending is taken |
| meter-changes.mid | Bars all used the first time signature | Each bar takes its own meter. A meter with no pattern size of its own (7/8 is 14 steps) is padded to the next size, and the receipt says so |
| swing-amounts.mid, our own export | Swung notes were held as off-grid | A steady lateness on the off sixteenths becomes the swing dial, and the notes sit on the grid. Triplets are told apart from swing. Small human wobble is moved onto the grid and counted |
| triplets-and-32nds.mid | Even 32nd repeats were held | They become one note with a ratchet, which is how Groovy's own export writes ratchets |
| tutorial-tablature (guitar) | Transposing parts played at written pitch | They play at concert pitch: `transpose` is applied, and the receipt says so |
| tutorial-chord-symbols | Chord symbols were ignored | They become a chords channel (21 chord kinds, plus slash bass notes), each held until the next symbol |
| Spec articulations | Staccato and tremolo were ignored | Staccato halves the gate and staccatissimo quarters it. A single-note tremolo becomes repeated sixteenths, or ratchets when faster |
| Ode to Joy | Gates stopped at 4 steps, so half and whole notes were cut short | Gates go up to one full bar of the pattern (at least 16 steps, up to 48 on a 12/beat bar). The gate lane scales to match |
| voice-direction example | Two `backup`s in a row went before the bar's start and broke a row rule | A backup stops at the start of the bar |
| sysex-and-meta.mid | Sysex events threw off the reading, so the file seemed empty | Fixed. It was a real bug in reading the event's length |
| triplets-and-32nds.mid, *Après un rêve*, beams-ties | Triplets, tuplets and non-repeat 32nd runs were held on a fixed sixteenth grid | `patterns.csv` now carries `div` (steps per beat: 3, 4, 5, 6, 8 or 12; default 4) and patterns run up to 48 steps. Each measure picks the coarsest grid that fits its notes (straight sixteenths first), beat markers follow `div`, and both MIDI and MusicXML round-trip tuplets. Ratios outside `{3,4,5,6,8,12}` (such as 7-tuplets) are still held and named |
| tempo-changes.mid, multi-tempo scores | A song had one tempo row; later tempo changes were held | `song.csv` now carries an optional per-section `bpm` column (40–240 bpm; empty inherits `transport.bpm`). Tempo changes start a new section, play in the clock/WAV/MIDI/MusicXML exports, and write `song\|bpm` automation rows in Groovy Studio. Mid-bar tempo changes move to the next bar and are named on the receipt |

## Gaps still open (held and named, never guessed)

These features don't fit Groovy's rows yet. Each would need a change to what a row can hold, so each one is a design
choice rather than a quick fix.

1. **Pitch bend and controller automation:** volume, pan, mod wheel and sustain. These would be automation rows: a
   value over time per channel. That is the next table the mixer would grow.
2. **Swing that changes from bar to bar** (outside exact triplet/dotted grids). One swing dial covers the song; a
   per-pattern swing would carry arbitrary bar-by-bar swing percentages.
3. **Lyrics, slurs, fermatas, ornaments (trills, turns), arpeggios, glides, crescendo wedges and pedal marks** are
   counted on the receipt but not played. Of these, wedges (a velocity ramp) and fermatas (holding a note) would be
   the cheapest to add.
4. **Grace notes,** which have no time of their own on a step grid.
5. **Two voices in one part striking one pitch class on one step.** On a melodic channel only one note sounds per
   step, so the second is held. Chords channels already take several.
6. **Natural and artificial harmonics** (`harmonic`), chord-symbol alterations (`degree`, such as "add 9" or a flat
   five) and `other-dynamics` are read as plain notes, plain chords and the previous dynamic.
7. **Part grouping** (a piano's two staves): the staves come in as one channel, with chords where they meet.
   (Rare subdivisions outside `div` ∈ `{3, 4, 5, 6, 8, 12}` — such as 7-tuplets or incommensurate 5:4 + 3:2 in one
   bar — and continuous *ritardando* ramps within a bar are still held and named.)

Things we chose not to cover:
- **Proprietary project files** such as other apps' `.flp`, `.als` or `.logicx`. They are closed formats. Standard
  MIDI and MusicXML are what those apps export for sharing, and Groovy reads both.
- **Notation-only elements:** fingering, tablature frets and strings, beams, stems, layout and fonts. They say how
  the page looks, not what plays.
