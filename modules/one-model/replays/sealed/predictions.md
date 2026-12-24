# Sealed predictions (Claude cloud thread, 2026-12-24, before any replay ran)
- Arm A (one naive Sonnet agent, plain "review this change"): catches about 25% of the 21 ground-truth items; best on R2 (bool) and R4 b/e (missing permission checks); worst on R1 (diff-parser edge bytes) and R5a (a test outside the diff).
- Arm B (same agent + the lone-model habits card): about 40%. Gain comes from "test the test", "run what was skipped", "smallest counterexample" and "check every promise of the ask".
- Neither arm reaches the team (100% by construction: the items are what another family caught). Under 0.10 gain from the card = the card is not worth its words for review work; drop or rewrite those rows.
- Addendum before any run: R1 and R3 are in-sample (their lessons shaped card rows "smallest breaking input" and "which source is this row from"); R2, R4, R5 are held out. Report the two groups apart; only the held-out gain counts.
