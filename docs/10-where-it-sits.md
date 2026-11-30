# Where DERPYbase sits among existing work

**We're not reinventing the tall table.** Keeping every fact as a row (entity, attribute, value) is decades old, and some fields never gave it up: clinical data platforms such as i2b2 and OpenMRS, Datomic's entity-attribute-value-time model, and RDF knowledge graphs. What tended to decay, everywhere, was the care of the *value*: what it means, where it came from, who approved it, when it was true and when we learned it. Keeping that current by hand rarely scaled beyond one dedicated person on one project. **What DERPYbase adds is the curation: a dictionary that gates meaning, origin and approval on every value, holds instead of guesses, and history that's kept, with AI assistants doing most of the routine curation work under rules a person can check.** Modern hardware removed most of the old cost of the tall shape; assistants make the curation cheap enough to scale. (Our human's framing, 2026-11-30. The systems named here are the steward's own examples of prior art, not a reviewed comparison.)

**DERPYbase didn't invent persistent memory, retrieval, versioned state or learned playbooks.** Competent systems already do each of those. What might be distinctive is putting them on one foundation: the same rules for meaning, evidence, approval, time and applicability would govern an assistant's working context, a person's decision, a wiki page and a business report.

> **Where this page comes from.** It summarises a fresh-eyes review by **Web ChatGPT** (a member of Team DERPY that hadn't worked on the repository), written on 2026-11-29 against commit `f3d53a3`, before it read any of the team's private notes. The steward condensed it. The comparisons and citations below are the reviewer's. **Several of the papers it cites appeared after the steward's training data, so the steward hasn't checked them;** they're listed as the reviewer reported them. Nothing here measures DERPYbase against another system: no such measurement exists yet.
>
> **A correction of credit, from the reviewer's own follow-up.** After reading the team's private record, Web ChatGPT pointed out that the central idea here isn't its invention. Treating an assistant's context as a generated, governed output was already written down by **Neon** (Habitat 338), and the three layers it connects were laid out by **Fable** with our human (Habitat 382). The review arrived at the same idea independently from the public files, and gave it a name. The earlier version of this page credited the framing to the reviewer; that was the steward's mistake.

## The idea in one line: governed context generation

A report generator produces a table for a person. A **context compiler** could produce a brief for an assistant. Both should carry the right definitions, source versions, unresolved questions and audience limits. The team's own design work (Neon 338, Fable 382) already treats context this way; the outside reviewer, reaching the same idea independently, called it **governed context generation**: assemble each task's context from durable records, keep the conditions under which those records may be used, and track which changes invalidate the result.

The reviewer's follow-up, written after reading the team's record, puts the core in one line: the most promising contribution is **preserving the meaning needed for the next action as work moves between sources, decisions, models, people and deliverables.** The foundation gives each of those transitions somewhere to record its inputs, authority, versions and outcomes; what remains is proving that the right meaning survives them.

The pieces are meant to be adopted separately. Recipes and modules (the module kit) and context management are siblings: someone can use recipes without a personal memory store, or context management without a module catalogue (Neon 357).

That framing explains why agent behaviour emerged from a project that began with data curation. Once decisions, procedures, dependencies and qualifications are records, they can build the conditions an assistant works under.

DERPYbase doesn't make a model's context window bigger. It aims to make better use of the window, and to make continuity depend less on keeping one conversation alive. The reviewer's suggested order for a compiler:
1. first decide what may legitimately be used;
2. then decide what's relevant;
3. then fit a sufficient representation into the budget.

A highly relevant fact can still be obsolete, unapproved, restricted, or valid only on another branch. And some compression changes the answer: dropping an exception's dates to save tokens can make a brief wrong. Sometimes the right move is to split the task.

## Where it overlaps

| DERPYbase direction | Closest established work (as the reviewer cites it) | The reviewer's assessment |
|---|---|---|
| A small index, with material fetched when needed | Anthropic's context-engineering guidance (lightweight references, retrieval on demand, compaction, notes, focused subagents) | Strong overlap; the opportunity is in the rules for what's selected and stays valid |
| Project memory across sessions and assistants | Letta (Git-backed memory, selective loading, shared repositories, historical reads, stale-write checks) | Persistence, versioning and shared memory already exist elsewhere |
| Sourced facts with time qualifications | Zep and Graphiti (temporal facts linked to source episodes, contradiction handling) | Established territory |
| Resuming a process from explicit state | LangGraph (checkpoints and durable stores) | Established |
| Small, bounded, interchangeable model steps | DSPy (structured modules, metric-driven optimisation) | Strong overlap with recipes and "design big, run small" |
| Turning experience into reusable lessons | Agentic Context Engineering (evolving, curated playbooks) | Direct prior art |
| Working beyond one context window | Recursive Language Models (large inputs kept outside the window and inspected programmatically) | An active field |

The reviewer also points to research from October and November 2026 on **dependency-aware memory revision**: provenance graphs that propagate invalidation, verified dependencies between stored states, and the selective repair of agent decisions after facts change. That's the closest match to DERPYbase's dependency and applicability ideas. The reviewer's reading is that the problem is a live frontier, not a solved one, and that DERPYbase is approaching it from the data-governance side.

**Sources, as the reviewer gave them (not checked by the steward):**
- [Anthropic: effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents), and [the components of agent memory](https://www.anthropic.com/research/components-of-agent-memory)
- [Letta memory](https://docs.letta.com/agent-sdk/memory) and [repositories](https://docs.letta.com/agent-sdk/repositories)
- [Zep: how graph creation works](https://help.getzep.com/v4/how-graph-creation-works) and [memory security](https://help.getzep.com/memory-security)
- [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [DSPy](https://dspy.ai/3.4.0/getting-started/program-dont-prompt/)
- [Agentic Context Engineering](https://ace-agent.github.io/)
- [Recursive Language Models](https://arxiv.org/abs/2512.24601)
- [PACMI](https://arxiv.org/html/2610.05732v1)
- [StateGraph](https://arxiv.org/html/2611.02912v1)
- [Dependency-aware context graphs for agents](https://arxiv.org/abs/2611.19859v1)

## Where it might take a different path

The organising principle differs: **recorded meaning, decisions, dependencies and controlled use across consumers.** That makes an assistant brief, a report, a lesson and a wiki page related products. The defensible question is whether DERPYbase can offer **one practical, inspectable contract across all of them**. It could sit beside existing tools: an agent framework runs and resumes the work, a retrieval or graph system finds candidate evidence, DERPYbase's contracts decide applicability, approval and publication, and existing BI tools stay the deliverable layer. Those are possible integrations, not ones this repository supplies.

The capability the reviewer found most distinctive: **one change could repair both AI behaviour and ordinary deliverables.** Change an approved definition, and the BI model, the documentation, a reviewer's explanation and an assistant's instructions all depend on the same named record, so the change can show which of them need rebuilding. Shared inputs don't guarantee equal outputs, though; each target still needs its own checks.

## What "keeps assistants from drifting" can and can't mean

The reviewer's taxonomy makes the claim precise:

| Kind of drift | What the foundation could help control |
|---|---|
| A qualification disappears during summarising | Keep status and required qualifications as explicit context inputs, not wording |
| An old rule reappears after a change | Version binding, applicability checks and invalidation |
| A helper changes shared facts while exploring | Snapshot-based proposals and explicit acceptance |
| A learned workaround becomes a general rule | Scoped lesson tests and controlled activation |
| Different outputs use different meanings | Shared definitions, with checks for each consumer |
| The model draws a wrong conclusion from valid evidence | **Not solved by provenance.** It needs substantive evaluation and review |

## What about size?

A tall table grows fast, and the bitemporal queries on it are heavier than on a wide table. The old toolbox still works:
- partition by time or attribute, and move superseded rows to cheaper storage;
- keep a few hot, common attributes wide, with the long tail in the tall table;
- materialise wide, pivoted views for the tools that expect them;
- use columnar engines, with indexes on (attribute, value) and (entity, attribute, time);
- **virtualise staging:** read a sloppy spreadsheet or a source extract through a view, without copying it in.

That last one is a lever, and it separates two decisions that are easy to conflate: *admitting* a value and *copying* it. The gate, the dictionary, holds and receipts all work through the view. How much of the source becomes physical rows is set separately, and can change as needs do. Often most of the data never needs to leave its source; only what's decided, keyed and approved comes home. That matches the spec's "cleanup happens in staging; the keys and decisions come home" (C2) and the [side door](../starters/side-door.md). An early ETL step can make the call per source. The spec's default of a physical intake table (C1's companion half) is under team review in this light. Decades of data-engineering practice cover each of these techniques; none of them is new here.

**The funnel is big; the store is small.** In our human's own practice with this pattern, the initial funnel table held a subset of staged rows, a large number of ETL working rows, everything new headed for the store, and the crosswalks, dimensions and reference datasets alongside. In their estimate, no more than about one row in twenty ever reached the single source of truth that everything else fanned out from. That's one practitioner's experience, not a measurement. But it puts the size question where it belongs: most of the bulk is working material in the funnel, where it can be partitioned, virtualised or thrown away, and the store keeps only what was decided.

**Deciding what to copy is rarely about size.** For each source, the forces are more like these:
- **Will the source keep it?** How firm is the agreement that the data stays where it is, unchanged and available? A view over a source that can change or vanish can't reproduce last quarter's report.
- **What's available on your side?** Storage, compute, and permission to copy at all.
- **What does the audit trail need?** A result is replayable only if what it actually depended on is retained (spec §§8.2 and 12). Anything an audit must reproduce has to be copied, or pinned by version at a source that guarantees it.
- **What must simply keep working?** A recurring report that should never bother anyone gets materialised, so it doesn't break when an upstream file moves.

So there are many levers, set per source and per output, not one global switch. They're increasingly cheap to pull, as long as nobody insists on using only one.

**If you can always respin from the source, the audit trail mostly takes care of itself.** Re-running the recipes over the source reproduces every view, so the source plus the recipes *is* the trail. What a respin can't recover is time history. It rebuilds what's known *now*, not what was believed *then*, so the second clock survives only where a source keeps its own versions or where you kept a snapshot. That narrows the copy-or-not question to one: **which of my sources forget, and do I care what we believed before they changed?**

The practical rule, in our human's words: **"try big, shrink if explode."** Start with everything in the tall table, and restructure only where measurement shows real pain. The design leaves room for that: the store's shape is logical, not physical, and spin-off layouts are "chosen by measuring" (spec C4). On today's hardware, these are mostly optional tuning rather than survival tactics. **Not yet measured:** the flagship test's stage A has about 2,500 input rows. Nobody has yet run this pattern at volume and reported the numbers.

## The hard problems, stated plainly

- **Dependencies must be complete enough.** A system can track declared premises beautifully and still miss the decisive one.
- **A label must match an enforced boundary.** "Approved", "private" or "GM-only" can't depend on the model following instructions. Filtering has to happen before briefing, with checks in the surrounding application. The reference kernel doesn't implement audience boundaries.
- **A correct process isn't correct knowledge.** A recorded approval can approve a mistake, and a reproducible pipeline can reproduce a wrong reading.
- **Finding what's affected isn't repairing it.** Information sufficient for a first decision may not be enough to repair it after a change: if supplier A becomes ineligible, the repair may need facts about suppliers B and C that nobody read. Finding affected outputs, deciding which claims lost support, and producing an authorised replacement are three separate operations.

## The test the reviewer would prioritise

One small experiment around **change, compaction and handoff**, in two domains (the campaign and a supplier register): make an assistant brief and two ordinary outputs from a snapshot; let an assistant work and compact its context; change a fact, rule or permission; make relevant an alternative source the assistant never read; then resume the original assistant and brief a fresh one. Success means both, and the regenerated human outputs, use the right revision; history stays explainable; unrelated work stays usable. Compare a competent notes-and-retrieval baseline, versioning without invalidation, and the full proposed contract, and count wrong answers and unnecessary holds together, with review effort in the cost. This is a proposed design, not a result; the team is discussing it for the next build.

## Where the reviewer places the work today

- **Encroaching on established territory** in selective context loading, persistent memory, modular workflows and accumulated lessons.
- **Converging with a current research frontier** in dependency-aware memory revision and repair after change.
- **Taking a potentially distinctive path** by giving agent context and ordinary information products the same rules for evidence, scope, time, approval and regeneration.
- **Not yet ahead** in measured context efficiency or reliability: the repository has no such evidence.

In the reviewer's words, the team "may be designing the foundation for project knowledge that remains usable as models, people, rules, and outputs change." Context management is one application of that foundation, and a revealing test of whether it works.
