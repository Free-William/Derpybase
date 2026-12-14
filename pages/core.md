<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | **Core** | [Studio](studio.md) | [AI improvement](ai.md) | [Portable](portable.md) | [Connect](connect.md) | [Playground](playground.md) | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# The core

**Small on purpose.** Everything is a row in one tall table: each fact, definition, rule, link and decision says where it came from, when it was true, when it was learned, and who or what approved it. A gate admits a batch, holds what it can't place, or refuses it whole; nothing is edited in place, and every view is rebuilt from the rows.

**The test for what's core is dependency, not fanciness.** A piece is core if it needs only the rows, the spec, the language's standard library and a browser ([the core line](../spec/candidate-core-and-modules.md), checked in CI by [tools/core-line](../tools/core-line/README.md)). That's why the semantic layer engine and the viz kit sit here: every semantic-layer element is itself a viz, and Studio, the Selves and the team views all draw with the same kit.

## The module map

Every part as a row, the core and the five offerings as columns. A blue line joins the dots of a part that sits in more than one offering. It's drawn from [the same rows](rows/) as this menu.

<p align="center"><img src="module-map.svg" width="760" alt="The core and five offerings as columns and every part as a row. A dot marks where a part sits; a blue line joins the dots of a part that sits in more than one offering."></p>

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [The reference kernel](../kernel/README.md) | The gate and the store in about 650 lines of Python and SQLite, 146 witness checks, 47 deliberate breaks all caught | [Portable](portable.md) |
| [The spec](../spec/DERPYbase-spec-draft-0.1-merge-5.md) | The whole design, draft 0.1 merge 5; Part 0.1 says which sections a goal needs |  |
| [Semantic layer engine](../docs/12-the-semantic-layer.md) | Planner, relationships, transposing and result states: every architecture joined by keys, no cubes | [Studio](studio.md) |
| [The viz kit](../semantic-layer/ux/viz/) | The default viewer's charts: every semantic-layer element is itself a viz, and Studio, Selves and team views draw with it | [Studio](studio.md) |
| [CSV, JSON lines and SQLite loaders](../modules/data-io/io_core.py) | The standard-library loaders the core needs and nothing more | [Portable](portable.md), [Connect](connect.md) |
| [Row-app engine](../apps/rowapp/README.md) | One shared engine that turns a folder of CSV into a working app | [Playground](playground.md) |
| [Rights](../modules/rights/README.md) | Who may see which rows and columns, enforced by one evaluator and carried out to Tableau and Power BI | [Studio](studio.md) |
<!-- parts:end -->

**Try it:** `cd kernel && python3 test_derpybase_mini.py` runs 21 tests and 146 checks in about two seconds. Then the CLI quick start in [the kernel README](../kernel/README.md) shows a hold, a refusal and an approval.
