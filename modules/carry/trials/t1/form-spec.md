SPEC: Handoff stages for Portable DERPYBase

Goal: add an explicit "handoff stage" to the portable product. A handoff stage is any point where information in one form must become another form for a different receiver (person to model, model to model, requirements to code, notes to next session).

Requirements:
1. Inventory existing handoff points in the team's processes and list them as rows (source, receiver, form, check).
2. Each stage records: what went in, the form used, who received it, and a check that the receiver rebuilt the meaning.
3. Support payloads that are a single instruction, a tree of options, or a large collection to interpret.
4. Model it on the earlier Tableau pipeline staging (numbered steps with read, write, check), extended.
5. Compare with current approaches (spec-driven development, prompt optimization) and reuse them where they fit.

Out of scope: debating whether LLMs are "alive".
