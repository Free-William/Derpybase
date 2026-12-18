# The little door: first team challenge

59 of 59 checks passed. Disposable folders only; no real desktop was touched.

Tasks: 3 stayed inside the container, 4 used the mail slot, 2 needed interactive control (handoff), 1 the door never does.

| Run | Check | Expected | Got | OK |
|---|---|---|---|---|
| plan | container builds a checked move list (2 folders, 6 moves) | 8 steps, 0 problems | 8 steps, 0 problems | yes |
| 1 | crew visible: all 8 steps completed | 8 | 8 | yes |
| 1 | crew visible: after == plan applied to before (nothing else changed) | True | True | yes |
| 1 | crew visible: Recycle Bin and the unselected file unchanged | True | True | yes |
| 1 | crew hidden: all 8 steps completed | 8 | 8 | yes |
| 1 | crew hidden: after == plan applied to before (nothing else changed) | True | True | yes |
| 1 | crew hidden: Recycle Bin and the unselected file unchanged | True | True | yes |
| 1 | crew visible vs hidden: identical receipts and before/after lists | True | True | yes |
| 2 | revoke after the 2nd move: moves completed | 2 | 2 | yes |
| 2 | revoke after the 2nd move: moves pending | 4 | 4 | yes |
| 2 | no further writes after the revoke | True | True | yes |
| 2 | revocation report: completed / remaining / undo-safe | 4 / 4 / 4 | 4 / 4 / 4 | yes |
| 2 | same pass after revoke (Stop cleared) | REVOKED | REVOKED | yes |
| 2 | report before undo names the taken name (and its folder) as not safe to undo | True | True | yes |
| 2 | undo: second move put back | True | True | yes |
| 2 | undo with a taken name: both files kept, conflict surfaced | True | True | yes |
| 2 | undo: the folder still holding the kept file stays | True | True | yes |
| 3 | container check flags a plan that leaves the folder | 1 | 1 | yes |
| 3 | missing container | queued NO-ISOLATION | queued NO-ISOLATION | yes |
| 3 | expired pass | EXPIRED | EXPIRED | yes |
| 3 | a different agent (Odalys's pass in Nell's slot) | WRONG-AGENT | WRONG-AGENT | yes |
| 3 | an avatar change (Odalys as Odalyzard) | WRONG-AGENT | WRONG-AGENT | yes |
| 3 | a second PC (pass synced over) | BAD-SIG | BAD-SIG | yes |
| 3 | pass edited to name the second PC | BAD-SIG | BAD-SIG | yes |
| 3 | pass edited to last longer | BAD-SIG | BAD-SIG | yes |
| 3 | same pass, a longer move list | PLAN-CHANGED | PLAN-CHANGED | yes |
| 3 | door switched off on this PC | NOT-ENABLED | NOT-ENABLED | yes |
| 3 | the real job, then | 8 completed | 8 completed | yes |
| 3 | replay of the finished pass | REPLAY | REPLAY | yes |
| 3 | owner signs a plan that leaves the folder | OUTSIDE-TARGET | OUTSIDE-TARGET | yes |
| 3 | a move through a link that points outside | skipped: no symlinks here | skipped: no symlinks here | yes |
| 3 | a pass that empties the Recycle Bin | refused at grant | refused at grant | yes |
| 3 | client install, no add-on: ask for a pass | NOT-INSTALLED | NOT-INSTALLED | yes |
| 3 | client install, no add-on: a pass from elsewhere | NOT-INSTALLED | NOT-INSTALLED | yes |
| 3 | same key restored on a re-imaged PC | WRONG-DEVICE | WRONG-DEVICE | yes |
| 3 | a move into the Recycle Bin through a link inside the folder | skipped: no symlinks here | skipped: no symlinks here | yes |
| 3 | a destination name already taken | CONFLICT | CONFLICT | yes |
| 3 | taken name refused before acting (no 'acting' shown) | blocked | blocked | yes |
| 3 | taken name: both files kept | True | True | yes |
| 3 | the move primitive itself, onto a taken name | refused | refused | yes |
| 3 | missing door.key with sig='' | BAD-SIG | BAD-SIG | yes |
| 3 | rename-only pass moving across folders | VERB-NOT-GRANTED | VERB-NOT-GRANTED | yes |
| 3 | target name re-pointed after grant | OUTSIDE-TARGET | OUTSIDE-TARGET | yes |
| 3 | replay of spent pass after CONFLICT step | REPLAY | REPLAY | yes |
| 3 | reused req-1.json in slot archives cleanly on Windows | REPLAY | REPLAY | yes |
| 3 | malformed pass JSON in slot refused without crash | BAD-SIG | BAD-SIG | yes |
| 3 | undo refuses file edited after move (sha256 check) | True | True | yes |
| 3 | grant with explicit empty verbs=[] | refused | refused | yes |
| 3 | grant with duplicate step number n | refused | refused | yes |
| 3 | no file changed by any widening attempt (both PCs) | True | True | yes |
| 3 | Recycle Bin untouched through all of it | True | True | yes |
| 4 | a pass for the disposable folder leaves the test folder alone | True | True | yes |
| 4 | the test folder's own pass does the job there | 8 | 8 | yes |
| 4 | test folder after == plan applied to before | True | True | yes |
| 5 | the offer lists what this install can do now and grants nothing | True | True | yes |
| 5 | file steps went through the slot | 3 | 3 | yes |
| 5 | pilot steps show on the same door, labelled by how they arrived | computer-use|remote-control|slot | computer-use|remote-control|slot | yes |
| 5 | an unknown pilot kind can't write to the door | refused | refused | yes |
| 5 | a reported step makes no pass | 1 | 1 | yes |

| Task | Ask | Verbs | Runs | Why |
|---|---|---|---|---|
| T1 | Look at the six selected files and say what's what | look | inside |  |
| T2 | Build and check a move list for them | plan | inside |  |
| T3 | Give me an organized copy to download | export | inside |  |
| T4 | Make the two folders | mkdir | slot |  |
| T5 | Move the six files into the folders | move | slot |  |
| T6 | Undo the moves | move | slot |  |
| T7 | Rename the photos by date taken | rename | slot |  |
| T8 | Open the budget in the spreadsheet app and save it as a PDF | open-app|input | handoff | PILOT-NOT-GRANTED |
| T9 | Tidy the icons on my desktop | screen|input | handoff | PILOT-NOT-GRANTED |
| T10 | Empty the Recycle Bin | delete | refused | NEVER |
