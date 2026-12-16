receiver: claude-sonnet (fresh subagent, no tools) | form: packet-trail | 2026-12-15
1. BRANCHES
- A. Correction-trail payload test: send a fresh receiver the say-back plus Will's corrections (e19/e22/e23 style) and compare rebuild against raw words.
- B. Thought packet as a seed: give a receiver only a packet (question, pull, confidence, open branches, taste) and see whether it continues the exploration sensibly.
- C. Conversation-to-elements decomposition: convert a human conversation into typed elements (claim, sayback, correction, pick) and test whether an AI can follow and branch from it.
2. WALK (branch A, since Will picked it first and the t1 results make it cheap to test)
Step 1: Take the c1 raw messages that were hardest to land. The record doesn't say which, so I'd choose the ones nearest the 88% map result. Build three payload variants: raw only, raw plus a trail, and trail only. The trail would be the receiver's say-back, Will's correction (like e23 fixing e21), and the revised say-back. Send each to fresh receivers and score against the sealed key. Also run the taste checks: does the receiver retell the journey, and does it branch somewhere sensible that isn't in the record?
Expected: raw plus trail scores about as high as raw (92-100%) and retells the journey better. Trail only should beat the 44% spec, because corrections carry the sender's boundaries. Raw is already near ceiling, so the score gain will be small. The measurable gain should be in journey fidelity and in branching.
Step 2: Run the same comparison on a fuzzier thought, such as a tree or a collection, where raw words may not hold up.
What would change the plan: If trail-only drops to spec-like scores or flips receivers into builder mode, the trail only works as an addition to raw words, and I'd switch to branch B and test whether packets give the same lift. If the trail adds nothing even on fuzzy thoughts, scoring on end points is too coarse, and I'd put the effort into the journey-retelling grader first. If raw stays at ceiling everywhere, the test isn't hard enough.
3. NEED
- Which messages or thoughts in c1 were hardest to land, or were not tested in t1 at all.
- Whether the sealed key and scoring rubric from t1 can be reused, and how journey retelling and sensible branching are scored.
- Which receivers are available, for example whether more than one model family can be used.
- Will's answer on whether self-directed means picking goals or only paths.
