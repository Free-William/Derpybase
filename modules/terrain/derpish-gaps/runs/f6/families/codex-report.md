# F6 Gemini forward runs with Claude back-readings

The full list kept 28 more of the same 400 points. Of that difference, 25 points came from the Codex-written half and three from the Gemini-written half. Each arm has one forward run. This comparison cannot separate word-list effects from writer variation.

| Words | Codex asks | Gemini asks | Total kept | Flagged losses | Silent losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| 123 | 179/200 | 190/200 | 369/400 (92.25%) | 11 | 20 |
| 80 | 154/200 | 187/200 | 341/400 (85.25%) | 30 | 29 |

Both kept 331 points, only full kept 38, only reduced kept 10 and both lost 21. The reduced run supplied no steps for D6076 and D6084. All seven points count as lost there. Excluding those asks from both arms as a sensitivity check leaves 363 versus 341 out of 393. Flagging uses the harness word overlap heuristic.

## Independent Codex check

A separate reader rescored 15 asks per half per arm. On full, primary kept 90/98 and the slice kept 92/98. On reduced, primary kept 81/100 and the slice kept 82/100. They agreed on 193/198 points. Primary lost and slice kept B001 e1, B007 e2, B028 e2 and B135 e4. Primary kept and slice lost B058 e3. The primary marks stand. Some points require context beyond the literal ask, such as matching keys on the same piano. These figures measure agreement within Codex.

## Audit

Forward CSVs are from d3e765040. All 240 back prompts regenerated from the keyed steps matched the shuffled handoff (SHA-256 b1756eca52c8820f0c4d0050255c24efe604c24c38c617be9b77bb26a0e20c02). Claude Sonnet replies came from 060899d4cc. The key here uses LF line endings.

Three Codex readers judged consecutive groups of 80 in handoff order. The separate slice used Python random.Random(0x060899d), sampling 15 in key order per stratum with sample(), reduced then full, D then f within each, then shuffling the combined sample once. Readers saw an index, ask, restatement and ordered elements. No arm labels, forward steps or predictions appeared in the panels. Commit d64f3c59 seals both sets before decoding. Join codex-blind.csv to codex-key.csv by id, reading K/L from e1 onward.

From modules/terrain/derpish-gaps use GAPS_ROWS=asks/fresh6/rows and DERPISH_DIR pointing to modules/derpish at d7e5dc79. Run python3 gaps.py score on each run directory with GAPS_DROP unset for full and set to shrink/cut-rare.txt for reduced. For the slice copy forward.csv and judge-codex.csv into scratch, renaming the latter judge.csv. All 800 primary marks matched the score output. Both slice totals reproduced separately.
