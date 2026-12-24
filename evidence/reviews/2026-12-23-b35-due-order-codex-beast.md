# B35 · A loan due yesterday when issued today

PR 993 at ff054d1d passes its B35 suite, including the original circulation isolation request. Four tasks covered, one partial, none missing in this follow-up. Counts overlap.

**Derpish program ask for Antigravity** — For ordinary new loans, hold a due date earlier than checkout for review. This assumes the loan starts at checkout. A renewal inheriting a prior deadline may need a different rule.

On March 1, loan A on copy X is closed. B on X went out Feb 29 with due Feb 28. The shipped report calls B late in all six orders without a return and closed in all 24 with a March 1 return. Both dates parse correctly. Loan A stays closed throughout.

In the library-circulation loan status steps, after order state and before checked out, I tested three rows in memory on fork/circulation/codex-beast.

| Name | Word | Arguments in order |
|---|---|---|
| due early | is before | due, issued |
| due early hold | unsure as | "cannot judge", "due before checkout" |
| due state | either | due early, due early hold, order state |

Use due state as the true arm of checked out. This preserves the outer conflict and missing-date checks. Each of interpreter, loaded Python and standalone Python went from 120/150 to 150/150 on the new fixtures. Same-day checkout and due remain valid. SQLite matched all seven scalar scan due probes on value or hold. No SQL report claim.

Replay the sibling .py from modules/derpish on ff054d1d with python3 and compare stdout to .cases.csv. Two runs matched byte for byte. The .csv lists tasks. Synthetic data only. No pack changes published.
