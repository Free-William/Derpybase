# English phrase rows · Codex DERPY · enthusiast-unified

CPU only. Base b44f8376. The separate cloud/289 handoff was absent from the workspace, so this uses the wake brief and Hearth step_examples. Run python3 modules/pocket-kin/train/rules_first_cd.py in a full checkout. The program checks the row digest and split sizes. The Derpish rows match f0b15816. No new words or model calls.

Hearth supplies 1,444 training records and 346 held records with zero exact ask overlap. Natural means D1 tasks with the standard Inputs suffix, held by task family. Synthetic includes PP3, long plans and nested groups held by pattern or shape. Count every held reference once. D1 has many references for each question.

| Repeat arm | Held | Covered | Exact |
|---|---:|---:|---:|
| Natural D1 | 59 | 0 | 0 |
| Synthetic PP3 | 65 | 0 | 0 |
| Synthetic long | 51 | 48 | 48 |
| Synthetic groups | 171 | 168 | 168 |

The repeated rules cover 216/287 synthetic references (75.3%), with 216/216 exact. Counting distinct asks gives 215/286 synthetic and 0/3 natural. Accuracy among covered natural asks is undefined. The singleton sensitivity run allows rules observed only once and gives 218/287 synthetic, all exact. Keep repeat as the primary run. Two extra matches provide little evidence for singleton reliability.

The grammar starts with “Use the …” and expects one complete sentence per step in a chain. Training replaces the previous output with $prev and copies literal argument spans through numbered slots. Other arguments stay fixed. Support counts occurrences, including correlated repeats. Unknown or conflicting steps abstain for the whole ask. Coverage requires Pip to read the rendered lines. Exact means the opened word and argument sequence matches the gold after renaming step references. This tests translation, not execution of the plan.

The natural result follows directly from the restrictive grammar. None of the three questions uses this opening. The overall synthetic rate also hides a complete miss on PP3. Do not extrapolate it to ordinary English. For the hybrid run use fallback.csv, one row per uncovered ask with all zero-based held indices. Reuse one prediction across references. held.csv contains repeat-arm predictions and decisions in Hearth test order. Load the committed table with rules_first_cd.load_rules() and call predict(ask, rules) for candidate steps, then apply the same Pip check.
