# DERPYBase features: Pipeline

From a dropped file to the gate, and the decisions that release what it held. 6 features, each with its full clip. [Back to the whole gallery](README.md#pipeline).

[Drop a file](#drop-a-file-get-suggested-mappings) · [Staging wires](#staging-every-column-wired-to-its-key) · [Curate the holds](#curate-the-ai-works-the-hold-queue) · [Curation layers](#curation-choices-as-time-layers) · [Every row](#every-row-drawn-as-itself) · [Same total](#same-total-different-people)

## Drop a file, get suggested mappings

<img src="../images/pipeline-motion-drop-a-file.gif" width="720" alt="A generated claims file opens on the mapping canvas with dashed suggested wires from its columns to dictionary keys; each hover shows why a wire was suggested.">

**A generated claims file opens on the mapping canvas with dashed suggested wires from its columns to dictionary keys; each hover shows why a wire was suggested.**

Each suggestion carries a match score and its reason, such as "named like dob; values are dates", with the column's commonest values. A column with no good match gets no suggestion rather than a guess.

Built with: The pipeline page.

Read more: [DERPYBase Studio in depth: Where files arrive, and where holds get decided](../24-studio-in-depth.md#where-files-arrive-and-where-holds-get-decided) · added 2026-12-01

## Staging: every column wired to its key

<img src="../images/pipeline-motion-staging-map.gif" width="720" alt="Hovering a source column lights its wire to its dictionary key, then the AI pointer proposes a mapping for a new paid_amount column with its evidence.">

**Hovering a source column lights its wire to its dictionary key, then the AI pointer proposes a mapping for a new paid_amount column with its evidence.**

Staging shows where each source column lands in the dictionary, with its value shape and what intake did with it. When a file drifts, the AI proposes a mapping for the new column with name, value-shape and quartile evidence, as a row for a person to sign.

Built with: The pipeline page.

Read more: [DERPYBase Studio in depth: Where files arrive, and where holds get decided](../24-studio-in-depth.md#where-files-arrive-and-where-holds-get-decided) · added 2026-12-01

## Curate: the AI works the hold queue

<img src="../images/pipeline-motion-curate-ai.gif" width="720" alt="The AI pointer reads each hold, opens its chain, flips the choice card that releases it and adds a proposed decision row, from 10 holds to none.">

**The AI pointer reads each hold, opens its chain, flips the choice card that releases it and adds a proposed decision row, from 10 holds to none.**

Values the gate held wait in a queue with their reasons. The AI opens each chain from source column to intake to dictionary to gate and picks the choice that releases it, but it only proposes: each decision row waits for a person to sign.

Built with: The pipeline page.

Read more: [DERPYBase Studio in depth: Where files arrive, and where holds get decided](../24-studio-in-depth.md#where-files-arrive-and-where-holds-get-decided) · added 2026-12-01

## Curation choices as time layers

<img src="../images/pipeline-motion-curate-sheets.gif" width="320" alt="A time-layered Sankey with one layer per curation step, from &quot;0 · as recorded&quot; to &quot;5 · + SUSP-RVW added&quot;, stepping through the layers and settling into sheets.">

**A time-layered Sankey with one layer per curation step, from "0 · as recorded" to "5 · + SUSP-RVW added", stepping through the layers and settling into sheets.**

Each curation choice changes where rows flow. Drawing every step as its own layer shows what one decision moved, and the stack shows the whole sequence at once.

Built with: The pipeline page.

Read more: [DERPYBase Studio in depth: Where files arrive, and where holds get decided](../24-studio-in-depth.md#where-files-arrive-and-where-holds-get-decided) · added 2026-12-01

## Every row, drawn as itself

<img src="../images/rows-motion-regroup.gif" width="720" alt="22,203 marks, one per staged value, regroup from what the gate did, to tall facts by dictionary key, to two clocks, and open on one entity.">

**22,203 marks, one per staged value, regroup from what the gate did, to tall facts by dictionary key, to two clocks, and open on one entity.**

Every fact has the same shape, so every chart can be the same marks grouped by a different column. Nothing is summarized separately, so nothing can drift from the rows.

Built with: The pipeline page: the Every row tab.

Read more: [Every row, drawn as itself: an end-to-end pass on a data-made UX](../26-every-row.md) · added 2026-12-02

## Same total, different people

<img src="../images/studio-same-total.gif" width="720" alt="Built in Studio, then presented full screen: two dashboards both say 3 active customers. Each count is traced to its five rows: Birch counts only for Support, Cobalt only for Sales, and Cobalt&#x27;s blank contract end is read by an approved rule, not guessed.">

**Built in Studio, then presented full screen: two dashboards both say 3 active customers. Each count is traced to its five rows: Birch counts only for Support, Cobalt only for Sales, and Cobalt's blank contract end is read by an approved rule, not guessed.**

The five-row example. Matching captions don't collapse two measures: both stay, each under its own name, until the owners adopt one definition or rename one. Every mark traces to its source rows.

Built with: Built in Studio's Hybrids tab from a sentence, in the Presenter work style, shown in its Present view..

Read more: [Starter: two meanings of "active customer" (enterprise definitions, kept honest)](../../starters/two-meanings.md) · added 2026-12-04

---

*Drawn from [`features.csv`](features.csv) by [`build_gallery.py`](build_gallery.py). [Back to the whole gallery](README.md).*
