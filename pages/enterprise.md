<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | [Core](core.md) | [Brain Carnival](brain-carnival.md) | [Derpish](derpish.md) | [Studio](studio.md) | **Enterprise** | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# DERPYBase Enterprise (But still free!)

*Enterprise-class tools, built to share rather than to sell: open source, with no account and no licence fee.*

**The other parts, working together on a business's whole pipeline.** The core keeps the facts and their meaning, the Brain Carnival keeps the AI work disciplined, Derpish lets people and agents say what they mean exactly, and Studio is where people build. Enterprise runs them end to end: from process documents and requirements, through intake, the store and one complete semantic layer, to dashboards, apps made of rows, and the accounts and rights a business needs to let many people in. It works beside Tableau, Power BI, dbt and the documents a team already has.

**Every claim on this page is a row.** The [proof ledger](#the-proof-ledger) below lists each one with its result, what it had to match, the machine it ran on, the evidence and the latest ruling, including the ones a second agent's audit put on hold or withdrew. Everything runs on invented data: robot members, invented payers, invented people.

## The pipeline, stage by stage

**Each stage gives people a place to try an idea, a way to fail safely and a test against reality.** The aim isn't a new way for people to run projects. It's tasks that adapt, so the work people don't like can be handed to a tool or an agent one step at a time, and prototypes that are hardened against reality before anyone trusts them.

<!-- stages:start -->
<!-- Drawn from modules/enterprise/rows by modules/enterprise/build.py. Change the rows and rerun. -->
| Stage | What happens | Parts | Try a what-if | Fail safely | Tested against reality |
|---|---|---|---|---|---|
| **Process documents** | Requirements, SQL, mockups and process docs become rows with their origin | [Report Workshop](../starters/report-workshop.md), [Dossier builder](../modules/dossier/README.md) | Partial: draft rows and see what they'd make | Yes: everything starts proposed | Yes: E17, the Gearwell close on the full 400-member build |
| **Intake and curation** | Rows come through the gate; held rows carry a reason | [The reference kernel](../kernel/README.md), [Data in and out](../docs/20-data-in-and-out.md), [Beside your dbt project](../modules/dbt-side/README.md) | Partial: stage rows and see what would be held | Yes: held rows wait for a person | Yes: algorithm busters in every synthetic set |
| **Store** | Every fact kept with two clocks; nothing overwritten except a lawful erase | [The reference kernel](../kernel/README.md) | Yes: ask any question as of any day | Yes: corrections sit beside originals | Yes: DuckDB is the reference in every bench (E01) |
| **Semantic layer** | One complete layer: star, marts and key-set filters together, explorable to origin | [Semantic layer engine](../docs/12-the-semantic-layer.md), [The complete semantic layer](../spec/complete-layer/README.md), [The semantic layer savant](../modules/savant/README.md) | Partial: swap a measure and redraw | Yes: surfaces rebuild from rows | Partial: checked against DuckDB (E03) |
| **Dashboards** | Studio and the BI tools on the same rows | [Power BI and Tableau round trip](../docs/14-studio-bi-roundtrip.md), [Your layer in, a better one out](../modules/bi-your-layer/README.md), [Our charts inside Tableau and Power BI](../modules/bi-plugin/README.md), [The engine room](../semantic-layer/ux/engines/README.md) | Yes: filter drill and as-of within budgets | Yes: runs on a copy in the browser | Yes: head-to-head with Tableau and Power BI (E04-E09) |
| **Apps made of rows** | Trackers, CRMs and service desks as folders of CSV on one engine | [Six apps made of rows](../apps/rowapp/packs/) | Partial: change a rule row and replay | Yes: rows are tried and dropped | Yes: E17, the Gearwell close on the full 400-member build |
| **Accounts and rights** | Who can sign in, what each person sees, and people's rights over their own data | [Rights](../modules/rights/README.md), [Accounts and people's rights](../modules/accounts/README.md) | Yes: what if this person joined that group (E16) | Yes: fails closed; four eyes on every change | Yes: 0 leaks at 1M users (E10); 37 of 37 mutants caught |
| **Adaptable tasks** | Each task's steps say who can do them; one row hands a step from a person to a tool | [Accounts and people's rights](../modules/accounts/README.md), [Tasks](../modules/tasks/README.md) | Yes: hand a step over and rerun | Yes: a person step waits as a row | Yes: a handoff must give the same answer (E15) |
<!-- stages:end -->

## Many people, with different rights

