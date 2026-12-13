<!-- catalog:nav:start -->
<!-- Drawn from offerings/rows/nav.csv by offerings/catalog.py. -->
[Home](../README.md) · [Offerings](README.md) · **Core** · [Studio](studio.md) · [AI Improvement](ai-improvement.md) · [Portable](portable.md) · [Connect](connect.md) · [Playground](playground.md) · [Receipts](receipts.md)
<!-- catalog:nav:end -->

# Core: the tight universal substrate

Core is deliberately small. Every offering in DERPYBase builds on it, and Core never imports or depends on any offering.

## The two-part gate

A component belongs in **Core** only if it passes **both** tests:

1. **Zero external dependency** ([spec CM-1](../spec/candidate-core-and-modules.md)): Python standard library + SQLite + plain browser (plus vendored, network-free browser assets). No vendor format, account, cloud service, or external runtime.
2. **Universal substrate:** removing it breaks the truth invariant or shared drawing layer that multiple offerings rely on. Domain apps (`groovy`, `dossier`, `apps/rowapp/packs/`) sit *on* Core, not *in* it.

## Two tight layers inside Core

- **`kernel` (~2.7k lines):** One tall table (`derpybase_mini.py`, `durability.py`) with typed facts, explicit holds, approvals, append-only history, two clocks, and replay; the base semantic contract & planner (`semantic_layer.py` — dictionary, join graph, grain/additivity, three honest result states); and stdlib CSV/JSONL/SQLite I/O with the licence gate (`io_core.py`, slated to move from `modules/data-io/` per `core-line` F2).
- **`universal-kit` (zero-dep browser primitives):** `viz-core` (charts, dashboards, Flows, Hybrids, Journeys, Snap, Feel themes, and `pagekit` with **zero Tableau or Power BI code**), `rowapp-engine` (pure-rows app runtime), reproducible kernel explainers, and the row-driven navigation pages (`pages/`, `offerings/`). Per Will's 2026-12-11 direction, keeping basic `viz-core` universal inside Core lets Studio, Portable, and Playground share one visual grammar while vendor BI compatibility stays strictly inside [Studio](studio.md).

## Try Core in 30 seconds

```sh
python -m unittest kernel/test_derpybase_mini.py kernel/test_semantic_layer.py
```

Read the short spec in [DERPYBASE-IN-BRIEF.md](../DERPYBASE-IN-BRIEF.md) or the [reference kernel guide](../kernel/README.md).

## Components in Core

<!-- catalog:table:start -->
<!-- Drawn from offerings/rows/components.csv and bundles.csv. -->
| Component | Kind | Status | Where today | What it does |
|---|---|---|---|---|
| **Kernel store and gate** (`kernel-store`) | core | shipped | [`kernel/derpybase_mini.py`](../kernel/derpybase_mini.py) | One tall SQLite store, admission gate, holds, approvals, durability, CLI, and two-clock replay. |
| **Base semantic contract and planner** (`semantic-contract`) | core | shipped | [`kernel/semantic_layer.py`](../kernel/semantic_layer.py) | Dictionary, join graph, grain/additivity, transposing, and three honest result states. |
| **Standard-library I/O and licence gate** (`io-basics`) | core | shipped | [`modules/data-io/io_core.py`](../modules/data-io/io_core.py) -> `kernel/io_basics.py` | CSV, JSONL, and SQLite readers/writers plus the licence check (stdlib only). |
| **DERPYBase specification** (`spec`) | content | shipped | [`spec/`](../spec/) | Normative spec, DERPYBASE-IN-BRIEF, and candidate clauses (core line, semantic layer). |
| **Universal visualization and page kit** (`viz-core`) | core | shipped | [`semantic-layer/ux/viz/`](../semantic-layer/ux/viz/) | Zero-dep SVG/HTML chart, dashboard, flow, hybrid, journey, theme, snap, and pagekit engine (no vendor BI code). |
| **Pure-rows app engine** (`rowapp-engine`) | core | shipped | [`apps/rowapp/rowapp.py`](../apps/rowapp/rowapp.py) | Shared stdlib runtime that draws complete CRUD and workflow apps directly from CSV rows. |
| **Architecture and pipeline explainers** (`explainers`) | core | shipped | [`semantic-layer/ux/pipeline_bridge.py`](../semantic-layer/ux/pipeline_bridge.py) | Reproducible visual explainers (pipeline, architecture, tall table, explain) rebuilt from the kernel. |
| **Core and offerings catalog rows** (`offerings-catalog`) | content | shipped | [`offerings/`](../offerings/) | Row-driven catalog, Venn-bundle map, top-bar navigation, and small offering READMEs. |
| **Top-menu doorway pages and diagrams** (`doorway-pages`) | content | shipped | [`pages/`](../pages/) | Short narrative pages behind the root README top bar plus row-driven SVG approach diagrams and module map. |
<!-- catalog:table:end -->
