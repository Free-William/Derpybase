# Phased flow pilot 1: frame, widen, narrow, joker's return

**Setup.** This uses the same PR and sealed list as friction-1. The chain is ember → bramble → skye → chorus → wick → rivet → patch → bramble, played by one Sonnet agent per arm (`rows/arms.csv`, phased and phased-annotate). In the annotate arm no turn may delete an earlier point; it keeps it, annotates it, or marks it a "saved option" with when it would win (`rows/duo-protocol.csv` annotate).

| Arm | Final (of 8) | Lost along the way | Extras |
|---|---|---|---|
| phased (edit) | 6.5 | Skye's hover-only button (F6) raised in turn 3, gone from the Final; rival scope only as "confirm needed scope" | TOTAL row read as a person; several enrollments duplicate rows |
| phased-annotate | **8** | nothing: F7 is in the Final ("confirm whether they need the whole organisation") and in Saved options | route has no org_id placeholder; leading zeros and + lost in phones; no org/date in the filename; 13 saved options, each with when it would win |

**Observed.**
- **First 8/8 of any arm.** The best duos and triples got 7, the best single got 6, and the default got 4.
- With edit rights, the long chain lost a point the middle raised: Skye's catch, dropped by validators later on. That's the same failure as the joker-last finding.
- With annotate-don't-delete, the order stopped deciding what survived. The final writer still chose the top 4, but nothing was lost, and the saved options read like fork rows.

**Limits.** One run each, the same contaminated author, scoring not blind, and the 8-turn chain cost about 1.1x tokens of a duo in one agent. The box sample (one harder task, blind third-family judge) tests both arms beside the shotgun targets.

## Five vs six vs seven (phased-annotate, same PR)

| Set | Chain | Final (of 8) | Unique extras |
|---|---|---|---|
| seven | ember bramble skye chorus wick rivet patch bramble | 8 | org/date in filename; phones lose leading zeros |
| six (five + Patch) | ember bramble skye wick rivet patch bramble | 8 | several enrollments duplicate rows and hours; `hours` has no period or unit, so its total may mean nothing |
| five | ember bramble skye wick rivet bramble | 8 | route has no org_id parameter (Flask would fail); a phone-free chapter export as a cheap try |

There's no compelling reason for seven on this task: five already scores 8 with the annotate rule. Patch's turn in six added two meaning catches that no other chain raised. Chorus's turn in seven mostly restated earlier points. This is still one run per set, on a ceiling task.
