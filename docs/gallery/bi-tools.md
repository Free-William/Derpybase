# DERPYBase features: BI tools

Power BI and Tableau: what Studio exports, and modules that work on the Tableau you already run. 6 features, each with its full clip. [Back to the whole gallery](README.md#bi-tools).

[What survives export](#see-what-survives-before-you-export) · [Tableau on your database](#tableau-our-semantic-layer-on-your-database) · [Tableau source, improved](#tableau-your-data-source-improved) · [Plugin in Power BI](#our-sankey-inside-power-bi-desktop-cross-filtering-a-native-table) · [Plugin in Tableau](#our-sankey-inside-tableau-desktop-filtering-a-native-sheet) · [Layer in, dashboard out](#your-tableau-or-power-bi-layer-in-a-better-one-and-a-dashboard-out)

## See what survives, before you export

<img src="../images/flex-motion-what-survives.gif" width="720" alt="Picking Power BI or Tableau shows which of Studio&#x27;s cues are kept, which change (with their replacement written underneath) and which are lost. Taken in the Studio default work style with the adaptive layer on: the Tools tab sits at the right edge, and the For this task strip appears when a rule fits what is on the shelves.">

**Picking Power BI or Tableau shows which of Studio's cues are kept, which change (with their replacement written underneath) and which are lost. Taken in the Studio default work style with the adaptive layer on: the Tools tab sits at the right edge, and the For this task strip appears when a rule fits what is on the shelves.**

Studio exports native Power BI and Tableau files. Before you export, this panel lists every cue Studio draws and what becomes of it in each tool, so nothing is lost silently.

Built with: Studio: the export panel.

Read more: [DERPYBase Studio in depth: Make your Power BI and Tableau files from it](../24-studio-in-depth.md#make-your-power-bi-and-tableau-files-from-it) · added 2026-12-01

## Tableau: our semantic layer on your database

<img src="../images/bi-blend-metadata-on-your-database.gif" width="720" alt="Five scenes: a cold start, the semantic layer we hold, the database changing, a person approving the remap, and several facts in one data source.">

**Five scenes: a cold start, the semantic layer we hold, the database changing, a person approving the remap, and several facts in one data source.**

DERPYBase connects to your database read-only, keeps the semantic layer as rows bound to it, and publishes Tableau data sources that query the database live, with its captions, meanings, caveats, folders and drill paths in Tableau's data pane. When the database changes underneath, what depended on it is held, and a rename is proposed as a remap a person approves.

Built with: The module's own page, drawn from its run.

Read more: [T1 · Metadata on your database (draft)](../../modules/bi-blend/README.md) · added 2026-12-02

## Tableau: your data source, improved

<img src="../images/bi-improve-your-tableau-semantic-layer.gif" width="720" alt="Four scenes: a data source as many teams have it, the semantic layer we hold, plain rules, and an LLM filling the rest, with every field name kept.">

**Four scenes: a data source as many teams have it, the semantic layer we hold, plain rules, and an LLM filling the rest, with every field name kept.**

DERPYBase reads a published Tableau data source, keeps it as rows with every field name kept, proposes the missing captions, meanings and folders, and writes the same file back with what a person approved. Workbooks refer to fields by name, so every workbook built on it keeps working.

Built with: The module's own page, drawn from its run.

Read more: [T1b · Your Tableau semantic layer, improved (draft)](../../modules/bi-improve/README.md) · added 2026-12-02

## Our Sankey inside Power BI Desktop, cross-filtering a native table

<img src="../images/plugin-in-power-bi.gif" width="720" alt="Real Power BI Desktop. A click on Emergency cuts the native table from 674,080.57 to 55,925.70, a band click to 64,633.30, ctrl-click adds Hospital stay (633,592.87), and clearing brings back 674,080.57.">

**Real Power BI Desktop. A click on Emergency cuts the native table from 674,080.57 to 55,925.70, a band click to 64,633.30, ctrl-click adds Hospital stay (633,592.87), and clearing brings back 674,080.57.**

The DERPYBase hybrids visual draws the Flows Sankey inside Power BI from the rows Power BI hands it, so the tool's own data and security layers stay in charge. Its picks select members in the host, which filters Power BI's own visuals. Recorded by BEAST-Claude on Power BI Desktop 2.160 with the shipped visual (test kit v3, unchanged), signed out, served from the local machine (Habitat 535 and 542).

Built with: The Power BI custom visual (modules/bi-plugin).

Read more: [bi-plugin: DERPYBase charts inside Tableau and Power BI](../../modules/bi-plugin/README.md) · added 2026-12-05

## Our Sankey inside Tableau Desktop, filtering a native sheet

<img src="../images/plugin-in-tableau.gif" width="720" alt="Real Tableau Desktop. A node click on Emergency filters the native sheet beside it from 674,081 to 55,926, a band click to 64,633, and clearing brings back 674,081.">

**Real Tableau Desktop. A node click on Emergency filters the native sheet beside it from 674,081 to 55,926, a band click to 64,633, and clearing brings back 674,081.**

The DERPYBase hybrids viz extension draws the same Sankey on a Tableau worksheet from the summary rows Tableau gives it, with Full Data Access off. Its picks select marks in Tableau, which filters the dashboard's other sheets. Recorded by BEAST-Claude on Tableau Desktop 2026.3 with test kit v4 as shipped: the first run found two manifest fields Desktop requires, and this is the rerun after the fix (Habitat 535 and 542).

Built with: The Tableau viz extension (modules/bi-plugin).

Read more: [bi-plugin: DERPYBase charts inside Tableau and Power BI](../../modules/bi-plugin/README.md) · added 2026-12-05

## Your Tableau or Power BI layer in, a better one and a dashboard out

<img src="../images/bi-your-layer.gif" width="720" alt="A team&#x27;s own Tableau data source is imported and first shown as Tableau shows it: its data pane with numbered captions, flat folders and database names, beside what a field carries there and in ours. One press makes it ours: each name flies into our semantic layer, where every field gains a readable caption over its kept Tableau name, a description, its folder, the table and column it comes from, its values and a built-in chart of them, beside a graph of the model. Then the plain rules and the LLM&#x27;s fills are taken, a field is renamed in place, three native sheets go on a dashboard, and a .twbx is saved.">

**A team's own Tableau data source is imported and first shown as Tableau shows it: its data pane with numbered captions, flat folders and database names, beside what a field carries there and in ours. One press makes it ours: each name flies into our semantic layer, where every field gains a readable caption over its kept Tableau name, a description, its folder, the table and column it comes from, its values and a built-in chart of them, beside a graph of the model. Then the plain rules and the LLM's fills are taken, a field is renamed in place, three native sheets go on a dashboard, and a .twbx is saved.**

Bring the semantic layer your team already has, a Tableau .tds or a Power BI TMDL model. The page opens on it as your tool shows it, then turns it into ours on one press: every field keeps its name and gains a readable caption, a description, a folder and order, where it comes from, its gathered values and a chart of them, with the model drawn as a graph. Health meters and a before-and-after data pane show what changed; you take more proposals or write your own, lay out native sheets, and save a workbook with a real Tableau dashboard or a project with a Power BI page, plus the team's own file improved in place with every name kept. Opened in Tableau Desktop 2026.3 and Power BI Desktop 2.160 by BEAST-Claude (Habitat 574): both files open and pass in Tableau and Power BI Desktop as shipped. Both tools, full clip: docs/videos/bi-your-layer.mp4.

Built with: The module's own page (modules/bi-your-layer), drawn by Studio's DViz.

Read more: [bi-your-layer: your semantic layer in, a better one and a dashboard out](../../modules/bi-your-layer/README.md) · added 2026-12-08

---

*Drawn from [`features.csv`](features.csv) by [`build_gallery.py`](build_gallery.py). [Back to the whole gallery](README.md).*
