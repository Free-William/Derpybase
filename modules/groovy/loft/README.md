# Groovy: a music studio made of rows

Groovy is a full music studio made of rows. It began as a beat toy whose song is rows, and the studio is that idea taken as far as it would go in one pass: an
arrangement of clips on tracks, a mixer with group and send buses, a browser, and a sampler instrument with a
waveform, envelopes, a filter, an LFO, effects and a keyboard. All of it is data. The song, the mixer's wiring, the
instrument's samples, every dial on every panel, the panels themselves, the rules the rows are held to, and the list
of what this build found missing in DERPYBase are 21 tables of CSV. The code is what rows can't be: a store, a rule
interpreter, a sound engine and the drawing.

It was also built as a stress test. A music studio asks things of a UX and chart layer that dashboards never do, so
every place the studio could have used a DERPYBase piece it tried to, and wrote down each "no" as a row.

![The studio plays the end of the break into the drop. The routing picture shows light travelling along each route, the sampler's keys and the mixer's meters follow, then a pan dial and a filter dial are turned, and the song charts, the rows and the findings are opened](../../../docs/images/groovy-loft.gif)

![It starts as a plain studio with nothing about music in it. A kit of rows lands and the music panels appear. Eight prompts are typed one at a time and each lands as rows in one edit. Then a fader, a dial, a clip and a route are worked by hand, each shown as the row it changes, and the drop plays.](../../../docs/images/groovy-loft-built-by-prompts.gif)

