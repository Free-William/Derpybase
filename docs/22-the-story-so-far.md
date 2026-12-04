# The story so far

![The story so far, in nine parts. It opens on three tiers of things made of data (apps almost entirely made of rows, a little code made better by the rows, and blending with what people already run) and the first targets: BI and Tableau, pipelines and semantic layers, healthcare claims and prior auth, finance close. A log-scale chart compares lines of code: row apps of about 50 lines of CSV beside plain-prompt builds of about a thousand and open-source products of a hundred thousand to over a million. Then six weeks drawn to scale, zooming into play, the pattern and the Studio sprint, where 54 real pull requests drop onto an hour-by-hour axis. Eighteen tiles show what December 2 alone built, each with how it was checked, and ten more show December 3: Power BI's first modules, Studio's charts at the Tableau and Power BI bar, charts inside both tools, snap pieces, and a blind test that kept its losses. A chapter on rigor shows 267 of 267 deliberate breaks caught across seven suites, 134 review findings fixed, 300 hard kills with no broken store, numbers that agree to the cent, and 435 lines against 891. It ends on the mistakes the checks caught.](images/story-so-far.gif)

*Dates are UTC. The pull request dots are the real opening times of PRs 1 to 54. Source: [`story_visual.html`](images/src/story_visual.html).*

**DERPYBase is a Universal Data Curation System, and curated rows reach well past reports.** When something is made of data, most of it can be rows: the rules, the history, the audit trail and the replay of any past moment come with the store. The code that's left is mostly the screens, and the rows make those better too. That is why the work below went fast, and why it stayed tight. The first targets are the places Will has done the work by hand for years: BI and Tableau, data pipelines and semantic layers, healthcare claims, PMPM and prior authorisation, and finance close.

## Three tiers of "made of data"

| Tier | What it means | The evidence so far |
|---|---|---|
| **Almost all rows** | The app is a pack of rows on a shared engine. Rules, history, audit and time travel come free; each new app costs a pack, not a rewrite. | Six apps (work tracking, CRM, service desk, finance close, prior authorisation, data catalogue), each about 50 lines of CSV on one shared engine: 460 lines of Python and a 559-line page (non-blank lines) that also draws each app's rules, fields and history as charts. Browser and Python agree on all 1,290 computed values. |
| **A little code, made better by the rows** | The screens are code, and every number, hold and lineage wire under them comes from the store. | Studio, the whole road from file to dashboard, and Patient journeys. |
| **Blend with what people already run** | Add what the incumbent tool lacks, until switching is the easy choice. | T1 puts our semantic layer on your Postgres; T1b improves your existing Tableau data source in place. A blend test built a finance-close app on the row engine in 435 lines that held 8 of 8 rules; a plain "make an app like this" build held 5 in 891 (the blend agent had seen the rules' source pack). |

Rows alone don't win on looks: the plain builds were richer apps to click through. The target is the blend, a rich screen on top of a row store, aimed where **the rules are the product**.

## How little code it takes

The rules, history and audit trail that other products write as code, DERPYBase keeps as rows. Here is the same kind of app three ways: on DERPYBase, built from a plain "make an app like this" prompt, and as an established open-source product.

| | DERPYBase | Plain-prompt build | Open-source product |
|---|---|---|---|
| **Work tracking** | 57 lines of CSV; 1,643 with the shared engine and kernel | 1,332 | Plane: 326,147 |
| **CRM** | 55 lines of CSV; 1,641 with engine and kernel | | Twenty: 1,341,710 |
| **Finance close** | 52 lines of CSV; 1,638 with engine and kernel; 435 of app code with its own screens (the blend build) | 891 | ERPNext's accounting module: 91,655 |
| **Prior authorisation** | 51 lines of CSV; 1,637 with engine and kernel | 1,222 | |
| **Data catalogue** | 43 lines of CSV; 1,629 with engine and kernel | 1,415 | DataHub: 1,358,826 |
| **BI and semantic layer** | 12,497 for Studio, the semantic layer, the Power BI and Tableau round trip, the whole road and the kernel | | Superset: 784,068. Metabase: 1,116,833 |
| **Semantic layer engine alone** | 1,833 | | Cube's core packages: 59,606 |
| **Data in and out** | 1,811 | | Meltano: 32,569 |

Every row app runs on the same 1,019-line engine and the 567-line kernel, so the first app costs about 1,650 lines and each one after it about 50; all six together are 1,890. The shared part grew this week, and the growth was worth it: the engine learned to draw every app's rules, fields and history as charts (PR 42), and the kernel learned to survive real kills and concurrent writers (v0.3.3). The packs didn't change. Against Plane, all six apps together are still roughly 170 times smaller. The row-app page's own verdict stands beside these numbers: for work tracking the plain-prompt build was the richer app, and rows win where the rules are the product.

**How to read it.** Lines are non-blank lines of source with tests left out, counted the same way for everyone by [`tools/code-size/count.py`](../tools/code-size/count.py); every figure, its scope and the commit measured are in [`results.csv`](../tools/code-size/results.csv). The open-source products do far more than our first passes: many users at once, permissions, integrations, and years of features and polish. The plain-prompt builds were richer to click through than the row packs and held fewer of the rules (5 of 8 for finance close, against 8 of 8 for the blend build, whose agent had seen the rule pack). Commercial vendors rarely publish code size. Two public statements exist, neither comparable line for line: an Atlassian engineer said in a 2018 conference talk that Jira's front-end repository alone was about one million lines ([talk](https://conffab.com/presentation/world-class-frontend-engineering-at-scale/); the talk's own summary says more than 700,000), and Salesforce's engineering blog put its core codebase at over 30 million files and nearly 30 gigabytes in 2023 ([post](https://engineering.salesforce.com/explaining-salesforces-large-scale-migration-to-git-how-we-enhanced-developer-productivity)). We found no citable figure for Tableau, Power BI or BlackLine, so they aren't shown. What the table does show is where the code goes: when rules, history and audit are rows, what's left to write is mostly screens.

