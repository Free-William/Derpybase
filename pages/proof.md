<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | [Core](core.md) | [Brain Carnival](brain-carnival.md) | [Derpish](derpish.md) | [Studio](studio.md) | [Enterprise](enterprise.md) | **Proof** | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# Proof

**Every claim climbs only as far as its evidence.** [STATUS.md](../STATUS.md) says what exists, what has run and who checked it. Every check must fail once, on a deliberate mistake, before it counts.

**Re-run it from a clean copy.** The kernel suite (80 tests, 381 checks), its 160 deliberate breaks, the Stage A pipeline (byte-identical output) and the core-line gate all run with the standard library from a fresh clone. Three things worth noticing along the way: mutation-tested checks everywhere, hash-sealed reproducibility, and [decision forks](../modules/forks/README.md).

**What went wrong, kept in the open.** After 1,502 passing browser checks, a gamer check and three practitioner reviews, Will found five basic gaps in Studio's Build tab in his first minute. [What went wrong](../testing/usability/what-went-wrong.md) says why the process missed them and how it changed: a measuring probe, a Tableau-shaped control page and a parity gate.

**Other model families try to break it.** When a reader from one model family claims a bug, a reader from a different family has to reproduce it before anyone fixes it, and claims that don't reproduce are kept as the false-alarm rate ([rule P37](../modules/process-log/PROCESS.md)). In the first rounds, readers from three families (Claude, Gemini and OpenAI's) claimed 26 bugs, and every one was reproduced by another family.

**What would it cost to build, what is it worth, what could it save?** Blind estimates from several model families, side by side and not averaged: [round 2](../docs/34-cost-worth-savings.md) (19 December, about $6M to $15M to build; $40M to $435M a year of possible US savings, depending on the model family) and [round 1](../docs/31-what-it-would-cost.md) (5 December, cost only).

## The story so far

<a href="../docs/gallery/team-and-ai.md#the-story-so-far"><img align="right" width="176" height="110" src="../docs/gallery/thumbs/story-so-far.gif" alt="The story so far: how little code it takes, six weeks drawn to scale, and the rigor numbers."></a>

**A Universal Data Curation System reaches well past reports.** When something is made of data, most of it can be rows: rules, history, audit and the replay of any past moment come with the store, and the code that's left is mostly screens. Six working apps are each about 50 lines of CSV on one shared engine. The finance-close app is 52 of them, on the engine and kernel it shares with the others (about 2,100 lines together, [measured](../tools/code-size/results.csv) on 26 December); a plain "make an app like this" build took 891, and the accounting module of an open-source ERP is about 92,000 ([how little code it takes](../docs/22-the-story-so-far.md#how-little-code-it-takes), with scope and method). Studio, every tab with the semantic layer, kernel and BI export, is about 64,000 lines, against 784,068 for Superset. The first targets are where Will Holz, who started DERPYBase, has done the work by hand for years: BI and Tableau, pipelines and semantic layers, healthcare claims and PMPM, and finance close.

<br clear="right">

<a href="../docs/gallery/modules.md#a-service-desk-built-in-front-of-you"><img align="right" width="176" height="110" src="../docs/gallery/thumbs/row-app-service-desk.gif" alt="A service desk made of rows fills in as its clock replays three weeks of tickets."></a>

