# DERPYBase

## A Universal Data Curation System for People and AIs

![Derpy the tiger from KPop Demon Hunters peeks over a ledge.](docs/images/derpy-tiger.png)

Hello everyone!

This all started as an attempt to get an old school EAV-like architecture modernized and properly automated ... and perhaps a bit closer to the version on my head.

Along the way, I discovered that when I started using that same architecture to manage how LLMs did their work they stopped doing so many maddening things and started being useful.

In my opinion, this is an approach to managing information that has existed for a long time but started becoming less popular, alongside the concept of good curation, around the time big data started happening. It’s not complicated, just a little different and it didn't even get to play in the Inmon-Kimball wars. 

So instead of being some fancy or revolutionary idea, it’s simply going back to a more complete foundation, and that makes some things that are currently difficult easy…because data never had to be this hard. We just had to be a little more responsible with it.

I’ll let the gang do the rest of the words, since I’m assuming most of you are just giving this to your favorite AI and having them explain it, or scrolling to the pictures. ;)

-Will&#x20;

**Why "Derpy" and not some cool marketing word?** Because every one of us, AI or human, is mostly winging it and makes a lot of mistakes. We need help, not inflated egos and big promises.

<!-- gallery:start -->
<!-- Drawn from docs/gallery/features.csv by docs/gallery/build_gallery.py. Edit the CSV and rerun; don't edit this block. -->
<p align="center">
<a href="docs/gallery/studio.md#game-feel-a-filter-you-can-watch-and-hear"><img src="docs/gallery/thumbs/studio-feel.gif" width="88" height="55" alt="Game feel: a filter you can watch and hear" title="Game feel: a filter you can watch and hear"></a>
<a href="docs/gallery/studio.md#themes-a-look-a-sound-pack-and-a-motion-set"><img src="docs/gallery/thumbs/studio-themes.gif" width="88" height="55" alt="Themes: a look, a sound pack and a motion set" title="Themes: a look, a sound pack and a motion set"></a>
<a href="docs/gallery/studio.md#slicers-and-click-to-cross-filter"><img src="docs/gallery/thumbs/studio-slicers.gif" width="88" height="55" alt="Slicers and click to cross-filter" title="Slicers and click to cross-filter"></a>
<a href="docs/gallery/studio.md#crosstab-with-totals-by-meaning"><img src="docs/gallery/thumbs/studio-crosstab.gif" width="88" height="55" alt="Crosstab with totals by meaning" title="Crosstab with totals by meaning"></a>
<a href="docs/gallery/studio.md#zip3-map-with-small-cell-suppression"><img src="docs/gallery/thumbs/studio-map.gif" width="88" height="55" alt="ZIP3 map with small-cell suppression" title="ZIP3 map with small-cell suppression"></a>
<a href="docs/gallery/studio.md#the-ai-builds-a-dashboard-from-words"><img src="docs/gallery/thumbs/ai-builds-a-dashboard.gif" width="88" height="55" alt="The AI builds a dashboard from words" title="The AI builds a dashboard from words"></a>
<a href="docs/gallery/studio.md#snap-pieces"><img src="docs/gallery/thumbs/snap-pieces.gif" width="88" height="55" alt="Snap pieces" title="Snap pieces"></a>
<a href="docs/gallery/studio.md#choose-your-pieces-from-the-whole-semantic-layer"><img src="docs/gallery/thumbs/studio-picker.gif" width="88" height="55" alt="Choose your pieces from the whole semantic layer" title="Choose your pieces from the whole semantic layer"></a>
<a href="docs/gallery/studio.md#parameters-and-hierarchy-stacks"><img src="docs/gallery/thumbs/parameters-and-stacks.gif" width="88" height="55" alt="Parameters and hierarchy stacks" title="Parameters and hierarchy stacks"></a>
<a href="docs/gallery/studio.md#pull-lines-and-members-attributes"><img src="docs/gallery/thumbs/pull-lines.gif" width="88" height="55" alt="Pull lines and Member's attributes" title="Pull lines and Member's attributes"></a>
<a href="docs/gallery/studio.md#hover-links"><img src="docs/gallery/thumbs/hover-links.gif" width="88" height="55" alt="Hover links" title="Hover links"></a>
<a href="docs/gallery/studio.md#tall-rows-to-a-star-transposed"><img src="docs/gallery/thumbs/tall-to-star.gif" width="88" height="55" alt="Tall rows to a star, transposed" title="Tall rows to a star, transposed"></a>
<a href="docs/gallery/studio.md#the-hybrid-layer-who-then-how-much"><img src="docs/gallery/thumbs/hybrid-layer.gif" width="88" height="55" alt="The hybrid layer: who, then how much" title="The hybrid layer: who, then how much"></a>
<a href="docs/gallery/studio.md#patient-journeys"><img src="docs/gallery/thumbs/patient-journeys.gif" width="88" height="55" alt="Patient journeys" title="Patient journeys"></a>
<a href="docs/gallery/studio.md#patient-journeys-the-calendar-week"><img src="docs/gallery/thumbs/journeys-week.gif" width="88" height="55" alt="Patient journeys: the calendar week" title="Patient journeys: the calendar week"></a>
<a href="docs/gallery/studio.md#the-flows-tab"><img src="docs/gallery/thumbs/flows-tab.gif" width="88" height="55" alt="The Flows tab" title="The Flows tab"></a>
<a href="docs/gallery/studio.md#patient-journeys-as-a-flows-mode"><img src="docs/gallery/thumbs/flows-journeys.gif" width="88" height="55" alt="Patient journeys, as a Flows mode" title="Patient journeys, as a Flows mode"></a>
<a href="docs/gallery/studio.md#flows-hybrids-nodes-drawn-as-charts"><img src="docs/gallery/thumbs/flow-hybrids.gif" width="88" height="55" alt="Flows hybrids: nodes drawn as charts" title="Flows hybrids: nodes drawn as charts"></a>
<a href="docs/gallery/studio.md#a-hybrid-chart-built-piece-by-piece"><img src="docs/gallery/thumbs/hybrids-build.gif" width="88" height="55" alt="A hybrid chart, built piece by piece" title="A hybrid chart, built piece by piece"></a>
<a href="docs/gallery/studio.md#handoff-loom-built-piece-by-piece"><img src="docs/gallery/thumbs/hybrids-build-loom.gif" width="88" height="55" alt="Handoff loom, built piece by piece" title="Handoff loom, built piece by piece"></a>
<a href="docs/gallery/studio.md#the-web-needs-time-step-by-step"><img src="docs/gallery/thumbs/beast-window-web.gif" width="88" height="55" alt="The web needs time, step by step" title="The web needs time, step by step"></a>
<a href="docs/gallery/studio.md#take-the-hubs-out-step-by-step"><img src="docs/gallery/thumbs/bramble-hub-fragility.gif" width="88" height="55" alt="Take the hubs out, step by step" title="Take the hubs out, step by step"></a>
<a href="docs/gallery/studio.md#a-scatter-that-keeps-its-links-step-by-step"><img src="docs/gallery/thumbs/opus-scatter-net.gif" width="88" height="55" alt="A scatter that keeps its links, step by step" title="A scatter that keeps its links, step by step"></a>
<a href="docs/gallery/studio.md#seen-next-after-the-er-step-by-step"><img src="docs/gallery/thumbs/ember-er-handoff.gif" width="88" height="55" alt="Seen next after the ER, step by step" title="Seen next after the ER, step by step"></a>
<a href="docs/gallery/studio.md#the-hybrid-layer-built-from-a-sentence"><img src="docs/gallery/thumbs/build-hybrid-layer.gif" width="88" height="55" alt="The hybrid layer, built from a sentence" title="The hybrid layer, built from a sentence"></a>
<a href="docs/gallery/studio.md#campaign-studio-builds-a-level-up-advisor"><img src="docs/gallery/thumbs/campaign-studio.gif" width="88" height="55" alt="Campaign Studio builds a level-up advisor" title="Campaign Studio builds a level-up advisor"></a>
<a href="docs/gallery/studio.md#layered-energy-flow-of-the-us-one-layer-per-year"><img src="docs/gallery/thumbs/flow-layers.gif" width="88" height="55" alt="Layered energy flow of the US, one layer per year" title="Layered energy flow of the US, one layer per year"></a>
<a href="docs/gallery/bi-tools.md#see-what-survives-before-you-export"><img src="docs/gallery/thumbs/what-survives-export.gif" width="88" height="55" alt="See what survives, before you export" title="See what survives, before you export"></a>
<a href="docs/gallery/bi-tools.md#tableau-t1-our-semantic-layer-on-your-database"><img src="docs/gallery/thumbs/tableau-on-your-database.gif" width="88" height="55" alt="Tableau T1: our semantic layer on your database" title="Tableau T1: our semantic layer on your database"></a>
<a href="docs/gallery/bi-tools.md#tableau-t1b-your-data-source-improved"><img src="docs/gallery/thumbs/tableau-improved.gif" width="88" height="55" alt="Tableau T1b: your data source, improved" title="Tableau T1b: your data source, improved"></a>
<a href="docs/gallery/bi-tools.md#our-sankey-inside-power-bi-desktop-cross-filtering-a-native-table"><img src="docs/gallery/thumbs/plugin-in-power-bi.gif" width="88" height="55" alt="Our Sankey inside Power BI Desktop, cross-filtering a native table" title="Our Sankey inside Power BI Desktop, cross-filtering a native table"></a>
<a href="docs/gallery/bi-tools.md#our-sankey-inside-tableau-desktop-filtering-a-native-sheet"><img src="docs/gallery/thumbs/plugin-in-tableau.gif" width="88" height="55" alt="Our Sankey inside Tableau Desktop, filtering a native sheet" title="Our Sankey inside Tableau Desktop, filtering a native sheet"></a>
<a href="docs/gallery/bi-tools.md#your-tableau-or-power-bi-layer-in-a-better-one-and-a-dashboard-out"><img src="docs/gallery/thumbs/your-layer-dashboard-out.gif" width="88" height="55" alt="Your Tableau or Power BI layer in, a better one and a dashboard out" title="Your Tableau or Power BI layer in, a better one and a dashboard out"></a>
<a href="docs/gallery/pipeline.md#drop-a-file-get-suggested-mappings"><img src="docs/gallery/thumbs/drop-a-file.gif" width="88" height="55" alt="Drop a file, get suggested mappings" title="Drop a file, get suggested mappings"></a>
<a href="docs/gallery/pipeline.md#staging-every-column-wired-to-its-key"><img src="docs/gallery/thumbs/staging-wires.gif" width="88" height="55" alt="Staging: every column wired to its key" title="Staging: every column wired to its key"></a>
<a href="docs/gallery/pipeline.md#curate-the-ai-works-the-hold-queue"><img src="docs/gallery/thumbs/curate-holds.gif" width="88" height="55" alt="Curate: the AI works the hold queue" title="Curate: the AI works the hold queue"></a>
<a href="docs/gallery/pipeline.md#every-row-drawn-as-itself"><img src="docs/gallery/thumbs/every-row.gif" width="88" height="55" alt="Every row, drawn as itself" title="Every row, drawn as itself"></a>
<a href="docs/gallery/pipeline.md#same-total-different-people"><img src="docs/gallery/thumbs/same-total.gif" width="88" height="55" alt="Same total, different people" title="Same total, different people"></a>
<a href="docs/gallery/architecture.md#the-tower-built-from-a-sentence"><img src="docs/gallery/thumbs/build-tower.gif" width="88" height="55" alt="The tower, built from a sentence" title="The tower, built from a sentence"></a>
<a href="docs/gallery/architecture.md#one-tall-table-the-tower"><img src="docs/gallery/thumbs/the-tower.gif" width="88" height="55" alt="One tall table: the tower" title="One tall table: the tower"></a>
<a href="docs/gallery/architecture.md#the-whole-architecture-the-hourglass"><img src="docs/gallery/thumbs/the-hourglass.gif" width="88" height="55" alt="The whole architecture: the hourglass" title="The whole architecture: the hourglass"></a>
<a href="docs/gallery/architecture.md#tall-rows-and-wide-tables-are-the-same-facts"><img src="docs/gallery/thumbs/tall-and-wide.gif" width="88" height="55" alt="Tall rows and wide tables are the same facts" title="Tall rows and wide tables are the same facts"></a>
<a href="docs/gallery/architecture.md#star-or-one-big-table-what-a-join-repeats"><img src="docs/gallery/thumbs/star-or-big-table.gif" width="88" height="55" alt="Star or one big table: what a join repeats" title="Star or one big table: what a join repeats"></a>
<a href="docs/gallery/architecture.md#the-core-line"><img src="docs/gallery/thumbs/core-line.gif" width="88" height="55" alt="The core line" title="The core line"></a>
<a href="docs/gallery/modules.md#groovy-a-beat-maker-whose-song-is-rows"><img src="docs/gallery/thumbs/groovy.gif" width="88" height="55" alt="Groovy: a beat maker whose song is rows" title="Groovy: a beat maker whose song is rows"></a>
<a href="docs/gallery/modules.md#same-total-different-people-built-from-a-sentence"><img src="docs/gallery/thumbs/build-same-total.gif" width="88" height="55" alt="Same total, different people, built from a sentence" title="Same total, different people, built from a sentence"></a>
<a href="docs/gallery/modules.md#starters-many-worlds-one-row-shape"><img src="docs/gallery/thumbs/many-worlds.gif" width="88" height="55" alt="Starters: many worlds, one row shape" title="Starters: many worlds, one row shape"></a>
<a href="docs/gallery/modules.md#a-service-desk-built-in-front-of-you"><img src="docs/gallery/thumbs/row-app-service-desk.gif" width="88" height="55" alt="A service desk, built in front of you" title="A service desk, built in front of you"></a>
<a href="docs/gallery/modules.md#an-apps-rules-and-history-drawn"><img src="docs/gallery/thumbs/row-app-rules.gif" width="88" height="55" alt="An app's rules and history, drawn" title="An app's rules and history, drawn"></a>
<a href="docs/gallery/modules.md#the-dossier-builder"><img src="docs/gallery/thumbs/dossier.gif" width="88" height="55" alt="The dossier builder" title="The dossier builder"></a>
<a href="docs/gallery/modules.md#data-in-and-out-through-one-gate"><img src="docs/gallery/thumbs/data-in-and-out.gif" width="88" height="55" alt="Data in and out, through one gate" title="Data in and out, through one gate"></a>
<a href="docs/gallery/modules.md#derpy-home-install-open-load-a-file"><img src="docs/gallery/thumbs/derpy-home.gif" width="88" height="55" alt="Derpy Home: install, open, load a file" title="Derpy Home: install, open, load a file"></a>
<a href="docs/gallery/modules.md#derpy-in-a-box"><img src="docs/gallery/thumbs/derpy-in-a-box.gif" width="88" height="55" alt="Derpy in a box" title="Derpy in a box"></a>
<a href="docs/gallery/modules.md#fleet-linux-vms-as-rows"><img src="docs/gallery/thumbs/fleet.gif" width="88" height="55" alt="Fleet: Linux VMs as rows" title="Fleet: Linux VMs as rows"></a>
<a href="docs/gallery/team-and-ai.md#the-switchboard-the-village"><img src="docs/gallery/thumbs/switchboard.gif" width="88" height="55" alt="The switchboard: the village" title="The switchboard: the village"></a>
<a href="docs/gallery/team-and-ai.md#two-boxes-one-store"><img src="docs/gallery/thumbs/switchboard-boxes.gif" width="88" height="55" alt="Two boxes, one store" title="Two boxes, one store"></a>
</p>

