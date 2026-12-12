<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Core](core.md) | **Studio** | [AI improvement](ai.md) | [Portable](portable.md) | [Connect](connect.md) | [Playground](playground.md) | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# DERPYBase Studio

**One semantic layer for every tool, and the interface people build in.** Studio is a Tableau- and Power BI-shaped workbench over the core: fields on the left, shelves on top, the canvas in the middle, right-click menus everywhere. It starts from a good default and adapts to the task as you work. Every chart, dashboard, pipeline step and architecture picture is drawn from rows.

**Tableau and Power BI compatibility lives only here.** The round trip, the plugins, "import your layer" and the BI-flavoured semantic layer upgrades are Studio modules, so the core stays small and someone who never touches BI never carries them. The floor is never less than those tools do and never more clicks to reach it.

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [DERPYBase Studio](../docs/24-studio-in-depth.md) | Fields, Build, dashboards, the pipeline and the architecture over one semantic layer |  |
| [The viz kit](../semantic-layer/ux/viz/) | The default viewer's charts: every semantic-layer element is itself a viz, and Studio, Selves and team views draw with it | [Core](core.md) |
| [Semantic layer engine](../docs/12-the-semantic-layer.md) | Planner, relationships, transposing and result states: every architecture joined by keys, no cubes | [Core](core.md) |
| [Adaptive UX](../semantic-layer/ux/adapt/README.md) | A good default workspace that reshapes itself to the task, as rows |  |
| [The Flows tab](../semantic-layer/ux/flow/README.md) | Map, bubbles, Sankey, alluvial, moving dots and networks from one set of rows |  |
| [Patient journeys](../docs/27-patient-journeys.md) | The dot-flow viz type: journeys on an abstract care map | [Playground](playground.md) |
| [Power BI and Tableau round trip](../docs/14-studio-bi-roundtrip.md) | Studio's layer out to both desktop tools and back, every checked value matching |  |
| [Tableau on your database](../modules/bi-blend/README.md) | A tidy Tableau data pane on the database you already run | [Connect](connect.md) |
| [Improve a Tableau data source](../modules/bi-improve/README.md) | Fix up a Tableau data source you already have |  |
| [Tableau lint](../modules/bi-lint/) | Checks a Tableau layer against the rows |  |
| [Tableau publish](../modules/bi-publish/) | Publishes a checked layer to Tableau |  |
| [Power BI on your database](../modules/pbi-blend/README.md) | Power BI metadata on your database | [Connect](connect.md) |
| [Improve a Power BI model](../modules/pbi-improve/README.md) | Your Power BI semantic model, improved |  |
| [Our charts inside Tableau and Power BI](../modules/bi-plugin/README.md) | A Tableau viz extension and a Power BI custom visual, so the host keeps its data and security |  |
| [Bring your layer and leave three ways](../modules/bi-three-ways/README.md) | Your Tableau layer in, out as native sheets, our layer, or our visuals |  |
| [Your layer in, a better one out](../modules/bi-your-layer/README.md) | Import a Tableau or Power BI layer, enrich it, build a dashboard, save it back | [Connect](connect.md) |
| [Dataset library](../modules/library/README.md) | Outside datasets as rows: where each lives, its licence, credit and checksum, never the data itself | [Connect](connect.md) |
| [Swatch](../modules/swatch/) | Palette checks: contrast and colour-blind safety | [Playground](playground.md) |
| [The usability floor](../testing/usability/README.md) | Never less than Tableau or Power BI, never more clicks; measured by a probe, not a screenshot |  |
| [The semantic layer savant](../modules/savant/README.md) | A small model stored as rows that proposes a warehouse's semantic layer for a person or a rule to approve | [AI improvement](ai.md), [Connect](connect.md) |
| [Derpy Desktop](../modules/desktop/README.md) | Studio in its own window and your own Derpy in the tray, each face made of rows | [Portable](portable.md) |
| [Rights](../modules/rights/README.md) | Who may see which rows and columns, enforced by one evaluator and carried out to Tableau and Power BI | [Core](core.md) |
<!-- parts:end -->

**Try it:** [open Studio in your browser](https://free-william.github.io/Derpybase/), or see [every feature move](../docs/gallery/studio.md).
