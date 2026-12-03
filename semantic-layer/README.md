# Semantic layer (DRAFT)

Part two of the semantic-layer work: **DERPYbase Studio**, a working developer interface for a semantic layer. Part one, the architecture and its reference code, is in [`docs/12-the-semantic-layer.md`](../docs/12-the-semantic-layer.md) and [`kernel/semantic_layer.py`](../kernel/semantic_layer.py). The UX design is in [`docs/13-semantic-layer-ux.md`](../docs/13-semantic-layer-ux.md). The **Power BI · Tableau** tab (import, author, export native files with a receipt) is in [`docs/14-studio-bi-roundtrip.md`](../docs/14-studio-bi-roundtrip.md) (draft).

```
cd semantic-layer/ux
python studio_bridge.py     # dictionary -> the gate -> store rows -> sem_* shapes -> studio.html
open studio.html            # or double-click it; everything runs in the page

python pipeline_bridge.py   # stage-A inputs -> the kernel's gate -> pipeline.html (staging, gate, curate, store, views, wiki)
open pipeline.html
python -m unittest test_pipeline_bridge
```

**The whole road** ([`docs/16-studio-the-whole-road.md`](../docs/16-studio-the-whole-road.md), draft): `pipeline.html` brings Studio's visual vocabulary to the rest of the pipeline, on one real run of the reference kernel over the stage-A inputs. It reuses Studio's stylesheet and chart functions from `app.html` at build time instead of copying them.

**Status:** DRAFT, proposed. Built by Claude sessions on 2026-11-30 in a Claude Code cloud container, not the team's sandbox. Not reviewed. The numbers come from a simplified stage-A build, not the flagship build, and haven't been compared with the sealed answer key. The field context was written after its author opened the planted-case list, so it isn't blind.

**Second example: a tabletop campaign.** [`campaign/`](campaign/README.md) is a level-up advisor on the same pattern: campaign history plus SRD 5.2.1 rules in one semantic layer, an AI that builds the dashboard visibly, and picks that reach the character sheet through the gate. Design: [`docs/15-studio-campaign.md`](../docs/15-studio-campaign.md).
