# Round one: what was built

> **Name:** this toy was called Rowdy until 2026-12-07, when it was renamed Groovy (and `modules/rowdy` became `modules/groovy`). This receipt is kept exactly as written, so it still uses the old name and paths.

## What I built

Rowdy is one page, `modules/rowdy/rowdy.html`. `python3 modules/rowdy/build.py` writes it from seven CSV tables in `modules/rowdy/rows/`. It opens from disk and fetches nothing.

The tables are `sounds.csv` (18 instruments), `channels.csv` (9 channels: kick, snare, clap, hat, open hat, shaker, bass, chords and lead), `mixer.csv` (one strip per channel), `effects.csv` (tempo, swing, the echo, the room and the master), `patterns.csv` (4 patterns), `notes.csv` (138 notes, one row per note, so a chord is three rows) and `song.csv` (6 sections, each with an order, a pattern, a repeat count and a label).

The page is drawn from those rows, and every edit writes them. The grid shows the lit steps exactly where `notes.csv` has rows. A click adds or removes a note row. Dragging the velocity lane writes a velocity, and so does pressing an arrow key on a bar. The piano roll writes pitches: the bass and the lead take one note per step, and the chords channel takes several. Each channel's sound menu writes its row in `channels.csv`. The mixer dials write `mixer.csv`, and the tempo, swing, echo, room and master controls write `effects.csv`. You can add, duplicate, rename, resize (8 to 32 steps), clear and delete patterns. Song sections can be added, repointed, repeated, moved and removed.

A "rows" panel shows each table, downloads it as CSV and loads an edited CSV back. Loading checks the file first: one with a missing column, a missing pattern, a step out of range and so on is refused, and nothing changes. Edits are saved in the browser, and "Back to the shipped rows" restores the tables as they shipped. The page writes `notes.csv` back byte for byte as it shipped.

Every sound comes from `semantic-layer/ux/feel/feel.js`. The build copies feel.js's voice section into the page verbatim (from `noiseOf` to the end of `VOICES`) and wraps it so Rowdy can send each voice into its own mixer. It also uses feel.js's own transpose, gain, decay and wave settings for each sound row. feel.js itself is embedded unchanged, so the page keeps Studio's Sound button, its Feel menu with all fifteen themes, captions, announcements and Less motion. The build stops if the voice section can't be found or if a sound names a voice feel.js doesn't have.

The mixer is built from Web Audio nodes. Each channel has a low-pass tone filter, a level, a pan, mute and solo, and sends to a tempo-synced echo and to a room reverb. The room's impulse is seeded noise, synthesised in the page. The master has a soft low-pass, like Studio's, then a level and a gentle limiter, and each strip has a meter. Solo wins over mute, and several solos add up.

Swing runs from 50% (straight) to 75% and delays every second sixteenth. Notes are scheduled ahead on the audio clock. Play either loops the pattern you are editing or plays the song. In song mode the grid follows the playing section, and clicking a section plays from there. Space starts and stops.

Sound is off until the person presses Studio's Sound button or "Turn sound on". While it is off, the beat still runs silently, the page says so, and no AudioContext is created. The choice is remembered under feel.js's own key (`derpy-sound`), so it is the same switch Studio uses.

Reduced motion (the system setting, or Less motion in the Feel menu) turns off every pop and transition, and the meters then show numbers instead of moving bars. The layout fits a phone: there, the grid scrolls inside its own panel.

`node modules/rowdy/test_page.js` runs 73 checks, and all of them pass. It builds the page and checks that eight kinds of bad rows stop the build. In the browser it tests all of the above, including a bar of the groove rendered offline through the voices and mixer (audible and never clipping), and Studio's contrast audit (`FEEL.audit`) in all fifteen themes. To check that the tests can catch real faults, I broke the solo rule, the swing formula and the reduced-motion guard one at a time. The tests caught each one; I did not keep this as a script.

## What I could not do or left out

Nobody has listened to it. I checked the sound only by measurement: offline peak and loudness. Whether the mix is pleasant is untested.

Each voice has the fixed length that feel.js gives it, so there is no per-note gate, and a held chord can't be longer than the voice's decay. There are no per-channel tune, attack or release dials, no per-step pitch, chance or ratchet, and no humanize. There is no undo or redo or edit history, no WAV or MIDI export, and the song is a row of blocks rather than a draggable timeline. These are the round-two prompts, and I did not start them.

The keyboard covers Space, Tab to every control, and arrow keys on velocity bars. Arrow-key movement around the grid and number keys for channels are not built, and there is no right-click menu.

I did not add the travelling multicoloured balls. The owner's note about them reached me as background, and it is the round-two prompt 2.8, not this round's.

Rowdy is not listed in `modules/README.md` or `STATUS.md`, because I was told to work only in `modules/rowdy/`. I added a `module.csv` like the other modules have.

## What I guessed

- **Whose voices.** "Reusing the voices" meant copying feel.js's voice code into the page at build time, not calling `FEEL.note`. `FEEL.note` sends straight to Studio's master and can't go through a mixer. feel.js itself is unchanged.
- **Pitch.** Voices that take a frequency (pluck, chime and the drums) get the note's pitch directly. The others (ping, bell, mallet note, boop, blip, squelch, la) are transposed from the pitch their recipe plays. I read those base pitches from feel.js by hand, so they are written into rowdy.js and would need updating if feel.js changed them.
- **Loudness.** The master is scaled by feel.js's volume (12% at first, times 2.2, as Studio does), so Rowdy is as quiet as Studio's cues.
- **The low-pass.** The master tone starts at about 2 kHz, close to Studio's 1.9 kHz mute, and it is a dial.
- **The sound switch.** Rowdy shares the sound-on choice with Studio rather than keeping its own.
- **Colours and the demo.** I chose the channel and pattern colours myself and checked them for white text on the coloured steps. The demo song (A minor, 100 bpm, intro, groove, lift and break) is my own.
- **Edits apply on the fly.** Edits made while playing take effect from the next step, and changing a pattern's length drops the notes past the new end and says how many.
- **Deleting a pattern** also deletes its song sections. If that would leave the song empty, Rowdy adds one section of the first pattern that remains.
- **Originality.** I named no other product. The layout is Studio's: panels stacked on Studio's off-white, under its dark header. There are no samples: every sound is synthesised.
