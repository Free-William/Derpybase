<!-- catalog:nav:start -->
<!-- Drawn from offerings/rows/nav.csv by offerings/catalog.py. -->
[Home](../README.md) · **Offerings** · [Core](core.md) · [Studio](studio.md) · [AI Improvement](ai-improvement.md) · [Portable](portable.md) · [Connect](connect.md) · [Playground](playground.md) · [Receipts](receipts.md)
<!-- catalog:nav:end -->

# Offerings Catalog

A small, row-driven index linked from the main [DERPYBase README](../README.md). Every module, app, and top-level directory in the repository has **one owning home** (Core, one of five user offerings, or internal Workshop) and explicit **Venn-bundle reuse edges** in [`rows/`](rows/), checked automatically by `catalog.py` (`O1`–`O10`).

Per Will's 2026-12-11 direction, **basic zero-dependency visualization (`viz-core`) stays universal inside [Core](core.md)** while every **Tableau and Power BI compatibility piece stays in [Studio](studio.md)**, and the root [README.md](../README.md) remains the main, robust front page.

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
| **Core** | One tall table, the gate, the semantic contract, stdlib I/O, and the zero-dep universal viz kit. | 9 | 0 | [Core](core.md) |
| **Studio** | Visual semantic workbench, adaptive authoring, and Tableau / Power BI compatibility. | 14 | 12 | [Studio](studio.md) |
| **AI Improvement** | Portable workflow, memory, blind verification, handoff, small custom models, and multi-agent ops. | 13 | 3 | [AI Improvement](ai-improvement.md) |
| **Portable** | Modular local Derpy Home, Desktop shell, sandboxed VMs, and static online pages. | 4 | 17 | [Portable](portable.md) |
| **Connect** | Warehouses, databases, dbt, Apache Ossie, ETL/ELT pipelines, external datasets, and doc importers. | 7 | 1 | [Connect](connect.md) |
| **Playground** | Starters, pure-rows apps, Groovy, tabletop worlds, and small companions proving one store powers anything. | 8 | 8 | [Playground](playground.md) |
<!-- catalog:doorways:end -->

- **Full overlap table:** [Venn matrix](views/venn-matrix.md) (generated from `rows/bundles.csv`, zero duplicate module trees, arrows always inward to Core).
- **Narrative doorway pages:** [`pages/core.md`](../pages/core.md) and the top menu on [README.md](../README.md).
- **Honest status & boundary gaps:** [Receipts](receipts.md) (container-only vs Desktop-verified status, `core-line` relocations, planned Connect bridges, and [decision forks](../modules/forks/README.md)).
- **Verify every rule (`O1`–`O10`):** `python offerings/catalog.py check` (internal maintainer tools stay in `Workshop` and never install for users).