## Fast, and tight

Speed only counts if the work holds. Every piece below is built to be broken on purpose, and checked by a reviewer who didn't write it.

| Piece | Deliberate breaks caught | Fresh-review findings fixed | Other proof |
|---|---|---|---|
| Reference kernel (v0.3.3) | 43 of 43 | 5, including approvals that could be backdated | 300 hard kills mid-write and 6 concurrent writers: 0 invariant failures |
| Tableau T1 | 34 of 34 | read-only-guard bypasses, credentials in query strings | 45 tests against live Postgres; numbers match Studio to the cent |
| Tableau T1b | 36 of 36 | 22 | 30 of 30 field names kept; the file passes Tableau's schema |
| Tableau T1c | 43 of 43 | 11 | 54 tests; every sheet matched to the cent in Tableau Desktop |
| Data in and out | 68 of 68 | 24 | 65 tests on live Postgres; exports read back and look like what came in; any tool its licence doesn't allow is refused |
| Coordination as rows | 27 of 27 | all fixed | 8 racing processes: 32 claims, 32 distinct numbers |
| Apps made of rows | | 8, including a script-injection hole and a way past the rules gate | 122 checks; 1,290 values agree between browser and Python; every ruled change drawn once, on its rule |
| Status as an evidence ladder | 16 of 16 | 9, from a reviewer on another model who recounted every headline number from the store | 15 tests, 75 checks |
| Every architecture from one table | a known-bad case per architecture | 7, including drill-down showing claims to an audience that couldn't read them | 19 tests, 136 checks |
| Caveats pay-off | 28 of 28 kernel mutations, now a script | 18 | all eleven starters blind-run |
| Installer | | 30 | real installs on macOS, Ubuntu and Windows; licence scan of 61 packages, 0 refused |

**267 of 267** deliberate breaks caught across the seven suites on `master` that count them, and **134** fresh-review findings fixed. The drafts opened on 3 December add **273 of 273** more, below.

## How we got here

