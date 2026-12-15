<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | [Core](core.md) | **Studio** | [AI improvement](ai.md) | [Portable](portable.md) | [Connect](connect.md) | [Playground](playground.md) | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# DERPYBase Studio

**One semantic layer for every tool, and the interface people build in.** Studio is a Tableau- and Power BI-shaped workbench over the core: fields on the left, shelves on top, the canvas in the middle, right-click menus everywhere. It starts from a good default and adapts to the task as you work. Every chart, dashboard, pipeline step and architecture picture is drawn from rows.

**Tableau and Power BI compatibility lives only here.** The round trip, the plugins, "import your layer" and the BI-flavoured semantic layer upgrades are Studio modules, so the core stays small and someone who never touches BI never carries them. The floor is never less than those tools do and never more clicks to reach it.

## More of Studio

![The request "Cost per member by payer and specialty over time" is typed into Studio's dashboard. A step log fills in on the right: it reads "cost per member" as PMPM and "over time" as Month, refuses PMPM by specialty because member months have no specialty (a chasm trap), then a purple pointer drags Month, Payer and PMPM onto the shelves and pins the tile beside the starter dashboard](../docs/images/semantic-motion-ai-builds.gif)

*A rule-based planner builds this tile from the typed words and the dictionary, with no language model: a word it can't match is named, never guessed. It works through the same field list and shelves you use, and every number is computed live from the store. [More of Studio](../docs/24-studio-in-depth.md).*

**The workspace shapes itself to the task, and you stay in charge of it.** Studio opens with every tool at its home. Put a date on the shelves and the tools for change over time come forward on one marked strip, each saying why it came; swap the date for a category and they leave with their reason. Focus folds what the parity floor allows into a Tools bar that says what each tool is for, and a work style sets the theme, the layout and the spacing for how you like to work, from Learner to Cockpit. The layout is rows: a rule or a model can only propose rows, the gates refuse anything that would move a tool's home or bury one deeper than Tableau or Power BI does, and every change is one press to undo. [How it works](../semantic-layer/ux/adapt/README.md).

![Build as Studio ships, then a ghost of what Focus would fold, Focus itself, the For this task strip filling for a date on by, a card on a copy that opens down to the gates it passed, the workspace map with one drag that lands and one held back, X-ray, and Reset.](../docs/images/studio-adapt.gif)

**Start from the layer your team already has.** The page walks through a sample team's Tableau data source and Power BI model (Heronwood); to bring your own file today, use [bi-improve](../modules/bi-improve/README.md) for a `.tds` or [pbi-improve](../modules/pbi-improve/README.md) for a Power BI model. It opens on the layer as Tableau shows it, numbered captions, flat folders and database names, and one press makes it ours: every field keeps its Tableau name and gains a readable caption, a description, a folder, the table and column it comes from, its values and a chart of them, beside a graph of the model. Health meters and the data pane before and after show what changed. Take the captions, meanings and folders it proposes, or write your own, lay out a dashboard, and save native files back. Every field, table and measure name is kept.

<a href="../docs/gallery/bi-tools.md#your-tableau-or-power-bi-layer-in-a-better-one-and-a-dashboard-out"><img align="right" width="176" height="110" src="../docs/gallery/thumbs/your-layer-dashboard-out.gif" alt="A team's own Tableau data source is shown as Tableau's data pane, then one press turns it into our semantic layer: each name flies across and every field gains a caption, a description, where it comes from, its values and a chart, beside a graph of the model. Then a field is renamed, three sheets are laid out and a workbook is saved."></a>

*[Your layer in, a better one and a dashboard out](../modules/bi-your-layer/README.md). Tableau Desktop and Power BI Desktop both open the saved files as shipped.*

<br clear="right">

**It goes beyond dashboards.** The Flows tab draws where members go between care settings. You edit one thing, the nodes, and each field you snap onto them turns the same rows into a map, bubbles, a Sankey, an alluvial chart, moving dots or a network. Patient journeys takes the moving dots further: a week at an emergency department, one dot per patient, on the calendar clock.

![The Flows tab: one set of care rows becomes a map, bubbles, a Sankey, an alluvial chart, moving dots and a network as fields are snapped onto the nodes, then two nodes are merged by dragging.](../docs/images/flows.gif)

<a href="../docs/gallery/studio.md#patient-journeys-the-calendar-week"><img align="right" width="176" height="110" src="../docs/gallery/thumbs/journeys-week.gif" alt="Patient journeys on the calendar week: one dot per patient moving through an emergency department, with the map darkening at night."></a>

*[The Flows tab](../semantic-layer/ux/flow/README.md), built from nodes in front of you. [Patient journeys](../docs/27-patient-journeys.md) follows 1,414 invented patients from one week, each for 30 days.*

<br clear="right">

## Built in front of you

**Of the 88 clips here, 84 come out of the tools in this repository, four are illustrations, and more than 20 show the build itself.** Studio's Build tab snaps fields into a sentence and draws it. The Flows tab turns one set of rows into seven views by editing nodes. The row apps, the dossier and the evidence ladder replay their own stores from empty. The gallery says, for every feature, which tool builds it. The explainers that began as hand-written pages (the tower, the hourglass, tall to star, the hybrid layer, pivot and unpivot, same total, many worlds) can now be typed into the hybrids bench as a sentence, and the gallery shows each one built that way. The tower, many worlds and same total clips on this page are those Studio builds, shown in the bench's Present view. Patient journeys, which began as a page of its own, is now a mode of the Flows tab.

![Someone types "doctors linked by shared diagnoses, claims against paid" into the hybrids bench and the pieces snap in one by one as the scatter redraws. A second sentence asks for a link that cannot work, and the bench says why and offers the fix.](../docs/images/hybrids-build.gif)

*The [hybrids bench](../semantic-layer/ux/hybrids/) holds 18 forms. Ten are network and chart hybrids, each built independently by a different Claude agent (Haiku, Sonnet or Opus) from the same 785 invented claim rows, and an eleventh came from BEAST-Claude on another machine. The other seven are the explainers above. Each one is a sentence of pieces, so it can be rebuilt by picking pieces or by typing the view you want, planned in the page. [See the first ten](../docs/gallery/studio.md#ten-network-and-chart-hybrids).*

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
| [Serve](../modules/serve/README.md) | Views hosted for people who sign in, with the rights rows enforced on the server, sharing, subscriptions and alerts | [Portable](portable.md) |
| [BI parity scorecard](../modules/bi-parity/SCORECARD.md) | 103 Tableau and Power BI capabilities as rows, each with a proof in this repository that CI opens |  |
<!-- parts:end -->

**Try it:** [open Studio in your browser](https://free-william.github.io/Derpybase/), or see [every feature move](../docs/gallery/studio.md).
