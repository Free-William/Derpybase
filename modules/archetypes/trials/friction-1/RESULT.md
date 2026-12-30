# Friction trial 1: one PR, default reviewer vs seven archetype cards

**Setup.** One model (Sonnet) for all eight arms, each a fresh agent with only its card and the same PR (`artifact.md`), capped at four points. Eight planted issues were sealed before any arm ran (`planted.sha256`, commit 71abeb3). The PR is a code change, so it is on-field for Rivet, Wick and Patch and off-field for Ember, Bramble, Skye and Chorus. Scored by the author against `planted.csv` (results.csv).

**Result (observed).**
- Default reviewer: 4 of 8 (access, phone dissent, double total, CSV quoting). It missed the removed nightly report (F1), the silent change in what `status` means (F3), the hover-only button (F6) and the rival reading of the need (F7).
- The archetypes together caught all four that the default missed. F7 came only from Bramble, and F6 only from Skye, Ember and Chorus.
- Every archetype added at least one planted issue the default lacked (bar in axes.csv: met). Off-field archetypes did as well as on-field ones: Ember and Chorus scored 6, Rivet 5.5, Wick 4.
- Each lens showed in its points: Wick on tracing and a one-pass-cursor edge, Rivet on NULL and size tests, Patch on the TOTAL row being read back as a member, Bramble on a chapter-scoped export.

**Limits (say these with the number).**
- Contaminated: the same author wrote the planted issues and the off-field moves, and some moves point at a planted issue (Chorus asks about objections, Ember about who finds out last). Trial 2 needs planted issues from another family, sealed before they see the cards.
- The four-point cap favours arms that pack several issues into one line, and the archetypes did this more than the default.
- One model, one artifact, one run, one scorer. No blind judge yet.