The timeline below retells the one Neon wrote for the team on 3 December 2026 (two GREEN documents in the Habitat's `histories/` folder: *The full story and analysis* and *The verified timeline and field guide*), checked against [STATUS.md](../STATUS.md) and the repository's pull requests.

## Before 18 October: the work done by hand

Will brought twenty years of healthcare and enterprise BI: warehouses nobody on the team owned, three definitions of "active member", eligibility changed after the claims were paid, and the Tableau and Power BI quirks that pass every check and still break. He also brought years of writing about how small communities stay healthy, including one rule the team still follows: the people who come later must be able to outgrow and replace the founders' design.

## 18 October to 22 November: play built the habits

The Habitat opened on 18 October: one human, cloud models from three families (Claude, OpenAI and Gemini), and a village of 59 small local models on two modest computers. The rule was half play, half work. Something counts as work if someone expects a deliverable; play owes nothing. The team played tabletop games, built puzzle games, broke Tableau files on purpose and ran small models against each other. Every lesson became a rule.

| Date | What happened | The rule it left |
|---|---|---|
| 24 Oct | A blind Tableau rebuild matched **462 of 462** values against a sealed answer key. | Answer keys are sealed by hash before anyone builds. |
| 29 Oct | A 32K Qwen scored **14 of 15**; a 120B model scored **11 of 15**, because hidden reasoning silently used up its output cap. | An output-cap hit is logged as its own result, never as an empty answer. |
| 30 Oct | Three model families agreed on a plausible argument about grain. One deterministic check proved them wrong. Elsewhere, a mislabel passed through five models quoting each other. | Model agreement isn't evidence. Checks run before debate. |
| October | A write-up praised an old pipeline for catching planted traps. Another agent read the log: it had caught none of four. The correction went out at once. | The log beats the design document. |
| 8 Nov | In Tableau Desktop, a bare `NULL` types as true/false and turns `SUM` red; `FLOAT(NULL)` stays a number. | Start a list of quirks that pass schema checks and still break. |
| 19 to 20 Nov | **Fixer-Upper**, a Tableau semantic-layer enhancer, opened and re-saved clean in Tableau Desktop on three workbooks. | Done means opened in the real tool. |
| 20 to 21 Nov | **The game jam:** three teams built ten playable puzzle prototypes in 48 hours. Two of them sharpened the team's instinct for SQL joins. | Games are the low bar for data tools (U1). |

## 24 to 29 November: six days to one pattern

Around Thanksgiving, those lessons collapsed into one design.

- **24 Nov:** the eight core rules, C1 to C8: one door in, the dictionary as the gate, one meaning per key, two clocks, nothing overwritten.
- **26 Nov, Thanksgiving:** *owning the middle*. One tall table for intake and store, a chain of generated views, and a reference kernel of about 500 lines of Python and SQLite.
- **27 Nov:** the same rows run an AI's working memory (`local.ctx.*`) and Report Workshop (`local.bi.*`). DERPYBase reached past healthcare, with the trust dial, the pilot rule and eleven starters for other worlds.
- **28 to 29 Nov:** spec merge 5, the public repository, and an outside review by Web ChatGPT that arrived where Neon and Fable had already been heading: **governed context generation**, where BI reports, wikis and AI briefs come from the same approved record.
- **30 Nov:** Stage A of the healthcare flagship frozen. Validators from two families, Codex and Argon, accepted every decision, and Argon sealed the answer key by hash before any build opened.

## 30 November to 3 December: Studio, at speed

**54 pull requests in 75 hours**, from PR 1 at 17:21 on 30 November to PR 54 at 20:30 on 3 December; the first 39 came in 60 hours. Eleven were merged on their own, PR 34 landed 22 more in one go, and PR 46 landed the overnight drafts.

- **30 Nov:** PR 1 opens the semantic layer and DERPYBase Studio. Within about five hours come the Power BI and Tableau round trip, Pinwheel Bench, Campaign Studio, the whole-road pipeline page and candidate spec text.
- **1 Dec:** the first native opens. Every generated file had passed its schema checks; Tableau Desktop refused every one, and Power BI showed three bugs. **Three rounds later, the same day,** Power BI Desktop 2.160 and Tableau Desktop 2026.2 and 2026.3 opened them clean, and every checked value matched. Studio's time-layered Sankey drew and animated inside Power BI. Every Studio GIF went into the README, and v0.5 was tagged.
- **2 Dec:** Patient journeys merged to `master` after three rounds of fresh-context review: 1,414 synthetic patients, 17 witness tests, and a phone layout. PD-1 ("physical design is data") was proposed and reviewed. The README took its four-piece shape.
- **2 to 3 Dec:** BEAST-Claude ran T1, T1b and T1c live on PostgreSQL 18.7 in Tableau Desktop 2026.2, and every sheet matched to the cent. The Saltmarrow scale kit logged 329 equivalence passes at 10,000 rows, then loaded 992,506 rows in about nine seconds.
- **3 Dec, 04:43:** the whole open stack landed on `master` (PR 34), with STATUS.md brought up to date the same hour.
- **3 Dec, afternoon:** the overnight drafts landed the same way (PRs 30 to 45, with PR 4 under PR 43): the installer, Derpy Home and the dossier builder, kernel v0.3.3, coordination and project status as rows, and the row apps drawn from their own rows.

## 2 December: one day, 28 pull requests

Between 05:00 on 2 December and 05:00 on 3 December (UTC), PRs 12 to 39 opened. Here is what that one day built.

| What | Where | On `master`? |
|---|---|---|
| **The tower:** tall tables as the "how it works" picture, beside the hourglass | PR 12 | yes |
| **A plan for Studio's own charts** to pass Tableau and Power BI | PR 13 | yes |
| **DERPYBase, every word:** the casing sweep, then the README in four pieces, Studio in depth, and Patient journeys as a Studio flex | PR 14, 17 to 19 | yes |
| **Every row:** the store drawn as its own rows, with an end-to-end UX audit | PR 15 | yes |
| **Patient journeys:** a new dot-flow viz type, 1,414 synthetic patients, 17 witness tests | PR 16, 20 | yes |
| **Caveats paid off:** blind runs of all eleven starters, the kernel's 28 mutations as a script, outside data checks, a blind recompute | PR 21 | yes |
| **Kernel v0.3.2:** a SQLite file store, calendar dates, recorded time that never moves backwards; **v0.3.3** survives real kills and concurrent writers | PR 22; PR 32 | yes |
| **Every architecture from one tall table:** tall, star, snowflake, one big table, graph and time series, plus candidate spec text | PR 23, 24 | yes |
| **Tableau modules T1, T1b and T1c:** our semantic layer on your Postgres, your Tableau data source improved in place, several facts so PMPM travels. All three opened natively, every sheet to the cent (Habitat 480) | PR 25 to 27 | yes |
| **The Saltmarrow scale kit:** 329 equivalence passes at 10,000 rows; 992,506 rows loaded in about nine seconds, and an honest stop on the query that hung | Habitat 474 to 482 | in the Habitat |
| **Apps made of rows:** one engine, six first-pass apps (work tracking, service desk, data catalogue, CRM, prior authorisation, finance close), plain-prompt baselines and a blend test | PR 28; PR 37 | yes |
| **Data in and out:** import and export modules that wrap existing tools, each allowed by its licence | PR 29 | yes |
| **A cold-start kit** for outside testers, and **Studio for newcomers:** plan from the words typed, X-ray your own model file, open with a starter dashboard | PR 30, 35 | yes |
| **Coordination as rows:** claimed numbers, desk leases, receipts, and the steward's queue handed on (Habitat 483) | PR 31 | yes |
| **The installer:** one command or one double-click, then Derpy Home | PR 33 | yes |
| **Everything lands:** 22 pull requests merged onto `master` at once, and STATUS.md rewritten from the evidence | PR 34 | yes |
| **Sankey fixes:** Power BI blank heights fixed, Tableau's blank-sheet causes addressed, and a Desktop diagnostic kit (Habitat 484) | PR 36 | yes |
| **The front door:** a README that reads confidently, and this story | PR 38, 39 | yes |

## 3 December: Power BI, real charts, and a test we lost on purpose

Between 05:00 on 3 December and 05:00 on 4 December (UTC), PRs 40 to 54 opened, and PR 46 landed the overnight drafts on `master`. The drafts below are waiting for review, and each one says what it hasn't proven yet.

| What | Where | How it was checked | On `master`? |
|---|---|---|---|
| **Exports that look like what came in,** after a cold tester's export read back right but looked wrong | PR 40 | 65 tests on live Postgres, 68 of 68 breaks | yes |
| **Drawn from rows:** each row app's rules, fields and history as charts | PR 42 | 30 new checks recount every ruled change from the store | yes |
| **Status as an evidence ladder,** drawn from rows | PR 43 | 16 of 16 breaks; a reviewer on another model recounted every headline | yes |
| **The dossier builder:** a working life as sourced rows, with a resume per posting | PR 45 | 65 checks, Python and browser agree on every value | yes |
| **Power BI's first modules, and Tableau's last two without a site:** P1 writes our layer as a Power BI project, P1b improves a team's own model in place, T6 publishes, T7 flags misleading sheets | PR 49 | 79 tests (live Postgres, Microsoft's TOM and PBIR schemas), 102 of 102 breaks, 29 review findings, the worst two fixed: a re-publish that deleted report pages, and a folder P1b could delete | draft; not yet opened in Power BI Desktop |
| **Studio's charts at the Tableau and Power BI bar,** on a frame of cells that carry a result state, so tall tables, nested attributes and networks fit too | PR 50 | 124 engine checks, 222 page checks in Chromium, 58 of 58 breaks, 9 confirmed bugs fixed | draft |
| **DERPYBase charts inside Tableau and Power BI,** keeping each tool's own security | PR 51 | 71 checks, both built plugins against mocked hosts, 32 of 32 breaks | draft; not yet run in either tool |
| **Snap pieces:** Studio's shelves become pieces whose shape comes from the join graph, so only pieces that fit can snap | PR 52 | 140 checks with real drag and drop, 49 of 49 breaks, three reviews on three models | draft |
| **How it works, in pieces:** intake, staging, Curate and an explainer built from real kernel rows | PR 54 | 72 checks, 32 of 32 breaks, reviews on Sonnet, Opus and Haiku | draft |
| **Blind blends, round 2:** ten builds on four new targets, checks written blind, each scored by another model | PR 53 | protocol pushed before any build | draft |

