<!-- catalog:nav:start -->
<!-- Drawn from offerings/rows/nav.csv by offerings/catalog.py. -->
[Home](../README.md) · [Offerings](README.md) · [Core](core.md) · [Studio](studio.md) · [AI Improvement](ai-improvement.md) · [Portable](portable.md) · [Connect](connect.md) · [Playground](playground.md) · **Receipts**
<!-- catalog:nav:end -->

# Receipts: unproven claims, kept mistakes & decision forks

Most repositories put marketing in the top bar and bury caveats in issue trackers. DERPYBase already records its receipts as rows, so this page surfaces them in primary navigation.

![Status replayed as an evidence ladder](../docs/images/evidence-ladder.gif)

## 1. Container-only vs opened-in-real-tool status

A passing unit test in a Linux container is **not** proof that Tableau Desktop, Power BI Desktop, or a real warehouse opened the file. Every feature climbs a visible evidence ladder in [STATUS.md](../STATUS.md) and [project/README.md](../project/README.md):

- **Opened in real Desktops:** Studio exports, `bi-blend`, `bi-improve`, `bi-your-layer`, and Groovy ToyView have real Power BI Desktop / Tableau Desktop receipts.
- **Container / mocked-host only (explicitly marked not yet verified live):** `bi-publish` (mocked REST stand-in), `pbi-blend` / `pbi-improve` / `rights` (TOM/schema-validated, awaiting real Desktop open), `dbt-side` (real dbt Core + DuckDB, awaiting real team warehouse), and `tabletop` (tests pass, awaiting live play).

## 2. Mutation catch rates & kept mistakes

Every major module ships deliberate breaks (`mutants.csv` via `tools/mutate/run.py`) so tests must prove they catch real bugs, and fresh-eyes reviews from separate model families catch what authors miss ([the story so far](../docs/22-the-story-so-far.md#fast-and-tight)). When a blind test fails — such as Savant's first blind run on TPC-DS — **the failure stays committed beside the fix** instead of being scrubbed from history.

## 3. The Decision Fork Graveyard

When agents weigh more than one plausible road, [modules/forks](../modules/forks/README.md) records the options explored, their branches, why one was chosen, which options remain `saved` with `revisit_if` triggers, and which were kept as `data` — including this reorg fork (`fork:reorg/antigravity-derpy` vs our measured pure-facets alternative `fork:reorg/antigravity-facets`).

## 4. Open relocations & planned gaps (from catalog rows)

Nothing in this catalog moves files yet; the table below lists every known boundary cleanup (`core-line` findings) and planned Connect item tracked in `offerings/rows/components.csv`:

<!-- catalog:receipts:start -->
<!-- Drawn from offerings/rows/components.csv (relocations & planned items). -->
| Component | Primary home | Status | Path today -> proposed | Note |
|---|---|---|---|---|
| **Standard-library I/O and licence gate** (`io-basics`) | core | shipped | `modules/data-io/io_core.py` -> `kernel/io_basics.py` | core-line F2: currently sits under modules/data-io/ |
| **Universal visualization and page kit** (`viz-core`) | core | shipped | `semantic-layer/ux/viz/` -> `semantic-layer/ux/viz/` | Split at vendor line: shares ux/{viz,dash,flow,hybrids,hybtab,journeys,snap,feel,pagekit,picker,blocks,plan} |
| **Studio workbench shell** (`studio-shell`) | studio | shipped | `semantic-layer/ux/studio.html` -> `semantic-layer/ux/studio.html` | core-line F4: BI export panel profile rows move to bi-roundtrip |
| **Power BI and Tableau file writers** (`bi-roundtrip`) | studio | shipped | `kernel/bi_roundtrip.py` -> `modules/bi-roundtrip/` | core-line F1: currently sits under kernel/ (bi_roundtrip, bi_flex, bi_demo) |
| **Derpy Home and zero-admin installer** (`installer`) | portable | shipped | `installer/` -> `installer/` | core-line F7/F10: tiles move to manifests; Postgres control moves to Connect |
| **Shared database connections** (`dbconnect`) | connect | shipped | `modules/bi-blend/dbconnect.py` -> `modules/connect/` | core-line F5: currently lives inside modules/bi-blend/ |
| **Enterprise ETL and warehouse metadata bridges** (`etl-metadata-bridges`) | connect | planned | `docs/20-data-in-and-out.md` -> `modules/etl-bridges/` | Roadmap item (Will 2026-12-11) |
| **Business process and documentation importers** (`business-doc-importers`) | connect | planned | `docs/09-where-it-can-go.md` -> `modules/doc-import/` | Roadmap item (Will 2026-12-11) |
<!-- catalog:receipts:end -->

Verify every catalog rule yourself:

```sh
python offerings/catalog.py check
```
