<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Core](core.md) | [Studio](studio.md) | [AI improvement](ai.md) | [Portable](portable.md) | [Connect](connect.md) | [Playground](playground.md) | **Proof** | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# Proof

**Every claim climbs only as far as its evidence.** [STATUS.md](../STATUS.md) says what exists, what has run and who checked it. Every check must fail once, on a deliberate mistake, before it counts.

**What an outside reader reproduced.** Two fresh-context readers, one with the repository only and one with the team folder too, were given the same eight questions and the pinned commit 2e86ab1c. Both re-ran the kernel (20 tests, 145 checks), its 47 deliberate breaks (all caught), the Stage A pipeline (byte-identical output) and the core-line gate. Their own picks for what is worth noticing: mutation-tested checks everywhere, hash-sealed reproducibility, and [decision forks](../modules/forks/README.md).

**What went wrong, kept in the open.** After 1,502 passing browser checks, a gamer check and three practitioner reviews, Will found five basic gaps in Studio's Build tab in his first minute. [What went wrong](../testing/usability/what-went-wrong.md) says why the process missed them and how it changed: a measuring probe, a Tableau-shaped control page and a parity gate. The flagship's first three-way comparison hasn't run, so there is no flagship result yet.

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [STATUS.md](../STATUS.md) | What exists, what has run and who checked it |  |
| [What went wrong](../testing/usability/what-went-wrong.md) | Five Build-tab gaps found in a minute after 1,502 passing checks, and how the process changed |  |
| [The usability floor](../testing/usability/README.md) | Never less than Tableau or Power BI, never more clicks; measured by a probe, not a screenshot | [Studio](studio.md) |
| [The reference kernel](../kernel/README.md) | The gate and the store in about 650 lines of Python and SQLite, 145 witness checks, 47 deliberate breaks all caught | [Core](core.md), [Portable](portable.md) |
| [Healthcare flagship test](../starters/healthcare-flagship.md) | Pinwheel's claims and three payers, Stage A frozen, over a hundred planted cases |  |
| [Pinwheel Bench](../docs/15-pinwheel-bench.md) | The flagship as a benchmark for AI data agents |  |
| [Decision forks](../modules/forks/README.md) | The options weighed before picking one: how far each was tried and which are saved | [AI improvement](ai.md) |
| [The features gallery](../docs/gallery/README.md) | Every feature with its clip |  |
<!-- parts:end -->
