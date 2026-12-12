# B18 · Diagnosis slot 27 replay

This standalone SQLite replay reconstructs the wide synthetic claim feed described in
research register EX-230. It uses four invented claims and integer cents. The
repository's Stage A files use two line-level diagnosis slots. The historical
26-slot teaching fixture and its executable query were unavailable in the
workspace, so both snapshots and the baseline question are local to this replay.

The baseline question finds claims with code `TARGET` under the shared
`diagnosis` concept. Both snapshots run the same SQL and parameters. The
primary question adds the position-1 predicate through a parameter.
`diagnosis-fields.csv` maps each source column to the concept and its original
position. A mapping is active when its source column exists. The 27-slot feed
adds `dx27` and activates its mapping. Earlier cells and payments are identical.

| Question | Slots | Matching claim IDs | Paid cents |
| --- | ---: | --- | ---: |
| Any slot | 26 | C1, C2 | 7000 |
| Any slot | 27 | C1, C2, C3 | 12000 |
| Primary only | 26 | C1 | 5000 |
| Primary only | 27 | C1 | 5000 |

The new any-slot member C3 has its only target at position 27. The added slot
also gives C1 and C2 one more match apiece. A claim contributes its payment once
because the outer query selects each claim by key and checks for diagnosis
membership with `EXISTS`. C1 and C3 deliberately have equal payments, so
deduplication must preserve both IDs.

On the exploratory fork, a direct slot join overcounted any-slot payments
(12000 and 24000 cents at 26 and 27 slots respectively). Applying
`DISTINCT paid_cents` dropped one of the two legitimate 5000-cent payments
and gave 7000 cents after expansion. Both trial queries gave the correct
primary-only total. Checking the two questions together exposes the faulty
queries even when the primary-only total agrees.

Run from the repository root:

```sh
python3 testing/diagnosis-slots/test_diagnosis_slots.py -v
```
