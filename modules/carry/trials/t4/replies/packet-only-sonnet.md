receiver: claude-sonnet (fresh subagent, no tools) | form: packet (no trail) | 2026-12-15
1. BRANCHES
- A. Correction trails as payload: send a receiver the sequence of "I thought X, no, Y" edits rather than the end state, and test whether it reconstructs the fuzzy thought.
- B. Cross-family graders: have receivers from different model families (and a human) do the retell/branch check, so the "taste" test doesn't depend on one family's quirks.
- C. Amorphous shapes (tree/collection): test whether a non-linear thought survives transfer when carried as a collection and not a narrative.
2. WALK (Branch A, two steps)
Step 1: Take one fuzzy thought already held in c1 and build three payloads: (a) raw words plus territory map, (b) a correction trail of the same thought, (c) the trail plus the map. Give each to fresh receivers with no spec. Ask each to retell the journey, then continue it for a few steps. Score on the two taste questions. I expect (b) alone to retell the journey well but anchor poorly on the destination, which is where the map should help. I expect (c) to match or beat (a) on branching. The trail should also suppress builder mode, since it contains no spec for the receiver to latch onto.
Step 2: Run a corrupted-trail control. Reorder the corrections, or drop the ones that reversed a decision, and check whether the receiver notices. This tests whether the trail carries the thought or just adds length.
What would change my plan: if (b) lands no better than (a), the trail has no special value and I'd drop it for B or C. If (b) flips receivers into builder mode like the spec did, the cause is the compression, not the format. If the corrupted trail scores the same as the intact one, the receivers are decoding from the raw words and the trail is not doing the work.
3. NEED
- How "88-100%" and "44%" were scored: rubric, who graded, and how many receivers.
- Whether t1's receivers were models only or also people.
- What the Common Tongue round trip is, in a line or two.
- Which of the 22 seams, if any, concern fuzzy or amorphous content.
- Whether "self-directed" has any observed instance in e01-e23, such as a receiver that chose its own goal.
