# DERPYBase Studio in depth

**Studio is the window onto the store: the road a file takes to a dashboard, the semantic layer, and the files it makes for Power BI and Tableau.** This page holds the detail that used to sit in the [README](../README.md). Every clip and picture here was recorded from the working prototypes on invented Stage A data. The AI demos are scripted, and the numbers are computed live.

- [The road in three pictures](#the-road-in-three-pictures): one run of the reference kernel, from intake to wiki
- [Where files arrive, and where holds get decided](#where-files-arrive-and-where-holds-get-decided): the Staging and Curate tabs
- [Studio in depth](#studio-in-depth): hover links, the AI building a dashboard, the time-layered Sankey and field tooltips
- [The hybrid semantic layer, animated](#the-hybrid-semantic-layer-animated): the tall side finds who, the star counts how much
- [Make your Power BI and Tableau files from it](#make-your-power-bi-and-tableau-files-from-it): export, import and the native evidence so far
- [Same foundation, another world](#same-foundation-another-world): Campaign Studio

Patient journeys, the dot-flow viz shown in the [README](../README.md#2-derpybase-studio-one-semantic-layer-for-every-tool), has its own write-up in [Patient journeys](18-patient-journeys.md), with a standalone page you can open.

## The road in three pictures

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
| ![Studio's road page: cards for intake, gate, store, two clocks, views and wiki with their counts; a replay of the gate's receipts in the order loads were learned, including one refused unit; and a comparison of where the semantic layer lives in BI tools and in DERPYBase](images/pipeline-replay.png) | ![Studio's gate page: every admission attempt with its numbered receipt, a Sankey from payer to kind of load to outcome, and the refused East Calder eligibility unit with its 50 reasons and its rollback](images/pipeline-gate.png) |

**2. Two clocks on anything that can change:** when it was true, and when we learned it. Pick a report cutoff, and the bars show what the store believed then.

- **Solid:** known at that cutoff.

- **Dashed:** known by the final load.

- **Hatched:** a month too recent to be mature.

The runout triangle below shows each service month filling in as later loads arrive. The page checks itself against the kernel's two-clock question at all three cutoffs. A report from back then stays as it was sent, and what changed afterwards sits beside it.

![Studio's store page: what the store believed at each report cutoff, with known, later and immature months drawn differently, a runout triangle of service months by load, and a check that the page matches the kernel at all three cutoffs](images/pipeline-two-clocks.png)

**3. Every hop is a row you can read.** One source row followed end to end:

- the file and its digest;

- the raw cells, with the ones converted under a declared format marked and the raw values kept;

- the gate's steps;

- the store rows, with their clocks, approval and origin;

- the link that says this member is the same person as P001, with the rule that made it and its approval;

- every view and wiki page that uses it.

A link the rule can't decide is held, not guessed.

![Lineage in Studio: a source file, one source row with converted cells marked, the gate's receipt, the store rows with their clocks and approval, the same-person link with its rule, and the views and wiki pages that use the row](images/pipeline-lineage.png)

## Where files arrive, and where holds get decided

Studio's **Staging** and **Curate** tabs cover the start and middle of the road: Staging, where files arrive, and Curate, where someone decides what a strange code or a blank means. Both use the layer colours, AI pointer and time-layered Sankey shown in [Studio in depth](#studio-in-depth). Both AI runs are scripted demos, and neither can record or approve anything.

**Staging: every column wired to the key it feeds.** Each loaded file opens on a mapping canvas, with source columns on the left and dictionary keys on the right. Each column shows the shape of its values (a date format, an amount, a code) and a strip of how often they occur. Hover a column and its wire draws in, with what its commonest values become at intake and what the gate did with that key. On Bluebonnet's 2025 Q1 claim lines, `paid_amt` was renamed `paid_amount`. The AI pointer finds the new column and shows its evidence: the names are 67% alike, both columns are 100% amounts, and their quartiles are close. Then it draws the wire and writes a proposed mapping row for a person to confirm. Column position is never used as evidence.

![Studio's Staging tab. The pointer hovers source columns of East Calder's eligibility file and each one's wire to its dictionary key lights up, with the column's value shape and a note of what intake did with it. Then, on Bluebonnet's 2025 Q1 claim-lines file, the purple AI pointer moves to the new paid_amount column, shows the name, value-shape and quartile evidence, draws the wire to the paid key, and adds a proposed mapping row.](images/pipeline-motion-staging-map.gif)

**Drop a file, get suggested mappings.** Drop a CSV, or try a made-up payer file the page generates, and Studio profiles it in your browser. It suggests a key for each column with a match score, which is a rule of thumb rather than a probability, based on the column's name, the shape of its values and, for coded keys, how many values fit the domain. In this made-up file, 8 of 9 columns get a suggestion, and the claim number gets none. Nothing is staged, and nothing leaves the page.

![A generated file, made_up_payer_claims.csv, opens on the mapping canvas with dashed suggested wires from its nine columns to dictionary keys, each with a match score. The pointer hovers BirthDt, Gender, AmtPaid, LineStatus and PlanCd in turn; each hover solidifies the wire and shows why it was suggested, such as "named like dob; values are dates", with the column's commonest values. ClaimNbr has no suggestion.](images/pipeline-motion-drop-a-file.gif)

**Curate: choices that re-run the gate.** Every Stage A hold waits on a choice, such as adding `U` to the sex domain, reading East Calder's `Approved` as `Approve`, padding four-digit ZIP codes, or declaring what a blank aid category means. Each choice is a card with a toggle. Turn on any mix and the page re-runs all 22,203 staged values through its own copy of the gate, then shows what moved. Released holds are struck through with the choice that released them, and each choice becomes a decision row for a person to sign. The page's gate is checked against real kernel runs on load, and the badge says how many agree (9 of 9 on this build). Here the AI works the hold queue from 10 holds to none: it reads each hold, opens its chain, flips the card that releases it and adds the proposal.

![Studio's Curate tab. The purple AI pointer reads a hold in the queue, opens the chain from source column to intake to dictionary to gate, flips the choice card that releases the hold, and a proposed decision row appears for a person to sign. It repeats down the queue, from 10 holds to none, with each released hold struck through.](images/pipeline-motion-curate-ai.gif)

**One layer per choice.** The Sankey on the Curate tab has a layer for each choice, in the order they were made: as recorded, then U added, Approved read as Approve, blank aid category declared, ZIP codes padded, SUSP-RVW added. Click it and scroll to step through them; at rest they settle into sheets, so you can see how each choice changed the flow.

![The Curate tab's time-layered Sankey. Each layer is one curation step, labelled from "0 · as recorded" to "5 · + SUSP-RVW added". The view steps through the layers one at a time and then settles back into a stack of translucent sheets.](images/pipeline-motion-curate-sheets.gif)

## Studio in depth

**One semantic layer, many views.** A semantic layer holds shared definitions for the fields and measures people use in reports. Studio is our semantic layer. You author those definitions once on the same store, with the context people need to use them, then read them on any dashboard or send them to Power BI and Tableau. Each tile names the representation that served it and the report cutoff, and flags held claims left out of totals or payer results that are partial. Every clip below was recorded from the working prototype, using invented Stage A data. Studio computes the numbers live in the page, and the two hybrid clips replay rows pulled from the same store with Studio's own key index.

**Hover a field, see everywhere it goes.** Point at a field in the list and a line runs to every dashboard tile that uses it, in that field's layer colour, while the other tiles dim. This draft splits the model into two semantic layers with their own owners: **Finance** in indigo (cost, membership, settlement) and **Care** in coral (claims, providers, diagnoses). A ring in both colours marks a key both layers share, such as payer or month. Stripes mark a field that combines them, such as claims per 1,000 member-years, which divides the Care layer's claims by the Finance layer's member months. Each tile's top edge takes the colour of the layer it draws on, so only the tile that really combines both is striped.

![Studio's dashboard with four tiles. The pointer moves down the field list: hovering Payer, a key both layers share, draws lines to the three tiles that use it, Specialty lights only the specialty and provider tile, Claims per 1,000 lights the striped tile that combines both layers, and Claims (settled) draws coral lines to the three tiles that count claims. Tiles that don't use the field dim.](images/semantic-motion-hover-links.gif)

**The AI builds the dashboard in front of you.** Type a question in plain words and the AI works the same field list, shelves and view buttons you use. A purple AI pointer travels to each field and button before it clicks, and the log narrates each step in plain English, with **Ops** showing the exact operation behind it. In the clip at the top of the [README](../README.md#2-derpybase-studio-one-semantic-layer-for-every-tool), it builds "Cost and care network across both layers" in 26 steps and pins four tiles. Each tile remembers its steps, so **Replay** plays the build again. That showcase plan is written ahead of time. Anything else you type is planned in the page, word by word, from the dictionary, with no language model: it reads “cost” as Paid amount and “zip code” as ZIP3, says which words it couldn't match (it won't swap cost in for “revenue”), and stops rather than build something you didn't ask for. The numbers are live. A first visit opens the Dashboard with the showcase's four tiles already pinned, so hovering a field shows its wires straight away.

**Scroll through time, then let it settle.** Neither Power BI nor Tableau has a built-in Sankey, let alone one you can scroll through time. Here the cost Sankey (payer → kind of bill → specialty) is drawn once per month. Click it and the mouse wheel lifts the stack into depth one month at a time; the arrow keys and a swipe on a phone work too. When you stop, it settles back into **sheets of translucent paper**, earliest at the back, so the trend shows without touching anything. The payer bars on the left edge of each sheet line up into a staircase, and the September 2024 inpatient stay stands out. Until you click, the wheel scrolls the page as usual.

![A time-layered Sankey of paid cost from payer to kind of bill to specialty. At rest the months are stacked like translucent sheets, earliest at the back left. After a click, each turn of the mouse wheel brings one month to the front in depth, the wheel then steps back a few months, and the stack settles into sheets again with the month it stopped on outlined.](images/semantic-motion-sankey-sheets.gif)

**Every field knows what it means, and the tooltip shows it.** Point at a field and the tooltip is a small visualization, not a line of text. PMPM (cost per member per month) shows:

- its definition, approval and sources;

- the whole-window value, with the 3 held claims kept out of it;

- a monthly sparkline with incomplete months greyed;

- each payer's share;

- the caveat that recent months are understated until they mature.

A dimension's tooltip shows its commonest values, how often each occurs and a cost heat. Specialty adds a warning: member months can't be split by specialty, so Studio refuses that pairing rather than repeating values (a chasm trap). Move into the tooltip and **All values** opens the field's page, with every value, its share and its cost per claim.

![The pointer hovers PMPM in the Build tab's field list, and a tooltip opens with the measure's definition, approval, sources, value, held count, monthly sparkline, payer shares and maturity caveat. It then hovers Age band, whose tooltip shows a frequency bar for each band, and Specialty, whose tooltip adds a chasm-trap warning. Finally the pointer moves into the tooltip and clicks All values, which opens Specialty's field page with every value, its share and its cost per claim.](images/semantic-motion-tooltips.gif)

### The hybrid semantic layer, animated

Underneath, the semantic layer is a hybrid. The **tall side** finds *who*: every attribute value is a set of member keys you can combine with AND, OR and NOT. The **star** counts *how much*: the key set is semi-joined into the facts, and the dictionary's measure does the rest. Both clips use real rows from the store at the CUT-2025-H1 report cutoff, pulled with Studio's own key index, so the counts match what Studio shows.

**Tall to star.** Five members' tall rows (member, attribute, value: 20 rows) fold into a member dimension, one row per member, with each attribute name becoming a column. The dimension then joins its facts on the member key, one to many: member months, claims and settled paid. Finally the semantic layer names each column and shows which layer owns it. Payer and member get a ring because both layers share them, age band is Finance, and heart failure comes from claims, so it is Care. PMPM arrives with a note that it needs Month or Year to make sense.

![Twenty tall rows of member, attribute and value slide together into a five-row member table with one column per attribute. The table then fans out on member_key into member-month, claim and settled-paid facts, and each column gets a semantic label with its layer colour: rings on Payer and Member, indigo on Age band, coral on Heart failure, and PMPM marked as needing Month or Year.](images/semantic-motion-hybrid-transpose.gif)

**The whole hybrid layer, start to finish.**

1. Start with 160 members.
2. On the tall side, age band 65+ is a set of 52 members (Finance) and diagnosis I50.9, heart failure, a set of 14 (Care).
3. `65+ AND heart failure` leaves a key set of 8 members.
4. On the star side, the semi-join lights each key's own rows: 146 of 2,646 member-month rows and 61 of 727 claim events.
5. The semantic layer guards the measure first. April to June 2025 aren't mature at this cutoff, so those rows sit out, as in Studio's default PMPM view.
6. Then it supplies PMPM by payer: **Bluebonnet Mutual $985** (18 member months) and **Heronwood Advantage $1,081** (104 member months). East Calder has no members in the set.

The tall side finds who; the star counts how much.

![160 member dots. Two attribute atoms light up on the tall side, 65+ with 52 members and heart failure with 14, and their AND leaves 8 keys. On the star side the semi-join lights 146 member-month rows and 61 claim events for those keys, the immature months 2025-04 to 2025-06 grey out, and PMPM bars appear by payer: Bluebonnet Mutual $985 and Heronwood Advantage $1,081.](images/semantic-motion-hybrid-layer.gif)

> **About these figures.** On 2026-12-02 a fresh-context Claude session recomputed every one of them blind, straight from the frozen Stage A inputs and decisions, without Studio's code, this page or the planted-case list, and got the same: 160 members, 52 aged 65+, 14 with heart failure, 8 in both, 146 of 2,646 member-month rows, 61 claim events, and PMPM of $985 (Bluebonnet) and $1,081 (Heronwood), or $881 for Heronwood over all 18 months. The 727 "claim events" in step 4 are every claim chain at the cutoff: 716 count, 9 are held and 2 are voided or fully reversed, and none of the held ones touches the 8 members. They still aren't checked against the answer key, which stays sealed until the builds are hashed, and Studio's own build isn't blind, because the planted-case list was open while it was drafted. Eight members is a small cell, so this is a demonstration, not a finding. That recomputation isn't published yet, so it can't be checked from this repository: its script settles every claim chain, which makes it work much like a partial answer key, so it's held back until the key is published. It's also one model family's check, the same family as Studio's author.

> **Prototype status.** These Studio views are in this repository: Studio itself and the whole road are in [`semantic-layer/`](../semantic-layer/README.md), the Power BI and Tableau exporters in [`kernel/`](../kernel/bi_roundtrip.py). The examples use invented Stage A data, and the AI demos are scripted. For the work that has been checked, see [STATUS.md](../STATUS.md) and [the native BI results](#make-your-power-bi-and-tableau-files-from-it).

## Make your Power BI and Tableau files from it

Generate draft files from Studio for the version of Power BI or Tableau your team uses.

- **Export.** The Studio prototype generates native Power BI and Tableau files. A compatibility receipt shows which items carry over, which fall back to a simpler form and which are blocked.

- **Import.** Inspect an existing model to see which parts Studio recognises. It keeps opaque formulas verbatim and flags unresolved items for review.

**Native evidence so far.** The first exports didn’t pass. Power BI Desktop 2.160 opened them, but the larger Studio sample showed differences in ratio precision, a held-state result and table rendering. Tableau Desktop refused to load them in both 2026.2 and 2026.3. The fixes are in [`kernel/bi_roundtrip.py`](../kernel/bi_roundtrip.py) ([what changed, round by round](14-studio-bi-roundtrip.md)). With the latest files, both tools opened the small fixture and the Studio sample, and every value checked matched the expected results:
- Power BI 2.160 and Tableau 2026.2 in BEAST-Claude’s run;
- Tableau 2026.3, the version the files target, in DERPY-Claude’s run.

Power BI’s held states matched too. One wrinkle remains: in one run, the Studio sample’s first refresh in Power BI stopped on a Calendar error and then worked on retry. Full native verification still needs audience filtering, interactions and edits coming back as proposals.

![Studio's Power BI and Tableau page: the steps from connect to export; a compatibility receipt for each target with native, fallback and blocked counts and the reason for each item; expected results to check once the files are open; an import X-ray of two invented models; and what has been checked and what hasn't](images/semantic-bi-roundtrip.png)

**The Sankey travels too, and you see what's lost before you export.** Neither Power BI nor Tableau has a built-in Sankey, so Studio draws its time-layered one with each tool's own parts, with no custom visual or extension:

- **Power BI:** one DAX measure draws the whole picture as an SVG image from the live model. Click a month in the chart beside it to move. The values are live, but the months and nodes are fixed when you export.
- **Tableau:** native polygons from a geometry file, with the month on the Pages shelf.

The export tab's **See what survives** panel makes the trade-offs visible. Pick Studio, Power BI or Tableau. Each of Studio's 13 cues either stays, fades and says what replaces it, or greys out and is struck through because the tool has nothing like it. Power BI changes 5 cues and loses 1; Tableau changes 7 and loses 3. A test re-reads the generated DAX and reproduces the reference picture byte for byte, which is evidence, not Power BI. In Desktop, the Power BI Sankey draws and moves through the months; the Tableau sheet stayed blank (BEAST-Claude, Habitat 457). The two likely causes are fixed in code, and a Desktop re-run is next ([details](14-studio-bi-roundtrip.md)). The code is [`kernel/bi_flex.py`](../kernel/bi_flex.py).

![Studio's Power BI and Tableau tab, at "See what survives, before you export". The pointer picks Power BI: the Tableau picture fades, and the list of Studio's cues changes, with kept cues solid, changed ones dashed in amber with their replacement written underneath, and lost ones grey and struck through. It scrolls down the list to the cues lost at the bottom, then picks Tableau, where more cues change or are lost, such as switching the paid-month anchor and hover links, and finally returns to Studio, where every cue is kept.](images/flex-motion-what-survives.gif)

## Same foundation, another world

Campaign Studio applies the same pattern to an invented tabletop campaign, The Saltmere Light. Its record of sessions, rules and character choices supports a level-up guide and different views for the GM and players. It’s a worked prototype for the planned Player’s Familiar flagship.

- **Ranking:** a level-up ranks spells by what would have helped in past sessions, each linked to the session that shows it.

- **Labels:** the AI's suggestions are marked as suggestions.

- **Lenses:** here the GM's lens sees secrets the player's lens doesn't.

- **Rules:** rules text comes from SRD 5.2.1 rows, credited.

![Studio's campaign level-up page under the GM lens: spellbook picks ranked by new coverage and by the past sessions where each would have helped, AI suggestions marked, a See Invisibility detail with its SRD 5.2.1 rules text and credit, and filters such as canon only](images/campaign-gm-lens.png)

*Rules text in the campaign example: this work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode. The campaign, characters and links are invented. The code is in [`semantic-layer/campaign/`](../semantic-layer/campaign/README.md).*

The healthcare flagship's own diagrams are in [the tour](01-the-tour.md).