**One million users, with roles, nested groups, row filters and column masks, and no leaks.** The [rights](../modules/rights/README.md) module keeps every grant as a row, and the at-scale bench asked it who can do what, which rows and columns each person sees, and who can see a given row, 39,600 times on one machine and 3,300 on another, with no wrong answers. The run found one real bug, a membership still waiting for approval that granted access, and it was fixed and the whole module made to fail closed.

**[Accounts](../modules/accounts/README.md) add the parts a business needs around that.**

- **Sign-in through the identity provider you already run.** We never hold a password. An approved sign-in method on an approved, active account signs a person in; suspended, closed, unknown, half-approved and doubled identities are refused, and every attempt writes a receipt.
- **Role admin with four eyes.** Adding someone to a group, or ending their membership on a given day, is proposed by one person and approved by another who holds the right to do it. Accounts move only along the moves in a lifecycle table.
- **What if.** Before anyone proposes a change, an auditor can ask what a person would gain and lose if they joined or left a group: which rows, columns and capabilities change. Nothing is written and no values are shown, and the answer matches what doing it for real would give.
- **Who changed which right.** Every version of every rights and accounts row, who proposed it, who approved it, what it replaced, and every sign-in attempt.
- **People's rights over their own data.** A person (or someone acting for them) can ask to see, export, correct or forget what's held about them. See and export find every record linked to them, mask other people's names in it and list who could see each record. A correction waits beside the original until someone else approves it. Forget erases the values in every version once a second person approves, keeps what a retention row says the law requires (and says which law), and lists the outside copies to chase.

**Adaptable tasks start here.** Each kind of request is a list of step rows, and each step says who can do it: a person, a tool, an agent. One row hands a step from a person to a tool, or back, and the runner refuses a handoff the step doesn't allow. A person's step waits as a row until they decide.

## Scale, and the head-to-head

**Plain DuckDB on one desk machine already answers a billion claim headers exactly,** and our own engines win by ten to a thousand times where work is built once and reused, such as an answer kept warm through a 1% append. Studio's rolled-up tables kept a dashboard snappy to a billion claims. Against Tableau and Power BI on the same invented claims, each of them had a move become unusable at 3.7 and 18.5 million claims while Studio stayed in budget; the ledger keeps the audit's rulings beside each of those numbers.

## Tableau and Power BI

**Tableau and Power BI compatibility lives here, not in the core.** The round trip, the plugins, "import your layer" and the BI-flavoured semantic layer upgrades are Enterprise modules, so the core stays small and someone who never touches BI never carries them. The floor is never less than those tools do and never more clicks to reach it. Studio's exports, the Tableau modules and the round trip open in the real desktop tools on invented data with every checked value matching; no outside team has run them on its own warehouse yet.

**Start from the layer your team already has.** The page walks through a sample team's Tableau data source and Power BI model (Heronwood); to bring your own file today, use [bi-improve](../modules/bi-improve/README.md) for a `.tds` or [pbi-improve](../modules/pbi-improve/README.md) for a Power BI model. It opens on the layer as Tableau shows it, numbered captions, flat folders and database names, and one press makes it ours: every field keeps its Tableau name and gains a readable caption, a description, a folder, the table and column it comes from, its values and a chart of them, beside a graph of the model. Health meters and the data pane before and after show what changed. Take the captions, meanings and folders it proposes, or write your own, lay out a dashboard, and save native files back. Every field, table and measure name is kept.

<a href="../docs/gallery/bi-tools.md#your-tableau-or-power-bi-layer-in-a-better-one-and-a-dashboard-out"><img align="right" width="176" height="110" src="../docs/gallery/thumbs/your-layer-dashboard-out.gif" alt="A team's own Tableau data source is shown as Tableau's data pane, then one press turns it into our semantic layer: each name flies across and every field gains a caption, a description, where it comes from, its values and a chart, beside a graph of the model. Then a field is renamed, three sheets are laid out and a workbook is saved."></a>

*[Your layer in, a better one and a dashboard out](../modules/bi-your-layer/README.md). Tableau Desktop and Power BI Desktop both open the saved files as shipped.*

<br clear="right">

## Healthcare: Gearwell and the flagship

**Gearwell and Enterprise are the healthcare flagship, rebuilt on what the first one taught us.** [Gearwell](../data/examples/gearwell/README.md) is an invented Medicaid plan for about 5,000 robot members a month: sixty monthly drops of 24 feeds, each with the problems real feeds have, and a ledger of every planted buster. It drives the scale bench, the whole-pipeline close (E17 in the ledger) and the reality checks.

