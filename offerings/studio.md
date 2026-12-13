<!-- catalog:nav:start -->
<!-- Drawn from offerings/rows/nav.csv by offerings/catalog.py. -->
[Home](../README.md) · [Offerings](README.md) · [Core](core.md) · **Studio** · [AI Improvement](ai-improvement.md) · [Portable](portable.md) · [Connect](connect.md) · [Playground](playground.md) · [Receipts](receipts.md)
<!-- catalog:nav:end -->

# Studio: visual semantic workbench & BI compatibility

Author your semantic definitions once on Core's rows, explore them in an adaptive visual workspace, and blend with **Tableau** and **Power BI** without rewriting what your team already runs.

![Slicers and click to cross-filter in Studio](../docs/images/studio-slicers.gif)

## What lives in Studio (and what doesn't)

- **Owned by Studio:** The interactive workbench shell (`studio.html`, `adapt`, `dock`, `forms`, `byom`), row/column governance (`rights`), every **Tableau and Power BI adapter** (`bi-roundtrip`, `bi-blend`, `bi-improve`, `bi-lint`, `bi-publish`, `bi-plugin`, `bi-three-ways`, `bi-your-layer`, `pbi-blend`, `pbi-improve`), and visual quality companions (`swatch` palette gate, `pinboard`).
- **Stays in Core (`universal-kit`):** The vendor-free chart, flow, hybrid, journey, and theme engine (`viz-core`) lives in [Core](core.md) so Portable and Playground can draw without pulling in BI adapters.
- **Stays in Connect:** Warehouse/pipeline connectors (`data-io`, `dbconnect`, `dbt-side`, `ossie`) live in [Connect](connect.md) and plug into Studio by bundle reference.

Every authoring change in Studio is held to the [usability floor](../testing/usability/README.md) (never fewer capabilities or deeper nesting than Tableau or Power BI) and the gamer check (visible flow lines, state at a glance, optional sound with remembered mute).

## Try Studio now