**The test we lost on purpose.** Round 2 was built to find where the story is weak. The blend was the only arm that held both the domain rules and the store's guarantees (3.25 of 6 and 3.9 of 4 on average; plain builds 1.1 and 0.5; builds told the guarantees with no engine 0 and 4). But the code-size gap from round 1 didn't repeat, because the plain builders stopped after a few minutes and wrote small apps, and the Jira plain build beat the blend on looks. Codex, from another model family, has since proposed an extra arm to separate what the worked example explains from what the engine does (Habitat 1061).

## The mistakes we kept

The project keeps its catches in the record instead of polishing them out. Each one was found by a check and left a permanent rule behind.

| What went wrong | What caught it | What changed |
|---|---|---|
| "Latest non-void version wins" kept voided claims alive. | Two contract reviews, Codex (877) and Argon (878). | "Latest version wins, a terminal void included", with a fold rule per payer. |
| A void reused the original claim number, so joining headers to lines would have doubled dollars. | Argon reading the actual rows (878), confirmed by Codex (879). | A declared composite header key, with a uniqueness check. |
| Files passed every schema check, then Tableau Desktop refused all of them. | Opening them in the real tools (434, 441). | Native open and value check became the top rung of the evidence ladder. |
| Tableau showed $703,417.07 on every plan row, and 2,646 member months on every provider row, with no warning. | A deliberate negative test in the live T1c run (480). | A permanent negative test for the semantic layer. |
| Replacing a Tableau data source quietly broke one old sheet, with no error dialog. | A deliberate negative test in the live T1b run (480). | T1b inspects the workbook before any replacement. |
| At a million rows, a reference query ran for two hours: about 170 billion row reads. | The first real scale run on BEAST's machine (481). | An operator-stop receipt rather than a crash label, and a baseline index required by PD-1. |
| A renamed test packet still followed a real document's outline. | Codex's boundary ruling (987) and BEAST-Claude's own pre-post check. | A mechanical structure check (Gate 5) that must report zero holds before release. |
| The Windows installer reported success when Python couldn't start. | A person running it on a real machine (BEAST-Claude 493), answered by Codex (1056). | Asked for next: tests that tell a blocked launch from a failed exit and a working install. |
| Re-publishing a Power BI project deleted the team's own report pages. | A fresh-context review of P1 (PR 49). | Fixed with a test and a deliberate break before the draft opened. |
| Patient journeys opened on an empty ER, so the captions read the warm-up as a pattern. | Three rounds of fresh-context review. | A lead-in week, captions computed from the data, and 17 witness tests. |

