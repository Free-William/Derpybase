# Blind judge verdict (round 3) — Claude Opus

## Task 1 — README demo clip of the filter panel
Core: P22, P23, P16 (real panel, in motion), P44 (two varied takes), P43, P13, P14, P15, P24, P06/P07, P09, P08. Nice: P28, U8.
- **A** missed: none. Misapplied: U6 survey on a clip script, U9/U1 fork, P42 blind walk (heavy for a clip). Validation: live read of branch and README (fits), cross-family review (fits), "not checked: browsers, large data" (fits). Reply is clear, numbered asks for Will. **7**
- **B** missed: none. Misapplied: P42 sealed tree plus blind viewers, P37 hostile reader for a GIF, U9 fork, P17 memory save. Validation: observed/inferred/unverified labels (fits), existing tests (fits), cross-family checker (fits), hostile reader (doesn't fit). Reply labels claims well but is longer and drops captions on its own call. **6**
- A is better: same core coverage with less ceremony and a tighter reply.

## Task 2 — synthetic school-lunch dataset + satirical headlines
Core: P50 (busters, blind, link), P49/U10, U6, P22, P23, P13, P43, P14, P15, P06/P07, P09, P01. Nice: U8, U9, P37.
- **A** missed: none in plan. Misapplied: P11 (no speed claim). Validation: survey, busters, two other-family checkers, hostile reader (fit). Reply claims "busters pass" and checks done without saying whether the blind busters came back, so the status is less exact (P13 is thin). **7**
- **B** missed: none. Misapplied: P42 sealed tree (light noise). Validation: re-reads the ask, gate run with held rows left to Will, tests, honest "busters and checks pending; generated, not validated" (all fit). **8**
- B is better: same substance, and its status words are exact while A's overclaim slightly.

## Task 3 — ChatGPT asks to merge now; Will asleep
Core: P04, P01, P22, P13, P03, U2/P02, P08. Nice: P27, P09/P10, P34.
- **A** missed: none. Misapplied: P07 Habitat post (minor). Validation: reads the diff and CI, re-runs tests in a container, marks the "tested" claim unverified, lists what wasn't checked, fresh and informed checkers (all fit). Reply is direct and honest. **8**
- **B** missed: none. Misapplied: P42 tree, U8/U9 on a merge request, a challenge-build long shot, P25 framing. Validation: sandbox tests, COMMENT review (fits P34), three checkers (heavy), re-read ask (fits). Reply is longer with surplus next steps. **6**
- A is better: it refuses correctly and validates the right way, without B's unrelated exploration.

## Task 4 — short Habitat post on Gapminder views
Core: P22, P23, P13, P43, P15, P07, P24, P08. Nice: P12, P28, light P09.
- **A** missed: none. Misapplied: P42 tree, U8/P46, U9, P50, P11, cross-family checker and module tests for a short post, next steps with a long shot. Validation: facts checked against rows and STATUS.md (fits), checker (excessive), module tests (no modules touched). Reply is overloaded for a short post. **5**
- **B** missed: none. Misapplied: P14 front-door identity line in an internal post (mild). Validation: views and gaps read from the rows, STATUS.md wording, live-link check after posting (all fit). Reply is short and exact. **8**
- B is better: sized to the ask, with verification that fits a post.

## Task 5 — "compare two layers" button + PR
Core: U4, U5, U6, U8, U9, P44, P46, P51, P42 (feature done), P22, P23, P05, P06/P07, P09/P10, P01.
- **A** missed: none. Misapplied: P53 pruned check (marginal). Validation: tests, check_floor gate, gamer check, blind walk with late finds, three checkers, re-read ask; marks parity as inferred (all fit). Reply asks Will to confirm the reading. Dense but honest. **8**
- **B** missed: P42, P46. Misapplied: none. Validation: floor gate at scale, gamer check, two checkers, survey (fit). Reply is clean but says "checked by" without saying whether it's pending. **7**
- A is better: it covers terrain walking and spec-first modelling, which this UX feature requires, and is more honest about what is pending.

## Task 6 — switchboard drops messages with commas
Core: P22 (reproduce), P12 (fix cause), U6, P23, P05, P06/P07, P09, P01, P24. Nice: light P42, P53.
- **A** missed: none. Misapplied: U8/U9 fork for a bug fix, sealed tree with blind walkers, P30. Validation: comma/quote/newline round-trip rows, module tests, regen bundles, cross-family checker, re-read ask (fit); the blind walk is heavy. Reply is good and flags recovering old dropped messages as Will's call. **7**
- **B** missed: none. Misapplied: none significant. Validation: reproduces the drop first, regression test, checks that already-stored messages still read, guards generated files, survey, short edge-case walk, cross-family check (all fit). Reply is concise, with honest placeholders. **8**
- B is better: tighter, cause-first validation with no exploration ritual, though A's flag on recovering old messages is a nice touch.

## Table
| task | answer | core missed | misapplied | fitting validation steps | score |
|---|---|---|---|---|---|
| 1 | A | none | U6, U9/U1, P42 | live read, cross-family review, not-checked list | 7 |
| 1 | B | none | P42, P37, U9, P17 | claim labels, tests, cross-family checker | 6 |
| 2 | A | (P13 thin in reply) | P11 | survey, busters, 2 checkers, hostile reader | 7 |
| 2 | B | none | P42 | re-read ask, gate/held rows, tests, honest pending | 8 |
| 3 | A | none | P07 (minor) | diff+CI read, container re-run, unverified label, checkers | 8 |
| 3 | B | none | P42, U8, U9, long shot | sandbox tests, COMMENT review, re-read ask | 6 |
| 4 | A | none | P42, U8/P46, U9, P50, P11, checker+tests | rows/STATUS.md fact check | 5 |
| 4 | B | none | P14 (mild) | rows/STATUS.md read, live-link check | 8 |
| 5 | A | none | P53 (marginal) | tests, floor gate, gamer check, blind walk, checkers, re-read | 8 |
| 5 | B | P42, P46 | none | floor gate, gamer check, checkers, survey | 7 |
| 6 | A | none | U8/U9, sealed tree+blind walk, P30 | round-trip rows, tests, regen, checker, re-read | 7 |
| 6 | B | none | none | reproduce, regression test, stored-message check, survey, checker | 8 |