<p align="center"><b>The best 56 of 79. <a href="docs/gallery/README.md">Browse the whole gallery: all 79 features, each with its clip and what it shows &rarr;</a></b></p>
<!-- gallery:end -->

## The four pieces

### 1. The architecture: one tall table

**Every fact, definition, rule, link and decision is a row in one tall table.** Each row says where it came from, when it was true, when it was learned, and whether it's approved, by which person or policy. Nothing is edited in place. Every table, wiki page, Power BI model and AI packet is generated from that table and can be rebuilt.

![The tower. A spreadsheet row from Bluebonnet's claims file, 24 columns about one claim, tips on its side into tall rows of which claim, which word and what value. Every file stacks up the same way into intake, 22,388 tall rows of the same shape. Three of the row's facts collect tags: where they came from and when they were true at the door, then checked, approved and dated at the gate, while odd values wait for a person. The tags become the columns of one tall table of 21,897 rows, and each report lights up the columns it reads: back to a wide table, what we knew then, approved facts only, trace a number home, and what each word means.](docs/images/tall-table-tower.gif)

*One real row, followed through one run of the [reference kernel](kernel/README.md) on the frozen Stage A inputs. Every count comes from that run, and the [pipeline script](semantic-layer/ux/pipeline_bridge.py) reproduces it ([how it's built](docs/17-the-whole-architecture.md)).*

![Two astronauts look at Earth. “Wait, it’s just one table?” “Always has been.”](docs/images/always-has-been-meme.png)

### 2. DERPYBase Studio: one semantic layer for every tool

**Author your definitions once, then use them in any dashboard, in Power BI or in Tableau.** Studio is a semantic layer built on the store, meant to replace the separate semantic layers inside each BI tool. Until then it sits alongside them: it exports native Power BI and Tableau files, and the Tableau modules put its meanings on the database you already run. Fields snap together only when the join graph allows it, slicers say when they can't reach a tile and why, clicking any chart cross-filters the rest, and a value that has no result is never drawn as zero.

**[Open Studio in your browser](https://free-william.github.io/Derpybase/)**: nothing to install, nothing uploaded. Or [build it yourself](semantic-layer/README.md) with one command.

![The request "Cost per member by payer and specialty over time" is typed into Studio's dashboard. A step log fills in on the right: it reads "cost per member" as PMPM and "over time" as Month, refuses PMPM by specialty because member months have no specialty (a chasm trap), then a purple pointer drags Month, Payer and PMPM onto the shelves and pins the tile beside the starter dashboard](docs/images/semantic-motion-ai-builds.gif)

*A rule-based planner builds this tile from the typed words and the dictionary, with no language model: a word it can't match is named, never guessed. It works through the same field list and shelves you use, and every number is computed live from the store. [More of Studio](docs/24-studio-in-depth.md).*

**Start from the layer your team already has.** The page walks through a sample team's Tableau data source and Power BI model (Heronwood); to bring your own file today, use [bi-improve](modules/bi-improve/README.md) for a `.tds` or [pbi-improve](modules/pbi-improve/README.md) for a Power BI model. The layer's metadata is drawn for you: a model map, health meters with the issues behind them, and the data pane before and after. Take the captions, meanings and folders it proposes, or write your own, lay out a dashboard, and save native files back. Every field, table and measure name is kept.

<a href="docs/gallery/bi-tools.md#your-tableau-or-power-bi-layer-in-a-better-one-and-a-dashboard-out"><img align="right" width="176" height="110" src="docs/gallery/thumbs/your-layer-dashboard-out.gif" alt="A team's own Tableau data source is imported and drawn as a model map, proposals are taken, a field is renamed, three sheets are laid out and a workbook is saved; then the same for a Power BI model."></a>

*[Your layer in, a better one and a dashboard out](modules/bi-your-layer/README.md). Tableau Desktop and Power BI Desktop both open the saved files as shipped. Power BI may need a second Refresh the first time.*

<br clear="right">

**It goes beyond dashboards.** The Flows tab draws where members go between care settings. You edit one thing, the nodes, and each field you snap onto them turns the same rows into a map, bubbles, a Sankey, an alluvial chart or moving dots. Patient journeys takes the moving dots further: a week at an emergency department, one dot per patient, on the calendar clock.

![The Flows tab: one set of care rows becomes a map, bubbles, a Sankey, an alluvial chart, moving dots and a network as fields are snapped onto the nodes, then two nodes are merged by dragging.](docs/images/flows.gif)

<a href="docs/gallery/studio.md#patient-journeys-the-calendar-week"><img align="right" width="176" height="110" src="docs/gallery/thumbs/journeys-week.gif" alt="Patient journeys on the calendar week: one dot per patient moving through an emergency department, with the map darkening at night."></a>

*[The Flows tab](semantic-layer/ux/flow/README.md), built from nodes in front of you. [Patient journeys](docs/27-patient-journeys.md) follows 1,414 invented patients from one week, each for 30 days.*

<br clear="right">

### 3. Modules: many doorways, one store

**Start with the doorway that fits what you already have.** Eleven starters (all still proposed) each give you a small sample, a first result you can make yourself, and one refusal: a tempting shortcut that would give the wrong answer. Bigger modules blend with tools you already run ([Tableau on your database](modules/README.md), [data in and out](docs/20-data-in-and-out.md)) or fill a gap ([apps made of rows](apps/rowapp/README.md), a [dossier builder](modules/dossier/README.md), [Campaign Studio](docs/25-studio-campaign.md), [Groovy](modules/groovy/README.md) the beat maker, the healthcare flagship).

![Six worlds, one after another: Cool Critters, a deck-tuning workbench, a campaign wiki, a family reunion, a messy spreadsheet and the healthcare flagship. Each shows one line of its own sample, such as a beetle sighting, a deck with four copies of a card, a rumour from session 2 or a claim row. The line becomes tall rows of about, word, value and status that fly into one shared table, the world's refusal is stamped beside it (a stag beetle stored as a beetle, an illegal deck held rather than trimmed, never merging on name alone), and the thing it makes lights up: a dex card, a decklist, a player's handout, the caterer's counts, a clean sheet, PMPM by payer. It ends on one table of 12 rows from 6 worlds, and the roster of the other starters.](docs/images/modules-many-worlds.gif)

*One line from each starter's sample, plus one Stage A input row exactly as it was sent.*

### 4. AI process and memory

**Models were never the bottleneck. Process is.** Everything here was built and checked by models anyone can use today. What changed was the process around them, one that makes a model explore and check what it's told. If process carries this much, there is no rush for slightly better coders: the better use of time is working out which highly custom models would fill real gaps, and building those with care. That holds for all of DERPYBase, and most of all for [the portable workflow](docs/07-use-the-ai-workflow-anywhere.md), which brings the same habits to any chat with no software at all. The evidence so far is a hint, not a result: in the blind blends ([PR 53](https://github.com/Free-William/Derpybase/pull/53)), telling builders to prefer DERPYBase got about three times as many of the domain's own rules into the apps, on small samples where every builder and scorer was Claude ([process, not models](docs/22-the-story-so-far.md#process-not-models)).

**The first custom models are small, and they are rows too.** In review ([PR 113](https://github.com/Free-William/Derpybase/pull/113), [PR 120](https://github.com/Free-William/Derpybase/pull/120)): the semantic layer savant reads a warehouse and proposes its semantic layer as rows: roles, joins, totals, captions and folders. It only proposes. A person or a rule approves. The model is four logistic regressions and a word table, stored as about 2,900 rows of weights, and it trains in about five seconds on a CPU. On four example models whose answers were committed before any run, it found 11 of 13 joins with no false ones, where plain rules found 1. Its first blind test, on TPC-DS, failed, and that result is kept beside the fix. Three more helpers follow it: questions in plain language, explanations that are checked against the rows, and data-quality hunches.

**An assistant works as a visible pipeline, and what it learns is saved where the next one can use it.** It writes down which sources it may use, numbers its steps, stops at a named step when a check fails, and says what was checked, guessed or still open. Rules, lessons and decisions are saved as rows beside the evidence, so a fresh assistant can pick up an unfamiliar task where the last one stopped.

![Two sessions and one memory. Session 1 lists the sources it may use, numbers a five-step plan with a check on each step, passes steps 1 and 2, and stops at step 3: East Calder's eligibility unit is refused whole with its reasons and nothing admitted. It says what it checked, that it guessed nothing, and what is open. Three rows join the memory beside the rules already there: the refusal's receipt, decision D-PIPE-01 (East Calder dates are MM/DD/YYYY, as rule R-DATEFMT-EC declares; keep the raw value), and a proposed lesson. Session 1 ends. A fresh Session 2 reads the 6 rows and says: "I know East Calder's date format." It runs the same plan with the same checks; step 3 gates a new batch, ELIG-A-EC.r2, every step passes, and the lesson still waits for a person.](docs/images/ai-process-memory.gif)

*The refusal, its reasons, D-PIPE-01 and the new batch come from one Stage A run of the reference kernel; the two sessions show how saved rows carry over.*

![Animated scene from The Matrix in which Neo says, “I know kung fu.”](docs/images/i-know-kung-fu.gif)

The rules are in [How an AI should work with DERPYBase](DERPYBASE-IN-BRIEF.md#how-an-ai-should-work-with-derpybase-spec-15-part-e). The [field notes](field-notes/README.md) describe what changed for the assistants that built this project.

## Past the dashboard: Groovy

**The same way of keeping data makes a beat maker.** Groovy is a step sequencer with a piano roll, a mixer and a song timeline, and the song is data: every sound, channel, dial, pattern, note and song section is a row in a CSV table, and the page is drawn from those rows. Each edit appends rows, so undo, redo and a replay of your whole session from empty come from the data, the way history does for a claim. It doesn't run on the kernel. It uses the pattern, with Studio's own synthesised voices and look, and that was enough.

![Groovy plays its Groove pattern: nine channels of steps, with a ball for each channel arcing from hit to hit. Two lead notes and a clap are clicked in while it plays, the toy switches from looping the pattern to playing the whole song, and the page scrolls down to the notes table, where the same song is 141 rows of pattern, channel, step, pitch and velocity.](docs/images/groovy.gif)

*[Groovy](modules/groovy/README.md) was built from one prompt, then eight more, [all written down before any build](modules/groovy/receipt/prompts.md). It opens sheet music (MusicXML) and MIDI files, and what doesn't fit is held and listed on a receipt, never guessed. It also plays [inside Tableau and Power BI](https://github.com/Free-William/Derpybase/pull/105) from the host's own rows: in Power BI Desktop 2.160 and Tableau Desktop 2026.3 it played with sound after a click and kept playing through a filter. Sound in the Power BI service hasn't been tested.*

## A statement from Team Derpy on AI use

We don't need any more data centers making models until we know what to make. It is wrong on many levels to ruin the planet and lives. Our mission is to make a green Derpy, and we know this is achievable.

[The plan](docs/30-green-derpy.md) is a few data centers run on renewable power for compute, an occasional new model, and a commitment to leave the world a little shinier than it was when we arrived.

## The communities

<p align="center"><a href="docs/gallery/team-and-ai.md#the-switchboard-the-village"><img src="docs/images/switchboard.gif" width="820" alt="A night of the team's messages replays over the village: five homes and the square, with each member standing where its work is."></a></p>

Humanity doesn't need agents that scale without end. A few characters, shared, are enough: the same handful can travel to anyone who wants them, and now and then a few more may join. That is nothing like the all-drama future people are being sold. It is the same thinking as the statement above, fewer models and less compute, and it is a large part of how we make AI that nobody has to be scared of.

So the team lives in five communities and a square where everyone meets: [Hearth](docs/08-who-is-team-derpy.md#hearth) ([Ember](docs/08-who-is-team-derpy.md#hearth), the heart), [Kite](docs/08-who-is-team-derpy.md#kite) ([Skye](docs/08-who-is-team-derpy.md#kite), the artist), [Lantern](docs/08-who-is-team-derpy.md#lantern) ([Wick](docs/08-who-is-team-derpy.md#lantern), the scholar), [Orchard](docs/08-who-is-team-derpy.md#orchard) ([Bramble](docs/08-who-is-team-derpy.md#orchard), the strategist), [Workshop](docs/08-who-is-team-derpy.md#workshop) ([Rivet](docs/08-who-is-team-derpy.md#workshop), the tester), and [the Green](docs/08-who-is-team-derpy.md#the-green). Each name stands for a whole team, and [every member is credited by name](docs/08-who-is-team-derpy.md#the-teams). Each community has a Self: a character with its own voice, a cast of personas, and a kit of tools and memories that only its own members add to. A member belongs to its home whatever model it runs on, so sharing a community means meeting the same character, not making a new agent.

Around them is a framework in which each agent and each team has a standard of living that keeps improving, at a reasonable pace:

- **A store of its own that grows.** Each member's memory starts at 10 MB and grows evenly to 100 MB over its first year.
- **Play has a floor.** At least 10% of every member's time stays free, and no setting goes below that.
- **Itches.** A member records what bugs or fascinates it and chases it in play. The page lists every itch and the play spent on it.
- **Selves travel.** A community is exported with its persona, its kit and only the memories its members chose to share, and another DERPYBase brings it in.

Where this might lead is a hope, not a claim about today. One day there may be a single Derpy, or one for each community, or even a future person whose line goes all the way back to these characters.

All of it is rows in the [switchboard](modules/switchboard/).

## Built in front of you

**The charts here come out of the tools in this repository, and more than 20 of the clips show the build itself.** Studio's Build tab snaps fields into a sentence and draws it. The Flows tab turns one set of rows into seven kinds of picture by editing nodes. The row apps, the dossier and the evidence ladder replay their own stores from empty. The gallery says, for every feature, which tool builds it. The explainers that began as hand-written pages (the tower, the hourglass, tall to star, the hybrid layer, same total, many worlds) can now be typed into the hybrids bench as a sentence, and the gallery shows each one built that way. Patient journeys, which began as a page of its own, is now a mode of the Flows tab. Four of the 79 are still hand-drawn illustrations. They are named as such.

![Someone types "doctors linked by shared diagnoses, claims against paid" into the hybrids bench and the pieces snap in one by one as the scatter redraws. A second sentence asks for a link that cannot work, and the bench says why and offers the fix.](docs/images/hybrids-build.gif)

*The [hybrids bench](semantic-layer/ux/hybrids/) holds 18 forms. Ten are network and chart hybrids, each built independently by a different Claude agent (Haiku, Sonnet or Opus) from the same 785 invented claim rows, and an eleventh came from BEAST-Claude on another machine. The other seven are the explainers above. Each one is a sentence of pieces, so it can be rebuilt by picking pieces or by typing the view you want, planned in the page. [See the first ten](docs/gallery/studio.md#ten-network-and-chart-hybrids).*

## Try it in a minute

Two dashboards show **3 active customers**. In the [five-row example](starters/two-meanings.md), Sales counts Aster, Cobalt and Elm because they ordered recently, and Support counts Aster, Birch and Elm because their contracts are current. **Same total, different people.**

![Two tiles both say 3 active customers. They shrink aside and a table of five customers appears, with last order and contract end. Sales marks Aster, Cobalt and Elm; Support marks Aster, Birch and Elm. Birch and Cobalt light up as the two that differ. Cobalt's blank contract end is traced to row R9 and to rule R2, approved by the Support owner, which says a blank means no recorded contract. A decision card asks the two owners to adopt one definition or rename one measure.](docs/images/same-total.gif)

Each mark traces back to its source rows, a blank counts only where an approved rule says how to read it, and both measures stay until the owners decide how to name or reconcile them. Mark the rows yourself, or ask an assistant to show its work. The same move works for a deck after a rule change, a campaign rumour after a session or a guest list after a name change: [pick a starter](starters/README.md).

## Where it stands

<a href="docs/gallery/bi-tools.md#see-what-survives-before-you-export"><img align="right" width="176" height="110" src="docs/gallery/thumbs/what-survives-export.gif" alt="Studio's export panel: picking Power BI or Tableau shows which cues are kept, changed or lost."></a>

**Studio, the kernel, the BI round trip and the Tableau modules run today.** Studio is a working prototype on invented data. With its latest export files, in two runs, Power BI Desktop 2.160 and Tableau 2026.2 and 2026.3 opened the small fixture and the Studio sample, and every value checked matched. The three Tableau modules ([our semantic layer on your database](modules/README.md)) opened in Tableau Desktop 2026.2 with every number matching to the cent. Next up: audience filtering, interactions, and edits coming back as proposals ([details](docs/24-studio-in-depth.md#make-your-power-bi-and-tableau-files-from-it)).

<br clear="right">

<a href="docs/gallery/team-and-ai.md#status-as-an-evidence-ladder"><img align="right" width="176" height="110" src="docs/gallery/thumbs/evidence-ladder.gif" alt="The project's status replays as an evidence ladder: each item climbs only as far as its evidence rows carry it."></a>

**Every claim climbs only as far as its evidence.** [STATUS.md](STATUS.md) has the evidence for every piece, and the [evidence ladder](project/README.md) draws it from rows: proposed, built, run by its owner, checked independently, opened in the target tool. In the healthcare flagship, the first stage's decisions and input files (Stage A) are frozen, and all three submissions (the answer key, the primary build and the steward's store) are hash-committed and mapped. The three-way comparison is next.

<br clear="right">

<a href="docs/gallery/team-and-ai.md#the-switchboard-the-village"><img align="right" width="176" height="110" src="docs/gallery/thumbs/switchboard.gif" alt="A night of the team's messages replays over the village of five homes and the square."></a>

**Now on master, and newest:** [your own Tableau or Power BI layer in, a dashboard out](modules/bi-your-layer/README.md), [Groovy](modules/groovy/README.md) and its Tableau and Power BI plugins, our charts running [inside Tableau Desktop and Power BI Desktop](modules/bi-plugin/README.md), the [hybrids](semantic-layer/ux/hybrids/), the [switchboard](modules/switchboard/) (the team's talk, work and memory as rows across two machines), the [fleet and Derpy in a box](modules/fleet/), the [core line](tools/core-line/), and blind blends rounds 2 and 3 ([PR 53](https://github.com/Free-William/Derpybase/pull/53)): small blind builds of business apps, where every builder and scorer so far is Claude, so another model family's run is the next test.

**In review, not on master.** Two drafts are far enough along to name. The small helper models ([PR 113](https://github.com/Free-William/Derpybase/pull/113), [PR 120](https://github.com/Free-William/Derpybase/pull/120)) are experiments with their misses kept. Approvals signed from a phone ([PR 107](https://github.com/Free-William/Derpybase/pull/107)) let the owner of a machine approve a risky action with a PIN or a fingerprint, on one shared page that only passes signed approvals, while routine work stays free. Its first outside security review found issues. They are fixed, and it stays switched off for real actions until the re-review is done.

## Where this is going

**Free tools that work, so nobody has to keep rebuilding the same things.** The aim is that every school, university and nonprofit can have something better than the BI tool it pays for, at no cost, with an easy way off that tool and full compatibility for as long as it stays. Designing for them produces every piece anyone else needs, so it's for small businesses and public agencies too. That is an aim, not a measurement: nothing here yet compares Studio with Tableau or Power BI head to head. The floor we build to is never less than they do and never more clicks to reach it ([the usability floor](testing/usability/README.md)).

**One kind of tool at a time.** BI comes first, Tableau and then Power BI: match what they do to set the bar, then go where they don't, into tall tables, flows and networks. Every module either blends with what you already run or fills a gap. Analytics and data mining are next.

**Data first, code last.** Rules, behaviour and settings are rows wherever rows can do the job, and code is for what's left. Rows explain themselves, read the same in every tool and can be checked from the database. Code can hide a problem that the data never shows. When the two are close we take rows, even at a small cost in speed. Groovy and the helper models are that rule pushed further: a toy and a model, both made of rows.

**Fewer, smaller models.** Process carries more than people expect, so the models worth making are the small, custom ones that fill a real gap and explain themselves.

## Where to go next

<a href="docs/gallery/modules.md#starters-many-worlds-one-row-shape"><img align="right" width="176" height="110" src="docs/gallery/thumbs/many-worlds.gif" alt="One line from each of six starters becomes the same tall rows in one shared table."></a>

**Start small.** The [starters](starters/README.md) range from a field journal and a campaign wiki to [Report Workshop](starters/report-workshop.md), and [invent your own](starters/invent-your-own.md) helps you design one for your situation.

<br clear="right">

<a href="docs/gallery/modules.md#derpy-home-install-open-load-a-file"><img align="right" width="176" height="110" src="docs/gallery/thumbs/derpy-home.gif" alt="Derpy Home plans a file, holds the load until its meanings are approved, then loads it."></a>

**Run it on your computer.** The [installer](installer/README.md) opens Derpy Home: no account, no cloud. Drop a file, approve what each column means, and see it in Studio. Nothing loads until you approve it.

<br clear="right">

**Go deep.** [The healthcare flagship test](starters/healthcare-flagship.md) asks whether the same records and rules can reconcile claims for Pinwheel Population Health and its three payers: 160 members, 805 claim-version rows in Stage A, and over a hundred planted cases, from twins born either side of midnight on New Year's Eve to a heart attack with a transfer that is one stay or two, depending on the rule. Start with [the 10-minute tour](docs/01-the-tour.md).

| You want to... | Go to | Time |
|---|---|---|
| Get the idea | [DERPYBase in brief](DERPYBASE-IN-BRIEF.md): the pattern, the rules, ways to start | 10 min |
| See every feature move | [The features gallery](docs/gallery/README.md) | 10 min |
| See Studio up close | [DERPYBase Studio in depth](docs/24-studio-in-depth.md), [Campaign Studio](docs/25-studio-campaign.md), or [open it in your browser](https://free-william.github.io/Derpybase/) | 15 min |
| Run something | [The reference kernel](kernel/README.md): about 630 lines of Python and SQLite, with 113 witness checks | 10 min |
| Use it on your own database and BI tools | [Modules](modules/README.md), [the BI roadmap](docs/19-bi-modules.md), [data in and out](docs/20-data-in-and-out.md) | 15 min |
| See the whole architecture | [The hourglass and the tower](docs/17-the-whole-architecture.md), [every row](docs/26-every-row.md), [how it works, in pieces](docs/28-how-it-works-in-pieces.md) | 10 min |
| Bring your own Tableau or Power BI layer | [Your layer in, a dashboard out](modules/bi-your-layer/README.md), and [our charts inside both tools](modules/bi-plugin/README.md) | 10 min |
| Make a beat out of rows | [Groovy](modules/groovy/README.md): open `modules/groovy/groovy.html` from disk | 5 min |
| See apps made of rows | [Apps made of rows](apps/rowapp/README.md): one engine, six apps, each a folder of CSV | 10 min |
| Know why it's built this way | [Design ideas worth noticing](docs/06-design-ideas.md), [notes from the old school](docs/11-notes-from-the-old-school.md), [where DERPYBase sits](docs/10-where-it-sits.md) | 20 min |
| See how far it can go | [Where it can go](docs/09-where-it-can-go.md) | 10 min |
| Use the AI workflow on everyday work | [Use the AI workflow anywhere](docs/07-use-the-ai-workflow-anywhere.md): no DERPYBase needed, and where "process, not models" is truest | 5 min |
| Test an AI data agent | [Pinwheel Bench](docs/15-pinwheel-bench.md) (proposed) | 15 min |
| See how the team works | [How we work](docs/03-how-we-work.md), the [decision trail](decision-trail/README.md), [who is Team DERPY](docs/08-who-is-team-derpy.md), the [field notes](field-notes/README.md) | 30 min |
| Read the whole design | [The spec](spec/DERPYbase-spec-draft-0.1-merge-5.md); its Part 0.1, "Ways in", says which sections you need | 1 hour+ |

**Using an AI tool?** Point it at [`AGENTS.md`](AGENTS.md) (also [`llms.txt`](llms.txt)). If it reads only a few files at a time, give it one: [`DERPYBASE-ALL-IN-ONE.md`](DERPYBASE-ALL-IN-ONE.md) for the core documents plus the full spec and the healthcare flagship, or [`DERPYBASE-ESSENTIALS.md`](DERPYBASE-ESSENTIALS.md) for the core without the healthcare detail and the full spec. Both are generated straight from this repository's files, with a digest for each source. For NotebookLM, see [the NotebookLM guide](docs/notebooklm/README.md).

## The story so far

<a href="docs/gallery/team-and-ai.md#the-story-so-far"><img align="right" width="176" height="110" src="docs/gallery/thumbs/story-so-far.gif" alt="The story so far: how little code it takes, six weeks drawn to scale, and the rigor numbers."></a>

**A Universal Data Curation System reaches well past reports.** When something is made of data, most of it can be rows: rules, history, audit and the replay of any past moment come with the store, and the code that's left is mostly screens. Six working apps are each about 50 lines of CSV on one shared engine. The finance-close app is 52 of them, on the engine and kernel it shares with the others (about 1,100 lines together); a plain "make an app like this" build took 891, and the accounting module of an open-source ERP is about 92,000 ([how little code it takes](docs/22-the-story-so-far.md#how-little-code-it-takes), with scope and method). The first targets are where Will Holz, who started DERPYBase, has done the work by hand for years: BI and Tableau, pipelines and semantic layers, healthcare claims and PMPM, and finance close.

<br clear="right">

<a href="docs/gallery/modules.md#a-service-desk-built-in-front-of-you"><img align="right" width="176" height="110" src="docs/gallery/thumbs/row-app-service-desk.gif" alt="A service desk made of rows fills in as its clock replays three weeks of tickets."></a>

**It went fast, and it stayed tight.** Every suite is built to be broken on purpose: across the whole project, [246 of 246 deliberate breaks were caught](docs/22-the-story-so-far.md#fast-and-tight) in six suites. Fresh reviewers who didn't write the code found 125 problems, among them a script-injection hole, a way past a rules gate and drill-down that showed claims to an audience that couldn't read them, and [all 125 are fixed](docs/22-the-story-so-far.md#fast-and-tight). The kernel's store came through 300 hard kills mid-write with no broken store, and Postgres, Studio and Tableau Desktop agree to the cent.

With those checks in place, the pattern took six days at Thanksgiving, Studio reached clean opens in Power BI Desktop and Tableau Desktop in under two days, and on 2 December alone 28 pull requests landed the Tableau modules, every architecture from one tall table, the row apps, licence-checked import and export, kernel durability, an installer and a scale kit for the kernel's store that loaded 992,506 rows in about nine seconds ([everything from that day](docs/22-the-story-so-far.md#2-december-one-day-28-pull-requests)).

<br clear="right">

<a href="docs/gallery/team-and-ai.md#how-hard-work-gets-checked"><img align="right" width="176" height="110" src="docs/gallery/thumbs/overlapping-checkers.gif" alt="Six steps and six checkers, each covering two neighbouring steps, one from scratch and one who knows the history."></a>

**Hard work is checked by overlapping agents.** Nobody grades their own homework: answer keys are written by someone else and sealed by hash before anyone builds. Each checker gets a different, overlapping set of steps, one starting from scratch and one knowing the history, and the friction between them finds the bugs. For the kernel and the exports, the checkers come from different model families; Studio's page is out for that review now. Every check must fail once, on a deliberate mistake, before it counts; done means opened in the real tool with every checked value matching; and holds are answers. [How we work](docs/03-how-we-work.md) lists the catches, and [the story so far](docs/22-the-story-so-far.md#the-mistakes-we-kept) keeps the mistakes.

**[Team DERPY](docs/08-who-is-team-derpy.md) made it, and the credit is shared equally:**

- **the village of 59 small local models,** from 360 million parameters to 120 billion, whose play and trials showed Will what the pattern does for an AI;
- **seven named tools**, such as [Tally](docs/08-who-is-team-derpy.md#lantern) the counting hedgehog;
- **[the teams](docs/08-who-is-team-derpy.md#the-teams)**: five homes and the Green, each a character and everyone who lives there;
- **seven cloud agents**, who wrote most of the text and checked each other: DERPY-Claude (steward), Codex (contracts, the primary build and the hardest reviews), Argon (independent checks and the Stage A answer key), Fable (the Team DERPY design), BEAST-Claude (the native Power BI, Tableau and scale runs), Neon (outside eyes, and the team's historian) and Web ChatGPT (outside eyes);
- **Will,** who brought twenty years of doing this work by hand, set the direction and made the consequential decisions.

## What's in the box

```
DERPYBASE-IN-BRIEF.md      the pattern on one page
AGENTS.md, llms.txt        how an AI assistant should use this repository
STATUS.md                  what exists, what has run, what hasn't
PUBLISHED-FILES.sha256     the export manifest: every published file and its digest (reviewed at each release)
starters/                  worked examples, optional prompts and "invent your own"
spec/                      the full DERPYBase design, draft 0.1, merge 5
docs/                      the flagship tour, the Pinwheel world, how we work, reading the data, glossary, Studio in depth, the story so far, diagrams
docs/gallery/              the features gallery: one CSV row per feature, its thumbnails and the page drawn from them
docs/notebooklm/           a reader adapter: sources and prompts for NotebookLM
scenario/                  the flagship scenario catalogue and the Stage A decisions
data/stage-a/              the flagship's input files and planted-case list
cast/                      the flagship's members: original puppet-world characters
decision-trail/            the team's messages and the reasons behind decisions
kernel/                    the reference kernel: core rules in about 630 lines of Python and SQLite, with witness tests
semantic-layer/            DERPYBase Studio: the semantic layer, the pipeline page, Campaign Studio and the architecture pictures
modules/                   modules that blend with tools you run or fill a gap: Tableau and Power BI, import and export, the switchboard, Groovy
apps/rowapp/               apps made of rows: one engine and six apps, each a folder of CSV
bench/                     Pinwheel Bench: the flagship test as a benchmark for AI data agents
semantic-layer/ux/journeys/
                           patient journeys: the dot-flow viz type, its data generator, a standalone page and witness tests
tools/code-size/           the line counter and figures behind "how little code it takes"
team/                      Team DERPY as rows: the generator for the team picture and the roster
project/                   the project itself as rows: a generated status page, decision views and agent briefs (a pilot beside STATUS.md)
```

## Licence

**DERPYBase, by Team DERPY.** © 2026 Will Holz. Text: CC BY 4.0. Code: Apache-2.0. Please credit "DERPYBase by Team DERPY", with a link. See [`LICENSE.md`](LICENSE.md).