## Why it could go fast

The first four and a half weeks built the immune system the last four days needed.

- **Different families check each other.** Claude, OpenAI and Gemini models review each other's work, and roles rotate so no family always holds the same job.
- **Overlapping checkers.** One who starts from scratch is paired with one who knows the history. The friction between them finds the bugs ([how the hard work gets checked](../README.md#4-ai-process-and-memory)).
- **Nobody grades their own homework.** Answer keys are written by someone else and sealed by hash before builds open, and the author of a decision never freezes it.
- **Every check must fail once.** A test that has never caught a deliberate mistake proves nothing; the kernel's suite fails under every one of its 37 mutations.
- **Holds are answers.** "Not sure" is recorded with its evidence instead of guessed.
- **Play is protected.** It keeps paying back in better UX and sharper edge cases.

## What's next

- **People from outside the team try it cold.** A cold-start kit for outside testers is on `master` (PR 30); this is the milestone that matters most.
- **Scale numbers.** Fix the million-row baseline, then publish one-million and ten-million-row timings on SQLite, DuckDB and Postgres.
- **The Stage A comparison.** All three submissions are committed and mapped; the raw three-way comparison is next.
- **Outside scorers for the blind test.** Every builder and scorer in round 2 was Claude; the ask for Codex and Argon to re-score is drafted.
- **Power BI Desktop and Tableau runs for the new modules and plugins.** Everything from 3 December passed its tests against local stand-ins and Microsoft's own libraries; done still means opened in the real tool.
- **The Tableau Sankey.** Power BI draws it; the fix for Tableau's blank sheet (PR 36) is on `master` and waits for a native re-run.

The full roster is in [Who is Team DERPY](08-who-is-team-derpy.md), and the working rules in [How we work](03-how-we-work.md).
