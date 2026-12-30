# Duos pilot 1: 8 ordered duos on the friction-1 PR

**Setup.** One Sonnet agent per duo played both turns (P29 multi-persona event: lead card, then second card editing to a final 4 points). The task and sealed planted list were the same as friction-1 (sha 81e77beb), so the scores line up with the single arms. Protocol: `rows/duo-protocol.csv`. Packets come from `archetypes.py duo LEAD SECOND TASKFILE`.

**Result (observed).**
- Every duo scored 7 or 7.5 of 8. Single cards scored 4 to 6, and the default reviewer scored 4.
- The duos converged: 7 of 8 duos found the same seven issues. The rival reading (F7, "maybe they don't need a full export") survived only partly, in rivet→bramble. In bramble→rivet, Bramble raised it as lead and Rivet's edit dropped it.
- Order mattered only for the joker's idea: **the second edits, so a joker's point survives when the joker goes second.**

**Limits.**
- Ceiling: this PR is too easy for duos, because 7 of 8 leaves no room to tell them apart. The full matrix needs harder tasks with more planted issues.
- The 4-point budget is gamed by compound lines. Duos merged several issues into one line more than singles did.
- Same author as friction-1 (contaminated). Scoring was not blind. One run, 8 of 42 duos.
- One model played both turns. A two-agent version (separate lead and second calls) is a fork worth trying.

**Next.** Run the full matrix: 20 five-set duos and 42 seven-set duos (the five-set is a subset) against the eight task kinds in `rows/idle.csv`. Use planted sets from another family, a larger point budget scored per issue, and a blind judge. The box agents were asked to run it.
