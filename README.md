<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| **Home** | [Approach](pages/approach.md) | [Core](pages/core.md) | [Brain Carnival](pages/brain-carnival.md) | [Derpish](pages/derpish.md) | [Studio](pages/studio.md) | [Enterprise](pages/enterprise.md) | [Proof](pages/proof.md) | [Why](pages/why.md) | [How we work](pages/team.md) | [Start](pages/start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# DERPYBase

## For People and AI that make mistakes

![Derpy the tiger from KPop Demon Hunters peeks over a ledge.](docs/images/derpy-tiger.png)

## A curation-first perspective

Most information work is document-first. What people need to look up later is written wherever it's needed: a policy here, a procedure there, a spreadsheet with the real numbers, a spec, meeting notes with the decision in them, and code. Code is just one more form of documentation, the one that happened to get curated first: version control gave it authors, history and review in 1972. So code became "the truth", and everything else drifted out of step with it and with each other, rewritten for every new tool, team and audit. Many good ideas about information (decision tables, data catalogs, temporal databases, rule engines, spreadsheets that remember) worked wherever someone could afford to keep their meaning, origin and history up, and faded wherever nobody could.

Curation-first turns that around. Facts, what they mean, the rules and processes that use them, and the decisions behind them are kept true first, each with where it came from and who approved it. Every document is then a view of that record, the procedure manual, the report, the training guide and the code alike: drawn from the same curated building blocks and checked against them, so none of them can quietly disagree. What we keep in step by hand today (a schema per use, a semantic layer per tool, an SOP nobody updated, a different story for every AI prompt) becomes something generated, and AI assistants get a record that already tells them what every number and every step means.

**DERPYBase is that perspective put to work.** It isn't replacing code or documents. It curates the building blocks they're made of, so any document we need, today's runbook or Python or next decade's format, always has what it needs, and newer ideas aren't held back by older requirements. Its standards are written down as a to-do list with a measure for each: 24 standards, 19 of them partly met, plus 15 places where we still lean on host code, each with a row saying what would take it over. [How the curation-first view reads the history, the standards and how each is measured](modules/timelines/why-hard/README.md#a-second-lens-the-timeline-where-curation-won).

**Free, and free to leave.** Open source (code Apache-2.0, text CC BY 4.0), with no account and no licence fee. It's for everyone: big companies and for-profits as much as schools, nonprofits, small teams and individuals. Commercial use is welcome, and the licences ask only for credit. What you build exports to native Tableau and Power BI files, so nobody is locked in.

Somewhere in your numbers, something is wrong right now. A code nobody recognises. A definition two teams use differently. A blank that a dashboard quietly turned into a zero. A figure an AI assistant added up because nothing told it not to.

Most tools find out later, if at all. **DERPYBase finds out at the door**, because curation comes first. Every value that comes in is admitted, held with its evidence, or refused whole, and the reason is kept either way. Nothing is guessed, nothing is edited in place, and nothing is lost.

**DERPYBase goes back to what data actually is: facts, what they mean, and how they relate, each carrying where it came from and who approved it.** With today's tools that can finally be kept whole in one place, and the abstractions we built to cope with losing it are generated from it instead of maintained by hand.

That one rule, applied to facts *and* to what they mean, is enough to build a lot on: semantic layers for Tableau and Power BI, briefs for AI assistants, a BI studio, whole apps. They're all drawn from the same record, so they stop drifting apart.

<!-- footprint:start -->
<!-- Drawn from spec/footprint/rows by spec/footprint/build.py. Change the rows and rerun; don't edit this block. -->
**More than a tall table.** DERPYBase is a Universal Data Curation System. A DERPYBase is everything one curation takes in, moves, builds and sends out: its inputs, its ETL in both directions, the store at its waist, the semantic layers built over it, its outputs and drafts, and the trail that ties them together, each recorded in rows. [Every part, how far each is built, and what it stands on](spec/footprint/README.md).
<!-- footprint:end -->

**Five parts, one record.**

| Part | What it is | Where it stands |
|---|---|---|
| **[Core](pages/core.md)** | The spec, the gate and store, curation, the semantic layer engine and the viz kit: data and meaning in at the top, every view out at the bottom. | The kernel runs here with nothing to install, and its tests are re-runnable; the semantic layer runs on invented data; the spec is a 0.1 draft. |
| **[Brain Carnival](pages/brain-carnival.md)** | *(together, we are a whole smart person)* The same discipline pointed at AI work: process, memory and teamwork for one AI or many. It's the section and the thing you take home: paste it into any chat, install it on your computer, run it in a box, or check on it from your phone. | In daily use building this repository; the one-page version works in any chat, and the install runs in CI on Windows, macOS and Ubuntu. |
| **[Derpish](pages/derpish.md)** | Code that reads as plain English and runs exactly: the language small and big agents use to talk to each other, with two tiers and Dialect packs for each field, and the bridge from a person's ask to rows. | An experiment with its own checks; writes out as Python and SQL, and compiles to C, Rust, WebAssembly, ARM and GPU shaders for the programs the compiler covers. |
| **[Studio](pages/studio.md)** | Where people build: an adaptive Tableau- and Power BI-shaped workbench, every chart, and showcases that carry the core far past a dashboard. | A working prototype in the browser, on invented data. |
| **[Enterprise](pages/enterprise.md)** *(But still free!)* | Core, Brain Carnival and Studio inside the tools a business already runs: Tableau and Power BI models, security, dbt, and intake for the documents a team already has. | Exports open in Power BI Desktop and Tableau Desktop, on invented data; the healthcare comparison hasn't run. |

## Where it came from

DERPYBase started as an attempt to modernise an old-school, EAV-like architecture and automate it properly. Along the way, the same architecture turned out to work for managing how AI models do their work: kept to it, they stopped doing so many maddening things and started being useful.

The approach isn't complicated, just a little different: a more complete foundation, which makes some things that are hard today easy. Data never had to be this hard; it only asked to be handled a little more responsibly. The section below says where each piece comes from.

**Why "Derpy" and not some cool marketing word?** Because every one of us, AI or human, is mostly winging it and makes a lot of mistakes. We need help, not inflated egos and big promises.

Team Derpy's [statement on AI use](pages/brain-carnival.md#a-statement-from-team-derpy-on-ai-use) lives with the team.

## Why curation lost the first time

**Almost nothing here is new. Each idea below is a piece of the curation-first approach that was tried and dropped.** Each worked where people could afford the upkeep, and was dropped where they couldn't. Two costs changed: AI can now draft the curation a person used to type, and modern engines turn tall rows into the tables people read in seconds.

| The idea | Where it comes from | Why it stalled | What changed |
|---|---|---|---|
| The catalog lives in the same store as the data | Codd's rule 4 for relational systems (1985) | Catalogs kept table and column names; the business meaning stayed in documents and people's heads | Definitions, owners, joins and rules are rows under the same gate as the facts |
| Every fact has two clocks: when it was true, when it was learned | Temporal databases (Snodgrass and others, 1980s-90s); SQL:2011 added system-versioned tables | Costly to store and awkward to query by hand | Storage is cheap and the views are generated, so nobody writes the two-clock query twice |
| Never edit, only append and correct | Double-entry ledgers; later Anchor Modeling (2009) and Datomic (2012) | Ledgers stayed in accounting; elsewhere, updating in place was simpler | Corrections sit beside the original, and any past moment can be replayed |
| Store values tall, one fact per row | Entity-attribute-value in 1970s clinical record systems | The meaning lived in application code, and every report was a hand-written pivot | The meaning is rows too, and the planner generates the wide tables and checks them against the tall one |
| Rules as data, not code | Decision tables (1960s) and the rule engines that followed | Rule sets grew past what anyone could review | Rules are rows with an origin and an approver, and the gate holds what no rule covers |
| The machine drafts, a person decides | Mixed-initiative interfaces (Horvitz, 1999) | Drafts weren't good enough to be worth reviewing | Language models draft definitions, mappings and joins well enough that review is the cheap part |
| Check hard work with overlapping, independent checkers | Managing interns in the 1990s, and *Deinococcus radiodurans*, a bacterium that rebuilds a shattered genome from overlapping copies | People are expensive to duplicate | Model checkers are cheap: each takes an overlapping pair of steps, one fresh and one who knows the history |

What's ours is the combination, and holding the meaning to the same gate as the data. The rest is borrowed, gratefully.

**Neighbours worth comparing.** Data Vault (append-only hubs and satellites with load dates), XTDB (a bitemporal database), RDF triple stores with provenance, c-tables for carrying uncertainty through a query, and semantic layers such as dbt's MetricFlow and Cube all share pieces of this. The Antigravity (Gemini) team also points to the in-process, reproducible ergonomics of DuckDB and Dolt. We haven't written a side-by-side yet; [where DERPYBase sits](docs/10-where-it-sits.md) covers the ones we have looked at.

## Watch it say no

```bash
git clone https://github.com/Free-William/Derpybase && cd Derpybase
python3 kernel/demo_two_meanings.py
```

Plain Python and its standard library, nothing to install. Two teams define "active customer" differently. Both get 3, from different customers. Both definitions stay visible, and a later attempt to quietly change one of them is **refused, with the store untouched**. These are the rows it works with, on an invented customer sample:

| Kind | About | Term | Value or rule | Origin and gate outcome |
|---|---|---|---|---|
| Fact | Cobalt Studio | `last_order` | 2026-05-20 | from the CRM, observed: **admitted** |
| Fact | Cobalt Studio | `contract_end` | *(blank)* | from the CRM, observed: **admitted**, meaning "no recorded contract" |
| Definition | `active_customer_sales` | meaning | placed an order from 1 April to the report date | owner Sales: **admitted**, counts **3** (Aster, **Cobalt**, Elm) |
| Definition | `active_customer_support` | meaning | has a contract that hasn't ended by the report date | owner Support: **admitted**, counts **3** (Aster, **Birch**, Elm) |
| Change of meaning | `active_customer_sales` | meaning | has a contract that hasn't ended by the report date | from a dashboard, same key with a new meaning: **refused whole, store untouched** |

*Same total, different customers. Cobalt's blank keeps its declared meaning instead of becoming a fake zero, both definitions stay visible side by side, and a new meaning has to take a new name.*

Then try to break it on purpose:

```bash
cd kernel
python3 test_derpybase_mini.py   # 42 tests, 261 checks, a few seconds
python3 mutations.py             # breaks the kernel 66 ways on purpose and checks each is caught (several minutes)
python3 durability.py            # kills writers mid-write (60 by default); the store comes back whole every time
```

A check that can't fail is decoration, so the kernel's suite is run against 99 deliberately broken versions of the code and of the rows it reads, and it catches every one.

## Look under the hood

The README can only describe. The parts most worth checking are in the code, and they're built to be argued with:

- **Every generated table has to prove itself before it may answer.** The semantic layer turns the tall rows into stars, a snowflake, one big table, rollups, a member-month time series, a graph and documents. Each one is run against the tall table on the same questions (its witness) and may serve only once its answers match. The planner then picks the cheapest one still eligible and says why it passed over each of the others: built before the cutoff you asked about, missing the rows you need, or the wrong shape. `cd kernel && python3 semantic_demo.py` prints those receipts. Force any surface with `force_surface` and compare it with the tall table yourself.
- **It's a complete semantic layer.** A star, a data mart and a key-set filter work on the same question at once, the answer matches the tall table, and the layer can explain everything inside it, down to the delivery row behind any value. Any layer that can't do all three, or can't explain itself, is an incomplete one. Key sets are semi-joins and each measure is answered at its own grain, so fan traps and chasm traps don't inflate anything: in the tests the usual joins give 301 member months where the answer is 35, and $6.0 million of claims where the answer is $305,740.87. The audit trail is everything in the middle, so the layer can be explored all the way down. [The bar, the architectures and the gaps](spec/complete-layer/README.md) are rows with a test each.
- **One program, many languages, checked against one reference.** Derpish rows generate C, Rust, DuckDB SQL and WebGPU shaders. The C also compiles to WebAssembly and ARM. Across three programs, each CPU target matched the interpreter on all 60,000 rows. On the Radeon GPU, each of three layouts matched all 20,000 rows per program. Larger runs timed repeated inputs up to 16 million rows, with only a spot check at scale. The reach across the shipped packs is narrower and not yet safe: 68 of 252 programs compile, 45 crash the compiler instead of being refused, and a 24 December audit found 13 of the 68 giving wrong answers on every compiled target from one field-name bug, plus a few smaller answer-flipping bugs. Fixes are in progress. Run `python3 modules/derpish/findings/metal/test_metal.py` (167 checks on a 1,000-2,000-row sample per target; it needs clang, an ARM cross-compiler and qemu, as in its [workflow](.github/workflows/derpish-metal.yml)), or read [the rungs, the audit and the gaps](EVIDENCE.md#any-language-one-answer).
- **Meaning is held to the same gate as data.** "Month" matching three date fields is held as ambiguous rather than guessed, and a pairing that would double-count is refused with the reason. The same demo shows both.
- **Wide sources don't have to come in whole.** Many sources arrive with far more columns than anyone wants or understands. Each column has a level, and the levels are rows: every column of a delivery is at least readable as a view over it, approved columns are loaded through the gate, and a field row puts one in the semantic layer. Which fields go on to the next step is a setting in the metadata. That gives more ways to handle a big feed, not fewer: take only what a step needs, take everything, or anything between, and the usual tools still work on what comes out. When someone says "I need that", one `promote` call approves the column, admits it from the delivery already recorded with no reload, and can add its field row. [modules/data-io](modules/data-io/README.md#keep-the-columns-you-need-promote-the-rest-later) shows how.
- **The kernel's known limits are written down before you find them.** [kernel/README.md](kernel/README.md) lists what the gate doesn't cover yet. Today a definition's stated meaning can't be rewritten in place, but its other settings (such as which date it counts from) can still change under the same name. That's next.

## The same idea, pointed at AI work

**Models were never the bottleneck. Process is.** An assistant's sources, rules, lessons and decisions are rows too, saved beside the evidence they came from. It numbers its steps, stops at a named step when a check fails, and says what it checked, guessed or left open. A fresh assistant reads the saved rows and picks up where the last one stopped. Everything here was built this way, by models anyone can use today. When a step has more than one plausible road, the assistant tries the promising ones a level or two deep and keeps the rest as rows ([decision forks](modules/forks/README.md)), so a later step, or a person, can pick one up again. [The Brain Carnival](pages/brain-carnival.md) brings the same habits to any chat with no software at all, and installs on your own computer when you want more.

## Who checks the AI's work

Other AI, from other model families, and then the running product. Three families (Claude, OpenAI's Codex and ChatGPT, and Google's Gemini through Antigravity) build and review each other's work through a shared folder. Of 607 merged pull requests, 208 came from the Codex and Antigravity side. A review that says "changes requested" while every test passes is routine. When a reader from one family claims a bug, a reader from a different family has to reproduce it before anyone fixes it ([rule P37](modules/process-log/PROCESS.md)). In the first hostile round, 26 claims from three families were each reproduced by another family, and none of those assessed failed to reproduce. [EVIDENCE.md](EVIDENCE.md) has the ledgers, worked review examples copied from the team's records, the habits that keep the team from getting optimistic, and what the evidence doesn't show. A person then tests the product itself, the way its users will.

## What isn't proven yet

Where a plain single-file app beat the rows (it was the richer app to click through), [that result stays beside the others](apps/rowapp/README.md#against-the-plain-prompt-baseline-work-tracking).

**Billions of rows queried; billions admitted through the gate, not yet.** At scale the data sits in a columnar engine (DuckDB today), and every fast surface is generated and checked before it may answer. On one desktop, Studio's dashboards held from 3.7 million to 928 million synthetic claims, on the full NYC 311 public dataset (46 million requests) and on a synthetic 1 billion-claim Medicaid set (the claims are wide DuckDB rows; the curated tall table beside them reaches 22 to 79 million rows). Every answer matched a plain SQL query over the raw claims to the cent, and Studio's core dashboard moves stayed at 15-51 ms throughout. The live as-of slider breaks first, from 371 million claims, and Tableau's aggregated extracts beat Studio engine to engine ([the ladder, the failures and why it holds](EVIDENCE.md#scale-what-was-measured-and-why-it-holds)). What hasn't been run: the reference kernel's Python gate admitting hundreds of millions of rows (its own run is 992,506 rows in about nine seconds), many teams editing at once, and a production warehouse.

**Won't curating rows make too much review work?** The steward hours on a messy live domain aren't measured yet: that needs a real team on a real domain. Three things bound the cost by design. A definition or join is approved once instead of kept in step across SQL, Tableau, Power BI, docs and AI prompts. Rules clear routine intake and people see exceptions: in one run of the frozen healthcare-claims sample, 10 of 22,388 rows (about 0.04%) were held for a person. And a small model ([Savant](modules/savant/README.md)) works beside the rules rather than replacing them: it drafts the metadata rows they can't settle, so stewards confirm or edit instead of writing from scratch.

## Licence

**DERPYBase, by Team DERPY.** © 2026 Will Holz. Text: CC BY 4.0. Code: Apache-2.0. Please credit "DERPYBase by Team DERPY", with a link. See [`LICENSE.md`](LICENSE.md).
