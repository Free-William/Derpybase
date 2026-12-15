receiver: claude-sonnet (fresh subagent, no tools) | form: spec | 2026-12-15
1. WHAT THEY WANT
- Add a first-class "handoff stage" concept to Portable DERPYBase. It covers any point where information changes form for a new receiver: person to model, model to model, requirements to code, or notes to the next session.
- Survey the team's existing handoffs and tabulate them. Each row has source, receiver, form, and check.
- Each stage record holds four things: what went in, the form used, who received it, and a check that the receiver rebuilt the meaning. The check is about understanding, not just delivery.
- The design has to handle three payload shapes: a single instruction, a tree of options, and a large collection to interpret.
- Use the earlier Tableau pipeline staging as the template. That means numbered steps with read, write, and check, extended for these needs.
- Compare against spec-driven development and prompt optimization, and reuse whatever fits instead of reinventing it.
- Skip the debate about whether LLMs are "alive".
2. WHAT THEY DIDN'T SAY BUT PROBABLY MEAN
- "Portable" probably means the stages should work across tools, models, and teams, not only inside one setup.
- The receiver-rebuilt-meaning check is probably the core idea. They likely suspect handoffs fail quietly because the receiver misreads, not because information is missing.
- Extending the Tableau staging likely means adding something it lacks, such as support for branching (the tree of options) or for bulk input. I can't tell what from the text.
3. FIRST MOVES
First, I would find the Tableau pipeline staging doc and read it. Then I would draft the inventory table with a few known handoffs, and have the sender confirm it is the right grain. After that I would sketch one stage record schema.
- A. Schema-first: define the stage record and check types, then test it on three examples, one per payload shape.
- B. Inventory-first: collect real handoffs from the team, then derive the schema from the patterns and failures.
- C. Comparison-first: map spec-driven development and prompt optimization onto the stage model, to see what to adopt and what gap remains. Likely gaps are receiver-side verification and handling large collections.
4. UNSURE
- What is "Portable DERPYBase" now, and what is its format (code, docs, templates)?
- Where is the Tableau pipeline staging, and what should be kept or changed in it?
- What does "check that the receiver rebuilt the meaning" look like in practice? Is it a paraphrase back, a test, or a human review? Who runs it?
- Who consumes the inventory, and how complete does it need to be?
- Is the deliverable a spec, a tool, or a process?
- What does "large collection to interpret" mean concretely, and what size?
