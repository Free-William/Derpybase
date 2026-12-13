<!-- catalog:nav:start -->
<!-- Drawn from offerings/rows/nav.csv by offerings/catalog.py. -->
[Home](../README.md) · [Offerings](README.md) · [Core](core.md) · [Studio](studio.md) · [AI Improvement](ai-improvement.md) · **Portable** · [Connect](connect.md) · [Playground](playground.md) · [Receipts](receipts.md)
<!-- catalog:nav:end -->

# Portable: modular local Home, Desktop shell, VMs & static web

Run DERPYBase where you are — on your laptop with no admin rights, in a native tray window, in unattended sandboxed Linux VMs, or directly in a browser with zero install. Portable is **modular**: it ships [Core](core.md) plus whichever offerings you toggle on through `installer/packages.csv` and module manifests.

![Derpy Home: install, open, and load a file locally](../docs/images/derpy-home.gif)

## Four ways Portable runs

- **Local Derpy Home (`installer/`):** One command or double-click launches a local server and `derpy` CLI with no cloud account and no admin rights. Drop a file, approve what each column means, and load through Core's gate. Optional extras (`everything`, `postgres`, `ossie`, `dbt`) stay licence-gated in `packages.csv`.
- **Two desktop faces, one shell (`modules/desktop/`):** A single small Tauri shell configured entirely by CSV rows — `faces/derpy.csv` opens **Derpy Desktop** (Home, linked boxes, helpers in your tray), while `faces/studio.csv` opens **Studio Desktop**.
- **Sandboxed VM fleet (`modules/fleet/`):** Declare Linux VMs (QEMU or WSL) as rows on the switchboard so isolated jobs spin up, work, and tear down automatically after one host grant.
- **Static online pages (`site/`):** Zero-install static HTML pages (Studio, Groovy, gallery, explainers, evidence) runnable from GitHub Pages or disk with no backend at all.

## Try Portable locally

```sh
python installer/derpy.py doctor
```

Read the full install guide in [installer/README.md](../installer/README.md) or [modules/desktop/README.md](../modules/desktop/README.md).

## Components in Portable

<!-- catalog:table:start -->
<!-- Drawn from offerings/rows/components.csv and bundles.csv. -->
| Component | Kind | Status | Where today | What it does |
|---|---|---|---|---|
| **Derpy Home and zero-admin installer** (`installer`) | core | shipped | [`installer/`](../installer/) | Local Derpy Home server, derpy CLI, licence-gated packages.csv options, and container sandbox. |
| **Derpy Desktop and Studio Desktop shell** (`desktop`) | adapter | shipped | [`modules/desktop/`](../modules/desktop/) | One small Tauri shell with two data-driven faces (faces/studio.csv and faces/derpy.csv tray app). |
| **Sandboxed Linux VM fleet** (`fleet`) | adapter | shipped | [`modules/fleet/`](../modules/fleet/) | Unattended Linux VMs declared as rows on the switchboard (QEMU and WSL). |
| **Static online DERPYBase site** (`site`) | content | shipped | [`site/`](../site/) | Zero-install static GitHub Pages bundle for Studio, Groovy, gallery, and published evidence. |

### Also bundled here (owned elsewhere)

| Component | Primary home | Role | Why bundled |
|---|---|---|---|
| **Universal visualization and page kit** (`viz-core`) | [Core](core.md) | foundation | Derpy Home and static online pages render charts and visual explainers with zero vendor BI code. |
| **Pure-rows app engine** (`rowapp-engine`) | [Core](core.md) | foundation | Derpy Home runs pure-rows apps locally on the shared stdlib engine. |
| **Architecture and pipeline explainers** (`explainers`) | [Core](core.md) | optional-panel | Derpy Home and the static site ship interactive explainers for first-time visitors. |
| **Top-menu doorway pages and diagrams** (`doorway-pages`) | [Core](core.md) | optional-panel | Derpy Home and the static site reuse the short doorway pages and row-driven SVG diagrams. |
| **Studio workbench shell** (`studio-shell`) | [Studio](studio.md) | optional-panel | Toggle Studio on inside Derpy Home or Studio Desktop when you want visual BI authoring. |
| **Portable AI workflow and guides** (`portable-workflow`) | [AI Improvement](ai-improvement.md) | optional-panel | Derpy Home ships the portable AI workflow cards alongside local data curation. |
| **Switchboard bus and communities** (`switchboard`) | [AI Improvement](ai-improvement.md) | integration | Derpy Desktop links computers and wakes helpers over the switchboard bus. |
| **Cross-family agent handover kit** (`handover`) | [AI Improvement](ai-improvement.md) | integration | Derpy Home ships DERPY.md and the handover kit so local agents share one memory. |
| **Tasks and loose-ends tracker** (`tasks`) | [AI Improvement](ai-improvement.md) | optional-panel | Derpy Home exposes the Needs-you and Tasks board directly in the local shell. |
| **Majordomo recovery route** (`majordomo`) | [AI Improvement](ai-improvement.md) | integration | The five-minute box link check runs Majordomo recovery outside every agent. |
| **Project history and hardening timeline** (`history`) | [AI Improvement](ai-improvement.md) | optional-panel | Browse the dated idea timeline and hardening receipts locally inside Derpy Home. |
| **Green Derpy compute ledger** (`green`) | [AI Improvement](ai-improvement.md) | optional-panel | Local boxes log compute and energy rows into the green ledger. |
| **Data in and out adapters** (`data-io`) | [Connect](connect.md) | optional-panel | Derpy Home bring-in and send-out use data-io when the user enables DuckDB/Excel/Parquet/Postgres options. |
| **Eleven domain starters** (`starters`) | [Playground](playground.md) | optional-panel | Derpy Home offers starters for a person's first five minutes on a new store. |
| **Six pure-rows business apps** (`rowapp-packs`) | [Playground](playground.md) | optional-panel | Install individual ~50-line CSV apps inside Derpy Home as needed. |
| **Dossier career and resume builder** (`dossier`) | [Playground](playground.md) | optional-panel | Run Dossier privately on your own computer inside Derpy Home. |
| **Groovy beat maker and Loft studio** (`groovy`) | [Playground](playground.md) | demo | Ships as a zero-install browser page on the static online site. |
<!-- catalog:table:end -->
