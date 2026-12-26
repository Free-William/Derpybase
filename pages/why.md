<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | [Core](core.md) | [Brain Carnival](brain-carnival.md) | [Derpish](derpish.md) | [Studio](studio.md) | [Enterprise](enterprise.md) | [Proof](proof.md) | **Why** | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# Why we made these calls

Every big choice here was made on purpose, and most of them go against what's usual. Each call below says what we decided, why, and where you can check it.

**One tall table, not a schema per use.** Every fact, rule and decision is a row with its origin, two clocks and its approval. Stars, wide tables and BI models are drawn from it and can be rebuilt. The pattern is old (an EAV-style store with good curation); what's new is making it automatic and checkable. *Why:* the meaning travels with the data, so a correction or a disagreement never gets lost in a copy. [Design ideas](../docs/06-design-ideas.md), [where it sits](../docs/10-where-it-sits.md).

**Hold, don't guess.** The gate admits a batch, refuses it whole, or holds what it can't place for a person. *Why:* a confident wrong answer costs more than a visible open question, for people and for AIs. [The kernel](../kernel/README.md).

**Data first, code last, never code alone.** Rules, behaviour and settings are rows wherever rows can do the job, even at a small cost in speed. When code really is needed, the same logic is kept as rows too, with a check that the two agree, and a process document keeps its core points as rows the same way. *Why:* rows explain themselves, read the same in every tool, and can be checked from the database, while logic that lives only in code or prose goes opaque to every later fix and analysis. This site's own menu, parts lists and map are rows ([pages/rows](rows/)).

**The core line falls on dependency, not fanciness.** Anything that needs only the rows, the spec, the standard library and a browser is core. Anything that reaches an outside tool or account is an adapter. *Why:* the core can't break when Tableau or a cloud service changes, and it stays small enough to read. [The core line](../spec/candidate-core-and-modules.md), checked in CI.

**Match Tableau and Power BI to set the floor, then go past them.** Studio is never less capable than they are, and nothing is nested deeper. Beyond that we don't copy them: tall tables, flows and networks go where they can't. *Why:* people shouldn't lose anything by switching, and a free tool has to be the easy choice. [The usability floor](../testing/usability/README.md).

**The process is the bottleneck, not the model.** Everything here was built with models anyone can use today. *Why:* when work goes wrong, a better process fixes more than a bigger model does. So we improve the process first, and when we build models they're small, they're stored as rows, and they only propose. They work alongside the rules, decision tables and rows, not instead of them: where a plain rule settles something, the rule does it. The models fill the gaps rules leave, add useful friction, give context and handle ambiguity, and they're judged on what they turn out to be good at. [The savant](../modules/savant/README.md), [the Brain Carnival in any chat](../docs/07-use-the-ai-workflow-anywhere.md).

**Explore forks instead of waiting.** A risky idea gets a quick try on its own branch, and whatever didn't win is kept, not deleted. *Why:* agents can try several options in the time a person tries one, and the option a person later prefers is often one that was set aside. [Decision forks](../modules/forks/README.md).

**Nobody grades their own homework.** Answer keys are written by someone else and sealed by hash before anyone builds. A check counts only once it has caught a deliberate break, and different model families check each other. *Why:* a check that never failed hasn't shown it can stop anything. [How hard work gets checked](../docs/03-how-we-work.md).

**Keep the results that went against us.** The round where the code-size claim didn't hold up, the blind test the savant failed, and the minute where a person found what 1,502 checks missed all stay in the repository. *Why:* you can only trust the wins if you can see the losses. [Blind blends](../apps/rowapp/blind2/RESULTS.md), [what went wrong](../testing/usability/what-went-wrong.md).

**A few characters, not endless agents.** The team is a small set of communities whose characters grow and travel, plus a village of small local models that go first. *Why:* nobody needs infinitely scaling agents, and small local models doing real work is the greener path. [Green Derpy](../docs/30-green-derpy.md).

**Free, with an easy way out.** *Why:* nobody, from a school or nonprofit to a big company, should have to keep paying to rebuild the same tools, and nobody should be trapped in ours. Everything exports to the formats people already use.

## Where this is going

**Free tools that work, so nobody has to keep rebuilding the same things.** The aim is that every school, university and nonprofit can have something better than the BI tool it pays for, at no cost, with an easy way off that tool and full compatibility for as long as it stays. Designing for them produces every piece anyone else needs, so it's for small businesses and public agencies too. The floor we build to is never less than they do and never more clicks to reach it ([the usability floor](../testing/usability/README.md)).

**One kind of tool at a time.** BI comes first, Tableau and then Power BI: match what they do to set the bar, then go where they don't, into tall tables, flows and networks. Every module either blends with what you already run or fills a gap. Analytics and data mining are next.

**Data first, code last, never code alone.** Rules, behaviour and settings are rows wherever rows can do the job, and code is the last resort for what's left. Even then the code is never the only copy: the same logic sits beside it as rows (Derpish next to the Python), held equal by a check, so it can still be explained, queried and replaced like data. Rows explain themselves, read the same in every tool and can be checked from the database. The same holds for complex process documents: a document is fine, as long as the same core information also lives as rows that can reproduce its salient points without loss. Code or prose alone can hide a problem that the data never shows. Needing code should be a reason to improve the architecture underneath; code with no data backend that can reproduce it is the timeline the field drifted into, and we want to catch up with the timelines that always kept code and data together. Much of the work is adding that connective tissue between code, documents and data, using the code and documents themselves as the source. We are not replacing code: we are curating the building blocks, so any code we need always has what it needs, and newer code ideas aren't held back by older requirements. When the two are close we take rows, even at a small cost in speed.

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [The reference kernel](../kernel/README.md) | The gate and the store in about 1,300 lines of Python and SQLite plus its rules as rows, 359 witness checks, 150 deliberate breaks all caught | [Core](core.md) |
| [Decision forks](../modules/forks/README.md) | The options weighed before picking one: how far each was tried and which are saved | [Brain Carnival](brain-carnival.md) |
| [The usability floor](../testing/usability/README.md) | Never less than Tableau or Power BI, never more clicks; measured by a probe, not a screenshot | [Studio](studio.md) |
| [The semantic layer savant](../modules/savant/README.md) | A small model stored as rows that works beside the rules: it fills the gaps they leave in a warehouse's semantic layer and proposes rows for a person or a rule to approve | [Core](core.md), [Enterprise](enterprise.md) |
| [The Brain Carnival in any chat](../docs/07-use-the-ai-workflow-anywhere.md) | The same habits in any chat, with no software at all | [Brain Carnival](brain-carnival.md) |
| [Green Derpy](../modules/green/README.md) | Compute, energy, carbon and water as rows, and a ledger anyone can check | [Brain Carnival](brain-carnival.md) |
<!-- parts:end -->
