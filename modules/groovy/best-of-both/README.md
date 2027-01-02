# Groovy, best of both

**A browser music studio made of rows: Antigravity's Groovy Row Studio as the base, with the best of Claude's Groovy ride folded in and the gaps neither had closed.**
Open `index.html` in Chrome or Edge. Sound starts off; press Space or **Enable Audio & Play**. Press **▶ Tour** and the studio shows itself off from `rows/walkthrough.csv`.

![Best-of-both builds 47 of the 48 low-bar features; Claude's ride 43, Antigravity's 40](pictures/compare.png)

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
| **Best of both** | **47** | 0 | 1 |

The one held is plugin hosting (VST3/AU), which no browser can do. These are self-scores with browser checks behind them, not yet audited by another model family.

## Check it

```
python build.py                          # rebuild index.html from rows + src, refusing rows that break rules.csv
node tests/verify_all.mjs                # Antigravity's 18 checks (W, R, P), adjusted only where they named Midnight Ledger
node tests/e2e_best_of_both.mjs          # 17 browser checks for everything added (needs Playwright + Chromium)
node tools/tour_video.mjs                # pictures/tour.mp4: the walkthrough with the studio's own sound
python tools/compare_chart.py            # pictures/compare.png from compare.csv
```

## Catches along the way

- Antigravity's Rows view chart read `comp.songSec`, which `compileEvents` never returned, so the view threw on every draw. Fixed (`totalSec`).
- Two rows of Antigravity's `scorecard.csv` (F41, F47) had unquoted commas, so a CSV reader saw 9 and 11 columns. Fixed by quoting.

## Still open

- No crossfades where comped takes meet; recorded audio stays in the browser (the take's row says what it was, not the sound itself).
- MIDI was tested with simulated messages, not a hardware keyboard.
- The Voice Takes lanes are small on a laptop screen; a taller row for audio tracks would help.
- Cross-family audit of the 47 (Antigravity and Codex), and a human ear on the mix.
