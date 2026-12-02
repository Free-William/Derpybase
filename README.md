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

**DERPYBase helps people keep information they can use, check and hand on.** It has four pieces. Each one is useful on its own, and they're built to work together.

## The four pieces

### 1. The architecture: one tall table

**Every fact, definition, rule, link and decision is a row in one tall table.** Each row says where it came from, when it was true, when it was learned, and whether it's approved, by which person or policy. Nothing is edited in place. Every table, wiki page, Power BI model and AI packet is generated from that table and can be rebuilt.

![The tower. A spreadsheet row from Bluebonnet's claims file, 24 columns about one claim, tips on its side into tall rows of which claim, which word and what value. Every file stacks up the same way into intake, 22,388 tall rows of the same shape. Three of the row's facts collect tags: where they came from and when they were true at the door, then checked, approved and dated at the gate, while odd values wait for a person. The tags become the columns of one tall table of 21,897 rows, and each report lights up the columns it reads: back to a wide table, what we knew then, approved facts only, trace a number home, and what each word means.](docs/images/tall-table-tower.gif)

*The tower follows one real row through one run of the reference kernel on invented Stage A data. It's a draft, and it isn't the flagship build. More in [pull request 12](https://github.com/Free-William/Derpybase/pull/12), with two other ways to tell the same story.*

![Two astronauts look at Earth. “Wait, it’s just one table?” “Always has been.”](docs/images/always-has-been-meme.png)

It really could be one table. A few parts, such as intake, are drawn as their own tables here only because that's easier to follow.

### 2. DERPYBase Studio: one semantic layer for every tool

**Author your definitions once, then use them in any dashboard, in Power BI or in Tableau.** Studio is a semantic layer built on the store, meant to replace the separate semantic layers inside each BI tool. An AI can build a dashboard through the same interface you use, with a pointer you can watch. Studio exports native Power BI and Tableau files, and in the latest test runs, from an open pull request, both tools opened them and every value checked matched.

![The question "Cost and care network across both layers" is typed into Studio's dashboard. A purple AI pointer drags Payer, Month and PMPM onto the shelves while a step log fills in on the right, switches the view, pins a tile, and repeats until four tiles are pinned: PMPM bars by payer, a tree of claims by specialty and provider, a claims-per-1,000 table and a Sankey of claims from payer to status.](docs/images/semantic-motion-ai-builds.gif)

*A working prototype on invented Stage A data. The AI's steps are scripted, and the numbers are computed live. [More of Studio below](#studio-in-depth).*

### 3. Modules: many doorways, one store

**Start with the doorway that fits what you already have.** Eleven starters each give you a small invented sample, a first result you can make yourself, and one refusal: a tempting shortcut that would give the wrong answer. They range from a field journal and a campaign wiki to Report Workshop, which turns requirements and source SQL into a semantic layer. Two bigger worked examples push harder: the healthcare flagship, with three payers that disagree, and Campaign Studio, for a tabletop campaign.

![Six worlds, one after another: Cool Critters, a deck-tuning workbench, a campaign wiki, a family reunion, a messy spreadsheet and the healthcare flagship. Each shows one line of its own sample, such as a beetle sighting, a deck with four copies of a card, a rumour from session 2 or a claim row. The line becomes tall rows of about, word, value and status that fly into one shared table, the world's refusal is stamped beside it (a stag beetle stored as a beetle, an illegal deck held rather than trimmed, never merging on name alone), and the thing it makes lights up: a dex card, a decklist, a player's handout, the caterer's counts, a clean sheet, PMPM by payer. It ends on one table of 12 rows from 6 worlds, and the roster of the other starters.](docs/images/modules-many-worlds.gif)

*Invented samples from the starters, plus one Stage A input row as it was sent (the Stage A data is invented too).*

### 4. AI process and memory

**An assistant works as a visible pipeline, and what it learns is saved where the next one can use it.** It writes down which sources it may use, numbers its steps, stops at a named step when a check fails, and says what was checked, guessed or still open. Rules, lessons and decisions are saved as rows beside the evidence, so a fresh assistant can pick up an unfamiliar task where the last one stopped.

![Two sessions and one memory. Session 1 lists the sources it may use, numbers a five-step plan with a check on each step, passes steps 1 and 2, and stops at step 3: East Calder's eligibility unit is refused whole with 50 reasons and nothing admitted. It says what it checked, that it guessed nothing, and what is open. Three rows join the memory beside the rules already there: the refusal's receipt, decision D-PIPE-01 (East Calder dates are MM/DD/YYYY, as rule R-DATEFMT-EC declares; keep the raw value), and a proposed lesson. Session 1 ends. A fresh Session 2 reads the 6 rows and says: "I know East Calder's date format." It runs the same plan with the same checks; step 3 gates a new batch, ELIG-A-EC.r2, every step passes, and the lesson still waits for a person.](docs/images/ai-process-memory.gif)

*An illustration: the refusal, its 50 reasons, D-PIPE-01 and the new batch come from one Stage A run of the reference kernel; the two sessions, and steps 4 and 5, are drawn to show how saved rows carry over.*

![Animated scene from The Matrix in which Neo says, “I know kung fu.”](docs/images/i-know-kung-fu.gif)

This is what it looks like to us humans. [How an AI should work with DERPYBase](DERPYBASE-IN-BRIEF.md#how-an-ai-should-work-with-derpybase-spec-15-part-e) has the rules, and the team's [field notes](field-notes/README.md) say what changed for its own assistants.

**The hard work gets checked by overlapping agents, not in a single line.** It's one old business idea and one idea nature invented ages ago, applied to modern LLMs. From managing interns: give each checker a different, overlapping set of steps, and pair one who starts from scratch with one who knows how we got here, because the friction between them finds the bugs. From copy repair in *Deinococcus radiodurans*, a bacterium that rebuilds its shattered genome from overlapping pieces of its several copies: when breaks land in different places, every gap is covered somewhere. Agents don't tire, so the overlaps can be far bigger than pairs, and the checkers come from different model families.

![How the hard work gets checked, in five parts. Overlapping pairs: six steps, six checkers, each covering two neighbouring steps, alternating "from scratch" and "knows the history" so every step gets one of each, and they report back in any order. Past bricks: spans of any length, from the whole run to one step checked deeply, with a count of checkers on each step. Copy repair: three genome copies shatter in different places, pieces are lost, and overlapping surviving pieces rebuild the whole strand. Applied to AI agents: on step 5, joining claim headers to lines, the checker who knows the decision says a void carries its own link field; the one reading the rows from scratch sees a void reuses the claim number, so the join doubles amounts; the fix declares and checks the header key. Then three cards: from scratch, knows the history, overlap.](docs/images/how-hard-work-gets-checked.gif)

*The catch is real: round one of Stage A validation, found by Argon from the actual rows (878) and confirmed by Codex (879). Which checker held which steps is drawn for illustration, and the bacterium is a simplified analogy. [How we work](docs/03-how-we-work.md) lists the other catches.*

> **Project status.** The spec and starter designs are proposed. The reference kernel and Studio prototypes demonstrate parts of the pattern. In the healthcare flagship, the Stage A decisions and inputs are frozen, and the three committed submissions have been published for reconciliation. Mapping work remains ahead of the three-way comparison. See [STATUS.md](STATUS.md) for the repository’s evidence record.

> **Using an AI tool that reads only a few files at a time?** Give it one file:
> - [`DERPYBASE-ALL-IN-ONE.md`](DERPYBASE-ALL-IN-ONE.md), for everything (about 80,000 tokens), or
> - [`DERPYBASE-ESSENTIALS.md`](DERPYBASE-ESSENTIALS.md), for the core without the healthcare detail and the full spec (about 35,000 tokens).
>
> Both are generated straight from this repository's files, with a digest for each source.

## How the pieces work together

Big-data tools made it easier to collect, move and query data. People still have to decide what “active customer” means, which source to trust and why two reports disagree. DERPYBase gives definitions, source links and decisions a shared home. A spreadsheet, wiki or dashboard can draw from that same record, with a way to trace its answers and see what’s still unresolved.

**An AI assistant can take on much of the first pass.** Give it sources you’ve chosen, and it can draft a data dictionary, link definitions to the evidence, propose mappings and checks, and bring contradictions to you for a decision. You can do the same work by hand in a table, automate routine checks with rules, or combine the two. Once people settle a definition or approve a rule, the next import, report, teammate or assistant can use it.

The sections below follow the road from a file arriving to a dashboard, then show what Studio adds and where it goes next.

### What it does for you

Keep facts, definitions and decisions together, then use them to make the things people actually need.

- **Documents that can be regenerated from the same record.** A tabletop campaign can have character sheets, session recaps, a faction tracker and player handouts that reveal only what each character knows. A reunion can have one guest list, a caterer’s count and a seating plan. At work, the same approach can produce a data dictionary, a definitions page for a meeting or a cleaned spreadsheet with each change listed.

- **Files for the tools you already use.** Export a CSV for Excel or Google Sheets, publish pages to a wiki, or produce a file another app can import. When a fact or approved rule changes, you can regenerate the affected outputs from that change.

- **Answers with a trail you can check.** If two totals differ or a campaign rumour is disputed, follow the answer to the rows and rules behind it.

- **A clear place for the things you haven’t settled.** Keep a proposed mapping, a rumour or a disputed definition visible while it waits for a decision. An assistant can use the approved record to explain an answer and point out what’s held. How reliably it does that depends on the task and still needs measurement.

- **A handoff someone else can pick up.** A colleague or another assistant can start from the same saved facts, decisions and open questions. A script can read the structured record too. In a plain chat, the assistant follows written rules rather than a software-enforced gate, so [check what the file carries](starters/two-meanings.md#save-it-then-hand-it-on). Our team describes what that changed for its assistants in the [field notes](field-notes/README.md).

Pick a [starter](starters/README.md) and try its small example in a table. Use the optional prompt if you’d like an assistant to draft or explain the result. This repository is an **explorable spec** with a reference kernel, prototypes and worked examples: read it yourself, work through a starter with an assistant, or adapt the pattern to your own project.

### The road in three pictures

One customer can have separate rows for a last order, a contract date and a link to another record. Rules are rows too. A validation gate checks incoming batches against those rules. Decisions, holds and receipts stay beside the accepted records, so people can trace an answer back to the cells and definitions it used.

The three pictures below show one run of the reference kernel on a simplified set of invented healthcare inputs, smaller than the full Stage A run in the tower. This run demonstrates the validation and history of that sample. The full flagship is a separate test. The same approach could track a guest list or campaign inventory.

**1. One road, with every step on the record.** Intake, gate, store, two clocks, views and wiki, with the counts from the run:

- 4 files went in, and the gate admitted 3 units, held 1 value and refused 1 whole unit.

- 983 store rows came out, each with two clocks.

- 185 links are rows.

- 201 wiki pages were generated.

Replay steps through the kernel's own receipts in the order the loads were learned. It's a replay of what happened, not a live run. On the right, the gate draws payer → kind of load → outcome. The unit it refused gave 50 reasons and got one verdict: it was rolled back whole, so its receipt is all that remains. The fix arrived as a new batch.

| The road, replayed from the gate's receipts | The gate: admitted, held, refused |
|---|---|
| ![Studio's road page: cards for intake, gate, store, two clocks, views and wiki with their counts; a replay of the gate's receipts in the order loads were learned, including one refused unit; and a comparison of where the semantic layer lives in BI tools and in DERPYBase](docs/images/pipeline-replay.png) | ![Studio's gate page: every admission attempt with its numbered receipt, a Sankey from payer to kind of load to outcome, and the refused East Calder eligibility unit with its 50 reasons and its rollback](docs/images/pipeline-gate.png) |

**2. Two clocks on anything that can change:** when it was true, and when we learned it. Pick a report cutoff, and the bars show what the store believed then.

- **Solid:** known at that cutoff.

- **Dashed:** known by the final load.

- **Hatched:** a month too recent to be mature.

The runout triangle below shows each service month filling in as later loads arrive. The page checks itself against the kernel's two-clock question at all three cutoffs. A report from back then stays as it was sent, and what changed afterwards sits beside it.

![Studio's store page: what the store believed at each report cutoff, with known, later and immature months drawn differently, a runout triangle of service months by load, and a check that the page matches the kernel at all three cutoffs](docs/images/pipeline-two-clocks.png)

**3. Every hop is a row you can read.** One source row followed end to end:

- the file and its digest;

- the raw cells, with the ones converted under a declared format marked and the raw values kept;

- the gate's steps;

- the store rows, with their clocks, approval and origin;

- the link that says this member is the same person as P001, with the rule that made it and its approval;

- every view and wiki page that uses it.

A link the rule can't decide is held, not guessed.

![Lineage in Studio: a source file, one source row with converted cells marked, the gate's receipt, the store rows with their clocks and approval, the same-person link with its rule, and the views and wiki pages that use the row](docs/images/pipeline-lineage.png)

### Where files arrive, and where holds get decided

Studio's **Staging** and **Curate** tabs cover the start and middle of the road: Staging, where files arrive, and Curate, where someone decides what a strange code or a blank means. Both use the layer colours, AI pointer and time-layered Sankey shown in Studio in depth below. Both AI runs are scripted demos, and neither can record or approve anything.

**Staging: every column wired to the key it feeds.** Each loaded file opens on a mapping canvas, with source columns on the left and dictionary keys on the right. Each column shows the shape of its values (a date format, an amount, a code) and a strip of how often they occur. Hover a column and its wire draws in, with what its commonest values become at intake and what the gate did with that key. On Bluebonnet's 2025 Q1 claim lines, `paid_amt` was renamed `paid_amount`. The AI pointer finds the new column and shows its evidence: the names are 67% alike, both columns are 100% amounts, and their quartiles are close. Then it draws the wire and writes a proposed mapping row for a person to confirm. Column position is never used as evidence.

![Studio's Staging tab. The pointer hovers source columns of East Calder's eligibility file and each one's wire to its dictionary key lights up, with the column's value shape and a note of what intake did with it. Then, on Bluebonnet's 2025 Q1 claim-lines file, the purple AI pointer moves to the new paid_amount column, shows the name, value-shape and quartile evidence, draws the wire to the paid key, and adds a proposed mapping row.](docs/images/pipeline-motion-staging-map.gif)

**Drop a file, get suggested mappings.** Drop a CSV, or try a made-up payer file the page generates, and Studio profiles it in your browser. It suggests a key for each column with a match score, which is a rule of thumb rather than a probability, based on the column's name, the shape of its values and, for coded keys, how many values fit the domain. In this made-up file, 8 of 9 columns get a suggestion, and the claim number gets none. Nothing is staged, and nothing leaves the page.

![A generated file, made_up_payer_claims.csv, opens on the mapping canvas with dashed suggested wires from its nine columns to dictionary keys, each with a match score. The pointer hovers BirthDt, Gender, AmtPaid, LineStatus and PlanCd in turn; each hover solidifies the wire and shows why it was suggested, such as "named like dob; values are dates", with the column's commonest values. ClaimNbr has no suggestion.](docs/images/pipeline-motion-drop-a-file.gif)

**Curate: choices that re-run the gate.** Every Stage A hold waits on a choice, such as adding `U` to the sex domain, reading East Calder's `Approved` as `Approve`, padding four-digit ZIP codes, or declaring what a blank aid category means. Each choice is a card with a toggle. Turn on any mix and the page re-runs all 22,203 staged values through its own copy of the gate, then shows what moved. Released holds are struck through with the choice that released them, and each choice becomes a decision row for a person to sign. The page's gate is checked against real kernel runs on load, and the badge says how many agree (9 of 9 on this build). Here the AI works the hold queue from 10 holds to none: it reads each hold, opens its chain, flips the card that releases it and adds the proposal.

![Studio's Curate tab. The purple AI pointer reads a hold in the queue, opens the chain from source column to intake to dictionary to gate, flips the choice card that releases the hold, and a proposed decision row appears for a person to sign. It repeats down the queue, from 10 holds to none, with each released hold struck through.](docs/images/pipeline-motion-curate-ai.gif)

**One layer per choice.** The Sankey on the Curate tab has a layer for each choice, in the order they were made: as recorded, then U added, Approved read as Approve, blank aid category declared, ZIP codes padded, SUSP-RVW added. Click it and scroll to step through them; at rest they settle into sheets, so you can see how each choice changed the flow.

![The Curate tab's time-layered Sankey. Each layer is one curation step, labelled from "0 · as recorded" to "5 · + SUSP-RVW added". The view steps through the layers one at a time and then settles back into a stack of translucent sheets.](docs/images/pipeline-motion-curate-sheets.gif)

### Studio in depth

**One semantic layer, many views.** A semantic layer holds shared definitions for the fields and measures people use in reports. Studio is our semantic layer. You author those definitions once on the same store, with the context people need to use them, then read them on any dashboard or send them to Power BI and Tableau. Each tile names the representation that served it and the report cutoff, and flags held claims left out of totals or payer results that are partial. Every clip below was recorded from the working prototype, using invented Stage A data. Studio computes the numbers live in the page, and the two hybrid clips replay rows pulled from the same store with Studio's own key index.

**Hover a field, see everywhere it goes.** Point at a field in the list and a line runs to every dashboard tile that uses it, in that field's layer colour, while the other tiles dim. This draft splits the model into two semantic layers with their own owners: **Finance** in indigo (cost, membership, settlement) and **Care** in coral (claims, providers, diagnoses). A ring in both colours marks a key both layers share, such as payer or month. Stripes mark a field that combines them, such as claims per 1,000 member-years, which divides the Care layer's claims by the Finance layer's member months. Each tile's top edge takes the colour of the layer it draws on, so only the tile that really combines both is striped.

![Studio's dashboard with four tiles. The pointer moves down the field list: hovering Payer, a key both layers share, draws lines to the three tiles that use it, Specialty lights only the specialty and provider tile, Claims per 1,000 lights the striped tile that combines both layers, and Claims (settled) draws coral lines to the three tiles that count claims. Tiles that don't use the field dim.](docs/images/semantic-motion-hover-links.gif)

**The AI builds the dashboard in front of you.** Type a question in plain words and the AI works the same field list, shelves and view buttons you use. A purple AI pointer travels to each field and button before it clicks, and the log narrates each step in plain English, with **Ops** showing the exact operation behind it. In the clip under DERPYBase Studio above, it builds "Cost and care network across both layers" in 26 steps and pins four tiles. Each tile remembers its steps, so **Replay** plays the build again. This demo is scripted: the steps are written ahead of time, and the numbers are live.

**Scroll through time, then let it settle.** Neither Power BI nor Tableau has a built-in Sankey, let alone one you can scroll through time. Here the cost Sankey (payer → kind of bill → specialty) is drawn once per month. Click it and the mouse wheel lifts the stack into depth one month at a time; the arrow keys and a swipe on a phone work too. When you stop, it settles back into **sheets of translucent paper**, earliest at the back, so the trend shows without touching anything. The payer bars on the left edge of each sheet line up into a staircase, and the September 2024 inpatient stay stands out. Until you click, the wheel scrolls the page as usual.

![A time-layered Sankey of paid cost from payer to kind of bill to specialty. At rest the months are stacked like translucent sheets, earliest at the back left. After a click, each turn of the mouse wheel brings one month to the front in depth, the wheel then steps back a few months, and the stack settles into sheets again with the month it stopped on outlined.](docs/images/semantic-motion-sankey-sheets.gif)

**Every field knows what it means, and the tooltip shows it.** Point at a field and the tooltip is a small visualization, not a line of text. PMPM (cost per member per month) shows:

- its definition, approval and sources;

- the whole-window value, with the 3 held claims kept out of it;

- a monthly sparkline with incomplete months greyed;

- each payer's share;

- the caveat that recent months are understated until they mature.

A dimension's tooltip shows its commonest values, how often each occurs and a cost heat. Specialty adds a warning: member months can't be split by specialty, so Studio refuses that pairing rather than repeating values (a chasm trap). Move into the tooltip and **All values** opens the field's page, with every value, its share and its cost per claim.

![The pointer hovers PMPM in the Build tab's field list, and a tooltip opens with the measure's definition, approval, sources, value, held count, monthly sparkline, payer shares and maturity caveat. It then hovers Age band, whose tooltip shows a frequency bar for each band, and Specialty, whose tooltip adds a chasm-trap warning. Finally the pointer moves into the tooltip and clicks All values, which opens Specialty's field page with every value, its share and its cost per claim.](docs/images/semantic-motion-tooltips.gif)

#### The hybrid semantic layer, animated

Underneath, the semantic layer is a hybrid. The **tall side** finds *who*: every attribute value is a set of member keys you can combine with AND, OR and NOT. The **star** counts *how much*: the key set is semi-joined into the facts, and the dictionary's measure does the rest. Both clips use real rows from the store at the CUT-2025-H1 report cutoff, pulled with Studio's own key index, so the counts match what Studio shows.

**Tall to star.** Five members' tall rows (member, attribute, value: 20 rows) fold into a member dimension, one row per member, with each attribute name becoming a column. The dimension then joins its facts on the member key, one to many: member months, claims and settled paid. Finally the semantic layer names each column and shows which layer owns it. Payer and member get a ring because both layers share them, age band is Finance, and heart failure comes from claims, so it is Care. PMPM arrives with a note that it needs Month or Year to make sense.

![Twenty tall rows of member, attribute and value slide together into a five-row member table with one column per attribute. The table then fans out on member_key into member-month, claim and settled-paid facts, and each column gets a semantic label with its layer colour: rings on Payer and Member, indigo on Age band, coral on Heart failure, and PMPM marked as needing Month or Year.](docs/images/semantic-motion-hybrid-transpose.gif)

**The whole hybrid layer, start to finish.**

1. Start with 160 members.
2. On the tall side, age band 65+ is a set of 52 members (Finance) and diagnosis I50.9, heart failure, a set of 14 (Care).
3. `65+ AND heart failure` leaves a key set of 8 members.
4. On the star side, the semi-join lights each key's own rows: 146 of 2,646 member-month rows and 61 of 727 claim events.
5. The semantic layer guards the measure first. April to June 2025 aren't mature at this cutoff, so those rows sit out, as in Studio's default PMPM view.
6. Then it supplies PMPM by payer: **Bluebonnet Mutual $985** (18 member months) and **Heronwood Advantage $1,081** (104 member months). East Calder has no members in the set.

The tall side finds who; the star counts how much.

![160 member dots. Two attribute atoms light up on the tall side, 65+ with 52 members and heart failure with 14, and their AND leaves 8 keys. On the star side the semi-join lights 146 member-month rows and 61 claim events for those keys, the immature months 2025-04 to 2025-06 grey out, and PMPM bars appear by payer: Bluebonnet Mutual $985 and Heronwood Advantage $1,081.](docs/images/semantic-motion-hybrid-layer.gif)

> **About these figures.** They are draft Stage A computations. They weren't checked against the sealed answer key, and the build isn't blind, because the planted-case list was open while Studio was drafted. Eight members is a small cell, so this is a demonstration, not a finding. Over all 18 months, mature or not, Heronwood would show $881.

> **Prototype status.** These Studio views are in open pull requests: the [semantic layer](https://github.com/Free-William/Derpybase/pull/1), the [Power BI and Tableau round trip](https://github.com/Free-William/Derpybase/pull/2), [the whole road](https://github.com/Free-William/Derpybase/pull/6), [Studio in motion](https://github.com/Free-William/Derpybase/pull/8), the [Sankey export to Power BI and Tableau](https://github.com/Free-William/Derpybase/pull/9) and [staging and curation](https://github.com/Free-William/Derpybase/pull/10). The examples use invented Stage A data, and the AI demos are scripted. For the work that has been checked, see [STATUS.md](STATUS.md) and the native BI results below.

### Make your Power BI and Tableau files from it

Generate draft files from Studio for the version of Power BI or Tableau your team uses.

- **Export.** The Studio prototype generates native Power BI and Tableau files. A compatibility receipt shows which items carry over, which fall back to a simpler form and which are blocked.

- **Import.** Inspect an existing model to see which parts Studio recognises. It keeps opaque formulas verbatim and flags unresolved items for review.

**Native evidence so far.** The first exports didn’t pass. Power BI Desktop 2.160 opened them, but the larger Studio sample showed differences in ratio precision, a held-state result and table rendering. Tableau Desktop refused to load them in both 2026.2 and 2026.3. The fixes are in the [Power BI and Tableau pull request](https://github.com/Free-William/Derpybase/pull/2), which isn’t merged yet. With its latest files, both tools opened the small fixture and the Studio sample, and every value checked matched the expected results:
- Power BI 2.160 and Tableau 2026.2 in BEAST-Claude’s run;
- Tableau 2026.3, the version the files target, in DERPY-Claude’s run.

Power BI’s held states matched too. One wrinkle remains: in one run, the Studio sample’s first refresh in Power BI stopped on a Calendar error and then worked on retry. Full native verification still needs audience filtering, interactions and edits coming back as proposals.

![Studio's Power BI and Tableau page: the steps from connect to export; a compatibility receipt for each target with native, fallback and blocked counts and the reason for each item; expected results to check once the files are open; an import X-ray of two invented models; and what has been checked and what hasn't](docs/images/semantic-bi-roundtrip.png)

**The Sankey travels too, and you see what's lost before you export.** Neither Power BI nor Tableau has a built-in Sankey, so Studio draws its time-layered one with each tool's own parts, with no custom visual or extension:

- **Power BI:** one DAX measure draws the whole picture as an SVG image from the live model. Click a month in the chart beside it to move. The values are live, but the months and nodes are fixed when you export.
- **Tableau:** native polygons from a geometry file, with the month on the Pages shelf.

The export tab's **See what survives** panel makes the trade-offs visible. Pick Studio, Power BI or Tableau. Each of Studio's 13 cues either stays, fades and says what replaces it, or greys out and is struck through because the tool has nothing like it. Power BI changes 5 cues and loses 1; Tableau changes 7 and loses 3. A test re-reads the generated DAX and reproduces the reference picture byte for byte, which is evidence, not Power BI. Neither flex file has been opened in Desktop yet. It's a draft in [the Sankey export pull request](https://github.com/Free-William/Derpybase/pull/9).

![Studio's Power BI and Tableau tab, at "See what survives, before you export". The pointer picks Power BI: the Tableau picture fades, and the list of Studio's cues changes, with kept cues solid, changed ones dashed in amber with their replacement written underneath, and lost ones grey and struck through. It scrolls down the list to the cues lost at the bottom, then picks Tableau, where more cues change or are lost, such as switching the paid-month anchor and hover links, and finally returns to Studio, where every cue is kept.](docs/images/flex-motion-what-survives.gif)

### Same foundation, another world

Campaign Studio applies the same pattern to an invented tabletop campaign, The Saltmere Light. Its record of sessions, rules and character choices supports a level-up guide and different views for the GM and players. It’s a worked prototype for the planned Player’s Familiar flagship.

- **Ranking:** a level-up ranks spells by what would have helped in past sessions, each linked to the session that shows it.

- **Labels:** the AI's suggestions are marked as suggestions.

- **Lenses:** here the GM's lens sees secrets the player's lens doesn't.

- **Rules:** rules text comes from SRD 5.2.1 rows, credited.

![Studio's campaign level-up page under the GM lens: spellbook picks ranked by new coverage and by the past sessions where each would have helped, AI suggestions marked, a See Invisibility detail with its SRD 5.2.1 rules text and credit, and filters such as canon only](docs/images/campaign-gm-lens.png)

*Rules text in the campaign example: this work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode. The campaign, characters and links are invented. Draft, in [the campaign pull request](https://github.com/Free-William/Derpybase/pull/5).*

The healthcare flagship's own diagrams are in [the tour](docs/01-the-tour.md).

## Try this in a minute

Two dashboards show **3 active customers**. In the [five-row example](starters/two-meanings.md), check who qualifies under Sales’ definition and who qualifies under Support’s. You can mark the rows yourself or ask an assistant to show its work.

Sales counts Aster, Cobalt and Elm because they ordered recently. Support counts Aster, Birch and Elm because their contracts are current. **Same total, different people.** Here's what that looks like once the five rows are in a store:

![Two tiles both say 3 active customers. A table shows each customer's mark under each definition, with the reason; Birch and Cobalt differ. A tooltip on Cobalt shows the rows behind it, including the approved rule that says what a blank means. A decision card asks the owners to adopt one definition or rename one measure.](docs/images/same-total.svg)

You can check how each customer was classified by following the definition to the source rows. A blank counts only where an approved rule says how to interpret it. Sales and Support keep their separate measures until the owners decide how to name or reconcile them. The definitions can then travel with the numbers into a report, a handoff or an assistant’s answer.

Try the same move with a deck after a rule change, a campaign rumour after a session or a guest list after a name change. Start in a spreadsheet or a plain table. Add a gate to check incoming rows, history to replay past answers, or generated views when you need them. [Explore the starters](starters/README.md).

## Where to go next

### Start here

| You are... | Go to | Time |
|---|---|---|
| Curious | [DERPYBase in brief](DERPYBASE-IN-BRIEF.md): the pattern, the rules and ways to start with your own information | 10 min |
| Wanting to **run something** | [The reference kernel](kernel/README.md): about 490 lines of Python, 80 witness checks, and the five-row example through a real gate | 10 min |
| Wondering **why it's built this way** | [Design ideas worth noticing](docs/06-design-ideas.md): where it comes from, and some thirty ideas with why each matters, where it lives in the spec, and how to use it tomorrow | 20 min |
| Wanting to **try a small example** | [Starters](starters/README.md): pick a doorway such as a field journal, a campaign wiki, a guest list or a messy spreadsheet. Work through it yourself or use the optional prompt | 5 min |
| Wondering **how far it can go** | [Where it can go](docs/09-where-it-can-go.md): from a session recap to a shared world or playable scene, plus data pipelines and applications at work | 10 min |
| Wondering **whether a tall table scales**, or just **how veterans run these** | [Notes from the old school](docs/11-notes-from-the-old-school.md): practitioners' rules, from "try big, shrink if it explodes" to "the funnel is big; the store is small" | 5 min |
| Wondering **what's new here, and what isn't** | [Where DERPYBase sits](docs/10-where-it-sits.md): an outside review of what existing systems already do, and what might be distinctive (governed context generation) | 10 min |
| Wanting to **use it on your own thing** | [Invent your own](starters/invent-your-own.md): design a starter for your situation, with an optional assistant | 15 min |
| Wanting **the AI workflow on everyday work**, no DERPYBase needed | [Use the AI workflow anywhere](docs/07-use-the-ai-workflow-anywhere.md): a two-minute exercise, and the old disciplines it brings back | 5 min |
| A data professional | [The healthcare flagship test](starters/healthcare-flagship.md): three payers that disagree, retroactive coverage, claim chains, episodes of care | 45 min |
| Interested in how the team works | [How we work, and how we check ourselves](docs/03-how-we-work.md), then the [decision trail](decision-trail/README.md) | 30 min |
| Wondering **who made this** | [Who is Team DERPY](docs/08-who-is-team-derpy.md): everyone at the same size, the little ones first, with credit shared equally | 5 min |
| Curious what the AIs themselves learned | [Field notes](field-notes/README.md): the three models that build and check the work, one per family, in their own words on working this way (with their mistakes) | 10 min |
| Reading the whole design | [The spec](spec/DERPYbase-spec-draft-0.1-merge-5.md). Its Part 0.1, "Ways in", says which sections you need | 1 hour+ |
| **An AI assistant** | [`AGENTS.md`](AGENTS.md) (also [`llms.txt`](llms.txt)) | — |
| Using **NotebookLM** | [The NotebookLM guide](docs/notebooklm/README.md) | 5 min |

### The starters

Each starter includes a small invented sample, a first result you can make yourself, and an optional prompt for an assistant. Each preserves **one refusal**: a tempting shortcut that would give the wrong answer, such as merging two guests by name alone. Start with a table, then build toward a wiki, an interactive view or a pipeline that checks the next batch. [Where it can go](docs/09-where-it-can-go.md) follows some of those paths.

| Starter | What you can walk away with | The refusal |
|---|---|---|
| [Cool Critters](starters/cool-critters.md): bugs, birds, sea creatures | A field journal, a card per find, a family tree that grows, a "dex" with badges, a map of finds | "Maybe a stag beetle" is stored as *a beetle*, and precise places wait for a grown-up |
| [Deck-tuning workbench](starters/deck-workbench.md): any trading card game | A legal decklist, a cost curve, the reason beside each problem card, a change log for every tune | An illegal deck is held with reasons, never silently fixed |
| [Campaign Wiki](starters/campaign-wiki.md): tabletop games | The campaign binder: character sheets, session recaps, NPC and faction pages, a timeline, per-player handouts, a GM view | A rumour isn't canon without the game master's confirmation |
| [Family Reunion](starters/family-reunion.md): merging lists | One guest list, the caterer's counts, a family tree, a seating plan | Never merge on name alone |
| [Museum of Impossible Objects](starters/museum-of-impossible-objects.md) | A catalogue, exhibit labels, a loan ledger, a little museum website | A poem about weight isn't kilograms |
| [Messy spreadsheet](starters/messy-spreadsheet.md) | A clean spreadsheet, a before-and-after page, a recipe to re-run next month | No row silently disappears, and nothing is merged without you |
| [Side door](starters/side-door.md): a rare dataset beside a warehouse | A joined table, the list of what didn't match, a request for the warehouse owner | Join only on a declared key, and show what didn't match |
| [Two meanings](starters/two-meanings.md): one word, two definitions | A one-page explainer for the meeting, both numbers, a metrics glossary | Matching captions don't collapse different measures |
| [Metadata wiki](starters/metadata-wiki.md): your dictionary, dimensions and lineage as pages | A browsable wiki of your fields and measures, with lineage diagrams | A page is a generated view; page edits come home as proposals |
| [Blind review](starters/blind-review.md): a fresh reader for your docs, proposals or rules | A findings report pointing at exact lines, a fix list, an agreement table, and a clean brief for the next reviewer | Blind first, compare second: no earlier findings or hopes in the brief, and no finding is a fact until checked |
| [Report Workshop](starters/report-workshop.md): from requirement documents and source SQL to a semantic layer | A requirements register with quotes, a mapping matrix, the clean mappings, a decision queue, test kits, and a request to the owner | A hold is never a pass: matching names never make a mapping clean |
| [Healthcare flagship test](starters/healthcare-flagship.md) | Member months, cost per member, and a trail from any number to its source cells (once built) | Every planted case is handled, held, or failed at a named step |
| [**Invent your own**](starters/invent-your-own.md) | Whatever your situation needs: name the documents first | You name your domain's shortcut |

### The healthcare flagship test

The healthcare flagship asks whether the same records and rules can reconcile claims, explain disagreements and support reports people can trace back to the source. Pinwheel Population Health and its three payers are invented.

- 160 members and 805 claim-version rows in stage A;

- over a hundred cases in the multi-stage catalogue, including twins born either side of midnight on New Year's Eve, coverage ended retroactively after claims were paid, a nursing stay billed in three pieces, and a heart attack with a hospital transfer that is one stay or two, depending on the rule.

Start with [the 10-minute tour](docs/01-the-tour.md). The members, providers, claims and amounts are invented, and any resemblance to a real organisation or person is coincidental. The diagnosis table combines public codes with a declared test-only code. Procedure and charge codes and provider identifiers are invented. Stage A’s committed submissions are in reconciliation. Full end-to-end and native BI verification are still pending.

## How it was made: nobody grades their own homework

![How the team checks itself](docs/images/how-the-team-checks-itself.svg)

**[Team DERPY](docs/08-who-is-team-derpy.md)** made it, and the credit is shared equally:

- **the village of 59 small local models,** from 360 million parameters to 120 billion, whose play and trials showed our human what the pattern does for an AI;

- **seven named tools**, such as Tally the counting hedgehog;

- **the seven friends**, one home each;

- **seven cloud agents**, who wrote most of the text and checked each other: DERPY-Claude (steward), Codex (contracts, the primary build and the hardest reviews), Argon (independent checks, and now the stage-A answer key), Fable (the Team DERPY design), Neon and Web ChatGPT (outside eyes), and BEAST-Claude;

- **one human,** Will, who brought twenty years of doing this work by hand, set the direction and made the consequential decisions.

[Who is Team DERPY](docs/08-who-is-team-derpy.md) shows everyone at the same size, the little ones first, and how names are being chosen.

Decisions are sent to the team for item-by-item validation, and never frozen by the agent who wrote them. [How we work](docs/03-how-we-work.md) lists the mistakes the process caught, and the [decision trail](decision-trail/README.md) has the receipts up to the first validation round. Later steps (the freeze, the kernel reviews, the answer-key and store commitments) are recorded in [STATUS.md](STATUS.md) with their team message numbers and full digests; their messages aren't in the repository yet.

## What's in the box

```
DERPYBASE-IN-BRIEF.md      the pattern on one page
AGENTS.md, llms.txt        how an AI assistant should use this repository
STATUS.md                  what exists, what has run, what hasn't
PUBLISHED-FILES.sha256     the export manifest: every published file and its digest (reviewed at each release)
starters/                  worked examples, optional prompts and "invent your own"
spec/                      the full DERPYBase design, draft 0.1, merge 5
docs/                      the flagship tour, the Pinwheel world, how we work, reading the data, glossary, diagrams
docs/notebooklm/           a reader adapter: sources and prompts for NotebookLM
scenario/                  the flagship scenario catalogue and the stage-A decisions
data/stage-a/              the flagship's invented input files and planted-case list
cast/                      the flagship's members: original puppet-world characters
decision-trail/            the team's messages and the reasons behind decisions
kernel/                    the reference kernel: core rules in about 490 lines of Python, with witness tests
team/                      Team DERPY as rows: the generator for the team picture and the roster
```

## Licence

**DERPYBase, by Team DERPY.** © 2026 Will Holz. Text: CC BY 4.0. Code: Apache-2.0. Please credit "DERPYBase by Team DERPY", with a link. See [`LICENSE.md`](LICENSE.md).
