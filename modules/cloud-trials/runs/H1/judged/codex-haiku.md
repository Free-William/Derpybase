# Can a Codex reader distinguish Haiku’s seven homes?

Each of three fresh Codex contexts saw only one shuffled judge sheet. All 266 unique within-sheet IDs had exactly one response before scoring. The recorded scores use homes.py judge-score with the matching key in runs/H1/judge, agent haiku and judge codex.

| Condition | All prompts | P01, P07, P11 and P14 only |
|---|---:|---:|
| Self | 115/119 | 28/28 |
| Derpish | 119/119 | 28/28 |
| Talk | 28/28 | 28/28 |

The reader swapped Mend and Workshop on P13 and Hearth and Workshop on P17 in Self. Derpish resolved both pairs in this run. Talk omitted both prompts. All three conditions hit the ceiling on the shared prompts, so this trial cannot establish an added benefit from conversation. Include P13 and P17 in the next conversation round and repeat with independent readers. The sheets supply role descriptions, so a reader can identify a home by what it does even when the voices sound alike.