The second clip is the same studio [built again by prompts](#built-again-by-prompts) that only write rows.

**Open it:** `loft.html` is one self-contained file that opens from disk. Sound stays off until you turn it on.
**Build it:** `python3 modules/groovy/loft/build.py` checks the rows against `rows/rules.csv` and stops at the first
build with a bad row, naming each one. Then it writes `loft.html`.
**Test it:** `node modules/groovy/loft/test_loft.js` runs 75 whole-page checks, then each view's own file: 479 in all. `node modules/groovy/loft/test_studio.js` checks Groovy inside Studio's page (14, after `build.py --studio`).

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

## One kind of object (2026-12-16)

The studio's twenty tables are now one file, `rows/objects.csv`, in the same shape as the Studio suite's objects:
entity, attr, value, origin. A clip is `clip:c01` with rows saying it is `in` track `track:kick` and `plays` pattern
`pattern:intro`; a note sits `in` its pattern and is played `on_channel` a channel. Every relationship names its
backward reading as a row too (a pattern `contains` notes and has `clips`; a strip has `routes_out` and `routes_in`), so
you can walk the song from any end. Kinds, the dictionary (what every attribute means) and a spin-off per table are
objects in the same file. The toy's own tables (`../rows`) are taken in through intake recipes at every build.

The build sends every object through the suite's gate and then the kernel (`kernel/derpybase_mini.py`): all 7,453 rows
admitted, none held, read back equal, or nothing is written. Each table the studio's code reads is drawn back from the
objects by its spin-off, identical to the old CSV. `python3 build.py --table clips` prints one as CSV, and a table CSV
dropped beside `objects.csv` replaces that table (that is how the tests feed the build a bad row).

The **Objects** panel opens the suite's own objects view, unchanged: every object with its little graph, its
connections by name both ways, and a trail back. It reads the song as it stands, so a row you changed shows as
proposed: it has not been through the gate. The conversion is kept in `team/proposals/groovy-objects/convert.py`.

## What is rows and what is code

| | |
|---|---|
| Rows the studio adds | 598 lines of CSV in 19 files (`rows/`), on top of Groovy's own sounds, tones, channels, patterns and notes |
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
| `findings` | one thing this build asked of DERPYBase, what it got, and what the studio does instead |

Three things show the mantra (data first, code last, never code alone) paying off:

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

## Built again by prompts

The studio's code and its first song were made as described above. A second run asked the other question: given this
studio, can a song and its whole setup be built by prompts that only ever write rows?

The words went down first: [`receipt/prompts.md`](receipt/prompts.md) holds eight prompts and the rules of the run,
committed before any was run. The start was an empty studio ([`receipt/empty/`](receipt/empty)): Groovy's sounds,
channels, patterns and notes, the studio's rules, dials, effect kinds and panels, one master strip, and nothing else.
Each prompt went to a fresh agent that could read only a one-page note on the tables
([`receipt/HARNESS.md`](receipt/HARNESS.md)) and the studio as the prompts before it had left it. It answered with a
list of rows to add, change or remove, and [`receipt/apply.js`](receipt/apply.js) put that list through
`LOFT.propose` on the real page: one edit, held to `rules.csv` and the cross-row rules, or refused in the page's own
words with nothing changed. Nothing was edited by hand afterwards.

| # | Prompt | Model | Rows that landed | Tries |
|---|---|---|---|---|
| 1 | A mixer | Opus | 13 strips, 24 routes, 3 inserts, 8 params | 1 |
| 2 | An arrangement | Sonnet | 9 tracks, 35 clips | 1 |
| 3 | A keyboard instrument | Opus | a channel, track, strip, 3 routes, an instrument, 2 samples, 8 partials, 2 zones, 31 params | 1 |
| 4 | A part for the keys | Sonnet | 24 notes, 3 clips | 1 |
| 5 | A pad | Opus | a channel, track, strip, 2 routes, an instrument, 2 samples, 9 partials, 2 zones, 31 params, 18 notes, 4 clips | 1 |
| 6 | A drop | Sonnet | a pattern, 70 notes, 11 clips added and 7 removed | 1 |
| 7 | Effects | Haiku | 4 inserts, 11 params | 1 |
| 8 | Movement | Opus | 12 automation points, 3 song settings | 1 |

All eight were accepted on the first try: 360 rows, no refusals, and a 32-bar song of 1,521 notes that renders to
sound. The gate did less work than expected, so read that result with two things beside it. The note on the tables
is specific (it says which dials an effect or an instrument needs), and before the run seven rules were added so that
a half-made instrument, a colour that is not a colour or automation on a dial that does not exist would be refused
instead of landing silently. The gate's own known-bad cases are in `views/test_prompts.js`.

What came back, kept as it came:

- Prompt 2 could not put "everything in" for the second groove: Groovy's groove pattern has no open hat or lead, and
  the prompt did not ask for notes. Prompt 6's drop pattern filled that section later.
- Prompt 4 wrote the keys an arpeggio for the break pattern that no clip plays.
- Prompt 6 was told "every track", so the open hat and shaker have drop clips with no notes in them.
- Prompt 8 read "the opening" as bars 1 to 16 for the bass filter and bars 1 to 4 for the pad.
- One person has listened to the built song (Will, 7 December 2026: "it is fun"). No one has checked it by ear against the prompts line by line.

## Built by talking

The first script reads like a specification. A person does not talk like that, so there is a second one,
[`receipt/talk/prompts.md`](receipt/talk/prompts.md): seventeen asks from someone who is not sure what a studio
needs. They start with "Can you make me a digital audio workstation in here? Nothing fancy to start", look at what
came back, ask for more, and correct it. The rules of the run are the same (a fresh agent per ask, rows only, the
page's gate, nothing fixed by hand), with one difference at the start: the kit brings the sounds, rules and dials and
**no music panel**. A panel is a row, so the arrangement, the mixer and the rest exist only once somebody asks.

| # | Ask | Rows that landed |
|---|---|---|
| 1 | A workstation | the Arrange panel, 9 tracks, 9 strips, 9 routes |
| 2 | Where do I mix | the Mixer panel |
| 3 | The drums as one thing | a Drums group and a Room send with a reverb, 17 routes, 6 tracks moved |
| 4 | Make it a song | 24 clips, the song set to 26 bars |
| 5 | Too much too soon | 4 clips removed or moved |
| 6 | An electric piano | a channel, track, strip, instrument, sample, 6 partials, a zone, 31 params, the Instrument panel |
| 7 | Softer, and give it a part | 5 dials, 36 notes, 4 clips |
| 8 | Something soft underneath | a glass pad channel, a pattern, 2 clips |
| 9 | A big moment | a pattern, 70 notes, 20 clips |
| 10 | Build up to it | 2 automation points on the bass |
| 11 | Grittier and wider | a drive on the drums, a chorus on the piano |
| 12 | Where does the sound go | the Routing and Song charts panels |
| 13 | Not that one | the Routing panel taken away again |
| 14 | Faster | the tempo, 100 to 120 |
| 15 | An ending | 2 automation points: the master fades over the last two bars |
| 16 | What have I got | the Browser panel |
| 17 | Bubbles | the Balls panel |

All seventeen were accepted on the first try: 296 rows, no refusals, a 26-bar song of 996 notes. The models were
Sonnet, Haiku and Opus in turn. What came back, kept as it came:

- Ask 5 ("can the start be emptier?") emptied the first two bars completely. The song starts with silence.
- Five answers put their panel in the main area, because the note on the tables allows it and says nothing about
  room. The page keeps the first there and tabs the others below.
- Ask 15 faded the master out over the big moment that ask 9 built, so the ending is quieter than the person
  probably wanted. Nobody corrected it.
- Ask 16 also asked to open a piece of music from a file. The agent said rows could not do that and added only the
  Browser. The Browser's code already has "Open a score", so the person got it anyway, by luck.
- Four of the asks (13 to 16) were written after the run began; `prompts.md` says which and why. The bubbles ask was
  run three times, each on a fresh agent, because asks were added before it. Its three answers named the panel
  Bubbles, Bubbles and Balls.
- The agents were started fresh for each ask, but they ran inside one working session, and the last agent's report
  mentioned something it was not told in its brief. It said it did not act on it, and its rows show nothing beyond
  the ask. "Saw only the note and the rows" is what each agent was told, not something that was enforced.
- The team read the draft while it ran. Their bigger ideas (answers that miss on purpose, hearing one sound alone,
  splitting the two-part asks) need the early asks run again and are kept for a third script.

## More songs

A song is rows, so another kind of music is another set of rows. The Browser lists seven: the first song, **House**,
**Techno** and **Dense**, and three written by other people (below). Picking one swaps the song's rows in as one edit, held to the rules like any other, and
Undo brings the last one back. The panels and the kit stay as they are, so a song opens on the studio the talk run
built as well.

Each of the three was asked for in a short script ([`receipt/songs/`](receipt/songs)), written down first and
answered by fresh agents through the same gate, starting from the first run's empty studio:

| Song | What was asked for | What came back |
|---|---|---|
| House | set up, the loops, lay it out, make it move, then three asks about loudness | 124 bpm, 60 bars, 1,920 notes: four on the floor, off-beat bass, Am7 to Dm9 stabs, a breakdown, a lead on the return |
| Techno | set up, the loops, lay it out, make it move, then one ask about loudness | 134 bpm, 64 bars, 2,610 notes: loops of 12, 16, 24 and 32 steps that line up again only every six bars, parts entering one at a time, a break without the kick |
| Dense | set up, the parts, lay it out, finish the mix | 150 bpm, 76 bars, 6,236 notes: eleven voices, two new sampler instruments (a pluck and a bell), sixteen loops, voices entering like a round |

Sixteen asks were accepted, fifteen on the first try (the house set-up put three tracks in a group that did not exist
and was refused once). What came back, kept as it came:

- **Nobody has heard these.** Every check is the rules, a note count and an offline render's level.
- The finished house and techno songs measured far quieter than the first song (rms 0.02 and 0.045 against 0.13).
  Asked to fix it, one agent raised every fader to its cap and gained 2 dB; the other pushed the master's three tone
  bands up 6 dB each as a volume knob. The studio had no make-up gain anywhere. That was the studio's gap, so the
  song volume dial now goes to 4 instead of 1, a render follows that dial, and the output ends in a soft ceiling
  that leaves anything under 0.8 alone. Asked again, the house agent turned the dial all the way up and the song sat
  on the ceiling; asked once more it settled at 2. The three songs now read rms 0.06 to 0.12 in their full
  sections with peaks at or under 0.82.
- The techno "synth that opens and closes" was read as the bass, which got a filter and a sweep. The riff got none.
- The house build opens the chords with the strip's high band, because a sound's filter is not a dial automation can
  reach.
- The house and techno runs kept the first song's four loops and wrote over or beside them, so a few old loops sit
  unused in the Browser.
- The dense piece has no real ending: it stops after bar 76 and the bell rings on.


## Songs by other people

Three songs here were written by somebody else, who shared them for anyone to build on. They come from the demo
songs that ship with [LMMS](https://lmms.io), the open-source music studio, where each is the author's own project
file with every note in it.

| Song | By | Licence | In Groovy |
|---|---|---|---|
| Buzzer Beater | Jousboxx | [CC BY-SA 4.0](https://github.com/LMMS/lmms/pull/3482#issuecomment-293609866) | 128 bpm, 114 bars, 25 voices |
| Mauiwowi | Alf42red (Armin Heller) | [CC BY-SA 3.0 Germany](https://lmms.io/lsp/?action=show&file=819) | 102 bpm with swing, 40 bars, 14 voices |
| Tectonic | Farbro (Mats Jonsson) | [CC BY](https://github.com/LMMS/lmms/blob/master/data/projects/demos/LICENSES.TXT) | 140 bpm, 136 bars, 16 voices |

The rows for these three songs (`songs/buzzer`, `songs/mauiwowi`, `songs/tectonic`) are adaptations of those works
and carry their licences, not this repository's.

**The credit is part of the studio.** The moment one of these becomes the song, a card opens with the artist's name
and picture, a link to the original, the licence, and what Groovy changed. "Who made this?" in the Browser opens it
again. The artist's picture and name sit in the header of every chart. While the song plays, facts about the artist
and what listeners said about the song pop up over the chart, silently, and go away by themselves. Credits, facts
and quotes are rows ([`songs/credits.csv`](songs/credits.csv), [`songs/facts.csv`](songs/facts.csv),
[`songs/quotes.csv`](songs/quotes.csv)); every fact and quote carries the link it came from, quotes are word for
word, and the people quoted are not named.

**What is theirs and what is not.** [`songs/from_lmms.py`](songs/from_lmms.py) reads a project file and writes
Groovy rows; the project file itself is never copied here. The notes are the author's. The sounds are not: each
track plays one of Groovy's own sounds of its kind, so this is a rendition, and the card links to the original for
how it is meant to sound. Each song's `held.csv` counts what could not be kept: notes moved to the sixteenth grid,
parts doubled in the file and kept once, one-pitch sweeps, automation and effects. Nobody has listened to these
renditions yet; they were checked against the authors' recordings by measurement, which is how an octave error in the
first import was found and fixed. None of the three artists has a picture of their own on the pages we found, so the picture is a
cover drawn from the song's own clips with their initials; a `thumbnail` link in the credits row replaces it. A `video` link (the artist's own music video, a public interview or
their music page, linked and never copied) adds "See the artist in their own video" to the card.


## By ear

Most artists who share their music share recordings, not notes. So the Browser has a shelf, "Hear it, then rebuild
it by ear": play the artist's own recording, pick one, and Groovy listens to it and writes down what it can make
out, as rows, in one edit. It is a first pass and it is rough, and the credit card says so: the notes are the
studio's guess, not the artist's.

Then you tell it where a cool bit is ("0:37 to 0:45") and it listens to that stretch again with a finer ear. That
is one more edit, and it adds what the bit needs: rolls as ratchets on the hats and snares, and where the sound
sweeps brighter or duller, an automation lane on the master's high band. If it heard the tempo wrong, type the right
one and it listens again at that tempo.

The listener ([`views/ear_core.js`](views/ear_core.js)) is plain signal arithmetic, with no model: tempo from how
often the sound gets suddenly louder, then at each sixteenth whether something low thumped, something bright
hissed or something in the middle cracked, and which low and high pitch are sounding.

**How close it gets, measured.** For the three songs above we hold the authors' true notes, so
[`songs/measure_ear.js`](songs/measure_ear.js) compares what it hears in a recording of the whole song with them
([`songs/by_ear.csv`](songs/by_ear.csv)). Precision is how many of the hits it heard were real; recall is how many
real hits it heard.

| Song | Tempo heard / true | Kick precision, recall | Hat | Snare | Bass note name right |
|---|---|---|---|---|---|
| Buzzer Beater | 128 / 128 | 0.47, 0.51 | 0.47, 0.21 | 0.39, 0.39 | 0.53 |
| Mauiwowi | 102 / 102 | 0.92, 0.23 | 0.92, 0.19 | 0.86, 0.32 | 0.34 |
| Tectonic | 140 / 140 | 0.22, 0.41 | 0.04, 0.59 | 0.01, 0.23 | 0.69 |

So: the tempo is right on all three, and the notes are about half right at best. Tectonic has few drums, so most of
the drums it hears there are not drums. On a 75 second excerpt of Tectonic that starts elsewhere it hears 93.3 bpm,
two thirds of the truth, which is what the tempo box is for. Chords and lead are not measured. Nobody has listened
to a first pass.

The recordings on the shelf are 75 second excerpts ([`songs/audio/`](songs/audio)) of each author's own project
played by LMMS itself, under the songs' licences. The page plays and listens to a recording; it never copies it
into rows.

## More looks, and "Do something wild"

`wild/wild.csv` holds more ways to draw the song, one row each. A row of kind `look` is one more look in the Bubbles
picker with every song: **Strings** (the timeline as an instrument: a string per channel, and each note is a bead that
plucks its string as it passes the bridge) and **Cat choir** (a cat per channel that sings while its channel sounds).

A row of kind `wild` is a face of a die. **Do something wild**, in the Bubbles bar, rolls it and puts on whatever
comes up: a look to draw and, where the row names one, a skin for the whole studio (inside DERPYBase Studio the skin
reaches Studio's own panels too). **Roll again** rolls again and **Back to normal** takes it off.

| Face | What it does |
|---|---|
| 1 All meat | The studio turns to meat. A skewer each for drums, bass, chords and lead; a note is a chunk that browns as it nears the fire |
| 2 The crossing | A small game. The tune and the bass are the ground and a rest is a gap. Press a gap to lay a plank before the sprouts get there, or they float over on a balloon. Planks and balloon rides are counted |
| 3 Fireworks | Every note is a rocket that bursts on its beat, higher for a higher note |
| 4 Under the sea | A fish each for drums, bass, chords and lead. A note drifts in as a crumb and the fish that eats it blows a bubble |
| 5 The studio dances | Every panel bops on the beat |
| 6 Garden | A bed each for drums, bass, chords and lead. A note is a bud that opens on its beat |

The roll is the browser's own random numbers (`crypto.getRandomValues`, with the uneven remainder thrown away so every
face is as likely as the next). Roll again is a roll among the other faces, so it always changes something. Nothing
picks the face ahead of time: the test swaps the random numbers for known ones
and the roll follows them. Every face draws the notes the song plays, handed over by the Bubbles view, so none keeps a
song of its own; a plank in the crossing is never a row of the song. With less motion asked for the die shows its face
at once, nothing sways or tumbles, and the dancing studio stays put.

What is code here: the eight drawings (`views/wild.js`) and the skins (`views/wild.css`). What is rows: which looks
and faces exist, their names, what carries the lane, colour and size, which skin a face wears, and the die's order.
A new row that reuses a layout is a new look or face with no code.

## What the page replays

The page replays the second run, and starts further back than the run did: from a **plain studio** with nothing
about music in it. That start has two panels (the rows and the prompts) and no other row. A kit of rows lands first
as one edit (Groovy's sounds, channels, patterns and notes, the studio's rules, dials and effect kinds). The kit was
written by hand, not by an ask, and the replay says so. After the kit the studio is exactly the empty studio the
asks were run on ([`receipt/talk/empty/`](receipt/talk/empty)).

Then the **Prompts** tab (Alt+P) types each ask and lands its rows as one edit, offered as a best guess: "let me know
if you had something else in mind". Nobody touches anything between asks. When the last one is in, the bar says
**Now by hand**: drag a clip, pull a fader, turn a dial, drag one strip onto another, and the bar shows each move as
the row and column it is changing while you make it, then as the one edit it became. "One ask at a time" stops after
each ask instead, for anyone who wants to work between them. `loft.html?start=plain` opens on the plain studio.

Inside DERPYBase Studio (`build.py --studio`, the live page) the same replay runs in Studio's Build tab, and a panel
at the left is the developer's view of it: every table of the studio in groups, with its row count and the objects
in it. After each ask it marks the objects the answer made, the tables a new panel is drawn from, and says what its
best guess was. Pressing a table opens its rows, where they are edited. The music panels are shown by Studio's
adaptive layer when their row lands and closed when it goes.

Undo walks the asks back, and "Back to the shipped song" restores the first song. It replays the recorded answers
and does not call a model. `LOFT_RUN=talk node receipt/apply.js` replays the steps headless and rewrites
[`receipt/talk/state/`](receipt/talk/state); without `LOFT_RUN` it does the same for the first run, which is kept
as it was.

## Open a score

The Browser has an **Open a score** button. A MusicXML file (`.musicxml`, `.xml`, `.mxl`) or a MIDI file becomes the
song, as rows, in one edit that Undo takes back. Groovy's own reader (`../musicxml.js`, unchanged) turns the file into
notes and says what it could not keep; `views/score.js` lays those rows out as a studio: a track, a mixer strip and a
route to the master for each part, and a clip wherever a part plays a bar. The studio's rules gate it like any edit.

Tried on a real corpus: the 410 Bach chorales of the music21 corpus (the dataset library's `m21-bach` row; fetched from
its pinned archive, never committed). All 410 open and pass the rules: 103,308 notes over 7,699 bars. What the reader
held back, by number of chorales: marks that rows have no column for (407, fermatas and the like), repeats walked out
into the song order (164), tied notes longer than a bar cut at the bar (24), notes that fall between two sixteenths
(8), grace notes (2). The score's own instruments are not kept: each part plays a Groovy sound of its kind.
Nobody has listened to all 410.

**From the library.** When a folder of pieces sits beside the page (`pieces/index.csv` plus one file per piece, as
`python3 modules/library/music.py extract` writes it), the Browser also offers "From the library": a searchable list
where picking a piece fetches that one file and opens it. A piece in a format with no reader (ABC today) is listed but
cannot be opened. With no folder the button stays hidden; nothing from a corpus is in this repository.

## Show what plays with it

Studio's dashboard grammar works in the music panels too. On a dashboard, a click on a mark acts as a passing slicer. Here, **Show what plays with Kick** (on a track head's or a channel strip's right-click menu, or <kbd>X</kbd> on the picked track) lights the tracks that play in the same bars as the kick and the kick's own clips, and puts a ring on the kick. It dims the clips, strips and routing boxes of everything else. Nothing is edited, so the history doesn't move. A chip in the transport says what is showing, and <kbd>Esc</kbd> or its × shows everything again. A clip edit updates the lit set straight away.

What dims in which panel is a row of `cross/cross.csv` (page rows like `wild/wild.csv`, not song tables, so a kit or a saved song never carries them): a selector, the attribute that names the thing, and whether that thing is a track, a clip or a bar. A new panel joins by adding a row. The code is `views/cross.js`, and its checks are `views/test_cross.js` (21, with known-bad cases).

This came from a terrain walk (`modules/terrain`, node g.13). A blind answerer asked to "click the kick and show only what plays with it" declined to fake a step, because the rows had nowhere to put it. Building it turned up a finding: in the shipped song every track shares some bar with every other, so at whole-song scale the filter lights every track. Clips and bars carry the meaning there, and the test leaves one track only its intro clip so that lit and dim both mean something.

## The gamer check

Every action has feedback: dials lift under the pointer and grow when held, clips and effects snap with a sound,
a refusal is a sound, a sentence and nothing changed, the Play button pulses on the beat, sounding clips pulse,
meters and travelling light show the mix at a glance. Sound is Studio's own cue pack, off until asked for and
remembered. With less motion asked for (the system setting or the Feel menu) nothing pulses, eases or travels:
the playhead steps, meters show numbers and the LFO preview is still. Text passes Studio's contrast audit on every
panel in all 15 themes. The builders checked their feel against Factorio (ghost placement with a reason when it
can't go there, drag from one thing to another to connect), Mini Metro (line weight and colour carry the meaning),
Hades (a short spring on press), Into the Breach (state at a glance), Stardew Valley (a landing bounce), Celeste's
assist menu (a calm path that loses nothing) and rhythm games (pulse on the hit, a steady playhead). The replay of the
prompts types each one, lands its rows with a sound and a glow, and can be stopped; with less motion asked for the
prompts land at once with no typing.

## What it found

24 findings when this was written (the current receipt, [`receipt/state/findings.csv`](receipt/state/findings.csv), holds 31), also on the page's Findings tab. The ones that matter most:

- **The chart engine has no mark for a span** (a clip from bar 5 to bar 12; also a stay, an episode, a schedule),
  **no way to drag a mark** to change its row, **no update call** for anything that moves, **no log axis** and
  **no fixed axis range**. So the arrangement, every editor, the meters, the spectrum and the filter curve are the
  studio's own drawing. It did draw the song charts well, and its refusals read well.
- **A histogram or box plot can't be made from plain rows:** they need row-level values and `fromRows` has no way
  to hand them over.
- **Studio's crosstab breaks in a dark theme outside Studio:** fixed light cells, themed text, contrast near 1.
- **The flow pieces don't travel.** FlowLoops is one process line with its title, unit and story sentence written
  into the code: our mixer came back as "133% of the wood's energy leaves as gas".
- **The dock's menu, resizable panel and tree only run inside Studio.** The studio rebuilt all three.
- **The feel layer's cues are one-shot** (nothing for a drag in flight or a meter), its output bus is private, and
  its less-motion class is not written down anywhere a module would find it.

## Not done yet

- **Listening:** one person has listened to the built song and called it fun. That is not a mix review: every sound check still measures an offline render or a meter, and the single dials, effects and chorales have not been checked by ear.
- **Notes are still edited in Groovy.** The studio arranges patterns; it has no piano roll or step grid of its own.
- **No recorded audio:** samples are recipes. A sample's root note and length can't be edited on the page yet.
- **No pitch-bend or mod wheel**, no MIDI in, no multi-select of clips, no long-press menu on touch.
- **Splitting a clip** restarts its pattern at the cut, which is only exact for 16-step patterns.
- **Automation on a dial that is not a plain audio parameter** (echo time, room size, drive amount) is followed
  live but not in an offline render.
- **A whole-song WAV** takes about 15 seconds to render, four bars at a time.

## Recovering a session

The browser saves a loaded song together with its edits. On reopening, Loft checks
the starting tables and every group, including the redo tail, before showing the
saved position. A rejected save is copied to `groovy-loft-1-refused` when storage
allows. Older histories without a base can only be checked against the shipped song.
A storage warning means the current work may be lost on closing. Export the rows first.

Finish dragging before using undo or starting another edit. In Files, **My edits as CSV**
contains the applied changes. **History including redo as CSV** adds a state column
and includes changes available to redo. Run `node modules/groovy/loft/test_load_restore.js`
from the repository root to exercise recovery without a browser.
