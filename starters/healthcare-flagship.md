# Starter: the healthcare flagship test (the hard road)

**Status:** the deepest worked example in this repository. The inputs are generated (revision r6). The decisions are frozen at revision 1.2, accepted by Codex and Argon ([freeze record](../scenario/FREEZE-stage-a.md)). Its sealed three-way comparison was retired unrun on 18 December, so nothing here was built end to end. Its aims are tested now on [Gearwell](../data/examples/gearwell/README.md) and in Enterprise; the [Enterprise page](../pages/enterprise.md#what-tests-the-flagships-aims-now) maps each one to its test, result and gaps (see also [STATUS.md](../STATUS.md)).

**This starter is shaped differently from the others, on purpose.** Its "sample" is a full invented dataset in [`data/stage-a/`](../data/stage-a/README.md), not a few pasted lines. Its ladder is the four build stages (A to D) in [the Pinwheel world](../docs/02-the-pinwheel-world.md). It isn't one of the spec's section 17 modules; it's the spec's own flagship test (Part 0).

**For:** people who work with health plan or population-health data, and anyone who wants to see DERPYBase put under deliberate pressure: three payers that disagree, retroactive coverage, claim chains, nursing stays and episodes of care.

**One cool thing in ten minutes:** [the tour](../docs/01-the-tour.md), eight invented showcase families whose records break normal logic, and what DERPYBase expects to do with each.

**What it's designed to produce, once built:** member months and cost per member per month, in a Power BI model and a Tableau data source that agree with each other; a restatement report showing what changed and why; a list of everything held, with its reason; and an audit trail from any number back to its source cells. Today you can explore the inputs, trace a member by hand, and ask your AI to explain any rule from the files.

## Paste this into your AI

Upload the repository (on GitHub: the green **Code** button, then **Download ZIP**), or at least `AGENTS.md`, `DERPYBASE-IN-BRIEF.md`, `docs/`, `scenario/freeze-decisions-stage-a.md` and `data/stage-a/inputs/` (especially `rules.csv`).

```
Read DERPYBASE-IN-BRIEF.md and AGENTS.md first. Then walk me through Arthur Penhallow
Senior's November 2024 to February 2025, from the claim files to the stay events: his
hospital transfer under both transfer rules, and his two skilled nursing stays under the
benefit-period and qualifying-stay rules. Name each decision (F-...) and rule (R-...)
involved, and show your working as numbered steps. Episodes of care are stage C and not yet
specified, so don't invent episode rules; say where they would come in. Keep status words
exact: the decisions are frozen (revision 1.2), the answer key is written and sealed, and nothing has yet run end to end through the BI tools. The
rule this test must keep: every planted case ends up handled, held with a reason, or failed
at a named step, and none silently vanishes. Use only the files I've given you; don't search
the web.
```

More prompts are in [the NotebookLM guide](../docs/notebooklm/prompts.md). They work in any assistant.

## Where to go from here

- [The Pinwheel world](../docs/02-the-pinwheel-world.md), then [reading the data](../docs/04-reading-the-data.md).
- [How the team works, and how it checks itself](../docs/03-how-we-work.md), including the mistakes round one of team validation caught.
- Building against the data? Please honour the blind-build rule in [`data/stage-a/`](../data/stage-a/README.md).
