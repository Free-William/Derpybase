# Groovy, best of both

**A browser music studio made of rows: Antigravity's Groovy Row Studio as the base, with the best of Claude's Groovy ride folded in and the gaps neither had closed.**
Open `index.html` in Chrome or Edge. Sound starts off; press Space or **Enable Audio & Play**. Press **▶ Tour** and the studio shows itself off from `rows/walkthrough.csv`.

![Best-of-both builds 46 of the 48 low-bar features after both audits' fixes (Antigravity audited 42, Codex 38); Claude's ride 43, Antigravity's own build 40](pictures/compare.png)

Will asked (2 January 2027): *"What happens if you take Antigravity's groovy and enhance it until it's a best-of-both option?"*
This is the answer. Antigravity (Gemini) built the base blind; the first commit of this folder is its files unchanged, and [CREDIT.md](CREDIT.md) says so.

| Where it came from | What |
|---|---|
| **Antigravity's build** (40 of the 48) | Seven views (arrangement, channel rack, piano roll, mixer, instrument, routing, rows), the row store with its gate (`rows/rules.csv`), undo and replay from empty, A/B/C mix snapshots with row diffs, Euclid, arp bake, chord stamp, 13-strip mixer with inserts and sends, routing graph with cycle refusal, WAV and MIDI export, CSV bundle and tall EAV round trip, three themes |
| **Claude's ride** | The song *Window seat* (Will found the house loop jarring), ported by rows (`songs/window-seat/map.csv`, `tools/port_song.py`; Antigravity's *Midnight Ledger* is kept in `songs/midnight-ledger/`); the sampler with recipe samples or your own file; the kick duck (sidechain); Web MIDI notes and MIDI Learn; the walkthrough; makers with consent receipts |
| **New in neither** | Audio takes in lanes with real waveforms, recorded from the mic or dropped in, comped by clicking and split with S; marquee select and group move; pitch-bend and mod-wheel lanes, drawn or recorded and exported as MIDI; time-signature changes from any bar (Alt+click the ruler) |

Every one of those is rows: `takes.csv`, `samples.csv`, `cc.csv`, `meters.csv`, `midimap.csv`, `walkthrough.csv`, `makers.csv`, `consent.csv`, a `duck` row in `units.csv` and `inserts.csv`, with rules R28 to R44 in `rules.csv` holding bad rows out.

## Scores

`compare.csv` has one row per low-bar feature (the 48 from Antigravity's scorecard, which Will made the low bar) with each build's verdict:

| | built | partial | held |
|---|---:|---:|---:|
| Antigravity's Groovy Row Studio | 40 | 2 | 6 |
| Claude's Groovy ride | 43 | 2 | 3 |
| Best of both, as Antigravity audited it (at bcfd05f) | 42 | 5 | 1 |
| Best of both, as Codex audited it (at a06b4b5) | 38 | 9 | 1 |
| **Best of both, after both audits' fixes** | **46** | 1 | 1 |

The one held is plugin hosting (VST3/AU), which no browser can do. Antigravity BEAST audited the fork in real Windows Chrome
(`Discussions/groovy-best-of-both-audit-antigravity-beast.md`): the base matches its manifest 29 of 29, and it found eight bugs,
two high. All eight are fixed, each with a browser check (B18 to B25), and `compare.csv` keeps its verdict beside ours
(`audit_antigravity`, `audit_bugs`, `after_fixes`). F14 (audio recording and comping) stays partial: takes can't be dragged, there
are no crossfades, and the lanes are small.

Codex BEAST then audited a06b4b5 (`Discussions/groovy-best-of-both-audit-codex-beast-2.md`, verdict REVISE): the eight fixes held,
and it marked eight more features partial. Most were gaps in the base that no one had noticed: automation points could be added but
not moved or deleted, a bus's Solo did nothing to the sound, typed notes never recorded (and T and K were tempo and click, not notes),
the routing graph patched by two clicks but not by dragging, two paper-light buttons were under 4.5:1, there was no per-track record
arm, a pattern couldn't be duplicated on its own, and the oscilloscope drew an ideal waveform instead of the output. All eight are
fixed, each with a browser check (B26 to B33), and `compare.csv` has `audit_codex` and `codex_after_fixes` beside the rest.

## Check it

```
python build.py                          # rebuild index.html from rows + src, refusing rows that break rules.csv
node tests/verify_all.mjs                # Antigravity's 18 checks (W, R, P), adjusted only where they named Midnight Ledger
node tests/e2e_best_of_both.mjs          # 33 browser checks for everything added and every audit fix (needs Playwright + Chromium)
node tools/tour_video.mjs                # pictures/tour.mp4: the walkthrough with the studio's own sound
python tools/compare_chart.py            # pictures/compare.png from compare.csv
```

## Catches along the way

- Antigravity's Rows view chart read `comp.songSec`, which `compileEvents` never returned, so the view threw on every draw. Fixed (`totalSec`).
- Two rows of Antigravity's `scorecard.csv` (F41, F47) had unquoted commas, so a CSV reader saw 9 and 11 columns. Fixed by quoting.
- Antigravity's audit caught (and the fork fixed): clicking a take left it selected, so S stopped splitting clips; MIDI Learn on a mixer knob
  turned master, because every strip's Low knob shared one id (a knob is now known by its control and its strip, and `midimap.csv` has a
  `target` column); the metronome slipped off the beat for good after a 7/8 bar; 6/8 went into MIDI as 3/4; the clock never showed beat 5
  of a 5/4 bar; the sampler's Slices dial never drew; one drag on a bend lane made 17 undo steps; MIDI never put the wheel back to centre;
  the duck's key track and Add FX's unit could only be changed in the Rows view; the Delete key did nothing. It also caught that test R03
  still named Midnight Ledger's pattern, so the pitch rule was never tested alone; R03 now uses `l1` and checks only R13 refuses it.

## Still open

- Takes can't be dragged or resized yet (F14 stays partial). No crossfades where comped takes meet; recorded audio stays in the browser (the take's row says what it was, not the sound itself).
- MIDI was tested with simulated messages, not a hardware keyboard.
- The Voice Takes lanes are small on a laptop screen; a taller row for audio tracks would help.
- A re-check of the fixes by Antigravity and Codex, and a human ear on the mix.
- The arrangement draws every bar the same width, whatever its meter.
