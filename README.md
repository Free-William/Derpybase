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

*One real row, followed through one run of the [reference kernel](kernel/README.md) on the frozen Stage A inputs; every count comes from that run, and the [pipeline script](semantic-layer/ux/pipeline_bridge.py) reproduces it. Source, with two other ways to tell the same story: [`tall_table.html`](semantic-layer/ux/tall_table.html) ([how it's built](docs/17-the-whole-architecture.md)).*

![Two astronauts look at Earth. “Wait, it’s just one table?” “Always has been.”](docs/images/always-has-been-meme.png)

### 2. DERPYBase Studio: one semantic layer for every tool

**Author your definitions once, then use them in any dashboard, in Power BI or in Tableau.** Studio is a semantic layer built on the store, meant to replace the separate semantic layers inside each BI tool. An AI can build a dashboard through the same interface you use, with a pointer you can watch. Studio exports native Power BI and Tableau files. In the latest native runs, Power BI Desktop and Tableau Desktop opened them and every value checked matched. [Open Studio](semantic-layer/README.md): one command builds it, and it runs in your browser.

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

> **Where it stands.** Studio, the kernel, the BI round trip and the Tableau modules run today. In the healthcare flagship, the Stage A decisions and inputs are frozen, and all three submissions (the answer key, the primary build and the steward's store) are hash-committed and mapped; the three-way comparison is next. [STATUS.md](STATUS.md) has the evidence for every piece.

> **Using an AI tool that reads only a few files at a time?** Give it one file:
> - [`DERPYBASE-ALL-IN-ONE.md`](DERPYBASE-ALL-IN-ONE.md), for everything (about 145,000 tokens), or
> - [`DERPYBASE-ESSENTIALS.md`](DERPYBASE-ESSENTIALS.md), for the core without the healthcare detail and the full spec (about 85,000 tokens).
>
> Both are generated straight from this repository's files, with a digest for each source.

## How the pieces work together

Big-data tools made data easier to collect, move and query, but people still have to decide what “active customer” means, which source to trust and why two reports disagree. DERPYBase gives definitions, source links and decisions a shared home. A spreadsheet, wiki or dashboard can draw from that same record, with a way to trace its answers and see what’s still unresolved.

**An AI assistant can take on much of the first pass.** Give it sources you’ve chosen, and it can draft a data dictionary, link definitions to the evidence, propose mappings and checks, and bring contradictions to you for a decision. You can do the same work by hand in a table, automate routine checks with rules, or combine the two. Once people settle a definition or approve a rule, the next import, report, teammate or assistant can use it.

### What it does for you

Keep facts, definitions and decisions together, and make what people need from them.

- **Documents that can be regenerated from the same record.** A tabletop campaign can have character sheets, session recaps, a faction tracker and player handouts that reveal only what each character knows. A reunion can have one guest list, a caterer’s count and a seating plan. At work, the same approach can produce a data dictionary, a definitions page for a meeting or a cleaned spreadsheet with each change listed.

- **Files for the tools you already use.** Export a CSV for Excel or Google Sheets, publish pages to a wiki, or produce a file another app can import. When a fact or approved rule changes, you can regenerate the affected outputs from that change.

- **Answers with a trail you can check.** If two totals differ or a campaign rumour is disputed, follow the answer to the rows and rules behind it.

- **A clear place for the things you haven’t settled.** Keep a proposed mapping, a rumour or a disputed definition visible while it waits for a decision. An assistant can use the approved record to explain an answer and point out what’s held.

- **A handoff someone else can pick up.** A colleague or another assistant can start from the same saved facts, decisions and open questions. A script can read the structured record too, and the kernel enforces the gate in code ([what a plain chat handoff carries](starters/two-meanings.md#save-it-then-hand-it-on)).

Pick a [starter](starters/README.md) and try its small example in a table. Use the optional prompt if you’d like an assistant to draft or explain the result. DERPYBase is a **Universal Data Curation System**, and everything here is open to use: run the reference kernel, open Studio, work through a starter with an assistant, or adapt the pattern to your own project.

### Studio, in more depth

[DERPYBase Studio in depth](docs/24-studio-in-depth.md) has the rest of the tour, with every clip:

- **[The road in three pictures](docs/24-studio-in-depth.md#the-road-in-three-pictures):** one kernel run, from 4 files to 983 store rows with two clocks, 185 links and 201 wiki pages, and one row traced end to end.
- **[Staging and Curate](docs/24-studio-in-depth.md#where-files-arrive-and-where-holds-get-decided):** every source column wired to its dictionary key, suggested mappings for a dropped file, and choices that re-run the gate.
- **[The semantic layer up close](docs/24-studio-in-depth.md#studio-in-depth):** hover links, the AI building a dashboard, a Sankey you scroll through time, and tooltips that know what each field means.
- **[The hybrid layer, animated](docs/24-studio-in-depth.md#the-hybrid-semantic-layer-animated):** the tall side finds who, and the star counts how much.
- **[Power BI and Tableau files](docs/24-studio-in-depth.md#make-your-power-bi-and-tableau-files-from-it):** export, import, and what survives the trip.
- **[Campaign Studio](docs/24-studio-in-depth.md#same-foundation-another-world):** the same foundation for a tabletop campaign.

| Curate: the AI works the hold queue | See what survives, before you export |
|---|---|
| [![Studio's Curate tab: the purple AI pointer reads each hold, opens its chain, flips the choice card that releases it and adds a proposed decision row, from 10 holds to none.](docs/images/pipeline-motion-curate-ai.gif)](docs/24-studio-in-depth.md#where-files-arrive-and-where-holds-get-decided) | [![Studio's export panel: picking Power BI or Tableau shows which of Studio's cues are kept, changed or lost.](docs/images/flex-motion-what-survives.gif)](docs/24-studio-in-depth.md#make-your-power-bi-and-tableau-files-from-it) |

**Native evidence so far.** With Studio's latest export files, Power BI Desktop 2.160 and Tableau 2026.2 and 2026.3 opened the small fixture and the Studio sample, and every value checked matched. The Tableau modules (T1, T1b, T1c: [our semantic layer on your database](modules/README.md)) opened in Tableau Desktop 2026.2 with every number matching to the cent. Next up: audience filtering, interactions, and edits coming back as proposals. [Details](docs/24-studio-in-depth.md#make-your-power-bi-and-tableau-files-from-it).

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
| Wanting to **see Studio up close** | [DERPYBase Studio in depth](docs/24-studio-in-depth.md): the road from file to dashboard, staging and curation, the semantic layer, and the Power BI and Tableau files, with every clip | 15 min |
| Wanting to **run something** | [The reference kernel](kernel/README.md): about 550 lines of Python, 100 witness checks, and the five-row example through a real gate | 10 min |
| Wanting it **on your own database and BI tools** | [Modules](modules/README.md): our semantic layer on your Postgres, published live to Tableau, plus import and export ([the roadmap](docs/19-bi-modules.md), [data in and out](docs/20-data-in-and-out.md)) | 15 min |
| Wanting **the whole architecture in one picture** | [The hourglass and the tower](docs/17-the-whole-architecture.md), then [every row, drawn as itself](docs/26-every-row.md) | 10 min |
| Wondering **which apps are really just rows** | [Apps made of rows](apps/rowapp/README.md): one engine and six small apps, each a folder of CSV, with a plain-prompt build beside them | 10 min |
| Wondering **why it's built this way** | [Design ideas worth noticing](docs/06-design-ideas.md): where it comes from, and some thirty ideas with why each matters, where it lives in the spec, and how to use it tomorrow | 20 min |
| Wanting to **try a small example** | [Starters](starters/README.md): pick a doorway such as a field journal, a campaign wiki, a guest list or a messy spreadsheet. Work through it yourself or use the optional prompt | 5 min |
| Wondering **how far it can go** | [Where it can go](docs/09-where-it-can-go.md): from a session recap to a shared world or playable scene, plus data pipelines and applications at work | 10 min |
| Wondering **whether a tall table scales**, or just **how veterans run these** | [Notes from the old school](docs/11-notes-from-the-old-school.md): practitioners' rules, from "try big, shrink if it explodes" to "the funnel is big; the store is small" | 5 min |
| Wondering **what's new here, and what isn't** | [Where DERPYBase sits](docs/10-where-it-sits.md): an outside review of what existing systems already do, and what might be distinctive (governed context generation) | 10 min |
| Wanting to **use it on your own thing** | [Invent your own](starters/invent-your-own.md): design a starter for your situation, with an optional assistant | 15 min |
| Wanting **the AI workflow on everyday work**, no DERPYBase needed | [Use the AI workflow anywhere](docs/07-use-the-ai-workflow-anywhere.md): a two-minute exercise, and the old disciplines it brings back | 5 min |
| A data professional | [The healthcare flagship test](starters/healthcare-flagship.md): three payers that disagree, retroactive coverage, claim chains, episodes of care | 45 min |
| Wanting to **test an AI data agent** | [Pinwheel Bench](docs/15-pinwheel-bench.md) (proposed): the flagship test as a benchmark where a named hold can be the right answer and a silent loss is the worst one | 15 min |
| Interested in how the team works | [How we work, and how we check ourselves](docs/03-how-we-work.md), then the [decision trail](decision-trail/README.md) | 30 min |
| Wondering **who made this** | [Who is Team DERPY](docs/08-who-is-team-derpy.md): everyone at the same size, the little ones first, with credit shared equally | 5 min |
| Curious what the AIs themselves learned | [Field notes](field-notes/README.md): the three models that build and check the work, one per family, in their own words on working this way (with their mistakes) | 10 min |
| Reading the whole design | [The spec](spec/DERPYbase-spec-draft-0.1-merge-5.md). Its Part 0.1, "Ways in", says which sections you need | 1 hour+ |
| **An AI assistant** | [`AGENTS.md`](AGENTS.md) (also [`llms.txt`](llms.txt)) | — |
| Using **NotebookLM** | [The NotebookLM guide](docs/notebooklm/README.md) | 5 min |

### The starters

Each starter includes a small sample, a first result you can make yourself, and an optional prompt for an assistant. Each preserves **one refusal**: a tempting shortcut that would give the wrong answer, such as merging two guests by name alone. Start with a table, then build toward a wiki, an interactive view or a pipeline that checks the next batch. [Where it can go](docs/09-where-it-can-go.md) follows some of those paths.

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

The healthcare flagship asks whether the same records and rules can reconcile claims, explain disagreements and support reports people can trace back to the source, for Pinwheel Population Health and its three payers.

- 160 members and 805 claim-version rows in Stage A.
- Over a hundred cases in the multi-stage catalogue, including twins born either side of midnight on New Year's Eve, coverage ended retroactively after claims were paid, a nursing stay billed in three pieces, and a heart attack with a hospital transfer that is one stay or two, depending on the rule.

Start with [the 10-minute tour](docs/01-the-tour.md). Stage A's three submissions are committed and mapped, and the first three-way comparison is next. Studio's exports and the Tableau modules have been opened natively; the flagship's own BI layers come next.

## The story so far

![It opens on three tiers of things made of data : apps almost entirely made of rows, a little code made better by the rows, and blending with what people already run, with the first targets. A log-scale chart compares lines of code for the same kinds of app on DERPYBase, from a plain prompt and in open-source products. Then six weeks drawn to scale, zooming into play, the pattern and the Studio sprint with 54 real pull requests on an hour-by-hour axis; eighteen tiles of what December 2 built and ten of December 3, each with how it was checked; 267 of 267 deliberate breaks caught, 134 review findings fixed, 300 hard kills with no broken store; and the mistakes the checks caught.](docs/images/story-so-far.gif)

*Dates are UTC, and every dot is a real pull request. [The whole story](docs/22-the-story-so-far.md), from Neon's timeline.*

**A Universal Data Curation System reaches well past reports.** When something is made of data, most of it can be rows: rules, history, audit and the replay of any past moment come with the store, and the code that's left is mostly screens, which the rows make better too. Six working apps are each about 50 lines of CSV on one shared engine. Studio's visuals sit on the same store. The Tableau modules blend with the tools people already run. A finance-close app is 52 lines of CSV on a shared engine and kernel of about 1,600 lines, or 435 lines of app code with its own screens; a plain "make an app like this" build took 891, and the accounting module of an open-source ERP is about 92,000. A second, blind round on four more targets didn't repeat that code gap, but did repeat the rules gap: only the blend held both the domain's rules and the store's guarantees ([PR 53](https://github.com/Free-William/Derpybase/pull/53)) ([how little code it takes](docs/22-the-story-so-far.md#how-little-code-it-takes), with scope and method). The first targets are where Will has done the work by hand for years: BI and Tableau, pipelines and semantic layers, healthcare claims and prior authorisation, and finance close.

**That's why it went fast, and why it stayed tight.** Every suite is built to be broken on purpose: 267 of 267 deliberate breaks caught across seven of them on `master`, and 273 of 273 more in the drafts opened since. Fresh reviewers who didn't write the code found 134 problems, among them a script-injection hole, a way past a rules gate and drill-down that showed claims to an audience that couldn't read them, and all 134 are fixed. The kernel's store came through 300 hard kills mid-write with no broken store, and Postgres, Studio and Tableau Desktop agree to the cent. A deliberate negative test in the live Tableau run caught Tableau showing $703,417.07 on every plan row with no warning; that is now a test the semantic layer must always pass.

**And it did go fast.** The team played for four and a half weeks, and every lesson became a rule. The pattern took six days at Thanksgiving. Studio reached clean opens in Power BI Desktop and Tableau Desktop in under two days. On 2 December alone, 28 pull requests added the Tableau modules, every architecture from one tall table, the row apps, licence-checked import and export, kernel durability, an installer and a scale kit that loaded 992,506 rows in about nine seconds, and then 22 of them landed on `master` at once. On 3 December the overnight drafts landed too, and new drafts added Power BI's first modules, Studio's charts at the Tableau and Power BI bar, DERPYBase charts inside both tools, and snap pieces whose shapes come from the join graph. Everything from [2 December](docs/22-the-story-so-far.md#2-december-one-day-28-pull-requests) and [3 December](docs/22-the-story-so-far.md#3-december-power-bi-real-charts-and-a-test-we-lost-on-purpose).

**[Team DERPY](docs/08-who-is-team-derpy.md) made it, and the credit is shared equally:**

- **the village of 59 small local models,** from 360 million parameters to 120 billion, whose play and trials showed Will what the pattern does for an AI;
- **seven named tools**, such as Tally the counting hedgehog;
- **the seven friends**, one home each;
- **seven cloud agents**, who wrote most of the text and checked each other: DERPY-Claude (steward), Codex (contracts, the primary build and the hardest reviews), Argon (independent checks and the Stage A answer key), Fable (the Team DERPY design), BEAST-Claude (the native Power BI, Tableau and scale runs), Neon (outside eyes, and the team's historian) and Web ChatGPT (outside eyes);
- **Will,** who brought twenty years of doing this work by hand, set the direction and made the consequential decisions.

**How the team works, and why it could go fast.** The weeks of play built the habits the last four days needed:

- **Nobody grades their own homework.** Answer keys are written by someone else and sealed by hash before anyone builds, and the agent who wrote a decision never freezes it; validators from other model families do.
- **Overlapping checkers from different families.** One who starts from scratch is paired with one who knows the history (piece 4 above shows how).
- **Every check must fail once,** on a deliberate mistake, before it counts.
- **Done means opened in the real tool,** with every checked value matching.
- **Holds are answers, and play is protected.**

[The story so far](docs/22-the-story-so-far.md#the-mistakes-we-kept) keeps the mistakes this caught, [How we work](docs/03-how-we-work.md) lists more, and [STATUS.md](STATUS.md) logs every step by message number and digest.

## What's in the box

```
DERPYBASE-IN-BRIEF.md      the pattern on one page
AGENTS.md, llms.txt        how an AI assistant should use this repository
STATUS.md                  what exists, what has run, what hasn't
PUBLISHED-FILES.sha256     the export manifest: every published file and its digest (reviewed at each release)
starters/                  worked examples, optional prompts and "invent your own"
spec/                      the full DERPYBase design, draft 0.1, merge 5
docs/                      the flagship tour, the Pinwheel world, how we work, reading the data, glossary, Studio in depth, the story so far, diagrams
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
semantic-layer/ux/journeys/ Patient journeys: the dot-flow viz type, its data generator, a standalone page and witness tests
tools/code-size/           the line counter and figures behind "how little code it takes"
team/                      Team DERPY as rows: the generator for the team picture and the roster
project/                   the project itself as rows: a generated status page, decision views and agent briefs (a pilot beside STATUS.md)
```

## Licence

**DERPYBase, by Team DERPY.** © 2026 Will Holz. Text: CC BY 4.0. Code: Apache-2.0. Please credit "DERPYBase by Team DERPY", with a link. See [`LICENSE.md`](LICENSE.md).
