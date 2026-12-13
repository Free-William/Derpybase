<!-- catalog:nav:start -->
<!-- Drawn from offerings/rows/nav.csv by offerings/catalog.py. -->
[Home](../README.md) · [Offerings](README.md) · [Core](core.md) · [Studio](studio.md) · [AI Improvement](ai-improvement.md) · [Portable](portable.md) · [Connect](connect.md) · **Playground** · [Receipts](receipts.md)
<!-- catalog:nav:end -->

# Playground: starters, pure-rows apps, Groovy & worlds

Everything in Playground proves one thesis: **when rules, state, and UI are rows on one tight Core, small domains take ~50 lines of CSV instead of a new framework.** Nothing here depends on Tableau, Power BI, or a warehouse.

![Many worlds landing in one tall row shape](../docs/images/studio-many-worlds.gif)

## What you can open and play with

- **Start in five minutes (`starters/`):** Eleven hands-on starters — from the five-row [Same total, different people](../starters/two-meanings.md) and [Report Workshop](../starters/report-workshop.md) to the Pinwheel healthcare claims flagship and [invent your own](../starters/invent-your-own.md).
- **Pure-rows apps (`apps/rowapp/packs/`, `modules/dossier/`):** Six working apps (~50 lines of CSV each: finance close, service desk, CRM, and more) plus **Dossier** (work history, skills, and tailored resumes as sourced rows), all running on Core's shared `rowapp-engine`.
- **Groovy (`modules/groovy/`):** A step sequencer, piano roll, Loft studio, MusicXML/MIDI importer, and ToyView where every channel, dial, note, route, and panel is a CSV row — synthesized in the browser with Studio's own voices.
- **Worlds & explorers (`tabletop`, `campaign`, `field-guide`, `cast`):** Play-by-post tabletop campaigns and in-world newspapers as rows, Campaign Studio (5e SRD level-up advisor), the self-contained Field Guide base-stats explorer, and Team DERPY's character cast.

## Try Playground right now

Open [Groovy in your browser](https://free-william.github.io/Derpybase/groovy.html?groovy), or browse [starters/README.md](../starters/README.md) and [apps/rowapp/README.md](../apps/rowapp/README.md):

```sh
python -m unittest apps/rowapp/test_rowapp.py
```

## Components in Playground

<!-- catalog:table:start -->
<!-- Drawn from offerings/rows/components.csv and bundles.csv. -->
| Component | Kind | Status | Where today | What it does |
|---|---|---|---|---|
| **Eleven domain starters** (`starters`) | pack | shipped | [`starters/`](../starters/) | Small hands-on examples (two meanings, Report Workshop, healthcare flagship, invent your own). |
| **Six pure-rows business apps** (`rowapp-packs`) | pack | shipped | [`apps/rowapp/packs/`](../apps/rowapp/packs/) | Finance close, service desk, CRM, and three more apps (~50 lines of CSV each on rowapp-engine). |
| **Dossier career and resume builder** (`dossier`) | pack | shipped | [`modules/dossier/`](../modules/dossier/) | Work history, skills, applications, and tailored resumes as sourced rows. |
| **Groovy beat maker and Loft studio** (`groovy`) | pack | shipped | [`modules/groovy/`](../modules/groovy/) | Step sequencer, piano roll, Loft studio, MusicXML/MIDI, and ToyView drawn entirely from CSV rows. |
| **Play-by-post tabletop campaigns** (`tabletop`) | pack | shipped | [`modules/tabletop/`](../modules/tabletop/) | Campaign turns, rulings, characters, doodles, and in-world newspapers as rows. |
| **Campaign Studio level-up advisor** (`campaign`) | pack | shipped | [`semantic-layer/campaign/`](../semantic-layer/campaign/) | 5e SRD example world powering Campaign Studio inside the viewer. |
| **Field Guide base-stats explorer** (`field-guide`) | pack | shipped | [`apps/field-guide/`](../apps/field-guide/) | Self-contained base-stats explorer built from TidyTuesday and PokeAPI rows. |
| **Community cast and world lore** (`cast`) | content | shipped | [`cast/`](../cast/) | Character sheets, voices, and community lore shared across homes and worlds. |

### Also bundled here (owned elsewhere)

| Component | Primary home | Role | Why bundled |
|---|---|---|---|
| **Universal visualization and page kit** (`viz-core`) | [Core](core.md) | foundation | Groovy song charts, tabletop views, and row-app visuals reuse viz-core. |
| **Pure-rows app engine** (`rowapp-engine`) | [Core](core.md) | foundation | Dossier and the six CSV row-app packs all execute on rowapp-engine. |
| **Swatch palette gate** (`swatch`) | [Studio](studio.md) | companion | Swatch Hartley is Kite's palette companion shared across playful themes and Groovy. |
| **Pinboard portfolio gate** (`pinboard`) | [Studio](studio.md) | companion | Pinny Corkwell signs community crests and world art into the portfolio. |
| **Terrain next-ask explorer** (`terrain`) | [AI Improvement](ai-improvement.md) | demo | Walks Groovy trees and records crossing ideas as rows. |
| **Homes and agents Studio view** (`homes`) | [AI Improvement](ai-improvement.md) | demo | Draws the seven community homes and the village square as an explorable world. |
| **Almanac forecast ledger** (`almanac`) | [AI Improvement](ai-improvement.md) | companion | Almanac Sprout is Orchard's forecast companion. |
| **External dataset catalog** (`library`) | [Connect](connect.md) | optional-panel | Provides external dataset metadata (such as species trees and TidyTuesday) for exploratory apps. |
<!-- catalog:table:end -->
