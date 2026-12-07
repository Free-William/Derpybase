# Groovy: beats made of rows

*Groovy was called Rowdy until 2026-12-07. The [receipt](receipt/) keeps the old name, because it is kept exactly as written.*

Groovy is a beat-making toy where the song is data. Every sound, channel, sound setting, mixer strip, effect, pattern,
note and song section is a row in `rows/*.csv`, and the page is drawn from those rows. Editing the toy appends rows:
undo and redo walk them, and "Replay my session" rebuilds the song from empty, one edit at a time. Every sound is
synthesised in the browser from Studio's own voices (`semantic-layer/ux/feel/feel.js`). There are no samples. Sound
stays off until you turn it on, and the page remembers your choice.

**Open it:** `groovy.html` is one self-contained file that opens from disk.
**Build it:** `python3 modules/groovy/build.py` checks the rows and stops at the first bad one, naming it. It then
writes `groovy.html` and `toyview.js`.
**Test it:**
- `node modules/groovy/test_page.js` runs 197 browser checks on the page.
- `node modules/groovy/test_toyview.js` runs 78 on the portable player.

## What it has

- **Step grid** with 9 channels: kick, snare, clap, hat, open hat, shaker, bass, chords and lead.
  - Each channel has an instrument picker, mute and solo.
  - You can paint steps by dragging.
  - A right-click (or long-press, or Shift+F10) menu has copy, paste, fill every 2 or 4, shift, seeded randomise and clear.
- **Piano roll** for bass, chords and lead.
- **Step dials,** one lane at a time, drawn like a bar chart: velocity, pitch, gate, chance and ratchet.
- **Sound dials** per channel: tune, decay, cutoff, resonance and drive, plus attack and release on the melodic
  channels. Each turn of a dial writes a new `tones` row.
- **Patterns:** new, duplicate, rename, clear and delete, from 8 to 32 steps.
- **Tempo:** a box and tap tempo.
- **Groove:** swing from 50 to 75%, which a channel can opt out of, and humanize. Humanize, chance and randomise all
  use one seed, so the same rows always play the same way.
- **Mixer:** each strip has level, pan, mute and solo, plus sends to an echo that follows the tempo and to a room
  reverb. The master has a gentle limiter that shows how hard it's working. The meters show numbers when motion is
  reduced.
- **Song:** a timeline. You can drag patterns onto it, reorder them, stretch them and set a loop range. A switch
  chooses between looping the pattern and playing the song.
- **Export menu:**
  - CSV rows, which import back to the identical song;
  - a WAV file, rendered offline;
  - a MIDI file.
- **Balls in motion:** while it plays, each channel's ball, in that channel's colour, arcs from hit to hit and lands
  with a ring and a burst. With reduced motion nothing travels: each hit leaves a still dot that fades.
- **Reach:**
  - Keyboard: Space, arrows, Enter, 1–9, T for tap tempo and ? for the shortcut sheet.
  - A skip link and a roving tab stop in the piano roll and the lanes.
  - It fits at phone width.
  - Studio's contrast audit passes in all 15 themes.

## How it was made: one prompt, then a set of prompts

Will asked for "all the features of an electro rhythm toy, but as data, using tools in our UX". He wanted an initial
version from one prompt, and then a second set of prompts to add the extra dials and say how things work. The prompts
were written and committed before any build: see [`receipt/prompts.md`](receipt/prompts.md). Fresh Claude agents ran
them. Each agent had only the repository and the prompt, plus a short harness note saying where to work and how to
record what it did.

| Step | What was sent | Commit | Result |
|---|---|---|---|
| Round one | ONE prompt: a beat toy with the usual features, made of rows, built from Studio's voices and look | `90a0728f` | 349 lines of JS, 7 CSV tables, 73 checks. [round1.md](receipt/round1.md), [screenshot](receipt/round1.png) |
| 2.1 Sound dials | per-channel tune, decay, filter, drive, envelope; each turn a new row | `006772b7` | +168 lines, new `tones.csv` |
| 2.2 Step dials | pitch, gate, chance, ratchet as a drawable lane | `647b1b77` | +244 / −160 |
| 2.3 Groove | swing rule, per-channel opt-out, seeded humanize | `e32a8d8e` | +60 |
| 2.4 Mixer | sends, solo-wins-over-mute, limiter, meters | `c84fc38f` | +63 (round one had most of it) |
| 2.5 Song | timeline: drag, reorder, stretch, loop range | `b9f27b87` | +182 |
| 2.6 As data | timed edit rows, undo/redo, replay from empty, CSV/WAV/MIDI | `b8e2ab9f` | +198 |
| 2.7 Feel and reach | keys, row menu, pulses, tooltips, phone width | `287b1fdc` | +163 |
| 2.8 Balls in motion | Will's words as sent | `7a6e7af6` | +72, 162 checks. [round2.md](receipt/round2.md), [screenshot](receipt/round2.png) |
| Review | a fresh reviewer (a different model) on the gamer check and usability floor | n/a | [review.md](receipt/review.md): no errors, 5 medium findings |
| Fixes | the review's findings | `74acbc2d`…`e1f15a1a` | 197 checks. [screenshot](receipt/fixed.png), [phone](receipt/fixed-phone.png) |

