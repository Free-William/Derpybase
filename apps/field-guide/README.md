# Field Guide: a base stats explorer (unofficial)

![Walking Charmander's line, overlaying Blastoise and Venusaur, percentile scale, then Gengar's shape twin and type matchups](media/field-guide.gif)

Open [`index.html`](index.html) (one self-contained file, no network, no images). Built from the rows in
[`data/examples/pokemon/`](../../data/examples/pokemon/README.md): TidyTuesday 2025-04-01 plus PokeAPI's evolution
links and type chart, 949 forms.

> Unofficial fan-made explorer for learning about data. Not affiliated with, sponsored or endorsed by Nintendo, Game
> Freak, Creatures Inc. or The Pokémon Company; Pokémon and character names are trademarks of their owners. No
> official artwork, sprites, logos or Pokédex-style interface: every shape is drawn from the numbers, the type inks are
> our own, and the look is a naturalist's notebook.

## What it does that the usual stat page doesn't

The usual view is one six-axis chart (HP, Attack, Defense, Sp. Atk, Sp. Def, Speed) with bars beside it. Here:

| Enhancement | What you see | Why it helps |
|---|---|---|
| **Distribution context on the radar** | The middle half of the peer group as a shaded band, its median dashed, its 90th percentile dotted; each axis says "top 12%". A ✦ and a one-time pulse mark a stat in the top 5%. | A shape means nothing without "compared with what". |
| **Choose the peers** | All species, same type, same generation, same evolution stage, fully evolved, or legendary and mythical (keys 1-6). | A strong Bug type and a strong Pokémon are different claims. |
| **Percentile scale** | One click turns the radar into ranks: the shape is where it sits, not how big it is. | Small and huge Pokémon become comparable. |
| **Overlay and compare** | Pin up to four. With two, each axis is shaded for whoever is ahead and labelled "+25 vs Blastoise", and a **type edge** line says who hits whom harder. | Head to head in one glance, stats and types together. |
| **Where it sits** | Six histograms of the peer group with the open one and every pin marked. | Shows the whole crowd, not just the rank. |
| **Evolution ribbons** | The line as a flow: ribbon width is the total gained, labels say the biggest single rise ("SpA +29"). Forms hang under their species; lines that continue past this dataset end in a dashed "continues past this dataset" box instead of stopping silently. | What each step actually buys. |
| **Type matchup network** | The open Pokémon at the centre of the 18 types: arrows in for what hurts it (hot = 2× and 4×, cool = resisted, dotted = immune), or arrows out for what it hits hard. The faint web behind is the whole chart; hover a type to light its own strong links, click to list it. | A network and a chart in one (the hybrids idea), with a plain-text list beside it. |
| **Shape twins** | The six Pokémon with the most similar build regardless of size (correlation of stats over the species mean). Charizard and Typhlosion come out 100%: their stats are identical. | Finds lookalikes no type filter would. |
| **Atlas** | Every listed Pokémon on any two axes (stats, total, height and weight on log scales, base experience). Coloured dots share a type with the open one. | Exploration across the whole set, linked to the list's filters. |
| **Receipts** | Every value's source line and column, the licences, hashes, and the 147 held form generations. | Trust you can check. |

## Usability floor and gamer check

`floor.csv` lists 24 capabilities with the click depth of a typical stat site beside ours (the typical depths are our
estimates from common fan sites, not measured). Nothing is deeper than the typical depth except "numbers as a table"
(one click, because the chart is the default). `test_page.js` probes every row and checks the effect, not just the
element: 29/29 pass, including no horizontal overflow at 390, 1280 and 1920 px and no console errors.

- **Feedback:** hover lift on list rows and twins, press scale on every button, the radar morphs between picks (340 ms
  ease-out), standout pulse, pins pop in, a refused fifth pin shakes and knocks.
- **Flow lines:** dashes stream along evolution ribbons and along the strong matchup arrows.
- **Sound:** off until you press ♪. Every cue is synthesised in the page (no samples), soft (12% volume, 1.9 kHz
  low-pass), with captions. The open cue's pitch follows the base stat total.
- **Keys:** `/` search, `↑ ↓` list, `← →` walk the evolution line, `P` pin, `X` clear, `T` twin, `R` random, `1-6`
  peers, `?` help. Right-click or Shift+F10 opens an actions menu on any Pokémon anywhere (list, twins, atlas,
  evolution).
- **Access:** reduced-motion (system or the ◐ button) removes every moving thing; the radar has a table view and a
  text description; selections are announced; type chips are at least 4.5:1 contrast in every state (light and dark, picked or not) and always carry their name;
  light and dark themes; phone layout with a slide-out list (inert while closed, Escape closes it). Single-key
  shortcuts can be turned off in the help dialog. The atlas is mouse-first; everything in it is also in the list,
  which takes the keyboard.
- **Sharing:** the address bar keeps the view (`#gengar?vs=alakazam,machamp&peers=type`); CSV download of the list or
  the compared rows.

## Build and test

```
python3 ../../data/examples/pokemon/build.py   # tables from raw (checked)
python3 build.py                               # index.html from shell.html + tables (refuses image links)
python3 build.py --check
NODE_PATH=$(npm root -g) node test_page.js     # 29 probes, needs playwright + chromium
```

Edit `shell.html`, not `index.html`. Code Apache-2.0; data licences as in the set's README.
