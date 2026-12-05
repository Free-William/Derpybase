# DERPYBase features: BI tools

Power BI and Tableau: what Studio exports, and modules that work on the Tableau you already run. 3 features, each with its full clip. [Back to the whole gallery](README.md#bi-tools).

[What survives export](#see-what-survives-before-you-export) · [T1: layer on your DB](#tableau-t1-our-semantic-layer-on-your-database) · [T1b: improve Tableau](#tableau-t1b-your-data-source-improved)

## See what survives, before you export

<img src="../images/flex-motion-what-survives.gif" width="720" alt="Picking Power BI or Tableau shows which of Studio's cues are kept, which change (with their replacement written underneath) and which are lost.">

**Picking Power BI or Tableau shows which of Studio's cues are kept, which change (with their replacement written underneath) and which are lost.**

Studio exports native Power BI and Tableau files. Before you export, this panel lists every cue Studio draws and what becomes of it in each tool, so nothing is lost silently.

Built with: Studio: the export panel.

Read more: [DERPYBase Studio in depth: Make your Power BI and Tableau files from it](../24-studio-in-depth.md#make-your-power-bi-and-tableau-files-from-it) · added 2026-12-01

## Tableau T1: our semantic layer on your database

<img src="../images/bi-blend-metadata-on-your-database.gif" width="720" alt="Five scenes: a cold start, the semantic layer we hold, the database changing, a person approving the remap, and several facts in one data source.">

**Five scenes: a cold start, the semantic layer we hold, the database changing, a person approving the remap, and several facts in one data source.**

DERPYBase connects to your database read-only, keeps the semantic layer as rows bound to it, and publishes Tableau data sources that query the database live, with its captions, meanings, caveats, folders and drill paths in Tableau's data pane. When the database changes underneath, what depended on it is held, and a rename is proposed as a remap a person approves.

Built with: The module's own page, drawn from its run.

Read more: [T1 · Metadata on your database (draft)](../../modules/bi-blend/README.md) · added 2026-12-02

## Tableau T1b: your data source, improved

<img src="../images/bi-improve-your-tableau-semantic-layer.gif" width="720" alt="Four scenes: a data source as many teams have it, the semantic layer we hold, plain rules, and an LLM filling the rest, with every field name kept.">

**Four scenes: a data source as many teams have it, the semantic layer we hold, plain rules, and an LLM filling the rest, with every field name kept.**

DERPYBase reads a published Tableau data source, keeps it as rows with every field name kept, proposes the missing captions, meanings and folders, and writes the same file back with what a person approved. Workbooks refer to fields by name, so every workbook built on it keeps working.

Built with: The module's own page, drawn from its run.

Read more: [T1b · Your Tableau semantic layer, improved (draft)](../../modules/bi-improve/README.md) · added 2026-12-02

---

*Drawn from [`features.csv`](features.csv) by [`build_gallery.py`](build_gallery.py). [Back to the whole gallery](README.md).*
