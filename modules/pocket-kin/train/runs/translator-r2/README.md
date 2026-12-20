# Translator round 2, trained on BEAST (2026-12-20 UTC)

Same settings as round 1, 1,900 steps, 4058.7 seconds. Data built from `claude/pip-pairing` de0933db: train fd12b132cb0e, held 7b1d821b071a. Word meanings and High words train now, so they are no longer tested. Adapter SHA-256 `53977aa2800c00b8a27b6e5d1590d7c4ffe57cf13bae8fd28c8d7f91c63b288b` (weights not committed).

| check | of | round 1 | round 2 |
|---|---|---|---|
| English to steps, pathway steps | 124 | 60 | 60 |
| English to steps, Pip reads it | 124 | 111 | 78 |
| Pathway: High opens to its plain part | 124 | 108 | 99 |
| Say it in the little voice | 47 | 20 | 29 |
| Write a step row as a line | 47 | 38 | 31 |
| Read a line back | 43 | 25 | 15 |
| Home voices, each of 14 | 47 | 44 to 47 | 44 to 47 |

Round 1 is scored with the same newer check, with line numbers and sample values taken off. The same 60 distinct English questions are right in both. The drop in "Pip reads it" can only be in questions both rounds got wrong. Two little-voice answers fell into repeating one phrase without end. One run each, so small moves are within what a different seed might do.
