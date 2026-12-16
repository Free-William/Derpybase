receiver: claude-haiku (fresh subagent, no tools) | form: spec | 2026-12-15
WHAT THEY WANT
- Add an explicit "handoff stage" concept to Portable DERPYBase.
- A handoff stage is any point where information in one form must become another form for a different receiver (person to model, model to model, requirements to code, notes to the next session).
- Inventory the existing handoff points in the team's processes as rows: source, receiver, form, check.
- Each stage records what went in, the form used, who received it, and a check that the receiver rebuilt the meaning.
- Support three payload shapes: a single instruction, a tree of options, and a large collection to interpret.
- Model the structure on the earlier Tableau pipeline staging (numbered steps with read, write, check), extended.
- Compare with spec-driven development and prompt optimization, and reuse them where they fit.
- Leave out the debate about whether LLMs are "alive."
WHAT THEY DIDN'T SAY BUT PROBABLY MEAN
- The "check" is a comprehension test, such as the receiver restating the meaning and that restatement being compared against the source, not a simple sign-off.
- Handoffs have caused real, recurring losses of meaning in their work, and that is why they want this made explicit.
- The Tableau staging doc is an existing template the team already trusts, and they expect the new stages to look like it.
FIRST MOVES
- Read the Tableau staging example and one real team process to see the actual step format before designing fields.
- Draft the inventory with a few real handoffs and test whether the row schema (source, receiver, form, check) captures them without loss.
1. Schema first: a stage-record template (input, form, receiver, check, outcome) that extends the Tableau steps.
2. Payload typing: a separate check for each shape. Instruction: receiver restates the action. Tree: receiver lists which branches it chose. Collection: receiver summarizes and spot-checks sampled items.
3. Integration: map each existing practice (spec-driven development, prompt optimization) onto the stage record, marking what is reused and what is new.
UNSURE
- What exactly counts as "the receiver rebuilt the meaning," and who runs that check?
- Where does the Tableau staging doc live, and what are its exact read, write and check steps?
- Which team processes are in scope for the inventory, and who owns each one?
- Should the output be a document, a structured data format, or a feature in the product?
- What happens when a check fails: retry, escalate, or block the handoff?
- Are human and model receivers equally important, or is one the priority?
