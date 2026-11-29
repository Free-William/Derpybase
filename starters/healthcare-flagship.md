# Starter: the healthcare flagship test (the hard road)

**Status:** the deepest worked example in this repository. The inputs are generated; the decisions are proposed and awaiting team validation; nothing has been built end to end yet (see [STATUS.md](../STATUS.md)).

**For:** people who work with health plan or population-health data, and anyone who wants to see DERPYbase under real pressure: three payers that disagree, retroactive coverage, claim chains, nursing stays and episodes of care.

**One cool thing in ten minutes:** [the tour](../docs/01-the-tour.md). Eight invented members whose records break normal logic, and what DERPYbase expects to do with each.

## Paste this into your AI (after uploading the repository, or at least `AGENTS.md`, `DERPYBASE-IN-BRIEF.md`, `docs/` and `scenario/freeze-decisions-stage-a.md`)

```
Read DERPYBASE-IN-BRIEF.md and AGENTS.md first. Then walk me through Arthur Penhallow
Senior's November 2024, from the claim files to the episode of care, naming each decision
(F-...) and rule (R-...) involved. Keep status words exact: the decisions are proposed, and
nothing has been built end to end. Show your working as numbered steps.
```

More prompts are in [the NotebookLM guide](../docs/notebooklm/prompts.md). They work in any assistant.

## The refusal it must keep

Every planted case ends up **handled**, **held with a reason**, or **failed at a named step**. A case that silently vanishes is a failure of the test.

## Where to go from here

- [The Pinwheel world](../docs/02-the-pinwheel-world.md), then [reading the data](../docs/04-reading-the-data.md).
- [How the team works, and how it checks itself](../docs/03-how-we-work.md).
- Building against the data? Please honour the blind-build rule in [`data/stage-a/`](../data/stage-a/README.md).