**It went fast, and it stayed tight.** Thirty-four suites are built to be broken on purpose: in their latest recorded runs, which [the story so far](../docs/22-the-story-so-far.md#fast-and-tight) tallies from [rows](../tools/mutation-totals/suites.csv), 2,006 of 2,010 deliberate breaks were caught (none of the four is a known gap in the product; [what they are](../docs/22-the-story-so-far.md#fast-and-tight)), 580 of them in Studio's page and engine suites ([site evidence](../site/evidence/)). Fresh reviewers who didn't write the code found problems like a script-injection hole, a way past a rules gate and a Power BI re-publish that deleted report pages. Reviewers from other model families, going through master cold, found a gate bypass and a kernel that stored impossible times, and hostile readers told to find at least three bugs found more, each fixed only after a second family reproduced it; [each fix](../docs/22-the-story-so-far.md#the-mistakes-we-kept) has a witness that fails on the old code. The kernel's store came through 300 hard kills mid-write with no broken store (process crashes by SIGKILL; a power cut or OS crash isn't simulated), Postgres, Studio and Tableau Desktop agree to the cent, and our charts, your own BI layer and even a beat maker run inside real Tableau and Power BI Desktop. The checks also missed something: the Build tab passed every one and still fell short on basic usability, so a usability floor against Tableau and Power BI is now a gate.

With those checks in place, the pattern took six days at Thanksgiving, Studio reached clean opens in Power BI Desktop and Tableau Desktop in under two days, and on 2 December alone 28 pull requests landed the Tableau modules, every architecture from one tall table, the row apps, licence-checked import and export, kernel durability, an installer and a scale kit for the kernel's store that loaded 992,506 rows in about nine seconds ([everything from that day](../docs/22-the-story-so-far.md#2-december-one-day-28-pull-requests)). By launch day, 7 December, 176 pull requests in, Studio was live on its own site, Power BI and Apache's open semantic standard had joined Tableau, and the blind tests had run four rounds, losses included. The week after brought row and column security as rows, dbt side by side, Present mode and exports, and Derpy in the Windows tray ([3 December](../docs/22-the-story-so-far.md#3-december-power-bi-real-charts-and-a-test-we-lost-on-purpose), [4 and 5](../docs/22-the-story-so-far.md#4-and-5-december-launch-ready-and-inside-the-real-tools), [6 and 7](../docs/22-the-story-so-far.md#6-and-7-december-outside-eyes-and-a-workspace-made-of-rows), [10 to 13](../docs/22-the-story-so-far.md#10-to-13-december-the-drafts-land-and-hostile-readers)).

<br clear="right">

<a href="../docs/gallery/team-and-ai.md#how-hard-work-gets-checked"><img align="right" width="176" height="110" src="../docs/gallery/thumbs/overlapping-checkers.gif" alt="Six steps and six checkers, each covering two neighbouring steps, one from scratch and one who knows the history."></a>

**Hard work is checked by overlapping agents.** Nobody grades their own homework: answer keys are written by someone else and sealed by hash before anyone builds. Each checker gets a different, overlapping set of steps, one starting from scratch and one knowing the history, and the friction between them finds the bugs. For the kernel, the exports and master as a whole, the checkers come from different model families. Every check must fail once, on a deliberate mistake, before it counts; done means opened in the real tool with every checked value matching; and holds are answers. [How we work](../docs/03-how-we-work.md) lists the catches, and [the story so far](../docs/22-the-story-so-far.md#the-mistakes-we-kept) keeps the mistakes.

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [STATUS.md](../STATUS.md) | What exists, what has run and who checked it |  |
| [What went wrong](../testing/usability/what-went-wrong.md) | Five Build-tab gaps found in a minute after 1,502 passing checks, and how the process changed |  |
| [The usability floor](../testing/usability/README.md) | Never less than Tableau or Power BI, never more clicks; measured by a probe, not a screenshot | [Studio](studio.md) |
| [The reference kernel](../kernel/README.md) | The gate and the store in about 1,300 lines of Python and SQLite plus its rules as rows, 381 witness checks, 160 deliberate breaks all caught | [Core](core.md) |
| [Healthcare flagship test](../starters/healthcare-flagship.md) | Pinwheel's claims and three payers, Stage A frozen, over a hundred planted cases | [Enterprise](enterprise.md) |
| [Pinwheel Bench](../docs/15-pinwheel-bench.md) | The flagship as a benchmark for AI data agents | [Enterprise](enterprise.md) |
| [Decision forks](../modules/forks/README.md) | The options weighed before picking one: how far each was tried and which are saved | [Brain Carnival](brain-carnival.md) |
| [The features gallery](../docs/gallery/README.md) | Every feature with its clip |  |
<!-- parts:end -->
