# The prompts, exactly as sent

> **Name:** this toy was called Rowdy until 2026-12-07, when it was renamed Groovy (and `modules/rowdy` became `modules/groovy`). This receipt is kept exactly as written, so it still uses the old name and paths.

Rowdy was built in two rounds by fresh Claude Code agents that had the repository and nothing else from the
thread that asked for it. Round one got ONE prompt. Round two got a set of eight, applied in order, one commit
each. Every agent also got the same short harness note (below), which says where to work and how to record what it
did; it adds no features. What each prompt produced is in `round1.md` and `round2.md`.

## Harness note (sent with every round)

> You are building in the DERPYBase repository at /home/user/derpybase, branch music-rows. Work only in
> modules/rowdy/ (you may read anything in the repo). The page must be one self-contained HTML file that opens from
> disk, built by `python3 modules/rowdy/build.py` into modules/rowdy/rowdy.html. Write a Playwright test
> (`node modules/rowdy/test_page.js`, playwright is installed globally under /opt/node22/lib) and make it pass.
> Commit your work on music-rows (do not push). When you finish, write what you built, what you could not do, and
> anything you guessed into modules/rowdy/receipt/roundN.md (N is your round), in plain sentences.

Round two's harness note added one line: *"Apply the prompts below in order, one at a time; commit after each one
(subject "Rowdy 2.N: ..."), and give each prompt its own section in round2.md saying what it changed."*

## Round one: one prompt

> Make a beat-making toy for DERPYBase in the spirit of the classic electronic step-sequencer apps, with everything
> people expect from them: a step sequencer, several patterns, channels with their own instruments (drums, bass,
> chords and a lead at least), tempo and swing, velocity per step, a mixer with effects, and a song arrangement that
> chains patterns. Make it out of data: the sounds, the channels, the patterns, every note and every song section
> are rows (CSV files) and the page is drawn from those rows, so editing the toy edits rows. Build it with our own
> UX pieces rather than starting from scratch: synthesize every sound in the browser by reusing the voices in
> semantic-layer/ux/feel/feel.js, and match Studio's look and game feel (semantic-layer/ux/feel/README.md says what
> that means). It must be an original design: no other product's name, layout, colours or samples. Keep sound off
> until the person turns it on, remember that choice, and respect reduced motion. Call it Rowdy.

## Round two: the dials and how things work

> **2.1 Sound dials.** Give every channel its own dials: tune, decay, tone (a filter with cutoff and resonance) and
> drive, plus attack and release for the melodic ones. A channel's settings are a row; turning a dial writes a new
> row rather than changing an old one.

> **2.2 Step dials.** Besides velocity, every step gets pitch (semitones), gate length, chance (the probability it
> plays) and ratchet (1 to 4 repeats inside the step). Show one dial at a time as a lane under the grid that you
> draw on by dragging, like a bar chart.

> **2.3 Groove.** Swing delays every second sixteenth note, from 50% (straight) to 75%; each channel can opt out.
> Add humanize, a small timing and velocity wobble, seeded so the same song always plays the same way. Chance and
> humanize use that seed too.

> **2.4 Mixer.** Each channel feeds a mixer strip with level, pan, mute, solo and two sends: an echo synced to the
> tempo and a room reverb. Solo wins over mute, and several solos add up. A master strip with a gentle limiter.
> Meters move with the music; with reduced motion they show numbers instead of bouncing.

> **2.5 Song.** The arrangement is rows of (order, pattern, bars). Show it as a timeline you can drag patterns onto,
> reorder and stretch, with a loop range. A switch chooses between looping the current pattern and playing the song.

> **2.6 As data.** Every edit is a new row with the time it was made, so undo and redo walk those rows and a
> "replay my session" button rebuilds the song from empty, edit by edit. Show the rows in a panel. Export the song
> as CSV rows, as a WAV file rendered offline, and as a MIDI file; import the CSV back and get the same song.

> **2.7 Feel and reach.** Keyboard: space plays and stops, arrows move around the grid, Enter toggles a step, number
> keys pick a channel. Right-click on a step or a channel: copy, paste, fill every 2 or 4 steps, shift left or
> right, randomize (seeded), clear. Hover and press feedback, a playhead that pulses on the beat, tooltips on every
> dial. Nothing should take more clicks than in other step sequencers. It must work at phone width.

> **2.8 Balls in motion** (Will's own words, sent as written). Oh, and use the bubbles and dots to show it in motion
> somehow. They don't have to be part of the UX but when you play having multicolored balls flowing through the beats
> would be neat. *(Harness addition: reuse the flow-dot pieces Studio already has, semantic-layer/ux/feel/toy.js and
> FlowCore, or the journeys DotFlow, where they fit; with reduced motion, no travelling balls.)*
