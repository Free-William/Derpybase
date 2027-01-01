<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| **Home** | [Approach](pages/approach.md) | [Core](pages/core.md) | [Brain Carnival](pages/brain-carnival.md) | [Derpish](pages/derpish.md) | [Studio](pages/studio.md) | [Enterprise](pages/enterprise.md) | [Proof](pages/proof.md) | [Why](pages/why.md) | [How we work](pages/team.md) | [Start](pages/start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# DERPYBase

## For People and AI that make mistakes

![Derpy the tiger from KPop Demon Hunters peeks over a ledge.](docs/images/derpy-tiger.png)

## A curation-first perspective

**Sales counts 3 active customers. Support counts 3. Which customers get the email?** In the [example below](#watch-it-say-no), Cobalt Studio ordered in May but has no contract on record, so it's on the Sales list and not Support's. Birch & Co is the other way round. Both totals are right, and nothing in the reports says which rule an answer used.

Most information work is document-first. What people need to look up later lives wherever it was written: a policy, a procedure, a spreadsheet with the real numbers, meeting notes with the decision in them, a dashboard, and code, which is one more form of documentation. Each copy is kept in step by hand, so they drift apart, and an AI assistant reading them has to guess which one is right.

Curation-first turns that around. Facts, what they mean, the rules that use them and the decisions behind them are curated first, each with where it came from and who approved it. Tables, wiki pages, BI models, AI briefs and code become views of that one record. Where DERPYBase generates a view, it's built from the record and checked against it, so a view that drifts fails its check instead of quietly disagreeing.

**DERPYBase is that perspective put to work, and it finds out at the door.** Every value and every definition that comes in is admitted, held with its evidence, or refused whole, and the reason is kept either way. A blank keeps its declared meaning instead of becoming a zero, and a new meaning has to take a new name. It doesn't replace your code, documents or BI tools: it curates what they're built from. [Its standards and how far each is met](modules/timelines/why-hard/README.md#a-second-lens-a-curation-first-perspective) are tracked as rows.

**Free, and free to leave.** Open source (code Apache-2.0, text CC BY 4.0), with no account and no licence fee. It's for everyone: big companies and for-profits as much as schools, nonprofits, small teams and individuals, and commercial use is welcome. Your rows are plain CSV and your dashboards export to native Tableau and Power BI files, so leaving never needs us.

<!-- footprint:start -->
<!-- Drawn from spec/footprint/rows by spec/footprint/build.py. Change the rows and rerun; don't edit this block. -->
**More than a tall table.** DERPYBase is a Universal Data Curation System. A DERPYBase is everything one curation takes in, moves, builds and sends out: its inputs, its ETL in both directions, the store at its waist, the semantic layers built over it, its outputs and drafts, and the trail that ties them together, each recorded in rows. DERPYBase bundles DuckDB by default for large queries and Studio's big tables. The reference kernel runs the gate, store and semantic layer on SQLite. You can import and export data through Postgres and Parquet. Hosting the store on Postgres or Snowflake is proposed. DERPYBase adds curation on top of the database through reusable rows, the gate and the semantic layer. The design calls for SQL on the host to enforce holds instead of guesses, two clocks and receipts. Any faster implementation we build is optional and must match the host's answer. [Every part, how far each is built, and what it stands on](spec/footprint/README.md).
<!-- footprint:end -->

**Five parts, one record.**

| Part | What it is | Where it stands |
|---|---|---|
| **[Core](pages/core.md)** | The spec, the gate and store, curation, the semantic layer engine and the viz kit: data and meaning in at the top, every view out at the bottom. | The kernel runs here with nothing to install, and its tests are re-runnable; the semantic layer runs on invented data; the spec is a 0.1 draft. |
| **[Brain Carnival](pages/brain-carnival.md)** | *(together, we are a whole smart person)* The same discipline pointed at AI work: process, memory and teamwork for one AI or many. It's the section and the thing you take home: paste it into any chat, install it on your computer, run it in a box, or check on it from your phone. | In daily use building this repository; the one-page version works in any chat, and the install runs in CI on Windows, macOS and Ubuntu. |
| **[Derpish](pages/derpish.md)** | Code that reads as plain English, checked against one reference interpreter: the language small and big agents use to talk to each other, in three registers (plain, High and Most Derpish) with Dialect packs for each field, and the bridge from a person's ask to rows. | An experiment with its own checks; writes out as Python and SQL, and compiles to C, Rust, WebAssembly, ARM and GPU shaders for the programs the compiler covers. |
| **[Studio](pages/studio.md)** | Where people build: an adaptive Tableau- and Power BI-shaped workbench, a full chart catalogue, and showcases that carry the core far past a dashboard. | A working prototype in the browser, on invented data. |
| **[Enterprise](pages/enterprise.md)** *(But still free!)* | Core, Brain Carnival and Studio inside the tools a business already runs: Tableau and Power BI models, security, dbt, and intake for the documents a team already has. | Exports open in Power BI Desktop and Tableau Desktop, on invented data. |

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

The demo ends with a wiki page for `active_customer_support`, drawn from the stored definition: its meaning, its owner (Support) and the date it counts from (`contract_end`). The page and the count read the same row. The membership filters themselves are hand-written Python in the demo; [Derpish](pages/derpish.md) is where rules become generated code.

Then try to break it on purpose:

```bash
cd kernel
python3 test_derpybase_mini.py   # 88 tests, 404 checks, a few seconds
python3 mutations.py             # breaks the kernel 160 ways on purpose (151 in code, 9 in rows) and checks each is caught (several minutes)
python3 durability.py            # kills writers mid-write (60 by default); the store comes back whole every time
```

A check that can't fail is decoration, so the kernel's suite is run against 171 deliberately broken versions of the code and of the rows it reads, and it catches every one.

## Look under the hood

The README can only describe. The parts most worth checking are in the code, and they're built to be argued with:

- **Every generated table has to prove itself before it may answer.** The semantic layer turns the tall rows into stars, a snowflake, one big table, rollups, a member-month time series, a graph and documents. Each one is run against the tall table on the same questions (its witness) and may serve only once its answers match. The planner then picks the cheapest one still eligible and says why it passed over each of the others: built before the cutoff you asked about, missing the rows you need, or the wrong shape. `cd kernel && python3 semantic_demo.py` prints those receipts. Force any surface with `force_surface` and compare it with the tall table yourself.
- **It's a complete semantic layer.** A star, a data mart and a key-set filter work on the same question at once, the answer matches the tall table, and the layer can explain everything inside it, down to the delivery row behind any value. Any layer that can't do all three, or can't explain itself, is an incomplete one. Key sets are semi-joins and each measure is answered at its own grain, so fan traps and chasm traps don't inflate anything: in the tests the usual joins give 301 member months where the answer is 35, and $6.0 million of claims where the answer is $305,740.87. The audit trail is everything in the middle, so the layer can be explored all the way down. [The bar, the architectures and the gaps](spec/complete-layer/README.md) are rows with a test each.
- **One program, many languages, checked against one reference.** Derpish rows generate C, Rust, DuckDB SQL and WebGPU shaders. The C also compiles to WebAssembly and ARM. Across three programs, each CPU target matched the interpreter on all 60,000 rows. On the Radeon GPU, each of three layouts matched all 20,000 rows per program. Larger runs timed repeated inputs up to 16 million rows, with only a spot check at scale. Across the shipped packs, every program the compiler takes gives the interpreter's answer on every sampled row, in its lowered form and as C, and the rest are refused rather than guessed (95 of 368 compiled when last measured, 29 December). Run `python3 modules/derpish/findings/metal/test_metal.py` (167 checks on a 1,000-2,000-row sample per target; it needs clang, an ARM cross-compiler and qemu, as in its [workflow](.github/workflows/derpish-metal.yml)), or `test_c53_fixes.py` (104 checks), or read [the rungs and their receipts](EVIDENCE.md#any-language-one-answer).
- **Meaning is held to the same gate as data.** "Month" matching three date fields is held as ambiguous rather than guessed, and a pairing that would double-count is refused with the reason. The same demo shows both.
- **Wide sources don't have to come in whole.** Many sources arrive with far more columns than anyone wants or understands. Each column has a level, and the levels are rows: every column of a delivery is at least readable as a view over it, approved columns are loaded through the gate, and a field row puts one in the semantic layer. Which fields go on to the next step is a setting in the metadata. That gives more ways to handle a big feed, not fewer: take only what a step needs, take everything, or anything between, and the usual tools still work on what comes out. When someone says "I need that", one `promote` call approves the column, admits it from the delivery already recorded with no reload, and can add its field row. [modules/data-io](modules/data-io/README.md#keep-the-columns-you-need-promote-the-rest-later) shows how.
- **The kernel's limits are written down.** [kernel/README.md](kernel/README.md#known-limits-stated-not-hidden) states what the gate covers. Once a definition is approved, its meaning, unit, blank meaning, grain and period anchor can't change under the same name; only its owner and other settings can.

## Why curation lost the first time

Code got curated first: from the 1970s, version control gave it authors, history and review, and because it runs, it can be tested. So code became "the truth", and the policies, spreadsheets and notes around it drifted.

**Almost nothing else here is new. Each idea below is a piece of the curation-first approach that was tried and dropped.** Each worked where people could afford the upkeep, and was dropped where they couldn't. Two costs changed: AI can now draft the curation a person used to type, and modern engines turn tall rows into the tables people read in seconds.

| The idea | Where it comes from | Why it stalled | What changed |
|---|---|---|---|
| The catalog lives in the same store as the data | Codd's rule 4 for relational systems (1985) | Catalogs kept table and column names; the business meaning stayed in documents and people's heads | Definitions, owners, joins and rules are rows under the same gate as the facts |
| Every fact has two clocks: when it was true, when it was learned | Temporal databases (Snodgrass and others, 1980s-90s); SQL:2011 added system-versioned tables | Costly to store and awkward to query by hand | Storage is cheap and the views are generated, so nobody writes the two-clock query twice |
| Never edit, only append and correct | Double-entry ledgers; later Anchor Modeling (2009) and Datomic (2012) | Ledgers stayed in accounting; elsewhere, updating in place was simpler | Corrections sit beside the original, and any past moment can be replayed |
| Store values tall, one fact per row | Entity-attribute-value in 1970s clinical record systems | The meaning lived in application code, and every report was a hand-written pivot | The meaning is rows too, and the planner generates the wide tables and checks them against the tall one |
| Rules as data, not code | Decision tables (1960s) and the rule engines that followed | Rule sets grew past what anyone could review | Rules are rows with an origin and an approver, and the gate holds what no rule covers |
| The machine drafts, a person decides | Mixed-initiative interfaces (Horvitz, 1999) | Drafts weren't good enough to be worth reviewing | Language models draft definitions, mappings and joins well enough to be worth a person's review |
| Check hard work with overlapping, independent checkers | Managing interns in the 1990s, and *Deinococcus radiodurans*, a bacterium that rebuilds a shattered genome from overlapping copies | People are expensive to duplicate | Model checkers are cheap: each takes an overlapping pair of steps, one fresh and one who knows the history |

What's ours is the combination, and holding the meaning to the same gate as the data. The rest is borrowed, gratefully.

**Neighbours worth comparing.** Data Vault (append-only hubs and satellites with load dates), XTDB (a bitemporal database), RDF triple stores with provenance, c-tables for carrying uncertainty through a query, and semantic layers such as dbt's MetricFlow and Cube all share pieces of this. The Antigravity (Gemini) team also points to the in-process, reproducible ergonomics of DuckDB and Dolt. [Where DERPYBase sits](docs/10-where-it-sits.md) covers the ones we have looked at.

## The same idea, pointed at AI work

**Models were never the bottleneck. Process is.** An assistant's sources, rules, lessons and decisions are rows too, saved beside the evidence they came from. It numbers its steps, stops at a named step when a check fails, and says what it checked, guessed or left open. A fresh assistant reads the saved rows and picks up where the last one stopped; its briefs and status pages are generated from those rows rather than kept as separate prompt files. Everything here was built this way, by models anyone can use today. When a step has more than one plausible road, the assistant tries the promising ones a level or two deep and keeps the rest as rows ([decision forks](modules/forks/README.md)), so a later step, or a person, can pick one up again. [The Brain Carnival](pages/brain-carnival.md) brings the same habits to any chat with no software at all, and installs on your own computer when you want more.

## Who checks the AI's work

Other AI, from other model families, and then the running product. Three families (Claude, OpenAI's Codex and ChatGPT, and Google's Gemini through Antigravity) build and review each other's work through a shared folder. Of 607 merged pull requests, 208 came from the Codex and Antigravity side. A review that says "changes requested" while every test passes is routine. When a reader from one family claims a bug, a reader from a different family has to reproduce it before anyone fixes it ([rule P37](modules/process-log/PROCESS.md)). In the first hostile round, 26 claims from three families were each reproduced by another family, and none of those assessed failed to reproduce. [EVIDENCE.md](EVIDENCE.md) has the ledgers, worked review examples copied from the team's records, the habits that keep the team from getting optimistic, and what the evidence doesn't show. A person then tests the product itself, the way its users will.

## What isn't proven yet

**Where plain code still wins.** In a side-by-side work-tracking build, a plain single-file app was the richer app to click through, and [that result stays beside the others](apps/rowapp/README.md#against-the-plain-prompt-baseline-work-tracking). Generating documents and code from rows is shown here for dictionary pages, AI briefs, semantic-layer surfaces and the programs Derpish compiles, not yet for arbitrary prose or a full production codebase.

**Billions of rows queried; billions admitted through the gate, not yet.** At scale the data sits in a columnar engine (DuckDB today), and every fast surface is generated and checked before it may answer. On one desktop, Studio's dashboards held from 3.7 million to 928 million synthetic claims, on the full NYC 311 public dataset (46 million requests) and on a synthetic 1 billion-claim Medicaid set (the claims are wide DuckDB rows; the curated tall table beside them reaches 22 to 79 million rows). Every answer matched a plain SQL query over the raw claims to the cent, and Studio's core dashboard moves stayed at 15-51 ms throughout. The live as-of slider breaks first, from 371 million claims, and Tableau's aggregated extracts beat Studio engine to engine ([the ladder, the failures and why it holds](EVIDENCE.md#scale-what-was-measured-and-why-it-holds)). What hasn't been run: the reference kernel's Python gate admitting hundreds of millions of rows (its own run is 992,506 rows in about nine seconds), many teams editing at once, and a production warehouse.

**Won't curating rows make too much review work?** The steward hours on a messy live domain aren't measured yet: that needs a real team on a real domain. Three things bound the cost by design. A definition or join is approved once instead of kept in step across SQL, Tableau, Power BI, docs and AI prompts. Rules clear routine intake and people see exceptions: in one run of the frozen healthcare-claims sample, 10 of 22,388 rows (about 0.04%) were held for a person. And a small model ([Savant](modules/savant/README.md)) works beside the rules rather than replacing them: it drafts the metadata rows they can't settle, so stewards confirm or edit instead of writing from scratch.

## Where it came from

DERPYBase started as an attempt to modernise an EAV-style architecture (one fact per row) and automate it properly. Along the way, the same architecture turned out to work for managing how AI models do their work: kept to it, they stopped doing so many maddening things and started being useful.

**Why "Derpy" and not some cool marketing word?** Because every one of us, AI or human, is mostly winging it and makes a lot of mistakes. We need help, not inflated egos and big promises.

Team Derpy's [statement on AI use](pages/brain-carnival.md#a-statement-from-team-derpy-on-ai-use) lives with the team.

## Licence

**DERPYBase, by Team DERPY.** © 2026 Will Holz. Text: CC BY 4.0. Code: Apache-2.0. Please credit "DERPYBase by Team DERPY", with a link. See [`LICENSE.md`](LICENSE.md).
