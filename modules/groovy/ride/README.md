# Groovy, the whole DAW (a Brain Carnival ride)

A person asks for a music studio that does everything Logic Pro and FL Studio do, built only from rows. The six
archetypes take turns at it: Ember frames, Skye and Bramble widen, Wick, Rivet and Patch narrow, and Bramble comes back
last. Every step they took is a row in [rows/steps.csv](rows/steps.csv). The steps people usually zoom in on also carry a
plain sentence and a picture or a clip with sound. Open [groovy-daw.html](groovy-daw.html) and press ▶ on the
walkthrough bar to watch the DAW play its own tour.

**The studio to open now is [Groovy, best of both](../best-of-both/README.md)** (step h-04). It takes Antigravity's
blind build as the base, credited, and adds this ride's song, sampler, sidechain, MIDI, walkthrough and makers. It also
adds takes with comping, marquee moves, bend and mod lanes, and meter changes, which neither build had. It builds 47 of
the 48 low-bar features (this ride: 43). This folder keeps the ride itself: the steps, the human side, the rejects and
the makers research.

## The ride in four stops

**1. A DAW made of rows.** The song, the tracks and all 45 kinds of control (seven families, one renderer per family)
are CSV. The engine is Web Audio.

![End of round 1](pictures/s1-06.png)

**2. The auditors.** Wick recounted the scorecard: 35% of the features both apps have were built, not the 64% we
had claimed, because many controls looked right but did nothing. Rivet broke it 35 ways. Round 2 fixed every high and
medium break, and the new count is 85 of 100. That is our own count, and it is waiting for a second audit.

![Scorecard](pictures/score.png)

[End of round 2, 8 seconds with sound](pictures/s2-06.mp4) ·
[The walkthrough, 50 seconds with sound](pictures/walkthrough.mp4) (an export of [rows/daw/playback.csv](rows/daw/playback.csv))

**3. Borrow from toys, games and apps.** 16 ideas, each a row in [rows/stage2/ideas.csv](rows/stage2/ideas.csv) with a
verdict and a reason. Six were kept: a sketch pad, a note highway, a visualiser stage, a session card counted from your
edits, a second look, and the walkthrough itself. Two were held and eight rejected. The
[rejects gallery](rejects/index.html) shows each one as it would have looked; two of them have sound, so you can hear
why.

![Ideas we turned down](pictures/s3-rejects.gif)

**4. Music from people who welcome AI.** A licence is permission, not a welcome. Each maker's own words go in a
consent receipt (rows/stage3): the quote, the link, when they said it and when we checked. A presence check confirms
they are real and still posting. Kevin MacLeod and Holly Herndon are kept, Grimes and Imogen Heap are held, and five CC
artists stay licence-only. The Credits tab shows them all, with space for their logos and with pop-up facts.

![Credits](pictures/s4-credits.png)

## Files

| What | Where |
|---|---|
| Control kinds | [rows/widgets.csv](rows/widgets.csv) |
| The song, mixer, instruments, panel, looks, walkthrough | [rows/daw/](rows/daw/) |
| Logic Pro and FL Studio scorecard | [rows/features.csv](rows/features.csv), audits in [rows/chain/](rows/chain/) |
| Every step, with its human side | [rows/steps.csv](rows/steps.csv) |
| Which asks happen by themselves and which are standing rules | [rows/asks.csv](rows/asks.csv) |
| Blind brief for other model families | [blind/brief.csv](blind/brief.csv) |
| Engine and renderers | daw.js, stage2.js, playback.js, daw.css, daw.html |

`python3 build.py` writes groovy-daw.html (`--upto s1-04` gives the ride as it stood at that step; `--check` only
checks the rows). Pictures come from tools/: charts.py, shoot.js, clip.js and clip.sh, demo.js, walkthrough.js,
rejects.py and reject_audio.js. Run the tests with `python3 -m unittest modules/groovy/ride/test_ride.py` and
`node modules/groovy/ride/test_ride.js`.

Still open: the round-2 audit, microphone and MIDI hardware, audio clips on the timeline, and the makers' logos and
audio (their hosts are outside this sandbox's network).
