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

## The four pieces

### 1. The architecture: one tall table

**Every fact, definition, rule, link and decision is a row in one tall table.** Each row says where it came from, when it was true, when it was learned, and whether it's approved, by which person or policy. Nothing is edited in place. Every table, wiki page, Power BI model and AI packet is generated from that table and can be rebuilt.

![The tower. A spreadsheet row from Bluebonnet's claims file, 24 columns about one claim, tips on its side into tall rows of which claim, which word and what value. Every file stacks up the same way into intake, 22,388 tall rows of the same shape. Three of the row's facts collect tags: where they came from and when they were true at the door, then checked, approved and dated at the gate, while odd values wait for a person. The tags become the columns of one tall table of 21,897 rows, and each report lights up the columns it reads: back to a wide table, what we knew then, approved facts only, trace a number home, and what each word means.](docs/images/tall-table-tower.gif)

*One real row, followed through one run of the [reference kernel](kernel/README.md) on the frozen Stage A inputs; every count comes from that run, and the [pipeline script](semantic-layer/ux/pipeline_bridge.py) reproduces it. Source, with two other ways to tell the same story: [`tall_table.html`](semantic-layer/ux/tall_table.html) ([how it's built](docs/17-the-whole-architecture.md)).*

![Two astronauts look at Earth. “Wait, it’s just one table?” “Always has been.”](docs/images/always-has-been-meme.png)

### 2. DERPYBase Studio: one semantic layer for every tool

**Author your definitions once, then use them in any dashboard, in Power BI or in Tableau.** Studio is a semantic layer built on the store, meant to replace the separate semantic layers inside each BI tool. An AI can build a dashboard through the same interface you use, with a pointer you can watch. Studio exports native Power BI and Tableau files. In the latest native runs, Power BI Desktop and Tableau Desktop opened them and every value checked matched. Dashboards have slicers that say when they can't reach a tile and why, and clicking any chart cross-filters the rest. Fields snap together only when the join graph allows it, and a value that has no result is never drawn as zero.

**[Open Studio in your browser](https://free-william.github.io/Derpybase/)**: nothing to install, nothing uploaded. Or [build it yourself](semantic-layer/README.md) with one command.

![The request "Cost per member by payer and specialty over time" is typed into Studio's dashboard. A step log fills in on the right: it reads "cost per member" as PMPM and "over time" as Month, refuses PMPM by specialty because member months have no specialty (a chasm trap), then a purple AI pointer drags Month, Payer and PMPM onto the shelves and pins the tile beside the starter dashboard](docs/images/semantic-motion-ai-builds.gif)

*Studio planned this from the words and the dictionary, live, without a language model: a word it can't match is named, never guessed. Every number is computed live from the store. [More of Studio](docs/24-studio-in-depth.md).*

**It goes beyond dashboards, too.** Patient journeys is a new Studio viz type: one dot per person, moving through a process map. Here it plays a week at an emergency department on the calendar clock, with nights darkening the map and the ER's daily tide on the strip below. Colour, size and filters come from the semantic layer, so status, acuity, payer or cost so far can drive the dots, and patients who come back after an early step-down show as dashed loops.

![Patient journeys on the calendar week. Dots flow from home through four ways in (ambulance, walk-in, urgent care, clinic appointment) into the emergency department's triage, waiting room, treatment bays and boarding, then to the ICU, ward, observation, a nursing facility or another hospital, and back home. The clock runs Monday to Sunday; the map darkens at night, dashed coral loops count the patients who came back, KPI tiles track the ER census, beds, returns and allowed cost, and a strip below draws the ER's daily tide. It ends on two heat strips of the week, hour by hour.](docs/images/patient-journeys-week.gif)

*1,414 patients from one week, each followed for 30 days. [Open it, or read how it works](docs/27-patient-journeys.md).*

### 3. Modules: many doorways, one store

**Start with the doorway that fits what you already have.** Eleven starters each give you a small sample, a first result you can make yourself, and one refusal: a tempting shortcut that would give the wrong answer. They range from a field journal and a campaign wiki to Report Workshop, which turns requirements and source SQL into a semantic layer. Two bigger worked examples push harder: the healthcare flagship, with three payers that disagree, and Campaign Studio, for a tabletop campaign.

![Six worlds, one after another: Cool Critters, a deck-tuning workbench, a campaign wiki, a family reunion, a messy spreadsheet and the healthcare flagship. Each shows one line of its own sample, such as a beetle sighting, a deck with four copies of a card, a rumour from session 2 or a claim row. The line becomes tall rows of about, word, value and status that fly into one shared table, the world's refusal is stamped beside it (a stag beetle stored as a beetle, an illegal deck held rather than trimmed, never merging on name alone), and the thing it makes lights up: a dex card, a decklist, a player's handout, the caterer's counts, a clean sheet, PMPM by payer. It ends on one table of 12 rows from 6 worlds, and the roster of the other starters.](docs/images/modules-many-worlds.gif)

*One line from each starter's sample, plus one Stage A input row exactly as it was sent.*

### 4. AI process and memory

**An assistant works as a visible pipeline, and what it learns is saved where the next one can use it.** It writes down which sources it may use, numbers its steps, stops at a named step when a check fails, and says what was checked, guessed or still open. Rules, lessons and decisions are saved as rows beside the evidence, so a fresh assistant can pick up an unfamiliar task where the last one stopped.

![Two sessions and one memory. Session 1 lists the sources it may use, numbers a five-step plan with a check on each step, passes steps 1 and 2, and stops at step 3: East Calder's eligibility unit is refused whole with 50 reasons and nothing admitted. It says what it checked, that it guessed nothing, and what is open. Three rows join the memory beside the rules already there: the refusal's receipt, decision D-PIPE-01 (East Calder dates are MM/DD/YYYY, as rule R-DATEFMT-EC declares; keep the raw value), and a proposed lesson. Session 1 ends. A fresh Session 2 reads the 6 rows and says: "I know East Calder's date format." It runs the same plan with the same checks; step 3 gates a new batch, ELIG-A-EC.r2, every step passes, and the lesson still waits for a person.](docs/images/ai-process-memory.gif)

*The refusal, its reasons, D-PIPE-01 and the new batch come from one Stage A run of reference kernel v0.3.1; the two sessions show how saved rows carry over.*

![Animated scene from The Matrix in which Neo says, “I know kung fu.”](docs/images/i-know-kung-fu.gif)

The rules are in [How an AI should work with DERPYBase](DERPYBASE-IN-BRIEF.md#how-an-ai-should-work-with-derpybase-spec-15-part-e). The [field notes](field-notes/README.md) describe what changed for the assistants that built this project.

**Hard work is checked by overlapping agents: one old business idea and one idea nature invented long ago, applied to modern LLMs.** From managing interns: give each checker a different, overlapping set of steps, and pair one who starts from scratch with one who knows the history. The friction between them finds the bugs. From nature, copy repair: the bacterium *Deinococcus radiodurans* survives radiation by rebuilding its shattered genome from overlapping pieces of its several copies, and because the breaks land in different places, every gap is covered somewhere. Agents don't tire, so their overlaps can be far larger than pairs, and the checkers come from different model families.

![How the hard work gets checked, in five parts. Overlapping pairs: six steps, six checkers, each covering two neighbouring steps, alternating "from scratch" and "knows the history" so every step gets one of each, and they report back in any order. Past bricks: spans of any length, from the whole run to one step checked deeply, with a count of checkers on each step. Copy repair: three genome copies shatter in different places, pieces are lost, and overlapping surviving pieces rebuild the whole strand. Applied to AI agents: on step 5, joining claim headers to lines, the checker who knows the decision says a void carries its own link field; the one reading the rows from scratch sees a void reuses the claim number, so the join doubles amounts; the fix declares and checks the header key. Then three cards: from scratch, knows the history, overlap.](docs/images/how-hard-work-gets-checked.gif)

*The catch is real: Argon found it in the actual rows during round one of Stage A validation (team message 878), and Codex confirmed it (879). [How we work](docs/03-how-we-work.md) lists the other catches.*

## Features gallery

<!-- gallery:start -->
<!-- Drawn from docs/gallery/features.csv by docs/gallery/build_gallery.py. Edit the CSV and rerun; don't edit this block. -->
<table>
<tr>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#slicers-and-click-to-cross-filter"><img src="docs/gallery/thumbs/studio-slicers.gif" width="176" height="110" alt="Slicers and click to cross-filter"></a><br><sub><b>Slicers, cross-filter</b><br>Studio</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#crosstab-with-totals-by-meaning"><img src="docs/gallery/thumbs/studio-crosstab.gif" width="176" height="110" alt="Crosstab with totals by meaning"></a><br><sub><b>Crosstab totals</b><br>Studio</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#zip3-map-with-small-cell-suppression"><img src="docs/gallery/thumbs/studio-map.gif" width="176" height="110" alt="ZIP3 map with small-cell suppression"></a><br><sub><b>ZIP3 map</b><br>Studio</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#the-ai-builds-a-dashboard-from-words"><img src="docs/gallery/thumbs/ai-builds-a-dashboard.gif" width="176" height="110" alt="The AI builds a dashboard from words"></a><br><sub><b>AI builds a dashboard</b><br>Studio</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#snap-pieces"><img src="docs/gallery/thumbs/snap-pieces.gif" width="176" height="110" alt="Snap pieces"></a><br><sub><b>Snap pieces</b><br>Studio</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#parameters-and-hierarchy-stacks"><img src="docs/gallery/thumbs/parameters-and-stacks.gif" width="176" height="110" alt="Parameters and hierarchy stacks"></a><br><sub><b>Parameters, drill stacks</b><br>Studio</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#pull-lines-and-members-attributes"><img src="docs/gallery/thumbs/pull-lines.gif" width="176" height="110" alt="Pull lines and Member's attributes"></a><br><sub><b>Pull lines</b><br>Studio</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#hover-links"><img src="docs/gallery/thumbs/hover-links.gif" width="176" height="110" alt="Hover links"></a><br><sub><b>Hover links</b><br>Studio</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#tooltips-that-know-what-a-field-means"><img src="docs/gallery/thumbs/tooltips-with-meaning.gif" width="176" height="110" alt="Tooltips that know what a field means"></a><br><sub><b>Tooltips with meaning</b><br>Studio</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#time-layered-sankey"><img src="docs/gallery/thumbs/time-layered-sankey.gif" width="176" height="110" alt="Time-layered Sankey"></a><br><sub><b>Time-layered Sankey</b><br>Studio</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#tall-rows-to-a-star-transposed"><img src="docs/gallery/thumbs/tall-to-star.gif" width="176" height="110" alt="Tall rows to a star, transposed"></a><br><sub><b>Tall to star</b><br>Studio</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#the-hybrid-layer-who-then-how-much"><img src="docs/gallery/thumbs/hybrid-layer.gif" width="176" height="110" alt="The hybrid layer: who, then how much"></a><br><sub><b>Hybrid semantic layer</b><br>Studio</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#patient-journeys"><img src="docs/gallery/thumbs/patient-journeys.gif" width="176" height="110" alt="Patient journeys"></a><br><sub><b>Patient journeys</b><br>Studio</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#patient-journeys-the-calendar-week"><img src="docs/gallery/thumbs/journeys-week.gif" width="176" height="110" alt="Patient journeys: the calendar week"></a><br><sub><b>Journeys: one week</b><br>Studio</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#patient-journeys-on-a-phone"><img src="docs/gallery/thumbs/journeys-phone.gif" width="176" height="110" alt="Patient journeys on a phone"></a><br><sub><b>Journeys on a phone</b><br>Studio</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#the-flows-tab"><img src="docs/gallery/thumbs/flows-tab.gif" width="176" height="110" alt="The Flows tab"></a><br><sub><b>Flows tab</b><br>Studio</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#see-what-survives-before-you-export"><img src="docs/gallery/thumbs/what-survives-export.gif" width="176" height="110" alt="See what survives, before you export"></a><br><sub><b>What survives export</b><br>BI tools</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#tableau-t1-our-semantic-layer-on-your-database"><img src="docs/gallery/thumbs/tableau-on-your-database.gif" width="176" height="110" alt="Tableau T1: our semantic layer on your database"></a><br><sub><b>T1: layer on your DB</b><br>BI tools</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#tableau-t1b-your-data-source-improved"><img src="docs/gallery/thumbs/tableau-improved.gif" width="176" height="110" alt="Tableau T1b: your data source, improved"></a><br><sub><b>T1b: improve Tableau</b><br>BI tools</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#drop-a-file-get-suggested-mappings"><img src="docs/gallery/thumbs/drop-a-file.gif" width="176" height="110" alt="Drop a file, get suggested mappings"></a><br><sub><b>Drop a file</b><br>Pipeline</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#staging-every-column-wired-to-its-key"><img src="docs/gallery/thumbs/staging-wires.gif" width="176" height="110" alt="Staging: every column wired to its key"></a><br><sub><b>Staging wires</b><br>Pipeline</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#curate-the-ai-works-the-hold-queue"><img src="docs/gallery/thumbs/curate-holds.gif" width="176" height="110" alt="Curate: the AI works the hold queue"></a><br><sub><b>Curate the holds</b><br>Pipeline</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#curation-choices-as-time-layers"><img src="docs/gallery/thumbs/curation-layers.gif" width="176" height="110" alt="Curation choices as time layers"></a><br><sub><b>Curation layers</b><br>Pipeline</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#every-row-drawn-as-itself"><img src="docs/gallery/thumbs/every-row.gif" width="176" height="110" alt="Every row, drawn as itself"></a><br><sub><b>Every row</b><br>Pipeline</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#one-tall-table-the-tower"><img src="docs/gallery/thumbs/the-tower.gif" width="176" height="110" alt="One tall table: the tower"></a><br><sub><b>The tall table</b><br>Architecture</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#the-whole-architecture-the-hourglass"><img src="docs/gallery/thumbs/the-hourglass.gif" width="176" height="110" alt="The whole architecture: the hourglass"></a><br><sub><b>The hourglass</b><br>Architecture</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#the-tall-table-as-baggage-tags"><img src="docs/gallery/thumbs/baggage-tags.gif" width="176" height="110" alt="The tall table as baggage tags"></a><br><sub><b>Baggage tags</b><br>Architecture</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#the-tall-table-as-index-cards"><img src="docs/gallery/thumbs/index-cards.gif" width="176" height="110" alt="The tall table as index cards"></a><br><sub><b>Index cards</b><br>Architecture</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#tall-rows-and-wide-tables-are-the-same-facts"><img src="docs/gallery/thumbs/tall-and-wide.gif" width="176" height="110" alt="Tall rows and wide tables are the same facts"></a><br><sub><b>Tall and wide</b><br>Architecture</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#star-or-one-big-table-what-a-join-repeats"><img src="docs/gallery/thumbs/star-or-big-table.gif" width="176" height="110" alt="Star or one big table: what a join repeats"></a><br><sub><b>Star or one big table</b><br>Architecture</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#the-core-line"><img src="docs/gallery/thumbs/core-line.png" width="176" height="110" alt="The core line"></a><br><sub><b>The core line</b><br>Architecture, preview</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#starters-many-worlds-one-row-shape"><img src="docs/gallery/thumbs/many-worlds.gif" width="176" height="110" alt="Starters: many worlds, one row shape"></a><br><sub><b>Many worlds</b><br>Modules</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#derpy-in-a-box"><img src="docs/gallery/thumbs/derpy-in-a-box.png" width="176" height="110" alt="Derpy in a box"></a><br><sub><b>Derpy in a box</b><br>Modules, preview</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#fleet-linux-vms-as-rows"><img src="docs/gallery/thumbs/fleet.png" width="176" height="110" alt="Fleet: Linux VMs as rows"></a><br><sub><b>Fleet</b><br>Modules, preview</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#fleet-a-real-vm-end-to-end"><img src="docs/gallery/thumbs/fleet-live-run.png" width="176" height="110" alt="Fleet: a real VM, end to end"></a><br><sub><b>Fleet: a live run</b><br>Modules, preview</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#ai-process-and-memory"><img src="docs/gallery/thumbs/process-and-memory.gif" width="176" height="110" alt="AI process and memory"></a><br><sub><b>Process and memory</b><br>Team &amp; AI</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#how-hard-work-gets-checked"><img src="docs/gallery/thumbs/overlapping-checkers.gif" width="176" height="110" alt="How hard work gets checked"></a><br><sub><b>Overlapping checkers</b><br>Team &amp; AI</sub></td>
<td align="center" valign="top" width="25%"><a href="docs/gallery/README.md#the-story-so-far"><img src="docs/gallery/thumbs/story-so-far.gif" width="176" height="110" alt="The story so far"></a><br><sub><b>The story so far</b><br>Team &amp; AI</sub></td>
<td width="25%"></td>
<td width="25%"></td>
</tr>
</table>

**[All 38 features, with explanations](docs/gallery/README.md)**
<!-- gallery:end -->

## Where it stands

<a href="docs/gallery/README.md#see-what-survives-before-you-export"><img align="right" width="240" height="150" src="docs/gallery/thumbs/what-survives-export.gif" alt="Studio's export panel: picking Power BI or Tableau shows which cues are kept, changed or lost."></a>

**Studio, the kernel, the BI round trip and the Tableau modules run today** ([open Studio in your browser](https://free-william.github.io/Derpybase/)). With Studio's latest export files, Power BI Desktop 2.160 and Tableau 2026.2 and 2026.3 opened the small fixture and the Studio sample, and every value checked matched. The three Tableau modules ([our semantic layer on your database](modules/README.md)) opened in Tableau Desktop 2026.2 with every number matching to the cent. Next up: audience filtering, interactions, and edits coming back as proposals ([details](docs/24-studio-in-depth.md#make-your-power-bi-and-tableau-files-from-it)).

**In the healthcare flagship,** the first stage's decisions and input files (Stage A) are frozen, and all three submissions (the answer key, the primary build and the steward's store) are hash-committed and mapped. The three-way comparison is next.

**In review, and preliminary: blind blends, rounds 2 and 3** ([PR 53](https://github.com/Free-William/Derpybase/pull/53)). Twenty-two small blind builds of business apps, each scored by a model that didn't build it. Round 2: "The blend was the only arm that got both halves", the store's guarantees and the domain's own rules. Round 3 found that telling builders to prefer DERPYBase was enough to get about three times the plain prompt's domain rules. The first item on its own list of what is still weak: "Every builder and scorer is Claude."

[STATUS.md](STATUS.md) has the evidence for every piece.

## Try it in a minute

Two dashboards show **3 active customers**. In the [five-row example](starters/two-meanings.md), Sales counts Aster, Cobalt and Elm because they ordered recently, and Support counts Aster, Birch and Elm because their contracts are current. **Same total, different people.** Once the five rows are in a store:

![Two tiles both say 3 active customers. A table shows each customer's mark under each definition, with the reason; Birch and Cobalt differ. A tooltip on Cobalt shows the rows behind it, including the approved rule that says what a blank means. A decision card asks the owners to adopt one definition or rename one measure.](docs/images/same-total.svg)

Each mark traces back to its source rows, a blank counts only where an approved rule says how to read it, and both measures stay until the owners decide how to name or reconcile them. Mark the rows yourself, or ask an assistant to show its work. The same move works for a deck after a rule change, a campaign rumour after a session or a guest list after a name change: [pick a starter](starters/README.md).

## Where to go next

<a href="docs/gallery/README.md#starters-many-worlds-one-row-shape"><img align="right" width="240" height="150" src="docs/gallery/thumbs/many-worlds.gif" alt="One line from each of six starters becomes the same tall rows in one shared table."></a>

**Start small.** Each of the [starters](starters/README.md) gives you a small sample, a first result you can make yourself, an optional prompt for an assistant, and one refusal: a tempting shortcut that would give the wrong answer, such as merging two guests by name alone. They range from a field journal and a campaign wiki to [Report Workshop](starters/report-workshop.md), and [invent your own](starters/invent-your-own.md) helps you design one for your situation.

**Go deep.** [The healthcare flagship test](starters/healthcare-flagship.md) asks whether the same records and rules can reconcile claims for Pinwheel Population Health and its three payers: 160 members, 805 claim-version rows in Stage A, and over a hundred planted cases, from twins born either side of midnight on New Year's Eve to a heart attack with a transfer that is one stay or two, depending on the rule. Start with [the 10-minute tour](docs/01-the-tour.md).

| You want to... | Go to | Time |
|---|---|---|
| Get the idea | [DERPYBase in brief](DERPYBASE-IN-BRIEF.md): the pattern, the rules, ways to start | 10 min |
| See Studio up close | [DERPYBase Studio in depth](docs/24-studio-in-depth.md), [Campaign Studio](docs/25-studio-campaign.md), or [open it in your browser](https://free-william.github.io/Derpybase/) | 15 min |
| Run something | [The reference kernel](kernel/README.md): about 550 lines of Python and 100 witness checks | 10 min |
| Use it on your own database and BI tools | [Modules](modules/README.md), [the BI roadmap](docs/19-bi-modules.md), [data in and out](docs/20-data-in-and-out.md) | 15 min |
| See the whole architecture | [The hourglass and the tower](docs/17-the-whole-architecture.md), [every row](docs/26-every-row.md), [how it works, in pieces](docs/28-how-it-works-in-pieces.md) | 10 min |
| See apps made of rows | [Apps made of rows](apps/rowapp/README.md): one engine, six apps, each a folder of CSV | 10 min |
| Know why it's built this way | [Design ideas worth noticing](docs/06-design-ideas.md), [notes from the old school](docs/11-notes-from-the-old-school.md), [where DERPYBase sits](docs/10-where-it-sits.md) | 20 min |
| See how far it can go | [Where it can go](docs/09-where-it-can-go.md) | 10 min |
| Use the AI workflow on everyday work | [Use the AI workflow anywhere](docs/07-use-the-ai-workflow-anywhere.md): no DERPYBase needed | 5 min |
| Test an AI data agent | [Pinwheel Bench](docs/15-pinwheel-bench.md) (proposed) | 15 min |
| See how the team works | [How we work](docs/03-how-we-work.md), the [decision trail](decision-trail/README.md), [who is Team DERPY](docs/08-who-is-team-derpy.md), the [field notes](field-notes/README.md) | 30 min |
| Read the whole design | [The spec](spec/DERPYbase-spec-draft-0.1-merge-5.md); its Part 0.1, "Ways in", says which sections you need | 1 hour+ |

**Using an AI tool?** Point it at [`AGENTS.md`](AGENTS.md) (also [`llms.txt`](llms.txt)). If it reads only a few files at a time, give it one: [`DERPYBASE-ALL-IN-ONE.md`](DERPYBASE-ALL-IN-ONE.md) for everything (about 145,000 tokens), or [`DERPYBASE-ESSENTIALS.md`](DERPYBASE-ESSENTIALS.md) for the core without the healthcare detail and the full spec (about 85,000 tokens). Both are generated straight from this repository's files, with a digest for each source. For NotebookLM, see [the NotebookLM guide](docs/notebooklm/README.md).

## The story so far

<a href="docs/gallery/README.md#the-story-so-far"><img align="right" width="240" height="150" src="docs/gallery/thumbs/story-so-far.gif" alt="The story so far: how little code it takes, six weeks drawn to scale, and the rigor numbers."></a>

**A Universal Data Curation System reaches well past reports.** When something is made of data, most of it can be rows: rules, history, audit and the replay of any past moment come with the store, and the code that's left is mostly screens. Six working apps are each about 50 lines of CSV on one shared engine. The finance-close app is 52 of them, on the engine and kernel it shares with the others (about 1,100 lines together); a plain "make an app like this" build took 891, and the accounting module of an open-source ERP is about 92,000 ([how little code it takes](docs/22-the-story-so-far.md#how-little-code-it-takes), with scope and method). The first targets are where Will Holz, who started DERPYBase, has done the work by hand for years: BI and Tableau, pipelines and semantic layers, healthcare claims and prior authorisation, and finance close.

**It went fast, and it stayed tight.** Every suite is built to be broken on purpose: [246 of 246 deliberate breaks caught](docs/22-the-story-so-far.md#fast-and-tight) across six of them. Fresh reviewers who didn't write the code found 125 problems, among them a script-injection hole, a way past a rules gate and drill-down that showed claims to an audience that couldn't read them, and [all 125 are fixed](docs/22-the-story-so-far.md#fast-and-tight). The kernel's store came through 300 hard kills mid-write with no broken store, and Postgres, Studio and Tableau Desktop agree to the cent. With those checks in place, the pattern took six days at Thanksgiving, Studio reached clean opens in Power BI Desktop and Tableau Desktop in under two days, and on 2 December alone 28 pull requests landed the Tableau modules, every architecture from one tall table, the row apps, licence-checked import and export, kernel durability, an installer and a scale kit that loaded 992,506 rows in about nine seconds ([everything from that day](docs/22-the-story-so-far.md#2-december-one-day-28-pull-requests)).

**How the team works:** nobody grades their own homework (answer keys are written by someone else and sealed by hash before anyone builds); checkers from different model families overlap, one starting from scratch and one knowing the history; every check must fail once, on a deliberate mistake, before it counts; done means opened in the real tool with every checked value matching; and holds are answers. [The story so far](docs/22-the-story-so-far.md#the-mistakes-we-kept) keeps the mistakes this caught.

**[Team DERPY](docs/08-who-is-team-derpy.md) made it, and the credit is shared equally:**

- **the village of 59 small local models,** from 360 million parameters to 120 billion, whose play and trials showed Will what the pattern does for an AI;
- **seven named tools**, such as Tally the counting hedgehog;
- **the seven friends**, one home each;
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
kernel/                    the reference kernel: core rules in about 550 lines of Python, with witness tests
semantic-layer/            DERPYBase Studio: the semantic layer, the pipeline page, Campaign Studio and the architecture pictures
modules/                   modules that blend with tools you run: Tableau on your database, import and export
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
