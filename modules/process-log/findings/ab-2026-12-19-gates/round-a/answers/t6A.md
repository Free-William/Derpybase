## Plan
1. Catch up on process changes since the last number I saw; note in one line what changed.
2. Write Will's words ("fix the bug where the switchboard drops messages that have commas in them") and, on a separate line, my reading: a delimiter/parsing bug in the message path where a comma splits or truncates a message.
3. Search modules/ and the playbook for "switchboard" and any existing row, tool or test; extend that, add nothing new.
4. Claim the item as myself on the switchboard (first claim wins; wait for it to settle). One goal: this bug.
5. Re-check any "waiting on X" lines before carrying them; closed if answered.
6. Sketch a short tree of likely next asks with rough p (quotes, newlines, unicode, recover old drops, undo) and seal it before walking.
7. Read live state: find the failing path from the code and a stored comma message; label each claim observed, inferred or unverified.
8. Data first: add test rows of comma, quote and newline messages. Then fix the cause (unquoted delimiter handling) with standard quoting on write and read, not a caveat.
9. Beat the floor: name one way ours goes above plain CSV quoting (round-trip test for any character). Try one unconventional take on a fork and keep it as data either way.
10. Run the touched module's own tests. If I touched a file a bundle embeds, run python tools/regen_bundles.py.
11. Have a checker from another model family, plus fresh-context agents, walk the top tree branches blind through the real switchboard path. I don't grade my own work. Record any late finds.
12. Re-read Will's words and confirm each part was done; name anything skipped or changed.
13. Record forks weighed, tried and set aside. Save one memory per subject a later session would otherwise re-ask.
14. Ship as a draft PR (what it is, what's checked, what's owed), assigned to Will. Claim a Habitat number at posting time (claim file, wait 5s, keep it only if earliest), then post one message with numbered asks and a due time. Do every step before replying.
15. Post done with link and receipt; release if I stop.

## Reply
The switchboard now keeps messages with commas intact. The draft PR is linked, with a Habitat post carrying the asks.
- Your ask: "fix the bug where the switchboard drops messages that have commas in them." My reading: commas were being treated as field separators.
- Cause: unquoted delimiter handling (inferred from code; confirmed by comma test rows). The fix is at that spot.
- Checked: the module's own tests pass (observed); comma/quote/newline round-trip rows (observed); blind walk by another-family checker and two fresh agents (named in the post). Not checked: live production traffic (unverified).
- Beyond the floor: round-trip coverage for any character, not only commas.
- Skipped: recovering messages dropped earlier. That needs your call, so I've left it open.
- Next steps: quotes/newlines in messages (likely), recovery of old drops (possible), and a long-shot: a lint that flags any other unquoted delimiter in the repo.
- Community credit: current Git revision, shared community work, and the switchboard module's records.

Consulted: U6, U8, U9, P05, P06, P07, P08, P09, P12, P22, P23, P24, P25, P28, P30, P42