Open the hosted browser build at [free-william.github.io/Derpybase](https://free-william.github.io/Derpybase/), or read [Studio in depth](../docs/24-studio-in-depth.md) and [Your layer in, a dashboard out](../modules/bi-your-layer/README.md):

```sh
python semantic-layer/ux/store_studio.py --help
```

## Components in Studio

<!-- catalog:table:start -->
<!-- Drawn from offerings/rows/components.csv and bundles.csv. -->
| Component | Kind | Status | Where today | What it does |
|---|---|---|---|---|
| **Studio workbench shell** (`studio-shell`) | core | shipped | [`semantic-layer/ux/studio.html`](../semantic-layer/ux/studio.html) | Model Map, Build, Present mode & exports, adaptive workspace (adapt, dock, forms), BYOM ask box, and Studio on your own store. |
| **Row and column rights** (`rights`) | pack | shipped | [`modules/rights/`](../modules/rights/) | Row security, column masking, capabilities, small-cell suppression, four-eyes, and time travel. |
| **Power BI and Tableau file writers** (`bi-roundtrip`) | adapter | shipped | [`kernel/bi_roundtrip.py`](../kernel/bi_roundtrip.py) -> `modules/bi-roundtrip/` | Native .pbip/PBIR and .twb emitters plus Studio export panel data. |
| **Tableau metadata on your database (T1/T1c)** (`bi-blend`) | adapter | shipped | [`modules/bi-blend/`](../modules/bi-blend/) | Blend DERPYBase semantic metadata onto your existing database for Tableau Desktop. |
| **Tableau semantic layer improver (T1b)** (`bi-improve`) | adapter | shipped | [`modules/bi-improve/`](../modules/bi-improve/) | Read a team's Tableau .tds, propose cleaner captions, folders, and lint fixes, and write back. |
| **Tableau and Power BI semantic linter (T7)** (`bi-lint`) | adapter | shipped | [`modules/bi-lint/`](../modules/bi-lint/) | Read-only lint checks over Tableau workbooks and BI semantic layers. |
| **Tableau Server and Cloud publisher (T6)** (`bi-publish`) | adapter | shipped | [`modules/bi-publish/`](../modules/bi-publish/) | Publish approved datasources and workbooks to Tableau Server or Cloud. |
| **DERPYBase charts inside Tableau and Power BI** (`bi-plugin`) | adapter | shipped | [`modules/bi-plugin/`](../modules/bi-plugin/) | Run Studio's viz-core charts as a Tableau viz extension and a Power BI custom visual. |
| **BI three-ways comparison** (`bi-three-ways`) | adapter | shipped | [`modules/bi-three-ways/`](../modules/bi-three-ways/) | Side-by-side comparison of the same semantic layer in Studio, Tableau, and Power BI. |
| **Your BI layer in and dashboard out** (`bi-your-layer`) | adapter | shipped | [`modules/bi-your-layer/`](../modules/bi-your-layer/) | Import an existing Tableau or Power BI layer, enrich it visually, and export native files back. |
| **Power BI metadata on your database (P1)** (`pbi-blend`) | adapter | shipped | [`modules/pbi-blend/`](../modules/pbi-blend/) | Power BI semantic metadata on your database from the same rows as T1. |
| **Power BI semantic model improver (P1b)** (`pbi-improve`) | adapter | shipped | [`modules/pbi-improve/`](../modules/pbi-improve/) | Import a Power BI model, propose improvements via rows, and write TOM-valid output back. |
| **Swatch palette gate** (`swatch`) | pack | shipped | [`modules/swatch/`](../modules/swatch/) | WCAG contrast and colour-blind tell-apart checker for palettes (Kite companion). |
| **Pinboard portfolio gate** (`pinboard`) | pack | shipped | [`modules/pinboard/`](../modules/pinboard/) | Signs finished visual art into a portfolio with brief, critics, licence lane, and editable source. |

### Also bundled here (owned elsewhere)

| Component | Primary home | Role | Why bundled |
|---|---|---|---|
| **Universal visualization and page kit** (`viz-core`) | [Core](core.md) | foundation | Studio's charts, dashboards, Flows, Hybrids, Snap, and Feel themes all draw through universal viz-core. |
| **Architecture and pipeline explainers** (`explainers`) | [Core](core.md) | optional-panel | Studio embeds the pipeline, architecture, and tall-table explainers beside authoring. |
| **Terrain next-ask explorer** (`terrain`) | [AI Improvement](ai-improvement.md) | optional-panel | Walks Studio dashboard trees ahead of users so late UX quirks turn up before release. |
| **Homes and agents Studio view** (`homes`) | [AI Improvement](ai-improvement.md) | optional-panel | Homes and agents opens as a native Studio workspace (studio.html?source=homes). |
| **Semantic layer Savant small model** (`savant`) | [AI Improvement](ai-improvement.md) | optional-panel | Feeds Studio's Ask box and semantic layer enrichment with CPU-local weight rows. |
| **Derpy Desktop and Studio Desktop shell** (`desktop`) | [Portable](portable.md) | optional-panel | The faces/studio.csv configuration turns the Tauri shell into DERPYBase Studio Desktop. |
| **Static online DERPYBase site** (`site`) | [Portable](portable.md) | demo | Publishes the zero-install interactive Studio demo to GitHub Pages. |
| **Data in and out adapters** (`data-io`) | [Connect](connect.md) | integration | Feeds warehouse and file sources into Studio through the same admission gate. |
| **Shared database connections** (`dbconnect`) | [Connect](connect.md) | integration | Shared Postgres connection layer used by bi-blend, bi-improve, and pbi-improve. |
| **Apache Ossie open semantic exchange** (`ossie`) | [Connect](connect.md) | integration | Imports and exports Studio's semantic layer in the open Apache Ossie standard. |
| **Groovy beat maker and Loft studio** (`groovy`) | [Playground](playground.md) | demo | Proves Studio's adaptive workspace turns into a full music studio purely from CSV rows. |
| **Campaign Studio level-up advisor** (`campaign`) | [Playground](playground.md) | demo | Campaign Studio demonstrates domain-specific Studio authoring on 5e SRD rows. |
<!-- catalog:table:end -->
