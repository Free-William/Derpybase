## Plan
1. Quote Will: "fix the bug where the switchboard drops messages that have commas in them." My reading, kept separate: the switchboard's row parsing or writing splits or truncates on commas (likely CSV-style delimiting).
2. Catch up on process changes since the last number I saw; note one line on what changed.
3. Claim the item on the switchboard as myself (first claim wins; wait for it to settle), start. One goal only.
4. Search modules/ and the playbook for the existing switchboard code and any existing bug row; extend it, add nothing new. Re-check any "waiting" line I find before carrying it forward.
5. Read live state first: reproduce with a comma message; label observed versus inferred.
6. Data first, code last: find the cause in how rows are delimited, and fix it at the source (proper quoting/escaping), one step, no caveat.
7. Sketch a short lookahead tree (quotes, newlines, unicode, undo, a newcomer pasting a CSV) with rough p; seal it, have a fresh walker try the top branches through the real switchboard, record finds and anything late. Try one unconventional fork (e.g. a delimiter-free format) and keep it as data. Record the forks weighed and set aside, with why.
8. Add a regression test (commas, quotes, empty fields); run the touched module's own tests. Regenerate bundles if I touched an embedded file.
9. Have a checker from another family review the fix; I don't grade my own work. Name them in the close.
10. Ship as a draft PR (what it is, what's checked, what's owed), assign Will, then one Habitat post pointing at it with numbered asks; claim the number at posting time, not before.
11. Re-read Will's words and confirm each part was done; name anything skipped or changed. Save to memory only what a later session would have to re-ask. Mark done on the switchboard with link and receipt.

## Reply
Fixed: the switchboard no longer drops messages containing commas. Your ask was "fix the bug where the switchboard drops messages that have commas in them"; I read that as comma-splitting in row handling, and the cause matched. The fix quotes and escapes at the source, with no workaround.

What I checked:
- Observed: reproduced the drop before the fix and saw it gone after; the module's tests and the new regression test pass.
- Observed: a fresh walker tried quotes, newlines and unicode through the real switchboard; finds are recorded.
- Inferred: older dropped messages are not recoverable unless logs still hold them.
- Unverified: the cross-family review result, if not yet back.

Forks weighed: quoting/escaping (chosen) and a delimiter-free format (kept as data, not adopted).

Draft PR is assigned to you, with a Habitat post carrying numbered asks and a due time. Next steps: (1) recover dropped messages from logs, (2) a newline-safe pass, (3) a long shot: a message round-trip fuzz test. Nothing skipped from your ask.

Credit: the process log and community work on the switchboard module were consulted.

Consulted: U6, U9, P05, P06, P07, P08, P09, P12, P22, P23, P24, P25, P26, P28, P30, P42
