# Semantic layer (DRAFT)

Part two of the semantic-layer work: **DERPYBase Studio**, a working developer interface for a semantic layer. Part one, the architecture and its reference code, is in [`docs/12-the-semantic-layer.md`](../docs/12-the-semantic-layer.md) and [`kernel/semantic_layer.py`](../kernel/semantic_layer.py). The UX design is in [`docs/13-semantic-layer-ux.md`](../docs/13-semantic-layer-ux.md). The **Power BI · Tableau** tab (import, author, export native files with a receipt) is in [`docs/14-studio-bi-roundtrip.md`](../docs/14-studio-bi-roundtrip.md) (draft).

```
cd semantic-layer/ux
python3 studio_bridge.py    # dictionary -> the gate -> store rows -> sem_* shapes -> studio.html
# then open studio.html in your browser; everything runs in the page

python3 pipeline_bridge.py  # stage-A inputs -> the kernel's gate -> pipeline.html (staging, gate, curate, store, views, wiki)
# then open pipeline.html in your browser
python3 -m unittest test_pipeline_bridge

python3 architecture_bridge.py  # both runs -> architecture.html (the whole architecture as one animated hourglass)
python3 -m unittest test_architecture_bridge
python3 tall_table_bridge.py     # kernel run -> tall_table.html (how it works: the tall table, three metaphors)
python3 -m unittest test_tall_table_bridge
```

**The whole road** ([`docs/16-studio-the-whole-road.md`](../docs/16-studio-the-whole-road.md), draft): `pipeline.html` brings Studio's visual vocabulary to the rest of the pipeline, on one real run of the reference kernel over the stage-A inputs. It reuses Studio's stylesheet and chart functions from `app.html` at build time instead of copying them.

**The whole architecture in one picture** ([`docs/17-the-whole-architecture.md`](../docs/17-the-whole-architecture.md), draft): `architecture.html` animates the shape of DERPYBase for a general audience (funnel, burst, gate, store, fan out, bloom), with every count read from the kernel run and Studio's model.

**How it works: the tall table** (same doc, draft): `tall_table.html` follows one real claim row as it tips over into tall rows, gains tags, lands in the one tall table and gets read by reports, told three ways (a tower of rows, baggage tags, index cards in one drawer).

**Status:** DRAFT, proposed. Built by Claude sessions on 2026-11-30 in a Claude Code cloud container, not the team's sandbox. Not reviewed. The numbers come from a simplified stage-A build, not the flagship build, and haven't been compared with the sealed answer key. The field context was written after its author opened the planted-case list, so it isn't blind.

**Second example: a tabletop campaign.** [`campaign/`](campaign/README.md) is a level-up advisor on the same pattern: campaign history plus SRD 5.2.1 rules in one semantic layer, an AI that builds the dashboard visibly, and picks that reach the character sheet through the gate. Design: [`docs/15-studio-campaign.md`](../docs/15-studio-campaign.md).
