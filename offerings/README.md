<!-- catalog:nav:start -->
<!-- Drawn from offerings/rows/nav.csv by offerings/catalog.py. -->
**Home** · [Core](core.md) · [Studio](studio.md) · [AI Improvement](ai-improvement.md) · [Portable](portable.md) · [Connect](connect.md) · [Playground](playground.md) · [Receipts](receipts.md)
<!-- catalog:nav:end -->

# DERPYBase

### One tight data-curation core. Five modular offerings. Every rule and receipt in rows.

![Derpy the tiger from KPop Demon Hunters peeks over a ledge.](../docs/images/derpy-tiger.png)

> "This all started as an attempt to get an old school EAV-like architecture modernized and properly automated... Along the way, I discovered that when I started using that same architecture to manage how LLMs did their work they stopped doing so many maddening things and started being useful... Data never had to be this hard. We just had to be a little more responsible with it." — **Will Holz**

**Why "Derpy"?** Because every one of us, AI or human, is mostly winging it and makes mistakes. We need honest tools and gates, not inflated promises.

## Pick your doorway

Every component has **one owning home** (Core or one of five offerings) and can be **bundled by reference** wherever two offerings overlap. No duplicate trees; arrows always point inward to Core. See the [full Venn matrix](views/venn-matrix.md).

```
                    ┌─────────────────────────────────────────────────────┐
                    │         Five Modular Offerings (pick any)           │
                    │  [Studio]  [AI Improvement]  [Portable]             │
                    │  [Connect] [Playground]                             │
                    └──────────────────────────┬──────────────────────────┘
                                               │ bundles by manifest rows
                    ┌──────────────────────────▼──────────────────────────┐
                    │  CORE (tight & zero-dep)                            │
                    │  kernel: one tall table · gate · semantic contract  │
                    │  universal-kit: viz-core · pagekit · rowapp-engine  │
                    └─────────────────────────────────────────────────────┘
```

<!-- catalog:doorways:start -->
<!-- Drawn from offerings/rows/offerings.csv, components.csv and bundles.csv. -->
| Doorway | Pitch | Owned | Bundled in | Page |
|---|---|---:|---:|---|
| **Core** | One tall table, the gate, the semantic contract, stdlib I/O, and the zero-dep universal viz kit. | 8 | 0 | [Core](core.md) |
| **Studio** | Visual semantic workbench, adaptive authoring, and Tableau / Power BI compatibility. | 14 | 11 | [Studio](studio.md) |
| **AI Improvement** | Portable workflow, memory, blind verification, handoff, small custom models, and multi-agent ops. | 11 | 3 | [AI Improvement](ai-improvement.md) |
| **Portable** | Modular local Derpy Home, Desktop shell, sandboxed VMs, and static online pages. | 4 | 15 | [Portable](portable.md) |
| **Connect** | Warehouses, databases, dbt, Apache Ossie, ETL/ELT pipelines, external datasets, and doc importers. | 7 | 1 | [Connect](connect.md) |
| **Playground** | Starters, pure-rows apps, Groovy, tabletop worlds, and small companions proving one store powers anything. | 8 | 7 | [Playground](playground.md) |
<!-- catalog:doorways:end -->

## See it move (6 picks from the 88-clip gallery)

<p align="center">
<a href="../docs/gallery/architecture.md#the-tower-built-from-a-sentence"><img src="../docs/gallery/thumbs/build-tower.gif" width="128" height="80" alt="The tower, built from a sentence" title="Core: the tower built from one tall table"></a>
<a href="../docs/gallery/studio.md#slicers-and-click-to-cross-filter"><img src="../docs/gallery/thumbs/studio-slicers.gif" width="128" height="80" alt="Slicers and click to cross-filter" title="Studio: slicers and honest cross-filter"></a>
<a href="../docs/gallery/bi-tools.md#your-tableau-or-power-bi-layer-in-a-better-one-and-a-dashboard-out"><img src="../docs/gallery/thumbs/your-layer-dashboard-out.gif" width="128" height="80" alt="Your BI layer in, a better one out" title="Studio: Tableau & Power BI round trip"></a>
<a href="../docs/gallery/modules.md#derpy-home-install-open-load-a-file"><img src="../docs/gallery/thumbs/derpy-home.gif" width="128" height="80" alt="Derpy Home: install, open, load a file" title="Portable: Derpy Home local app"></a>
<a href="../docs/gallery/modules.md#groovy-inside-studio-one-interface-a-music-workspace"><img src="../docs/gallery/thumbs/groovy-in-studio.gif" width="128" height="80" alt="Groovy inside Studio" title="Playground: Groovy beat studio made of rows"></a>
<a href="../docs/gallery/team-and-ai.md#status-as-an-evidence-ladder"><img src="../docs/gallery/thumbs/evidence-ladder.gif" width="128" height="80" alt="Status as an evidence ladder" title="Receipts: status as an evidence ladder"></a>
</p>

<p align="center"><a href="../docs/gallery/README.md">Browse all 88 clips in the features gallery &rarr;</a> · <a href="https://free-william.github.io/Derpybase/">Open Studio in your browser (zero install) &rarr;</a></p>

## Try it in one minute

Two dashboards both say **3 active customers**, yet count different people ([the five-row example](../starters/two-meanings.md)). Run the kernel demo locally with Python's standard library alone:

```sh
python kernel/demo_two_meanings.py
```

## Radical honesty upfront

Most repositories hide what hasn't been tried in the real target tool or which paths were abandoned. We put [Receipts](receipts.md) in the top bar: container-only vs Desktop-verified status ([STATUS.md](../STATUS.md)), mutation catch rates, kept mistakes, and every decision fork ([modules/forks](../modules/forks/README.md)).

- **Using an AI tool?** Point it at [AGENTS.md](../AGENTS.md), [llms.txt](../llms.txt), or [DERPYBASE-ESSENTIALS.md](../DERPYBASE-ESSENTIALS.md).
- **Who built this?** [Team DERPY](../docs/08-who-is-team-derpy.md) (five communities and a square) under [Apache-2.0](../LICENSE.md). Internal maintainer tools live in `Workshop` (`tools/`, `testing/`, `bench/`, `project/`) and are never installed for users.