**The first flagship, and why it was retired.** [The healthcare flagship](../starters/healthcare-flagship.md) is an invented payer world (Pinwheel's claims, eligibility and three payers) built to run the whole chain at once. Its Stage A decisions and inputs were frozen on 30 November, and an answer key (Argon's) and a primary build (Codex's) were hash-committed and sealed. The planned three-way comparison of key, build and our store was retired unrun on 18 December, when Will asked to drop it: it wasn't holding anything up, and outside readers kept stopping on it ([PR 529](https://github.com/Free-William/Derpybase/pull/529)). So there is no flagship result, and the key and the build stay sealed and unpublished. By then the work it was meant to test had moved to Gearwell, asked for on 17 December as a source complicated enough to walk the whole process step by step. What changed: one frozen Stage A snapshot became five years of monthly drops whose last six change the past; 42 hand-planted case types on one cast became 54 buster kinds, plus cases that other model families planted without seeing the rules; the single comparison at the end became witnesses checked on every run; and the chain now runs past dashboards into apps made of rows, accounts and people's rights. Its one hard rule is the flagship's: every planted case ends up handled, held with a reason, or failed at a named step, and none silently vanishes. [Pinwheel Bench](../docs/15-pinwheel-bench.md) offers the first world as a benchmark for AI data agents, and [patient journeys](../docs/27-patient-journeys.md) draws one invented week of it.

### What tests the flagship's aims now

<!-- succession:start -->
<!-- Drawn from modules/enterprise/rows by modules/enterprise/build.py. Change the rows and rerun. -->
The retired flagship's Stage A holds 64 planted occurrences of 42 case types on 36 members (counted from [its rows](../data/stage-a/planted/planted_cases.csv)). What now tests each thing it was built to test, with the result and what is still open:

| | The flagship was built to test | Now tested by | Result | Still open | Evidence |
|---|---|---|---|---|---|
| S1 | Every planted case ends handled, held with a reason, or failed at a named step; none silently vanishes | Gearwell's 54 planted buster kinds (B01-B54) run through the gate and conform on all 60 monthly drops; held rows keep a code and a reason | 25 kinds handled, held or noted, each named in the pipeline README; held rows are counted by code and reason in every run's holds.csv | Not yet handled: B01 lag tail, B08 planned readmissions, B18 code windows, B27/B39 overlaps, B28 new CCN, B31 name twins, B37/B38/B44 unused feeds. Codex notes the close's planted-ledger entries are audit holds, not independent detection of every buster | [README.md](../data/examples/gearwell/pipeline/README.md) |
| S2 | Cases planted by people who never saw the rules are still caught | The reality checks' blind round: Codex on BEAST, Codex on DERPY and Antigravity on DERPY planted cases without seeing the rules or the flags | The rules as they stood caught 6 of 24. After the synthesis, all 35 planted cases are caught on the 400-robot sample, the control is not flagged, and all 45 flags sit on planted cases | The synthesis was written after the blind cases were seen; a second blind round against the new rules hasn't run | [README.md](../data/examples/gearwell/pipeline/reality/README.md) |
| S3 | A build is compared with an answer key it didn't write | Eight witnesses (W01-W08) compare every full Gearwell run with Gearwell's answer key: member months, paid, stays, SNF stays, ED visits, 30-day returns, risk score, members | 7 of 8 inside tolerance on all five full 60-drop runs (BEAST and a cloud box, each with and without the store, and DERPY), and every run gives the same numbers. Paid is 2.6% short against a 2% tolerance, because the lag tail isn't estimated yet | The answer key comes from the same generator as the files, so it isn't sealed the way the flagship's key was | [summary.csv](../data/examples/gearwell/pipeline/runs/summary.csv) |
| S4 | Two builds by different model families are compared before anyone trusts one | The Gearwell monthly close was built twice, blind: Codex on BEAST (PR 1038) and Antigravity on DERPY (PR 1031). The synthesis ran on the full 400-member build and was checked by the other family | 59 of 59 months pass sample validation; three test months close with 0 tickets; all 15 rate-cell PMPM rows match Antigravity's own results | Run by one family and checked by another, not a sealed three-way comparison | [PR 1027](https://github.com/Free-William/Derpybase/pull/1027), E17 |
| S5 | Retroactive changes keep what we believed before, so any day can be asked again | Gearwell's last six drops each change the past (late deaths, retro terms that recoup capitation and the risk updates); the admit stage learns each drop at its date through the kernel gate | Row counts, holds and witnesses match exactly on BEAST, DERPY and a cloud box; a January 2026 replay from the December snapshot gave identical facts, receipts, holds and store hashes on two disks | No Gearwell witness yet asks for an earlier day's answer back; as-of reads are witnessed only in the kernel's small tests (kernel/test_derpybase_mini.py) | [io-trial-derpy.csv](../data/examples/gearwell/pipeline/runs/io-trial-derpy.csv) |
| S6 | The numbers agree across our store and the BI tools people already use | The head-to-head with Tableau and Power BI on the same invented claims | Tableau's and Power BI's answers matched DuckDB on the values checked, but that claim is softened: one number per move, loose tolerance | Tightened checks (PR 1005) and the Power BI reruns are still owed; the flagship's own Power BI and Tableau layers were never built | [PR 989](https://github.com/Free-William/Derpybase/pull/989), E04, E08 |
<!-- succession:end -->

## Reading a disagreement between builds

**When two builds, or a build and an answer key, disagree, the report is a list of disagreements, not a scorecard.** There's no overall pass rate. Each difference is followed down to the first intermediate value where the two part, with the input rows and the rule involved, and then put in one of six classes:

| Class | Meaning | What happens |
|---|---|---|
| Mapping | The difference is in a translation into the shared comparison form | Fix the mapping and keep both versions; it isn't a data disagreement |
| Implementation | A build doesn't do what the frozen rules say | That build publishes a revised run with its own digest; the first stays visible |
| Key | The answer key doesn't follow the frozen rules | The key gets a revision with a new digest; the committed key stays visible |
| Reading | The rules support more than one reading, and the builds chose differently | Recorded as an ambiguity and reported under each reading, not re-scored; a clarification goes into a later, separately marked revision |
| Fixture | The input data contradicts its own declared contract | Recorded as a fixture defect and fixed only in a new input revision, never in place |
| Open | Nobody can yet say which of the above | Held, with a reason. A hold is never a pass |

**Majority isn't truth.** Two builds agreeing against a third settles nothing. The frozen rules decide, and where they can't, the difference is a reading. A case that silently vanishes from any build is a failure, whatever the numbers say. [Pinwheel Bench](../docs/15-pinwheel-bench.md) uses the same triage for key challenges.

## Security, pipelines and documents

**Row-level and object-level security as rows.** [Rights](../modules/rights/README.md) holds who may see which rows, fields and capabilities, and exports them to the BI tools' own security models; [accounts](../modules/accounts/README.md) decides who signs in at all.

**Beside dbt, not instead of it.** [dbt-side](../modules/dbt-side/README.md) reads a dbt project as rows, so its models and tests sit under the same gate as everything else.

**Blend with what you already run.** Data comes in from the formats and tools people use (Parquet, Excel, dlt, Singer, Postgres) and goes out again, each copy read back and checked. Semantic layers travel through the open Ossie standard. Requirements, SQL, mockups and documents become rows with their origin attached.

**Wrap, don't rebuild.** Each connector carries code only at its boundary with the outside thing, and the licence rule decides what is downloaded.

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [Power BI and Tableau round trip](../docs/14-studio-bi-roundtrip.md) | Studio's layer out to both desktop tools and back, every checked value matching | [Studio](studio.md) |
| [Your layer in, a better one out](../modules/bi-your-layer/README.md) | Import a Tableau or Power BI layer, enrich it, build a dashboard, save it back |  |
| [Bring your layer and leave three ways](../modules/bi-three-ways/README.md) | Your Tableau layer in, out as native sheets, our layer, or our visuals |  |
| [Tableau on your database](../modules/bi-blend/README.md) | A tidy Tableau data pane on the database you already run |  |
| [Improve a Tableau data source](../modules/bi-improve/README.md) | Fix up a Tableau data source you already have |  |
| [Tableau lint](../modules/bi-lint/) | Checks a Tableau layer against the rows |  |
| [Tableau publish](../modules/bi-publish/) | Publishes a checked layer to Tableau |  |
| [Power BI on your database](../modules/pbi-blend/README.md) | Power BI metadata on your database |  |
| [Improve a Power BI model](../modules/pbi-improve/README.md) | Your Power BI semantic model, improved |  |
| [Our charts inside Tableau and Power BI](../modules/bi-plugin/README.md) | A Tableau viz extension and a Power BI custom visual, so the host keeps its data and security |  |
| [Rights](../modules/rights/README.md) | Who may see which rows and columns, enforced by one evaluator and carried out to Tableau and Power BI |  |
| [Beside your dbt project](../modules/dbt-side/README.md) | Reads a dbt project as rows, writes back documented assumptions and checks, and proves every check in real dbt |  |
| [Data in and out](../docs/20-data-in-and-out.md) | Parquet, Excel, dlt, Singer and Postgres in and out, each copy read back and checked |  |
| [Apache Ossie](../modules/ossie/README.md) | Our semantic layer in the open interchange standard (was OSI), and Ossie models in as rows |  |
| [Dossier builder](../modules/dossier/README.md) | Documents and history turned into a checked dossier of rows |  |
| [Report Workshop](../starters/report-workshop.md) | Requirements, SQL and mockups to a semantic layer and dashboards |  |
| [The semantic layer savant](../modules/savant/README.md) | A small model stored as rows that works beside the rules: it fills the gaps they leave in a warehouse's semantic layer and proposes rows for a person or a rule to approve | [Core](core.md) |
| [Semantic layer engine](../docs/12-the-semantic-layer.md) | Planner, relationships, transposing and result states: every architecture joined by keys, no cubes | [Core](core.md), [Studio](studio.md) |
| [Healthcare flagship test](../starters/healthcare-flagship.md) | Pinwheel's claims and three payers, Stage A frozen with 64 planted occurrences of 42 case types on 36 members; retired 18 December, succeeded by Gearwell and Enterprise |  |
| [Pinwheel Bench](../docs/15-pinwheel-bench.md) | The flagship as a benchmark for AI data agents |  |
| [Patient journeys](../docs/27-patient-journeys.md) | The dot-flow viz type: journeys on an abstract care map | [Studio](studio.md) |
| [The engine room](../semantic-layer/ux/engines/README.md) | Studio and the BI plugins detect WebAssembly and the GPU, default to the best engine, check it against the original and fall back with a reason | [Studio](studio.md) |
| [Accounts and people's rights](../modules/accounts/README.md) | Sign-in through your identity provider, role admin, a rights audit, what-if, and see, export, correct and forget requests as step rows |  |
| [The Enterprise proof ledger](../modules/enterprise/README.md) | Every Enterprise claim as a row with its result, reference, machine, evidence and ruling |  |
| [The complete semantic layer](../spec/complete-layer/README.md) | A star, data marts and key-set filters in one layer, with no fan or chasm traps and the whole middle explorable | [Core](core.md) |
| [Gearwell robot health plan](../data/examples/gearwell/README.md) | An invented Medicaid plan's sixty monthly drops of 24 feeds, with planted busters and an answer key |  |
<!-- parts:end -->

## The proof ledger

<!-- ledger:start -->
<!-- Drawn from modules/enterprise/rows by modules/enterprise/build.py. Change the rows and rerun. -->
| | Claim | Result | Checked against | Ruling | Evidence |
|---|---|---|---|---|---|
| E01 | Plain DuckDB answers a billion stored Medicaid claim headers exactly | 1B headers; hardest void-chain join 78 s, 44 GB peak | DuckDB's own answer on both machines (result hashes match) (DERPY and BEAST) | **Stands** | [PR 927](https://github.com/Free-William/Derpybase/pull/927) |
| E02 | Every dashboard move stays inside its budget on live DuckDB up to 37 million claims | 8 of 8 moves inside budget at 37M (BEAST: 18M live) | Snappy budgets per move (50 ms to 2 s) (DERPY and BEAST) | **Stands** | [PR 927](https://github.com/Free-William/Derpybase/pull/927) |
| E03 | Studio's rolled-up tables keep a dashboard snappy to a billion claims | Open 51 ms, filter 16 ms, measure swap 49 ms at 1B; the as-of slider is about 2 s at 1B (budget 50 ms) | Snappy budgets; answers checked against DuckDB (DERPY (Radeon)) | **Stands** | [PR 927](https://github.com/Free-William/Derpybase/pull/927) |
| E04 | Tableau's as-of slider becomes unusable at 3.7M and 18.5M claims while Studio stays in budget | Tableau 526 / 541 ms; Studio 33 / 50 ms (budget 50 ms) | Median of 5 scripted runs (BEAST) | **Stands** | [PR 989](https://github.com/Free-William/Derpybase/pull/989) |
| E05 | Power BI's as-of slider is usable | 314 ms median | Median of 5 scripted runs (BEAST) | **Withdrawn**: The loop dropped slow steps; some took 723 to 965 ms at 18.5M | [PR 989](https://github.com/Free-William/Derpybase/pull/989) |
| E06 | Power BI's late-file refresh is unusable | 46 / 256 s | Same late file in each tool (BEAST) | **On hold**: Not like for like: Power BI reloaded all ten tables while Studio and Tableau appended | [PR 989](https://github.com/Free-William/Derpybase/pull/989) |
| E07 | Power BI's import runs out of memory near 18.5 million claims on a 30 GB machine | Out of memory once; finished once at 256 s, 13.6 GB peak | Two reruns with no local model loaded (BEAST) | **Stands** | [PR 979](https://github.com/Free-William/Derpybase/pull/979) |
| E08 | Every answer from Studio, Tableau and Power BI matched DuckDB | Matched on the values checked | One number per move with tolerance (BEAST) | **Softened**: Checks compared one number per move with loose tolerance, and some agreement labels were wrong | [PR 989](https://github.com/Free-William/Derpybase/pull/989) |
| E09 | Power BI's drill and measure swap times | As published in PR 989 | Median of 5 (BEAST) | **On hold**: Its day chart added zeros and one denominator was wrong | [PR 989](https://github.com/Free-William/Derpybase/pull/989) |
| E10 | Rights hold at one million users with roles, nested groups, row filters and column masks | 0 wrong answers in 39,600 checked decisions on DERPY and 3,300 on BEAST | The rights evaluator against an independent leak hunt (DERPY and BEAST) | **Stands** | [PR 927](https://github.com/Free-William/Derpybase/pull/927) |
| E11 | A membership still waiting for approval never grants access | Fixed; 37 of 37 planted mutants caught; 17 bypasses closed | Mutation tests (cloud container) | **Stands** | [PR 889](https://github.com/Free-William/Derpybase/pull/889) |
| E12 | Who can see this row, at a million users | 54 ms with bitmaps against DuckDB's 2.3 s | DuckDB's answer (DERPY) | **Stands** | [PR 927](https://github.com/Free-William/Derpybase/pull/927) |
| E13 | An answer kept warm absorbs a 1% append without rereading the table | 0.22 ms against DuckDB's 173 ms (785x) | DuckDB's answer (DERPY) | **Stands** | [PR 927](https://github.com/Free-William/Derpybase/pull/927) |
| E14 | Only an approved sign-in method on an approved, active account signs anyone in | Suspended, closed, unknown, proposed and doubled identities all refused | Known-bad tests and 21 deliberate breaks (cloud container) | **Stands** | [test_accounts.py](../modules/accounts/test_accounts.py) |
| E15 | A person's see, export, correct and forget requests run as step rows, and a step can be handed between a person and a tool with one row | All four kinds end done or waiting or failed at a named step; a handoff gives the same answer | Known-bad tests and 21 deliberate breaks (cloud container) | **Stands** | [test_accounts.py](../modules/accounts/test_accounts.py) |
| E16 | What if this person joined that group shows exactly what actually doing it would show, and writes nothing | Identical row sets; store row count unchanged | Doing the change for real in the same test (cloud container) | **Stands** | [test_accounts.py](../modules/accounts/test_accounts.py) |
| E17 | A health plan's process doc becomes step rows, a tracker app made of rows and a PMPM view, with rights | The synthesis (Codex's core plus Antigravity's rate-cell PMPM) on the full 400-member build: all 59 months pass sample validation; 2022-07, 2024-03 and 2026-11 close with 0 tickets, 170/146/146 holds and PMPM $2,849.06/$3,227.37/$3,637.50; all 15 rate-cell rows match Antigravity's own results | Gearwell's manifest and planted-buster ledger (BEAST (Codex) run, DERPY (Antigravity) cross-check) | **Stands** | [PR 1027](https://github.com/Free-William/Derpybase/pull/1027) |
| E18 | A trillion claim headers stored and queried | Streamed at flat memory (28 hours to 16 days a pass); not stored | Disk sizing from the 10 billion measure (DERPY) | **Not yet run**: Needs about 57 TB of disk | [PR 927](https://github.com/Free-William/Derpybase/pull/927) |
<!-- ledger:end -->

**Try it:** run `python modules/accounts/accounts.py` to watch sign-ins and a what-if, bring your own Tableau or Power BI layer through [your layer in, a better one out](../modules/bi-your-layer/README.md), or a report request to the [Report Workshop](../starters/report-workshop.md).
