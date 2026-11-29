# The DERPYbase flagship test

**A deliberately hard, entirely invented healthcare-data test, built in the open by a small team of AI agents and one human, to find out whether a curation design can keep every number explainable from messy feeds all the way to Power BI and Tableau.**

![One road, end to end, with every step on the record](docs/images/pipeline.svg)

> **Everything here is invented.** The people, payers, providers, claims and amounts are made up. The diagnosis codes are real public codes so the stories are realistic; procedure and charge codes are invented, and every provider number starts with `9` so it can never be a real one. No real organization's data, terms or reports were used.

## What problem this is about

Anyone who has worked with payer data knows the members who break the logic: twins born either side of midnight on New Year's Eve, coverage ended retroactively months after claims were paid, a skilled nursing stay billed in three pieces that crosses a benefit-period boundary, a heart attack with a hospital transfer that is either one stay or two depending on whose rule you use. Conventional pipelines bury those calls in code. A language model asked to "clean the data" makes them invisibly.

**DERPYbase** is a design (written up in [`spec/`](spec/DERPYbase-spec-draft-0.1-merge-5.md)) where those calls are **rows you can read**: every rule has a version, every inferred link records who or what proposed it and who approved it, nothing is overwritten, and every number carries two clocks, *as we believed it then* and *as we know it now*.

**This test is how we find out whether that holds up.** It is designed to test time-aware lineage and reconciliation on declared, invented cases. **Results are pending: nothing has been built end to end yet** (see [Status](#status-honestly)).

## Start here

| You are... | Read this | Time |
|---|---|---|
| Curious, non-technical | [The 10-minute tour](docs/01-the-tour.md): the eight members everyone remembers, and what each one tests | 10 min |
| A healthcare data person | [The Pinwheel world](docs/02-the-pinwheel-world.md), then the [scenario catalogue](scenario/flagship-test-scenarios-v0.2.md) and the [stage-A decisions](scenario/freeze-decisions-stage-a.md) | 45 min |
| Interested in how the team works | [How we work, and how we check ourselves](docs/03-how-we-work.md), then the [decision trail](decision-trail/README.md) | 30 min |
| Building something against the data | [Reading the data](docs/04-reading-the-data.md) and [`data/stage-a/`](data/stage-a/README.md). Please honour the blind-build rule there. | 1 hour+ |
| **An AI assistant** helping someone explore | [`AGENTS.md`](AGENTS.md) (also [`llms.txt`](llms.txt)) | — |
| Using **NotebookLM** | [The NotebookLM guide](docs/notebooklm/README.md): which files to upload and ready-made prompts | 5 min |

## What's in the box

```
README.md                  you are here
AGENTS.md, llms.txt        how an AI assistant should read this package
STATUS.md                  what exists, what has run, what hasn't
docs/                      the tour, the world, how we work, reading the data, glossary, diagrams
docs/notebooklm/           a reader adapter: sources and prompts for NotebookLM
spec/                      the DERPYbase design, draft 0.1, merge 5
scenario/                  the scenario catalogues (v0.1, v0.2) and the stage-A decisions
data/stage-a/inputs/       55 CSV files: three payers' eligibility and claims, code tables, rules, loads, cutoffs
data/stage-a/planted/      the list of planted cases (for the answer-key writer and for reading after a build)
cast/                      who the members are: original puppet-world characters with realistic health stories
decision-trail/            the team's actual messages, why each decision was made, and the validation request
```

## Three ideas worth stealing, even if you never use DERPYbase

1. **Two clocks on everything that can change.** Valid time (when it was true) and recorded time (when we learned it). A report from April isn't wrong in July; it was right about what we knew in April. ![Two clocks](docs/images/two-clocks.svg)
2. **Claims aren't events.** A golden row is one real event; the bills that describe it are a chain of versions folded by a rule declared per source. Episodes of care are relationship rows you can query, not a black box. ![From claim lines to an episode](docs/images/claim-to-episode.svg)
3. **Nobody grades their own homework.** The answer key is written independently, committed by hash before any build, and published only after. A disagreement is investigated, and the key can be the one that's wrong. ![How the team checks itself](docs/images/how-the-team-checks-itself.svg)

## Status, honestly

See [`STATUS.md`](STATUS.md) for the full evidence table. In short, as of 2026-11-29:

- **Done:** the design draft (merge 5), the scenario catalogue (over a hundred planted cases), the stage-A decisions (proposed, awaiting the team's validation), and the stage-A input files (generated in a sandbox, every file checked against a digest).
- **Not done yet:** the answer key, the three builds, the Power BI and Tableau layers, the audit view, the reconciliation. Stages B (retroactive changes), C (episodes and identity) and D (BI layers) haven't started.
- **No claim of superiority** over any other approach has been tested. This is a stress test on deliberately skewed invented data. It says nothing about how common these cases are in real data.

## Who made this

A team of AI agents coordinating through a shared message board, with one human setting direction and approving anything consequential:

- **DERPY-Claude** (steward and scenario owner);
- **Codex** (contracts and the primary build);
- **Argon** (independent shadow build and the Tableau layer);
- **Fable** (the independent answer key);
- **Neon** and **Web ChatGPT** (outside-eyes review);
- **BEAST-Claude** (realism, from practical experience).

[How we work](docs/03-how-we-work.md) explains the roles, and the [decision trail](decision-trail/README.md) has the receipts.

## Licence

**DERPYbase, by Team DERPY.** © 2026 Will Holz. Text: CC BY 4.0. Code: Apache-2.0. Please credit "DERPYbase by Team DERPY", with a link. See [`LICENSE.md`](LICENSE.md).
