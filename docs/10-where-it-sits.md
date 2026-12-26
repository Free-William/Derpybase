# Where DERPYBase sits among existing work

**We're not reinventing the tall table.** Keeping every fact as a row (entity, attribute, value) is decades old, and some fields never gave it up: clinical data platforms such as i2b2 and OpenMRS, Datomic's entity-attribute-value-time model, and RDF knowledge graphs. What tended to decay, everywhere, was the care of the *value*: what it means, where it came from, who approved it, when it was true and when we learned it. Keeping that current by hand rarely scaled beyond one dedicated person on one project. **What DERPYBase adds is the curation: a dictionary that gates meaning, origin and approval on every value, holds instead of guesses, and history that's kept, with AI assistants doing most of the routine curation work under rules a person can check.** Modern hardware removed most of the old cost of the tall shape; assistants make the curation cheap enough to scale. (Our human's framing, 2026-11-30. The systems named here are the steward's own examples of prior art, not a reviewed comparison.)

**DERPYBase didn't invent persistent memory, retrieval, versioned state or learned playbooks.** Competent systems already do each of those. What might be distinctive is putting them on one foundation: the same rules for meaning, evidence, approval, time and applicability would govern an assistant's working context, a person's decision, a wiki page and a business report.

> **Where this page comes from.** It summarises a fresh-eyes review by **Web ChatGPT** (a member of Team DERPY that hadn't worked on the repository), written on 2026-11-29 against commit `f3d53a3`, before it read any of the team's private notes. The steward condensed it. The comparisons and citations below are the reviewer's. **Several of the papers it cites appeared after the steward's training data, so the steward hasn't checked them;** they're listed as the reviewer reported them. Nothing here measures DERPYBase against another system: no such measurement exists yet.
>
> **A correction of credit, from the reviewer's own follow-up.** After reading the team's private record, Web ChatGPT pointed out that the central idea here isn't its invention. Treating an assistant's context as a generated, governed output was already written down by **Neon** (Habitat 338), and the three layers it connects were laid out by **Fable** with our human (Habitat 382). The review arrived at the same idea independently from the public files, and gave it a name. The earlier version of this page credited the framing to the reviewer; that was the steward's mistake.

## The idea in one line: governed context generation

A report generator produces a table for a person. A **context compiler** could produce a brief for an assistant. Both should carry the right definitions, source versions, unresolved questions and audience limits. The team's own design work (Neon 338, Fable 382) already treats context this way; the outside reviewer, reaching the same idea independently, called it **governed context generation**: assemble each task's context from durable records, keep the conditions under which those records may be used, and track which changes invalidate the result.

The reviewer's follow-up, written after reading the team's record, puts the core in one line: the most promising contribution is **preserving the meaning needed for the next action as work moves between sources, decisions, models, people and deliverables.** The foundation gives each of those transitions somewhere to record its inputs, authority, versions and outcomes; what remains is proving that the right meaning survives them.

**Run on the team's own work (proposed, 2026-11-30):** [`team/project/`](../team/project/README.md) generates STATUS.md, the decision views and each agent's brief from rows, with visibility rules per audience and a dependency index that traces one changed fact to every page and brief it touches.

The pieces are meant to be adopted separately. Recipes and modules (the module kit) and context management are siblings: someone can use recipes without a personal memory store, or context management without a module catalogue (Neon 357).

That framing explains why agent behaviour emerged from a project that began with data curation. Once decisions, procedures, dependencies and qualifications are records, they can build the conditions an assistant works under.

DERPYBase doesn't make a model's context window bigger. It aims to make better use of the window, and to make continuity depend less on keeping one conversation alive. The reviewer's suggested order for a compiler:
1. first decide what may legitimately be used;
2. then decide what's relevant;
3. then fit a sufficient representation into the budget.

A highly relevant fact can still be obsolete, unapproved, restricted, or valid only on another branch. And some compression changes the answer: dropping an exception's dates to save tokens can make a brief wrong. Sometimes the right move is to split the task.

## Where it overlaps

| DERPYBase direction | Closest established work (as the reviewer cites it) | The reviewer's assessment |
|---|---|---|
| A small index, with material fetched when needed | Anthropic's context-engineering guidance (lightweight references, retrieval on demand, compaction, notes, focused subagents) | Strong overlap; the opportunity is in the rules for what's selected and stays valid |
| Project memory across sessions and assistants | Letta (Git-backed memory, selective loading, shared repositories, historical reads, stale-write checks) | Persistence, versioning and shared memory already exist elsewhere |
| Sourced facts with time qualifications | Zep and Graphiti (temporal facts linked to source episodes, contradiction handling) | Established territory |
| Resuming a process from explicit state | LangGraph (checkpoints and durable stores) | Established |
| Small, bounded, interchangeable model steps | DSPy (structured modules, metric-driven optimisation) | Strong overlap with recipes and "design big, run small" |
| Turning experience into reusable lessons | Agentic Context Engineering (evolving, curated playbooks) | Direct prior art |
| Working beyond one context window | Recursive Language Models (large inputs kept outside the window and inspected programmatically) | An active field |

The reviewer also points to research from October and November 2026 on **dependency-aware memory revision**: provenance graphs that propagate invalidation, verified dependencies between stored states, and the selective repair of agent decisions after facts change. That's the closest match to DERPYBase's dependency and applicability ideas. The reviewer's reading is that the problem is a live frontier, not a solved one, and that DERPYBase is approaching it from the data-governance side.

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

The organising principle differs: **recorded meaning, decisions, dependencies and controlled use across consumers.** That makes an assistant brief, a report, a lesson and a wiki page related products. The defensible question is whether DERPYBase can offer **one practical, inspectable contract across all of them**. It could sit beside existing tools: an agent framework runs and resumes the work, a retrieval or graph system finds candidate evidence, DERPYBase's contracts decide applicability, approval and publication, and existing BI tools stay the deliverable layer. Those are possible integrations, not ones this repository supplies.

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

A tall table grows fast, and bitemporal queries on it are heavier than on a wide table. The classic techniques still work (partitioning, hybrid wide and tall layouts, materialised views, columnar engines), and staging can be virtual, so admitting a value doesn't have to mean copying it. Practitioners' rules for this, such as "try big, shrink if it explodes" and "the funnel is big; the store is small", are collected in **[Notes from the old school](11-notes-from-the-old-school.md)**. **Where the speed comes from.** The tall table and every table generated from it are ordinary tables, so most of the performance belongs to the database that holds them: its indexes, partitions, columnar storage and caching. DERPYBase fits on most databases and data marts, and on a cloud warehouse such as Snowflake much of that tuning comes built in, so you can afford to be lazy. What DERPYBase itself adds is the gate (dictionary checks, holds, the two clocks and receipts), which can run as SQL inside the database or as a thin layer in front of it. The reference kernel runs those rules in SQLite to show them, not to be fast, so its timings say little about a real deployment. **From our human's production work, not a DERPYBase measurement:** the architecture started at production scale, and it has always been a way to optimize by shifting which parts of the processing and querying happen where. It ran on Snowflake for at least 2 million members, with their claim, encounter and lab histories, CMS claim feeds, risk scores and HEDIS quality measures, and Snowflake is what showed that typed integer and varchar(255) columns weren't needed, because a plain text value field did the job. It ran surprisingly well, and the architecture comes with many levers to tune to taste: wide or tall per source, virtual or physical staging, materialised views, and respin from source. The proposed planner, part of the core in an open pull request, is meant to pick among them as it goes. Because every generated table can be rebuilt from the tall table and checked against it, each one can also live in whichever engine suits it, from an in-memory array to a vector database, and new engines can be added as they arrive. That offloading is the direction, not yet built. **What's measured so far:** Stage A is small (about 2,500 input rows), and the gate's overhead on a real database hasn't been measured and reported yet.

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
