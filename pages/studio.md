<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | [Core](core.md) | [Brain Carnival](brain-carnival.md) | [Derpish](derpish.md) | **Studio** | [Enterprise](enterprise.md) | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# DERPYBase Studio

**The interface people build in.** Studio is a Tableau- and Power BI-shaped workbench over the core: fields on the left, shelves on top, the canvas in the middle, right-click menus everywhere. It starts from a good default and adapts to the task as you work. Every chart, dashboard, pipeline step and architecture picture is drawn from rows.

## More of Studio

![The request "Cost per member by payer and specialty over time" is typed into Studio's dashboard. A step log fills in on the right: it reads "cost per member" as PMPM and "over time" as Month, refuses PMPM by specialty because member months have no specialty (a chasm trap), then a purple pointer drags Month, Payer and PMPM onto the shelves and pins the tile beside the starter dashboard](../docs/images/semantic-motion-ai-builds.gif)

*A rule-based planner builds this tile from the typed words and the dictionary, with no language model: a word it can't match is named, never guessed. It works through the same field list and shelves you use, and every number is computed live from the store. [More of Studio](../docs/24-studio-in-depth.md).*

**The workspace shapes itself to the task, and you stay in charge of it.** Studio opens with every tool at its home. Put a date on the shelves and the tools for change over time come forward on one marked strip, each saying why it came; swap the date for a category and they leave with their reason. Focus folds what the parity floor allows into a Tools bar that says what each tool is for, and a work style sets the theme, the layout and the spacing for how you like to work, from Learner to Cockpit. The layout is rows: a rule or a model can only propose rows, the gates refuse anything that would move a tool's home or bury one deeper than Tableau or Power BI does, and every change is one press to undo. [How it works](../semantic-layer/ux/adapt/README.md).

![Build as Studio ships, then a ghost of what Focus would fold, Focus itself, the For this task strip filling for a date on by, a card on a copy that opens down to the gates it passed, the workspace map with one drag that lands and one held back, X-ray, and Reset.](../docs/images/studio-adapt.gif)

**It goes beyond dashboards.** The Flows tab draws where members go between care settings. You edit one thing, the nodes, and each field you snap onto them turns the same rows into a map, bubbles, a Sankey, an alluvial chart, moving dots or a network. Patient journeys takes the moving dots further: a week at an emergency department, one dot per patient, on the calendar clock.

![The Flows tab: one set of care rows becomes a map, bubbles, a Sankey, an alluvial chart, moving dots and a network as fields are snapped onto the nodes, then two nodes are merged by dragging.](../docs/images/flows.gif)

<a href="../docs/gallery/studio.md#patient-journeys-the-calendar-week"><img align="right" width="176" height="110" src="../docs/gallery/thumbs/journeys-week.gif" alt="Patient journeys on the calendar week: one dot per patient moving through an emergency department, with the map darkening at night."></a>

*[The Flows tab](../semantic-layer/ux/flow/README.md), built from nodes in front of you. [Patient journeys](../docs/27-patient-journeys.md) follows 1,414 invented patients from one week, each for 30 days.*

<br clear="right">

## Built in front of you

**Of the 88 clips here, 84 come out of the tools in this repository, four are illustrations, and more than 20 show the build itself.** Studio's Build tab snaps fields into a sentence and draws it. The Flows tab turns one set of rows into seven views by editing nodes. The row apps, the dossier and the evidence ladder replay their own stores from empty. The gallery says, for every feature, which tool builds it. The explainers that began as hand-written pages (the tower, the hourglass, tall to star, the hybrid layer, pivot and unpivot, same total, many worlds) can now be typed into the hybrids bench as a sentence, and the gallery shows each one built that way. The tower, many worlds and same total clips on this page are those Studio builds, shown in the bench's Present view. Patient journeys, which began as a page of its own, is now a mode of the Flows tab.

![Someone types "doctors linked by shared diagnoses, claims against paid" into the hybrids bench and the pieces snap in one by one as the scatter redraws. A second sentence asks for a link that cannot work, and the bench says why and offers the fix.](../docs/images/hybrids-build.gif)

*The [hybrids bench](../semantic-layer/ux/hybrids/) holds 18 forms. Ten are network and chart hybrids, each built independently by a different Claude agent (Haiku, Sonnet or Opus) from the same 785 invented claim rows, and an eleventh came from BEAST-Claude on another machine. The other seven are the explainers above. Each one is a sentence of pieces, so it can be rebuilt by picking pieces or by typing the view you want, planned in the page. [See the first ten](../docs/gallery/studio.md#ten-network-and-chart-hybrids).*

## Showcases: past the dashboard

**If something made of data can be rows, it shows up here first.** A full music studio made of rows. Six business apps of about 50 lines of CSV each. A tabletop campaign as a semantic layer. Small worlds, from a field journal to a museum of impossible objects, each with one refusal it must keep. They're here to show Studio and the core carrying things far from a dashboard, not as products of their own.

### Groovy

**The same Studio that builds a claims dashboard becomes a music workspace.** The clip opens for a moment on a finished song already playing in DERPYBase Studio: [Mauiwowi by Alf42red (Armin Heller)](https://lmms.io/lsp/?action=show&file=819), rebuilt as rows with every note from the author's own project, sung by a cat choir. Then it rewinds, undoing change after change, and the build replays from an empty page, one ask at a time. Each ask proposes only rows that the page's own rules accept or refuse, and the mixer, the loop, tempo, an instrument, song charts and routing come forward as the rows that need them arrive. Back at the finished song, a person asks for something wild and a die picks it: the whole studio turns to meat, then sinks under the sea.

![A song plays in DERPYBase Studio's Groovy workspace while a cat choir sings each channel. The studio rewinds through its changes to an empty page, and the recorded build replays: asks land as rows and the mixer, arrangement, instrument, song charts and routing come forward as their rows arrive. Back on the finished song, a die rolls and the studio turns to meat, then rolls again and goes under the sea.](../docs/images/groovy-in-studio.gif)

**[Open Groovy in the running Studio](https://free-william.github.io/Derpybase/groovy.html?groovy)**: press "Replay the build" to watch the recorded build land one ask after another, or "One ask at a time" to step through and change things by hand between asks. Nothing to install, and sound stays off until you turn it on.

**The song is data.** Every sound, channel, dial, pattern, note, clip, route and panel is a row in a CSV table, and the page is drawn from those rows. Each edit appends rows, so undo, redo and a replay of the whole session from empty come from the data, the way history does for a claim. The pattern carried it on its own, with Studio's synthesised voices and look.

*[Groovy](../modules/groovy/loft/README.md) started as [a step sequencer](../modules/groovy/README.md) built from one prompt, then eight more, [all written down before any build](../modules/groovy/receipt/prompts.md). It opens sheet music (MusicXML) and MIDI files, and what doesn't fit is held and listed on a receipt, never guessed. It also plays inside Tableau and Power BI (PR 105) from the host's own rows: in Power BI Desktop 2.160 and Tableau Desktop 2026.3 it played with sound after a click and kept playing through a filter. The rules that bring each panel forward are rows in the kit too.*

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [DERPYBase Studio](../docs/24-studio-in-depth.md) | Fields, Build, dashboards, the pipeline and the architecture over one semantic layer |  |
| [The viz kit](../semantic-layer/ux/viz/) | The default viewer's charts: every semantic-layer element is itself a viz, and Studio, Selves and team views draw with it | [Core](core.md) |
| [Semantic layer engine](../docs/12-the-semantic-layer.md) | Planner, relationships, transposing and result states: every architecture joined by keys, no cubes | [Core](core.md), [Enterprise](enterprise.md) |
| [The definition asks](../modules/definition-asks/README.md) | When two rules give the same count but name different people, compare the disputed cases and save which rule fits |  |
| [Adaptive UX](../semantic-layer/ux/adapt/README.md) | A good default workspace that reshapes itself to the task, as rows |  |
| [The Flows tab](../semantic-layer/ux/flow/README.md) | Map, bubbles, Sankey, alluvial, moving dots and networks from one set of rows |  |
| [Patient journeys](../docs/27-patient-journeys.md) | The dot-flow viz type: journeys on an abstract care map | [Enterprise](enterprise.md) |
| [Dataset library](../modules/library/README.md) | Outside datasets as rows: where each lives, its licence, credit and checksum, never the data itself |  |
| [Swatch](../modules/swatch/) | Palette checks: contrast and colour-blind safety |  |
| [Hojak marks](../modules/hojak/README.md) | Logos and icons drawn from rows after the Korean folk tiger-and-magpie paintings, contrast-checked on both grounds |  |
| [The usability floor](../testing/usability/README.md) | Never less than Tableau or Power BI, never more clicks; measured by a probe, not a screenshot |  |
| [Derpy Desktop](../modules/desktop/README.md) | Studio in its own window and your own Derpy in the tray, each face made of rows | [Brain Carnival](brain-carnival.md) |
| [Starters](../starters/README.md) | Eleven small doorways, each with a sample, a first result and one refusal |  |
| [Groovy](../modules/groovy/loft/README.md) | A full music studio made of rows: arrangement, mixer, routing, instruments and effects, played with Studio's own voices |  |
| [Groovy, best of both](../modules/groovy/best-of-both/README.md) | Antigravity's blind Groovy studio with the best of Claude's ride folded in: takes with comping, MIDI, samples, sidechain, meter changes; 47 of the 48 low-bar features |  |
| [Six apps made of rows](../apps/rowapp/packs/) | CRM, data catalog, equipment loans, finance close, service desk and work tracking, about 50 lines of CSV each |  |
| [Row-app engine](../apps/rowapp/README.md) | One shared engine that turns a folder of CSV into a working app | [Core](core.md) |
| [Campaign Studio](../docs/25-studio-campaign.md) | A tabletop campaign as a semantic layer |  |
| [Tabletop campaigns](../modules/tabletop/README.md) | Play-by-post games as rows: worlds, turns, rulings, characters and each world's in-world paper |  |
| [Pinboard](../modules/pinboard/) | A companion: signs finished art into the portfolio with its makers and licence |  |
| [Power BI and Tableau round trip](../docs/14-studio-bi-roundtrip.md) | Studio's layer out to both desktop tools and back, every checked value matching | [Enterprise](enterprise.md) |
| [The engine room](../semantic-layer/ux/engines/README.md) | Studio and the BI plugins detect WebAssembly and the GPU, default to the best engine, check it against the original and fall back with a reason | [Enterprise](enterprise.md) |
<!-- parts:end -->

**Try it:** [open Studio in your browser](https://free-william.github.io/Derpybase/), or see [every feature move](../docs/gallery/studio.md).