One prompt got most of the way: round one already had every feature family on the list. The second set turned a
working toy into one with the dials and rules that matter: seeded chance, the edit history and the timeline. The
review then found the things a person notices that the prompts never named: export was buried, the balls looked like
pings rather than a flow, and the page had too many tab stops.

## ToyView: Groovy inside other tools

`toyview.js` is one built file that holds the voices and the shipped rows. It plays Groovy's rows in any element. The
Tableau and Power BI plugins use it.

```js
const toy = ToyView.draw(el, tables, {audio: 'on-click', onSound: s => {}, onStep: i => {}});
toy.play(); toy.stop(); toy.setTempo(120); toy.setRows(newTables); toy.destroy();
```

- **tables** can be any of three things:
  - an array of note rows;
  - an object shaped like the `rows/` tables, where any table left out comes from `ToyView.SHIPPED`;
  - Studio's music-toy shape, `{notes: [{player, pad, step, velocity}], pads}`.
- **`audio: null`** plays visually only.
- **Sound** starts only after a click inside `el`.
- **The DOM** is built with `createElement` only, and the test refuses any HTML string.
- **`setRows`** keeps the beat going through a filter.
- **Demo:** [`toyview-demo.html`](toyview-demo.html).

## Sheet music and MIDI

You can open **MusicXML** (`.musicxml`, `.xml`, `.mxl`) and **Standard MIDI Files** (type 0 and type 1) with Export ▸
"Import sheet music or MIDI…". The page then shows a receipt. It lists every note that was held back, with its bar,
its part and the reason, and one Undo takes the whole import back. You can save the song as MusicXML from the same menu.

- **Parts become channels.** Drums get one channel per drum, using General MIDI numbers in both formats. A part that
  plays chords becomes a chords channel, the lowest single-line part becomes the bass, and the rest are leads.
- **Bars become patterns.** Bars that are the same share a pattern. The song follows repeats, endings, D.C., D.S.,
  Fine and coda.
- **How notes map:**
  - Ties make longer gates, up to a whole bar.
  - Dynamics and accents set velocity, and staccato shortens the gate.
  - Tremolos and fast even repeats become ratchets.
  - Chord symbols become a chords channel.
  - Transposing instruments play at concert pitch.
- **MIDI timing:** steady swing sets the swing dial. Small human timing moves onto the grid. Meter changes give
  each bar its own length.
- **What doesn't fit is held, never guessed.** That covers triplets, tempo changes, bends and controllers, grace
  notes and similar. [`corpus/RESULTS.md`](corpus/RESULTS.md) has the hard-file run (13 MIDI files made to break it,
  21 W3C MusicXML files and a public-domain score) and the list of open gaps.
- **Files:** the reader and writer are in [`musicxml.js`](musicxml.js). The sample score is
  [`scores/ode-to-joy.musicxml`](scores/ode-to-joy.musicxml), made by `scores/make_ode.py`. The checks are in
  `test_scores.js` (48).

## Groovy Loft: the same idea as a whole studio

[`loft/`](loft/README.md) takes Groovy as far as it would go in one pass: an arrangement of clips, a mixer with buses
and sends, a browser and a sampler instrument, in 21 tables. It plays Groovy's own rows and lays its own on top. It was
also a stress test of DERPYBase's UX and chart pieces, and its 24 findings are rows too. Its song was then built
again from an empty studio by eight prompts that only write rows; the page replays that run.

## Not done yet

- **Listening:** nobody has listened to it yet. Every sound check measures an offline render.
- **Exports in other software:** the WAV, MIDI and MusicXML files haven't been opened in other software.
- **Phone:** the touch targets are 36×32 px, not 44, and the loop handles and piano-roll cells are still small.
- **Stray finding:** a "+ Song" button and accent menu items were found in review but left out of the fix list.
