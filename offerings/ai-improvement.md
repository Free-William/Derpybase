<!-- catalog:nav:start -->
<!-- Drawn from offerings/rows/nav.csv by offerings/catalog.py. -->
[Home](../README.md) · [Offerings](README.md) · [Core](core.md) · [Studio](studio.md) · **AI Improvement** · [Portable](portable.md) · [Connect](connect.md) · [Playground](playground.md) · [Receipts](receipts.md)
<!-- catalog:nav:end -->

# AI Improvement: process, memory, blind checks & small models

**Models were never the bottleneck. Process is.** Everything in this offering can be used on any repository or chat session — with or without the rest of DERPYBase — and each piece is its own module so teams adopt only what solves a real pain.

![Two sessions sharing one memory as rows](../docs/images/ai-process-memory.gif)

## Modular pieces, one discipline

- **Zero-install habits:** [Use the AI workflow anywhere](../docs/07-use-the-ai-workflow-anywhere.md) brings numbered plans, explicit source lists, named stops, and blind checks to any chat window with no software at all.
- **Continuity across models & sessions:** `switchboard` (shared bus and communities), `handover` (`DERPY.md`, allowance meters, manifest-hashed kits), `process-log` (numbered process rules, `process-seen` receipts, Boot Baton), `tasks` (move-gated work board), and `majordomo` (automatic fallback to local agents when a lead hits its allowance limit).
- **Evidence & calibration:** `forks` (decision forks, exploration depth, sealed append-only history, human-pick receipts), `history` (dated timeline of ideas, asks, PRs, and hardening counts), `terrain` (human-like next-ask tree with sealed forecasts), `almanac` (Brier-scored forecast ledger), `homes` (village route trees and sealed forecasts in Studio), and `green` (compute/energy/carbon/water ledger).
- **Small custom models as rows:** `savant` trains in seconds on a CPU, stores ~2,300 logistic-regression weights as rows, and proposes semantic roles, joins, captions, and hunches into `bi-improve` — with its first blind TPC-DS failure kept right beside its fix.

## Try it on any repo

```sh
python modules/forks/forks.py check
python modules/process-log/process.py status
```

Or read [How we work](../docs/03-how-we-work.md) and [Bring your own AI](../docs/32-bring-your-own-ai.md).

## Components in AI Improvement

<!-- catalog:table:start -->
<!-- Drawn from offerings/rows/components.csv and bundles.csv. -->
| Component | Kind | Status | Where today | What it does |
|---|---|---|---|---|
| **Portable AI workflow and guides** (`portable-workflow`) | content | shipped | [`docs/07-use-the-ai-workflow-anywhere.md`](../docs/07-use-the-ai-workflow-anywhere.md) | Zero-install AI discipline, visible pipelines, blind checks, field notes, and decision-trail guides. |
| **Switchboard bus and communities** (`switchboard`) | pack | shipped | [`modules/switchboard/`](../modules/switchboard/) | Team talk, work claims, memory, Selves, and play folded as rows across boxes. |
| **Cross-family agent handover kit** (`handover`) | pack | shipped | [`modules/handover/`](../modules/handover/) | DERPY.md, allowance meters, and manifest-hashed kits so any model family picks up cold. |
| **Process log and Boot Baton** (`process-log`) | pack | shipped | [`modules/process-log/`](../modules/process-log/) | Numbered process rules, process-seen read receipts, Boot Baton, tripwires, and behaviour probes. |
| **Decision forks ledger** (`forks`) | pack | shipped | [`modules/forks/`](../modules/forks/) | Sealed append-only log of options weighed, depth tried, human-pick receipts, and checks K1-K10. |
| **Project history and hardening timeline** (`history`) | pack | shipped | [`modules/history/`](../modules/history/) | Dated, name-free timeline of ideas, asks, pull requests, safety-net counts, and how fast ideas became work. |
| **Terrain next-ask explorer** (`terrain`) | pack | shipped | [`modules/terrain/`](../modules/terrain/) | Explores human-like next asks as a tree a few levels ahead with sealed forecasts so quirks surface early. |
| **Tasks and loose-ends tracker** (`tasks`) | pack | shipped | [`modules/tasks/`](../modules/tasks/) | Needs-you queue, Board, List, Tree, and Timeline views folded through move-row gates. |
| **Majordomo recovery route** (`majordomo`) | pack | shipped | [`modules/majordomo/`](../modules/majordomo/) | Installed fallback routing to local agents when a lead runs out of allowance or disconnects. |
| **Homes and agents Studio view** (`homes`) | pack | shipped | [`modules/homes/`](../modules/homes/) | Community village view, route trees, and sealed probability-tree forecasts inside Studio. |
| **Almanac forecast ledger** (`almanac`) | pack | shipped | [`modules/almanac/`](../modules/almanac/) | Dated probability forecasts scored with Brier scores when resolved (Orchard companion). |
| **Green Derpy compute ledger** (`green`) | pack | shipped | [`modules/green/`](../modules/green/) | Compute, energy, carbon, and water usage tracked as rows (doc 30). |
| **Semantic layer Savant small model** (`savant`) | adapter | shipped | [`modules/savant/`](../modules/savant/) | CPU-trained small model stored as ~2,300 weight rows proposing roles, joins, captions, and hunches. |

### Also bundled here (owned elsewhere)

| Component | Primary home | Role | Why bundled |
|---|---|---|---|
| **Tableau semantic layer improver (T1b)** (`bi-improve`) | [Studio](studio.md) | integration | Savant proposes semantic captions, joins, and folders directly into bi-improve's fill step. |
| **Swatch palette gate** (`swatch`) | [Studio](studio.md) | optional-panel | Automated WCAG and colour-blind palette gate usable in any repo's AI workflow. |
| **Sandboxed Linux VM fleet** (`fleet`) | [Portable](portable.md) | integration | Multi-agent teams spin up isolated Linux VMs for unattended sandboxed agent runs. |
<!-- catalog:table:end -->
